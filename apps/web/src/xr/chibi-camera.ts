/**
 * The director of the cinema mode: for a move, which shot is on, where the camera stands, and what the film does (bars, speed lines, slow motion, ink frames).
 * Everything is read in the marks the move already has (`kind`, `startup`, `active`, `recovery`, `events`, `view`), so it is the same every time and a new character needs nothing.
 * The rules come from fighting games and Japanese animation (skill `chibi-cinema` § 5): a close shot on the sign, one wide shot for the blows, never a cut inside a combo,
 * always the same side of the fight. No scene here: numbers in, numbers out.
 */
import { MathUtils, Vector3, type AnimationClip } from 'three';
import { trackOf } from './chibi-effects';
import { stepBack } from './chibi-duel';

/** One end of a shot. Lengths are in heights of the figure, angles in degrees. */
export interface View {
  /** 0 is in front of the figure's face for a close shot, in front of the house for a wide one; the plus side goes from the face towards the house. */
  az: number;
  el: number;
  /** What is seen from top to bottom. */
  frame: number;
  fov: number;
  roll: number;
}

export interface Shot {
  from: number;
  to: number;
  /** `duel` holds both fighters, from the house. The others follow the figure alone, from its own front, and the opponent is out of the picture: `solo` with all it does, `body`, `face`. */
  on: 'face' | 'body' | 'solo' | 'duel';
  a: View;
  b: View;
  /** Whether it starts from where the last one ended, in this many seconds; 0 is a cut. */
  melt: number;
}

export interface Stage {
  height: number;
  /** The figure on the floor and its face, now. */
  hero: Vector3;
  face: Vector3;
  /** How high the top of the head is, now. */
  top: number;
  /** Where the figure looks, about the up axis, in radians. */
  front: number;
  foe: Vector3 | null;
  aspect: number;
}

export interface Framing {
  eye: Vector3;
  look: Vector3;
  fov: number;
  roll: number;
  /** The figure alone: the opponent would stand in the way. */
  alone: boolean;
}

/** What is done to the picture, 0-1. */
export interface FilmMarks {
  bars: number;
  lines: number;
  /** 1 is the real speed. */
  pace: number;
}

const DEG = Math.PI / 180;
/** A blow of this power ends something. */
const FINAL = 0.88;
/** Two ink frames closer than this would flash (WCAG 2.3.1 allows three flashes in a second; this is far under). */
const INK_APART_S = 1.2;
const SLOW = 0.28;
const SLOW_S = 0.16;
const SLOW_OUT_S = 0.2;
const LINES_BEFORE_S = 0.3;
const LINES_AFTER_S = 0.35;
const BARS_S = 0.35;
/** How much of the step back asked by a move (made for a square picture) the film takes. */
const WIDER = 0.45;

interface Blow {
  t: number;
  kind: string;
  power: number;
}
interface Marks {
  kind: string;
  long: number;
  startup: number;
  recovery: number;
  blows: Blow[];
}

const smooth = (x: number): number => {
  const k = MathUtils.clamp(x, 0, 1);
  return k * k * (3 - 2 * k);
};
const number = (x: unknown, other: number): number => (Number.isFinite(x) ? (x as number) : other);

function marksOf(clip: AnimationClip): Marks {
  const told = clip.userData as Record<string, unknown>;
  const long = clip.duration;
  const windows = trackOf(told.active, 2);
  const startup = MathUtils.clamp(number(told.startup, windows[0]?.[0] ?? long * 0.3), 0, long);
  return {
    kind: typeof told.kind === 'string' ? told.kind : 'attack',
    long,
    startup,
    recovery: MathUtils.clamp(number(told.recovery, windows.at(-1)?.[1] ?? long * 0.7), startup, long),
    blows: (Array.isArray(told.events) ? (told.events as Partial<Blow>[]) : [])
      .filter((e): e is Blow => Number.isFinite(e?.t) && Number.isFinite(e?.power))
      .map((e) => ({ t: e.t, power: MathUtils.clamp(e.power, 0, 1), kind: String(e.kind ?? '') }))
      .sort((a, b) => a.t - b.t),
  };
}

