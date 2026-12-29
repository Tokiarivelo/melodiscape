/**
 * Where a walk through a city begins: a pavement from which one sees the town at its best. The street opens in front, houses stand on both sides, the towers rise at its end,
 * and the metro neither runs overhead nor bars the view. Pure: the same city, the same place.
 */
import { BUILDING_TYPES } from './building-types';
import type { City, Lot } from './city';
import { metroLines, type RailLine } from './transit';

export interface Viewpoint {
  /** Plate units. */
  readonly x: number;
  readonly z: number;
  /** Radians; 0 looks towards -z, as `walk-camera.ts`. */
  readonly yaw: number;
}

/** Real metres in one plate unit of a planned city. */
const METRES = 10;
/** Half the width of the view that is judged (radians). */
const HALF_VIEW = 0.6;
/** Nothing may stand nearer than that in the middle of the view (plate units). */
const OPEN = 1.6;
/** The metro must be at least this far from the viewer, and further than that where one looks. */
const FROM_METRO = 1.2;
const METRO_VIEW = 4;
const TOWER_M = 70;

interface Block {
  readonly x: number;
  readonly z: number;
  /** Half its width. */
  readonly r: number;
  /** Height, plate units. */
  readonly h: number;
}

const blockOf = (lot: Lot): Block => {
  const type = BUILDING_TYPES[lot.variant];
  return { x: lot.x, z: lot.z, r: (lot.side ?? 0.8) / 2, h: (type?.h ?? 12) / METRES };
};

/** Distance along the look `(dx, dz)` at which it meets a round of radius `r`, or infinity. */
function meets(px: number, pz: number, dx: number, dz: number, b: { x: number; z: number; r: number }): number {
  const [ox, oz] = [b.x - px, b.z - pz];
  const along = ox * dx + oz * dz;
  if (along <= 0) return Infinity;
  const off = Math.abs(ox * dz - oz * dx);
  return off < b.r ? along - Math.sqrt(b.r * b.r - off * off) : Infinity;
}

const metroDistance = (line: RailLine, x: number, z: number): number => {
  const [along, across] = line.axis === 'x' ? [x, z] : [z, x];
  return Math.hypot(across - line.at, Math.max(0, line.from - along, along - line.to));
};

/** Distance along the look at which it passes under a line of the metro, or infinity. */
function metroAcross(line: RailLine, px: number, pz: number, dx: number, dz: number): number {
  const [p, d, q, e] = line.axis === 'x' ? [pz, dz, px, dx] : [px, dx, pz, dz];
  if (Math.abs(d) < 1e-4) return Infinity;
  const s = (line.at - p) / d;
  const at = q + e * s;
  return s > 0 && at >= line.from && at <= line.to ? s : Infinity;
}

interface Spot extends Viewpoint {
  readonly score: number;
}

/** What one sees from `(x, z)`, looking at the towers: the more of them above the roofs, and the opener the street, the better. `null`: nobody can stand there. */
function judge(x: number, z: number, looks: number, { city, blocks, lines, middle }: { city: City; blocks: readonly Block[]; lines: readonly RailLine[]; middle: { x: number; z: number } }): Spot | null {
  if (Math.hypot(x, z) > 0.85 * city.limit || Math.hypot(x - middle.x, z - middle.z) < 2.5) return null;
  if (lines.some((l) => metroDistance(l, x, z) < FROM_METRO)) return null;
  const yaw = Math.atan2(x - middle.x, z - middle.z);
  const [ax, az] = [-Math.sin(yaw), -Math.cos(yaw)];
  const near: (Block & { d: number })[] = [];
  for (const b of blocks) {
    const [ox, oz] = [b.x - x, b.z - z];
    const d = Math.hypot(ox, oz);
    if (d < b.r + 0.15) return null;
    if (ox * ax + oz * az > 0.5 * d) near.push({ ...b, d }); // what is before the eye
  }
  near.sort((a, b) => a.d - b.d);
  let score = 0;
  for (const { x: tx, z: tz } of city.gardens) { // a crown before the eye hides the town
    const [ox, oz] = [tx - x, tz - z];
    const d = Math.hypot(ox, oz);
    if (d < 0.35) return null;
    if (d < 1.4 && ox * ax + oz * az > 0.95 * d) score -= 4;
  }
  for (let k = 0; k < looks; k += 1) {
    const turn = (k / (looks - 1) - 0.5) * 2 * HALF_VIEW;
    const [dx, dz] = [-Math.sin(yaw + turn), -Math.cos(yaw + turn)];
    const central = Math.abs(turn) < 0.22;
    let first = Infinity;
    let hidden = 0; // how high the nearer houses reach, as a slope
    for (const b of near) {
      const d = meets(x, z, dx, dz, b);
      if (d === Infinity) continue;
      first = Math.min(first, d);
      const slope = Math.min(1, b.h / Math.max(0.3, d));
      if (slope <= hidden) continue;
      if (b.h * METRES >= TOWER_M) score += slope - hidden; // the part of the tower above what is before it
      hidden = slope;
    }
    if (central && first < OPEN) score -= 6;
    if (!central && first > 0.8 && first < 3.5) score += 0.35; // houses that frame the street
    if (lines.some((l) => metroAcross(l, x, z, dx, dz) < METRO_VIEW)) score -= 2;
  }
  return { x, z, yaw, score: score / looks };
}

const found = new WeakMap<City, Viewpoint | null>();

/** The best place of the city, `null` for one without a grid of streets (the walk then begins on the nearest road). A quick look everywhere, then a careful one round the best places. */
export function viewpointOf(city: City): Viewpoint | null {
  const kept = found.get(city);
  if (kept !== undefined) return kept;
  const blocks = city.lots.map(blockOf);
  const towers = blocks.filter((b) => b.h * METRES >= TOWER_M);
  const sum = (of: (b: Block) => number): number => towers.reduce((s, b) => s + of(b), 0) / Math.max(1, towers.length);
  const seen = { city, blocks, lines: metroLines(city), middle: { x: sum((b) => b.x), z: sum((b) => b.z) } };
  const better = (a: Spot, b: Spot): number => b.score - a.score || a.x - b.x || a.z - b.z;
  const quick: (Spot & { axis: 'x' | 'z' })[] = [];
  for (const { axis, at } of towers.length > 0 ? city.streets : []) {
    const pavement = (axis === 'x' ? city.streetHalf : city.avenueHalf) + city.sidewalk / 2;
    for (let s = -0.85 * city.limit; s <= 0.85 * city.limit; s += 1.2) {
      for (const side of [-pavement, pavement]) {
        const spot = axis === 'x' ? judge(s, at + side, 5, seen) : judge(at + side, s, 5, seen);
        if (spot) quick.push({ ...spot, axis });
      }
    }
  }
  const careful = quick.sort(better).slice(0, 8).flatMap(({ x, z, axis }) => [-0.6, -0.3, 0, 0.3, 0.6].map((d) => (axis === 'x' ? judge(x + d, z, 15, seen) : judge(x, z + d, 15, seen))));
  const best = careful.filter((s) => s !== null).sort(better)[0];
  const view = best ? { x: best.x, z: best.z, yaw: best.yaw } : null;
  found.set(city, view);
  return view;
}
