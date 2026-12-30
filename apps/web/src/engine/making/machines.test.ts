import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { chapterKey } from '@/features/making/consts/making.consts';
import { INSIDES } from './machines';
import type { Found, Whole } from './mechanics';
import { MAKING_OBJECTS } from './objects';

const piece = (matter: Found['matter'], min: Found['min'], max: Found['max']): Found => ({ matter, min, max, covered: false });
/** The id of the chapter a piece of a model goes to. */
const told = (model: string, p: Found, whole: Whole): string => {
  const { trade } = INSIDES[model]!;
  return trade.chapters[trade.place(p, whole).chapter]!.id;
};

describe('machines', () => {
  it('has an inside for every vehicle on offer, and its file', () => {
    for (const { id } of MAKING_OBJECTS.filter((o) => o.kind === 'vehicle')) {
      expect(INSIDES[id], id).toBeDefined();
      expect(existsSync(join(process.cwd(), 'public/making', `${INSIDES[id]!.gear}.glb`)), id).toBe(true);
    }
  });

  it('gives every trade whole chapters, with a name, and numbers that exist', () => {
    for (const [model, { trade }] of Object.entries(INSIDES)) {
      expect(trade.chapters.reduce((sum, c) => sum + c.weight, 0), model).toBeCloseTo(1);
      for (const c of trade.chapters) expect(chapterKey(c.id), `${model} ${c.id}`).not.toBeNull();
      const { leaves, starts, near, skin, bare, tall } = trade;
      for (const n of [...Object.values(leaves), ...Object.values(starts), ...near, skin, bare, tall ?? 0]) expect(trade.chapters[n], `${model} ${n}`).toBeDefined();
      // The stands are gone before the lights.
      expect(Math.max(leaves.frame, leaves.wheels)).toBeLessThan(trade.chapters.length - 1);
    }
  });

  it('never looks along the nose, and ends on the good side', () => {
    for (const [model, { trade }] of Object.entries(INSIDES)) {
      for (let k = 0; k <= 1; k += 0.02) expect(Math.abs(trade.round(k)), model).toBeLessThanOrEqual(65);
      expect(trade.round(1), model).toBeCloseTo(0);
    }
  });

  it('knows the parts of a ship by their place', () => {
    const whole: Whole = { min: [-12, -2.9, -3.8], max: [12, 11, 3.8], flank: 3.6 };
    expect(told('boat_tug', piece('paint', [-6, -0.6, 2.6], [-3.4, 1.7, 3.7]), whole)).toBe('hull');
    expect(told('boat_tug', piece('glass', [2, 5, 1], [3, 6, 1.1]), whole)).toBe('house');
    expect(told('boat_tug', piece('steel', [1, 8, -0.1], [1.2, 11, 0.1]), whole)).toBe('fitting');
    expect(told('boat_tug', piece('lamp', [1, 9, -0.1], [1.2, 9.1, 0.1]), whole)).toBe('lights');
  });

  it('turns the propeller of a plane with its engine', () => {
    const { trade } = INSIDES.plane_light!;
    const whole: Whole = { min: [-4.3, 0, -5.5], max: [3.3, 3, 5.5], flank: 0.6 };
    const blade = trade.place(piece('rubber', [3.0, 1.3, -0.08], [3.09, 2.15, 0.08]), whole);
    expect([blade.chapter, blade.runs]).toEqual([0, 'x']);
    expect(told('plane_light', piece('leather', [-0.3, 1, 0.1], [0.2, 1.7, 0.5]), whole)).toBe('cabin');
    expect(told('plane_light', piece('paint', [-2.6, 1, -0.3], [-1.9, 1.8, 0.3]), whole)).toBe('skin');
  });

  it('brings a sheet of the skin from its own side', () => {
    const { trade } = INSIDES.boat_ferry!;
    const whole: Whole = { min: [-14, -2.3, -4], max: [14, 12, 4], flank: 3.8 };
    const from = (z: number): number => trade.way({ chapter: 4, with: null, order: 0 }, { min: [-2, 0, z - 0.2], max: [1, 2, z + 0.2] }, whole).from[2];
    expect(from(3.6)).toBeGreaterThan(0.5);
    expect(from(-3.6)).toBeLessThan(-0.5);
  });
});
