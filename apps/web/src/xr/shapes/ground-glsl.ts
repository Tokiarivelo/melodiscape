/**
 * What the ground of a town is made of, read from its flat colour: mown grass (green), asphalt (dark grey), setts (middle grey), paving slabs (light grey),
 * sand or earth (warm). Each pattern has its real size and fades out before it is finer than a pixel. One plate metre is ten real ones.
 */
export const GROUND_METRES = 10;

export const GROUND_GLSL = /* glsl */ `
float mwGh(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float mwGn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(mwGh(i), mwGh(i + vec2(1, 0)), f.x), mix(mwGh(i + vec2(0, 1)), mwGh(i + vec2(1, 1)), f.x), f.y) - 0.5; }
float mwGo(vec2 at, float cell) { vec2 q = at / cell; return mwGn(q) * (1.0 - smoothstep(0.3, 0.9, length(fwidth(q)))); } // noise in cells of so many metres
// tufts: every cell of so many metres has its own, x = how far from its heart (0 to 1), y = its own number; both fade to their mean when too fine
vec2 mwTuft(vec2 at, float cell) {
  vec2 q = at / cell, i = floor(q), f = fract(q); float best = 9.0, own = 0.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(float(x), float(y)); vec2 o = vec2(mwGh(i + g), mwGh(i + g + 41.0)); float d = length(g + o - f);
    if (d < best) { best = d; own = mwGh(i + g + 17.0); }
  }
  return mix(vec2(clamp(best, 0.0, 1.0), own), vec2(0.42, 0.5), smoothstep(0.35, 1.1, length(fwidth(q))));
}
vec3 mwGround(vec3 c, vec2 plate) {
  vec2 at = plate * ${GROUND_METRES.toFixed(1)};
  float light = max(c.r, max(c.g, c.b));
  float grass = smoothstep(1.06, 1.22, c.g / max(c.r, 1e-3)) * smoothstep(1.06, 1.25, c.g / max(c.b, 1e-3));
  float warm = smoothstep(1.25, 1.6, c.r / max(c.b, 1e-3)) * (1.0 - grass);
  float grey = (1.0 - grass) * (1.0 - warm);
  float road = grey * (1.0 - smoothstep(0.10, 0.18, light));
  float slab = grey * smoothstep(0.24, 0.32, light) * (1.0 - smoothstep(0.62, 0.72, light));
  float broad = mwGn(at / 13.0) + 0.6 * mwGn(at / 4.3);
  // grass: clumps, tufts and blades, dry patches, the stripes of the mower
  vec2 lean = vec2(at.x + 0.35 * at.y, at.y - 0.2 * at.x);
  float blades = 0.55 * mwGo(lean * vec2(1.0, 0.35), 0.022) + 0.6 * mwGo(at, 0.07) + 0.28 * mwGo(at, 0.33);
  float mown = 0.5 + 0.5 * sin(at.x * 2.6);
  mown = (smoothstep(0.35, 0.65, mown) - 0.5) * (1.0 - smoothstep(0.5, 1.6, length(fwidth(at))));
  vec2 warp = lean + 0.05 * vec2(mwGn(at / 0.09), mwGn(at / 0.09 + 31.0));
  vec2 small = mwTuft(warp, 0.085), large = mwTuft(warp * vec2(1.0, 0.8), 0.31);
  blades += 0.42 * (0.42 - small.x) + 0.24 * (small.y - 0.5) + 0.26 * (0.42 - large.x) + 0.16 * (large.y - 0.5);
  vec3 lawn = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 0.72) * vec3(0.92, 0.94, 0.74) * (1.0 + 1.1 * blades + 0.20 * broad + 0.10 * mown);
  lawn = mix(lawn, lawn * vec3(1.28, 1.08, 0.80), clamp(broad * 1.5, 0.0, 0.6));
  lawn *= mix(vec3(0.94, 1.03, 0.90), vec3(1.10, 1.0, 0.86), 0.5 * small.y + 0.5 * large.y); // some tufts yellower than their neighbour
  c = mix(c, lawn, grass);
  // asphalt: chippings of pale and dark stone, patches where it was opened and closed again, cracks filled with tar
  float chip = 0.75 * mwGo(at, 0.013) + 0.7 * mwGo(at + 3.7, 0.029) + 0.28 * mwGo(at, 0.07);
  vec2 far = fwidth(at);
  float close = 1.0 - smoothstep(0.02, 0.09, max(far.x, far.y));
  float vein = abs(mwGn(at / 2.3 + 0.5 * mwGn(at / 0.5)));
  float crack = (1.0 - smoothstep(0.004, 0.011, vein)) * smoothstep(0.10, 0.22, mwGn(at / 9.0)) * close;
  vec2 cut = floor(at / vec2(3.1, 2.2)), in3 = fract(at / vec2(3.1, 2.2));
  float mend = step(0.93, mwGh(cut)) * step(0.12, in3.x) * step(in3.x, 0.8) * step(0.2, in3.y) * step(in3.y, 0.75);
  c = mix(c, c * (1.0 + chip + 0.24 * broad) * (1.0 - 0.45 * crack) * (1.0 - 0.22 * mend), road);
  // setts of an old street: rows of stones 16 by 11 cm, none quite like the next, domed heads, moss in the joints, polished where the wheels ran
  float sett = grey * smoothstep(0.125, 0.155, light) * (1.0 - smoothstep(0.23, 0.29, light));
  vec2 lay = at + vec2(0.05, 0.035) * vec2(mwGn(at / 0.7), mwGn(at / 0.9 + 7.0)) * 2.0, st = lay / vec2(0.16, 0.115);
  float rowOf = floor(st.y);
  st.x += 0.5 * mod(rowOf, 2.0) + 0.22 * mwGh(vec2(rowOf, 3.0));
  vec2 stone = floor(st), head = fract(st) - 0.5, sw = fwidth(lay / vec2(0.16, 0.115));
  float own = mwGh(stone), near = 1.0 - smoothstep(0.16, 0.5, max(sw.x, sw.y));
  vec2 box = abs(head) - vec2(0.40 - 0.05 * own, 0.38 - 0.05 * mwGh(stone + 5.0)) + 0.13;
  float out1 = length(max(box, 0.0)) - 0.13, gap = smoothstep(-0.03 - sw.x, 0.05 + sw.x, out1) * near;
  float dome = (0.20 * head.x + 0.42 * head.y) * near - 0.35 * smoothstep(-0.22, 0.0, out1) * near;
  vec3 hue = mix(vec3(1.0), mix(vec3(1.10, 1.0, 0.88), vec3(0.90, 0.98, 1.10), mwGh(stone + 11.0)), 0.75 * near);
  vec3 cob = c * hue * vec3(0.90, 0.87, 0.82) * (mix(0.80, 1.02, near) + 0.30 * mwGo(at, 0.45) + 0.24 * mwGo(at, 1.1) + 0.55 * (own - 0.5) * near + dome + 0.35 * mwGo(at, 0.02) + 0.22 * broad);
  vec3 seam = mix(c * vec3(0.42, 0.38, 0.32), vec3(0.075, 0.105, 0.035), smoothstep(-0.12, 0.25, mwGn(at / 1.3) + 0.5 * mwGn(at / 5.0)));
  c = mix(c, mix(cob, seam, 0.8 * gap), sett);
  // road paint, worn by the wheels down to the stones
  float paint = grey * smoothstep(0.62, 0.74, light);
  float worn = smoothstep(0.02, 0.34, 0.6 * mwGo(at, 0.05) + 0.5 * mwGo(at, 0.017) + 0.7 * mwGn(at / 0.9));
  c = mix(c, c * (0.92 - 0.52 * worn), paint);
  // slabs of 0.6 by 0.6 m, each its own grey
  vec2 q = at / 0.6, w = fwidth(q), g = abs(fract(q) - 0.5);
  float fine = 1.0 - smoothstep(0.12, 0.45, max(w.x, w.y));
  float joint = max(smoothstep(0.485 - w.x, 0.485 + w.x, g.x), smoothstep(0.485 - w.y, 0.485 + w.y, g.y)) * fine;
  c = mix(c, c * (1.0 + 0.20 * (mwGh(floor(q)) - 0.5) * fine + 0.30 * mwGo(at, 0.012) + 0.2 * mwGo(at, 0.04) + 0.18 * mwGo(at, 0.4) + 0.16 * broad) * (1.0 - 0.42 * joint), slab);
  // sand and earth
  c = mix(c, c * (1.0 + 0.30 * mwGo(at, 0.03) + 0.30 * mwGo(at, 0.4) + 0.14 * broad), warm);
  return c;
}
`;
