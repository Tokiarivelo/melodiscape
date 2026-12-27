/**
 * Ride view (V01): where a passenger of a train sits at time `t`, in plate units. Pure in the city and the time, so a
 * seek or a pause gives the same seat. The route follows the transit of the town: the straight metro lines A and B of
 * a grid plan, the closed loop of a free plan (citadel, wheel, organic…). The seat is the front cab of the first train.
 */
import { BUILDING_VARIANT_HEIGHT, lotHalfWidth, townPool, type City, type Lot } from './city';
import { RECIPE_HEIGHT } from './constants';
import { FLEET_METRE, type Craft } from './fleet';
import { cabinPoint, CRAFT_CABINS, FLYER_KINDS, RIDE_EYES, type CabinKind, type CabinPlace, type FlyerKind } from './ride-seats';
import { islandGround } from './relief';
import type { RideShot } from './ride-shots';
import type { StreetTraffic } from './traffic';
import { cabinAt, cableCar, CABIN_SIZE, CAR_LENGTH, RAIL_TOP, loopFrame, loopTrainAt, LOOP_TRAINS, metroLines, metroLoop, TRACK_OFFSET, trainAt, cableLap, loopLap, trainLap } from './transit';
import type { RailLap } from './rail-queue';

/** Transit units in one metre of a car of 12 m and of a cabin of 2.55 m (`build_transit.py`). */
const TRAIN_METRE = CAR_LENGTH / 12;
const CABLE_METRE = CABIN_SIZE / 2.55;
/** The rope passes this high above the bottom of the cabin (metres). */
const ROPE_UP = 2.89;
/** Time steps (s) used to read the heading of a cabin from its motion, the last one longer than a stop at a station. */
const CABLE_PROBES = [0.2, 1, 3, 8, 16];

/** Ride the first car from the song start: the search for the first instant it is on the road, step (s) and horizon (s). */
const CAR_SCAN_STEP = 0.5;
const CAR_SCAN_END = 600;

/** Trains of a metro line (`transit-view.ts` draws two, half a cycle apart) and street cars offered as routes. */
const METRO_TRAINS = 2;
const RIDE_CARS = 4;

/** Half the distance over which the loop heading is measured (plate metres), so a polyline corner is not a jolt. */
const LOOP_LOOK = 0.2;

export interface RidePose {
  /** Eye position, plate units. */
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Unit heading of the train on the ground plane. */
  readonly hx: number;
  readonly hz: number;
  readonly moving: boolean;
  /** Nose up, and lean to the right (radians): a craft in the air or on the water. */
  readonly pitch?: number;
  readonly roll?: number;
}

export type RideKind = 'line' | 'loop' | 'cable' | 'car' | 'tour' | 'balloon' | 'heli' | 'plane' | 'boat' | FlyerKind;

/** The cabin one sits in: its kind, plate units in one of its metres, and where its origin is. */
export interface RideCabin {
  readonly kind: CabinKind;
  readonly metre: number;
  readonly at: (t: number) => CabinPlace;
  /** Middle of the vehicle the town draws in this place (plate units): that one is not drawn while its cabin is. */
  readonly body: (t: number) => { readonly x: number; readonly z: number };
}

export interface RideRoute {
  /** `metro-A`, `metro-B`, `loop`, `cable`, `car`, `balloon`, `heli`, `plane`, `boat`, one of `FLYER_KINDS` or `tour` (`engine/tour.ts`). */
  readonly id: string;
  readonly kind: RideKind;
  /** Its inside, when it has a modelled one. */
  readonly cabin?: RideCabin;
  /** Length of the vehicle in plate units (the halo and the follow camera are scaled from it). */
  readonly size: number;
  /** The pose of the seat at time `t`. */
  readonly at: (t: number) => RidePose;
  /** What the ride sounds like (R10): wheels on rails, tyres on the road, water round a submarine, wind round a cabin or an airship. */
  readonly sound: RideSoundKind;
  /** The stop the vehicle waits at at time `t` (the place on the ground below it, plate units), or null while it runs. Pure in `t`. */
  readonly stopAt: (t: number) => RideStop | null;
  /** Its lap, for what runs on rails or on a rope. */
  readonly lap?: RailLap;
  /** How it goes now, when somebody drives it (`xr/ride-pilot.ts`): its places then no longer depend on the time. */
  readonly motion?: () => RideMotion;
}

/** Bend (radians a second, to the right), speed (0..1 of a brisk ride), height and climb in its own metres. */
export interface RideMotion {
  readonly bend: number;
  readonly speed: number;
  readonly alt: number;
  readonly climb: number;
}

