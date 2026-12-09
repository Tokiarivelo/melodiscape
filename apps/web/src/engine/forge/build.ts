/**
 * Build and assemble families of the forge (spec 18 phases 3–4), pure. Each part of a `music-world.build.v1` object
 * arrives on a musical event of its weight, in the order of the list (so after the parts it depends on), and its
 * arrival is a function of `t` only.
 */
import type { Build } from '@/templates/generated';
import { stageBounds } from './timeline';
import { easeOutCubic, lastAtOrBefore } from './state';
import type { ForgeAnalysis, ForgeStageSpan, ForgeTimeline } from './types';

export type BuildPartData = Build['parts'][number];
export type PartWeight = BuildPartData['weight'];

export const MIN_ARRIVAL_SEC = 0.15;
export const MAX_ARRIVAL_SEC = 0.8;
/** Stages during which the cut plane opens the house (rooms and furniture are seen inside). */
export const CUTAWAY_STAGES: readonly string[] = ['rooms', 'furniture'];

export interface BuildTimeline extends ForgeTimeline {
  /** Onset and arrival duration of every part, in the object's order. */
  readonly partStart: Float64Array;
  readonly partDuration: Float64Array;
  /** Assemble family: when each part appears at its exploded position during the Parts stage (NaN: never shown early). */
  readonly partAppear: Float64Array;
  /** Start of the Run stage (machines move from then on), or 0. */
  readonly runStart: number;
}

/** Seconds a part takes to pop in at its exploded position. */
export const APPEAR_SEC = 0.2;

function onsetsByWeight(analysis: ForgeAnalysis): Record<PartWeight, number[]> {
  const of = (stems: readonly string[]) => analysis.notes.filter((n) => stems.includes(n.stem)).map((n) => n.time);
  return {
    heavy: [...(analysis.kicks ?? []), ...of(['bass'])].sort((a, b) => a - b),
    medium: of(['drums']).sort((a, b) => a - b),
    light: of(['drums', 'other']).sort((a, b) => a - b),
    detail: of(['vocals', 'other']).sort((a, b) => a - b),
  };
}

/** The onset nearest `ideal` inside [lo, hi], or null. */
function nearestIn(times: readonly number[], ideal: number, lo: number, hi: number): number | null {
  const k = lastAtOrBefore(times, ideal);
  let best: number | null = null;
  for (const i of [k, k + 1]) {
    const v = times[i];
    if (v === undefined || v < lo || v > hi) continue;
    if (best === null || Math.abs(v - ideal) < Math.abs(best - ideal)) best = v;
  }
  return best;
}

export function compileBuildTimeline(analysis: ForgeAnalysis, object: Build): BuildTimeline {
  const duration = Math.max(analysis.durationSec, 1e-3);
  const specs = object.stages.map((s) => ({ id: s.id, weight: s.weight, channel: 'heavy' as const }));
  const sections = (analysis.sections ?? []).map((s) => s.start).filter((s) => s > 0 && s < duration);
  const bounds = stageBounds(duration, specs, sections);
  const byWeight = onsetsByWeight(analysis);
  const beats = [...analysis.beats].sort((a, b) => a - b);
  const partStart = new Float64Array(object.parts.length);
  const partDuration = new Float64Array(object.parts.length);
  const stages: ForgeStageSpan[] = object.stages.map((stage, si) => {
    const start = bounds[si]!;
    const end = bounds[si + 1]!;
    const indices = object.parts.flatMap((p, i) => (p.stage === stage.id ? [i] : []));
    const slot = (end - start) / Math.max(indices.length, 1);
    let prev = start;
    const events: number[] = [];
    indices.forEach((pi, k) => {
      const ideal = start + (k + 0.5) * slot;
      const lo = Math.max(prev, ideal - slot / 2);
      const hi = Math.min(end - MIN_ARRIVAL_SEC, ideal + slot / 2);
      const t =
        nearestIn(byWeight[object.parts[pi]!.weight], ideal, lo, hi) ?? nearestIn(beats, ideal, lo, hi) ?? Math.max(ideal, prev);
      partStart[pi] = t;
      partDuration[pi] = Math.min(Math.max(slot * 0.8, MIN_ARRIVAL_SEC), MAX_ARRIVAL_SEC, Math.max(end - t, 1e-3));
      events.push(t);
      prev = t;
    });
    return { id: stage.id, start, end, carve: null, events, eases: events.map((_, k) => partDuration[indices[k]!]!) };
  });
  // Assemble: every part pops in at its exploded position, one per event of the Parts stage, before it docks.
  const partAppear = new Float64Array(object.parts.length).fill(Number.NaN);
  const partsStage = object.family === 'assemble' ? stages.find((st) => st.id === 'parts') : undefined;
  if (partsStage) {
    const n = object.parts.length;
    const slot = (partsStage.end - partsStage.start) / n;
    const onsets = [...byWeight.light, ...byWeight.detail].sort((a, b) => a - b);
    let prev = partsStage.start;
    for (let i = 0; i < n; i++) {
      const ideal = partsStage.start + (i + 0.5) * slot;
      const t = nearestIn(onsets, ideal, Math.max(prev, ideal - slot / 2), ideal + slot / 2) ?? Math.max(ideal, prev);
      partAppear[i] = Math.min(t, partStart[i]!);
      prev = t;
    }
  }
  const withAppear = partsStage
    ? // The Parts stage shows its pop-ins as its steps.
      stages.map((st) => (st === partsStage ? { ...st, events: [...partAppear], eases: [...partAppear].map(() => APPEAR_SEC) } : st))
    : stages;
  const runStart = stages.find((st) => st.id === 'run')?.start ?? 0;
  return { durationSec: duration, stages: withAppear, partStart, partDuration, partAppear, runStart };
}

