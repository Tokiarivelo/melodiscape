import { describe, expect, it } from 'vitest';
import { freeWay, HEADWAY, safeRate, type RailLap } from './rail-queue';
import { trainAt, trainLap, type RailLine } from './transit';

const line: RailLine = { id: 'A', axis: 'x', at: 0, from: -11, to: 11, height: 0.3, stations: [-10, -4, 3, 10], pillars: [] };
const lap = trainLap(line, 0)!;
const plain: RailLap = { line: 'x', cycle: 100, length: 100, pos: (t) => t, points: [] };

describe('trains on one track', () => {
  it('have a place on their lap that never goes back and starts again after one cycle', () => {
    for (const index of [0, 1]) {
      const { pos, cycle, length } = trainLap(line, index)!;
      let last = pos(0);
      for (let t = 0.1; t < 2 * cycle; t += 0.1) {
        const now = pos(t);
        expect(now).toBeGreaterThanOrEqual(last - 1e-9);
        expect(now - last).toBeLessThan(0.5);
        last = now;
      }
      expect(pos(7 + cycle) - pos(7)).toBeCloseTo(length, 6);
      expect(trainAt(line, index, 7 + cycle).u).toBeCloseTo(trainAt(line, index, 7).u, 6);
    }
  });

  it('see the way that is free before and behind them, round the lap too', () => {
    expect(freeWay(plain, 10, [30, 80], 1, 1)).toBeCloseTo(20 - HEADWAY, 6);
    expect(freeWay(plain, 10, [30, 80], 1, -1)).toBeCloseTo(30 - HEADWAY, 6);
    expect(freeWay(plain, 95, [205], 1, 1)).toBeCloseTo(10 - HEADWAY, 6);
    expect(freeWay(plain, 10, [], 1, 1)).toBe(Infinity);
    expect(freeWay(plain, 10, [11], 1, 1)).toBeLessThan(0);
  });

  it('wait before the points of a terminus until the last car of the other has left them', () => {
    const [from, to] = lap.points[1]!;
    const car = 0.3;
    const before = from - 3;
    expect(freeWay(lap, before, [to - 0.1], car, 1)).toBeCloseTo(3 - (HEADWAY * car) / 2, 6);
    expect(freeWay(lap, before, [to + 2], car, 1)).toBeCloseTo(to + 2 - before - HEADWAY * car, 6);
  });

  it('slow down as the way before them gets short', () => {
    expect(safeRate(plain, 5, 10)).toBeCloseTo(8, 6);
    expect(safeRate(plain, 5, 0.5)).toBeLessThan(1);
    expect(safeRate(plain, 5, -1)).toBe(0);
    expect(safeRate(plain, 5, Infinity)).toBe(Infinity);
  });
});
