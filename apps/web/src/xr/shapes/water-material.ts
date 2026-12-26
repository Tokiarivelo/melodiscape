/**
 * Water of the lakes, rivers and the sea. In an open-air world it is a mirror of the very sky above it (`lighting/air.ts`: its clouds,
 * its sunset), broken by wind waves of six sizes, green and deep where one looks down, with the road of the sun on it; far away the waves
 * are too small to be seen and draw the reflections out instead. Rings spread from the feet of a wading viewer. The snow landscape freezes it.
 * Positions are plate metres in the mesh's frame (`vMwPlate`).
 */
import { Color, Vector3, type MeshBasicMaterial } from 'three';
import { domeStore } from '../dome-store';
import { waterState } from '../water-store';
import { AIR, AIR_GLSL, airUniforms } from '../lighting/air';
import { revealMaterial } from './reveal-material';

/** Light on every water of the page; `air` 1 in an open-air world (it mirrors the real sky), 0 on a plate world. */
const WATER_LIGHT = { sun: { value: new Color(1, 1, 1) }, sky: { value: new Color(0.5, 0.6, 0.8) }, air: { value: 0 } };
export function setWaterAir(open: boolean): void {
  WATER_LIGHT.air.value = open ? 1 : 0;
}

/** Wind waves in six sizes, 14 m to 0.35 m, each with its own way and speed (deep water: speed grows with the root of the length).
 *  A size finer than a pixel is not drawn but counted in `w`: far water gets rough and shines wide instead of shimmering. */
const WAVES_GLSL = /* glsl */ `
float mwWh(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec3 mwWn(vec2 p) { vec2 i = floor(p), f = fract(p), u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  float a = mwWh(i), b = mwWh(i + vec2(1, 0)), c = mwWh(i + vec2(0, 1)), d = mwWh(i + vec2(1, 1));
  return vec3(du * (vec2(b - a, c - a) + (a - b - c + d) * u.yx), a + (b - a) * u.x + (c - a) * u.y + (a - b - c + d) * u.x * u.y - 0.5); }
vec4 mwWaves(vec2 at, float t) {
  vec4 o = vec4(0.0); float size = 14.0, slope = 0.050, turn = 0.5, gust = 0.55 + 0.9 * (mwWn(at / 60.0 + t * 0.02).z + 0.5);
  for (int k = 0; k < 6; k++) {
    float s = sin(turn), c = cos(turn); mat2 m = mat2(c, s, -s, c);
    vec2 q = m * at / size * vec2(1.0, 0.45); q.x += t * 0.55 / sqrt(size);
    float w = length(fwidth(q)), seen = 1.0 - smoothstep(0.3, 0.9, w), k2 = slope * (k > 2 ? gust : 1.0);
    vec3 n = mwWn(q);
    o.xy += (n.xy * vec2(1.0, 0.45)) * m * k2 * seen; o.z += n.z * seen * size * 0.07; o.w += k2 * k2 * (1.0 - seen) * 1.4;
    size *= 0.48; slope *= 1.06; turn += 1.13;
  }
  return o;
}
`;

/** Surf (`d`: metres to the water line): crests roll in and break, the last wash runs up the sand. */
const SURF_GLSL = /* glsl */ `
float mwSurf(vec2 at, float d, float t) {
  float bend = mwWn(at / 17.0).z * 1.5 + mwWn(at / 5.3).z * 0.5, w = fwidth(d);
  float lace = smoothstep(0.02, 0.30, mwWn(at / 0.9 + vec2(t * 0.13, -t * 0.09)).z + 0.6 * mwWn(at / 0.31 - t * 0.11).z + 0.12);
  float f = fract((d + 1.35 * t) / 7.5 + bend * 0.42), near = smoothstep(19.0, 5.0, d + bend * 5.0);
  float crest = smoothstep(0.0, 0.06, f) * (1.0 - smoothstep(0.07, 0.17, f)), trail = smoothstep(0.08, 0.14, f) * (1.0 - smoothstep(0.16, 0.75, f));
  float roll = near * (crest + trail * lace * 0.75);
  roll = mix(roll, near * 0.28, smoothstep(1.2, 3.8, w));
  float reach = 1.1 + 0.9 * sin(t * 0.55 + bend * 2.4), wash = smoothstep(reach + 0.5, reach - 0.2, d) * mix(lace, 1.0, 0.35);
  return clamp(max(roll, wash * smoothstep(3.0, 0.8, w)), 0.0, 1.0);
}
`;

