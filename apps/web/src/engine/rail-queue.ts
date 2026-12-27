/**
 * Trains that share a track and never pass through one another. A line is one closed lap: out on one track, across at the terminus, back on the other. On
 * it every train has a place, and the way that is free before and behind it. Pure in the times the trains have reached on their timetables.
 */

/** The lap of a train: its timetable starts again after `cycle` seconds. */
export interface RailLap {
  /** Trains of the same line are on the same lap. */
  readonly line: string;
  readonly cycle: number;
  readonly length: number;
  /** Place on the lap at an instant of its timetable (plate units): never goes back, one `length` more each cycle. */
  readonly pos: (way: number) => number;
  /** Where the trains change track, at a terminus: from, to. One train at a time. */
  readonly points: readonly (readonly [number, number])[];
  /** It hangs and swings with the time of the song: it takes up its timetable again at a stop, where it is still. */
  readonly swings?: boolean;
}

/** Two trains keep this many of their cars between their middles. */
export const HEADWAY = 3.6;
/** A train slows down so as to have this share of the free way behind it in a second. */
const CARE = 0.8;
const around = (v: number, whole: number): number => ((v % whole) + whole) % whole;

/** The free way of a train at `p` toward the places `others` are at. `sense`: 1 before it, -1 behind it. Below zero: it is already too near. */
export function freeWay(lap: RailLap, p: number, others: readonly number[], car: number, sense: 1 | -1): number {
  const { length } = lap;
  const half = (HEADWAY * car) / 2;
  let room = Infinity;
  for (const q of others) {
    const gap = around(sense * (q - p), length);
    room = Math.min(room, gap - 2 * half);
    for (const [from, to] of lap.points) {
      // the points are taken until the last car has left them
      const [near, far] = sense > 0 ? [from, to] : [-to, -from];
      if (around(sense * q - near, length) > far - near + half) continue;
      const before = around(near - sense * p, length);
      if (before < gap) room = Math.min(room, before - half);
    }
  }
  return room;
}

/** How fast (times its timetable) a train may go at `way` with this free way before it. */
export function safeRate(lap: RailLap, way: number, room: number): number {
  const pace = (lap.pos(way + 0.2) - lap.pos(way)) / 0.2;
  return room === Infinity || pace < 1e-6 ? Infinity : (Math.max(0, room) * CARE) / pace;
}
