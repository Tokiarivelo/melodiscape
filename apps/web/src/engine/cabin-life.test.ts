import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ALT_TURN, cabinLife, dialShare, headTurn, LIVING_FILES, needleAngle, seatOfEye, type CabinDial, type Flight } from './cabin-life';
import { CRAFT_CABINS, FLYER_KINDS, RIDE_EYES, type CabinKind } from './ride-seats';

/** The files one sits in, with the eye of the traveller in their own frame. */
const CABINS: readonly (readonly [string, CabinKind])[] = [
  ...Object.entries(CRAFT_CABINS).flatMap(([file, c]) => ((FLYER_KINDS as readonly string[]).includes(c.cabin) ? [[file, c.cabin] as const] : [])),
  ['ride_heli', 'heli'],
  ['ride_plane', 'plane'],
];
const level: Flight = { speed: 0.5, bend: 0, alt: 40, climb: 0, hx: 1, hz: 0 };
const dot = (a: readonly number[], b: readonly number[]): number => a.reduce((n, v, i) => n + v * b[i]!, 0);
const dial = (shows: CabinDial['shows'], from = -128, to = 128): CabinDial => ({ at: [0, 0, 0], right: [0, 0, 1], up: [0, 1, 0], r: 0.05, from, to, shows, rest: 0.5 });

describe('people aboard', () => {
  it('every aircraft with a pilot has somebody in the seat of the traveller, and somebody else', () => {
    for (const [file, kind] of CABINS) {
      const { seats } = cabinLife(file);
      expect(seats.length, file).toBeGreaterThan(1);
      expect(seatOfEye(seats, RIDE_EYES[kind]), file).toBeGreaterThanOrEqual(0);
    }
  });

  it('nobody else is in the face of the traveller, and no two people share a place', () => {
    for (const [file, kind] of CABINS) {
      const { seats } = cabinLife(file);
      const eye = RIDE_EYES[kind];
      const own = seatOfEye(seats, eye);
      seats.forEach((a, i) => {
        if (i !== own) expect(Math.hypot(a.at[0] - eye[0], a.at[2] - eye[2]), `${file} ${a.who}`).toBeGreaterThan(0.45);
        seats.slice(i + 1).forEach((b) => expect(Math.hypot(...a.at.map((v, k) => v - b.at[k]!)), `${file} ${a.who} ${b.who}`).toBeGreaterThan(0.4));
      });
    }
  });

  it('each person has a file with a neck, and fits the array of heads', () => {
    for (const file of LIVING_FILES) {
      const { seats } = cabinLife(file);
      expect(seats.length).toBeLessThanOrEqual(24);
      for (const seat of seats) {
        expect(existsSync(join(process.cwd(), 'public/models', `${seat.who}.glb`)), seat.who).toBe(true);
        expect(cabinLife(seat.who).neck, seat.who).not.toBeNull();
        expect(dot(seat.forward, seat.up)).toBeCloseTo(0, 2);
      }
    }
  });

  it('a head turns slowly, never beyond what a neck allows, and is pure in the time', () => {
    for (let i = 0; i < 6; i += 1) {
      for (let t = 0; t < 60; t += 0.05) {
        const a = headTurn({ look: 30 }, t, i);
        expect(Math.abs(a)).toBeLessThanOrEqual((70 * Math.PI) / 180 + 1e-9);
        expect(Math.abs(headTurn({ look: 30 }, t + 0.05, i) - a)).toBeLessThan(0.3);
        expect(headTurn({ look: 30 }, t, i)).toBe(a);
      }
    }
  });
});

describe('needles', () => {
  it('dials stand square, with a size, and every needle stays on its scale', () => {
    for (const file of LIVING_FILES) {
      cabinLife(file).dials.forEach((d, i) => {
        expect(dot(d.right, d.up), file).toBeCloseTo(0, 2);
        expect(Math.hypot(...d.right)).toBeCloseTo(1, 2);
        expect(d.r).toBeGreaterThan(0);
        if (d.shows === 'alt' || d.shows === 'heading') return;
        for (const flight of [level, { ...level, speed: 1, bend: 3, climb: 40 }, { ...level, speed: 0, bend: -3, climb: -40 }]) {
          for (const t of [0, 7.3, 91]) {
            const share = dialShare(d, flight, t, i);
            expect(share).toBeGreaterThanOrEqual(0);
            expect(share).toBeLessThanOrEqual(1);
          }
        }
      });
    }
  });

  it('they follow the craft: faster, higher, climbing, turning right all go clockwise', () => {
    const turn = (d: CabinDial, change: Partial<Flight>): number => needleAngle(d, { ...level, ...change }, 5, 0) - needleAngle(d, level, 5, 0);
    expect(turn(dial('speed'), { speed: 0.9 })).toBeGreaterThan(0.5);
    expect(turn(dial('climb'), { climb: 2 })).toBeGreaterThan(0.3);
    expect(turn(dial('turn'), { bend: 0.2 })).toBeGreaterThan(0.3);
    expect(turn(dial('alt', 0, 360), { alt: 40 + ALT_TURN / 4 })).toBeCloseTo(Math.PI / 2, 9);
  });

  it('the compass reads north at the top and east on the right', () => {
    const read = (hx: number, hz: number): number => needleAngle(dial('heading', 0, 360), { ...level, hx, hz }, 0, 0);
    expect(read(0, -1)).toBeCloseTo(0, 9);
    expect(read(1, 0)).toBeCloseTo(Math.PI / 2, 9);
  });
});
