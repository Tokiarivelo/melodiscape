/** Who stands in front of us in training. */
import { BUTTON } from '@/engine/duel/buttons';
import type { AttackName, Sheet } from '@/engine/duel/sheet';
import type { Player } from './arena';

export const DUMMIES = ['stand', 'crouch', 'guard', 'jump', 'blow'] as const;
export type Dummy = (typeof DUMMIES)[number];

/** Guards at the right height whatever comes: to learn what is safe, not to be beaten. */
const guards: Player = ({ sheets }, { a }) => {
  const blow = (sheets[0].attacks as Readonly<Partial<Record<string, Sheet['attacks'][AttackName]>>>)[a.act];
  return BUTTON.guard | (blow?.strikes[0]?.height === 'low' ? BUTTON.down : 0);
};
export const DUMMY: Readonly<Record<Dummy, Player>> = {
  stand: () => 0,
  crouch: () => BUTTON.down,
  guard: guards,
  jump: (_, { tick }) => (tick % 70 < 3 ? BUTTON.up : 0),
  blow: (_, { tick }) => (tick % 80 < 2 ? BUTTON.heavy : 0),
};

export interface BlowTold {
  /** Ticks before it hurts, while it hurts, and after. */
  readonly sign: number;
  readonly hurts: number;
  readonly rest: number;
  readonly damage: number;
  /** Ticks we are free before the other one, when it touched and when it was guarded; less than nothing: after. Null when it throws. */
  readonly touched: number | null;
  readonly guarded: number;
}
export function toldOf(sheet: Sheet, name: AttackName): BlowTold | null {
  const blow = sheet.attacks[name];
  if (!blow?.strikes.length) return null;
  const { length, strikes } = blow;
  const [first, last] = [strikes[0]!, strikes.at(-1)!];
  const rest = length - last.to;
  const left = length - last.from;
  return { sign: first.from, hurts: last.to - first.from + 1, rest, damage: [...strikes, ...(name === 'strike' ? sheet.attacks.ultimate.strikes : [])].reduce((sum, s) => sum + s.damage, 0), touched: last.lift > 0 || name === 'strike' || last.height === 'throw' ? null : last.stun - 1 - left, guarded: last.guard - left };
}
