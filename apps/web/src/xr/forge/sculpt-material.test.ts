// 18-music-forge task 1.4: the shader's cut fronts are the CPU field's (decision 008).
import { describe, expect, it } from 'vitest';
import { frontOf } from '../../engine/forge/field';
import { MARCH_STEPS, createSculptMaterial, setCarve } from './sculpt-material';

const field = {
  data: new Uint8Array(4 * 4 * 4 * 4),
  meta: {
    schema: 'music-world.forge-field.v1' as const,
    size: [4, 4, 4] as const,
    bounds: { min: [-1, -1, -1] as const, max: [1, 1, 1] as const },
    block: { min: [-0.5, -0.5, -0.5] as const, max: [0.5, 0.5, 0.5] as const },
    dMax: 0.5,
    carveRadius: 1,
    regions: [],
  },
};

describe('sculpt material', () => {
  it('takes the field bounds and the cut fronts of the CPU field', () => {
    const m = createSculptMaterial(field);
    setCarve(m, 0.5, 0.25);
    expect(m.uniforms.uRough!.value).toBeCloseTo(frontOf(0.5));
    expect(m.uniforms.uFine!.value).toBeCloseTo(frontOf(0.25));
    expect(m.uniforms.uBoundsSize!.value.toArray()).toEqual([2, 2, 2]);
    expect(m.fragmentShader).toContain(`i < ${MARCH_STEPS}`);
  });
});
