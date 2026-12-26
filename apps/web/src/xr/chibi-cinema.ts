/**
 * The cinema mode of the chibi viewer: the picture is drawn in light, not in screen colours, then developed like a photograph.
 * 1. the hollows of the bodies (depth and normals, then how much of the sky each point sees);
 * 2. the scene in high dynamic range, its materials told about the hollows (`chibi-cinema-look`);
 * 3. what is brighter than white spills around itself;
 * 4. tone curve, colours, darker corners; then the outlines smoothed, and the grain.
 * Nothing here knows about figures or moves: `chibi-viewer` gives a scene and a camera.
 */
import {
  BufferGeometry,
  Color,
  DepthTexture,
  Float32BufferAttribute,
  HalfFloatType,
  LinearFilter,
  Matrix4,
  Mesh,
  MeshNormalMaterial,
  NearestFilter,
  NoBlending,
  OrthographicCamera,
  RGFormat,
  Scene,
  ShaderMaterial,
  UnsignedIntType,
  Vector2,
  WebGLRenderTarget,
  type IUniform,
  type PerspectiveCamera,
  type Texture,
  type WebGLRenderer,
} from 'three';
import type { CinemaUniforms } from './chibi-cinema-look';
import { hideUnmade } from './making/matter';

/** The layer of what has hollows: bodies and floor, never the effects. */
export const BODY_LAYER = 1;
/** Halvings of the picture the glow is made of. */
const SPILLS = 6;
const GLOW = 0.5;

const COVER = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

const HOLLOWS = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uDepth;
uniform sampler2D uNormal;
uniform mat4 uProjection;
uniform mat4 uUnproject;
uniform vec2 uFrame;
uniform float uReach;
const int TAPS = 18;
vec3 placeAt(vec2 uv) {
  vec4 p = uUnproject * vec4(vec3(uv, texture2D(uDepth, uv).r) * 2.0 - 1.0, 1.0);
  return p.xyz / p.w;
}
void main() {
  float far = texture2D(uDepth, vUv).r;
  if (far >= 1.0) {
    gl_FragColor = vec4(1.0, 1e4, 0.0, 1.0);
    return;
  }
  vec3 p = placeAt(vUv);
  vec3 n = normalize(texture2D(uNormal, vUv).xyz * 2.0 - 1.0);
  float spin = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853;
  float wide = uReach * uProjection[1][1] / -p.z * 0.5;
  float shut = 0.0, weight = 0.0;
  for (int i = 0; i < TAPS; i++) {
    // From the fold next to the point out to the whole reach.
    float k = (float(i) + 0.5) / float(TAPS);
    float r = k * k;
    float a = spin + float(i) * 2.39996323;
    vec2 at = vUv + vec2(cos(a), sin(a)) * max(r * wide, 1.5 / uFrame.y) * vec2(uFrame.y / uFrame.x, 1.0);
    vec3 way = placeAt(at) - p;
    float d2 = dot(way, way), size = max(uReach * r, 0.02 * uReach);
    float near = 1.0 / (1.0 + d2 / (size * size * 2.5));
    float w = 1.0 - 0.55 * k;
    shut += w * near * max(0.0, dot(way, n) / sqrt(d2 + 1e-9) - 0.10);
    weight += w;
  }
  gl_FragColor = vec4(pow(clamp(1.0 - 1.75 * shut / weight, 0.0, 1.0), 1.35), -p.z, 0.0, 1.0);
}`;

const SMOOTH = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uSource;
uniform vec2 uStep;
void main() {
  // Red: how open the point is. Green: how far it is.
  float here = texture2D(uSource, vUv).g, sum = 0.0, weight = 0.0;
  for (int i = -4; i <= 4; i++) {
    vec2 to = texture2D(uSource, vUv + uStep * float(i)).rg;
    float w = exp(-float(i * i) / 9.0) * exp(-abs(to.g - here) / (here * 0.006));
    sum += to.r * w;
    weight += w;
  }
  gl_FragColor = vec4(sum / weight, here, 0.0, 1.0);
}`;

