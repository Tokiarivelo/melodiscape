/**
 * Detailed models that repeat all over a town, drawn at the detail their distance deserves. The view fills one InstancedMesh as it
 * always did (the source, itself not drawn); its instances are then dealt out to three twins: everything up close, without
 * the bars and handles further off, the bare volumes at the horizon. The three share the vertices of the file: only the list of
 * triangles changes, sorted by the `_lod` number that `scripts/blender/real_kit.py` gives each part. A tree has a fourth twin: beyond
 * `CARD_REACH` it is its own portrait on crossed cards (`tree-cards.ts`).
 */
import { isShadowMaterial, markShadowCaster, NO_SHADOW_FLAG, SHADOW_CASTER_FLAG, shadowField } from '../lighting/sun-shadow';
import {
  BufferAttribute,
  BufferGeometry,
  Frustum,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  Sphere,
  Vector3,
  type ArrayCamera,
  type Camera,
  type Material,
  type Object3D,
  type Scene,
} from 'three';
import { LOD_ATTRIBUTE, WHO_ATTRIBUTE } from './matter-shading';
import { SHADOW_CELL_M, shadowIndex, whenFree } from './shadow-shape';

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

/** The wind, a swimming body or a propeller moves the points of a model in its shader, a little out of the sphere of the file. */
const MOVED = 1.5;
/** Every twin of the page: a scene that culls (`cullTwins`) finds its own among them. */
const live = new Set<LodTwins>();
/** Off only to compare the two pictures (development). */
export const twinCulling = { on: true };

/**
 * Draws only the instances that the camera of each picture sees. The test is made when the renderer has that camera in hand,
 * after the scene and the camera have moved: nothing is late, so nothing pops at the edge. The sun has meshes of its own,
 * which hold what stands in the box of its map (`castShadows`): a building behind the visitor throws its shadow in front.
 */
export function cullTwins(scene: Scene): void {
  const before = scene.onBeforeRender;
  scene.onBeforeRender = function (this: Scene, ...args: Parameters<Scene['onBeforeRender']>) {
    before.apply(this, args);
    for (const twins of live) if (twins.standsIn(scene)) twins.frame(args[2]);
  } as Scene['onBeforeRender'];
}

const clip = new Matrix4();
const ball = new Sphere();
const frusta: Frustum[] = [];
/** Place of the box of the shadow map among them, after the eyes. */
const SUN = 8;
/** The four sides only: near and far depend on how the depth is stored, and hide next to nothing. */
const SIDES = 4;

export class LodTwins {
  private readonly levels: InstancedMesh[][];
  /** Of each instance of the source, the level it is drawn at; -1: not at all. */
  private readonly rank: Int8Array;
  /** Of each level: instances in all, and those the camera sees (first in the buffers). */
  private readonly total: number[];
  private readonly drawn: number[];
  /** What the sun sees, once a world has shadows: the near and the plain shape of each layer, holding only what stands in the box of the map. Never in the picture. */
  private casters: InstancedMesh[][] | null = null;
  private cast = Number.NaN;
  private disposed = false;
  /** The upright axis of the model holds the centre: a hologram turns round it. */
  private readonly middle: number;
  private readonly radius: number;
  /** What the last `sync` and the last `frame` were made for: the same again gives the same buffers. */
  private readonly synced = new Float64Array(24).fill(Number.NaN);
  private readonly framed = new Float64Array(33).fill(Number.NaN);
  private stale = true;
  /** A scene with `cullTwins` deals the instances out at each picture; elsewhere `sync` does it. */
  private culled = false;
  /** Where the camera was at the last picture, in the world; `null` before the first one. */
  private camera: Vector3 | null = null;
  private readonly watch: Mesh | null = null;

