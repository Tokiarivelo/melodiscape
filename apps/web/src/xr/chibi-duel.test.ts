import { AnimationClip } from 'three';
import { describe, expect, it } from 'vitest';
import { duelPlace, reactionsOf, stepBack } from './chibi-duel';

function clip(extras: Record<string, unknown>): AnimationClip {
  const made = new AnimationClip('x', 3, []);
  made.userData = extras;
  return made;
}

describe('duelPlace', () => {
  it('puts the opponent where the move says, seen from the side', () => {
    const place = duelPlace(clip({ kind: 'attack', foe: [20, 0.7] }));
    expect(place).toMatchObject({ azimuth: 20, distance: 0.7 });
    expect(place.ring + place.azimuth).toBe(duelPlace(undefined).ring);
  });

  it('leaves the front to an entrance, and ignores a malformed mark', () => {
    expect(duelPlace(clip({ kind: 'entrance', foe: [0, 1] })).ring).toBe(0);
    expect(duelPlace(clip({ kind: 'attack', foe: ['a', 1] }))).toEqual(duelPlace(undefined));
    expect(duelPlace(clip({ kind: 'attack', foe: [400, 90] }))).toMatchObject({ azimuth: 90, distance: 2 });
  });
});

describe('reactionsOf', () => {
  it('takes the blows that land while the move is active, one for two that are close', () => {
    const events = [
      { t: 0.2, power: 0.4, kind: 'freeze' },
      { t: 0.5, power: 0.4, kind: 'impact' },
      { t: 0.6, power: 0.4, kind: 'impact' },
      { t: 1.2, power: 0.9, kind: 'slam' },
      { t: 1.3, power: 1, kind: 'slam' },
    ];
    expect(reactionsOf(clip({ kind: 'attack', active: [[0.5, 0.65], [1.2, 1.4]], events })).map((r) => [r.t, r.move])).toEqual([[0.5, 'hit'], [1.2, 'down']]);
  });

  it('answers a move that says when it is active and nothing more', () => {
    expect(reactionsOf(clip({ kind: 'power', active: [[0.5, 1]] }))).toEqual([{ t: 0.5, move: 'hit', push: 0.05 }]);
  });

  it('hurts nobody with an entrance, a victory or bad data', () => {
    expect(reactionsOf(clip({ kind: 'entrance', active: [[0, 1]], events: [{ t: 0.5, power: 1 }] }))).toEqual([]);
    expect(reactionsOf(clip({ kind: 'power', active: 'now', events: 3 }))).toEqual([]);
  });
});

describe('stepBack', () => {
  it('follows its keys and stays within reason', () => {
    const c = clip({ view: [[0, 1], [1, 1.5], [2, 9]] });
    expect([stepBack(c, 0.5), stepBack(c, 2), stepBack(undefined, 1)]).toEqual([1.25, 3, 1]);
  });
});
