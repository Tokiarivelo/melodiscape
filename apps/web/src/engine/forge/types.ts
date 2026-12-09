/**
 * Types of the music forge (spec 18): a song makes one object. The timeline is compiled once from the analysis; the
 * state at a time is a pure function of it (requirement 1.5).
 */
import type { EngineAnalysis } from '../types';

/** Stages of the sculpt family, in order (requirement 1.1). */
export type SculptStageId = 'block' | 'rough' | 'refine' | 'detail' | 'paint' | 'light' | 'reveal';

/** Which musical events drive a stage (requirement 1.2). */
export type ForgeChannel = 'drop' | 'heavy' | 'light' | 'detail' | 'bar' | 'start';

/** Carving pass a stage advances: the rough silhouette, or the final surface. */
export type CarvePass = 'rough' | 'fine';

export interface ForgeStageSpec {
  /** A sculpt stage, or a stage of a build object (`ground`, `walls`, …). */
  readonly id: string;
  /** Share of the song before snapping to sections. */
  readonly weight: number;
  readonly channel: ForgeChannel;
  readonly carve?: CarvePass;
}

/** What the compiler reads from the analysis. `sections` and `kicks` are optional (older analyses). */
export type ForgeAnalysis = Pick<EngineAnalysis, 'durationSec' | 'beats' | 'notes'> & {
  readonly sections?: readonly { readonly start: number; readonly end: number }[];
  readonly kicks?: readonly number[];
};

export interface ForgeStageSpan {
  readonly id: string;
  readonly start: number;
  readonly end: number;
  readonly carve: CarvePass | null;
  /** Onsets of the steps, ascending, inside [start, end). */
  readonly events: readonly number[];
  /** Ease of each step in seconds, so it lands on its onset and ends before the next one. */
  readonly eases: readonly number[];
}

export interface ForgeTimeline {
  readonly durationSec: number;
  readonly stages: readonly ForgeStageSpan[];
}

export interface ForgeState {
  /** Index of the stage that holds `t` (0 before the song, last after it). */
  readonly stageIndex: number;
  readonly stage: string;
  /** Time share of the current stage, 0–1. */
  readonly stageProgress: number;
  /** 0 before the block drop, 1 once it lies on the pedestal. */
  readonly blockDrop: number;
  /** Carving progress of the rough silhouette and of the final surface, 0–1, stepped on the events. */
  readonly rough: number;
  readonly fine: number;
  readonly paint: number;
  readonly light: number;
  readonly reveal: number;
  /** Last step started at or before `t`: its time and its stage, or null. */
  readonly lastEvent: { readonly time: number; readonly stageIndex: number; readonly index: number } | null;
}
