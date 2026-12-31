/** The picture of a fight: which clip each fighter shows, where and how far in it, from a `FightState` and nothing else. Here fractions are allowed: nothing of this comes back into the fight. */
import { entrancesOf, shotOf } from './fight-camera';
import { attackOf, type ActName, type Body, type FightState, type Match } from './fight';
import { RULES, TICKS } from './rules';
import type { Attack, Sheet, Strike } from './sheet';
import type { DuelState, FighterState, Jolt, Ruin, Zone } from './types';

type Keys = readonly (readonly [tick: number, seconds: number])[];
interface Pose {
  readonly clip: string;
  /** Seconds of the clip at these ticks; after the last one it holds. Null: it goes on by itself, for ever. */
  readonly keys: Keys | null;
}
const s = (ticks: number): number => ticks / TICKS;
const heights = (thousandths: number): number => thousandths / 1000;
const plain = (clip: string, ticks: number): Pose => ({ clip, keys: [[0, 0], [ticks, s(ticks)]] });
/** A clip of the gallery is a short film: what throws, what lies and what stands up again are three moves of a fight. */
const DOWN = { flies: 0.06, lands: 0.46, lies: 0.68, turns: 1.4, stands: 2.4 } as const;
const HIT = { back: 0.17, whole: 1 } as const;

/** How each blow is taken, on the ground and in the air; a figure without these clips uses those of its own file. */
const TAKEN: Readonly<Record<string, readonly string[]>> = { head: ['hit_head', 'hit_head2'], belly: ['hit_belly', 'hit_belly2'], legs: ['hit_legs'], spin: ['hit_spin'], slam: ['hit_head2', 'hit_head'] };
const LONG: Readonly<Record<string, number>> = { hit_head: 28, hit_head2: 28, hit_belly: 30, hit_belly2: 30, hit_legs: 26, hit_spin: 34 };
/** At the contact the one who is struck already gives way: both are held in the picture of the blow, not in the one before it. */
const TAKES = 2;
const thrownBy = (mark: Body['mark']): string => `thrown_${mark}`;

