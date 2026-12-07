import fc from 'fast-check';
import { EquirectangularReflectionMapping, Texture } from 'three';
import { afterEach, describe, expect, it } from 'vitest';
import {
  FALLBACK_HEIGHT,
  FALLBACK_WIDTH,
  fallbackEnvironment,
  fallbackSkyColor,
  resetEnvironmentForTests,
  withFallback,
} from './environment';

afterEach(resetEnvironmentForTests);

describe('fallback environment', () => {
  it('is a cached equirectangular texture of the expected size', () => {
    const t = fallbackEnvironment();
    expect(t.mapping).toBe(EquirectangularReflectionMapping);
    expect(t.image.width).toBe(FALLBACK_WIDTH);
    expect(t.image.height).toBe(FALLBACK_HEIGHT);
    expect(fallbackEnvironment()).toBe(t);
  });

  it('gives finite colours in [0, 1] for any input, brighter at the horizon than at the ground', () => {
    fc.assert(
      fc.property(fc.oneof(fc.double(), fc.constantFrom(NaN, Infinity, -Infinity)), (v) => {
        const c = fallbackSkyColor(v);
        for (const x of [c.r, c.g, c.b]) expect(x >= 0 && x <= 1).toBe(true);
      }),
    );
    const lum = (v: number) => fallbackSkyColor(v).getHSL({ h: 0, s: 0, l: 0 }).l;
    expect(lum(0.5)).toBeGreaterThan(lum(0));
  });
});

describe('withFallback', () => {
  it('returns the loaded texture', async () => {
    const t = new Texture();
    expect(await withFallback(async () => t)).toBe(t);
  });

  it('falls back when the load fails or yields nothing', async () => {
    const fb = fallbackEnvironment();
    expect(await withFallback(async () => null)).toBe(fb);
    expect(await withFallback(() => Promise.reject(new Error('404')))).toBe(fb);
  });
});
