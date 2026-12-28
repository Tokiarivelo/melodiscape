/**
 * What the ground of a town is made of, read from its flat colour: mown grass (green), asphalt (dark grey), setts (middle grey), paving slabs (light grey),
 * sand or earth (warm). Grain, blades and chippings come from one drawn tile (`soil-texture.ts`, `uMwSoil`), read at two scales; joints and stones are worked out here and fade
 * before they are finer than a pixel. One plate metre is ten real ones.
 */
import { SOIL_METRES } from './soil-texture';

export const GROUND_METRES = 10;

export const GROUND_GLSL = /* glsl */ `
uniform sampler2D uMwSoil;
float mwGh(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float mwGn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(mwGh(i), mwGh(i + vec2(1, 0)), f.x), mix(mwGh(i + vec2(0, 1)), mwGh(i + vec2(1, 1)), f.x), f.y) - 0.5; }
vec3 mwGround(vec3 c, vec2 plate) {
  vec2 at = plate * ${GROUND_METRES.toFixed(1)};
  float light = max(c.r, max(c.g, c.b));
  float grass = smoothstep(1.06, 1.22, c.g / max(c.r, 1e-3)) * smoothstep(1.06, 1.25, c.g / max(c.b, 1e-3));
  float warm = smoothstep(1.25, 1.6, c.r / max(c.b, 1e-3)) * (1.0 - grass);
  float grey = (1.0 - grass) * (1.0 - warm);
  vec4 soil = texture2D(uMwSoil, at / ${SOIL_METRES.toFixed(2)}) - 0.5; // the tile at its true size
  vec4 wide = texture2D(uMwSoil, mat2(0.8, 0.6, -0.6, 0.8) * at / 3.1) - 0.5; // again, four times larger and turned: the repeat is not seen
  vec4 vast = texture2D(uMwSoil, mat2(0.6, -0.8, 0.8, 0.6) * at / 17.0) - 0.5;
  float broad = 1.1 * vast.a + 0.5 * mwGn(at / 13.0);
  vec2 far = fwidth(at);
  if (grass > 0.0) { // blades, clumps, dry patches, the stripes of the mower
    float mown = 0.5 + 0.5 * sin(at.x * 2.6);
    mown = (smoothstep(0.35, 0.65, mown) - 0.5) * (1.0 - smoothstep(0.5, 1.6, far.x + far.y));
    float blades = 1.7 * soil.r + 0.75 * wide.r + 0.5 * wide.a + 0.25 * vast.r;
    vec3 lawn = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 1.12) * vec3(0.78, 0.86, 0.60) * max(0.12, 1.0 + blades + 0.25 * broad + 0.10 * mown);
    lawn = mix(lawn, lawn * vec3(1.28, 1.08, 0.80), clamp(broad * 1.2 + 0.9 * soil.r, 0.0, 0.5)); // the tips paler and yellower
    lawn *= mix(vec3(0.92, 1.03, 0.90), vec3(1.12, 1.0, 0.86), clamp(0.5 + 1.4 * wide.a + 0.8 * soil.a, 0.0, 1.0));
    c = mix(c, lawn, grass);
  }
  if (warm > 0.0) c = mix(c, c * (1.0 + 0.55 * soil.b + 0.35 * soil.g + 0.40 * wide.a + 0.18 * broad), warm); // sand and earth
  if (grey <= 0.0) return c;
  float road = grey * (1.0 - smoothstep(0.10, 0.18, light));
  if (road > 0.0) { // asphalt: chippings of pale and dark stone, patches where it was opened and closed again, cracks filled with tar
    float vein = abs(mwGn(at / 2.3 + 1.6 * wide.a));
    float crack = (1.0 - smoothstep(0.004, 0.011, vein)) * smoothstep(0.10, 0.22, mwGn(at / 9.0)) * (1.0 - smoothstep(0.02, 0.09, max(far.x, far.y)));
    vec2 cut = floor(at / vec2(3.1, 2.2)), in3 = fract(at / vec2(3.1, 2.2));
    float mend = step(0.93, mwGh(cut)) * step(0.12, in3.x) * step(in3.x, 0.8) * step(0.2, in3.y) * step(in3.y, 0.75);
    c = mix(c, c * (1.0 + 1.9 * soil.g + 0.30 * wide.a + 0.30 * broad) * (1.0 - 0.45 * crack) * (1.0 - 0.22 * mend), road);
  }
  float sett = grey * smoothstep(0.125, 0.155, light) * (1.0 - smoothstep(0.23, 0.29, light));
  if (sett > 0.0) { // setts of an old street: rows of stones 16 by 11 cm, none quite like the next, domed heads, moss in the joints, polished where the wheels ran
    vec2 lay = at + vec2(0.05, 0.035) * vec2(mwGn(at / 0.7), mwGn(at / 0.9 + 7.0)) * 2.0, st = lay / vec2(0.16, 0.115);
    float rowOf = floor(st.y);
    st.x += 0.5 * mod(rowOf, 2.0) + 0.22 * mwGh(vec2(rowOf, 3.0));
    vec2 stone = floor(st), head = fract(st) - 0.5, sw = far / vec2(0.16, 0.115);
    float own = mwGh(stone), near = 1.0 - smoothstep(0.16, 0.5, max(sw.x, sw.y));
    vec2 box = abs(head) - vec2(0.40 - 0.05 * own, 0.38 - 0.05 * mwGh(stone + 5.0)) + 0.13;
    float out1 = length(max(box, 0.0)) - 0.13, gap = smoothstep(-0.03 - sw.x, 0.05 + sw.x, out1) * near;
    float dome = (0.20 * head.x + 0.42 * head.y) * near - 0.35 * smoothstep(-0.22, 0.0, out1) * near;
    vec3 hue = mix(vec3(1.0), mix(vec3(1.10, 1.0, 0.88), vec3(0.90, 0.98, 1.10), mwGh(stone + 11.0)), 0.75 * near);
    vec3 cob = c * hue * vec3(0.90, 0.87, 0.82) * (mix(0.80, 1.02, near) + 0.40 * wide.a + 0.55 * (own - 0.5) * near + dome + 0.55 * soil.b + 0.25 * broad);
    vec3 seam = mix(c * vec3(0.42, 0.38, 0.32), vec3(0.075, 0.105, 0.035), smoothstep(-0.12, 0.25, 0.8 * vast.a + 0.5 * wide.a));
    c = mix(c, mix(cob, seam * (1.0 + 1.2 * soil.b), 0.8 * gap), sett);
  }
  float paint = grey * smoothstep(0.62, 0.74, light);
  if (paint > 0.0) { // road paint: a film over the chippings, gone first from the tops of the stones and where the wheels run
    float worn = smoothstep(0.02, 0.30, 0.9 * soil.g + 0.55 * soil.a + 0.9 * wide.a + 0.6 * vast.a - 0.06);
    c = mix(c, c * mix(0.94 + 0.22 * soil.g, 0.40 + 0.5 * soil.g, 0.85 * worn), paint);
  }
  float slab = grey * smoothstep(0.24, 0.32, light) * (1.0 - smoothstep(0.62, 0.72, light));
  if (slab > 0.0) { // slabs of 0.6 by 0.6 m, each its own grey, an edge that catches the light, dirt along the joint
    vec2 q = at / 0.6, w = far / 0.6, in2 = fract(q) - 0.5, g = abs(in2);
    float fine = 1.0 - smoothstep(0.12, 0.45, max(w.x, w.y)), side = max(g.x, g.y);
    float joint = max(smoothstep(0.490 - w.x, 0.490 + w.x, g.x), smoothstep(0.490 - w.y, 0.490 + w.y, g.y)) * fine;
    float dirt = smoothstep(0.40, 0.50, side + 0.10 * wide.a) * fine;
    c = mix(c, c * (1.0 + 0.20 * (mwGh(floor(q)) - 0.5) * fine + 0.50 * soil.b + 0.26 * wide.a + 0.10 * wide.b + 0.20 * broad - 0.12 * dirt) * (1.0 - 0.52 * joint), slab);
  }
  return c;
}
`;
