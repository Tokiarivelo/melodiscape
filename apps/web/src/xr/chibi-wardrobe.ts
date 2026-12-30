/**
 * The wardrobe of the chibis: what one figure wears, put on another. Each figure has a small file of loose pieces (`motion.wear`, skill chibi-animate) whose scene
 * extras hold the measures of its body. A piece is moved point by point from its owner's body to the wearer's with those measures, then hung on the wearer's own
 * joints: it follows every move. Things held in a hand are turned at each frame, a lantern hangs and a staff stands whatever the hand does.
 */
import {
  Bone,
  BufferGeometry,
  Color,
  Float32BufferAttribute,
  Group,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  Quaternion,
  Skeleton,
  SkinnedMesh,
  Uint16BufferAttribute,
  Vector3,
  type BufferAttribute,
  type Material,
  type Object3D,
} from 'three';

export const WEAR_SLOTS = ['hat', 'hair', 'top', 'cape', 'gloves', 'bottom', 'shoes', 'prop_r', 'prop_l'] as const;
export type WearSlot = (typeof WEAR_SLOTS)[number];
type Triple = readonly [number, number, number];

/** The top of a head: middle, half width, back, front, height of the eyes, top. */
interface HeadBox {
  x: number;
  w: number;
  back: number;
  front: number;
  eye: number;
  top: number;
}

export interface BodyFit {
  joints: Record<string, Triple>;
  tips: Record<string, Triple>;
  parents: Record<string, string | null>;
  floor: number;
  /** Rows (height, half width, half depth, middle z), from the hips to the foot of the neck. */
  trunk: readonly (readonly [number, number, number, number])[];
  arm: number;
  leg: number;
  skull: HeadBox;
  crown: HeadBox;
  /** Radius of the bare skull by height (from `lowest` degrees to the pole) and way round (from the front). */
  shell: { lowest: number; rows: readonly (readonly number[])[] };
}

interface Grip {
  at: Triple;
  /** The way of a stick held in this hand, towards the thumb. */
  up: Triple;
  /** Where the palm looks. */
  out: Triple;
}

/** `hand`: goes with the hand; `hang`: a weight on a handle; `upright`: a staff. */
type Hold = 'hand' | 'hang' | 'upright';

export interface WearItem {
  title: string;
  titleFr: string;
  parts: string[];
  hold?: Hold;
  way?: Triple;
}

export interface Wear {
  who: string;
  fit: BodyFit;
  grips: Partial<Record<'r' | 'l', Grip>>;
  /** Finger joint -> its turn in a closed fist. */
  closed: Record<string, readonly [number, number, number, number]>;
  skin: Triple;
  hair: Triple | null;
  /** Its hair was modelled for its own hat only: another one, or none, asks for whole hair. */
  bald: boolean;
  hand: Partial<Record<'r' | 'l', Triple>>;
  /** The hands modelled in gloves: `lr`. */
  gloved: string;
  slots: Partial<Record<WearSlot, WearItem>>;
  skinParts: string[];
  /** Parts that belong to several slots at once (a cable from the head to the hand). */
  shared: Record<string, WearSlot[]>;
}

/** A loaded file of pieces. */
export interface WearPack {
  wear: Wear;
  root: Object3D;
}

/** What goes in a slot: a pack, `none`, or the figure's `own` piece; `colour` repaints its main colour. */
export interface WearChoice {
  from: WearPack | 'own' | 'none';
  colour: string | null;
}
export type Outfit = Partial<Record<WearSlot, WearChoice>>;

const UP = new Vector3(0, 1, 0);
const DOWN = new Vector3(0, -1, 0);
/** How much a staff keeps to the vertical: 0 goes with the hand. */
const UPRIGHT = 0.86;
const vec = (t: Triple): Vector3 => new Vector3(t[0], t[1], t[2]);

/** The extras of a pack, or null for another file. */
export function readWear(root: Object3D): Wear | null {
  const wear = root.userData.wear as Wear | undefined;
  return wear?.fit && wear.slots ? wear : null;
}

function interpolate(x: number, xs: readonly number[], ys: readonly number[]): number {
  if (x <= xs[0]!) return ys[0]!;
  for (let i = 1; i < xs.length; i++) {
    if (x <= xs[i]!) return ys[i - 1]! + ((ys[i]! - ys[i - 1]!) * (x - xs[i - 1]!)) / (xs[i]! - xs[i - 1]! || 1);
  }
  return ys.at(-1)!;
}

