import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { DEMO_ANALYSIS as demo } from '@/engine/__fixtures__/demo-analysis';
import { buildSpawnPlan } from '@/engine/spawn-plan';
import { isSwimmer } from '@/engine/swim';
import { TemplateSchema } from '@/templates/generated';
import { HORIZON_BUDGET, HORIZON_LOW_KINDS, HORIZON_LOW_SHARE, horizonCount, horizonKindShown, horizonKinds } from './horizon-view';

describe('horizon at the render tiers', () => {
  it('draws every placement at high and a fixed share of them at low', () => {
    const per = HORIZON_BUDGET.instances / 4;
    expect(horizonCount(per, 'high')).toBe(per);
    expect(horizonCount(per, 'low')).toBe(Math.ceil(per * HORIZON_LOW_SHARE));
    expect(horizonCount(per, 'low')).toBeGreaterThan(0);
  });

  it('draws every kind at high and only the first ones at low (one draw call each)', () => {
    const kinds = [0, 1, 2];
    expect(kinds.filter((k) => horizonKindShown(k, 'high'))).toEqual(kinds);
    expect(kinds.filter((k) => horizonKindShown(k, 'low'))).toHaveLength(HORIZON_LOW_KINDS);
    expect(horizonKindShown(0, 'low')).toBe(true);
  });

  it('shows no frozen swimmer and no second wreck round a sea', () => {
    for (const name of ['nemo-reef', 'abyssal-currents']) {
      const file = resolve(__dirname, `../../../../api/music_world/templates/infrastructure/featured/${name}.json`);
      const kinds = horizonKinds(buildSpawnPlan(demo, TemplateSchema.parse(JSON.parse(readFileSync(file, 'utf8'))), 1));
      expect(kinds.length, name).toBeGreaterThan(3);
      for (const kind of kinds) expect(isSwimmer(kind) || kind === 'recipe:shipwreck' || kind === 'building', kind).toBe(false);
    }
  });
});
