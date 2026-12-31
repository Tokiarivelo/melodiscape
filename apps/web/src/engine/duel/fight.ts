/**
 * The fight. `step(match, state, buttons)` gives the next sixtieth of a second and nothing else: no clock, no chance, no browser mathematics, whole numbers only. The same buttons give the same
 * fight on every device, which is what an online duel stands on (`rollback.ts`): a state is small, copied in a moment, kept, and played again. Both sides are always read before either is changed,
 * so nobody is favoured. The picture is made from a state by `fight-view.ts`.
 */
import { BLOWS, BUTTON, clean } from './buttons';
import { RULES } from './rules';
import { ONCE, OWN, type Mark } from './blow';
import { COMMANDS, GOES_ON, otherOf, type Where, type With } from './commands';
import type { Attack, AttackName, Sheet, Strike } from './sheet';
import type { Pair } from './types';

export type ActName =
  | AttackName
  | 'idle' | 'walk' | 'back' | 'dash' | 'backdash' | 'crouch' | 'jump' | 'land'
  | 'guard' | 'guardlow' | 'guarded' | 'guardedlow' | 'parry'
  | 'hit' | 'air' | 'floor' | 'rise' | 'roll' | 'dazed' | 'stuck' | 'thrown' | 'held' | 'escape'
  | 'entrance' | 'victory' | 'defeat';

/** What just happened to a fighter, for the screen and the sounds. */
export type NoteName = 'none' | 'counter' | 'punish' | 'parry' | 'broken' | 'escape' | 'awake' | 'wall' | 'untied';

export interface Body {
  /** Middle of the feet, in thousandths of a height; `y` above the floor. */
  x: number;
  y: number;
  vx: number;
  vy: number;
  /** 1 looks to the right, -1 to the left. */
  face: number;
  /** Ticks since it turned round. */
  turned: number;
  act: ActName;
  /** Ticks in it, and how many it lasts when somebody else decides (struck, in guard). */
  t: number;
  stun: number;
  /** What it was doing, for the picture. */
  from: ActName;
  fromT: number;

  health: number;
  power: number;
  guard: number;
  /** Ticks since the guard was last touched. */
  calm: number;
  escape: number;
  /** Ticks left of the awakening; -1: not used yet. */
  awake: number;
  /** Nothing touches it for so many ticks. */
  safe: number;

  /** Buttons held, those that wait for their turn and since when. */
  held: number;
  want: number;
  /** What was held when it was asked: a blow that waits keeps the direction it was given with. */
  aim: number;
  age: number;
  /** Last direction touched (1 forward, -1 back, 2 down) and since when; a dash that waits (2: a duck). */
  tap: number;
  tapAge: number;
  dash: number;
  /** Ticks since guard was pressed. */
  guardAge: number;
  /** Ticks since up was pressed: pressed while both hold still, it is not lost. */
  upAge: number;

  /** Strikes of this blow that touched, one bit each; 1 struck, 2 in guard. */
  done: number;
  touched: number;
  /** What this chain has given already, one bit for each of `ONCE`. */
  chain: number;

  /** The combo it is taking. */
  combo: number;
  comboDamage: number;
  juggle: number;
  walled: number;
  /** Already thrown up again by the floor in this combo. */
  bounced: number;
  /** How it was struck last, or by which hold it is held: for the picture, and `slam` for the floor. */
  mark: Mark | AttackName | 'none';

  note: NoteName;
  noteAge: number;
}
export type BlowKind = 'none' | 'struck' | 'guarded' | 'parried' | 'burst' | 'thrown';
/** Where something hard met the place: the floor under a body that fell or a heel that came down, or the heap at the end of the stage. It stays to the end of the match. */
export interface Scar {
  readonly x: number;
  /** 0-1000: how strong. */
  readonly power: number;
  /** `clock` of the state when it was made. */
  readonly at: number;
  readonly wall: boolean;
}
export interface FightState {
  /** Ticks of the fight itself; before it, what is left of the entrances. */
  tick: number;
  intro: number;
  /** Both hold still for so many ticks: the weight of a blow. */
  stop: number;
  /** 0 goes on, 1 the left one won, 2 the right one, 3 nobody. */
  over: number;
  since: number;
  /** The last blow: where, how strong, and ticks since. */
  blow: BlowKind;
  blowX: number;
  blowY: number;
  blowPower: number;
  blowAge: number;
  /** Every sixtieth since the match began, whatever holds still. */
  clock: number;
  /** The last ones, the oldest first; and how often each end of the stage was struck. */
  scars: readonly Scar[];
  walls: Pair<number>;
  a: Body;
  b: Body;
}
export interface Match {
  readonly sheets: Pair<Sheet>;
  /** Ticks of the song: whoever leads then wins. */
  readonly length: number;
  readonly intro: number;
  /** On one device: a blow pressed during the entrances ends them. */
  readonly skips?: boolean;
}

