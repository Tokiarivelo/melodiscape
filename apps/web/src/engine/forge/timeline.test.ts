// 18-music-forge task 1.1 (requirements 1.1–1.5).
import fc from 'fast-check';
import { describe, expect, it } from 'vitest';
import { analysisArb } from '../__fixtures__/analyses';
import { forgeStateAt, stepProgress } from './state';
import { MIN_STAGE_SEC, SCULPT_STAGES, compileForgeTimeline, stageBounds, stageEvents } from './timeline';
import type { ForgeAnalysis } from './types';

const DURATION = 180;

function note(time: number, stem: 'vocals' | 'drums' | 'bass' | 'other') {
  return { id: `n_${String(Math.round(time * 100)).padStart(4, '0')}`, time, duration: 0.2, midi: 60, velocity: 0.8, stem, chordId: null };
}

const beats = Array.from({ length: 360 }, (_, i) => i * 0.5);

describe('stage spans (req 1.1)', () => {
  it('cover the song in order, each at least the minimum span', () => {
    const bounds = stageBounds(DURATION, SCULPT_STAGES, []);
    expect(bounds[0]).toBe(0);
    expect(bounds.at(-1)).toBe(DURATION);
    for (let i = 1; i < bounds.length; i++) expect(bounds[i]! - bounds[i - 1]!).toBeGreaterThanOrEqual(MIN_STAGE_SEC);
  });

  it('snap to a nearby section start', () => {
    const ideal = stageBounds(DURATION, SCULPT_STAGES, [])[2]!; // end of rough
    const snapped = stageBounds(DURATION, SCULPT_STAGES, [ideal + 5]);
    expect(snapped[2]).toBeCloseTo(ideal + 5);
  });

  it('keep every stage on a very short song', () => {
    const bounds = stageBounds(10, SCULPT_STAGES, []);
    for (let i = 1; i < bounds.length; i++) expect(bounds[i]!).toBeGreaterThan(bounds[i - 1]!);
  });
});

describe('stage events (req 1.2)', () => {
  const analysis: ForgeAnalysis = {
    durationSec: DURATION,
    beats,
    kicks: [10, 10.05, 11, 12],
    notes: [note(10.5, 'bass'), note(20, 'drums'), note(20.3, 'drums'), note(30, 'vocals')],
  };

  it('heavy steps come from kicks and bass, merged when too close', () => {
    expect(stageEvents(analysis, 'heavy', 9, 13)).toEqual([10, 10.5, 11, 12]);
  });

  it('fall back to beats, then to a grid', () => {
    expect(stageEvents(analysis, 'light', 40, 42)).toEqual([40, 40.5, 41, 41.5]);
    expect(stageEvents({ ...analysis, beats: [] }, 'light', 40, 41)).toEqual([40, 40.5]);
  });

  it('the block drops on the first beat of its stage', () => {
    expect(stageEvents(analysis, 'drop', 0.2, 5)).toEqual([0.5]);
  });
});

describe('forgeStateAt (req 1.3–1.5)', () => {
  const tl = compileForgeTimeline({ durationSec: DURATION, beats, notes: [] });

  it('starts from a raw block and ends finished', () => {
    const s0 = forgeStateAt(tl, 0);
    expect(s0.rough).toBe(0);
    expect(s0.fine).toBe(0);
    const end = forgeStateAt(tl, DURATION);
    expect([end.blockDrop, end.rough, end.fine, end.paint, end.light, end.reveal]).toEqual([1, 1, 1, 1, 1, 1]);
    expect(end.stage).toBe('reveal');
  });

  it('a step lands on its onset', () => {
    const rough = tl.stages[1]!;
    const k = 3;
    const at = rough.events[k]!;
    const n = rough.events.length;
    expect(stepProgress(rough, at - 1e-6)).toBeCloseTo(k / n, 5);
    expect(stepProgress(rough, at + rough.eases[k]!)).toBeCloseTo((k + 1) / n, 5);
  });

  it('is monotonic, pure and bounded for any song', () => {
    fc.assert(
      fc.property(
        analysisArb({ maxNotes: 200, duration: 120 }),
        fc.array(fc.double({ min: -5, max: 125, noNaN: true }), { minLength: 2, maxLength: 12 }),
        (a, times) => {
          const timeline = compileForgeTimeline({ ...a, kicks: a.beats.filter((_, i) => i % 2 === 0) });
          const sorted = [...times].sort((x, y) => x - y);
          let prev = forgeStateAt(timeline, sorted[0]!);
          for (const t of sorted.slice(1)) {
            const s = forgeStateAt(timeline, t);
            for (const key of ['blockDrop', 'rough', 'fine', 'paint', 'light', 'reveal'] as const) {
              expect(s[key]).toBeGreaterThanOrEqual(prev[key] - 1e-9);
              expect(s[key]).toBeLessThanOrEqual(1);
            }
            expect(s.stageIndex).toBeGreaterThanOrEqual(prev.stageIndex);
            prev = s;
          }
          expect(forgeStateAt(timeline, 60)).toEqual(forgeStateAt(structuredClone(timeline), 60));
          for (const st of timeline.stages) {
            st.events.forEach((e, i) => {
              expect(e).toBeGreaterThanOrEqual(st.start);
              expect(e + st.eases[i]!).toBeLessThanOrEqual((st.events[i + 1] ?? st.end) + 1e-9);
            });
          }
        },
      ),
      { numRuns: 60 },
    );
  });
});
