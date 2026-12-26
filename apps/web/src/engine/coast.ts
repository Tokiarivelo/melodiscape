/**
 * The coast of an island (plan `coast`): where the town ends, how wide the beach is and where the sea begins, at every angle. No disc: the
 * shore has bays with crescent beaches, capes, a harbour with a straight quay, and on one side a green mountain that falls into the sea.
 * Everything beyond is open water to the horizon. Pure in the seed: the town (`city.ts`), the ground (`coast-geometry.ts`), the boats
 * (`fleet.ts`) and what stands on the beach read the same outline.
 *
 *     centre ... edge | road, promenade | sand | SHORE | sea
 */
import { hashSeed, mulberry32, uniform } from './prng';
import type { RoadPath } from './road-paths';

const TAU = Math.PI * 2;
/** Samples of the outline round the island. */
export const COAST_STEPS = 720;
/** Level of the sea below the streets, and the slope of the bottom (plate units, times the coast's own scale). */
const SEA_DROP = 0.055;
const SEABED_SLOPE = 0.16;
const SEABED_DEEP = 0.7;
/** Room between the last lot and the sand: the coast road and the promenade. */
const FRONT = 0.62;
/** The coast road: its centre line beyond the last lot, and its half width. */
const ROAD_OFF = 0.2;
const ROAD_HALF = 0.095;

export interface CoastPeak {
  readonly angle: number;
  readonly x: number;
  readonly z: number;
  /** Radius of its foot and height of its top. */
  readonly r: number;
  readonly h: number;
}

export interface Coast {
  readonly seed: number;
  /** Distance from the centre to the water line, to the back of the beach (the promenade ends there) and to the last lot. */
  readonly shore: Float32Array;
  readonly back: Float32Array;
  readonly edge: Float32Array;
  /** Real size of things against the small town (`City.propScale`). */
  readonly scale: number;
  /** Level of the sea (negative: below the streets). */
  readonly sea: number;
  /** The mountain first, its lesser hills after it. */
  readonly peaks: readonly CoastPeak[];
  /** The harbour: the middle of its quay and its half opening (radians). */
  readonly harbour: { readonly angle: number; readonly half: number };
  /** Middles of the bays, where the beach is widest. */
  readonly bays: readonly number[];
  readonly inner: number;
  readonly outer: number;
}

