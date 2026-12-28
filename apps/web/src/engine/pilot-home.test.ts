import { describe, expect, it } from 'vitest';
import { HANDS_OFF, drive, type PilotState } from './pilot';
import { HomeTrip } from './pilot-home';
import type { PilotGroundWorld } from './pilot-world';

/** A lane that no grid finds, 3 m wide between two walls, from a yard to the open country where the route goes by. */
const middle = (x: number): number => 9 * Math.sin(x / 13);
const inside = (x: number, z: number): boolean => x > 70 || Math.abs(z - middle(x)) < 0.8;
const world: PilotGroundWorld = {
  metre: 1, ceiling: 500, floor: () => 0, free: (x, _y, z) => inside(x, z), clear: (x, y, z) => y > 20 || inside(x, z), afloat: (x, y, z) => y > 20 || inside(x, z), sky: () => true, land: () => true, over: (x) => (x > 70 ? 0 : 20),
};
const start: PilotState = { x: 80, y: 0, z: 0, yaw: Math.PI, pitch: 0, roll: 0, speed: 0, climb: 0, turn: 0, down: true, way: 0 };

describe('the way home of a car', () => {
  it('out of a lane it cannot see on the map is the way it came', () => {
    let s = start;
    const trail: [number, number][] = [];
    for (let i = 0; i < 4000 && s.x > 25; i += 1) { // a careful driver goes in
      const aim = Math.atan2(middle(s.x - 6) - s.z, -6);
      const off = Math.atan2(Math.sin(aim - s.yaw), Math.cos(aim - s.yaw));
      s = drive('car', s, { ...HANDS_OFF, gas: s.speed < 5 ? 0.3 : 0, steer: Math.max(-1, Math.min(1, off * 3)) }, 1 / 30, world);
      if (i % 10 === 0) trail.push([s.x, s.z]);
    }
    expect(s.x).toBeLessThanOrEqual(25);
    const trip = new HomeTrip({ kind: 'car', at: () => ({ x: 95, y: 0, z: 10, hx: 0, hz: 1 }), world, level: 0, trail }, { ...s, yaw: s.yaw + Math.PI, speed: 0 }, 0, false);
    let arrived = false;
    let high = 0;
    for (let i = 0; i < 30 * 90 && !arrived; i += 1) {
      const step = trip.step(1 / 30, 0, false);
      high = Math.max(high, step.state.y);
      expect(world.clear(step.state.x, step.state.y, step.state.z)).toBe(true);
      ({ arrived } = step);
      s = step.state;
    }
    expect(arrived).toBe(true);
    expect(high).toBe(0); // on its wheels all the way
    expect([s.x, s.z]).toEqual([95, 10]);
  });

  it('is sought bit by bit: no picture waits for a boat with a whole sea to look at', () => {
    let asked = 0;
    const sea: PilotGroundWorld = { ...world, free: (x, _y, z) => { asked += 1; return Math.hypot(x, z) < 900; }, clear: () => true, afloat: () => true, over: () => 0 };
    const trip = new HomeTrip({ kind: 'boat', at: () => ({ x: 2000, y: 0, z: 0, hx: 0, hz: 1 }), world: sea, level: 0 }, { ...start, x: 0, speed: 8 }, 0, false);
    let [most, all, arrived] = [asked, asked, false];
    for (let i = 0; i < 30 * 200 && !arrived; i += 1) {
      asked = 0;
      ({ arrived } = trip.step(1 / 30, 0, false));
      most = Math.max(most, asked);
      all += asked;
    }
    expect(arrived).toBe(true);
    expect(all).toBeGreaterThan(15_000);
    expect(most).toBeLessThan(6000);
  });
});

