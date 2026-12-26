/**
 * The drawings of the realistic matters (`matter-shading.ts`): courses of bricks, wooden battens, rubble, roof tiles and panels
 * in real metres, and the rooms behind the windows. Every pattern fades to its average before it gets finer than a pixel.
 * Numbers of the matters: `MATTER` in `matter-shading.ts` (17 brick, 18 batten, 19 rubble, 21 tile, 14 room, 15 sprig).
 */

/** Walls. `mwAcross`: metres along the wall, whichever way it faces. `bump` leans the normal, in the frame of the model. */
export const WALL_GLSL = /* glsl */ `
vec3 mwSide() { vec3 n = normalize(vMwFlat); vec2 h = length(n.xz) > 0.2 ? normalize(vec2(n.z, -n.x)) : vec2(1.0, 0.0); return vec3(h.x, 0.0, h.y); }
vec3 mwToView(vec3 b) { // the frame of the model, found from how the place on it changes from pixel to pixel
  vec3 px = dFdx(-vViewPosition), py = dFdy(-vViewPosition), qx = dFdx(vMwAt), qy = dFdy(vMwAt);
  vec3 n = normalize(cross(px, py)), m = normalize(cross(qx, qy));
  vec3 t = normalize(px), s = normalize(qx);
  return t * dot(b, s) + cross(n, t) * dot(b, cross(m, s)) + n * dot(b, m);
}
void mwWall(inout vec3 c, inout vec3 bump) {
  if (vMwMatter < 16.5 || vMwMatter > 22.5) return;
  vec3 side = mwSide();
  vec2 p = vec2(dot(vMwAt, side), abs(normalize(vMwFlat).y) > 0.7 ? vMwAt.z + vMwAt.x : vMwAt.y);
  if (vMwMatter < 17.5) { // bricks, 215 x 65 mm with a 10 mm joint, half a brick off from course to course
    vec2 k = p / vec2(0.225, 0.075), w = fwidth(k); // measured before the courses shift: the step of half a brick is not a slope
    k.x += 0.5 * mod(floor(k.y), 2.0);
    vec2 f = fract(k), id = floor(k);
    float far = smoothstep(0.16, 0.42, max(w.x, w.y));
    vec2 j = vec2(0.024, 0.075);
    vec2 in2 = smoothstep(j - w, j + w, f) * smoothstep(j - w, j + w, 1.0 - f);
    float body = in2.x * in2.y, h = mwH3(vec3(id, 3.0));
    vec3 brick = c * (0.74 + 0.5 * h) * mix(vec3(1.0), vec3(0.88, 0.94, 1.06), step(0.82, mwH3(vec3(id, 9.0))));
    vec3 mortar = mix(vec3(dot(c, vec3(0.33))), vec3(0.56, 0.54, 0.50), 0.55);
    c = mix(mix(mortar * 0.8, brick, body), c * 0.96, far);
    vec2 lean = (smoothstep(vec2(0.0), j * 2.0, 1.0 - f) - smoothstep(vec2(0.0), j * 2.0, f)) * (1.0 - far);
    bump += 0.45 * (side * lean.x + vec3(0.0, lean.y, 0.0));
  } else if (vMwMatter < 18.5) { // upright battens: 90 mm of wood, 30 mm of shade
    float k = p.x / 0.12, w = fwidth(k), f = fract(k), id = floor(k);
    float far = smoothstep(0.3, 0.8, w), len = floor(p.y / 2.7 + mwH3(vec3(id, 1.0, 5.0)) * 3.0);
    float on = smoothstep(0.0, w + 0.02, f) * smoothstep(0.0, w + 0.02, 0.75 - f);
    float h = mwH3(vec3(id, len, 7.0));
    vec3 wood = c * (0.80 + 0.40 * h) * (1.0 + 0.5 * mwGrain(vec3(30.0, 2.2, 30.0)) + 0.3 * mwGrain(vec3(90.0, 5.0, 90.0)));
    c = mix(mix(c * 0.10, wood, on), c * 0.80, far);
    bump += side * (smoothstep(0.60, 0.75, f) - 1.0 + smoothstep(0.0, 0.15, f)) * 0.7 * on * (1.0 - far);
  } else if (vMwMatter < 19.5) { // rubble: stones of 15 to 45 cm bedded in mortar
    vec2 k = p / vec2(0.42, 0.24), i = floor(k), f = fract(k);
    float a = 9.0, b = 9.0; vec2 to = vec2(0.0), who = i;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
      vec2 g = vec2(float(x), float(y)), q = i + g;
      vec2 o = g + 0.15 + 0.7 * vec2(mwH3(vec3(q, 1.0)), mwH3(vec3(q, 2.0))) - f;
      float d = dot(o, o);
      if (d < a) { b = a; a = d; to = o; who = q; } else b = min(b, d);
    }
    float edge = sqrt(b) - sqrt(a), w = max(fwidth(k.x), fwidth(k.y)), far = smoothstep(0.4, 1.0, w), h = mwH3(vec3(who, 4.0));
    vec3 stone = c * (0.66 + 0.62 * h) * mix(vec3(1.05, 0.98, 0.88), vec3(0.92, 0.97, 1.05), mwH3(vec3(who, 6.0)));
    c = mix(mix(c * 0.34, stone, smoothstep(0.03, 0.12 + w, edge)), c * 0.92, far);
    bump += (side * -to.x + vec3(0.0, -to.y, 0.0)) * (0.35 + 0.9 * (1.0 - smoothstep(0.05, 0.3, edge))) * (1.0 - far);
  } else if (vMwMatter > 21.5) { // upright boards, flush: 18 cm wide, up to 3 m long, each from another tree
    vec2 k = vec2(p.x / 0.18, 0.0); float id = floor(k.x); k.y = p.y / 3.1 + mwH3(vec3(id, 2.0, 3.0)) * 4.0;
    vec2 w = fwidth(k), f = fract(k); float far = smoothstep(0.35, 0.9, w.x), h = mwH3(vec3(id, floor(k.y), 7.0));
    float gap = smoothstep(0.0, 0.035 + w.x, f.x) * smoothstep(0.0, 0.035 + w.x, 1.0 - f.x) * smoothstep(0.0, 0.003 + w.y, f.y);
    c = mix(c * mix(vec3(0.76, 0.72, 0.68), vec3(1.16, 1.14, 1.10), h) * (1.0 + 0.45 * mwGrain(vec3(24.0, 1.6, 24.0)) + 0.35 * mwGrain(vec3(80.0, 4.0, 80.0))) * mix(0.42, 1.0, gap), c * 0.94, far);
  } else if (vMwMatter > 20.5) { // roof tiles or slates: courses of 22 cm, each row over the next
    vec3 n = normalize(vMwFlat);
    vec2 k = vec2(dot(vMwAt, side) / 0.24, vMwAt.y / max(length(n.xz), 0.2) / 0.22);
    k.x += 0.5 * mod(floor(k.y), 2.0);
    vec2 w = fwidth(k), f = fract(k), id = floor(k);
    float far = smoothstep(0.35, 0.9, max(w.x, w.y)), h = mwH3(vec3(id, 8.0));
    float gap = smoothstep(0.0, 0.05 + w.x, f.x) * smoothstep(0.0, 0.05 + w.x, 1.0 - f.x) * smoothstep(0.0, 0.10 + w.y, f.y);
    c = mix(c * (0.70 + 0.55 * h) * mix(0.35, 1.0, gap), c * 0.88, far);
    bump += vec3(0.0, 0.22 * (0.5 - f.y), 0.0) * (1.0 - far) + side * (h - 0.5) * 0.10 * (1.0 - far);
  }
}
`;

