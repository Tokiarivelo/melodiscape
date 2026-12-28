/**
 * Detailed models that repeat all over a town, drawn at the detail their distance deserves. The view fills one InstancedMesh as it
 * always did (the source, itself not drawn); its instances are then dealt out to three twins: everything up close, without
 * the bars and handles further off, the bare volumes at the horizon. The three share the vertices of the file: only the list of
 * triangles changes, sorted by the `_lod` number that `scripts/blender/real_kit.py` gives each part. A tree has a fourth twin: beyond
 * `CARD_REACH` it is its own portrait on crossed cards (`tree-cards.ts`).
 */
import { Box3, BufferAttribute, BufferGeometry, Frustum, InstancedBufferAttribute, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, Vector3, type Camera, type Material, type Object3D, type WebGLRenderer } from 'three';
import { bakedOf } from './baked-lods';
import { LOD_ATTRIBUTE, WHO_ATTRIBUTE } from './matter-shading';

/** Up to how many real metres of the model each level is drawn (the last one goes on for ever), by render tier. */
export const LOD_REACH = { high: [60, 260], low: [28, 130] } as const;
export const LOD_LEVELS = 3;
/** The `_lod` of a stand-in: a plain volume drawn in place of the whole model everywhere but up close (cars, animals). */
const STAND_IN = 3;
/** From how many real metres a tree is drawn as cards. */
export const CARD_REACH = { high: 170, low: 60 } as const;

/** The triangles of `[near, mid, far]`, by the rank of each part. A geometry without the attribute has the same three times. */
export function lodLists(geometry: BufferGeometry): [number[], number[], number[]] {
  const rank = geometry.getAttribute(LOD_ATTRIBUTE);
  const count = geometry.index ? geometry.index.count : geometry.getAttribute('position').count;
  if (!rank) {
    const all = Array.from({ length: count }, (_, i) => (geometry.index ? geometry.index.getX(i) : i));
    return [all, all, all];
  }
  const at = (i: number): number => (geometry.index ? geometry.index.getX(i) : i);
  const lists: [number[], number[], number[]] = [[], [], []];
  for (let i = 0; i + 2 < count; i += 3) {
    const r = Math.round(rank.getX(at(i)));
    for (let level = 0; level < LOD_LEVELS; level += 1) if (r === STAND_IN ? level > 0 : r <= LOD_LEVELS - 1 - level) lists[level]!.push(at(i), at(i + 1), at(i + 2));
  }
  return lists;
}

/** The same vertices with another list of triangles. */
function withList(geometry: BufferGeometry, list: ArrayLike<number>): BufferGeometry {
  const g = new BufferGeometry();
  for (const [name, a] of Object.entries(geometry.attributes)) if (name !== LOD_ATTRIBUTE) g.setAttribute(name, a);
  g.setIndex(new BufferAttribute(geometry.getAttribute('position').count > 65535 ? Uint32Array.from(list) : Uint16Array.from(list), 1));
  g.boundingBox = geometry.boundingBox;
  g.boundingSphere = geometry.boundingSphere;
  return g;
}

/** `[near, mid, far]`: the same vertices, fewer and fewer triangles. A geometry without the attribute gives itself three times. */
export function lodGeometries(geometry: BufferGeometry): [BufferGeometry, BufferGeometry, BufferGeometry] {
  if (!geometry.hasAttribute(LOD_ATTRIBUTE)) return [geometry, geometry, geometry];
  return lodLists(geometry).map((list) => withList(geometry, list)) as [BufferGeometry, BufferGeometry, BufferGeometry];
}

/** How far from the camera each level begins (metres of the model), near to far. */
export interface TwinLevel {
  readonly name: string;
  readonly from: number;
}