export type RideSoundKind = 'rail' | 'road' | 'water' | 'air';

/** A stop of a route: where a passenger can get off, on the ground below the vehicle (plate units). */
export interface RideStop {
  readonly x: number;
  readonly z: number;
}

/** The stop of a vehicle that halts at stations: the ground below the seat while it is still. */
export const stopWhenStill = (at: (t: number) => RidePose) => (t: number): RideStop | null => {
  const p = at(t);
  return p.moving ? null : { x: p.x, z: p.z };
};

const SOUNDS: Readonly<Partial<Record<RideKind, RideSoundKind>>> = {
  car: 'road', cable: 'air', balloon: 'air', heli: 'air', plane: 'air', boat: 'water', ...Object.fromEntries(FLYER_KINDS.map((k) => [k, 'air'])),
};
/** What halts at stations and can be left there; a street car, a boat or an aircraft never stops. */
const HALTS: ReadonlySet<RideKind> = new Set(['line', 'loop', 'cable', 'tour']);

interface Trip {
  readonly id: string;
  readonly kind: RideKind;
  readonly size: number;
  readonly cabin: CabinKind;
  readonly metre: number;
  readonly place: (t: number) => CabinPlace & { readonly moving: boolean; readonly pitch?: number; readonly roll?: number };
  readonly body: (t: number) => { readonly x: number; readonly z: number };
  readonly lap?: RailLap | null;
}

/** A route from the way its cabin goes: the eye sits where the seat is, whatever way the vehicle points. */
function routeOf({ id, kind, size, cabin, metre, place, body, lap }: Trip): RideRoute {
  const at = (t: number): RidePose => {
    const p = place(t);
    return { ...p, ...cabinPoint(p, RIDE_EYES[cabin], metre) };
  };
  return { id, kind, size, at, cabin: { kind: cabin, metre, at: place, body }, sound: SOUNDS[kind] ?? 'rail', stopAt: HALTS.has(kind) ? stopWhenStill(at) : () => null, ...(lap ? { lap } : {}) };
}

/** How a route goes at time `t`, read from its own path: bend (radians a second, to the right), speed (0..1 of a brisk ride), height and climb in its own metres. */
export function motionOf(route: RideRoute, t: number): RideMotion {
  if (route.motion) return route.motion();
  const cabin = route.cabin;
  if (!cabin) return { bend: 0, speed: 0, alt: 0, climb: 0 };
  const a = cabin.at(t - 0.25);
  const b = cabin.at(t + 0.25);
  const turn = Math.atan2(a.hx * b.hz - a.hz * b.hx, a.hx * b.hx + a.hz * b.hz);
  return {
    bend: Math.abs(turn) > 1.2 ? 0 : turn / 0.5,
    speed: Math.min(1, Math.hypot(b.x - a.x, b.z - a.z) / 0.5 / cabin.metre / 14),
    alt: (a.y + b.y) / 2 / cabin.metre,
    climb: (b.y - a.y) / 0.5 / cabin.metre,
  };
}

/** The unit heading from the way something last moved: read from its place a moment before (a longer moment while it waits); east when it never moved. */
function headingOf(spot: (t: number) => { x: number; z: number } | null, t: number): { hx: number; hz: number; known: boolean } {
  const here = spot(t);
  for (const dt of here ? CABLE_PROBES : []) {
    const before = spot(t - dt);
    if (!before) continue;
    const dx = here!.x - before.x;
    const dz = here!.z - before.z;
    const len = Math.hypot(dx, dz);
    if (len > 1e-4) return { hx: dx / len, hz: dz / len, known: true };
  }
  return { hx: 1, hz: 0, known: false };
}

/**
 * The routes of a city: the metro when the template has one (`metro`) and the town is big enough, the cable car of any town that has one,
 * a few cars of its streets, and the craft of its `fleet` that have a cabin (balloon, helicopter, light plane, motor boat). Pure.
 */