/** Dressed stone in courses of 46 cm, blocks of 60 to 120 cm. The place on the wall comes with the mesh (metres), so it runs round a tower. */
export const ASHLAR_GLSL = /* glsl */ `
void mwAshlar(inout vec3 c, inout vec3 bump) {
  vec2 p = vMwRoom, k = p / vec2(0.90, 0.46), w = fwidth(k);
  float row = floor(k.y);
  k.x += 0.5 * mod(row, 2.0) + 0.24 * (mwH3(vec3(row, 3.0, 1.0)) - 0.5);
  float id = floor(k.x), a = id + 0.32 * (mwH3(vec3(id, row, 2.0)) - 0.5), b = id + 1.0 + 0.32 * (mwH3(vec3(id + 1.0, row, 2.0)) - 0.5);
  if (k.x < a) { b = a; id -= 1.0; a = id + 0.32 * (mwH3(vec3(id, row, 2.0)) - 0.5); }
  else if (k.x > b) { a = b; id += 1.0; b = id + 1.0 + 0.32 * (mwH3(vec3(id + 1.0, row, 2.0)) - 0.5); }
  vec2 lo = vec2(k.x - a, fract(k.y)), hi = vec2(b - k.x, 1.0 - fract(k.y)), j = vec2(0.012, 0.024);
  float far = smoothstep(0.22, 0.6, max(w.x, w.y)), h = mwH3(vec3(id, row, 4.0));
  vec2 in2 = smoothstep(j - w, j + w, lo) * smoothstep(j - w, j + w, hi);
  vec3 stone = c * (0.86 + 0.24 * h) * mix(vec3(1.03, 1.0, 0.95), vec3(0.97, 1.0, 1.03), mwH3(vec3(id, row, 6.0)));
  c = mix(mix(c * 0.60, stone, in2.x * in2.y), c * 0.97, far);
  vec2 lean = (smoothstep(vec2(0.0), j * 2.4, hi) - smoothstep(vec2(0.0), j * 2.4, lo)) * (1.0 - far);
  bump += 0.32 * (mwSide() * lean.x + vec3(0.0, lean.y, 0.0));
}
`;

