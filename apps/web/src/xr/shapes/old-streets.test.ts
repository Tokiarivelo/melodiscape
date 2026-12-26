import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { Color } from 'three';
import { cityOf, oldStreets, wildParks } from '@/engine/city';
import type { WorldTemplate } from '@/engine/types';
import { DAY_TONE, WILD_PARK, buildCityGeometry } from './city-geometry';
import { buildTerritory } from './territory-geometry';

const template = (id: string): WorldTemplate => JSON.parse(readFileSync(`../api/music_world/templates/infrastructure/featured/${id}.json`, 'utf8')) as WorldTemplate;

describe('old streets', () => {
  it('belong to villages and the fairy realm, never to a modern city', () => {
    for (const id of ['enchanted-realm', 'rustic-village', 'haunted-hollow', 'hill-citadel']) expect(oldStreets(template(id)), id).toBe(true);
    for (const id of ['living-city', 'coral-bay', 'new-york-skyline']) expect(oldStreets(template(id)), id).toBe(false);
  });

  it('are laid with setts: no painted line and no zebra', () => {
    const city = cityOf(template('rustic-village'), 1);
    const painted = (old: boolean): number => {
      const at = buildCityGeometry(city, undefined, [], [], true, old).getAttribute('position')!;
      let n = 0;
      for (let i = 0; i < at.count; i += 1) if (Math.abs(at.getY(i) - 0.0115) < 1e-6) n += 1; // the height of the road paint
      return n;
    };
    expect(painted(false)).toBeGreaterThan(1000);
    expect(painted(true)).toBe(0);
  });

  it('go on out of the town as earth roads, without plaques or tall signs', () => {
    const city = cityOf(template('rustic-village'), 1);
    const look = { terrain: '#7c9a5a', background: '#a8c8e8' };
    expect(buildTerritory(city, 1, look, true).signs.length).toBeGreaterThan(0);
    expect(buildTerritory(city, 1, { ...look, old: true }, true).signs).toEqual([]);
  });

  it('leave the parks of a haunted town to dry grass, the others keep their lawn', () => {
    expect(wildParks(template('haunted-hollow'))).toBe(true);
    for (const id of ['rustic-village', 'enchanted-realm', 'living-city']) expect(wildParks(template(id)), id).toBe(false);
    const city = cityOf(template('haunted-hollow'), 1);
    const count = (park: Color | undefined, seen: Color): number => {
      const c = buildCityGeometry(city, { ...DAY_TONE, ...(park && { park }) }, [], [], true, true).getAttribute('color')!;
      let n = 0;
      for (let i = 0; i < c.count; i += 1) if (Math.abs(c.getX(i) - seen.r) + Math.abs(c.getY(i) - seen.g) + Math.abs(c.getZ(i) - seen.b) < 1e-4) n += 1;
      return n;
    };
    const lawn = new Color('#4f9d3f');
    expect(count(undefined, lawn)).toBeGreaterThan(0);
    expect(count(WILD_PARK, lawn)).toBe(0);
    expect(count(WILD_PARK, WILD_PARK)).toBe(count(undefined, lawn));
    expect(WILD_PARK.g / WILD_PARK.r).toBeGreaterThan(1.22); // still grass for `ground-glsl.ts`
  });
});
