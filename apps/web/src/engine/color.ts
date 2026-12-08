/**
 * Pure colour helpers for the engine (no three.js: `engine/` stays framework-free). They give the same hex strings as
 * three's `Color` with colour management on: hex input is sRGB, HSL is read in the linear working space (three's
 * `setHSL` default), blending happens in linear light, output is sRGB hex.
 */

const clamp01 = (v: number): number => Math.min(1, Math.max(0, v));

function srgbToLinear(c: number): number {
  return c < 0.04045 ? c * 0.0773993808 : Math.pow(c * 0.9478672986 + 0.0521327014, 2.4);
}

function linearToSrgb(c: number): number {
  return c < 0.0031308 ? c * 12.92 : 1.055 * Math.pow(c, 0.41666) - 0.055;
}

function hueToRgb(p: number, q: number, t: number): number {
  if (t < 0) t += 1;
  if (t > 1) t -= 1;
  if (t < 1 / 6) return p + (q - p) * 6 * t;
  if (t < 1 / 2) return q;
  if (t < 2 / 3) return p + (q - p) * 6 * (2 / 3 - t);
  return p;
}

/** Linear-light RGB of an HSL colour taken in the linear working space, like three's `setHSL` (hue wraps, the rest clamps). */
function hslToLinear(h: number, s: number, l: number): [number, number, number] {
  const hue = ((h % 1) + 1) % 1;
  const sat = clamp01(s);
  const lig = clamp01(l);
  if (sat === 0) return [lig, lig, lig];
  const p = lig <= 0.5 ? lig * (1 + sat) : lig + sat - lig * sat;
  const q = 2 * lig - p;
  return [hueToRgb(q, p, hue + 1 / 3), hueToRgb(q, p, hue), hueToRgb(q, p, hue - 1 / 3)];
}

/** Linear-light RGB of `#rgb` or `#rrggbb`; null when the string is not one of those. */
function hexToLinear(hex: string): [number, number, number] | null {
  const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) return null;
  const h = m[1]!.length === 3 ? [...m[1]!].map((c) => c + c).join('') : m[1]!;
  const n = parseInt(h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => srgbToLinear(v / 255)) as [number, number, number];
}

function linearToHex(rgb: readonly [number, number, number]): string {
  return `#${rgb
    .map((c) => Math.round(clamp01(linearToSrgb(c)) * 255).toString(16).padStart(2, '0'))
    .join('')}`;
}

/** `#rrggbb` of an HSL colour, as `new Color().setHSL(h, s, l).getHexString()` gives it. */
export function hslHex(h: number, s: number, l: number): string {
  return linearToHex(hslToLinear(h, s, l));
}

/** `#rrggbb` of `from` moved towards `to` by `k` (0..1), blended in linear light; `to` alone if `from` is not hex. */
export function mixHex(from: string, to: string, k: number): string {
  const a = hexToLinear(from);
  const b = hexToLinear(to);
  if (!b) throw new RangeError(`mixHex: not a hex colour: ${to}`);
  if (!a) return linearToHex(b);
  return linearToHex([a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k]);
}
