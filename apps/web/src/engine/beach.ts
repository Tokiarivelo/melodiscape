/**
 * What stands on the shore of an island (plan `coast`): palms along the promenade and in groves at the back of the beaches, rows of
 * parasols let by the hour, bathing huts, the lifeguard's hut, a thatched bar, boards, towels, a volleyball court, boulders on the
 * breakwaters and stacks of rock where the mountain falls into the sea. A pure list: the same seed gives the same beach
 * (`xr/views/shore-view.ts` draws it, `scripts/blender/build_beach.py` makes the models).
 */
import type { City } from './city';
import { beachAt, breakwater, coastHeight, edgeAt, shoreAt, type Coast } from './coast';
import { hashSeed, mulberry32, uniform } from './prng';

const TAU = Math.PI * 2;

/** The files, by name; those of the sand turn their front (+x) toward the sea. */
export const SHORE_FILES = [
  'palm_coconut', 'palm_royal', 'palm_young', 'beach_set', 'beach_set_blue', 'beach_set_sun', 'beach_huts', 'beach_tower', 'beach_bar',
  'beach_boards', 'beach_towels', 'beach_net', 'sea_rock', 'sea_boulder',
] as const;
export type ShoreFile = (typeof SHORE_FILES)[number];

export interface ShoreThing {
  readonly file: ShoreFile;
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Heading of the front (+x of the model): `(cos yaw, sin yaw)` on the plate. */
  readonly yaw: number;
  /** Times the real size. */
  readonly size: number;
}

const SETS: readonly ShoreFile[] = ['beach_set', 'beach_set_blue', 'beach_set_sun'];
/** Room round each thing (plate units at scale 1): nothing else comes closer. */
const ROOM: Readonly<Partial<Record<ShoreFile, number>>> = {
  beach_set: 0.085, beach_set_blue: 0.085, beach_set_sun: 0.085, beach_huts: 0.25, beach_tower: 0.24, beach_bar: 0.27, beach_boards: 0.1, beach_towels: 0.09, beach_net: 0.38,
  palm_coconut: 0.12, palm_young: 0.1, palm_royal: 0.12,
};

const wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));

export function shoreThingsOf(city: Pick<City, 'coast' | 'half'>, seed: number): ShoreThing[] {
  const coast = city.coast;
  if (!coast) return [];
  const k = coast.scale;
  const out: ShoreThing[] = [];
  const rng = mulberry32(hashSeed(seed, 'beach'));
  const taken: { x: number; z: number; r: number }[] = [];
  const inPort = (a: number, more = 0.1): boolean => Math.abs(wrap(a - coast.harbour.angle)) < coast.harbour.half + more;
  const sand = (a: number): number => shoreAt(coast, a) - beachAt(coast, a);
  const put = (file: ShoreFile, a: number, r: number, { yaw = a, size = 1, sink = 0 } = {}): boolean => {
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    const room = (ROOM[file] ?? 0) * k * size;
    if (room > 0) {
      if (taken.some((t) => Math.hypot(t.x - x, t.z - z) < t.r + room)) return false;
      taken.push({ x, z, r: room });
    }
    out.push({ file, x, y: coastHeight(coast, x, z) - sink * k, z, yaw, size });
    return true;
  };
  /** The point of the sand at angle `a`, `share` of the way from its back to the water. */
  const at = (a: number, share: number): number => beachAt(coast, a) + sand(a) * share;

  // Great things first, one group for each bay: bar, huts, boards, the lifeguard and the court.
  coast.bays.forEach((bay, i) => {
    if (sand(bay) < 1.1 * k) return;
    const step = 1 / shoreAt(coast, bay); // radians for one plate unit along the shore
    const stand = (file: ShoreFile, along: number, share: number, off: number, turn = 0): void => {
      const a = bay + along * step * k;
      if (sand(a) > 0.9 * k) put(file, a, Math.max(at(a, share), beachAt(coast, a) + off * k), { yaw: a + turn });
    };
    stand('beach_bar', 0.55, 0.14, 0.2);
    stand('beach_boards', 1.0, 0.16, 0.1);
    for (let h = 0; h < 2 + (i % 2); h += 1) stand('beach_huts', -(0.35 + 0.48 * h), 0.1, 0.12);
    stand('beach_net', 1.5, 0.4, 0.35, Math.PI / 2);
  });
  for (let a = 0.05; a < TAU; a += (5.4 * k) / coast.outer) if (sand(a) > 0.9 * k && !inPort(a, 0.16)) put('beach_tower', a, at(a, 0.56));

  // Palms: an avenue between the coast road and the beach, groves on the dune.
  const avenue = (0.4 * k) / coast.inner;
  for (let i = 0, a = 0; a < TAU - avenue / 2; i += 1, a += avenue) {
    if (beachAt(coast, a) - edgeAt(coast, a) > 1.6 * k) continue; // the side of the mountain has its own woods
    put('palm_royal', a, beachAt(coast, a) - 0.12 * k, { yaw: rng() * TAU, size: uniform(rng, 0.85, 1.1), sink: 0.012 });
  }
  for (let g = 0; g < 46; g += 1) {
    const middle = rng() * TAU;
    const n = 2 + Math.floor(rng() * 5);
    for (let i = 0; i < n; i += 1) {
      const a = middle + (uniform(rng, -0.45, 0.45) * k) / coast.inner;
      if (sand(a) < 0.55 * k || inPort(a, 0.12)) continue;
      const young = rng() < 0.3;
      put(young ? 'palm_young' : 'palm_coconut', a, at(a, uniform(rng, 0.03, 0.24)), { yaw: a + uniform(rng, -1.1, 1.1), size: uniform(rng, 0.72, 1.12), sink: 0.012 });
    }
  }

  // Parasols in lets of one colour, their rows along the water; towels where nobody lets anything.
  const pitch = 0.19 * k;
  let lets = 0;
  for (let a = 0.02; a < TAU; ) {
    const step = 1 / shoreAt(coast, a);
    if (sand(a) < 0.8 * k || inPort(a, 0.12)) {
      a += 0.3 * k * step;
      continue;
    }
    const wide = 5 + Math.floor(rng() * 7);
    const rows = Math.min(4, Math.max(1, Math.floor((sand(a) * 0.36) / (pitch * 1.15))));
    const file = SETS[lets++ % SETS.length]!;
    for (let c = 0; c < wide; c += 1) {
      const b = a + c * pitch * step;
      if (sand(b) < 0.7 * k || inPort(b)) break;
      for (let r = 0; r < rows; r += 1) if (rng() > 0.07) put(file, b, at(b, 0.34) + r * pitch * 1.15, { yaw: b + uniform(rng, -0.06, 0.06) });
    }
    a += (wide * pitch + uniform(rng, 0.7, 1.7) * k) * step;
  }
  for (let i = 0; i < 260; i += 1) {
    const a = rng() * TAU;
    const share = uniform(rng, 0.25, 0.7);
    if (sand(a) > 0.7 * k && !inPort(a)) put('beach_towels', a, at(a, share), { yaw: a + uniform(rng, -0.7, 0.7) });
  }

  rocksOf(coast, rng, out, inPort, sand);
  return out;
}

