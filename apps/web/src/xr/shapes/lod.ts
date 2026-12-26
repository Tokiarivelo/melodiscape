/**
 * Level of detail for authored models at the `low` render tier (16-pico-port task 2.2): a headset draws a few hundred
 * thousand triangles, the authored models alone are millions. Quadric edge collapse (`qem.ts`) does the work; a model
 * over `QEM_INPUT_MAX` triangles is first thinned by vertex clustering on a fine cubic grid (every vertex snaps to the
 * first vertex of its cell and colour bucket, so a red roof never melts into a white wall), which keeps the collapse fast.
 * Both keep only original vertices with all their attributes (colours, uv, normals), so materials need no change.
 * Deterministic, no dependency. Coarse clustering alone smeared buildings in the Walk view: it is only the last resort.
 */
import { BufferAttribute, BufferGeometry } from 'three';
import { qemIndex } from './qem';

/** Detail of a world model: `full` (as authored) or `low` (the low render tier). */
export type ModelDetail = 'full' | 'low';

/** Most triangles one model keeps at the low detail (models under it stay as authored). */
export const LOD_MAX_TRIANGLES: Readonly<Record<Exclude<ModelDetail, 'full'>, number>> = { low: 300 };
/** The same for the realistic models with matters (vehicles one rides in: few in a world, seen from inside). */
export const LOD_MATTER_TRIANGLES = 6000;
/** Colour buckets per channel: vertices of clearly different colours never merge. */
const COLOR_BUCKETS = 6;
/** Grid sizes tried, coarse to fine (cells along the longest side of the bounding box). */
const GRID_STEPS = [4, 6, 8, 11, 15, 20, 27, 36, 48, 64, 90, 128, 180, 256];
/** Most triangles handed to the edge collapse (bigger models are clustered down to this first). */
export const QEM_INPUT_MAX = 8000;

export function triangleCount(geometry: BufferGeometry): number {
  return (geometry.index ? geometry.index.count : (geometry.attributes.position?.count ?? 0)) / 3;
}

/** Triangles `geometry` would keep at `detail` (its own count when it is already small enough). */
export function targetTriangles(geometry: BufferGeometry, detail: ModelDetail): number {
  const n = triangleCount(geometry);
  return detail === 'full' ? n : Math.min(n, LOD_MAX_TRIANGLES[detail]);
}

/** Vertices with the smallest and largest x, y and z. */
function extremeVertices(geometry: BufferGeometry): number[] {
  const pos = geometry.attributes.position!;
  const at = [0, 0, 0, 0, 0, 0];
  for (let v = 1; v < pos.count; v += 1) {
    for (let k = 0; k < 3; k += 1) {
      const x = pos.getComponent(v, k);
      if (x < pos.getComponent(at[k * 2]!, k)) at[k * 2] = v;
      if (x > pos.getComponent(at[k * 2 + 1]!, k)) at[k * 2 + 1] = v;
    }
  }
  return at;
}

/** The finest clustering of `geometry` with at most `maxTriangles` triangles (empty when even the coarsest is over). */
function finestCluster(geometry: BufferGeometry, maxTriangles: number): Uint32Array {
  let best: Uint32Array | null = null;
  for (const cells of GRID_STEPS) {
    const index = clusterIndex(geometry, cells);
    if (index.length / 3 > maxTriangles) break;
    best = index;
  }
  return best ?? new Uint32Array(0);
}

/**
 * A lighter copy of `geometry` with at most `maxTriangles` triangles; the input is not changed. Returns the input itself
 * when it already fits.
 */
