// 18-music-forge task 9.1.
import fc from 'fast-check';
import { describe, expect, it } from 'vitest';
import { BuildSchema } from '@/templates/generated';
import { analysisArb } from '../__fixtures__/analyses';
import { compileBuildTimeline, partProgressAt } from './build';
import { apothemAt, lighthouse } from './lighthouse';

const tower = lighthouse();

describe('lighthouse data', () => {
  it('is a valid build object with three floors and furniture in rooms', () => {
    expect(() => BuildSchema.parse(tower)).not.toThrow();
    expect(tower.parts.length).toBeGreaterThan(150);
    expect(tower.rooms.map((r) => r.id)).toEqual(['store', 'quarters', 'watch']);
    expect(new Set(tower.parts.map((p) => p.stage))).toEqual(new Set(tower.stages.map((s) => s.id)));
    expect(tower.parts.filter((p) => p.stage === 'furniture').every((p) => p.room)).toBe(true);
  });

  it('has unique ids, each listed after the parts it depends on, never in a later stage', () => {
    const stageIndex = new Map(tower.stages.map((s, i) => [s.id, i]));
    const byId = new Map<string, (typeof tower.parts)[number]>();
    for (const p of tower.parts) {
      expect(byId.has(p.id)).toBe(false);
      for (const d of p.dependsOn) {
        const dep = byId.get(d);
        expect(dep).toBeDefined();
        expect(stageIndex.get(dep!.stage)!).toBeLessThanOrEqual(stageIndex.get(p.stage)!);
      }
      byId.set(p.id, p);
    }
  });

  it('tapers the tower and cuts away only front staves', () => {
    expect(apothemAt(0)).toBeGreaterThan(apothemAt(9));
    const cut = tower.parts.filter((p) => p.cutaway);
    expect(cut.length).toBe(30);
    expect(cut.every((p) => p.position.z > 0)).toBe(true);
  });
});

describe('lighthouse timeline', () => {
  it('finishes every part by the end of the song', () => {
    fc.assert(
      fc.property(analysisArb({ maxNotes: 300, duration: 150 }), (a) => {
        const tl = compileBuildTimeline(a, tower);
        expect([...partProgressAt(tl, 150)].every((x) => x === 1)).toBe(true);
        expect([...partProgressAt(tl, 0)].every((x) => x === 0)).toBe(true);
      }),
      { numRuns: 30 },
    );
  });
});
