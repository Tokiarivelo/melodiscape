import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { DEMO_ANALYSIS } from '@/engine/__fixtures__/demo-analysis';
import { cityOf, riverLevel, templateHasCity, worldSize } from '@/engine/city';
import { fleetOf } from '@/engine/fleet';
import { HANDS_OFF, PILOTS, takeOver, type PilotInput } from '@/engine/pilot';
import { HomeTrip } from '@/engine/pilot-home';
import { pilotWorld, type Solid } from '@/engine/pilot-world';
import { mulberry32 } from '@/engine/prng';
import { rideRoutes, type RideRoute } from '@/engine/ride';
import { buildSpawnPlan, type SpawnPlan } from '@/engine/spawn-plan';
import { templateIsCity } from '@/engine/town';
import { tourOf, tourRoutes } from '@/engine/tour';
import { streetTrafficOf } from '@/engine/traffic';
import { transitSolids } from '@/engine/transit-solids';
import type { WorldTemplate } from '@/engine/types';
import { obstaclesAt } from './navigation/walk-camera';
import { RidePilot, trainsToHold, type PilotGround } from './ride-pilot';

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
  return { plan, routes, solids, ground: { city, size: worldSize(plan.template), metro: templateIsCity(plan.template), solids: () => solids, built: () => 1, routes } };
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

describe.each(['living-city', 'rustic-village', 'lake-isle', ...TOURS.slice(0, 2)])('the autopilot in %s', (id) => {
  const { routes, ground, solids } = place(id);
  const kinds = routes.filter((r, i) => r.cabin && routes.findIndex((o) => o.cabin && o.kind + o.cabin.kind === r.kind + r.cabin!.kind) === i);
  it.each([true, false])('takes every vehicle back to its route without a cut (the song plays: %s)', (playing) => {
    for (const route of kinds) {
      const { metre, kind } = route.cabin!;
      const pilot = new RidePilot(route, T, ground);
      const rng = mulberry32(playing ? 5 : 9);
      let t = T;
      const run = (hands: PilotInput): void => {
        if (playing) t += 1 / 30;
        pilot.step(hands, 1 / 30, t, playing);
      };
      for (let leg = 0; leg < 4; leg += 1) {
        const hands = { ...HANDS_OFF, gas: rng() * 2 - 0.4, steer: (rng() - 0.5) * 1.6, lift: rng() * 2 - 1 };
        for (let i = 0; i < 120; i += 1) run(hands);
      }
      let last = pilot.route.at(t);
      pilot.goHome(t, playing);
      expect(pilot.returning).toBe(true);
      let sec = 0;
      let inside = 0;
      // no leap: never faster than the fastest the vehicle goes by hand, or its timetable (trains catch up faster)
      const most = (pilot.class === 'rail' ? 110 : Math.max(75, PILOTS[kind].top * 1.8)) * metre;
      for (; !pilot.back && sec < 200; sec += 1 / 30) {
        run(HANDS_OFF);
        const now = pilot.route.at(t);
        const gone = Math.hypot(now.x - last.x, now.y - last.y, now.z - last.z);
        if (pilot.class !== 'rail') { // (a train that comes back is another one: its timetable leaps by itself)
          expect(gone, `${route.id} leaps after ${sec.toFixed(2)} s`).toBeLessThan(most / 30);
          const own = route.at(t); // (houses that touch a route are not its fault)
          if (solids.some((c) => now.y < c.top && Math.hypot(now.x - c.x, now.z - c.z) < c.r * 0.9 && Math.hypot(own.x - c.x, own.z - c.z) > c.r)) inside += 1;
        }
        last = now;
      }
      expect(sec, `${route.id} never comes back`).toBeLessThan(200);
      const [a, b] = [route.cabin!.at(t), pilot.route.cabin!.at(t)];
      expect(Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) / metre, `${route.id} is beside its route`).toBeLessThan(0.05);
      expect(a.hx * b.hx + a.hz * b.hz, `${route.id} looks elsewhere`).toBeGreaterThan(0.999);
      expect(inside, `${route.id} goes through a house`).toBeLessThan(10);
    }
  });
});

