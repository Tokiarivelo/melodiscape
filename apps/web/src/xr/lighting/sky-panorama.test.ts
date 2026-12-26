import { describe, expect, it } from 'vitest';
import { skyColour, skyPanorama } from './sky-panorama';

describe('sky panorama', () => {
  it('has a sun far brighter than its sky and a ground darker than its horizon', () => {
    const lum = (c: number[]) => c[0]! * 0.2 + c[1]! * 0.7 + c[2]! * 0.1;
    expect(lum(skyColour('day', 0.65, 0.85))).toBeGreaterThan(20);
    expect(lum(skyColour('sunset', 0.65, 0.14))).toBeGreaterThan(10);
    expect(lum(skyColour('day', 3, -0.5))).toBeLessThan(lum(skyColour('day', 3, 0.15)));
  });

  it('closes on itself and is made once', () => {
    const a = skyColour('day', 0.0001, 0.4);
    const b = skyColour('day', 2 * Math.PI - 0.0001, 0.4);
    a.forEach((v, i) => expect(Math.abs(v - b[i]!)).toBeLessThan(0.05));
    expect(skyPanorama('day', 32)).toBe(skyPanorama('day', 32));
    expect(Array.from(skyPanorama('sunset', 32).image.data as Float32Array).every(Number.isFinite)).toBe(true);
  });
});
