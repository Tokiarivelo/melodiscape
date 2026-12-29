/**
 * What a surface is made of (realistic objects, second generation). A model built with `scripts/blender/real_kit.py` carries one
 * more number a vertex, `_matter`: the class of its matter. One shader then gives each its own answer to light (paint shines,
 * brushed steel stretches the sky, rubber drinks it, lamps glow), and a grain drawn in real metres that fades out before
 * it gets finer than a pixel. Glass is drawn apart (`splitGlass`), so that the inside of a vehicle shows through its reflections.
 * A model without the attribute looks as it did.
 */
import { bakedOf } from './baked-lods';
import { SAME_PLACE } from './depth-first';
import { NOISE_GLSL, noiseTexture } from './noise-texture';
import { BufferAttribute, BufferGeometry, DoubleSide, MeshDepthMaterial, MeshPhysicalMaterial, RGBADepthPacking, Vector3, type MeshStandardMaterial, type Texture } from 'three';
import { GLASS_LIGHT } from './city-materials';
import { MW_INSTANCE_GLSL } from './instance-glsl';
import { ADVERT_GLSL, ASHLAR_GLSL, HOLO_TURN, ROOM_BODY, ROOM_GLSL, SWAY, WALL_GLSL } from './matter-glsl';
import { sprigTexture } from './sprig-texture';

/** Keep in step with `MATTER` in scripts/blender/real_kit.py (`matter-shading.test.ts` compares them). */
export const MATTER = { plain: 0, paint: 1, glass: 2, steel: 3, chrome: 4, rubber: 5, lamp: 6, cast: 7, cloth: 8, wood: 9, stone: 10, leaf: 11, screen: 12, livery: 13, room: 14, sprig: 15, bark: 16, brick: 17, batten: 18, rubble: 19, water: 20, tile: 21, board: 22, advert: 23, holo: 24, skin: 25, fur: 26, scale: 27, glow: 28, ashlar: 29, leather: 30, crystal: 31 } as const;
export type Matter = keyof typeof MATTER;
export const MATTER_ATTRIBUTE = '_matter';
/** On the window panes: how many rooms along the wall and storeys above the ground; on the leaves: the place in the drawing of a twig; on dressed stone: metres along the wall and up. */
export const ROOM_ATTRIBUTE = '_room';

/** How far a part is worth drawing: 0 always, 1 up to a few hundred metres, 2 near only (`lod-twins.ts`). */
export const LOD_ATTRIBUTE = '_lod';
/** Order of assembly of a point of the running gear of a vehicle (`scripts/blender/mech_kit.py`, read by `engine/making/mechanics.ts`). */
export const STEP_ATTRIBUTE = '_step';
/** The number of an instance in its kind, whichever twin draws it (`lod-twins.ts`): a swimming body keeps its beat from near to far. */
export const WHO_ATTRIBUTE = '_who';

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
  livery: [0.17, 0, 0.1],
  room: [0.05, 1, 0],
  sprig: [0.62, 0, 0],
  bark: [0.95, 0, 0.8],
  brick: [0.88, 0, 0.7],
  batten: [0.66, 0, 0.7],
  rubble: [0.92, 0, 0.8],
  water: [0.06, 0, 0],
  tile: [0.7, 0, 0.6],
  board: [0.62, 0, 0.6],
  advert: [0.22, 0, 0],
  holo: [1, 0, 0],
  skin: [0.62, 0, 0.45],
  fur: [0.84, 0, 0.9],
  scale: [0.24, 0, 0.3],
  glow: [0.4, 0, 0.2],
  ashlar: [0.88, 0, 0.6],
  leather: [0.44, 0, 0.45],
  crystal: [0.09, 0, 0],
};

const vec3 = (v: readonly number[]): string => `vec3(${v.map((x) => x.toFixed(3)).join(', ')})`;

export function hasMatter(geometry: BufferGeometry): boolean {
  return geometry.hasAttribute(MATTER_ATTRIBUTE);
}

/** How much sun goes through the leaves: 1 under an open sky (term 6 of docs/game-dev-terms.md), 0 elsewhere. */
export const SUN_THROUGH = { value: 0 };

