/**
 * The fog of an open-air world (docs/game-dev-terms.md, term 10): what is far takes the colour of the sky *behind it*, gold towards a
 * low sun, blue on the other side, and a thin layer lies on the ground, thicker in the evening and in the rain. The colour
 * is the one of the dome, the mountains and the open land (`AIR`), so a tower melts into its own sky and no edge shows.
 *
 * It takes the place of three's fog in every material that already has one: the shader chunks are completed once, and the
 * values travel in one array shared by all of them. A few operations a pixel, no pass: the headset has it too. Where no sky
 * is open (`uMwAir[0].w` = 0: the sea floor, the plate, the viewers) the fog of three answers as before.
 */
import { ShaderChunk, ShaderLib } from 'three';
import { AIR, type AirTime } from './air';
import { LOOK } from './look';

/** Distance (metres) at which the clear air hides two thirds of a thing: the open land has 1500 (`open-ground.ts`). */
export const CLEAR_AIR_M: Readonly<Record<AirTime, number>> = { day: 1300, sunset: 1000, night: 1500 };
/** Height (metres) at which the layer on the ground is three times thinner. */
export const LAYER_HEIGHT_M = 26;
/** Share of the light lost in a metre of that layer, at the ground. */
export const LAYER: Readonly<Record<AirTime, number>> = { day: 1 / 1900, sunset: 1 / 620, night: 1 / 900 };
const LAYER_RAIN = 1 / 260;

const ROWS = 7;
/** Rows of four: sun + on, zenith + clear air, horizon + layer, glow + glowing, far + height of the layer, disc + shown, ground height. */
const values = new Float32Array(ROWS * 4);

const VERTEX_PARS = /* glsl */ `
#ifdef USE_FOG
varying vec3 vMwFar;
#endif`;
const VERTEX = /* glsl */ `
#ifdef USE_FOG
vMwFar = mvPosition.xyz * mat3(viewMatrix); // from the eye to the point, in the world
#endif`;
const FRAGMENT_PARS = /* glsl */ `
#ifdef USE_FOG
varying vec3 vMwFar;
uniform vec4 uMwAir[${ROWS}];
vec3 mwFarSky(vec3 d) { // the low sky of \`mwAir\` (air.ts)
  float h = max(d.y, 0.0) * 0.4 + 0.015, mu = max(dot(d, uMwAir[0].xyz), 0.0);
  float side = dot(normalize(d.xz + vec2(1e-5, 0.0)), normalize(uMwAir[0].xz + vec2(1e-5, 0.0))) * 0.5 + 0.5;
  vec3 c = mix(mix(uMwAir[4].xyz, uMwAir[2].xyz, smoothstep(0.0, 0.7, side)), uMwAir[1].xyz, 1.0 - exp(-h * 2.9));
  c = mix(c, uMwAir[3].xyz, clamp((mu * mu * mu * 0.35 + side * side * side * side * exp(-h * 7.0) * 0.9) * uMwAir[3].w, 0.0, 0.92));
  c += uMwAir[5].xyz * uMwAir[5].w * 0.05 * pow(mu, 12.0);
  c = max(mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 1.12), vec3(0.0));
  return min(c, vec3(0.72)) + 0.28 * (1.0 - exp(-max(c - 0.72, vec3(0.0)) / 0.34)); // the film of the sky
}
float mwFarShare(vec3 way) {
  float far = length(way), e0 = max(cameraPosition.y - uMwAir[6].x, 0.0) / uMwAir[4].w, e1 = max(cameraPosition.y - uMwAir[6].x + way.y, 0.0) / uMwAir[4].w;
  float rise = e1 - e0, layer = abs(rise) < 1e-3 ? exp(-e0) : (exp(-e0) - exp(-e1)) / rise;
  return 1.0 - exp(-pow(far * uMwAir[1].w, 1.15) - far * uMwAir[2].w * layer);
}
#endif`;
const fragment = (old: string): string => /* glsl */ `
#ifdef USE_FOG
if (uMwAir[0].w > 0.5) {
  gl_FragColor.rgb = mix(gl_FragColor.rgb, linearToOutputTexel(vec4(mwFarSky(normalize(vMwFar)), 1.0)).rgb, mwFarShare(vMwFar));
} else {
${old}
}
#endif`;

let installed = false;
/** Completes the shaders of three, once a page. Before the first program is built. */
export function installAirFog(): void {
  if (installed) return;
  installed = true;
  ShaderChunk.fog_pars_vertex += VERTEX_PARS;
  ShaderChunk.fog_vertex += VERTEX;
  ShaderChunk.fog_pars_fragment += FRAGMENT_PARS;
  ShaderChunk.fog_fragment = fragment(ShaderChunk.fog_fragment);
  // The shadow of the sun ends softly at the edge of its map, out in the open only (the box follows the viewer).
  ShaderChunk.shadowmap_pars_fragment += /* glsl */ `
#if defined(USE_SHADOWMAP) && defined(USE_FOG)
float mwShadowEdge(float lit, vec4 at) { vec2 e = abs(at.xy / at.w - 0.5); return uMwAir[0].w > 0.5 ? mix(lit, 1.0, smoothstep(0.40, 0.495, max(e.x, e.y))) : lit; }
#define getShadow(a, b, c, d, e, f) mwShadowEdge(getShadow(a, b, c, d, e, f), f)
#endif`;
  const libraries = ShaderLib as unknown as Record<string, { uniforms: Record<string, { value: unknown }> } | undefined>;
  // three copies the uniforms of a library for each material but keeps a typed array as it is: one write serves them all.
  for (const name of ['basic', 'lambert', 'phong', 'standard', 'physical', 'toon', 'points', 'sprite', 'shadow']) {
    const library = libraries[name];
    if (library) library.uniforms.uMwAir = { value: values };
  }
}

/** The values of this picture. `metres`: is the world at its size (a table-top world has no far)? `wet` 0 to 1; `boost`: how much farther one sees from high up. */
export function syncAirFog(metres: boolean, wet: number, boost: number, ground = 0): void {
  const on = LOOK.air && AIR.open && metres;
  const far = Math.max(1, boost);
  const row = (n: number, c: { r: number; g: number; b: number }, w: number): void => {
    values.set([c.r, c.g, c.b, w], n * 4);
  };
  const sun = AIR.sunDir.value;
  values.set([sun.x, sun.y, sun.z, on ? 1 : 0], 0);
  row(1, AIR.zenith.value, 1 / (CLEAR_AIR_M[AIR.time] * far));
  row(2, AIR.horizon.value, (LAYER[AIR.time] + (LAYER_RAIN - LAYER[AIR.time]) * Math.min(1, Math.max(0, wet)) * 0.6) / far);
  row(3, AIR.glow.value, AIR.glowing.value);
  row(4, AIR.far.value, LAYER_HEIGHT_M);
  row(5, AIR.disc.value, AIR.shown.value);
  values[24] = ground;
}

/** For the tests: the array every shader reads. */
export const airFogValues: Readonly<Float32Array> = values;