const cut = Math.trunc;
const OLD = 9999;
const older = (age: number): number => (age < OLD ? age + 1 : OLD);

function body(side: 0 | 1): Body {
  const way = side === 0 ? 1 : -1;
  return {
    x: -way * RULES.start, y: 0, vx: 0, vy: 0, face: way, turned: OLD, act: 'entrance', t: 0, stun: 0, from: 'entrance', fromT: 0,
    health: RULES.health, power: 0, guard: RULES.guard.most, calm: OLD, escape: RULES.escape.full, awake: -1, safe: 0,
    held: 0, want: 0, aim: 0, age: OLD, tap: 0, tapAge: OLD, dash: 0, guardAge: OLD, upAge: OLD,
    done: 0, touched: 0, chain: 0, combo: 0, comboDamage: 0, juggle: 0, walled: 0, bounced: 0, mark: 'none', note: 'none', noteAge: OLD,
  };
}
export const begin = (match: Match): FightState => {
  const state: FightState = { tick: 0, intro: match.intro, stop: 0, over: 0, since: 0, blow: 'none', blowX: 0, blowY: 0, blowPower: 0, blowAge: OLD, clock: 0, scars: [], walls: [0, 0], a: body(0), b: body(1) };
  if (match.intro <= 0) state.a.act = state.b.act = state.a.from = state.b.from = 'idle';
  return state;
};
export const copy = (s: FightState): FightState => ({ ...s, a: { ...s.a }, b: { ...s.b } });

/** A number that is the same for two equal states and hardly ever for two others (FNV-1a over every value, in the order of the names). */
export function sumOf(s: FightState): number {
  let sum = 0x811c9dc5;
  const eat = (value: number | string): void => {
    if (typeof value === 'string') for (let i = 0; i < value.length; i++) sum = Math.imul(sum ^ value.charCodeAt(i), 0x01000193);
    else for (let i = 0; i < 32; i += 8) sum = Math.imul(sum ^ ((value >> i) & 255), 0x01000193);
  };
  const walk = (o: object): void => {
    for (const key of Object.keys(o).sort()) {
      const value = (o as Record<string, unknown>)[key];
      if (typeof value === 'object' && value) walk(value);
      else eat(value as number | string);
    }
  };
  walk(s);
  return sum >>> 0;
}

/** In these a fighter decides what comes next. */
const FREE: ReadonlySet<ActName> = new Set(['idle', 'walk', 'back', 'crouch', 'guard', 'guardlow']);
/** Struck: what follows adds to the combo. */
const STRUCK: ReadonlySet<ActName> = new Set(['hit', 'air', 'dazed', 'stuck', 'thrown', 'held']);
const UNTOUCHED: ReadonlySet<ActName> = new Set(['floor', 'rise', 'roll', 'escape', 'thrown', 'held', 'throwing', 'throwingf', 'throwingb', 'takingdown', 'airthrowing', 'ultimate', 'defeat', 'victory', 'entrance']);
const LOW: ReadonlySet<ActName> = new Set(['crouch', 'guardlow', 'guardedlow', 'low', 'sweep', 'riselow']);
/** Bodies that do not push each other. */
const THROUGH: ReadonlySet<ActName> = new Set(['thrown', 'held', 'floor', 'roll', 'escape', 'defeat', 'entrance']);
const GUARDING: ReadonlySet<ActName> = new Set(['idle', 'back', 'crouch', 'guard', 'guardlow', 'guarded', 'guardedlow', 'parry']);

export const attackOf = (sheet: Sheet, act: ActName): Attack | undefined => (sheet.attacks as Readonly<Partial<Record<ActName, Attack>>>)[act];

function go(f: Body, act: ActName, stun = 0): void {
  f.from = f.act;
  f.fromT = f.t;
  f.act = act;
  f.t = 0;
  f.stun = stun;
  f.done = f.touched = 0;
}
function note(f: Body, name: NoteName): void {
  f.note = name;
  f.noteAge = 0;
}
const gain = (f: Body, power: number): void => {
  f.power = Math.min(RULES.power.most, Math.max(0, f.power + power));
};

const ahead = (f: Body): number => (f.face > 0 ? BUTTON.right : BUTTON.left);
const behind = (f: Body): number => (f.face > 0 ? BUTTON.left : BUTTON.right);
const holds = (f: Body, button: number): boolean => (f.held & button) !== 0;
const guards = (f: Body): boolean => holds(f, BUTTON.guard) || holds(f, behind(f));

