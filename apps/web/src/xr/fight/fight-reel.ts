/** The short moves of a fighter come as one long animation, a table for each joint (`motion/fight/moves.py`, `reel`): cut here into the clips it was made of, each with its marks. */
import { AnimationClip, type KeyframeTrack } from 'three';

/** Rows a second of the tables. */
const RATE = 30;
interface Told {
  readonly name: string;
  readonly first: number;
  readonly rows: number;
}
const isTold = (x: unknown): x is Told => {
  const { name, first, rows } = (x ?? {}) as Partial<Told>;
  return typeof name === 'string' && Number.isInteger(first) && Number.isInteger(rows) && first! >= 0 && rows! > 1;
};

/** The marks of each clip, as they are told in the file. */
export const toldClips = (extras: Readonly<Record<string, unknown>> | undefined): readonly (Told & Readonly<Record<string, unknown>>)[] => (Array.isArray(extras?.clips) ? (extras.clips as (Told & Readonly<Record<string, unknown>>)[]).filter(isTold) : []);
export const lengthOf = ({ rows }: Pick<Told, 'rows'>): number => (rows - 1) / RATE;

/** Null when a table is shorter than what is told of it. */
export function cutReel(reel: AnimationClip): AnimationClip[] | null {
  const told = toldClips(reel.userData);
  const last = Math.max(0, ...told.map(({ first, rows }) => first + rows));
  if (!told.length || reel.tracks.some((t) => t.times.length < last && t.times.length !== 2)) return null;
  return told.map(({ name, first, rows, ...marks }) => {
    const times = Float32Array.from({ length: rows }, (_, i) => i / RATE);
    const tracks = reel.tracks.map((track): KeyframeTrack => {
      const wide = track.getValueSize();
      const Kind = track.constructor as new (name: string, times: ArrayLike<number>, values: ArrayLike<number>) => KeyframeTrack;
      // What never moves was kept as two rows.
      if (track.times.length === 2) return new Kind(track.name, [0], track.values.slice(0, wide));
      return new Kind(track.name, times, track.values.slice(first * wide, (first + rows) * wide));
    });
    const clip = new AnimationClip(name, (rows - 1) / RATE, tracks);
    clip.userData = marks;
    return clip;
  });
}
