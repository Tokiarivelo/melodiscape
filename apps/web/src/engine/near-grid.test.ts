import { describe, expect, it } from 'vitest';
import { nearGrid } from './near-grid';
import { mulberry32 } from './prng';

describe('nearGrid', () => {
  it('answers as a look at every thing does, small and large ones, on both sides of the middle', () => {
    const rng = mulberry32(4);
    const things = Array.from({ length: 300 }, () => ({ x: (rng() - 0.5) * 200, z: (rng() - 0.5) * 200, r: rng() ** 4 * 30 + 0.2 }));
    const grid = nearGrid(things, (c) => [c.x - c.r, c.z - c.r, c.x + c.r, c.z + c.r], 9);
    let met = 0;
    for (let n = 0; n < 2000; n += 1) {
      const [x, z, reach] = [(rng() - 0.5) * 240, (rng() - 0.5) * 240, rng() * 6];
      const hit = (c: { x: number; z: number; r: number }): boolean => Math.hypot(c.x - x, c.z - z) < c.r + reach;
      expect(grid.some(x, z, reach, hit)).toBe(things.some(hit));
      if (things.some(hit)) met += 1;
    }
    expect(met).toBeGreaterThan(200);
    expect(met).toBeLessThan(1900);
  });
});