const view = (az: number, el: number, frame: number, fov = 30, roll = 0): View => ({ az, el, frame, fov, roll });

/** The shots of a move, one after the other, from 0 to its end. */
export function shotsOf(clip: AnimationClip): Shot[] {
  const { kind, long, startup, recovery, blows } = marksOf(clip);
  const shots: Shot[] = [];
  const add = (to: number, on: Shot['on'], a: View, b: View, melt = 0): void => {
    const from = shots.at(-1)?.to ?? 0;
    if (to > from + 1e-3) shots.push({ from, to: Math.min(to, long), on, a, b, melt });
  };
  const end = view(-14, 5, 1.55);
  if (kind === 'entrance') {
    // One long move of the camera: from low and far to the figure, which ends full in the frame.
    add(long, 'solo', view(26, 1, 2.05, 36), view(-8, 5, 1.32, 28));
  } else if (kind === 'victory') {
    add(long, 'solo', view(30, 2, 1.75), view(-12, 4, 1.25, 27));
  } else if (kind === 'power' && startup >= 0.7) {
    // The sign close, then everything the power does from one place.
    add(startup - 0.12, 'face', view(30, -3, 1.05, 27), view(20, -5, 0.8, 24, -2));
    add(recovery + 0.35, 'duel', view(-10, 5, 1.8), view(6, 4, 1.62));
    add(long, 'duel', view(6, 4, 1.62), end, 0.6);
  } else if (kind === 'ultimate') {
    const sign = blows.find((b) => b.kind === 'freeze' && b.t < startup);
    const close = MathUtils.clamp((sign?.t ?? startup * 0.45) + 0.3, 0.5, Math.max(0.5, startup - 0.55));
    add(close, 'face', view(24, -4, 0.74, 24), view(12, -7, 0.55, 20, -2));
    // The figure grows: from the floor, with a wide lens, turning.
    add(startup - 0.05, 'body', view(52, -7, 1.5, 46, 3), view(14, -9, 1.7, 50));
    const last = blows.filter((b) => b.power >= FINAL && b.t > startup).at(-1)?.t ?? recovery;
    // A second sign in the middle of a long power is worth a look at the face.
    const again = blows.find((b) => b.kind === 'freeze' && b.t > startup + 1.2 && b.t < last - 0.35);
    if (again) {
      add(again.t - 0.3, 'duel', view(-14, 7, 1.9), view(4, 5, 1.75));
      add(again.t + 0.35, 'face', view(22, -5, 0.7, 24, 2), view(14, -6, 0.56, 21, 2));
      add(last + 1, 'duel', view(12, 3, 1.85, 34), view(2, 4, 1.75, 32));
    } else add(last + 1, 'duel', view(-16, 8, 1.95), view(8, 4, 1.68));
    add(long, 'duel', view(4, 4, 1.7), end, 0.8);
  } else if (kind === 'attack') {
    // Never a cut inside a combo: the camera leans in, blow after blow.
    const last = blows.at(-1)?.t ?? recovery;
    add(last + 0.25, 'duel', view(-6, 4, 1.72), view(4, 2, 1.48, 30, -2.5));
    add(long, 'duel', view(4, 2, 1.48, 30, -2.5), end, 0.7);
  } else add(long, 'duel', view(0, 4, 1.7), view(0, 4, 1.62));
  if (shots.length > 0) shots.at(-1)!.to = long;
  return shots;
}

const between = (a: View, b: View, k: number): View => ({
  az: MathUtils.lerp(a.az, b.az, k),
  el: MathUtils.lerp(a.el, b.el, k),
  frame: MathUtils.lerp(a.frame, b.frame, k),
  fov: MathUtils.lerp(a.fov, b.fov, k),
  roll: MathUtils.lerp(a.roll, b.roll, k),
});

