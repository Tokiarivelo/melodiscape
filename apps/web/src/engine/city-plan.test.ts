import { describe, expect, it } from 'vitest';
import { BUILDING_TYPES, variantOfModel, type BuildingType } from './building-types';
import { boxGap, Dealer, halfSizes, METRES, NEVER_WITHIN, quarterOf, unevenLines } from './city-plan';
import { mulberry32 } from './prng';

const small = (model: string, more: Partial<BuildingType> = {}): BuildingType => ({ model, w: 12, d: 10, h: 9, in: { oldtown: 1 }, ...more });

describe('building types', () => {
  it('names every model once, at a believable size, in at least one quarter', () => {
    expect(new Set(BUILDING_TYPES.map((t) => t.model)).size).toBe(BUILDING_TYPES.length);
    for (const t of BUILDING_TYPES) {
      expect(Math.min(t.w, t.d, t.h), t.model).toBeGreaterThan(5);
      expect(Math.max(t.w, t.d), t.model).toBeLessThan(90);
      expect(Object.keys(t.in).length, t.model).toBeGreaterThan(0);
    }
    expect(variantOfModel('city_brownstone')).toBe(1);
  });

  it('gives each quarter enough types for a street without twins', () => {
    for (const zone of ['downtown', 'commercial', 'residential', 'oldtown', 'terrace', 'suburb', 'garden', 'works'] as const)
      expect(BUILDING_TYPES.filter((t) => (t.in[zone] ?? 0) > 0 && !t.civic).length, zone).toBeGreaterThanOrEqual(6);
  });
});

describe('unevenLines', () => {
  it('fills the span with streets at different distances, the same for the same seed', () => {
    const lines = unevenLines(5, 'x', -10, 20, 8);
    expect(lines[0]).toBe(-10);
    expect(lines[8]).toBeCloseTo(10);
    const steps = lines.slice(1).map((v, i) => v - lines[i]!);
    expect(new Set(steps.map((v) => v.toFixed(6))).size).toBe(8);
    expect(Math.min(...steps)).toBeGreaterThan(1.4);
    expect(unevenLines(5, 'x', -10, 20, 8)).toEqual(lines);
  });
});

describe('quarterOf', () => {
  it('puts the towers in the middle and houses at the edge', () => {
    expect(quarterOf(3, 0, 0, 10, false)).toBe('downtown');
    for (let a = 0; a < 6; a += 0.5) expect(['suburb', 'garden', 'works']).toContain(quarterOf(3, 9.5 * Math.cos(a), 9.5 * Math.sin(a), 10, false));
  });
});

describe('Dealer', () => {
  it('never deals twins side by side, nor a building too large, nor more than its number', () => {
    const dealer = new Dealer(mulberry32(1), [small('a'), small('b'), small('c', { max: 1 }), small('wide', { w: 60 })]);
    const seen: [number, number][] = [];
    for (let i = 0; i < 40; i += 1) {
      const x = (i * 30) / METRES;
      const v = dealer.next('oldtown', x, 0, 20, 20);
      if (v === null) continue;
      expect(v).not.toBe(3);
      for (const [w, at] of seen) if (w === v) expect((x - at) * METRES).toBeGreaterThanOrEqual(NEVER_WITHIN);
      dealer.note(v, x, 0);
      seen.push([v, x]);
    }
    expect(seen.filter(([v]) => v === 2).length).toBeLessThanOrEqual(1);
    expect(seen.length).toBeGreaterThan(20);
  });
});

describe('real walls', () => {
  it('measures from the wall, turned or not', () => {
    const variant = variantOfModel('civic_station'); // 41 x 67.25 m
    const [hx, hz] = halfSizes({ variant, yaw: 0 });
    expect(hz).toBeGreaterThan(hx);
    expect(halfSizes({ variant, yaw: Math.PI / 2 })[0]).toBeCloseTo(hz);
    expect(boxGap({ variant, yaw: 0, x: 0, z: 0 }, hx + 0.5, 0)).toBeCloseTo(0.5);
    expect(boxGap({ variant, yaw: 0, x: 0, z: 0 }, 0, 0)).toBeLessThanOrEqual(0);
  });
});
