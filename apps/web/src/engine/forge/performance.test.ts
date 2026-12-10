import { describe, expect, it } from 'vitest';
import { compileForgeTimeline } from './timeline';
import { ENCORE_RAMP_SEC, PERFORMERS, TURN_SEC, beatAt, encoreStart, performanceAt, performerFromModelUrl, turnShareOf } from './performance';
import type { ForgeTimeline } from './types';

function timelineOf(duration: number): ForgeTimeline {
  const beats = Array.from({ length: Math.floor(duration * 2) }, (_, i) => i * 0.5);
  return compileForgeTimeline({ durationSec: duration, beats, notes: [] });
}

describe('figurine encore (spec 18)', () => {
  const timeline = timelineOf(180);
  const start = encoreStart(timeline);

  it('starts when the turntable is done and not before', () => {
    expect(start).toBeCloseTo(timeline.stages.find((s) => s.id === 'reveal')!.start + TURN_SEC);
    expect(performanceAt('lyra-strand', timeline, start - 0.01)).toBeNull();
    expect(performanceAt('lyra-strand', timeline, start)).not.toBeNull();
  });

  it('eases in over ENCORE_RAMP_SEC', () => {
    expect(performanceAt('echo-fox', timeline, start)!.envelope).toBe(0);
    expect(performanceAt('echo-fox', timeline, start + ENCORE_RAMP_SEC)!.envelope).toBeCloseTo(1);
  });

  it.each(PERFORMERS)('%s is pure, bounded and finite for any time, also past the end of the song', (id) => {
    for (let t = start; t < start + 400; t += 0.37) {
      const a = performanceAt(id, timeline, t)!;
      const b = performanceAt(id, timeline, t)!;
      expect(a).toEqual(b);
      const { lift, squash, pitch, roll } = a.pose;
      expect(lift).toBeGreaterThanOrEqual(0);
      expect(lift).toBeLessThan(0.15);
      expect(squash).toBeGreaterThan(0.85);
      expect(squash).toBeLessThan(1.15);
      expect(Math.abs(pitch)).toBeLessThan(0.3);
      expect(Math.abs(roll)).toBeLessThan(0.3);
      expect(Number.isFinite(a.pose.yaw)).toBe(true);
      expect(a.beat).toBeGreaterThanOrEqual(0);
      expect(a.beat).toBeLessThanOrEqual(1);
    }
  });

  it('pulses on the onsets and falls back to a grid when there are none', () => {
    const [onBeat] = beatAt(timeline, start + 0.2, start);
    const [later] = beatAt(timeline, start + 0.45, start);
    expect(onBeat).toBeGreaterThan(later);
    const empty: ForgeTimeline = { durationSec: 10, stages: [{ id: 'reveal', start: 2, end: 10, carve: null, events: [], eases: [] }] };
    const [grid, age] = beatAt(empty, 9.3, encoreStart(empty));
    expect(grid).toBeGreaterThan(0);
    expect(age).toBeLessThan(0.5);
  });

  it('gives short reveals half of their time to the turntable', () => {
    const short: ForgeTimeline = { durationSec: 10, stages: [{ id: 'reveal', start: 6, end: 10, carve: null, events: [], eases: [] }] };
    expect(encoreStart(short)).toBe(8);
    expect(turnShareOf(short)).toBe(0.5);
  });

  it('knows the performer of a model url', () => {
    expect(performerFromModelUrl('/forge/hollow-regent/model.glb')).toBe('hollow-regent');
    expect(performerFromModelUrl('/forge/lion/model.glb')).toBeNull();
    expect(performerFromModelUrl(null)).toBeNull();
  });
});