/** Heights every body has, from the ground to the foot of the neck. */
function levels(fit: BodyFit): number[] {
  const y = (name: string): number => fit.joints[name]![1];
  const both = (name: string): number => (y(`${name}_r`) + y(`${name}_l`)) / 2;
  const list = [fit.floor, both('foot'), both('shin'), both('thigh'), y('body'), y('spine'), y('chest'), both('arm'), fit.trunk.at(-1)![0]];
  for (let i = 1; i < list.length; i++) list[i] = Math.max(list[i]!, list[i - 1]! + 0.004);
  return list;
}

/** A height of one body on another; the same slope goes on past the ends. Pure. */
export function levelOf(y: number, from: readonly number[], to: readonly number[]): number {
  const last = from.length - 1;
  if (y <= from[0]!) return to[0]! + (y - from[0]!);
  if (y >= from[last]!) return to[last]! + ((y - from[last]!) * (to[last]! - to[last - 2]!)) / (from[last]! - from[last - 2]!);
  return interpolate(y, from, to);
}

type Warp = (p: Vector3, out: Vector3) => Vector3;

function headWarp(a: HeadBox, b: HeadBox): Warp {
  const kx = b.w / a.w;
  const kz = (b.front - b.back) / (a.front - a.back);
  const ky = (b.top - b.eye) / (a.top - a.eye);
  return (p, out) => out.set(b.x + (p.x - a.x) * kx, b.eye + (p.y - a.eye) * ky, b.back + (p.z - a.back) * kz);
}

/** The skull's radius towards a direction given in degrees. Pure. */
export function radiusAt(shell: BodyFit['shell'], el: number, az: number): number {
  const rows = shell.rows;
  const cols = rows[0]!.length;
  const u = Math.min(1, Math.max(0, (el - shell.lowest) / (90 - shell.lowest))) * (rows.length - 1);
  const v = ((((az % 360) + 360) % 360) / 360) * cols;
  const i = Math.min(rows.length - 2, Math.floor(u));
  const j = Math.floor(v) % cols;
  const at = (r: number): number => rows[r]![j]! + (rows[r]![(j + 1) % cols]! - rows[r]![j]!) * (v - Math.floor(v));
  return at(i) + (at(i + 1) - at(i)) * (u - i);
}

/** Hair: as far from this skull as it was from its own, in every direction. */
function hairWarp(a: BodyFit, b: BodyFit): Warp {
  const mid = (h: HeadBox): Vector3 => new Vector3(h.x, h.eye, (h.back + h.front) / 2);
  const from = mid(a.skull);
  const to = mid(b.skull);
  return (p, out) => {
    out.copy(p).sub(from);
    const el = (Math.asin(out.y / (out.length() || 1)) * 180) / Math.PI;
    const az = (Math.atan2(out.x, out.z) * 180) / Math.PI;
    return out.multiplyScalar(radiusAt(b.shell, el, az) / radiusAt(a.shell, el, az)).add(to);
  };
}

/** The top of the head once `hair`'s hair is on it: what a hat sits on. */
function crownWith(hair: BodyFit, b: BodyFit): HeadBox {
  if (hair === b) return b.crown;
  const warp = hairWarp(hair, b);
  const c = hair.crown;
  const at = (x: number, y: number, z: number): Vector3 => warp(new Vector3(x, y, z), new Vector3());
  const y = (c.eye + c.top) / 2;
  const z = (c.front + c.back) / 2;
  const [l, r] = [at(c.x - c.w, y, z).x, at(c.x + c.w, y, z).x];
  return { x: (l + r) / 2, w: (r - l) / 2, back: at(c.x, y, c.back).z, front: at(c.x, y, c.front).z, eye: b.crown.eye, top: at(c.x, c.top, z).y };
}