/**
 * The room behind a pane, drawn without one triangle: the look is followed into a box one room wide, one storey high and as deep
 * as it is wide, to its walls, floor, ceiling, a row of furniture and the curtains. `c` (the vertex colour) is what the
 * glass mirrors (dark = a home, blue or bronze = a tower). At night some rooms are lit, warm or white, others stay dark.
 */
export const ROOM_GLSL = /* glsl */ `
uniform sampler2D uMwSprig;
varying vec2 vMwRoom;
flat varying float vMwSeed;
`;

export const ROOM_BODY = /* glsl */ `
vec3 mwRoom(inout vec3 mirror) {
  vec3 eye = normalize(-vViewPosition), px = dFdx(-vViewPosition), py = dFdy(-vViewPosition), n = normalize(cross(px, py));
  vec2 tx = dFdx(vMwRoom), ty = dFdy(vMwRoom);
  vec3 a = cross(py, n), b = cross(n, px);
  float det = dot(px, a);
  vec3 gu = (a * tx.x + b * ty.x) / det, gv = (a * tx.y + b * ty.y) / det; // rooms and storeys per unit of the view
  vec3 ray = vec3(dot(eye, gu), dot(eye, gv), max(1e-4, dot(eye, -n) * length(gu)));
  vec2 id = floor(vMwRoom), f = vMwRoom - id;
  vec3 who = vec3(id, vMwSeed);
  float h1 = mwH3(who + 1.7), h2 = mwH3(who + 5.1), h3 = mwH3(who + 9.3), h4 = mwH3(who + 13.9);
  float deep = 0.75 + 0.5 * h2;
  float x = ((ray.x > 0.0 ? 1.0 : 0.0) - f.x) / (abs(ray.x) < 1e-5 ? 1e-5 : ray.x);
  float y = ((ray.y > 0.0 ? 1.0 : 0.0) - f.y) / (abs(ray.y) < 1e-5 ? 1e-5 : ray.y);
  float z = deep / ray.z, t = min(x, min(y, z));
  vec3 p = vec3(f, 0.0) + ray * t;
  float in1 = clamp(p.z / deep, 0.0, 1.0);
  vec3 paint = h1 < 0.55 ? vec3(0.80, 0.77, 0.71) : h1 < 0.75 ? vec3(0.62, 0.66, 0.66) : h1 < 0.9 ? vec3(0.72, 0.56, 0.42) : vec3(0.40, 0.46, 0.50);
  vec3 floorC = h3 < 0.65 ? vec3(0.46, 0.31, 0.19) : vec3(0.50, 0.49, 0.47);
  vec3 col;
  if (t == z) { // the back wall: a door, a picture or shelves
    col = paint;
    vec2 q = p.xy;
    if (h4 < 0.35) { if (abs(q.x - 0.72) < 0.13 && q.y < 0.72) col = vec3(0.34, 0.24, 0.17); }
    else if (h4 < 0.7) { vec2 d = abs(q - vec2(0.45, 0.58)) - vec2(0.16, 0.13); if (max(d.x, d.y) < 0.0) col = max(d.x, d.y) > -0.02 ? vec3(0.08) : mix(vec3(0.25, 0.42, 0.52), vec3(0.78, 0.45, 0.25), h2); }
    else if (abs(q.x - 0.4) < 0.26 && q.y < 0.8) { float row = fract(q.y * 6.0); col = row < 0.12 ? vec3(0.30, 0.20, 0.13) : vec3(0.2) + 0.5 * vec3(mwH3(vec3(floor(q.x * 46.0), floor(q.y * 6.0), 1.0)), mwH3(vec3(floor(q.x * 46.0), floor(q.y * 6.0), 2.0)), 0.3) * step(row, 0.8); }
  } else if (t == y) {
    if (ray.y < 0.0) col = floorC * (0.85 + 0.15 * step(0.06, fract(p.x * 7.0)));
    else { col = vec3(0.86); vec2 l = abs(vec2(p.x - 0.5, p.z - deep * 0.5)); if (max(l.x * 0.5, l.y) < 0.07) col = vec3(1.5); }
  } else col = paint * 0.82;
  vec2 e = min(p.xy, 1.0 - p.xy);
  float corner = t == z ? min(e.x, e.y) : t == y ? min(e.x, min(p.z, deep - p.z)) : min(e.y, min(p.z, deep - p.z));
  col *= 0.62 + 0.38 * smoothstep(0.0, 0.22, corner);
  float zf = deep * (0.38 + 0.2 * h3) / ray.z; // a row of furniture half way in
  if (zf < t) {
    vec2 q = f + ray.xy * zf;
    float s = h1 * 7.0; s = fract(s);
    vec3 cloth = mix(vec3(0.30, 0.34, 0.38), vec3(0.62, 0.50, 0.38), h4);
    if (s < 0.4) { float back = step(abs(q.x - 0.5), 0.30) * step(q.y, 0.26), arm = step(abs(abs(q.x - 0.5) - 0.32), 0.04) * step(q.y, 0.20); if (back + arm > 0.0) { col = cloth * (0.75 + 0.8 * q.y); in1 = 0.45; } }
    else if (s < 0.75) { float top = step(abs(q.x - 0.48), 0.32) * step(abs(q.y - 0.255), 0.012), leg = step(abs(abs(q.x - 0.48) - 0.29), 0.008) * step(q.y, 0.25), seat = step(abs(abs(q.x - 0.48) - 0.16), 0.06) * step(q.y, 0.34); if (top + leg > 0.0) { col = vec3(0.42, 0.29, 0.18); in1 = 0.45; } else if (seat > 0.0) { col = cloth * 0.7; in1 = 0.45; } }
    if (h2 > 0.55) { vec2 d = (q - vec2(0.86, 0.33)) / vec2(0.10, 0.20); float ang = atan(d.y, d.x); if (length(d) < 0.75 + 0.25 * sin(ang * 9.0 + h1 * 6.0)) { col = vec3(0.10, 0.22, 0.08) * (0.7 + 0.6 * q.y); in1 = 0.45; } }
    if (h3 > 0.5) { vec2 d = q - vec2(0.48, 0.72); if (abs(d.x) < 0.002 && d.y > 0.0) col = vec3(0.05); if (length(d * vec2(1.0, 1.4)) < 0.045) col = vec3(1.3, 1.1, 0.8); }
  }
  float zc = 0.05 / ray.z; vec2 q = f + ray.xy * zc; // curtains and blinds, just behind the glass
  float drawn = h4 < 0.45 ? 0.06 + 0.26 * h2 : h4 > 0.93 ? 0.5 : 0.0, blind = h4 > 0.6 && h4 < 0.8 ? 1.0 - 0.6 * h1 : 2.0;
  bool veil = min(q.x, 1.0 - q.x) < drawn && q.x > 0.0 && q.x < 1.0;
  float fold = 0.5 + 0.5 * sin(q.x * 120.0 + 2.0 * sin(q.x * 23.0));
  float fine = 1.0 - smoothstep(0.02, 0.05, fwidth(vMwRoom.x));
  if (veil) { col = mix(col, vec3(0.88, 0.86, 0.82) * mix(0.88, 0.74 + 0.28 * fold, fine), 0.82); in1 = 0.0; }
  else if (q.y > blind) { col = vec3(0.74, 0.72, 0.68) * mix(0.9, 0.78 + 0.25 * step(0.25, fract(q.y * 34.0)), fine); in1 = 0.0; }
  float far = smoothstep(0.05, 0.22, length(fwidth(vMwRoom))); // a room of a few pixels is one even tone
  float home = 1.0 - smoothstep(0.06, 0.2, dot(mirror, vec3(0.33)));
  float lit = step(mix(0.52, 0.60, home), mwH3(who + 21.3)) * uMwNight;
  vec3 lamp = mix(mix(vec3(1.0, 0.92, 0.80), vec3(0.88, 0.95, 1.0), step(0.75, h2)), mix(vec3(1.0, 0.45, 0.13), vec3(1.0, 0.56, 0.22), h2) * 0.72, home); // a home: bulbs and candles, deep enough to stay warm through the film curve
  float day = (1.0 - uMwNight) * mix(0.46, 0.075, sqrt(in1));
  vec3 seen = col * (day + 0.015 + lamp * lit * (0.62 + 0.25 * h3) * (0.7 + 0.5 * p.y));
  seen = mix(seen, vec3(0.52, 0.49, 0.45) * (0.13 * (1.0 - uMwNight) + 0.32 * uMwNight * mix(vec3(1.0, 0.92, 0.80), vec3(0.86, 0.44, 0.15), home)), far);
  vec3 tint = mirror * 3.0 / (0.25 + dot(mirror, vec3(1.0)));
  seen *= mix(vec3(0.86, 0.92, 0.90), clamp(tint, 0.2, 1.4) * 0.55, 1.0 - home);
  mirror = 0.13 + mirror * 0.66; // from here on the colour is what the pane reflects, looked at squarely
  return seen;
}
`;

