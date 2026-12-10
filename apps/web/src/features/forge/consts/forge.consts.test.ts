// 18-music-forge task 11.2.
import { describe, expect, it } from 'vitest';
import { forgeModelFile, PLACEABLE_FORGE_OBJECTS } from '@/xr/shapes/forge-models';
import { FORGE_OBJECTS, isPlaceable, placeHref } from './forge.consts';

describe('place in a world', () => {
  it('opens the editor on the polished village with the forged landmark', () => {
    expect(placeHref('music-box')).toBe('/editor?from=rustic-village&place=forge_music_box');
    expect(placeHref('iron-warden')).toBe('/editor?from=rustic-village&place=forge_iron_warden');
  });

  it('offers it for exactly the objects the world can draw', () => {
    expect(isPlaceable('lion-study')).toBe(false);
    expect(placeHref('lion-study')).toBeNull();
    expect(FORGE_OBJECTS.filter(isPlaceable).sort()).toEqual([...PLACEABLE_FORGE_OBJECTS].sort());
    for (const id of FORGE_OBJECTS.filter(isPlaceable)) expect(placeHref(id)).toContain(`place=${forgeModelFile(id)}`);
  });
});