export function simplifyGeometry(geometry: BufferGeometry, maxTriangles: number): BufferGeometry {
  if (triangleCount(geometry) <= maxTriangles) return geometry;
  const src = geometry.index;
  let start: ArrayLike<number> = src ? src.array : Uint32Array.from({ length: geometry.attributes.position!.count }, (_, i) => i);
  if (triangleCount(geometry) > QEM_INPUT_MAX) start = finestCluster(geometry, QEM_INPUT_MAX);
  let reduced = qemIndex(geometry, start, maxTriangles);
  if (reduced.length / 3 > maxTriangles) reduced = finestCluster(geometry, maxTriangles); // collapse blocked (flips): last resort
  // Keep only the vertices the new triangles use (memory: a clone of the result is as small as it looks).
  const index = reduced;
  const remap = new Map<number, number>();
  for (let i = 0; i < index.length; i += 1) {
    const v = index[i]!;
    let to = remap.get(v);
    if (to === undefined) {
      to = remap.size;
      remap.set(v, to);
    }
    index[i] = to;
  }
  // Plus the six extreme vertices, drawn by no triangle: the bounding box stays the authored one. The model fitters
  // scale a model by its box, so a lost spire or sign would otherwise blow the whole building up into the street.
  for (const v of extremeVertices(geometry)) if (!remap.has(v)) remap.set(v, remap.size);
  const out = new BufferGeometry();
  for (const [name, attr] of Object.entries(geometry.attributes)) {
    const size = attr.itemSize;
    const ArrayType = (attr.array as Float32Array).constructor as Float32ArrayConstructor;
    const data = new ArrayType(remap.size * size);
    for (const [from, to] of remap) for (let k = 0; k < size; k += 1) data[to * size + k] = attr.getComponent(from, k);
    out.setAttribute(name, new BufferAttribute(data, size, attr.normalized));
  }
  out.setIndex(new BufferAttribute(index, 1));
  for (const g of geometry.groups) out.addGroup(0, Infinity, g.materialIndex);
  out.computeBoundingBox();
  out.computeBoundingSphere();
  return out;
}

/** Index buffer of `geometry` with its vertices clustered on a `cells`-wide grid (degenerate and repeated triangles dropped). */
export function clusterIndex(geometry: BufferGeometry, cells: number): Uint32Array {
  const pos = geometry.attributes.position!;
  const color = geometry.attributes.color;
  geometry.computeBoundingBox();
  const box = geometry.boundingBox!;
  // Cubic cells sized on the longest side: a grid stretched per axis smeared windows and walls into fans (Walk shots).
  const step = Math.max(box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z) / cells || 1;
  const rep = new Uint32Array(pos.count);
  const seen = new Map<string, number>();
  for (let i = 0; i < pos.count; i += 1) {
    const cx = Math.floor((pos.getX(i) - box.min.x) / step);
    const cy = Math.floor((pos.getY(i) - box.min.y) / step);
    const cz = Math.floor((pos.getZ(i) - box.min.z) / step);
    let key = `${cx},${cy},${cz}`;
    if (color) {
      const q = (v: number) => Math.min(COLOR_BUCKETS - 1, Math.floor(v * COLOR_BUCKETS));
      key += `|${q(color.getX(i))},${q(color.getY(i))},${q(color.getZ(i))}`;
    }
    const at = seen.get(key);
    if (at === undefined) {
      seen.set(key, i);
      rep[i] = i;
    } else rep[i] = at;
  }
  const src = geometry.index;
  const n = src ? src.count : pos.count;
  const out: number[] = [];
  const faces = new Set<string>();
  for (let t = 0; t + 2 < n; t += 3) {
    const a = rep[src ? src.getX(t) : t]!;
    const b = rep[src ? src.getX(t + 1) : t + 1]!;
    const c = rep[src ? src.getX(t + 2) : t + 2]!;
    if (a === b || b === c || a === c) continue;
    // The same face twice (same winding) once clustered: keep one.
    const lo = Math.min(a, b, c);
    const face = lo === a ? `${a},${b},${c}` : lo === b ? `${b},${c},${a}` : `${c},${a},${b}`;
    if (faces.has(face)) continue;
    faces.add(face);
    out.push(a, b, c);
  }
  return Uint32Array.from(out);
}

/** Detail of the world's models at a render tier. */
export function modelDetailOf(quality: 'high' | 'low'): ModelDetail {
  return quality === 'low' ? 'low' : 'full';
}
