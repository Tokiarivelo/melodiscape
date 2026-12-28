import { describe, expect, it } from 'vitest';
import { drawSoil } from './soil-texture';

describe('the tile of the ground', () => {
  const size = 128;
  const data = drawSoil(size);
  const at = (x: number, y: number, c: number): number => data[(((y + size) % size) * size + ((x + size) % size)) * 4 + c]!;

  it('keeps the colour of the ground from afar: each matter has a mean of one half', () => {
    for (let c = 0; c < 4; c += 1) {
      let sum = 0;
      for (let i = c; i < data.length; i += 4) sum += data[i]!;
      expect(sum / (size * size) / 255).toBeCloseTo(0.5, 1);
    }
  });

  it('is crisp, and joins at its edges', () => {
    for (let c = 0; c < 4; c += 1) {
      let [inside, across] = [0, 0];
      for (let i = 0; i < size; i += 1) {
        inside += Math.abs(at(64, i, c) - at(63, i, c));
        across += Math.abs(at(0, i, c) - at(-1, i, c));
      }
      expect(inside / size).toBeGreaterThan(3);
      expect(across).toBeLessThan(inside * 1.6);
    }
  });

  it('is the same at every visit', () => expect(drawSoil(32)).toEqual(drawSoil(32)));
});