function poseOf(sheet: Sheet, act: ActName, stun: number, { mark, bounced, combo }: Body): Pose {
  const attack = (sheet.attacks as Readonly<Partial<Record<ActName, Attack>>>)[act];
  if (attack) return attack;
  switch (act) {
    case 'walk': return { clip: 'walk', keys: null };
    case 'back': return { clip: 'walk_back', keys: null };
    case 'dazed': return { clip: 'dazed', keys: null };
    case 'dash': return plain('dash', 14);
    case 'backdash': return plain('backdash', 18);
    case 'crouch': return plain('crouch', 12);
    case 'jump': return plain('jump', 34);
    case 'land': return { clip: 'land', keys: [[0, 0], [5, s(10)]] };
    case 'guard': return plain('guard', 12);
    case 'guardlow': return plain('guard_low', 12);
    case 'guarded': return { clip: 'guarded', keys: [[0, 0], [2, s(2)], [Math.max(3, stun), s(18)]] };
    case 'guardedlow': return { clip: 'guarded_low', keys: [[0, 0], [2, s(2)], [Math.max(3, stun), s(18)]] };
    case 'parry': return plain('parry', 22);
    case 'hit': {
      // Two blows of a combo are not taken the same way.
      const ways = TAKEN[mark] ?? [];
      const clip = ways[Math.max(0, combo - 1) % ways.length] ?? '';
      if (clip in sheet.clips) return { clip, keys: [[0, s(TAKES)], [8, s(8)], [Math.max(9, stun), s(LONG[clip]!)]] };
      return { clip: 'hit', keys: [[0, 0], [5, HIT.back], [Math.max(6, stun), HIT.whole]] };
    }
    case 'air':
      // Put down on its back, it does not stand up in the air first.
      if ((bounced || mark === 'takingdown') && 'bounce' in sheet.clips) return plain('bounce', 28);
      if ((mark === 'slam' || mark === 'airthrowing') && 'slam' in sheet.clips) return plain('slam', 16);
      // Passed over the back it is lying already, the feet first.
      if (mark === 'throwingb' && 'flung' in sheet.clips) return { clip: 'flung', keys: [[0, s(20)], [28, s(32)]] };
      if (mark === 'spin' && 'spun' in sheet.clips) return plain('spun', 34);
      return 'flung' in sheet.clips ? plain('flung', 32) : { clip: 'down', keys: [[0, DOWN.flies], [26, DOWN.lands]] };
    case 'floor': return 'floored' in sheet.clips ? plain('floored', 44) : { clip: 'down', keys: [[0, DOWN.lands], [12, DOWN.lies], [44, DOWN.turns]] };
    case 'defeat': return { clip: 'down', keys: [[0, DOWN.lies], [44, 1.2]] };
    case 'rise': return { clip: 'down', keys: [[0, DOWN.turns], [20, DOWN.stands]] };
    case 'roll': return { clip: 'down', keys: [[0, DOWN.turns], [26, DOWN.stands]] };
    case 'stuck': return { clip: 'stuck', keys: [[0, 0], [3, s(3)], [Math.max(4, stun), s(30)]] };
    case 'thrown': return plain(thrownBy(mark) in sheet.clips ? thrownBy(mark) : 'thrown', 34);
    case 'held': return { clip: 'hit', keys: [[0, 0], [5, HIT.back], [60, 0.5 * HIT.whole]] };
    case 'escape': return plain('escape', 20);
    case 'victory': return { clip: 'victory', keys: [[0, 0], [sheet.victory, s(sheet.victory)]] };
    default: return { clip: 'ready', keys: null };
  }
}
/** Seconds of the clip at a tick of the act. */
export function secondsAt(keys: Keys | null, tick: number, whole: number): number {
  if (!keys) return whole > 0 ? s(tick) % whole : 0;
  let i = keys.length - 1;
  while (i > 0 && keys[i]![0] > tick) i--;
  const [t0, s0] = keys[i]!;
  const next = keys[i + 1];
  return next && next[0] > t0 ? s0 + ((next[1] - s0) * (tick - t0)) / (next[0] - t0) : s0;
}
function shown(sheet: Sheet, f: Body, act: ActName, tick: number): { move: string; t: number } {
  const pose = poseOf(sheet, act, f.stun, f);
  const clip = pose.clip in sheet.clips ? pose.clip : 'idle';
  const whole = sheet.clips[clip] ?? 1;
  return clip === pose.clip ? { move: clip, t: Math.min(whole, secondsAt(pose.keys, tick, whole)) } : { move: clip, t: s(tick) % whole };
}

/** Ticks two acts are mixed: a blow starts at once, a stance comes back slowly. Somebody who is struck is already struck in the picture of the contact: mixed with the stance, it stood up again for two ticks when both moved on. */
const FADE: Readonly<Partial<Record<ActName, number>>> = { idle: 8, walk: 7, back: 7, crouch: 4, hit: 0, air: 3, held: 2, thrown: 3, floor: 2, rise: 5, roll: 5, escape: 1, victory: 12, defeat: 6, land: 2 };
const FADE_BLOW = 3;
/** In guard a fighter shows its face a little; it comes in and wins looking at us. */
const OPEN = 20;
const FACING = 28;
const ENTERED = 16;
const TURN = 7;
const smooth = (x: number): number => {
  const k = Math.min(1, Math.max(0, x));
  return k * k * (3 - 2 * k);
};
const angleOf = (act: ActName): number => (act === 'entrance' || act === 'victory' ? FACING : 90 - OPEN);

