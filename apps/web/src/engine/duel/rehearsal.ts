/**
 * The rehearsal of a duel: two fighters come in, then give each other all their blows in turn, for ever. Written once from what their files say, then read at any time:
 * `rehearsalAt(r, t)` is pure, the same time gives the same picture. No rules, no buttons: phase B of the spec `20-chibi-duel` writes the same `DuelState` from a fight.
 */
import type { DuelMove, DuelState, FighterFacts, FighterState, Pair } from './types';

/** How long two moves are mixed, how long a fighter takes to turn, how long to come within reach. */
const MIX_S = 0.15;
const TURN_S = 0.3;
const REACH_S = 0.4;
/** Both breathe between two blows. */
const REST_S = 0.7;
/** How long a blow holds the one who gives it: the same as in the gallery (`xr/chibi-player.ts`). */
const STOP_BASE_S = 0.04;
const STOP_POWER_S = 0.12;
export const stopOf = (power: number): number => STOP_BASE_S + STOP_POWER_S * power;
/** The one who is struck goes back in this time, then comes forward again (share lost in a second). */
const PUSH_S = 0.12;
const PUSH_LOSS = 3.2;
const SHAKE = { size: 0.03, loss: 9, x: 95, y: 71, nothing: 2e-4 } as const;
/** In guard a fighter shows its face a little; it comes in and wins looking at us. */
const OPEN = 16;
const FACING = 28;
const GUARD_GAP = 1.1;
const ENTRANCE_GAP = 1.5;
const TURNS = ['combo', 'power_1', 'power_2', 'ultimate'] as const;

interface Stop {
  /** In the time of the move. */
  readonly at: number;
  readonly hold: number;
}
interface Span {
  readonly start: number;
  readonly move: DuelMove;
  readonly stops: readonly Stop[];
  /** In the time of the rehearsal, stops included; the guard lasts until the next one. */
  readonly seconds: number;
  readonly turn: number;
}
interface Push {
  readonly t: number;
  readonly far: number;
}
export interface Rehearsal {
  readonly seconds: number;
  readonly spans: Pair<readonly Span[]>;
  readonly gaps: readonly { readonly t: number; readonly gap: number }[];
  readonly pushes: Pair<readonly Push[]>;
  readonly blows: readonly { readonly t: number; readonly power: number }[];
}

const STILL: DuelMove = { name: 'idle', kind: 'idle', seconds: 1, foe: { azimuth: 0, distance: GUARD_GAP }, blows: [], reactions: [] };
const smooth = (k: number): number => {
  const x = Math.min(1, Math.max(0, k));
  return x * x * (3 - 2 * x);
};
/** The last of a sorted list that has begun at `t`. */
function lastAt<T>(rows: readonly T[], t: number, when: (row: T) => number): number {
  let i = rows.length - 1;
  while (i >= 0 && when(rows[i]!) > t) i--;
  return i;
}

/** The time of the rehearsal for a time of the move, and back: a blow holds the move still. */
const heldUntil = (stops: readonly Stop[], t: number): number => stops.reduce((sum, s) => (s.at < t ? sum + s.hold : sum), t);
function playedAt(stops: readonly Stop[], real: number): number {
  let left = real;
  let from = 0;
  for (const { at, hold } of stops) {
    if (left <= at - from) break;
    left -= at - from;
    from = at;
    if (left <= hold) return at;
    left -= hold;
  }
  return from + left;
}

const stopsOf = (move: DuelMove): Stop[] => (move.kind === 'idle' ? [] : move.blows.map(({ t, power }) => ({ at: t, hold: stopOf(power) })));

/** Degrees a fighter on this side is turned, so that the other one stands at the azimuth of its move. */
function turnFor(side: 0 | 1, move: DuelMove): number {
  const way = side === 0 ? 1 : -1;
  if (move.kind === 'entrance' || move.kind === 'victory') return way * FACING;
  return move.reactions.length > 0 ? way * 90 - move.foe.azimuth : way * (90 - OPEN);
}