/** How a point tied to each joint goes from one body to the other, and how its normal turns. */
export function bodyWarps(a: BodyFit, b: BodyFit): Map<string, { move: Warp; turn: Quaternion | null }> {
  const la = levels(a);
  const lb = levels(b);
  const row = (fit: BodyFit, y: number, k: 1 | 2 | 3): number => interpolate(y, fit.trunk.map((r) => r[0]), fit.trunk.map((r) => r[k]));
  const span = (fit: BodyFit, name: string): number => Math.abs(fit.joints[`${name}_l`]![0] - fit.joints[`${name}_r`]![0]);
  const shoulder = span(b, 'arm') / span(a, 'arm');
  const waist = (row(b, b.joints.spine![1], 1) / row(a, a.joints.spine![1], 1) + shoulder) / 2;
  const hips = (span(b, 'thigh') / span(a, 'thigh') + waist) / 2;
  const deep = row(b, b.joints.chest![1], 2) / row(a, a.joints.chest![1], 2);
  const throat = b.trunk.at(-1)![1] / a.trunk.at(-1)![1];
  const wide = [hips, hips, hips, hips, hips, waist, shoulder, shoulder, throat];
  const deeps = [deep, deep, deep, deep, deep, deep, deep, deep, b.trunk.at(-1)![2] / a.trunk.at(-1)![2]];
  const trunk: Warp = (p, out) => {
    const y = levelOf(p.y, la, lb);
    return out.set(b.joints.chest![0] + (p.x - a.joints.chest![0]) * interpolate(p.y, la, wide), y, row(b, y, 3) + (p.z - row(a, p.y, 3)) * interpolate(p.y, la, deeps));
  };
  const warps = new Map<string, { move: Warp; turn: Quaternion | null }>();
  for (const name of ['root', 'mover', 'body', 'spine', 'chest', 'head']) warps.set(name, { move: trunk, turn: null });
  const legs = (b.leg / a.leg + hips) / 2;
  for (const s of ['r', 'l']) {
    for (const [name, next, thick] of [['arm', 'fore', b.arm / a.arm], ['fore', 'hand', b.arm / a.arm], ['hand', null, b.arm / a.arm], ['thigh', 'shin', legs], ['shin', 'foot', legs]] as const) {
      const key = `${name}_${s}`;
      const from = vec(a.joints[key]!);
      const to = vec(b.joints[key]!);
      const wayA = vec(next ? a.joints[`${next}_${s}`]! : a.tips[key]!).sub(from);
      const wayB = vec(next ? b.joints[`${next}_${s}`]! : b.tips[key]!).sub(to);
      const long = wayB.length() / wayA.length();
      wayA.normalize();
      wayB.normalize();
      const turn = new Quaternion().setFromUnitVectors(wayA, wayB);
      const move: Warp = (p, out) => {
        out.copy(p).sub(from);
        const along = out.dot(wayA);
        return out.addScaledVector(wayA, -along).multiplyScalar(thick).applyQuaternion(turn).addScaledVector(wayB, along * long).add(to);
      };
      warps.set(key, { move, turn });
    }
    const key = `foot_${s}`;
    const from = a.joints[key]!;
    const to = b.joints[key]!;
    const high = (to[1] - b.floor) / (from[1] - a.floor);
    const size = Math.sqrt(high * legs);
    warps.set(key, { move: (p, out) => out.set(to[0] + (p.x - from[0]) * size, b.floor + (p.y - a.floor) * high, to[2] + (p.z - from[2]) * size), turn: null });
    // The joints of the cloth lie between the trunk and a limb: so does what they carry. Files made before them have none.
    for (const [name, limb, share] of [['cap', 'arm', 0.5], ['hip', 'thigh', 0.5], ['fall', 'thigh', 0.5], ['drop', 'shin', 1]] as const) {
      const at = `${name}_${s}`;
      if (!a.joints[at] || !b.joints[at]) continue;
      const { move, turn } = warps.get(`${limb}_${s}`)!;
      const other = new Vector3();
      warps.set(at, { move: (p, out) => (move(p, other), trunk(p, out).lerp(other, share)), turn: turn && new Quaternion().slerp(turn, share) });
    }
  }
  return warps;
}

/** The nearest joint both bodies have, going up. */
export function sharedJoint(name: string, parents: BodyFit['parents'], known: ReadonlyMap<string, unknown>): string {
  let at: string | null | undefined = name;
  while (at && !known.has(at)) at = parents[at];
  return at ?? 'root';
}

const hsl = { h: 0, s: 0, l: 0 };
const scratch = new Color();

/** The colours of a piece, and how much of its surface each point stands for. */
export interface Dyed {
  colours: { count: number; getX(i: number): number; getY(i: number): number; getZ(i: number): number };
  area: ArrayLike<number>;
}

/** The colours of a mesh with the surface around each point: a thin strap has more points than a wide sleeve. */
export function dyedOf(mesh: Mesh): Dyed {
  const { index, attributes } = mesh.geometry;
  const p = attributes.position as BufferAttribute;
  const area = new Float32Array(p.count);
  // Positions may be packed: a skinned mesh keeps its true size in the inverse bind matrix.
  const bind = (mesh as SkinnedMesh).isSkinnedMesh ? (mesh as SkinnedMesh).skeleton.boneInverses[0] : mesh.matrixWorld;
  const size = Math.abs(bind?.determinant() ?? 1) ** (2 / 3);
  const [a, b, c] = [new Vector3(), new Vector3(), new Vector3()];
  const n = index?.count ?? p.count;
  for (let i = 0; i + 2 < n; i += 3) {
    const [x, y, z] = index ? [index.getX(i), index.getX(i + 1), index.getX(i + 2)] : [i, i + 1, i + 2];
    a.fromBufferAttribute(p, x);
    const face = b.fromBufferAttribute(p, y).sub(a).cross(c.fromBufferAttribute(p, z).sub(a)).length() * size;
    area[x]! += face;
    area[y]! += face;
    area[z]! += face;
  }
  return { colours: attributes.color as BufferAttribute, area };
}

