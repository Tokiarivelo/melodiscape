import fc from 'fast-check';
import { PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { CORNER, GRADES, sunOnScreen } from './lens';

const camera = new PerspectiveCamera(60, 16 / 9, 0.1, 1000);
camera.updateMatrixWorld();

describe('sunOnScreen', () => {
  it('is in the middle when looked at, and counts for nothing behind the back', () => {
    const at = sunOnScreen(new Vector3(0, 0, -1), camera);
    expect(at.x).toBeCloseTo(0.5);
    expect(at.y).toBeCloseTo(0.5);
    expect(at.strength).toBe(1);
    expect(sunOnScreen(new Vector3(0, 0, 1), camera).strength).toBe(0);
  });
  it('fades out of the frame without a step, and is always finite', () => {
    let last = 1;
    for (let a = 0; a < Math.PI; a += 0.01) {
      const { strength } = sunOnScreen(new Vector3(Math.sin(a), 0, -Math.cos(a)), camera);
      expect(strength).toBeLessThanOrEqual(last + 1e-9);
      expect(last - strength).toBeLessThan(0.08);
      last = strength;
    }
    fc.assert(
      fc.property(fc.double({ min: -1, max: 1, noNaN: true }), fc.double({ min: -1, max: 1, noNaN: true }), fc.double({ min: -1, max: 1, noNaN: true }), (x, y, z) => {
        fc.pre(Math.hypot(x, y, z) > 0.01);
        for (const v of Object.values(sunOnScreen(new Vector3(x, y, z).normalize(), camera))) expect(Number.isFinite(v)).toBe(true);
      }),
    );
  });
});

describe('the grade of the hour', () => {
  it('stays gentle: no colour is lost, no corner is black, no shaft at night', () => {
    for (const g of Object.values(GRADES)) {
      expect(g.curve).toBeLessThanOrEqual(0.4);
      expect(g.colour).toBeLessThanOrEqual(1.15);
      for (const v of g.dark) expect(Math.abs(v)).toBeLessThan(0.02);
      for (const v of g.bright) expect(Math.abs(v - 1)).toBeLessThan(0.08);
    }
    expect(GRADES.night.shafts).toBe(0);
    expect(CORNER).toBeLessThan(0.25);
  });
});
