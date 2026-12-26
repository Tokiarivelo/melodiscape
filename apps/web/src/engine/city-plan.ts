/**
 * The plan of a real city, block by block (skill `city-plan`). No street of a real town repeats one house, and no block is a chessboard:
 *
 *  1. **Streets** at uneven distances (`unevenLines`): short blocks in the middle, long ones outside.
 *  2. **Quarters** (`quarterOf`): towers in the middle, a ring and two avenues of shops round them, then sectors with a character of
 *     their own: old town, terraces, blocks of flats, workshops by the water; houses with gardens at the edge.
 *  3. **Public buildings first**: a school, a hospital, a museum… each in the block that suits it best (`placeCivic`).
 *  4. **Blocks built along their streets** (`layBlock`): every building at its real size, its front on the pavement, wall to wall where the
 *     quarter is dense, with gardens between where it is not; the heart of the block stays a court with trees.
 *  5. **A dealer** (`Dealer`) picks what comes next: never the type of a neighbour, rather one not seen for long, and at most `max` of the
 *     rare ones, so that a walk down any street meets one different building after another.
 *
 * Pure in the seed: same town every time. Lengths here are metres; `METRES` turns them into plate units.
 */
import { BUILDING_TYPES, type BuildingType, type CityZone } from './building-types';
import { hashSeed, mulberry32 } from './prng';

/** Metres in one plate unit of a planned city: a street of 0.3 is 12 m wide, a pavement of 0.1 is 4 m. */
export const METRES = 40;

export interface QuarterSpec {
  /** Share of the plots built upon; the others are small gardens or yards. */
  readonly built: number;
  /** Room between two neighbours, metres (0 to 0: wall to wall). */
  readonly gap: readonly [number, number];
  /** From the pavement to the front of the house, metres. */
  readonly back: number;
  /** Share of the blocks that are parks. */
  readonly park: number;
  /** Trees in the court of a block, for 1000 square metres. */
  readonly trees: number;
  /** Only the two long sides are built (rows of houses back to back, gardens between). */
  readonly rows?: true;
}

export const QUARTERS: Readonly<Record<CityZone, QuarterSpec>> = {
  downtown: { built: 0.96, gap: [3, 9], back: 1.5, park: 0, trees: 1.2 },
  commercial: { built: 0.97, gap: [0, 0.4], back: 0, park: 0.08, trees: 1.5 },
  oldtown: { built: 0.97, gap: [0, 0.3], back: 0, park: 0.08, trees: 2 },
  residential: { built: 0.9, gap: [4, 10], back: 2.5, park: 0.18, trees: 4 },
  terrace: { built: 0.95, gap: [0, 0.6], back: 1.5, park: 0.14, trees: 4, rows: true },
  suburb: { built: 0.88, gap: [6, 13], back: 4, park: 0.2, trees: 6 },
  garden: { built: 0.92, gap: [2, 5], back: 2, park: 0.18, trees: 5 },
  works: { built: 0.9, gap: [4, 9], back: 2, park: 0.05, trees: 1 },
};

/** Distances between streets: `n` steps that add up to `span`, none the same; short in the middle, long outside. */
export function unevenLines(seed: number, tag: string, from: number, span: number, n: number): number[] {
  const rng = mulberry32(hashSeed(seed, `lines:${tag}`));
  const weights = Array.from({ length: n }, (_, i) => {
    const out = Math.abs((i + 0.5) / n - 0.5) * 2;
    return 0.74 + 0.42 * out + 0.4 * rng();
  });
  const sum = weights.reduce((a, b) => a + b, 0);
  const lines = [from];
  let at = from;
  for (const w of weights) lines.push((at += (w / sum) * span));
  lines[n] = from + span;
  return lines;
}

/** What lies round the middle, by direction: each city deals the sectors in its own order. */
const SECTORS: readonly CityZone[] = ['oldtown', 'residential', 'terrace', 'works', 'residential', 'garden', 'terrace', 'oldtown'];

