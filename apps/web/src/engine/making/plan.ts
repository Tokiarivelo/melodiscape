/**
 * The making of one thing by a song (spec 19, task 2.84), pure: its chapters, the strokes of each chapter on the music, the beat its wheels turn on.
 * The making takes the first part of the song; what was made plays with the rest of it.
 */
import type { EngineAnalysis } from '../types';
import { compileForgeTimeline } from '../forge/timeline';
import type { ForgeAnalysis, ForgeStageSpan, ForgeStageSpec } from '../forge/types';

export type MakingAnalysis = ForgeAnalysis & Partial<Pick<EngineAnalysis, 'energy'>>;

/** How much of the song the making takes: a share of it, never less, never more, in seconds. */
export interface MakingLength {
  readonly share: number;
  readonly least: number;
  readonly most: number;
}

export interface MakingPlan {
  readonly durationSec: number;
  /** When the thing is made. */
  readonly madeAt: number;
  readonly stages: readonly ForgeStageSpan[];
  readonly beats: readonly number[];
}

/** From an empty wire to a figure that opens its eyes. */
export const CHIBI_STAGES: readonly ForgeStageSpec[] = [
  { id: 'armature', weight: 0.11, channel: 'light' },
  { id: 'clay', weight: 0.24, channel: 'light' },
  { id: 'shape', weight: 0.21, channel: 'heavy' },
  { id: 'detail', weight: 0.13, channel: 'detail' },
  { id: 'paint', weight: 0.23, channel: 'detail' },
  { id: 'varnish', weight: 0.08, channel: 'bar' },
];
export const CHIBI_LENGTH: MakingLength = { share: 0.45, least: 24, most: 84 };
/** A machine runs, a house lights its lamps for the last part of the song. */
export const OBJECT_LENGTH: MakingLength = { share: 0.72, least: 28, most: 170 };

/** The end of the making goes to a section of the song when one starts this near, as a share of the making. */
const NEAR = 0.16;

const ordered = (times: readonly number[]): number[] => [...times].sort((a, b) => a - b);

/** Regular beats for a song that has none. */
function beatsOf(analysis: MakingAnalysis): number[] {
  const beats = ordered(analysis.beats.filter((t) => t >= 0 && t <= analysis.durationSec));
  if (beats.length >= 2) return beats;
  return Array.from({ length: Math.max(2, Math.floor(analysis.durationSec / 0.5) + 1) }, (_, i) => i * 0.5);
}

export function madeAt(analysis: MakingAnalysis, { share, least, most }: MakingLength): number {
  const long = Math.max(analysis.durationSec, 1e-3);
  const wanted = Math.min(Math.max(share * long, Math.min(least, 0.7 * long)), most);
  let best = wanted;
  let gap = NEAR * wanted;
  for (const { start } of analysis.sections ?? []) {
    if (start > 0 && start < long && Math.abs(start - wanted) < gap) {
      gap = Math.abs(start - wanted);
      best = start;
    }
  }
  return best;
}

export function makingPlan(analysis: MakingAnalysis, stages: readonly ForgeStageSpec[], length: MakingLength): MakingPlan {
  const end = madeAt(analysis, length);
  const { stages: spans } = compileForgeTimeline({ ...analysis, durationSec: end }, stages);
  return { durationSec: Math.max(analysis.durationSec, 1e-3), madeAt: end, stages: spans, beats: beatsOf(analysis) };
}

/** The chapter at `t`, and how far into it, 0-1; the last one, full, once all is made. */
export function chapterAt(plan: MakingPlan, t: number): { index: number; share: number } {
  const last = plan.stages.length - 1;
  const index = plan.stages.findIndex((s) => t < s.end);
  if (index < 0) return { index: last, share: 1 };
  const { start, end } = plan.stages[index]!;
  return { index, share: Math.min(1, Math.max(0, (t - start) / Math.max(1e-6, end - start))) };
}

/** How many beats have passed at `t`, with a share of the one that runs. Goes on at the last pace after the last beat. */
export function beatAt(beats: readonly number[], t: number): number {
  const n = beats.length;
  if (n < 2) return Math.max(0, t) * 2;
  let lo = 0;
  let hi = n - 1;
  if (t < beats[0]!) return (t - beats[0]!) / Math.max(1e-3, beats[1]! - beats[0]!);
  if (t >= beats[hi]!) return hi + (t - beats[hi]!) / Math.max(1e-3, beats[hi]! - beats[hi - 1]!);
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (beats[mid]! <= t) lo = mid;
    else hi = mid;
  }
  return lo + (t - beats[lo]!) / Math.max(1e-6, beats[hi]! - beats[lo]!);
}

/** Share of a beat a wheel takes to go to its next tooth, and how far it goes too far before it settles. */
const TICK = 0.34;
const REBOUND = 0.13;

/** The same count as a clock shows it: a jump on the beat, a small rebound, then still. */
export function tickAt(beats: readonly number[], t: number): number {
  const passed = beatAt(beats, t);
  const whole = Math.floor(passed);
  const k = Math.min(1, (passed - whole) / TICK);
  const settle = k >= 1 ? 1 : 1 - (1 - k) ** 3 + REBOUND * Math.sin(k * Math.PI * 2) * (1 - k);
  return whole - 1 + settle;
}

/** 1 on a beat, dying before the next one. */
export function pulseAt(beats: readonly number[], t: number): number {
  const passed = beatAt(beats, t);
  return Math.exp(-5 * (passed - Math.floor(passed)));
}

/** How many strokes of `events` have been struck at `t`, the one being struck counted for what is done of it. */
export function struckAt(events: readonly number[], t: number, ease = 0.18): number {
  let n = 0;
  while (n < events.length && events[n]! <= t) n++;
  if (n === 0) return 0;
  const k = Math.min(1, (t - events[n - 1]!) / ease);
  return n - 1 + 1 - (1 - k) ** 3;
}
