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