/** The quarter of the point `(x, z)`; `reach` is the radius of the town, `onAvenue`: the block lies on one of the two main avenues. */
export function quarterOf(seed: number, x: number, z: number, reach: number, onAvenue: boolean): CityZone {
  const far = Math.hypot(x, z) / reach;
  if (far < 0.24) return 'downtown';
  if (far < 0.4 || (onAvenue && far < 0.86)) return 'commercial';
  const rng = mulberry32(hashSeed(seed, 'sectors'));
  const first = Math.floor(rng() * SECTORS.length);
  const mirrored = rng() < 0.5;
  // The border of a sector is not a ray: it bends with the distance.
  const a = (Math.atan2(z, x) / (2 * Math.PI) + 1 + 0.05 * Math.sin(far * 9 + seed)) % 1;
  const n = Math.floor((mirrored ? 1 - a : a) * SECTORS.length) % SECTORS.length;
  const zone = SECTORS[(n + first) % SECTORS.length]!;
  if (far > 0.8 && zone !== 'works') return zone === 'garden' || zone === 'oldtown' ? 'garden' : 'suburb';
  return zone;
}

export interface Placed {
  readonly variant: number;
  /** Middle of the building, plate units. */
  readonly x: number;
  readonly z: number;
  /** Turns the front (+z of the model) to the street. */
  readonly yaw: number;
  /** The plot it stands on, plate units. */
  readonly plot: { readonly x0: number; readonly x1: number; readonly z0: number; readonly z1: number };
  /** Longest side of the building, plate units: its real size. */
  readonly side: number;
  /** Side of the plot on the street: 0 = -x, 1 = +x, 2 = -z, 3 = +z. */
  readonly gate: 0 | 1 | 2 | 3;
}

/** Deals building types so that the same one is not met twice in a walk. One dealer for a whole city. */
export class Dealer {
  private readonly at: { variant: number; x: number; z: number }[] = [];
  private readonly count = new Map<number, number>();

  constructor(private readonly rng: () => number, private readonly types: readonly BuildingType[] = BUILDING_TYPES) {}

  /** Metres to the nearest one of the same type (Infinity: none yet). */
  nearest(variant: number, x: number, z: number): number {
    let best = Infinity;
    for (const p of this.at) if (p.variant === variant) best = Math.min(best, Math.hypot(p.x - x, p.z - z) * METRES);
    return best;
  }

  counted(variant: number): number {
    return this.count.get(variant) ?? 0;
  }

  /** Remembers a building; the place returned may still move a little while its row is spread out. */
  note(variant: number, x: number, z: number): { x: number; z: number } {
    const place = { variant, x, z };
    this.at.push(place);
    this.count.set(variant, this.counted(variant) + 1);
    return place;
  }

  /** The next building for a place `(x, z)` of a quarter with `width` x `depth` metres to spare, or `null` when nothing suits. */
  next(zone: CityZone, x: number, z: number, width: number, depth: number): number | null {
    const scores: [number, number][] = [];
    let sum = 0;
    this.types.forEach((t, variant) => {
      const glad = t.in[zone] ?? 0;
      if (glad <= 0 || t.civic || t.w > width || t.d > depth) return;
      const n = this.counted(variant);
      if (n >= (t.max ?? Infinity)) return;
      const near = this.nearest(variant, x, z);
      if (near < NEVER_WITHIN) return;
      // Far from its twin and rarely seen: likely. Its twin in the next street: hardly ever.
      const score = (glad * Math.min(1, near / SELDOM_WITHIN) ** 3) / (1 + 0.5 * n);
      scores.push([variant, score]);
      sum += score;
    });
    if (sum <= 0) return null;
    let u = this.rng() * sum;
    for (const [variant, score] of scores) if ((u -= score) <= 0) return variant;
    return scores[scores.length - 1]![0];
  }
}

/** Metres: two of a type never stand nearer than the first, and rarely nearer than the second. */
export const NEVER_WITHIN = 48;
export const SELDOM_WITHIN = 260;

export interface BlockArea {
  /** The block inside its pavements, plate units. */
  readonly x0: number;
  readonly x1: number;
  readonly z0: number;
  readonly z1: number;
  readonly zone: CityZone;
}

