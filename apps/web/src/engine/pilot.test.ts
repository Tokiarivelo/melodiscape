import { describe, expect, it } from 'vitest';
import { drive, HANDS_OFF, PILOTS, type PilotInput, type PilotState, type PilotWorld } from './pilot';
import type { CabinKind } from './ride-seats';

const open: PilotWorld = { metre: 1, floor: () => 0, ceiling: 500, free: () => true };
const at = (more: Partial<PilotState> = {}): PilotState => ({ x: 0, y: 100, z: 0, yaw: 0, pitch: 0, roll: 0, speed: 0, climb: 0, turn: 0, down: false, way: 0, ...more });
const road = (more: Partial<PilotState> = {}): PilotState => at({ y: 0, down: true, ...more });
const go = (kind: CabinKind, s: PilotState, hands: Partial<PilotInput>, seconds: number, world = open): PilotState => {
  let now = s;
  for (let i = 0; i < seconds * 60; i += 1) now = drive(kind, now, { ...HANDS_OFF, ...hands }, 1 / 60, world);
  return now;
};

describe('driving', () => {
  it('a car gains speed, turns only when it rolls, brakes, then goes backward, and coasts to a stop', () => {
    expect(go('car', road(), { steer: 1 }, 2).yaw).toBeCloseTo(0, 6);
    const fast = go('car', road(), { gas: 1 }, 5);
    expect(fast.speed).toBeCloseTo(PILOTS.car.top, 1);
    expect(fast.x).toBeGreaterThan(50);
    expect(go('car', fast, { gas: 1, steer: 1 }, 1).yaw).toBeGreaterThan(0.3); // to the right: from +x toward +z
    expect(go('car', fast, { gas: -1 }, 5).speed).toBeLessThan(-3);
    expect(go('car', fast, {}, 8).speed).toBe(0);
    expect(go('car', fast, { brake: true }, 1).speed).toBeLessThan(1);
    const back = go('car', road(), { gas: -1, steer: 1 }, 2); // backward the wheels turn it the other way
    expect(back.yaw).toBeLessThan(0);
  });

  it('a plane left alone flies level at its cruising speed, banks in a turn, and lands without falling', () => {
    const level = go('plane', at({ speed: 20 }), {}, 6);
    expect(level.speed).toBeCloseTo(PILOTS.plane.cruise!, 1);
    expect(level.y).toBeCloseTo(100, 3);
    const turn = go('plane', level, { steer: 1 }, 3);
    expect(turn.roll).toBeGreaterThan(0.4);
    expect(turn.yaw).toBeGreaterThan(1);
    const slow = go('plane', level, { gas: -1 }, 10);
    expect(slow.speed).toBeGreaterThan(PILOTS.plane.cruise! * 0.6);
    const down = go('plane', level, { lift: -1, gas: -1 }, 25);
    expect(down).toMatchObject({ down: true, climb: 0 });
    const parked = go('plane', down, { gas: -1 }, 12);
    expect(parked.speed).toBeCloseTo(-PILOTS.plane.back, 6); // on its wheels it rolls back, out of a corner
    expect(go('plane', parked, { lift: 1 }, 3).y).toBe(0); // no wind under the wings yet
    expect(go('plane', parked, { gas: 1, lift: 1 }, 9).y).toBeGreaterThan(10); // and off again
  });

  it('a helicopter hovers when nothing is held, climbs, sinks to the ground and never under it', () => {
    const still = go('heli', go('heli', at(), { gas: 1 }, 3), {}, 6);
    expect(still.speed).toBe(0);
    expect(still.y).toBeCloseTo(100, 3);
    expect(go('heli', still, { lift: 1 }, 2).y).toBeGreaterThan(112);
    expect(go('heli', still, { lift: -1 }, 20)).toMatchObject({ y: 0, down: true });
    expect(go('heli', still, { lift: 1 }, 60).y).toBe(500);
  });

  it('keeps the way of a ship whose pilot walks about, and lets it run out without anybody', () => {
    const under = go('airship', at(), { gas: 1 }, 8);
    expect(go('airship', under, { hold: true }, 10).speed).toBeCloseTo(under.speed, 6);
    expect(go('airship', under, {}, 12).speed).toBe(0);
  });

  it('is stopped by a wall ahead and slides along one it meets at an angle', () => {
    const wall = (x: number): PilotWorld => ({ ...open, free: (px) => px < x });
    const hit = go('car', road(), { gas: 1 }, 6, wall(30));
    expect(hit.x).toBeLessThan(30);
    expect(hit.speed).toBeLessThan(4);
    const along = go('car', road({ yaw: 1 }), { gas: 1 }, 3, wall(5));
    expect(along.x).toBeLessThan(5);
    expect(along.z).toBeGreaterThan(15);
  });

  it('comes out of a house that lands on it', () => {
    const inside: PilotWorld = { ...open, free: (x) => x > 20 };
    expect(go('car', road(), { gas: 1 }, 5, inside).x).toBeGreaterThan(20);
  });

  it('a train runs its timetable faster, backward, and stops behind the next one', () => {
    const line: PilotWorld = { ...open, rail: { moving: () => true, free: (way) => way < 60 } };
    expect(go('train', at({ way: 10, speed: 1 }), { gas: 1 }, 5, line).way).toBeGreaterThan(16);
    expect(go('train', at({ way: 10, speed: 1 }), { gas: -1 }, 8, line).way).toBeLessThan(10);
    const queue = go('train', at({ way: 50, speed: 1 }), { gas: 1 }, 20, line);
    expect(queue.way).toBeLessThan(60);
    expect(go('train', at({ way: 10, speed: 1 }), {}, 6, line).speed).toBe(0);
  });

  it('is the same drive whatever the rate of the pictures, and ignores a long pause', () => {
    let slow = road();
    for (let i = 0; i < 90; i += 1) slow = drive('car', slow, { ...HANDS_OFF, gas: 1, steer: 0.3 }, 1 / 30, open);
    const quick = go('car', road(), { gas: 1, steer: 0.3 }, 3);
    expect(Math.hypot(slow.x - quick.x, slow.z - quick.z)).toBeLessThan(1.5);
    expect(drive('car', road({ speed: 20 }), HANDS_OFF, 60, open).x).toBeLessThan(2.1);
    expect(drive('car', road({ speed: 20 }), HANDS_OFF, Number.NaN, open).x).toBe(0);
  });
});
