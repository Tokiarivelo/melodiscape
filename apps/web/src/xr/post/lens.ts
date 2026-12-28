/**
 * What a camera adds to an open-air world, in `high` outside XR (docs/game-dev-terms.md, terms 4, 18 and 19), read from the depth of the
 * scene pass that is already drawn:
 * - contact: a small dark hollow where a thing meets another, at half size. Not three's GTAO, which drew the scene again and
 *   blackened the glow (design.md § Post-process as built): nothing is drawn twice, and what shines is left alone;
 * - shafts: the light of the sky round a low sun, spread away from it and cut by what stands before it, at a quarter size;
 * - grade: the colours of the hour, a soft curve, corners a little darker, and a grain finer than one step of the screen.
 * The worlds without an open sky (the plate of the reference picture, the sea floor) do not go through it.
 */
import { HalfFloatType, LinearFilter, Matrix4, NearestFilter, RGBAFormat, ShaderMaterial, Vector2, Vector3, WebGLRenderTarget, type PerspectiveCamera, type Texture, type WebGLRenderer } from 'three';
import { FullScreenQuad, Pass } from 'three/examples/jsm/postprocessing/Pass.js';
import { AIR, type AirTime } from '../lighting/air';
import { LOOK } from '../lighting/look';

/** Reach of the hollows, metres of the world. */
export const CONTACT_REACH_M = 0.75;
/** Beyond, the hollows would be finer than a pixel (metres). */
export const CONTACT_FAR_M = 90;

export interface Grade {
  /** Curve round the middle, 0 none to 1 strong. */
  readonly curve: number;
  readonly colour: number;
  /** Added to the dark, multiplied into the bright. */
  readonly dark: readonly [number, number, number];
  readonly bright: readonly [number, number, number];
  /** How strong the shafts are. */
  readonly shafts: number;
}

/** Term 19: noon clean and full, evening gold over violet shadows, night blue under warm lamps. Set by eye on Living City. */
export const GRADES: Readonly<Record<AirTime, Grade>> = {
  day: { curve: 0.34, colour: 1.1, dark: [-0.004, 0.0, 0.007], bright: [1.045, 1.03, 1.0], shafts: 0.32 },
  sunset: { curve: 0.3, colour: 1.1, dark: [0.0, -0.002, 0.012], bright: [1.06, 1.015, 0.965], shafts: 0.62 },
  night: { curve: 0.2, colour: 1.06, dark: [-0.002, 0.002, 0.01], bright: [1.04, 1.02, 1.0], shafts: 0 },
};
/** What the corners lose, of 1. */
export const CORNER = 0.16;

const project = new Vector3();
/** Where the sun stands on the picture (0 to 1 on both axes) and how much its shafts count: 0 behind the eye or far out of the frame. */
export function sunOnScreen(direction: Vector3, camera: PerspectiveCamera): { x: number; y: number; strength: number } {
  project.copy(direction).transformDirection(camera.matrixWorldInverse);
  if (project.z > -0.05) return { x: 0.5, y: 0.5, strength: 0 };
  project.applyMatrix4(camera.projectionMatrix);
  const out = Math.max(Math.abs(project.x), Math.abs(project.y));
  const t = Math.min(1, Math.max(0, (1.7 - out) / 0.8));
  return { x: project.x * 0.5 + 0.5, y: project.y * 0.5 + 0.5, strength: t * t * (3 - 2 * t) };
}

