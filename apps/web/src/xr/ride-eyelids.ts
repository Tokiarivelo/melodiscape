import { BackSide, Mesh, MeshBasicMaterial, SphereGeometry, type Object3D } from 'three';

/** The dark in front of the eyes, on a screen and in a headset, while a vehicle shut in on all sides is put back on its route (`RidePilot.veil`). */
export class RideEyelids {
  /** Made the first time it is needed: most rides never are shut in. */
  private mesh: Mesh<SphereGeometry, MeshBasicMaterial> | null = null;

  /** `parent`: the scene, asked for when the lids are made. */
  constructor(private readonly parent: () => Object3D) {}

  private make(): Mesh<SphereGeometry, MeshBasicMaterial> {
    const mesh = new Mesh(new SphereGeometry(1, 12, 8), new MeshBasicMaterial({ color: 0x000000, side: BackSide, transparent: true, opacity: 0, depthTest: false, depthWrite: false, toneMapped: false, fog: false }));
    mesh.frustumCulled = false;
    mesh.renderOrder = 100_000;
    mesh.matrixAutoUpdate = false;
    mesh.matrixWorldAutoUpdate = false;
    // round the eye that looks, whichever it is, a little farther than the nearest thing it can see
    mesh.onBeforeRender = (_renderer, _scene, camera) => {
      const r = ('near' in camera ? Number(camera.near) : 0.1) * 4;
      mesh.matrixWorld.makeScale(r, r, r).setPosition(camera.matrixWorld.elements[12]!, camera.matrixWorld.elements[13]!, camera.matrixWorld.elements[14]!);
    };
    this.parent().add(mesh);
    return mesh;
  }

  /** `dark`: 0 open, 1 shut. */
  update(dark: number): void {
    if (dark > 0) this.mesh ??= this.make();
    if (!this.mesh) return;
    this.mesh.visible = dark > 0;
    this.mesh.material.opacity = Math.min(1, dark);
  }

  dispose(): void {
    this.mesh?.removeFromParent();
    this.mesh?.geometry.dispose();
    this.mesh?.material.dispose();
    this.mesh = null;
  }
}
