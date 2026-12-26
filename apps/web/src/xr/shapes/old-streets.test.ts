import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { cityOf, oldStreets } from '@/engine/city';
import type { WorldTemplate } from '@/engine/types';
import { buildCityGeometry } from './city-geometry';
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
});
