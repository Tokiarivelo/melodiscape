import { describe, expect, it } from 'vitest';
import { paintWay, partKind, spiralAt, strokes, strokeTime } from './calendar';
import { CHIBI_LENGTH, CHIBI_STAGES, makingPlan } from './plan';

const beats = Array.from({ length: 200 }, (_, i) => i / 2);
const notes = beats.map((onset, i) => ({ onset, duration: 0.3, pitch: 50 + (i % 30), velocity: 0.7, stem: 'other' }));
const plan = makingPlan({ durationSec: 100, beats, downbeats: beats.filter((_, i) => i % 4 === 0), notes, sections: [] } as never, CHIBI_STAGES, CHIBI_LENGTH);
const shape = plan.stages.find((s) => s.id === 'shape')!;

describe('partKind', () => {
  it('reads what a part is in its name', () => {
    expect(['skin_plinth', 'skin_tunic', 'skin_head', 'skin_hand_l', 'skin_hair_fringe', 'skin_shield', 'skin_belt', 'skin_buckle', 'face_eye_l', 'skin_mouth', 'skin_prop_lamp'].map(partKind)).toEqual([
      'plinth', 'body', 'skin', 'skin', 'hair', 'prop', 'body', 'detail', 'eye', 'eye', 'prop',
    ]);
  });
});

describe('strokes', () => {
  it('come in order, inside the chapter, as many as asked', () => {
    for (const n of [1, 7, 430]) {
      const all = strokes(shape, n, 0.4);
      expect(all).toHaveLength(n);
      all.forEach((t, i) => {
        expect(t).toBeGreaterThanOrEqual(i ? all[i - 1]! : shape.start);
        expect(t).toBeLessThanOrEqual(shape.end - 0.4);
      });
    }
  });
  it('do without onsets', () => {
    const all = strokes({ ...shape, events: [], eases: [] }, 12);
    expect(new Set(all).size).toBe(12);
  });
});

describe('the tool', () => {
  it('goes up round the figure and never back in time', () => {
    const times = Array.from({ length: 101 }, (_, i) => strokeTime(plan, shape, i / 100));
    times.forEach((t, i) => i && expect(t).toBeGreaterThanOrEqual(times[i - 1]!));
    expect(times[0]).toBeGreaterThanOrEqual(shape.start);
    expect(times[100]).toBeLessThan(shape.end);
    expect(spiralAt(1, 0, 0)).toBeLessThan(spiralAt(1, 0.5, 0));
    for (const [x, y, z] of [[0, 0, 0], [1, 2, 1], [-1, -1, 0.5]] as const) {
      expect(spiralAt(x, y, z)).toBeGreaterThanOrEqual(0);
      expect(spiralAt(x, y, z)).toBeLessThanOrEqual(1);
    }
  });
});

it('lets the paint run down faster than up', () => expect(paintWay(0, -1, 0)).toBeLessThan(paintWay(0, 1, 0)));
