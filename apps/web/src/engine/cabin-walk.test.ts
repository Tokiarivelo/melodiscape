import { describe, expect, it } from 'vitest';
import { DECK_CELL, deckOf, getUp, LEAN_REACH, leanOn, standAt, walkOn } from './cabin-walk';
import { RIDE_EYES, type CabinKind, type SeatVec } from './ride-seats';

const KINDS = Object.keys(RIDE_EYES) as CabinKind[];
const DECKS = KINDS.filter((k) => deckOf(k));

describe('walking in a cabin', () => {
  it('one can stand up in everything that has the room, and stays seated in the small ones', () => {
    expect(DECKS).toEqual(expect.arrayContaining(['train', 'boat', 'sub', 'bathy', 'zeppelin', 'saucer', 'galleon', 'balloon', 'cable', 'propliner', 'seaplane', 'freighter', 'airship', 'blimp', 'giant', 'lifter']));
    for (const kind of ['car', 'glider', 'biplane', 'heli', 'plane'] as const) expect(deckOf(kind), kind).toBeNull();
  });

  it('getting up leads next to the seat, at the height of somebody who stands', () => {
    for (const kind of DECKS) {
      const eye = RIDE_EYES[kind];
      const at = getUp(deckOf(kind)!, eye);
      expect(standAt(deckOf(kind)!, at[0], at[2]), kind).toBe(at[1]);
      expect(Math.hypot(at[0] - eye[0], at[2] - eye[2]), kind).toBeLessThan(1.75);
      expect(Math.abs(at[1] - eye[1]), kind).toBeLessThan(0.75);
    }
  });

  it('whatever the way, one never leaves the deck nor climbs more than a step at once', () => {
    let seed = 7;
    const rnd = (): number => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (const kind of DECKS) {
      const deck = deckOf(kind)!;
      let at: SeatVec = getUp(deck, RIDE_EYES[kind]);
      for (let i = 0; i < 1500; i += 1) {
        const a = Math.floor(i / 40) * 2.4 + rnd();
        const next = walkOn(deck, at, Math.cos(a) * 0.03, Math.sin(a) * 0.03);
        expect(standAt(deck, next[0], next[2]), kind).toBe(next[1]);
        at = next;
      }
    }
  });

  it('a long stride stops at a wall instead of going through it, and slides along it', () => {
    const deck = { x: 0, z: 0, y: 1.6, rows: ['00.00', '00.00'] };
    expect(walkOn(deck, [0, 1.6, 0], 5, 0)[0]).toBeLessThan(1.5 * DECK_CELL);
    expect(walkOn(deck, [0, 1.6, 0], 5, DECK_CELL)[2]).toBeCloseTo(DECK_CELL, 6);
  });

  it('one crosses the saloon of the airship from the helm to the last row', () => {
    const deck = deckOf('airship')!;
    let at = getUp(deck, RIDE_EYES.airship);
    for (let i = 0; i < 400; i += 1) at = walkOn(deck, at, -0.03, -Math.sign(at[2]) * Math.min(0.02, Math.abs(at[2])));
    expect(at[0]).toBeLessThan(-1.4);
  });

  it('seated, the head leans by a hand and comes no further', () => {
    const eye = RIDE_EYES.glider;
    let at: SeatVec = eye;
    for (let i = 0; i < 50; i += 1) at = leanOn(eye, at, 0.05, 0.02);
    expect(Math.hypot(at[0] - eye[0], at[2] - eye[2])).toBeCloseTo(LEAN_REACH, 6);
    expect(at[1]).toBe(eye[1]);
  });
});