export interface MatterOptions {
  /** Real length (metres) of one unit of the geometry, or one for each axis of a building stretched on its lot: the grain keeps its true size. */
  readonly metres: number | readonly [number, number, number];
  /** The panes carry `ROOM_ATTRIBUTE`: rooms are drawn behind them, and leaves in place of the sprig cards. */
  readonly rooms?: boolean;
  /**
   * False for a geometry without leaves nor hologram (`splitCuts`): nothing is cut out of its surface, so its program holds no `discard`. With one, a graphics card works out
   * every hidden pixel: half the time of a town. What has holes is drawn in two steps (`depth-first.ts`): its `outline`, then its colour where it is `seen`.
   */
  readonly cut?: boolean | 'outline' | 'seen';
  /** Seconds of the song: leaves move in the wind (frozen while the music is paused). */
  readonly time?: { value: number };
  /** The instance colour paints the `livery` faces only (a line of the metro); otherwise it tints everything, as on other kinds. */
  readonly liveryOnly?: boolean;
  /** Body motion of a living thing, GLSL on `transformed` (`swimGlsl` in `polished-materials.ts`), moved by `time`. */
  readonly motion?: { readonly key: string; readonly glsl: string };
  /** The propellers of an aircraft (`spin.ts`), GLSL on `objectNormal` and on `transformed`, turned by `time`. */
  readonly spin?: { readonly key: string; readonly normal: string; readonly glsl: string };
}

/** GLSL: the holes between the leaves of a sprig (`leaf`: its point of the picture); twigs keep their mass in the distance. */
const LEAF_HOLES = `    float lod = max(0.0, log2(max(length(dFdx(vMwRoom)), length(dFdy(vMwRoom))) * 1024.0));
    if (leaf.a * (1.0 + lod * 0.09) < 0.5) discard;`;

