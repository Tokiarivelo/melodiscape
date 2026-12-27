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

/** Something solid: a round foot and how high it is. */
export interface Solid {
  readonly x: number;
  readonly z: number;
  readonly r: number;
  readonly top: number;
}

export interface PilotPlace {
  readonly kind: CabinKind;
  /** The town, or null in a world without one, which is `size` wide. */
  readonly city: City | null;
  readonly size: number;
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

export function pilotWorld(place: PilotPlace): PilotWorld & { readonly land: (x: number, z: number) => boolean } {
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
  const free = (x: number, y: number, z: number): boolean => {
    if (Math.hypot(x, z) > limit) return false;
    if (spec.class === 'road' && !land(x, z)) return false;
    if (spec.class === 'boat' && !water(x, z)) return false;
    if (hills && spec.class === 'road' && hills(x, z) > 0.05 * coast!.scale) return false; // no road up the mountain
    const foot0 = flies ? y - foot : 0;
    return !solids().some((c) => foot0 < c.top && Math.hypot(x - c.x, z - c.z) < c.r + wide);
  };
  return { metre, floor, ceiling, free, rail, land };
}
