/**
 * Things put together piece by piece, pure: which chapter a piece comes in, how it flies home, how the finished machine runs on the beats, and when it
 * opens like the drawing of a manual, all its pieces in the air, to close again on a beat.
 */
import type { ForgeStageSpan, ForgeStageSpec } from '../forge/types';
import { beatAt, tickAt, type MakingAnalysis, type MakingPlan } from './plan';

/** What is made decides the order of the trades. */
export type AssemblyKind = 'building' | 'vehicle';

export const ASSEMBLY_CHAPTERS: Readonly<Record<AssemblyKind, readonly ForgeStageSpec[]>> = {
  building: [
    { id: 'foundations', weight: 0.12, channel: 'heavy' },
    { id: 'walls', weight: 0.34, channel: 'light' },
    { id: 'openings', weight: 0.2, channel: 'detail' },
    { id: 'finish', weight: 0.24, channel: 'light' },
    { id: 'lights', weight: 0.1, channel: 'bar' },
  ],
  vehicle: [
    { id: 'chassis', weight: 0.24, channel: 'heavy' },
    { id: 'cabin', weight: 0.2, channel: 'light' },
    { id: 'body', weight: 0.3, channel: 'light' },
    { id: 'windows', weight: 0.14, channel: 'detail' },
    { id: 'lights', weight: 0.12, channel: 'bar' },
  ],
};

/** Chapters of a machine written in its own file: the channels follow the kind of work, big pieces on the heavy beats, small ones on the fine notes. */
export function machineChapters(told: readonly { readonly id: string; readonly weight: number }[]): ForgeStageSpec[] {
  const channels = ['heavy', 'light', 'light', 'detail'] as const;
  return told.map(({ id, weight }, i) => ({ id, weight, channel: i === told.length - 1 ? 'bar' : channels[i % channels.length]! }));
}

/** Classes of matter (`xr/shapes/matter-shading.ts`), by name so that this file needs no graphics. */
export type MatterName = string;
const OPENINGS: ReadonlySet<MatterName> = new Set(['glass', 'room', 'chrome', 'screen']);
const LIGHTS: ReadonlySet<MatterName> = new Set(['lamp', 'glow', 'advert', 'holo']);
const FINISH: ReadonlySet<MatterName> = new Set(['wood', 'leaf', 'sprig', 'cloth', 'leather', 'bark', 'water', 'livery', 'tile']);
const RUNNING: ReadonlySet<MatterName> = new Set(['cast', 'rubber', 'steel']);
const PANELS: ReadonlySet<MatterName> = new Set(['paint', 'livery']);

/** The chapter of a piece. `bottom` and `top`: where it stands, as shares of the height of the whole; `wide`: how much of the whole it spans, 0-1. */
export function chapterOf(kind: AssemblyKind, matter: MatterName, bottom: number, top: number, wide: number): number {
  if (LIGHTS.has(matter)) return 4;
  if (kind === 'vehicle') {
    if (matter === 'glass') return 3;
    if (PANELS.has(matter)) return 2;
    if (matter === 'chrome') return top < 0.45 ? 0 : 4;
    if (RUNNING.has(matter)) return top < 0.55 || wide > 0.6 ? 0 : 1;
    return 1;
  }
  if (top < 0.09 || (bottom < 0.02 && wide > 0.75 && top < 0.2)) return 0;
  if (OPENINGS.has(matter)) return 2;
  // What is thin and stands in the walls comes with them; what grows and what is laid on comes after.
  return FINISH.has(matter) || wide < 0.035 ? 3 : 1;
}

/** Seconds a piece flies. */
export const FLIGHT_S = 1.05;

/** A piece on its way home: `away` 1 far, 0 in place, a hair too far in when it hits; `shown` 0-1 as it comes out of the dark. */
export function flightAt(t: number, lands: number, seconds = FLIGHT_S): { away: number; shown: number } {
  const k = (t - lands) / seconds + 1;
  if (k <= 0) return { away: 1, shown: 0 };
  if (k >= 1) {
    const after = (t - lands) / 0.16;
    return { away: after < 1 ? -0.012 * Math.sin(Math.PI * after) : 0, shown: 1 };
  }
  // Fast, then slower and slower, but it still has speed when it lands.
  return { away: 0.82 * (1 - k) ** 2.6 + 0.18 * (1 - k), shown: Math.min(1, k / 0.22) };
}

