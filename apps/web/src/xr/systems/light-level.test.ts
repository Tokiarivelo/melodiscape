import fc from 'fast-check';
import { describe, expect, it } from 'vitest';
import { NEON_NOCTURNE } from '@/templates/default/test-plate';
import { hemisphereColors } from '../palette';
import {
  BASE_ENVIRONMENT,
  BASE_HEMISPHERE,
  BASE_SUN,
  lightIntensities,
  MAX_LIGHT_LEVEL,
  MAX_TEMPLATE_EXPOSURE,
  MIN_LIGHT_LEVEL,
  MIN_TEMPLATE_EXPOSURE,
  templateExposure,
} from './world-systems';
import { TONE_EXPOSURE } from '../constants';

describe('lightIntensities (15-render-quality task 2.3)', () => {
  it('keeps every light within MIN..MAX_LIGHT_LEVEL times its base, for any level', () => {
    fc.assert(
      fc.property(fc.oneof(fc.double(), fc.constantFrom(NaN, Infinity, -Infinity)), (level) => {
        const i = lightIntensities(level);
        for (const [value, base] of [
          [i.hemisphere, BASE_HEMISPHERE],
          [i.sun, BASE_SUN],
          [i.environment, BASE_ENVIRONMENT],
        ] as const) {
          expect(value).toBeGreaterThanOrEqual(base * MIN_LIGHT_LEVEL);
          expect(value).toBeLessThanOrEqual(base * MAX_LIGHT_LEVEL);
        }
      }),
    );
  });

  it('scales the three lights together and falls back to level 1 when not finite', () => {
    expect(lightIntensities(1)).toEqual({ hemisphere: BASE_HEMISPHERE, sun: BASE_SUN, environment: BASE_ENVIRONMENT });
    expect(lightIntensities(NaN)).toEqual(lightIntensities(1));
  });
});

describe('hemisphereColors', () => {
  it('tints white toward the palette, never a dark light, even on a night palette', () => {
    const { sky, ground } = hemisphereColors(NEON_NOCTURNE.palette);
    for (const c of [sky, ground]) expect(Math.max(c.r, c.g, c.b)).toBeGreaterThan(0.5);
  });
});

describe('templateExposure (15-render-quality task 2.5)', () => {
  it('stays within the template bounds for any value and is the global exposure when missing', () => {
    fc.assert(
      fc.property(fc.oneof(fc.double(), fc.constantFrom(NaN, Infinity, -Infinity, undefined)), (e) => {
        const x = templateExposure(e);
        expect(x).toBeGreaterThanOrEqual(TONE_EXPOSURE * MIN_TEMPLATE_EXPOSURE);
        expect(x).toBeLessThanOrEqual(TONE_EXPOSURE * MAX_TEMPLATE_EXPOSURE);
      }),
    );
    expect(templateExposure(undefined)).toBe(TONE_EXPOSURE);
    expect(templateExposure(1.4)).toBeCloseTo(TONE_EXPOSURE * 1.4);
  });
});
