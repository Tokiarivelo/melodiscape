import { describe, expect, it } from 'vitest';
import { BUTTON } from './buttons';
import { hands, MATCH, NEAR, play, press } from './fight.fixture';
import { pictureOf, secondsAt, zonesOf } from './fight-view';
import { begin, step } from './fight';

describe('the picture of a fight', () => {
  it('always shows a move that exists, inside its length', () => {
    const [a, b] = [hands(5), hands(6)];
    let state = begin(MATCH);
    for (let i = 0; i < 4000; i++) {
      state = step(MATCH, state, [a(), b()]);
      for (const f of pictureOf(MATCH, state).fighters) {
        const clips = MATCH.sheets[0].clips;
        if (!(f.move in clips) || f.t < 0 || f.t > clips[f.move]! + 1e-9 || !(f.mix >= 0 && f.mix <= 1) || !Number.isFinite(f.turn)) throw new Error(JSON.stringify(f));
      }
    }
  });
  it('turns to the other one, shakes on a blow and shows its spark where it was given', () => {
    const states = play(press(BUTTON.heavy), [], 40, NEAR).map((s) => pictureOf(MATCH, s));
    expect(states[0]!.fighters.map((f) => Math.sign(f.turn))).toEqual([1, -1]);
    const struck = states.find((s) => s.spark?.kind === 'struck')!;
    expect(struck.spark).toMatchObject({ age: 0, power: 0.6 });
    expect(Math.abs(struck.spark!.x)).toBeLessThan(0.3);
    expect(struck.shake.x).not.toBe(0);
  });
  it('comes near for the sign of an ultimate, and only then', () => {
    const states = play(press(BUTTON.power | BUTTON.heavy), [], 420, { ...NEAR, a: { x: -300, power: 3000 } });
    const near = states.map((s) => ({ act: s.a.act, t: s.a.t, near: pictureOf(MATCH, s).shot }));
    expect(Math.max(...near.map((n) => n.near?.share ?? 0))).toBeGreaterThan(0.95);
    expect(near.filter((n) => (n.near?.share ?? 0) > 0.6).every((n) => n.act === 'ultimate' && n.t > 8)).toBe(true);
    expect(near.at(-1)!.near).toBeNull();
  });
  it('draws the reach of a blow: it touches when it meets a body, and only then', () => {
    for (const x of [-300, -450, -600, -900]) {
      const states = play(press(BUTTON.heavy), [], 30, { a: { x }, b: { x: 300 } });
      const meets = states.some((s) => {
        const [mine, blow, theirs] = [zonesOf(MATCH, s)[0]!, zonesOf(MATCH, s).find((z) => z.kind === 'blow'), zonesOf(MATCH, s).filter((z) => z.kind === 'body')[1]!];
        expect(mine.right - mine.left).toBeCloseTo(0.58);
        return blow !== undefined && blow.right >= theirs.left && blow.left <= theirs.right;
      });
      expect(meets, `${x}`).toBe(states.some((s) => s.b.act === 'hit'));
    }
  });
  it('reads a clip by its marks', () => {
    expect(secondsAt([[0, 0], [10, 1], [20, 1.5]], 5, 9)).toBe(0.5);
    expect(secondsAt([[0, 0], [10, 1], [20, 1.5]], 99, 9)).toBe(1.5);
    expect(secondsAt(null, 90, 1)).toBe(0.5);
  });
});