/** Halves the picture; the first time, keeps only what is brighter than white paper. */
const SHRINK = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uSource;
uniform vec2 uStep;
uniform bool uFirst;
vec4 tap(vec2 d) {
  vec3 c = max(texture2D(uSource, vUv + d * uStep).rgb, vec3(0.0));
  if (!uFirst) return vec4(c, 1.0);
  c = min(c, vec3(12.0));
  float top = max(c.r, max(c.g, c.b));
  float over = clamp(top - 0.85, 0.0, 0.5);
  c *= max(over * over / 1.0, top - 1.1) / max(top, 1e-4);
  // One lonely bright pixel would flicker.
  return vec4(c, 1.0) / (1.0 + max(c.r, max(c.g, c.b)));
}
void main() {
  vec4 c = 4.0 * tap(vec2(0.0));
  c += tap(vec2(-1.0, -1.0)) + tap(vec2(1.0, -1.0)) + tap(vec2(-1.0, 1.0)) + tap(vec2(1.0, 1.0));
  c += 2.0 * (tap(vec2(-2.0, 0.0)) + tap(vec2(2.0, 0.0)) + tap(vec2(0.0, -2.0)) + tap(vec2(0.0, 2.0))) * 0.5;
  gl_FragColor = vec4(c.rgb / c.a, 1.0);
}`;

const GROW = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uSource;
uniform sampler2D uUnder;
uniform vec2 uStep;
void main() {
  vec3 c = vec3(0.0);
  for (int y = -1; y <= 1; y++)
    for (int x = -1; x <= 1; x++) c += texture2D(uSource, vUv + vec2(x, y) * uStep).rgb * (x == 0 ? 2.0 : 1.0) * (y == 0 ? 2.0 : 1.0) / 16.0;
  gl_FragColor = vec4(texture2D(uUnder, vUv).rgb + c * 0.85, 1.0);
}`;