/** The colour that covers most of a piece (linear), dark seams and highlights left aside. Pure. */
export function mainColour(pieces: readonly Dyed[]): Color {
  const bins = new Map<number, [number, number, number, number]>();
  for (const { colours: c, area } of pieces) {
    for (let i = 0; i < c.count; i++) {
      const w = area[i] ?? 0;
      if (w === 0) continue;
      const [r, g, b] = [c.getX(i), c.getY(i), c.getZ(i)];
      scratch.setRGB(r, g, b).getHSL(hsl);
      const key = hsl.s < 0.12 ? 100 + Math.round(Math.sqrt(hsl.l) * 5) : Math.round(hsl.h * 16) % 16;
      const bin = bins.get(key) ?? [0, 0, 0, 0];
      bins.set(key, [bin[0] + r * w, bin[1] + g * w, bin[2] + b * w, bin[3] + w]);
    }
  }
  let best: [number, number, number, number] = [1, 1, 1, 1];
  let most = 0;
  for (const bin of bins.values()) if (bin[3] > most) [best, most] = [bin, bin[3]];
  return new Color(best[0] / best[3], best[1] / best[3], best[2] / best[3]);
}

const light = (r: number, g: number, b: number): number => 0.2126 * r + 0.7152 * g + 0.0722 * b;

/** A copy of vertex colours where what is near `from` becomes `to`; folds and shadows stay. `reach` 1: only near hues, Infinity: every point. Pure. */
export function repaint(colours: BufferAttribute, from: Color, to: Color, reach = 1): Float32BufferAttribute {
  const n = colours.count;
  const out = new Float32Array(n * 4);
  const base = light(from.r, from.g, from.b) + 1e-4;
  const sum = from.r + from.g + from.b + 1e-4;
  for (let i = 0; i < n; i++) {
    const [r, g, b] = [colours.getX(i), colours.getY(i), colours.getZ(i)];
    const own = light(r, g, b);
    const total = r + g + b + 1e-4;
    // The distance of the hues, whatever the light on them.
    const far = Math.abs(r / total - from.r / sum) + Math.abs(g / total - from.g / sum) + Math.abs(b / total - from.b / sum);
    const k = Math.min(1, Math.max(0, 1 - (far - 0.16 * reach) / 0.12)) * (Number.isFinite(reach) ? 1 : 0) + (Number.isFinite(reach) ? 0 : 1);
    const shade = Math.min(1.6, own / base);
    out[i * 4] = Math.min(1, r + (to.r * shade - r) * k);
    out[i * 4 + 1] = Math.min(1, g + (to.g * shade - g) * k);
    out[i * 4 + 2] = Math.min(1, b + (to.b * shade - b) * k);
    out[i * 4 + 3] = 1;
  }
  return new Float32BufferAttribute(out, 4);
}

/** A plain copy of a packed attribute. */
function plain(from: BufferAttribute, size: 3 | 4): Float32BufferAttribute {
  const out = new Float32Array(from.count * size);
  for (let i = 0; i < from.count; i++) for (let k = 0; k < size; k++) out[i * size + k] = from.getComponent(i, k);
  return new Float32BufferAttribute(out, size);
}

/** The points of a pack's piece at rest, as plain numbers of the figure's frame. */
function restPoints(mesh: SkinnedMesh, fit: BodyFit): Float32Array {
  const p = mesh.geometry.getAttribute('position');
  const root = fit.joints[mesh.skeleton.bones[0]!.name]!;
  const m = mesh.skeleton.boneInverses[0]!;
  const v = new Vector3();
  const out = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).applyMatrix4(m);
    out.set([v.x + root[0], v.y + root[1], v.z + root[2]], i * 3);
  }
  return out;
}

const partOf = (name: string): string => name.replace(/^skin_/, '');

function meshesOf(root: Object3D): Map<string, Mesh> {
  const found = new Map<string, Mesh>();
  root.traverse((node) => {
    if ((node as Mesh).isMesh) found.set(partOf(node.name), node as Mesh);
  });
  return found;
}

