import fc from 'fast-check';
import { ArrayCamera, BoxGeometry, Color, InstancedMesh, Matrix4, MeshBasicMaterial, PerspectiveCamera, Quaternion, Scene, Vector3, type Mesh } from 'three';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { NO_SHADOW_FLAG, shadowField } from '../lighting/sun-shadow';
import { cullTwins, LodTwins } from './lod-twins';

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

describe('instances out of the picture', () => {
  beforeEach(() => {
    shadowField.on = true;
    shadowField.version += 1;
  });
  afterEach(() => {
    shadowField.on = false;
    shadowField.matrix = null;
  });
  /** Five boxes on a line along x, 100 m apart; the camera looks at the one it stands before. */
  const town = (culls = true) => {
    const root = new Scene();
    if (culls) cullTwins(root);
    const source = new InstancedMesh(new BoxGeometry(), new MeshBasicMaterial(), 5);
    for (let i = 0; i < 5; i += 1) {
      source.setMatrixAt(i, new Matrix4().makeTranslation(i * 100, 0, 0));
      source.setColorAt(i, new Color(i, 0, 0));
    }
    source.instanceMatrix.needsUpdate = true;
    root.add(source);
    const twins = new LodTwins(source, [{ geometry: new BoxGeometry(), material: new MeshBasicMaterial() }], 1, [1000, 2000], root);
    const shown = twins.meshes[2]!; // the place of the camera is not known yet: every box is at its plainest
    const picture = (...cameras: PerspectiveCamera[]): number[] => {
      twins.sync();
      root.updateMatrixWorld();
      const camera = cameras.length > 1 ? new ArrayCamera(cameras) : cameras[0]!;
      root.onBeforeRender(null as never, root, camera, null as never, null as never, null as never);
      return Array.from({ length: shown.count }, (_, k) => shown.instanceMatrix.array[k * 16 + 12]! / 100);
    };
    /** What the sun draws when its map is made again at that picture. */
    const inShadowMap = (): number[] => {
      const none = [null, null, null, null, null, null, null] as never[] as [never, never, never, never, never, never, never];
      return (root.children.filter((o) => o.name.endsWith(':shadow') && o.visible) as InstancedMesh[]).flatMap((mesh) => {
        expect(mesh.count).toBe(0); // never in the picture
        mesh.onBeforeShadow(...none);
        const at = Array.from({ length: mesh.count }, (_, k) => mesh.instanceMatrix.array[k * 16 + 12]! / 100);
        mesh.onAfterShadow(...none);
        expect(mesh.count).toBe(0);
        return at;
      });
    };
    return { source, twins, shown, picture, inShadowMap };
  };
  const eyeAt = (x: number, yaw = 0): PerspectiveCamera => {
    const camera = new PerspectiveCamera(50, 1, 0.1, 5000);
    camera.position.set(x, 0, 20);
    camera.rotation.y = yaw;
    camera.updateMatrixWorld();
    return camera;
  };
  const all = [0, 1, 2, 3, 4];

  it('only what the camera of this very picture sees is drawn, in the order of the source, with its colour', () => {
    const { shown, picture } = town();
    expect(picture(eyeAt(200))).toEqual([2]);
    expect(shown.instanceColor!.getX(0)).toBe(2);
    expect(picture(eyeAt(300))).toEqual([3]); // no picture late
    expect(picture(eyeAt(200, Math.PI))).toEqual([]);
    expect(shown.visible).toBe(true); // still there for the shadow map
  });

  it('the shadow map gets every instance, seen or not', () => {
    const { picture, inShadowMap } = town();
    picture(eyeAt(200));
    expect(inShadowMap()).toEqual(all);
  });

  it('a shadow map fitted round the viewer gets what stands in its box, no more', () => {
    const { shown, picture, inShadowMap } = town();
    const box = eyeAt(300); // the box of the sun holds the last one only
    shadowField.matrix = new Matrix4().multiplyMatrices(box.projectionMatrix, box.matrixWorldInverse);
    expect(picture(eyeAt(200))).toEqual([2]);
    expect(inShadowMap()).toEqual([3]);
    expect(picture(eyeAt(200))).toEqual([2]); // the picture itself is not changed by it
    expect(shown.userData[NO_SHADOW_FLAG]).toBe(true); // its caster does it
  });

  it('a headset draws what either eye sees', () => {
    expect(town().picture(eyeAt(100), eyeAt(300))).toEqual([1, 3]);
  });

  it('a box at the edge of the picture is kept, and an instance that moved is found again', () => {
    const { source, picture } = town();
    expect(picture(eyeAt(210.2))).toEqual([2]); // half of it is out of the picture
    source.setMatrixAt(4, new Matrix4().makeTranslation(210, 0, 0));
    source.instanceMatrix.needsUpdate = true;
    expect(picture(eyeAt(210.2))).toEqual([2, 2.1]);
  });

  it('nothing is written again while nothing moves', () => {
    const { shown, picture } = town();
    picture(eyeAt(200));
    const { version } = shown.instanceMatrix;
    picture(eyeAt(200));
    expect(shown.instanceMatrix.version).toBe(version);
    picture(eyeAt(200, 0.01));
    expect(shown.instanceMatrix.version).toBe(version + 1);
  });

  it('knows where the town is even when the source was taken out of the scene', () => {
    const { source, picture } = town();
    source.removeFromParent();
    source.matrixWorld.makeTranslation(0, 0, 9000);
    expect(picture(eyeAt(200))).toEqual([2]);
  });

  it('what is smaller than a speck is not drawn, and comes back when the visitor does', () => {
    const { source, twins, picture } = town();
    source.setMatrixAt(2, new Matrix4().makeScale(0.001, 0.001, 0.001).setPosition(200, 0, 0));
    source.count = 3;
    source.instanceMatrix.needsUpdate = true;
    const drawn = (z: number): number => {
      const camera = eyeAt(200);
      camera.position.z = z;
      camera.updateMatrixWorld();
      for (let k = 0; k < 2; k += 1) { // where the camera is, is known from the picture before
        picture(camera);
        for (const m of twins.meshes) if (m.visible) m.onBeforeRender(null as never, null as never, camera, null as never, null as never, null as never);
      }
      return twins.meshes.reduce((n, m) => n + (m.visible ? m.count : 0), 0);
    };
    expect(drawn(20)).toBe(0);
    expect(drawn(0.5)).toBe(1);
  });

  it('the sun draws the lists made beforehand: the finer one near the viewer, the lighter one further off, never the whole model', () => {
    const geometry = new BoxGeometry(1, 1, 1, 4, 4, 4); // 192 triangles
    geometry.userData.lods = [90, 60, 30, 12].map((n) => Uint32Array.from(geometry.index!.array.slice(0, n * 3)));
    const root = new Scene();
    cullTwins(root);
    const source = new InstancedMesh(geometry, new MeshBasicMaterial(), 2);
    [10, 900].forEach((z, i) => source.setMatrixAt(i, new Matrix4().makeTranslation(200, 0, -z)));
    const twins = new LodTwins(source, [{ geometry, material: new MeshBasicMaterial() }], 1, [100, 400], root);
    const camera = eyeAt(200);
    for (let k = 0; k < 2; k += 1) { // where the camera is, is known from the picture before
      twins.sync();
      root.onBeforeRender(null as never, root, camera, null as never, null as never, null as never);
      for (const m of twins.meshes) if (m.visible) m.onBeforeRender(null as never, null as never, camera, null as never, null as never, null as never);
      shadowField.version += 1;
    }
    const cast = (root.children.filter((o) => o.name.endsWith(':shadow') && o.visible) as InstancedMesh[]).map((m) => m.geometry.index!.count / 3);
    expect(cast).toEqual([60, 30]);
    twins.dispose();
  });

  it('a scene that does not cull draws them all', () => {
    const { shown, twins } = town(false);
    twins.sync();
    expect(shown.count).toBe(5);
  });

  it('every instance the camera can see is drawn, wherever it stands and however it is turned (property)', () => {
    fc.assert(
      fc.property(
        fc.array(fc.record({ x: fc.integer({ min: -60, max: 60 }), y: fc.integer({ min: -20, max: 20 }), z: fc.integer({ min: -60, max: 60 }), turn: fc.integer({ min: 0, max: 6 }), size: fc.integer({ min: 1, max: 9 }) }), { minLength: 1, maxLength: 12 }),
        fc.integer({ min: 0, max: 62 }),
        (boxes, look) => {
          const root = new Scene();
          cullTwins(root);
          root.scale.setScalar(0.5);
          const source = new InstancedMesh(new BoxGeometry(1, 3, 1), new MeshBasicMaterial(), boxes.length);
          boxes.forEach((b, i) => source.setMatrixAt(i, new Matrix4().compose(new Vector3(b.x, b.y, b.z), new Quaternion().setFromAxisAngle(new Vector3(0.6, 0.8, 0), b.turn), new Vector3().setScalar(b.size))));
          root.add(source);
          const twins = new LodTwins(source, [{ geometry: source.geometry, material: new MeshBasicMaterial() }], 1, [1e6, 2e6], root);
          const camera = new PerspectiveCamera(60, 1.6, 0.1, 5000);
          camera.rotation.y = look / 10;
          camera.updateMatrixWorld();
          root.updateMatrixWorld();
          twins.sync();
          root.onBeforeRender(null as never, root, camera, null as never, null as never, null as never);
          const mesh = twins.meshes[2]!;
          const drawn = new Set(Array.from({ length: mesh.count }, (_, k) => mesh.instanceMatrix.array.slice(k * 16, k * 16 + 16).join()));
          const position = source.geometry.getAttribute('position');
          const m = new Matrix4();
          const seen = boxes.every((_, i) => {
            source.getMatrixAt(i, m);
            const inPicture = Array.from({ length: position.count }).some((__, v) => {
              const p = new Vector3().fromBufferAttribute(position, v).applyMatrix4(m).applyMatrix4(root.matrixWorld).project(camera);
              return Math.abs(p.x) <= 1 && Math.abs(p.y) <= 1 && Math.abs(p.z) <= 1;
            });
            return !inPicture || drawn.has(Array.from(m.elements, Math.fround).join());
          });
          twins.dispose();
          return seen;
        },
      ),
    );
  });
});
