/**
 * The powers of a fight version: the same light and matter as `chibi-effects.ts`, drawn from one store. The triangles of a move lie together, so a move draws one range of one mesh for each kind;
 * each effect is a bone, and its fade and its span are read in a small table by the number of that bone. Nothing is made, compiled or sent to the card during a blow but the table.
 */
import { DataTexture, DoubleSide, FloatType, NearestFilter, NormalBlending, RGBAFormat, ShaderMaterial, Vector2, type AnimationClip, type IUniform, type Object3D, type SkinnedMesh } from 'three';
import { EFFECT_FRAGMENT, EFFECT_VERTEX, MAX_LAMPS, PowerLamps, readMarks, valueAt, type Marks, type Track } from '../chibi-effects';
import { FIGHT_KINDS, type FightKind, type FightParts, type FightTold } from './fight-file';

/** After the ground (-1), before and after the shadows and whatever else stands on it (0). */
const ORDER: Readonly<Record<FightKind, number>> = { floor: -0.5, matter: 0, light: 1 };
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
  private readonly materials: ShaderMaterial[] = [];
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
  ) {
    this.marks = new Map(clips.map((clip) => [clip.name, readMarks(clip)]));
    const bones = FIGHT_KINDS.map((kind) => this.store(kind)).find((mesh) => mesh)?.skeleton.bones ?? [];
    this.rows = new Float32Array(4 * Math.max(1, bones.length));
    this.table = new DataTexture(this.rows, Math.max(1, bones.length), 1, RGBAFormat, FloatType);
    this.table.minFilter = this.table.magFilter = NearestFilter;
    this.table.needsUpdate = true;
    bones.forEach((node, bone) => {
      const move = node.name.slice(3, node.name.lastIndexOf('_'));
      const marks = this.marks.get(move);
      if (!marks) return;
      const mine = this.moves.get(move) ?? [];
      mine.push({ bone, node, fade: marks.fade.get(node.name), draw: marks.draw.get(node.name) });
      this.moves.set(move, mine);
    });
    for (const kind of FIGHT_KINDS) {
      const mesh = this.store(kind);
      if (!mesh) continue;
      const material = new ShaderMaterial({
        defines: kind === 'floor' ? { POOLED: '', LYING: '' } : { POOLED: '' },
        uniforms: { uMarks: { value: this.table }, uTime: this.time, uFilm: this.film, uFloor: this.floor },
        vertexShader: EFFECT_VERTEX,
        fragmentShader: EFFECT_FRAGMENT,
        side: DoubleSide,
        transparent: true,
        depthWrite: false,
        blending: NormalBlending,
        premultipliedAlpha: true,
        // Light adds: the order of its triangles says nothing. Water and dust draw their far side first.
        forceSinglePass: kind !== 'matter',
      });
      mesh.material = material;
      mesh.visible = false;
      mesh.frustumCulled = false;
      mesh.castShadow = mesh.receiveShadow = false;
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
