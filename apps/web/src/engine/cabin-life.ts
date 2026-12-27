/**
 * What lives in the aircraft: who sits where, the needles of the dials, the artificial horizon. The places come from the build scripts
 * (`scripts/blender/cabin_kit.py`, gathered in `cabin-life.json` by `tools/life.py`); this file says how they move. Pure functions of the song time and
 * of what the craft does, no clock of their own. Metres in the frame of the file: x forward, y up, z to the right.
 */
import table from './cabin-life.json';

/** What a needle follows; `still` trembles where it stands (oil, pressure, volts). */
export type DialShows = 'speed' | 'alt' | 'climb' | 'turn' | 'heading' | 'engine' | 'still';
type Vec = readonly [number, number, number];

export interface CabinDial {
  readonly at: Vec;
  /** To the right and to the top of the dial, as the pilot reads it. */
  readonly right: Vec;
  readonly up: Vec;
  readonly r: number;
  /** Degrees clockwise from the top, at rest and at the end of the scale. */
  readonly from: number;
  readonly to: number;
  readonly shows: DialShows;
  /** Share of the scale of a needle that has nothing to follow. */
  readonly rest: number;
}

export interface CabinHorizon {
  readonly at: Vec;
  readonly right: Vec;
  readonly up: Vec;
  readonly w: number;
  readonly h: number;
  readonly round: boolean;
}

export interface CabinSeat {
  /** File of the person (`scripts/blender/build_people.py`). */
  readonly who: string;
  /** Middle of the top of the cushion, the way the person faces, the way up. */
  readonly at: Vec;
  readonly forward: Vec;
  readonly up: Vec;
  /** Where the head rests, degrees to the left. */
  readonly look: number;
}

export interface CabinLife {
  readonly dials: readonly CabinDial[];
  readonly horizons: readonly CabinHorizon[];
  readonly seats: readonly CabinSeat[];
  /** The point of the file its copies in a town stand on: the middle of its box, at its lowest. */
  readonly mid: Vec;
  /** A person: where the head turns (x, y, z) and over how many metres the neck twists. */
  readonly neck: readonly [number, number, number, number] | null;
}

interface Row {
  readonly dials: readonly (readonly (number | string)[])[];
  readonly horizons: readonly (readonly number[])[];
  readonly seats: readonly (readonly (number | string)[])[];
  readonly mid: readonly number[];
  readonly neck?: readonly number[];
}

const three = (row: readonly (number | string)[], from: number): Vec => [Number(row[from]), Number(row[from + 1]), Number(row[from + 2])];
const NOTHING: CabinLife = { dials: [], horizons: [], seats: [], mid: [0, 0, 0], neck: null };
const LIFE: ReadonlyMap<string, CabinLife> = new Map(
  Object.entries(table as unknown as Record<string, Row>).map(([file, row]) => [
    file,
    {
      dials: row.dials.map((d) => ({ at: three(d, 0), right: three(d, 3), up: three(d, 6), r: Number(d[9]), from: Number(d[10]), to: Number(d[11]), shows: d[12] as DialShows, rest: Number(d[13]) })),
      horizons: row.horizons.map((d) => ({ at: three(d, 0), right: three(d, 3), up: three(d, 6), w: d[9]!, h: d[10]!, round: d[11] === 1 })),
      seats: row.seats.map((d) => ({ who: String(d[0]), at: three(d, 1), forward: three(d, 4), up: three(d, 7), look: Number(d[10]) })),
      mid: three(row.mid, 0),
      neck: row.neck ? ([row.neck[0]!, row.neck[1]!, row.neck[2]!, row.neck[3]!] as const) : null,
    },
  ]),
);

/** What lives in a file; nothing for a file without a cabin. */
export const cabinLife = (file: string): CabinLife => LIFE.get(file) ?? NOTHING;
/** Whether anybody is drawn aboard. Off (owner, 2026-12-27): one is alone in the craft and walks about in it (`cabin-walk.ts`); no file of a person is loaded. */
export const PEOPLE_ABOARD: boolean = false;
/** Every file with something alive in it, for the tests. */
export const LIVING_FILES: readonly string[] = [...LIFE.keys()];

