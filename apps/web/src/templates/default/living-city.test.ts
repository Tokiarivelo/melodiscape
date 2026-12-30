// @vitest-environment node
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { DEMO_ANALYSIS as demo } from '@/engine/__fixtures__/demo-analysis';
import { cityFront, cityOf, lampSpots } from '@/engine/city';
import { buildSpawnPlan } from '@/engine/spawn-plan';
import { metroLines } from '@/engine/transit';
import { viewpointOf } from '@/engine/viewpoint';
import { resolveTime, weatherAt } from '@/engine/weather';
import { worldStateAt } from '@/engine/world-state';
import { BUILTIN_TEMPLATES, DEFAULT_TEMPLATE, LIVING_CITY } from '.';
import json from './living-city.json';

const STORE = resolve(__dirname, '../../../../api/music_world/templates/infrastructure/featured/living-city.json');

describe('the world of the demo', () => {
  it('is the Living City of the store, and the only one that needs no server', () => {
    expect(json).toEqual(JSON.parse(readFileSync(STORE, 'utf8')));
    expect(DEFAULT_TEMPLATE).toBe(LIVING_CITY);
    expect(BUILTIN_TEMPLATES).toEqual([LIVING_CITY]);
  });

  it('is a town before the first note, all its streets drawn, and the music builds the rest', () => {
    const plan = buildSpawnPlan(demo, LIVING_CITY, 1);
    const built = (t: number): number => worldStateAt(plan, t).structures.filter((s) => s.kind === 'building').length;
    expect(built(0)).toBeGreaterThanOrEqual(100);
    expect(built(plan.durationSec)).toBeGreaterThanOrEqual(built(0) + 15); // a short song: each of its notes owns several lots
    const city = cityOf(LIVING_CITY, 1);
    expect(cityFront(city, 0, plan.durationSec)).toBeGreaterThanOrEqual(city.maxRadius);
    expect(cityOf(LIVING_CITY, 1)).toBe(city); // its caches expect the same object
  });

  it('opens on a clear evening, whatever the first notes', () => {
    const plan = buildSpawnPlan(demo, LIVING_CITY, 1);
    for (const t of [0, 1, 2]) expect(weatherAt(plan, t)).toMatchObject({ rain: 0, storm: 0 });
    expect(resolveTime('auto', 0, LIVING_CITY.id)).toBe('sunset');
    expect(resolveTime('night', 0.5, LIVING_CITY.id)).toBe('night'); // the choice of the person comes first
  });
});

describe('where a walk through a city begins', () => {
  it('on a pavement, away from the metro and from the walls, with the towers before the eyes, in any city', () => {
    for (let seed = 1; seed <= 24; seed += 1) {
      const city = cityOf(LIVING_CITY, seed);
      const view = viewpointOf(city)!;
      expect(view, `seed ${seed}`).not.toBeNull();
      expect(Math.hypot(view.x, view.z)).toBeLessThan(city.limit);
      for (const l of metroLines(city)) {
        const [along, across] = l.axis === 'x' ? [view.x, view.z] : [view.z, view.x];
        if (along > l.from && along < l.to) expect(Math.abs(across - l.at), `seed ${seed}`).toBeGreaterThan(1.1);
      }
      for (const mast of [...lampSpots(city), ...city.lights]) {
        const [dx, dz] = [mast.x - view.x, mast.z - view.z];
        const d = Math.hypot(dx, dz);
        const ahead = dx * -Math.sin(view.yaw) + dz * -Math.cos(view.yaw);
        expect(d, `seed ${seed}: a mast before the eyes`).toBeGreaterThanOrEqual(ahead > 0.8 * d ? 0.2 : 0.08); // two metres, or not to stand against it
      }
      for (const lot of city.lots) {
        const [dx, dz] = [lot.x - view.x, lot.z - view.z];
        const d = Math.hypot(dx, dz);
        const reach = (lot.side ?? 0.8) / 2;
        expect(d, `seed ${seed}`).toBeGreaterThan(reach);
        const ahead = dx * -Math.sin(view.yaw) + dz * -Math.cos(view.yaw);
        if (ahead > 0.99 * d) expect(d - reach, `seed ${seed}: a wall before the eyes`).toBeGreaterThan(1);
      }
      expect(viewpointOf(cityOf(LIVING_CITY, seed))).toEqual(view);
    }
  });
});
