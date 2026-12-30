import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { hands, MATCH } from '@/engine/duel/fight.fixture';
import { ROOM } from '../../consts/room.consts';
import { NetDriver } from './net-driver';
import { DEAL, world, type World } from './room.fixture';
import type { Room } from './room';

let w: World;
beforeEach(() => void vi.useFakeTimers());
afterEach(() => {
  w.close();
  vi.useRealTimers();
});
const pass = (ms: number): void => void vi.advanceTimersByTime(ms);
const START = { length: MATCH.length, intro: 0, sum: 77 };
const both = (work: (room: Room, side: 0 | 1) => void): void => w.rooms.forEach((room, i) => work(room, i as 0 | 1));
const seen = (): [ReturnType<Room['seen']>, ReturnType<Room['seen']>] => [w.rooms[0].seen(), w.rooms[1].seen()];
const meet = (options?: Parameters<typeof world>[0]): void => {
  w = world(options);
  pass(1_500);
  expect(seen().map((s) => s.other)).toEqual(['here', 'here']);
};
/** Both make their side of the match and play for so long, 60 ticks a second. */
const fight = (length = MATCH.length): [NetDriver, NetDriver] => {
  both((room) => room.ready({ ...START, length }));
  pass(200);
  const { n } = seen()[0].start!;
  return w.rooms.map((room, side) => {
    const press = hands(side + 3);
    const driver = new NetDriver({ ...MATCH, length }, side as 0 | 1, press, (packet) => room.send(n, packet));
    room.play(driver);
    return driver;
  }) as [NetDriver, NetDriver];
};
const run = (drivers: readonly NetDriver[], seconds: number, playing = [true, true]): void => {
  for (let i = 0; i < seconds * 60; i++) {
    drivers.forEach((driver, side) => playing[side] && driver.tick());
    pass(1000 / 60);
  }
};

describe('two in a room', () => {
  it('find each other, tell what they chose, and know how good their line is', () => {
    meet({ late: 40 });
    pass(3_000);
    const [a, b] = seen();
    expect(a).toMatchObject({ line: 'open', mine: 'ondin', theirs: 'feo', deal: DEAL, versions: false });
    expect(b).toMatchObject({ line: 'open', mine: 'feo', theirs: 'ondin', deal: DEAL });
    for (const { trip } of [a, b]) expect(Math.abs(trip! - 92)).toBeLessThan(18);
    expect(w.calls.filter((c) => c === '0 offer').length).toBeLessThanOrEqual(2);
  });

  it('start when both want the same match, and not before', () => {
    meet();
    w.rooms[1].ready(START);
    pass(200);
    expect(seen()[0].ready).toEqual({ mine: false, theirs: true });
    w.rooms[0].choose({ deal: { place: 'feo', music: 'demo' } });
    pass(200);
    expect(seen()[1]).toMatchObject({ deal: { music: 'demo' }, ready: { mine: false, theirs: false } });
    w.rooms[0].ready(START);
    pass(200);
    expect(seen()[0].start).toBeNull();
    w.rooms[1].ready({ ...START, length: 5 });
    pass(200);
    for (const s of seen()) expect(s).toMatchObject({ playing: true, start: { n: 1, length: MATCH.length } });
  });

  it('only the one who made the room chooses the place and the song', () => {
    meet();
    w.rooms[1].choose({ deal: { place: null, music: 'none' }, fighter: 'ondin' });
    pass(200);
    expect(seen()[0]).toMatchObject({ deal: DEAL, theirs: 'ondin' });
  });

  it('stop at once when the files of their fighters are not the same', () => {
    meet();
    w.rooms[0].ready(START);
    w.rooms[1].ready({ ...START, sum: 78 });
    pass(200);
    for (const s of seen()) expect(s).toMatchObject({ playing: false, verdict: 'versions' });
  });
});