describe('the way home of a flier', () => {
  /** Towers of 90 m all over, 24 m apart, and its route in the air among them. */
  const near = (v: number): number => Math.abs(v - Math.round(v / 24) * 24);
  let asked = 0;
  const ask = (yes: boolean): boolean => { asked += 1; return yes; };
  const inTower = (x: number, y: number, z: number): boolean => y < 90 && Math.hypot(near(x), near(z)) < 5;
  const free = (x: number, y: number, z: number): boolean => ask(!inTower(x, y, z));
  const towers: PilotGroundWorld = { metre: 1, ceiling: 500, floor: () => 0, free, clear: free, afloat: free, sky: () => true, land: () => true, over: (x, z) => { asked += 1; return Math.hypot(near(x), near(z)) < 8 ? 90 : 0; } };

  it.each([['heli', true], ['heli', false], ['sub', true], ['sub', false], ['jet', true]] as const)('is sought bit by bit, and touches nothing to the very end (%s, the song plays: %s)', (kind, playing) => {
    const at = (t: number) => ({ x: 300 + (kind === 'jet' ? 30 * t : 0), y: kind === 'jet' ? 140 : 40, z: 12, hx: 1, hz: 0 });
    let s: PilotState = { ...start, x: 12, y: kind === 'jet' ? 120 : 8, z: 12, down: false, speed: kind === 'jet' ? 50 : 6 };
    asked = 0;
    const trip = new HomeTrip({ kind, at, world: towers, level: 0 }, s, 0, playing);
    let [most, all, arrived, t, inside] = [asked, asked, false, 0, 0];
    for (let i = 0; i < 60 * 120 && !arrived; i += 1) {
      if (playing) t += 1 / 60;
      asked = 0;
      const step = trip.step(1 / 60, t, playing);
      most = Math.max(most, asked);
      all += asked;
      expect(Math.hypot(step.state.x - s.x, step.state.y - s.y, step.state.z - s.z), 'a leap').toBeLessThan(kind === 'jet' ? 3 : 1.5);
      ({ arrived } = step);
      s = step.state;
      if (inTower(s.x, s.y, s.z)) inside += 1;
    }
    expect(arrived).toBe(true);
    expect(inside).toBe(0);
    expect(all).toBeGreaterThan(150);
    expect(most).toBeLessThan(600);
    expect(Math.hypot(s.x - at(t).x, s.y - at(t).y, s.z - at(t).z)).toBeLessThan(1e-6);
  });

  it.each([['heli', 0.9], ['jet', 0.9], ['heli', 2.5], ['car', 0.9], ['boat', 1.5]] as const)('comes home with the song on a machine that draws a picture now and then (%s, %s s each)', (kind, each) => {
    const land = kind === 'car' || kind === 'boat';
    const at = (t: number) => ({ x: 40 + 4 * t, y: land ? 0 : 140, z: 12, hx: 1, hz: 0 });
    const world: PilotGroundWorld = land ? { ...towers, free: () => true, clear: () => true, over: () => 0 } : towers;
    const trip = new HomeTrip({ kind, at, world, level: 0 }, { ...start, x: 12, y: land ? 0 : 120, z: 60, down: land, speed: 6 }, 0, true);
    let [t, arrived, s] = [0, false, start];
    // (the frame loop never moves a vehicle by more than 0.1 s of its own at once)
    for (; t < 150 && !arrived; ) ({ arrived, state: s } = trip.step(0.1, (t += each), true, each));
    expect(arrived).toBe(true);
    expect(Math.hypot(s.x - at(t).x, s.z - at(t).z)).toBeLessThan(land ? 1 : 1e-6);
  });

  it('seeks another way when the song really jumps', () => {
    const at = (t: number) => ({ x: 30 * t, y: 140, z: 12, hx: 1, hz: 0 });
    const trip = new HomeTrip({ kind: 'jet', at, world: towers, level: 0 }, { ...start, x: 0, y: 120, z: 40, down: false, speed: 50 }, 0, true);
    let [t, s, arrived] = [0, { ...start }, false];
    for (let i = 0; i < 60; i += 1) ({ state: s } = trip.step(1 / 60, (t += 1 / 60), true));
    t += 20;
    const before = s;
    ({ state: s, arrived } = trip.step(1 / 60, t, true));
    expect(arrived).toBe(false);
    expect(Math.hypot(s.x - before.x, s.z - before.z)).toBeLessThan(3); // it flies on from where it is
  });
});
