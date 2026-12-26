import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { DEMO_ANALYSIS as demo } from '@/engine/__fixtures__/demo-analysis';
import { buildSpawnPlan } from '@/engine/spawn-plan';
import { districtRotationOf, spotDistrict } from '@/engine/world-plan';
import { isCityKind } from '@/engine/city';
import { TemplateSchema, type Template } from '@/templates/generated';

const FILE = resolve(__dirname, '../../../api/music_world/templates/infrastructure/featured/rustic-village.json');
const VILLAGE = TemplateSchema.parse(JSON.parse(readFileSync(FILE, 'utf8')));

type Step = Template['layout'] extends infer L ? (L extends { sequence: (infer S)[] } ? S : never) : never;
const step = (kind: string, weight: number, district: Step['district']): Step => ({ kind, patch: null, weight, district });

function withSequence(sequence: Step[]): Template {
  return { ...VILLAGE, layout: { inventory: [], patches: [], placed: [], seed: 7, sequence } };
}

const DIRECTED = withSequence([
  step('recipe:village_cottage', 3, null),
  step('recipe:village_chapel', 0.6, 'core'),
  step('recipe:village_tavern', 0.6, 'core'),
  step('recipe:village_windmill', 0.6, 'edge'),
]);

const meanDistance = (records: readonly { kind: string; target: { x: number; z: number } }[], kind: string): number => {
  const mine = records.filter((r) => r.kind === kind);
  expect(mine.length).toBeGreaterThan(0);
  return mine.reduce((sum, r) => sum + Math.hypot(r.target.x, r.target.z), 0) / mine.length;
};

describe('town districts of the director layout (spec 17, 3.3)', () => {
  it('orders the objects of each class and district, steps without a district in every band', () => {
    const byKey = districtRotationOf(DIRECTED, isCityKind);
    const cottage = 'recipe:village_cottage';
    expect(new Set(byKey.get('building:core'))).toEqual(new Set([cottage, 'recipe:village_chapel', 'recipe:village_tavern']));
    expect(new Set(byKey.get('building:mid'))).toEqual(new Set([cottage]));
    expect(new Set(byKey.get('building:edge'))).toEqual(new Set([cottage, 'recipe:village_windmill']));
    expect(districtRotationOf(withSequence([step('recipe:village_cottage', 1, null)]), isCityKind).size).toBe(0);
  });

  it('ranks a spot by its place from the centre', () => {
    expect([0, 4, 9].map((i) => spotDistrict(i, 10))).toEqual(['core', 'mid', 'edge']);
  });

  it('builds the chapel and the tavern at the centre, cottages everywhere, the windmills at the edge', () => {
    const plan = buildSpawnPlan(demo, DIRECTED, 1);
    const notes = plan.records.slice(plan.sceneryCount);
    const chapel = meanDistance(notes, 'recipe:village_chapel');
    const cottage = meanDistance(notes, 'recipe:village_cottage');
    const windmill = meanDistance(notes, 'recipe:village_windmill');
    expect(chapel).toBeLessThan(cottage);
    expect(cottage).toBeLessThan(windmill);
    // Landmarks stay rare: most buildings are houses.
    const count = (kind: string): number => notes.filter((r) => r.kind === kind).length;
    expect(count('recipe:village_cottage')).toBeGreaterThan(count('recipe:village_chapel') * 3);
    // Same layout and seed: the same town on every play.
    expect(buildSpawnPlan(demo, DIRECTED, 99).records.map((r) => [r.kind, r.target])).toEqual(plan.records.map((r) => [r.kind, r.target]));
  });

  it('never builds two buildings on one lot: a lot taken again keeps what stands on it', () => {
    for (const template of [VILLAGE, DIRECTED]) {
      const byLot = new Map<string, Set<string>>();
      for (const r of buildSpawnPlan(demo, template, 5).records) {
        if (isCityKind(r.kind) !== 'building') continue;
        const at = `${r.target.x}:${r.target.z}`;
        byLot.set(at, (byLot.get(at) ?? new Set()).add(r.kind));
      }
      expect(byLot.size).toBeGreaterThan(0);
      expect([...byLot.values()].filter((kinds) => kinds.size > 1)).toEqual([]);
    }
  });
});
