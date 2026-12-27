/**
 * Detailed models that repeat all over a town, drawn at the detail their distance deserves. The view fills one InstancedMesh as it
 * always did (the source, itself not drawn); its instances are then dealt out to three twins: everything up close, without
 * the bars and handles further off, the bare volumes at the horizon. The three share the vertices of the file: only the list of
 * triangles changes, sorted by the `_lod` number that `scripts/blender/real_kit.py` gives each part. A tree has a fourth twin: beyond
 * `CARD_REACH` it is its own portrait on crossed cards (`tree-cards.ts`).
 */
import { BufferAttribute, BufferGeometry, InstancedBufferAttribute, InstancedMesh, Mesh, MeshBasicMaterial, Vector3, type Camera, type Material, type Object3D } from 'three';
import { LOD_ATTRIBUTE, WHO_ATTRIBUTE } from './matter-shading';

/** Up to how many real metres of the model each level is drawn (the last one goes on for ever), by render tier. */
export const LOD_REACH = { high: [90, 380], low: [30, 150] } as const;
export const LOD_LEVELS = 3;
/** The `_lod` of a stand-in: a plain volume drawn in place of the whole model everywhere but up close (cars, animals). */
const STAND_IN = 3;
/** From how many real metres a tree is drawn as cards. */
export const CARD_REACH = { high: 170, low: 60 } as const;

/** `[near, mid, far]`: the same vertices, fewer and fewer triangles. A geometry without the attribute gives itself three times. */
export function lodGeometries(geometry: BufferGeometry): [BufferGeometry, BufferGeometry, BufferGeometry] {
  const rank = geometry.getAttribute(LOD_ATTRIBUTE);
  if (!rank) return [geometry, geometry, geometry];
  const count = geometry.index ? geometry.index.count : rank.count;
  const at = (i: number): number => (geometry.index ? geometry.index.getX(i) : i);
  const lists: [number[], number[], number[]] = [[], [], []];
  for (let i = 0; i + 2 < count; i += 3) {
    const r = Math.round(rank.getX(at(i)));
    for (let level = 0; level < LOD_LEVELS; level += 1) if (r === STAND_IN ? level > 0 : r <= LOD_LEVELS - 1 - level) lists[level]!.push(at(i), at(i + 1), at(i + 2));
  }
  const Index = rank.count > 65535 ? Uint32Array : Uint16Array;
  return lists.map((list) => {
    const g = new BufferGeometry();
    for (const [name, a] of Object.entries(geometry.attributes)) if (name !== LOD_ATTRIBUTE) g.setAttribute(name, a);
    g.setIndex(new BufferAttribute(new Index(list), 1));
    g.boundingBox = geometry.boundingBox;
    g.boundingSphere = geometry.boundingSphere;
    return g;
  }) as [BufferGeometry, BufferGeometry, BufferGeometry];
}

export interface TwinLayer {
  readonly geometry: BufferGeometry;
  readonly material: Material;
  /** The panes are drawn after the walls and cast no shadow. */
  readonly glass?: boolean;
  /** Draws the shadow of a material that cuts holes in its surface (leaves). */
  readonly shadow?: Material;
}

/** The portrait that stands for the whole model beyond `from` metres. */
export interface TwinCard extends TwinLayer {
  readonly from: number;
}

/** Drawn by nobody: the source keeps the matrices (and answers the pointer), its twins are what is seen. */
const UNSEEN = new MeshBasicMaterial({ visible: false });
const eye = new Vector3();
/** A mesh of no triangle: it costs no draw call but is told of every picture, when all the levels are empty. */
const NO_TRIANGLE = new BufferGeometry();
NO_TRIANGLE.setAttribute('position', new BufferAttribute(new Float32Array(9), 3));
NO_TRIANGLE.setDrawRange(0, 0);
const BLANK = new MeshBasicMaterial({ colorWrite: false, depthWrite: false });

export class LodTwins {
  private readonly levels: InstancedMesh[][];
  /** Where the camera was at the last picture, in the world; `null` before the first one. */
  private camera: Vector3 | null = null;
  private readonly watch: Mesh | null = null;

