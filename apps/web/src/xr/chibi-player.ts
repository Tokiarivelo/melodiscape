/**
 * Plays the moves baked in a chibi's GLB (skill `chibi-animate`): one move at a time, the guard between two moves, and
 * what makes a blow felt: the whole figure holds still for a moment on a hit, and the stage shakes.
 * No renderer, no clock of its own: the viewer calls `update(seconds)`.
 */
import { AnimationMixer, LoopOnce, LoopRepeat, type AnimationAction, type AnimationClip, type Object3D } from 'three';

export type ChibiMoveKind = 'idle' | 'entrance' | 'attack' | 'power' | 'ultimate' | 'hit' | 'down' | 'victory';
const KINDS: readonly string[] = ['idle', 'entrance', 'attack', 'power', 'ultimate', 'hit', 'down', 'victory'];

export interface ChibiMove {
  name: string;
  kind: ChibiMoveKind;
  /** The move's own name, in English and in French when the file has it. */
  title: string;
  titleFr: string;
  seconds: number;
}

interface Blow {
  t: number;
  power: number;
}

const FADE_S = 0.15;
/** How long a figure holds still on a blow. */
export const stopOf = (power: number): number => STOP_BASE_S + STOP_POWER_S * power;
const STOP_BASE_S = 0.04;
const STOP_POWER_S = 0.12;
/** After the contact: the burst of the blow is then at its widest, and that is the picture to hold (games draw it widest at once). */
const STOP_AFTER_S = 0.06;
const SHAKE_DECAY = 9;

const text = (value: unknown, fallback: string): string => (typeof value === 'string' && value ? value : fallback);

/** The moves of a file, as its extras describe them; a clip without extras keeps its name. The extras are data from a file: checked, never trusted. */
export function readMoves(clips: readonly AnimationClip[]): ChibiMove[] {
  return clips.map((clip) => {
    const extras = clip.userData as Record<string, unknown>;
    const title = text(extras.title, clip.name);
    const kind = text(extras.kind, 'attack');
    return {
      name: clip.name,
      kind: (KINDS.includes(kind) ? kind : 'attack') as ChibiMoveKind,
      title,
      titleFr: text(extras.title_fr, title),
      seconds: clip.duration,
    };
  });
}

export function readBlows(clip: AnimationClip): Blow[] {
  const events = (clip.userData as Record<string, unknown>).events;
  if (!Array.isArray(events)) return [];
  return (events as Partial<Blow>[])
    .filter((e): e is Blow => Number.isFinite(e?.t) && Number.isFinite(e?.power))
    .map((e) => ({ t: Math.min(clip.duration, e.t + STOP_AFTER_S), power: Math.min(1, Math.max(0, e.power)) }))
    .sort((a, b) => a.t - b.t);
}

export class ChibiPlayer {
  readonly moves: ChibiMove[];
  /** Drawings in one second of a move, as in an animated film (12 is "on twos"); 0 is one for every picture. A blow always has its own drawing; the guard stays smooth. */
  drawings = 0;
  private readonly mixer: AnimationMixer;
  private readonly clips: ReadonlyMap<string, AnimationClip>;
  private action: AnimationAction | null = null;
  private blows: Blow[] = [];
  private struck = 0;
  private held = 0;
  private shakePower = 0;
  private shakeTime = 0;

  /** `calm`: reduced motion. No guard loop, no stop, no shake; a move plays only when asked, then everything is still. */
  constructor(
    private readonly root: Object3D,
    clips: readonly AnimationClip[],
    private readonly calm: boolean,
    private readonly onMove: (name: string | null) => void = () => undefined,
  ) {
    this.moves = readMoves(clips);
    this.clips = new Map(clips.map((clip) => [clip.name, clip]));
    this.mixer = new AnimationMixer(root);
    this.mixer.addEventListener('finished', () => this.rest());
  }

  /** The move on stage, the guard included; null when everything is still. */
  get current(): string | null {
    return this.action?.getClip().name ?? null;
  }

  /** The clip of a move, for what else its extras say. */
  clip(name: string | null): AnimationClip | undefined {
    return name === null ? undefined : this.clips.get(name);
  }

