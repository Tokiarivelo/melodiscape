/**
 * Driving a vehicle by hand (ride view): from the state of a vehicle, what the hands ask and the time gone by, its next state. Arcade rules, as in the
 * games everybody knows: a car coasts to a stop and turns only when it rolls, an aeroplane left alone flies level at its cruising speed and never
 * falls, a helicopter hovers when nothing is held, a train only knows its rails. No clock, no random number, nothing drawn: the host calls `drive`
 * at every picture. A driven vehicle leaves the score of the song (like the walker, it belongs to the camera, not to `worldStateAt`).
 *
 * Places in plate units, speeds in metres a second of the vehicle's own metre.
 */
import type { CabinKind, CabinPlace } from './ride-seats';

/** What the hands ask, each from -1 to 1. */
export interface PilotInput {
  /** Faster or forward (1), brake or backward (-1). */
  readonly gas: number;
  /** To the right (1), to the left (-1). */
  readonly steer: number;
  /** Up or nose up (1), down (-1): what flies or dives. */
  readonly lift: number;
  /** The hand brake of a car. */
  readonly brake: boolean;
  /** More power: a car or a boat in a hurry. */
  readonly boost: boolean;
  /** Nobody holds the wheel (the pilot walks about): what flies or floats keeps its way. */
  readonly hold: boolean;
}

export const HANDS_OFF: PilotInput = { gas: 0, steer: 0, lift: 0, brake: false, boost: false, hold: false };

/** `road`: wheels. `boat`: a hull on the water. `rail`: along its own route. `plane`: must move to fly. `hover`: may stand still in the air or the water. */
export type PilotClass = 'road' | 'boat' | 'rail' | 'plane' | 'hover';

export interface PilotSpec {
  readonly class: PilotClass;
  /** Best speed, and backward (m/s). For rails: how many times the speed of the timetable. */
  readonly top: number;
  readonly back: number;
  /** Speed gained by power, and lost by itself (m/s each second). */
  readonly gain: number;
  readonly drag: number;
  /** Fastest turn (radians a second) and lean in it (radians). */
  readonly turn: number;
  readonly bank: number;
  /** Fastest climb (m/s) and nose up in it (radians). */
  readonly climb: number;
  readonly nose: number;
  /** Half the width that must pass between two houses (m). */
  readonly wide: number;
  /** Half its length and its height (m), for what flies: a bridge is met by a nose or by the top of an envelope too. */
  readonly long: number;
  readonly high: number;
  /** Speed of a plane left alone (m/s). */
  readonly cruise?: number;
}

const plane = (cruise: number, turn: number, wide: number, long: number, high: number): PilotSpec => ({ class: 'plane', top: cruise * 1.7, back: 4, gain: cruise / 5, drag: cruise / 9, turn, bank: 0.62, climb: cruise * 0.32, nose: 0.3, wide, long, high, cruise });
const ship = (top: number, turn: number, climb: number, wide: number, long: number, high: number): PilotSpec => ({ class: 'hover', top, back: top * 0.4, gain: top / 5, drag: top / 8, turn, bank: 0.05, climb, nose: 0.1, wide, long, high });
const rail: PilotSpec = { class: 'rail', top: 1.8, back: 1, gain: 0.5, drag: 0.35, turn: 0, bank: 0, climb: 0, nose: 0, wide: 0, long: 0, high: 0 };

