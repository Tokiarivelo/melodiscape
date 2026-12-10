/**
 * Forged objects as world models (spec 18 task 11.1, plan i47 § 3.3 "Place in a world"): a finished object of the Music
 * Forge becomes an authored model kind `recipe:forge_<id>` that polished worlds draw like any GLB of `/models`.
 * Houses, the lighthouse and the music box are made from their procedural `music-world.build.v1` builders at their final
 * pose (every part in place, colours as vertex colours); figurines come from their own baked GLB
 * (`/forge/<id>/model.glb`, one mesh with vertex colours). Pure data, nothing executed; no file is added to `/models`.
 */
import { BoxGeometry, Color, CylinderGeometry, Euler, Float32BufferAttribute, Matrix4, Quaternion, Vector3, type BufferGeometry } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { cottage } from '@/engine/forge/cottage';
import { lighthouse } from '@/engine/forge/lighthouse';
import { musicBox } from '@/engine/forge/music-box';
import { townhouse } from '@/engine/forge/townhouse';
import type { Build } from '@/templates/generated';
import type { ModelPart, ModelParts } from './model-parts';

/** File names of forged objects start with this (never a GLB of `/models`). */
export const FORGE_MODEL_PREFIX = 'forge_';

/** Where the parts of a forged model come from. */
export type ForgeModelSource = { readonly type: 'build'; readonly build: () => Build } | { readonly type: 'glb'; readonly url: string };

/** Forge catalog id to its model source. The lion study has no authored model (only a carved field): it is not placeable. */
const SOURCES: Readonly<Record<string, ForgeModelSource>> = {
  'iron-warden': { type: 'glb', url: '/forge/iron-warden/model.glb' },
  'lyra-strand': { type: 'glb', url: '/forge/lyra-strand/model.glb' },
  bassbreaker: { type: 'glb', url: '/forge/bassbreaker/model.glb' },
  'echo-fox': { type: 'glb', url: '/forge/echo-fox/model.glb' },
  'hollow-regent': { type: 'glb', url: '/forge/hollow-regent/model.glb' },
  cottage: { type: 'build', build: cottage },
  lighthouse: { type: 'build', build: lighthouse },
  townhouse: { type: 'build', build: townhouse },
  'music-box': { type: 'build', build: musicBox },
};

/** Forge catalog ids that can stand in a world. */
export const PLACEABLE_FORGE_OBJECTS: readonly string[] = Object.keys(SOURCES);

/** Model file name of a forge object (`music-box` → `forge_music_box`), or `null` when it cannot be placed. */
export function forgeModelFile(objectId: string): string | null {
  return objectId in SOURCES ? `${FORGE_MODEL_PREFIX}${objectId.replace(/-/g, '_')}` : null;
}

/** World kind of a forge object (`recipe:forge_cottage`), or `null` when it cannot be placed. */
export function forgeKind(objectId: string): string | null {
  const file = forgeModelFile(objectId);
  return file ? `recipe:${file}` : null;
}

/** Placed-object scale of a forged landmark: a figurine stands as a statue, a house or a machine at village size. */
export function forgeLandmarkScale(file: string): number {
  return forgeModelSource(file)?.type === 'glb' ? 2 : 1.5;
}

export const isForgeModel = (file: string): boolean => file.startsWith(FORGE_MODEL_PREFIX);

/** The source of a forge model file, or `null` for any other file. */
export function forgeModelSource(file: string): ForgeModelSource | null {
  if (!isForgeModel(file)) return null;
  const id = file.slice(FORGE_MODEL_PREFIX.length).replace(/_/g, '-');
  return SOURCES[id] ?? null;
}

const UNIT_BOX = new BoxGeometry(1, 1, 1).toNonIndexed();
const UNIT_CYLINDER = new CylinderGeometry(0.5, 0.5, 1, 16).toNonIndexed();

/** One build part at its final pose (the same transform as the forge's build view at progress 1), with its colour. */
function partGeometry(part: Build['parts'][number], color: Color): BufferGeometry {
  const g = (part.primitive === 'cylinder' ? UNIT_CYLINDER : UNIT_BOX).clone();
  const m = new Matrix4().compose(
    new Vector3(part.position.x, part.position.y, part.position.z),
    new Quaternion().setFromEuler(new Euler(part.rotationX, part.rotationY, 0)),
    new Vector3(part.size.x, part.size.y, part.size.z),
  );
  g.applyMatrix4(m);
  g.deleteAttribute('uv');
  color.set(part.color); // linear, like the vertex colours of an exported GLB
  const rgb = new Float32Array(g.getAttribute('position').count * 3);
  for (let i = 0; i < rgb.length; i += 3) {
    rgb[i] = color.r;
    rgb[i + 1] = color.g;
    rgb[i + 2] = color.b;
  }
  g.setAttribute('color', new Float32BufferAttribute(rgb, 3));
  return g;
}

/**
 * The finished build object as model parts: one part per stage (`walls`, `roof`…), so the object editor lists a handful
 * of named parts it can recolour or move, and the runtime merges them into one geometry like any GLB.
 */
export function buildModelParts(build: Build): ModelParts {
  const color = new Color();
  const parts: ModelPart[] = [];
  for (const stage of build.stages) {
    const pieces = build.parts.filter((p) => p.stage === stage.id).map((p) => partGeometry(p, color));
    if (pieces.length === 0) continue;
    const geometry = mergeGeometries(pieces);
    for (const piece of pieces) piece.dispose();
    if (!geometry) continue;
    parts.push({ name: stage.id, geometry, material: '', baseColor: null, morphs: [] });
  }
  return { parts, anchors: [], morphNames: [] };
}
