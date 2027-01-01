/**
 * The place around a chibi: a file made by the skill `chibi-decor`. What is far is one picture on the inside of a ball, what is near is
 * real, and the light of both is already in their colours: nothing here is lit, so a phone draws it for the price of a picture. What stands between the eye and the figure opens.
 */
import {
  AdditiveBlending,
  BufferGeometry,
  Color,
  Float32BufferAttribute,
  Group,
  Points,
  Quaternion,
  ShaderMaterial,
  Vector3,
  type Material,
  type Mesh,
  type MeshBasicMaterial,
  type Object3D,
  type Texture,
} from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

type Rgb = [number, number, number];

/** What hangs in the air of a place. */
export interface SetDrift {
  kind: 'rise' | 'fall' | 'hang' | 'blow';
  colour: Rgb;
  count: number;
  /** Heights of the figure in a second. */
  speed: number;
  size: number;
  sway: number;
  light: number;
}

export interface SetTold {
  name: string;
  haze: Rgb;
  /** Colour of its floor, as light. */
  ground: Rgb | null;
  lamps: Partial<Record<'key' | 'rim' | 'back', Rgb>>;
  drift: SetDrift | null;
}

const KINDS: readonly SetDrift['kind'][] = ['rise', 'fall', 'hang', 'blow'];
/** The floor of the pictures is this far away at most, in heights: the camera must see that far. */
export const SET_REACH = 95;
/** How much of its light a place keeps when a power takes the studio's. */
const DARKEST = 0.34;
const MOST_DRIFT = 200;

const isRgb = (v: unknown): v is Rgb => Array.isArray(v) && v.length === 3 && v.every((n) => typeof n === 'number' && Number.isFinite(n) && n >= 0 && n <= 1);
const number = (v: unknown, low: number, high: number): number | null => (typeof v === 'number' && Number.isFinite(v) ? Math.min(high, Math.max(low, v)) : null);

/** The marks of a set in the extras of its scene; null when the file is not one. */
export function readSet(extras: unknown): SetTold | null {
  const told = (extras as { set?: Record<string, unknown> } | null | undefined)?.set;
  if (!told || typeof told.name !== 'string' || !isRgb(told.haze)) return null;
  const lamps: SetTold['lamps'] = {};
  for (const lamp of ['key', 'rim', 'back'] as const) {
    const colour = (told.lamps as Record<string, unknown> | undefined)?.[lamp];
    if (isRgb(colour)) lamps[lamp] = colour;
  }
  const d = told.drift as Record<string, unknown> | null | undefined;
  let drift: SetDrift | null = null;
  if (d && KINDS.includes(d.kind as SetDrift['kind']) && isRgb(d.colour)) {
    drift = {
      kind: d.kind as SetDrift['kind'],
      colour: d.colour,
      count: Math.round(number(d.count, 0, MOST_DRIFT) ?? 0),
      speed: number(d.speed, 0, 6) ?? 0,
      size: number(d.size, 0, 0.2) ?? 0.01,
      sway: number(d.sway, 0, 2) ?? 0,
      light: number(d.light, 0, 4) ?? 1,
    };
  }
  return { name: told.name, haze: told.haze, ground: isRgb(told.ground) ? told.ground : null, lamps, drift };
}

/** Where a piece that goes up and down is, in heights. */
export function floatAt(high: number, seconds: number, t: number, phase: number): number {
  return high * Math.sin((t / seconds) * Math.PI * 2 + phase);
}

/** How far in front of the figure (towards the eye) pieces begin and end to open, in heights. */
const OPEN = 'vec2(0.75, 1.35)';

interface Shared {
  uDim: { value: number };
  uGlow: { value: number };
  uSize: { value: number };
}

