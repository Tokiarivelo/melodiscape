/**
 * Street lamps of a town, at their real size (models `street_lamp`, a lantern, and `street_mast`, a mast with its arm:
 * `scripts/blender/build_street.py`). They stand on the kerb between the crossings, one side then the other, and throw a warm pool of
 * light on the road once it is dark. A lamp appears when the growing town reaches it. Pure in song time.
 */
import {
  Float32BufferAttribute,
  AdditiveBlending,
  BufferGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  Group,
  InstancedMesh,
  Matrix4,
  MeshBasicMaterial,
  PlaneGeometry,
  Quaternion,
  Vector3,
} from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { cityFront, lampSpots, type City, type LampSpot } from '@/engine/city';
import { GLASS_LIGHT } from '../shapes/city-materials';
import { qualityStore } from '../quality-tier';
import { radialAlphaTexture } from '../glyphs/halo-texture';
import { MatterSwarm } from './matter-swarm';

export { lampSpots, type LampSpot };

/** Height of a lamp in units of the town: a lantern of 4.7 m. */
const HEIGHT = 0.188;

const merge = (parts: BufferGeometry[]): BufferGeometry => {
  const g = mergeGeometries(parts.map((p) => (p.index ? p.toNonIndexed() : p))) ?? parts[0]!;
  for (const p of parts) p.dispose();
  g.deleteAttribute('uv');
  return g;
};

/** The plain post drawn until the model is there: base, shaft and the roof of the lantern. */
export function postGeometry(low = false): BufferGeometry {
  const sides = low ? 5 : 10;
  return merge([
    new CylinderGeometry(0.005, 0.008, 0.036, sides).translate(0, 0.018, 0),
    new CylinderGeometry(0.002, 0.003, HEIGHT - 0.066, sides).translate(0, 0.036 + (HEIGHT - 0.066) / 2, 0),
    new ConeGeometry(0.0135, 0.012, 4).rotateY(Math.PI / 4).translate(0, HEIGHT - 0.006, 0),
  ]);
}

function glassGeometry(): BufferGeometry {
  return new CylinderGeometry(0.0125, 0.007, 0.018, 4).rotateY(Math.PI / 4).translate(0, HEIGHT - 0.021, 0);
}

const Y_UP = new Vector3(0, 1, 0);
const IRON = new Color('#1d1f24');
const GLOW = new Color('#ffd58a').multiplyScalar(1.6);

/** Headset tier: post and lit glass in one geometry, coloured per vertex, so a lamp costs one draw call, not two. */
export function lampGeometry(): BufferGeometry {
  const paint = (g: BufferGeometry, c: Color): BufferGeometry => {
    const n = g.getAttribute('position').count;
    const rgb = new Float32Array(n * 3);
    for (let i = 0; i < n; i += 1) c.toArray(rgb, i * 3);
    g.setAttribute('color', new Float32BufferAttribute(rgb, 3));
    return g;
  };
  const glass = glassGeometry().toNonIndexed();
  glass.deleteAttribute('uv');
  const post = postGeometry(true);
  const merged = mergeGeometries([paint(post, IRON), paint(glass, GLOW)])!;
  post.dispose();
  glass.dispose();
  return merged;
}

/** Light of the pools on the road at night; none by day. */
const POOL = 0.55;

export class StreetLamps {
  readonly object = new Group();
  /** The lamps themselves: lanterns in a village, masts with an arm over the road in a city. The headset tier keeps one plain mesh. */
  private readonly lamps: MatterSwarm | null;
  private readonly plain: InstancedMesh | null;
  private readonly pools: InstancedMesh;
  private readonly glowing: MeshBasicMaterial;
  private readonly spots: LampSpot[];
  private readonly m = new Matrix4();
  private readonly at = new Vector3();
  private readonly one = new Vector3(1, 1, 1);
  private shown = -1;
  private readonly disposables: Array<{ dispose(): void }> = [];

  constructor(private readonly city: City, private readonly durationSec: number, modern = false) {
    this.object.name = 'street-lamps';
    this.spots = lampSpots(city).sort((a, b) => a.key - b.key); // the first `count` are the ones the town has reached
    const n = Math.max(1, this.spots.length);
    const low = qualityStore.quality === 'low';
    const reach = modern ? 0.055 : 0; // a mast throws its light on the road, not at its foot
    this.glowing = new MeshBasicMaterial({ map: radialAlphaTexture(), color: new Color('#ffb85c'), transparent: true, opacity: 0, blending: AdditiveBlending, depthWrite: false, toneMapped: false });
    const poolGeometry = new PlaneGeometry(0.7, 0.7).rotateX(-Math.PI / 2).translate(0, 0.0175, reach);
    this.pools = new InstancedMesh(poolGeometry, this.glowing, n);
    this.pools.renderOrder = 2;
    this.disposables.push(poolGeometry, this.glowing, this.glowing.map!);
    if (low) {
      const material = new MeshBasicMaterial({ vertexColors: true });
      this.plain = new InstancedMesh(lampGeometry(), material, n);
      this.lamps = null;
      this.disposables.push(this.plain.geometry, material);
    } else {
      this.plain = null;
      this.lamps = new MatterSwarm(this.object, modern ? 'street_mast' : 'street_lamp', n, { standIn: { geometry: postGeometry(), material: new MeshBasicMaterial({ color: IRON }) } });
    }
    this.spots.forEach((s, i) => {
      this.m.compose(this.at.set(s.x, 0, s.z), this.turn.setFromAxisAngle(Y_UP, s.facing), this.one);
      this.pools.setMatrixAt(i, this.m);
      this.plain?.setMatrixAt(i, this.m);
      this.lamps?.place(i, s.x, 0, s.z, s.facing);
    });
    for (const mesh of this.meshes()) {
      mesh.frustumCulled = false;
      mesh.count = 0;
      this.object.add(mesh);
    }
    this.update(0);
  }

  private readonly turn = new Quaternion();

  /** Lamps whose distance from the centre the town has reached at time `t` stand; the others are not there yet. */
  update(t: number): void {
    const front = cityFront(this.city, t, this.durationSec);
    if (this.shown !== front) {
      this.shown = front;
      const next = this.spots.findIndex((s) => s.key >= front);
      const count = next < 0 ? this.spots.length : next;
      for (const mesh of this.meshes()) mesh.count = count;
      if (this.lamps) this.lamps.count = count;
    }
    this.sync();
  }

  /** Which lamp is drawn with how much detail, and how strong its light is at this hour: also while the song is paused. */
  sync(): void {
    const night = (Math.max(0, GLASS_LIGHT.night.value - 0.1) / 0.86) ** 2; // no pool of light on a sunny road
    this.glowing.opacity = POOL * night;
    this.pools.visible = night > 0.02 && this.pools.count > 0;
    this.lamps?.sync();
  }

  private meshes(): InstancedMesh[] {
    return this.plain ? [this.plain, this.pools] : [this.pools];
  }

  dispose(): void {
    this.lamps?.dispose();
    for (const d of this.disposables) d.dispose();
    this.object.removeFromParent();
  }
}

