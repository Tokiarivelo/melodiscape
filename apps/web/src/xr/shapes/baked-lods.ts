/**
 * Lighter lists of triangles worked out beforehand (`scripts/blender/lods/build.mjs`), one file beside each model (`village_well.lod`): its shape within 8 mm, 3 cm, 15 cm and
 * 50 cm of the true one. The vertices stay those of the model. A phone reads them ready made: simplifying a town takes it half a minute.
 */
import { BufferAttribute, BufferGeometry } from 'three';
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

/**
 * The model of the light tier: its shape within 8 mm is all it has, for a phone does not show less, and the vertices that no list uses are gone (a car goes from 194,000 to
 * 36,000). `ranks`: the triangles by the rank of their part (`lodLists`), for the levels that are not in the file. The geometry itself when its lists save nothing up close.
 */
export function lightened(geometry: BufferGeometry, ranks: readonly (readonly number[])[], rankName: string): BufferGeometry {
  const lods = bakedOf(geometry);
  const { index } = geometry;
  if (!lods?.[0] || !index) return geometry;
  const whole = lods[0];
  let before: ArrayLike<number> = whole;
  const rest = lods.slice(1).map((list, k) => { // as `levelsOf` chooses them: the ranks only where they draw less than the level before
    const rank = ranks[Math.min(k + 1, ranks.length - 1)]!;
    const chosen = list ?? (rank.length < before.length * 0.9 ? rank : null);
    if (chosen) before = chosen;
    return chosen;
  });
  const to = new Int32Array(geometry.getAttribute('position').count).fill(-1);
  let count = 0;
  for (const list of [whole, ...rest]) for (let i = 0; i < (list?.length ?? 0); i += 1) if (to[list![i]!]! < 0) to[list![i]!] = count++;
  const out = new BufferGeometry();
  for (const [name, a] of Object.entries(geometry.attributes)) {
    if (name === rankName) continue; // the lists say it all
    const data = new (a.array.constructor as new (n: number) => Float32Array)(count * a.itemSize);
    to.forEach((at, v) => {
      if (at >= 0) for (let k = 0; k < a.itemSize; k += 1) data[at * a.itemSize + k] = a.array[v * a.itemSize + k]!;
    });
    out.setAttribute(name, new BufferAttribute(data, a.itemSize, a.normalized));
  }
  const renamed = (list: ArrayLike<number>) => Uint32Array.from(list, (v) => to[v]!);
  out.setIndex(new BufferAttribute(count > 65535 ? renamed(whole) : Uint16Array.from(renamed(whole)), 1));
  out.userData = { ...geometry.userData, lods: [null, ...rest.map((list) => list && renamed(list))] };
  return out;
}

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
