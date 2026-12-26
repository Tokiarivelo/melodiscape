#version 300 es
// One picture of the clouds over the whole upper sky. Columns: azimuth (0 = +x, a quarter = +z). Rows: height^0.6 (more pixels near the horizon).
// R: light of the sun that reaches the cloud; G: light of the sky; B: how much of the sky it hides. The colours are given by the app (`air.ts`).
precision highp float; precision highp sampler3D;
uniform sampler3D uNoise; uniform vec2 uSize; uniform vec3 uSun; uniform float uCover, uThick, uDense, uVeil, uSeed; out vec4 o;
const float EARTH = 6371.0, PI = 3.14159265;
float LOW = 1.3, HIGH;
float ring(vec3 d, float at) { float b = EARTH * d.y; return -b + sqrt(b * b + (EARTH + at) * (EARTH + at) - EARTH * EARTH); }
float remap(float v, float a, float b, float c, float d) { return c + clamp((v - a) / (b - a), 0.0, 1.0) * (d - c); }
float height(vec3 p) { return (length(p + vec3(0, EARTH, 0)) - EARTH - LOW) / (HIGH - LOW); }
float density(vec3 p, bool fine) {
  float h = height(p); if (h < 0.0 || h > 1.0) return 0.0;
  vec3 q = p + vec3(uSeed * 17.3, 0, uSeed * 9.1);
  float where_ = texture(uNoise, vec3(q.xz * 0.0131, 0.37)).r * 0.6 + texture(uNoise, vec3(q.zx * 0.0052, 0.71)).g * 0.4; // fields of clouds and open sky between
  float tall = clamp(0.35 + 1.3 * texture(uNoise, vec3(q.xz * 0.013, 0.13)).g, 0.25, 1.0);              // not all the same height
  float shape = smoothstep(0.0, 0.07, h) * smoothstep(tall, tall * 0.35, h);                             // flat base, round top
  vec4 n = texture(uNoise, q * vec3(0.047, 0.075, 0.047));
  float b = remap(n.r, 1.0 - n.g * 0.55 - 0.25, 1.0, 0.0, 1.0) * shape;
  float cover = clamp(uCover + (where_ - 0.5) * 1.5, 0.0, 1.0);
  float c = remap(b, 1.0 - cover, 1.0, 0.0, 1.0) * cover;
  if (c <= 0.0 || !fine) return c;
  vec4 e = texture(uNoise, q * 0.26 + vec3(0, 0.3, 0)), e2 = texture(uNoise, q * 0.93);
  float eat = e.g * 0.42 + e.b * 0.28 + e2.b * 0.3;
  eat = mix(1.0 - eat, eat, clamp(h * 5.0, 0.0, 1.0)); // wisps under, billows above
  return remap(c, eat * 0.5, 1.0, 0.0, 1.0);
}
float phase(float mu, float g) { return (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5); }
void main() {
  vec2 uv = gl_FragCoord.xy / uSize; HIGH = LOW + uThick;
  float a = uv.x * 2.0 * PI, up = pow(uv.y, 1.0 / 0.6), flat_ = sqrt(max(0.0, 1.0 - up * up));
  vec3 d = vec3(cos(a) * flat_, up, sin(a) * flat_);
  float t0 = ring(d, LOW), t1 = min(ring(d, HIGH), t0 + 22.0), mu = dot(d, uSun);
  int N = 110; float dt = (t1 - t0) / float(N);
  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  float T = 1.0, sun = 0.0, sky = 0.0;
  for (int i = 0; i < N && T > 0.01; i++) {
    vec3 p = d * (t0 + (float(i) + jitter) * dt);
    float s = density(p, true) * uDense; if (s <= 0.0) continue;
    float tau = 0.0, st = 0.07; vec3 l = p;
    for (int k = 0; k < 7; k++) { l += uSun * st; tau += density(l, k < 3) * uDense * st; st *= 1.65; }
    float lit = 0.0, w = 1.0, th = 1.0, g = 1.0; // three orders of light inside the cloud
    for (int k = 0; k < 3; k++) { lit += w * exp(-tau * th) * mix(phase(mu, -0.2 * g), phase(mu, 0.75 * g), 0.4) * (1.0 - 0.6 * exp(-2.0 * tau * th - s * 0.15)); w *= 0.55; th *= 0.35; g *= 0.5; }
    float step_ = exp(-s * dt), h = height(p);
    sun += T * (1.0 - step_) * lit; sky += T * (1.0 - step_) * (0.35 + 0.65 * clamp(h * 1.4, 0.0, 1.0)); T *= step_;
  }
  float hide = 1.0 - T;
  if (hide > 0.0) { sun /= hide; sky /= hide; }
  // a veil of ice very high: long combed streaks
  float far = ring(d, 9.0); vec2 c = (d * far).xz; float turn = texture(uNoise, vec3(c * 0.006, 0.5)).r - 0.5;
  mat2 m = mat2(cos(0.5 + turn), sin(0.5 + turn), -sin(0.5 + turn), cos(0.5 + turn)); c = m * c;
  float streak = texture(uNoise, vec3(c * vec2(0.012, 0.055), 0.2)).r * 0.6 + texture(uNoise, vec3(c * vec2(0.03, 0.19), 0.6)).g * 0.28 + texture(uNoise, vec3(c * vec2(0.09, 0.5), 0.9)).b * 0.12;
  float patch_ = smoothstep(0.35, 0.75, texture(uNoise, vec3(c * 0.008, 0.85)).r);
  float veil = uVeil * smoothstep(0.42, 0.85, streak) * patch_ * smoothstep(0.03, 0.2, up);
  float all = hide + veil * (1.0 - hide), lv = 0.75 * mix(1.0, min(2.2, phase(mu, 0.6)), 0.4);
  if (all > 0.0) { sun = (sun * hide + lv * veil * (1.0 - hide)) / all; sky = (sky * hide + 0.9 * veil * (1.0 - hide)) / all; }
  float some = smoothstep(0.0, 0.02, all); sun = mix(0.7, sun, some); sky = mix(0.8, sky, some); // no dark rim where nothing is
  o = vec4(clamp(sqrt(sun / 2.5), 0.0, 1.0), clamp(sky, 0.0, 1.0), all, 1.0);
}