/** The levels of a model whose lists were worked out beforehand (`baked-lods.ts`): the flaw of each stays about one pixel wide from where it begins. */
export function bakedLevels([mid, far]: readonly [number, number]): readonly TwinLevel[] {
  return [{ name: 'near', from: 0 }, { name: 'fine', from: mid * 0.27 }, { name: 'mid', from: mid }, { name: 'far', from: far }, { name: 'mass', from: far * 3.3 }];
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

/** What each level draws of each layer (`null`: nothing of it). Lists worked out beforehand when the model has them, else the ranks of its parts. */
export function levelsOf(layers: readonly TwinLayer[], reach: readonly [number, number], gone = false): { name: string; from: number; geometries: (BufferGeometry | null)[] }[] {
  const ranks = layers.map((layer) => lodGeometries(layer.geometry));
  const plain = [{ name: 'near', from: 0 }, { name: 'mid', from: reach[0] }, { name: 'far', from: reach[1] }].map((l, k) => ({ ...l, geometries: ranks.map((r) => (gone && k === 2 ? null : r[k]!)) }));
  const baked = layers.map((layer) => bakedOf(layer.geometry));
  if (gone || baked.every((b) => b === null)) return plain;
  const out: { name: string; from: number; geometries: (BufferGeometry | null)[] }[] = [];
  bakedLevels(reach).forEach(({ name, from }, k) => {
    if (k === 0) return void out.push({ name, from, geometries: ranks.map((r) => r[0]) });
    const lists = baked.map((b) => b?.[k - 1] ?? null);
    const rank = k === 1 ? 0 : k === 2 ? 1 : 2;
    const before = out[out.length - 1]!.geometries;
    const size = (g: BufferGeometry | null): number => g?.index?.count ?? g?.getAttribute('position').count ?? 0;
    // a level that is not in the file: the ranks, where they draw less than the level before
    const geometries = lists.map((list, n) => (list ? (list.length > 0 ? withList(layers[n]!.geometry, list) : null) : size(ranks[n]![rank]!) < size(before[n]!) * 0.9 ? ranks[n]![rank]! : before[n]!));
    if (geometries.some((g, n) => g !== before[n])) out.push({ name, from, geometries: geometries.map((g, n) => (g && g === before[n] ? withList(g, g.index!.array) : g)) });
  });
  return out;
}

/** What the last picture was taken with, for all the twins under one parent: they are dealt out before the next one. */
export class Eye {
  private static readonly all = new WeakMap<Object3D, Eye>();
  private users = 0;
  /** Where the camera was, in the world; `null` before the first picture. */
  place: Vector3 | null = null;
  /** What it saw, when leaving out the rest loses nothing (no shadow falls into the picture from behind the viewer, no second eye). */
  view: Matrix4 | null = null;
  private readonly watch = new Mesh(NO_TRIANGLE, BLANK);

  private constructor(private readonly parent: Object3D) {
    this.watch.name = 'twins:watch';
    this.watch.frustumCulled = false;
    this.watch.onBeforeRender = (renderer: WebGLRenderer | null, _scene: unknown, camera: Camera): void => {
      (this.place ??= new Vector3()).setFromMatrixPosition(camera.matrixWorld);
      const whole = !renderer || renderer.shadowMap.enabled || renderer.xr.isPresenting;
      this.view = whole ? null : (this.view ?? new Matrix4()).multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    };
    parent.add(this.watch);
  }

  static of(parent: Object3D): Eye {
    let eye = Eye.all.get(parent);
    if (!eye) Eye.all.set(parent, (eye = new Eye(parent)));
    eye.users += 1;
    return eye;
  }

  leave(): void {
    this.users -= 1;
    if (this.users > 0) return;
    this.watch.removeFromParent();
    Eye.all.delete(this.parent);
  }
}

/** The twins are dealt out with the camera of the picture before: who turns round fast must not see the edge of it (share of the distance). */
const TURN_MARGIN = 0.1;
/** What is smaller than so many radians is less than two pixels of a phone: not drawn. */
const SPECK = 0.0015;
const frustum = new Frustum();
const local = new Matrix4();
const box = new Box3();

export class LodTwins {
  private readonly levels: { readonly from: number; readonly meshes: InstancedMesh[] }[];
  private readonly eye: Eye;
  private readonly bounds: Box3;
  /** The longest side of `bounds`, for a scale of 1 along each axis. */
  private readonly span: number;
  /** Whether what is outside the picture is left out; not for twins that are dealt out only now and then. */
  culls = true;

  /** `side`: real length (metres) of one unit of the source along x. */
  constructor(
    readonly source: InstancedMesh,
    layers: readonly TwinLayer[],
    private readonly side: number,
    reach: readonly [number, number],
    private readonly parent: Object3D,
    card: TwinCard | null = null,
    /** Beyond the second reach nothing is drawn: people behind the windows of an aircraft. */
    gone = false,
  ) {
    const capacity = source.instanceMatrix.count;
    this.eye = Eye.of(parent); // (told of every picture, even when nothing of this kind is in it)
    const make = (name: string, geometry: BufferGeometry, layer: TwinLayer): InstancedMesh => {
      const mesh = new InstancedMesh(geometry, layer.material, capacity);
      mesh.name = `${source.name}:${name}${layer.glass ? ':glass' : ''}`;
      if (layer.material.userData.mwWho) mesh.geometry.setAttribute(WHO_ATTRIBUTE, new InstancedBufferAttribute(new Float32Array(capacity), 1));
      if (layer.shadow) mesh.customDepthMaterial = layer.shadow;
      mesh.frustumCulled = false;
      mesh.count = 0;
      if (layer.glass) mesh.renderOrder = 2;
      parent.add(mesh);
      return mesh;
    };
    this.levels = levelsOf(layers, reach, gone).map(({ name, from, geometries }) => ({ from, meshes: geometries.flatMap((g, n) => (g ? [make(name, g, layers[n]!)] : [])) }));
    if (card) {
      this.levels = this.levels.filter((l) => l.from < card.from);
      this.levels.push({ from: card.from, meshes: [make('card', card.geometry, card)] });
    }
    if (!source.geometry.boundingBox) source.geometry.computeBoundingBox();
    this.bounds = source.geometry.boundingBox!.clone();
    const sides = this.bounds.getSize(new Vector3());
    this.span = Math.max(sides.x, sides.y, sides.z);
    source.material = UNSEEN;
  }

  /** The meshes that are drawn, near to far. */
  get meshes(): readonly InstancedMesh[] {
    return this.levels.flatMap((l) => l.meshes);
  }

  /** Deals the instances of the source out to the levels, by their distance to the camera of the last picture; those outside it are left out. */
  sync(): void {
    const { source, levels, parent, eye: { place, view }, bounds } = this;
    const from = source.instanceMatrix.array as Float32Array;
    const colors = source.instanceColor?.array as Float32Array | undefined;
    const at = place ? parent.worldToLocal(eye.copy(place)) : null; // (the source may have been taken out of the scene: it no longer knows where it is)
    const culls = this.culls && view !== null;
    if (culls) frustum.setFromProjectionMatrix(local.multiplyMatrices(view, parent.matrixWorld));
    const counts = levels.map(() => 0);
    for (let i = 0; i < source.count && source.visible; i += 1) {
      const o = i * 16;
      const wide = Math.hypot(from[o]!, from[o + 1]!, from[o + 2]!);
      const unit = wide / this.side; // one real metre of this building, in the units of the town
      const far = at ? Math.hypot(from[o + 12]! - at.x, from[o + 13]! - at.y, from[o + 14]! - at.z) : Infinity;
      if (culls && wide * this.span < far * SPECK) continue;
      if (culls) {
        box.min.setScalar(-far * TURN_MARGIN);
        box.max.setScalar(far * TURN_MARGIN);
        for (let axis = 0; axis < 3; axis += 1) { // the box round this instance, its three sides added up
          let middle = from[o + 12 + axis]!;
          let half = 0;
          for (let k = 0; k < 3; k += 1) {
            const m = from[o + k * 4 + axis]!;
            middle += (m * (bounds.max.getComponent(k) + bounds.min.getComponent(k))) / 2;
            half += (Math.abs(m) * (bounds.max.getComponent(k) - bounds.min.getComponent(k))) / 2;
          }
          box.min.setComponent(axis, box.min.getComponent(axis) + middle - half);
          box.max.setComponent(axis, box.max.getComponent(axis) + middle + half);
        }
        if (!frustum.intersectsBox(box)) continue;
      }
      const metres = unit > 0 ? far / unit : Infinity;
      let level = levels.length - 1;
      while (level > 0 && metres < levels[level]!.from) level -= 1;
      if (levels[level]!.meshes.length === 0) continue; // nothing is drawn so far away
      const to = counts[level]!;
      counts[level] = to + 1;
      for (const mesh of levels[level]!.meshes) {
        (mesh.instanceMatrix.array as Float32Array).set(from.subarray(o, o + 16), to * 16);
        const who = mesh.geometry.getAttribute(WHO_ATTRIBUTE) as InstancedBufferAttribute | undefined;
        if (who) who.array[to] = i;
        if (colors) {
          const tint = (mesh.instanceColor ??= new InstancedBufferAttribute(new Float32Array(mesh.instanceMatrix.count * 3), 3));
          (tint.array as Float32Array).set(colors.subarray(i * 3, i * 3 + 3), to * 3);
        }
      }
    }
    levels.forEach(({ meshes }, level) => {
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
    this.eye.leave();
    for (const mesh of this.meshes) {
      mesh.removeFromParent();
      mesh.geometry.dispose();
      mesh.dispose();
    }
  }
}