export function rideRoutes(city: City, metro: boolean, traffic: StreetTraffic | null = null, fleet: readonly Craft[] = []): RideRoute[] {
  const k = city.transitScale;
  const routes: RideRoute[] = [];
  // The first vehicle of a kind keeps its plain id (`metro-A`, `loop`, `cable`, `car`); the next ones get `-1`, `-2`…
  const idOf = (base: string, index: number): string => (index === 0 ? base : `${base}-${index}`);
  for (const line of metro ? metroLines(city) : []) {
    if (line.id === 'C') continue; // the ring sides are short pieces of one ring: not a trip
    for (let index = 0; index < METRO_TRAINS; index += 1) {
      const along = line.axis === 'x';
      const place = (t: number): ReturnType<Trip['place']> => {
        const tr = trainAt(line, index, t);
        const u = tr.u + tr.dir * CAR_LENGTH * k; // the middle of the front car
        const across = line.at + tr.side * TRACK_OFFSET * k; // its own track, on the right of the direction of travel
        return { x: along ? u : across, y: (line.height + RAIL_TOP) * k, z: along ? across : u, hx: along ? tr.dir : 0, hz: along ? 0 : tr.dir, moving: tr.moving };
      };
      routes.push(routeOf({ id: idOf(`metro-${line.id}`, index), kind: 'line', size: CAR_LENGTH * k, cabin: 'train', metre: TRAIN_METRE * k, place, body: place, lap: trainLap(line, index) }));
    }
  }
  const loop = metro ? metroLoop(city) : null;
  if (loop) {
    for (let index = 0; index < LOOP_TRAINS; index += 1) {
      const place = (t: number): ReturnType<Trip['place']> => {
        const tr = loopTrainAt(loop, index, t);
        const s = tr.s + CAR_LENGTH * k;
        const here = loopFrame(loop, s);
        const back = loopFrame(loop, s - LOOP_LOOK);
        const ahead = loopFrame(loop, s + LOOP_LOOK);
        const len = Math.hypot(ahead.x - back.x, ahead.z - back.z) || 1;
        return { x: here.x, y: (loop.height + RAIL_TOP) * k, z: here.z, hx: (ahead.x - back.x) / len, hz: (ahead.z - back.z) / len, moving: tr.moving };
      };
      routes.push(routeOf({ id: idOf('loop', index), kind: 'loop', size: CAR_LENGTH * k, cabin: 'train', metre: TRAIN_METRE * k, place, body: place, lap: loopLap(loop, index) }));
    }
  }
  const car = cableCar(city);
  if (car) {
    for (const index of [0, 1] as const) {
      const place = (t: number): ReturnType<Trip['place']> => {
        const c = cabinAt(car, index, t);
        const { hx, hz } = headingOf((u) => cabinAt(car, index, u), t);
        return { x: c.x, y: c.y - ROPE_UP * CABLE_METRE * k, z: c.z, hx, hz, moving: c.moving };
      };
      routes.push(routeOf({ id: idOf('cable', index), kind: 'cable', size: CAR_LENGTH * k * 0.6, cabin: 'cable', metre: CABLE_METRE * k, place, body: place, lap: cableLap(car, index) }));
    }
  }
  const metre = FLEET_METRE * city.propScale;
  for (let slot = 0; traffic && slot < Math.min(traffic.caps.car, RIDE_CARS); slot += 1) {
    // A car of the street traffic. It joins the road once the city has reached its route: until then it waits at its first place.
    let first: number | null = null;
    const start = (): number => {
      if (first === null) {
        first = CAR_SCAN_END;
        for (let s = 0; s < CAR_SCAN_END; s += CAR_SCAN_STEP) if (traffic.poseAt('car', slot, s)) { first = s; break; }
      }
      return first;
    };
    const spot = (t: number): { x: number; y: number; z: number } | null => traffic.poseAt('car', slot, Math.max(t, start()));
    if (!spot(start())) continue;
    const place = (t: number): ReturnType<Trip['place']> => {
      const p = spot(t)!;
      const { hx, hz, known } = headingOf(spot, t); // (at a red light it keeps facing the road ahead)
      return { x: p.x, y: p.y, z: p.z, hx, hz, moving: known };
    };
    routes.push(routeOf({ id: idOf('car', slot), kind: 'car', size: 4.4 * metre, cabin: 'car', metre, place, body: place }));
  }
  const taken = new Map<string, number>();
  for (const craft of fleet) {
    const seat = CRAFT_CABINS[craft.file];
    const n = taken.get(craft.file) ?? 0;
    if (!seat || n >= seat.most) continue;
    const a = craft.at(0);
    const b = craft.at(30);
    if (Math.hypot(a.x - b.x, a.z - b.z) < metre * 20) continue; // at anchor: not a trip
    taken.set(craft.file, n + 1);
    const place = (t: number): ReturnType<Trip['place']> => {
      const p = craft.at(t);
      const hx = Math.cos(p.yaw);
      const hz = Math.sin(p.yaw);
      return { x: p.x + hx * seat.forward * metre, y: p.y + seat.up * metre, z: p.z + hz * seat.forward * metre, hx, hz, moving: true, pitch: p.pitch ?? 0, roll: p.roll ?? 0 };
    };
    routes.push(routeOf({ id: idOf(seat.cabin, n), kind: seat.cabin as RideKind, size: seat.length * metre, cabin: seat.cabin, metre, place, body: (t) => craft.at(t) }));
  }
  return routes;
}