/** Half a body, where a blow is seen to land; how far a fighter may be drawn beside its place so that it does. */
const SKIN = 0.13;
const STRETCH = { most: 0.2, high: 0.44, least: -0.12 } as const;
/** A blow is drawn on the other one, not beside it: near the contact the one who gives it leans in, or holds back, by what is missing. The rules never hear of it. */
function stretched(sheet: Sheet, f: Body, foe: Body): number {
  const blow = attackOf(sheet, f.act);
  const from = blow?.strikes[0]?.from;
  if (!blow?.touch || !from) return 0;
  // Two in the air have no feet that would slide.
  const most = f.y > 0 && foe.y > 0 ? STRETCH.high : STRETCH.most;
  const missing = Math.abs(foe.x - f.x) / 1000 - SKIN - blow.touch;
  if (missing > 2 * most) return 0;
  const share = smooth((f.t - 0.4 * from) / (0.6 * from)) * smooth((blow.length - f.t) / Math.max(1, blow.length - blow.strikes.at(-1)!.to));
  return share * Math.min(most, Math.max(STRETCH.least, missing));
}

/** How loose it is: after a blow it takes, after one it stops, and all the time it flies. */
const LOOSE: Readonly<Partial<Record<ActName, number>>> = { hit: 1, stuck: 0.9, dazed: 0.3, guarded: 0.45, guardedlow: 0.4, air: 1, thrown: 0.8 };
function joltOf(f: Body, stop: number, power: number): Jolt | null {
  const loose = LOOSE[f.act];
  if (!loose) return null;
  const flies = f.act === 'air' || f.act === 'thrown';
  // While both hold still the whip has begun: the picture that is held is not a statue.
  const held = f.t === 0 && stop > 0 ? 0.05 + 0.02 * (stop % 3) : 0.09;
  return { t: s(f.t) + (flies ? 0 : held), size: loose * (flies ? 0.8 : 0.45 + (0.65 * power) / 1000), side: f.combo % 2 ? 1 : -1, flies };
}

/** Struck, it trembles while both hold still. */
const TREMBLE = 0.012;
function fighter(sheet: Sheet, f: Body, foe: Body, stop: number, power: number): FighterState {
  const fade = f.act === 'air' && !f.bounced && f.from !== 'air' ? 0 : (FADE[f.act] ?? FADE_BLOW);
  const mix = f.from === 'entrance' ? 1 : smooth((f.t + 1) / (fade + 1));
  const now = shown(sheet, f, f.act, f.t);
  const was = f.from === 'entrance' ? angleOf(f.act) : angleOf(f.from);
  const angle = was + (angleOf(f.act) - was) * smooth(f.t / 14);
  const round = smooth((f.turned + 1) / TURN);
  const tremble = stop > 0 && (f.act === 'hit' || f.act === 'air' || f.act === 'stuck') ? (stop % 2 ? TREMBLE : -TREMBLE) : 0;
  return { ...now, from: mix < 1 && f.from !== 'entrance' ? shown(sheet, f, f.from, f.fromT) : null, mix, x: f.x / 1000 + tremble + f.face * stretched(sheet, f, foe), y: f.y / 1000, turn: f.face * (angle * (2 * round - 1) + 180 * (1 - round)), jolt: joltOf(f, stop, power) };
}

/** One comes in after the other, then stands in guard. */
function entering(sheet: Sheet, f: Body, after: number): FighterState {
  const t = f.t - after;
  const guard = shown(sheet, f, 'idle', Math.max(0, t - sheet.entrance));
  const mix = smooth((t - sheet.entrance) / ENTERED);
  const own = { move: 'entrance' in sheet.clips ? 'entrance' : guard.move, t: Math.min(s(Math.max(0, t)), sheet.clips['entrance'] ?? 0) };
  const turn = f.face * (FACING + (90 - OPEN - FACING) * mix);
  return { ...(mix > 0 ? guard : own), from: mix > 0 && mix < 1 ? own : null, mix: mix > 0 ? mix : 1, x: heights(f.x), y: 0, turn, away: t < 0 };
}

const seedOf = (at: number): number => ((at * 7919) % 1009) / 1009;
/** A heap falls in this many blows; one it took before the marks that are kept is an old one. */
const FALLS = 3;
const LONG_AGO = 60;
function heapOf(state: FightState, side: 0 | 1): readonly number[] {
  const ages = state.scars.filter((k) => k.wall && k.x > 0 === (side === 1)).map((k) => s(state.clock - k.at));
  const old = Array<number>(Math.max(0, state.walls[side] - ages.length)).fill(LONG_AGO);
  return [...old, ...ages].slice(0, FALLS);
}

