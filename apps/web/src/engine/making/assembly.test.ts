import { describe, expect, it } from 'vitest';
import { ASSEMBLY_CHAPTERS, chapterOf, driveAt, flightAt, FLIGHT_S, machineChapters, openAt, openingsOf, runAt, showStages } from './assembly';
import { makingPlan, OBJECT_LENGTH, type MakingAnalysis } from './plan';

const SECTIONS = [0, 30, 100, 140, 170];
const song = (durationSec = 200): MakingAnalysis => ({
  durationSec,
  beats: Array.from({ length: durationSec * 2 }, (_, i) => i / 2),
  notes: [],
  sections: SECTIONS.map((start, i) => ({ start, end: SECTIONS[i + 1] ?? durationSec })),
});
const plan = makingPlan(song(), ASSEMBLY_CHAPTERS.building, OBJECT_LENGTH);

describe('assembly', () => {
  it('gives each trade its chapter', () => {
    expect(chapterOf('building', 'stone', 0, 0.05, 1)).toBe(0);
    expect(chapterOf('building', 'stone', 0.1, 0.9, 0.5)).toBe(1);
    expect(chapterOf('building', 'glass', 0.2, 0.5, 0.2)).toBe(2);
    expect(chapterOf('building', 'leaf', 0.2, 0.3, 0.2)).toBe(3);
    expect(chapterOf('vehicle', 'rubber', 0, 0.4, 0.2)).toBe(0);
    expect(chapterOf('vehicle', 'leather', 0.3, 0.7, 0.2)).toBe(1);
    expect(chapterOf('vehicle', 'livery', 0.2, 0.9, 0.9)).toBe(2);
    for (const kind of ['building', 'vehicle'] as const) expect(chapterOf(kind, 'lamp', 0.2, 0.3, 0.1)).toBe(ASSEMBLY_CHAPTERS[kind].length - 1);
  });

  it('flies a piece home, there on its stroke and still after it', () => {
    expect(flightAt(10 - FLIGHT_S - 0.01, 10)).toEqual({ away: 1, shown: 0 });
    let last = 1;
    for (let k = 0.05; k < 1; k += 0.05) {
      const { away } = flightAt(10 - FLIGHT_S + k * FLIGHT_S, 10);
      expect(away).toBeLessThan(last);
      last = away;
    }
    expect(flightAt(10, 10).away).toBeCloseTo(0);
    expect(flightAt(12, 10)).toEqual({ away: 0, shown: 1 });
  });

  it('opens once made, on beats, and is shut for the last notes', () => {
    const openings = openingsOf(song(), plan);
    expect(openings.length).toBeGreaterThan(0);
    for (const o of openings) {
      expect(o.from).toBeGreaterThan(plan.madeAt);
      expect(o.to).toBeLessThan(plan.durationSec - 3);
      expect(o.to * 2).toBeCloseTo(Math.round(o.to * 2));
      expect(openAt(openings, (o.open + o.hold) / 2)).toBe(1);
      expect(openAt(openings, o.to + 0.01)).toBe(0);
    }
    expect(openAt(openings, plan.durationSec)).toBe(0);
  });

  it('runs on the beats, and brings the hands to twelve with the last note', () => {
    expect(driveAt(plan, 60, 59, 'tick')).toBe(0);
    expect(driveAt(plan, 60, 70.4, 'tick')).toBeCloseTo(20, 0);
    expect(runAt({ how: 'turn', ratio: 1 }, 120, plan, 60, 120)).toBe(2);
    expect(Math.abs(runAt({ how: 'hand', ratio: -1 }, 0, plan, 60, plan.durationSec))).toBe(0);
    expect(runAt({ how: 'hand', ratio: -1 }, 0, plan, 60, 60)).toBe(3);
    expect(runAt({ how: 'swing', ratio: 0.05 }, 0, plan, 60, 30)).toBe(0);
  });

  it('films the rest of the song by its sections', () => {
    const stages = showStages(song(), plan);
    expect(stages[0]!.start).toBe(plan.madeAt);
    expect(stages.at(-1)!.end).toBe(plan.durationSec);
    stages.slice(1).forEach((s, i) => expect(s.start).toBe(stages[i]!.end));
  });

  it('ends a machine on the bars', () => {
    expect(machineChapters([{ id: 'a', weight: 1 }, { id: 'b', weight: 1 }]).map((c) => c.channel)).toEqual(['heavy', 'bar']);
  });
});
