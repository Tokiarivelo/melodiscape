/**
 * The air of an open-air world: one sky for everything that shows it. The dome, the haze over the mountains, the mirror of
 * the water, the light of the sun and the fog all read the same few colours, so noon is noon everywhere and a sunset
 * lights the walls from the side where the sun is. The weather view writes `AIR` once a picture; shaders share its uniforms.
 *
 * Clouds are pictures of real volumes (`scripts/sky/clouds.cjs`): red = light of the sun, green = light of the sky, blue =
 * how much they hide. They are coloured here, so one picture serves noon, sunset and moonlight. All values are linear.
 */
import { AT_THE_END } from '../shapes/draw-order';
import { templateHasCity } from '@/engine/city';
import { templateKeepsPlate } from '@/engine/town';
import type { WorldTemplate } from '@/engine/types';
import { Color, DataTexture, LinearFilter, LinearSRGBColorSpace, RepeatWrapping, TextureLoader, Vector3, type Texture } from 'three';

export type AirTime = 'day' | 'sunset' | 'night';
/** Does a world lie under a real sky? Polished worlds and towns on land; not the sea floor, nor the plate of the reference picture. */
export function underOpenSky(template: WorldTemplate): boolean {
  return template.fx.environment !== 'underwater' && !templateKeepsPlate(template) && (template.fx.material === 'polished' || templateHasCity(template));
}

type Rgb = readonly [number, number, number];

interface AirLook {
  readonly zenith: Rgb;
  readonly horizon: Rgb;
  /** Low sky on the side of the sun, and how strong it is. */
  readonly glow: Rgb;
  readonly glowing: number;
  /** Low sky on the other side (the pink belt over the shadow of the earth). */
  readonly far: Rgb;
  /** The disc and its halo. */
  readonly disc: Rgb;
  /** What the sun and the sky give to a cloud. */
  readonly cloudSun: Rgb;
  readonly cloudSky: Rgb;
  /** Light on the ground: sun, sky from above, light thrown back by the ground. */
  readonly sun: Rgb;
  readonly sunPower: number;
  readonly fill: Rgb;
  readonly ground: Rgb;
  readonly fillPower: number;
  readonly stars: number;
}

/** Measured on photographs of a clear noon, a sunset over water and a town under the moon, then set by eye in the app. */
export const AIR_LOOKS: Readonly<Record<AirTime, AirLook>> = {
  day: {
    zenith: [0.045, 0.15, 0.44], horizon: [0.47, 0.67, 0.86], glow: [0.95, 0.93, 0.86], glowing: 0.45, far: [0.45, 0.64, 0.85],
    disc: [1.0, 0.95, 0.84], cloudSun: [1.0, 0.96, 0.89], cloudSky: [0.4, 0.5, 0.64],
    sun: [1, 0.93, 0.8], sunPower: 4.2, fill: [0.55, 0.72, 1], ground: [0.42, 0.38, 0.31], fillPower: 1.35, stars: 0,
  },
  sunset: {
    zenith: [0.05, 0.085, 0.24], horizon: [0.62, 0.36, 0.3], glow: [1.0, 0.42, 0.11], glowing: 1, far: [0.42, 0.24, 0.36],
    disc: [1.0, 0.62, 0.28], cloudSun: [1.0, 0.44, 0.2], cloudSky: [0.27, 0.2, 0.32],
    sun: [1, 0.56, 0.27], sunPower: 3.8, fill: [0.5, 0.48, 0.78], ground: [0.38, 0.24, 0.18], fillPower: 1.05, stars: 0.12,
  },
  night: {
    zenith: [0.0035, 0.0065, 0.02], horizon: [0.022, 0.034, 0.075], glow: [0.05, 0.065, 0.11], glowing: 0.5, far: [0.02, 0.028, 0.06],
    disc: [0.75, 0.82, 0.95], cloudSun: [0.085, 0.1, 0.14], cloudSky: [0.016, 0.021, 0.036],
    sun: [0.62, 0.74, 1], sunPower: 0.6, fill: [0.35, 0.47, 0.9], ground: [0.16, 0.14, 0.2], fillPower: 0.45, stars: 1,
  },
};

/** The baked skies of `public/sky/clouds-<id>.webp`: how much cloud, and whether the sun stands high or low. */
export const CLOUD_IDS = ['fair-high', 'broken-high', 'fair-low', 'broken-low', 'heavy'] as const;
export type CloudId = (typeof CLOUD_IDS)[number];

const clear = new DataTexture(new Uint8Array([120, 150, 0, 255]), 1, 1);
clear.needsUpdate = true;

