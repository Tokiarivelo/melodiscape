/**
 * Detailed models that repeat all over a town, drawn at the detail their distance deserves. The view fills one InstancedMesh as it
 * always did (the source, itself not drawn); its instances are then dealt out to three twins: everything up close, without
 * the bars and handles further off, the bare volumes at the horizon. The three share the vertices of the file: only the list of
 * triangles changes, sorted by the `_lod` number that `scripts/blender/real_kit.py` gives each part. A tree has a fourth twin: beyond
 * `CARD_REACH` it is its own portrait on crossed cards (`tree-cards.ts`).
 */
import { isShadowMaterial, markShadowCaster, NO_SHADOW_FLAG, SHADOW_CASTER_FLAG, shadowField } from '../lighting/sun-shadow';
import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  DoubleSide,
  Frustum,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  Vector3,
  type ArrayCamera,
  type Camera,
  type Material,
  type Object3D,
  type Scene,
} from 'three';
import { detail } from '../detail';
import { bakedOf } from './baked-lods';
import { depthFirst } from './depth-first';
import { DRAW_ORDER } from './draw-order';
import { LOD_ATTRIBUTE, WHO_ATTRIBUTE } from './matter-shading';
import { SHADOW_CELL_M, shadowIndex, whenFree } from './shadow-shape';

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
  /** What has holes: the material of its outline, drawn before `material` gives it its colour (`depth-first.ts`). */
  readonly outline?: Material;
  /** The same in one step, for the levels of the distance: a leaf is then smaller than a pixel, and two steps only cost a second draw. */
  readonly once?: Material;
  /** The panes are drawn after the walls and cast no shadow. */
  readonly glass?: boolean;
  /** Draws the shadow of a material that cuts holes in its surface (leaves). */
  readonly shadow?: Material;
}

/** The portrait that stands for the whole model beyond `from` metres. */
export interface TwinCard extends TwinLayer {
  /** This many times further than the portraits of the trees. */
  readonly further?: number;
  readonly from: number;
}

/** Drawn by nobody: the source keeps the matrices (and answers the pointer), its twins are what is seen. */
const UNSEEN = new MeshBasicMaterial({ visible: false });
const eye = new Vector3();
/**
 * The matter of what only throws a shadow. One for all, and not the one of the thing itself: a matter drawn now with the colours of its instances, now without, has three.js
 * look for its program again at each picture (a third of the processor's time in a town).
 */
const CASTER = new MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: DoubleSide, shadowSide: DoubleSide });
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

/** The wind, a swimming body or a propeller moves the points of a model in its shader, a little out of the box of the file. */
const MOVED = 1.25;
/** Every twin of the page: a scene that culls (`cullTwins`) finds its own among them. */
const live = new Set<LodTwins>();
/** Off only to compare the two pictures (development). */
export const twinCulling = { on: true };

/**
 * Draws only the instances that the camera of each picture sees. The test is made when the renderer has that camera in hand,
 * after the scene and the camera have moved: nothing is late, so nothing pops at the edge. The sun has meshes of its own,
 * which hold what stands in the box of its map (`castShadows`): a building behind the visitor throws its shadow in front.
 */
/** Pictures taken so far, and the last parent whose place was worked out for the picture to come: a hundred kinds of things stand in the same one. */
let picture = 0;
let placed: Object3D | null = null;
let placedFor = -1;

export function cullTwins(scene: Scene): void {
  const before = scene.onBeforeRender;
  scene.onBeforeRender = function (this: Scene, ...args: Parameters<Scene['onBeforeRender']>) {
    before.apply(this, args);
    picture += 1;
    for (const twins of live) if (twins.standsIn(scene)) twins.frame(args[2]);
  } as Scene['onBeforeRender'];
}

const clip = new Matrix4();
const frusta: Frustum[] = [];
/** What is smaller than so many radians is less than two pixels of a phone: not drawn. */
const SPECK = 0.0015;
/** Place of the box of the shadow map among them, after the eyes. */
const SUN = 8;
/** The four sides only: near and far depend on how the depth is stored, and hide next to nothing. */
const SIDES = 4;

