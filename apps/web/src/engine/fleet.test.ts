import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { cityOf, riverLevel } from './city';
import { FLEET_METRE, fleetOf, fleetThemeOf, reachesOf, serviceAt } from './fleet';
import { streetTrafficOf } from './traffic';
import type { WorldTemplate } from './types';

const world = (id: string): WorldTemplate => JSON.parse(readFileSync(join(__dirname, `../../../api/music_world/templates/infrastructure/featured/${id}.json`), 'utf8')) as WorldTemplate;
const SEEDS = [1, 7, 42];

describe('fleet of a town', () => {
  it.each(['living-city', 'new-york-skyline', 'lake-isle', 'meadow-hamlet', 'star-bastion'])('%s: boats stay on the water, clear of the bridges and of each other', (id) => {
    const template = world(id);
    for (const seed of SEEDS) {
      const city = cityOf(template, seed);
      const { boats } = fleetOf(city, template, seed);
      expect(boats.length).toBeGreaterThan(2);
      for (let t = 0; t < 200; t += 7.3) {
        const at = boats.map((b) => b.at(t));
        for (const p of at) {
          expect(riverLevel(city.river!, p.x, p.z)).toBeLessThan(0.75);
          for (const b of city.bridges.filter((q) => !q.closed)) {
            const [along, across] = b.axis === 'x' ? [p.x, p.z - b.at] : [p.z, p.x - b.at];
            if (along > b.from && along < b.to) expect(Math.abs(across)).toBeGreaterThan(city.streetHalf);
          }
        }
        at.forEach((p, i) => at.slice(i + 1).forEach((q) => expect(Math.hypot(p.x - q.x, p.z - q.z)).toBeGreaterThan(0.3)));
      }
    }
  });

  it('is a pure function of time, and boats point where they go', () => {
    const template = world('living-city');
    const a = fleetOf(cityOf(template, 3), template, 3);
    const b = fleetOf(cityOf(template, 3), template, 3);
    a.boats.forEach((boat, i) => {
      expect(boat.at(41.5)).toEqual(b.boats[i]!.at(41.5));
      const p = boat.at(20);
      const q = boat.at(20.05);
      expect(Math.cos(Math.atan2(q.z - p.z, q.x - p.x) - p.yaw)).toBeGreaterThan(0.6);
    });
  });

  it('gives each world craft of its time', () => {
    expect(fleetThemeOf(world('living-city'))).toBe('city');
    expect(fleetThemeOf(world('haunted-hollow'))).toBe('none');
    expect(fleetThemeOf(world('star-bastion'))).toBe('old');
    const old = world('star-bastion');
    const files = fleetOf(cityOf(old, 1), old, 1);
    expect([...files.boats, ...files.aircraft].every((c) => ['boat_sail', 'boat_fishing', 'balloon_hot'].includes(c.file))).toBe(true);
    const none = world('haunted-hollow');
    expect(fleetOf(cityOf(none, 1), none, 1)).toEqual({ boats: [], moorings: [], aircraft: [] });
    expect(reachesOf(cityOf(world('living-city'), 1)).length).toBe(4);
  });

  it('shows other airships and planes from song to song, none twice in one sky', () => {
    const city = world('living-city');
    const seen = new Set<string>();
    for (let seed = 0; seed < 24; seed += 1) {
      const files = fleetOf(cityOf(city, seed), city, seed).aircraft.map((c) => c.file);
      const airships = files.filter((f) => f.startsWith('airship'));
      expect(new Set(airships).size).toBe(2);
      expect(files.filter((f) => f === 'plane_propliner' || f === 'plane_cargo')).toHaveLength(1);
      for (const f of ['plane_jet', 'plane_light', 'heli_city', 'balloon_hot']) expect(files).toContain(f); // one still boards the last three
      files.forEach((f) => seen.add(f));
    }
    for (const f of ['airship', 'airship_giant', 'airship_blimp', 'airship_cargo', 'plane_propliner', 'plane_cargo']) expect(seen).toContain(f);
    const country = world('rustic-village');
    const files = fleetOf(cityOf(country, 1), country, 1).aircraft.map((c) => c.file);
    for (const f of ['plane_biplane', 'plane_glider', 'plane_sea', 'plane_light']) expect(files).toContain(f);
  });

  it('service vehicles drive in a modern city only, and never touch the one ahead', () => {
    const plan = (id: string) => ({ seed: 5, template: world(id), durationSec: 60 });
    expect(streetTrafficOf(plan('rustic-village')).caps.service).toBe(0);
    const traffic = streetTrafficOf(plan('living-city'));
    expect(traffic.caps.service).toBeGreaterThan(6);
    for (let t = 40; t < 60; t += 1.7) {
      const all = Array.from({ length: traffic.caps.service }, (_, i) => ({ p: traffic.poseAt('service', i, t), long: serviceAt(i).length * FLEET_METRE })).filter((v) => v.p);
      all.forEach((a, i) => all.slice(i + 1).forEach((b) => {
        const same = Math.cos(a.p!.yaw - b.p!.yaw) > 0.99;
        const across = Math.abs(-(b.p!.x - a.p!.x) * Math.sin(a.p!.yaw) + (b.p!.z - a.p!.z) * Math.cos(a.p!.yaw));
        if (same && across < 0.03) expect(Math.hypot(a.p!.x - b.p!.x, a.p!.z - b.p!.z)).toBeGreaterThan(((a.long + b.long) / 2) * 0.9);
      }));
    }
  });
});