  /** `side`: real length (metres) of one unit of the source along x. */
  constructor(
    readonly source: InstancedMesh,
    layers: readonly TwinLayer[],
    private readonly side: number,
    private readonly reach: readonly [number, number],
    parent: Object3D,
    private readonly card: TwinCard | null = null,
    /** Beyond the second reach nothing is drawn: people behind the windows of an aircraft. */
    private readonly gone = false,
  ) {
    const capacity = source.instanceMatrix.count;
    const split = layers.map((layer) => lodGeometries(layer.geometry));
    const seen = (_renderer: unknown, _scene: unknown, camera: Camera): void => {
      (this.camera ??= new Vector3()).setFromMatrixPosition(camera.matrixWorld);
    };
    if (gone) { // out of reach nothing is drawn: without it the twins would never hear that the camera has come back
      this.watch = new Mesh(NO_TRIANGLE, BLANK);
      this.watch.name = `${source.name}:watch`;
      this.watch.frustumCulled = false;
      this.watch.onBeforeRender = seen;
      parent.add(this.watch);
    }
    this.levels = Array.from({ length: LOD_LEVELS + (card ? 1 : 0) }, (_, level) =>
      (level < LOD_LEVELS ? layers : [card!]).map((layer, n) => {
        const mesh = new InstancedMesh(level < LOD_LEVELS ? split[n]![level]! : layer.geometry, layer.material, capacity);
        mesh.name = `${source.name}:${['near', 'mid', 'far', 'card'][level]}${layer.glass ? ':glass' : ''}`;
        if (layer.material.userData.mwWho) mesh.geometry.setAttribute(WHO_ATTRIBUTE, new InstancedBufferAttribute(new Float32Array(capacity), 1));
        if (layer.shadow) mesh.customDepthMaterial = layer.shadow;
        mesh.frustumCulled = false;
        mesh.count = 0;
        if (layer.glass) mesh.renderOrder = 2;
        mesh.onBeforeRender = seen;
        parent.add(mesh);
        return mesh;
      }),
    );
    source.material = UNSEEN;
  }

  /** The meshes that are drawn, near to far. */
  get meshes(): readonly InstancedMesh[] {
    return this.levels.flat();
  }

  /** Deals the instances of the source out to the levels, by their distance to the camera of the last picture. */
  sync(): void {
    const { source } = this;
    const from = source.instanceMatrix.array as Float32Array;
    const colors = source.instanceColor?.array as Float32Array | undefined;
    const local = this.camera ? source.worldToLocal(eye.copy(this.camera)) : null;
    const counts = this.levels.map(() => 0);
    for (let i = 0; i < source.count && source.visible; i += 1) {
      const o = i * 16;
      const unit = Math.hypot(from[o]!, from[o + 1]!, from[o + 2]!) / this.side; // one real metre of this building, in the units of the town
      const metres = local && unit > 0 ? Math.hypot(from[o + 12]! - local.x, from[o + 13]! - local.y, from[o + 14]! - local.z) / unit : Infinity;
      const level = this.card && metres >= this.card.from ? LOD_LEVELS : metres < this.reach[0] ? 0 : metres < this.reach[1] ? 1 : 2;
      if (this.gone && level === 2) continue;
      const to = counts[level]!;
      counts[level] = to + 1;
      for (const mesh of this.levels[level]!) {
        (mesh.instanceMatrix.array as Float32Array).set(from.subarray(o, o + 16), to * 16);
        const who = mesh.geometry.getAttribute(WHO_ATTRIBUTE) as InstancedBufferAttribute | undefined;
        if (who) who.array[to] = i;
        if (colors) {
          const tint = (mesh.instanceColor ??= new InstancedBufferAttribute(new Float32Array(mesh.instanceMatrix.count * 3), 3));
          (tint.array as Float32Array).set(colors.subarray(i * 3, i * 3 + 3), to * 3);
        }
      }
    }
    this.levels.forEach((meshes, level) => {
      for (const mesh of meshes) {
        mesh.count = counts[level]!;
        mesh.visible = mesh.count > 0;
        if (!mesh.visible) continue;
        for (const [attribute, size] of [[mesh.instanceMatrix, 16], [mesh.instanceColor, 3], [mesh.geometry.getAttribute(WHO_ATTRIBUTE) as InstancedBufferAttribute | undefined, 1]] as const) {
          if (!attribute) continue;
          attribute.clearUpdateRanges();
          attribute.addUpdateRange(0, mesh.count * size);
          attribute.needsUpdate = true;
        }
      }
    });
  }

  /** Frees the geometries and the instance buffers; the materials belong to the caller. */
  dispose(): void {
    this.watch?.removeFromParent();
    for (const mesh of this.meshes) {
      mesh.removeFromParent();
      mesh.geometry.dispose();
      mesh.dispose();
    }
  }
}