function place(shot: Shot, k: number, back: number, stage: Stage): Framing {
  const { height: h, hero, face, top, front, foe, aspect } = stage;
  const v = between(shot.a, shot.b, smooth(k));
  const alone = shot.on !== 'duel';
  const close = shot.on === 'face' || shot.on === 'body';
  // What must be seen from left to right: a head, a figure with its arms, two figures and the ground between them.
  const apart = foe && !alone ? Math.hypot(foe.x - hero.x, foe.z - hero.z) / h : 0;
  const across = shot.on === 'face' ? v.frame * 0.95 : shot.on === 'body' ? 1.2 : 1.15 + 1.2 * apart;
  // A jump stays in the picture: the top of the head never leaves it.
  const frame = Math.max(v.frame * h * (close ? 1 : 1 + (back - 1) * WIDER), (across / aspect) * h, close ? 0 : top * 1.1);
  const look = new Vector3();
  if (shot.on === 'face') look.copy(face);
  else {
    look.copy(hero);
    if (foe && !alone) look.lerp(foe, 0.52);
    look.y = Math.max(0.36 * frame, 0.46 * h, close ? 0 : top - 0.46 * frame);
  }
  // On the house's side of the face, whichever way the figure looks: the fight is never crossed.
  const az = alone ? front - Math.sign(front || 1) * v.az * DEG : v.az * DEG;
  const away = frame / 2 / Math.tan((v.fov * DEG) / 2);
  const el = v.el * DEG;
  const eye = new Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)).multiplyScalar(away).add(look);
  eye.y = Math.max(eye.y, 0.07 * h);
  return { eye, look, fov: v.fov, roll: v.roll * DEG, alone };
}

/** Where the camera is at `t`. */
export function framingAt(shots: readonly Shot[], clip: AnimationClip, t: number, stage: Stage): Framing | null {
  const n = shots.findIndex((s) => t < s.to);
  const shot = shots[n < 0 ? shots.length - 1 : n];
  if (!shot) return null;
  const back = stepBack(clip, t);
  const now = place(shot, (t - shot.from) / (shot.to - shot.from), back, stage);
  const before = shots[shots.indexOf(shot) - 1];
  if (shot.melt > 0 && before && t < shot.from + shot.melt) {
    const k = smooth((t - shot.from) / shot.melt);
    const was = place(before, 1, back, stage);
    now.eye.lerpVectors(was.eye, now.eye, k);
    now.look.lerpVectors(was.look, now.look, k);
    now.fov = MathUtils.lerp(was.fov, now.fov, k);
    now.roll = MathUtils.lerp(was.roll, now.roll, k);
  }
  return now;
}

/** The blows drawn in ink: the ones that end something, never two close together. */
export function inkBlows(clip: AnimationClip): number[] {
  const { kind, blows } = marksOf(clip);
  if (!['attack', 'power', 'ultimate'].includes(kind)) return [];
  const kept: number[] = [];
  for (const b of blows.filter((x) => x.power >= FINAL && x.kind !== 'freeze').reverse()) if (kept.length === 0 || kept[0]! - b.t >= INK_APART_S) kept.unshift(b.t);
  return kept;
}

/** What the film does at `t`. */
export function filmAt(clip: AnimationClip, t: number): FilmMarks {
  const { kind, long, blows } = marksOf(clip);
  const marks: FilmMarks = { bars: 0, lines: 0, pace: 1 };
  if (['entrance', 'power', 'ultimate', 'victory'].includes(kind)) marks.bars = smooth(t / BARS_S) * smooth((long - t) / BARS_S);
  if (!['attack', 'power', 'ultimate'].includes(kind)) return marks;
  for (const b of blows) {
    if (b.power < 0.6 || b.kind === 'freeze') continue;
    const d = t - b.t;
    if (d >= -LINES_BEFORE_S && d <= LINES_AFTER_S) marks.lines = Math.max(marks.lines, b.power * smooth(d < 0 ? 1 + d / LINES_BEFORE_S : 1 - d / LINES_AFTER_S));
  }
  // Only the last blow of a power is worth time.
  const last = kind === 'attack' ? undefined : blows.filter((b) => b.power >= FINAL && b.kind !== 'freeze').at(-1);
  if (last && t >= last.t) marks.pace = MathUtils.lerp(SLOW, 1, smooth((t - last.t - SLOW_S) / SLOW_OUT_S));
  return marks;
}
