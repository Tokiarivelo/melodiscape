import { describe, expect, it } from 'vitest';
import { COMBOS, combosOf, PRESSES, STEPS, toldOf, type Combo } from '../../engine/duel/combos';
import { OWN } from '../../engine/duel/blow';
import { begin, step, type FightState, type Match } from '../../engine/duel/fight';
import { Follow, Performer } from '../../engine/duel/follow';
import { RULES } from '../../engine/duel/rules';
import type { Sheet } from '../../engine/duel/sheet';
import { FIGHTERS, PLAIN } from './gallery.fixture';

const GUARD = 128;
const HEAVY = 32;
const matchOf = (sheet: Sheet): Match => ({ sheets: [sheet, sheet], length: 1e6, intro: 0 });
/** A combo played by the times that are told. */
function played(match: Match, combo: Combo): { most: number; done: unknown[] } {
  const sheet = match.sheets[0];
  const [performer, follow] = [new Performer(sheet, combo), new Follow(sheet, combo)];
  let s = placed(match, combo);
  let most = 0;
  for (let i = 0; i < 900 && !(performer.over && s.b.combo === 0); i++) {
    s = step(match, s, [performer.play(s.a, s.b), 0]);
    follow.see(s.a, s.b);
    most = Math.max(most, s.b.comboDamage);
  }
  return { most, done: [performer.lost, performer.at, follow.done] };
}
function placed(match: Match, { from }: Combo): FightState {
  let s = begin(match);
  const x = from === 'corner' ? RULES.stage : 320;
  s = { ...s, a: { ...s.a, x: x - 640, power: RULES.power.most }, b: { ...s.b, x } };
  if (from !== 'parry' && from !== 'counter') return s;
  const sign = match.sheets[1].attacks.heavy.strikes[0]!.from;
  for (let i = 0; i < 40; i++) {
    s = step(match, s, [from === 'parry' && s.b.act === 'heavy' && s.b.t >= sign - 4 ? GUARD : 0, i < 2 ? HEAVY : 0]);
    if (from === 'parry' ? s.a.act === 'parry' : s.b.act === 'heavy') return s;
  }
  throw new Error(`no ${from}`);
}

describe.each(['water', 'dance'] as const)('the combos of %s', (style) => {
  const match = matchOf(FIGHTERS[style]);
  const sheet = match.sheets[0];

  it('reads the blows that only this character has', () => {
    expect(sheet.style).toBe(style);
    for (const name of OWN) expect(sheet.attacks[name], name).toBeDefined();
  });

  it.each(combosOf(FIGHTERS[style]).map((c) => [c.id, c] as const))('%s: its buttons touch to the end, for what is told', (_, combo) => {
    const told = toldOf(sheet, combo)!;
    expect(told, 'node scripts/duel-combos.mjs --write').toBeDefined();
    const { most, done } = played(match, combo);
    expect(done).toEqual([false, combo.blows.length, true]);
    expect(most).toBe(told.damage);
    // Somebody can do it: the hardest button may be pressed at five different sixtieths at the least.
    expect(told.window).toBeGreaterThanOrEqual(5);
    if (!combo.blows.includes('ultimate')) expect(most).toBeLessThanOrEqual(0.35 * RULES.health);
  });
});

describe.each(Object.entries(PLAIN))('the combos of %s, without blows of its own', (_, sheet) => {
  it('hold to the end at the times that are told, for what is told', () => {
    const combos = combosOf(sheet);
    // Everybody's, but for one or two that end with a first power whose last blow falls too late.
    expect(combos.length).toBeGreaterThanOrEqual(COMBOS.filter((c) => c.style === null).length - 2);
    for (const combo of combos) {
      const told = toldOf(sheet, combo)!;
      const { most, done } = played(matchOf(sheet), combo);
      expect(done, combo.id).toEqual([false, combo.blows.length, true]);
      // The ultimate is shared between one to eleven blows, each rounded: one point at most is lost in each.
      expect(Math.abs(most - told.damage), combo.id).toBeLessThanOrEqual(combo.blows.includes('ultimate') ? sheet.attacks.ultimate.strikes.length : 0);
      expect(told.window, combo.id).toBeGreaterThanOrEqual(5);
    }
  });
});

describe('the list of combos', () => {
  it('is as large as was asked, from easy to hard, from everywhere', () => {
    const [all, water, dance] = [null, 'water', 'dance'].map((style) => COMBOS.filter((c) => c.style === style));
    expect(all!.length).toBeGreaterThanOrEqual(12);
    for (const own of [water!, dance!]) expect(own.length).toBeGreaterThanOrEqual(6);
    expect(new Set(COMBOS.map((c) => c.id)).size).toBe(COMBOS.length);
    expect(COMBOS.filter((c) => c.style === null && c.grade === 1).length).toBeGreaterThanOrEqual(4);
    expect(new Set(COMBOS.map((c) => c.from))).toEqual(new Set(['near', 'corner', 'parry', 'counter']));
  });
  it('has buttons for every step', () => {
    for (const { blows } of COMBOS) for (const blow of blows) expect(PRESSES[blow], blow).toBeDefined();
    for (const name of STEPS) expect(PRESSES[name]).toBeDefined();
  });
});