/** A lit picture has lamps brighter than white: they are given back here, for the glow of the cinema mode. The figure is at the origin of the stage. */
function teach(material: MeshBasicMaterial, shared: Shared, opens: boolean, beam: boolean): void {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, shared);
    if (opens || beam) {
      shader.vertexShader = `varying vec3 vPlace;\n${shader.vertexShader}`.replace('#include <project_vertex>', '#include <project_vertex>\nvPlace = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    }
    shader.fragmentShader = `${opens || beam ? 'varying vec3 vPlace;\nuniform float uSize;\n' : ''}uniform float uDim;\nuniform float uGlow;\n${shader.fragmentShader}`.replace(
      '#include <opaque_fragment>',
      /* glsl */ `
      ${
        opens
          ? `vec2 way = cameraPosition.xz / max(length(cameraPosition.xz), 1e-4);
      float shut = smoothstep(${OPEN}.x, ${OPEN}.y, dot(vPlace.xz, way) / uSize) * step(0.05 * uSize, vPlace.y);
      if (shut > fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 0.98 + 0.01) discard;`
          : ''
      }
      float top = max(outgoingLight.r, max(outgoingLight.g, outgoingLight.b));
      ${
        beam
          ? `// A ray is a volume: thin where the eye only grazes it.
      float across = abs(dot(normalize(cross(dFdx(vPlace), dFdy(vPlace))), normalize(cameraPosition - vPlace)));
      diffuseColor.a *= smoothstep(0.0, 0.9, across) * uDim;`
          : 'outgoingLight *= (1.0 + uGlow * smoothstep(0.62, 1.0, top)) * mix(uDim, 1.0, 0.45 * smoothstep(0.55, 1.0, top));'
      }
      #include <opaque_fragment>`,
    );
  };
  material.customProgramCacheKey = () => `chibi-set-${opens}-${beam}`;
}

const DRIFT_VERTEX = /* glsl */ `
attribute vec4 seed;
uniform float uTime, uKind, uSpeed, uGrain, uSway, uSize, uPixels, uStretch;
varying float vShow;
void main() {
  vec3 room = vec3(9.0, 3.6, 9.0);
  float t = uTime * uSpeed * (0.7 + 0.6 * seed.w);
  vec3 way = uKind < 0.5 ? vec3(0.0, 1.0, 0.0) : uKind < 1.5 ? vec3(0.0, -1.0, 0.0) : uKind < 2.5 ? vec3(0.0, 0.25, 0.0) : vec3(1.0, 0.06, 0.12);
  vec3 p = mod(seed.xyz * room + way * t, room);
  float edge = min(min(p.x, room.x - p.x), min(p.z, room.z - p.z));
  float high = p.y / room.y;
  vShow = smoothstep(0.0, 0.8, edge) * smoothstep(0.0, 0.12, high) * smoothstep(1.0, 0.75, high);
  p -= vec3(room.x * 0.5, 0.0, room.z * 0.5);
  float a = uTime * (0.5 + seed.w) + seed.x * 40.0;
  p += uSway * 0.4 * vec3(sin(a), 0.35 * sin(a * 0.7 + 2.0), cos(a * 0.8 + 1.0));
  // Fireflies and sparks do not shine all the time.
  vShow *= uStretch > 1.5 ? 0.6 : 0.55 + 0.45 * sin(uTime * (1.0 + 2.0 * seed.w) + seed.y * 30.0);
  vec4 eye = modelViewMatrix * vec4(p, 1.0);
  // What touches the lens would be a ball of light.
  vShow *= smoothstep(1.2, 2.4, -eye.z / uSize);
  gl_Position = projectionMatrix * eye;
  gl_PointSize = min(64.0, uGrain * uStretch * (0.6 + 0.9 * seed.w) * uSize * projectionMatrix[1][1] * uPixels / -eye.z);
}`;

