import { describe, expect, it, vi } from 'vitest';
import { BUTTON } from '@/engine/duel/buttons';
import { begin, type FightState } from '@/engine/duel/fight';
import { MATCH } from '@/engine/duel/fight.fixture';
import { FIGHTERS } from '@/xr/fight/gallery.fixture';
import { LocalDriver, tended, type Player } from './arena';
import { Lesson } from './lesson';

const match = { ...MATCH, sheets: [FIGHTERS.water, FIGHTERS.dance] as const };
function room(hands: Player = () => 0, won = vi.fn()) {
  const lesson = new Lesson(match, won);
  const driver = new LocalDriver(match, [lesson.ours(hands), lesson.theirs(() => 'jump')], (s) => lesson.tend(tended(s)), (s) => lesson.see(s));
  const run = (ticks: number, until: () => boolean = () => false): FightState => {
    for (let i = 0; i < ticks && !until(); i++) driver.tick();
    return driver.state;
  };
  return { lesson, driver, run, won };
}

describe('a lesson', () => {
  it('shows every combo to its end, from wherever they stand, and does not count it as ours', () => {
    const { lesson, run, won } = room();
    run(30);
    for (const combo of lesson.combos) {
      lesson.choose(combo);
      lesson.show();
      run(700, () => lesson.now().at === combo.blows.length || !lesson.now().shows);
      expect([combo.id, lesson.now().at]).toEqual([combo.id, combo.blows.length]);
    }
    expect(won).not.toHaveBeenCalled();
    // Then the hands are given back.
    run(200);
    expect(lesson.now()).toMatchObject({ shows: false, at: 0 });
  });
  it('says when it was done by the player, once', () => {
    let tick = 0;
    const { lesson, run, won } = room(() => (tick++ % 12 < 2 && tick < 60 ? BUTTON.light : 0));
    lesson.choose(lesson.combos.find((c) => c.id === 'plain')!);
    run(140, () => lesson.now().won);
    expect([lesson.now().won, won.mock.calls]).toEqual([true, [['plain']]]);
  });
  it('without a combo the other one does what was chosen', () => {
    const { run } = room();
    expect(run(8).b.y).toBeGreaterThan(0);
    expect(begin(match).b.y).toBe(0);
  });
});
