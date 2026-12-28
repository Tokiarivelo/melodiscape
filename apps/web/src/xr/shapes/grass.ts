/**
 * Blades of grass round a walker (docs/game-dev-terms.md: what fills the lower half of a picture must hold a close look). Two rings of
 * tufts follow the eye without moving: each tuft keeps its place on the ground and steps to the far side of its ring when it is
 * left behind, all in the shader. The lawn itself says where they stand, how high and in which green (`lawn-map.ts`), and they take
 * the light and the shadow of the ground, so blades and soil are one lawn and the end of the ring is not seen.
 *
 * `high` outside XR only: the mesh is a shadow catcher for `SunShadow`, which shows and hides it.
 */
import { BufferAttribute, DataTexture, DoubleSide, InstancedBufferAttribute, InstancedBufferGeometry, Matrix4, Mesh, NearestFilter, RGBAFormat, ShadowMaterial, Vector3, Vector4, type BufferGeometry, type IUniform } from 'three';
import { AIR } from '../lighting/air';
import { installAirFog } from '../lighting/air-fog';
import { LOOK } from '../lighting/look';
import { SHADOW_CATCHER_FLAG } from '../lighting/shadow-catcher';
import { LAWN_TOP, lawnMap } from './lawn-map';
import { GROUND_LIGHT, GROUND_SHADE } from './open-ground';

/** Side (plate units, 1 = 11.7 m of the world) and tufts a side of each ring: a dense one at the feet, a wide one behind. */
export const GRASS_RINGS = [
  { side: 0.62, tufts: 112, wide: 1 },
  { side: 2.7, tufts: 124, wide: 1.8 },
] as const;
export const BLADES = 6;
/** Height of a blade of a mown lawn, plate units: a hand's width beside the walker. */
export const LAWN_HEIGHT = 0.0062;
/** Above this height (plate units) of the eye nobody sees a blade. */
const EYE_TOP = 1.1;
const MAP_SIZE = 2048;

/** Numbers without order that never change: `n` from 0. */
const own = (n: number): number => {
  const s = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return s - Math.floor(s);
};

/** One tuft, drawn many times: `BLADES` blades of three triangles; `aBlade` = root x, root z, heading, own number. */
export function grassGeometry(): InstancedBufferGeometry {
  const position: number[] = [];
  const blade: number[] = [];
  const index: number[] = [];
  for (let b = 0; b < BLADES; b += 1) {
    const angle = b * 2.399963 + own(b);
    const reach = Math.sqrt((b + 0.5) / BLADES);
    const first = position.length / 3;
    for (const [x, y] of [[-1, 0], [1, 0], [-0.72, 0.55], [0.72, 0.55], [0, 1]] as const) {
      position.push(x, y, 0);
      blade.push(Math.cos(angle) * reach, Math.sin(angle) * reach, own(b + 20) * Math.PI * 2, own(b + 40));
    }
    index.push(first, first + 1, first + 2, first + 1, first + 3, first + 2, first + 2, first + 3, first + 4);
  }
  const spot: number[] = [];
  GRASS_RINGS.forEach(({ side, tufts, wide }, ring) => {
    for (let i = 0; i < tufts * tufts; i += 1) {
      const n = i + ring * 50_000;
      // a place in each cell of the ring, never in rows; the sign of the side tells nothing: `wide` follows from the ring
      spot.push(((i % tufts) + own(n)) / tufts, (Math.floor(i / tufts) + own(n + 0.37)) / tufts, side, own(n + 0.71) * 0.999 + (wide > 1 ? 1 : 0));
    }
  });
  const geometry = new InstancedBufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  geometry.setAttribute('aBlade', new BufferAttribute(new Float32Array(blade), 4));
  geometry.setAttribute('aSpot', new InstancedBufferAttribute(new Float32Array(spot), 4));
  geometry.setIndex(index);
  geometry.instanceCount = spot.length / 4;
  return geometry;
}

