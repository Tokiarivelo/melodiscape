import { BoxGeometry, Color, Frustum, InstancedMesh, Matrix4, MeshBasicMaterial, PerspectiveCamera, Quaternion, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { forestMeshes, portraitTrees } from './forest-cards';

const placed = new InstancedMesh(new BoxGeometry(), new MeshBasicMaterial(), 7);
for (let i = 0; i < 7; i += 1) placed.setMatrixAt(i, new Matrix4().compose(new Vector3(i * 10, 0, -i), new Quaternion(), new Vector3(3, 5 + i, 3)));

describe('trees round the town on the light tier', () => {
  it('stands a portrait on every place, as high as the tree was, six triangles each', () => {
    const meshes = portraitTrees('tree', placed, 7)!;
    const seen: [number, number][] = [];
    const [m, p, q, s] = [new Matrix4(), new Vector3(), new Quaternion(), new Vector3()];
    for (const mesh of meshes) {
      expect(mesh.geometry.index!.count / 3).toBe(6);
      for (let i = 0; i < mesh.count; i += 1) {
        mesh.getMatrixAt(i, m);
        m.decompose(p, q, s);
        seen.push([p.x, Math.round(s.y * 1000) / 1000]);
      }
    }
    expect(seen.sort((a, b) => a[0] - b[0])).toEqual(Array.from({ length: 7 }, (_, i) => [i * 10, 5 + i]));
  });

  it('leaves alone what has no portrait', () => {
    expect(portraitTrees('bush', placed, 7)).toBeNull();
  });
});

describe('the woods of the mountains', () => {
  const trees = Array.from({ length: 5000 }, (_, i) => ({ x: 20 * Math.cos(i), y: 0, z: 20 * Math.sin(i), tall: 1 + (i % 3), haze: 0, pick: ((i * 0.618) % 1) }));

  it('stand each tree once, by sides of the town, so that those behind the viewer are not drawn', () => {
    const meshes = forestMeshes(trees, new Color(1, 1, 1));
    expect(meshes.reduce((n, m) => n + m.count, 0)).toBe(trees.length);
    const camera = new PerspectiveCamera(72, 0.6, 0.1, 100);
    camera.updateMatrixWorld();
    const seen = new Frustum().setFromProjectionMatrix(new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const drawn = meshes.filter((m) => m.frustumCulled && seen.intersectsObject(m)).reduce((n, m) => n + m.count, 0);
    expect(drawn).toBeGreaterThan(0);
    expect(drawn).toBeLessThan(0.6 * trees.length);
  });
});