/** The buttons of this tick. While both hold still nothing gets old, so a blow asked for during the stop is given. */
function read(f: Body, raw: number, still: boolean): void {
  const now = clean(raw);
  const fresh = now & ~f.held;
  f.held = now;
  if (!still) {
    f.age = older(f.age);
    f.tapAge = older(f.tapAge);
    f.guardAge = older(f.guardAge);
    f.upAge = older(f.upAge);
    if (f.age > RULES.early) f.want = f.dash = 0;
  }
  const blows = fresh & BLOWS;
  if (blows) {
    f.want = f.age <= RULES.together ? f.want | blows : blows;
    f.dash = f.age = 0;
    f.aim = 0;
  }
  if (f.want && f.age <= RULES.together) f.aim |= now & ~BLOWS;
  const way = fresh & ahead(f) ? 1 : fresh & behind(f) ? -1 : fresh & BUTTON.down ? 2 : 0;
  // A direction pressed with a blow belongs to the blow.
  if (blows) f.tap = 0;
  else if (way) {
    if (f.tap === way && f.tapAge <= RULES.twice) {
      f.dash = way;
      f.want = f.age = 0;
      f.tap = 0;
    } else {
      f.tap = way;
      f.tapAge = 0;
    }
  }
  if (fresh & BUTTON.up) f.upAge = 0;
  if (fresh & BUTTON.guard && f.guardAge > RULES.parry.again) f.guardAge = 0;
}

const HOLDS: Readonly<Record<With, (f: Readonly<Body>) => number>> = { ahead, behind, up: () => BUTTON.up, down: () => BUTTON.down, guard: () => BUTTON.guard };
/** The blow asked for, if it can be given now. */
function asked(f: Readonly<Body>, sheet: Sheet, where: Where): AttackName | null {
  const { want } = f;
  if (!want) return null;
  const can = (name: AttackName): boolean => f.power >= (sheet.attacks[name]?.cost ?? 0);
  const power = where !== 'air' && where !== 'floor' && where !== 'backdash' && want & BUTTON.power;
  if (power && (f.held & BUTTON.guard) && f.awake === -1 && f.health * 1000 <= RULES.health * RULES.awakening.under) return 'burst';
  if (power && want & BUTTON.heavy && can('strike')) return 'strike';
  if (power && !(want & BUTTON.throw)) {
    const name = f.held & BUTTON.down ? 'power2' : 'power1';
    if (can(name)) return name;
  }
  for (const [name, buttons, held] of COMMANDS[where]) if ((want & buttons) === buttons && (!held || f.aim & HOLDS[held](f)) && sheet.attacks[name]) return name;
  return null;
}
const onceOf = (name: AttackName): number => (ONCE.includes(name) ? 1 << ONCE.indexOf(name) : 0);
/** The same punch or kick held in another direction a moment later. */
const LIFTED: Readonly<Partial<Record<ActName, AttackName>>> = { punch: 'punchup', kick: 'kickup' };
function attack(f: Body, sheet: Sheet, name: AttackName): void {
  go(f, name);
  f.want = 0;
  f.chain |= onceOf(name);
  const blow = sheet.attacks[name]!;
  gain(f, -blow.cost);
  if (blow.safe) f.safe = blow.safe;
  if (name === 'burst') {
    f.awake = RULES.awakening.ticks;
    f.safe = RULES.awakening.safe;
    note(f, 'awake');
  }
}

function leave(f: Body, way: number): void {
  f.vx = f.face * RULES.jump.along * way;
  f.vy = RULES.jump.up;
  f.y = 1;
  go(f, 'jump');
}
/** From where the blow that has just begun was asked: its second button may come a little after the first. */
const whence = (f: Readonly<Body>, sheet: Sheet): Where | null => (f.y > 0 ? 'air' : f.from === 'dash' ? 'dash' : attackOf(sheet, f.from) ? 'string' : f.from === 'floor' || f.from === 'parry' ? null : 'stand');

/** A fighter who is free: a blow, a jump, a dash, a step. */
function decide(f: Body, foe: Readonly<Body>, sheet: Sheet, where: Where = 'stand'): void {
  // Free again: the combo is over.
  f.combo = f.comboDamage = f.juggle = f.walled = f.bounced = f.chain = 0;
  const face = foe.x === f.x ? f.face : foe.x > f.x ? 1 : -1;
  if (face !== f.face) f.turned = 0;
  f.face = face;
  const blow = asked(f, sheet, where);
  if (blow) return attack(f, sheet, blow);
  if (f.dash === 2) {
    f.dash = 0;
    return attack(f, sheet, 'weave');
  }
  if (f.dash) {
    go(f, f.dash > 0 ? 'dash' : 'backdash');
    f.dash = 0;
    return;
  }
  if (holds(f, BUTTON.up)) return leave(f, holds(f, ahead(f)) ? 1 : holds(f, behind(f)) ? -1 : 0);
  const low = holds(f, BUTTON.down);
  const next: ActName = low ? (guards(f) ? 'guardlow' : 'crouch') : holds(f, BUTTON.guard) ? 'guard' : holds(f, ahead(f)) ? 'walk' : holds(f, behind(f)) ? 'back' : 'idle';
  if (next !== f.act) go(f, next);
}