/** The dust under a dash, where it began; gone when the dash is. */
const PUFF = { power: 0.12, lasts: 0.7 } as const;
function puffOf(f: Body, clock: number): Ruin[] {
  if (f.act !== 'dash' && f.act !== 'backdash') return [];
  const { by, ticks } = RULES[f.act];
  const way = f.act === 'dash' ? f.face : -f.face;
  return [{ x: heights(f.x - way * by * f.t), power: PUFF.power, age: (PUFF.lasts * f.t) / ticks, seed: seedOf(clock - f.t) }];
}

const SHAKE = { size: 0.035, loss: 9, x: 95, y: 71, nothing: 2e-4 } as const;
export function pictureOf(match: Match, state: FightState): DuelState {
  const { sheets } = match;
  const since = s(state.blowAge);
  const size = state.blow === 'none' || state.blow === 'guarded' ? 0 : (SHAKE.size * state.blowPower * Math.exp(-SHAKE.loss * since)) / 1000;
  return {
    fighters: state.intro > 0 ? [entering(sheets[0], state.a, 0), entering(sheets[1], state.b, entrancesOf(sheets).second)] : [fighter(sheets[0], state.a, state.b, state.stop, state.blowPower), fighter(sheets[1], state.b, state.a, state.stop, state.blowPower)],
    shake: size < SHAKE.nothing ? { x: 0, y: 0 } : { x: size * Math.cos(since * SHAKE.x), y: size * Math.sin(since * SHAKE.y) },
    spark: state.blow === 'none' ? null : { kind: state.blow, x: state.blowX / 1000, y: state.blowY / 1000, age: since, power: state.blowPower / 1000 },
    shot: shotOf(match, state),
    ruins: [...state.scars.filter((k) => !k.wall).map((k) => ({ x: heights(k.x), power: k.power / 1000, age: s(state.clock - k.at), seed: seedOf(k.at) })), ...puffOf(state.a, state.clock), ...puffOf(state.b, state.clock)],
    heaps: [heapOf(state, 0), heapOf(state, 1)],
  };
}

/** From the feet, by the height of a blow: what it passes over, what it passes under. */
const HEIGHTS = { high: [650, 900], mid: [250, 800], low: [0, 220], over: [-250, 500], throw: [300, 750], grab: [80, 500], air: [200, 1100], burst: [0, 1000] } as const satisfies Record<Strike['height'], readonly [number, number]>;
const BODY = { stands: 950, crouches: 620, lies: 250 } as const;

/** Both bodies, and the blows that hurt now. A blow touches when its zone meets a body: the rules measure from middle to middle, so half a body is taken off its reach. */
export function zonesOf({ sheets }: Match, state: FightState): Zone[] {
  return [state.a, state.b].flatMap((f, i) => {
    const blow = attackOf(sheets[i]!, f.act);
    const tall = f.act === 'floor' ? BODY.lies : f.act === 'crouch' || f.act === 'guardlow' || f.act === 'guardedlow' || blow?.crouched || (blow?.under && f.t >= blow.under[0] && f.t <= blow.under[1]) ? BODY.crouches : BODY.stands;
    const zones: Zone[] = [{ kind: 'body', left: heights(f.x - RULES.body), right: heights(f.x + RULES.body), low: heights(f.y), high: heights(f.y + tall) }];
    for (const strike of blow?.holds || f.act === 'ultimate' ? [] : (blow?.strikes ?? [])) {
      if (f.t < strike.from || f.t > strike.to) continue;
      const [low, high] = HEIGHTS[strike.height];
      const far = f.x + f.face * (strike.reach - RULES.body);
      const back = strike.height === 'burst' ? f.x - f.face * (strike.reach - RULES.body) : f.x;
      zones.push({ kind: 'blow', left: heights(Math.min(back, far)), right: heights(Math.max(back, far)), low: heights(Math.max(0, f.y + low)), high: heights(f.y + high) });
    }
    return zones;
  });
}