export const PILOTS: Readonly<Record<CabinKind, PilotSpec>> = {
  car: { class: 'road', top: 26, back: 8, gain: 9, drag: 5, turn: 1.5, bank: -0.03, climb: 0, nose: 0, wide: 1, long: 2.2, high: 1.5 },
  boat: { class: 'boat', top: 20, back: 5, gain: 6, drag: 4, turn: 0.95, bank: 0.2, climb: 0, nose: 0.07, wide: 1.6, long: 4, high: 2 },
  train: rail,
  cable: rail,
  heli: { class: 'hover', top: 46, back: 14, gain: 16, drag: 13, turn: 1.15, bank: 0.28, climb: 13, nose: -0.2, wide: 5, long: 5.5, high: 3.5 },
  saucer: { class: 'hover', top: 40, back: 40, gain: 26, drag: 22, turn: 1.7, bank: 0.34, climb: 18, nose: -0.14, wide: 4, long: 4, high: 4 },
  balloon: { class: 'hover', top: 4, back: 4, gain: 1.2, drag: 0.6, turn: 0.35, bank: 0, climb: 5, nose: 0, wide: 7, long: 7, high: 25 },
  sub: ship(11, 0.42, 5, 2, 6, 4),
  bathy: { ...ship(6, 0.7, 5, 2, 2, 4), bank: 0.04 },
  diver: { ...ship(13, 0.95, 6, 2, 4, 3), bank: 0.3, nose: 0.22 },
  zeppelin: ship(19, 0.3, 6, 6, 14, 14),
  galleon: { ...ship(20, 0.45, 7, 4, 9, 14), bank: 0.12 },
  airship: ship(20, 0.28, 6, 8, 29, 16),
  blimp: ship(18, 0.36, 6, 6, 20, 15),
  giant: ship(24, 0.18, 5, 16, 60, 27),
  lifter: ship(20, 0.2, 5, 25, 45, 26),
  plane: plane(34, 0.72, 5.5, 4, 3),
  biplane: plane(26, 0.95, 5, 4, 3),
  glider: { ...plane(18, 0.62, 8.5, 4.5, 2.4), top: 30 },
  seaplane: plane(34, 0.55, 10, 8, 6.3),
  propliner: plane(46, 0.4, 14.5, 10, 5),
  freighter: plane(46, 0.36, 20, 15, 12),
  jet: plane(62, 0.6, 8.5, 9, 5),
};

/** Can it go up and down? */
export const fliesBy = (kind: CabinKind): boolean => PILOTS[kind].class === 'plane' || PILOTS[kind].class === 'hover';

export interface PilotState {
  /** The origin of the cabin (plate units) and the way it points (radians, from +x to +z). */
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly yaw: number;
  readonly pitch: number;
  readonly roll: number;
  /** Forward speed, climb (m/s) and turn (radians a second, to the right). For rails, `speed` is how many times the timetable. */
  readonly speed: number;
  readonly climb: number;
  readonly turn: number;
  /** It stands on the ground (or a hull on the water). */
  readonly down: boolean;
  /** The instant of its own timetable a train has reached. */
  readonly way: number;
}

/** What is round the vehicle, in plate units. */
export interface PilotWorld {
  /** Plate units in one of its metres. */
  readonly metre: number;
  /** Lowest place of the cabin origin over (x, z): the street, the water, a hill. */
  readonly floor: (x: number, z: number) => number;
  /** Highest place. */
  readonly ceiling: number;
  /** May it be there, pointing that way (`y`: its origin)? No: a wall, a viaduct, the water for wheels, the bank for a hull, the end of the world. */
  readonly free: (x: number, y: number, z: number, yaw?: number) => boolean;
  /** The timetable of a train: does it move at this instant, and is the way free there? */
  readonly rail?: { readonly moving: (way: number) => boolean; readonly free: (way: number, from: number) => boolean };
}

/** The vehicle as it is when one takes it over: it keeps the way it had. */
export function takeOver(kind: CabinKind, place: CabinPlace & { readonly pitch?: number; readonly roll?: number }, metre: number, before: CabinPlace, since: number, t: number): PilotState {
  const spec = PILOTS[kind];
  const run = ((place.x - before.x) * place.hx + (place.z - before.z) * place.hz) / Math.max(1e-6, since) / metre;
  return {
    x: place.x, y: place.y, z: place.z, yaw: Math.atan2(place.hz, place.hx), pitch: place.pitch ?? 0, roll: place.roll ?? 0,
    speed: spec.class === 'rail' ? (Math.abs(run) > 0.05 ? 1 : 0) : Math.max(0, Math.min(spec.top, run)), climb: 0, turn: 0, down: spec.class === 'road' || spec.class === 'boat', way: t,
  };
}

const toward = (from: number, to: number, step: number): number => (from < to ? Math.min(to, from + step) : Math.max(to, from - step));
const ease = (from: number, to: number, rate: number, dt: number): number => from + (to - from) * (1 - Math.exp(-rate * dt));
const unit = (v: number): number => Math.max(-1, Math.min(1, Number.isFinite(v) ? v : 0));
/** A longer step than this is a pause of the page, not a move (seconds). */
const LONGEST = 0.1;
/** A train stands at its stops as long as nobody waits: its driver leaves this many times sooner. */
const DEPART = 8;
/** A plane looks this far ahead (seconds of flight), and turns this much at most to pass beside what is too high (radians). */
const AHEAD = Array.from({ length: 10 }, (_, i) => 0.3 + i * 0.25);
const ASIDE = [0.35, -0.35, 0.75, -0.75, 1.2, -1.2] as const;
/** Under this share of its cruising speed a plane no longer flies. */
const STALL = 0.55;

