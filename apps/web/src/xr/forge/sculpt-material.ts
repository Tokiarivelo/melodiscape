/**
 * Ray-marched carved field (spec 18 task 1.4, decision 008, tier `high`). Drawn on the block's box: each fragment
 * marches from the box face along the view ray through `D(x)` (the formula of `engine/forge/field.ts`) and shades the
 * stone it hits, writing its true depth so the pedestal, chips and tool intersect it.
 */
import {
  ClampToEdgeWrapping,
  Color,
  Data3DTexture,
  GLSL3,
  LinearFilter,
  RGBAFormat,
  ShaderMaterial,
  UnsignedByteType,
  Vector3,
} from 'three';
import { CARVE_SOFTNESS, frontOf, type ForgeField } from '../../engine/forge/field';

export const MARCH_STEPS = 48;

export function fieldTexture(field: ForgeField): Data3DTexture {
  const [nx, ny, nz] = field.meta.size;
  const tex = new Data3DTexture(field.data, nx, ny, nz);
  tex.format = RGBAFormat;
  tex.type = UnsignedByteType;
  tex.minFilter = LinearFilter;
  tex.magFilter = LinearFilter;
  tex.wrapS = tex.wrapT = tex.wrapR = ClampToEdgeWrapping;
  tex.unpackAlignment = 1;
  tex.needsUpdate = true;
  return tex;
}

const vertexShader = /* glsl */ `
out vec3 vLocal;
void main() {
  vLocal = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

const fragmentShader = /* glsl */ `
precision highp float;
precision highp sampler3D;
in vec3 vLocal;
// three 0.185 declares neither the colour output nor the matrices in a GLSL3 fragment shader.
layout(location = 0) out highp vec4 outColor;
uniform mat4 projectionMatrix;
uniform mat4 modelViewMatrix;
uniform sampler3D uField;
uniform vec3 uBoundsMin;
uniform vec3 uBoundsSize;
uniform vec3 uBlockMin;
uniform vec3 uBlockMax;
uniform float uDMax;
uniform float uRadius;
uniform float uRough;
uniform float uFine;
uniform float uSoft;
uniform vec3 uCameraLocal;
uniform vec3 uKeyDir;
uniform vec3 uRimDir;
uniform vec3 uStone;
uniform vec3 uRimColor;
uniform vec3 uSkyColor;
uniform vec3 uGroundColor;

