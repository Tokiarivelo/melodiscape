import { Mesh, PerspectiveCamera, Scene, Vector3, type WebGLRenderer } from 'three';
import { describe, expect, it } from 'vitest';
import { RideEyelids } from './ride-eyelids';

describe('RideEyelids', () => {
  it('is not drawn while the eyes are open, and stands round the eye when they shut', () => {
    const scene = new Scene();
    const lids = new RideEyelids(() => scene);
    lids.update(0);
    expect(scene.children).toHaveLength(0); // nothing is made before it is needed
    lids.update(0.5);
    const mesh = scene.children[0] as Mesh;
    expect(mesh.visible).toBe(true);
    lids.update(0);
    expect(mesh.visible).toBe(false);
    const eye = new PerspectiveCamera(60, 1, 0.2, 100);
    eye.position.set(3, 4, 5);
    eye.updateMatrixWorld();
    mesh.onBeforeRender({} as WebGLRenderer, scene, eye, mesh.geometry, mesh.material as never, null as never);
    expect(new Vector3().setFromMatrixPosition(mesh.matrixWorld).toArray()).toEqual([3, 4, 5]);
    expect(new Vector3().setFromMatrixScale(mesh.matrixWorld).x).toBeGreaterThan(eye.near);
    lids.dispose();
    expect(scene.children).toHaveLength(0);
  });
});
