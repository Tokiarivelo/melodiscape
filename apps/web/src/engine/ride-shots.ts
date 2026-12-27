/**
 * The film of a ride: which picture the camera takes of a vehicle at time `t`. A shot is a slow move between two places, all in the metres
 * of the cabin (x forward, y up, z to the right), so the camera travels with the vehicle; the cuts fall on the beats of the song, every
 * four bars. Inside and outside follow each other, as in a film: where one sits, then what one sits in. Pure in the kind, the beats and `t`.
 */
import { FLYER_KINDS, RIDE_EYES, type CabinKind, type FlyerKind, type SeatVec } from './ride-seats';

export interface RideShot {
  readonly name: string;
  /** Taken from within the cabin (its interior is drawn, the vehicle of the town is not). */
  readonly inside: boolean;
  readonly eye: readonly [SeatVec, SeatVec];
  readonly at: readonly [SeatVec, SeatVec];
}

export interface RideFrame {
  readonly index: number;
  readonly shot: RideShot;
  readonly from: number;
  readonly to: number;
  readonly eye: SeatVec;
  readonly at: SeatVec;
}

const shot = (name: string, inside: boolean, eye: readonly [SeatVec, SeatVec], at: SeatVec | readonly [SeatVec, SeatVec]): RideShot =>
  ({ name, inside, eye, at: typeof at[0] === 'number' ? [at as SeatVec, at as SeatVec] : (at as readonly [SeatVec, SeatVec]) });

/** Half the length and the height of the middle of each aircraft that is flown from its own file (metres of the file), and where its middle is. */
const FLYER_SIZES: Readonly<Record<FlyerKind, { readonly half: number; readonly up: number; readonly mid: number }>> = {
  biplane: { half: 4.3, up: 1.6, mid: -0.9 },
  glider: { half: 4.5, up: 1, mid: -0.9 },
  seaplane: { half: 7.9, up: 2.8, mid: -0.1 },
  propliner: { half: 9.9, up: 2.6, mid: -2.6 },
  freighter: { half: 15.2, up: 4.2, mid: -0.5 },
  jet: { half: 8.9, up: 2.2, mid: -0.5 },
  airship: { half: 29, up: 8, mid: 0 },
  blimp: { half: 20, up: 7, mid: 0 },
  giant: { half: 59.5, up: 13, mid: 0.6 },
  lifter: { half: 44.5, up: 12, mid: 0.5 },
};

/** The film of an aircraft from its size: the pilot's view, the whole of it from ahead, the instruments, its engines through the side window, from behind, from above. */
function flyerShots(kind: FlyerKind): readonly RideShot[] {
  const [ex, ey, ez] = RIDE_EYES[kind];
  const { half, up, mid } = FLYER_SIZES[kind];
  const side = ez > 0 ? 1 : -1;
  const far = half * 1.15 + 5;
  const middle: SeatVec = [mid, up, 0];
  return [
    shot('seat', true, [[ex - 0.06, ey + 0.02, ez], [ex + 0.05, ey, ez * 0.92]], [[ex + 14, ey - 0.6, ez], [ex + 14, ey - 1, ez + 2.2]]),
    shot('front', false, [[mid + far * 1.5, up + half * 0.12, far * 0.95], [mid + far * 1.2, up - half * 0.1, far * 1.15]], middle),
    shot('desk', true, [[ex - 0.16, ey + 0.05, ez * 0.4], [ex - 0.02, ey, ez * 0.15]], [[ex + 0.8, ey - 0.52, ez * 0.3], [ex + 1.2, ey - 0.5, 0]]),
    shot('chase', false, [[mid - far * 1.7, up + half * 0.5, far * 0.45], [mid - far * 1.45, up + half * 0.32, -far * 0.45]], [mid + half, up - half * 0.1, 0]),
    shot('window', true, [[ex - 0.02, ey, ez * 0.9], [ex + 0.04, ey - 0.02, ez]], [[ex + 3, ey - 2.2, ez + side * 8], [ex + 1.2, ey - 2, ez + side * 8]]),
    shot('crane', false, [[mid - far * 0.6, up + far * 1.25, -far * 0.9], [mid - far, up + far * 1.6, -far * 0.4]], [mid + half * 0.3, up, 0]),
  ];
}

