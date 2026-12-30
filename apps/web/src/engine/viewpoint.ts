/**
 * Where a walk through a city begins: a pavement from which one sees the town at its best. The street opens in front, houses stand on both sides, the towers rise at its end,
 * and the metro neither runs overhead nor bars the view. Pure: the same city, the same place.
 */
import { BUILDING_TYPES } from './building-types';
import { lampSpots, type City, type LampSpot, type Lot } from './city';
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
/** The looks of one place: a fan of `LOOKS`, `STEP` radians apart, wider than the view so that several directions can be compared. */
const LOOKS = 17;
const STEP = 0.14;
/** Half the width of the view that is judged, in looks (0.56 rad), and of its middle, all that an upright phone shows. */
const HALF_VIEW = 4;
const MIDDLE = 1;
/** Nothing may stand nearer than that in the middle of the view (plate units). */
const OPEN = 1.6;
/** Nobody stands nearer to a mast than that, even behind the back (plate units). */
const AGAINST = 0.08;
/** The metro must be at least this far from the viewer; seen across the view it costs its apparent size. */
const FROM_METRO = 1.2;
const METRO_COST = 9;
const TOWER_M = 70;
/** What a tower on the skyline is worth, whatever its height: many of them side by side make the picture. */
const SKYLINE = 0.9;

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

/** What one sees from `(x, z)`: the more towers above the roofs, and the opener the street, the better; the direction is the best one round the towers. `null`: nobody can stand there. */
function judge(x: number, z: number, { city, blocks, lamps, lines, middle }: { city: City; blocks: readonly Block[]; lamps: readonly LampSpot[]; lines: readonly RailLine[]; middle: { x: number; z: number } }): Spot | null {
  if (Math.hypot(x, z) > 0.85 * city.limit || Math.hypot(x - middle.x, z - middle.z) < 2.5) return null;
  if (lines.some((l) => metroDistance(l, x, z) < FROM_METRO)) return null;
  const towards = Math.atan2(x - middle.x, z - middle.z);
  const [ax, az] = [-Math.sin(towards), -Math.cos(towards)];
  const near: Block[] = [];
  for (const b of blocks) {
    const [ox, oz] = [b.x - x, b.z - z];
    const d = Math.hypot(ox, oz);
    if (d < b.r + 0.15) return null;
    if (ox * ax + oz * az > 0.2 * d - b.r) near.push(b); // what the fan can meet
  }
  const yawOf = (k: number): number => towards + (k - (LOOKS - 1) / 2) * STEP;
  /** Something slender right before the eye, by look: a crown, a mast, a signal, a street lamp, a billboard. Nobody stands within `keep` of one that is before them, nor against one behind. */
  const barred = new Float64Array(LOOKS);
  const bar = (things: readonly { x: number; z: number }[], keep: number, reach: number, cost: number): boolean => {
    for (const { x: tx, z: tz } of things) {
      const [ox, oz] = [tx - x, tz - z];
      const d = Math.hypot(ox, oz);
      if (d < (ox * ax + oz * az > 0 ? keep : AGAINST)) return false;
      if (d > reach) continue;
      const turn = Math.atan2(-ox, -oz) - towards;
      const k = Math.round(Math.atan2(Math.sin(turn), Math.cos(turn)) / STEP + (LOOKS - 1) / 2);
      if (k >= 0 && k < LOOKS) barred[k]! += cost;
    }
    return true;
  };
  if (!bar(city.gardens, 0.35, 1.4, 4) || !bar(city.lights, 0.2, 1.1, 5) || !bar(city.roadside, 0.2, 1.1, 5) || !bar(lamps, 0.2, 1.1, 5)) return null;
  const towers = new Float64Array(LOOKS);
  const metro = new Float64Array(LOOKS);
  const open = new Float64Array(LOOKS);
  for (let k = 0; k < LOOKS; k += 1) {
    const [dx, dz] = [-Math.sin(yawOf(k)), -Math.cos(yawOf(k))];
    const met = near.map((b) => ({ d: meets(x, z, dx, dz, b), h: b.h })).filter((b) => b.d !== Infinity).sort((a, b) => a.d - b.d);
    let hidden = 0; // how high the nearer houses reach, as a slope
    let tower = 0;
    for (const { d, h } of met) {
      const slope = Math.min(1, h / Math.max(0.3, d));
      if (slope <= hidden) continue;
      if (h * METRES >= TOWER_M) tower += slope - hidden; // the part of the tower above what is before it
      hidden = slope;
    }
    if (tower > 0.04) towers[k] = tower + SKYLINE;
    open[k] = met[0]?.d ?? Infinity;
    for (const l of lines) {
      const s = metroAcross(l, x, z, dx, dz);
      const slope = (l.height * city.transitScale) / s;
      if (s !== Infinity && !met.some((b) => b.d < s && b.h / b.d > slope)) metro[k]! += Math.min(4, METRO_COST / s); // houses may hide it
    }
  }
  let best: Spot | null = null;
  for (let c = HALF_VIEW; c < LOOKS - HALF_VIEW; c += 1) {
    let score = 0;
    for (let k = c - HALF_VIEW; k <= c + HALF_VIEW; k += 1) {
      const central = Math.abs(k - c) <= MIDDLE;
      score += (central ? 2.4 : 0.8) * towers[k]! - (central ? 1.6 : 0.6) * metro[k]! - (central ? 1 : 0.3) * barred[k]!;
      if (central && open[k]! < OPEN) score -= 9;
      if (!central && open[k]! > 0.8 && open[k]! < 3.5) score += 0.35; // houses that frame the street
    }
    if (!best || score > best.score) best = { x, z, yaw: yawOf(c), score };
  }
  return best;
}

const found = new WeakMap<City, Viewpoint | null>();

/** The best place of the city, `null` for one without a grid of streets (the walk then begins on the nearest road). A look from every pavement, then from closer steps round the best places. */
export function viewpointOf(city: City): Viewpoint | null {
  const kept = found.get(city);
  if (kept !== undefined) return kept;
  const blocks = city.lots.map(blockOf);
  const towers = blocks.filter((b) => b.h * METRES >= TOWER_M);
  const sum = (of: (b: Block) => number): number => towers.reduce((s, b) => s + of(b), 0) / Math.max(1, towers.length);
  const seen = { city, blocks, lamps: lampSpots(city), lines: metroLines(city), middle: { x: sum((b) => b.x), z: sum((b) => b.z) } };
  const better = (a: Spot, b: Spot): number => b.score - a.score || a.x - b.x || a.z - b.z;
  const quick: (Spot & { axis: 'x' | 'z' })[] = [];
  for (const { axis, at } of towers.length > 0 ? city.streets : []) {
    const pavement = (axis === 'x' ? city.streetHalf : city.avenueHalf) + city.sidewalk / 2;
    for (let s = -0.85 * city.limit; s <= 0.85 * city.limit; s += 1.2) {
      for (const side of [-pavement, pavement]) {
        const spot = axis === 'x' ? judge(s, at + side, seen) : judge(at + side, s, seen);
        if (spot) quick.push({ ...spot, axis });
      }
    }
  }
  const careful = quick.sort(better).slice(0, 8).flatMap(({ x, z, axis }) => [-0.6, -0.3, 0, 0.3, 0.6].map((d) => (axis === 'x' ? judge(x + d, z, seen) : judge(x, z + d, seen))));
  const best = careful.filter((s) => s !== null).sort(better)[0];
  const view = best ? { x: best.x, z: best.z, yaw: best.yaw } : null;
  found.set(city, view);
  return view;
}
