import fc from 'fast-check';
import { BoxGeometry, DirectionalLight, Group, Mesh, MeshBasicMaterial, MeshStandardMaterial } from 'three';
import { describe, expect, it } from 'vitest';
import { isShadowMaterial, markShadowCaster, SHADOW_UPDATE_SEC, shadowBox, shadowsWanted, SunShadow } from './sun-shadow';

function setup() {
  const renderer = { shadowMap: { enabled: false, autoUpdate: true, needsUpdate: false, type: 0 } };
  const sun = new DirectionalLight();
  const root = new Group();
  root.add(sun);
  const lit = new Mesh(new BoxGeometry(), new MeshStandardMaterial());
  const glow = new Mesh(new BoxGeometry(), new MeshBasicMaterial());
  const glass = new Mesh(new BoxGeometry(), new MeshStandardMaterial({ transparent: true }));
  root.add(lit, glow, glass);
  const shadow = new SunShadow(renderer as never, sun, root);
  return { renderer, sun, root, lit, glow, glass, shadow };
}

describe('shadowsWanted', () => {
  it('is on only in high outside XR', () => {
    expect(shadowsWanted('high', false)).toBe(true);
    expect(shadowsWanted('high', true)).toBe(false);
    expect(shadowsWanted('low', false)).toBe(false);
    expect(shadowsWanted('low', true)).toBe(false);
  });
});

describe('shadowBox', () => {
  it('is a finite, ordered box that covers the terrain centre for any size', () => {
    fc.assert(
      fc.property(fc.oneof(fc.double(), fc.constantFrom(NaN, Infinity, -1, 0)), (size) => {
        const b = shadowBox(size);
        for (const x of Object.values(b)) expect(Number.isFinite(x) && x > 0).toBe(true);
        expect(b.near).toBeLessThan(b.distance);
        expect(b.far).toBeGreaterThan(b.distance);
      }),
    );
  });
});

describe('isShadowMaterial', () => {
  it('accepts opaque lit materials only', () => {
    expect(isShadowMaterial(new MeshStandardMaterial())).toBe(true);
    expect(isShadowMaterial(new MeshBasicMaterial())).toBe(false);
    expect(isShadowMaterial(new MeshStandardMaterial({ transparent: true }))).toBe(false);
    expect(isShadowMaterial(undefined)).toBe(false);
  });
});

describe('SunShadow', () => {
  it('stays off in low and in XR, with the shadow map never redrawn by itself', () => {
    const { renderer, sun, shadow } = setup();
    expect(renderer.shadowMap.autoUpdate).toBe(false);
    shadow.frame(1 / 60, 'low', false);
    expect(renderer.shadowMap.enabled).toBe(false);
    shadow.frame(1 / 60, 'high', true);
    expect(renderer.shadowMap.enabled).toBe(false);
    expect(sun.castShadow).toBe(false);
  });

  it('turns on in high, flags only lit opaque meshes and refreshes at the bounded cadence', () => {
    const { renderer, sun, lit, glow, glass, shadow } = setup();
    shadow.frame(1 / 60, 'high', false);
    expect(renderer.shadowMap.enabled && sun.castShadow).toBe(true);
    expect(renderer.shadowMap.needsUpdate).toBe(true);
    expect([lit.castShadow, lit.receiveShadow, glow.castShadow, glass.castShadow]).toEqual([true, true, false, false]);
    let refreshes = 0;
    renderer.shadowMap.needsUpdate = false;
    for (let i = 0; i < 60; i++) {
      shadow.frame(1 / 60, 'high', false);
      if (renderer.shadowMap.needsUpdate) refreshes++;
      renderer.shadowMap.needsUpdate = false;
    }
    expect(refreshes).toBeLessThanOrEqual(Math.ceil(1 / SHADOW_UPDATE_SEC));
    expect(refreshes).toBeGreaterThan(0);
  });

  it('lets a flagged unlit mesh (a city building) cast but never receive', () => {
    const { root, glow, shadow } = setup();
    const building = new Mesh(new BoxGeometry(), new MeshBasicMaterial());
    markShadowCaster(building);
    root.add(building);
    shadow.frame(1 / 60, 'high', false);
    expect([building.castShadow, building.receiveShadow, glow.castShadow]).toEqual([true, false, false]);
  });

  it('switches off when the tier drops or XR starts, and cleans up', () => {
    const { renderer, sun, root, shadow } = setup();
    shadow.frame(1 / 60, 'high', false);
    shadow.frame(1 / 60, 'high', true);
    expect(renderer.shadowMap.enabled || sun.castShadow).toBe(false);
    shadow.dispose();
    expect(sun.target.parent).not.toBe(root);
  });
});
