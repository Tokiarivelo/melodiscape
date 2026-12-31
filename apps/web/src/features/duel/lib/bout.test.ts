import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { BUTTON } from '@/engine/duel/buttons';
import { FACTS } from '@/engine/duel/fight.fixture';
import { RULES } from '@/engine/duel/rules';
import { sheetOf } from '@/engine/duel/sheet';
import { localBout, type Bout, type BoutAsked } from './bout';
import { DUMMY, toldOf } from './dummies';
import { frameOf } from './frame';
import { SongClock } from './song-clock';
import { Listener } from './sounds';

let now = 0;
beforeEach(() => {
  now = 0;
  vi.spyOn(performance, 'now').mockImplementation(() => now);
});
afterEach(() => vi.restoreAllMocks());
const asked = (more: Partial<BoutAsked> = {}): BoutAsked => ({ facts: [FACTS, FACTS], mode: 'computer', level: 'hard', dummy: () => 'stand', song: null, audio: null, muted: false, entrances: false, onPause: () => {}, ...more });
const run = (bout: Bout, seconds: number): void => {
  for (let i = 0; i < seconds * 60; i++) {
    now += 1000 / 60;
    bout.arena.now();
  }
};

describe('a bout', () => {
  it('against the computer goes to its end, tells the screen, and is seen again the same', () => {
    const bout = localBout(asked());
    const told = vi.fn();
    bout.arena.subscribe(told);
    run(bout, 150);
    const end = bout.arena.hud();
    expect(end).toMatchObject({ over: 2, ended: true });
    expect(told.mock.calls.length).toBeLessThan(150 * 60 * 0.5);
    const again = localBout(asked({ again: bout.kept() }));
    run(again, 150);
    expect(again.arena.hud().sides).toEqual(end.sides);
  });
  it('goes to its end alone when two computers play it', () => {
    const bout = localBout(asked({ mode: 'watch' }));
    run(bout, 150);
    const { over, sides } = bout.arena.hud();
    expect(over).toBeGreaterThan(0);
    expect(Math.max(...sides.map((s) => s.health))).toBeLessThan(100);
  });
  it('stands still during a pause', () => {
    const bout = localBout(asked());
    run(bout, 1);
    const { tick } = bout.arena.driver.state;
    bout.arena.paused = true;
    run(bout, 5);
    bout.arena.paused = false;
    run(bout, 1);
    expect(bout.arena.driver.state.tick - tick).toBeLessThan(62);
  });
  it('lasts as long as its song', () => {
    const song = { duration: 90 } as AudioBuffer;
    expect(localBout(asked({ song })).arena.match.length).toBe(90 * 60);
    expect(localBout(asked({ song, entrances: true })).arena.match).toMatchObject({ intro: 346, length: 90 * 60 - 346 });
  });
  it('training gives everything back, and tells a blow by its ticks', () => {
    const bout = localBout(asked({ mode: 'training', dummy: () => 'stand' }));
    run(bout, 0.2);
    expect(bout.arena.driver.state.a.power).toBe(RULES.power.most);
    const sheet = sheetOf(FACTS);
    expect(toldOf(sheet, 'heavy')).toMatchObject({ sign: 15, hurts: 4, rest: 22, touched: -4, guarded: -10 });
    expect(toldOf(sheet, 'sweep')?.touched).toBeNull();
    const low = { ...bout.arena.driver.state, a: { ...bout.arena.driver.state.a, act: 'low' as const } };
    expect(DUMMY.guard(bout.arena.match, low)).toBe(BUTTON.guard | BUTTON.down);
  });
});

describe('round the bout', () => {
  it('the clock of the song is smooth, and never far from what is heard', () => {
    let page = 0;
    const sound = { currentTime: 0 };
    const clock = new SongClock(sound, () => page);
    const steps: number[] = [];
    let last = clock.now();
    for (let i = 1; i < 600; i++) {
      page = i / 60;
      sound.currentTime = 5 + Math.floor(page / 0.02) * 0.02;
      const t = clock.now();
      if (i > 5) steps.push(t - last);
      expect(Math.abs(t - sound.currentTime)).toBeLessThan(0.04);
      last = t;
    }
    expect(Math.max(...steps)).toBeLessThan(0.0185);
    expect(Math.min(...steps)).toBeGreaterThan(0.015);
  });
  it('a sound that stands still does not stop the time', () => {
    let page = 0;
    const sound = { currentTime: 3 };
    const clock = new SongClock(sound, () => page);
    const from = clock.now();
    for (let i = 1; i <= 120; i++) {
      page = i / 60;
      clock.now();
    }
    expect(clock.now() - from).toBeGreaterThan(1.7);
    sound.currentTime = 3.02;
    expect(clock.now()).toBeCloseTo(3.02);
  });
  it('a blow is heard once, even when its tick is played again', () => {
    const bout = localBout(asked());
    const state = { ...bout.arena.driver.state, tick: 100, blow: 'struck' as const, blowAge: 0, blowPower: 600 };
    const listener = new Listener();
    expect(listener.hear(state)).toEqual([{ name: 'struck', power: 0.6 }]);
    expect(listener.hear(state)).toEqual([]);
    expect(listener.hear({ ...state, tick: 160 })).toHaveLength(1);
  });
  it('keeps room for the thumbs, less than half of the page', () => {
    for (const [w, h] of [[390, 844], [375, 667], [844, 390], [768, 1024]] as const) {
      const { left, right, top, bottom } = frameOf('fight', true, w, h);
      expect(w - left - right).toBeGreaterThan(0.5 * w);
      expect(h - top - bottom).toBeGreaterThan(0.45 * h);
    }
  });
});
