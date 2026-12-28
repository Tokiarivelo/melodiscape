import { Color, MeshStandardMaterial, ShaderChunk, ShaderLib, UniformsUtils, Vector3 } from 'three';
import { afterEach, describe, expect, it } from 'vitest';
import { AIR, setAir } from './air';
import { airFogValues, CLEAR_AIR_M, installAirFog, syncAirFog } from './air-fog';
import { LOOK } from './look';

afterEach(() => {
  AIR.open = false;
  LOOK.air = true;
});

describe('the air of the open worlds', () => {
  it('completes the fog of three once, and keeps the one it had', () => {
    const before = ShaderChunk.fog_fragment;
    installAirFog();
    const after = ShaderChunk.fog_fragment;
    installAirFog();
    expect(ShaderChunk.fog_fragment).toBe(after);
    expect(after).toContain(before.trim().split('\n').at(-1)!.trim());
    expect(ShaderChunk.fog_pars_fragment.match(/uniform vec4 uMwAir/g)).toHaveLength(1);
  });
  it('is one array for every material of three, even copied', () => {
    installAirFog();
    for (const name of ['basic', 'standard', 'physical', 'shadow', 'points'] as const) {
      const uniforms = (ShaderLib as unknown as Record<string, { uniforms: Record<string, { value: unknown }> }>)[name]!.uniforms;
      expect(UniformsUtils.clone(uniforms).uMwAir!.value).toBe(airFogValues);
    }
    expect(new MeshStandardMaterial().fog).toBe(true);
  });
  it('is off without an open sky, on a table and when switched off; thicker in the rain, thinner from high up', () => {
    syncAirFog(true, 0, 1);
    expect(airFogValues[3]).toBe(0);
    AIR.open = true;
    setAir('sunset', new Vector3(0, 0.1, -1), 0.2, 0, 0, 0, new Color('#fff'), 0);
    syncAirFog(false, 0, 1);
    expect(airFogValues[3]).toBe(0);
    syncAirFog(true, 0, 1);
    expect(airFogValues[3]).toBe(1);
    expect(1 / airFogValues[7]!).toBeCloseTo(CLEAR_AIR_M.sunset, 0);
    const dry = airFogValues[11]!;
    syncAirFog(true, 1, 1);
    expect(airFogValues[11]!).toBeGreaterThan(dry);
    syncAirFog(true, 0, 3);
    expect(airFogValues[11]!).toBeLessThan(dry);
    LOOK.air = false;
    syncAirFog(true, 0, 1);
    expect(airFogValues[3]).toBe(0);
  });
});