export interface BlockPlan {
  readonly lots: readonly Placed[];
  /** Trees and bushes: in the court, in the gaps, in front gardens (plate units). */
  readonly gardens: readonly { readonly x: number; readonly z: number }[];
}

/** One side of a block: where it begins, the way along it, the way into the block (unit vectors), its yaw and its gate. */
interface Side {
  readonly x: number;
  readonly z: number;
  readonly ax: number;
  readonly az: number;
  readonly ix: number;
  readonly iz: number;
  readonly yaw: number;
  readonly gate: 0 | 1 | 2 | 3;
}

function sidesOf(b: BlockArea): Side[] {
  return [
    { x: b.x0, z: b.z0, ax: 1, az: 0, ix: 0, iz: 1, yaw: Math.PI, gate: 2 },
    { x: b.x0, z: b.z1, ax: 1, az: 0, ix: 0, iz: -1, yaw: 0, gate: 3 },
    { x: b.x0, z: b.z0, ax: 0, az: 1, ix: 1, iz: 0, yaw: -Math.PI / 2, gate: 0 },
    { x: b.x1, z: b.z0, ax: 0, az: 1, ix: -1, iz: 0, yaw: Math.PI / 2, gate: 1 },
  ];
}

function placeOn(s: Side, variant: number, along: number, back: number, w: number, d: number, before: number, after: number): Placed {
  const u = 1 / METRES;
  const at = (a: number, i: number): [number, number] => [s.x + (s.ax * a + s.ix * i) * u, s.z + (s.az * a + s.iz * i) * u];
  const [x, z] = at(along + w / 2, back + d / 2);
  const [px, pz] = at(along - before, 0);
  const [qx, qz] = at(along + w + after, back + d + Math.max(1, back));
  return { variant, x, z, yaw: s.yaw, gate: s.gate, side: Math.max(w, d) * u, plot: { x0: Math.min(px, qx), x1: Math.max(px, qx), z0: Math.min(pz, qz), z1: Math.max(pz, qz) } };
}

/**
 * Builds a block along its four streets. `free(x, z, r)`: may something of radius `r` (plate units) stand there (no water, no road, inside
 * the town)? The long sides are laid first and take the corners.
 */
