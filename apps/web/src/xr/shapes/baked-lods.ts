/**
 * Lighter lists of triangles worked out beforehand (`scripts/blender/lods/build.mjs`), one file beside each model (`village_well.lod`): its shape within 8 mm, 3 cm, 15 cm and
 * 50 cm of the true one. The vertices stay those of the model. A phone reads them ready made: simplifying a town takes it half a minute.
 */
import type { BufferGeometry } from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

/** Fine, mid, far, mass; `null`: that level would save nothing, the one before it goes on. */
export type BakedLists = readonly (Uint32Array | null)[];

interface Head {
  readonly vertices: number;
  readonly triangles: number;
  readonly levels: readonly (readonly [count: number, bytes: number] | null)[];
}

/** The lists of a file; `null` when it is not one, or was made from another state of the model. */
export async function readLists(data: ArrayBuffer, model: { readonly vertices: number; readonly triangles: number }): Promise<BakedLists | null> {
  try {
    const long = new DataView(data).getUint32(0, true);
    const head = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, long))) as Head;
    if (head.vertices !== model.vertices || head.triangles !== model.triangles) return null;
    await MeshoptDecoder.ready;
    let at = 4 + long;
    return head.levels.map((level) => {
      if (!level) return null;
      const [count, bytes] = level;
      const out = new Uint8Array(count * 4);
      MeshoptDecoder.decodeGltfBuffer(out, count, 4, new Uint8Array(data, at, bytes), 'TRIANGLES');
      at += bytes;
      return new Uint32Array(out.buffer);
    });
  } catch {
    return null; // drawn as the file ranks its parts
  }
}

/** The lists a geometry carries, for its own vertices. */
export const bakedOf = (geometry: BufferGeometry): BakedLists | null => (geometry.userData.lods as BakedLists | undefined) ?? null;

/** Gives `geometry` the lists of the file beside its model, when there is one. */
export async function withBakedLists(geometry: BufferGeometry, url: string): Promise<BufferGeometry> {
  if (!geometry.index) return geometry;
  try {
    const answer = await fetch(url);
    if (!answer.ok) return geometry;
    const lods = await readLists(await answer.arrayBuffer(), { vertices: geometry.getAttribute('position').count, triangles: geometry.index.count / 3 });
    if (lods) geometry.userData = { ...geometry.userData, lods };
  } catch {
    // no such file, or no network: the ranks of its parts do
  }
  return geometry;
}
