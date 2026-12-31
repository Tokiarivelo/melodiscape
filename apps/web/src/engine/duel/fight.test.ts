import { describe, expect, it } from 'vitest';
import { BUTTON } from './buttons';
import { begin, copy, step, sumOf, type Body, type FightState } from './fight';
import { hands, MATCH, mirrored, NEAR, play, press, type Script } from './fight.fixture';
import { RULES } from './rules';

const { left, right, up, down, light, heavy, power, guard, throw: grab } = BUTTON;
const NOTHING: Script = [];
const acts = (states: readonly FightState[], side: 'a' | 'b'): string[] => states.map((s) => s[side].act).filter((act, i, all) => act !== all[i - 1]);
const last = (states: readonly FightState[]): FightState => states.at(-1)!;
const numbers = (body: Body): number[] => Object.values(body).filter((v): v is number => typeof v === 'number');

describe('the fight', () => {
  it('is the same for the same buttons, in whole numbers, and leaves what it was given alone', () => {
    const run = (): FightState[] => {
      const [a, b] = [hands(7), hands(99)];
      const states = [begin(MATCH)];
      for (let i = 0; i < 4000; i++) states.push(step(MATCH, states[i]!, [a(), b()]));
      return states;
    };
    const [one, two] = [run(), run()];
    expect(sumOf(last(one))).toBe(sumOf(last(two)));
    expect(last(one)).toEqual(last(two));
    for (const s of one) for (const v of [...numbers(s.a), ...numbers(s.b), s.tick, s.stop, s.blowX, s.blowY]) if (!Number.isInteger(v)) throw new Error(`not whole: ${v}`);
    const before = one[500]!;
    const kept = copy(before);
    step(MATCH, before, [light, guard]);
    expect(before).toEqual(kept);
  });

  it('favours nobody: seen in a mirror it is the same fight', () => {
    for (const seed of [3, 17, 2024, 555]) {
      const [a, b] = [hands(seed), hands(seed + 1)];
      let one = begin(MATCH);
      let two = begin(MATCH);
      for (let i = 0; i < 2500; i++) {
        const [p, q] = [a(), b()];
        one = step(MATCH, one, [p, q]);
        two = step(MATCH, two, [mirrored(q), mirrored(p)]);
        const flip = (f: Body): Body => ({ ...f, x: -f.x || 0, vx: -f.vx || 0, face: -f.face, held: mirrored(f.held), aim: mirrored(f.aim) });
        const marks = two.scars.map((k) => ({ ...k, x: -k.x || 0 }));
        expect({ a: flip(two.b), b: flip(two.a), stop: two.stop, tick: two.tick, marks, walls: [two.walls[1], two.walls[0]] }, `seed ${seed}, tick ${i}`).toEqual({ a: { ...one.a, x: one.a.x || 0, vx: one.a.vx || 0 }, b: { ...one.b, x: one.b.x || 0, vx: one.b.vx || 0 }, stop: one.stop, tick: one.tick, marks: one.scars.map((k) => ({ ...k, x: k.x || 0 })), walls: one.walls });
      }
    }
  });

  it('keeps both on the stage, apart, and every gauge in its bounds', () => {
    for (const seed of [1, 2, 3, 4, 5, 6]) {
      const [a, b] = [hands(seed * 31), hands(seed * 77)];
      let s = begin(MATCH);
      for (let i = 0; i < 3000; i++) {
        s = step(MATCH, s, [a(), b()]);
        for (const f of [s.a, s.b]) {
          expect(Math.abs(f.x)).toBeLessThanOrEqual(RULES.stage);
          expect(f.y).toBeGreaterThanOrEqual(0);
          expect(f.health).toBeGreaterThanOrEqual(0);
          expect(f.power).toBeGreaterThanOrEqual(0);
          expect(f.power).toBeLessThanOrEqual(RULES.power.most);
          expect(f.guard).toBeLessThanOrEqual(RULES.guard.most);
        }
        if (s.a.act === 'idle' && s.b.act === 'idle' && s.stop === 0) expect(Math.abs(s.a.x - s.b.x)).toBeGreaterThanOrEqual(2 * RULES.body - 2);
      }
    }
  });
});