const COVER = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const HOLLOWS = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uDepth;
uniform mat4 uProject, uUnproject;
uniform vec2 uStep, uFull;
uniform float uReach, uFar;
vec3 placeAt(vec2 uv) { // at the middle of a point of the depth: between two of them a slope would shade itself
  uv = (floor(uv * uFull) + 0.5) / uFull;
  vec4 p = uUnproject * vec4(vec3(uv, textureLod(uDepth, uv, 0.0).r) * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
void main() {
  if (textureLod(uDepth, vUv, 0.0).r >= 1.0) { gl_FragColor = vec4(1.0, 1e4, 0.0, 1.0); return; }
  vec3 p = placeAt(vUv);
  if (-p.z > uFar) { gl_FragColor = vec4(1.0, -p.z, 0.0, 1.0); return; }
  // the side of each axis that belongs to the same surface
  vec3 r = placeAt(vUv + vec2(uStep.x, 0.0)) - p, l = p - placeAt(vUv - vec2(uStep.x, 0.0)), u = placeAt(vUv + vec2(0.0, uStep.y)) - p, d = p - placeAt(vUv - vec2(0.0, uStep.y));
  vec3 n = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(u.z) < abs(d.z) ? u : d));
  float wide = clamp(uReach * uProject[1][1] / -p.z * 0.5, uStep.y * 2.0, 0.16); // share of the height of the picture
  float spin = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853, shut = 0.0;
  for (int i = 0; i < 11; i++) {
    float k = (float(i) + 0.6) / 11.0, a = spin + float(i) * 2.39996323;
    vec3 way = placeAt(vUv + vec2(cos(a) * uStep.x / uStep.y, sin(a)) * wide * k * sqrt(k)) - p;
    float d2 = dot(way, way);
    shut += max(0.0, dot(way, n) / sqrt(d2 + 1e-6) - 0.12) / (1.0 + d2 / (uReach * uReach * 0.45));
  }
  float open = clamp(1.0 - 1.9 * shut / 11.0, 0.0, 1.0);
  gl_FragColor = vec4(mix(open, 1.0, smoothstep(uFar * 0.6, uFar, -p.z)), -p.z, 0.0, 1.0);
}`;

const SMOOTH = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uSource;
uniform vec2 uStep;
void main() {
  float here = textureLod(uSource, vUv, 0.0).g, sum = 0.0, weight = 0.0;
  for (int i = -3; i <= 3; i++) {
    vec2 to = textureLod(uSource, vUv + uStep * float(i), 0.0).rg;
    float w = exp(-float(i * i) / 5.0) * exp(-abs(to.g - here) / (here * 0.012 + 0.02));
    sum += to.r * w; weight += w;
  }
  gl_FragColor = vec4(sum / weight, here, 0.0, 1.0);
}`;

const SHAFTS = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uDepth, uSource;
uniform vec2 uSun;
void main() {
  vec2 way = (uSun - vUv) / 26.0;
  float jit = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))), sum = 0.0, all = 0.0, fall = 1.0;
  for (int i = 0; i < 26; i++) {
    vec2 at = vUv + way * (float(i) + jit) * 0.94;
    float in_ = step(0.0, at.x) * step(at.x, 1.0) * step(0.0, at.y) * step(at.y, 1.0);
    float sky = step(1.0, textureLod(uDepth, clamp(at, 0.0, 1.0), 0.0).r);
    vec3 c = textureLod(uSource, clamp(at, 0.0, 1.0), 0.0).rgb;
    sum += fall * mix(1.0, sky * smoothstep(0.30, 0.95, dot(c, vec3(0.4, 0.5, 0.1))), in_) * mix(0.35, 1.0, in_); // out of the frame: some light, not known
    all += fall; fall *= 0.965;
  }
  float r = length((vUv - uSun) * vec2(1.6, 1.0));
  gl_FragColor = vec4(vec3(sum / all * exp(-r * 1.55)), 1.0);
}`;

const TOUCH = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tDiffuse, uHollow, uDepth;
uniform mat4 uUnproject;
uniform vec2 uSmall;
uniform float uLimit, uOn;
void main() {
  vec4 c = texture2D(tDiffuse, vUv);
  bvec3 bad = bvec3(isnan(c.r) || isinf(c.r), isnan(c.g) || isinf(c.g), isnan(c.b) || isinf(c.b));
  vec3 rgb = mix(clamp(c.rgb, 0.0, uLimit), vec3(uLimit), vec3(bad));
  if (uOn > 0.0) {
    vec4 q = uUnproject * vec4(vec3(vUv, textureLod(uDepth, vUv, 0.0).r) * 2.0 - 1.0, 1.0);
    float here = -q.z / q.w, sum = 0.0, weight = 1e-4;
    for (int i = 0; i < 4; i++) { // of the four small pixels round this one, those of the same surface
      vec2 to = textureLod(uHollow, vUv + (vec2(i % 2, i / 2) - 0.5) * uSmall, 0.0).rg;
      float w = 1.0 / (0.02 + abs(to.g - here) / max(here, 0.1));
      sum += to.r * w; weight += w;
    }
    float open = mix(1.0, sum / weight, uOn * (1.0 - smoothstep(0.97, 1.1, max(rgb.r, max(rgb.g, rgb.b))))); // what shines (a lamp, a note) has no hollow, white paint has
    rgb *= mix(vec3(open), sqrt(vec3(open)), clamp(rgb * 1.2, 0.0, 0.6)); // light that bounces in a coloured corner keeps its colour
  }
  gl_FragColor = vec4(rgb, isnan(c.a) ? 1.0 : c.a);
}`;

