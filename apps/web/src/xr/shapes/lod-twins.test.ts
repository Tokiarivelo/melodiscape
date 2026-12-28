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

describe('what is outside the picture', () => {
  /** A ring of posts round the viewer, one of them a tower ahead whose foot is out of the picture. */
  const ring = () => {
    const root = new Scene();
    const source = new InstancedMesh(new BoxGeometry(1, 1, 1).translate(0, 0.5, 0), new MeshBasicMaterial(), 12);
    for (let i = 0; i < 12; i += 1) source.setMatrixAt(i, new Matrix4().makeRotationY(i).setPosition(Math.sin((i * Math.PI) / 6) * 40, 0, -Math.cos((i * Math.PI) / 6) * 40));
    source.setMatrixAt(1, new Matrix4().makeScale(1, 60, 1).setPosition(2, -30, -20));
    const twins = new LodTwins(source, [{ geometry: source.geometry, material: new MeshBasicMaterial() }], 1, [5, 160], root);
    const camera = new PerspectiveCamera(50, 0.5, 0.1, 1000);
    camera.updateMatrixWorld();
    const drawn = (renderer: object | null): number => {
      for (const o of root.children as Mesh[]) o.onBeforeRender(renderer as never, root, camera, o.geometry, o.material as never, null as never);
      twins.sync();
      return twins.meshes.reduce((n, m) => n + (m.visible ? m.count : 0), 0);
    };
    return { root, source, camera, drawn };
  };
  const plain = { shadowMap: { enabled: false }, xr: { isPresenting: false } };

  it('is not drawn, and comes back when the viewer turns round', () => {
    const { camera, drawn } = ring();
    expect(drawn(plain)).toBe(2); // the post ahead and the tower
    camera.lookAt(0, 0, 40);
    camera.updateMatrixWorld();
    expect(drawn(plain)).toBe(1);
  });

  it('is drawn where it may cast a shadow into the picture, or into the other eye', () => {
    const { drawn } = ring();
    expect(drawn({ ...plain, shadowMap: { enabled: true } })).toBe(12);
    expect(drawn({ ...plain, xr: { isPresenting: true } })).toBe(12);
  });

  it('knows where the town is even when the source was taken out of the scene', () => {
    const { root, source, drawn } = ring();
    source.removeFromParent();
    root.position.set(0, 0, 500);
    root.updateMatrixWorld();
    source.matrixWorld.identity();
    expect(drawn(plain)).toBe(0);
  });
});
