/**
 * What the transit of a town puts in the way of a driven vehicle (`pilot-world.ts`): the decks of the viaducts with the trains on them, their stations and
 * columns, the ropes, towers and terminals of the cable car. The same numbers as the drawing (`xr/shapes/transit-structure.ts`). Pure in the city, plate units.
 */
import type { City } from './city';
import { cableCar, cablePoint, cableTurn, LOOP_HALF_WIDTH, loopFrame, METRO_HALF_WIDTH, metroLines, metroLoop, PYLON_SIDE, ropeTop, STATION_LENGTH } from './transit';

/** Something round that stands on the ground, and how high it is. */
export interface Solid {
  readonly x: number;
  readonly z: number;
  readonly r: number;
  readonly top: number;
}

/** A stretch that hangs in the air: from a to b, so wide on each side, between two heights. One may pass under it and over it. */
export interface Deck {
  readonly ax: number;
  readonly az: number;
  readonly bx: number;
  readonly bz: number;
  readonly half: number;
  readonly low: number;
  readonly top: number;
}

export interface TransitSolids {
  readonly decks: readonly Deck[];
  readonly posts: readonly Solid[];
}

/** From the rails down to the foot of the cap beams, and up over the roof of a train (transit units). */
const UNDER_RAILS = 0.016 + 0.03 + 0.0012 + 0.022;
const OVER_TRAIN = 0.112;
/** The vault of a station over its rails, and the back of its platforms on a line and on the ring. */
const VAULT = 0.21;
const PLATFORM_BACK = { line: 0.215, loop: 0.13 } as const;
const COLUMN = { line: 0.17, loop: 0.1, r: 0.0215 } as const;
/** A rope with the cabins that hang from it, and the arms of its towers. */
const CABIN_LOW = 0.158;
const ARMS = 0.075;
const TOWER_R = 0.06;
const TERMINAL = { from: -0.1, to: 0.27, wide: 0.095, low: 0.18, high: 0.13, lift: 0.2, r: 0.065 } as const;
const ROPE_PIECES = 6;

const known = new WeakMap<City, { with: TransitSolids | null; without: TransitSolids | null }>();

/** `metro`: has this town its metro (as for `rideRoutes`)? The cable car is there either way. */
export function transitSolids(city: City, metro: boolean): TransitSolids {
  const slot = known.get(city) ?? { with: null, without: null };
  known.set(city, slot);
  return (slot[metro ? 'with' : 'without'] ??= build(city, metro));
}

function build(city: City, metro: boolean): TransitSolids {
  const k = city.transitScale;
  const decks: Deck[] = [];
  const posts: Solid[] = [];
  /** One line: `at` gives a place along it and the way across. */
  const line = (height: number, half: number, column: number, back: number, stations: readonly number[], pillars: readonly number[], stretches: readonly (readonly [number, number])[], at: (s: number) => { x: number; z: number; nx: number; nz: number }): void => {
    const low = (height - UNDER_RAILS) * k;
    const deck = (a: number, b: number, wide: number, top: number): void => {
      const [p, q] = [at(a), at(b)];
      decks.push({ ax: p.x, az: p.z, bx: q.x, bz: q.z, half: wide * k, low, top: top * k });
    };
    for (const [a, b] of stretches) deck(a, b, half, height + OVER_TRAIN);
    const pier = (s: number, off: number): void => {
      const p = at(s);
      for (const side of [-1, 1]) posts.push({ x: p.x + p.nx * side * off * k, z: p.z + p.nz * side * off * k, r: COLUMN.r * k, top: low });
    };
    for (const s of pillars) pier(s, column);
    for (const s of stations) {
      const reach = (STATION_LENGTH * k) / 2;
      for (const e of [-1, 0, 1]) pier(s + e * (reach - 0.06 * k), Math.min(column, back - 0.03));
      for (const [a, b] of [[s - reach, s], [s, s + reach]] as const) deck(a, b, back, height + VAULT);
    }
  };
  if (metro) {
    for (const l of metroLines(city)) {
      line(l.height, METRO_HALF_WIDTH, COLUMN.line, PLATFORM_BACK.line, l.stations, l.pillars, [[l.from, l.to]], (s) => (l.axis === 'x' ? { x: s, z: l.at, nx: 0, nz: 1 } : { x: l.at, z: s, nx: 1, nz: 0 }));
    }
    const loop = metroLoop(city);
    if (loop) {
      const pieces = loop.cum.slice(1).map((c, i) => [loop.cum[i]!, c - 1e-6] as const);
      line(loop.height, LOOP_HALF_WIDTH, COLUMN.loop, PLATFORM_BACK.loop, loop.stations, loop.pillars, pieces, (s) => {
        const f = loopFrame(loop, s);
        return { x: f.x, z: f.z, nx: -Math.sin(f.angle), nz: Math.cos(f.angle) };
      });
    }
  }
  const car = cableCar(city);
  if (car) {
    const last = car.pylons.length - 1;
    car.pylons.forEach(([x, z], i) => {
      const top = ropeTop(car, i);
      posts.push({ x, z, r: TOWER_R * k, top: top + ARMS * k });
      if (i > 0 && i < last) return;
      const [nx, nz] = cableTurn(car, i);
      const way = i === 0 ? -1 : 1;
      const at = (along: number): readonly [number, number] => [x + nz * way * along * k, z - nx * way * along * k];
      const [[ax, az], [bx, bz], [lx, lz]] = [at(TERMINAL.from), at(TERMINAL.to), at(TERMINAL.lift)];
      decks.push({ ax, az, bx, bz, half: car.side + TERMINAL.wide * k, low: top - TERMINAL.low * k, top: top + TERMINAL.high * k });
      posts.push({ x: lx, z: lz, r: TERMINAL.r * k, top: top - CABIN_LOW * k });
    });
    for (let i = 1; i <= last; i += 1) {
      const point = (j: number) => cablePoint(car, car.arc[i - 1]! + ((car.arc[i]! - car.arc[i - 1]!) * Math.min(j, ROPE_PIECES - 1e-6)) / ROPE_PIECES);
      for (let j = 0; j < ROPE_PIECES; j += 1) {
        const [a, b] = [point(j), point(j + 1)];
        decks.push({ ax: a.x, az: a.z, bx: b.x, bz: b.z, half: car.side + 0.065 * k, low: Math.min(a.y, b.y) - (CABIN_LOW + 0.02) * k, top: Math.max(a.y, b.y) + 0.02 * k });
      }
    }
  }
  return { decks, posts };
}

/** How far (x, z) is from the axis of a deck. */
export function deckGap(d: Deck, x: number, z: number): number {
  const [dx, dz] = [d.bx - d.ax, d.bz - d.az];
  const f = Math.min(1, Math.max(0, ((x - d.ax) * dx + (z - d.az) * dz) / (dx * dx + dz * dz || 1)));
  return Math.hypot(x - d.ax - dx * f, z - d.az - dz * f);
}