export const AIR = {
  /** Is the world shown now under a real sky (`underOpenSky`)? Else nothing here is used. */
  open: false,
  time: 'day' as AirTime,
  /** Towards the sun (or the moon). */
  sunDir: { value: new Vector3(-0.35, 0.6, -0.7).normalize() },
  zenith: { value: new Color() },
  horizon: { value: new Color() },
  glow: { value: new Color() },
  glowing: { value: 0 },
  far: { value: new Color() },
  disc: { value: new Color() },
  cloudSun: { value: new Color() },
  cloudSky: { value: new Color() },
  stars: { value: 0 },
  /** 1 = the disc shows, 0 = hidden by the weather. */
  shown: { value: 1 },
  flash: { value: 0 },
  cloudsA: { value: clear as Texture },
  cloudsB: { value: clear as Texture },
  cloudMix: { value: 0 },
  /** Slow turn of the clouds, radians. */
  drift: { value: 0 },
  sun: new Color(1, 1, 1),
  sunPower: 1,
  fill: new Color(1, 1, 1),
  ground: new Color(0.5, 0.5, 0.5),
  fillPower: 1,
  /** Mean colour of the low sky: what far things melt into. */
  haze: new Color(),
  /** Raised each time the light changes enough to be worth a new mirror. */
  version: 0,
};

const textures = new Map<CloudId, Texture>();
/** Asks for a picture of clouds (once a page); a clear sky stands in until it is there. */
export function clouds(id: CloudId): Texture {
  let texture = textures.get(id);
  if (!texture) {
    texture = new TextureLoader().load(`/sky/clouds-${id}.webp`);
    texture.colorSpace = LinearSRGBColorSpace;
    texture.wrapS = RepeatWrapping;
    texture.generateMipmaps = false;
    texture.minFilter = LinearFilter;
    textures.set(id, texture);
  }
  return ((texture.image as { width?: number } | undefined)?.width ?? 0) > 0 ? texture : clear;
}

const step = (a: number, b: number, x: number): number => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** Which two pictures of clouds stand for a cover (0 to 1), and the share of the second. Pure. */
export function cloudPair(cover: number, time: AirTime): { a: CloudId; b: CloudId; mix: number } {
  const [fair, broken]: [CloudId, CloudId] = time === 'sunset' ? ['fair-low', 'broken-low'] : ['fair-high', 'broken-high'];
  if (cover < 0.6) return { a: fair, b: broken, mix: step(0.2, 0.6, cover) };
  return { a: broken, b: 'heavy', mix: step(0.6, 0.92, cover) };
}

const tmp = new Color();
const grey = new Color();
/** Sets the air of one moment. `cover` 0 to 1, `storm` 0 to 1; `tint` = low sky of a fantasy palette, taken for `tinted` of the mix. */
export function setAir(time: AirTime, sunDir: Vector3, cover: number, storm: number, flash: number, drift: number, tint?: Color, tinted = 0): void {
  const look = AIR_LOOKS[time];
  const dull = Math.min(1, step(0.55, 1, cover) * 0.85 + storm * 0.5);
  const dark = 1 - 0.55 * storm - 0.25 * step(0.7, 1, cover);
  const set = (to: Color, c: Rgb, share = 1): Color => {
    to.setRGB(c[0], c[1], c[2]);
    const l = to.r * 0.3 + to.g * 0.6 + to.b * 0.1;
    return to.lerp(grey.setRGB(l * 0.93, l, l * 1.07), dull * share).multiplyScalar(dark);
  };
  if (time !== AIR.time || Math.abs(AIR.sunDir.value.dot(sunDir) - 1) > 0.002) AIR.version += 1;
  AIR.time = time;
  AIR.sunDir.value.copy(sunDir).normalize();
  set(AIR.zenith.value, look.zenith);
  set(AIR.horizon.value, look.horizon);
  set(AIR.glow.value, look.glow);
  set(AIR.far.value, look.far);
  if (tint && tinted > 0) {
    const l = Math.max(AIR.horizon.value.r, AIR.horizon.value.g, AIR.horizon.value.b) / Math.max(1e-3, tint.r, tint.g, tint.b);
    tmp.copy(tint).multiplyScalar(l);
    AIR.horizon.value.lerp(tmp, tinted);
    AIR.far.value.lerp(tmp, tinted);
    AIR.zenith.value.lerp(tmp.multiplyScalar(0.35), tinted * 0.6);
  }
  AIR.glowing.value = look.glowing * (1 - dull);
  AIR.disc.value.setRGB(...look.disc);
  set(AIR.cloudSun.value, look.cloudSun);
  set(AIR.cloudSky.value, look.cloudSky);
  AIR.stars.value = look.stars * (1 - dull);
  AIR.shown.value = 1 - dull;
  AIR.flash.value = flash;
  AIR.drift.value = drift;
  const pair = cloudPair(cover, time);
  AIR.cloudsA.value = clouds(pair.a);
  AIR.cloudsB.value = pair.mix > 0.001 ? clouds(pair.b) : AIR.cloudsA.value;
  AIR.cloudMix.value = pair.mix;
  set(AIR.sun, look.sun, 0.6);
  AIR.sunPower = look.sunPower * (1 - 0.82 * dull);
  set(AIR.fill, look.fill, 0.7);
  AIR.ground.setRGB(...look.ground);
  AIR.fillPower = look.fillPower * (1 + 0.5 * dull) * dark + flash * 2;
  AIR.haze.copy(AIR.horizon.value).lerp(AIR.glow.value, 0.22 * AIR.glowing.value).lerp(AIR.far.value, 0.2);
}