/** What a fighter does with this tick, from what both were at the end of the last one. */
function act(f: Body, foe: Readonly<Body>, sheet: Sheet, ended: boolean): void {
  f.t++;
  f.noteAge = older(f.noteAge);
  f.calm = older(f.calm);
  f.turned = older(f.turned);
  if (f.safe > 0) f.safe--;
  if (f.awake > 0) {
    f.awake--;
    gain(f, RULES.awakening.power);
  }
  if (f.escape < RULES.escape.full) f.escape++;
  if (f.calm > RULES.guard.waits && f.guard < RULES.guard.most) f.guard = Math.min(RULES.guard.most, f.guard + RULES.guard.heals);

  // Struck, but quick: gone from the combo, behind the other one.
  if ((f.act === 'hit' || f.act === 'air') && f.guardAge <= f.t && f.t <= RULES.escape.early && f.escape >= RULES.escape.full && f.health > 0) {
    const side = foe.x >= f.x ? 1 : -1;
    const place = foe.x + side * RULES.escape.behind;
    f.x = Math.abs(place) > RULES.stage ? foe.x - side * RULES.escape.behind : place;
    f.face = foe.x > f.x ? 1 : -1;
    f.y = f.vx = f.vy = f.escape = 0;
    f.combo = f.comboDamage = f.juggle = f.walled = f.bounced = 0;
    f.safe = RULES.escape.ticks;
    note(f, 'escape');
    return go(f, 'escape');
  }

  const blow = attackOf(sheet, f.act);
  if (blow) {
    // The ultimate is two buttons: the second one may come a little after the first.
    if ((f.act === 'power1' || f.act === 'heavy') && f.t <= RULES.together && f.done === 0) {
      const paid = f.power + blow.cost;
      const other = f.act === 'heavy' ? BUTTON.power : BUTTON.heavy;
      if (f.want & other && paid >= sheet.attacks.strike.cost) {
        f.power = paid;
        return attack(f, sheet, 'strike');
      }
    }
    if (f.t <= RULES.together && f.done === 0 && f.want & otherOf(f.act)) {
      const where = whence(f, sheet);
      const both = where && asked({ ...f, want: BUTTON.light | BUTTON.heavy }, sheet, where);
      const from = attackOf(sheet, f.from);
      if (both && (OWN as readonly string[]).includes(both) && both !== f.act && blow.cost === 0 && !(OWN as readonly string[]).includes(f.act) && (where !== 'string' || from?.cancel?.into.includes(both))) return attack(f, sheet, both);
    }
    const lifted = LIFTED[f.act];
    if (lifted && f.t <= RULES.together && f.done === 0 && f.upAge <= f.t && !(f.chain & onceOf(lifted))) {
      f.chain &= ~onceOf(f.act as AttackName);
      return attack(f, sheet, lifted);
    }
    if (blow.feint && f.t <= blow.feint && f.guardAge === 0) return attack(f, sheet, 'feint');
    if (blow.jumps && f.touched === 1 && f.y === 0 && (holds(f, BUTTON.up) || f.upAge <= RULES.early)) return leave(f, 1);
    const { cancel } = blow;
    if (cancel && f.t >= cancel.from && f.t <= cancel.to) {
      const next = asked(f, sheet, f.act === 'weave' ? 'weave' : f.y > 0 ? 'air' : 'string') ?? (holds(f, BUTTON.light) && f.touched && f.y === 0 ? 'light' : null);
      const can = (n: AttackName): boolean => cancel.into.includes(n) && !(f.chain & onceOf(n));
      // The same button again is the next blow of the string.
      const name = next && (can(next) ? next : cancel.into.find((n) => can(n) && GOES_ON[next]?.includes(n)));
      if (name && (f.touched || cancel.always || (cancel.missed && f.t >= cancel.from + cancel.missed) || name === 'light2' || name === 'light3')) return attack(f, sheet, name);
    }
    if (f.y > 0 || f.t < blow.length) return;
    go(f, 'idle');
  }
  switch (f.act) {
    case 'jump': {
      // Up and a blow are pressed together, never at the same sixtieth: it strikes upwards from the ground.
      const upwards = f.t <= RULES.together && f.want & (BUTTON.punch | BUTTON.kick) && holds(f, BUTTON.up) && !attackOf(sheet, f.from);
      const wanted = asked(f, sheet, upwards ? 'stand' : 'air');
      if (upwards && wanted) f.y = f.vx = f.vy = 0;
      if (wanted) attack(f, sheet, wanted);
      return;
    }
    case 'dash':
      if (f.t >= RULES.dash.acts && (f.want || guards(f))) return decide(f, foe, sheet, 'dash');
      if (f.t >= RULES.dash.ticks) go(f, 'idle');
      return;
    case 'backdash': {
      const back = f.t >= RULES.backdash.acts ? asked(f, sheet, 'backdash') : null;
      if (back) return attack(f, sheet, back);
      if (f.t >= RULES.backdash.ticks) go(f, 'idle');
      return;
    }
    case 'land':
      if (f.t >= RULES.jump.land) go(f, 'idle');
      return;
    case 'parry': {
      const answer = asked(f, sheet, 'parry');
      if (answer) return attack(f, sheet, answer);
    }
    // falls through
    case 'guarded':
    case 'guardedlow':
    case 'hit':
    case 'dazed':
    case 'stuck':
      if (f.t >= f.stun) {
        if (f.act === 'dazed') f.guard = RULES.guard.most;
        go(f, 'idle');
        decide(f, foe, sheet);
      }
      return;
    case 'floor': {
      if (f.health <= 0) return go(f, 'defeat');
      const wakes = f.t >= RULES.floor.least ? asked(f, sheet, 'floor') : null;
      if (wakes) {
        f.face = foe.x === f.x ? f.face : foe.x > f.x ? 1 : -1;
        return attack(f, sheet, wakes);
      }
      const early = f.t >= RULES.floor.least && f.held !== 0 && !holds(f, BUTTON.down);
      if (early && holds(f, behind(f))) go(f, 'roll');
      else if (early || f.t >= RULES.floor.most) go(f, 'rise');
      return;
    }
    case 'rise':
    case 'roll':
      if (f.t >= (f.act === 'rise' ? RULES.rise : RULES.roll.ticks)) {
        f.safe = RULES.safe;
        go(f, 'idle');
      }
      return;
    case 'escape':
      if (f.t >= RULES.escape.ticks) go(f, 'idle');
      return;
    default:
  }
  if (!FREE.has(f.act)) return;
  if (ended) {
    if (f.act !== 'idle') go(f, 'idle');
  } else decide(f, foe, sheet);
}

