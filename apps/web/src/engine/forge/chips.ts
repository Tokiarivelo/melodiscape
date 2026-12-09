/**
 * Chips and the chisel of the forge (spec 18 requirement 2.4), pure functions of the timeline and `t`: chips fly from
 * the regions a step cut, along their normal, and fall on the pedestal; the chisel hits the next region on its onset.
 */
import { hashString, mulberry32 } from '../prng';
import { regionsCutBetween, type ForgeFieldMeta, type ForgeRegion } from './field';
import { forgeStateAt, lastAtOrBefore } from './state';
import type { ForgeStageSpan, ForgeTimeline } from './types';

export const CHIP_LIFE_SEC = 1.4;
export const CHIP_GRAVITY = 9.8;
/** Chips of one step and one region: more for the rough pass. */
export const CHIPS_ROUGH = 7;
export const CHIPS_FINE = 3;
/** The chisel rises before a hit and falls onto the onset in this time. */
export const SWING_SEC = 0.12;

export interface Chip {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  /** Spin angle, radians. */
  readonly spin: number;
  /** Size as a share of the block height. */
  readonly size: number;
  /** 1 while it flies, fading to 0 after landing. */
  readonly alpha: number;
}

export interface Tool {
  readonly visible: boolean;
  /** Tip position and the direction it points into the matter (minus the region normal), model units. */
  readonly tip: readonly [number, number, number];
  readonly normal: readonly [number, number, number];
  /** 0 on the hit, 1 raised. */
  readonly raise: number;
}

function carveStages(timeline: ForgeTimeline): ForgeStageSpan[] {
  return timeline.stages.filter((s) => s.carve !== null);
}

/** Regions cut by step `k` of a carving stage. */
export function regionsOfStep(timeline: ForgeTimeline, meta: ForgeFieldMeta, stage: ForgeStageSpan, k: number): ForgeRegion[] {
  const t = stage.events[k]!;
  const before = forgeStateAt(timeline, t - 1e-6);
  const after = forgeStateAt(timeline, t + stage.eases[k]!);
  return stage.carve === 'rough'
    ? regionsCutBetween(meta, before.rough, after.rough)
    : regionsCutBetween(meta, before.fine, after.fine);
}

/** Every chip in the air or settling at `t`, at most `max` (newest steps first). */
export function chipsAt(timeline: ForgeTimeline, meta: ForgeFieldMeta, t: number, max: number): Chip[] {
  const out: Chip[] = [];
  const height = meta.block.max[1] - meta.block.min[1];
  const ground = meta.block.min[1];
  for (const stage of carveStages(timeline)) {
    if (t < stage.start || t - CHIP_LIFE_SEC > stage.end) continue;
    const last = lastAtOrBefore(stage.events, t);
    for (let k = last; k >= 0 && out.length < max; k--) {
      const age = t - stage.events[k]!;
      if (age > CHIP_LIFE_SEC) break;
      const perRegion = stage.carve === 'rough' ? CHIPS_ROUGH : CHIPS_FINE;
      const regions = regionsOfStep(timeline, meta, stage, k);
      for (let r = 0; r < regions.length && out.length < max; r++) {
        const region = regions[r]!;
        const rng = mulberry32(hashString(`${stage.id}:${k}:${r}`));
        for (let c = 0; c < perRegion && out.length < max; c++) {
          const speed = height * (0.8 + rng() * 1.2);
          const vx = (region.n[0] + (rng() - 0.5) * 0.8) * speed;
          const vy = (Math.max(region.n[1], 0) + 0.4 + rng() * 0.6) * speed;
          const vz = (region.n[2] + (rng() - 0.5) * 0.8) * speed;
          const g = CHIP_GRAVITY * height * 0.6;
          // Landing time on the pedestal (y = ground), then the chip lies still and fades.
          const y0 = region.c[1] - ground;
          const land = (vy + Math.sqrt(vy * vy + 2 * g * Math.max(y0, 0))) / g;
          const flight = Math.min(age, land);
          const fade = age > land ? 1 - (age - land) / Math.max(CHIP_LIFE_SEC - land, 1e-3) : 1;
          out.push({
            x: region.c[0] + vx * flight,
            y: Math.max(region.c[1] + vy * flight - 0.5 * g * flight * flight, ground),
            z: region.c[2] + vz * flight,
            spin: (rng() - 0.5) * 20 * flight,
            size: (stage.carve === 'rough' ? 0.035 : 0.018) * (0.6 + rng() * 0.8),
            alpha: Math.max(Math.min(fade, 1), 0),
          });
        }
      }
    }
  }
  return out;
}

/** The chisel at `t`: on the region of the next step of the current carving stage, hitting on its onset. */
export function toolAt(timeline: ForgeTimeline, meta: ForgeFieldMeta, t: number): Tool {
  const hidden: Tool = { visible: false, tip: [0, 0, 0], normal: [0, 1, 0], raise: 1 };
  const stage = carveStages(timeline).find((s) => t >= s.start && t < s.end);
  if (!stage || stage.events.length === 0) return hidden;
  const last = lastAtOrBefore(stage.events, t);
  const next = Math.min(last + 1, stage.events.length - 1);
  const target = last >= 0 && t - stage.events[last]! < SWING_SEC ? last : next;
  const regions = regionsOfStep(timeline, meta, stage, target);
  const region = regions[0] ?? meta.regions[0];
  if (!region) return hidden;
  const toHit = stage.events[target]! - t;
  const raise = Math.min(Math.abs(toHit) / SWING_SEC, 1);
  return { visible: true, tip: region.c, normal: region.n, raise };
}
