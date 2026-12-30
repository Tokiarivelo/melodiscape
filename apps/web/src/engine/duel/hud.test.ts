import { describe, expect, it } from 'vitest';
import { BUTTON } from './buttons';
import { MATCH, NEAR, play, press } from './fight.fixture';
import { hudOf, sameHud } from './hud';
import { Pace } from './pace';

describe('what is written round a fight', () => {
  it('tells gauges in hundredths, the combo of the one who gives it, and what was done beside the one who did it', () => {
    const states = play(press(BUTTON.light), press(BUTTON.heavy), 60, NEAR);
    const huds = states.map((s) => hudOf(MATCH, s));
    expect(huds[0]!.sides[0]).toMatchObject({ health: 100, power: 0, guard: 100, escape: true, combo: 0, said: null });
    expect(huds.some((h) => h.sides[0].said === 'counter')).toBe(true);
    expect(huds.every((h) => h.sides[1].said !== 'counter')).toBe(true);
    expect(huds.at(-1)!.sides[1].health).toBeLessThan(100);
    expect(huds[0]!.seconds).toBe(180);
    const string = play([[BUTTON.light, 60]], [], 60, NEAR).map((s) => hudOf(MATCH, s).sides[0].combo);
    expect(Math.max(...string)).toBe(3);
  });
  it('is the same when nothing to be seen has changed', () => {
    const [a, b] = play([], [], 5).slice(-2).map((s) => hudOf(MATCH, s));
    expect(sameHud(a!, b!)).toBe(true);
    expect(sameHud(a!, { ...b!, seconds: 3 })).toBe(false);
  });
  it('never says that nothing is left while there is', () => {
    expect(hudOf(MATCH, play([], [], 0, { a: { health: 1 } })[0]!).sides[0].health).toBe(1);
  });
});

describe('the pace', () => {
  const run = (pictures: readonly number[], speed = 1): number[] => {
    const pace = new Pace();
    return pictures.map((t) => pace.due(t, speed));
  };
  it('is one tick a picture on a screen of 60, even when its clock is uneven', () => {
    const uneven = Array.from({ length: 600 }, (_, i) => i / 60 + (i % 3) * 0.003);
    expect(new Set(run(uneven).slice(2))).toEqual(new Set([1]));
  });
  it('is 60 a second on any screen', () => {
    for (const rate of [30, 59.94, 75, 90, 120, 144]) {
      const ticks = run(Array.from({ length: rate * 10 }, (_, i) => i / rate)).reduce((a, b) => a + b, 0);
      expect(Math.abs(ticks - 600), `${rate}`).toBeLessThan(4);
    }
  });
  it('lets go what is too late, stops during a pause, and slows down', () => {
    expect(run([0, 1 / 60, 3, 3 + 1 / 60])).toEqual([0, 1, 5, 1]);
    const pace = new Pace();
    pace.due(0);
    pace.rest();
    expect(pace.due(50)).toBe(0);
    expect(run(Array.from({ length: 121 }, (_, i) => i / 60), 0.5).reduce((a, b) => a + b, 0)).toBeCloseTo(60, -1);
  });
});
