/**
 * What a surface is made of (realistic objects, second generation). A model built with `scripts/blender/real_kit.py` carries one
 * more number a vertex, `_matter`: the class of its matter. One shader then gives each its own answer to light (paint shines,
 * brushed steel stretches the sky, rubber drinks it, lamps glow), and a grain drawn in real metres that fades out before
 * it gets finer than a pixel. Glass is drawn apart (`splitGlass`), so that the inside of a vehicle shows through its reflections.
 * A model without the attribute looks as it did.
 */
import { BufferAttribute, BufferGeometry, MeshPhysicalMaterial, type MeshStandardMaterial, type Texture } from 'three';
import { GLASS_LIGHT } from './city-materials';
import { MW_INSTANCE_GLSL } from './instance-glsl';

/** Keep in step with `MATTER` in scripts/blender/real_kit.py (`matter-shading.test.ts` compares them). */
export const MATTER = { plain: 0, paint: 1, glass: 2, steel: 3, chrome: 4, rubber: 5, lamp: 6, cast: 7, cloth: 8, wood: 9, stone: 10, leaf: 11, screen: 12, livery: 13 } as const;
export type Matter = keyof typeof MATTER;
export const MATTER_ATTRIBUTE = '_matter';

/** Roughness, metalness and strength of the grain of each class, in the order of `MATTER`. */
const LOOK: Readonly<Record<Matter, readonly [number, number, number]>> = {
  plain: [0.62, 0, 0.25],
  paint: [0.26, 0, 0.12],
  glass: [0.05, 0, 0],
  steel: [0.34, 0.85, 0.35],
  chrome: [0.12, 1, 0],
  rubber: [0.86, 0, 0.3],
  lamp: [0.3, 0, 0],
  cast: [0.6, 0.35, 0.8],
  cloth: [0.92, 0, 0.6],
  wood: [0.7, 0, 0.9],
  stone: [0.9, 0, 1],
  leaf: [0.72, 0, 0.6],
  screen: [0.3, 0, 0],
  livery: [0.26, 0, 0.12],
};

const vec3 = (v: readonly number[]): string => `vec3(${v.map((x) => x.toFixed(3)).join(', ')})`;

export function hasMatter(geometry: BufferGeometry): boolean {
  return geometry.hasAttribute(MATTER_ATTRIBUTE);
}

export interface MatterOptions {
  /** Real length (metres) of one unit of the geometry: the grain keeps its true size. */
  readonly metres: number;
  /** The instance colour paints the `livery` faces only (a line of the metro); otherwise it tints everything, as on other kinds. */
  readonly liveryOnly?: boolean;
}