export function layBlock(area: BlockArea, dealer: Dealer, rng: () => number, free: (x: number, z: number, r: number) => boolean): BlockPlan {
  const q = QUARTERS[area.zone];
  const lots: Placed[] = [];
  const gardens: { x: number; z: number }[] = [];
  const W = (area.x1 - area.x0) * METRES;
  const D = (area.z1 - area.z0) * METRES;
  const longX = W >= D;
  const all = sidesOf(area);
  const order = longX ? [all[0]!, all[1]!, all[2]!, all[3]!] : [all[2]!, all[3]!, all[0]!, all[1]!];
  const L = Math.max(W, D);
  const S = Math.min(W, D);
  const used = [0, 0]; // how deep the two long sides reach into the block
  const gapOf = (): number => q.gap[0] + (q.gap[1] - q.gap[0]) * rng();

  const layRow = (side: Side, from: number, to: number, depth: number): number => {
    let deepest = 0;
    let at = from;
    const row: { variant: number; at: number; w: number; d: number; gap: number; place: { x: number; z: number } }[] = [];
    while (to - at >= 6) {
      const mx = side.x + ((side.ax * (at + 8) + side.ix * (q.back + 8)) / METRES);
      const mz = side.z + ((side.az * (at + 8) + side.iz * (q.back + 8)) / METRES);
      if (rng() > q.built) {
        const w = Math.min(to - at, 8 + 6 * rng());
        gardens.push({ x: side.x + (side.ax * (at + w / 2) + side.ix * 7) / METRES, z: side.z + (side.az * (at + w / 2) + side.iz * 7) / METRES });
        at += w;
        continue;
      }
      const variant = dealer.next(area.zone, mx, mz, to - at, depth - q.back);
      if (variant === null) break;
      const t = BUILDING_TYPES[variant]!;
      const x = side.x + (side.ax * (at + t.w / 2) + side.ix * (q.back + t.d / 2)) / METRES;
      const z = side.z + (side.az * (at + t.w / 2) + side.iz * (q.back + t.d / 2)) / METRES;
      if (!free(x, z, Math.hypot(t.w, t.d) / 2 / METRES)) {
        at += 6;
        continue;
      }
      const gap = gapOf();
      row.push({ variant, at, w: t.w, d: t.d, gap, place: dealer.note(variant, x, z) });
      deepest = Math.max(deepest, q.back + t.d);
      at += t.w + gap;
    }
    // What is left over goes between the houses: a passage here, a small garden there.
    const end = row.length ? row[row.length - 1]!.at + row[row.length - 1]!.w : from;
    const spare = Math.max(0, to - end);
    const share = row.length > 1 ? Math.min(spare / (row.length - 1), Math.max(3, q.gap[1])) : 0;
    const start = row.length > 1 ? (spare - share * (row.length - 1)) / 2 : spare / 2;
    row.forEach((h, i) => {
      const lot = placeOn(side, h.variant, h.at + start + share * i, q.back, h.w, h.d, i ? h.gap / 2 : 0, h.gap / 2);
      [h.place.x, h.place.z] = [lot.x, lot.z];
      if (free(lot.x, lot.z, Math.hypot(h.w, h.d) / 2 / METRES)) lots.push(lot);
    });
    return deepest;
  };

  const min = 11;
  used[0] = layRow(order[0]!, 0, L, S - min);
  used[1] = layRow(order[1]!, 0, L, S - used[0] - 3);
  if (!q.rows) {
    const from = used[0] ? used[0] + Math.max(1, q.gap[0]) : 0;
    const to = S - (used[1] ? used[1] + Math.max(1, q.gap[0]) : 0);
    const a = layRow(order[2]!, from, to, L / 2 - 3);
    layRow(order[3]!, from, to, L - a - 6);
  }

  // The court: trees where nothing stands, apart from one another.
  const wish = Math.round((q.trees * W * D) / 1000);
  for (let n = 0, tries = 0; n < wish && tries < wish * 14; tries += 1) {
    const x = area.x0 + ((4 + rng() * Math.max(1, W - 8)) / METRES);
    const z = area.z0 + ((4 + rng() * Math.max(1, D - 8)) / METRES);
    const clear = 3.2 / METRES;
    if (lots.some((l) => boxGap(l, x, z) < clear)) continue;
    if (gardens.some((g) => Math.hypot(g.x - x, g.z - z) < 6.5 / METRES)) continue;
    if (!free(x, z, clear)) continue;
    gardens.push({ x, z });
    n += 1;
  }
  return { lots, gardens: gardens.filter((g) => free(g.x, g.z, 0.05) && lots.every((l) => boxGap(l, g.x, g.z) > 1.5 / METRES)) };
}

/** Half sizes of a building on the plate, turned as it stands. */
export function halfSizes(l: Pick<Placed, 'variant' | 'yaw'>): [number, number] {
  const t = BUILDING_TYPES[l.variant]!;
  const turned = Math.abs(Math.sin(l.yaw)) > 0.5;
  return [(turned ? t.d : t.w) / 2 / METRES, (turned ? t.w : t.d) / 2 / METRES];
}

/** Plate units from a point to the walls of a building (negative: inside). */
export function boxGap(l: Pick<Placed, 'variant' | 'yaw' | 'x' | 'z'>, x: number, z: number): number {
  const [hx, hz] = halfSizes(l);
  const dx = Math.abs(x - l.x) - hx;
  const dz = Math.abs(z - l.z) - hz;
  return dx > 0 && dz > 0 ? Math.hypot(dx, dz) : Math.max(dx, dz);
}

/**
 * The public buildings, before anything else: each goes to the block of its quarters that is nearest the size it wants and furthest from
 * the others. Returns, for a block index, the building and how it stands; an `estate` keeps the block to itself.
 */