export const RIDE_SHOTS: Readonly<Record<CabinKind, readonly RideShot[]>> = {
  car: [
    shot('seat', true, [[-0.52, 1.12, -0.36], [-0.46, 1.1, -0.34]], [[12, 0.3, 0.2], [12, 0.2, 1.6]]),
    shot('front', false, [[6.8, 0.75, 3.1], [5.3, 1.15, 2.3]], [0.1, 0.72, 0]),
    shot('wheel', true, [[-0.66, 1.08, 0.3], [-0.5, 1.02, 0.12]], [[0.9, 0.7, -0.62], [1.4, 0.74, -0.5]]),
    shot('side', false, [[1.6, 0.42, 3.6], [-0.9, 0.5, 3.3]], [[0.2, 0.62, 0], [-0.1, 0.62, 0]]),
    shot('chase', false, [[-7.4, 2.3, -1], [-5.9, 1.7, 0.7]], [5, 0.8, 0]),
    shot('crane', false, [[-8, 5.5, 4], [-12, 10, 1]], [5, 0, 0]),
  ],
  train: [
    shot('seat', true, [[2.3, 2.86, 0], [3.3, 2.82, 0]], [30, 1.2, 0]),
    shot('front', false, [[20, 4.4, 9], [14, 3.4, 7]], [2, 2.2, 0]),
    shot('window', true, [[4.5, 2.56, 0.45], [4.4, 2.56, 0.65]], [[8.5, 1.9, 9], [6.5, 1.8, 10]]),
    shot('side', false, [[4, 3, 14], [-10, 3.8, 14]], [[2, 2.2, 0], [-8, 2.2, 0]]),
    shot('saloon', true, [[4.4, 2.8, 0.2], [3.7, 2.78, -0.1]], [-6, 2.25, 0]),
    shot('crane', false, [[-26, 12, 15], [-32, 19, 9]], [12, 0, 0]),
  ],
  cable: [
    shot('seat', true, [[-0.7, 1.52, 0.42], [-0.5, 1.5, 0.36]], [[10, -0.6, 0.6], [10, -0.9, 2]]),
    shot('front', false, [[10, -1.6, 7], [7.5, 0.2, 8]], [0, 1.3, 0]),
    shot('window', true, [[-0.35, 1.52, -0.2], [0.25, 1.5, -0.25]], [[1.5, -2.6, 9], [3.5, -2.2, 9]]),
    shot('chase', false, [[-13, 5, -4], [-10, 3.2, 3]], [10, -1.6, 0]),
  ],
  balloon: [
    shot('seat', true, [[-0.48, 1.7, 0.2], [-0.4, 1.68, 0.1]], [[10, -0.4, -1], [10, -0.8, 2]]),
    shot('wide', false, [[42, 6, 24], [32, 13, 32]], [0, 11.5, 0]),
    shot('burner', true, [[-0.5, 1.45, 0.3], [-0.42, 1.5, 0.2]], [[0.25, 5.2, -0.1], [0.05, 6, 0]]),
    shot('rail', true, [[0.42, 1.78, 0.3], [0.42, 1.74, 0.36]], [[5, -4.5, 5], [6.5, -3.5, 4]]),
    shot('below', false, [[15, -7, -13], [20, -4, -7]], [0, 9.5, 0]),
  ],
  heli: [
    shot('seat', true, [[1.3, 1.88, 0.33], [1.38, 1.86, 0.3]], [[12, -0.6, 0.6], [12, -0.8, 2.4]]),
    shot('front', false, [[13, 3, 7], [10, 1.5, 8.5]], [0, 1.6, 0]),
    shot('panel', true, [[1.2, 1.94, 0.02], [1.32, 1.9, 0]], [[2.7, 1.42, 0], [3.4, 1.4, 0.1]]),
    shot('chase', false, [[-17, 4.6, 4], [-14, 3.2, -4]], [6, 0.8, 0]),
    shot('door', true, [[1.46, 1.8, 0.3], [1.5, 1.78, 0.36]], [[5.4, -1.8, 7], [4, -1.6, 7]]),
    shot('crane', false, [[-6, 15, 11], [-11, 19, 5]], [3, 0, 0]),
  ],
  plane: [
    shot('seat', true, [[0.24, 1.88, -0.25], [0.32, 1.86, -0.25]], [[12, 0.8, 0], [12, 0.5, -1]]),
    shot('front', false, [[13, 1.6, 7], [10, 3, 9]], [0, 1.5, 0]),
    shot('wing', true, [[0.18, 1.78, -0.16], [0.24, 1.76, -0.2]], [[4, 0.4, -8], [1.5, 0.2, -8]]),
    shot('chase', false, [[-16, 4.4, 4], [-13, 3, -4]], [7, 1, 0]),
    shot('crane', false, [[-6, 13, -11], [-10, 17, -5]], [3, 0, 0]),
  ],
  boat: [
    shot('seat', true, [[-0.66, 1.56, 0.44], [-0.6, 1.52, 0.4]], [[12, 0.2, 0.2], [12, 0, 1.8]]),
    shot('front', false, [[11, 1, 5.5], [8, 0.8, 6]], [0, 0.8, 0]),
    shot('wheel', true, [[-0.72, 1.62, -0.3], [-0.6, 1.5, -0.1]], [[1, 0.72, 0.62], [1.6, 0.8, 0.6]]),
    shot('side', false, [[3, 0.7, 8], [-4, 1.3, 7.5]], [[1, 0.8, 0], [-1, 0.8, 0]]),
    shot('wake', true, [[0.2, 1.75, -0.3], [0.2, 1.7, 0.3]], [-8, 0.3, 0]),
    shot('crane', false, [[-10, 7, 5], [-15, 12, 1]], [6, 0, 0]),
  ],
  sub: [
    shot('seat', true, [[3.9, 2.26, 0.37], [4.02, 2.24, 0.3]], [[14, 1.2, 0.4], [14, 1, 2]]),
    shot('front', false, [[17, 3.6, 8], [12.5, 2.6, 9]], [1.5, 2.2, 0]),
    shot('port', true, [[0.5, 2.24, 0.1], [0.62, 2.18, 0.34]], [[1, 1.9, 6], [2, 1.7, 6]]),
    shot('side', false, [[5, 2.4, 12], [-5, 3, 12]], [[2, 2.3, 0], [-2, 2.3, 0]]),
    shot('saloon', true, [[3.3, 2.7, 0.72], [2.6, 2.66, 0.74]], [-4.4, 1.9, -0.1]),
    shot('chase', false, [[-19, 6, 5], [-15, 4.4, -5]], [6, 2, 0]),
  ],
  bathy: [
    shot('seat', true, [[0.04, 2.94, 0.42], [0.16, 2.92, 0.34]], [[12, 1.4, 0.4], [12, 1, 2]]),
    shot('front', false, [[11, 3.2, 5], [8.5, 4, 7]], [0, 3, 0]),
    shot('boards', true, [[-0.9, 3.05, -0.1], [-0.6, 2.98, -0.2]], [[1.4, 2.7, 1.1], [1.6, 2.7, 0.7]]),
    shot('side', false, [[4, 1.4, 9], [-3, 2, 9.5]], [0, 2.9, 0]),
    shot('crane', false, [[-7, 9, 6], [-9, 12, 2]], [3, 1, 0]),
  ],
  diver: [
    shot('seat', true, [[1.26, 2.46, 0.42], [1.38, 2.44, 0.36]], [[12, 1, 0.4], [12, 0.6, 2]]),
    shot('front', false, [[11, 2.6, 5], [8, 1.8, 6.4]], [0.8, 1.9, 0]),
    shot('desk', true, [[1.12, 2.62, 0], [1.24, 2.56, 0.1]], [[2.6, 1.6, 0], [3.4, 1.3, 0.4]]),
    shot('arms', false, [[6.4, 1.1, 2.6], [5.2, 1.6, 3.4]], [2.2, 1.6, 0]),
    shot('side', false, [[4, 1.6, 9], [-4, 2.4, 9]], [[1, 2, 0], [-1, 2, 0]]),
    shot('crane', false, [[-8, 8, 6], [-10, 11, 2]], [3, 0.6, 0]),
  ],
  zeppelin: [
    shot('seat', true, [[2.66, 2.14, 0.44], [2.78, 2.12, 0.4]], [[14, 0.4, 0.4], [14, 0, 2.4]]),
    shot('front', false, [[36, 5, 18], [28, 3, 22]], [0, 6.4, 0]),
    shot('saloon', true, [[1.9, 2.24, 0.1], [1.5, 2.2, 0]], [[-3.4, 1.7, -0.3], [-3.4, 1.7, 0.2]]),
    shot('gondola', false, [[11, 1.4, 8], [6, 1.8, 9]], [[1, 2.6, 0], [0, 2.8, 0]]),
    shot('window', true, [[0.2, 2.16, 0.3], [0.05, 2.12, 0.45]], [[2, -1, 9], [3.4, -1.4, 9]]),
    shot('chase', false, [[-46, 16, 12], [-38, 11, -14]], [8, 5, 0]),
  ],
  saucer: [
    shot('seat', true, [[0.08, 3.18, 0.55], [0.18, 3.16, 0.48]], [[12, 1.8, 0.6], [12, 1.4, 2.2]]),
    shot('front', false, [[14, 3.4, 7], [10.5, 5, 9]], [0, 2.2, 0]),
    shot('desk', true, [[-0.5, 3.34, -0.2], [-0.3, 3.26, 0]], [[1.7, 2.4, 0.5], [1.8, 2.4, -0.3]]),
    shot('below', false, [[8, -4.5, -8], [11, -2.5, -5]], [0, 1.6, 0]),
    shot('crane', false, [[-9, 11, 8], [-13, 15, 3]], [4, 0, 0]),
  ],
  galleon: [
    shot('seat', true, [[-4.3, 4.54, 0.34], [-4.16, 4.5, 0.3]], [[14, 3.2, 0.4], [14, 2.6, 2]]),
    shot('front', false, [[26, 6, 14], [19, 4, 17]], [0, 6.6, 0]),
    shot('wheel', true, [[-4.6, 4.7, -0.7], [-4.4, 4.5, -0.5]], [[-2.6, 3.7, 0.4], [0, 3.2, 0.6]]),
    shot('deck', true, [[4.2, 4.1, -0.5], [3.4, 4, -0.3]], [-6, 3.8, 0.2]),
    shot('below', false, [[12, -6, -13], [16, -3, -9]], [0, 5, 0]),
    shot('chase', false, [[-28, 12, 10], [-23, 8, -12]], [6, 5, 0]),
  ],
  ...(Object.fromEntries(FLYER_KINDS.map((kind) => [kind, flyerShots(kind)])) as unknown as Record<FlyerKind, readonly RideShot[]>),
};

