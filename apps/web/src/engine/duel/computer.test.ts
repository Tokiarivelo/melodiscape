import { describe, expect, it } from 'vitest';
import { Computer, type Level } from './computer';
import { begin, step, type FightState } from './fight';
import { MATCH as LONG } from './fight.fixture';

const MATCH = { ...LONG, length: 60 * 70 };

function fight(one: Level, two: Level, seed: number): { end: FightState; acts: Set<string> } {
  const [a, b] = [new Computer(one, 0, seed), new Computer(two, 1, seed + 1)];
  const acts = new Set<string>();
  let s = begin(MATCH);
  while (!s.over) {
    s = step(MATCH, s, [a.play(MATCH, s), b.play(MATCH, s)]);
    acts.add(s.a.act).add(s.b.act);
  }
  return { end: s, acts };
}

describe('the computer', () => {
  it('plays the same match again from the same seed', () => {
    expect(fight('normal', 'hard', 4).end).toEqual(fight('normal', 'hard', 4).end);
  });
  it('uses everything a fighter can do', () => {
    const acts = new Set<string>();
    for (let seed = 1; seed < 16; seed++) for (const act of fight('hard', 'normal', seed).acts) acts.add(act);
    for (const act of ['walk', 'dash', 'jump', 'light', 'light2', 'light3', 'heavy', 'launcher', 'low', 'sweep', 'airheavy', 'throwing', 'power1', 'guarded', 'guardedlow', 'parry', 'escape', 'ultimate', 'burst', 'rise', 'roll']) expect(acts, act).toContain(act);
  });
  it('is harder when it is said to be', () => {
    let won = 0;
    for (let seed = 1; seed <= 20; seed++) won += fight('hard', 'easy', seed * 13).end.over === 1 ? 1 : 0;
    expect(won).toBeGreaterThanOrEqual(16);
  });
});
