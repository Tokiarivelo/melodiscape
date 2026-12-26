import { describe, expect, it } from 'vitest';
import { buildCity } from '@/engine/city';
import { buildTerritory, exitsOf, isDesertLook, MOUNTAIN_GRID } from './territory-geometry';

const city = buildCity(7, 42);
const look = { terrain: '#3f7d3a', background: '#0b1a12' };

describe('territory', () => {
  it('is deterministic and finite', () => {
    const a = buildTerritory(city, 7, look);
    const b = buildTerritory(city, 7, look);
    expect(Array.from(a.geometry.getAttribute('position').array)).toEqual(Array.from(b.geometry.getAttribute('position').array));
    expect(a.geometry.getAttribute('position').array.every(Number.isFinite)).toBe(true);
    expect(a.outer).toBeGreaterThan(city.half);
  });

  it('draws lighter mountains at the low tier, same ring, signs and outer edge', () => {
    const full = buildTerritory(city, 7, look);
    const low = buildTerritory(city, 7, look, true);
    const tris = (t: typeof full) => t.mountains.index!.count / 3;
    expect(MOUNTAIN_GRID.low).toBeLessThan(MOUNTAIN_GRID.full);
    expect(tris(low)).toBeLessThan(tris(full) * 0.6);
    expect(low.outer).toBe(full.outer);
    expect(low.signs).toEqual(full.signs);
    expect(low.forest.length).toBeLessThan(full.forest.length / 3);
  });

  it('grows its woods below the bare tops, on the ground of the mountain', () => {
    const t = buildTerritory(city, 7, look);
    const top = t.mountains.boundingBox!.max.y;
    expect(t.forest.length).toBeGreaterThan(500);
    for (const tree of t.forest) {
      expect(tree.y).toBeGreaterThan(-0.04);
      expect(tree.y).toBeLessThan(top * 0.95);
    }
    expect(buildTerritory(city, 7, { terrain: '#d9a441', background: '#201408' }).forest).toEqual([]); // no wood on the dunes
  });

  it('lets the main streets leave the town both ways, with a gate sign each way', () => {
    const exits = exitsOf(city);
    expect(exits.length).toBeGreaterThanOrEqual(8);
    const t = buildTerritory(city, 7, look);
    expect(t.signs.filter((s) => s.text === 'SAFE TRAVELS').length).toBe(4);
    expect(t.signs.filter((s) => s.text === 'WELCOME').length).toBe(4);
  });

  it('tells a dry palette from a green one', () => {
    expect(isDesertLook('#d9a441')).toBe(true);
    expect(isDesertLook('#3f7d3a')).toBe(false);
  });
});