/** What a craft does at an instant. */
export interface Flight {
  /** Share of a brisk ride, 0..1. */
  readonly speed: number;
  /** Radians a second, to the right. */
  readonly bend: number;
  /** Metres above the plate, and metres a second upward. */
  readonly alt: number;
  readonly climb: number;
  /** Unit heading on the plate (x east, z south). */
  readonly hx: number;
  readonly hz: number;
}

const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));
/** A small unrest, never twice the same: -1..1. */
const shiver = (t: number, seed: number): number => 0.5 * Math.sin(t * 5.3 + seed * 1.7) + 0.3 * Math.sin(t * 9.1 + seed * 4.1) + 0.2 * Math.sin(t * 1.3 + seed * 2.3);

/** Metres of one turn of the long needle of an altimeter. */
export const ALT_TURN = 100;
/** Metres a second and radians a second at the ends of their dials. */
const CLIMB_END = 6;
const TURN_END = 0.5;

/** Share of its way (0..1; more than one turn for the altimeter) a needle has gone. `index` keeps two engines from trembling alike. */
export function dialShare(dial: Pick<CabinDial, 'shows' | 'rest'>, flight: Flight, t: number, index: number): number {
  switch (dial.shows) {
    case 'speed':
      return clamp(0.02 + 0.6 * flight.speed + 0.012 * flight.speed * shiver(t, index), 0, 1);
    case 'alt':
      return flight.alt / ALT_TURN;
    case 'climb':
      return clamp(0.5 + flight.climb / (2 * CLIMB_END) + 0.008 * shiver(t, index), 0.02, 0.98);
    case 'turn':
      return clamp(0.5 + flight.bend / (2 * TURN_END), 0.04, 0.96);
    case 'heading':
      return Math.atan2(flight.hx, -flight.hz) / (2 * Math.PI);
    case 'engine':
      return clamp(0.3 + 0.32 * flight.speed + 0.03 * clamp(flight.climb, -2, 2) + 0.014 * shiver(t, index), 0, 1);
    default:
      return clamp(dial.rest + 0.02 * shiver(t * 0.6, index), 0, 1);
  }
}

/** The angle of a needle, radians clockwise from the top. */
export const needleAngle = (dial: CabinDial, flight: Flight, t: number, index: number): number =>
  ((dial.from + (dial.to - dial.from) * dialShare(dial, flight, t, index)) * Math.PI) / 180;

const hash = (n: number): number => {
  const v = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return v - Math.floor(v);
};
/** How long a glance is held, and how long the head takes to go to the next one (seconds). */
const GLANCE = 4.2;
const MOVE = 0.7;

/** How far the head of the person in seat `index` is turned to the left (radians) at time `t`: it rests, looks elsewhere for a while, comes back. */
export function headTurn(seat: Pick<CabinSeat, 'look'>, t: number, index: number): number {
  const own = GLANCE * (0.8 + 0.5 * hash(index + 0.5));
  const at = t / own + hash(index) * 7;
  const n = Math.floor(at);
  const to = (k: number): number => {
    const h = hash(k * 3.1 + index * 17.3);
    return seat.look + (h < 0.45 ? 0 : (hash(k * 5.7 + index) - 0.5) * 70);
  };
  const s = clamp(((at - n) * own) / MOVE, 0, 1);
  const deg = to(n - 1) + (to(n) - to(n - 1)) * s * s * (3 - 2 * s);
  return (clamp(deg, -70, 70) * Math.PI) / 180;
}

/** The seat of the traveller, whose place is empty as long as one looks through their eyes: the one right under the eye. -1 when nobody sits there. */
export function seatOfEye(seats: readonly CabinSeat[], eye: Vec): number {
  let best = -1;
  let near = 0.45;
  seats.forEach(({ at }, i) => {
    const d = Math.hypot(at[0] - eye[0], at[2] - eye[2]);
    if (d < near && at[1] < eye[1]) {
      near = d;
      best = i;
    }
  });
  return best;
}
