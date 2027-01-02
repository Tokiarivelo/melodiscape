/**
 * One fighter of a duel, drawn from a `FighterState` and nothing else: the same state gives the same picture, whatever was shown before. Everything it will ever need is made when it is
 * loaded: all its moves are bound to its bones, its effects are in one store.
 */
import { AnimationMixer, Box3, Group, LoopOnce, Mesh, Vector3, type AnimationAction, type AnimationClip, type Object3D, type SkinnedMesh, type Texture } from 'three';
import type { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { DuelMove, FighterFacts, FighterState } from '../../engine/duel/types';
import { duelPlace, reactionsOf } from '../chibi-duel';
import { ChibiGround } from '../chibi-ground';
import { readBlows, readMoves } from '../chibi-player';
import { disposeTree } from '../dispose-tree';
import { FightEffects } from './fight-effects';
import { FightTrail, trailsOf, type Trail } from './fight-trail';
import { fightParts, keepLevel, readFight } from './fight-file';
import type { FightQuality } from './fight-quality';
import { FightJolt } from './fight-jolt';
import { cutReel } from './fight-reel';

const DEG = Math.PI / 180;

const touchOf = ({ touch }: Readonly<Record<string, unknown>>): number | undefined => (Array.isArray(touch) && Number.isFinite(touch[0]) ? touch[0] : undefined);

/** What the marks of a file say of its moves, for the rehearsal and the rules. */
export function factsOf(clips: readonly AnimationClip[]): FighterFacts {
  const moves = readMoves(clips);
  return {
    moves: clips.map((clip, i): DuelMove => {
      const { azimuth, distance } = duelPlace(clip);
      const { name, kind, seconds } = moves[i]!;
      return { name, rule: clip.userData.rule, touch: touchOf(clip.userData), kind, seconds, foe: { azimuth, distance }, blows: readBlows(clip), reactions: reactionsOf(clip) };
    }),
  };
}

export class Fighter {
  readonly holder = new Group();
  /** The moves that have effects: those of its own file. */
  readonly great: readonly string[];
  readonly facts: FighterFacts;
  /** Height of the figure, in its own units. */
  readonly height: number;
  /** Where the body is over the floor, for its shadow. */
  readonly over = new Vector3();
  private readonly mixer: AnimationMixer;
  private readonly actions: ReadonlyMap<string, AnimationAction>;
  private readonly effects: FightEffects;
  private readonly ground: ChibiGround;
  private readonly body: Object3D;
  private readonly trail = new FightTrail();
  private readonly jolt: FightJolt;
  private readonly trails: ReadonlyMap<string, readonly Trail[]>;
  private playing: AnimationAction[] = [];

  private constructor(
    private readonly root: Object3D,
    films: readonly AnimationClip[],
    short: readonly AnimationClip[],
    yawDeg: number,
    quality: FightQuality,
  ) {
    const clips = [...films, ...short];
    this.great = films.map((clip) => clip.name);
    const told = readFight(root.userData)!;
    const parts = fightParts(root)!;
    keepLevel(parts, quality.level);
    root.rotation.y = yawDeg * DEG;
    root.updateMatrixWorld(true);
    const effects = new Set<Object3D>(Object.values(parts.store));
    const box = new Box3();
    root.traverse((node) => {
      // A bone takes the mesh out of the box it was loaded with.
      node.frustumCulled = false;
      if (!(node as Mesh).isMesh || effects.has(node)) return;
      box.expandByObject(node);
      node.castShadow = node.receiveShadow = quality.shadows > 0;
    });
    this.height = box.max.y - box.min.y;
    const centre = box.getCenter(new Vector3());
    root.position.set(-centre.x, -box.min.y, -centre.z);
    this.holder.add(root);
    root.add(this.trail.mesh);
    this.trails = new Map(short.map((clip) => [clip.name, trailsOf(clip.userData)]));
    this.holder.updateMatrixWorld(true);
    this.ground = new ChibiGround(root, this.height);
    this.body = root.getObjectByName('body') ?? root;
    this.jolt = new FightJolt(root);
    this.facts = factsOf(clips);
    this.effects = new FightEffects(root, parts, told, films, this.height, quality.lamps, quality.shadows > 0);
    this.mixer = new AnimationMixer(root);
    this.actions = new Map(
      clips.map((clip) => {
        const action = this.mixer.clipAction(clip).setLoop(LoopOnce, 1);
        action.clampWhenFinished = true;
        return [clip.name, action];
      }),
    );
  }

  /** Null when a file cannot be read or is not the fight version of a figure. `moves`: the file of its short moves, joints only, played on the same bones. */
  static async load(url: string, yawDeg: number, loader: GLTFLoader, quality: FightQuality, moves: string | null = null): Promise<Fighter | null> {
    try {
      const [{ scene, animations }, short] = await Promise.all([loader.loadAsync(url), moves ? loader.loadAsync(moves).catch(() => null) : null]);
      if (short) disposeTree(short.scene);
      const reel = short?.animations[0];
      const cut = reel ? cutReel(reel) : null;
      if (readFight(scene.userData) && fightParts(scene) && animations.length > 0 && (!moves || cut)) return new Fighter(scene, animations, cut ?? [], yawDeg, quality);
      disposeTree(scene);
    } catch {
      // Told by null: the page says that the fighter did not come.
    }
    return null;
  }

  /** The pictures of its matters, to be sent to the card before the fight. */
  pictures(): Texture[] {
    const found = new Set<Texture>();
    this.root.traverse((node) => {
      const { material } = node as Mesh;
      for (const value of Object.values(material ?? {})) if ((value as Texture | null)?.isTexture) found.add(value as Texture);
    });
    return [...found];
  }

  /** Draws it at a state; `scale`: heights of a fighter to units of the scene. Answers how far its power takes the light of the place, 0-1. */
  show(state: FighterState, scale: number): number {
    const { move, t, from, mix } = state;
    this.holder.visible = !state.away;
    const now = this.actions.get(move);
    const before = from ? this.actions.get(from.move) : undefined;
    for (const action of this.playing) if (action !== now && action !== before) action.stop();
    this.playing.length = 0;
    if (before && before !== now) this.hold(before, from!.t, 1 - mix);
    if (now) this.hold(now, t, before && before !== now ? mix : 1);
    this.jolt.undo();
    this.mixer.update(0);
    this.jolt.show(state.jolt);
    this.holder.position.set(state.x * scale, 0, 0);
    this.holder.rotation.y = state.turn * DEG;
    this.holder.updateMatrixWorld(true);
    this.holder.position.y = state.y * scale - this.ground.update();
    this.effects.stand(this.ground.drop, this.height);
    this.body.getWorldPosition(this.over);
    this.trail.show(this.trails.get(move) ?? [], t);
    return this.effects.show(move, t);
  }

  /** Triangles of the body that is shown. */
  triangles(): number {
    let count = 0;
    this.root.traverse((node) => {
      if (/^fight_(body|face)/.test(node.name) && (node as SkinnedMesh).isMesh) count += ((node as Mesh).geometry.index?.count ?? 0) / 3;
    });
    return count;
  }

  dispose(): void {
    this.mixer.stopAllAction();
    this.mixer.uncacheRoot(this.root);
    this.effects.dispose();
    this.trail.dispose();
    this.holder.removeFromParent();
    disposeTree(this.root);
  }

  private hold(action: AnimationAction, t: number, weight: number): void {
    if (!action.isRunning()) action.reset().play();
    action.paused = false;
    action.time = Math.min(t, action.getClip().duration);
    action.setEffectiveWeight(weight);
    this.playing.push(action);
  }
}