function scar(s: FightState, x: number, power: number, wall = false): void {
  s.scars = [...s.scars.slice(1 - RULES.scars.most), { x, power: Math.min(1000, power), at: s.clock, wall }];
  if (wall) s.walls = x > 0 ? [s.walls[0], s.walls[1] + 1] : [s.walls[0] + 1, s.walls[1]];
}
/** Where its own speed takes a fighter. */
function move(s: FightState, f: Body, sheet: Sheet): void {
  if (f.act === 'thrown' || f.act === 'held') return;
  const mine = attackOf(sheet, f.act);
  // A heel that comes down from above meets the floor when it is over.
  const last = mine?.strikes.at(-1);
  if (f.y === 0 && last?.mark === 'slam' && f.t === last.to + 1) scar(s, f.x + f.face * RULES.scars.heel, RULES.scars.stamp);
  if (f.y > 0 && mine?.holds) {
    // Both come down together, to the floor where the other one is let go.
    f.vx = f.vy = 0;
    const left = mine.strikes[0]!.from - f.t;
    f.y = left > 0 ? cut((f.y * left) / (left + 1)) : 0;
  } else if (f.y > 0) {
    if (mine?.leap && f.t === mine.leap.at) {
      f.vx = f.face * mine.leap.along;
      f.vy = mine.leap.up;
    }
    f.x += f.vx;
    f.y += f.vy;
    f.vy -= RULES.jump.falls;
    if (f.y <= 0) {
      const along = f.vx;
      if (f.act === 'air' || mine?.leap) {
        const { fall, slam, hold } = RULES.scars;
        const held = f.from === 'thrown' || f.from === 'held';
        scar(s, f.x, cut(-f.vy * fall) + (f.mark === 'slam' && f.act === 'air' ? slam : 0) + (f.from === 'held' ? 1000 : held ? hold : 0));
      }
      f.y = f.vx = f.vy = 0;
      if (f.act === 'air' && f.mark === 'slam' && !f.bounced && f.health > 0) {
        f.bounced = f.y = 1;
        f.vx = cut(along / 2);
        f.vy = RULES.bounce;
        go(f, 'air');
      } else if (f.act === 'air') go(f, 'floor');
      else go(f, 'land');
    }
  } else {
    let by = f.vx;
    f.vx = cut((f.vx * RULES.slows) / 256);
    if (f.act === 'walk') by += f.face * RULES.walk;
    else if (f.act === 'back') by -= f.face * RULES.back;
    else if (f.act === 'dash') by += f.face * RULES.dash.by;
    else if (f.act === 'backdash') by -= f.face * cut((RULES.backdash.by * Math.max(0, RULES.backdash.ticks - f.t)) / RULES.backdash.ticks);
    else if (f.act === 'roll') by -= f.face * RULES.roll.by;
    if (mine) for (const { from, to, by: step } of mine.slides) if (f.t >= from && f.t < to) by += f.face * step;
    f.x += by;
  }
  if (Math.abs(f.x) < RULES.stage) return;
  f.x = f.x > 0 ? RULES.stage : -RULES.stage;
  // Thrown against the end of the stage: held there for a moment, once.
  if (f.act === 'air' && !f.walled && Math.abs(f.vx) >= RULES.wall.speed && f.health > 0) {
    f.walled = 1;
    f.y = f.vx = f.vy = 0;
    note(f, 'wall');
    scar(s, f.x, RULES.scars.wall, true);
    go(f, 'stuck', RULES.wall.ticks);
  } else f.vx = 0;
}

