/** The picture of a fight: which clip each fighter shows, where and how far in it, from a `FightState` and nothing else. Here fractions are allowed: nothing of this comes back into the fight. */
import { attackOf, type ActName, type Body, type FightState, type Match } from './fight';
import { RULES, TICKS } from './rules';
import type { Attack, Sheet, Strike } from './sheet';
import type { DuelState, FighterState, Zone } from './types';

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

function poseOf(sheet: Sheet, act: ActName, stun: number): Pose {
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
    case 'hit': return { clip: 'hit', keys: [[0, 0], [5, HIT.back], [Math.max(6, stun), HIT.whole]] };
    case 'air': return { clip: 'down', keys: [[0, DOWN.flies], [26, DOWN.lands]] };
    case 'floor': return { clip: 'down', keys: [[0, DOWN.lands], [12, DOWN.lies], [44, DOWN.turns]] };
    case 'defeat': return { clip: 'down', keys: [[0, DOWN.lies], [44, 1.2]] };
    case 'rise': return { clip: 'down', keys: [[0, DOWN.turns], [20, DOWN.stands]] };
    case 'roll': return { clip: 'down', keys: [[0, DOWN.turns], [26, DOWN.stands]] };
    case 'stuck': return { clip: 'stuck', keys: [[0, 0], [3, s(3)], [Math.max(4, stun), s(30)]] };
    case 'thrown': return plain('thrown', 34);
    case 'held': return { clip: 'hit', keys: [[0, 0], [5, HIT.back], [60, 0.5 * HIT.whole]] };
    case 'escape': return plain('escape', 20);
    case 'entrance': return { clip: 'entrance', keys: [[0, 0], [sheet.entrance, s(sheet.entrance)]] };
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
function shown(sheet: Sheet, act: ActName, tick: number, stun: number): { move: string; t: number } {
  const pose = poseOf(sheet, act, stun);
  const clip = pose.clip in sheet.clips ? pose.clip : 'idle';
  const whole = sheet.clips[clip] ?? 1;
  return clip === pose.clip ? { move: clip, t: Math.min(whole, secondsAt(pose.keys, tick, whole)) } : { move: clip, t: s(tick) % whole };
}

/** Ticks two acts are mixed: a blow starts at once, a stance comes back slowly. */
const FADE: Readonly<Partial<Record<ActName, number>>> = { idle: 8, walk: 7, back: 7, crouch: 4, hit: 2, air: 3, held: 2, thrown: 3, floor: 2, rise: 5, roll: 5, escape: 1, victory: 12, defeat: 6, land: 2 };
const FADE_BLOW = 3;
/** In guard a fighter shows its face a little; it comes in and wins looking at us. */
const OPEN = 20;
const FACING = 28;
const TURN = 7;
const smooth = (x: number): number => {
  const k = Math.min(1, Math.max(0, x));
  return k * k * (3 - 2 * k);
};
const angleOf = (act: ActName): number => (act === 'entrance' || act === 'victory' ? FACING : 90 - OPEN);

/** Struck, it trembles while both hold still. */
const TREMBLE = 0.012;
function fighter(sheet: Sheet, f: Body, stop: number): FighterState {
  const fade = FADE[f.act] ?? FADE_BLOW;
  const mix = smooth((f.t + 1) / (fade + 1));
  const now = shown(sheet, f.act, f.t, f.stun);
  const angle = angleOf(f.from) + (angleOf(f.act) - angleOf(f.from)) * smooth(f.t / 14);
  const round = smooth((f.turned + 1) / TURN);
  const tremble = stop > 0 && (f.act === 'hit' || f.act === 'air' || f.act === 'stuck') ? (stop % 2 ? TREMBLE : -TREMBLE) : 0;
  return { ...now, from: mix < 1 ? shown(sheet, f.from, f.fromT, f.stun) : null, mix, x: f.x / 1000 + tremble, y: f.y / 1000, turn: f.face * (angle * (2 * round - 1) + 180 * (1 - round)) };
}

/** It waits a little: on line, an ultimate that was only guessed is never shown near. */
const CLOSE = { after: 8, comes: 10, before: 16, leaves: 12 } as const;
function nearOf(sheet: Sheet, f: Body): DuelState['near'] {
  if (f.act !== 'ultimate') return null;
  const first = sheet.attacks.ultimate.strikes[0]?.from ?? 0;
  const share = smooth((f.t - CLOSE.after) / CLOSE.comes) * smooth((first - CLOSE.before + CLOSE.leaves - f.t) / CLOSE.leaves);
  return share > 0 ? { x: f.x / 1000, share } : null;
}

const SHAKE = { size: 0.035, loss: 9, x: 95, y: 71, nothing: 2e-4 } as const;
export function pictureOf({ sheets }: Match, state: FightState): DuelState {
  const since = s(state.blowAge);
  const size = state.blow === 'none' || state.blow === 'guarded' ? 0 : (SHAKE.size * state.blowPower * Math.exp(-SHAKE.loss * since)) / 1000;
  return {
    fighters: [fighter(sheets[0], state.a, state.stop), fighter(sheets[1], state.b, state.stop)],
    shake: size < SHAKE.nothing ? { x: 0, y: 0 } : { x: size * Math.cos(since * SHAKE.x), y: size * Math.sin(since * SHAKE.y) },
    spark: state.blow === 'none' ? null : { kind: state.blow, x: state.blowX / 1000, y: state.blowY / 1000, age: since, power: state.blowPower / 1000 },
    near: nearOf(sheets[0], state.a) ?? nearOf(sheets[1], state.b),
  };
}

/** From the feet, by the height of a blow: what it passes over, what it passes under. */
const HEIGHTS = { high: [650, 900], mid: [250, 800], low: [0, 220], over: [-250, 500], throw: [300, 750], burst: [0, 1000] } as const satisfies Record<Strike['height'], readonly [number, number]>;
const BODY = { stands: 950, crouches: 620, lies: 250 } as const;

/** Both bodies, and the blows that hurt now. A blow touches when its zone meets a body: the rules measure from middle to middle, so half a body is taken off its reach. */
export function zonesOf({ sheets }: Match, state: FightState): Zone[] {
  return [state.a, state.b].flatMap((f, i) => {
    const blow = attackOf(sheets[i]!, f.act);
    const tall = f.act === 'floor' ? BODY.lies : f.act === 'crouch' || f.act === 'guardlow' || f.act === 'guardedlow' || blow?.crouched ? BODY.crouches : BODY.stands;
    const zones: Zone[] = [{ kind: 'body', left: heights(f.x - RULES.body), right: heights(f.x + RULES.body), low: heights(f.y), high: heights(f.y + tall) }];
    for (const strike of f.act === 'throwing' || f.act === 'ultimate' ? [] : (blow?.strikes ?? [])) {
      if (f.t < strike.from || f.t > strike.to) continue;
      const [low, high] = HEIGHTS[strike.height];
      const far = f.x + f.face * (strike.reach - RULES.body);
      const back = strike.height === 'burst' ? f.x - f.face * (strike.reach - RULES.body) : f.x;
      zones.push({ kind: 'blow', left: heights(Math.min(back, far)), right: heights(Math.max(back, far)), low: heights(Math.max(0, f.y + low)), high: heights(f.y + high) });
    }
    return zones;
  });
}
