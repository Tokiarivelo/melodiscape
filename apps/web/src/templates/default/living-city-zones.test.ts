import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { BUILDING_TYPES } from '@/engine/building-types';
import { halfSizes, METRES, NEVER_WITHIN } from '@/engine/city-plan';
import { cityOf, townPool } from '@/engine/city';
import { buildSpawnPlan } from '@/engine/spawn-plan';
import type { Lot } from '@/engine/city';
import { TemplateSchema } from '@/templates/generated';
import { buildingModelsOf } from '@/xr/shapes/model-catalog';

const FILE = resolve(__dirname, '../../../../api/music_world/templates/infrastructure/featured/living-city.json');
const living = TemplateSchema.parse(JSON.parse(readFileSync(FILE, 'utf8')));
const plain = { ...living, id: 'living-city-plain' }; // same template, plain grid (not zoned)

describe('Living City zoned plan', () => {
  for (const seed of [1, 7, 42]) {
    const city = cityOf(living, seed);
    const used = townPool(city, 'building') as readonly Lot[];

    const known = (l: Lot) => BUILDING_TYPES[l.variant]!;
    const metres = (p: Lot, q: Lot) => Math.hypot(p.x - q.x, p.z - q.z) * METRES;

    it(`keeps parks, gardens and every building of the plan (seed ${seed})`, () => {
      expect(used.length).toBeGreaterThan(200);
      expect(city.blocks.filter((b) => b.park).length).toBeGreaterThanOrEqual(5);
      expect(city.gardens.length).toBeGreaterThan(used.length);
    });

    it(`has every public building, each alone where it needs a block (seed ${seed})`, () => {
      for (const [variant, t] of BUILDING_TYPES.entries()) {
        if (!t.civic) continue;
        const those = city.lots.filter((l) => l.variant === variant);
        expect(those.length, t.model).toBeGreaterThan(0);
        expect(those.length, t.model).toBeLessThanOrEqual(t.max ?? Infinity);
        if (!t.estate) continue;
        for (const l of those) {
          const block = city.blocks.find((b) => l.x > b.x0 && l.x < b.x1 && l.z > b.z0 && l.z < b.z1)!;
          expect(city.lots.filter((o) => o !== l && o.x > block.x0 && o.x < block.x1 && o.z > block.z0 && o.z < block.z1), t.model).toEqual([]);
        }
      }
    });

    it(`never repeats a building next door, over many types, none dominant, all authored (seed ${seed})`, () => {
      const models = buildingModelsOf(living.id);
      const counts = new Map<number, number>();
      for (const l of used) counts.set(l.variant, (counts.get(l.variant) ?? 0) + 1);
      expect(counts.size).toBeGreaterThanOrEqual(BUILDING_TYPES.length * 0.8);
      for (const [variant, n] of counts) {
        expect(models[variant], `variant ${variant}`).toBeTruthy();
        expect(n / used.length, `variant ${variant}`).toBeLessThan(0.1);
        expect(n).toBeLessThanOrEqual(BUILDING_TYPES[variant]!.max ?? Infinity);
      }
      used.forEach((p, i) => {
        for (const q of used.slice(i + 1)) if (p.variant === q.variant) expect(metres(p, q), known(p).model).toBeGreaterThan(NEVER_WITHIN * 0.75);
      });
    });

    it(`stands every building at its real size, clear of the others and with its front on a street (seed ${seed})`, () => {
      used.forEach((p, i) => {
        expect(p.side! * METRES).toBeCloseTo(Math.max(known(p).w, known(p).d), 3);
        const [px, pz] = halfSizes(p);
        for (const q of used.slice(i + 1)) {
          const [qx, qz] = halfSizes(q);
          const apart = Math.max(Math.abs(p.x - q.x) - px - qx, Math.abs(p.z - q.z) - pz - qz);
          expect(apart * METRES, `${known(p).model} and ${known(q).model}`).toBeGreaterThan(-0.05);
        }
        // From the front door, a street before 12 m; never the yard of another house.
        const b = city.blocks.find((k) => p.x > k.x0 && p.x < k.x1 && p.z > k.z0 && p.z < k.z1)!;
        const [fx, fz] = [Math.round(Math.sin(p.yaw)), Math.round(Math.cos(p.yaw))];
        const out = fx ? (fx > 0 ? b.x1 - p.x : p.x - b.x0) - px : (fz > 0 ? b.z1 - p.z : p.z - b.z0) - pz;
        expect((out - city.streetHalf - city.sidewalk) * METRES, known(p).model).toBeLessThan(12);
      });
    });

    it(`is the same town every time (seed ${seed})`, () => {
      expect(cityOf({ ...living }, seed).lots).toEqual(city.lots);
    });
  }

  it('keeps the plain grid for other cities', () => {
    expect(cityOf(plain, 1).lots.some((l) => l.variant > 8)).toBe(false);
  });

  it('mixes its adverts whatever the pitch, one object per note, on far fewer sidewalk spots', () => {
    const notes = Array.from({ length: 120 }, (_, i) => ({ id: `n${i}`, time: i * 0.4, duration: 0.3, midi: 84, velocity: 0.5, stem: 'other' as const, chordId: null }));
    const plan = buildSpawnPlan({ durationSec: 60, tempoBpm: 120, beats: [], chords: [], energy: [], notes }, living, 1);
    const ads = plan.records.filter((r) => ['recipe:led_screen', 'recipe:hologram', 'recipe:ad_column', 'recipe:billboard'].includes(r.kind));
    expect(new Set(ads.map((r) => r.kind)).size).toBe(4);
    for (const r of ads) expect(r.siteTo - r.siteFrom).toBe(1);
    expect(townPool(cityOf(living, 1), 'roadside').length).toBeLessThan(cityOf(plain, 1).roadside.length * 0.5);
  });
});
