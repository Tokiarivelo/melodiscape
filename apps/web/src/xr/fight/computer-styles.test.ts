import { describe, expect, it } from 'vitest';
import { combosOf } from '../../engine/duel/combos';
import { Computer, type Level } from '../../engine/duel/computer';
import { begin, step, type FightState, type Match } from '../../engine/duel/fight';
import { Follow } from '../../engine/duel/follow';
import { TEMPERS, type Temper } from '../../engine/duel/temper';
import { FIGHTERS } from './gallery.fixture';

const MATCH: Match = { sheets: [FIGHTERS.water, FIGHTERS.dance], length: 60 * 60, intro: 0 };
interface Seen {
  readonly end: FightState;
  /** How often each act began, the first fighter's. */
  readonly acts: Map<string, number>;
  readonly combos: Set<string>;
}
function fight(level: Level, temper: Temper | null, seed: number): Seen {
  const players = [new Computer(level, 0, seed, temper), new Computer(level, 1, seed + 1, null)] as const;
  const follows = MATCH.sheets.map((sheet) => combosOf(sheet.style).map((c) => new Follow(sheet, c)));
  const [acts, combos] = [new Map<string, number>(), new Set<string>()];
  let s = begin(MATCH);
  while (!s.over) {
    const was = s.a.act;
    s = step(MATCH, s, [players[0].play(MATCH, s), players[1].play(MATCH, s)]);
    if (s.a.act !== was) acts.set(s.a.act, (acts.get(s.a.act) ?? 0) + 1);
    for (const [i, me, foe] of [[0, s.a, s.b], [1, s.b, s.a]] as const) {
      for (const follow of follows[i]!) {
        follow.see(me, foe);
        if (follow.done) combos.add(follow.combo.id);
      }
    }
  }
  return { end: s, acts, combos };
}
const seeds = Array.from({ length: 12 }, (_, i) => 5 + 17 * i);

describe('the ways the computer fights', () => {
  it('plays the same match again from the same seed, whatever its way', () => {
    for (const temper of [null, ...TEMPERS]) expect(fight('hard', temper, 4).end).toEqual(fight('hard', temper, 4).end);
  });
  it('shows which way it is: the wrestler takes hold, the one who waits guards, the one who charges dashes', () => {
    const count = (temper: Temper, names: readonly string[]): number => seeds.reduce((sum, seed) => {
      const { acts, end } = fight('normal', temper, seed);
      return sum + names.reduce((n, name) => n + (acts.get(name) ?? 0), 0) / (end.tick / 3600);
    }, 0);
    const holds = ['throw', 'throwf', 'throwb', 'takedown', 'airthrow'];
    expect(count('grapple', holds)).toBeGreaterThan(1.5 * count('rush', holds));
    expect(count('patient', ['guard', 'guardlow'])).toBeGreaterThan(1.1 * count('rush', ['guard', 'guardlow']));
    expect(count('rush', ['dash'])).toBeGreaterThan(1.2 * count('patient', ['dash']));
  });
  it('knows more combos as it gets harder, and none that its level should not know on purpose', () => {
    const known = (level: Level): number => new Set(seeds.flatMap((seed) => [...fight(level, null, seed).combos])).size;
    const [easy, hard] = [known('easy'), known('hard')];
    expect(hard).toBeGreaterThan(easy);
    expect(hard).toBeGreaterThanOrEqual(12);
  });
});