/** Leaves and thin twigs move with the wind; `_room` is not 0 on them only. */
export const SWAY = /* glsl */ `
if (abs(_matter - 15.0) < 0.5) {
  float mwP = position.x * 7.0 + position.z * 5.0;
#ifdef MW_INSTANCED
  mwP += MW_INSTANCE_MATRIX[3].x * 3.1 + MW_INSTANCE_MATRIX[3].z * 2.3;
#endif
  float mwW = max(position.y, 0.0);
  transformed.x += (sin(uMwTime * 1.1 + mwP * 0.4) * 0.012 + sin(uMwTime * 3.7 + mwP * 3.0) * 0.004) * mwW;
  transformed.z += (cos(uMwTime * 0.9 + mwP * 0.3) * 0.008 + cos(uMwTime * 4.3 + mwP * 2.0) * 0.004) * mwW;
}
`;

/** A hologram turns round the upright axis of its model and bobs (matter 24); every instance has its own number. */
export const HOLO_TURN = /* glsl */ `
vMwWho = 0.0;
#ifdef MW_INSTANCED
vMwWho = floor(mod(MW_INSTANCE_MATRIX[3].x * 7.0 + MW_INSTANCE_MATRIX[3].z * 13.0 + 1000.0, 97.0));
#endif
if (abs(_matter - 24.0) < 0.5) {
  float mwA = uMwTime * 0.9 + vMwWho;
  transformed.xz = mat2(cos(mwA), -sin(mwA), sin(mwA), cos(mwA)) * transformed.xz;
}
`;

