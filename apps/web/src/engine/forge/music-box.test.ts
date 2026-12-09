// 18-music-forge task 4.1.
import { describe, expect, it } from 'vitest';
import { BuildSchema } from '@/templates/generated';
import { compileBuildTimeline, explodedPose, partProgressAt } from './build';
import { beatPhase, motionAt } from './motion';
import { musicBox } from './music-box';

const box = musicBox();
const beats = Array.from({ length: 240 }, (_, i) => i * 0.5);
const tl = compileBuildTimeline({ durationSec: 120, beats, notes: [] }, box);

describe('music box (task 4.1)', () => {
  it('is a valid assemble object', () => {
    expect(() => BuildSchema.parse(box)).not.toThrow();
    expect(box.family).toBe('assemble');
  });

  it('shows every part exploded during the Parts stage, before it docks', () => {
    const parts = tl.stages.find((s) => s.id === 'parts')!;
    box.parts.forEach((_, i) => {
      expect(tl.partAppear[i]!).toBeGreaterThanOrEqual(parts.start);
      expect(tl.partAppear[i]!).toBeLessThanOrEqual(tl.partStart[i]!);
    });
    expect(parts.events).toHaveLength(box.parts.length);
    const at = explodedPose(box.parts[0]!, 1);
    expect([at.dx, at.dy, at.dz]).toEqual([box.parts[0]!.arrivalFrom.x, box.parts[0]!.arrivalFrom.y, box.parts[0]!.arrivalFrom.z]);
  });

  it('runs only once assembled, on the beat grid', () => {
    expect(tl.runStart).toBe(tl.stages.find((s) => s.id === 'run')!.start);
    expect([...partProgressAt(tl, tl.runStart)].every((p) => p === 1)).toBe(true);
    const drum = box.parts.find((p) => p.id === 'drum')!.motion!;
    expect(motionAt(drum, beats, 10, 0.5).ry).toBe(0);
    expect(motionAt(drum, beats, 10, 1).ry).toBeCloseTo(beatPhase(beats, 10) * 0.125 * Math.PI * 2);
    expect(beatPhase(beats, 10.25)).toBeCloseTo(20.5);
    const star = box.parts.find((p) => p.id === 'star')!.motion!;
    expect(motionAt(star, beats, 10.1, 1).visible).toBe(true);
    expect(motionAt(star, beats, 10.3, 1).visible).toBe(false);
  });
});
