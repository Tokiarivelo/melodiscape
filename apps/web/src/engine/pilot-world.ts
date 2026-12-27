/**
 * What a driven vehicle (`pilot.ts`) meets in a world: the ground under it, the water, the houses and the end of the land. Pure in the city and in the
 * list of what stands there now. Plate units.
 */
import { bridgeBuiltGround, groundHeightAt } from './ground-height';
import { riverLevel, type City } from './city';
import { coastHeight, shoreAt } from './coast';
import { islandGround } from './relief';
import { fliesBy, PILOTS, type PilotWorld } from './pilot';
import type { CabinKind } from './ride-seats';
import { nearGrid, type NearGrid } from './near-grid';
import { deckGap, transitSolids, type Deck, type Solid } from './transit-solids';

export type { Solid } from './transit-solids';

export interface PilotPlace {
  readonly kind: CabinKind;
  /** The town, or null in a world without one, which is `size` wide. */
  readonly city: City | null;
  readonly size: number;
  /** Does the town have its metro? */
  readonly metro?: boolean;
  readonly metre: number;
  /** The place of its cabin when it was taken over, and how high that is over its lowest point. */
  readonly start: { readonly x: number; readonly y: number; readonly z: number };
  readonly foot: number;
  readonly solids: () => readonly Solid[];
  /** How much of the bridges stands (0..1). */
  readonly built: () => number;
  readonly rail?: PilotWorld['rail'];
}

/** The hills round a town begin at this share of its half width, and rise so much over so far. */
const HILLS = { from: 0.98, slope: 0.9, most: 0.22 } as const;
/** Highest flight (metres), over a town; share of the world elsewhere. */
const HIGH = 640;
/** Where wheels still hold on a beach: this share of the way down to the sea. */
const WET = 0.7;
/** A hull keeps this far from the bank (shares of half the river). */
const BANK = 0.9;
/** Side of the squares by which the houses are sorted (metres). */
const SQUARE = 25;

export interface PilotGroundWorld extends PilotWorld {
  /** Dry ground, a street or the deck of a bridge that stands. */
  readonly land: (x: number, z: number) => boolean;
  /** Nothing solid touches it there: as `free`, but for the ground, the water and the end of the world. */
  readonly clear: (x: number, y: number, z: number, yaw?: number) => boolean;
  /** Nothing hangs above this place: no viaduct, no rope. */
  readonly sky: (x: number, z: number) => boolean;
  /** As `clear`, for what is lifted: the viaducts and the ropes stop it too, whatever it is. */
  readonly afloat: (x: number, y: number, z: number, yaw?: number) => boolean;
  /** The height a craft must have (its origin) to pass over all there is at (x, z). */
  readonly over: (x: number, z: number) => number;
}

