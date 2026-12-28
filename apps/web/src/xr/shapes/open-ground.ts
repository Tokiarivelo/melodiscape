/**
 * The open land between a town and its mountains: meadows, dry patches, ploughed and mown fields with their hedges, lit by the sun of
 * the hour and lost in the air (`lighting/air.ts`). A landscape of the viewer may lay its photographed tile on it (`map`).
 */
import { Color, DoubleSide, MeshBasicMaterial } from 'three';
import { AIR, AIR_GLSL, airUniforms } from '../lighting/air';
import { GROUND_GLSL } from './ground-glsl';
import { soilTexture } from './soil-texture';

/** Light of the hour on flat ground: the unlit grounds multiply their colour by it. */
/** The shadow of the worlds without a sky of their own: 35 % darker on the screen. */
const PLAIN_SHADE = 0.65 ** 2.2;
export const GROUND_LIGHT = { value: new Color(1, 1, 1) };
/** What is left of that light where the sun does not come, by colour: blue at noon, violet in the evening. Linear. */
export const GROUND_SHADE = { value: new Color(PLAIN_SHADE, PLAIN_SHADE, PLAIN_SHADE) };
/** Light that comes back from the walls and the ground around, as a share of the sun. */
const BOUNCE = 0.07;
export function syncGroundLight(open: boolean): void {
  if (!open) {
    GROUND_LIGHT.value.setRGB(1, 1, 1);
    GROUND_SHADE.value.setRGB(PLAIN_SHADE, PLAIN_SHADE, PLAIN_SHADE);
    return;
  }
  const up = Math.max(0.3, AIR.sunDir.value.y);
  const k = 0.38;
  GROUND_LIGHT.value.setRGB(
    k * (AIR.sun.r * AIR.sunPower * up + AIR.fill.r * AIR.fillPower),
    k * (AIR.sun.g * AIR.sunPower * up + AIR.fill.g * AIR.fillPower),
    k * (AIR.sun.b * AIR.sunPower * up + AIR.fill.b * AIR.fillPower),
  );
  const left = (sun: number, sky: number): number => (sky * AIR.fillPower + BOUNCE * sun * AIR.sunPower * up) / (sun * AIR.sunPower * up + sky * AIR.fillPower);
  const [r, g, b] = [left(AIR.sun.r, AIR.fill.r), left(AIR.sun.g, AIR.fill.g), left(AIR.sun.b, AIR.fill.b)];
  const grey = 0.3 * r + 0.55 * g + 0.15 * b;
  // The eye gets used to the blue of a shadow: half of it is left, or asphalt in the evening is navy.
  GROUND_SHADE.value.setRGB((r + grey) / 2, (g + grey) / 2, (b + grey) / 2);
}

export function openGroundMaterial(farmed: boolean): MeshBasicMaterial {
  const material = new MeshBasicMaterial({ vertexColors: true, side: DoubleSide, toneMapped: false, fog: false });
  material.defines = farmed ? { MW_FARMED: '' } : {};
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, airUniforms(), { uGroundLight: GROUND_LIGHT, uMwSoil: { value: soilTexture() } });
    shader.vertexShader = 'varying vec3 vMwW;\n' + shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvMwW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = `varying vec3 vMwW;\nuniform vec3 uGroundLight;\n${AIR_GLSL}\n${GROUND_GLSL}\n` + shader.fragmentShader
      .replace('#include <color_fragment>', `#include <color_fragment>
#ifndef USE_MAP
vec2 at = vMwW.xz; // metres
#ifdef MW_FARMED
{ // fields: leaning strips cut by hedges, each with its own crop
  vec2 q = mat2(0.94, 0.34, -0.34, 0.94) * at / vec2(88.0, 52.0); q.x += 0.5 * mod(floor(q.y), 2.0) + 0.25 * mwGn(q * 0.7);
  vec2 id = floor(q), in_ = abs(fract(q) - 0.5); float pick = mwGh(id), w = max(fwidth(q.x), fwidth(q.y));
  vec3 crop = pick < 0.34 ? vec3(0.13, 0.20, 0.05) : pick < 0.55 ? vec3(0.33, 0.27, 0.10) : pick < 0.7 ? vec3(0.17, 0.115, 0.07) : pick < 0.8 ? vec3(0.46, 0.38, 0.05) : vec3(0.10, 0.17, 0.05);
  float rows = sin(dot(at, vec2(0.94, 0.34)) * 2.2) * (1.0 - smoothstep(0.4, 1.2, length(fwidth(at * 2.2))));
  crop *= 1.0 + 0.16 * rows + 0.5 * mwGn(at / 23.0) + 0.3 * mwGn(at / 5.0);
  float hedge = smoothstep(0.47 - w, 0.47 + w, max(in_.x, in_.y)) * step(0.25, mwGh(id + 7.0));
  float far = smoothstep(90.0, 170.0, length(at)) * smoothstep(0.38, 0.55, mwGn(at / 240.0) + 0.5);
  diffuseColor.rgb = mix(diffuseColor.rgb, mix(crop, vec3(0.035, 0.06, 0.022), hedge), far);
}
#endif
diffuseColor.rgb = mwGround(diffuseColor.rgb, at / 10.0);
diffuseColor.rgb *= 1.0 + 0.35 * mwGn(at / 61.0) + 0.3 * mwGn(at / 19.0);
#endif
diffuseColor.rgb *= uGroundLight;
{ vec3 v = vMwW - cameraPosition; float far = length(v); diffuseColor.rgb = mwFilm(mwAirHaze(diffuseColor.rgb, v / far, 1.0 - exp(-pow(far / 1500.0, 1.15)))); }`);
  };
  material.customProgramCacheKey = () => `mw-open-ground-v5${farmed ? '-farmed' : ''}`;
  return material;
}