  get time(): number {
    return this.action?.time ?? 0;
  }

  /** Holds a move still at one of its moments, to look at it closely; `play` or `rest` goes on from there. */
  pose(name: string, seconds: number): boolean {
    const clip = this.clips.get(name);
    if (!clip) return false;
    this.mixer.stopAllAction();
    this.action = this.mixer.clipAction(clip).reset().setLoop(LoopOnce, 1).setEffectiveWeight(1).play();
    this.action.clampWhenFinished = true;
    this.action.time = Math.min(clip.duration - 1e-3, Math.max(0, seconds));
    this.blows = [];
    this.held = 0;
    this.shakePower = 0;
    this.mixer.update(0);
    this.onMove(this.kindOf(name) === 'idle' ? null : name);
    return true;
  }

  play(name: string): boolean {
    const clip = this.clips.get(name);
    if (!clip) return false;
    const idle = this.kindOf(name) === 'idle';
    const before = this.action;
    const next = this.mixer.clipAction(clip);
    next.reset().setLoop(idle ? LoopRepeat : LoopOnce, Infinity);
    next.clampWhenFinished = true;
    next.setEffectiveWeight(1).play();
    if (before && before !== next) next.crossFadeFrom(before, FADE_S, false);
    this.action = next;
    this.blows = idle || this.calm ? [] : readBlows(clip);
    this.held = 0;
    this.struck = 0;
    this.onMove(idle ? null : name);
    return true;
  }

  /** The pose it was modelled in, held. */
  freeze(): void {
    this.mixer.stopAllAction();
    this.action = null;
    this.blows = [];
    this.held = this.shakePower = 0;
  }

  /** Back to the guard, or to the modelled pose when calm. */
  rest(): void {
    const idle = this.moves.find((m) => m.kind === 'idle');
    if (this.calm || !idle) {
      this.mixer.stopAllAction();
      this.action = null;
      this.onMove(null);
    } else this.play(idle.name);
  }

  /** Advances by `seconds`; false when nothing moves any more (no need to draw again). */
  update(seconds: number): boolean {
    this.shakeTime += seconds;
    const held = Math.min(this.held, seconds);
    this.held -= held;
    let left = seconds - held;
    while (left > 0 && this.action) {
      const blow = this.blows[0];
      const until = blow ? Math.max(0, blow.t - this.action.time) : Infinity;
      if (!blow || until > left) {
        this.mixer.update(left);
        break;
      }
      this.mixer.update(until);
      left -= until;
      this.blows.shift();
      this.struck = blow.t;
      this.shakePower = blow.power;
      this.shakeTime = 0;
      this.held = stopOf(blow.power);
      const stop = Math.min(this.held, left);
      this.held -= stop;
      left -= stop;
    }
    this.holdDrawing();
    return this.action !== null || this.shake().x !== 0;
  }

  /** Shows the last drawing; the move itself goes on underneath. */
  private holdDrawing(): void {
    const { action } = this;
    if (this.drawings <= 0 || !action || this.kindOf(action.getClip().name) === 'idle') return;
    const { time } = action;
    // Counted from the last blow, whose pose is a drawing of its own.
    const from = time >= this.struck ? this.struck : 0;
    action.time = from + Math.floor((time - from) * this.drawings + 1e-6) / this.drawings;
    this.mixer.update(0);
    action.time = time;
  }

  /** How far the stage is thrown right now, as a share of the figure's size. */
  shake(): { x: number; y: number } {
    const size = this.shakePower * 0.03 * Math.exp(-SHAKE_DECAY * this.shakeTime);
    if (size < 2e-4) return { x: 0, y: 0 };
    return { x: size * Math.cos(this.shakeTime * 95), y: size * Math.sin(this.shakeTime * 71) };
  }

  dispose(): void {
    this.mixer.stopAllAction();
    this.mixer.uncacheRoot(this.root);
  }

  private kindOf(name: string): ChibiMoveKind | undefined {
    return this.moves.find((m) => m.name === name)?.kind;
  }
}
