/**
 * Compiles a song into a forge timeline (spec 18 requirement 1): stage spans snapped to the song's sections, and the
 * onsets of the steps of each stage taken from the musical events of its channel.
 */
import type { ForgeAnalysis, ForgeChannel, ForgeStageSpan, ForgeStageSpec, ForgeTimeline } from './types';

export const SCULPT_STAGES: readonly ForgeStageSpec[] = [
  { id: 'block', weight: 0.05, channel: 'drop' },
  { id: 'rough', weight: 0.2, channel: 'heavy', carve: 'rough' },
  { id: 'refine', weight: 0.2, channel: 'light', carve: 'fine' },
  { id: 'detail', weight: 0.15, channel: 'detail', carve: 'fine' },
  { id: 'paint', weight: 0.15, channel: 'detail' },
  { id: 'light', weight: 0.1, channel: 'bar' },
  { id: 'reveal', weight: 0.15, channel: 'start' },
];

/** Minimum stage span: 6 % of the song and 4 s, reduced for very short songs (requirement 1.1). */
export const MIN_STAGE_SHARE = 0.06;
export const MIN_STAGE_SEC = 4;
/** A section boundary within this share of the song attracts a stage boundary. */
export const SNAP_SHARE = 0.08;
/** Steps closer than this are merged (requirement 1.3). */
export const MIN_EVENT_GAP_SEC = 0.12;
export const MAX_EVENTS_PER_SEC = 4;
export const GRID_SEC = 0.5;
export const BAR_GAP_SEC = 1.5;
export const MAX_LIGHT_STEPS = 8;
export const MAX_EASE_SEC = 0.15;
export const MIN_EASE_SEC = 0.06;

export function compileForgeTimeline(
  analysis: ForgeAnalysis,
  specs: readonly ForgeStageSpec[] = SCULPT_STAGES,
): ForgeTimeline {
  const duration = Math.max(analysis.durationSec, 1e-3);
  const bounds = stageBounds(duration, specs, sectionBoundaries(analysis, duration));
  const stages: ForgeStageSpan[] = specs.map((spec, i) => {
    const start = bounds[i]!;
    const end = bounds[i + 1]!;
    const events = stageEvents(analysis, spec.channel, start, end);
    return { id: spec.id, start, end, carve: spec.carve ?? null, events, eases: easesOf(events, end) };
  });
  return { durationSec: duration, stages };
}

function sectionBoundaries(analysis: ForgeAnalysis, duration: number): number[] {
  const out = new Set<number>();
  for (const s of analysis.sections ?? []) {
    if (s.start > 0 && s.start < duration) out.add(s.start);
  }
  return [...out].sort((a, b) => a - b);
}

/** Boundaries `[0, b1, …, duration]` from the weights, each snapped to the nearest section start if close enough. */
export function stageBounds(duration: number, specs: readonly ForgeStageSpec[], sections: readonly number[]): number[] {
  const n = specs.length;
  const minSpan = Math.min(Math.max(MIN_STAGE_SHARE * duration, MIN_STAGE_SEC), duration / (n * 1.5));
  const total = specs.reduce((s, x) => s + x.weight, 0) || 1;
  const bounds = [0];
  let acc = 0;
  for (let i = 0; i < n - 1; i++) {
    acc += specs[i]!.weight / total;
    const ideal = acc * duration;
    const lo = bounds[i]! + minSpan;
    const hi = duration - (n - 1 - i) * minSpan;
    let best = ideal;
    let bestDist = SNAP_SHARE * duration;
    for (const s of sections) {
      const d = Math.abs(s - ideal);
      if (d < bestDist && s >= lo && s <= hi) {
        best = s;
        bestDist = d;
      }
    }
    bounds.push(Math.min(Math.max(best, lo), hi));
  }
  bounds.push(duration);
  return bounds;
}

function candidates(analysis: ForgeAnalysis, channel: ForgeChannel): number[] {
  const notes = analysis.notes;
  switch (channel) {
    case 'heavy':
      return [...(analysis.kicks ?? []), ...notes.filter((n) => n.stem === 'bass').map((n) => n.time)];
    case 'light':
      return notes.filter((n) => n.stem === 'drums').map((n) => n.time);
    case 'detail':
      return notes.filter((n) => n.stem === 'vocals' || n.stem === 'other').map((n) => n.time);
    default:
      return [];
  }
}

function inSpan(times: readonly number[], start: number, end: number): number[] {
  return times.filter((t) => t >= start && t < end).sort((a, b) => a - b);
}

function thin(times: readonly number[], gap: number): number[] {
  const out: number[] = [];
  for (const t of times) {
    if (out.length === 0 || t - out[out.length - 1]! >= gap) out.push(t);
  }
  return out;
}

/** Onsets of a stage's steps; beats, then a regular grid, when its channel has fewer than two (requirement 1.2). */
export function stageEvents(analysis: ForgeAnalysis, channel: ForgeChannel, start: number, end: number): number[] {
  const span = end - start;
  if (span <= 0) return [];
  const beats = inSpan(analysis.beats, start, end);
  if (channel === 'start') return [start];
  if (channel === 'drop') return [beats[0] ?? start];
  if (channel === 'bar') {
    const bars = thin(beats, BAR_GAP_SEC);
    if (bars.length === 0) return [start];
    // Spread the light switches over the whole stage, not its first bars.
    const n = Math.min(MAX_LIGHT_STEPS, bars.length);
    return Array.from({ length: n }, (_, i) => bars[Math.floor((i * bars.length) / n)]!);
  }
  const maxGap = Math.max(MIN_EVENT_GAP_SEC, 1 / MAX_EVENTS_PER_SEC);
  let events = thin(inSpan(candidates(analysis, channel), start, end), maxGap);
  if (events.length < 2) events = thin(beats, maxGap);
  if (events.length < 2) {
    events = [];
    for (let t = start; t < end - 1e-9; t += GRID_SEC) events.push(t);
  }
  return events;
}

function easesOf(events: readonly number[], end: number): number[] {
  return events.map((t, i) => {
    const next = events[i + 1] ?? end;
    return Math.max(Math.min(MAX_EASE_SEC, (next - t) / 2), Math.min(MIN_EASE_SEC, next - t));
  });
}
