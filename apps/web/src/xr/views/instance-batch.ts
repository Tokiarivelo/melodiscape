/**
 * Headset tier (`low`): every model of one kind in one draw call. The structure view keeps writing its InstancedMeshes
 * (one per building model, tree species or car body: one draw call each, per eye in VR); an `InstanceBatch` takes them out
 * of the scene and draws their live instances with one `BatchedMesh` (`WEBGL_multi_draw`), same material, same matrices
 * and colours. Shaders reach the instance through `MW_INSTANCE_*` (`shapes/instance-glsl.ts`), so they work for both.
 */
import {
  BatchedMesh,
  BufferAttribute,
  Color,
  Matrix4,
  type BufferGeometry,
  type InstancedMesh,
  type Material,
  type Object3D,
} from 'three';

let multiview: boolean | null = null;

/**
 * Whether this browser draws both eyes in one call (`OCULUS_multiview`, Quest Browser; super-three takes its multiview
 * path with it). Asked once, on a throwaway context.
 */
export function browserHasMultiview(): boolean {
  if (multiview !== null) return multiview;
  multiview = false;
  if (typeof document === 'undefined' || typeof navigator === 'undefined' || /jsdom/i.test(navigator.userAgent)) return multiview;
  try {
    const gl = document.createElement('canvas').getContext('webgl2');
    multiview = !!gl?.getExtension('OCULUS_multiview');
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
  } catch {
    multiview = false;
  }
  return multiview;
}

/**
 * Batch the models of a kind at the headset tier, unless the browser has multiview: there both eyes already cost one call,
 * and multiview with multi-draw is not checked on a headset yet (spec 16 design.md § Batched models).
 */
export function batchingWanted(quality: 'high' | 'low'): boolean {
  return quality === 'low' && !browserHasMultiview();
}

/** Copies of `geometries` that a BatchedMesh accepts together: the same attributes (missing ones filled), all indexed. */
export function batchableGeometries(geometries: readonly BufferGeometry[]): BufferGeometry[] {
  const sizes = new Map<string, number>();
  for (const g of geometries) for (const [name, attr] of Object.entries(g.attributes)) sizes.set(name, Math.max(sizes.get(name) ?? 0, attr.itemSize));
  return geometries.map((g) => {
    const count = g.getAttribute('position').count;
    const out = g.clone();
    for (const name of Object.keys(out.attributes)) out.deleteAttribute(name);
    out.morphAttributes = {};
    for (const [name, size] of sizes) {
      const source = g.getAttribute(name);
      const data = new Float32Array(count * size);
      for (let i = 0; i < count; i += 1) {
        for (let k = 0; k < size; k += 1) {
          // A missing colour is white (the instance colour alone), a missing alpha opaque, anything else zero.
          data[i * size + k] = source && k < source.itemSize ? source.getComponent(i, k) : name === 'color' ? 1 : 0;
        }
      }
      out.setAttribute(name, new BufferAttribute(data, size));
    }
    if (!g.index) {
      const index = new Uint32Array(count);
      for (let i = 0; i < count; i += 1) index[i] = i;
      out.setIndex(new BufferAttribute(index, 1));
    }
    return out;
  });
}

const vertexCount = (g: BufferGeometry): number => g.getAttribute('position').count;
const indexCount = (g: BufferGeometry): number => g.index?.count ?? vertexCount(g);

export class InstanceBatch {
  /** The draw: rebuilt when a source changes its geometry (a model has loaded). */
  mesh: BatchedMesh | null = null;
  private sources: InstancedMesh[] = [];
  private geometryIds: number[] = [];
  /** BatchedMesh instance ids made so far, reused frame after frame (hidden when not needed). */
  private ids: number[] = [];
  private signature = '';
  private pending = false;
  private readonly m = new Matrix4();
  private readonly c = new Color();

  constructor(
    private readonly parent: Object3D,
    private readonly name: string,
    private readonly material: Material,
    private readonly capacity: number,
    /** Called (after the frame) when a source changed while nobody updates the batch: the owner regroups and syncs. */
    private readonly onStale: () => void = () => this.sync(),
  ) {}

