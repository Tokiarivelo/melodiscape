/** The rules with the two fighters as they are in the gallery: chains, what breaks, the camera, the entrances. */
import { describe, expect, it } from 'vitest';
import { BUTTON } from '../../engine/duel/buttons';
import { begin, copy, step, sumOf, type FightState, type Match } from '../../engine/duel/fight';
import { hands, play, press, type Script } from '../../engine/duel/fight.fixture';
import { pictureOf } from '../../engine/duel/fight-view';
import { entrancesOf, shotOf } from '../../engine/duel/fight-camera';
import { RULES } from '../../engine/duel/rules';
import { FIGHTERS } from './gallery.fixture';

const { up, down, light, heavy, punch, kick, right } = BUTTON;
const MATCH: Match = { sheets: [FIGHTERS.water, FIGHTERS.dance], length: 60 * 180, intro: 0 };
const NEAR = { a: { x: -320 }, b: { x: 320 } };
const acts = (states: readonly FightState[], side: 'a' | 'b' = 'a'): string[] => states.map((s) => s[side].act).filter((act, i, all) => act !== all[i - 1] && act !== 'idle');
const tap = (...buttons: readonly number[]): Script => buttons.flatMap((b) => [[b, 2], [0, 8]] as const);
const played = (a: Script, b: Script = [], ticks = 200, from: Parameters<typeof play>[3] = NEAR): FightState[] => play(a, b, ticks, from, MATCH);

describe('chains of punches and kicks', () => {
  it('each button gives its blow, low, level or high by the direction', () => {
    for (const [buttons, name] of [[punch, 'punch'], [punch | up, 'punchup'], [punch | down, 'punchlow'], [kick, 'kick'], [kick | up, 'kickup'], [kick | down, 'kicklow']] as const) expect(acts(played(press(buttons)))).toContain(name);
  });
  it('they go on into one another in the order they are pressed', () => {
    expect(acts(played(tap(punch, kick, punch))).slice(0, 3)).toEqual(['punch', 'kick', 'punch2']);
    expect(acts(played(tap(punch | down, punch, punch | up))).slice(0, 3)).toEqual(['punchlow', 'punch', 'punchup']);
    const states = played(tap(punch, kick, punch));
    expect(Math.max(...states.map((s) => s.b.combo))).toBe(3);
  });
  it('none twice in a chain, so none is endless', () => {
    const states = played(Array.from({ length: 60 }, (_, i) => [i % 4 < 2 ? punch : 0, 2] as const), [], 240, { ...NEAR, b: { x: 320 } });
    expect(Math.max(...states.map((s) => s.b.combo))).toBeLessThanOrEqual(3);
  });
  it('light, held or pressed fast, is the plain string and never a blow of its own', () => {
    for (const script of [[[light, 120]], Array.from({ length: 20 }, (_, i) => [i % 2 ? 0 : light, 3] as const)] as Script[]) expect(acts(played(script)).slice(0, 3)).toEqual(['light', 'light2', 'light3']);
    expect(acts(played(press(light | heavy)))).toContain('own');
  });
});

describe('what the fight breaks', () => {
  it('a slam marks the floor where the body falls; the mark stays there, however long the fight stops', () => {
    const states = played([[right | heavy, 2], [0, 16], [up, 2], [0, 300]], [], 320);
    const last = states.at(-1)!;
    expect(last.scars.length).toBeGreaterThan(0);
    const first = states.find((s) => s.scars.length)!.scars[0]!;
    expect(last.scars[0]).toEqual(first);
    expect(Math.abs(first.x)).toBeLessThanOrEqual(RULES.stage);
    expect(pictureOf(MATCH, last).ruins![0]!.age).toBeGreaterThan(1);
  });
  it('the floor changes nothing in the fight, and remembers a bounded number of marks', () => {
    const [a, b] = [hands(8), hands(9)];
    let [one, two] = [begin(MATCH), begin(MATCH)];
    for (let i = 0; i < 6000; i++) {
      const pressed = [a(), b()] as const;
      one = step(MATCH, { ...one, a: { ...one.a, health: 1500 }, b: { ...one.b, health: 1500 } }, pressed);
      two = step(MATCH, { ...two, scars: [], walls: [0, 0], a: { ...two.a, health: 1500 }, b: { ...two.b, health: 1500 } }, pressed);
      expect([two.a, two.b]).toEqual([one.a, one.b]);
      expect(one.scars.length).toBeLessThanOrEqual(RULES.scars.most);
    }
    expect(one.scars.length).toBeGreaterThan(3);
    expect(sumOf(copy(one))).toBe(sumOf(one));
  });
  it('a dash raises dust where it began', () => {
    const states = played([[right, 2], [0, 2], [right, 2], [0, 30]], [], 30, { a: { x: -1500 }, b: { x: 1500 } });
    const dust = states.filter((s) => s.a.act === 'dash').flatMap((s) => pictureOf(MATCH, s).ruins ?? []);
    expect(dust.length).toBeGreaterThan(5);
    expect(Math.max(...dust.map((d) => d.x)) - Math.min(...dust.map((d) => d.x))).toBeLessThan(0.05);
    expect(new Set(dust.map((d) => d.seed)).size).toBe(1);
  });
});

describe('the camera', () => {
  it('never jumps while they fight, whatever they do', () => {
    const [a, b] = [hands(41), hands(43)];
    let s = begin(MATCH);
    let was = shotOf(MATCH, s);
    for (let i = 0; i < 6000; i++) {
      s = step(MATCH, s, [a(), b()]);
      const now = shotOf(MATCH, s);
      if (!s.over) {
        expect(now?.cut ?? 0).toBe(0);
        expect(Math.abs((now?.share ?? 0) - (was?.share ?? 0)), `tick ${i}`).toBeLessThan(0.35);
        expect(Math.abs(now?.round ?? 0)).toBeLessThanOrEqual(40);
      }
      for (const v of Object.values(now ?? {})) expect(Number.isFinite(v)).toBe(true);
      was = now;
    }
  });
  it('films both entrances, one after the other, then gives the fight', () => {
    const { second, whole } = entrancesOf(MATCH.sheets);
    const match = { ...MATCH, intro: whole };
    const states = play([], [], whole + 2, {}, match);
    const cuts = states.map((s) => shotOf(match, s)?.cut ?? 0).filter((cut, i, all) => cut !== all[i - 1]);
    expect(cuts.slice(0, 2)).toEqual([1, 2]);
    expect(second).toBeGreaterThan(0);
    expect(states.at(-1)!.intro).toBe(0);
    expect(shotOf(match, states[whole - 1]!)?.share ?? 0).toBeLessThan(0.05);
  });
  it('a blow pressed ends the entrances on one device, never on line', () => {
    const match = { ...MATCH, intro: 300 };
    const script: Script = [[0, 40], [punch, 2], [0, 10]];
    expect(play(script, [], 50, {}, { ...match, skips: true }).at(-1)!.intro).toBe(0);
    expect(play(script, [], 50, {}, match).at(-1)!.intro).toBeGreaterThan(200);
    expect(play([[punch, 10]], [], 12, {}, { ...match, skips: true }).at(-1)!.intro).toBeGreaterThan(200);
  });
});
