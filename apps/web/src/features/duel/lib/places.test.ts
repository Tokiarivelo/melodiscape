import { existsSync, readdirSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { expect, it } from 'vitest';
import { placePicture } from '../consts/duel.consts';

const GALLERY = resolve(process.cwd(), '../api/chibi-gallery');

it('has a small picture of the place of every fighter', () => {
  const fighters = readdirSync(GALLERY).filter((id) => existsSync(resolve(GALLERY, id, 'anim/fight.glb')) && existsSync(resolve(GALLERY, id, 'anim/set.glb')));
  expect(fighters.length).toBeGreaterThanOrEqual(14);
  for (const id of fighters) {
    const file = resolve(process.cwd(), `public${placePicture(id)}`);
    expect(existsSync(file), id).toBe(true);
    expect(statSync(file).size, id).toBeLessThan(30_000);
  }
});