/** A thing held in a hand. */
interface Held {
  group: Group;
  hand: Bone;
  hold: Hold;
  /** From the thing's own frame to the hand's. */
  inHand: Quaternion;
  way: Vector3;
}

const basis = (g: Grip): Quaternion => {
  const up = vec(g.up).normalize();
  const out = vec(g.out);
  out.addScaledVector(up, -out.dot(up)).normalize();
  return new Quaternion().setFromRotationMatrix(new Matrix4().makeBasis(out, up, new Vector3().crossVectors(out, up)));
};

/** What a figure wears now: made once for a figure on stage, dressed as often as wished. */
export class ChibiWardrobe {
  private readonly own: Map<string, Mesh>;
  private readonly bones = new Map<string, Bone>();
  private readonly skeleton: Skeleton;
  private readonly order: Map<string, number>;
  private readonly natural = new Map<Mesh, BufferAttribute>();
  /** Whose hair is on the head. */
  private hair: BodyFit;
  private added: Object3D[] = [];
  private made: (BufferGeometry | Material)[] = [];
  private held: Held[] = [];
  private fists: { bone: Bone; turn: Quaternion; before: Quaternion }[] = [];

  constructor(
    private readonly figure: Object3D,
    private readonly wear: Wear,
  ) {
    this.own = meshesOf(figure);
    this.hair = wear.fit;
    figure.traverse((node) => {
      if ((node as Bone).isBone) this.bones.set(node.name, node as Bone);
    });
    const names = Object.keys(wear.fit.joints).filter((n) => this.bones.has(n));
    this.order = new Map(names.map((n, i) => [n, i]));
    this.skeleton = new Skeleton(
      names.map((n) => this.bones.get(n)!),
      names.map((n) => new Matrix4().makeTranslation(vec(wear.fit.joints[n]!).negate())),
    );
  }

  /** Undresses, then puts the outfit on. A slot that is not named keeps the figure's own piece. */
  dress(outfit: Outfit, bareHair: WearPack | null): void {
    this.clear();
    const { wear } = this;
    const chosen: Outfit = { ...outfit };
    const is = (slot: WearSlot): WearChoice => chosen[slot] ?? { from: 'own', colour: null };
    if (wear.bald && is('hat').from !== 'own' && is('hair').from === 'own' && bareHair) {
      const tone = is('hair').colour ?? (wear.hair ? `#${new Color(...wear.hair).getHexString()}` : null);
      chosen.hair = { from: bareHair, colour: tone };
    }
    const hair = is('hair').from;
    this.hair = typeof hair === 'string' ? wear.fit : hair.wear.fit;
    for (const slot of WEAR_SLOTS) {
      const { from, colour } = is(slot);
      const mine = wear.slots[slot]?.parts ?? [];
      if (from === 'own') {
        if (colour) this.paint(mine.filter((n) => !wear.skinParts.includes(n)).flatMap((n) => this.own.get(n) ?? []), colour);
        continue;
      }
      for (const name of mine) this.show(name, false);
      if (from !== 'none') this.put(slot, from, colour);
    }
    for (const [name, slots] of Object.entries(wear.shared)) this.show(name, slots.every((s) => is(s).from === 'own'));
    this.handsFor(is('gloves'));
    if ((['top', 'bottom', 'shoes'] as const).some((s) => is(s).from !== 'own')) this.limbs();
  }

  /** After the mixer, each frame: fingers round what is held, lanterns down, staffs up. */
  update(): void {
    if (this.fists.length === 0 && this.held.length === 0) return;
    for (const { bone, turn } of this.fists) bone.quaternion.copy(turn);
    this.figure.updateWorldMatrix(true, false);
    const facing = new Quaternion().setFromRotationMatrix(new Matrix4().extractRotation(this.figure.matrixWorld));
    const body = new Quaternion();
    const hand = new Quaternion();
    const turn = new Quaternion();
    const way = new Vector3();
    for (const h of this.held) {
      if (h.hold === 'hand') continue;
      h.hand.updateWorldMatrix(true, false);
      hand.setFromRotationMatrix(new Matrix4().extractRotation(h.hand.matrixWorld));
      if (h.hold === 'hang') {
        const mover = this.bones.get('mover');
        body.copy(facing);
        if (mover) body.multiply(new Quaternion(0, mover.quaternion.y, 0, mover.quaternion.w).normalize());
        turn.setFromUnitVectors(h.way, DOWN).premultiply(body);
      } else {
        turn.copy(hand).multiply(h.inHand);
        way.copy(h.way).applyQuaternion(turn);
        const goal = way.clone().multiplyScalar(1 - UPRIGHT).addScaledVector(UP, UPRIGHT).normalize();
        turn.premultiply(new Quaternion().setFromUnitVectors(way, goal));
      }
      h.group.quaternion.copy(hand.invert().multiply(turn));
    }
  }

