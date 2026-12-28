/** The geometry of a file exactly as the app has it in hand (same vertices, same order), for `build.mjs`. */
import { mergedGeometry, modelLoader, modelPartsOf } from '@/xr/shapes/model-parts';
import { lodLists } from '@/xr/shapes/lod-twins';
import { hasMatter, MATTER, MATTER_ATTRIBUTE } from '@/xr/shapes/matter-shading';

export async function raw(data: ArrayBuffer) {
  const { scene } = await modelLoader().parseAsync(data, '');
  const model = modelPartsOf(scene);
  const geometry = model && mergedGeometry(model);
  if (!geometry || !hasMatter(geometry) || !geometry.index) return null;
  const position = geometry.getAttribute('position').array as Float32Array;
  return { position, normal: geometry.getAttribute('normal')?.array as Float32Array, matter: Array.from(geometry.getAttribute(MATTER_ATTRIBUTE).array, Math.round), lists: lodLists(geometry), triangles: geometry.index.count / 3 };
}
/** Leaves are cards with holes: a card is never simplified, and never taken for a crumb. */
export const LEAVES: readonly number[] = [MATTER.leaf, MATTER.sprig];
