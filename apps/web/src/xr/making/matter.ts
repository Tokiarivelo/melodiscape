/**
 * What the shaders of a figure do while it is made. Every point carries when it gets its clay, its shape, its detail and its paint (`aWhen`, seconds of the
 * song), the lump of clay it is in (`aLump`: where the lump swells, in the units of the file, and how far the point is from its middle, 0-1; under 0 for a piece
 * that is set whole) and where it stands on the figure at rest (`aRest`, in heights). The rest is a function of the time of the song.
 */
import { MeshDepthMaterial, MeshStandardMaterial, type IUniform, type Material } from 'three';

export interface MakingUniforms {
  /** Time of the song; far in the future when nothing is being made. */
  uMaking: IUniform<number>;
}
export interface MatterUniforms extends MakingUniforms {
  /** When the varnish starts from the feet, and seconds it takes to the top. */
  uVarnish: IUniform<{ x: number; y: number }>;
}
export const NOT_MAKING = 1e6;

const VERTEX_HEAD = /* glsl */ `
uniform float uMaking;
attribute vec4 aWhen;
attribute vec4 aLump;
attribute vec3 aRest;
varying vec4 vWhen;
varying float vLump;
varying vec3 vPlace;
`;

/** Lumps swell as they are pressed on, and are pared away by the tool; a piece set whole grows from its middle, a little too large, then right. */
const VERTEX = /* glsl */ `
#include <begin_vertex>
  vWhen = aWhen;
  vLump = aLump.w;
  vPlace = aRest;
  {
    float since = uMaking - aWhen.x;
    if (aLump.w < 0.0) {
      float k = clamp(since / 0.34, 0.0, 1.0) - 1.0;
      transformed += aLump.xyz * (1.0 - (1.0 + 2.7 * k * k * k + 1.7 * k * k));
    } else if (aWhen.y > aWhen.x) {
      float raw = 1.0 - smoothstep(-0.05, 0.12, uMaking - aWhen.y);
      float press = 1.0 + 0.9 * exp(-7.0 * max(since, 0.0));
      transformed += aLump.xyz * (1.0 - aLump.w * aLump.w) * raw * press;
    }
  }
`;

const FRAGMENT_HEAD = /* glsl */ `
uniform float uMaking;
varying vec4 vWhen;
varying float vLump;
varying vec3 vPlace;
float mkHash(vec3 p) {
  p = fract(p * 0.1031);
  p += dot(p, p.zyx + 31.32);
  return fract((p.x + p.y) * p.z);
}
float mkNoise(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(mkHash(i), mkHash(i + vec3(1, 0, 0)), f.x), mix(mkHash(i + vec3(0, 1, 0)), mkHash(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(mkHash(i + vec3(0, 0, 1)), mkHash(i + vec3(1, 0, 1)), f.x), mix(mkHash(i + vec3(0, 1, 1)), mkHash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
/** Nothing is there before its clay; a lump spreads from its middle. */
bool mkMissing() {
  if (vWhen.x <= 0.0) return false;
  float since = uMaking - vWhen.x;
  if (since < 0.0) return true;
  float k = 1.0 - clamp(since / 0.3, 0.0, 1.0);
  return vLump > 1.12 * (1.0 - k * k * k) + 0.16 * (mkNoise(vPlace * 70.0) - 0.5) + (k <= 0.0 ? 1.0 : 0.0);
}
`;

const COLOUR = /* glsl */ `
#include <color_fragment>
  if (mkMissing()) discard;
  float mkRaw = 1.0 - smoothstep(-0.02, 0.05, uMaking - vWhen.y);
  float mkRaked = (1.0 - mkRaw) * (1.0 - smoothstep(0.0, 0.5, uMaking - vWhen.z));
  // The edge of the paint is torn: it runs along the grain of the clay.
  float mkPaint = uMaking - vWhen.w - 0.34 * (mkNoise(vPlace * 17.0) - 0.5) - 0.13 * (mkNoise(vPlace * 60.0) - 0.5);
  float mkPainted = smoothstep(0.0, 0.03, mkPaint);
  float mkWet = mkPainted * exp(-0.55 * max(mkPaint - 0.5, 0.0));
  float mkCut = exp(-38.0 * max(uMaking - vWhen.y, 0.0) * step(vWhen.y, uMaking)) * step(vWhen.y, uMaking);
  float mkVarnish = uMaking - uVarnish.x - uVarnish.y * vPlace.y;
  float mkShine = step(0.0, mkVarnish) * exp(-0.8 * max(mkVarnish, 0.0));
  float mkFresh = exp(-2.2 * max(uMaking - vWhen.x, 0.0));
  {
    float dust = mkNoise(vPlace * 26.0) * 0.6 + mkNoise(vPlace * 90.0) * 0.4;
    vec3 clay = mix(vec3(0.33, 0.125, 0.062), vec3(0.47, 0.205, 0.112), dust);
    clay *= 1.0 - 0.38 * mkFresh - 0.10 * mkRaw;
    clay = mix(clay, vec3(0.62, 0.30, 0.17), 0.7 * mkCut);
    diffuseColor.rgb = mix(clay, diffuseColor.rgb * (1.0 + 0.10 * mkWet), mkPainted);
  }
`;

