import { BoxGeometry, InstancedMesh, Matrix4, MeshBasicMaterial, Quaternion, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { portraitTrees } from './forest-cards';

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
