import { Color, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { makeTemplate } from '@/engine/__fixtures__/templates';
import { RANGE_GRID, rangeGeometry, rangeHeight } from '../shapes/great-range';
import { GROUND_LIGHT, syncGroundLight } from '../shapes/open-ground';
import { AIR, cloudPair, film, setAir, underOpenSky } from './air';

const up = (deg: number) => new Vector3(0, Math.sin((deg * Math.PI) / 180), -Math.cos((deg * Math.PI) / 180));
const light = (c: Color) => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;

describe('air', () => {
  it('covers land worlds only', () => {
    const t = makeTemplate();
    expect(underOpenSky({ ...t, fx: { ...t.fx, environment: 'underwater' } } as typeof t)).toBe(false);
    expect(underOpenSky({ ...t, fx: { ...t.fx, environment: 'land', material: 'polished' } } as typeof t)).toBe(true);
    expect(underOpenSky({ ...t, id: 'neon-nocturne', fx: { ...t.fx, material: 'polished' } } as typeof t)).toBe(false);
  });

  it('is blue at noon, warm on the side of the evening sun, dark at night', () => {
    setAir('day', up(40), 0.2, 0, 0, 0);
    expect(AIR.zenith.value.b).toBeGreaterThan(AIR.zenith.value.r * 4);
    const noon = light(AIR.haze);
    setAir('sunset', up(6), 0.2, 0, 0, 0);
    expect(AIR.glow.value.r).toBeGreaterThan(AIR.glow.value.b * 4);
    expect(AIR.sun.r).toBeGreaterThan(AIR.sun.b * 2);
    setAir('night', up(35), 0.2, 0, 0, 0);
    expect(light(AIR.haze)).toBeLessThan(noon * 0.12);
    expect(AIR.stars.value).toBeGreaterThan(0.9);
  });

  it('loses its sun and its colours in a storm', () => {
    setAir('day', up(40), 0.2, 0, 0, 0);
    const [power, blue] = [AIR.sunPower, AIR.zenith.value.b / AIR.zenith.value.r];
    setAir('day', up(40), 1, 1, 0, 0);
    expect(AIR.sunPower).toBeLessThan(power * 0.4);
    expect(AIR.zenith.value.b / AIR.zenith.value.r).toBeLessThan(blue * 0.5);
    expect(AIR.shown.value).toBeLessThan(0.1);
  });

  it('goes from one picture of clouds to the next without a jump', () => {
    expect(cloudPair(0, 'day')).toEqual({ a: 'fair-high', b: 'broken-high', mix: 0 });
    expect(cloudPair(0.5999, 'sunset').mix).toBeCloseTo(1, 3);
    expect(cloudPair(0.6, 'sunset')).toMatchObject({ a: 'broken-low', mix: 0 });
    expect(cloudPair(1, 'night')).toMatchObject({ b: 'heavy', mix: 1 });
  });

  it('develops a colour without ever burning it', () => {
    expect(film(new Color(9, 9, 9)).r).toBeLessThanOrEqual(1);
    expect(film(new Color(0.3, 0.3, 0.3)).g).toBeCloseTo(0.3);
  });

  it('lights the ground as the hour does, and leaves the other worlds alone', () => {
    setAir('day', up(45), 0.1, 0, 0, 0);
    syncGroundLight(true);
    const noon = light(GROUND_LIGHT.value);
    expect(noon).toBeGreaterThan(0.9);
    expect(noon).toBeLessThan(2);
    setAir('night', up(35), 0.1, 0, 0, 0);
    syncGroundLight(true);
    expect(light(GROUND_LIGHT.value)).toBeLessThan(noon * 0.3);
    syncGroundLight(false);
    expect(GROUND_LIGHT.value.r).toBe(1);
  });
});

describe('great range', () => {
  const look = { height: 34, sharp: 0.85, inner: 56, outer: 194 };
  it('is flat at its foot, high behind, the same for the same seed', () => {
    expect(rangeHeight(50, 0, look, 3)).toBe(0);
    let top = 0;
    for (let a = 0; a < 6.28; a += 0.05) top = Math.max(top, rangeHeight(150 * Math.cos(a), 150 * Math.sin(a), look, 3));
    expect(top).toBeGreaterThan(look.height * 0.35);
    expect(top).toBeLessThan(look.height * 1.6);
    expect(rangeHeight(120, 40, look, 3)).toBe(rangeHeight(120, 40, look, 3));
  });

  it('has no needles: rock falls until it holds', () => {
    const g = rangeGeometry(3, look, true);
    const n = g.getAttribute('normal');
    for (let i = 0; i < n.count; i += 1) expect(n.getY(i)).toBeGreaterThan(0.35);
    expect(g.index!.count / 3).toBe(RANGE_GRID.low[0] * RANGE_GRID.low[1] * 2);
  });
});