export function rehearse(fighters: Pair<FighterFacts>): Rehearsal {
  const named = (side: 0 | 1, name: string): DuelMove | undefined => fighters[side].moves.find((m) => m.name === name);
  const guards = [0, 1].map((side) => named(side as 0 | 1, 'idle') ?? STILL) as [DuelMove, DuelMove];
  const spans: [Span[], Span[]] = [[], []];
  const pushes: [Push[], Push[]] = [[], []];
  const blows: { t: number; power: number }[] = [];
  const gaps: { t: number; gap: number }[] = [{ t: 0, gap: ENTRANCE_GAP }];

  /** Puts a move on a side, then its guard; answers when it is over. */
  const put = (side: 0 | 1, start: number, move: DuelMove, turn = turnFor(side, move)): number => {
    const row = spans[side];
    // Struck again, or struck in guard: what was to come after is given up.
    while (row.length > 0 && row.at(-1)!.start >= start) row.pop();
    const stops = stopsOf(move);
    const seconds = heldUntil(stops, move.seconds);
    row.push({ start, move, stops, seconds, turn });
    for (const { t, power } of move.blows) if (move.kind !== 'idle' && move.kind !== 'hit' && move.kind !== 'down') blows.push({ t: start + heldUntil(stops, t), power });
    row.push({ start: start + seconds, move: guards[side], stops: [], seconds: Infinity, turn: turnFor(side, guards[side]) });
    return start + seconds;
  };

  let clock = 0;
  for (const side of [0, 1] as const) {
    const entrance = named(side, 'entrance');
    clock = Math.max(clock, put(side, 0, entrance ?? guards[side]));
  }
  gaps.push({ t: clock, gap: GUARD_GAP });
  clock += REST_S;
  for (const name of TURNS) {
    for (const side of [0, 1] as const) {
      const move = named(side, name);
      if (!move) continue;
      const other = side === 0 ? 1 : 0;
      gaps.push({ t: clock, gap: move.foe.distance });
      let over = put(side, clock, move);
      const { stops } = spans[side].at(-2)!;
      for (const reaction of move.reactions) {
        const struck = named(other, reaction.move) ?? named(other, 'hit');
        const at = clock + heldUntil(stops, reaction.t);
        if (struck) over = Math.max(over, put(other, at, struck));
        pushes[other].push({ t: at, far: reaction.push });
      }
      gaps.push({ t: over, gap: GUARD_GAP });
      clock = over + REST_S;
    }
  }
  const win = named(0, 'victory');
  if (win) clock = put(0, clock, win) + REST_S;
  blows.sort((a, b) => a.t - b.t);
  return { seconds: clock, spans, gaps, pushes, blows };
}

function fighterAt(row: readonly Span[], t: number, x: number): FighterState {
  const i = Math.max(0, lastAt(row, t, (s) => s.start));
  const { move, stops, start, turn, seconds } = row[i]!;
  const real = t - start;
  const time = move.kind === 'idle' ? real % move.seconds : Math.min(move.seconds, playedAt(stops, Math.min(real, seconds)));
  const last = row[i - 1];
  const mix = last ? Math.min(1, real / MIX_S) : 1;
  const from = last && mix < 1 ? { move: last.move.name, t: last.move.kind === 'idle' ? (start - last.start) % last.move.seconds : Math.min(last.move.seconds, playedAt(last.stops, start - last.start)) } : null;
  return { move: move.name, t: time, from, mix, x, y: 0, turn: last ? last.turn + (turn - last.turn) * smooth(real / TURN_S) : turn };
}

function pushAt(pushes: readonly Push[], t: number): number {
  let far = 0;
  for (const push of pushes) {
    const since = t - push.t;
    if (since > 0) far = Math.max(far, push.far * smooth(since / PUSH_S) * Math.exp(-PUSH_LOSS * Math.max(0, since - PUSH_S)));
  }
  return far;
}

/** The duel at `t` seconds; after the end it begins again. */
export function rehearsalAt(r: Rehearsal, seconds: number): DuelState {
  const t = r.seconds > 0 ? Math.max(0, seconds) % r.seconds : 0;
  const g = Math.max(0, lastAt(r.gaps, t, (row) => row.t));
  const before = r.gaps[g - 1]?.gap ?? r.gaps[g]!.gap;
  const gap = before + (r.gaps[g]!.gap - before) * smooth((t - r.gaps[g]!.t) / REACH_S);
  const blow = r.blows[lastAt(r.blows, t, (b) => b.t)];
  const since = blow ? t - blow.t : 0;
  const size = blow ? SHAKE.size * blow.power * Math.exp(-SHAKE.loss * since) : 0;
  return {
    fighters: [fighterAt(r.spans[0], t, -gap / 2 - pushAt(r.pushes[0], t)), fighterAt(r.spans[1], t, gap / 2 + pushAt(r.pushes[1], t))],
    shake: size < SHAKE.nothing ? { x: 0, y: 0 } : { x: size * Math.cos(since * SHAKE.x), y: size * Math.sin(since * SHAKE.y) },
    spark: null,
    shot: null,
  };
}
