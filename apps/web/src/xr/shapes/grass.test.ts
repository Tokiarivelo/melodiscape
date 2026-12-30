import fc from 'fast-check';
import { BoxGeometry, BufferAttribute, BufferGeometry, Color, ShaderLib } from 'three';
import { describe, expect, it } from 'vitest';
import { cityOf } from '@/engine/city';
import { NEON_NOCTURNE as DEFAULT_TEMPLATE } from '@/templates/default/test-plate';
import { isShadowCatcher } from '../lighting/shadow-catcher';
import { buildCityGeometry } from './city-geometry';
import { BLADES, grass, grassGeometry, GRASS_RINGS, LAWN_HEIGHT } from './grass';
import { grassShare, LAWN_TOP, lawnMap } from './lawn-map';

const GREEN = new Color('#7fae55');
const GREY = new Color('#5a5c60');
function flat(x0: number, z0: number, x1: number, z1: number, y: number, c: Color): BufferGeometry {
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array([x0, y, z0, x0, y, z1, x1, y, z1, x1, y, z0]), 3));
  g.setAttribute('color', new BufferAttribute(new Float32Array([...c.toArray(), ...c.toArray(), ...c.toArray(), ...c.toArray()]), 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  return g;
}

describe('where the grass is', () => {
  it('knows a lawn by its green, as the shader of the ground does', () => {
    expect(grassShare(...(GREEN.toArray() as [number, number, number]))).toBeGreaterThan(0.9);
    expect(grassShare(...(GREY.toArray() as [number, number, number]))).toBe(0);
  });
  it('the highest ground wins: a street over a park has no grass, whatever the order', () => {
    const park = flat(-1, -1, 1, 1, 0.01, GREEN);
    const street = flat(-0.25, -1, 0.25, 1, 0.02, GREY);
    for (const parts of [[park, street], [street, park]]) {
      const { data, share } = lawnMap(parts, 1, 64);
      const alpha = (x: number, z: number) => data[(Math.floor(((z + 1) / 2) * 64) * 64 + Math.floor(((x + 1) / 2) * 64)) * 4 + 3]!;
      expect(alpha(0, 0.3)).toBe(0);
      expect((alpha(-0.7, 0.3) - 1) / 254).toBeCloseTo(0.01 / LAWN_TOP, 1);
      expect(share).toBeCloseTo(0.75, 1);
    }
  });
  it('covers a triangle of any shape without a hole and without a crumb outside (property)', () => {
    const c = fc.double({ min: -0.95, max: 0.95, noNaN: true });
    fc.assert(
      fc.property(c, c, c, c, c, c, (ax, az, bx, bz, cx, cz) => {
        const area = Math.abs((bx - ax) * (cz - az) - (cx - ax) * (bz - az)) / 2;
        fc.pre(area > 0.05);
        const g = new BufferGeometry();
        g.setAttribute('position', new BufferAttribute(new Float32Array([ax, 0.01, az, bx, 0.01, bz, cx, 0.01, cz]), 3));
        g.setAttribute('color', new BufferAttribute(new Float32Array([...GREEN.toArray(), ...GREEN.toArray(), ...GREEN.toArray()]), 3));
        expect(lawnMap([g], 1, 128).share * 4).toBeCloseTo(area, 1);
      }),
      { numRuns: 40 },
    );
  });
});

describe('blades', () => {
  it('stand on the lawns of a real town, within the budget of the picture', () => {
    const city = cityOf(DEFAULT_TEMPLATE, 7);
    const { share } = lawnMap([buildCityGeometry(city, { gain: 1, tint: new Color(1, 1, 1), tintAmount: 0 }, [], [], true, false)], city.maxRadius * 1.25, 512);
    expect(share).toBeGreaterThan(0.02);
    expect(share).toBeLessThan(0.9);
    const geometry = grassGeometry();
    expect(geometry.index!.count / 3).toBe(BLADES * 3);
    expect((geometry.instanceCount * geometry.index!.count) / 3).toBeLessThan(550_000);
    expect(geometry.instanceCount).toBe(GRASS_RINGS.reduce((n, r) => n + r.tufts ** 2, 0));
  });
  it('are lower than a kerb is wide and follow the sun shadows of the ground', () => {
    const made = grass([new BoxGeometry()], { reveal: { value: 5 }, half: 5 });
    expect(LAWN_HEIGHT).toBeLessThan(0.01);
    expect(isShadowCatcher(made.mesh)).toBe(true); // shown in `high` outside XR only
    expect(made.mesh.visible).toBe(false);
    const shader = { uniforms: {} as Record<string, unknown>, vertexShader: ShaderLib.shadow.vertexShader, fragmentShader: ShaderLib.shadow.fragmentShader };
    made.mesh.material.onBeforeCompile(shader as never, undefined as never);
    expect(shader.vertexShader).toContain('mwBase');
    expect(shader.fragmentShader).toContain('vMwBlade * mix(uShade'); // the line of three that is replaced is still there
    made.dispose();
  });
});
