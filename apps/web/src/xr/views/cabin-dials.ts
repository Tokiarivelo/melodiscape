/**
 * The needles and the artificial horizons of a cabin (`engine/cabin-life.ts` says where they are and what they show). All the needles are one
 * instanced mesh, all the horizons another: two draw calls, whatever the number of instruments. In the frame of the cabin, metres.
 */
import { BufferAttribute, BufferGeometry, Color, DoubleSide, Float32BufferAttribute, Group, InstancedMesh, Matrix4, Mesh, MeshBasicMaterial, ShaderMaterial, Vector2, Vector3, type Material } from 'three';
import { needleAngle, type CabinDial, type CabinHorizon, type CabinLife, type Flight } from '@/engine/cabin-life';

const RED = new Color('#ff3a20');
const PALE = new Color('#f4ead2');

interface Needle {
  readonly dial: CabinDial;
  readonly index: number;
  /** Turns for one turn of the long needle: a tenth for the short one of an altimeter. */
  readonly gear: number;
  readonly long: number;
}

/** The blade of a needle: its tail, its tip, one unit = the radius of the dial, along y in the plane z = 0. */
function blade(): BufferGeometry {
  const g = new BufferGeometry();
  g.setAttribute('position', new Float32BufferAttribute([-0.036, -0.2, 0, 0.036, -0.2, 0, 0.03, 0.1, 0, 0.008, 0.84, 0, -0.008, 0.84, 0, -0.03, 0.1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 5, 5, 2, 3, 5, 3, 4]);
  return g;
}

/** The place of a needle turned by `angle` (radians clockwise from the top). */
export function needleMatrix(dial: Pick<CabinDial, 'at' | 'right' | 'up' | 'r'>, angle: number, long = 1, lift = 0, into = new Matrix4()): Matrix4 {
  const right = new Vector3(...dial.right);
  const up = new Vector3(...dial.up);
  const out = new Vector3().crossVectors(right, up);
  const tip = up.clone().multiplyScalar(Math.cos(angle)).addScaledVector(right, Math.sin(angle));
  const across = new Vector3().crossVectors(tip, out);
  return into.makeBasis(across.multiplyScalar(dial.r), tip.multiplyScalar(dial.r * long), out).setPosition(dial.at[0] + out.x * lift, dial.at[1] + out.y * lift, dial.at[2] + out.z * lift);
}

/** One quad for each horizon; `aPlate`: place on it in half heights, `aRound`: 1 when its rim is round. */
export function horizonGeometry(horizons: readonly CabinHorizon[]): BufferGeometry {
  const at: number[] = [];
  const plate: number[] = [];
  const index: number[] = [];
  horizons.forEach((h, n) => {
    for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) {
      for (let k = 0; k < 3; k += 1) at.push(h.at[k]! + (h.right[k]! * a * h.w + h.up[k]! * b * h.h) / 2);
      plate.push((a * h.w) / h.h, b, h.round ? 1 : 0);
    }
    index.push(n * 4, n * 4 + 1, n * 4 + 2, n * 4, n * 4 + 2, n * 4 + 3);
  });
  const g = new BufferGeometry();
  g.setAttribute('position', new Float32BufferAttribute(at, 3));
  g.setAttribute('aPlate', new Float32BufferAttribute(plate, 3));
  g.setIndex(new BufferAttribute(new Uint16Array(index), 1));
  return g;
}

/** Sky over ground, a bar every ten degrees; they lean against the craft, so the line stays level with the true horizon. */
function horizonMaterial(lean: { value: Vector2 }): ShaderMaterial {
  return new ShaderMaterial({
    side: DoubleSide,
    uniforms: { uLean: lean },
    vertexShader: `attribute vec3 aPlate; varying vec3 vPlate;
void main() {
  vPlate = aPlate;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  /* seat */
}`,
    fragmentShader: `uniform vec2 uLean; varying vec3 vPlate;
void main() {
  if (vPlate.z > 0.5 && dot(vPlate.xy, vPlate.xy) > 1.0) discard;
  float c = cos(uLean.y), s = sin(uLean.y);
  vec2 p = vec2(c * vPlate.x + s * vPlate.y, c * vPlate.y - s * vPlate.x);
  float up = p.y + uLean.x * 2.3, w = max(fwidth(up), 1e-4);
  vec3 col = mix(vec3(0.19, 0.088, 0.018), vec3(0.028, 0.24, 0.62), smoothstep(-w, w, up));
  float line = 1.0 - smoothstep(0.014, 0.014 + 1.5 * w, abs(up));
  float step10 = 0.4014, k = floor(up / step10 + 0.5), near = abs(up - k * step10);
  float wide = mod(abs(k), 2.0) > 0.5 ? 0.16 : 0.28;
  float bar = (1.0 - smoothstep(0.010, 0.010 + 1.5 * w, near)) * step(abs(p.x), wide) * step(0.5, abs(k)) * step(abs(k), 6.5);
  gl_FragColor = vec4(mix(col, vec3(0.92), max(line, bar)), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,
  });
}

export class CabinDials {
  readonly object = new Group();
  private readonly needles: readonly Needle[];
  private readonly mesh: InstancedMesh | null = null;
  private readonly lean = { value: new Vector2() };
  private readonly trash: { dispose(): void }[] = [];
  private readonly m = new Matrix4();

  /** `deep`: gives a material the depth of the cabin (`ride-cockpit.ts`). */
  constructor(life: Pick<CabinLife, 'dials' | 'horizons'>, deep: (material: Material) => void) {
    this.object.name = 'cabin-dials';
    this.needles = life.dials.flatMap((dial, index): Needle[] => (dial.shows === 'alt' ? [{ dial, index, gear: 0.1, long: 0.62 }, { dial, index, gear: 1, long: 1 }] : [{ dial, index, gear: 1, long: 1 }]));
    if (this.needles.length > 0) {
      const material = new MeshBasicMaterial({ side: DoubleSide });
      deep(material);
      const geometry = blade();
      this.mesh = new InstancedMesh(geometry, material, this.needles.length);
      this.mesh.frustumCulled = false;
      this.needles.forEach((n, i) => this.mesh!.setColorAt(i, n.gear < 1 ? PALE : RED));
      this.object.add(this.mesh);
      this.trash.push(geometry, material, this.mesh);
    }
    if (life.horizons.length > 0) {
      const material = horizonMaterial(this.lean);
      deep(material);
      const mesh = new Mesh(horizonGeometry(life.horizons), material);
      mesh.frustumCulled = false;
      this.object.add(mesh);
      this.trash.push(mesh.geometry, material);
    }
  }

  /** `pitch`, `roll`: nose up and lean to the right, radians. */
  update(flight: Flight, pitch: number, roll: number, t: number): void {
    this.lean.value.set(pitch, roll);
    if (!this.mesh) return;
    this.needles.forEach(({ dial, index, gear, long }, i) => {
      const angle = needleAngle(dial, flight, t, index);
      this.mesh!.setMatrixAt(i, needleMatrix(dial, angle * gear, long, gear < 1 ? 0 : 0.0006, this.m));
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  dispose(): void {
    for (const x of this.trash) x.dispose();
  }
}
