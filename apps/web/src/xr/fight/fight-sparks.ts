/** The spark of a blow: one square that looks at us, drawn from the `Spark` of a state and nothing else. Struck, a star; in guard, an arc that opens; parried, a ring of light. Small on purpose: it never lights the whole picture. */
import { AdditiveBlending, Color, Mesh, PlaneGeometry, ShaderMaterial, type PerspectiveCamera } from 'three';
import type { Spark, SparkKind } from '../../engine/duel/types';

interface Look {
  /** What is drawn: 0 a star, 1 a ring. */
  readonly shape: number;
  readonly colour: number;
  readonly size: number;
  readonly seconds: number;
}
const LOOKS: Readonly<Record<SparkKind, Look>> = {
  struck: { shape: 0, colour: 0xffb14a, size: 0.75, seconds: 0.26 },
  thrown: { shape: 0, colour: 0xffd9a0, size: 0.95, seconds: 0.3 },
  guarded: { shape: 1, colour: 0x5fb6ff, size: 0.6, seconds: 0.24 },
  parried: { shape: 1, colour: 0xfff3c4, size: 0.95, seconds: 0.4 },
  burst: { shape: 1, colour: 0xffc15a, size: 2.1, seconds: 0.45 },
};

const VERTEX = /* glsl */ `
varying vec2 vAt;
void main() {
  vAt = position.xy * 2.0;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;
const FRAGMENT = /* glsl */ `
uniform vec3 colour;
uniform float age;
uniform float shape;
uniform float seed;
varying vec2 vAt;
float hash(float n) { return fract(sin(n * 127.1 + seed * 31.7) * 43758.5453); }
void main() {
  float far = length(vAt);
  float left = 1.0 - age;
  // Widest from its second picture: what opens slowly looks like a balloon.
  float open = 1.0 - 0.45 * left * left * left * left;
  float light;
  if (shape < 0.5) {
    float turn = (atan(vAt.y, vAt.x) / 6.2831853 + 0.5) * 11.0;
    float ray = hash(floor(turn));
    float thin = 1.0 - abs(fract(turn) - 0.5) * 2.0;
    float tip = open * (0.45 + 0.55 * ray);
    float along = smoothstep(tip, tip * 0.35, far) * smoothstep(open * 0.55 * age, open * 0.55 * age + 0.12, far);
    light = along * smoothstep(0.25, 0.9, thin) + left * left * smoothstep(0.34, 0.0, far) * 1.4;
  } else {
    float edge = abs(far - open * 0.86);
    light = smoothstep(0.10 * left + 0.015, 0.0, edge) + 0.35 * left * smoothstep(open * 0.86, 0.0, far) * smoothstep(0.0, 0.2, left);
  }
  light *= left * smoothstep(1.0, 0.92, far);
  gl_FragColor = vec4(mix(colour, vec3(1.0), clamp(light * 0.8 - 0.35, 0.0, 0.85)) * light, light);
}`;

export class FightSparks {
  readonly mesh: Mesh<PlaneGeometry, ShaderMaterial>;

  constructor() {
    const uniforms = { colour: { value: new Color() }, age: { value: 0 }, shape: { value: 0 }, seed: { value: 0 } };
    this.mesh = new Mesh(new PlaneGeometry(1, 1), new ShaderMaterial({ uniforms, vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthTest: false, depthWrite: false, blending: AdditiveBlending, toneMapped: false }));
    this.mesh.renderOrder = 20;
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
  }

  /** `scale`: heights of a fighter to units of the scene. */
  show(spark: Spark | null, scale: number, camera: PerspectiveCamera): void {
    const look = spark && LOOKS[spark.kind];
    this.mesh.visible = look !== null && spark!.age < look.seconds;
    if (!this.mesh.visible) return;
    const { x, y, age, power } = spark!;
    const { uniforms } = this.mesh.material;
    uniforms.colour!.value.setHex(look!.colour);
    uniforms.age!.value = age / look!.seconds;
    uniforms.shape!.value = look!.shape;
    // The same blow keeps the same rays from its first picture to its last.
    uniforms.seed!.value = Math.abs(Math.sin(x * 12.9 + y * 78.2 + power * 3.1));
    this.mesh.position.set(x * scale, y * scale, 0.3 * scale);
    this.mesh.quaternion.copy(camera.quaternion);
    this.mesh.scale.setScalar(look!.size * (0.6 + 0.7 * power) * scale);
  }

  dispose(): void {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}
