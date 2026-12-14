/**
 * The encore of a finished figurine (spec 18): when the sculpture is done and the music goes on, the figure performs
 * what it is, a bard twirling and sending sound waves, a warden planting his sword, a speaker guardian bouncing on
 * the beat. Pure: `performanceAt(id, timeline, t)` depends on `t` and the timeline only (seek-safe, no history).
 */
import { easeInOut } from './lighting';
import { lastAtOrBefore } from './state';
import type { ForgeTimeline } from './types';

export const PERFORMERS = ['lyra-strand', 'iron-warden', 'bassbreaker', 'echo-fox', 'hollow-regent'] as const;
export type PerformerId = (typeof PERFORMERS)[number];

/** Seconds the Reveal turntable takes (shorter stages give it half of their time); the encore follows it. */
export const TURN_SEC = 6;
/** Seconds the encore takes to come in. */
export const ENCORE_RAMP_SEC = 1;
/** Beat grid used when the timeline has no onset near `t` (long songs after the analysed part), in seconds. */
export const FALLBACK_BEAT_SEC = 0.5;
/** Seconds a beat pulse takes to fade. */
export const BEAT_DECAY_SEC = 0.18;

export interface Pose {
  /** Height of the figure above the pedestal, in stage units (the block is 1 high). */
  readonly lift: number;
  /** Vertical scale; the horizontal scale keeps the volume. */
  readonly squash: number;
  readonly yaw: number;
  readonly pitch: number;
  readonly roll: number;
}

export interface Performance {
  readonly pose: Pose;
  /** 0–1: 1 on a beat, then fades. */
  readonly beat: number;
  /** Seconds since the last beat. */
  readonly beatAge: number;
  /** 0–1: how far the encore is in. */
  readonly envelope: number;
  /** Seconds since the encore began. */
  readonly tau: number;
}

const revealOf = (timeline: ForgeTimeline) => timeline.stages.find((s) => s.id === 'reveal');

/** Seconds the turntable takes for this timeline. */
export function turnSecOf(timeline: ForgeTimeline): number {
  const reveal = revealOf(timeline);
  return reveal ? Math.min(TURN_SEC, (reveal.end - reveal.start) / 2) : 0;
}

/** Share of the Reveal stage taken by the turntable (the lighting uses it). */
export function turnShareOf(timeline: ForgeTimeline): number {
  const reveal = revealOf(timeline);
  const span = reveal ? reveal.end - reveal.start : 0;
  return span > 0 ? turnSecOf(timeline) / span : 1;
}

/** Time the encore begins: the turntable is done. `Infinity` for a timeline without a Reveal stage. */
export function encoreStart(timeline: ForgeTimeline): number {
  const reveal = revealOf(timeline);
  return reveal ? reveal.start + turnSecOf(timeline) : Number.POSITIVE_INFINITY;
}

/** Beat pulse at `t`: from the onsets of the last stages, else a steady grid. Returns `[pulse, age]`. */
export function beatAt(timeline: ForgeTimeline, t: number, from: number): [number, number] {
  let last = -1;
  for (let i = timeline.stages.length - 1; i >= 0 && last < 0; i--) {
    const events = timeline.stages[i]!.events;
    const k = lastAtOrBefore(events, t);
    if (k >= 0 && events[k]! >= from) last = events[k]!;
  }
  const grid = from + Math.floor((t - from) / FALLBACK_BEAT_SEC) * FALLBACK_BEAT_SEC;
  const at = last >= 0 && t - last < 2 * FALLBACK_BEAT_SEC ? last : grid;
  const age = Math.max(0, t - at);
  return [Math.exp(-age / BEAT_DECAY_SEC), age];
}

const TAU = Math.PI * 2;
const sin = Math.sin;
const smooth = (x: number): number => easeInOut(x);

