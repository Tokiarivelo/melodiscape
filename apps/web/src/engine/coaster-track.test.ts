import { describe, expect, it } from 'vitest';
import { COASTER_CARS, COASTER_CAR_STEP, COASTER_LENGTH, COASTER_RIDE, coasterCar } from './coaster-track';

describe('the train of the roller coaster', () => {
  it('goes round a closed line and comes back where it was', () => {
    expect(COASTER_LENGTH).toBeGreaterThan(200);
    const a = coasterCar(3, 0);
    const b = coasterCar(3 + COASTER_RIDE, 0);
    expect(Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z)).toBeLessThan(1e-6);
  });

  it('never jumps, never leaves its pad, never goes faster than a family coaster', () => {
    let last = coasterCar(0, 0);
    for (let t = 0.05; t < COASTER_RIDE; t += 0.05) {
      const c = coasterCar(t, 0);
      expect(Math.hypot(c.x - last.x, c.y - last.y, c.z - last.z) / 0.05).toBeLessThan(19);
      expect(Math.abs(c.x)).toBeLessThan(31);
      expect(Math.abs(c.y)).toBeLessThan(18);
      expect(c.z).toBeGreaterThan(1.8);
      expect(Math.abs(c.roll)).toBeLessThan(1.4);
      last = c;
    }
  });

  it('keeps its cars one behind the other', () => {
    for (let t = 0; t < COASTER_RIDE; t += 1.7)
      for (let car = 1; car < COASTER_CARS; car += 1) {
        const [a, b] = [coasterCar(t, car - 1), coasterCar(t, car)];
        const gap = Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
        expect(gap).toBeGreaterThan(COASTER_CAR_STEP * 0.93);
        expect(gap).toBeLessThan(COASTER_CAR_STEP * 1.01);
      }
  });

  it('points its nose where it goes', () => {
    const [a, b] = [coasterCar(20, 0), coasterCar(20.1, 0)];
    expect(Math.cos(Math.atan2(b.y - a.y, b.x - a.x) - a.yaw)).toBeGreaterThan(0.98);
  });
});