describe('moving', () => {
  it('walks, dashes with the direction twice, and jumps over the other one, who turns round', () => {
    const walked = last(play([[right, 20]], NOTHING, 20, { a: { x: -1500 }, b: { x: 1500 } }));
    expect(walked.a.x).toBeGreaterThan(-1500 + 18 * RULES.walk);
    expect(acts(play([[right, 2], [0, 2], [right, 2]], NOTHING, 12, { a: { x: -1500 } }), 'a')).toContain('dash');
    expect(acts(play([[left, 2], [0, 2], [left, 2]], NOTHING, 12), 'a')).toContain('backdash');
    const over = play([[up | right, 30]], NOTHING, 60, { a: { x: -260 }, b: { x: 260 } });
    expect(Math.max(...over.map((s) => s.a.y))).toBeGreaterThan(450);
    const far = last(play([[right, 1], [0, 2], [right, 8], [up | right, 4], [0, 60]], NOTHING, 70, { a: { x: -400 }, b: { x: 150 } }));
    if (far.a.x > far.b.x) expect([far.a.face, far.b.face]).toEqual([-1, 1]);
  });
  it('cannot walk through the other one, nor out of the stage', () => {
    const s = last(play([[right, 300]], NOTHING, 300));
    expect(s.b.x - s.a.x).toBeGreaterThanOrEqual(2 * RULES.body - 1);
    expect(last(play([[right, 900]], NOTHING, 900)).b.x).toBe(RULES.stage);
  });
});

describe('blows and guard', () => {
  it('a light blow hurts, holds both still, then lets go', () => {
    const states = play(press(light), NOTHING, 60, NEAR);
    expect(acts(states, 'b')).toEqual(['idle', 'hit', 'idle']);
    expect(last(states).b.health).toBeLessThan(RULES.health);
    expect(states.some((s) => s.stop > 0)).toBe(true);
    expect(last(states).b.combo).toBe(0);
  });
  it('light three times, or held, is a string that ends on the floor', () => {
    for (const script of [[[light, 2], [0, 10], [light, 2], [0, 12], [light, 2], [0, 14], [light, 2]], [[light, 120]]] as Script[]) {
      const states = play(script, NOTHING, 90, NEAR);
      expect(acts(states, 'a').slice(0, 4)).toEqual(['idle', 'light', 'light2', 'light3']);
      expect(acts(states, 'b')).toEqual(expect.arrayContaining(['hit', 'air', 'floor']));
      expect(Math.max(...states.map((s) => s.b.combo))).toBe(3);
    }
  });
  it('guard stops the blow of its height only', () => {
    const lost = (blow: number, holding: number): number => RULES.health - last(play(press(blow), [[holding, 60]], 50, NEAR)).b.health;
    expect(lost(light, guard)).toBe(0);
    expect(lost(heavy, guard)).toBe(0);
    expect(lost(heavy, right)).toBe(0); // back, away from the other one
    expect(lost(heavy, guard | down)).toBeGreaterThan(0);
    expect(lost(down | light, guard)).toBeGreaterThan(0);
    expect(lost(down | light, guard | down)).toBe(0);
    expect(lost(light, down)).toBe(0); // passes over
  });
  it('from the air a blow is guarded standing, not crouching', () => {
    const script: Script = [[up | right, 3], [0, 17], [heavy, 2]];
    const far = { a: { x: -500 }, b: { x: 400 } } as const;
    expect(acts(play(script, [[guard, 70]], 60, far), 'b')).toContain('guarded');
    expect(last(play(script, [[guard | down, 70]], 60, far)).b.health).toBeLessThan(RULES.health);
  });
  it('guard breaks when it is asked too much', () => {
    const states = play(Array.from({ length: 14 }, () => [[heavy, 2], [0, 40], [right, 1], [0, 1], [right, 12]] as const).flat(), [[guard, 900]], 860, NEAR);
    expect(acts(states, 'b')).toContain('dazed');
    expect(states.some((s) => s.b.note === 'broken')).toBe(true);
  });
  it('guard at the last moment parries: nothing is lost and the other one stands open', () => {
    const states = play(press(heavy), [[0, 12], [guard, 20]], 40, NEAR);
    expect(states.some((s) => s.b.note === 'parry')).toBe(true);
    expect(last(states).a.act).toBe('hit');
    expect(last(states).b.guard).toBe(RULES.guard.most);
    expect(acts(play(press(heavy), [[guard, 60]], 40, NEAR), 'b')).toContain('guarded');
  });
  it('a blow taken during a sign counts more', () => {
    const plain = last(play(press(light), NOTHING, 40, NEAR)).b.health;
    const states = play(press(light), press(heavy), 40, NEAR);
    expect(states.some((s) => s.b.note === 'counter')).toBe(true);
    expect(last(states).b.health).toBeLessThan(plain);
  });
  it('two blows at the same tick both count', () => {
    const s = last(play(press(light), press(light), 30, NEAR));
    expect(s.a.health).toBe(s.b.health);
    expect(s.a.health).toBeLessThan(RULES.health);
  });
  it('a button pressed a little early is not lost', () => {
    const early = play([[heavy, 2], [0, 33], [light, 2], [0, 20]], NOTHING, 60, { a: { x: -1500 } });
    expect(acts(early, 'a')).toEqual(expect.arrayContaining(['heavy', 'light']));
  });
});