/** Beats in a shot (four bars), and the seconds a shot lasts at least; without beats a shot lasts `SHOT_SEC`. */
const SHOT_BEATS = 16;
const SHOT_MIN_SEC = 5;
const SHOT_SEC = 8;
const cutsOf = new WeakMap<readonly number[], readonly number[]>();

/** The instants the picture changes, the first one at 0. */
export function rideCuts(beats: readonly number[]): readonly number[] {
  const known = cutsOf.get(beats);
  if (known) return known;
  const cuts = [0];
  for (let i = 0; i < beats.length; i += SHOT_BEATS) if (beats[i]! - cuts.at(-1)! >= SHOT_MIN_SEC) cuts.push(beats[i]!);
  cutsOf.set(beats, cuts);
  return cuts;
}

const mix = (a: SeatVec, b: SeatVec, f: number): SeatVec => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];

/** The shot at time `t`, and where its camera is. `clear(shot, from, to)` says whether a shot from outside sees its vehicle: one that does not is taken from the seat. */
export function rideShotAt(kind: CabinKind, beats: readonly number[], t: number, clear: (index: number, shot: RideShot, from: number, to: number) => boolean = () => true): RideFrame {
  const cuts = rideCuts(beats);
  let i = cuts.length - 1;
  while (i > 0 && cuts[i]! > t) i -= 1;
  let from = cuts[i]!;
  let to = cuts[i + 1] ?? Infinity;
  let index = i;
  if (to === Infinity) { // after the last beat (or without any): a steady change of picture
    const n = Math.max(0, Math.floor((t - from) / SHOT_SEC));
    index += n;
    from += n * SHOT_SEC;
    to = from + SHOT_SEC;
  }
  const list = RIDE_SHOTS[kind];
  let s = list[index % list.length]!;
  if (!s.inside && !clear(index, s, from, to)) s = list[0]!;
  const f = Math.min(1, Math.max(0, (t - from) / (to - from)));
  return { index, shot: s, from, to, eye: mix(s.eye[0], s.eye[1], f), at: mix(s.at[0], s.at[1], f) };
}
