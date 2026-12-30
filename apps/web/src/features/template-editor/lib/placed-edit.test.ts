import { describe, expect, it } from 'vitest';
import { placedOf } from '@/features/map-creator';
import { NEON_NOCTURNE } from '@/templates/default/test-plate';
import { catalogObjects } from './object-catalog';
import { placeForgeLandmark, placeKind } from './placed-edit';

const STOCK = catalogObjects().find((o) => o.group === 'stock')!;

describe('placeKind', () => {
  it('places a built-in shape with the chosen appear mode', () => {
    const r = placeKind(NEON_NOCTURNE, 'tree', 3, -2, { appear: 'notes' });
    expect(r.id).not.toBeNull();
    const o = placedOf(r.template).find((p) => p.id === r.id)!;
    expect(o).toMatchObject({ kind: 'tree', x: 3, z: -2, appear: 'notes' });
  });

  it('defaults to appearing at the start', () => {
    const r = placeKind(NEON_NOCTURNE, 'bush', 0, 0);
    expect(placedOf(r.template)[0]!.appear).toBe('start');
  });

  it('brings the recipe of a stock object along, once', () => {
    const first = placeKind(NEON_NOCTURNE, STOCK.kind, 1, 1);
    expect(first.id).not.toBeNull();
    expect(first.template.recipes.some((r) => `recipe:${r.name}` === STOCK.kind)).toBe(true);
    const second = placeKind(first.template, STOCK.kind, 2, 2);
    expect(second.template.recipes.filter((r) => `recipe:${r.name}` === STOCK.kind)).toHaveLength(1);
  });

  it('leaves the template alone for an unknown recipe', () => {
    const r = placeKind(NEON_NOCTURNE, 'recipe:does-not-exist', 0, 0);
    expect(r.id).toBeNull();
    expect(r.template).toBe(NEON_NOCTURNE);
  });
});

describe('placeForgeLandmark (spec 18 task 11.2)', () => {
  it('stands a forged house at the centre, built by the notes, with its recipe', () => {
    const r = placeForgeLandmark(NEON_NOCTURNE, 'forge_cottage');
    expect(r.id).not.toBeNull();
    expect(r.template.recipes.find((x) => x.name === 'forge_cottage')?.footprint).toBe(1.5);
    const o = placedOf(r.template).find((p) => p.id === r.id)!;
    expect(o).toMatchObject({ kind: 'recipe:forge_cottage', x: 0, z: 0, appear: 'notes', scale: 1.5 });
  });

  it('makes a figurine a larger statue', () => {
    const r = placeForgeLandmark(NEON_NOCTURNE, 'forge_iron_warden');
    expect(placedOf(r.template).find((p) => p.id === r.id)?.scale).toBe(2);
  });

  it('ignores anything that is not a placeable forge model', () => {
    for (const file of ['forge_lion_study', 'whale', 'forge_', '']) {
      const r = placeForgeLandmark(NEON_NOCTURNE, file);
      expect(r.id).toBeNull();
      expect(r.template).toBe(NEON_NOCTURNE);
    }
  });
});