export class LodTwins {
  private readonly levels: InstancedMesh[][];
  /** From how many metres each level is drawn. */
  private readonly from: number[];
  /** Of each instance of the source, the level it is drawn at; -1: not at all. */
  private readonly rank: Int8Array;
  /** Of each level: instances in all, and those the camera sees (first in the buffers). */
  private readonly total: number[];
  private readonly drawn: number[];
  /** What the sun sees, once a world has shadows: the near and the plain shape of each layer, holding only what stands in the box of the map. Never in the picture. */
  private casters: InstancedMesh[][] | null = null;
  private cast = Number.NaN;
  private disposed = false;
  /** What the shadows are cut from: for each layer, what stands near the viewer, and the rest. */
  private readonly shades: readonly (readonly (BufferGeometry | null)[])[];
  /** The box round the model, `MOVED` larger: its middle on the upright axis, half its height, half its width whichever way a hologram turns round that axis. */
  private readonly middle: number;
  private readonly tall: number;
  private readonly wide: number;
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
    /** The twins stand in it. The source itself may be taken out of the scene: it no longer knows where it is. */
    private readonly parent: Object3D,
    private readonly card: TwinCard | null = null,
    /** Beyond the second reach nothing is drawn: people behind the windows of an aircraft. */
    gone = false,
  ) {
    const capacity = source.instanceMatrix.count;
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
    const every = levelsOf(layers, reach, gone);
    /** The first level that begins beyond the second reach. */
    const farther = every.findIndex((l) => l.from >= reach[1]);
    const make = (name: string, geometry: BufferGeometry, layer: TwinLayer, level: number): InstancedMesh => {
      const once = layer.once !== undefined && farther >= 0 && level >= farther && name !== 'card';
      const mesh = new InstancedMesh(geometry, once ? layer.once! : layer.material, capacity);
      mesh.name = `${source.name}:${name}${layer.glass ? ':glass' : ''}`;
      if (layer.material.userData.mwWho) mesh.geometry.setAttribute(WHO_ATTRIBUTE, new InstancedBufferAttribute(new Float32Array(capacity), 1));
      if (layer.shadow) mesh.customDepthMaterial = layer.shadow;
      mesh.frustumCulled = false;
      mesh.matrixAutoUpdate = false; // it never leaves the place of its parent
      mesh.count = 0;
      mesh.renderOrder = layer.glass ? 2 : layer.outline ? DRAW_ORDER.leaves : level * DRAW_ORDER.level; // the nearest first
      if (layer.outline && !once) depthFirst(mesh, layer.outline);
      mesh.onBeforeRender = seen;
      parent.add(mesh);
      return mesh;
    };
    // lists made beforehand for the distance are light enough for the sun: 3 cm from the true shape near the viewer, 15 cm further off, under a cell of the map
    const baked = !gone && layers.some((layer) => bakedOf(layer.geometry));
    const cut = (from: number) => every.filter((l) => l.from <= from).at(-1)!.geometries;
    this.shades = baked ? [cut(reach[0]), cut(reach[1])] : [cut(0), cut(reach[0])];
    const plan = every.filter((l) => !card || l.from < card.from);
    this.from = plan.map((l) => l.from);
    this.levels = plan.map(({ name, geometries }, k) => geometries.flatMap((g, n) => (g ? [make(name, g, layers[n]!, k)] : [])));
    if (card) {
      this.from.push(card.from);
      this.levels.push([make('card', card.geometry, card, plan.length)]);
    }
    source.material = UNSEEN;
    this.rank = new Int8Array(capacity);
    this.total = this.levels.map(() => 0);
    this.drawn = this.levels.map(() => 0);
    const all = new Box3();
    for (const { geometry } of card ? [...layers, card] : layers) {
      if (!geometry.boundingBox) geometry.computeBoundingBox();
      all.union(geometry.boundingBox!);
    }
    this.middle = (all.min.y + all.max.y) / 2;
    this.tall = (MOVED * (all.max.y - all.min.y)) / 2;
    this.wide = MOVED * Math.hypot(Math.max(-all.min.x, all.max.x), Math.max(-all.min.z, all.max.z));
    live.add(this);
  }

  standsIn(scene: Object3D): boolean {
    let top: Object3D = this.parent;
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
    const { source, rank, total, parent } = this;
    if (!this.culled || placed !== parent || placedFor !== picture) {
      parent.updateWorldMatrix(true, false);
      placed = parent;
      placedFor = picture;
    }
    const c = this.camera;
    const still = LodTwins.same(this.synced, parent.matrixWorld.elements, 0);
    const now = [c?.x ?? Infinity, c?.y ?? Infinity, c?.z ?? Infinity, source.count, source.visible ? 1 : 0, source.instanceMatrix.version, source.instanceColor?.version ?? -1, detail.value];
    if (LodTwins.same(this.synced, now, 16) && still) return; // the same instances seen from the same place
    const from = source.instanceMatrix.array as Float32Array;
    const local = c ? parent.worldToLocal(eye.copy(c)) : null;
    total.fill(0);
    rank.fill(-1);
    for (let i = 0; i < source.count && source.visible; i += 1) {
      const o = i * 16;
      const wide = Math.hypot(from[o]!, from[o + 1]!, from[o + 2]!);
      const unit = wide / this.side; // one real metre of this building, in the units of the town
      const far = local ? Math.hypot(from[o + 12]! - local.x, from[o + 13]! - local.y, from[o + 14]! - local.z) : Infinity;
      if (this.culled && local && 2 * wide * Math.max(this.wide, this.tall) < (far * SPECK) / Math.min(1, detail.value)) continue;
      const metres = unit > 0 ? far / unit : Infinity;
      let level = this.levels.length - 1;
      while (level > 0 && metres < this.from[level]! * (this.card && level === this.levels.length - 1 ? detail.card : this.from[level]! > this.reach[0] ? detail.whole : detail.value)) level -= 1;
      if (this.levels[level]!.length === 0) continue; // nothing is drawn so far away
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
    if (this.total.every((n) => n === 0)) (this.camera ??= new Vector3()).setFromMatrixPosition(camera.matrixWorld); // nothing of this kind is drawn, so none of its meshes tells where the camera is
    if (shadowField.on && this.cast !== shadowField.version) {
      this.cast = shadowField.version;
      this.castShadows();
    }
    if (!twinCulling.on) {
      this.framed.fill(Number.NaN);
      return this.deal(0);
    }
    const eyes = (camera as ArrayCamera).isArrayCamera ? (camera as ArrayCamera).cameras : [camera]; // a headset has two
    const { matrixWorld } = this.parent;
    let still = this.framed[32] === eyes.length;
    this.framed[32] = eyes.length;
    eyes.forEach((e, n) => {
      clip.multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse).multiply(matrixWorld);
      (frusta[n] ??= new Frustum()).setFromProjectionMatrix(clip); // its planes are in the space of the instances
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
    return [0, 1, 2].map((shape) =>
      (shape < 2 ? this.layers : this.card ? [this.card] : []).flatMap((layer, n) => {
        const from = shape < 2 ? this.shades[shape]![n] : layer.geometry;
        if (layer.glass || !from) return [];
        const geometry = new BufferGeometry();
        for (const [name, a] of Object.entries(from.attributes)) if (name !== WHO_ATTRIBUTE) geometry.setAttribute(name, a);
        geometry.setIndex(from.index);
        geometry.boundingSphere = from.boundingSphere;
        if (layer.material.userData.mwWho) geometry.setAttribute(WHO_ATTRIBUTE, new InstancedBufferAttribute(new Float32Array(capacity), 1));
        const mesh = new InstancedMesh(geometry, CASTER, capacity);
        mesh.name = `${source.name}:shadow`;
        if (layer.shadow) mesh.customDepthMaterial = layer.shadow;
        mesh.frustumCulled = false;
        mesh.matrixAutoUpdate = false;
        if (unlit || isShadowMaterial(layer.material)) {
          markShadowCaster(mesh); // its own matter says nothing
          mesh.castShadow = true;
        }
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
    const { source, rank, parent, from: begins } = this;
    this.casters ??= this.makeCasters();
    const field = shadowField.matrix;
    if (field) (frusta[SUN] ??= new Frustum()).setFromProjectionMatrix(clip.multiplyMatrices(field, parent.matrixWorld));
    const from = source.instanceMatrix.array as Float32Array;
    const count = [0, 0, 0];
    const n = Math.min(source.count, rank.length);
    for (let i = 0; i < n; i += 1) {
      if (rank[i]! < 0 || (field && !this.seen(i, SUN + 1, SUN))) continue;
      const shape = this.card && rank[i] === begins.length - 1 ? 2 : begins[rank[i]!]! < this.reach[0] ? 0 : 1;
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
    const cx = m[o + 4]! * y + m[o + 12]!, cy = m[o + 5]! * y + m[o + 13]!, cz = m[o + 6]! * y + m[o + 14]!;
    for (let n = first; n < last; n += 1) {
      const { planes } = frusta[n]!;
      let inside = true;
      for (let k = 0; k < SIDES && inside; k += 1) {
        const { normal: { x, y: up, z }, constant } = planes[k]!;
        const along = (c: number): number => Math.abs(x * m[o + c]! + up * m[o + c + 1]! + z * m[o + c + 2]!); // how far one unit of that side goes towards the plane
        inside = x * cx + up * cy + z * cz + constant >= -(this.wide * (along(0) + along(8)) + this.tall * along(4));
      }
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
