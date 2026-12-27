import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { buildCity, cityOf } from './city';
import { coastCable, underCable } from './coast-cable';
import { fleetOf } from './fleet';
import { STANCE } from './propellers';
import { islandGround } from './relief';
import { rideRoutes } from './ride';
import { cabinPoint, CRAFT_CABINS, FLYER_KINDS, RIDE_EYES, type CabinKind } from './ride-seats';
import { RIDE_SHOTS, rideCuts, rideShotAt } from './ride-shots';
import { cabinAt, cablePoint } from './transit';
import type { WorldTemplate } from './types';
import { TEST_CITY } from '@/templates/default/test-city';

const island = buildCity(1, 84, false, 4, false, 'city', undefined, undefined, undefined, 'coast');

describe('rides of the fleet', () => {
  const city = cityOf(TEST_CITY, 1);
  const fleet = fleetOf(city, TEST_CITY, 1);
  const routes = rideRoutes(city, true, null, [...fleet.aircraft, ...fleet.boats]);

  it('a city offers its balloon, helicopter and light plane, each once per craft', () => {
    const ids = routes.map((r) => r.id);
    expect(ids).toEqual(expect.arrayContaining(['balloon', 'heli', 'plane']));
    expect(new Set(ids).size).toBe(ids.length);
  });

  it('every aircraft of every town can be boarded, whatever the seed deals', () => {
    const seen = new Set<string>();
    for (const id of ['living-city', 'rustic-village']) {
      const template = JSON.parse(readFileSync(`../api/music_world/templates/infrastructure/featured/${id}.json`, 'utf8')) as WorldTemplate;
      const town = cityOf(template, 1);
      for (let seed = 1; seed <= 12; seed += 1) {
        const { aircraft } = fleetOf(town, template, seed);
        const offered = rideRoutes(town, false, null, aircraft);
        for (const craft of aircraft) {
          const seat = CRAFT_CABINS[craft.file];
          expect(seat, craft.file).toBeDefined();
          const route = offered.find((r) => r.id === seat!.cabin);
          expect(route, craft.file).toBeDefined();
          expect(route!.sound).toBe('air');
          seen.add(seat!.cabin);
        }
      }
    }
    expect([...seen]).toEqual(expect.arrayContaining([...FLYER_KINDS]));
  });

  it('a tail-wheel plane, nose up in its file, flies level', () => {
    const template = JSON.parse(readFileSync('../api/music_world/templates/infrastructure/featured/rustic-village.json', 'utf8')) as WorldTemplate;
    const plane = fleetOf(cityOf(template, 1), template, 1).aircraft.find((c) => c.file === 'plane_biplane')!;
    expect(plane.at(3).pitch).toBeCloseTo(-STANCE.plane_biplane!, 9);
  });

  it('the seat is where the cabin puts the eye of the traveller, at every time', () => {
    for (const route of routes) {
      const cabin = route.cabin;
      if (!cabin) continue;
      for (const t of [0, 13.7, 61]) {
        const seat = route.at(t);
        const eye = cabinPoint(cabin.at(t), RIDE_EYES[cabin.kind], cabin.metre);
        expect(Math.hypot(seat.x - eye.x, seat.y - eye.y, seat.z - eye.z)).toBeLessThan(0.02 * cabin.metre);
      }
    }
  });

  it('a lean turns the cabin about the eye, which stays in its place', () => {
    const place = { x: 1, y: 2, z: 3, hx: 0.6, hz: 0.8, moving: true };
    const about = RIDE_EYES.plane;
    const lean = { pitch: 0.2, roll: 0.3, about };
    expect(cabinPoint(place, about, 0.04, lean)).toEqual(cabinPoint(place, about, 0.04));
    const right = [about[0], about[1], about[2] + 1] as const;
    expect(cabinPoint(place, right, 0.04, lean).y).toBeLessThan(cabinPoint(place, right, 0.04).y); // leaning right: the right goes down
  });
});

describe('film of a ride', () => {
  const beats = Array.from({ length: 200 }, (_, i) => i / 2);

  it('cuts on the beats, never faster than five seconds', () => {
    const cuts = rideCuts(beats);
    expect(cuts.length).toBeGreaterThan(5);
    cuts.slice(1).forEach((c, i) => {
      expect(beats).toContain(c);
      expect(c - cuts[i]!).toBeGreaterThanOrEqual(5);
    });
  });

  it('starts in the seat or near it, shows inside and outside, and is pure in the time', () => {
    for (const kind of Object.keys(RIDE_SHOTS) as CabinKind[]) {
      const seen = new Set<boolean>();
      for (let t = 0; t < 180; t += 1) {
        const frame = rideShotAt(kind, beats, t);
        expect(rideShotAt(kind, beats, t)).toEqual(frame);
        expect(t).toBeGreaterThanOrEqual(frame.from);
        expect(t).toBeLessThan(frame.to);
        expect([...frame.eye, ...frame.at].every(Number.isFinite)).toBe(true);
        seen.add(frame.shot.inside);
      }
      expect(seen.size).toBe(2);
    }
  });

  it('goes back to a seat when a house hides the vehicle from outside', () => {
    for (let t = 0; t < 180; t += 3) expect(rideShotAt('car', beats, t, () => false).shot.inside).toBe(true);
  });
});

describe('cable car of an island', () => {
  const coast = island.coast!;
  const car = coastCable(coast);

  it('climbs from the coast road to the top of the mountain, above the ground all the way', () => {
    const ground = islandGround(coast);
    expect(car.pylons.length).toBeGreaterThan(2);
    expect(car.tops!.at(-1)!).toBeGreaterThan(coast.peaks[0]!.h * 0.5);
    for (let s = 0.6; s < car.length - 0.6; s += 0.05) {
      const p = cablePoint(car, s);
      expect(p.y - ground(p.x, p.z)).toBeGreaterThan(0.16 * coast.scale); // a cabin hangs 0.15 under its rope
    }
  });

  it('its cabins do not jump, and no tree of the wood stands in their way', () => {
    let prev = cabinAt(car, 0, 0);
    for (let t = 0.1; t < 90; t += 0.1) {
      const p = cabinAt(car, 0, t);
      expect(Math.hypot(p.x - prev.x, p.y - prev.y, p.z - prev.z)).toBeLessThan(0.12);
      prev = p;
    }
    const middle = cablePoint(car, car.length / 2);
    expect(underCable(coast, middle.x, middle.y - 0.1, middle.z, 0.4)).toBe(true);
    expect(underCable(coast, middle.x + 5, 0, middle.z + 5, 0.4)).toBe(false);
  });
});
