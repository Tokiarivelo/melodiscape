import { describe, expect, it } from 'vitest';
import { isTownLayout, kindLabel, setPatch, setStepDistrict, setStepWeight, type Layout } from './layout-edit';

const reef: Layout = {
  inventory: [],
  placed: [],
  seed: 7,
  patches: [{ id: 'p1', theme: 'coral', x: 0.2, z: -0.3, radius: 0.3 }],
  sequence: [
    { kind: 'coral', patch: 'p1', weight: 2, district: null },
    { kind: 'fish', patch: null, weight: 1, district: null },
  ],
} as unknown as Layout;

describe('layout edits', () => {
  it('changes one step weight, clamped, without touching the input', () => {
    const next = setStepWeight(reef, 1, 42);
    expect(next.sequence[1]!.weight).toBe(10);
    expect(next.sequence[0]).toBe(reef.sequence[0]);
    expect(reef.sequence[1]!.weight).toBe(1);
    expect(setStepWeight(reef, 0, -3).sequence[0]!.weight).toBe(0);
  });

  it('sets and clears a district', () => {
    const core = setStepDistrict(reef, 0, 'core');
    expect(core.sequence[0]!.district).toBe('core');
    expect(setStepDistrict(core, 0, null).sequence[0]!.district).toBeNull();
  });

  it('moves and resizes a patch inside the plate', () => {
    const next = setPatch(reef, 'p1', { x: 3, radius: 0.001 });
    expect(next.patches[0]).toMatchObject({ x: 1, z: -0.3, radius: 0.05 });
    expect(setPatch(reef, 'nope', { x: 0 }).patches[0]).toEqual(reef.patches[0]);
  });

  it('tells a town from a patched world and names kinds', () => {
    expect(isTownLayout(reef)).toBe(false);
    expect(isTownLayout({ ...reef, patches: [] })).toBe(true);
    expect(kindLabel('recipe:wizard_tower')).toBe('Wizard tower');
    expect(kindLabel('building')).toBe('Building');
  });
});