float boxSdf(vec3 p) {
  vec3 c = (uBlockMin + uBlockMax) * 0.5;
  vec3 q = abs(p - c) - (uBlockMax - uBlockMin) * 0.5;
  return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

// x: distance, y: freshness of the cut (1 = raw block, 0 = finished surface)
vec2 carved(vec3 p) {
  vec4 t = texture(uField, (p - uBoundsMin) / uBoundsSize);
  float d = (t.r - 0.5) * 2.0 * uDMax;
  float c = (t.g - 0.5) * 2.0 * uDMax;
  float sR = smoothstep(0.0, 1.0, (uRough - t.b) / uSoft);
  float sF = smoothstep(0.0, 1.0, (uFine - t.b) / uSoft);
  float dist = max(boxSdf(p), max(c - uRadius * (1.0 - sR), d - uRadius * (1.0 - sF)));
  return vec2(dist, 1.0 - sF);
}

vec3 normalAt(vec3 p, float e) {
  vec2 k = vec2(e, 0.0);
  return normalize(vec3(
    carved(p + k.xyy).x - carved(p - k.xyy).x,
    carved(p + k.yxy).x - carved(p - k.yxy).x,
    carved(p + k.yyx).x - carved(p - k.yyx).x));
}

float hash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float noise(vec3 p) {
  vec3 i = floor(p); vec3 f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}

void main() {
  vec3 dir = normalize(vLocal - uCameraLocal);
  vec3 inv = 1.0 / dir;
  vec3 t0 = (uBlockMin - 0.002 - vLocal) * inv;
  vec3 t1 = (uBlockMax + 0.002 - vLocal) * inv;
  float tExit = min(min(max(t0.x, t1.x), max(t0.y, t1.y)), max(t0.z, t1.z));
  float voxel = uBoundsSize.x / float(textureSize(uField, 0).x);
  float t = 0.0;
  vec2 hit = vec2(1.0);
  bool found = false;
  for (int i = 0; i < ${MARCH_STEPS}; i++) {
    hit = carved(vLocal + dir * t);
    if (hit.x < voxel * 0.05) { found = true; break; }
    t += max(hit.x, voxel * 0.25);
    if (t > tExit) break;
  }
  if (!found) discard;
  vec3 p = vLocal + dir * t;
  vec3 n = normalAt(p, voxel * 0.75);
  float grain = noise(p * 90.0) * 0.6 + noise(p * 23.0) * 0.4;
  float marks = noise(vec3(p.x * 40.0, p.y * 6.0, p.z * 40.0));
  vec3 albedo = uStone * (0.82 + 0.18 * grain) * (1.0 - 0.18 * hit.y * marks);
  float hemi = 0.5 + 0.5 * n.y;
  vec3 ambient = mix(uGroundColor, uSkyColor, hemi) * 0.55;
  float key = max(dot(n, uKeyDir), 0.0);
  vec3 h = normalize(uKeyDir - dir);
  float spec = pow(max(dot(n, h), 0.0), 24.0) * 0.12 * (1.0 - hit.y);
  float rim = pow(1.0 - max(dot(n, -dir), 0.0), 3.0) * max(dot(n, uRimDir) * 0.5 + 0.5, 0.0);
  vec3 color = albedo * (ambient + key * 1.1) + spec + uRimColor * rim * 0.9;
  vec4 clip = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
  gl_FragDepth = clamp(clip.z / clip.w * 0.5 + 0.5, 0.0, 1.0);
  outColor = vec4(color, 1.0);
}`;

export interface SculptLook {
  readonly stone: Color;
  readonly rim: Color;
  readonly sky: Color;
  readonly ground: Color;
}

export const STONE_LOOK: SculptLook = {
  stone: new Color('#d8cfc2'),
  rim: new Color('#58f0a0'),
  sky: new Color('#dfe8ff'),
  ground: new Color('#3a3530'),
};

export function createSculptMaterial(field: ForgeField, look: SculptLook = STONE_LOOK): ShaderMaterial {
  const { bounds, block, dMax, carveRadius } = field.meta;
  const min = new Vector3(...bounds.min);
  return new ShaderMaterial({
    glslVersion: GLSL3,
    vertexShader,
    fragmentShader,
    uniforms: {
      uField: { value: fieldTexture(field) },
      uBoundsMin: { value: min },
      uBoundsSize: { value: new Vector3(...bounds.max).sub(min) },
      uBlockMin: { value: new Vector3(...block.min) },
      uBlockMax: { value: new Vector3(...block.max) },
      uDMax: { value: dMax },
      uRadius: { value: carveRadius },
      uRough: { value: 0 },
      uFine: { value: 0 },
      uSoft: { value: CARVE_SOFTNESS },
      uCameraLocal: { value: new Vector3() },
      uKeyDir: { value: new Vector3(0.5, 0.8, 0.6).normalize() },
      uRimDir: { value: new Vector3(-0.7, 0.3, -0.6).normalize() },
      uStone: { value: look.stone.clone() },
      uRimColor: { value: look.rim.clone() },
      uSkyColor: { value: look.sky.clone() },
      uGroundColor: { value: look.ground.clone() },
    },
  });
}

/** Pass progress values (0–1) → the cut-front uniforms of the shader. */
export function setCarve(material: ShaderMaterial, rough: number, fine: number): void {
  material.uniforms.uRough!.value = frontOf(rough);
  material.uniforms.uFine!.value = frontOf(fine);
}

export function disposeSculptMaterial(material: ShaderMaterial): void {
  (material.uniforms.uField!.value as Data3DTexture).dispose();
  material.dispose();
}