/** Adds the matter classes to a lit material. Uses the shared `night` light of the city: lamps burn brighter after dusk. */
export function addMatter(material: MeshStandardMaterial, { metres, liveryOnly = false, rooms = false, cut = true, time, motion, spin }: MatterOptions): void {
  const [mx, my, mz] = typeof metres === 'number' ? [metres, metres, metres] : metres;
  const names = Object.keys(MATTER) as Matter[];
  if (motion) material.userData.mwWho = true;
  // Not written in the program: else each model of the town has one of its own to compile, more than a hundred, each a stop of the picture on a phone.
  const size = { value: new Vector3(mx, my, mz) };
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uMwMetres = size;
    shader.uniforms.uMwNight = GLASS_LIGHT.night;
    shader.uniforms.uMwWet = GLASS_LIGHT.wet;
    shader.uniforms.uMwThrough = SUN_THROUGH;
    shader.uniforms.uMwNoise = { value: noiseTexture() };
    if (cut === 'outline' || cut === 'seen') shader.vertexShader = SAME_PLACE + shader.vertexShader;
    if (rooms && cut) shader.uniforms.uMwSprig = { value: sprigTexture() };
    if (time) shader.uniforms.uMwTime = time;
    shader.vertexShader =
      MW_INSTANCE_GLSL +
      (rooms ? `attribute vec2 ${ROOM_ATTRIBUTE};\nvarying vec2 vMwRoom;\nflat varying float vMwSeed;\n` : '') +
      (time ? 'uniform float uMwTime;\nflat varying float vMwWho;\n' : '') +
      (motion ? `attribute float ${WHO_ATTRIBUTE};\n` : '') +
      `uniform vec3 uMwMetres;\nattribute float ${MATTER_ATTRIBUTE};\nflat varying float vMwMatter;\nvarying vec3 vMwAt;\nvarying vec3 vMwFlat;\n` +
      shader.vertexShader
        .replace(
          '#include <color_vertex>',
          `#include <color_vertex>
  vMwMatter = ${MATTER_ATTRIBUTE};
  vMwAt = position * uMwMetres;
${rooms ? `  vMwRoom = ${ROOM_ATTRIBUTE};
  vMwSeed = 0.0;
#ifdef MW_INSTANCED
  vMwSeed = floor(mod(MW_INSTANCE_MATRIX[3].x * 7.0 + MW_INSTANCE_MATRIX[3].z * 13.0 + 1000.0, 97.0));
#endif` : ''}
  vMwFlat = normal;
#if defined(USE_COLOR) && defined(MW_INSTANCE_COLOR)
  ${liveryOnly ? `vColor.rgb = abs(${MATTER_ATTRIBUTE} - ${MATTER.livery.toFixed(1)}) < 0.5 ? color.rgb * MW_INSTANCE_COLOR : color.rgb;` : ''}
#endif`,
        )
        .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n${(time && spin?.normal) || ''}`)
        .replace('#include <begin_vertex>', time ? `#include <begin_vertex>\n${SWAY}\n${HOLO_TURN}\n${motion?.glsl ?? ''}${spin?.glsl ?? ''}` : '#include <begin_vertex>');
    // after `common`, where the shader has declared the place of the pixel in the view
    const drawings =
      (rooms ? ROOM_GLSL : '') +
      `flat varying float vMwMatter;\nvarying vec3 vMwAt;\nvarying vec3 vMwFlat;\nuniform float uMwNight;\nuniform float uMwWet;\nuniform float uMwThrough;
float mwH3(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
${NOISE_GLSL}// a grain of cells one metre / k wide, gone before it is finer than two pixels (and then not worked out)
float mwGrain(vec3 k) { vec3 q = vMwAt * k; float w = max(length(fwidth(q)), 1e-4); if (w > 0.9) return 0.0; return (mwNoise3(q) - 0.5) * (1.0 - smoothstep(0.35, 0.9, w)); }
vec3 mwLook(float m) {
${names.map((n, i) => `  ${i ? 'else ' : ''}if (m < ${(MATTER[n] + 0.5).toFixed(1)}) return ${vec3(LOOK[n])};`).join('\n')}
  return ${vec3(LOOK.plain)};
}
bool mwIs(float c) { return abs(vMwMatter - c) < 0.5; }
${WALL_GLSL}` +
      (rooms ? ASHLAR_GLSL + ROOM_BODY : '') +
      (time ? `uniform float uMwTime;\nflat varying float vMwWho;\n${rooms ? ADVERT_GLSL : ''}` : '');
    shader.fragmentShader =
      shader.fragmentShader
        .replace('#include <common>', () => `#include <common>\n${drawings}`)
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
  vec3 mwL = mwLook(vMwMatter);
  float mwBroad = mwNoise3(vMwAt * 0.9) * 0.6 + mwNoise3(vMwAt * 2.7) * 0.4 - 0.5; // weather and dust, broad and soft
  float mwFine = 0.0;
  vec3 mwBump = vec3(0.0); // how the surface leans, in the frame of the model
  if (mwIs(${MATTER.steel}.0)) mwFine = mwGrain(vec3(3.0, 160.0, 160.0)); // brushed along the vehicle
  else if (mwIs(${MATTER.wood}.0)) mwFine = mwGrain(vec3(4.0, 60.0, 60.0)) + 0.6 * mwGrain(vec3(1.5, 18.0, 18.0));
  else if (mwIs(${MATTER.cloth}.0)) mwFine = mwGrain(vec3(320.0));
  else if (mwIs(${MATTER.bark}.0)) mwFine = 1.6 * mwGrain(vec3(26.0, 5.0, 26.0)) + 0.8 * mwGrain(vec3(70.0, 22.0, 70.0));
  else if (mwIs(${MATTER.fur}.0)) { mwFine = 1.2 * mwGrain(vec3(70.0, 420.0, 420.0)) + 0.9 * mwGrain(vec3(22.0, 130.0, 130.0)); mwBump = 0.10 * vec3(0.0, mwFine, mwGrain(vec3(24.0, 150.0, 140.0))); } // the lie of the hair, nose to tail
  else if (mwIs(${MATTER.skin}.0)) { mwFine = mwGrain(vec3(16.0, 44.0, 34.0)) + 0.8 * mwGrain(vec3(90.0)); mwBump = 0.22 * vec3(mwGrain(vec3(60.0, 14.0, 20.0)), mwGrain(vec3(18.0, 52.0, 24.0)), mwGrain(vec3(20.0, 22.0, 56.0))); } // creases
  else if (mwIs(${MATTER.leather}.0)) { mwFine = 0.7 * mwGrain(vec3(260.0)) + 0.5 * mwGrain(vec3(30.0)); mwBump = 0.10 * vec3(mwGrain(vec3(420.0)), mwGrain(vec3(420.0, 390.0, 400.0)), mwGrain(vec3(380.0, 430.0, 410.0))); } // pores, and the wear of the hands
  else mwFine = mwGrain(vec3(38.0)) * 0.6 + mwGrain(vec3(140.0)) * 0.5;
  diffuseColor.rgb *= 1.0 + mwL.z * (0.30 * mwBroad + 0.34 * mwFine);
  if (mwIs(${MATTER.cast}.0)) diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.18, 0.92, 0.74), smoothstep(0.12, 0.34, mwBroad)); // a little rust and brake dust
  if (mwIs(${MATTER.crystal}.0)) { // clouds and veils inside the stone: they slide under the face as one walks past; faint steps across it
    vec3 look = normalize(vViewPosition), q = vMwAt * vec3(2.6, 1.2, 2.6) + vMwFlat * 3.0 + look * 0.8;
    float cloud = mwNoise3(q) * 0.6 + mwNoise3(q * 2.9 + look) * 0.4, veil = 1.0 - smoothstep(0.0, 0.09, abs(mwNoise3(q * 1.7 + 9.0) - 0.5));
    diffuseColor.rgb = mix(diffuseColor.rgb * (0.45 + 0.95 * cloud), vec3(0.95, 0.88, 0.97), 0.28 * veil * cloud);
    mwBump = 0.05 * vec3(0.0, mwGrain(vec3(1.5, 26.0, 1.5)), 0.0);
  }
  mwWall(diffuseColor.rgb, mwBump);
