import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { CATALOGS } from '@/i18n/catalogs';
import { MAKING_GROUPS, MAKING_OBJECTS, makingObject } from './objects';

const file = (path: string): boolean => existsSync(join(process.cwd(), 'public', path));

describe('the objects a song can make', () => {
  it('has a model, a picture and a name in every language for each', () => {
    for (const { id } of MAKING_OBJECTS) {
      expect(file(`models/${id}.glb`), id).toBe(true);
      expect(file(`making/${id}.webp`), id).toBe(true);
      for (const catalog of Object.values(CATALOGS)) expect(catalog.making[`object.${id}`], id).toBeTruthy();
    }
  });
  it('has no name twice and no empty group', () => {
    expect(new Set(MAKING_OBJECTS.map((o) => o.id)).size).toBe(MAKING_OBJECTS.length);
    for (const group of MAKING_GROUPS) expect(MAKING_OBJECTS.some((o) => o.group === group), group).toBe(true);
  });
  it('falls back on the first one', () => {
    expect(makingObject('castle').id).toBe('castle');
    expect(makingObject('nothing').id).toBe('making_clock');
    expect(makingObject(null).id).toBe('making_clock');
  });
});
