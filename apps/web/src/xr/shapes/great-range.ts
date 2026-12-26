/**
 * The mountains of an open-air world: a ring of real ranges far behind the land (foothills, spurs, valleys, crests), and
 * the matter of every mountain: rock in beds, scree, woods up to the tree line, meadows, snow where it can lie. The shape is a height
 * field; everything finer is drawn by the shader in the light of the hour, and the air (`air.ts`) lies over it with the distance.
 */
import { BufferGeometry, Color, Float32BufferAttribute, ShaderMaterial } from 'three';
import { AIR, AIR_GLSL, airUniforms } from '../lighting/air';

export interface RangeLook {
  /** Height of the highest crests, in the units of the ring. */
  readonly height: number;
  /** 0 = soft downs or dunes, 1 = sharp alps. */
  readonly sharp: number;
  readonly inner: number;
  readonly outer: number;
}

/** Columns and rings of the ring of mountains. */
export const RANGE_GRID = { full: [720, 84], low: [180, 24] } as const;

function cell(i: number, j: number, seed: number): number {
  let h = Math.imul(i, 374761393) ^ Math.imul(j, 668265263) ^ Math.imul(seed, 1442695041);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
function noise(x: number, z: number, seed: number): number {
  const i = Math.floor(x), j = Math.floor(z), fx = x - i, fz = z - j;
  const u = fx * fx * fx * (fx * (fx * 6 - 15) + 10), w = fz * fz * fz * (fz * (fz * 6 - 15) + 10);
  const a = cell(i, j, seed), b = cell(i + 1, j, seed), c = cell(i, j + 1, seed), d = cell(i + 1, j + 1, seed);
  return a + (b - a) * u + (c - a) * w + (a - b - c + d) * u * w;
}
const ease = (a: number, b: number, x: number): number => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** Height of the range at a point of the plane. Pure. */
export function rangeHeight(x: number, z: number, look: RangeLook, seed: number): number {
  const t = (Math.hypot(x, z) - look.inner) / (look.outer - look.inner);
  if (t <= 0) return 0;
  const bx = x + (noise(x / 21, z / 21, seed + 1) - 0.5) * 17, bz = z + (noise(x / 21 + 9, z / 21, seed + 2) - 0.5) * 17;
  // Where the great masses stand: between them the eye runs on to the sky.
  const mass = ease(0.28, 0.72, noise(x / 66 + 3, z / 66, seed + 3) * 0.7 + noise(x / 33, z / 33 + 5, seed + 4) * 0.3);
  let sum = 0, weight = 1, amp = 0.6, f = 1 / 46;
  for (let o = 0; o < 6; o += 1) {
    const n = noise(bx * f, bz * f, seed + 10 + o);
    const fold = (1 - Math.abs(n * 2 - 1)) ** (1 + look.sharp); // a crest where the noise folds
    sum += (fold * look.sharp + n * (1 - look.sharp)) * amp * weight;
    weight = Math.min(1, 0.25 + fold * 1.25); // the fine ridges live on the crests, valleys stay smooth
    amp *= 0.42;
    f *= 2.13;
  }
  const foot = ease(0, 0.3, t) * 0.2, high = ease(0.22, 0.72, t) * (1 - 0.35 * ease(0.86, 1, t));
  return look.height * (foot * (0.35 + sum * 0.9) + high * (0.18 + 0.82 * mass) * sum * 0.95) * ease(0, 0.06, t);
}

/** Rock falls until no slope is steeper than `steep`: needles and organ pipes become walls with scree at their feet. */
function settle(h: Float32Array, columns: number, rings: number, radius: (k: number) => number, steep: number): void {
  for (let pass = 0; pass < 24; pass += 1) {
    for (let k = 1; k <= rings; k += 1) {
      const out = (radius(k) - radius(k - 1)) * steep, round = ((radius(k) * Math.PI * 2) / columns) * steep, diagonal = Math.hypot(out, round);
      for (let i = 0; i < columns; i += 1) {
        const a = k * columns + i, j = (i + 1) % columns;
        for (const [b, most] of [[k * columns + j, round], [a - columns, out], [(k - 1) * columns + j, diagonal]] as const) {
          const d = h[a]! - h[b]!, over = Math.abs(d) - most;
          if (over <= 0) continue;
          h[a]! -= Math.sign(d) * over * 0.4;
          h[b]! += Math.sign(d) * over * 0.4;
        }
      }
    }
  }
}

/** The ring, with its normals and `aHollow` (0 in a gully, 1 on a crest: the light of the sky it gets). */
export function rangeGeometry(seed: number, look: RangeLook, low = false): BufferGeometry {
  const [columns, rings] = low ? RANGE_GRID.low : RANGE_GRID.full;
  const heights = new Float32Array(columns * (rings + 1)), positions: number[] = [], normals: number[] = [], hollow: number[] = [], index: number[] = [];
  const radius = (k: number): number => look.inner + (look.outer - look.inner) * (k / rings) ** 1.15;
  for (let k = 0; k <= rings; k += 1) for (let i = 0; i < columns; i += 1) {
    const a = (i / columns) * Math.PI * 2;
    heights[k * columns + i] = rangeHeight(Math.cos(a) * radius(k), Math.sin(a) * radius(k), look, seed);
  }
  settle(heights, columns, rings, radius, look.sharp > 0.5 ? 1.15 : 0.7);
  const at = (k: number, i: number): number => heights[Math.max(0, Math.min(rings, k)) * columns + ((i + columns) % columns)]!;
  for (let k = 0; k <= rings; k += 1) {
    const r = radius(k), dr = radius(Math.min(rings, k + 1)) - radius(Math.max(0, k - 1)), da = (r * Math.PI * 4) / columns;
    for (let i = 0; i < columns; i += 1) {
      const a = (i / columns) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), y = at(k, i);
      const out = (at(k + 1, i) - at(k - 1, i)) / dr, round = (at(k, i + 1) - at(k, i - 1)) / da;
      const nx = -(out * c - round * s), nz = -(out * s + round * c), long = Math.hypot(nx, 1, nz);
      positions.push(c * r, y - (y <= 0 ? 0.05 : 0), s * r);
      normals.push(nx / long, 1 / long, nz / long);
      const round4 = (at(k + 3, i) + at(k - 3, i) + at(k, i + 4) + at(k, i - 4)) / 4;
      hollow.push(Math.min(1, Math.max(0, 0.6 + ((y - round4) / look.height) * 7)));
      if (k < rings) {
        const j = (i + 1) % columns, p = k * columns;
        index.push(p + i, p + j, p + columns + i, p + j, p + columns + j, p + columns + i);
      }
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new Float32BufferAttribute(normals, 3));
  geometry.setAttribute('aHollow', new Float32BufferAttribute(hollow, 1));
  geometry.setIndex(index);
  return geometry;
}

export interface MountainPaint {
  readonly forest: string;
  readonly meadow: string;
  readonly rock: string;
  /** Height (units of the mesh) of the tree line and of the snow line; far above the crests for none. */
  readonly trees: number;
  readonly snow: number;
  /** How many metres of a real mountain one unit of the mesh stands for: the size of its beds, trees and stones. */
  readonly metres: number;
  /** Distance (world metres) at which the air has taken two thirds of the colour. */
  readonly air: number;
  /** How much steeper than usual the ground stays green (0 by default): a wet island keeps its woods on slopes where an alp is bare. */
  readonly cliff?: number;
  /** Colour of the flat ground at its foot (height 0): the wood ends in clearings there, not along a line. */
  readonly foot?: string;
}

const VERTEX = /* glsl */ `
attribute float aHollow;
varying vec3 vAt, vN, vWorld;
varying float vHollow;
#include <common>
#include <logdepthbuf_pars_vertex>
void main() {
  vAt = position; vHollow = aHollow; vN = normalize(mat3(modelMatrix) * normal);
  vec4 w = modelMatrix * vec4(position, 1.0); vWorld = w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
  #include <logdepthbuf_vertex>
}`;

const FRAGMENT = /* glsl */ `
${AIR_GLSL}
#include <logdepthbuf_pars_fragment>
uniform vec3 uForest, uMeadow, uRock, uFoot, uLightSun, uLightSky, uLightGround;
uniform float uTrees, uSnow, uMetres, uFar, uCliff, uHasFoot;
varying vec3 vAt, vN, vWorld;
varying float vHollow;
float mh(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float mn(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(mh(i), mh(i + vec3(1,0,0)), f.x), mix(mh(i + vec3(0,1,0)), mh(i + vec3(1,1,0)), f.x), f.y), mix(mix(mh(i + vec3(0,0,1)), mh(i + vec3(1,0,1)), f.x), mix(mh(i + vec3(0,1,1)), mh(i + vec3(1,1,1)), f.x), f.y), f.z) - 0.5; }
// noise in grains of so many metres, gone before it is finer than a pixel
float mo(vec3 m, float grain) { vec3 q = m / grain; float w = length(fwidth(q)); return w > 1.1 ? 0.0 : mn(q) * (1.0 - smoothstep(0.35, 1.0, w)); }
// Crowns of trees seen from above, that many metres (size) apart: height of the leaves (0 between two trees), which way they face, and a number of the tree.
vec4 crown(vec2 p, float size) { vec2 q = p / size, i = floor(q), f = q - i; vec4 best = vec4(0.0);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 g = vec2(float(x), float(y)); vec3 k = vec3(i + g, size);
    vec2 d = f - g - 0.5 - 0.42 * (vec2(mh(k), mh(k + 7.7)) * 2.0 - 1.0); float r = 0.62 + 0.3 * mh(k + 3.3); float t = 1.0 - dot(d, d) / (r * r);
    if (t > 0.0) { float h = sqrt(t) * (0.75 + 0.5 * mh(k + 5.1)); if (h > best.x) best = vec4(h, d / r, mh(k + 9.1)); } }
  return best; }
void main() {
  #include <logdepthbuf_fragment>
  vec3 m = vAt * uMetres;
  float a = mo(m, 420.0), b = mo(m, 130.0), c = mo(m, 42.0), e = mo(m, 14.0);
  float rough = a * 0.5 + b * 0.8 + c * 0.55 + e * 0.35;
  vec3 n = normalize(vN);
  float steep = max(0.0, 1.0 - n.y - uCliff);
  float cliff = smoothstep(0.24, 0.52, steep + rough * 0.22);
  // stones and gullies bend the light
  n = normalize(n + (vec3(mo(m + 31.0, 90.0), 0.0, mo(m + 77.0, 90.0)) * 0.55 + vec3(mo(m + 13.0, 26.0), 0.0, mo(m + 57.0, 26.0)) * 0.5) * mix(0.55, 1.5, cliff));
  // near the eye: stones, cracks and ledges
  float f0 = mo(m, 4.2), f1 = mo(m + 9.0, 1.5), f2 = mo(m + 21.0, 0.5);
  float crack = 1.0 - smoothstep(0.0, 0.07, abs(mo(m * vec3(1.0, 0.45, 1.0) + 40.0, 7.0))) * 1.0;
  crack *= 1.0 - smoothstep(0.25, 0.8, length(fwidth(m / 7.0)));
  float line = vAt.y + rough * uTrees * 0.45;
  // rock in beds, darker in its cracks, paler where it has fallen
  float bed = sin((vAt.y * uMetres + a * 160.0 + b * 60.0) * 0.085) * 0.5 + 0.5;
  vec3 rock = uRock * (0.78 + 0.34 * bed + 0.5 * c + 0.4 * e + 0.55 * f0 + 0.5 * f1 + 0.4 * f2) * (1.0 - 0.45 * crack) * mix(vec3(1.0), vec3(1.08, 1.0, 0.9), a + 0.5);
  vec3 scree = uRock * 1.18 * (0.95 + 0.4 * e);
  vec3 grass = uMeadow * (1.0 + 0.7 * b + 0.5 * c + 0.4 * f0 + 0.7 * f1 + 0.8 * f2) * mix(vec3(1.0), vec3(1.25, 1.05, 0.7), clamp(a + 0.4, 0.0, 1.0));
  float crowns = mo(m, 9.0) * 1.1 + mo(m, 21.0) * 0.8;
  vec3 wood = uForest * (1.0 + 1.5 * crowns + 0.7 * a + 0.5 * b);
  float woods = smoothstep(uTrees * 1.05, uTrees * 0.72, line) * smoothstep(-0.05, 0.13, a * 0.6 + b * 0.7 + 0.16 + (0.35 - steep) * 0.3) * (1.0 - smoothstep(0.42, 0.6, steep));
  // the same wood from close by: crowns, bushes between them, the dark under the leaves
  float close = 1.0 - smoothstep(0.12, 0.4, length(fwidth(m.xz)) / 8.0);
  if (close > 0.0 && woods + smoothstep(0.0, 0.3, woods) > 0.02) {
    vec4 tall = crown(m.xz + 1.4 * vec2(f0, f1), 8.0), low = crown(m.xz + 0.6 * vec2(f1, f2) + 91.0, 2.6);
    bool up = tall.x > 0.32 + 0.35 * low.x;
    vec4 k = up ? tall : low;
    float leaf = (up ? 0.42 : 0.2) + 0.75 * k.x;
    vec3 tone = mix(vec3(0.74, 0.86, 0.82), vec3(1.42, 1.16, 0.70), k.w);
    vec3 leaves = uForest * tone * leaf * (1.0 + 0.9 * f1 + 1.1 * f2 + 0.6 * a + 0.4 * b) * 1.15;
    leaves = mix(vec3(dot(leaves, vec3(0.3, 0.6, 0.1))), leaves, 0.74) * vec3(1.06, 0.97, 0.96);
    wood = mix(wood, leaves, close);
    n = normalize(mix(n, normalize(n + vec3(k.y, 0.25, k.z) * 1.1 + vec3(f1, 0.0, f2) * 0.7), close * woods));
  }
  n = normalize(n + vec3(f0, f1 * 0.4, mo(m + 63.0, 4.2)) * mix(0.35, 1.2, cliff) + vec3(f1, f2 * 0.4, mo(m + 87.0, 1.5)) * 0.6 * mix(0.5, 1.2, cliff));
  vec3 land = mix(grass, scree, smoothstep(uTrees * 0.8, uTrees * 1.7, line) * 0.8);
  land = mix(land, wood, woods);
  land = mix(land, rock, cliff * (1.0 - 0.75 * woods));
  if (uHasFoot > 0.5) {
    float edge = 1.0 - smoothstep(0.015, 0.05, vAt.y + (b * 0.8 + c * 0.8 + e * 0.5) * 0.24 - 0.05);
    land = mix(land, uFoot * (1.0 + 0.35 * f1 + 0.5 * f2 + 0.3 * c), edge);
    n = normalize(mix(n, normalize(vN), edge * 0.8));
  }
  float snow = smoothstep(uSnow * 0.86, uSnow * 1.14, vAt.y + rough * uSnow * 0.5) * (1.0 - smoothstep(0.42, 0.66, steep + rough * 0.18));
  land = mix(land, vec3(0.86, 0.9, 0.96) * (0.95 + 0.12 * c), snow);
  float sun = max(dot(n, uAirSun), 0.0) * smoothstep(-0.12, 0.2, dot(normalize(vN), uAirSun));
  sun = mix(sun, sun * 0.75 + 0.1, woods); // a wood is never as bright as a wall
  float open = mix(0.35, 1.0, vHollow);
  vec3 light = uLightSun * sun * mix(0.75, 1.0, vHollow) + uLightSky * (0.5 + 0.5 * n.y) * open + uLightGround * (0.5 - 0.5 * n.y);
  vec3 col = land * light * 0.3183;
  col += snow * uLightSky * 0.03;
  vec3 v = vWorld - cameraPosition;
  float far = length(v);
  col = mwAirHaze(col, v / far, 1.0 - exp(-pow(far / uFar, 1.15)));
  gl_FragColor = vec4(mwFilm(col), 1.0);
  #include <colorspace_fragment>
}`;

/** Light of the hour for shaders that light themselves; `syncAirLight` copies it from `AIR`. */
const LIGHT = { sun: { value: new Color() }, sky: { value: new Color() }, ground: { value: new Color() } };
export function syncAirLight(): void {
  LIGHT.sun.value.copy(AIR.sun).multiplyScalar(AIR.sunPower * 0.8);
  LIGHT.sky.value.copy(AIR.fill).multiplyScalar(AIR.fillPower * 1.35);
  LIGHT.ground.value.copy(AIR.ground).multiplyScalar(AIR.fillPower);
}

export function mountainMaterial(paint: MountainPaint): ShaderMaterial {
  return new ShaderMaterial({
    toneMapped: false,
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    uniforms: {
      ...airUniforms(), uLightSun: LIGHT.sun, uLightSky: LIGHT.sky, uLightGround: LIGHT.ground,
      uForest: { value: new Color(paint.forest) }, uMeadow: { value: new Color(paint.meadow) }, uRock: { value: new Color(paint.rock) },
      uTrees: { value: paint.trees }, uSnow: { value: paint.snow }, uMetres: { value: paint.metres }, uFar: { value: paint.air }, uCliff: { value: paint.cliff ?? 0 },
      uFoot: { value: new Color(paint.foot ?? '#000') }, uHasFoot: { value: paint.foot ? 1 : 0 },
    },
  });
}