export interface Opening {
  /** Starts to open, is open, starts to close, is closed. */
  readonly from: number;
  readonly open: number;
  readonly hold: number;
  readonly to: number;
}

/** Once made, the thing opens at the start of each section, all its pieces in the air, and closes on a beat; never in the last seconds of the song. */
export function openingsOf(analysis: MakingAnalysis, plan: MakingPlan): Opening[] {
  const { beats, madeAt, durationSec } = plan;
  const step = beats.length > 1 ? (beats.at(-1)! - beats[0]!) / (beats.length - 1) : 0.5;
  const long = Math.max(8, Math.round(4 / Math.max(0.2, step)) * 2);
  const found: Opening[] = [];
  const wanted = (analysis.sections ?? []).map((s) => s.start).filter((s) => s > madeAt + 4);
  if (wanted.length === 0) for (let t = madeAt + 14; t < durationSec; t += 26) wanted.push(t);
  for (const start of wanted) {
    const first = Math.ceil(beatAt(beats, start) - 1e-3);
    const at = (n: number): number => beats[n] ?? beats.at(-1)! + step * (n - beats.length + 1);
    const one = { from: at(first), open: at(first + Math.ceil(long * 0.3)), hold: at(first + long - 2), to: at(first + long) };
    if (one.to < durationSec - 3 && one.from > (found.at(-1)?.to ?? 0) + 4) found.push(one);
  }
  return found;
}

/** How open the thing is, 0-1. It opens gently and shuts at once. */
export function openAt(openings: readonly Opening[], t: number): number {
  const one = openings.find((o) => t >= o.from && t <= o.to);
  if (!one) return 0;
  if (t < one.open) {
    const k = (t - one.from) / Math.max(1e-3, one.open - one.from);
    return 1 - (1 - k) ** 3;
  }
  if (t < one.hold) return 1;
  const k = (t - one.hold) / Math.max(1e-3, one.to - one.hold);
  return 1 - k ** 3;
}

/** Ticks of the machine since it runs: a jump on each beat (a clock), or an even turn (an engine). */
export function driveAt(plan: MakingPlan, runsFrom: number, t: number, pace: 'tick' | 'flow'): number {
  if (t <= runsFrom) return 0;
  const count = pace === 'tick' ? tickAt : beatAt;
  const first = Math.ceil(beatAt(plan.beats, runsFrom));
  return Math.max(0, count(plan.beats, t) - first);
}

export interface Run {
  readonly how: 'turn' | 'swing' | 'slide' | 'hand' | 'strike';
  readonly ratio: number;
  readonly phase?: number;
  /** Way and reach of a slide, in units of the file. */
  readonly along?: readonly [number, number, number];
}

/** Hours the hands go through while the finished clock plays; they meet at twelve with the last note. */
const HOURS = 3;

/** Turns (or, for a slide, the share of its reach) of a piece of the running machine. */
export function runAt(run: Run, drive: number, plan: MakingPlan, runsFrom: number, t: number): number {
  const phase = run.phase ?? 0;
  switch (run.how) {
    // One tooth of thirty for two beats.
    case 'turn':
      return (run.ratio * drive) / 60 + phase;
    case 'swing':
      return drive <= 0 ? 0 : run.ratio * Math.sin(Math.PI * (beatAt(plan.beats, t) + 0.5)) * Math.min(1, drive / 2);
    case 'slide':
      return Math.sin(Math.PI * 2 * (run.ratio * drive + phase));
    case 'hand': {
      const left = 1 - Math.min(1, Math.max(0, (t - runsFrom) / Math.max(1, plan.durationSec - runsFrom)));
      return -run.ratio * HOURS * left;
    }
    case 'strike': {
      if (drive <= 0) return 0;
      const bar = beatAt(plan.beats, t) / 4;
      const k = bar - Math.floor(bar);
      // Lifts slowly before the bar, falls on it.
      return run.ratio * (k > 0.75 ? ((k - 0.75) / 0.25) ** 2 : 0);
    }
  }
}

/** The sections of the song after the thing is made, for the camera. */
export function showStages(analysis: MakingAnalysis, plan: MakingPlan): ForgeStageSpan[] {
  const { madeAt, durationSec } = plan;
  const cuts = [madeAt, ...(analysis.sections ?? []).map((s) => s.start).filter((s) => s > madeAt + 4 && s < durationSec - 4), durationSec];
  return cuts.slice(1).map((end, i) => ({ id: `show-${i}`, start: cuts[i]!, end, events: [] }) as unknown as ForgeStageSpan);
}
