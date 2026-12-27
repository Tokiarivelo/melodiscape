import { BoxGeometry, InstancedMesh, Matrix4, MeshBasicMaterial, PerspectiveCamera, Scene, type Mesh } from 'three';
import { describe, expect, it } from 'vitest';
import { LodTwins } from './lod-twins';

/** One box of one metre at the origin, whole up to 5 m, plain up to 160 m; what the renderer does with a mesh it draws. */
function scene(gone: boolean) {
  const root = new Scene();
  const source = new InstancedMesh(new BoxGeometry(), new MeshBasicMaterial(), 1);
  source.setMatrixAt(0, new Matrix4());
  root.add(source);
  const twins = new LodTwins(source, [{ geometry: new BoxGeometry(), material: new MeshBasicMaterial() }], 1, [5, 160], root, null, gone);
  const camera = new PerspectiveCamera();
  const picture = (z: number): string[] => {
    camera.position.set(0, 0, z);
    camera.updateMatrixWorld();
    twins.sync();
    const drawn = root.children.filter((o) => o !== source && o.visible) as Mesh[];
    for (const o of drawn) o.onBeforeRender(null as never, root, camera, o.geometry, o.material as never, null as never);
    return drawn.filter((o) => (o as InstancedMesh).isInstancedMesh).map((o) => o.name.split(':')[1]!);
  };
  return { root, source, twins, picture };
}

describe('twins of a model', () => {
  it('people behind windows: nothing far away, and they come back with the camera', () => {
    const { picture } = scene(true);
    picture(500); // the place of the camera is known from the next picture on
    expect(picture(500)).toEqual([]);
    picture(20);
    expect(picture(20)).toEqual(['mid']);
    picture(2);
    expect(picture(2)).toEqual(['near']);
  });

  it('anything else keeps its plain form at the horizon, and leaves nothing behind', () => {
    const { root, source, twins, picture } = scene(false);
    picture(500);
    expect(picture(500)).toEqual(['far']);
    twins.dispose();
    expect(root.children).toEqual([source]);
    const other = scene(true);
    other.twins.dispose();
    expect(other.root.children).toEqual([other.source]);
  });
});