/** Two bodies do not stand in the same place: each gives way by half, or one alone at the end of the stage. */
function part(a: Body, b: Body): void {
  if (THROUGH.has(a.act) || THROUGH.has(b.act) || Math.abs(a.y - b.y) > 600) return;
  const between = b.x - a.x;
  const over = 2 * RULES.body - Math.abs(between);
  if (over <= 0) return;
  const way = between > 0 || (between === 0 && a.face >= b.face) ? 1 : -1;
  const half = (over + 1) >> 1;
  const [ax, bx] = [a.x - way * half, b.x + way * half];
  a.x = Math.min(RULES.stage, Math.max(-RULES.stage, ax));
  b.x = Math.min(RULES.stage, Math.max(-RULES.stage, bx));
  const left = 2 * RULES.body - Math.abs(b.x - a.x);
  if (left <= 0) return;
  if (a.x !== ax) b.x += way * left;
  else a.x -= way * left;
}

const during = (span: readonly [number, number] | undefined, t: number): boolean => span !== undefined && t >= span[0] && t <= span[1];
type Result = { readonly blow: Attack; readonly strike: Strike; readonly how: 'struck' | 'guarded' | 'parried' | 'caught' | 'burst' };
/** What the blow of `f` does to the other one at this tick, both as they are now. */
function touch(f: Readonly<Body>, foe: Readonly<Body>, sheet: Sheet, theirs: Sheet): Result | null {
  const blow = attackOf(sheet, f.act);
  if (!blow || f.act === 'ultimate' || blow.holds || foe.safe > 0 || UNTOUCHED.has(foe.act)) return null;
  const i = blow.strikes.findIndex((s, k) => f.t >= s.from && f.t <= s.to && !(f.done & (1 << k)));
  const strike = blow.strikes[i];
  if (!strike) return null;
  const far = (foe.x - f.x) * f.face;
  if (Math.abs(far) > strike.reach || (far < 0 && strike.height !== 'burst') || foe.y > f.y + strike.tall) return null;
  if (strike.height === 'burst') return { blow, strike, how: 'burst' };
  const { height } = strike;
  const other = attackOf(theirs, foe.act);
  const [ducks, hops] = [during(other?.under, foe.t), during(other?.over, foe.t)];
  const down = LOW.has(foe.act) || ducks;
  const caught: Result = { blow, strike, how: 'caught' };
  if (height === 'air') return foe.y > 0 && !foe.bounced && foe.juggle < RULES.juggle ? caught : null;
  if (height === 'throw' || height === 'grab') return foe.y > 0 || hops || (down && height === 'throw') || STRUCK.has(foe.act) || foe.act === 'guarded' || foe.act === 'guardedlow' ? null : caught;
  if ((height === 'high' && down) || (height === 'low' && hops)) return null;
  if (foe.y > 0 && foe.act === 'air' && foe.juggle >= RULES.juggle) return null;
  if (foe.y === 0 && GUARDING.has(foe.act) && guards(foe)) {
    if (foe.guardAge <= RULES.parry.early) return { blow, strike, how: 'parried' };
    const low = holds(foe, BUTTON.down);
    if (low ? height === 'low' || height === 'high' : height !== 'low') return { blow, strike, how: 'guarded' };
  }
  return { blow, strike, how: 'struck' };
}

const wayOf = (f: Readonly<Body>, foe: Readonly<Body>): number => (foe.x === f.x ? f.face : foe.x > f.x ? 1 : -1);
/** Against the end of the stage it is the one who strikes that goes back. */
const cornered = (foe: Readonly<Body>, way: number): boolean => Math.abs(foe.x) >= RULES.stage - 20 && foe.x * way > 0;

/** What a blow does to the one who gives it. Both sides are marked before either takes anything: two blows at the same tick are two blows. */
function mark(s: FightState, f: Body, foe: Readonly<Body>, { blow, strike, how }: Result): void {
  const way = wayOf(f, foe);
  f.done |= 1 << blow.strikes.indexOf(strike);
  if (how === 'caught') return go(f, blow.gives ?? 'throwing');
  const first = s.blowAge > 0;
  s.blow = how;
  s.blowX = cut((f.x + foe.x) / 2);
  s.blowY = Math.max(first ? 0 : s.blowY, foe.y + (strike.height === 'low' ? 150 : 480));
  s.blowPower = Math.max(first ? 0 : s.blowPower, strike.power);
  // Two in the air: who strikes stays up with the other one.
  if (how === 'struck' && f.y > 0 && foe.y > 0 && strike.mark !== 'slam') f.vy = Math.max(f.vy, RULES.hang);
  s.blowAge = 0;
  s.stop = Math.max(s.stop, RULES.stop.least + cut((RULES.stop.most * strike.power) / 1000));
  if (how === 'burst') return;
  if (how === 'parried') {
    // Its blow is over: it stands there, open.
    f.vx = -way * 12;
    return go(f, 'hit', RULES.parry.opens);
  }
  f.touched = how === 'struck' ? 1 : 2;
  if (cornered(foe, way) && foe.y === 0 && strike.push > 0) f.vx = -way * strike.push;
  if (how === 'guarded') gain(f, cut((strike.damage * RULES.power.guarded) / 1000));
}

