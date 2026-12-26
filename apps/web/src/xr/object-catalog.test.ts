import { readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { categoryOf, fileLabel, kindOfFile, MODEL_FILES, modelsByCategory, OBJECT_CATEGORIES } from './object-catalog';

const MODELS_DIR = join(__dirname, '../../public/models');

describe('object catalogue', () => {
  it('lists exactly the model files of public/models, but the machines a song puts together (engine/making)', () => {
    const onDisk = readdirSync(MODELS_DIR).filter((f) => f.endsWith('.glb') && !f.startsWith('making_')).map((f) => f.slice(0, -4)).sort();
    expect([...MODEL_FILES].sort()).toEqual(onDisk);
  });

  it('sorts the models into their categories', () => {
    expect(categoryOf('car_sedan')).toBe('vehicles');
    expect(categoryOf('metro_head')).toBe('vehicles');
    expect(categoryOf('city_glass_tower')).toBe('buildings');
    expect(categoryOf('tree_oak')).toBe('plants');
    expect(categoryOf('shark')).toBe('animals');
    expect(categoryOf('brain_coral')).toBe('sea');
    expect(categoryOf('road_sign_parking')).toBe('street');
    expect(categoryOf('fair_carousel')).toBe('funfair');
    expect(categoryOf('park_bench')).toBe('props');
    expect(categoryOf('cloud')).toBe('sky');
  });

  it('puts every file in exactly one category', () => {
    const all = modelsByCategory().flatMap((g) => g.files);
    expect(all.sort()).toEqual([...MODEL_FILES].sort());
    for (const g of modelsByCategory()) expect(OBJECT_CATEGORIES).toContain(g.category);
  });

  it('keeps only the files present in a world, and drops empty categories', () => {
    expect(modelsByCategory(new Set(['car', 'car_suv', 'tree']))).toEqual([
      { category: 'vehicles', files: ['car', 'car_suv'] },
      { category: 'plants', files: ['tree'] },
    ]);
  });

  it('draws a file as its world kind', () => {
    expect(kindOfFile('car_sedan')).toBe('car');
    expect(kindOfFile('tree_oak')).toBe('tree');
    expect(kindOfFile('bicycle')).toBe('bicycle');
    expect(kindOfFile('city_bank')).toBe('building');
    expect(kindOfFile('shark')).toBe('recipe:shark');
    expect(fileLabel('car_sedan')).toBe('car sedan');
  });
});