/** Arrival progress of every part at `t`, 0 (not there) to 1 (in place). */
export function partProgressAt(timeline: BuildTimeline, t: number, out = new Float32Array(timeline.partStart.length)): Float32Array {
  for (let i = 0; i < out.length; i++) {
    const d = timeline.partDuration[i]!;
    out[i] = t >= timeline.durationSec ? 1 : Math.min(Math.max((t - timeline.partStart[i]!) / d, 0), 1);
  }
  return out;
}

/** True while the cut plane opens the house. */
export function cutawayOpen(timeline: ForgeTimeline, t: number): boolean {
  const s = timeline.stages.find((x) => t >= x.start && t < x.end);
  return s !== undefined && CUTAWAY_STAGES.includes(s.id);
}

export interface PartPose {
  readonly visible: boolean;
  /** Offset from the final position, and scale factors of the final size. */
  readonly dx: number;
  readonly dy: number;
  readonly dz: number;
  readonly sx: number;
  readonly sy: number;
  readonly sz: number;
  /** Extra rotation round y (screws turn in). */
  readonly ry: number;
  /** Grows from its base: the view moves the part down by half the missing height. */
  readonly fromBase: boolean;
}

/** A drop lands with a small bounce. */
function bounce(x: number): number {
  const e = easeOutCubic(x);
  return x < 1 ? e + Math.sin(x * Math.PI) * 0.08 : 1;
}

/** A part waiting at its exploded position (assemble family), popping in over `APPEAR_SEC`. */
export function explodedPose(part: BuildPartData, appearProgress: number): PartPose {
  const k = Math.max(easeOutCubic(appearProgress), 0.02);
  const f = part.arrivalFrom;
  return { visible: true, dx: f.x, dy: f.y, dz: f.z, sx: k, sy: k, sz: k, ry: 0, fromBase: false };
}

export function partPose(part: BuildPartData, p: number): PartPose {
  if (p <= 0) return { visible: false, dx: 0, dy: 0, dz: 0, sx: 1, sy: 1, sz: 1, ry: 0, fromBase: false };
  const e = easeOutCubic(p);
  const rest = 1 - e;
  const f = part.arrivalFrom;
  const base = { visible: true, dx: 0, dy: 0, dz: 0, sx: 1, sy: 1, sz: 1, ry: 0, fromBase: false };
  switch (part.arrival) {
    case 'rise':
    case 'grow':
    case 'pour':
      return { ...base, sy: Math.max(e, 0.02), fromBase: true };
    case 'drop':
      return { ...base, dy: (1 - bounce(p)) * (f.y || 2) };
    case 'slide':
    case 'dock':
      return { ...base, dx: f.x * rest || 0, dy: f.y * rest || 0, dz: f.z * rest || 0 };
    case 'unfold':
      return { ...base, sz: Math.max(e, 0.02), sx: Math.max(e, 0.02) };
    case 'screw':
      return { ...base, dx: f.x * rest || 0, dy: f.y * rest || 0, dz: f.z * rest || 0, ry: rest * Math.PI * 6 };
  }
}