  /** Back to the figure's own clothes. */
  clear(): void {
    for (const node of this.added) node.removeFromParent();
    for (const thing of this.made) thing.dispose();
    for (const [mesh, colour] of this.natural) mesh.geometry.setAttribute('color', colour);
    for (const mesh of this.own.values()) mesh.visible = true;
    // The mixer writes a joint again only when its track changes: a finger that never moves would stay closed.
    for (const { bone, before } of this.fists) bone.quaternion.copy(before);
    this.added = [];
    this.made = [];
    this.held = [];
    this.fists = [];
    this.natural.clear();
  }

  dispose(): void {
    this.clear();
    this.skeleton.dispose();
  }

  private show(name: string, seen: boolean): void {
    const mesh = this.own.get(name);
    if (mesh) mesh.visible = seen;
  }

  private setColour(mesh: Mesh, colour: BufferAttribute): void {
    if (!this.natural.has(mesh)) this.natural.set(mesh, mesh.geometry.getAttribute('color') as BufferAttribute);
    mesh.geometry.setAttribute('color', colour);
  }

  private paint(meshes: Mesh[], colour: string): void {
    const of = (m: Mesh): BufferAttribute => m.geometry.getAttribute('color') as BufferAttribute;
    if (meshes.length === 0) return;
    const from = mainColour(meshes.map(dyedOf));
    const to = new Color(colour);
    for (const m of meshes) this.setColour(m, repaint(of(m), from, to));
  }

  private put(slot: WearSlot, pack: WearPack, colour: string | null): void {
    const other = slot === 'prop_r' ? 'prop_l' : 'prop_r';
    const item = pack.wear.slots[slot] ?? (slot.startsWith('prop') ? pack.wear.slots[other] : undefined);
    if (!item) return;
    const all = meshesOf(pack.root);
    const pieces = item.parts.flatMap((name) => {
      const mesh = all.get(name) as SkinnedMesh | undefined;
      return mesh?.isSkinnedMesh ? [{ name, mesh }] : [];
    });
    const colourOf = (m: Mesh): BufferAttribute => m.geometry.getAttribute('color') as BufferAttribute;
    const dyed = pieces.filter((p) => !pack.wear.skinParts.includes(p.name)).map((p) => dyedOf(p.mesh));
    const main = colour && dyed.length > 0 ? mainColour(dyed) : null;
    const tint = (name: string, mesh: Mesh): BufferAttribute => {
      if (pack.wear.skinParts.includes(name)) return repaint(colourOf(mesh), new Color(...pack.wear.skin), new Color(...this.wear.skin), Infinity);
      return main && colour ? repaint(colourOf(mesh), main, new Color(colour)) : colourOf(mesh);
    };
    if (slot === 'prop_r' || slot === 'prop_l') {
      this.hold(slot === 'prop_r' ? 'r' : 'l', pack.wear.slots[slot] ? slot : other, item, pieces, pack.wear, tint);
      return;
    }
    for (const { name, mesh } of pieces) {
      const geometry = this.refit(slot, mesh, pack.wear);
      geometry.setAttribute('color', tint(name, mesh));
      this.add(geometry, mesh.material);
    }
  }

  private add(geometry: BufferGeometry, material: Material | Material[]): void {
    const mesh = new SkinnedMesh(geometry, material);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    this.figure.add(mesh);
    mesh.updateMatrixWorld(true);
    mesh.bind(this.skeleton, new Matrix4());
    this.added.push(mesh);
    this.made.push(geometry);
  }