/** The film of `mwFilm`, for a colour that goes straight to the screen (the fog). */
export function film(c: Color): Color {
  const l = c.r * 0.3 + c.g * 0.6 + c.b * 0.1;
  const one = (v: number): number => {
    const x = Math.max(0, l + (v - l) * 1.12);
    return Math.min(x, 0.72) + 0.28 * (1 - Math.exp(-Math.max(0, x - 0.72) / 0.34));
  };
  return c.setRGB(one(c.r), one(c.g), one(c.b));
}

/** The uniforms a shader needs for `AIR_GLSL` (shared objects: written once, read by all). */
export const airUniforms = () => ({
  uAirSun: AIR.sunDir, uAirZenith: AIR.zenith, uAirHorizon: AIR.horizon, uAirGlow: AIR.glow, uAirGlowing: AIR.glowing, uAirFar: AIR.far, uAirDisc: AIR.disc,
  uAirCloudSun: AIR.cloudSun, uAirCloudSky: AIR.cloudSky, uAirShown: AIR.shown, uAirFlash: AIR.flash, uAirCloudsA: AIR.cloudsA, uAirCloudsB: AIR.cloudsB, uAirCloudMix: AIR.cloudMix, uAirDrift: AIR.drift,
});

/** For materials with `toneMapped: false`. `mwAir(dir)`: the clear sky; `mwAirCloud(sky, dir)`: with its clouds; `mwAirHaze(c, dir, share)`: a far thing in the air. */
export const AIR_GLSL = /* glsl */ `
uniform vec3 uAirSun, uAirZenith, uAirHorizon, uAirGlow, uAirFar, uAirDisc, uAirCloudSun, uAirCloudSky;
uniform float uAirGlowing, uAirShown, uAirFlash, uAirCloudMix, uAirDrift;
uniform sampler2D uAirCloudsA, uAirCloudsB;
vec3 mwAir(vec3 d) {
  float h = max(d.y, 0.0), mu = dot(d, uAirSun);
  vec2 f = normalize(d.xz + vec2(1e-5, 0.0)), s = normalize(uAirSun.xz + vec2(1e-5, 0.0));
  float side = dot(f, s) * 0.5 + 0.5;
  vec3 low = mix(uAirFar, uAirHorizon, smoothstep(0.0, 0.7, side));
  vec3 c = mix(low, uAirZenith, 1.0 - exp(-h * 2.9));
  float near = pow(max(mu, 0.0), 3.0) * 0.35 + pow(side, 4.0) * exp(-h * 7.0) * 0.9;
  c = mix(c, uAirGlow, clamp(near * uAirGlowing, 0.0, 0.92));
  float m = max(mu, 0.0);
  return c + uAirDisc * uAirShown * (0.05 * pow(m, 12.0) + 0.16 * pow(m, 90.0) + 0.5 * pow(m, 1400.0));
}
vec4 mwAirCloudAt(vec3 d) {
  float a = atan(d.z, d.x) - atan(uAirSun.z, uAirSun.x);
  vec2 uv = vec2(a / 6.2831853 - 0.25 + uAirDrift / 6.2831853, pow(clamp(d.y, 0.0008, 0.9995), 0.6));
  vec3 t = mix(textureLod(uAirCloudsA, uv, 0.0).rgb, textureLod(uAirCloudsB, uv, 0.0).rgb, uAirCloudMix);
  return vec4(uAirCloudSun * t.r * t.r * 2.5 + uAirCloudSky * t.g, t.b);
}
vec3 mwAirCloud(vec3 sky, vec3 d) {
  vec4 k = mwAirCloudAt(d);
  float haze = exp(-max(d.y, 0.0) * 13.0); // the farthest clouds melt into the low sky
  return mix(sky, mix(k.rgb, sky, haze * 0.85), k.a * smoothstep(-0.005, 0.03, d.y));
}
/** The film: colours a little richer, a soft shoulder under white. Sky, water and mountains are developed here, not by the renderer (\`toneMapped: false\`), so a sky keeps its blue. */
vec3 mwFilm(vec3 c) { c = max(mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 1.12), vec3(0.0)); vec3 over = max(c - 0.72, vec3(0.0)); return min(c, vec3(0.72)) + 0.28 * (1.0 - exp(-over / 0.34)); }
vec3 mwAirHaze(vec3 c, vec3 d, float share) { return mix(c, mwAir(normalize(vec3(d.x, max(d.y, 0.0) * 0.4 + 0.015, d.z))), share); }
`;

