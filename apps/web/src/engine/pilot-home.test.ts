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