/** What it does to the other one. `f` and `was` are as they were before the blow. */
function take(f: Readonly<Body>, foe: Body, was: Readonly<Body>, sheet: Sheet, { blow, strike, how }: Result): void {
  const way = wayOf(f, was);
  const push = cornered(was, way) && was.y === 0 && strike.push > 0 ? 0 : way * strike.push;
  if (how === 'burst') {
    foe.vx = way * strike.push;
    foe.vy = strike.lift;
    foe.y = Math.max(1, foe.y);
    return go(foe, 'air');
  }
  if (how === 'caught') {
    foe.face = -way;
    foe.vx = foe.vy = 0;
    foe.mark = blow.gives ?? 'throwing';
    return go(foe, 'thrown');
  }
  if (how === 'parried') {
    note(foe, 'parry');
    gain(foe, RULES.power.guarded);
    return go(foe, 'parry', 8);
  }
  const great = blow.cost > 0;
  if (how === 'guarded') {
    foe.calm = 0;
    foe.guard -= strike.cost;
    if (great) foe.health = Math.max(1, foe.health - cut((strike.damage * RULES.chip) / 1000));
    gain(foe, cut((strike.damage * RULES.power.guarded) / 1000));
    foe.vx = push;
    if (foe.guard > 0) return go(foe, holds(foe, BUTTON.down) ? 'guardedlow' : 'guarded', strike.guard);
    foe.guard = 0;
    note(foe, 'broken');
    return go(foe, 'dazed', RULES.guard.dazed);
  }

  const theirs = attackOf(sheet, was.act);
  const caught = theirs && was.t < (theirs.strikes[0]?.from ?? 0) ? RULES.counter : theirs ? RULES.punish : null;
  if (caught) note(foe, caught === RULES.counter ? 'counter' : 'punish');
  const worth = Math.max(great ? RULES.powerWorth : 0, RULES.worth[Math.min(foe.combo, RULES.worth.length - 1)]!);
  let damage = cut((strike.damage * worth) / 1000);
  if (caught) damage = cut((damage * caught.damage) / 1000);
  if (f.awake > 0) damage = cut((damage * RULES.awakening.damage) / 1000);
  hurt(foe, damage);
  foe.mark = strike.mark;
  if (strike.lift > 0 || foe.y > 0 || foe.combo >= RULES.longest || foe.health <= 0) {
    foe.juggle += strike.juggle;
    foe.vx = way * (foe.y > 0 && strike.lift === 0 ? cut(strike.push / 2) : strike.push);
    foe.vy = strike.mark === 'slam' && foe.y > RULES.body && !foe.bounced ? RULES.slam : strike.lift || 36;
    foe.y = Math.max(1, foe.y);
    return go(foe, 'air');
  }
  foe.vx = push;
  if (was.act === 'stuck') return go(foe, 'stuck', Math.max(1, strike.stun - foe.combo));
  go(foe, 'hit', Math.max(8, strike.stun + (caught?.stun ?? 0) - foe.combo));
}
function hurt(foe: Body, damage: number): void {
  foe.health = Math.max(0, foe.health - damage);
  foe.combo++;
  foe.comboDamage += damage;
  gain(foe, cut((damage * RULES.power.taken) / 1000));
}

