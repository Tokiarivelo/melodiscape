/** A song of one's own, heard in the browser and nowhere else: beats, strokes, parts and loudness, enough to lead a making. The web app does this far better, with its own analysis. */
import type { MakingAnalysis } from '../../../../apps/web/src/engine/making/plan';

const HOP = 512;
const mean = (all: ArrayLike<number>, from: number, to: number): number => {
  let sum = 0;
  const a = Math.max(0, from);
  const b = Math.min(all.length, to);
  for (let i = a; i < b; i++) sum += all[i]!;
  return b > a ? sum / (b - a) : 0;
};

export function listen(channels: readonly Float32Array[], rate: number): MakingAnalysis {
  const n = Math.floor(channels[0]!.length / HOP);
  const step = HOP / rate;
  const low = new Float32Array(n);
  const high = new Float32Array(n);
  const k = 1 - Math.exp((-2 * Math.PI * 160) / rate);
  let bass = 0;
  for (let f = 0; f < n; f++) {
    let a = 0;
    let b = 0;
    for (let i = f * HOP; i < (f + 1) * HOP; i++) {
      let x = 0;
      for (const c of channels) x += c[i]!;
      bass += k * (x - bass);
      a += bass * bass;
      b += (x - bass) * (x - bass);
    }
    low[f] = Math.log1p(40 * Math.sqrt(a / HOP));
    high[f] = Math.log1p(40 * Math.sqrt(b / HOP));
  }
  const rise = (band: Float32Array): Float32Array => band.map((v, i) => Math.max(0, v - (band[i - 1] ?? v)));
  const struck = [rise(low), rise(high)] as const;
  const all = struck[0].map((v, i) => 1.4 * v + struck[1][i]!);

  // The pace: the shift at which the strokes fall on themselves best, a walking pace preferred.
  let lag = 0.5 / step;
  let best = 0;
  for (let l = Math.round(60 / 185 / step); l <= 60 / 68 / step; l++) {
    let sum = 0;
    for (let i = 0; i + 2 * l < n; i++) sum += all[i]! * (all[i + l]! + 0.5 * all[i + 2 * l]!);
    const bpm = 60 / (l * step);
    const fit = sum * Math.exp(-0.5 * (Math.log2(bpm / 118) / 0.75) ** 2);
    if (fit > best) [best, lag] = [fit, l];
  }
  // Beats: from one to the next, the strongest stroke near where it is awaited.
  let first = 0;
  let found = -1;
  for (let i = 0; i < lag; i++) {
    let sum = 0;
    for (let j = i; j < Math.min(n, lag * 24); j += lag) sum += all[Math.round(j)] ?? 0;
    if (sum > found) [found, first] = [sum, i];
  }
  const beats: number[] = [];
  for (let at = first; at < n; at += lag) {
    let peak = Math.round(at);
    for (let j = Math.round(at - 0.09 * lag); j <= at + 0.09 * lag; j++) if ((all[j] ?? 0) > 1.3 * (all[peak] ?? 0)) peak = j;
    at += 0.35 * (peak - at);
    beats.push(at * step);
  }

  const durationSec = channels[0]!.length / rate;
  const notes = struck.flatMap((band, which) => {
    const out: { onset: number; duration: number; pitch: number; velocity: number; stem: string }[] = [];
    let last = -9;
    for (let i = 2; i < n - 2; i++) {
      const v = band[i]!;
      if (i - last < (which ? 5 : 9) || v < band[i - 1]! || v < band[i + 1]! || v < 0.03 + 2.1 * mean(band, i - 40, i + 40)) continue;
      last = i;
      out.push({ onset: i * step, duration: 0.25, pitch: which ? 60 + ((out.length * 7) % 24) : 36 + (out.length % 5), velocity: Math.min(1, 0.4 + v), stem: which ? 'other' : 'bass' });
    }
    return out;
  }).sort((a, b) => a.onset - b.onset);

  // Parts: where eight bars after are much louder or quieter than eight bars before.
  const loud = low.map((v, i) => v + high[i]!);
  const top = Math.max(1e-6, mean(loud, 0, n) * 1.8);
  const wide = Math.round(lag * 16);
  const starts = [0];
  const turns = beats.filter((_, i) => i % 4 === 0).map((t) => {
    const i = Math.round(t / step);
    return { t, by: Math.abs(mean(loud, i, i + wide) - mean(loud, i - wide, i)) };
  });
  for (const { t } of [...turns].sort((a, b) => b.by - a.by)) {
    if (starts.length >= Math.min(10, 2 + durationSec / 22)) break;
    if (starts.every((s) => Math.abs(s - t) > 9) && t < durationSec - 6) starts.push(t);
  }
  starts.sort((a, b) => a - b);
  return {
    durationSec,
    beats,
    downbeats: beats.filter((_, i) => i % 4 === 0),
    notes,
    sections: starts.map((start, i) => ({ start, end: starts[i + 1] ?? durationSec, label: `part ${i + 1}` })),
    energy: beats.map((time) => ({ time, value: Math.min(1, mean(loud, Math.round(time / step), Math.round(time / step + lag)) / top) })),
  } as unknown as MakingAnalysis;
}
