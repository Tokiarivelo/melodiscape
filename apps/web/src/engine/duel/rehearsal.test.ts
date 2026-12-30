import { describe, expect, it } from 'vitest';
import { rehearsalAt, rehearse, stopOf } from './rehearsal';
import type { DuelMove, FighterFacts } from './types';

const move = (name: string, kind: DuelMove['kind'], seconds: number, more: Partial<DuelMove> = {}): DuelMove => ({ name, kind, seconds, foe: { azimuth: 0, distance: 1.1 }, blows: [], reactions: [], ...more });
const fighter = (azimuth = 0): FighterFacts => ({
  moves: [
    move('idle', 'idle', 2),
    move('entrance', 'entrance', 3),
    move('combo', 'attack', 2, { foe: { azimuth, distance: 0.7 }, blows: [{ t: 0.5, power: 0.5 }, { t: 1, power: 1 }], reactions: [{ t: 0.5, move: 'hit', push: 0.05 }, { t: 1, move: 'down', push: 0.35 }] }),
    move('hit', 'hit', 1),
    move('down', 'down', 2.5),
    move('victory', 'victory', 3),
  ],
});
const r = rehearse([fighter(18), fighter()]);
const at = (t: number) => rehearsalAt(r, t);
/** The first blow begins after the entrance and a rest. */
const FIRST = 3.7;

describe('the rehearsal of a duel', () => {
  it('is the same at the same time, whatever was asked before, and begins again after its end', () => {
    const once = JSON.stringify(at(5.23));
    at(1);
    at(20);
    expect(JSON.stringify(at(5.23))).toBe(once);
    const [again, first] = [at(r.seconds + 2).fighters[0], at(2).fighters[0]];
    expect(again.move).toBe(first.move);
    expect(again.t).toBeCloseTo(first.t, 9);
  });

  it('brings both in together, looking at us, then face to face', () => {
    const [a, b] = at(1).fighters;
    expect([a.move, b.move, a.t, b.t]).toEqual(['entrance', 'entrance', 1, 1]);
    expect([a.turn, b.turn]).toEqual([28, -28]);
    const guard = at(3.6).fighters;
    expect(guard.map((f) => [f.move, f.turn])).toEqual([['idle', 74], ['idle', -74]]);
    expect(guard[0].x).toBeLessThan(0);
    expect(guard[1].x).toBeGreaterThan(0);
  });

  it('puts the other one where the move strikes', () => {
    const [a, b] = at(FIRST + 0.45).fighters;
    expect(a).toMatchObject({ move: 'combo', turn: 72, from: null, mix: 1 });
    expect(b.x - a.x).toBeCloseTo(0.7, 5);
  });

  it('holds the one who strikes on the blow, while the other one is struck and goes back', () => {
    const blow = FIRST + 0.5;
    const held = stopOf(0.5);
    expect(at(blow + 0.01).fighters[0].t).toBeCloseTo(0.5, 5);
    expect(at(blow + held).fighters[0].t).toBeCloseTo(0.5, 5);
    expect(at(blow + held + 0.1).fighters[0].t).toBeCloseTo(0.6, 5);
    expect(at(blow + 0.05).fighters[1]).toMatchObject({ move: 'hit', from: { move: 'idle' } });
    const second = FIRST + 1 + held;
    expect(at(second + 0.05).fighters[1].move).toBe('down');
    expect(at(second + 0.12).fighters[1].x).toBeCloseTo(0.35 + 0.35, 5);
    expect(at(second + 0.01).shake).not.toEqual({ x: 0, y: 0 });
    expect(at(second - 0.05).shake.x).toBeLessThan(0.02);
  });

  it('never jumps: neither places nor turns, nor a move without a mix', () => {
    const step = 1 / 120;
    let last = at(0);
    for (let t = step; t < r.seconds - step; t += step) {
      const next = at(t);
      next.fighters.forEach((f, i) => {
        const was = last.fighters[i]!;
        expect(Math.abs(f.x - was.x)).toBeLessThan(0.05);
        expect(Math.abs(f.turn - was.turn)).toBeLessThan(8);
        if (f.move !== was.move) expect(f.from).toMatchObject({ move: was.move });
        expect(f.t).toBeLessThanOrEqual(3);
      });
      last = next;
    }
  });

  it('goes on with a fighter that lacks moves', () => {
    const poor = rehearse([{ moves: [] }, fighter()]);
    expect(rehearsalAt(poor, 4).fighters[0].move).toBe('idle');
    expect(rehearsalAt(rehearse([{ moves: [] }, { moves: [] }]), 3).fighters).toHaveLength(2);
  });
});