/** Adds the matter classes to a lit material. Uses the shared `night` light of the city: lamps burn brighter after dusk. */
export function addMatter(material: MeshStandardMaterial, { metres, liveryOnly = false }: MatterOptions): void {
  const names = Object.keys(MATTER) as Matter[];
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uMwNight = GLASS_LIGHT.night;
    shader.uniforms.uMwWet = GLASS_LIGHT.wet;
    shader.vertexShader =
      MW_INSTANCE_GLSL +
      `attribute float ${MATTER_ATTRIBUTE};\nflat varying float vMwMatter;\nvarying vec3 vMwAt;\nvarying vec3 vMwFlat;\n` +
      shader.vertexShader
        .replace(
          '#include <color_vertex>',
          `#include <color_vertex>
  vMwMatter = ${MATTER_ATTRIBUTE};
  vMwAt = position * ${metres.toFixed(4)};
  vMwFlat = normal;
#if defined(USE_COLOR) && defined(MW_INSTANCE_COLOR)
  ${liveryOnly ? `vColor.rgb = abs(${MATTER_ATTRIBUTE} - ${MATTER.livery.toFixed(1)}) < 0.5 ? color.rgb * MW_INSTANCE_COLOR : color.rgb;` : ''}
#endif`,
        );
    shader.fragmentShader =
      `flat varying float vMwMatter;\nvarying vec3 vMwAt;\nvarying vec3 vMwFlat;\nuniform float uMwNight;\nuniform float uMwWet;
float mwH3(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float mwNoise3(vec3 p) {
  vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(mwH3(i), mwH3(i + vec3(1,0,0)), f.x), mix(mwH3(i + vec3(0,1,0)), mwH3(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(mwH3(i + vec3(0,0,1)), mwH3(i + vec3(1,0,1)), f.x), mix(mwH3(i + vec3(0,1,1)), mwH3(i + vec3(1,1,1)), f.x), f.y), f.z);
}
// a grain of cells one metre / k wide, gone before it is finer than two pixels
float mwGrain(vec3 k) { vec3 q = vMwAt * k; float w = max(length(fwidth(q)), 1e-4); return (mwNoise3(q) - 0.5) * (1.0 - smoothstep(0.35, 0.9, w)); }
vec3 mwLook(float m) {
${names.map((n, i) => `  ${i ? 'else ' : ''}if (m < ${(MATTER[n] + 0.5).toFixed(1)}) return ${vec3(LOOK[n])};`).join('\n')}
  return ${vec3(LOOK.plain)};
}
bool mwIs(float c) { return abs(vMwMatter - c) < 0.5; }
` +
      shader.fragmentShader
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
  vec3 mwL = mwLook(vMwMatter);
  float mwBroad = mwNoise3(vMwAt * 0.9) * 0.6 + mwNoise3(vMwAt * 2.7) * 0.4 - 0.5; // weather and dust, broad and soft
  float mwFine = 0.0;
  if (mwIs(${MATTER.steel}.0)) mwFine = mwGrain(vec3(3.0, 160.0, 160.0)); // brushed along the vehicle
  else if (mwIs(${MATTER.wood}.0)) mwFine = mwGrain(vec3(4.0, 60.0, 60.0)) + 0.6 * mwGrain(vec3(1.5, 18.0, 18.0));
  else if (mwIs(${MATTER.cloth}.0)) mwFine = mwGrain(vec3(320.0));
  else mwFine = mwGrain(vec3(38.0)) * 0.6 + mwGrain(vec3(140.0)) * 0.5;
  diffuseColor.rgb *= 1.0 + mwL.z * (0.30 * mwBroad + 0.34 * mwFine);
  if (mwIs(${MATTER.cast}.0)) diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.18, 0.92, 0.74), smoothstep(0.12, 0.34, mwBroad)); // a little rust and brake dust`,
        )
        .replace(
          '#include <roughnessmap_fragment>',
          `#include <roughnessmap_fragment>
  roughnessFactor = clamp(mwL.x + mwL.z * (0.22 * mwBroad + 0.28 * mwFine), 0.04, 1.0);
  roughnessFactor = mix(roughnessFactor, roughnessFactor * 0.45, uMwWet * step(0.0, vMwFlat.y));`,
        )
        .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n  metalnessFactor = mwL.y;')
        .replace(
          '#include <emissivemap_fragment>',
          `#include <emissivemap_fragment>
  if (mwIs(${MATTER.lamp}.0)) totalEmissiveRadiance += diffuseColor.rgb * mix(0.55, 1.6, uMwNight);
  if (mwIs(${MATTER.screen}.0)) totalEmissiveRadiance += diffuseColor.rgb * 0.9;`,
        );
  };
  material.customProgramCacheKey = () => `mw-matter-v1-${metres.toFixed(3)}-${liveryOnly ? 1 : 0}`;
}

/** Splits the glass off a model: `[everything else, the panes]`; the panes are `null` when there are none. */
export function splitGlass(geometry: BufferGeometry): [BufferGeometry, BufferGeometry | null] {
  const matter = geometry.getAttribute(MATTER_ATTRIBUTE);
  if (!matter) return [geometry, null];
  const count = geometry.index ? geometry.index.count : matter.count;
  const parts: [number[], number[]] = [[], []];
  for (let i = 0; i < count; i += 3) {
    const at = (k: number): number => (geometry.index ? geometry.index.getX(i + k) : i + k);
    parts[Math.round(matter.getX(at(0))) === MATTER.glass ? 1 : 0].push(at(0), at(1), at(2));
  }
  if (parts[1].length === 0) return [geometry, null];
  const pick = (used: number[]): BufferGeometry => {
    const out = new BufferGeometry();
    const back = new Map<number, number>();
    const index = used.map((v) => {
      if (!back.has(v)) back.set(v, back.size);
      return back.get(v)!;
    });
    const from = [...back.keys()];
    for (const [name, a] of Object.entries(geometry.attributes)) {
      const data = new (a.array.constructor as new (n: number) => Float32Array)(from.length * a.itemSize);
      from.forEach((v, i) => {
        for (let k = 0; k < a.itemSize; k += 1) data[i * a.itemSize + k] = a.array[v * a.itemSize + k]!;
      });
      out.setAttribute(name, new BufferAttribute(data, a.itemSize, a.normalized));
    }
    out.setIndex(index);
    return out;
  };
  return [pick(parts[0]), pick(parts[1])];
}

/** Tinted glass: dark, mirror-smooth, the reflection of the sky stronger at a grazing look, the inside still visible. */
export function glassMaterial(sky: Texture | null = null, reflection = 1.6): MeshPhysicalMaterial {
  const material = new MeshPhysicalMaterial({
    color: 0x0d1518,
    roughness: 0.04,
    metalness: 0,
    ior: 1.52,
    specularIntensity: 1,
    clearcoat: 1,
    clearcoatRoughness: 0.03,
    transparent: true,
    opacity: 0.46,
    envMap: sky,
    envMapIntensity: reflection,
    depthWrite: false,
  });
  return material;
}
