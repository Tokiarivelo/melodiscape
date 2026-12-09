/**
 * Light and reveal stages of the forge (spec 18 task 2.3), pure: the studio lights come on one after another with
 * the steps of the Light stage (rim, then the glowing accents, then the under-light), and the Reveal stage turns the
 * finished figure once on its pedestal.
 */
import type { ForgeState } from './types';

export interface StageLighting {
  /** 0–1 intensities of each light, multiplied by its base intensity in the view. */
  readonly key: number;
  readonly rim: number;
  readonly glow: number;
  readonly under: number;
  /** Turntable angle of the figure, radians. */
  readonly turn: number;
}

/** Light progress at which each light is fully on (they come in order). */
export const LIGHT_ORDER = { rim: 0.34, glow: 0.67, under: 1 } as const;
/** Rim light while the sculptor works, before the Light stage. */
export const WORK_RIM = 0.35;

function ramp(progress: number, full: number): number {
  const start = full - 0.33;
  return Math.min(Math.max((progress - start) / (full - start), 0), 1);
}

export function easeInOut(x: number): number {
  const c = Math.min(Math.max(x, 0), 1);
  return c < 0.5 ? 2 * c * c : 1 - (-2 * c + 2) ** 2 / 2;
}

export function stageLighting(state: ForgeState): StageLighting {
  return {
    key: 1,
    rim: WORK_RIM + (1 - WORK_RIM) * ramp(state.light, LIGHT_ORDER.rim),
    glow: ramp(state.light, LIGHT_ORDER.glow),
    under: ramp(state.light, LIGHT_ORDER.under),
    turn: state.stage === 'reveal' ? easeInOut(state.stageProgress) * Math.PI * 2 : 0,
  };
}