export function pilotWorld(place: PilotPlace): PilotGroundWorld {
  const { kind, city, size, metre, start, foot, solids, built, rail } = place;
  const spec = PILOTS[kind];
  const flies = fliesBy(kind);
  const from = Math.hypot(start.x, start.z);
  const coast = city?.coast ?? null;
  const river = city?.river ?? null;
  const hills = coast ? islandGround(coast) : null;
  const deck = (x: number, z: number): number => (city ? groundHeightAt(city, x, z, built()) : 0);

  /** Dry ground, a street or the deck of a bridge that stands. */
  const land = (x: number, z: number): boolean => {
    if (!city) return Math.hypot(x, z) < size / 2;
    if (coast) return coastHeight(coast, x, z) > coast.sea * WET;
    return !river || riverLevel(river, x, z) > 1 || bridgeBuiltGround(city, x, z, built()) !== null;
  };
  const water = (x: number, z: number): boolean => {
    if (coast) return Math.hypot(x, z) > shoreAt(coast, Math.atan2(z, x)) + 1.5 * metre;
    return !!river && riverLevel(river, x, z) < BANK && bridgeBuiltGround(city!, x, z, 1) === null;
  };

  const half = city ? city.half : size / 2;
  const limit = Math.max(from * 1.06, coast ? coast.outer + (spec.class === 'road' ? 0 : 16 * coast.scale) : spec.class === 'road' ? half * HILLS.from : half * (city ? 1.45 : 1.15));
  const ceiling = Math.max(start.y, city ? HIGH * metre : size * 0.6);
  const lift = spec.class === 'road' ? start.y - deck(start.x, start.z) : 0;
  const floor = (x: number, z: number): number => {
    if (spec.class === 'boat') return start.y;
    if (spec.class === 'road') return deck(x, z) + lift;
    if (!city) return Math.min(start.y, size * 0.02);
    if (coast) return Math.max(coast.sea, hills!(x, z), deck(x, z)) + foot;
    const out = Math.hypot(x, z) - half * HILLS.from;
    const hill = Math.min(half * HILLS.most * city.land.mountainH, Math.max(0, out) * HILLS.slope);
    return Math.max(deck(x, z), hill) + foot;
  };
  const wide = spec.wide * metre;
  const high = spec.high * metre;
  const { decks, posts } = city ? transitSolids(city, place.metro === true) : { decks: [], posts: [] };
  // A long hull is felt from its nose to its tail, by circles as wide as it is.
  const reach = flies ? Math.max(0, spec.long * metre - wide) : 0;
  const parts = Math.ceil(reach / Math.max(1e-6, wide * 1.5));
  const hull = Array.from({ length: 2 * parts + 1 }, (_, i) => (parts === 0 ? 0 : ((i - parts) / parts) * reach));
  const round = (list: readonly Solid[]): NearGrid<Solid> => nearGrid(list, (c) => [c.x - c.r, c.z - c.r, c.x + c.r, c.z + c.r], SQUARE * metre);
  const post = round(posts);
  const hung = nearGrid<Deck>(decks, (d) => [Math.min(d.ax, d.bx) - d.half, Math.min(d.az, d.bz) - d.half, Math.max(d.ax, d.bx) + d.half, Math.max(d.az, d.bz) + d.half], SQUARE * metre);
  let known: { readonly list: readonly Solid[]; readonly grid: NearGrid<Solid> } | null = null;
  const standing = (): NearGrid<Solid> => {
    const list = solids();
    if (known?.list !== list) known = { list, grid: round(list) };
    return known.grid;
  };
  const meets = (x: number, foot0: number, z: number, under: boolean): boolean => {
    const hit = (c: Solid): boolean => foot0 < c.top && Math.abs(x - c.x) < c.r + wide && Math.hypot(x - c.x, z - c.z) < c.r + wide;
    if (standing().some(x, z, wide, hit) || post.some(x, z, wide, hit)) return true;
    return under && hung.some(x, z, wide, (d) => foot0 < d.top && foot0 + high > d.low && deckGap(d, x, z) < d.half + wide);
  };
  const touchesNone = (x: number, foot0: number, z: number, yaw: number, under = flies): boolean => !hull.some((a) => meets(x + Math.cos(yaw) * a, foot0, z + Math.sin(yaw) * a, under));
  const free = (x: number, y: number, z: number, yaw = 0): boolean => {
    if (Math.hypot(x, z) > limit) return false;
    if (spec.class === 'road' && !land(x, z)) return false;
    if (spec.class === 'boat' && !water(x, z)) return false;
    if (hills && spec.class === 'road' && hills(x, z) > 0.05 * coast!.scale) return false; // no road up the mountain
    return touchesNone(x, flies ? y - foot : 0, z, yaw);
  };
  const clear = (x: number, y: number, z: number, yaw = 0): boolean => touchesNone(x, y - foot, z, yaw);
  const afloat = (x: number, y: number, z: number, yaw = 0): boolean => touchesNone(x, y - foot, z, yaw, true);
  const sky = (x: number, z: number): boolean => !hung.some(x, z, wide + reach, (d) => deckGap(d, x, z) < d.half + wide + reach);
  const over = (x: number, z: number): number => {
    let top = floor(x, z);
    const near = wide + reach;
    const higher = (c: Solid): boolean => { if (c.top + foot > top && Math.hypot(x - c.x, z - c.z) < c.r + near) top = c.top + foot; return false; };
    standing().some(x, z, near, higher);
    post.some(x, z, near, higher);
    hung.some(x, z, near, (d) => { if (d.top + foot > top && deckGap(d, x, z) < d.half + near) top = d.top + foot; return false; });
    return top;
  };
  return { metre, floor, ceiling, free, rail, land, clear, afloat, sky, over };
}