${rooms && cut ? `  if (mwIs(${MATTER.sprig}.0)) {
    vec4 leaf = texture2D(uMwSprig, vMwRoom);
${cut === 'seen' ? '' : LEAF_HOLES}
    diffuseColor.rgb *= mix(vec3(0.42, 0.50, 0.36), vec3(1.42, 1.32, 1.05), leaf.r);
  }
` : ''}${rooms ? `  vec3 mwInside = vec3(0.0);
  if (mwIs(${MATTER.room}.0)) mwInside = mwRoom(diffuseColor.rgb);
  if (mwIs(${MATTER.ashlar}.0)) mwAshlar(diffuseColor.rgb, mwBump);` : ''}
  if (mwIs(${MATTER.water}.0)) mwBump += 0.05 * vec3(mwGrain(vec3(2.4, 1.0, 3.1)) + mwGrain(vec3(7.0, 1.0, 5.0)), 0.0, mwGrain(vec3(3.3, 1.0, 2.2)) + mwGrain(vec3(5.0, 1.0, 8.0)));`,
        )
        .replace(
          '#include <roughnessmap_fragment>',
          `#include <roughnessmap_fragment>
  roughnessFactor = clamp(mwL.x + mwL.z * (0.22 * mwBroad + 0.28 * mwFine), 0.04, 1.0);
  roughnessFactor = mix(roughnessFactor, roughnessFactor * 0.45, uMwWet * step(0.0, vMwFlat.y));`,
        )
        .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n  metalnessFactor = mwL.y;')
        .replace(
          '#include <normal_fragment_maps>',
          `#include <normal_fragment_maps>
${rooms ? `  if (mwIs(${MATTER.sprig}.0)) normal = normalize(vNormal); // both sides of a leaf take the light of the crown` : ''}
  if (dot(mwBump, mwBump) > 0.0) normal = normalize(normal + mwToView(mwBump));`,
        )
        .replace(
          '#include <aomap_fragment>',
          `#include <aomap_fragment>
  if (mwIs(${MATTER.sprig}.0) || mwIs(${MATTER.leaf}.0)) { // a crown is a heap of small mirrors that look every way: no sheen over the whole of it against the sun
    reflectedLight.directSpecular *= 0.18;
    reflectedLight.indirectSpecular *= 0.30;
#if NUM_DIR_LIGHTS > 0
    if (uMwThrough > 0.0) { // a leaf against the sun glows from within, yellower than its face; the heart of the crown stays in its own shade
      float behind = saturate(dot(-normalize(vViewPosition), directionalLights[0].direction)), turned = saturate(-dot(normal, directionalLights[0].direction));
      float lets = 0.95 * pow(behind, 5.0) + 0.30 * behind * behind + 0.22 * turned;
      reflectedLight.directDiffuse += RECIPROCAL_PI * diffuseColor.rgb * vec3(1.15, 1.25, 0.42) * lets * uMwThrough * mix(directionalLights[0].color, directLight.color, 0.72);
    }
#endif
  }`,
        )
        .replace(
          '#include <emissivemap_fragment>',
          `#include <emissivemap_fragment>
  if (mwIs(${MATTER.lamp}.0)) totalEmissiveRadiance += diffuseColor.rgb * mix(0.55, 1.6, uMwNight);
  if (mwIs(${MATTER.screen}.0)) totalEmissiveRadiance += diffuseColor.rgb * 0.9;
  if (mwIs(${MATTER.glow}.0)) totalEmissiveRadiance += diffuseColor.rgb * mix(0.45, 1.25, uMwNight);
  if (mwIs(${MATTER.crystal}.0)) { // light goes through its edges and gathers in its heart
    float rim = 1.0 - abs(dot(normalize(vViewPosition), normalize(vNormal)));
    totalEmissiveRadiance += diffuseColor.rgb * (0.22 + 0.75 * rim * rim) * mix(1.0, 1.35, uMwNight);
  }
