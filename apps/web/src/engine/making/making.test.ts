import { describe, expect, it } from 'vitest';
import { beatAt, chapterAt, CHIBI_LENGTH, CHIBI_STAGES, makingPlan, OBJECT_LENGTH, pulseAt, struckAt, tickAt, type MakingAnalysis } from './plan';
import { makingShots, makingViewAt, SHOT_S, TURN } from './camera';
import { moodsOf, programme, turnAt, type MoveFacts } from './programme';

function song(durationSec = 180, bpm = 120): MakingAnalysis {
  const beats = Array.from({ length: Math.floor((durationSec * bpm) / 60) }, (_, i) => (i * 60) / bpm);
  return {
    durationSec,
    beats,
    notes: beats.map((time, i) => ({ time, duration: 0.3, pitch: 60, velocity: 0.8, stem: i % 2 ? 'drums' : 'bass' }) as unknown as MakingAnalysis['notes'][number]),
    sections: [0, 40, 75, 120, 150].map((start, i, all) => ({ start, end: all[i + 1] ?? durationSec })),
    energy: Array.from({ length: durationSec }, (_, time) => ({ time, value: time > 75 && time < 120 ? 0.9 : time > 150 ? 0.2 : 0.5 })),
  };
}
const MOVES: MoveFacts[] = [
  { name: 'idle', kind: 'idle', seconds: 3, first: null, last: null },
  { name: 'entrance', kind: 'entrance', seconds: 4, first: null, last: null },
  { name: 'combo', kind: 'attack', seconds: 3, first: 0.6, last: 1.7 },
  { name: 'power_1', kind: 'power', seconds: 3, first: 1.1, last: 1.1 },
  { name: 'power_2', kind: 'power', seconds: 3.4, first: 1.3, last: 2 },
  { name: 'ultimate', kind: 'ultimate', seconds: 6, first: 2.5, last: 4 },
  { name: 'victory', kind: 'victory', seconds: 3, first: null, last: null },
];

describe('makingPlan', () => {
  it('leaves the end of the song to what was made, and ends on a section', () => {
    const plan = makingPlan(song(), CHIBI_STAGES, CHIBI_LENGTH);
    expect(plan.madeAt).toBe(75);
    expect(plan.stages.at(-1)!.end).toBeCloseTo(75);
    expect(plan.stages.map((s) => s.id)).toEqual(CHIBI_STAGES.map((s) => s.id));
  });
  it('fits a very short and a very long song', () => {
    const short = makingPlan(song(12), CHIBI_STAGES, CHIBI_LENGTH);
    expect(short.madeAt).toBeLessThan(12);
    const long = makingPlan({ ...song(600), sections: [] }, CHIBI_STAGES, CHIBI_LENGTH);
    expect(long.madeAt).toBe(CHIBI_LENGTH.most);
    expect(makingPlan({ durationSec: 60, beats: [], notes: [] }, CHIBI_STAGES, OBJECT_LENGTH).beats.length).toBeGreaterThan(10);
  });
  it('knows the chapter of any moment', () => {
    const plan = makingPlan(song(), CHIBI_STAGES, CHIBI_LENGTH);
    expect(chapterAt(plan, 0)).toEqual({ index: 0, share: 0 });
    expect(chapterAt(plan, 500)).toEqual({ index: 5, share: 1 });
    const { start, end } = plan.stages[2]!;
    expect(chapterAt(plan, (start + end) / 2)).toEqual({ index: 2, share: expect.closeTo(0.5) });
  });
});

