import { describe, expect, it } from 'vitest';
import { MODELS, modelKindOf } from './model-catalog';
import { polishedMaterial, SWIM_MODES, swimGlsl } from './polished-materials';
import { SWIMMERS } from '@/engine/swim';

describe('body motion of ocean life', () => {
  it('only animates kinds that have an authored model', () => {
    for (const kind of Object.keys(SWIM_MODES)) expect(MODELS[kind], kind).toBeDefined();
  });

  it('every swimming animal also beats its body or tail (except crawlers)', () => {
    for (const kind of Object.keys(SWIMMERS)) {
      if (['recipe:octopus', 'recipe:seahorse', 'recipe:crab'].includes(kind)) continue;
      expect(SWIM_MODES[kind], kind).toBeDefined();
    }
  });

  it('injects the motion into the vertex shader and shares the audio clock uniform', () => {
    for (const kind of Object.keys(SWIM_MODES)) {
      const material = polishedMaterial(kind, true);
      const shader = { uniforms: {} as Record<string, unknown>, vertexShader: '#include <begin_vertex>\nvoid main(){}' };
      (material.onBeforeCompile as (s: typeof shader) => void)(shader);
      expect(shader.vertexShader, kind).toContain('mwTime * mwSpeed');
      expect(shader.uniforms.mwTime).toBe(material.userData.mwTime);
      expect(shader.uniforms.mwHeight).toBe(material.userData.mwHeight);
    }
  });

  it('bends a model shown larger or smaller than its footprint like a body one unit long', () => {
    const whole = swimGlsl('recipe:whale', 0.4, 1)!;
    const large = swimGlsl('recipe:whale', 0.8, 1, 2)!;
    expect(large.glsl).toContain('position / 2.0000');
    expect(large.glsl).toContain('mwHeight = 0.4000'); // its height at the scale of one
    expect(whole.glsl).toContain('position / 1.0000');
    expect(large.key).not.toBe(whole.key);
    expect(swimGlsl('recipe:village_windmill', 1, 1, 1.25)!.glsl).toContain('position / 1.0000'); // written for its own scale
  });

  it('keeps the order of sizes of the sea', () => {
    const size = (name: string, footprint: number) => (MODELS[`recipe:${name}`]!.scale ?? 1) * footprint; // footprints of the two sea templates
    const order = [size('whale', 1.4), size('shark', 0.9), size('dolphin', 0.9), size('sea_turtle', 0.8), size('clownfish', 0.5)];
    expect([...order].sort((a, b) => b - a)).toEqual(order);
  });

  it('puts rocks of the reef in place of towers and crystals under water only', () => {
    for (const kind of ['terrain_ridge', 'crystal', 'cluster', 'spike', 'building']) {
      expect(MODELS[modelKindOf(kind, true)], kind).toBeDefined();
      expect(modelKindOf(kind, false)).toBe(kind);
    }
    expect(modelKindOf('recipe:whale', true)).toBe('recipe:whale');
  });
});
