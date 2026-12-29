import { BoxGeometry, Frustum, Matrix4, Mesh, MeshBasicMaterial, PerspectiveCamera, PlaneGeometry, Scene } from 'three';
import { describe, expect, it } from 'vitest';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { drawByTiles, thickness, tiledMeshes, tilesOf, welded } from './tiled-mesh';

/** A deck of 80 m, 3 m thick, and a rail of 10 cm on it. */
const viaduct = () => mergeGeometries([new BoxGeometry(80, 3, 8, 8, 1, 1), new BoxGeometry(80, 0.1, 0.1, 8, 1, 1).translate(0, 1.55, 0)]);

describe('a large shape cut into tiles', () => {
  it('keeps every triangle, once', () => {
    const whole = viaduct();
    const tiles = tilesOf(whole, 4);
    expect(tiles.length).toBeGreaterThan(3);
    expect(tiles.reduce((n, t) => n + t.index!.count, 0)).toBe(whole.index!.count);
    for (const t of tiles) expect(Math.max(...t.index!.array)).toBe(t.getAttribute('position').count - 1);
  });

  it('knows how thick each piece is, also when no corner is shared', () => {
    const loose = viaduct().toNonIndexed();
    loose.setIndex(Array.from({ length: loose.getAttribute('position').count }, (_, i) => i));
    const thick = thickness(welded(loose), loose.getAttribute('position'));
    expect(Math.min(...thick)).toBeCloseTo(0.1);
    expect(Math.max(...thick)).toBeCloseTo(8);
  });

  it('leaves out from afar what is finer than a pixel, and nothing up close', () => {
    const whole = viaduct();
    const all = whole.index!.count;
    const meshes = tiledMeshes(whole, new MeshBasicMaterial(), [{ from: 100, thin: 0.15 }, { from: 1000, thin: 5 }], 4);
    const camera = new PerspectiveCamera();
    const drawn = (z: number, scale = 1): number => {
      camera.position.z = z;
      camera.updateMatrixWorld();
      for (const m of meshes) {
        m.scale.setScalar(scale);
        m.updateMatrix(); // a tile does not look by itself whether it was moved
        m.updateMatrixWorld();
        m.onBeforeRender(null as never, new Scene(), camera, m.geometry, m.material as never, null as never);
      }
      return meshes.reduce((n, m) => n + m.geometry.drawRange.count, 0);
    };
    expect(drawn(20)).toBe(all);
    const far = drawn(300);
    expect(far).toBeGreaterThan(0);
    expect(far).toBeLessThan(all * 0.6);
    expect(drawn(3000)).toBeLessThan(far);
    expect(drawn(3000, 10)).toBe(far); // in a town drawn ten times larger
  });
});

describe('a whole ground drawn by tiles', () => {
  const ground = () => new Mesh(new PlaneGeometry(100, 100, 20, 20).rotateX(-Math.PI / 2), new MeshBasicMaterial());

  it('draws each triangle once, from the vertices of the ground, and only what the camera sees', () => {
    const mesh = ground();
    const { material } = mesh;
    drawByTiles(mesh, material, 5);
    const tiles = mesh.children as Mesh[];
    expect(tiles.reduce((n, t) => n + t.geometry.index!.count, 0)).toBe(mesh.geometry.index!.count);
    expect(new Set(tiles.map((t) => t.geometry.getAttribute('position')))).toEqual(new Set([mesh.geometry.getAttribute('position')]));
    expect((mesh.material as MeshBasicMaterial).visible).toBe(false);
    const camera = new PerspectiveCamera(50, 1, 0.1, 500);
    camera.position.set(0, 1, 0);
    camera.updateMatrixWorld();
    const seen = new Frustum().setFromProjectionMatrix(new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const drawn = tiles.filter((t) => seen.intersectsObject(t)).length;
    expect(drawn).toBeGreaterThan(2);
    expect(drawn).toBeLessThan(18);
  });

  it('begins again without leaving the old tiles', () => {
    const mesh = ground();
    const { material } = mesh;
    drawByTiles(mesh, material, 5);
    drawByTiles(mesh, material, 2);
    expect(mesh.children.length).toBeLessThanOrEqual(9); // 25 and more before
  });
});
