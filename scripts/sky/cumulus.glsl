#version 300 es
// Small fair-weather clouds, one a cell: columns = four clouds, lower row = the sun behind the viewer's left shoulder, upper row = the sun behind the cloud.
// Same three numbers as `clouds.glsl` (R sun, G sky, B how much it hides), so `air.ts` gives the colours of the hour.
precision highp float; precision highp sampler3D;
uniform sampler3D uNoise; uniform vec2 uSize, uAt; out vec4 o;
float remap(float v, float a, float b, float c, float d) { return c + clamp((v - a) / (b - a), 0.0, 1.0) * (d - c); }
float SEED;
float hash(float n) { return fract(sin(n * 12.9898 + SEED * 4.137) * 43758.5453); }
float smax_(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (a - b) / k, 0.0, 1.0); return mix(b, a, h) + k * h * (1.0 - h); }
/** 1 deep in the heap, 0 at its skin: towers of uneven height on one flat base. */
float heap(vec3 p) {
  float d = -1.0;
  for (int i = 0; i < 9; i++) {
    float n = float(i), at = (n + 0.5) / 9.0 * 2.0 - 1.0;
    float tall = (1.0 - 0.75 * at * at) * (0.35 + 0.65 * hash(n + 1.0));
    vec3 c = vec3(at * 0.95 + 0.12 * (hash(n + 20.0) - 0.5), 0.05 + 0.30 * tall, (hash(n + 40.0) - 0.5) * 0.7);
    vec3 r = vec3(0.24 + 0.16 * hash(n + 60.0), 0.16 + 0.38 * tall, 0.26 + 0.14 * hash(n + 80.0));
    d = smax_(d, 1.0 - length((p - c) / r), 0.12);
  }
  return d;
}
float density(vec3 p, bool fine) {
  if (p.y < -0.12 || p.y > 1.15) return 0.0;
  vec3 q = p + vec3(SEED * 3.7, 0.0, SEED * 1.9);
  vec4 n = texture(uNoise, q * 0.43);
  float d = heap(p + (n.gbr - 0.5) * 0.34) * 0.85 + (n.g - 0.5) * 0.95;
  d *= smoothstep(-0.05, 0.09, p.y + (n.r - 0.5) * 0.08);
  if (d <= 0.0) return 0.0;
  if (fine) {
    vec4 e = texture(uNoise, q * 1.15 + 0.3), e2 = texture(uNoise, q * 3.1);
    float eat = e.g * 0.45 + e.b * 0.3 + e2.b * 0.25;
    eat = mix(1.0 - eat, eat, clamp(p.y * 5.0, 0.0, 1.0)); // wisps under, billows above
    d -= (1.0 - eat) * 0.62;
  }
  return clamp(d * 2.6, 0.0, 1.0);
}
float phase(float mu, float g) { return (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5); }
void main() {
  vec2 cell = (gl_FragCoord.xy + uAt) / uSize * vec2(4.0, 2.0), id = floor(cell), f = fract(cell);
  SEED = id.x + 3.0;
  vec3 view = normalize(vec3(0.0, 0.16, -1.0)), up = normalize(vec3(0.0, 1.0, 0.16)); // seen a little from below
  vec3 at = vec3((f.x - 0.5) * 2.9, 0.0, 0.0) + up * ((f.y - 0.5) * 1.45 + 0.44);
  vec3 sun = id.y < 0.5 ? normalize(vec3(-0.62, 0.62, 0.48)) : normalize(vec3(-0.42, 0.52, -0.74));
  const int N = 96; float dt = 2.0 / float(N), T = 1.0, lit_ = 0.0, sky = 0.0, mu = dot(view, sun);
  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  for (int i = 0; i < N && T > 0.01; i++) {
    vec3 p = at + view * ((float(i) + jitter) * dt - 1.0);
    float s = density(p, true) * 26.0; if (s <= 0.0) continue;
    float tau = 0.0, st = 0.025; vec3 l = p;
    for (int k = 0; k < 7; k++) { l += sun * st; tau += density(l, k < 4) * 26.0 * st; st *= 1.6; }
    float lit = 0.0, w = 1.0, th = 1.0, g = 1.0;
    for (int k = 0; k < 3; k++) { lit += w * exp(-tau * th) * mix(phase(mu, -0.2 * g), phase(mu, 0.75 * g), 0.4) * (1.0 - 0.5 * exp(-2.0 * tau * th - s * 0.1)); w *= 0.6; th *= 0.3; g *= 0.5; }
    float step_ = exp(-s * dt);
    lit_ += T * (1.0 - step_) * lit; sky += T * (1.0 - step_) * (0.45 + 0.55 * clamp(p.y * 1.5, 0.0, 1.0)); T *= step_;
  }
  float hide = 1.0 - T;
  if (hide > 0.0) { lit_ /= hide; sky /= hide; }
  float some = smoothstep(0.0, 0.03, hide); lit_ = mix(0.9, lit_, some); sky = mix(0.8, sky, some); // no dark rim where nothing is
  vec2 e = min(f, 1.0 - f); hide *= smoothstep(0.0, 0.03, min(e.x, e.y));
  o = vec4(clamp(sqrt(lit_ / 2.5), 0.0, 1.0), clamp(sky, 0.0, 1.0), hide, 1.0);
}