  /** The meshes of the kind that share the batch's material; new ones leave the scene for the batch. */
  setSources(sources: readonly InstancedMesh[]): void {
    if (sources.length === this.sources.length && sources.every((s, i) => s === this.sources[i])) return;
    this.sources = [...sources];
    for (const s of this.sources) s.removeFromParent();
    this.signature = '';
  }

  /** Same meshes, geometries, visibility and material as when the batch was last built. */
  private shape(): string {
    return this.sources.map((s) => `${s.geometry.uuid}:${s.visible ? 1 : 0}:${s.material === this.material ? 1 : 0}`).join('|');
  }

  private rebuild(): void {
    this.dispose();
    const unique = [...new Set(this.sources.map((s) => s.geometry))];
    const ready = batchableGeometries(unique);
    const mesh = new BatchedMesh(
      this.capacity,
      ready.reduce((n, g) => n + vertexCount(g), 0),
      ready.reduce((n, g) => n + indexCount(g), 0),
      this.material,
    );
    mesh.name = this.name;
    mesh.frustumCulled = false; // instances grow from zero scale; the batch culls each instance itself
    mesh.sortObjects = false; // opaque models: no back-to-front sort every frame
    const ids = ready.map((g) => mesh.addGeometry(g));
    for (const g of ready) g.dispose();
    this.geometryIds = this.sources.map((s) => ids[unique.indexOf(s.geometry)]!);
    const first = this.sources[0];
    if (first) {
      Object.assign(mesh.userData, first.userData); // e.g. the sun-shadow caster flag
      mesh.renderOrder = first.renderOrder;
      mesh.castShadow = first.castShadow;
      mesh.receiveShadow = first.receiveShadow;
    }
    // A model that loads while the song is paused: the structure view does not run, the batch catches it before drawing.
    // BatchedMesh builds its draw list in its own onBeforeRender: keep it, run after the check.
    const draw = mesh.onBeforeRender.bind(mesh);
    mesh.onBeforeRender = (...args) => {
      // Not now: a rebuild would dispose the mesh being drawn. The new batch shows on the next frame.
      if (!this.pending && this.shape() !== this.signature) {
        this.pending = true;
        // Runs once the synchronous render has returned (not a timer: nothing here depends on time).
        queueMicrotask(() => {
          this.pending = false;
          if (this.mesh) this.onStale();
        });
      }
      draw(...args);
    };
    this.parent.add(mesh);
    this.mesh = mesh;
    this.signature = this.shape();
  }

  /** Copies the live instances (the first `count` of each visible source) into the batch. */
  sync(): void {
    if (this.sources.length === 0) return;
    if (!this.mesh || this.shape() !== this.signature) this.rebuild();
    const mesh = this.mesh!;
    let k = 0;
    this.sources.forEach((source, j) => {
      if (!source.visible || source.material !== this.material) return; // a mesh that changed material waits for its own batch
      const geometryId = this.geometryIds[j]!;
      for (let i = 0; i < source.count && k < this.capacity; i += 1, k += 1) {
        let id = this.ids[k];
        if (id === undefined) {
          id = mesh.addInstance(geometryId);
          this.ids.push(id);
        } else if (mesh.getGeometryIdAt(id) !== geometryId) mesh.setGeometryIdAt(id, geometryId);
        source.getMatrixAt(i, this.m);
        mesh.setMatrixAt(id, this.m);
        if (source.instanceColor) {
          source.getColorAt(i, this.c);
          mesh.setColorAt(id, this.c);
        }
        mesh.setVisibleAt(id, true);
      }
    });
    for (let i = k; i < this.ids.length; i += 1) mesh.setVisibleAt(this.ids[i]!, false);
  }

  /** Live instances drawn by the batch (for tests and the budget tally). */
  get drawn(): number {
    if (!this.mesh) return 0;
    let n = 0;
    for (const id of this.ids) if (this.mesh.getVisibleAt(id)) n += 1;
    return n;
  }

  dispose(): void {
    if (!this.mesh) return;
    this.mesh.removeFromParent();
    this.mesh.dispose();
    this.mesh = null;
    this.ids = [];
  }
}
