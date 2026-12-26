/**
 * Small things thrown in the air: jets of paint, chips of clay, sparks. Each one's flight is a function of the time of the song, worked out by the graphics card:
 * nothing to keep, nothing to replay after a jump in the song.
 */
import { DynamicDrawUsage, IcosahedronGeometry, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, MeshBasicMaterial, MeshStandardMaterial, type Color, type IUniform, type Material, type Vector3 } from 'three';

export interface Fleck {
  from: Vector3;
  /** Speed at the start, in heights a second. */
  speed: Vector3;
  at: number;
  life: number;
  size: number;
  colour: Color;
  /** Pull of the ground: 1 for paint and clay, less for a spark. */
  weight?: number;
  /** Keeps its size to the end: it lands on something that takes it in. */
  whole?: boolean;
  /** How much its speed draws it out: 1 for a liquid, near 0 for a ball of clay. */
  soft?: number;
}

/** Fall in heights of the figure a second, a second: slower than the real one, as things look when they are small and filmed close. */
export const FALL = 1.5;

/** The speed that takes something from one place to another in so many seconds. */
export function aimed(from: Vector3, to: Vector3, seconds: number, into: Vector3, weight = 1): Vector3 {
  into.copy(to).sub(from).divideScalar(seconds);
  into.y += 0.5 * FALL * weight * seconds;
  return into;
}

const FLIGHT = /* glsl */ `
  float gone = uT - aWhen.x;
  float k = gone / aWhen.y;
  float shown = step(0.0, k) * step(k, 1.0);
  vec3 pull = vec3(0.0, -${FALL.toFixed(2)} * aWhen.w, 0.0);
  vec3 way = aSpeed + pull * gone;
  vec3 centre = aFrom + aSpeed * gone + 0.5 * pull * gone * gone;
  // What reaches the floor stays on it.
  float landed = step(centre.y, 0.004) * (1.0 - aWhole);
  centre.y = max(centre.y, 0.004);
  float fast = length(way) * (1.0 - landed);
  vec3 along = fast > 1e-4 ? way / length(way) : vec3(0.0, 1.0, 0.0);
  float small = aWhen.z * shown * mix(smoothstep(1.0, 0.72, k), 1.0, aWhole) * smoothstep(0.0, 0.05, k);
  // Longer the faster it goes, thinner for it.
  float far = 1.0 + uStretch * aSoft * fast;
  vec3 local = position * small;
  local += along * dot(position, along) * small * (far - 1.0);
  local /= pow(far, 0.33);
`;

export class Sprays {
  readonly mesh: Mesh;

  /** `lit` for matter, false for light (drawn brighter than white: it glows in the cinema mode); `round`: how fine the ball is. */
  constructor(flecks: readonly Fleck[], time: IUniform<number>, { lit = true, gloss = 0.25, stretch = 1.3, round = 0 }: { lit?: boolean; gloss?: number; stretch?: number; round?: number } = {}) {
    const ball = new IcosahedronGeometry(1, round);
    // Few faces, but shaded as a ball.
    ball.setAttribute('normal', ball.attributes.position!.clone());
    const geometry = new InstancedBufferGeometry();
    geometry.setAttribute('position', ball.attributes.position!);
    geometry.setAttribute('normal', ball.attributes.normal!);
    geometry.instanceCount = flecks.length;
    const put = (name: string, size: number, of: (f: Fleck) => readonly number[]): void => {
      const data = new Float32Array(flecks.length * size);
      flecks.forEach((f, i) => data.set(of(f), i * size));
      geometry.setAttribute(name, new InstancedBufferAttribute(data, size).setUsage(DynamicDrawUsage));
    };
    put('aFrom', 3, (f) => f.from.toArray());
    put('aSpeed', 3, (f) => f.speed.toArray());
    put('aWhen', 4, (f) => [f.at, f.life, f.size, f.weight ?? 1]);
    put('aColour', 3, (f) => f.colour.toArray());
    put('aWhole', 1, (f) => [f.whole ? 1 : 0]);
    put('aSoft', 1, (f) => [f.soft ?? 1]);
    const material: Material = lit ? new MeshStandardMaterial({ roughness: gloss }) : new MeshBasicMaterial({ toneMapped: false });
    material.name = lit ? 'spray' : 'spark';
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { uT: time, uStretch: { value: stretch } });
      shader.vertexShader = `uniform float uT;\nuniform float uStretch;\nattribute vec3 aFrom;\nattribute vec3 aSpeed;\nattribute vec4 aWhen;\nattribute float aWhole;\nattribute float aSoft;\nattribute vec3 aColour;\nvarying vec3 vFleck;\n${shader.vertexShader}`.replace(
        '#include <begin_vertex>',
        `${FLIGHT}\n  vec3 transformed = centre + local;\n  vFleck = aColour;`,
      );
      shader.fragmentShader = `varying vec3 vFleck;\n${shader.fragmentShader}`.replace('#include <color_fragment>', '#include <color_fragment>\n  diffuseColor.rgb = vFleck;');
    };
    material.customProgramCacheKey = () => `spray-${lit}`;
    this.mesh = new Mesh(geometry, material);
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = false;
  }

  dispose(): void {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    (this.mesh.material as Material).dispose();
  }
}