  /** `side`: real length (metres) of one unit of the source along x. */
  constructor(
    readonly source: InstancedMesh,
    private readonly layers: readonly TwinLayer[],
    private readonly side: number,
    private readonly reach: readonly [number, number],
    private readonly parent: Object3D,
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
    this.rank = new Int8Array(capacity);
    this.total = this.levels.map(() => 0);
    this.drawn = this.levels.map(() => 0);
    const spheres = (card ? [...layers, card] : layers).map(({ geometry }) => {
      if (!geometry.boundingSphere) geometry.computeBoundingSphere();
      return geometry.boundingSphere!;
    });
    this.middle = Math.max(...spheres.map((s) => s.center.y));
    this.radius = MOVED * Math.max(...spheres.map((s) => Math.hypot(s.center.x, s.center.z) + Math.abs(this.middle - s.center.y) + s.radius));
    live.add(this);
  }

  standsIn(scene: Object3D): boolean {
    let top: Object3D = this.source;
    while (top.parent) top = top.parent;
    return top === scene;
  }

  /** The meshes that are drawn, near to far. */
  get meshes(): readonly InstancedMesh[] {
    return this.levels.flat();
  }

  /** True when `values` are those of the last time; keeps them. */
  private static same(kept: Float64Array, values: ArrayLike<number>, at: number): boolean {
    let same = true;
    for (let i = 0; i < values.length; i += 1) {
      if (kept[at + i] !== values[i]) same = false;
      kept[at + i] = values[i]!;
    }
    return same;
  }

  /** Gives each instance of the source its level, by its distance to the camera of the last picture. */
  sync(): void {
    const { source, rank, total } = this;
    source.updateWorldMatrix(true, false);
    const c = this.camera;
    const still = LodTwins.same(this.synced, source.matrixWorld.elements, 0);
    const now = [c?.x ?? Infinity, c?.y ?? Infinity, c?.z ?? Infinity, source.count, source.visible ? 1 : 0, source.instanceMatrix.version, source.instanceColor?.version ?? -1];
    if (LodTwins.same(this.synced, now, 16) && still) return; // the same instances seen from the same place
    const from = source.instanceMatrix.array as Float32Array;
    const local = c ? source.worldToLocal(eye.copy(c)) : null;
    total.fill(0);
    rank.fill(-1);
    for (let i = 0; i < source.count && source.visible; i += 1) {
      const o = i * 16;
      const unit = Math.hypot(from[o]!, from[o + 1]!, from[o + 2]!) / this.side; // one real metre of this building, in the units of the town
      const metres = local && unit > 0 ? Math.hypot(from[o + 12]! - local.x, from[o + 13]! - local.y, from[o + 14]! - local.z) / unit : Infinity;
      const level = this.card && metres >= this.card.from ? LOD_LEVELS : metres < this.reach[0] ? 0 : metres < this.reach[1] ? 1 : 2;
      if (this.gone && level === 2) continue;
      rank[i] = level;
      total[level]! += 1;
    }
    this.levels.forEach((meshes, level) => {
      for (const mesh of meshes) mesh.visible = total[level]! > 0;
    });
    this.stale = true;
    if (!this.culled) this.deal(0);
  }