/** The next state. `level`: how the model must lean to fly level (the stance of a plane with a tail wheel). */
export function drive(kind: CabinKind, s: PilotState, asked: PilotInput, dtSec: number, world: PilotWorld, level = 0): PilotState {
  const dt = Math.min(LONGEST, Math.max(0, Number.isFinite(dtSec) ? dtSec : 0));
  if (dt === 0) return s;
  const spec = PILOTS[kind];
  const gas = unit(asked.gas);
  if (spec.class === 'rail') return along(spec, s, gas, asked.hold, dt, world);
  const { steer, lift } = avoid(spec, s, unit(asked.steer), unit(asked.lift), world);

  // speed
  const top = spec.top * (asked.boost && spec.class !== 'plane' ? 1.4 : 1);
  const airborne = spec.class === 'plane' && !s.down;
  let speed = s.speed;
  if (gas > 0) speed = speed < 0 ? toward(speed, 0, spec.gain * 2.5 * dt) : toward(speed, Math.max(top * gas, Math.min(speed, top)), spec.gain * (asked.boost ? 1.5 : 1) * dt);
  else if (gas < 0) speed = speed > 0 ? toward(speed, airborne ? spec.cruise! * 0.62 : 0, spec.gain * (spec.class === 'hover' ? 1.3 : 2.5) * dt) : toward(speed, spec.back * gas, spec.gain * 0.7 * dt);
  else if (airborne) speed = toward(speed, spec.cruise!, spec.drag * dt);
  else if (!(asked.hold && spec.class === 'hover')) speed = toward(speed, 0, spec.drag * dt);
  if (asked.brake) speed = toward(speed, 0, spec.gain * 3.5 * dt);
  if (speed > top) speed = toward(speed, top, spec.drag * dt);

  // turn: wheels and hulls bite with their speed, backward the other way round; what hovers turns on the spot
  const pace = speed / spec.top;
  const grip = spec.class === 'hover' ? 1 : spec.class === 'plane' ? (s.down ? Math.min(1, speed / 6) : 1) : Math.sign(speed) * Math.min(1, Math.abs(speed) / 5) * (1 - 0.55 * Math.abs(pace)) * (asked.brake ? 1.5 : 1);
  let turn = ease(s.turn, steer * spec.turn * grip, spec.class === 'road' ? 9 : 3.5, dt);
  let yaw = s.yaw + turn * dt;
  const stood = world.free(s.x, s.y, s.z, s.yaw);
  if (stood && turn !== 0 && !world.free(s.x, s.y, s.z, yaw)) [turn, yaw] = [0, s.yaw]; // the tail would swing into it

  // height
  let climb = 0;
  if (spec.class === 'hover') climb = ease(s.climb, lift * spec.climb, 2.5, dt);
  else if (spec.class === 'plane') {
    const wing = speed / spec.cruise!;
    const flies = wing >= STALL;
    const want = flies ? lift * spec.climb * Math.min(1.2, wing) : s.down ? 0 : -spec.climb * 0.5;
    climb = s.down && !(flies && lift > 0) ? 0 : ease(s.climb, want, 2, dt);
  }

  // the way: straight on, else along what is in the way, else it stands still
  const { metre } = world;
  const [dx, dz] = [Math.cos(yaw) * speed * dt * metre, Math.sin(yaw) * speed * dt * metre];
  let { x, z } = s;
  let y0 = s.y + climb * dt * metre;
  if (stood && climb !== 0 && !world.free(x, y0, z, yaw)) [y0, climb] = [s.y, 0]; // a roof under it, a bridge over it
  const steps = Math.max(1, Math.ceil((Math.abs(speed) * dt) / 1.5));
  for (let i = 0; i < steps; i += 1) {
    const [ax, az] = [dx / steps, dz / steps];
    if (world.free(x + ax, y0, z + az, yaw)) [x, z] = [x + ax, z + az];
    else if (!world.free(x, y0, z, yaw)) [x, z] = [x + ax, z + az]; // already in it (a house came down on it): let it out
    else if (Math.abs(ax) > 1e-9 && world.free(x + ax, y0, z, yaw)) x += ax;
    else if (Math.abs(az) > 1e-9 && world.free(x, y0, z + az, yaw)) z += az;
    else break;
  }
  const asks = Math.hypot(dx, dz);
  if (asks > 1e-9) {
    const went = Math.max(0, Math.hypot(x - s.x, z - s.z) / asks); // a scrape slows it, a wall stops it
    if (went < 0.98) speed *= Math.max(spec.class === 'plane' && !s.down ? 0.7 : 0, 1 - (1 - went) * Math.min(1, 14 * dt));
  }
  const floor = world.floor(x, z);
  const grounded = spec.class === 'road' || spec.class === 'boat';
  const y = grounded ? ease(s.y, floor, 12, dt) : Math.max(floor, Math.min(world.ceiling, y0));
  const down = grounded || y <= floor + 1e-6;
  if (down && climb < 0) climb = 0;
  if (!grounded && y >= world.ceiling && climb > 0) climb = 0;

  // lean
  const lean = spec.class === 'hover' ? steer * (0.35 + 0.65 * Math.min(1, Math.abs(pace) * 1.5)) : (turn / spec.turn) * (spec.class === 'plane' && down ? 0 : Math.min(1, Math.abs(pace) * 2));
  const roll = ease(s.roll, lean * spec.bank, 3, dt);
  const tilt = spec.nose < 0 ? spec.nose * pace : spec.class === 'boat' ? spec.nose * Math.max(0, pace) : spec.climb > 0 ? spec.nose * (climb / spec.climb) : 0;
  const pitch = ease(s.pitch, spec.class === 'plane' && down && speed < spec.cruise! * STALL ? 0 : level + tilt, 3, dt);
  return { x, y, z, yaw, pitch, roll, speed, climb, turn, down, way: s.way };
}

