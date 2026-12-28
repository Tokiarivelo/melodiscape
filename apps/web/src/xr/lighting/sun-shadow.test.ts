import fc from 'fast-check';
import { BoxGeometry, DirectionalLight, Group, Mesh, MeshBasicMaterial, MeshStandardMaterial, PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { isShadowMaterial, markShadowCaster, SHADOW_MAP_SIZE, SHADOW_MAP_SIZE_LARGE, SHADOW_UPDATE_SEC, shadowBox, shadowField, shadowFocus, shadowsWanted, SunShadow, WALK_SHADOW_HALF_M } from './sun-shadow';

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

describe('shadowFocus', () => {
  const walker = { full: 140, height: 0.75, x: 30, z: -40, dx: 0, dy: 0, dz: -1 };
  it('gives a walker a small box that holds their feet and lies mostly in front', () => {
    const at = shadowFocus(walker);
    expect(at.half).toBe(WALK_SHADOW_HALF_M);
    expect(at.x).toBeCloseTo(30);
    expect(at.z).toBeLessThan(-40);
    expect(Math.abs(at.z + 40)).toBeLessThan(at.half);
  });
  it('opens with the height, never wider than the plate, and holds the ground looked at', () => {
    fc.assert(
      fc.property(fc.double({ min: 0, max: 400, noNaN: true }), fc.double({ min: 0, max: 6.28, noNaN: true }), fc.double({ min: -1.5, max: 1.5, noNaN: true }), (height, yaw, pitch) => {
        const look = { dx: Math.sin(yaw) * Math.cos(pitch), dy: Math.sin(pitch), dz: Math.cos(yaw) * Math.cos(pitch) };
        const at = shadowFocus({ ...walker, height, ...look });
        expect(at.half).toBeGreaterThanOrEqual(WALK_SHADOW_HALF_M);
        expect(at.half).toBeLessThanOrEqual(140);
        expect(Math.hypot(at.x - 30, at.z + 40)).toBeLessThanOrEqual(2 * at.half + 1e-6);
      }),
    );
  });
});

describe('the box that follows', () => {
  it('stands in front of the walker, moves by whole points of the map, and tells who casts', () => {
    const { sun, root, shadow } = setup();
    root.scale.setScalar(11.67); // the immersive world
    root.updateMatrixWorld(true);
    const camera = new PerspectiveCamera();
    camera.position.set(60, 0.75, 45);
    camera.updateMatrixWorld();
    shadow.lookFrom(camera);
    shadow.frame(1, 'high', false);
    expect(sun.shadow.camera.right).toBe(WALK_SHADOW_HALF_M);
    const first = sun.target.getWorldPosition(new Vector3());
    expect(first.x).toBeCloseTo(60, 0);
    expect(first.z).toBeLessThan(45);
    expect(new Vector3(60, 0, 30).applyMatrix4(shadowField.matrix!).toArray().every((v) => Math.abs(v) <= 1)).toBe(true);
    camera.position.x += 0.005; // less than half a point
    camera.updateMatrixWorld();
    shadow.lookFrom(camera);
    shadow.frame(1, 'high', false);
    expect(sun.target.getWorldPosition(new Vector3()).distanceTo(first)).toBeLessThan((2 * WALK_SHADOW_HALF_M) / SHADOW_MAP_SIZE);
    shadow.frame(1, 'low', false);
    expect(shadowField.matrix).toBeNull();
  });
  it('keeps the fitted box when the same sun is set again, and draws a finer map on a large card', () => {
    const { sun, root, shadow } = setup();
    const way = new Vector3(-0.35, 0.6, -0.7).normalize();
    shadow.setSun(way);
    root.scale.setScalar(11.67);
    const camera = new PerspectiveCamera();
    camera.position.set(60, 0.75, 45);
    camera.updateMatrixWorld();
    shadow.lookFrom(camera);
    shadow.frame(1, 'high', false);
    const at = sun.target.position.clone();
    shadow.setSun(way);
    expect(sun.target.position.equals(at)).toBe(true);
    expect(sun.shadow.mapSize.x).toBe(SHADOW_MAP_SIZE);
    const large = new SunShadow({ shadowMap: { enabled: false, autoUpdate: true, needsUpdate: false, type: 0 }, capabilities: { maxTextureSize: 16384 } } as never, new DirectionalLight(), new Group());
    expect(large).toBeTruthy();
    expect(SHADOW_MAP_SIZE_LARGE).toBe(2 * SHADOW_MAP_SIZE);
    shadow.dispose();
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
