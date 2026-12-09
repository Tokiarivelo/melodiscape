// 18-music-forge task 2.3.
import { describe, expect, it } from 'vitest';
import { WORK_RIM, stageLighting } from './lighting';
import { forgeStateAt } from './state';
import { compileForgeTimeline } from './timeline';

const beats = Array.from({ length: 360 }, (_, i) => i * 0.5);
const timeline = compileForgeTimeline({ durationSec: 180, beats, notes: [] });
const light = timeline.stages.find((s) => s.id === 'light')!;
const reveal = timeline.stages.find((s) => s.id === 'reveal')!;

describe('light and reveal (task 2.3)', () => {
  it('keeps the work light before the Light stage, then turns the lights on in order on its steps', () => {
    const before = stageLighting(forgeStateAt(timeline, light.start - 1));
    expect([before.rim, before.glow, before.under]).toEqual([WORK_RIM, 0, 0]);
    const mid = stageLighting(forgeStateAt(timeline, (light.start + light.end) / 2));
    expect(mid.rim).toBeGreaterThan(mid.glow);
    expect(mid.glow).toBeGreaterThanOrEqual(mid.under);
    const after = stageLighting(forgeStateAt(timeline, light.end));
    expect([after.rim, after.glow, after.under]).toEqual([1, 1, 1]);
  });

  it('turns the figure once during the Reveal stage', () => {
    expect(stageLighting(forgeStateAt(timeline, reveal.start - 0.1)).turn).toBe(0);
    expect(stageLighting(forgeStateAt(timeline, 180)).turn).toBeCloseTo(Math.PI * 2);
  });
});