const DEVELOP = /* glsl */ `
varying vec2 vUv;
uniform sampler2D tDiffuse, uShafts;
uniform vec3 uDark, uBright, uGlow;
uniform float uCurve, uColour, uBeam, uGrade, uCorner;
uniform vec2 uFrame;
void main() {
  vec3 c = max(texture2D(tDiffuse, vUv).rgb, vec3(0.0));
  if (uBeam > 0.0) { vec3 s = uGlow * texture2D(uShafts, vUv).r * uBeam; c = c + s * max(1.0 - c, vec3(0.12)); } // light over light: never past white
  if (uGrade > 0.0) {
    vec3 x = min(c, vec3(1.0)), over = c - x;
    x = mix(x, x * x * (3.0 - 2.0 * x), uCurve);
    float grey = dot(x, vec3(0.2126, 0.7152, 0.0722));
    x = mix(vec3(grey), x, uColour);
    x = x * mix(vec3(1.0), uBright, smoothstep(0.25, 0.85, grey)) + uDark * (1.0 - smoothstep(0.0, 0.45, grey));
    c = max(x, vec3(0.0)) + over;
  }
  vec2 q = (vUv - 0.5) * vec2(min(uFrame.x / uFrame.y, 1.7), 1.0);
  c *= 1.0 - uCorner * smoothstep(0.35, 1.0, length(q));
  c += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0; // no bands in the sky
  gl_FragColor = vec4(c, 1.0);
}`;

const small = (): WebGLRenderTarget => new WebGLRenderTarget(1, 1, { type: HalfFloatType, format: RGBAFormat, minFilter: NearestFilter, magFilter: NearestFilter, depthBuffer: false });
const material = (fragmentShader: string, uniforms: Record<string, { value: unknown }>): ShaderMaterial => new ShaderMaterial({ vertexShader: COVER, fragmentShader, uniforms, depthTest: false, depthWrite: false, toneMapped: false });

/** The two passes of the lens: `touch` right after the scene (it replaces the clamp), `develop` at the end (it replaces the vignette). */
export class WorldLens {
  readonly touch: Pass;
  readonly develop: Pass;
  private readonly hollowA = small();
  private readonly hollowB = small();
  private readonly shaftMap = new WebGLRenderTarget(1, 1, { type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false });
  private readonly unproject = new Matrix4();
  private readonly quads: Record<'hollows' | 'smooth' | 'shafts' | 'touch' | 'develop', FullScreenQuad>;
  private readonly full = new Vector2(1, 1);
  private beam = 0;

