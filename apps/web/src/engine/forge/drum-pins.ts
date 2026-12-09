/**
 * Pins of the music box drum (spec 18 task 8.1), pure: every melody note of the Run stage becomes a pluck of one comb
 * tooth (low pitch → long tooth 0) and a pin on the drum placed so that it reaches the comb exactly on the note, given
 * the drum's beat-driven spin. Same song, same pins on every device.
 */
import { beatPhase } from './motion';
import { lastAtOrBefore } from './state';
import type { ForgeAnalysis } from './types';

export interface Pluck {
  readonly time: number;
  readonly tooth: number;
}

export interface DrumPin {
  readonly tooth: number;
  /** Angle round the drum axis, in the drum's own frame (radians, [0, 2π)). */
  readonly angle: number;
}

export interface DrumMelody {
  readonly plucks: readonly Pluck[];
  /** Pluck times of each tooth, ascending. */
  readonly byTooth: readonly (readonly number[])[];
  readonly pins: readonly DrumPin[];
}

/** Most pins drawn on the drum (overlapping turns are merged first). */
export const MAX_PINS = 160;
/** Seconds a plucked tooth takes to settle. */
export const PLUCK_SEC = 0.18;
const MELODY_STEMS = ['vocals', 'other'];
const ANGLE_BUCKETS = 96;

/** Drum rotation at `t` (turns per beat `spin`), matching `motionAt` for a `spin` motion. */
export function drumAngle(beats: readonly number[], t: number, spin: number): number {
  return beatPhase(beats, t) * spin * Math.PI * 2;
}

export function compileDrumMelody(
  analysis: ForgeAnalysis,
  runStart: number,
  teeth: number,
  spin: number,
): DrumMelody {
  const beats = [...analysis.beats].sort((a, b) => a - b);
  let notes = analysis.notes.filter((n) => n.time >= runStart && n.stem === 'vocals');
  if (notes.length === 0) notes = analysis.notes.filter((n) => n.time >= runStart && MELODY_STEMS.includes(n.stem));
  const sorted = [...notes].sort((a, b) => a.time - b.time || a.midi - b.midi);
  const lo = Math.min(...sorted.map((n) => n.midi));
  const hi = Math.max(...sorted.map((n) => n.midi));
  const toothOf = (midi: number) =>
    hi > lo ? Math.min(teeth - 1, Math.floor(((midi - lo) / (hi - lo + 1)) * teeth)) : Math.floor(teeth / 2);
  const plucks = sorted.map((n) => ({ time: n.time, tooth: toothOf(n.midi) }));
  const byTooth: number[][] = Array.from({ length: teeth }, () => []);
  for (const p of plucks) byTooth[p.tooth]!.push(p.time);
  const seen = new Set<number>();
  const pins: DrumPin[] = [];
  const full = Math.PI * 2;
  for (const p of plucks) {
    // The pin faces the comb (+x of the drum frame) when the drum has turned by its angle at the pluck time.
    const a = ((drumAngle(beats, p.time, spin) % full) + full) % full;
    const key = p.tooth * ANGLE_BUCKETS + Math.floor((a / full) * ANGLE_BUCKETS);
    if (seen.has(key)) continue;
    seen.add(key);
    pins.push({ tooth: p.tooth, angle: a });
    if (pins.length >= MAX_PINS) break;
  }
  return { plucks, byTooth, pins };
}

/** Lift of a tooth at `t`, 1 on its pluck decaying to 0 over `PLUCK_SEC`. */
export function toothLift(melody: DrumMelody, tooth: number, t: number): number {
  const times = melody.byTooth[tooth] ?? [];
  const k = lastAtOrBefore(times, t);
  if (k < 0) return 0;
  const since = t - times[k]!;
  return since >= PLUCK_SEC ? 0 : 1 - since / PLUCK_SEC;
}