function rocksOf(coast: Coast, rng: () => number, out: ShoreThing[], inPort: (a: number, more?: number) => boolean, sand: (a: number) => number): void {
  const k = coast.scale;
  const rock = (file: 'sea_rock' | 'sea_boulder', x: number, z: number, y: number, size: number): void => void out.push({ file, x, y, z, yaw: rng() * TAU, size });
  const tries = Math.round((coast.outer * TAU) / (0.17 * k));
  for (let i = 0; i < tries; i += 1) {
    const a = ((i + rng()) / tries) * TAU;
    if (inPort(a, 0.06)) continue;
    const bare = sand(a) < 0.45 * k;
    if (!bare && rng() > 0.12) continue;
    const r = shoreAt(coast, a) + (bare ? uniform(rng, -0.16, 0.34) : uniform(rng, -0.12, 0.2)) * k;
    const x = Math.cos(a) * r;
    const z = Math.sin(a) * r;
    const ground = coastHeight(coast, x, z);
    if (bare && rng() < 0.34) rock('sea_rock', x, z, ground - 0.05 * k, uniform(rng, 0.45, 1.25));
    else rock('sea_boulder', x, z, ground - 0.012 * k, uniform(rng, 0.5, bare ? 2.1 : 1.1));
  }
  for (let i = 0; i < 9; i += 1) { // stacks standing alone before the mountain
    const a = coast.peaks[0]!.angle + uniform(rng, -0.62, 0.62);
    const r = shoreAt(coast, a) + uniform(rng, 0.5, 2.4) * k;
    rock('sea_rock', Math.cos(a) * r, Math.sin(a) * r, coast.sea - 0.06 * k, uniform(rng, 1, 2.3));
  }
  // The breakwaters: boulders tipped on both flanks from the crown to under the water.
  for (const side of [-1, 1] as const) {
    const path = breakwater(coast, side);
    for (let i = 1; i < path.length; i += 1) {
      const [ax, az] = path[i - 1]!;
      const [bx, bz] = path[i]!;
      const len = Math.hypot(bx - ax, bz - az);
      for (let u = 0; u < len; u += 0.042 * k) {
        for (const s of [-1, 1]) {
          const down = rng();
          const off = s * (0.085 + 0.25 * down) * k;
          rock('sea_boulder', ax + ((bx - ax) * u - (bz - az) * off) / len, az + ((bz - az) * u + (bx - ax) * off) / len, (0.012 - 0.115 * down) * k, uniform(rng, 1, 2.2));
        }
      }
    }
  }
}