  /** `picture`: the scene as drawn, with its depth. */
  constructor(private readonly camera: PerspectiveCamera, private readonly picture: WebGLRenderTarget, limit: number) {
    const depth = { value: null as Texture | null };
    const unproject = { value: this.unproject };
    const mats = {
      hollows: material(HOLLOWS, { uDepth: depth, uProject: { value: camera.projectionMatrix }, uUnproject: unproject, uStep: { value: new Vector2() }, uFull: { value: this.full }, uReach: { value: CONTACT_REACH_M }, uFar: { value: CONTACT_FAR_M } }),
      smooth: material(SMOOTH, { uSource: { value: null }, uStep: { value: new Vector2() } }),
      shafts: material(SHAFTS, { uDepth: depth, uSource: { value: null }, uSun: { value: new Vector2() } }),
      touch: material(TOUCH, { tDiffuse: { value: null }, uHollow: { value: this.hollowA.texture }, uDepth: depth, uUnproject: unproject, uSmall: { value: new Vector2() }, uLimit: { value: limit }, uOn: { value: 1 } }),
      develop: material(DEVELOP, { tDiffuse: { value: null }, uShafts: { value: this.shaftMap.texture }, uDark: { value: new Vector3() }, uBright: { value: new Vector3() }, uGlow: { value: new Vector3() }, uCurve: { value: 0 }, uColour: { value: 1 }, uBeam: { value: 0 }, uGrade: { value: 1 }, uCorner: { value: CORNER }, uFrame: { value: new Vector2(1, 1) } }),
    };
    const quads = Object.fromEntries(Object.entries(mats).map(([k, m]) => [k, new FullScreenQuad(m)])) as typeof this.quads;
    this.quads = quads;
    const draw = (renderer: WebGLRenderer, to: WebGLRenderTarget | null, quad: FullScreenQuad): void => {
      renderer.setRenderTarget(to);
      quad.render(renderer);
    };
    const before = (renderer: WebGLRenderer): void => {
      const read = this.picture;
      depth.value = read.depthTexture;
      this.unproject.copy(this.camera.projectionMatrixInverse);
      const contact = LOOK.contact && depth.value !== null;
      mats.touch.uniforms.uOn!.value = contact ? 1 : 0;
      if (contact) {
        const { width, height } = this.hollowA;
        (mats.hollows.uniforms.uStep!.value as Vector2).set(1 / width, 1 / height);
        (mats.touch.uniforms.uSmall!.value as Vector2).set(1 / width, 1 / height);
        draw(renderer, this.hollowA, quads.hollows);
        for (const [from, to, x, y] of [[this.hollowA, this.hollowB, 1 / width, 0], [this.hollowB, this.hollowA, 0, 1 / height]] as const) {
          mats.smooth.uniforms.uSource!.value = from.texture;
          (mats.smooth.uniforms.uStep!.value as Vector2).set(x, y);
          draw(renderer, to, quads.smooth);
        }
      }
      const grade = GRADES[AIR.time];
      const sun = sunOnScreen(AIR.sunDir.value, this.camera);
      this.beam = LOOK.shafts && depth.value !== null ? grade.shafts * sun.strength * AIR.shown.value : 0;
      if (this.beam > 0.01) {
        mats.shafts.uniforms.uSource!.value = read.texture;
        (mats.shafts.uniforms.uSun!.value as Vector2).set(sun.x, sun.y);
        draw(renderer, this.shaftMap, quads.shafts);
      } else this.beam = 0;
    };
    this.touch = new (class extends Pass {
      override render(renderer: WebGLRenderer, write: WebGLRenderTarget): void {
        before(renderer);
        mats.touch.uniforms.tDiffuse!.value = picture.texture;
        draw(renderer, this.renderToScreen ? null : write, quads.touch);
      }
    })();
    // eslint-disable-next-line @typescript-eslint/no-this-alias
    const lens = this;
    this.develop = new (class extends Pass {
      override render(renderer: WebGLRenderer, write: WebGLRenderTarget, read: WebGLRenderTarget): void {
        const u = mats.develop.uniforms;
        const grade = GRADES[AIR.time];
        u.tDiffuse!.value = read.texture;
        u.uBeam!.value = lens.beam;
        const { r, g, b } = AIR.disc.value;
        (u.uGlow!.value as Vector3).set(r, g, b);
        u.uGrade!.value = LOOK.grade ? 1 : 0;
        u.uCurve!.value = grade.curve;
        u.uColour!.value = grade.colour;
        (u.uDark!.value as Vector3).set(...grade.dark);
        (u.uBright!.value as Vector3).set(...grade.bright);
        draw(renderer, this.renderToScreen ? null : write, quads.develop);
      }
    })();
  }

  setSize(width: number, height: number): void {
    const w = Math.max(1, Math.round(width));
    const h = Math.max(1, Math.round(height));
    this.full.set(w, h);
    this.hollowA.setSize(Math.ceil(w / 2), Math.ceil(h / 2));
    this.hollowB.setSize(Math.ceil(w / 2), Math.ceil(h / 2));
    this.shaftMap.setSize(Math.ceil(w / 4), Math.ceil(h / 4));
    (this.quads.develop.material as ShaderMaterial).uniforms.uFrame!.value.set(w, h);
  }

  dispose(): void {
    for (const quad of Object.values(this.quads)) {
      (quad.material as ShaderMaterial).dispose();
      quad.dispose();
    }
    for (const target of [this.hollowA, this.hollowB, this.shaftMap]) target.dispose();
  }
}
