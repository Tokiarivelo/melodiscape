import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cityOf, riverLevel } from '@/engine/city';
import { nearestPath } from '@/engine/road-paths';
import { streetTrafficOf } from '@/engine/traffic';
import { buildSpawnPlan } from '@/engine/spawn-plan';
import { DEMO_ANALYSIS } from '@/engine/__fixtures__/demo-analysis';
import { buildCityGeometry } from './city-geometry';
import { buildTerritory } from './territory-geometry';

const planOf = (id: string) => buildSpawnPlan(DEMO_ANALYSIS, JSON.parse(readFileSync(`../api/music_world/templates/infrastructure/featured/${id}.json`, 'utf8')), 1);
const cityFor = (id: string) => { const plan = planOf(id); return { plan, city: cityOf(plan.template, plan.seed) }; };

/** Highest flat ground under a point: the triangles that lie level and hold it. */
function groundAt(geometry: ReturnType<typeof buildCityGeometry>, x: number, z: number): number {
  const p = geometry.getAttribute('position');
  const index = geometry.index!;
  let best = -1;
  for (let i = 0; i < index.count; i += 3) {
    const [a, b, c] = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
    const y = p.getY(a);
    if (y <= best || y > 0.02 || p.getY(b) !== y || p.getY(c) !== y) continue;
    const side = (m: number, n: number): number => (p.getX(n) - p.getX(m)) * (z - p.getZ(m)) - (p.getZ(n) - p.getZ(m)) * (x - p.getX(m));
    const [s, t, u] = [side(a, b), side(b, c), side(c, a)];
    if ((s >= 0 && t >= 0 && u >= 0) || (s <= 0 && t <= 0 && u <= 0)) best = y;
  }
  return best;
}

describe('the ground of a street', () => {
  it('a pavement stands above its road, behind a kerb', () => {
    const { city } = cityFor('living-city');
    const g = buildCityGeometry(city);
    const block = city.blocks.find((b) => Math.hypot(b.x0, b.z0) < city.limit * 0.5)!;
    const mid = (block.z0 + block.z1) / 2;
    const road = groundAt(g, block.x0 + city.avenueHalf - 0.03, mid);
    expect(groundAt(g, block.x0 + city.avenueHalf + 0.05, mid)).toBeGreaterThan(road + 0.004);
    expect(groundAt(g, block.x0 + city.avenueHalf + 0.008, mid)).toBeGreaterThan(road + 0.005);
  });

  it.each(['coral-bay', 'lake-isle'])('%s: nothing lies over the road under a car or a bicycle', (id) => {
    const { plan, city } = cityFor(id);
    const g = buildCityGeometry(city);
    const traffic = streetTrafficOf(plan);
    for (const kind of ['car', 'bicycle'] as const) for (let slot = 0; slot < Math.min(4, traffic.caps[kind]); slot += 1) for (const t of [30, 47, 64]) {
      const at = traffic.poseAt(kind, slot, t);
      if (at && at.y < 0.02) expect(groundAt(g, at.x, at.z), `${kind} ${slot} at ${t}`).toBeLessThan(0.0125);
    }
  });

  it('on an island the last blocks end at the coast road', () => {
    const { plan, city } = cityFor('coral-bay');
    const traffic = streetTrafficOf(plan);
    const onCoast = [30, 47, 64, 80].flatMap((t) => Array.from({ length: traffic.caps.bicycle }, (_, k) => traffic.poseAt('bicycle', k, t))).filter((p) => p && nearestPath(city.paths, p.x, p.z).edge < 0);
    expect(onCoast.length).toBeGreaterThan(0);
  });
});

it('no hill and no tree of the land around stands in the water where the boats sail', () => {
  for (const id of ['lake-isle', 'living-city', 'rustic-village']) {
    const { city } = cityFor(id);
    const { forest } = buildTerritory(city, 1, { terrain: '#7aa65a', background: '#0f2c3f' }, true);
    expect(forest.length).toBeGreaterThan(0);
    for (const tree of forest) expect(riverLevel(city.river!, tree.x, tree.z), id).toBeGreaterThan(1);
  }
});