${rooms && time ? `  if (mwIs(${MATTER.advert}.0)) { totalEmissiveRadiance += mwAdvert(vMwRoom) * mix(0.80, 0.95, uMwNight); diffuseColor.rgb *= 0.05; }` : ''}
${time && cut ? `  if (mwIs(${MATTER.holo}.0)) { // scan lines up close, a plain glow from afar
    float line = vMwAt.y * 70.0 - uMwTime * 2.0, close = 1.0 - smoothstep(0.3, 0.7, fwidth(line));
${cut === 'seen' ? '' : '    if (close > 0.5 && fract(line) < 0.42) discard;'}
    float edge = 1.0 - abs(dot(normalize(vViewPosition), normalize(vNormal)));
    totalEmissiveRadiance += vec3(0.30, 0.88, 1.0) * (0.35 + 0.85 * edge) * (0.92 + 0.08 * sin(uMwTime * 31.0) * sin(uMwTime * 7.0));
    diffuseColor.rgb = vec3(0.0);
  }` : ''}
${rooms ? `  totalEmissiveRadiance += mwInside;
  if (mwIs(${MATTER.sprig}.0)) totalEmissiveRadiance += diffuseColor.rgb * vec3(0.95, 1.0, 0.6) * mix(0.10, 0.03, uMwThrough) * (1.0 - uMwNight); // the light that wanders in a crown` : ''}`,
        );
    if (cut === 'outline') {
      shader.fragmentShader = `flat varying float vMwMatter;
