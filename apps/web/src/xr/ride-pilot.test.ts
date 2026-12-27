import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { DEMO_ANALYSIS } from '@/engine/__fixtures__/demo-analysis';
import { cityOf, riverLevel, templateHasCity, worldSize } from '@/engine/city';
import { fleetOf } from '@/engine/fleet';
import { HANDS_OFF, PILOTS, type PilotInput } from '@/engine/pilot';
import type { Solid } from '@/engine/pilot-world';
import { mulberry32 } from '@/engine/prng';
import { rideRoutes, type RideRoute } from '@/engine/ride';
import { buildSpawnPlan, type SpawnPlan } from '@/engine/spawn-plan';
import { templateIsCity } from '@/engine/town';
import { tourOf, tourRoutes } from '@/engine/tour';
import { streetTrafficOf } from '@/engine/traffic';
import type { WorldTemplate } from '@/engine/types';
import { obstaclesAt } from './navigation/walk-camera';
import { RidePilot, type PilotGround } from './ride-pilot';

const FOLDER = join(__dirname, '../../../api/music_world/templates/infrastructure/featured');
const world = (id: string): WorldTemplate => ({ recipes: [], ...JSON.parse(readFileSync(join(FOLDER, `${id}.json`), 'utf8')) }) as WorldTemplate;
/** The worlds without a town: their craft of the sea and of the sky. */
const TOURS = readdirSync(FOLDER).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)).filter((id) => tourOf(world(id)));
const T = 60;

function place(id: string): { plan: SpawnPlan; routes: RideRoute[]; ground: PilotGround; solids: readonly Solid[] } {
  const plan = buildSpawnPlan(DEMO_ANALYSIS, world(id), 7);
  const city = templateHasCity(plan.template) ? cityOf(plan.template, plan.seed) : null;
  const fleet = city && fleetOf(city, plan.template, plan.seed);
  const routes = city && fleet ? rideRoutes(city, templateIsCity(plan.template), streetTrafficOf(plan), [...fleet.aircraft, ...fleet.boats]) : tourRoutes(tourOf(plan.template)!);
  const solids = obstaclesAt(plan, T, 1, { x: 0, z: 0 }).map((c) => ({ x: c.x, z: c.z, r: c.r, top: c.top! }));
  return { plan, routes, solids, ground: { city, size: worldSize(plan.template), solids: () => solids, built: () => 1, routes } };
}
const go = (pilot: RidePilot, hands: Partial<PilotInput>, seconds: number): void => {
  for (let i = 0; i < seconds * 30; i += 1) pilot.step({ ...HANDS_OFF, ...hands }, 1 / 30, T);
};

describe.each(['living-city', 'rustic-village', 'lake-isle', ...TOURS])('driving in %s', (id) => {
  const { routes, ground, solids } = place(id);
  it('takes every vehicle where it is, keeps it in the world and out of the houses, and shows it there', () => {
    const seen = new Set<string>();
    for (const route of routes) {
      if (!route.cabin || seen.has(route.kind + route.cabin.kind)) continue;
      seen.add(route.kind + route.cabin.kind);
      const { kind, metre } = route.cabin;
      const pilot = new RidePilot(route, T, ground);
      const [a, b] = [route.at(T), pilot.route.at(T)];
      expect(Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z), `${route.id} starts elsewhere`).toBeLessThan(1e-6);
      const rng = mulberry32(3);
      let far = 0;
      for (let leg = 0; leg < 24; leg += 1) {
        go(pilot, { gas: rng() * 2 - 0.6, steer: (rng() - 0.5) * 1.6, lift: rng() * 2 - 1.1 }, 5);
        const p = pilot.route.cabin!.at(T);
        for (const v of [p.x, p.y, p.z, p.hx, p.hz]) expect(Number.isFinite(v), route.id).toBe(true);
        far = Math.max(far, Math.hypot(p.x - route.cabin.at(T).x, p.z - route.cabin.at(T).z) / metre);
        if (pilot.class === 'rail') continue;
        expect(Math.hypot(p.x, p.z), route.id).toBeLessThan(ground.size * 1.6);
        if (pilot.class === 'boat' && ground.city?.river) expect(riverLevel(ground.city.river, p.x, p.z), route.id).toBeLessThan(1);
        const body = pilot.body();
        if (pilot.class === 'road') expect(solids.some((c) => Math.hypot(c.x - p.x, c.z - p.z) < c.r * 0.9), `${route.id} in a house`).toBe(false);
        expect(Math.hypot(body.x - p.x, body.z - p.z) / metre).toBeLessThan(4);
      }
      expect(far, `${route.id} (${kind}) hardly moves`).toBeGreaterThan(20);
    }
    expect(seen.size).toBeGreaterThan(1);
  }, 30_000);
});

it('there are worlds of the sea and of the sky to try', () => {
  const domains = new Set(TOURS.map((id) => tourOf(world(id))!.domain));
  expect([...domains].sort()).toEqual(['sea', 'sky']);
});

describe('the driver', () => {
  const { routes, ground } = place('living-city');
  const of = (kind: string): RidePilot => new RidePilot(routes.find((r) => r.kind === kind)!, T, ground);

  it('parks a car and steps out beside it, on dry ground', () => {
    const car = of('car');
    go(car, { gas: 1 }, 2);
    expect(car.exit()).toBeNull();
    go(car, { brake: true }, 3);
    const out = car.exit()!;
    const p = car.body();
    const { metre } = car.base.cabin!;
    expect(Math.hypot(out.x - p.x, out.z - p.z) / metre).toBeGreaterThan(1.5);
    expect(Math.hypot(out.x - p.x, out.z - p.z) / metre).toBeLessThan(18);
  });

  it('reads the dials of a helicopter, and lands it', () => {
    const heli = of('heli');
    go(heli, {}, 8);
    expect(heli.dials()).toMatchObject({ class: 'hover', kmh: 0 });
    expect(heli.dials().altitude).toBeGreaterThan(50);
    expect(heli.exit()).toBeNull();
    go(heli, { lift: -1 }, 40);
    expect(heli.route.cabin!.at(T).y).toBeLessThan(ground.city!.half);
    expect(heli.route.motion!().speed).toBe(0);
  });

  it('leaves the other vehicles on their routes, and a train on its rails', () => {
    const train = of('line');
    const before = train.route.at(T);
    go(train, { gas: 1 }, 20);
    expect(train.way).toBeGreaterThan(T + 5);
    const now = train.route.at(T);
    expect(now).toEqual(train.base.at(train.way));
    expect(Math.hypot(now.x - before.x, now.z - before.z)).toBeGreaterThan(0.5);
    expect(PILOTS.train.class).toBe('rail');
  });
});