/** How far a hold may draw somebody in one tick. */
const DRAWN = 70;
/** Where a hold has the other one at this tick. */
function alongOf(path: readonly (readonly [tick: number, apart: number])[], t: number): number {
  let i = path.length - 1;
  while (i > 0 && path[i]![0] > t) i--;
  const [t0, x0] = path[i]!;
  const next = path[i + 1];
  return next ? x0 + cut(((next[1] - x0) * (t - t0)) / (next[0] - t0)) : x0;
}
/** Holds: the throw and the ultimate play to their end, the other one goes with them. */
function hold(s: FightState, f: Body, foe: Body, sheet: Sheet): void {
  if (f.act === 'strike' && f.touched === 1 && (foe.act === 'hit' || foe.act === 'air') && foe.health > 0) {
    go(f, 'ultimate');
    foe.y = 0;
    foe.face = -f.face;
    foe.vx = foe.vy = f.vx = 0;
    return go(foe, 'held');
  }
  const blow = attackOf(sheet, f.act);
  if (!blow || (!blow.holds && f.act !== 'ultimate')) return;
  if (blow.holds && foe.act === 'thrown' && f.t > 0 && f.t <= RULES.throwBreak && foe.age < f.t && foe.want & (BUTTON.throw | BUTTON.light)) {
    foe.want = 0;
    f.y = foe.y = 0;
    foe.vx = -foe.face * 40;
    f.vx = -f.face * 40;
    note(foe, 'untied');
    go(foe, 'land');
    return go(f, 'land');
  }
  if (foe.act !== 'thrown' && foe.act !== 'held') return;
  const apart = blow.holds ? alongOf(blow.holds, f.t) : 950;
  // Drawn to its place for the move, a little at a time.
  const wanted = f.x + f.face * apart;
  const place = Math.min(RULES.stage, Math.max(-RULES.stage, wanted));
  foe.x += Math.max(-DRAWN, Math.min(DRAWN, place - foe.x));
  f.x += Math.max(-DRAWN, Math.min(DRAWN, place - wanted));
  if (blow.holds && f.y > 0) foe.y = f.y;
  const strike = blow.strikes.find((k) => k.from === f.t);
  if (!strike) return;
  const last = strike === blow.strikes.at(-1);
  const damage = f.awake > 0 ? cut((strike.damage * RULES.awakening.damage) / 1000) : strike.damage;
  hurt(foe, damage);
  gain(f, f.act === 'ultimate' ? 0 : cut((damage * RULES.power.given) / 1000));
  Object.assign(s, { blow: 'thrown', blowX: foe.x, blowY: 480, blowPower: strike.power, blowAge: 0, stop: RULES.stop.least + cut((RULES.stop.most * strike.power) / 1000) } satisfies Partial<FightState>);
  // Each blow of a long move is felt.
  if (!last && foe.health > 0) return go(foe, foe.act);
  foe.vx = f.face * strike.push;
  foe.vy = strike.lift || 40;
  foe.y = 1;
  foe.juggle = RULES.juggle;
  go(foe, 'air');
}

/** Knocked out, or the song is over. */
function judge(s: FightState, match: Match): void {
  const { a, b } = s;
  if (s.over) {
    s.since = older(s.since);
    for (const [f, mine] of [[a, 1], [b, 2]] as const) if (s.since >= RULES.after && s.over === mine && f.act === 'idle') go(f, 'victory');
    return;
  }
  if (a.health <= 0 || b.health <= 0) s.over = a.health > 0 ? 1 : b.health > 0 ? 2 : 3;
  else if (s.tick >= match.length) s.over = a.health > b.health ? 1 : b.health > a.health ? 2 : 3;
}

export function step(match: Match, before: FightState, buttons: Pair<number>): FightState {
  const s = copy(before);
  s.clock++;
  const { a, b } = s;
  const [mine, theirs] = match.sheets;
  s.blowAge = older(s.blowAge);
  const ended = s.over !== 0;
  if (s.intro > 0) {
    s.intro--;
    read(a, buttons[0], false);
    read(b, buttons[1], false);
    a.want = b.want = a.dash = b.dash = 0;
    a.t++;
    b.t++;
    if (match.skips && s.intro > 0 && match.intro - s.intro > RULES.entrances && (buttons[0] | buttons[1]) & BLOWS & ~(before.a.held | before.b.held)) s.intro = 0;
    if (s.intro === 0) for (const f of [a, b]) go(f, 'idle');
    return s;
  }
  read(a, ended ? 0 : buttons[0], s.stop > 0);
  read(b, ended ? 0 : buttons[1], s.stop > 0);
  if (s.stop > 0) {
    s.stop--;
    return s;
  }
  if (!ended) s.tick++;
  const [wasA, wasB] = [{ ...a }, { ...b }];
  act(a, wasB, mine, ended);
  act(b, wasA, theirs, ended);
  hold(s, a, b, mine);
  hold(s, b, a, theirs);
  move(s, a, mine);
  move(s, b, theirs);
  part(a, b);
  let [toB, toA] = [touch(a, b, mine, theirs), touch(b, a, theirs, mine)];
  if (toB?.how === 'caught' && toA?.how === 'caught') {
    // Both throw: both let go.
    for (const f of [a, b]) {
      f.vx = -f.face * 40;
      note(f, 'untied');
      go(f, 'land');
    }
    toA = toB = null;
  }
  // A blow wins over a throw.
  if (toB?.how === 'caught' && toA) toB = null;
  if (toA?.how === 'caught' && toB) toA = null;
  const [nowA, nowB] = [{ ...a }, { ...b }];
  if (toB) mark(s, a, nowB, toB);
  if (toA) mark(s, b, nowA, toA);
  if (toB) strikes(a, nowA, b, nowB, theirs, toB);
  if (toA) strikes(b, nowB, a, nowA, mine, toA);
  judge(s, match);
  return s;
}

/** One takes the blow of the other; what it loses fills the gauge of the one who struck. */
function strikes(f: Body, was: Readonly<Body>, foe: Body, foeWas: Readonly<Body>, theirs: Sheet, result: Result): void {
  const { health } = foe;
  take(was, foe, foeWas, theirs, result);
  if (result.how === 'struck' && result.blow.cost === 0) gain(f, cut(((health - foe.health) * RULES.power.given) / 1000));
}
