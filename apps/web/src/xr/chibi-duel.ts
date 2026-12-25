/**
 * The opponent of an animated chibi: where they stand for a move, and what they do when it lands. Everything is read in the
 * extras of the move (skill `chibi-animate`: `foe`, `events`, `active`, `view`), so it is the same every time. No Three.js scene here.
 */
import type { AnimationClip } from 'three';
import { trackOf, valueAt, type Track } from './chibi-effects';

export interface DuelPlace {
  /** Degrees from the figure's front towards its left. */
  azimuth: number;
  /** How far the opponent stands, in the units of the file. */
  distance: number;
  /** How far the whole ring is turned, in degrees: a fight is seen from the side, an entrance from the front. */
  ring: number;
  /** How much of the way to the opponent the camera looks at (0 = the hero). */
  middle: number;
}

export interface Reaction {
  t: number;
  move: 'hit' | 'down';
  /** How far the blow pushes them back, in the units of the file. */
  push: number;
}

const FIGHTS: readonly string[] = ['attack', 'power', 'ultimate'];
const FIGHT_RING = 74;
const AWAY: DuelPlace = { azimuth: 78, distance: 1.25, ring: 0, middle: 0.25 };
const GUARD: DuelPlace = { azimuth: 0, distance: 1.1, ring: FIGHT_RING, middle: 0.45 };
/** A blow of this power, or one that throws, knocks down. */
const KNOCK_DOWN = 0.8;
/** Signs and preparations: they hurt nobody. */
const HARMLESS: readonly string[] = ['freeze', 'throw', 'catch', 'rise'];
const EARLY_S = 0.06;
/** Somebody on the ground takes no other blow. */
const ON_THE_GROUND_S = 2.4;
/** Two blows closer than this are one for the one who takes them. */
const SAME_BLOW_S = 0.22;

type Extras = Record<string, unknown>;
const extrasOf = (clip: AnimationClip): Extras => clip.userData as Extras;

/** Where the opponent stands for a move. A malformed mark is ignored. */
export function duelPlace(clip: AnimationClip | undefined): DuelPlace {
  if (!clip) return GUARD;
  const { kind, foe } = extrasOf(clip);
  if (kind === 'entrance' || kind === 'victory') return AWAY;
  if (!Array.isArray(foe) || foe.length !== 2 || !foe.every((n) => Number.isFinite(n))) return GUARD;
  const [azimuth, distance] = foe as [number, number];
  return { azimuth: Math.max(-90, Math.min(90, azimuth)), distance: Math.max(0.5, Math.min(2, distance)), ring: FIGHT_RING - azimuth, middle: 0.45 };
}

/** What the opponent does during a move, in the order of time: the blows that land while the move is active. */
export function reactionsOf(clip: AnimationClip): Reaction[] {
  const { kind, events, active } = extrasOf(clip);
  if (!FIGHTS.includes(kind as string)) return [];
  const windows = trackOf(active, 2);
  const found: Reaction[] = [];
  const add = (t: number, power: number, how: string): void => {
    const last = found[found.length - 1];
    const move = power >= KNOCK_DOWN || how === 'launch' ? 'down' : 'hit';
    if (last?.move === 'down' && t - last.t < ON_THE_GROUND_S) return;
    if (last && t - last.t < SAME_BLOW_S && move === 'hit') return;
    found.push({ t, move, push: move === 'down' ? 0.35 : 0.1 * power });
  };
  const blows = (Array.isArray(events) ? (events as Extras[]) : [])
    .filter((e) => Number.isFinite(e?.t) && Number.isFinite(e?.power))
    .map((e) => ({ t: e.t as number, power: e.power as number, how: String(e.kind ?? '') }))
    .sort((a, b) => a.t - b.t);
  for (const [from, to] of windows as readonly (readonly [number, number])[]) {
    const mine = blows.filter((b) => b.t >= from - EARLY_S && b.t <= to + EARLY_S && !HARMLESS.includes(b.how));
    if (mine.length === 0) add(from, 0.5, '');
    for (const blow of mine) add(blow.t, blow.power, blow.how);
  }
  return found;
}

/** How many times further the camera stands for something large (1 = as it was). */
export function stepBack(clip: AnimationClip | undefined, t: number): number {
  const rows: Track = clip ? trackOf(extrasOf(clip).view, 2) : [];
  return rows.length > 0 ? Math.max(0.5, Math.min(3, valueAt(rows, t))) : 1;
}