/** A full turn that starts at `at` seconds into every `period`, taking `dur`: 0 outside it, then 2π once done. */
function twirl(tau: number, period: number, at: number, dur: number): number {
  const cycle = Math.floor(tau / period);
  const local = tau - cycle * period;
  return cycle * TAU + smooth((local - at) / dur) * TAU;
}

/** Dip then lunge for a planted blow every `period`: 0 at rest, up to 1 at the strike. */
function slam(tau: number, period: number): number {
  const local = tau % period;
  const wind = smooth(local / 1.0) * (1 - smooth((local - 1.0) / 0.12));
  const hit = Math.exp(-Math.max(0, local - 1.12) / 0.25) * (local >= 1.12 ? 1 : 0);
  return Math.max(wind * 0.6, hit);
}

function poseOf(id: PerformerId, tau: number, b: number, env: number): Pose {
  let lift = 0;
  let squash = 1;
  let yaw = 0;
  let pitch = 0;
  let roll = 0;
  switch (id) {
    case 'lyra-strand': // a bard: sways, hops lightly on the beat, twirls every 12 s
      lift = 0.012 * b + 0.01 * Math.abs(sin(tau * 2.2));
      roll = 0.07 * sin(tau * 1.6);
      pitch = 0.03 * sin(tau * 3.2);
      yaw = twirl(tau, 12, 6, 2.4) + 0.25 * sin(tau * 0.8);
      squash = 1 - 0.02 * b;
      break;
    case 'iron-warden': { // a statue that stomps on the beat and plants his sword every 8 s
      const s = slam(tau, 8);
      squash = 1 - 0.035 * b - 0.04 * s;
      pitch = 0.1 * s;
      lift = 0.03 * Math.max(0, s - 0.3);
      yaw = 0.15 * sin(tau * 0.6);
      roll = 0.02 * sin(tau * 1.2);
      break;
    }
    case 'bassbreaker': // bounces and head-bangs on the beat
      lift = 0.045 * b ** 1.5;
      squash = 1 - 0.07 * b + 0.03 * (1 - b);
      roll = 0.09 * sin(tau * 3.1);
      yaw = 0.3 * sin(tau * 0.9);
      break;
    case 'echo-fox': // quick hops, tail swishing, spins once every 10 s
      lift = 0.07 * Math.abs(sin(tau * 3.6));
      squash = 1 + 0.05 * Math.cos(tau * 7.2);
      roll = 0.1 * sin(tau * 3.6);
      pitch = 0.1 * sin(tau * 3.6 + 1);
      yaw = twirl(tau, 10, 4, 1.4) + 0.5 * sin(tau * 1.8);
      break;
    case 'hollow-regent': // levitates and turns slowly
      lift = 0.07 + 0.03 * sin(tau * 1.3);
      pitch = -0.06 + 0.03 * sin(tau * 0.9);
      roll = 0.04 * sin(tau * 1.1);
      yaw = 0.35 * tau;
      squash = 1 + 0.01 * sin(tau * 2);
      break;
  }
  return { lift: lift * env, squash: 1 + (squash - 1) * env, yaw: yaw * env, pitch: pitch * env, roll: roll * env };
}

/** The encore at `t`, or `null` before it begins (or for a timeline without a Reveal stage). */
export function performanceAt(id: PerformerId, timeline: ForgeTimeline, t: number): Performance | null {
  const start = encoreStart(timeline);
  if (!(t >= start)) return null;
  const tau = t - start;
  const envelope = smooth(tau / ENCORE_RAMP_SEC);
  const [beat, beatAge] = beatAt(timeline, t, start);
  return { pose: poseOf(id, tau, beat, envelope), beat, beatAge, envelope, tau };
}

/** The performer of a model URL `/forge/<id>/model.glb`, or `null`. */
export function performerFromModelUrl(url: string | null | undefined): PerformerId | null {
  const m = /\/forge\/([a-z-]+)\/model\.glb/.exec(url ?? '');
  const id = m?.[1];
  return PERFORMERS.find((p) => p === id) ?? null;
}