const ROUGH = /* glsl */ `
#include <roughnessmap_fragment>
  roughnessFactor = mix(mix(0.82, 0.42, max(mkFresh, mkCut)), mix(roughnessFactor, 0.07, max(mkWet, 0.75 * mkShine)), mkPainted);
`;
const METAL = /* glsl */ `
#include <metalnessmap_fragment>
  metalnessFactor *= mkPainted;
`;

/** Thumb marks and lumps, then the teeth of the rake, then the thick lip of the paint that comes. */
const RELIEF_HEAD = /* glsl */ `
uniform vec2 uVarnish;
float mkRelief(vec3 p, float lump, float raw, float raked, float fine) {
  float h = 0.0;
  if (raw > 0.0) h += raw * (0.011 * (1.0 - lump * lump) + 0.0075 * mkNoise(p * 48.0) + 0.0022 * mkNoise(p * 150.0) * fine);
  if (raked > 0.0) h += raked * 0.0011 * sin((p.y + 0.10 * sin(p.x * 21.0) * sin(p.z * 17.0)) * 760.0) * fine;
  return h;
}
`;
const NORMAL = /* glsl */ `
#include <normal_fragment_maps>
  if (mkRaw + mkRaked > 0.0 || abs(mkPaint) < 0.2) {
    vec3 px = dFdx(-vViewPosition), py = dFdy(-vViewPosition);
    vec3 dx = dFdx(vPlace), dy = dFdy(vPlace);
    float pixel = max(length(dx), length(dy));
    float fine = smoothstep(0.0035, 0.0012, pixel);
    float lump = max(vLump, 0.0);
    float bare = 1.0 - mkPainted;
    float here = mkRelief(vPlace, lump, mkRaw, mkRaked * bare, fine);
    float lip = 0.0045 * exp(-pow((mkPaint - 0.045) / 0.05, 2.0));
    float hx = mkRelief(vPlace + dx, lump + dFdx(lump), mkRaw, mkRaked * bare, fine) - here + dFdx(lip);
    float hy = mkRelief(vPlace + dy, lump + dFdy(lump), mkRaw, mkRaked * bare, fine) - here + dFdy(lip);
    // A step in the numbers from one lump to its neighbour is not a cliff.
    float most = 0.9 * pixel;
    hx = clamp(hx, -most, most);
    hy = clamp(hy, -most, most);
    float scale = length(px) / max(length(dx), 1e-7);
    vec3 r1 = cross(py, normal), r2 = cross(normal, px);
    float det = dot(px, r1);
    normal = normalize(abs(det) * normal - sign(det) * scale * (hx * r1 + hy * r2));
  }
`;
const GLOW = /* glsl */ `
#include <emissivemap_fragment>
  // The varnish goes up as a line of light.
  totalEmissiveRadiance += vec3(3.4, 1.9, 0.7) * exp(-pow(mkVarnish / 0.055, 2.0));
`;

type Shader = Parameters<Material['onBeforeCompile']>[0];

function carry(shader: Shader, uniforms: MakingUniforms): void {
  Object.assign(shader.uniforms, uniforms);
  shader.vertexShader = `${VERTEX_HEAD}${shader.vertexShader}`.replace('#include <begin_vertex>', VERTEX);
}

/** The matter of a figure being made: a copy, the one of the file is not touched. */
export function makingMatter(material: MeshStandardMaterial, uniforms: MatterUniforms): MeshStandardMaterial {
  const made = material.clone();
  made.onBeforeCompile = (shader) => {
    carry(shader, uniforms);
    shader.fragmentShader = `${FRAGMENT_HEAD}${RELIEF_HEAD}${shader.fragmentShader}`
      .replace('#include <color_fragment>', COLOUR)
      .replace('#include <roughnessmap_fragment>', ROUGH)
      .replace('#include <metalnessmap_fragment>', METAL)
      .replace('#include <normal_fragment_maps>', NORMAL)
      .replace('#include <emissivemap_fragment>', GLOW);
  };
  made.customProgramCacheKey = () => 'making';
  return made;
}

/** The same absence for a pass that draws every body with one material; a body that carries nothing is whole. */
export function hideUnmade<M extends Material>(material: M, uniforms: MakingUniforms): M {
  material.onBeforeCompile = (shader) => {
    carry(shader, uniforms);
    shader.fragmentShader = `${FRAGMENT_HEAD}${shader.fragmentShader}`.replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n  if (mkMissing()) discard;');
  };
  material.customProgramCacheKey = () => 'making-hidden';
  return material;
}

/** For the shadows. */
export const makingDepth = (uniforms: MakingUniforms): MeshDepthMaterial => hideUnmade(new MeshDepthMaterial(), uniforms);