varying vec3 vMwAt;
${rooms ? 'varying vec2 vMwRoom;\nuniform sampler2D uMwSprig;\n' : ''}${time ? 'uniform float uMwTime;\n' : ''}void main() {
${rooms ? `  if (abs(vMwMatter - ${MATTER.sprig}.0) < 0.5) {
    vec4 leaf = texture2D(uMwSprig, vMwRoom);
${LEAF_HOLES}
  }` : ''}
${time ? `  if (abs(vMwMatter - ${MATTER.holo}.0) < 0.5) {
    float line = vMwAt.y * 70.0 - uMwTime * 2.0;
    if (smoothstep(0.3, 0.7, fwidth(line)) < 0.5 && fract(line) < 0.42) discard;
  }` : ''}
  gl_FragColor = vec4(1.0);
}`;
    }
  };
  material.customProgramCacheKey = () => `mw-matter-v11-${motion?.key ?? ''}${spin?.key ?? ''}-${liveryOnly ? 1 : 0}${rooms ? 'r' : ''}${time ? 't' : ''}${cut === true ? '' : cut || 's'}`;
}

/** The shadow of a tree has the holes of its twigs, not the squares of its cards. */
export function leafShadowMaterial(): MeshDepthMaterial {
  const material = new MeshDepthMaterial({ depthPacking: RGBADepthPacking, side: DoubleSide });
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uMwSprig = { value: sprigTexture() };
    shader.vertexShader = `attribute float ${MATTER_ATTRIBUTE};\nattribute vec2 ${ROOM_ATTRIBUTE};\nflat varying float vMwMatter;\nvarying vec2 vMwRoom;\n${shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n  vMwMatter = ${MATTER_ATTRIBUTE};\n  vMwRoom = ${ROOM_ATTRIBUTE};`)}`;
    shader.fragmentShader = `flat varying float vMwMatter;\nvarying vec2 vMwRoom;\nuniform sampler2D uMwSprig;\n${shader.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>\n  if (abs(vMwMatter - ${MATTER.sprig}.0) < 0.5 && texture2D(uMwSprig, vMwRoom).a < 0.4) discard;`)}`;
  };
  material.customProgramCacheKey = () => 'mw-leaf-shadow-v1';
  return material;
}

/** The triangles of `geometry` whose matter `mine` wants: a list of its own on the same vertices, and the lighter lists that go with it. `null` when there are none. */
function partOf(geometry: BufferGeometry, mine: (matter: number) => boolean): BufferGeometry | null {
  const matter = geometry.getAttribute(MATTER_ATTRIBUTE);
  const wanted = (v: number): boolean => mine(Math.round(matter.getX(v)));
  const take = (count: number, at: (i: number) => number): number[] => {
    const out: number[] = [];
    for (let i = 0; i + 2 < count; i += 3) if (wanted(at(i))) out.push(at(i), at(i + 1), at(i + 2));
    return out;
  };
  const { index } = geometry;
  const list = take(index ? index.count : matter.count, (i) => (index ? index.getX(i) : i));
  if (list.length === 0) return null;
  const out = new BufferGeometry();
  for (const [name, a] of Object.entries(geometry.attributes)) out.setAttribute(name, a);
  out.setIndex(new BufferAttribute(matter.count > 65535 ? Uint32Array.from(list) : Uint16Array.from(list), 1));
  const lods = bakedOf(geometry);
  if (lods) out.userData = { lods: lods.map((l) => l && Uint32Array.from(take(l.length, (i) => l[i]!))) };
  return out;
}

/** The same with vertices of its own: for a small part of a large model. */
function apart(part: BufferGeometry): BufferGeometry {
  const back = new Map<number, number>();
  const index = Array.from(part.index!.array, (v) => {
    if (!back.has(v)) back.set(v, back.size);
    return back.get(v)!;
  });
  const from = [...back.keys()];
  const out = new BufferGeometry();
  for (const [name, a] of Object.entries(part.attributes)) {
    const data = new (a.array.constructor as new (n: number) => Float32Array)(from.length * a.itemSize);
    from.forEach((v, i) => {
      for (let k = 0; k < a.itemSize; k += 1) data[i * a.itemSize + k] = a.array[v * a.itemSize + k]!;
    });
    out.setAttribute(name, new BufferAttribute(data, a.itemSize, a.normalized));
  }
  out.setIndex(index);
  const lods = bakedOf(part);
  if (lods) { // a triangle whose corner is in no list of the whole has nowhere to go
    const renamed = (list: Uint32Array): Uint32Array => {
      const kept: number[] = [];
      for (let i = 0; i < list.length; i += 3) {
        const [a, b, c] = [back.get(list[i]!), back.get(list[i + 1]!), back.get(list[i + 2]!)];
        if (a !== undefined && b !== undefined && c !== undefined) kept.push(a, b, c);
      }
      return Uint32Array.from(kept);
    };
    out.userData = { lods: lods.map((l) => l && renamed(l)) };
  }
  return out;
}

/** Splits the glass off a model: `[everything else, the panes]`; the panes are `null` when there are none. What is not glass keeps the vertices of the model. */
export function splitGlass(geometry: BufferGeometry): [BufferGeometry, BufferGeometry | null] {
  if (!hasMatter(geometry)) return [geometry, null];
  const panes = partOf(geometry, (m) => m === MATTER.glass);
  if (!panes) return [geometry, null];
  return [partOf(geometry, (m) => m !== MATTER.glass) ?? new BufferGeometry(), apart(panes)];
}

/** Leaves and holograms: the matters with holes cut in their surface (`MatterOptions.cut`). */
const isCut = (m: number): boolean => m === MATTER.sprig || m === MATTER.holo;
/** Under this share of solid triangles (a tree), splitting is not worth a draw call. */
const SOLID = 0.25;
/** `[what is solid, what has holes]`, on the same vertices; `null` for a part that is not there. A model that is nearly all leaves stays whole, with the holes. */
export function splitCuts(geometry: BufferGeometry): [BufferGeometry | null, BufferGeometry | null] {
  if (!hasMatter(geometry)) return [geometry, null];
  const cut = partOf(geometry, isCut);
  if (!cut) return [geometry, null];
  const all = geometry.index ? geometry.index.count : geometry.getAttribute('position').count;
  if (all - cut.index!.count < SOLID * all) return [null, geometry];
  return [partOf(geometry, (m) => !isCut(m)), cut];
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