const DRIFT_FRAGMENT = /* glsl */ `
uniform vec3 uColour;
uniform float uStretch, uDim;
varying float vShow;
void main() {
  vec2 q = (gl_PointCoord - 0.5) * 2.0 * vec2(uStretch, 1.0);
  float r = dot(q, q);
  if (r > 1.0) discard;
  gl_FragColor = vec4(uColour * vShow * (1.0 - r) * (1.0 - r) * 1.4 * mix(uDim, 1.0, 0.6), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/** The same dots every time: a film is the same twice. */
function driftPoints(drift: SetDrift, uniforms: ShaderMaterial['uniforms']): Points {
  const geometry = new BufferGeometry();
  const seeds = new Float32Array(drift.count * 4);
  for (let i = 0; i < seeds.length; i++) seeds[i] = (((i + 1) * 0.6180339887 + ((i % 4) + 1) * 0.7548776662 * (i >> 2)) * 7.13) % 1;
  geometry.setAttribute('position', new Float32BufferAttribute(new Float32Array(drift.count * 3), 3));
  geometry.setAttribute('seed', new Float32BufferAttribute(seeds, 4));
  const material = new ShaderMaterial({ vertexShader: DRIFT_VERTEX, fragmentShader: DRIFT_FRAGMENT, uniforms, blending: AdditiveBlending, transparent: true, depthWrite: false });
  const points = new Points(geometry, material);
  points.frustumCulled = false;
  points.renderOrder = 3;
  return points;
}

interface Alive {
  node: Object3D;
  home: number;
  turned: Quaternion;
  float: readonly [number, number] | null;
  spin: { turns: number; axis: Vector3 } | null;
}

const pair = (v: unknown): readonly [number, number] | null => (Array.isArray(v) && v.length === 2 && v.every((n) => Number.isFinite(n)) && (v[1] as number) > 0 ? [v[0] as number, v[1] as number] : null);

export class ChibiSet {
  readonly group = new Group();
  private readonly alive: Alive[] = [];
  private readonly shared: Shared = { uDim: { value: 1 }, uGlow: { value: 0.35 }, uSize: { value: 1 } };
  private readonly air: ShaderMaterial['uniforms'] | null = null;
  private time = 0;

  private constructor(
    root: Object3D,
    readonly told: SetTold,
  ) {
    this.group.add(root);
    root.traverse((node) => {
      const { float, spin } = node.userData as Record<string, unknown>;
      const up = pair(float);
      const turn = Array.isArray(spin) && spin.length === 4 && spin.every((n) => Number.isFinite(n)) ? (spin as number[]) : null;
      if (up || turn) {
        const axis = turn ? new Vector3(turn[1], turn[2], turn[3]).normalize() : null;
        this.alive.push({ node, home: node.position.y, turned: node.quaternion.clone(), float: up, spin: turn && axis ? { turns: turn[0]!, axis } : null });
      }
      const mesh = node as Mesh;
      if (!mesh.isMesh) return;
      const material = mesh.material as MeshBasicMaterial;
      mesh.renderOrder = material.name === 'floor' ? -2 : material.name === 'beam' ? 2 : 0;
      if (material.name === 'beam') Object.assign(material, { blending: AdditiveBlending, depthWrite: false });
      // Seen through and seen from both sides, they would be drawn twice: a ray adds its light in any order, and the floor hides itself.
      if (material.name === 'beam' || material.name === 'floor') material.forceSinglePass = true;
      if (material.name === 'sky') mesh.frustumCulled = false;
      if (material.name === 'floor') {
        // It hides what is under it, though its edge melts into the picture.
        material.depthWrite = true;
        if (material.map) material.map.anisotropy = 8;
      }
      teach(material, this.shared, material.name === 'set', material.name === 'beam');
    });
    if (told.drift && told.drift.count > 0) {
      const { kind, colour, speed, size, sway, light } = told.drift;
      const rain = kind === 'fall' && speed > 1;
      this.air = {
        uTime: { value: 0 },
        uKind: { value: KINDS.indexOf(kind) },
        uSpeed: { value: speed },
        uGrain: { value: size },
        uSway: { value: rain ? 0 : sway },
        uSize: this.shared.uSize,
        uPixels: { value: 1 },
        uStretch: { value: rain ? 14 : 1 },
        uColour: { value: new Color(...colour).multiplyScalar(light) },
        uDim: this.shared.uDim,
      };
      this.group.add(driftPoints(told.drift, this.air));
    }
  }

  static async load(url: string, loader: GLTFLoader): Promise<ChibiSet | null> {
    try {
      const { scene } = await loader.loadAsync(url);
      const told = readSet(scene.userData);
      return told ? new ChibiSet(scene, told) : null;
    } catch {
      return null;
    }
  }

  /** A place is measured in heights of the figure that stands in it. */
  fit(height: number): void {
    this.group.scale.setScalar(height);
    this.shared.uSize.value = height;
  }

  /** `pixels`: half the height of the picture, in points of the screen. */
  sharpen(pixels: number): void {
    if (this.air) this.air.uPixels!.value = pixels;
  }

  /** The cinema mode lets lamps be brighter than white. */
  film(on: boolean): void {
    this.shared.uGlow.value = on ? 0.8 : 0.35;
  }

  dim(dark: number): void {
    this.shared.uDim.value = 1 - (1 - DARKEST) * dark;
  }

  update(seconds: number): void {
    this.time += seconds;
    const turn = new Quaternion();
    this.alive.forEach(({ node, home, turned, float, spin }, i) => {
      if (float) node.position.y = home + floatAt(float[0], float[1], this.time, i * 1.7);
      if (spin) node.quaternion.copy(turned).premultiply(turn.setFromAxisAngle(spin.axis, this.time * spin.turns * Math.PI * 2));
    });
    if (this.air) this.air.uTime!.value = this.time;
  }

  dispose(): void {
    this.group.removeFromParent();
    this.group.traverse((node) => {
      const mesh = node as Mesh;
      if (!mesh.geometry) return;
      mesh.geometry.dispose();
      const material = mesh.material as Material & { map?: Texture | null };
      material.map?.dispose();
      material.dispose();
    });
  }
}
