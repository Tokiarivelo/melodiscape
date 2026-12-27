import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { SHORE_FILES, shoreThingsOf } from './beach';
import { cityOf } from './city';
import { beachAt, breakwater, COAST_STEPS, coastHeight, edgeAt, offTown, shoreAt } from './coast';
import { fleetOf } from './fleet';
import { groundHeightAt } from './ground-height';
import type { WorldTemplate } from './types';

// Read, not imported: the web image's build context (infra/docker/web.Dockerfile) holds no apps/api, and `next build`
// type-checks the tests too, so an import of the template broke the PICO bundle build of v1.6.0.
const template = JSON.parse(readFileSync('../api/music_world/templates/infrastructure/featured/coral-bay.json', 'utf8')) as WorldTemplate;
const SEEDS = [1, 7, 42];
const TAU = Math.PI * 2;

describe('the island (plan coast)', () => {
  it.each(SEEDS)('runs town, road, beach, sea outward at every angle (seed %i)', (seed) => {
    const coast = cityOf(template, seed)!.coast!;
    for (let i = 0; i < COAST_STEPS; i += 1) {
      const a = (i / COAST_STEPS) * TAU;
      expect(edgeAt(coast, a)).toBeLessThan(beachAt(coast, a));
      expect(beachAt(coast, a)).toBeLessThan(shoreAt(coast, a));
    }
    expect(coast.outer / coast.inner).toBeGreaterThan(1.4); // no disc
    expect(cityOf(template, seed)!.coast!.shore).toEqual(coast.shore);
  });

  it.each(SEEDS)('goes down from the promenade to under the water without a step (seed %i)', (seed) => {
    const coast = cityOf(template, seed)!.coast!;
    for (let a = 0; a < TAU; a += 0.21) {
      let last = 0;
      for (let r = beachAt(coast, a) - 0.2; r < shoreAt(coast, a) + 6; r += 0.02) {
        const y = coastHeight(coast, Math.cos(a) * r, Math.sin(a) * r);
        expect(y).toBeLessThanOrEqual(last + 1e-6);
        expect(last - y).toBeLessThan(0.06 * coast.scale); // the quay is a wall as high as the sea is low
        last = y;
      }
      expect(last).toBeLessThan(coast.sea);
    }
  });

  it.each(SEEDS)('keeps every lot and every street on dry land (seed %i)', (seed) => {
    const city = cityOf(template, seed)!;
    expect(city.lots.length).toBeGreaterThan(200);
    for (const lot of city.lots) expect(offTown(city.coast!, lot.x, lot.z)).toBe(false);
  });

  it.each(SEEDS)('furnishes the sand, not the road and not the quay (seed %i)', (seed) => {
    const city = cityOf(template, seed)!;
    const coast = city.coast!;
    const things = shoreThingsOf(city, seed);
    expect(new Set(things.map((t) => t.file)).size).toBe(SHORE_FILES.length);
    for (const t of things) {
      const a = Math.atan2(t.z, t.x);
      const r = Math.hypot(t.x, t.z);
      expect(r).toBeGreaterThan(beachAt(coast, a) - 0.13 * coast.scale);
      if (t.file.startsWith('beach')) expect(r).toBeLessThan(shoreAt(coast, a));
      if (t.file === 'beach_huts' || t.file === 'beach_bar') expect(r - beachAt(coast, a)).toBeGreaterThan(0.1 * coast.scale);
    }
    expect(shoreThingsOf(city, seed)).toEqual(things);
  });

  it.each(SEEDS)('leaves the boats in the water at any time (seed %i)', (seed) => {
    const city = cityOf(template, seed)!;
    const coast = city.coast!;
    const { boats, moorings } = fleetOf(city, template, seed);
    expect(boats.length).toBeGreaterThan(15);
    expect(moorings.some((m) => m.file === 'sea_lighthouse')).toBe(true);
    for (const boat of boats) {
      for (const t of [0, 31, 240, 1000]) {
        const p = boat.at(t);
        expect(Math.hypot(p.x, p.z)).toBeGreaterThan(shoreAt(coast, Math.atan2(p.z, p.x)) + 0.3 * coast.scale);
      }
    }
  });

  it('has a mouth between its breakwaters, and a walker who wades no deeper than the waist', () => {
    const city = cityOf(template, 1)!;
    const coast = city.coast!;
    const [a, b] = ([-1, 1] as const).map((side) => breakwater(coast, side).at(-1)!);
    expect(Math.hypot(a![0] - b![0], a![1] - b![1])).toBeGreaterThan(0.6 * coast.scale);
    const angle = coast.bays[0]!;
    const far = shoreAt(coast, angle) + 4;
    const y = groundHeightAt(city, Math.cos(angle) * far, Math.sin(angle) * far);
    expect(y).toBeLessThan(coast.sea);
    expect(y).toBeGreaterThan(coast.sea - 0.2 * coast.scale);
  });
});
