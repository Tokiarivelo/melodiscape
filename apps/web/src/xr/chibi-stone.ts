/**
 * The matter of the ground when a power calls it: rock, crystal, and what glows inside. Unlike the light of the other effects it is a real material: the lamps of the stage, its
 * shadows and its reflections fall on it as on the figure. The grain, the cracks and the relief come from one small picture made here once, laid on from three sides.
 *
 * Marks of the file (`chibi-animate/motion/earth.py`): `_look` = (matter: 0 rock, 0.5 crystal, 1 glowing; 1; gloss; 1), `_flow` = (hollow 0-1, moss 0-1, beds 0-1: laid in thin layers, -0.5: rooted in the ground).
 */
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, MeshStandardMaterial, RepeatWrapping, RGBAFormat, type IUniform, type Vector2 } from 'three';

const SIDE = 256;

/** The same number for the same place, 0 to 1. */
function hash(x: number, y: number, seed: number): number {
  let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(seed, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1103515245);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** Soft noise that repeats after `cells`. */
function noise(u: number, v: number, cells: number, seed: number): number {
  const [x, y] = [u * cells, v * cells];
  const [i, j] = [Math.floor(x), Math.floor(y)];
  const smooth = (f: number) => f * f * f * (f * (f * 6 - 15) + 10);
  const [a, b] = [smooth(x - i), smooth(y - j)];
  const at = (p: number, q: number) => hash((i + p) % cells, (j + q) % cells, seed);
  return (at(0, 0) * (1 - a) + at(1, 0) * a) * (1 - b) + (at(0, 1) * (1 - a) + at(1, 1) * a) * b;
}

/** Distance to the border between the two nearest seeds of a net that repeats: 0 on a crack. */
function crack(u: number, v: number, cells: number, seed: number): number {
  const [x, y] = [u * cells, v * cells];
  const [i, j] = [Math.floor(x), Math.floor(y)];
  let [first, second] = [9, 9];
  for (let p = -1; p <= 1; p++) {
    for (let q = -1; q <= 1; q++) {
      const [a, b] = [(i + p + cells) % cells, (j + q + cells) % cells];
      const d = Math.hypot(i + p + hash(a, b, seed) - x, j + q + hash(a, b, seed + 1) - y);
      if (d < first) [first, second] = [d, first];
      else if (d < second) second = d;
    }
  }
  return second - first;
}

/** Slope along x and y (128 is flat), height, tone of the grain. */
export function stonePixels(side = SIDE): Uint8Array {
  const high = new Float32Array(side * side);
  const tone = new Float32Array(side * side);
  for (let y = 0; y < side; y++) {
    for (let x = 0; x < side; x++) {
      const [u, v] = [x / side, y / side];
      let [h, much] = [0, 0.5];
      for (let k = 0; k < 5; k++, much *= 0.55) h += much * noise(u, v, 4 << k, 10 + k);
      // Cracks wander: their net is bent by the noise.
      const bend = 0.10 * noise(u, v, 6, 40);
      const split = Math.min(1, 1 - (1 - crack((u + bend) % 1, (v + bend * 0.7) % 1, 5, 50) / 0.035) * Math.min(1, Math.max(0, 3.2 * noise(u, v, 4, 45) - 1.35)));
      const pit = Math.min(1, Math.max(0, (noise(u, v, 40, 60) - 0.12) / 0.22));
      high[y * side + x] = h * 0.85 - 0.16 * (1 - split) - 0.10 * (1 - pit);
      tone[y * side + x] = 0.55 * noise(u, v, 9, 80) + 0.30 * noise(u, v, 60, 81) + 0.15 * hash(x, y, 82) - 0.22 * (1 - split);
    }
  }
  const out = new Uint8Array(side * side * 4);
  const at = (x: number, y: number) => high[((y + side) % side) * side + ((x + side) % side)]!;
  const byte = (n: number) => Math.round(255 * Math.min(1, Math.max(0, n)));
  for (let y = 0; y < side; y++) {
    for (let x = 0; x < side; x++) {
      const i = y * side + x;
      out.set([byte(0.5 + 3.2 * (at(x + 1, y) - at(x - 1, y))), byte(0.5 + 3.2 * (at(x, y + 1) - at(x, y - 1))), byte(at(x, y)), byte(0.25 + tone[i]! * 0.75)], i * 4);
    }
  }
  return out;
}

let grain: DataTexture | null = null;

/** One for the page: it is 256 KB and never changes. */
function grainTexture(): DataTexture {
  if (grain) return grain;
  grain = new DataTexture(stonePixels(), SIDE, SIDE, RGBAFormat);
  grain.wrapS = grain.wrapT = RepeatWrapping;
  grain.magFilter = LinearFilter;
  grain.minFilter = LinearMipmapLinearFilter;
  grain.generateMipmaps = true;
  grain.anisotropy = 4;
  grain.needsUpdate = true;
  return grain;
}

const VERTEX_HEAD = /* glsl */ `
attribute vec4 _look;
attribute vec4 _flow;
varying vec4 vMark;
varying vec3 vTold;
varying vec3 vStone;
varying vec3 vOut;
varying float vHigh;
`;
const VERTEX_BODY = /* glsl */ `
#include <project_vertex>
vMark = _look;
vTold = _flow.xyz;
// The grain keeps its size on a stone of any size, pulled along one side or not.
vStone = transformed * vec3(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz), length(modelMatrix[2].xyz)) / uTall;
vOut = objectNormal;
vHigh = (modelMatrix * vec4(transformed, 1.0)).y;
`;
const FRAGMENT_HEAD = /* glsl */ `
uniform sampler2D uGrain;
uniform vec2 uFloor;
uniform float uFade;
uniform mat3 normalMatrix;
varying vec4 vMark;
varying vec3 vTold;
varying vec3 vStone;
varying vec3 vOut;
varying float vHigh;
float gCrystal, gGlow, gRock, gHigh, gTone, gMoss;
vec3 gLean;
`;
const FRAGMENT_MATTER = /* glsl */ `
#include <color_fragment>
diffuseColor.a = 1.0;
gGlow = step(0.75, vMark.x);
gCrystal = step(0.25, vMark.x) * (1.0 - gGlow);
gRock = 1.0 - gCrystal - gGlow;
{
  vec3 o = normalize(vOut);
  vec3 w = pow(abs(o), vec3(4.0));
  w /= w.x + w.y + w.z;
  // Large forms, then the grain; each side of the stone reads another part of the picture.
  vec4 ax = texture2D(uGrain, vStone.zy * 1.9 + 0.13), ay = texture2D(uGrain, vStone.xz * 1.9 + 0.47), az = texture2D(uGrain, vStone.xy * 1.9 + 0.71);
  vec4 bx = texture2D(uGrain, vStone.zy * 7.3), by = texture2D(uGrain, vStone.xz * 7.3), bz = texture2D(uGrain, vStone.xy * 7.3);
  vec2 sx = (ax.xy - 0.502) + 0.75 * (bx.xy - 0.502), sy = (ay.xy - 0.502) + 0.75 * (by.xy - 0.502), sz = (az.xy - 0.502) + 0.75 * (bz.xy - 0.502);
  gLean = w.x * vec3(0.0, sx.y, sx.x) + w.y * vec3(sy.x, 0.0, sy.y) + w.z * vec3(sz.x, sz.y, 0.0);
  vec4 a = w.x * ax + w.y * ay + w.z * az, b = w.x * bx + w.y * by + w.z * bz;
  // Thin beds, bent a little, some harder than others.
  float bend = vStone.y * 30.0 + 1.1 * (a.z - 0.5) + 0.45 * (b.z - 0.5);
  float line = texture2D(uGrain, vec2(0.37, floor(bend) * 0.0713)).w, next = texture2D(uGrain, vec2(0.37, (floor(bend) + 1.0) * 0.0713)).w;
  float within = fract(bend), layer = mix(line, next, smoothstep(0.6, 1.0, within));
  gLean.y += vTold.z * (smoothstep(0.55, 0.85, within) - smoothstep(0.85, 1.0, within)) * 0.20 * mix(0.3, 1.0, a.w) * (1.0 - w.y);
  gHigh = a.z;
  gTone = 0.6 * a.w + 0.4 * b.w;
  vec3 c = diffuseColor.rgb;
  // Rock: patches, grain, dirt in what is low, moss where the file says and the relief lets it hold.
  vec3 rock = c * mix(0.52, 1.42, smoothstep(0.22, 0.78, gTone)) * mix(0.72, 1.12, smoothstep(0.25, 0.62, gHigh));
  rock *= mix(1.0, mix(0.70, 1.30, smoothstep(0.35, 0.75, layer)) * (1.0 - 0.16 * smoothstep(0.7, 0.95, within)), vTold.z);
  rock = mix(rock, vec3(dot(rock, vec3(0.3, 0.55, 0.15))), 0.22 * smoothstep(0.35, 0.7, a.w));
  gMoss = gRock * smoothstep(0.42, 0.58, vTold.y + 0.55 * (b.z - 0.5) + 0.35 * (a.w - 0.5)) * step(0.02, vTold.y);
  rock = mix(rock, vec3(0.085, 0.125, 0.030) * mix(0.45, 1.7, b.w), gMoss);
  // Crystal: seen a little inside, veils and flakes that slide with the eye.
  vec3 eye = normalize(vViewPosition);
  float veil = texture2D(uGrain, vStone.xy * 2.6 + eye.xy * 0.22 + vStone.z).z * 0.6 + texture2D(uGrain, vStone.zy * 4.1 - eye.yx * 0.31).w * 0.4;
  vec3 gem = c * mix(0.30, 0.75, smoothstep(0.25, 0.7, veil));
  diffuseColor.rgb = rock * gRock + gem * gCrystal + c * gGlow;
  diffuseColor.rgb *= mix(1.0, 0.16, vTold.x * (1.0 - gGlow));
}
`;
const FRAGMENT_NORMAL = /* glsl */ `
#include <normal_fragment_maps>
normal = normalize(normal - normalize(normalMatrix * (gLean + 1e-5)) * length(gLean) * mix(1.9 - 0.7 * gMoss, 0.12, gCrystal) * (1.0 - gGlow));
`;
const FRAGMENT_LIGHT = /* glsl */ `
#include <emissivemap_fragment>
{
  // A crystal lets the light through: what the eye sees in a face is where its ray goes inside. Up: the lamps; down: its dark foot. So no two faces are alike.
  vec3 eye = normalize(vViewPosition), ray = refract(-eye, normal, 0.66);
  vec3 way = (vec4(ray, 0.0) * viewMatrix).xyz;
  float graze = 1.0 - clamp(dot(normal, eye), 0.0, 1.0);
  float veil = texture2D(uGrain, vStone.xy * 1.7 + ray.xy * 0.5 + vStone.z).z;
  float inside = smoothstep(-0.40, 0.62, way.y + 1.25 * way.x + 0.6 * (veil - 0.45));
  vec3 clear = mix(vColor.rgb * vColor.rgb * 0.06, vColor.rgb * 0.85 + 0.06, inside * inside);
  totalEmissiveRadiance += gCrystal * (clear + 0.30 * graze * graze * (vColor.rgb + 0.15)) * (1.0 - 0.8 * vTold.x);
  totalEmissiveRadiance += gGlow * vColor.rgb * 3.2;
}
`;

/** `POOLED`: every stone of a figure in one mesh, a bone for each, as `EFFECT_VERTEX`: its fade is read in the table, its normals and its grain follow its own size, pulled along one side or not. */
const POOLED_HEAD = /* glsl */ `
uniform highp sampler2D uMarks;
uniform float uFirst;
varying float vFade;
mat4 gBone;
`;
const POOLED_NORMAL = /* glsl */ `
gBone = bindMatrixInverse * getBoneMatrix(skinIndex.x) * bindMatrix;
vFade = texelFetch(uMarks, ivec2(int(skinIndex.x + uFirst), 0), 0).x;
objectNormal = mat3(gBone) * (objectNormal / max(vec3(dot(gBone[0].xyz, gBone[0].xyz), dot(gBone[1].xyz, gBone[1].xyz), dot(gBone[2].xyz, gBone[2].xyz)), vec3(1e-8)));
`;
const POOLED_BODY = VERTEX_BODY.replace(/vStone = .*;/, 'vStone = position * vec3(length(gBone[0].xyz), length(gBone[1].xyz), length(gBone[2].xyz)) / uTall;')
  .replace('vOut = objectNormal;', 'vOut = normal;')
  .concat('if (vFade < 0.003) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);\n');

/** The table of a fight version (`fight/fight-effects.ts`) and where its stones begin in it. */
export interface StonePool {
  marks: IUniform<DataTexture>;
  first: number;
}

/** Shared by all the stones of a figure (`tall`: its height; `floor`: as in `ChibiEffects`), its fade its own. */
export function stoneMaterial(tall: number, floor: IUniform<Vector2>, fade: IUniform<number>, pool?: StonePool): MeshStandardMaterial {
  const material = new MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0 });
  material.name = 'stone';
  // Drawn while the figure loads, not in the middle of its first blow.
  const uGrain = { value: grainTexture() };
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { uGrain, uTall: { value: tall }, uFloor: floor, uFade: fade });
    shader.vertexShader = `uniform float uTall;\n${VERTEX_HEAD}${shader.vertexShader}`;
    if (pool) {
      Object.assign(shader.uniforms, { uMarks: pool.marks, uFirst: { value: pool.first } });
      shader.vertexShader = `${POOLED_HEAD}${shader.vertexShader}`.replace('#include <skinnormal_vertex>', POOLED_NORMAL).replace('#include <project_vertex>', POOLED_BODY);
    } else shader.vertexShader = shader.vertexShader.replace('#include <project_vertex>', VERTEX_BODY);
    shader.fragmentShader = `${pool ? FRAGMENT_HEAD.replace('uniform float uFade;', 'varying float vFade;\n#define uFade vFade') : FRAGMENT_HEAD}${shader.fragmentShader}`
      // Still in the ground, or going out: the floor of the stage is only a shadow, it hides nothing.
      .replace('#include <clipping_planes_fragment>', `if (uFloor.x > 0.0 && vHigh < 0.0) discard;\nif (uFade < fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))))) discard;\n#include <clipping_planes_fragment>`)
      .replace('#include <color_fragment>', FRAGMENT_MATTER)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp(1.0 - vMark.z + 0.25 * (gTone - 0.5) * gRock, 0.06, 1.0);')
      .replace('#include <normal_fragment_maps>', FRAGMENT_NORMAL)
      .replace('#include <emissivemap_fragment>', FRAGMENT_LIGHT);
  };
  material.customProgramCacheKey = () => (pool ? 'chibi-stone-pooled' : 'chibi-stone');
  return material;
}
