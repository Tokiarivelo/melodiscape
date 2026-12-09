// 18-music-forge task 1.6 (requirement 2.4).
import { describe, expect, it } from 'vitest';
import { CHIP_LIFE_SEC, SWING_SEC, chipsAt, toolAt } from './chips';
import type { ForgeFieldMeta } from './field';
import { compileForgeTimeline } from './timeline';

const meta: ForgeFieldMeta = {
  schema: 'music-world.forge-field.v1',
  size: [8, 8, 8],
  bounds: { min: [-1, -0.2, -1], max: [1, 1.8, 1] },
  block: { min: [-0.5, 0, -0.5], max: [0.5, 1, 0.5] },
  dMax: 0.5,
  carveRadius: 1,
  regions: Array.from({ length: 40 }, (_, i) => ({ c: [0.3, 1 - i / 40, 0] as const, n: [1, 0, 0] as const, tau: i / 39 })),
};
const beats = Array.from({ length: 240 }, (_, i) => i * 0.5);
const timeline = compileForgeTimeline({ durationSec: 120, beats, notes: [] });
const rough = timeline.stages.find((s) => s.id === 'rough')!;

describe('chips (req 2.4)', () => {
  it('fly from the step that just landed, then settle on the pedestal and fade', () => {
    const k = 5;
    const hit = rough.events[k]!;
    expect(chipsAt(timeline, meta, hit - 1e-3, 500).length).toBeLessThan(chipsAt(timeline, meta, hit + 0.01, 500).length);
    const settled = chipsAt(timeline, meta, hit + CHIP_LIFE_SEC - 0.01, 500);
    for (const c of settled) expect(c.y).toBeGreaterThanOrEqual(meta.block.min[1]);
    expect(chipsAt(timeline, meta, hit + 0.2, 3)).toHaveLength(3);
  });

  it('are the same on every call (pure)', () => {
    const t = rough.events[7]! + 0.3;
    expect(chipsAt(timeline, meta, t, 200)).toEqual(chipsAt(timeline, meta, t, 200));
  });

  it('are none outside the carving stages', () => {
    expect(chipsAt(timeline, meta, 0.1, 200)).toHaveLength(0);
    expect(chipsAt(timeline, meta, 119, 200)).toHaveLength(0);
  });
});

describe('chisel (req 2.4)', () => {
  it('hits on the onset and is raised between steps', () => {
    const k = 4;
    const hit = rough.events[k]!;
    expect(toolAt(timeline, meta, hit).raise).toBe(0);
    expect(toolAt(timeline, meta, hit - SWING_SEC / 2).raise).toBeCloseTo(0.5);
    const gap = rough.events[k + 1]! - hit;
    if (gap > 2 * SWING_SEC) expect(toolAt(timeline, meta, hit + gap / 2).raise).toBe(1);
    expect(toolAt(timeline, meta, 0.1).visible).toBe(false);
  });
});