export const SKY_DOME_VERTEX = /* glsl */ `
varying vec3 vDir;
void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); ${AT_THE_END} }`;

/** The whole sky, seen from inside a sphere: air, disc of the sun or of the moon with its seas, stars and the milky way, clouds. */
export const SKY_DOME_FRAGMENT = /* glsl */ `
${AIR_GLSL}
uniform float uAirStars;
varying vec3 vDir;
float mwSh(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float mwSn(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(mwSh(i), mwSh(i + vec3(1,0,0)), f.x), mix(mwSh(i + vec3(0,1,0)), mwSh(i + vec3(1,1,0)), f.x), f.y), mix(mix(mwSh(i + vec3(0,0,1)), mwSh(i + vec3(1,0,1)), f.x), mix(mwSh(i + vec3(0,1,1)), mwSh(i + vec3(1,1,1)), f.x), f.y), f.z); }
vec3 mwStars(vec3 d, float cells, float share) {
  vec3 p = d * cells, i = floor(p); float r = mwSh(i);
  vec3 at = 0.25 + 0.5 * vec3(mwSh(i + 3.1), mwSh(i + 7.7), mwSh(i + 13.3));
  float size = 0.16 * (0.5 + 0.5 * mwSh(i + 21.0)), away = length(fract(p) - at);
  float w = max(size, fwidth(p.x) + fwidth(p.y));
  vec3 tint = mix(vec3(1.0, 0.82, 0.66), vec3(0.72, 0.83, 1.0), mwSh(i + 5.0));
  return tint * step(1.0 - share, r) * smoothstep(w, 0.0, away) * (size * size) / (w * w) * pow(mwSh(i + 9.0), 3.0) * 1.6;
}
void main() {
  vec3 d = normalize(vDir);
  vec3 c = mwAir(d);
  if (uAirStars > 0.01 && d.y > 0.0) {
    float clear = uAirStars * smoothstep(0.02, 0.35, d.y);
    vec3 pole = normalize(vec3(0.55, 0.35, 0.76));
    float way = exp(-pow(dot(d, pole) * 4.2, 2.0)), dust = mwSn(d * 6.0) * 0.6 + mwSn(d * 17.0) * 0.4;
    c += clear * (mwStars(d, 130.0, 0.05 + 0.10 * way) + mwStars(d.zxy, 60.0, 0.02) * 1.7);
    c += clear * way * vec3(0.05, 0.052, 0.07) * smoothstep(0.32, 0.85, dust);
  }
  float mu = dot(d, uAirSun);
  float edge = uAirStars > 0.5 ? 0.99985 : 0.99990; // about half a degree across, a little larger than life
  float w = fwidth(mu) + 0.000012, disc = smoothstep(edge - w, edge + w, mu) * uAirShown;
  vec3 face = uAirDisc * (uAirStars > 0.5 ? 0.72 + 0.4 * mwSn((d - uAirSun) * 260.0 + 4.0) : 4.0);
  c = mix(c, face, disc);
  c = mwAirCloud(c, d);
  c = mix(c, uAirHorizon, smoothstep(0.0, -0.08, d.y) * 0.6);
  c += vec3(0.55, 0.62, 0.8) * uAirFlash * (0.4 + 0.6 * smoothstep(0.0, 0.5, d.y));
  c = mwFilm(c) + 3.0 * disc * uAirDisc; // only the disc is bright enough for the glow of the lens
  c += (mwSh(vec3(gl_FragCoord.xy, 1.0)) - 0.5) / 255.0 * max(0.15, max(c.r, c.b)); // no bands in a smooth sky
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

export const skyDomeUniforms = () => ({ ...airUniforms(), uAirStars: AIR.stars });
