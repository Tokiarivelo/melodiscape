/**
 * The sky that metal, glass and paint reflect by day and at sunset: a small panorama computed once (no download), with what a
 * real one has and a flat gradient lacks: a bright sun with its halo, a pale horizon, clouds lit from the sun's side, and
 * a darker, warmer ground with the broken line of a town. Without it steel mirrors the night at noon. Linear values, sun
 * above 1 on purpose (three.js blurs it by roughness).
 */
import { DataTexture, EquirectangularReflectionMapping, FloatType, LinearFilter, LinearSRGBColorSpace, RGBAFormat } from 'three';

export type SkyTime = 'day' | 'sunset';
type Rgb = readonly [number, number, number];

const LOOKS: Readonly<Record<SkyTime, { zenith: Rgb; horizon: Rgb; ground: Rgb; town: Rgb; cloud: Rgb; sun: Rgb; height: number; power: number }>> = {
  day: { zenith: [0.13, 0.29, 0.66], horizon: [0.74, 0.83, 0.93], ground: [0.2, 0.19, 0.17], town: [0.3, 0.31, 0.33], cloud: [1.15, 1.13, 1.1], sun: [1, 0.94, 0.82], height: 0.85, power: 42 },
  sunset: { zenith: [0.1, 0.13, 0.34], horizon: [1.05, 0.46, 0.2], ground: [0.09, 0.07, 0.07], town: [0.1, 0.075, 0.09], cloud: [1.05, 0.42, 0.3], sun: [1, 0.55, 0.24], height: 0.14, power: 30 },
};
/** Direction of the sun in the panorama (radians round the vertical axis). */
const SUN_TURN = 0.65;

const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
const step = (a: number, b: number, x: number): number => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const hash = (x: number, y: number): number => {
  const h = Math.imul(x * 374761393 + y * 668265263, 1274126177);
  return ((h ^ (h >>> 13)) >>> 0) / 4294967296;
};
/** Value noise that closes on itself every `wrap` cells in x. */
function noise(x: number, y: number, wrap: number): number {
  const i = Math.floor(x);
  const j = Math.floor(y);
  const u = step(0, 1, x - i);
  const v = step(0, 1, y - j);
  const at = (a: number, b: number): number => hash(((a % wrap) + wrap) % wrap, b);
  return mix(mix(at(i, j), at(i + 1, j), u), mix(at(i, j + 1), at(i + 1, j + 1), u), v);
}

/** Colour of the panorama in the direction `turn` (radians), `up` (sine of the height, -1..1). Pure. */
export function skyColour(time: SkyTime, turn: number, up: number): [number, number, number] {
  const look = LOOKS[time];
  const flat = Math.sqrt(Math.max(0, 1 - up * up));
  const sunFlat = Math.sqrt(1 - look.height * look.height);
  const near = up * look.height + flat * sunFlat * Math.cos(turn - SUN_TURN); // cosine of the angle to the sun
  const share = ((turn / (2 * Math.PI)) % 1 + 1) % 1;
  const roofs = 0.02 + 0.075 * hash(Math.floor(share * 64), 3) + 0.03 * hash(Math.floor(share * 150), 9);
  const out: [number, number, number] = [0, 0, 0];
  if (up < roofs) {
    const down = step(0.02, -0.25, up);
    for (let k = 0; k < 3; k += 1) out[k] = mix(look.town[k]!, look.ground[k]!, down) * (0.8 + 0.4 * hash(Math.floor(share * 64), 5));
    return out;
  }
  const high = Math.pow(up, 0.55);
  const spread = 7 / (0.35 + up);
  const x = share * 24;
  const c = noise(x, spread, 24) * 0.55 + noise(x * 2, spread * 2, 48) * 0.3 + noise(x * 4, spread * 4, 96) * 0.15;
  const cover = step(0.52, 0.72, c) * step(0.03, 0.2, up) * 0.85;
  const glow = Math.pow(Math.max(0, near), 6) * 0.35 + Math.pow(Math.max(0, near), 90) * 1.6;
  const disc = step(0.9975, 0.9992, near) * look.power;
  for (let k = 0; k < 3; k += 1) {
    const air = mix(look.horizon[k]!, look.zenith[k]!, high);
    const lit = look.cloud[k]! * mix(0.55, 1, 0.5 + 0.5 * near);
    out[k] = mix(air, lit, cover) + look.sun[k]! * (glow + disc * (1 - cover));
  }
  return out;
}

const made = new Map<SkyTime, DataTexture>();

/** The panorama as a texture for reflections, kept for the page. */
export function skyPanorama(time: SkyTime, width = 256): DataTexture {
  const known = made.get(time);
  if (known) return known;
  const height = width / 2;
  const data = new Float32Array(width * height * 4);
  for (let y = 0; y < height; y += 1) {
    const up = Math.sin(((y + 0.5) / height - 0.5) * Math.PI);
    for (let x = 0; x < width; x += 1) data.set([...skyColour(time, ((x + 0.5) / width) * 2 * Math.PI, up), 1], (y * width + x) * 4);
  }
  const texture = new DataTexture(data, width, height, RGBAFormat, FloatType);
  texture.mapping = EquirectangularReflectionMapping;
  texture.colorSpace = LinearSRGBColorSpace;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearFilter;
  texture.name = `mw-sky-${time}`;
  texture.needsUpdate = true;
  made.set(time, texture);
  return texture;
}
