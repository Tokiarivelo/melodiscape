import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cityOf, townPool } from './city';
import { buildSpawnPlan } from './spawn-plan';
import { dealHouses, HOUSE_NEVER_WITHIN, houseScale, TOWN_HOUSES, TOWN_MAX_FOOTPRINT, TOWN_METRE } from './town';
import { DEMO_ANALYSIS } from './__fixtures__/demo-analysis';
import type { WorldTemplate } from './types';

const MANOR = 'recipe:haunted_manor';
const HOLLOW = JSON.parse(readFileSync('../api/music_world/templates/infrastructure/featured/haunted-hollow.json', 'utf8')) as WorldTemplate;
const houses = TOWN_HOUSES[MANOR]!;

describe('the houses of a haunted town', () => {
  it.each([1, 2, 7, 42, 99])('no two neighbours are twins and the manor is rare (seed %i)', (seed) => {
    const lots = townPool(cityOf(HOLLOW, seed), 'building');
    const deal = dealHouses(MANOR, lots)!;
    let nearest = Infinity;
    for (let i = 0; i < lots.length; i += 1)
      for (let j = i + 1; j < lots.length; j += 1) if (deal[i] === deal[j]) nearest = Math.min(nearest, Math.hypot(lots[i]!.x - lots[j]!.x, lots[i]!.z - lots[j]!.z));
    const count = houses.map((_, v) => deal.filter((d) => d === v).length);
    expect(lots.length).toBeGreaterThan(100);
    expect(nearest * 25).toBeGreaterThan(30); // metres
    expect(count[0]).toBeGreaterThan(0);
    expect(count[0]).toBeLessThanOrEqual(2);
    expect(Math.min(...count)).toBeGreaterThan(0); // every type is met
    expect(Math.max(...count)).toBeLessThan(lots.length * 0.27); // and none is everywhere
  });

  it.each([1, 7])('every house of the town looks at a street (seed %i)', (seed) => {
    const front = [[-1, 0], [1, 0], [0, -1], [0, 1]] as const; // the side of the plot on the street
    for (const lot of cityOf(HOLLOW, seed).lots) {
      const [gx, gz] = front[lot.gate!];
      expect(Math.sin(lot.yaw) * gx + Math.cos(lot.yaw) * gz).toBeGreaterThan(0.95);
    }
  });

  it('deals the same town again for the same lots, and one house of a kind to a hamlet', () => {
    const lots = Array.from({ length: 6 }, (_, i) => ({ x: i * 0.8, z: 0 }));
    expect([...dealHouses(MANOR, lots)!]).toEqual([...dealHouses(MANOR, lots.map((l) => ({ ...l })))!]);
    for (let i = 1; i < lots.length; i += 1) expect(dealHouses(MANOR, lots)![i]).not.toBe(dealHouses(MANOR, lots)![i - 1]);
    expect(dealHouses(MANOR, [])).toHaveLength(0);
    expect(dealHouses('recipe:village_cottage', lots)).toBeNull();
  });

  it('fits every house on its lot at its real size', () => {
    for (const h of houses) {
      expect(houseScale(h) * TOWN_MAX_FOOTPRINT.building).toBeCloseTo(h.side * TOWN_METRE, 6);
      expect(h.side * TOWN_METRE, h.file).toBeLessThanOrEqual(0.81); // a lot is 0.8 wide
    }
    expect(HOUSE_NEVER_WITHIN * 25).toBeCloseTo(45);
  });

  it('gives the record of a note the house of its lot', () => {
    const plan = buildSpawnPlan(DEMO_ANALYSIS, HOLLOW, 7);
    const lots = townPool(cityOf(HOLLOW, 7), 'building');
    const built = plan.records.filter((r) => r.kind === MANOR);
    for (const r of built) expect(r.variant).toBe(dealHouses(MANOR, lots)![r.siteFrom]);
  });
});
