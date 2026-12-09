// 18-music-forge task 1.4 (requirement 2.1).
import { describe, expect, it } from 'vitest';
import { forgeStateAt } from '../../engine/forge/state';
import { compileForgeTimeline } from '../../engine/forge/timeline';
import { DROP_HEIGHT, blockLift, blockVisible } from './forge-stage';

const beats = Array.from({ length: 240 }, (_, i) => 0.25 + i * 0.5);
const timeline = compileForgeTimeline({ durationSec: 120, beats, notes: [] });

describe('block drop (req 2.1)', () => {
  it('is hidden before the first downbeat, falls, then lies on the pedestal', () => {
    expect(blockVisible(forgeStateAt(timeline, 0.1))).toBe(false);
    const landing = forgeStateAt(timeline, 0.25);
    expect(blockVisible(landing)).toBe(true);
    expect(blockLift(landing)).toBeCloseTo(DROP_HEIGHT);
    expect(blockLift(forgeStateAt(timeline, 0.5))).toBeGreaterThan(0);
    expect(blockLift(forgeStateAt(timeline, 1))).toBe(0);
  });
});

describe('paint hand-over (task 2.2)', async () => {
  const { modelShown } = await import('./forge-stage');
  const { paintFront, PAINT_EDGE } = await import('./paint-material');
  it('shows the authored model once the fine pass is done and it has loaded', () => {
    const detailEnd = timeline.stages.find((s) => s.id === 'detail')!.end;
    expect(modelShown(forgeStateAt(timeline, detailEnd - 0.5), true)).toBe(false);
    expect(modelShown(forgeStateAt(timeline, detailEnd), true)).toBe(true);
    expect(modelShown(forgeStateAt(timeline, detailEnd), false)).toBe(false);
  });
  it('paints from below the base to above the top', () => {
    expect(paintFront(0)).toBe(-PAINT_EDGE);
    expect(paintFront(1)).toBeCloseTo(1 + PAINT_EDGE);
  });
});
