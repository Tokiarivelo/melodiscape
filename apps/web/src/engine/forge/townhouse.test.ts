// 18-music-forge task 10.2.
import fc from 'fast-check';
import { describe, expect, it } from 'vitest';
import { BuildSchema } from '@/templates/generated';
import { analysisArb } from '../__fixtures__/analyses';
import { compileBuildTimeline, partProgressAt } from './build';
import { townhouse } from './townhouse';

const house = townhouse();

describe('townhouse data', () => {
  it('is a valid build object with two floors of rooms and furniture in rooms', () => {
    expect(() => BuildSchema.parse(house)).not.toThrow();
    expect(house.parts.length).toBeGreaterThan(120);
    expect(house.rooms).toHaveLength(6);
    expect(new Set(house.parts.map((p) => p.stage))).toEqual(new Set(house.stages.map((s) => s.id)));
    expect(house.parts.filter((p) => p.stage === 'furniture').every((p) => p.room)).toBe(true);
  });

  it('has unique ids, each listed after the parts it depends on, never in a later stage', () => {
    const stageIndex = new Map(house.stages.map((s, i) => [s.id, i]));
    const byId = new Map<string, (typeof house.parts)[number]>();
    for (const p of house.parts) {
      expect(byId.has(p.id)).toBe(false);
      for (const d of p.dependsOn) {
        const dep = byId.get(d);
        expect(dep).toBeDefined();
        expect(stageIndex.get(dep!.stage)!).toBeLessThanOrEqual(stageIndex.get(p.stage)!);
      }
      byId.set(p.id, p);
    }
  });

  it('cuts away only the front', () => {
    const cut = house.parts.filter((p) => p.cutaway);
    expect(cut.length).toBeGreaterThan(6);
    expect(cut.every((p) => p.position.z > 0)).toBe(true);
  });

  it('finishes every part by the end of the song', () => {
    fc.assert(
      fc.property(analysisArb({ maxNotes: 300, duration: 150 }), (a) => {
        const tl = compileBuildTimeline(a, house);
        expect([...partProgressAt(tl, 150)].every((x) => x === 1)).toBe(true);
      }),
      { numRuns: 25 },
    );
  });
});
