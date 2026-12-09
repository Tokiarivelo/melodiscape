/**
 * The state of a forge making at a time (spec 18 requirement 1.5): pure, O(log n), no history, so seek, pause and
 * scrub show the exact state at `t`.
 */
import type { CarvePass, ForgeStageSpan, ForgeState, ForgeTimeline } from './types';

/** Seconds the block takes to fall on the pedestal. */
export const BLOCK_DROP_SEC = 0.5;

/** Ease-out cubic, 0–1: a step lands fast on its onset and settles. */
export function easeOutCubic(x: number): number {
  const c = Math.min(Math.max(x, 0), 1);
  return 1 - (1 - c) ** 3;
}

/** Index of the last value ≤ t, or -1. */
export function lastAtOrBefore(values: readonly number[], t: number): number {
  let lo = 0;
  let hi = values.length - 1;
  let found = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (values[mid]! <= t) {
      found = mid;
      lo = mid + 1;
    } else hi = mid - 1;
  }
  return found;
}

/** Stepped progress of one stage: step `k` of `N` eases from `k / N` to `(k + 1) / N` on its onset. */
export function stepProgress(stage: ForgeStageSpan, t: number): number {
  if (t >= stage.end) return 1;
  const n = stage.events.length;
  if (n === 0 || t < stage.start) return 0;
  const k = lastAtOrBefore(stage.events, t);
  if (k < 0) return 0;
  const ease = stage.eases[k]!;
  const local = ease > 0 ? (t - stage.events[k]!) / ease : 1;
  return Math.min((k + easeOutCubic(local)) / n, 1);
}

/** Progress of a carving pass over all its stages, weighted by their step counts. */
function carveProgress(timeline: ForgeTimeline, pass: CarvePass, t: number): number {
  let done = 0;
  let total = 0;
  for (const s of timeline.stages) {
    if (s.carve !== pass) continue;
    const n = Math.max(s.events.length, 1);
    done += stepProgress(s, t) * n;
    total += n;
  }
  return total > 0 ? done / total : t >= timeline.durationSec ? 1 : 0;
}

function stageById(timeline: ForgeTimeline, id: string): ForgeStageSpan | undefined {
  return timeline.stages.find((s) => s.id === id);
}

export function forgeStateAt(timeline: ForgeTimeline, t: number): ForgeState {
  const stages = timeline.stages;
  const starts = stages.map((s) => s.start);
  const stageIndex = Math.max(0, Math.min(lastAtOrBefore(starts, t), stages.length - 1));
  const cur = stages[stageIndex]!;
  const span = cur.end - cur.start;
  const stageProgress = span > 0 ? Math.min(Math.max((t - cur.start) / span, 0), 1) : 1;

  const block = stageById(timeline, 'block');
  const dropAt = block?.events[0] ?? 0;
  const blockDrop = t >= timeline.durationSec ? 1 : easeOutCubic((t - dropAt) / BLOCK_DROP_SEC) * (t >= dropAt ? 1 : 0);

  let lastEvent: ForgeState['lastEvent'] = null;
  for (let i = stageIndex; i >= 0 && lastEvent === null; i--) {
    const k = lastAtOrBefore(stages[i]!.events, t);
    if (k >= 0) lastEvent = { time: stages[i]!.events[k]!, stageIndex: i, index: k };
  }

  const progressOf = (id: string): number => {
    const s = stageById(timeline, id);
    return s ? stepProgress(s, t) : 0;
  };
  return {
    stageIndex,
    stage: cur.id,
    stageProgress,
    blockDrop,
    rough: carveProgress(timeline, 'rough', t),
    fine: carveProgress(timeline, 'fine', t),
    paint: progressOf('paint'),
    light: progressOf('light'),
    reveal: progressOf('reveal'),
    lastEvent,
  };
}