describe.each(['living-city', 'coral-bay'])('the trains of %s', (id) => {
  const { routes, ground } = place(id);
  const lines = [...new Set(routes.filter((r) => r.lap && !r.lap.swings).map((r) => r.lap!.line))];
  it.each([1, 2, 3, 4])('never pass through one another, and all find their timetable again (drive %i)', (seed) => {
    const rng = mulberry32(seed);
    const pausing = seed === 4;
    for (const line of lines) {
      const trains = routes.filter((r) => r.lap?.line === line);
      let t = T + rng() * 60;
      let late: RidePilot[] = [];
      const shared: PilotGround = { ...ground, wayOf: (r) => late.find((p) => p.base === r)?.way };
      const cars = (r: RideRoute) => { const p = r.cabin!.at(shared.wayOf!(r) ?? t); return [0, 1, 2].map((c) => ({ x: p.x - p.hx * c * r.size, z: p.z - p.hz * c * r.size, hx: p.hx, hz: p.hz })); };
      const frame = (hands: PilotInput, playing: boolean): void => { // what the host does
        if (playing) t += 1 / 30;
        for (const r of playing ? trainsToHold(routes, late, t) : []) { const held = new RidePilot(r, t, shared); held.goHome(t, true); late.push(held); }
        for (const p of late) p.step(hands, 1 / 30, t, playing);
        late = late.filter((p) => !p.back);
        const all = trains.map(cars);
        for (const a of all[0]!) for (const b of all[1]!) {
          const [dx, dz] = [b.x - a.x, b.z - a.z];
          if (Math.abs(dz * a.hx - dx * a.hz) < 0.09) expect(Math.abs(dx * a.hx + dz * a.hz), `${line} at ${t.toFixed(1)} s`).toBeGreaterThan(trains[0]!.size);
        }
      };
      const mine = new RidePilot(trains[seed % 2]!, t, shared);
      late.push(mine);
      for (let leg = 0; leg < 4; leg += 1) {
        const gas = [1, 0, -1, 0.6][Math.floor(rng() * 4)]!;
        for (let i = 0; i < 700; i += 1) frame({ ...HANDS_OFF, gas }, true);
      }
      mine.goHome(t, !pausing);
      let n = 0;
      for (; late.length > 0 && n < 30 * 150; n += 1) frame(HANDS_OFF, !pausing);
      expect(late.map((p) => p.base.id), `${line}: still late`).toEqual([]);
    }
  });
});

describe('a vehicle shut in', () => {
  it.each([['living-city', 'heli'], ['rustic-village', 'car'], ['rustic-village', 'boat'], ['lake-isle', 'car'], ['lake-isle', 'boat'], ['coral-bay', 'car']] as const)('in %s, a %s behind walls goes over them, never through', (id, kind) => {
    const { routes, ground, solids } = place(id);
    const route = routes.find((r) => r.kind === kind)!;
    const { metre } = route.cabin!;
    let all = solids;
    const pilot = new RidePilot(route, T, { ...ground, solids: () => all });
    let t = T;
    for (let i = 0; i < 240; i += 1) { t += 1 / 30; pilot.step({ ...HANDS_OFF, gas: 1, steer: 0.35 }, 1 / 30, t); }
    const { x, z } = pilot.route.cabin!.at(t);
    const spec = PILOTS[route.cabin!.kind];
    const far = (spec.wide + spec.long + 5) * metre;
    const pen = Array.from({ length: 24 }, (_, i) => ({ x: x + Math.cos((i * Math.PI) / 12) * far, z: z + Math.sin((i * Math.PI) / 12) * far, r: 1.6 * metre, top: 20 * metre }));
    all = [...solids, ...pen];
    pilot.goHome(t, true);
    let sec = 0;
    let last = pilot.route.at(t);
    for (; !pilot.back && sec < 150; sec += 1 / 30) {
      t += 1 / 30;
      pilot.step(HANDS_OFF, 1 / 30, t);
      const now = pilot.route.at(t);
      const body = pilot.route.cabin!.at(t);
      expect(pen.some((c) => body.y < c.top && Math.hypot(body.x - c.x, body.z - c.z) < c.r), `through the wall after ${sec.toFixed(1)} s`).toBe(false);
      expect(Math.hypot(now.x - last.x, now.y - last.y, now.z - last.z) / metre).toBeLessThan(3);
      last = now;
    }
    expect(sec).toBeLessThan(150);
    expect(Math.hypot(last.x - route.at(t).x, last.z - route.at(t).z)).toBeLessThan(1e-3);
  });
});

