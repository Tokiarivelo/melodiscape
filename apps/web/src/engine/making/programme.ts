/**
 * What a chibi does with the song once it is made, pure: an entrance, then combos in the loud parts (each first blow on a beat, each blow chained to the
 * next move before the guard comes back), an ultimate where a loud part ends, calmer moves in the quiet parts, and a victory at the end.
 */
import type { MakingAnalysis } from './plan';

export interface MoveFacts {
  readonly name: string;
  readonly kind: string;
  /** Seconds the move really takes on stage: stops on the blows and slow motion counted. */
  readonly seconds: number;
  /** When its first and last blows land, in the same seconds; null for a move that strikes nothing. */
  readonly first: number | null;
  readonly last: number | null;
}

export interface Turn {
  readonly name: string;
  readonly kind: string;
  readonly from: number;
  readonly to: number;
}

/** A chained move starts this long after the last blow of the one before. */
const CHAIN_S = 0.32;
/** The guard between two combos, in beats. */
const BREATH = 3;
/** A part of the song this much above the middle is loud, this much under it is quiet. */
const LOUD = 0.03;
const QUIET = -0.06;
const WINDOW_S = 16;

interface Part {
  readonly from: number;
  readonly to: number;
  readonly mood: 'loud' | 'even' | 'quiet';
}

/** The parts of the song after `from`, by how loud they are against the rest of it. */
export function moodsOf(analysis: MakingAnalysis, from: number): Part[] {
  const long = analysis.durationSec;
  const marks = [...new Set((analysis.sections ?? []).map((s) => s.start).filter((s) => s > from + 4 && s < long - 4))].sort((a, b) => a - b);
  if (marks.length === 0) for (let t = from + WINDOW_S; t < long - 6; t += WINDOW_S) marks.push(t);
  const bounds = [from, ...marks, long];
  const energy = analysis.energy ?? [];
  const mean = (a: number, b: number): number => {
    const inside = energy.filter((e) => e.time >= a && e.time < b);
    return inside.length > 0 ? inside.reduce((s, e) => s + e.value, 0) / inside.length : 0.5;
  };
  const middle = mean(0, long + 1);
  return bounds.slice(1).map((to, i) => {
    const level = mean(bounds[i]!, to) - middle;
    return { from: bounds[i]!, to, mood: level > LOUD ? 'loud' : level < QUIET ? 'quiet' : 'even' };
  });
}

/** Kinds asked one after the other; the ones in the same row are chained. */
const COMBOS: Readonly<Record<Part['mood'], readonly (readonly string[])[]>> = {
  loud: [['attack', 'power', 'power'], ['attack', 'ultimate'], ['power', 'attack', 'power']],
  even: [['attack', 'power'], ['power', 'attack'], ['attack', 'ultimate']],
  quiet: [['power'], ['entrance'], ['attack', 'power']],
};

export function programme(moves: readonly MoveFacts[], analysis: MakingAnalysis, from: number): Turn[] {
  const beats = [...analysis.beats].sort((a, b) => a - b);
  const turns: Turn[] = [];
  const used = new Map<string, number>();
  const next = (kind: string): MoveFacts | null => {
    const all = moves.filter((m) => m.kind === kind);
    if (all.length === 0) return null;
    const n = used.get(kind) ?? 0;
    used.set(kind, n + 1);
    return all[n % all.length]!;
  };
  const beatFrom = (t: number): number => beats.find((b) => b >= t - 1e-3) ?? t;
  const end = analysis.durationSec;
  const victory = moves.find((m) => m.kind === 'victory') ?? null;
  const last = end - (victory && victory.seconds < end - from ? victory.seconds : 0);

  let cursor = from;
  /** Puts a move on stage, its first blow on a beat; false when it would run into the end. */
  const put = (move: MoveFacts | null, chained: boolean): boolean => {
    if (!move) return false;
    let start = cursor;
    if (move.first !== null) start = beatFrom(cursor + move.first) - move.first;
    if (start + move.seconds > last) return false;
    if (chained && turns.length > 0) turns[turns.length - 1] = { ...turns.at(-1)!, to: Math.min(turns.at(-1)!.to, start) };
    turns.push({ name: move.name, kind: move.kind, from: start, to: start + move.seconds });
    cursor = start + (move.last === null ? move.seconds : Math.min(move.seconds, move.last + CHAIN_S));
    return true;
  };

  put(next('entrance'), false);
  if (turns.length > 0) cursor = turns[0]!.to;
  let n = 0;
  for (const part of moodsOf(analysis, from)) {
    for (let guard = 0; cursor < part.to && guard < 200; guard++) {
      const combo = COMBOS[part.mood][n % COMBOS[part.mood].length]!;
      n++;
      let any = false;
      combo.forEach((kind, i) => {
        any = put(next(kind) ?? next('attack') ?? next('power'), i > 0 && any) || any;
      });
      if (!any) break;
      cursor = turns.at(-1)!.to;
      const k = beats.findIndex((b) => b >= cursor);
      cursor = k >= 0 && beats[k + (part.mood === 'loud' ? 1 : BREATH)] !== undefined ? beats[k + (part.mood === 'loud' ? 1 : BREATH)]! : cursor + 1;
    }
  }
  if (victory && last < end && last >= (turns.at(-1)?.to ?? from) - 1e-6) turns.push({ name: victory.name, kind: victory.kind, from: last, to: end });
  return turns;
}

/** What is on stage at `t`: a move and how long it has been on, or null for the guard. */
export function turnAt(turns: readonly Turn[], t: number): { turn: Turn; seconds: number } | null {
  for (let i = turns.length - 1; i >= 0; i--) {
    const turn = turns[i]!;
    if (t >= turn.from) return t < turn.to ? { turn, seconds: t - turn.from } : null;
  }
  return null;
}