/**
 * A plane cannot stop before a wall: it climbs over what stands in its way, or passes beside when that is too high. The hands come first: whoever
 * steers or pushes the nose down is left alone, and meets the wall (`free`).
 */
function avoid(spec: PilotSpec, s: PilotState, steer: number, lift: number, world: PilotWorld): { steer: number; lift: number } {
  if (spec.class !== 'plane' || s.down || lift < 0) return { steer, lift };
  const ahead = (yaw: number, sec: number, up: number): boolean => {
    const far = Math.max(s.speed, spec.cruise! * STALL) * sec * world.metre;
    return world.free(s.x + Math.cos(yaw) * far, Math.min(world.ceiling, s.y + up * sec * world.metre), s.z + Math.sin(yaw) * far, yaw);
  };
  if (AHEAD.every((sec) => ahead(s.yaw, sec, Math.min(0, s.climb)))) return { steer, lift };
  const best = spec.climb * 0.8;
  if (steer !== 0 || AHEAD.every((sec) => ahead(s.yaw, sec, best))) return { steer, lift: 1 };
  const way = ASIDE.find((a) => AHEAD.every((sec) => ahead(s.yaw + a, sec, best)));
  return { steer: way === undefined ? 1 : Math.sign(way), lift: 1 };
}

/** Along the rails: the throttle runs its timetable faster, slower or backward. */
function along(spec: PilotSpec, s: PilotState, gas: number, hold: boolean, dt: number, world: PilotWorld): PilotState {
  let speed = s.speed;
  if (gas > 0) speed = toward(speed, speed < 0 ? 0 : spec.top * gas, spec.gain * (speed < 0 ? 2 : 1) * dt);
  else if (gas < 0) speed = toward(speed, speed > 0 ? 0 : spec.back * gas, spec.gain * (speed > 0 ? 2 : 1) * dt);
  else if (!hold) speed = toward(speed, 0, spec.drag * dt);
  const { rail: line } = world;
  let { way } = s;
  // the wait at a stop goes by faster, up to the instant the doors are shut
  for (let i = 0; i < DEPART && (i === 0 || (line && !line.moving(way))); i += 1) {
    const next = Math.max(0, way + speed * dt);
    if (speed !== 0 && (next === way || (line && !line.free(next, way)))) return { ...s, way, speed: 0 };
    way = next;
  }
  return { ...s, way, speed };
}

/** Kilometres an hour, for the dial. */
export const kmh = (metresASecond: number): number => Math.round(Math.abs(metresASecond) * 3.6);