/** Gap kept between the follow camera and a wall (plate metres). */
const CHASE_WALL_GAP = 0.05;

export interface Vec3 {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

/**
 * How much of the way from the vehicle (`from`) to the follow camera (`to`) is free of buildings, from 0 to 1 (plate units).
 * The ray is tested against the footprint box of every lot, as tall as its highest possible building. Pure in the city.
 */
export function chaseClearance(city: City, from: Vec3, to: Vec3): number {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const dz = to.z - from.z;
  const length = Math.hypot(dx, dy, dz);
  if (length < 1e-6) return 1;
  let nearest = 1;
  for (const spot of townPool(city, 'building')) {
    const lot = spot as Lot;
    const half = lotHalfWidth(lot);
    const top = (RECIPE_HEIGHT.base + RECIPE_HEIGHT.extra) * (BUILDING_VARIANT_HEIGHT[lot.variant] ?? 1);
    // slab test against the box [x ± half] × [0, top] × [z ± half]
    let t0 = 0;
    let t1 = nearest;
    const slabs: ReadonlyArray<readonly [number, number, number, number]> = [
      [from.x, dx, lot.x - half, lot.x + half],
      [from.y, dy, 0, top],
      [from.z, dz, lot.z - half, lot.z + half],
    ];
    let hit = true;
    for (const [o, d, lo, hi] of slabs) {
      if (Math.abs(d) < 1e-9) {
        if (o < lo || o > hi) {
          hit = false;
          break;
        }
        continue;
      }
      const a = (lo - o) / d;
      const b = (hi - o) / d;
      t0 = Math.max(t0, Math.min(a, b));
      t1 = Math.min(t1, Math.max(a, b));
      if (t0 > t1) {
        hit = false;
        break;
      }
    }
    if (hit) nearest = Math.min(nearest, t0);
  }
  return nearest >= 1 ? 1 : Math.max(0, nearest - CHASE_WALL_GAP / length);
}

/** Two columns stand under a viaduct at each pillar: this far on either side of its axis, this thick (transit units). */
const COLUMN_OFF = 0.17;
const COLUMN_HALF = 0.045;

/** Does a column of a viaduct stand between two points of the street? */
function behindColumn(city: City, a: Vec3, b: Vec3): boolean {
  const [dx, dz] = [b.x - a.x, b.z - a.z];
  const len2 = dx * dx + dz * dz || 1;
  for (const line of metroLines(city)) {
    if (Math.min(a.y, b.y) > line.height * city.transitScale) continue;
    for (const u of line.pillars) {
      for (const side of [-1, 1]) {
        const across = line.at + side * COLUMN_OFF * city.transitScale;
        const [x, z] = line.axis === 'x' ? [u, across] : [across, u];
        const f = Math.min(1, Math.max(0, ((x - a.x) * dx + (z - a.z) * dz) / len2));
        if (Math.hypot(a.x + dx * f - x, a.z + dz * f - z) < COLUMN_HALF * city.transitScale) return true;
      }
    }
  }
  return false;
}

/**
 * Does the camera of an outside shot see its vehicle, from the first picture to the last (no house, column of a viaduct or mountain between
 * them, and the camera above the ground and the sea)? Otherwise the film goes back to a seat. Pure.
 */
export function filmClear(city: City, cabin: RideCabin, shot: RideShot, from: number, to: number): boolean {
  const { metre } = cabin;
  const ground = city.coast ? islandGround(city.coast) : () => 0;
  for (let i = 0; i <= 6; i += 1) {
    const f = i / 6;
    const place = cabin.at(from + (to - from) * f);
    const between = (axis: 0 | 1 | 2): number => shot.eye[0][axis] + (shot.eye[1][axis] - shot.eye[0][axis]) * f;
    const eye = cabinPoint(place, [between(0), between(1), between(2)], metre);
    const body = cabinPoint(place, [0, 1.2, 0], metre);
    for (const g of [1, 0.75, 0.5]) { // the camera, then the way to the vehicle
      const p = { x: body.x + (eye.x - body.x) * g, y: body.y + (eye.y - body.y) * g, z: body.z + (eye.z - body.z) * g };
      if (p.y < Math.max(city.coast ? city.coast.sea : 0, ground(p.x, p.z)) + (g === 1 ? 0.25 * metre : 0)) return false;
    }
    if (chaseClearance(city, body, eye) < 1 || behindColumn(city, body, eye)) return false;
  }
  return true;
}
