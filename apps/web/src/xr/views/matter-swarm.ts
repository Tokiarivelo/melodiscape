/**
 * Many copies of one realistic model outside the note structures: street lamps, signals, fences, the animals of the zoo, the rides of
 * the funfair. It loads the file, gives each surface its matter, draws the copies by their distance (`lod-twins.ts`) and keeps one
 * matrix a copy. A model made before the matters is drawn as it always was, by one mesh.
 */
import { InstancedMesh, Matrix4, MeshStandardMaterial, Euler, Quaternion, Vector3, type BufferGeometry, type Color, type Material, type Object3D } from 'three';
import { LOD_REACH, LodTwins, lodGeometries } from '../shapes/lod-twins';
import { modelDetailOf } from '../shapes/lod';
import { matterProp } from '../shapes/matter-building';
import { hasMatter } from '../shapes/matter-shading';
import { fitModel, loadModelGeometry, specOf } from '../shapes/model-catalog';
import { qualityStore } from '../quality-tier';

/** Units of the town in one real metre: the 4.26 m car is 0.17 long. */
export const TOWN_METRE = 0.04;

export interface SwarmOptions {
  /** Drawn until the file is there (and when it never comes), in units of the town. */
  readonly standIn?: { readonly geometry: BufferGeometry; readonly material: Material };
  /** The clock of the song, for leaves, screens, holograms and propellers. */
  readonly time?: { value: number };
  /** Real metres up to which the first and the second level of detail are drawn; the rule of the render tier without it. */
  readonly reach?: readonly [number, number];
  /** Nothing is drawn beyond the second reach. */
  readonly gone?: boolean;
}

export class MatterSwarm {
  /** Holds the matrices; what is seen is its twins, or itself for an older model. */
  readonly mesh: InstancedMesh;
  private twins: LodTwins | null = null;
  private side = 0;
  private count_ = 0;
  private readonly spans: Float32Array;
  private readonly place_: Float32Array;
  private readonly m = new Matrix4();
  private readonly q = new Quaternion();
  private readonly turn = new Euler();
  private readonly at = new Vector3();
  private readonly s = new Vector3();
  private disposed = false;
  private readonly owned: { dispose(): void }[] = [];

  constructor(parent: Object3D, readonly kind: string, readonly capacity: number, { standIn, time = { value: 0 }, reach, gone = false }: SwarmOptions = {}) {
    this.mesh = new InstancedMesh(standIn?.geometry, standIn?.material ?? new MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0 }), capacity);
    this.mesh.name = kind;
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    this.mesh.visible = standIn !== undefined;
    this.owned.push(this.mesh.geometry, this.mesh.material as Material);
    this.spans = new Float32Array(capacity);
    this.place_ = new Float32Array(capacity * 6);
    parent.add(this.mesh);
    const spec = specOf(kind)!;
    void loadModelGeometry(kind, undefined, modelDetailOf(qualityStore.quality)).then((raw) => {
      if (!raw || this.disposed) return;
      this.mesh.visible = true;
      raw.computeBoundingBox();
      const box = raw.boundingBox!;
      this.side = Math.max(box.max.x - box.min.x, box.max.z - box.min.z);
      if (hasMatter(raw)) {
        const { geometry, layers, side } = matterProp(raw, { ...spec, scale: 1 }, 1, 1, time, kind, true);
        this.mesh.geometry = lodGeometries(geometry)[2]; // for the pointer only
        this.twins = new LodTwins(this.mesh, layers, side, reach ?? LOD_REACH[qualityStore.quality], parent, null, gone);
        this.owned.push(...layers.map((l) => l.material));
      } else {
        this.mesh.geometry = fitModel(raw, { ...spec, scale: 1 }, 1, 1);
        this.owned.push(this.mesh.geometry);
      }
      for (let i = 0; i < this.capacity; i += 1) this.write(i);
      this.sync();
    });
  }

  get count(): number {
    return this.count_;
  }

  set count(n: number) {
    this.count_ = Math.min(n, this.capacity);
    this.mesh.count = this.count_;
  }

  /** Stands copy `i` at (x, y, z), turned by `yaw`. `span`: its longest side in units of the town; without it, its real size (times `size`). `yaw` is an angle about the up axis;
   * `pitch` lifts the nose (+x), `roll` leans the copy to its right. */
  place(i: number, x: number, y: number, z: number, yaw: number, { span = 0, size = 1, pitch = 0, roll = 0 }: { span?: number; size?: number; pitch?: number; roll?: number } = {}): void {
    this.place_.set([x, y, z, yaw, pitch, roll], i * 6);
    this.spans[i] = span > 0 ? span : -size;
    this.write(i);
  }

  tint(i: number, color: Color): void {
    this.mesh.setColorAt(i, color);
    this.mesh.instanceColor!.needsUpdate = true;
  }

  private write(i: number): void {
    const [x, y, z, yaw, pitch, roll] = this.place_.subarray(i * 6, i * 6 + 6) as unknown as [number, number, number, number, number, number];
    const span = this.spans[i]!;
    const scale = this.side === 0 ? (span < 0 ? -span : span) : span > 0 ? span : -span * this.side * TOWN_METRE;
    this.m.compose(this.at.set(x, y, z), this.q.setFromEuler(this.turn.set(roll, yaw, pitch, 'YZX')), this.s.setScalar(scale));
    this.mesh.setMatrixAt(i, this.m);
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  /** Once a picture: which copy is drawn with how much detail. */
  sync(): void {
    this.twins?.sync();
  }

  /** The meshes this swarm draws with. */
  drawCalls(): number {
    return this.twins ? this.twins.meshes.filter((m) => m.visible).length : 1;
  }

  dispose(): void {
    this.disposed = true;
    this.twins?.dispose();
    this.mesh.removeFromParent();
    this.mesh.dispose();
    for (const d of this.owned) d.dispose();
  }
}
