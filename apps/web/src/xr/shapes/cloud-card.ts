/**
 * The small clouds over a town (kind `cloud`) in the worlds under a real sky: a cloud is a volume, not a body, so each is a picture of a
 * marched volume (`scripts/sky/cumulus.glsl`) on a card that faces the viewer and is coloured by the same `AIR` as the sky behind it.
 * Four clouds, each lit from the front and from behind; the card is mirrored when the sun stands on the other side.
 */
import { LinearSRGBColorSpace, PlaneGeometry, ShaderMaterial, TextureLoader, type Texture } from 'three';
import { AIR_GLSL, airUniforms } from '../lighting/air';
import { MW_INSTANCE_GLSL } from './instance-glsl';

const URL = '/sky/clouds-cumulus.webp';
/** Share of its cell that a cloud fills across: the card is that much wider than the cloud. */
const FILLED = 0.72;
/** The kind was sized for a toy over a table; the smallest cloud of a fair day is 80 m across. */
export const CLOUD_GROW = 2.7;

/** A card two wide for one high, its flat base at 0: `width` is that of the cloud itself. */
export function cloudCardGeometry(width: number): PlaneGeometry {
  const across = width / FILLED;
  const card = new PlaneGeometry(across, across / 2);
  card.translate(0, across * 0.15, 0);
  return card;
}

let sheet: Texture | null = null;

export function cloudCardMaterial(): ShaderMaterial {
  if (!sheet) {
    sheet = new TextureLoader().load(URL);
    sheet.colorSpace = LinearSRGBColorSpace;
  }
  return new ShaderMaterial({
    name: 'cloud-card',
    uniforms: { ...airUniforms(), uSheet: { value: sheet } },
    transparent: true,
    depthWrite: false,
    toneMapped: false,
    vertexShader: /* glsl */ `
#include <common>
#include <batching_pars_vertex>
${MW_INSTANCE_GLSL}
uniform vec3 uAirSun;
varying vec2 vCloud;
varying vec3 vAway;
varying float vBehind;
void main() {
  #include <batching_vertex>
  mat4 at = modelMatrix;
  float who = 0.0;
  #ifdef MW_INSTANCED
    at = modelMatrix * MW_INSTANCE_MATRIX;
    who = float(MW_INSTANCE_ID);
  #endif
  vec3 heart = at[3].xyz, away = normalize(heart - cameraPosition + vec3(1e-4, 0.0, 0.0));
  vec3 right = normalize(cross(away, vec3(0.0, 1.0, 1e-3))), up = cross(right, away);
  float big = length(at[0].xyz);
  vec3 world = heart + (right * position.x + up * position.y) * big;
  float flip = dot(right, uAirSun) > 0.0 ? 1.0 - uv.x : uv.x;
  vCloud = vec2((mod(who * 3.0 + floor(who / 4.0), 4.0) + flip) * 0.25, uv.y * 0.5);
  vBehind = smoothstep(-0.35, 0.45, dot(normalize(away.xz + 1e-5), normalize(uAirSun.xz + 1e-5)));
  vAway = world - cameraPosition;
  gl_Position = projectionMatrix * viewMatrix * vec4(world, 1.0);
}`,
    fragmentShader: /* glsl */ `
${AIR_GLSL}
uniform sampler2D uSheet;
varying vec2 vCloud;
varying vec3 vAway;
varying float vBehind;
void main() {
  vec3 t = mix(texture2D(uSheet, vCloud).rgb, texture2D(uSheet, vCloud + vec2(0.0, 0.5)).rgb, vBehind);
  float hide = t.b * smoothstep(0.2, 0.9, length(vAway)); // it opens before the eye that flies into it
  if (hide < 0.004) discard;
  vec3 c = uAirCloudSun * t.r * t.r * 2.5 + uAirCloudSky * t.g + vec3(0.5) * uAirFlash;
  gl_FragColor = vec4(mwFilm(c), hide);
  #include <colorspace_fragment>
}`,
  });
}