export function placeCivic(areas: readonly (BlockArea | null)[], seed: number, dealer: Dealer, free: (x: number, z: number, r: number) => boolean): Map<number, Placed> {
  const out = new Map<number, Placed>();
  const order = BUILDING_TYPES.map((t, variant) => ({ t, variant })).filter(({ t }) => t.civic);
  order.sort((p, q) => q.t.w * q.t.d - p.t.w * p.t.d); // the largest choose first
  for (const { t, variant } of order) {
    for (let n = 0; n < (t.max ?? 1); n += 1) {
      let best: { score: number; block: number; lot: Placed } | null = null;
      areas.forEach((area, block) => {
        if (!area || out.has(block)) return;
        const glad = t.in[area.zone] ?? 0;
        if (glad <= 0) return;
        for (const side of sidesOf(area)) {
          const alongX = side.ax === 1;
          const length = (alongX ? area.x1 - area.x0 : area.z1 - area.z0) * METRES;
          const depth = (alongX ? area.z1 - area.z0 : area.x1 - area.x0) * METRES;
          if (t.w > length || t.d + 2 > depth) continue;
          const lot = placeOn(side, variant, (length - t.w) / 2, Math.min(3, (depth - t.d) / 2), t.w, t.d, 0, 0);
          if (!free(lot.x, lot.z, Math.hypot(t.w, t.d) / 2 / METRES)) continue;
          const toward = -(lot.x * side.ix + lot.z * side.iz); // the front looks to the middle of the town
          const spare = t.estate ? (length - t.w + depth - t.d) / 120 : 0;
          const near = Math.min(400, dealer.nearest(variant, lot.x, lot.z)) / 400;
          const others = [...out.values()].reduce((m, o) => Math.min(m, Math.hypot(o.x - lot.x, o.z - lot.z)), 6) / 6;
          const luck = mulberry32(hashSeed(seed, `civic:${variant}:${n}:${block}:${side.gate}`))();
          const score = glad * 0.5 + near * 1.6 + others * 0.7 - spare + (toward < 0 ? 0.25 : 0) + luck * 0.5;
          if (!best || score > best.score) best = { score, block, lot };
        }
      });
      const found = best as { score: number; block: number; lot: Placed } | null;
      if (!found) break;
      out.set(found.block, found.lot);
      dealer.note(variant, found.lot.x, found.lot.z);
    }
  }
  return out;
}

/** What stands in a park: trees in clumps and along the edge, lawns between (plate units); the middle stays free for a fountain. */
export function layPark(area: BlockArea, rng: () => number, free: (x: number, z: number, r: number) => boolean): { x: number; z: number }[] {
  const out: { x: number; z: number }[] = [];
  const w = area.x1 - area.x0;
  const d = area.z1 - area.z0;
  const add = (x: number, z: number): void => {
    if (x < area.x0 + 0.05 || x > area.x1 - 0.05 || z < area.z0 + 0.05 || z > area.z1 - 0.05) return;
    if (Math.hypot(x - (area.x0 + area.x1) / 2, z - (area.z0 + area.z1) / 2) < 0.42) return;
    if (free(x, z, 0.1) && out.every((g) => Math.hypot(g.x - x, g.z - z) > 0.16)) out.push({ x, z });
  };
  const step = 0.34;
  for (let a = step / 2; a < w; a += step) for (const z of [area.z0 + 0.12, area.z1 - 0.12]) if (rng() < 0.62) add(area.x0 + a, z);
  for (let a = step; a < d - step / 2; a += step) for (const x of [area.x0 + 0.12, area.x1 - 0.12]) if (rng() < 0.62) add(x, area.z0 + a);
  for (let c = 0; c < 3; c += 1) {
    const cx = area.x0 + w * (0.2 + 0.6 * rng());
    const cz = area.z0 + d * (0.2 + 0.6 * rng());
    for (let n = 0; n < 4; n += 1) add(cx + (rng() - 0.5) * 0.7, cz + (rng() - 0.5) * 0.7);
  }
  return out;
}