describe('the beat', () => {
  const beats = [1, 1.5, 2, 3];
  it('counts what has passed', () => {
    expect(beatAt(beats, 1)).toBe(0);
    expect(beatAt(beats, 1.75)).toBeCloseTo(1.5);
    expect(beatAt(beats, 4)).toBeCloseTo(4);
    expect(beatAt(beats, 0.5)).toBeCloseTo(-1);
  });
  it('ticks like a clock: still between two beats, never far from the count', () => {
    expect(tickAt(beats, 2.6)).toBeCloseTo(tickAt(beats, 2.9));
    for (let t = 0; t < 5; t += 0.01) expect(Math.abs(tickAt(beats, t) - beatAt(beats, t))).toBeLessThan(1.2);
    expect(pulseAt(beats, 2)).toBeCloseTo(1);
  });
  it('counts strokes', () => {
    expect(struckAt([1, 2], 0.5)).toBe(0);
    expect(struckAt([1, 2], 1.5)).toBe(1);
    expect(struckAt([1, 2], 9)).toBe(2);
  });
});

describe('the camera of a making', () => {
  const plan = makingPlan(song(), CHIBI_STAGES, CHIBI_LENGTH);
  const shots = makingShots(plan);
  it('covers the making without a hole, and ends on the whole thing', () => {
    expect(shots[0]!.from).toBe(0);
    shots.slice(1).forEach((s, i) => expect(s.from).toBe(shots[i]!.to));
    expect(shots.at(-1)!.to).toBeCloseTo(plan.madeAt);
    expect(shots.at(-1)!.name).toBe('reveal');
  });
  it('gives each shot the time to be seen, and never the same one twice in a row', () => {
    for (const s of shots) {
      expect(s.to - s.from).toBeGreaterThan(SHOT_S.least * 0.5);
      expect(s.to - s.from).toBeLessThan(SHOT_S.most * 1.5);
    }
    shots.slice(1).forEach((s, i) => expect(s.name).not.toBe(shots[i]!.name));
  });
  it('always turns the same way, slowly, and stays above the floor', () => {
    let before = makingViewAt(shots, 0);
    for (let t = 1 / 30; t < plan.madeAt; t += 1 / 30) {
      const now = makingViewAt(shots, t);
      if (now.shot === before.shot) expect(Math.abs(now.az - before.az)).toBeLessThan((TURN + 35) / 30);
      expect(now.el).toBeGreaterThan(-6);
      before = now;
    }
  });
});

describe('programme', () => {
  const analysis = song();
  const turns = programme(MOVES, analysis, 75);
  it('enters, fights, and ends on the victory', () => {
    expect(turns[0]).toMatchObject({ name: 'entrance', from: 75 });
    expect(turns.at(-1)).toMatchObject({ name: 'victory', to: 180 });
    expect(turns.some((t) => t.kind === 'ultimate')).toBe(true);
    expect(turns.length).toBeGreaterThan(12);
  });
  it('never plays two moves at once', () => {
    turns.slice(1).forEach((t, i) => expect(t.from).toBeGreaterThanOrEqual(turns[i]!.to - 1e-6));
  });
  it('lands every first blow on a beat', () => {
    for (const t of turns) {
      const first = MOVES.find((m) => m.name === t.name)!.first;
      if (first !== null) expect(analysis.beats.some((b) => Math.abs(b - t.from - first) < 1e-6)).toBe(true);
    }
  });
  it('chains blows: some moves start before the one before is over', () => {
    const cut = turns.filter((t) => t.to - t.from < MOVES.find((m) => m.name === t.name)!.seconds - 0.05);
    expect(cut.length).toBeGreaterThan(3);
  });
  it('hears the loud and the quiet parts', () => {
    expect(moodsOf(analysis, 75).map((p) => p.mood)).toEqual(['loud', 'even', 'quiet']);
  });
  it('answers for any moment, the same every time', () => {
    expect(turnAt(turns, 76)!.turn.name).toBe('entrance');
    expect(turnAt(turns, 10)).toBeNull();
    expect(programme(MOVES, analysis, 75)).toEqual(turns);
  });
  it('does with the few moves a file has', () => {
    const few = programme(MOVES.filter((m) => m.kind === 'attack'), analysis, 75);
    expect(few.length).toBeGreaterThan(3);
    expect(programme([], analysis, 75)).toEqual([]);
  });
});