  /** A piece's points and joints on this body. */
  private refit(slot: WearSlot, mesh: SkinnedMesh, from: Wear): BufferGeometry {
    const a = from.fit;
    const b = this.wear.fit;
    const source = mesh.geometry;
    const rest = restPoints(mesh, a);
    const normals = source.getAttribute('normal');
    const joints = source.getAttribute('skinIndex');
    const weights = source.getAttribute('skinWeight');
    const n = joints.count;
    const place = new Float32Array(n * 3);
    const normal = new Float32Array(n * 3);
    const index = new Uint16Array(n * 4);
    const weight = new Float32Array(n * 4);
    const top = slot === 'hat' ? headWarp(a.crown, crownWith(this.hair, b)) : slot === 'hair' ? hairWarp(a, b) : null;
    const warps = bodyWarps(a, b);
    const names = mesh.skeleton.bones.map((bone) => sharedJoint(bone.name, a.parents, warps));
    const p = new Vector3();
    const q = new Vector3();
    const m = new Vector3();
    const u = new Vector3();
    const sum = new Vector3();
    const sumN = new Vector3();
    for (let i = 0; i < n; i++) {
      p.fromArray(rest, i * 3);
      m.fromBufferAttribute(normals, i);
      sum.set(0, 0, 0);
      sumN.set(0, 0, 0);
      if (top) {
        top(p, sum);
        sumN.copy(m);
        index[i * 4] = this.order.get('head')!;
        weight[i * 4] = 1;
      } else {
        for (let k = 0; k < 4; k++) {
          const w = weights.getComponent(i, k);
          if (w === 0) continue;
          const name = names[joints.getComponent(i, k)]!;
          const warp = warps.get(name)!;
          sum.addScaledVector(warp.move(p, q), w);
          sumN.addScaledVector(warp.turn ? u.copy(m).applyQuaternion(warp.turn) : m, w);
          index[i * 4 + k] = this.order.get(name)!;
          weight[i * 4 + k] = w;
        }
      }
      sum.toArray(place, i * 3);
      sumN.normalize().toArray(normal, i * 3);
    }
    const out = new BufferGeometry();
    out.setAttribute('position', new Float32BufferAttribute(place, 3));
    out.setAttribute('normal', new Float32BufferAttribute(normal, 3));
    out.setAttribute('skinIndex', new Uint16BufferAttribute(index, 4));
    out.setAttribute('skinWeight', new Float32BufferAttribute(weight, 4));
    if (source.index) out.setIndex(source.index.clone());
    return out;
  }

  private hold(side: 'r' | 'l', slot: WearSlot, item: WearItem, pieces: { name: string; mesh: SkinnedMesh }[], from: Wear, tint: (name: string, mesh: Mesh) => BufferAttribute): void {
    const hand = this.bones.get(`hand_${side}`);
    const mine = this.wear.grips[side];
    const its = from.grips[slot === 'prop_r' ? 'r' : 'l'];
    if (!hand || !mine || !its) return;
    const group = new Group();
    const points = pieces.map(({ mesh }) => restPoints(mesh, from.fit));
    const way = vec(item.way ?? [0, -1, 0]).normalize();
    group.scale.setScalar(this.sizeOf(item.hold, side, from, its, way, points));
    group.position.copy(vec(mine.at).sub(vec(this.wear.fit.joints[`hand_${side}`]!)));
    const inHand = basis(mine).multiply(basis(its).invert());
    group.quaternion.copy(inHand);
    for (const [n, { name, mesh }] of pieces.entries()) {
      const rest = points[n]!;
      for (let i = 0; i < rest.length; i += 3) {
        rest[i]! -= its.at[0];
        rest[i + 1]! -= its.at[1];
        rest[i + 2]! -= its.at[2];
      }
      const geometry = new BufferGeometry();
      geometry.setAttribute('position', new Float32BufferAttribute(rest, 3));
      geometry.setAttribute('normal', plain(mesh.geometry.getAttribute('normal') as BufferAttribute, 3));
      geometry.setAttribute('color', tint(name, mesh));
      if (mesh.geometry.index) geometry.setIndex(mesh.geometry.index.clone());
      const piece = new Mesh(geometry, mesh.material);
      piece.castShadow = piece.receiveShadow = true;
      piece.frustumCulled = false;
      group.add(piece);
      this.made.push(geometry);
    }
    hand.add(group);
    this.added.push(group);
    this.held.push({ group, hand, hold: item.hold ?? 'hand', inHand, way });
    for (const [name, turn] of Object.entries(this.wear.closed)) {
      const bone = this.bones.get(name);
      if (bone && name.endsWith(`_${side}`)) this.fists.push({ bone, turn: new Quaternion(...turn), before: bone.quaternion.clone() });
    }
  }

  /** As big for this figure as it was for its owner; a thing that hangs never drags on the ground when the arm is down. */
  private sizeOf(hold: Hold | undefined, side: 'r' | 'l', from: Wear, its: Grip, way: Vector3, points: Float32Array[]): number {
    const { fit } = this.wear;
    const size = (fit.crown.top - fit.floor) / (from.fit.crown.top - from.fit.floor);
    if (hold !== 'hang') return size;
    let low = 0;
    for (const p of points) {
      for (let i = 0; i < p.length; i += 3) low = Math.max(low, (p[i]! - its.at[0]) * way.x + (p[i + 1]! - its.at[1]) * way.y + (p[i + 2]! - its.at[2]) * way.z);
    }
    const at = (n: string): Vector3 => vec(fit.joints[`${n}_${side}`]!);
    const arm = at('arm').distanceTo(at('fore')) + at('fore').distanceTo(at('hand')) + 0.6 * at('hand').distanceTo(vec(fit.tips[`hand_${side}`]!));
    return Math.min(size, (0.96 * (at('arm').y - arm - fit.floor)) / Math.max(low, 1e-3));
  }

