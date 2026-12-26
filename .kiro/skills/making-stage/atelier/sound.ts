/** "Le remontoir" as sound: node sound.js OUT.wav (bundled by build.py). Every voice is a few sines and a little noise, written sample by sample. */
import { writeFileSync } from 'node:fs';
import { notes, seconds, type Note } from './tune';

const RATE = 44100;
const N = Math.ceil(seconds * RATE);
const dry = [new Float32Array(N), new Float32Array(N)] as const;
const send = new Float32Array(N);
let seed = 7;
const dice = (): number => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;
const TAU = 2 * Math.PI;

/** Adds one voice: `shape(t, i)` for `long` seconds, from left (-1) to right (1), `wet` of it to the hall. */
function put(at: number, long: number, pan: number, wet: number, shape: (t: number) => number): void {
  const from = Math.round(at * RATE);
  const left = Math.cos(((pan + 1) * Math.PI) / 4);
  const right = Math.sin(((pan + 1) * Math.PI) / 4);
  const n = Math.min(N - from, Math.round(long * RATE));
  for (let i = 0; i < n; i++) {
    const v = shape(i / RATE) * Math.min(1, (n - i) / 400);
    dry[0][from + i]! += v * left;
    dry[1][from + i]! += v * right;
    send[from + i]! += v * wet;
  }
}

/** Noise through a ringing filter (state variable): low, band or high part of it. */
function hiss(hz: number, q: number, part: 'band' | 'high'): () => number {
  const f = 2 * Math.sin((Math.PI * Math.min(hz, RATE / 6)) / RATE);
  let low = 0;
  let band = 0;
  return () => {
    const high = dice() - low - band / q;
    band += f * high;
    low += f * band;
    return part === 'band' ? band / q : high;
  };
}

function play({ voice, onset, duration, pitch, velocity: k }: Note): void {
  const hz = 440 * 2 ** ((pitch - 69) / 12);
  if (voice === 'kick') put(onset, 0.42, 0, 0.02, (t) => 0.85 * k * Math.exp(-t * 8.5) * Math.sin(TAU * (47 * t + 3.4 * (1 - Math.exp(-t * 34)))) + 0.18 * Math.exp(-t * 260) * dice());
  else if (voice === 'snare') {
    const wind = hiss(2100, 0.9, 'band');
    put(onset, 0.3, 0.06, 0.3, (t) => k * (0.75 * Math.exp(-t * 17) * wind() + 0.2 * Math.exp(-t * 24) * Math.sin(TAU * 188 * t)));
  } else if (voice === 'hat') {
    const wind = hiss(7200, 0.8, 'high');
    put(onset, 0.09, 0.28, 0.06, (t) => 0.13 * k * Math.exp(-t * 60) * wind());
  } else if (voice === 'tick') {
    const wood = pitch > 93 ? 2650 : 1980;
    put(onset, 0.07, pitch > 93 ? -0.35 : 0.35, 0.3, (t) => 0.17 * k * Math.exp(-t * 95) * (Math.sin(TAU * wood * t) + 0.5 * Math.sin(TAU * wood * 1.71 * t)));
  } else if (voice === 'bass')
    put(onset, duration + 0.12, 0, 0.02, (t) => {
      const bright = 0.6 * Math.exp(-t * 7);
      let v = Math.sin(TAU * hz * t);
      for (let h = 2; h < 7; h++) v += ((bright ** (h - 1) + 0.25 / h) / h) * Math.sin(TAU * hz * h * t);
      return 0.3 * k * Math.min(1, t / 0.006) * Math.exp(-t * 0.9) * Math.min(1, Math.max(0, (duration + 0.12 - t) / 0.12)) * v;
    });
  else if (voice === 'pad')
    put(onset, duration + 0.9, (pitch % 3) * 0.6 - 0.6, 0.8, (t) => {
      const swell = Math.min(1, t / 0.6) * Math.min(1, Math.max(0, (duration + 0.9 - t) / 0.9));
      let v = 0;
      for (const off of [0.997, 1.0035]) for (let h = 1; h < 5; h++) v += Math.sin(TAU * hz * off * h * t + h) / (h * h);
      return 0.028 * k * swell * v;
    });
  else {
    const bell = voice === 'bell';
    const fall = bell ? 2.1 : 6.5;
    const long = bell ? Math.max(1.8, duration + 1) : 0.8;
    const [ratio, depth, dies] = bell ? [3.5, 2.1, 5] : [2, 1.3, 14];
    put(onset, long, bell ? 0.08 : ((pitch * 7) % 9) / 9 - 0.45, bell ? 0.7 : 0.4, (t) =>
      (bell ? 0.17 : 0.13) * k * Math.min(1, t / 0.002) * Math.exp(-t * fall) * (Math.sin(TAU * hz * t + depth * Math.exp(-t * dies) * Math.sin(TAU * hz * ratio * t)) + 0.3 * Math.exp(-t * 3) * Math.sin(TAU * hz * 2.003 * t)));
  }
}
notes.forEach(play);

/** The hall: eight echoes that feed each other softly, then two that blur them, for each ear. */
function hall(input: Float32Array, off: number): Float32Array {
  const out = new Float32Array(N);
  for (const long of [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617]) {
    const line = new Float32Array(long + off);
    let dull = 0;
    for (let i = 0, j = 0; i < N; i++, j = (j + 1) % line.length) {
      const v = line[j]!;
      dull += 0.72 * (v - dull);
      line[j] = input[i]! + 0.86 * dull;
      out[i]! += v / 8;
    }
  }
  for (const long of [556, 441, 341]) {
    const line = new Float32Array(long + off);
    for (let i = 0, j = 0; i < N; i++, j = (j + 1) % line.length) {
      const v = line[j]!;
      line[j] = out[i]! + 0.5 * v;
      out[i] = v - 0.5 * out[i]!;
    }
  }
  return out;
}
const wav = Buffer.alloc(44 + N * 4);
wav.write('RIFF', 0);
wav.writeUInt32LE(36 + N * 4, 4);
wav.write('WAVEfmt ', 8);
wav.writeUInt32LE(16, 16);
wav.writeUInt16LE(1, 20);
wav.writeUInt16LE(2, 22);
wav.writeUInt32LE(RATE, 24);
wav.writeUInt32LE(RATE * 4, 28);
wav.writeUInt16LE(4, 32);
wav.writeUInt16LE(16, 34);
wav.write('data', 36);
wav.writeUInt32LE(N * 4, 40);
dry.forEach((side, c) => {
  const wet = hall(send, c * 23);
  // Loud moments are rounded, not cut.
  for (let i = 0; i < N; i++) wav.writeInt16LE(Math.round(32000 * Math.tanh(1.5 * (side[i]! + 0.9 * wet[i]!))), 44 + i * 4 + c * 2);
});
writeFileSync(process.argv[2]!, wav);
