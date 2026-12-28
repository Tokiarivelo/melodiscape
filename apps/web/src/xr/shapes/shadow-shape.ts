/**
 * The shape a model shows to the sun. A point of the shadow map is as wide as a hand, so the bolts of a wheel cost triangles and
 * change nothing: the corners of a model are gathered in cells of that size, and what falls flat is dropped (a car: 211,000
 * triangles, a few thousand for its shadow). Only the list of triangles is new; the vertices are those of the model.
 * Models too large for the grid (buildings) keep their own list.
 */
import type { BufferGeometry } from 'three';

/** Real metres of a cell, for what stands near the viewer and for the rest: less than a point of the map, less than the room `SunShadow` leaves between a face and its own shadow. */
export const SHADOW_CELL_M = [0.075, 0.15] as const;
/** Most cells along a side: beyond, the model is large and its triangles are too. */
const CELLS = 256;
/** Fewer triangles than that are not worth the work. */
const WORTH = 1500;

/**
 * The triangles of `geometry` for its shadow, `metres` being the real length of one of its units; `null` when its own list is as good.
 * Every corner moves by less than a cell; the winding is lost (a shadow is drawn from both sides).
 */
export function shadowIndex(geometry: BufferGeometry, metres: number, cell: number): Uint32Array | null {
  const { index } = geometry;
  const at = geometry.getAttribute('position');
  if (!index || !at || index.count / 3 < WORTH) return null;
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < index.count; i += 1) {
    const v = index.getX(i);
    for (let k = 0; k < 3; k += 1) {
      const x = at.getComponent(v, k);
      if (x < min[k]!) min[k] = x;
      if (x > max[k]!) max[k] = x;
    }
  }
  const step = cell / metres;
  if (!(step > 0) || Math.max(max[0]! - min[0]!, max[1]! - min[1]!, max[2]! - min[2]!) / step >= CELLS) return null;
  const first = new Map<number, number>();
  const own: number[] = []; // the vertex that stands for each cell
  const rank = new Int32Array(at.count).fill(-1);
  const gathered = (v: number): number => {
    if (rank[v]! >= 0) return rank[v]!;
    const key = (Math.floor((at.getX(v) - min[0]!) / step) * CELLS + Math.floor((at.getY(v) - min[1]!) / step)) * CELLS + Math.floor((at.getZ(v) - min[2]!) / step);
    let to = first.get(key);
    if (to === undefined) {
      to = own.length;
      own.push(v);
      first.set(key, to);
    }
    return (rank[v] = to);
  };
  const cells = index.count; // more than there can be
  const drawn = new Set<number>();
  const out: number[] = [];
  for (let t = 0; t + 2 < index.count; t += 3) {
    const a = gathered(index.getX(t));
    const b = gathered(index.getX(t + 1));
    const c = gathered(index.getX(t + 2));
    if (a === b || b === c || a === c) continue;
    const lo = Math.min(a, b, c);
    const hi = Math.max(a, b, c);
    const face = (lo * cells + (a + b + c - lo - hi)) * cells + hi;
    if (cells < 200_000) { // the number stays exact
      if (drawn.has(face)) continue;
      drawn.add(face);
    }
    out.push(own[a]!, own[b]!, own[c]!);
  }
  return out.length < 0.8 * index.count ? Uint32Array.from(out) : null;
}

/** Rest between two turns, and work of one turn (ms): one large model, or many small ones. Not `requestIdleCallback`: a slow machine drawing a town is never idle, and it is the one that needs this. */
const REST_MS = 60;
const TURN_MS = 6;
const waiting: (() => void)[] = [];
let asleep = true;
function turn(): void {
  const end = performance.now() + TURN_MS;
  do waiting.shift()?.();
  while (waiting.length > 0 && performance.now() < end);
  if (waiting.length > 0) setTimeout(turn, REST_MS); // arch-allow: timer — spreads the work between pictures, never syncs playback
  else asleep = true;
}
/** Does `job` a little later, between two pictures: a shadow with too many triangles meanwhile harms nobody. */
export function whenFree(job: () => void): void {
  waiting.push(job);
  if (!asleep) return;
  asleep = false;
  setTimeout(turn, REST_MS); // arch-allow: timer — spreads the work between pictures, never syncs playback
}