const DEVELOP = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uSource;
uniform sampler2D uGlow;
uniform float uGlowing;
uniform vec2 uFrame;
uniform float uBars;
uniform float uLines;
uniform float uInk;
uniform float uFlash;
uniform float uDrawing;
uniform vec2 uCentre;
float chance(float n) { return fract(sin(n * 127.1 + uDrawing * 311.7) * 43758.5453); }
/** Strokes that point at the blow, redrawn twelve times a second, never over what they point at. */
float strokes(vec2 to, float amount) {
  float turn = atan(to.y, to.x) / 6.2831853 + 0.5, sum = 0.0;
  // How far the border of the picture is that way: the strokes come in from every side alike.
  vec2 size = vec2(uFrame.x / uFrame.y, 1.0), way = to / max(length(to), 1e-5);
  vec2 room = mix(uCentre * size, (1.0 - uCentre) * size, step(0.0, way)) / max(abs(way), 1e-4);
  float r = length(to) / min(room.x, room.y);
  for (int i = 0; i < 2; i++) {
    float many = i == 0 ? 110.0 : 230.0, cell = floor(turn * many), side = abs(fract(turn * many) - 0.5) * 2.0;
    float luck = chance(cell + float(i) * 500.0);
    // A stroke is a wedge: nothing at its tip, wide at the border of the picture.
    float tip = 0.62 + 0.32 * chance(cell + 77.0 + float(i) * 500.0);
    sum += step(1.0 - 0.38 * amount, luck) * smoothstep(0.0, 0.05, r - tip - side * 0.34);
  }
  return min(sum, 1.0);
}
// Khronos PBR Neutral: colours keep their hue, only what is over 0.76 is folded under white.
vec3 neutral(vec3 c) {
  float low = min(c.r, min(c.g, c.b));
  c -= low < 0.08 ? low - 6.25 * low * low : 0.04;
  float peak = max(c.r, max(c.g, c.b));
  if (peak < 0.76) return c;
  float folded = 1.0 - 0.0576 / (peak - 0.52);
  c *= folded / peak;
  return mix(c, vec3(folded), 1.0 - 1.0 / (0.15 * (peak - folded) + 1.0));
}
void main() {
  vec3 c = max(texture2D(uSource, vUv).rgb, vec3(0.0)) + texture2D(uGlow, vUv).rgb * uGlowing;
  vec2 q = (vUv - 0.5) * vec2(min(uFrame.x / uFrame.y, 1.6), 1.0);
  c *= 1.0 - 0.42 * smoothstep(0.30, 0.95, length(q));
  c = clamp(neutral(c), 0.0, 1.0);
  c = mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  // A little more contrast around the middle, shadows a touch cooler than the lights.
  c = mix(c, c * c * (3.0 - 2.0 * c), 0.16);
  float grey = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = mix(vec3(grey), c, 1.06);
  c += (1.0 - smoothstep(0.0, 0.45, grey)) * vec3(-0.004, 0.0, 0.008);
  vec2 to = (vUv - uCentre) * vec2(uFrame.x / uFrame.y, 1.0);
  if (uLines > 0.0) c = mix(c, vec3(0.93, 0.96, 1.0), 0.85 * min(1.0, uLines * 1.4) * strokes(to, uLines));
  if (uInk > 0.0) {
    // The frame of the blow, in two inks: what is lit is paper, the rest is black.
    float lit = smoothstep(0.30, 0.36, max(c.r, max(c.g, c.b)) + 0.25 * strokes(to, 1.0));
    c = mix(c, mix(vec3(0.012, 0.012, 0.03), vec3(0.93, 0.92, 0.88), lit), uInk);
  }
  c = mix(c, vec3(1.0, 0.97, 0.90), uFlash * smoothstep(-0.2, 0.9, uFlash + 0.5 - length(to)));
  c = abs(vUv.y - 0.5) > 0.5 - uBars ? vec3(0.0) : clamp(c, 0.0, 1.0);
  gl_FragColor = vec4(c, dot(c, vec3(0.299, 0.587, 0.114)));
}`;

/**
 * Outlines smoothed on the finished picture. The scene is already drawn with four samples a pixel, but half of a bright skin and half of a black
 * hair, mixed as light, is almost as bright as the skin: the steps come back. Here they are seen as the eye sees them. (Along the edge, as FXAA does.)
 */
const PRINT = /* glsl */ `
varying vec2 vUv;
uniform sampler2D uSource;
uniform vec2 uStep;
uniform float uSeed;
float bright(vec2 d) { return texture2D(uSource, vUv + d * uStep).a; }
void main() {
  vec4 here = texture2D(uSource, vUv);
  float a = bright(vec2(-1.0, 1.0)), b = bright(vec2(1.0, 1.0)), c = bright(vec2(-1.0, -1.0)), d = bright(vec2(1.0, -1.0));
  float n = bright(vec2(0.0, 1.0)), s = bright(vec2(0.0, -1.0)), w = bright(vec2(-1.0, 0.0)), e = bright(vec2(1.0, 0.0));
  float low = min(here.a, min(min(n, s), min(w, e))), high = max(here.a, max(max(n, s), max(w, e)));
  vec3 paper = here.rgb;
  if (high - low > max(0.035, high * 0.10)) {
    // Along the edge: across the slope of the brightness.
    vec2 along = vec2((c + d + 2.0 * s) - (a + b + 2.0 * n), (a + c + 2.0 * w) - (b + d + 2.0 * e));
    along /= max(min(abs(along.x), abs(along.y)), 0.02 + 0.03 * (a + b + c + d));
    along = clamp(along, -8.0, 8.0) * uStep;
    vec4 near = 0.5 * (texture2D(uSource, vUv - along / 6.0) + texture2D(uSource, vUv + along / 6.0));
    vec4 far = 0.5 * near + 0.25 * (texture2D(uSource, vUv - along * 0.5) + texture2D(uSource, vUv + along * 0.5));
    // Too far and something else is read.
    low = min(low, min(min(a, b), min(c, d)));
    high = max(high, max(max(a, b), max(c, d)));
    paper = far.a < low || far.a > high ? near.rgb : far.rgb;
    // One bright dot alone on an outline is taken down to what is around it.
    float around = (2.0 * (n + s + w + e) + a + b + c + d) / 12.0;
    float lone = clamp((here.a - around) / (high - low) * 1.6 - 0.5, 0.0, 1.0);
    vec3 beside = 0.25 * (texture2D(uSource, vUv + vec2(0.0, uStep.y)) + texture2D(uSource, vUv - vec2(0.0, uStep.y)) + texture2D(uSource, vUv + vec2(uStep.x, 0.0)) + texture2D(uSource, vUv - vec2(uStep.x, 0.0))).rgb;
    paper = mix(paper, beside, 0.7 * lone);
  }
  // Grain, which also hides the steps of the dark backdrop.
  float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy + uSeed * 5.588238, vec2(0.06711056, 0.00583715))));
  gl_FragColor = vec4(paper + (grain - 0.5) * 0.014 * step(0.001, here.a), 1.0);
}`;

/** What the director asks of the picture. */
export interface FilmPrint {
  /** 0-1: the black bars of a wide screen. */
  bars: number;
  /** 0-1: strokes towards `centre` (0-1 across and up the picture). */
  lines: number;
  /** 0-1: the picture in two inks. */
  ink: number;
  /** 0-1: the light of the end of a making burns the picture. */
  flash?: number;
  /** Number of the drawing: the strokes change with it. */
  drawing: number;
  centre: Vector2;
}
/** Shape of a wide film, and how much of a tall screen its bars may take. */
const WIDE = 2.2;
const MOST_BAR = 0.085;

type Uniforms = Record<string, IUniform>;

export class ChibiCinema {
  private readonly full = new WebGLRenderTarget(1, 1, { type: HalfFloatType, samples: 4 });
  private readonly normals = new WebGLRenderTarget(1, 1, { minFilter: NearestFilter, magFilter: NearestFilter });
  private readonly hollow = [0, 1].map(() => new WebGLRenderTarget(1, 1, { format: RGFormat, type: HalfFloatType, minFilter: NearestFilter, magFilter: NearestFilter, depthBuffer: false }));
  private readonly spill = Array.from({ length: SPILLS * 2 - 1 }, () => new WebGLRenderTarget(1, 1, { type: HalfFloatType, depthBuffer: false, minFilter: LinearFilter }));
  private readonly paper = new WebGLRenderTarget(1, 1, { depthBuffer: false });
  private readonly bodies: MeshNormalMaterial;
  private readonly sheet = new Mesh(new BufferGeometry());
  private readonly dark = new Scene();
  private readonly eye = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly hollows: ShaderMaterial;
  private readonly smooth: ShaderMaterial;
  private readonly shrink: ShaderMaterial;
  private readonly grow: ShaderMaterial;
  private readonly develop: ShaderMaterial;
  private readonly last: ShaderMaterial;
  private readonly clear = new Color();
  private seed = 0;

  constructor(
    private readonly renderer: WebGLRenderer,
    private readonly look: CinemaUniforms,
  ) {
    this.bodies = hideUnmade(new MeshNormalMaterial(), look);
    this.normals.depthTexture = new DepthTexture(1, 1, UnsignedIntType);
    const depth = { value: this.normals.depthTexture };
    const pass = (fragmentShader: string, uniforms: Uniforms): ShaderMaterial =>
      new ShaderMaterial({ vertexShader: COVER, fragmentShader, uniforms, blending: NoBlending, depthTest: false, depthWrite: false, toneMapped: false });
    this.hollows = pass(HOLLOWS, {
      uDepth: depth,
      uNormal: { value: this.normals.texture },
      uProjection: { value: new Matrix4() },
      uUnproject: { value: new Matrix4() },
      uFrame: { value: new Vector2() },
      uReach: { value: 1 },
    });
    this.smooth = pass(SMOOTH, { uSource: { value: null }, uStep: { value: new Vector2() } });
    this.shrink = pass(SHRINK, { uSource: { value: null }, uStep: { value: new Vector2() }, uFirst: { value: false } });
    this.grow = pass(GROW, { uSource: { value: null }, uUnder: { value: null }, uStep: { value: new Vector2() } });
    this.develop = pass(DEVELOP, { uSource: { value: this.full.texture }, uGlow: { value: null }, uGlowing: { value: GLOW }, uFrame: { value: new Vector2() }, uBars: { value: 0 }, uLines: { value: 0 }, uInk: { value: 0 }, uFlash: { value: 0 }, uDrawing: { value: 0 }, uCentre: { value: new Vector2(0.5, 0.5) } });
    this.last = pass(PRINT, { uSource: { value: this.paper.texture }, uStep: { value: new Vector2() }, uSeed: { value: 0 } });
    const geometry = this.sheet.geometry;
    geometry.setAttribute('position', new Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    geometry.setAttribute('uv', new Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
    this.sheet.frustumCulled = false;
    this.dark.add(this.sheet);
  }

  /** Size of the picture in pixels of the screen. The hollows are read at one pixel for two on a dense screen. */
  setSize(width: number, height: number, density: number): void {
    const w = Math.max(1, Math.round(width * density));
    const h = Math.max(1, Math.round(height * density));
    const share = density > 1.25 ? 0.5 : 1;
    this.full.setSize(w, h);
    this.paper.setSize(w, h);
    (this.last.uniforms.uStep!.value as Vector2).set(1 / w, 1 / h);
    const [hw, hh] = [Math.max(1, Math.round(w * share)), Math.max(1, Math.round(h * share))] as const;
    this.normals.setSize(hw, hh);
    for (const target of this.hollow) target.setSize(hw, hh);
    this.spill.forEach((target, i) => {
      const step = 2 ** ((i < SPILLS ? i : i - SPILLS) + 1);
      target.setSize(Math.max(1, Math.round(w / step)), Math.max(1, Math.round(h / step)));
    });
    this.look.uFrame.value.set(w, h);
    (this.develop.uniforms.uFrame!.value as Vector2).set(w, h);
    (this.hollows.uniforms.uFrame!.value as Vector2).set(hw, hh);
    this.look.uHollowStep.value.set(1 / hw, 1 / hh);
  }

  /** For the next pictures. */
  print({ bars, lines, ink, drawing, centre, flash = 0 }: FilmPrint): void {
    const told = this.develop.uniforms;
    const { x, y } = told.uFrame!.value as Vector2;
    told.uBars!.value = bars * Math.min(MOST_BAR, Math.max(0.03, (1 - x / y / WIDE) / 2));
    told.uLines!.value = lines;
    told.uInk!.value = ink;
    told.uFlash!.value = flash;
    told.uDrawing!.value = drawing % 64;
    (told.uCentre!.value as Vector2).copy(centre);
  }

  /** 0-1: the light of the end of a making, for the next picture. */
  flash(k: number): void {
    this.develop.uniforms.uFlash!.value = k;
  }

  private run(material: ShaderMaterial, target: WebGLRenderTarget | null): void {
    this.sheet.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.dark, this.eye);
  }

  /** `reach`: how far a hollow is looked for, in units of the scene. */
  render(scene: Scene, camera: PerspectiveCamera, reach: number): void {
    const { renderer, normals, hollow, spill, full } = this;
    const { background, environment } = scene;
    const shadows = renderer.shadowMap.autoUpdate;
    renderer.getClearColor(this.clear);
    const alpha = renderer.getClearAlpha();

    // 1. The bodies alone.
    const layers = camera.layers.mask;
    camera.layers.set(BODY_LAYER);
    scene.overrideMaterial = this.bodies;
    scene.background = scene.environment = null;
    renderer.shadowMap.autoUpdate = false;
    renderer.setClearColor(0x8080ff, 1);
    renderer.setRenderTarget(normals);
    renderer.render(scene, camera);
    camera.layers.mask = layers;
    scene.overrideMaterial = null;
    scene.background = background;
    scene.environment = environment;
    renderer.setClearColor(this.clear, alpha);

    const told = this.hollows.uniforms;
    (told.uProjection!.value as Matrix4).copy(camera.projectionMatrix);
    (told.uUnproject!.value as Matrix4).copy(camera.projectionMatrixInverse);
    told.uReach!.value = reach;
    this.run(this.hollows, hollow[0]!);
    for (const [from, x, y] of [[0, 1 / normals.width, 0], [1, 0, 1 / normals.height]] as const) {
      this.smooth.uniforms.uSource!.value = hollow[from]!.texture;
      (this.smooth.uniforms.uStep!.value as Vector2).set(x, y);
      this.run(this.smooth, hollow[1 - from]!);
    }
    this.look.uHollow.value = hollow[0]!.texture;

    // 2. The scene.
    renderer.shadowMap.autoUpdate = shadows;
    renderer.setRenderTarget(full);
    renderer.render(scene, camera);
    renderer.shadowMap.autoUpdate = false;

    // 3. The glow: down by halves, up again, each size added to the next.
    let source: Texture = full.texture;
    let [w, h] = [full.width, full.height];
    for (let i = 0; i < SPILLS; i++) {
      this.shrink.uniforms.uSource!.value = source;
      this.shrink.uniforms.uFirst!.value = i === 0;
      (this.shrink.uniforms.uStep!.value as Vector2).set(1 / w, 1 / h);
      this.run(this.shrink, spill[i]!);
      ({ texture: source, width: w, height: h } = spill[i]!);
    }
    for (let i = SPILLS - 2; i >= 0; i--) {
      this.grow.uniforms.uSource!.value = source;
      this.grow.uniforms.uUnder!.value = spill[i]!.texture;
      (this.grow.uniforms.uStep!.value as Vector2).set(1 / w, 1 / h);
      this.run(this.grow, spill[SPILLS + i]!);
      ({ texture: source, width: w, height: h } = spill[SPILLS + i]!);
    }

    // 4. The photograph.
    this.develop.uniforms.uGlow!.value = source;
    this.run(this.develop, this.paper);
    this.last.uniforms.uSeed!.value = this.seed = (this.seed + 1) % 64;
    this.run(this.last, null);
    renderer.shadowMap.autoUpdate = shadows;
  }

  dispose(): void {
    for (const target of [this.full, this.paper, this.normals, ...this.hollow, ...this.spill]) target.dispose();
    this.normals.depthTexture?.dispose();
    for (const material of [this.hollows, this.smooth, this.shrink, this.grow, this.develop, this.last, this.bodies]) material.dispose();
    this.sheet.geometry.dispose();
    this.look.uHollow.value = null;
  }
}
