// 18-music-forge task 3.2.
import fc from 'fast-check';
import { describe, expect, it } from 'vitest';
import { BuildSchema } from '@/templates/generated';
import { analysisArb } from '../__fixtures__/analyses';
import { compileBuildTimeline, cutawayOpen, partPose, partProgressAt } from './build';
import { cottage } from './cottage';

const house = cottage();

describe('cottage data', () => {
  it('is a valid build object with rooms and furniture', () => {
    expect(() => BuildSchema.parse(house)).not.toThrow();
    expect(house.parts.length).toBeGreaterThan(80);
    expect(new Set(house.parts.map((p) => p.stage))).toEqual(new Set(house.stages.map((s) => s.id)));
    expect(house.parts.filter((p) => p.stage === 'furniture').every((p) => p.room)).toBe(true);
  });

  it('closes both gable ends with courses that narrow toward the ridge (task 10.1)', () => {
    for (const side of ['l', 'r']) {
      const courses = house.parts.filter((p) => p.id.startsWith(`gable_${side}_`));
      expect(courses).toHaveLength(4);
      for (let k = 1; k < courses.length; k++) {
        expect(courses[k]!.size.z).toBeLessThan(courses[k - 1]!.size.z);
        expect(courses[k]!.position.y).toBeGreaterThan(courses[k - 1]!.position.y);
      }
      expect(courses.every((p) => p.stage === 'roof')).toBe(true);
    }
  });

  it('lists every part after the parts it depends on', () => {
    const seen = new Set<string>();
    for (const p of house.parts) {
      for (const d of p.dependsOn) expect(seen.has(d)).toBe(true);
      seen.add(p.id);
    }
  });
});

describe('build timeline', () => {
  it('places every part after its dependencies and finishes the house at the end', () => {
    fc.assert(
      fc.property(analysisArb({ maxNotes: 300, duration: 150 }), (a) => {
        const tl = compileBuildTimeline(a, house);
        const index = new Map(house.parts.map((p, i) => [p.id, i]));
        house.parts.forEach((p, i) => {
          for (const d of p.dependsOn) expect(tl.partStart[i]!).toBeGreaterThanOrEqual(tl.partStart[index.get(d)!]! - 1e-9);
        });
        expect([...partProgressAt(tl, 150)].every((v) => v === 1)).toBe(true);
        expect([...partProgressAt(tl, 0)].every((v) => v === 0)).toBe(true);
      }),
      { numRuns: 25 },
    );
  });

  it('opens the cutaway only while the rooms are furnished', () => {
    const tl = compileBuildTimeline({ durationSec: 120, beats: [], notes: [] }, house);
    const rooms = tl.stages.find((s) => s.id === 'rooms')!;
    const roof = tl.stages.find((s) => s.id === 'roof')!;
    expect(cutawayOpen(tl, rooms.start + 0.1)).toBe(true);
    expect(cutawayOpen(tl, roof.start + 0.1)).toBe(false);
  });

  it('a part is hidden before it arrives and in place after', () => {
    const wall = house.parts.find((p) => p.arrival === 'rise')!;
    expect(partPose(wall, 0).visible).toBe(false);
    expect(partPose(wall, 0.5).sy).toBeGreaterThan(0);
    const end = partPose(house.parts.find((p) => p.arrival === 'slide')!, 1);
    expect([end.dx, end.dy, end.dz, end.sx, end.sy, end.sz]).toEqual([0, 0, 0, 1, 1, 1]);
  });
});