const HEAD = /* glsl */ `
attribute vec4 aBlade, aSpot;
uniform sampler2D uLawn;
uniform vec4 uEye;
uniform vec3 uGroundLight, uSunWay, uSunLight;
uniform float uHalf, uTall, uReveal, uWind;
varying vec3 vMwBlade;
float mwGrassHash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float mwGrassTone(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(mwGrassHash(i), mwGrassHash(i + vec2(1, 0)), f.x), mix(mwGrassHash(i + vec2(0, 1)), mwGrassHash(i + vec2(1, 1)), f.x), f.y) - 0.5; }
`;
const PLACE = /* glsl */ `
float mwSide = aSpot.z, mwOwn = fract(aSpot.w), mwWide = aSpot.w >= 1.0 ? ${GRASS_RINGS[1].wide.toFixed(2)} : 1.0;
vec2 mwHeart = uEye.xy + uEye.zw * mwSide * 0.36;
vec2 mwBase = (aSpot.xy + floor(mwHeart / mwSide - aSpot.xy + 0.5)) * mwSide;
vec4 mwSoil = textureLod(uLawn, mwBase / (2.0 * uHalf) + 0.5, 0.0);
vec2 mwOff = abs(mwBase - mwHeart) / (0.5 * mwSide);
float mwGrow = (1.0 - smoothstep(0.55, 1.0, max(mwOff.x, mwOff.y))) * step(0.002, mwSoil.a) * step(length(mwBase), uReveal);
vec2 mwAt = mwBase * 10.0; // the metres of ground-glsl.ts
float mwBroad = mwGrassTone(mwAt / 13.0) + 0.6 * mwGrassTone(mwAt / 4.3), mwClump = mwGrassTone(mwAt / 0.31);
float mwTall = uTall * mwGrow * (0.62 + 0.5 * mwOwn + 0.45 * aBlade.w + 0.6 * mwClump + 0.35 * mwBroad) * (mwWide > 1.0 ? 1.15 : 1.0);
float mwTurn = aBlade.z + mwOwn * 6.2831853, mwUp = position.y;
vec2 mwFace = vec2(cos(mwTurn), sin(mwTurn)), mwLean = vec2(-mwFace.y, mwFace.x);
float mwFar = distance(mwBase, uEye.xy);
float mwGust = sin(uWind * 1.4 + dot(mwBase, vec2(7.0, 4.5))) * 0.6 + sin(uWind * 3.3 + dot(mwBase, vec2(23.0, -17.0)) + mwOwn * 3.0) * 0.4;
vec2 mwXz = mwBase + aBlade.xy * 0.0062 * mwWide * mwWide + mwFace * position.x * (0.00042 + 0.00034 * mwFar) * mwWide * step(1e-5, mwTall)
  + (mwLean * (0.25 + 0.55 * aBlade.w) + vec2(0.8, 0.45) * mwGust * 0.28) * mwUp * mwUp * mwTall;
vec3 transformed = vec3(mwXz.x, (mwSoil.a * 255.0 - 1.0) / 254.0 * ${LAWN_TOP.toFixed(3)} + mwUp * mwTall, mwXz.y);
vec3 mwC = mwSoil.rgb * mwSoil.rgb;
mwC = mix(vec3(dot(mwC, vec3(0.3, 0.6, 0.1))), mwC, 0.72) * vec3(0.86, 0.94, 0.68) * (1.0 + 0.20 * mwBroad + 0.45 * (mwOwn - 0.5) + 0.3 * (aBlade.w - 0.5));
mwC = mix(mwC, mwC * vec3(1.28, 1.08, 0.80), clamp(mwBroad * 1.5, 0.0, 0.6) + 0.25 * step(0.8, mwOwn));
vec3 mwWay = normalize((modelMatrix * vec4(transformed, 1.0)).xyz - cameraPosition);
float mwBehind = max(dot(mwWay, uSunWay), 0.0);
vMwBlade = mwC * (uGroundLight * mix(0.66, 1.16, mwUp) + uSunLight * vec3(1.0, 1.1, 0.4) * mwUp * (0.10 + 0.9 * mwBehind * mwBehind * mwBehind));
`;

