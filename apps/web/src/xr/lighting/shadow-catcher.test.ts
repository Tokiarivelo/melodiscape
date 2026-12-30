import { BoxGeometry, DirectionalLight, Group, Mesh, MeshBasicMaterial, PlaneGeometry, ShaderLib, ShadowMaterial, SrcColorFactor, ZeroFactor } from 'three';
import { describe, expect, it } from 'vitest';
import { NEON_NOCTURNE as DEFAULT_TEMPLATE } from '@/templates/default/test-plate';
import { groundCatchesShadows, isShadowCatcher, SHADOW_CATCHER_OPACITY, shadowCatcher } from './shadow-catcher';
import { SunShadow } from './sun-shadow';

describe('groundCatchesShadows', () => {
  it('keeps the default plate world as it is and turns on in polished worlds', () => {
    expect(groundCatchesShadows(DEFAULT_TEMPLATE)).toBe(false);
    expect(groundCatchesShadows({ ...DEFAULT_TEMPLATE, fx: { ...DEFAULT_TEMPLATE.fx, material: 'polished' } })).toBe(true);
  });
});

describe('shadowCatcher', () => {
  it('shares the ground geometry, receives only, and starts hidden', () => {
    const geometry = new PlaneGeometry();
    const catcher = shadowCatcher(geometry);
    expect(catcher.geometry).toBe(geometry);
    expect(catcher.material).toBeInstanceOf(ShadowMaterial);
    expect(catcher.material.opacity).toBe(SHADOW_CATCHER_OPACITY);
    expect(catcher.material.depthWrite).toBe(false);
    expect(catcher.receiveShadow).toBe(true);
    expect(catcher.castShadow).toBe(false);
    expect(catcher.visible).toBe(false);
    expect(isShadowCatcher(catcher)).toBe(true);
    expect(isShadowCatcher(new Mesh(geometry, new MeshBasicMaterial()))).toBe(false);
  });

  it('drops fragments beyond the reveal radius of the ground it covers', () => {
    const reveal = { value: 3 };
    const catcher = shadowCatcher(new PlaneGeometry(), { reveal });
    const shader = {
      uniforms: {} as Record<string, unknown>,
      vertexShader: 'void main() {\n#include <begin_vertex>\n}',
      fragmentShader: 'void main() {\n}',
    };
    catcher.material.onBeforeCompile(shader as never, undefined as never);
    expect(shader.uniforms.uReveal).toBe(reveal);
    expect(shader.fragmentShader).toContain('discard');
    expect(shader.vertexShader).toContain('vMwPlate = transformed.xz');
  });
});

describe('the colour of a shadow', () => {
  it('multiplies the ground by the light that is left, and fades in the air', () => {
    const catcher = shadowCatcher(new PlaneGeometry());
    const shader = { uniforms: {} as Record<string, unknown>, vertexShader: ShaderLib.shadow.vertexShader, fragmentShader: ShaderLib.shadow.fragmentShader };
    catcher.material.onBeforeCompile(shader as never, undefined as never);
    expect(shader.fragmentShader).toContain('mix(uVeil, vec3(1.0), getShadowMask())');
    expect(shader.fragmentShader).toContain('mwFarShare');
    expect(shader.fragmentShader).not.toContain('tonemapping_fragment'); // already a colour of the screen
    expect(catcher.material.blendSrc).toBe(ZeroFactor);
    expect(catcher.material.blendDst).toBe(SrcColorFactor);
    catcher.onBeforeRender(null as never, null as never, null as never, null as never, null as never, null as never);
    expect((shader.uniforms.uVeil as { value: { r: number } }).value.r).toBeCloseTo(1 - SHADOW_CATCHER_OPACITY);
  });
});

describe('SunShadow and catchers', () => {
  it('shows catchers only while shadows are on', () => {
    const renderer = { shadowMap: { enabled: false, autoUpdate: true, needsUpdate: false, type: 0 } };
    const root = new Group();
    const sun = new DirectionalLight();
    root.add(sun);
    const ground = new Mesh(new BoxGeometry(), new MeshBasicMaterial());
    const catcher = shadowCatcher(ground.geometry);
    ground.add(catcher);
    root.add(ground);
    const shadow = new SunShadow(renderer as never, sun, root);

    shadow.frame(1, 'high', false);
    expect(catcher.visible).toBe(true);
    expect(catcher.castShadow).toBe(false);
    expect(ground.receiveShadow).toBe(false); // the unlit ground itself stays out of the shadow pass

    shadow.frame(1, 'high', true); // entering XR: the light path
    expect(catcher.visible).toBe(false);
    shadow.frame(1, 'high', false);
    expect(catcher.visible).toBe(true);
    shadow.frame(1, 'low', false);
    expect(catcher.visible).toBe(false);
    shadow.frame(1, 'high', false);
    shadow.dispose();
    expect(catcher.visible).toBe(false);
  });
});