describe('throw, escape, powers', () => {
  it('a throw goes through guard, not through somebody who crouches, and is broken in time', () => {
    const through = play(press(grab), [[guard, 100]], 110, NEAR);
    expect(acts(through, 'b')).toEqual(expect.arrayContaining(['thrown', 'air', 'floor']));
    expect(last(through).b.health).toBeLessThan(RULES.health);
    expect(acts(play(press(grab), [[down | guard, 100]], 60, NEAR), 'b')).not.toContain('thrown');
    const broken = play(press(grab), [[0, 16], [grab, 2], [0, 60]], 80, NEAR);
    expect(broken.some((s) => s.b.note === 'untied')).toBe(true);
    expect(last(broken).b.health).toBe(RULES.health);
    expect(acts(play(press(light | guard), NOTHING, 30, NEAR), 'b')).toContain('thrown');
  });
  it('both throw: both let go', () => {
    const s = last(play(press(grab), press(grab), 40, NEAR));
    expect([s.a.health, s.b.health]).toEqual([RULES.health, RULES.health]);
  });
  it('escapes a combo once, then the charge comes back slowly', () => {
    const states = play([[light, 60]], [[0, 14], [guard, 2], [0, 80]], 50, NEAR);
    const gone = states.findIndex((s) => s.b.act === 'escape');
    expect(gone).toBeGreaterThan(0);
    expect(states[gone]!.b.x).toBeLessThan(states[gone]!.a.x);
    expect(states[gone]!.b.escape).toBeLessThan(5);
    expect(acts(play([[light, 60]], [[0, 14], [guard, 2], [0, 80]], 50, { ...NEAR, b: { x: 300, escape: 0 } }), 'b')).not.toContain('escape');
  });
  it('a power costs a bar and does nothing without it', () => {
    expect(acts(play(press(power), NOTHING, 20, NEAR), 'a')).not.toContain('power1');
    const states = play(press(power), NOTHING, 120, { ...NEAR, a: { x: -300, power: 1200 } });
    expect(acts(states, 'a')).toContain('power1');
    expect(states[2]!.a.power).toBeLessThan(300);
    expect(acts(play(press(power | down), NOTHING, 20, { a: { power: 1000 } }), 'a')).toContain('power2');
  });
  it('the ultimate opens with one blow: it lands and the whole move follows, guarded it is lost', () => {
    const full = { ...NEAR, a: { x: -300, power: 3000 } };
    for (const script of [press(power | heavy), [[power, 2], [power | heavy, 2]], [[heavy, 2], [power, 2]]] as Script[]) {
      const states = play(script, NOTHING, 420, full);
      expect(acts(states, 'a')).toContain('ultimate');
      expect(RULES.health - last(states).b.health).toBeGreaterThan(300);
    }
    const guarded = play(press(power | heavy), [[guard, 400]], 200, full);
    expect(acts(guarded, 'a')).not.toContain('ultimate');
    expect(last(guarded).a.power).toBeLessThan(1000);
  });
  it('awakens once, when health is low', () => {
    const weak = { ...NEAR, a: { x: -300, health: 300 } };
    const script: Script = [[guard, 2], [guard | power, 2], [0, 60], [guard, 2], [guard | power, 2]];
    const states = play(script, NOTHING, 120, weak);
    expect(acts(states, 'a').filter((x) => x === 'burst')).toHaveLength(1);
    expect(acts(states, 'b')).toContain('air');
    expect(acts(play(script, NOTHING, 30, NEAR), 'a')).not.toContain('burst');
  });
});

describe('how it ends', () => {
  it('a knock-out wins at once, and the winner shows it', () => {
    const states = play(press(heavy), NOTHING, 200, { ...NEAR, b: { x: 300, health: 40 } });
    expect(last(states).over).toBe(1);
    expect(acts(states, 'a').at(-1)).toBe('victory');
    expect(last(states).b.act).toBe('defeat');
  });
  it('at the end of the song whoever has more health left wins; the same is a draw', () => {
    const short = { ...MATCH, length: 30 };
    expect(last(play([], [], 40, { b: { health: 900 } }, short)).over).toBe(1);
    expect(last(play([], [], 40, {}, short)).over).toBe(3);
    expect(last(play([], [], 40, {}, short)).tick).toBe(30);
  });
  it('every combo ends: whatever is pressed, nobody is held for ever', () => {
    for (let seed = 1; seed <= 24; seed++) {
      const a = hands(seed * 1237);
      let s = begin(MATCH);
      let held = 0;
      for (let i = 0; i < 2400 && !s.over; i++) {
        s = step(MATCH, { ...s, b: { ...s.b, health: RULES.health } }, [a(), 0]);
        held = ['hit', 'air', 'stuck', 'dazed'].includes(s.b.act) ? held + (s.stop ? 0 : 1) : 0;
        expect(held).toBeLessThan(420);
        expect(s.b.combo).toBeLessThan(24);
      }
    }
  });
});
