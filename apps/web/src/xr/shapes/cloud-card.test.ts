import { describe, expect, it } from 'vitest';
import { cloudCardGeometry, cloudCardMaterial } from './cloud-card';

describe('cloud cards', () => {
  it('are two wide for one high and hang about their base', () => {
    const card = cloudCardGeometry(7.2);
    card.computeBoundingBox();
    const { min, max } = card.boundingBox!;
    expect(max.x - min.x).toBeCloseTo((max.y - min.y) * 2);
    expect(max.x - min.x).toBeCloseTo(10);
    expect(min.y).toBeLessThan(0);
    expect(max.y).toBeGreaterThan(-min.y);
  });

  it('take their light from the air of the world, not from a colour of their own', () => {
    const material = cloudCardMaterial();
    for (const name of ['uAirSun', 'uAirCloudSun', 'uAirCloudSky']) expect(material.uniforms[name]).toBeDefined();
    expect(material.fragmentShader).toContain('uAirCloudSun');
    expect(material.toneMapped).toBe(false);
    expect(material.depthWrite).toBe(false);
  });
});
