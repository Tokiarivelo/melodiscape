/**
 * The powers of a fight version: the same light and matter as `chibi-effects.ts`, drawn from one store. The triangles of a move lie together, so a move draws one range of one mesh for each kind;
 * each effect is a bone, and its fade and its span are read in a small table by the number of that bone. Nothing is made, compiled or sent to the card during a blow but the table.
 */
import { DataTexture, DoubleSide, FloatType, FrontSide, NearestFilter, NormalBlending, RGBAFormat, ShaderMaterial, Vector2, type AnimationClip, type IUniform, type Material, type Object3D, type SkinnedMesh } from 'three';
import { EFFECT_FRAGMENT, EFFECT_VERTEX, MAX_LAMPS, PowerLamps, readMarks, valueAt, type Marks, type Track } from '../chibi-effects';
import { stoneMaterial } from '../chibi-stone';
import { FIGHT_KINDS, SOLID_KINDS, type FightKind, type FightParts, type FightTold } from './fight-file';

/** After the ground (-1), before and after the shadows and whatever else stands on it (0). */
const ORDER: Readonly<Record<FightKind, number>> = { stone: 0, ink: -0.75, floor: -0.5, matter: 0, light: 1 };
/** A bone of a cat: `bone_`, the name of its effect without `fx_`, then its own. */
const JOINT = /^bone_(.+?_\d+)_[a-z]/;
/** The effect a bone carries. */
export const effectOf = (bone: string): string => bone.replace(JOINT, (_, effect: string) => `fx_${effect}|`).split('|')[0]!;
/** An effect smaller than this is not there. */
const NOTHING = 1e-4;

interface Shown {
  bone: number;
  node: Object3D;
  fade: Track | undefined;
  draw: Track | undefined;
}

export class FightEffects {
  /** 1 when the picture is drawn in high dynamic range (the cinema mode). */
  readonly film: IUniform<number> = { value: 0 };
  /** False when the figure holds something else than its own lantern or staff. */
  armed = true;
  private readonly marks: ReadonlyMap<string, Marks>;
  private readonly moves = new Map<string, Shown[]>();
  private readonly time: IUniform<number> = { value: 0 };
  private readonly floor: IUniform<Vector2> = { value: new Vector2() };
  private readonly table: DataTexture;
  private readonly rows: Float32Array;
  private readonly materials: Material[] = [];
  private readonly lamps: PowerLamps;
  private last: Shown[] = [];

  /** `lamps`: how many lamps the powers may light (none for a slow device). */
  constructor(
    root: Object3D,
    private readonly parts: FightParts,
    private readonly told: FightTold,
    clips: readonly AnimationClip[],
    height: number,
    lamps = MAX_LAMPS,
    shadows = false,
  ) {
    this.marks = new Map(clips.map((clip) => [clip.name, readMarks(clip)]));
    const bonesOf = (solid: boolean) => FIGHT_KINDS.filter((kind) => SOLID_KINDS.includes(kind) === solid).map((kind) => this.store(kind)).find((mesh) => mesh)?.skeleton.bones ?? [];
    const soft = bonesOf(false);
    const bones = [...soft, ...bonesOf(true)];
    this.rows = new Float32Array(4 * Math.max(1, bones.length));
    this.table = new DataTexture(this.rows, Math.max(1, bones.length), 1, RGBAFormat, FloatType);
    this.table.minFilter = this.table.magFilter = NearestFilter;
    this.table.needsUpdate = true;
    bones.forEach((node, bone) => {
      const effect = effectOf(node.name);
      const move = effect.slice(3, effect.lastIndexOf('_'));
      const marks = this.marks.get(move);
      if (!marks) return;
      const mine = this.moves.get(move) ?? [];
      mine.push({ bone, node, fade: marks.fade.get(effect), draw: marks.draw.get(effect) });
      this.moves.set(move, mine);
    });
    for (const kind of FIGHT_KINDS) {
      const mesh = this.store(kind);
      if (!mesh) continue;
      const first = SOLID_KINDS.includes(kind) ? soft.length : 0;
      const inked = kind === 'ink';
      const defines: Record<string, string> = { POOLED: '' };
      if (kind === 'floor') defines.LYING = '';
      if (inked) defines.JOINTED = '';
      const material = kind === 'stone' ? stoneMaterial(height, this.floor, { value: 1 }, { marks: { value: this.table }, first }) : new ShaderMaterial({
        defines,
        uniforms: { uMarks: { value: this.table }, uFirst: { value: first }, uUnit: { value: unitOf(mesh) }, uTime: this.time, uFilm: this.film, uFloor: this.floor },
        vertexShader: EFFECT_VERTEX,
        fragmentShader: EFFECT_FRAGMENT,
        // Inked bodies hide themselves and each other: their black line is a second skin seen from inside.
        side: inked ? FrontSide : DoubleSide,
        transparent: true,
        depthWrite: inked,
        blending: NormalBlending,
        premultipliedAlpha: true,
        // Light adds: the order of its triangles says nothing. Water and dust draw their far side first.
        forceSinglePass: kind !== 'matter',
      });
      mesh.material = material;
      mesh.visible = false;
      mesh.frustumCulled = false;
      mesh.castShadow = mesh.receiveShadow = shadows && kind === 'stone';
      mesh.renderOrder = ORDER[kind];
      this.materials.push(material);
    }
    this.lamps = new PowerLamps(root, height, [...this.marks.values()].some((m) => m.lamps.length > 0) ? lamps : 0);
  }

  /** The figure of this height has been let down by `drop` on a floor at 0. */
  stand(drop: number, height: number): void {
    this.floor.value.set(0.004 * height, drop);
  }

  /** Shows the effects of `move` at `t`; answers how far the studio goes down (0-1). */
  show(move: string | null, t: number): number {
    const name = move === null || (move === 'idle' && !this.armed) ? '' : move;
    const marks = this.marks.get(name);
    const mine = this.moves.get(name) ?? [];
    this.time.value = t;
    if (mine !== this.last) for (const { bone } of this.last) this.rows.fill(0, 4 * bone, 4 * bone + 4);
    this.last = mine;
    let some = false;
    for (const { bone, node, fade, draw } of mine) {
      const s = node.scale;
      const strength = Math.max(s.x, s.y, s.z) > NOTHING ? (fade ? valueAt(fade, t) : 1) : 0;
      some ||= strength > 0.003;
      this.rows[4 * bone] = strength;
      this.rows[4 * bone + 1] = draw ? valueAt(draw, t, 1) : -1;
      this.rows[4 * bone + 2] = draw ? valueAt(draw, t, 2) : 2;
    }
    if (mine.length > 0) this.table.needsUpdate = true;
    for (const kind of FIGHT_KINDS) {
      const mesh = this.store(kind);
      const range = this.told.ranges[kind].get(name);
      if (!mesh) continue;
      mesh.visible = some && range !== undefined;
      if (range) mesh.geometry.setDrawRange(3 * range[0], 3 * range[1]);
    }
    this.lamps.show(marks, t);
    return marks ? Math.min(1, Math.max(0, valueAt(marks.dark, t))) : 0;
  }

  dispose(): void {
    for (const material of this.materials) material.dispose();
    this.table.dispose();
    this.lamps.dispose();
  }

  private store(kind: FightKind): SkinnedMesh | undefined {
    return this.parts.store[kind];
  }
}

/** The length the packed places of a mesh are counted in: the scale of what takes them to their bones. */
function unitOf(mesh: SkinnedMesh): number {
  const m = mesh.skeleton.boneInverses[0]?.elements;
  return m ? Math.hypot(m[0]!, m[1]!, m[2]!) || 1 : 1;
}