/** The film of a screen (matter 23): `_room` runs over its face in heights of the screen, (0, 0) at the foot of its middle. */
export const ADVERT_GLSL = /* glsl */ `
vec3 mwScene(float who, vec2 p, float t) {
  float h = mwH3(vec3(who, 3.0, 7.0)), kind = floor(mwH3(vec3(who, 9.0, 1.0)) * 4.0), w = fwidth(p.y) + 0.002;
  vec3 hot = h < 0.33 ? vec3(1.0, 0.42, 0.18) : h < 0.66 ? vec3(0.95, 0.20, 0.42) : vec3(1.0, 0.68, 0.22), deep = h < 0.5 ? vec3(0.05, 0.07, 0.22) : vec3(0.03, 0.13, 0.17);
  if (kind < 1.0) { // hills at sunset
    vec3 c = mix(hot * vec3(1.0, 0.92, 0.8), deep * 3.0, smoothstep(0.25, 1.0, p.y));
    float d = length(p - vec2(0.25 * sin(t * 0.1), 0.55));
    c = mix(c, vec3(1.0, 0.9, 0.68), 1.0 - smoothstep(0.15 - w, 0.15 + w, d)) + hot * 0.25 * exp(-d * 4.0);
    for (int i = 0; i < 4; i++) {
      float f = float(i), x = p.x + t * 0.015 * (f + 1.0) + who * 3.0;
      float y = 0.47 - f * 0.11 + 0.07 * sin(x * (3.0 + f) + f * 2.0) + 0.03 * sin(x * (9.0 + 3.0 * f));
      c = mix(c, mix(hot * 0.5, deep, 0.35 + 0.2 * f), smoothstep(y + w, y - w, p.y));
    }
    return c;
  }
  if (kind < 2.0) { // the bars of a song
    float k = p.x * 14.0, id = floor(k), f = abs(fract(k) - 0.5);
    float y = 0.12 + 0.55 * mwH3(vec3(id, floor(t * 3.0), who)) * (0.5 + 0.5 * sin(id * 0.7 + t * 2.0) * 0.6);
    vec3 c = deep * (0.6 + p.y);
    return mix(c, mix(hot, vec3(0.3, 0.8, 1.0), p.y), smoothstep(0.38 + fwidth(k), 0.38, f) * smoothstep(y + w, y - w, abs(p.y - 0.5) * 2.0));
  }
  if (kind < 3.0) { // a record that turns
    vec2 q = p - vec2(-0.32, 0.5); float r = length(q), a = atan(q.y, q.x) + t * 1.5;
    vec3 c = mix(hot, hot * vec3(0.75, 0.55, 0.9), p.y);
    vec3 disc = vec3(0.03) + 0.10 * pow(abs(cos(a)), 12.0) + 0.02 * step(0.5, fract(r * 60.0));
    disc = mix(disc, vec3(0.95, 0.90, 0.80), 1.0 - smoothstep(0.13 - w, 0.13 + w, r));
    disc = mix(disc, vec3(0.03), 1.0 - smoothstep(0.015 - w, 0.015 + w, r));
    c = mix(c, disc, 1.0 - smoothstep(0.38 - w, 0.38 + w, r));
    for (int i = 0; i < 3; i++) { float y = 0.66 - float(i) * 0.14, l = 0.44 - float(i) * 0.12; c = mix(c, vec3(1.0), 0.92 * step(0.2, p.x) * step(p.x, 0.2 + l) * smoothstep(0.03 + w, 0.03, abs(p.y - y)) * (i == 0 ? 1.0 : 0.6)); }
    return c;
  }
  vec2 q = p - vec2(0.0, 0.48); // a stage in the light of its lamps
  vec3 c = deep * 0.7;
  for (int i = 0; i < 5; i++) {
    float x = (float(i) - 2.0) * 0.36, lean = 0.5 * sin(t * 0.8 + float(i) * 1.7), d = abs(q.x - x - lean * (0.62 - q.y)) / (0.03 + 0.24 * (0.62 - q.y));
    c += (i == 1 || i == 3 ? hot : vec3(0.35, 0.55, 1.0)) * 0.55 * (1.0 - smoothstep(0.2, 1.0, d)) * step(q.y, 0.6);
  }
  float crowd = -0.30 + 0.05 * abs(sin(q.x * 17.0 + who)) + 0.02 * sin(q.x * 5.0 + t * 4.0);
  return mix(c, vec3(0.01, 0.01, 0.03), smoothstep(crowd + w, crowd - w, q.y));
}
vec3 mwAdvert(vec2 p) {
  float clock = uMwTime / 6.0 + vMwWho * 0.37, at = fract(clock), id = floor(clock) + vMwWho;
  vec3 c = mwScene(id, p, uMwTime);
  if (at > 0.93) c = mix(c, mwScene(id + 1.0, p, uMwTime), smoothstep(0.0, 0.06, (at - 0.93) - 0.03 * (p.x + 0.5) * 0.5));
  vec2 k = p * 160.0; float far = smoothstep(0.25, 0.6, fwidth(k.y)); // the lamps of the screen, one by one up close
  vec2 f = abs(fract(k) - 0.5);
  return c * mix(1.25 * (1.0 - smoothstep(0.30, 0.46, length(f))), 0.85, far);
}
`;
