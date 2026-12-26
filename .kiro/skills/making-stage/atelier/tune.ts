/** "Le remontoir": an original tune written as numbers, for a page that has no song yet. Its notes drive the making, the same notes are heard. */
import type { MakingAnalysis } from '../../../../apps/web/src/engine/making/plan';

const BEAT = 60 / 112;
const BAR = 4 * BEAT;
/** Bars and loudness of each part: winding up, first wheels, all wheels, great hall, held breath, great hall again, last ticks. */
const PARTS = [[4, 0.2], [8, 0.45], [8, 0.65], [8, 0.95], [4, 0.3], [12, 1], [2, 0.25]] as const;
/** Two rows of four chords: roots (bass) and the three notes above. */
const CHORDS = [[38, 62, 65, 69], [34, 62, 65, 70], [41, 60, 65, 69], [36, 60, 64, 67], [31, 62, 67, 70], [38, 62, 65, 69], [33, 61, 64, 69], [33, 61, 64, 67]] as const;
const MELODY: readonly (readonly [number, number, number])[] = [
  [0, 74, 1.5], [1.5, 77, 0.5], [2, 81, 2], [4, 82, 1], [5, 81, 1], [6, 77, 2], [8, 77, 1.5], [9.5, 79, 0.5], [10, 81, 1], [11, 84, 1], [12, 79, 3], [15, 76, 1],
  [16, 79, 1.5], [17.5, 82, 0.5], [18, 86, 2], [20, 81, 1], [21, 77, 1], [22, 74, 2], [24, 76, 1], [25, 77, 1], [26, 79, 1], [27, 76, 1], [28, 73, 4],
];

export type Voice = 'bass' | 'pluck' | 'bell' | 'pad' | 'kick' | 'snare' | 'hat' | 'tick';
export interface Note {
  readonly voice: Voice;
  readonly onset: number;
  readonly duration: number;
  readonly pitch: number;
  readonly velocity: number;
}

function score(): { notes: Note[]; starts: number[]; seconds: number } {
  const notes: Note[] = [];
  const starts: number[] = [];
  let bar = 0;
  for (const [part, [bars, loud]] of PARTS.entries()) {
    starts.push(bar * BAR);
    for (let b = 0; b < bars; b++, bar++) {
      const [root, ...chord] = CHORDS[bar % 8]!;
      const add = (voice: Voice, beat: number, pitch: number, long: number, velocity: number): number => notes.push({ voice, onset: (bar * 4 + beat) * BEAT, duration: long * BEAT, pitch, velocity });
      for (let i = 0; i < 4; i++) add('tick', i, i % 2 ? 90 : 96, 0.1, 0.5);
      if (part > 0) for (const p of chord) add('pad', 0, p, 4, 0.3 + 0.4 * loud);
      if (part > 0 && part < 6) for (let i = 0; i < 8; i++) if (loud > 0.4 || i % 2 === 0) add('pluck', i / 2, chord[(i * 2 + (i >> 2)) % 3]! + (i % 4 === 3 ? 12 : 0), 0.5, 0.35 + 0.25 * loud);
      if (part === 1 || part === 4) add('bass', 0, root, 3.5, 0.7);
      if (loud > 0.6) for (const [at, long] of [[0, 1.4], [1.5, 0.5], [2, 1], [3, 0.5], [3.5, 0.5]] as const) add('bass', at, root + (at === 3.5 ? 12 : 0), long, 0.8);
      if (loud > 0.6) for (let i = 0; i < 8; i++) add('hat', i / 2, 100, 0.1, i % 2 ? 0.5 : 0.25);
      if (loud > 0.9) for (let i = 0; i < 4; i++) add('kick', i, 36, 0.4, 0.9);
      else if (loud > 0.6) for (const i of [0, 2.5]) add('kick', i, 36, 0.4, 0.8);
      if (loud > 0.6) for (const i of [1, 3]) add('snare', i, 50, 0.3, 0.6);
      if (part === 0 || part === 6) add('bell', 0, chord[b % 3]! + 12, 3, 0.5);
      if (part >= 2 && part < 6) for (const [at, pitch, long] of MELODY) if (Math.floor(at / 4) === bar % 8) add('bell', at % 4, pitch, long, 0.45 + 0.3 * loud);
    }
  }
  return { notes, starts, seconds: bar * BAR + 2.5 };
}

export const { notes, starts, seconds } = score();
const beats = Array.from({ length: Math.floor(seconds / BEAT) + 1 }, (_, i) => i * BEAT);
const STEM: Readonly<Record<Voice, string>> = { bass: 'bass', pluck: 'other', bell: 'other', pad: 'other', kick: 'drums', snare: 'drums', hat: 'drums', tick: 'drums' };

export const tune = {
  durationSec: seconds,
  beats,
  downbeats: beats.filter((_, i) => i % 4 === 0),
  notes: notes.filter((n) => n.voice !== 'pad' && n.voice !== 'tick').map(({ voice, ...n }) => ({ ...n, stem: STEM[voice] })),
  kicks: notes.filter((n) => n.voice === 'kick').map((n) => n.onset),
  sections: starts.map((start, i) => ({ start, end: starts[i + 1] ?? seconds, label: `part ${i + 1}` })),
  energy: beats.map((time) => ({ time, value: PARTS[starts.findLastIndex((s) => s <= time + 0.01)]![1] })),
} as unknown as MakingAnalysis;
