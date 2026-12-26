/**
 * The line of the roller coaster of the funfair and the ride of its train (pure). The same points draw the rails
 * (`scripts/blender/build_rides.py` reads them from this file), so the cars roll on what is seen. Metres of the model: x across, y inward, z up.
 */
// prettier-ignore
export const COASTER_TRACK: ReadonlyArray<readonly [number, number, number]> = [
  [3, -13.2, 2.0], [9, -14, 2.0], [15, -14, 2.0], [22, -12.5, 2.2], [27.5, -6, 2.6], [28.5, 3, 3.2], [24.5, 11, 5.0], [15, 14.5, 9.0], [3, 15, 14.0], [-8, 15, 18.5],
  [-16, 13.5, 19.2], [-23, 9, 16.0], [-26, 1, 9.0], [-23.5, -6, 4.2], [-17, -9.4, 3.4], [-10, -9.6, 6.5], [-4, -8.8, 8.8], [3, -7.8, 7.6], [10, -7, 4.6], [16.5, -5, 3.6],
  [20.5, 0.2, 4.4], [18, 6.2, 6.0], [11, 9, 5.6], [2, 8, 3.8], [-6, 6.6, 4.4], [-13, 5, 3.8], [-17.2, 0.6, 2.9], [-14.6, -4.6, 2.3], [-6, -8.6, 2.0],
];
/** How far the rails lean into a bend: `atan(BANK / radius)`. */
export const COASTER_BANK = 13;
export const COASTER_CARS = 6;
/** From one car to the next, metres. */
export const COASTER_CAR_STEP = 2.55;
const STEPS = 24;
const G = 9.81;

interface Sample { readonly x: number; readonly y: number; readonly z: number; readonly s: number; readonly t: number }

const track = ((): { points: Sample[]; long: number; lasts: number } => {
  const n = COASTER_TRACK.length;
  const at = (i: number): readonly [number, number, number] => COASTER_TRACK[((i % n) + n) % n]!;
  const raw: [number, number, number][] = [];
  for (let i = 0; i < n; i += 1) {
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    for (let k = 0; k < STEPS; k += 1) {
      const t = k / STEPS;
      raw.push([0, 1, 2].map((q) => 0.5 * (2 * b[q]! + (c[q]! - a[q]!) * t + (2 * a[q]! - 5 * b[q]! + 4 * c[q]! - d[q]!) * t * t + (3 * b[q]! - a[q]! - 3 * c[q]! + d[q]!) * t ** 3)) as [number, number, number]);
    }
  }
  const crest = raw.reduce((best, p, i) => (p[2] > raw[best]![2] ? i : best), 0);
  const top = raw[crest]![2];
  const points: Sample[] = [];
  let [s, t] = [0, 0];
  for (let i = 0; i <= raw.length; i += 1) {
    const p = raw[i % raw.length]!;
    points.push({ x: p[0], y: p[1], z: p[2], s, t });
    if (i === raw.length) break; // back at the first point
    const q = raw[(i + 1) % raw.length]!;
    const ds = Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]);
    // slow through the station and up the chain, then what the height gives, less what the wheels take
    const free = Math.sqrt(Math.max(9, 2 * G * (top - p[2]) * Math.max(0.35, 0.86 - 0.0035 * Math.max(0, i - crest))));
    const brake = i > raw.length - 2.5 * STEPS ? 1 - (i - (raw.length - 2.5 * STEPS)) / (2.7 * STEPS) : 1;
    const v = i < 2 * STEPS ? 1.6 : i < crest ? 3.6 : Math.max(1.6, free * brake);
    s += ds;
    t += ds / v;
  }
  return { points, long: s, lasts: t };
})();

export const COASTER_LENGTH = track.long;
/** Seconds of one ride. */
export const COASTER_RIDE = track.lasts;

function find(key: 's' | 't', value: number): Sample & { readonly i: number } {
  const { points } = track;
  let [lo, hi] = [0, points.length - 1];
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (points[mid]![key] <= value) lo = mid;
    else hi = mid;
  }
  const [a, b] = [points[lo]!, points[hi]!];
  const u = (value - a[key]) / Math.max(1e-9, b[key] - a[key]);
  const mix = (p: number, q: number): number => p + (q - p) * u;
  return { x: mix(a.x, b.x), y: mix(a.y, b.y), z: mix(a.z, b.z), s: mix(a.s, b.s), t: mix(a.t, b.t), i: lo };
}

/** Where car `car` (0 leads) stands at `t` seconds, in metres of the model; angles for a model whose nose looks along +x. */
export function coasterCar(t: number, car: number): { x: number; y: number; z: number; yaw: number; pitch: number; roll: number } {
  const wrap = (v: number, m: number): number => ((v % m) + m) % m;
  const s = wrap(find('t', wrap(t, track.lasts)).s - car * COASTER_CAR_STEP, track.long);
  const p = find('s', s);
  const [a, b] = [find('s', wrap(s - 1.2, track.long)), find('s', wrap(s + 1.2, track.long))];
  const [dx, dy, dz] = [b.x - a.x, b.y - a.y, b.z - a.z];
  const [h0, h1] = [Math.atan2(p.y - a.y, p.x - a.x), Math.atan2(b.y - p.y, b.x - p.x)];
  const bend = Math.atan2(Math.sin(h1 - h0), Math.cos(h1 - h0)) / 1.2; // + = to the left
  return { x: p.x, y: p.y, z: p.z, yaw: Math.atan2(dy, dx), pitch: Math.atan2(dz, Math.hypot(dx, dy)), roll: -Math.atan(COASTER_BANK * bend) };
}