const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
const ease = (a: number, b: number, v: number): number => {
  const t = Math.min(1, Math.max(0, (v - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** Value of a sampled outline at an angle. */
function sample(line: Float32Array, a: number): number {
  const u = ((((a / TAU) % 1) + 1) % 1) * COAST_STEPS;
  const i = Math.floor(u) % COAST_STEPS;
  const f = u - Math.floor(u);
  return line[i]! * (1 - f) + line[(i + 1) % COAST_STEPS]! * f;
}

/** The same outline without its corners: the mean over `reach` samples each way, twice. */
function smooth(line: Float32Array, reach: number): Float32Array {
  let from = line;
  for (let pass = 0; pass < 2; pass += 1) {
    const to = new Float32Array(COAST_STEPS);
    for (let i = 0; i < COAST_STEPS; i += 1) {
      let sum = 0;
      for (let k = -reach; k <= reach; k += 1) sum += from[(i + k + COAST_STEPS) % COAST_STEPS]!;
      to[i] = sum / (2 * reach + 1);
    }
    from = to;
  }
  return from;
}

export function buildCoast(seed: number, half: number, scale = 1): Coast {
  const rng = mulberry32(hashSeed(seed, 'coast'));
  const mountain = uniform(rng, 0, TAU);
  const harbourAt = mountain + Math.PI + uniform(rng, -0.75, 0.75);
  const waves = ([[2, 0.055], [3, 0.045], [5, 0.028], [8, 0.014], [13, 0.007]] as const).map(([n, amp]) => ({ n, amp, phase: rng() * TAU }));
  // Two coves at the foot of the mountain and the great bays of the town, none in the harbour.
  const bays = [mountain - 0.98, mountain + 0.98, harbourAt - 0.95, harbourAt + 0.95].map((a, i) => ({ at: a + uniform(rng, -0.08, 0.08), deep: i < 2 ? 0.07 : uniform(rng, 0.09, 0.14), wide: uniform(rng, 0.2, 0.3) }));
  const harbour = { angle: ((harbourAt % TAU) + TAU) % TAU, half: 0.2 };
  const shore = new Float32Array(COAST_STEPS);
  const width = new Float32Array(COAST_STEPS);
  for (let i = 0; i < COAST_STEPS; i += 1) {
    const a = (i / COAST_STEPS) * TAU;
    const m = Math.abs(wrap(a - mountain));
    const head = Math.exp(-((m / 0.66) ** 4)); // the land of the mountain
    let r = 1.0 + 0.86 * head;
    for (const w of waves) r += w.amp * (1 + head) * Math.sin(w.n * a + w.phase);
    let sand = 0.95 + 0.35 * Math.sin(3 * a + waves[0]!.phase) + 0.22 * Math.sin(7 * a + waves[1]!.phase);
    for (const b of bays) {
      const d = wrap(a - b.at) / b.wide;
      const hollow = Math.exp(-d * d);
      r -= b.deep * hollow;
      sand += 1.5 * hollow;
    }
    sand *= 1 - 0.93 * Math.exp(-((m / 0.6) ** 6)); // the mountain falls into the sea: rocks, no beach
    const h = Math.abs(wrap(a - harbour.angle));
    const port = 1 - ease(harbour.half, harbour.half + 0.07, h);
    r = r * (1 - port) + (0.79 / Math.max(0.5, Math.cos(wrap(a - harbour.angle)))) * port; // a straight quay
    sand = sand * (1 - ease(0, 1, port * 1.4)) + 0.03 * port;
    shore[i] = r * half;
    width[i] = Math.max(0.03, sand) * scale;
  }
  const line = smooth(shore, 2);
  const back = new Float32Array(COAST_STEPS);
  const edge = new Float32Array(COAST_STEPS);
  for (let i = 0; i < COAST_STEPS; i += 1) {
    back[i] = line[i]! - width[i]!;
    const m = Math.abs(wrap((i / COAST_STEPS) * TAU - mountain));
    edge[i] = Math.min(back[i]! - FRONT * scale, half * (0.93 + 0.1 * ease(0.5, 1, m))); // the town stops before the mountain
  }
  const front = smooth(edge, 9);
  for (let i = 0; i < COAST_STEPS; i += 1) front[i] = Math.min(front[i]!, back[i]! - (FRONT - 0.12) * scale);
  const at = (angle: number, dist: number, r: number, h: number): CoastPeak => ({ angle, x: Math.cos(angle) * dist * half, z: Math.sin(angle) * dist * half, r: r * half, h: h * half });
  const peaks = [at(mountain, 1.45, 0.52, 0.34), at(mountain - 0.36, 1.32, 0.33, 0.17), at(mountain + 0.35, 1.36, 0.35, 0.2)];
  return { seed, shore: line, back, edge: front, scale, sea: -SEA_DROP * scale, peaks, harbour, bays: bays.map((b) => ((b.at % TAU) + TAU) % TAU), inner: Math.min(...front), outer: Math.max(...line) };
}

export const shoreAt = (coast: Coast, a: number): number => sample(coast.shore, a);
export const beachAt = (coast: Coast, a: number): number => sample(coast.back, a);
export const edgeAt = (coast: Coast, a: number): number => sample(coast.edge, a);

/** Outside the part of the island a town may be built on (`margin` more room asked for)? */
export function offTown(coast: Coast, x: number, z: number, margin = 0): boolean {
  return Math.hypot(x, z) + margin > edgeAt(coast, Math.atan2(z, x));
}

/** Height of the ground: flat to the back of the beach, a slope of sand to the water line, the bottom of the sea after it. The mountain is not in it. */
export function coastHeight(coast: Coast, x: number, z: number): number {
  const a = Math.atan2(z, x);
  const r = Math.hypot(x, z);
  const back = beachAt(coast, a);
  if (r <= back) return 0;
  const shore = shoreAt(coast, a);
  if (r < shore) {
    const f = (r - back) / (shore - back);
    return coast.sea * f * f * (1.6 - 0.6 * f); // a dry shelf, then the wet slope
  }
  return coast.sea - Math.min(SEABED_DEEP * coast.scale, (r - shore) * SEABED_SLOPE + 0.004 * coast.scale);
}

/** The coast road, right behind the promenade: one closed ring. */
export function coastRoad(coast: Coast): RoadPath {
  const pts: [number, number][] = [];
  for (let i = 0; i <= COAST_STEPS; i += 2) {
    const a = ((i % COAST_STEPS) / COAST_STEPS) * TAU;
    const r = coast.edge[i % COAST_STEPS]! + ROAD_OFF * coast.scale;
    pts.push([Math.cos(a) * r, Math.sin(a) * r]);
  }
  return { kind: 'ring', half: ROAD_HALF * coast.scale, pts };
}

/** Where the streets stop: the middle of the coast road. */
export const streetEnd = (coast: Coast, a: number): number => edgeAt(coast, a) + ROAD_OFF * coast.scale;

/** The town side of the coast road: the pavement of the last blocks ends there, it stands higher than the road. */
export const coastKerb = (coast: Coast, a: number): number => streetEnd(coast, a) - ROAD_HALF * coast.scale;

/** The line of a breakwater: from the cape beside the quay out into the sea, bending over the mouth of the harbour. Its last point carries a light. */
export function breakwater(coast: Coast, side: -1 | 1): [number, number][] {
  const { angle, half } = coast.harbour;
  const from = angle + side * (half + 0.1);
  const start = shoreAt(coast, from) - 0.25 * coast.scale;
  const mean = coast.inner / 10; // the harbour grows with the island
  return Array.from({ length: 13 }, (_, i) => {
    const t = i / 12;
    const a = from - side * (half + 0.1 - 0.055) * t * t * (side > 0 ? 1 : 0.86);
    const r = start + mean * (2.1 * Math.sin((t * Math.PI) / 2) + (side > 0 ? 0.5 * t : 0));
    return [Math.cos(a) * r, Math.sin(a) * r];
  });
}
