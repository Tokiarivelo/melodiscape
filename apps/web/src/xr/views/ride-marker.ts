/**
 * Halo of the vehicle the ride view follows (V01): a pulsing ring of light round it and an arrow above, so from the
 * Explore, Walk or cinematic view one sees which vehicle is "mine". It lives in the plate space (a child of the scene
 * root), is sized from the vehicle length, and pulses from the song time, so a seek shows the same picture.
 */
import { AdditiveBlending, ConeGeometry, Color, DoubleSide, Group, Mesh, MeshBasicMaterial, RingGeometry, type BufferGeometry } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const HALO_COLOUR = '#7cf3ff';
const RING_INNER = 0.85;
const RING_OUTER = 1.05;
/** Ring radius and arrow height, in vehicle lengths. */
const RING_RADIUS = 1.1;
const ARROW_LIFT = 1.4;
const ARROW_SIZE = 0.45;
const PULSE_HZ = 0.8;
const RENDER_ORDER = 40;

/** Ring and arrow in one geometry (one draw call), in vehicle lengths: the ring on the ground, the arrow above it. */
export function markerGeometry(): BufferGeometry {
  const ring = new RingGeometry(RING_INNER * RING_RADIUS, RING_OUTER * RING_RADIUS, 48, 1).rotateX(-Math.PI / 2).toNonIndexed();
  const arrow = new ConeGeometry(0.5 * ARROW_SIZE, ARROW_SIZE, 16).rotateX(Math.PI).translate(0, ARROW_LIFT, 0).toNonIndexed(); // the tip points down at the vehicle
  const merged = mergeGeometries([ring, arrow])!;
  ring.dispose();
  arrow.dispose();
  return merged;
}

export class RideMarker {
  readonly object = new Group();
  private readonly mesh: Mesh;
  private readonly material = new MeshBasicMaterial({
    color: new Color(HALO_COLOUR),
    transparent: true,
    opacity: 0.8,
    blending: AdditiveBlending,
    side: DoubleSide,
    depthWrite: false,
    depthTest: false, // seen through the buildings
  });

  constructor() {
    this.object.name = 'ride-marker';
    this.object.visible = false;
    this.mesh = new Mesh(markerGeometry(), this.material);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = RENDER_ORDER;
    this.object.add(this.mesh);
  }

  /** Shows the halo at `at` (plate units) round a vehicle of `size`, or hides it (`at` null). */
  update(at: { x: number; y: number; z: number } | null, size: number, t: number): void {
    this.object.visible = at !== null;
    if (!at) return;
    const pulse = 0.5 + 0.5 * Math.sin(2 * Math.PI * PULSE_HZ * t);
    // The whole halo breathes: the ring widens and the arrow rises with it.
    this.mesh.position.set(at.x, at.y, at.z);
    this.mesh.scale.setScalar(size * (1 + 0.12 * pulse));
    this.material.opacity = 0.55 + 0.35 * pulse;
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    this.material.dispose();
    this.object.removeFromParent();
  }
}