/** `surf`: the sea of an island, whose geometry carries `aShore` (distance to the water line, plate units). */
export function waterMaterial(parameters: ConstructorParameters<typeof MeshBasicMaterial>[0] = {}, surf = false): MeshBasicMaterial {
  const material = revealMaterial({ toneMapped: false, ...parameters });
  if (surf) material.defines = { ...material.defines, MW_SURF: '' };
  const uTime = { value: 0 };
  const uWalker = { value: new Vector3() };
  const uFrozen = { value: 0 };
  (material.userData as Record<string, unknown>).water = { time: uTime, walker: uWalker, frozen: uFrozen };
  const reveal = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    reveal.call(material, shader, renderer);
    shader.uniforms.uTime = uTime;
    shader.uniforms.uWalker = uWalker;
    shader.uniforms.uFrozen = uFrozen;
    Object.assign(shader.uniforms, airUniforms(), { uWaterSun: WATER_LIGHT.sun, uWaterSky: WATER_LIGHT.sky, uWaterAir: WATER_LIGHT.air });
    shader.vertexShader =
      'varying vec3 vMwView;\n' + (surf ? 'attribute float aShore;\nvarying float vMwShore;\n' : '') +
      shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (surf ? 'vMwShore = aShore;\n' : '') + 'vMwView = (modelMatrix * vec4(transformed, 1.0)).xyz - cameraPosition;');
    shader.fragmentShader =
      `uniform float uTime;\nuniform vec3 uWalker;\nuniform float uFrozen;\nuniform vec3 uWaterSun, uWaterSky;\nuniform float uWaterAir;\nvarying vec3 vMwView;\n${AIR_GLSL}\n${WAVES_GLSL}${surf ? 'varying float vMwShore;\n' + SURF_GLSL : ''}` +
      shader.fragmentShader
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
vec3 mwV = normalize(vMwView);
vec2 mwP = vMwPlate, mwAt = mwP * 10.0; // real metres
float mwFar = length(vMwView);
vec4 mwW = mwWaves(mwAt, uTime * (1.0 - uFrozen)); // slope, height, slopes too fine to be drawn
vec2 mwTilt = mwW.xy;
float mwD = distance(mwP, uWalker.xy);
float mwRing = sin(mwD * 60.0 - uTime * 5.0) * exp(-mwD * 4.0) * uWalker.z;
mwTilt += normalize(mwP - uWalker.xy + 1e-4) * mwRing * 0.25;
vec3 mwN = normalize(vec3(-mwTilt.x, 1.0, -mwTilt.y));
float mwGraze = max(dot(mwN, -mwV), 0.02);
float mwFres = 0.02 + 0.98 * pow(1.0 - mwGraze, 5.0) / (1.0 + 6.0 * mwW.w);
vec3 mwMir = reflect(mwV, mwN);
mwMir.y = abs(mwMir.y) + mwW.w * 0.9; mwMir = normalize(mwMir); // far water mirrors a higher piece of sky, drawn out by its waves
vec3 mwBody = diffuseColor.rgb;
if (uWaterAir > 0.5) {
  vec3 mwMirror = mwAirCloud(mwAir(mwMir), mwMir);
  // green and deep under one's feet, light through the crests
  mwBody = diffuseColor.rgb * mix(vec3(0.13, 0.34, 0.36), vec3(0.20, 0.42, 0.40), clamp(mwW.z + 0.5, 0.0, 1.0));
  mwBody *= (uWaterSun * max(uAirSun.y, 0.05) + uWaterSky) * 0.55;
  mwBody += uWaterSun * diffuseColor.rgb * vec3(0.05, 0.16, 0.12) * pow(max(dot(mwV, uAirSun) * 0.5 + 0.5, 0.0), 4.0) * smoothstep(0.1, 0.9, mwW.z);
  float mwShown = clamp(mwFres, 0.0, 1.0);
#ifdef MW_SURF
  float mwOff = max(vMwShore * 10.0, 0.0); // metres to the water line
  vec3 mwDay = (uWaterSun * max(uAirSun.y, 0.05) + uWaterSky) * 0.55;
  mwBody = mix(mwBody, diffuseColor.rgb * vec3(0.42, 0.78, 0.74) * mwDay * (0.9 + 0.5 * mwW.z), exp(-mwOff / 34.0)); // the sand shines through
#endif
  diffuseColor.rgb = mix(mwBody, mwMirror, mwShown);
  // the road of the sun on the water: how many small mirrors face it
  vec3 mwH = normalize(uAirSun - mwV);
  float mwS = 0.0016 + mwW.w * 0.9, mwT = dot(mwH.xz / mwH.y - vec2(-mwTilt.x, -mwTilt.y), mwH.xz / mwH.y - vec2(-mwTilt.x, -mwTilt.y));
  float mwGlint = exp(-mwT / mwS) / mwS * 0.012;
  mwGlint *= 0.35 + 1.3 * mwWh(floor(mwAt * 6.0) + floor(uTime * 7.0));
  diffuseColor.rgb += uWaterSun * uAirDisc * uAirShown * min(mwGlint, 5.0) * (0.15 + mwFres);
#ifdef MW_SURF
  float mwFoam = mwSurf(mwAt, vMwShore * 10.0, uTime * (1.0 - uFrozen));
  diffuseColor.rgb = mix(diffuseColor.rgb, (uWaterSun * max(uAirSun.y, 0.08) + uWaterSky) * 0.95, mwFoam);
  diffuseColor.a = max(max(mix(0.12, 1.0, smoothstep(0.0, 13.0, vMwShore * 10.0)), mwShown), mwFoam);
#endif
  diffuseColor.rgb = mwFilm(mwAirHaze(diffuseColor.rgb, mwV, 1.0 - exp(-pow(mwFar / 1500.0, 1.2))));
} else {
  vec3 mwSky = vec3(0.46, 0.7, 0.84);
#ifdef USE_FOG
  mwSky = mix(mwSky, fogColor, 0.22);
#endif
  diffuseColor.rgb = mix(mwBody * vec3(0.5, 0.74, 0.86), mwSky * (0.92 + 0.12 * mwW.z), mwFres);
}
if (uFrozen > 0.5) {
  float mwCrack = 1.0 - smoothstep(0.0, 0.02, min(abs(sin(mwP.x * 37.0 + sin(mwP.y * 29.0) * 2.0)), abs(sin(mwP.y * 31.0 - sin(mwP.x * 23.0) * 2.0))));
  vec3 mwIce = vec3(0.83, 0.91, 0.97) * (1.0 - 0.18 * mwCrack);
  diffuseColor.rgb = mix(mwIce, uWaterAir > 0.5 ? mwAir(mwMir) : vec3(0.46, 0.7, 0.84), mwFres * 0.35);
}`,
        )
        .replace('#include <fog_fragment>', '#ifdef USE_FOG\nif (uWaterAir < 0.5) gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, smoothstep(fogNear, fogFar, vFogDepth));\n#endif');
  };
  material.customProgramCacheKey = () => `mw-city-water-v4${surf ? '-surf' : ''}`;
  return material;
}

/** Call from the water mesh's `onBeforeRender`: copies the shared state into the material's uniforms. */
export function syncWater(material: MeshBasicMaterial): void {
  const uniforms = (material as unknown as { userData: { water?: { time: { value: number }; walker: { value: Vector3 }; frozen: { value: number } } } }).userData.water;
  if (!uniforms) return;
  uniforms.time.value = waterState.time;
  WATER_LIGHT.sun.value.copy(AIR.sun).multiplyScalar(AIR.sunPower * 0.32);
  WATER_LIGHT.sky.value.copy(AIR.fill).multiplyScalar(AIR.fillPower * 0.4);
  uniforms.frozen.value = domeStore.settings.landscape === 'snow' ? 1 : 0; // the snow landscape freezes every lake and river
  uniforms.walker.value.set(waterState.walkerX, waterState.walkerZ, waterState.walking);
}