  /** Gloves are cuffs and the colour of the hands. */
  private handsFor(gloves: WearChoice): void {
    if (gloves.from === 'own' && !gloves.colour) return;
    for (const side of ['r', 'l'] as const) {
      const mesh = this.own.get(`hand_${side}`);
      const now = this.wear.hand[side];
      if (!mesh || !now) continue;
      const mine = this.wear.gloved.includes(side);
      const leather = gloves.from === 'own' ? mine : gloves.from !== 'none' && gloves.from.wear.gloved.includes(side);
      if (!leather && !mine) continue;
      const their = gloves.from !== 'own' && gloves.from !== 'none' ? gloves.from.wear.hand[side] : now;
      const to = !leather ? new Color(...this.wear.skin) : gloves.colour ? new Color(gloves.colour) : new Color(...(their ?? now));
      this.setColour(mesh, repaint(mesh.geometry.getAttribute('color') as BufferAttribute, new Color(...now), to, Infinity));
    }
  }

  /** Bare arms and legs under borrowed clothes: a short sleeve or a low shoe never opens on nothing. */
  private limbs(): void {
    const { fit, skin } = this.wear;
    const place: number[] = [];
    const normal: number[] = [];
    const bone: number[] = [];
    const faces: number[] = [];
    const AROUND = 12;
    const tube = (name: string, a: Vector3, b: Vector3, ra: number, rb: number): void => {
      const way = b.clone().sub(a).normalize();
      const x = new Vector3(0, 0, 1).cross(way).normalize();
      const z = new Vector3().crossVectors(way, x);
      const start = place.length / 3;
      const rows = [[-0.7, 0.7, a, ra], [0, 1, a, ra], [0, 1, b, rb], [0.7, 0.7, b, rb]] as const;
      for (const [along, wide, at, r] of rows) {
        for (let i = 0; i < AROUND; i++) {
          const t = (2 * Math.PI * i) / AROUND;
          const n = x.clone().multiplyScalar(Math.cos(t)).addScaledVector(z, Math.sin(t));
          const p = at.clone().addScaledVector(n, r * wide).addScaledVector(way, r * along);
          place.push(p.x, p.y, p.z);
          normal.push(n.x, n.y, n.z);
          bone.push(this.order.get(name)!, 0, 0, 0);
        }
      }
      for (let r = 0; r < rows.length - 1; r++) {
        for (let i = 0; i < AROUND; i++) {
          const j = (i + 1) % AROUND;
          const [p, q, s, t] = [start + r * AROUND + i, start + r * AROUND + j, start + (r + 1) * AROUND + i, start + (r + 1) * AROUND + j];
          faces.push(p, q, s, q, t, s);
        }
      }
    };
    const at = (n: string): Vector3 => vec(fit.joints[n]!);
    for (const s of ['r', 'l']) {
      tube(`arm_${s}`, at(`arm_${s}`), at(`fore_${s}`), 0.62 * fit.arm, 0.60 * fit.arm);
      tube(`fore_${s}`, at(`fore_${s}`), at(`hand_${s}`), 0.60 * fit.arm, 0.54 * fit.arm);
      tube(`thigh_${s}`, at(`thigh_${s}`), at(`shin_${s}`), 0.52 * fit.leg, 0.50 * fit.leg);
      tube(`shin_${s}`, at(`shin_${s}`), at(`foot_${s}`), 0.50 * fit.leg, 0.46 * fit.leg);
    }
    const geometry = new BufferGeometry();
    const n = place.length / 3;
    geometry.setAttribute('position', new Float32BufferAttribute(place, 3));
    geometry.setAttribute('normal', new Float32BufferAttribute(normal, 3));
    geometry.setAttribute('skinIndex', new Uint16BufferAttribute(bone, 4));
    geometry.setAttribute('skinWeight', new Float32BufferAttribute(Array.from({ length: n * 4 }, (_, i) => (i % 4 === 0 ? 1 : 0)), 4));
    geometry.setIndex(faces);
    const material = new MeshStandardMaterial({ color: new Color(...skin), roughness: 0.62 });
    this.made.push(material);
    this.add(geometry, material);
  }
}
