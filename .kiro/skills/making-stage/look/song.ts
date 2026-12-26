/** A song made of numbers, to look at a making without one: 120 beats a minute, 96 s, quiet, loud, quiet, loud. */
import type { MakingAnalysis } from '../../../../apps/web/src/engine/making/plan';

export function madeUpSong(durationSec = 96): MakingAnalysis {
  const beats = Array.from({ length: Math.floor(durationSec * 2) + 1 }, (_, i) => i / 2);
  const starts = [0, 0.12, 0.29, 0.44, 0.62, 0.86].map((k) => Math.round(k * durationSec));
  const level = [0.25, 0.45, 0.6, 0.9, 0.5, 0.95];
  const notes = beats.flatMap((t, i) => [
    { onset: t, duration: 0.3, pitch: 36 + (i % 5), velocity: 0.8, stem: 'bass' },
    { onset: t + (i % 3 === 0 ? 0.25 : 0), duration: 0.4, pitch: 60 + ((i * 7) % 19), velocity: 0.7, stem: 'other' },
    ...(i % 2 ? [{ onset: t + 0.125, duration: 0.2, pitch: 74 + ((i * 5) % 12), velocity: 0.6, stem: 'other' }] : []),
  ]);
  return {
    durationSec,
    beats,
    downbeats: beats.filter((_, i) => i % 4 === 0),
    notes,
    sections: starts.map((start, i) => ({ start, end: starts[i + 1] ?? durationSec, label: `part ${i + 1}` })),
    energy: beats.map((time) => ({ time, value: level[starts.findLastIndex((s) => s <= time)]! })),
  } as unknown as MakingAnalysis;
}