  /** The picture that `camera` is about to take: the instances it sees come first in the buffers, and only they are drawn. */
  frame(camera: Camera): void {
    this.culled = true;
    if (shadowField.on && this.cast !== shadowField.version) {
      this.cast = shadowField.version;
      this.castShadows();
    }
    if (!twinCulling.on) {
      this.framed.fill(Number.NaN);
      return this.deal(0);
    }
    const eyes = (camera as ArrayCamera).isArrayCamera ? (camera as ArrayCamera).cameras : [camera]; // a headset has two
    const { matrixWorld } = this.source;
    let still = this.framed[32] === eyes.length;
    this.framed[32] = eyes.length;
    eyes.forEach((e, n) => {
      clip.multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse).multiply(matrixWorld);
      (frusta[n] ??= new Frustum()).setFromProjectionMatrix(clip); // its planes are in the space of the source
      if (n < 2 ? !LodTwins.same(this.framed, clip.elements, n * 16) : true) still = false;
    });
    if (still && !this.stale) return;
    this.deal(eyes.length);
  }

  /** The meshes of the shadow map: the same vertices, a lighter list of triangles a little later (`shadow-shape.ts`). */
  private makeCasters(): InstancedMesh[][] {
    const { source, side } = this;
    const capacity = source.instanceMatrix.count;
    const unlit = this.meshes.some((mesh) => mesh.userData[SHADOW_CASTER_FLAG] === true); // a city building is not lit, and throws a shadow all the same
    for (const mesh of this.meshes) {
      mesh.userData[NO_SHADOW_FLAG] = true;
      mesh.castShadow = false;
    }
    const card = this.levels[LOD_LEVELS]?.map((mesh) => mesh.geometry);
    return [0, 1, 2].map((shape) =>
      (shape < 2 ? this.layers : card ? [this.card!] : []).flatMap((layer, n) => {
        if (layer.glass) return [];
        const from = shape < 2 ? this.levels[shape]![n]!.geometry : card![0]!;
        const geometry = new BufferGeometry();
        for (const [name, a] of Object.entries(from.attributes)) if (name !== WHO_ATTRIBUTE) geometry.setAttribute(name, a);
        geometry.setIndex(from.index);
        geometry.boundingSphere = from.boundingSphere;
        if (from.getAttribute(WHO_ATTRIBUTE)) geometry.setAttribute(WHO_ATTRIBUTE, new InstancedBufferAttribute(new Float32Array(capacity), 1));
        const mesh = new InstancedMesh(geometry, layer.material, capacity);
        mesh.name = `${source.name}:shadow`;
        if (layer.shadow) mesh.customDepthMaterial = layer.shadow;
        mesh.frustumCulled = false;
        mesh.castShadow = unlit || isShadowMaterial(layer.material);
        if (unlit) markShadowCaster(mesh);
        mesh.count = 0;
        this.parent.add(mesh);
        if (shape < 2 && !layer.shadow) whenFree(() => {
          const lighter = this.disposed ? null : shadowIndex(from, side, SHADOW_CELL_M[shape]!);
          if (lighter) geometry.setIndex(new BufferAttribute(lighter, 1));
        });
        return [mesh];
      }),
    );
  }

  /** The shadow map is about to be drawn again: the instances that stand in its box, wherever the camera looks (all of them without a box). */
  private castShadows(): void {
    const { source, rank } = this;
    this.casters ??= this.makeCasters();
    const field = shadowField.matrix;
    if (field) (frusta[SUN] ??= new Frustum()).setFromProjectionMatrix(clip.multiplyMatrices(field, source.matrixWorld));
    const from = source.instanceMatrix.array as Float32Array;
    const count = [0, 0, 0];
    const n = Math.min(source.count, rank.length);
    for (let i = 0; i < n; i += 1) {
      if (rank[i]! < 0 || (field && !this.seen(i, SUN + 1, SUN))) continue;
      const shape = rank[i] === LOD_LEVELS ? 2 : Math.min(1, rank[i]!);
      const to = count[shape]!++;
      for (const mesh of this.casters[shape]!) {
        (mesh.instanceMatrix.array as Float32Array).set(from.subarray(i * 16, i * 16 + 16), to * 16);
        const who = mesh.geometry.getAttribute(WHO_ATTRIBUTE) as InstancedBufferAttribute | undefined;
        if (who) who.array[to] = i;
      }
    }
    this.casters.forEach((meshes, shape) => {
      for (const mesh of meshes) {
        const many = count[shape]!;
        mesh.visible = many > 0;
        mesh.onBeforeShadow = () => void (mesh.count = many);
        mesh.onAfterShadow = () => void (mesh.count = 0);
        for (const [attribute, size] of [[mesh.instanceMatrix, 16], [mesh.geometry.getAttribute(WHO_ATTRIBUTE) as InstancedBufferAttribute | undefined, 1]] as const) {
          if (!attribute || many === 0) continue;
          attribute.clearUpdateRanges();
          attribute.addUpdateRange(0, many * size);
          attribute.needsUpdate = true;
        }
      }
    });
  }

  /** Is instance `i` in one of the frusta `first` to `last` - 1? */
  private seen(i: number, last: number, first = 0): boolean {
    const m = this.source.instanceMatrix.array as Float32Array;
    const o = i * 16;
    const y = this.middle;
    ball.center.set(m[o + 4]! * y + m[o + 12]!, m[o + 5]! * y + m[o + 13]!, m[o + 6]! * y + m[o + 14]!);
    ball.radius = this.radius * Math.max(Math.hypot(m[o]!, m[o + 1]!, m[o + 2]!), Math.hypot(m[o + 4]!, m[o + 5]!, m[o + 6]!), Math.hypot(m[o + 8]!, m[o + 9]!, m[o + 10]!));
    for (let n = first; n < last; n += 1) {
      const { planes } = frusta[n]!;
      let inside = true;
      for (let k = 0; k < SIDES && inside; k += 1) inside = planes[k]!.distanceToPoint(ball.center) >= -ball.radius;
      if (inside) return true;
    }
    return false;
  }

  /** Fills the buffers of the levels, in the order of the source: what the first `eyes` frusta see, then the rest (0: everything is seen). */
  private deal(eyes: number): void {
    const { source, rank, total, drawn } = this;
    const from = source.instanceMatrix.array as Float32Array;
    const colors = source.instanceColor?.array as Float32Array | undefined;
    const n = Math.min(source.count, rank.length);
    this.stale = false;
    drawn.fill(0);
    const write = (i: number, level: number, to: number): void => {
      const o = i * 16;
      for (const mesh of this.levels[level]!) {
        (mesh.instanceMatrix.array as Float32Array).set(from.subarray(o, o + 16), to * 16);
        const who = mesh.geometry.getAttribute(WHO_ATTRIBUTE) as InstancedBufferAttribute | undefined;
        if (who) who.array[to] = i;
        if (colors) {
          const tint = (mesh.instanceColor ??= new InstancedBufferAttribute(new Float32Array(mesh.instanceMatrix.count * 3), 3));
          (tint.array as Float32Array).set(colors.subarray(i * 3, i * 3 + 3), to * 3);
        }
      }
    };
    const hidden: number[] = [];
    for (let i = 0; i < n; i += 1) {
      const level = rank[i]!;
      if (level < 0) continue;
      if (eyes > 0 && !this.seen(i, eyes)) hidden.push(i);
      else write(i, level, drawn[level]!++);
    }
    const next = [...drawn];
    for (const i of hidden) write(i, rank[i]!, next[rank[i]!]!++);
    this.levels.forEach((meshes, level) => {
      for (const mesh of meshes) {
        mesh.count = drawn[level]!;
        if (!mesh.visible) continue;
        for (const [attribute, size] of [[mesh.instanceMatrix, 16], [mesh.instanceColor, 3], [mesh.geometry.getAttribute(WHO_ATTRIBUTE) as InstancedBufferAttribute | undefined, 1]] as const) {
          if (!attribute) continue;
          attribute.clearUpdateRanges();
          attribute.addUpdateRange(0, total[level]! * size);
          attribute.needsUpdate = true;
        }
      }
    });
  }

  /** Frees the geometries and the instance buffers; the materials belong to the caller. */
  dispose(): void {
    live.delete(this);
    this.disposed = true;
    this.watch?.removeFromParent();
    for (const mesh of [...this.meshes, ...(this.casters?.flat() ?? [])]) {
      mesh.removeFromParent();
      mesh.geometry.dispose();
      mesh.dispose();
    }
  }
}