describe('a fight on a line', () => {
  it('of 100 ms that loses 2 of 100 is the same for both to its end, which is shown only when it is sure', () => {
    meet({ late: 50, lost: 2 });
    const drivers = fight(60 * 30);
    let early = 0;
    for (let i = 0; i < 40 * 60; i++) {
      run(drivers, 1 / 60);
      if (drivers[0].state.over && drivers[1].state.over && drivers[0].state.over !== drivers[1].state.over) early++;
    }
    expect(early).toBe(0);
    expect(drivers[0].state.over).toBeGreaterThan(0);
    expect([drivers[0].state.over, drivers[0].state.a.health, drivers[0].state.b.health]).toEqual([drivers[1].state.over, drivers[1].state.a.health, drivers[1].state.b.health]);
    for (const driver of drivers) {
      expect(driver.apart).toBe(false);
      expect(driver.totals.ticks).toBeGreaterThan(38 * 60);
    }
    for (const s of seen()) expect(s).toMatchObject({ playing: true, silent: 0, verdict: null });
    both((room) => room.finish());
    w.rooms[1].leave();
    pass(200);
    expect(seen()[0].verdict).toBeNull();
  });

  it('goes on when the way is cut for a few seconds', () => {
    meet();
    const drivers = fight();
    run(drivers, 3);
    w.cut = true;
    run(drivers, 5);
    expect(seen()[0].silent).toBeGreaterThanOrEqual(3);
    const { tick } = drivers[0].state;
    w.cut = false;
    run(drivers, 9);
    for (const s of seen()) expect(s).toMatchObject({ other: 'here', playing: true, silent: 0, verdict: null });
    expect(drivers[0].state.tick).toBeGreaterThan(tick + 60);
    run(drivers, 5);
    expect(drivers.map((d) => d.apart)).toEqual([false, false]);
  });

  it('is won after ten seconds by the one who stayed; the one who lost its own line is not told that it won', () => {
    meet();
    const drivers = fight();
    run(drivers, 2);
    w.off[1] = true;
    run(drivers, 8);
    expect(seen()[0]).toMatchObject({ playing: true, silent: 7 });
    run(drivers, 4);
    expect(seen().map((s) => s.verdict)).toEqual(['they-left', 'cut']);
  });

  it('waits for a page that sleeps, and does not count its own sleep', () => {
    meet();
    const drivers = fight();
    run(drivers, 2);
    w.hidden[1] = true;
    run(drivers, 6, [true, false]);
    expect(seen().map((s) => s.silent)).toEqual([5, 0]);
    w.hidden[1] = false;
    run(drivers, 2);
    for (const s of seen()) expect(s).toMatchObject({ playing: true, silent: 0 });
    w.hidden[1] = true;
    run(drivers, 12, [true, false]);
    expect(seen().map((s) => s.verdict)).toEqual(['they-left', 'we-left']);
  });

  it('is left by a word, or by loading the page again; then both can start another', () => {
    meet();
    let drivers = fight();
    run(drivers, 2);
    w.rooms[0].giveUp();
    pass(200);
    expect(seen().map((s) => s.verdict)).toEqual(['we-left', 'they-left']);
    drivers = fight();
    expect(seen()[1].start?.n).toBe(2);
    run(drivers, 2);
    const back = w.again(1);
    pass(9_000);
    expect(seen()[0]).toMatchObject({ playing: false, verdict: 'they-left', other: 'here', theirs: 'feo' });
    expect(back.seen()).toMatchObject({ playing: false, deal: DEAL, theirs: 'ondin' });
    run(fight(), 1);
    for (const s of seen()) expect(s).toMatchObject({ playing: true, start: { n: 3 } });
  });

  it('given up while the way is cut is told when it is back', () => {
    meet();
    const drivers = fight();
    run(drivers, 2);
    w.cut = true;
    run(drivers, 1);
    w.rooms[1].giveUp();
    run(drivers, 3, [true, false]);
    expect(seen()[0]).toMatchObject({ playing: true, other: 'finding' });
    w.cut = false;
    run(drivers, 5, [true, false]);
    expect(seen().map((s) => s.verdict)).toEqual(['they-left', 'we-left']);
  });

  it('counts for nobody when both no longer see the same', () => {
    meet();
    const drivers = fight();
    run(drivers, 1);
    w.rooms[1].play({ apart: true, hear: () => true, back: () => 0, totals: { ticks: 0, seen: 0, waits: 0 } });
    pass(ROOM.beat + 100);
    expect(seen().map((s) => s.verdict)).toEqual(['apart', 'apart']);
  });

  it('is over at once when the other one closes the room', () => {
    meet();
    fight();
    w.rooms[0].leave();
    pass(100);
    expect(seen()[1].verdict).toBe('they-left');
  });
});

it.each([0, 1] as const)('side %i takes another relay, and the way is made again', async (side) => {
  meet();
  await vi.advanceTimersByTimeAsync(10);
  expect(seen()[side].path).toBe('direct');
  w.rooms[side].relay('cloudflare');
  expect(seen()[side]).toMatchObject({ through: 'cloudflare', path: null, trip: null });
  await vi.advanceTimersByTimeAsync(6_000);
  expect(w.through[side].at(-1)).toBe('cloudflare');
  for (const s of seen()) expect(s).toMatchObject({ other: 'here', path: 'relay' });
  fight();
  w.rooms[side].relay('own');
  expect(seen()[side]).toMatchObject({ playing: true, through: 'cloudflare' });
});

it('says that no way is found', () => {
  w = world();
  w.cut = true;
  pass(ROOM.stuck - 1_000);
  expect(seen()[0].other).toBe('finding');
  pass(3_000);
  expect(seen().map((s) => s.other)).toEqual(['stuck', 'stuck']);
  w.cut = false;
  pass(ROOM.offer + 1_000);
  expect(seen()[1].other).toBe('here');
});