describe.each(['living-city', 'new-york-skyline', 'coral-bay'])('a car walled in under a viaduct of %s', (id) => {
  const { routes, ground, solids: houses } = place(id);
  const route = routes.find((r) => r.kind === 'car')!;
  const { metre, at } = route.cabin!;
  const p = at(T);
  const solids = houses.filter((c) => Math.hypot(c.x - p.x, c.z - p.z) > c.r); // (without the car itself)
  let all: readonly Solid[] = solids;
  const bare = pilotWorld({ kind: 'car', metre, city: ground.city, size: ground.size, metro: true, start: p, foot: 0, built: () => 1, solids: () => all });
  const { decks } = transitSolids(ground.city!, true);
  const rng = mulberry32(11);
  /** Places on the ground under a deck, away from its columns. */
  const spots = Array.from({ length: 4000 }, () => {
    const d = decks[Math.floor(rng() * decks.length)]!;
    const f = rng();
    return { x: d.ax + (d.bx - d.ax) * f, z: d.az + (d.bz - d.az) * f, low: d.low, yaw: rng() * 6 };
  }).filter(({ x, z, low }) => low > 4 * metre && low < 30 * metre && !bare.sky(x, z) && bare.free(x, p.y, z) && [0, 1, 2, 3, 4, 5].every((i) => bare.free(x + Math.cos(i) * 5 * metre, p.y, z + Math.sin(i) * 5 * metre))).slice(0, 12);

  it.each([[0.4, true], [0.4, false], [3, true], [3, false]] as const)('walls of %f times the height of the deck (the song plays: %s)', (height, playing) => {
    expect(spots.length).toBeGreaterThan(5);
    let shut = 0;
    for (const { x, z, low, yaw } of spots) {
      const pen = Array.from({ length: 24 }, (_, i) => ({ x: x + Math.cos((i * Math.PI) / 12) * 7 * metre, z: z + Math.sin((i * Math.PI) / 12) * 7 * metre, r: metre, top: low * height }));
      all = [...solids, ...pen];
      const start = { ...takeOver('car', p, metre, p, 0.25, T), x, y: bare.floor(x, z), z, yaw, speed: 0 };
      const trip = new HomeTrip({ kind: 'car', at, world: bare, level: 0 }, start, T, playing);
      let [t, sec, dark, last] = [T, 0, 0, start];
      for (let there = false; !there && sec < 120; sec += 1 / 30) {
        if (playing) t += 1 / 30;
        const { state, arrived, veil = 0 } = trip.step(1 / 30, t, playing);
        dark = Math.max(dark, veil);
        expect(pen.some((c) => state.y < c.top && Math.hypot(state.x - c.x, state.z - c.z) < c.r), 'in the wall').toBe(false);
        if (veil < 1) expect(Math.hypot(state.x - last.x, state.y - last.y, state.z - last.z) / metre, 'a leap one sees').toBeLessThan(3);
        [last, there] = [state, arrived];
      }
      expect(sec, 'never home').toBeLessThan(110);
      expect(Math.hypot(last.x - at(t).x, last.z - at(t).z)).toBeLessThan(1e-3);
      shut += dark;
    }
    all = solids;
    // out below the deck, in full view, unless something else hangs there too; with no way at all, the eyes are shut
    if (height > 1) expect(shut).toBeGreaterThan(3);
    else expect(shut).toBeLessThan(playing ? 7 : 3);
  });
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

  it('takes the controls again on the way back, and finds its route after a leap of the song or a pause', () => {
    const { routes, ground } = place('living-city');
    const route = routes.find((r) => r.kind === 'heli')!;
    const heli = new RidePilot(route, T, ground);
    for (let i = 0; i < 200; i += 1) heli.step({ ...HANDS_OFF, gas: 1, steer: 0.3, lift: 1 }, 1 / 30, T);
    heli.goHome(T, false);
    for (let i = 0; i < 30; i += 1) heli.step(HANDS_OFF, 1 / 30, T, false);
    const here = heli.route.at(T);
    heli.resume();
    expect(heli.returning).toBe(false);
    heli.step(HANDS_OFF, 1 / 30, T);
    const there = heli.route.at(T);
    expect(Math.hypot(here.x - there.x, here.z - there.z) / route.cabin!.metre).toBeLessThan(3);
    heli.goHome(T, true);
    let t = T;
    for (let i = 0; i < 6000 && !heli.back; i += 1) {
      const before = heli.route.at(t);
      const playing = i < 60 || i > 120; // paused for two seconds
      if (playing) t += 1 / 30;
      if (i === 150) t += 40; // the listener seeks
      heli.step(HANDS_OFF, 1 / 30, t, playing);
      const now = heli.route.at(t);
      expect(Math.hypot(now.x - before.x, now.y - before.y, now.z - before.z) / route.cabin!.metre, `leap at ${i}`).toBeLessThan(4);
    }
    expect(heli.back).toBe(true);
    expect(Math.hypot(heli.route.at(t).x - route.at(t).x, heli.route.at(t).z - route.at(t).z)).toBeLessThan(1e-3);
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