export interface GrassOptions {
  /** The reveal radius of the ground (`reveal-material.ts`). */
  readonly reveal: IUniform<number>;
  /** Half the side of the square the lawn is read on, plate units. */
  readonly half: number;
  /** Grass nobody mows. */
  readonly wild?: boolean;
}

export interface Grass {
  readonly mesh: Mesh<InstancedBufferGeometry, ShadowMaterial>;
  /** Seconds of the song: the wind follows the audio clock. */
  setTime(t: number): void;
  dispose(): void;
}

/** The blades of the lawns of `ground`: a list of what lies on the ground, water included (the highest wins). */
export function grass(ground: readonly BufferGeometry[], options: GrassOptions): Grass {
  installAirFog();
  const geometry = grassGeometry();
  const all = geometry.instanceCount;
  const lawn = new DataTexture(new Uint8Array(4), 1, 1, RGBAFormat);
  lawn.magFilter = lawn.minFilter = NearestFilter;
  const eye = new Vector4();
  const wind = { value: 0 };
  const sunLight = new Vector3();
  const material = new ShadowMaterial({ transparent: false, side: DoubleSide });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, {
      uLawn: { value: lawn }, uEye: { value: eye }, uGroundLight: GROUND_LIGHT, uShade: GROUND_SHADE, uSunWay: AIR.sunDir, uSunLight: { value: sunLight },
      uHalf: { value: options.half }, uTall: { value: LAWN_HEIGHT * (options.wild ? 2.1 : 1) }, uReveal: options.reveal, uWind: wind,
    });
    shader.vertexShader = shader.vertexShader
      .replace('void main() {', `${HEAD}\nvoid main() {`)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(0.0, 1.0, 0.0);')
      .replace('#include <begin_vertex>', PLACE);
    shader.fragmentShader = shader.fragmentShader
      .replace('void main() {', 'uniform vec3 uShade;\nvarying vec3 vMwBlade;\nvoid main() {')
      .replace(/gl_FragColor\s*=[^;]*;/, 'gl_FragColor = vec4(vMwBlade * mix(uShade, vec3(1.0), getShadowMask()), 1.0);');
  };
  material.customProgramCacheKey = () => 'mw-grass-v1';
  const mesh = new Mesh(geometry, material);
  mesh.name = 'city:grass';
  mesh.userData[SHADOW_CATCHER_FLAG] = true;
  mesh.visible = false;
  mesh.castShadow = false;
  mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  const inverse = new Matrix4();
  const at = new Vector3();
  let read = false;
  mesh.onBeforeRender = (_renderer, _scene, camera) => {
    inverse.copy(mesh.matrixWorld).invert();
    at.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(inverse);
    geometry.instanceCount = LOOK.grass && at.y < EYE_TOP ? all : 0;
    if (geometry.instanceCount === 0) return;
    if (!read) {
      read = true; // the first time somebody stands there: 50 ms that the headset and the plate never pay
      const map = lawnMap(ground, options.half, MAP_SIZE);
      lawn.dispose();
      lawn.image = { data: map.data, width: MAP_SIZE, height: MAP_SIZE };
      lawn.needsUpdate = true;
      mesh.userData.lawnShare = map.share;
    }
    const e = camera.matrixWorld.elements;
    const flat = Math.hypot(e[8]!, e[10]!) || 1;
    eye.set(at.x, at.z, -e[8]! / flat, -e[10]! / flat);
    sunLight.set(AIR.sun.r, AIR.sun.g, AIR.sun.b).multiplyScalar(0.38 * AIR.sunPower);
  };
  return {
    mesh,
    setTime: (t) => void (wind.value = t),
    dispose() {
      geometry.dispose();
      material.dispose();
      lawn.dispose();
    },
  };
}
