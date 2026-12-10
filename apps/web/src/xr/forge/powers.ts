/**
 * The powers of the figurines (spec 18): light rings and orbs the figure sends out during its encore, one signature
 * per figure. Everything is a pure function of the `Performance`, so seeking shows the same effect.
 */
import {
  AdditiveBlending,
  DoubleSide,
  Group,
  Mesh,
  MeshBasicMaterial,
  RingGeometry,
  SphereGeometry,
} from 'three';
import type { PerformerId, Performance } from '@/engine/forge/performance';

interface RingSpec {
  /** Height range (stage units) the ring travels through during its life. */
  readonly y: readonly [number, number];
  /** Radius range. */
  readonly r: readonly [number, number];
  /** Delay inside the cycle, seconds. */
  readonly delay: number;
  readonly thick?: number;
}

interface PowerSpec {
  readonly color: string;
  /** `cycle`: every `period` seconds of the encore; `beat`: on every beat. */
  readonly clock: 'cycle' | 'beat';
  readonly period: number;
  readonly life: number;
  readonly rings: readonly RingSpec[];
  /** Orbiting orbs: count, orbit radius, height, turns per second. */
  readonly orbs?: { readonly count: number; readonly radius: number; readonly y: number; readonly speed: number };
}

export const POWERS: Record<PerformerId, PowerSpec> = {
  // The bard's song: rings of sound rising from the lyre past her head.
  'lyra-strand': { color: '#8ff3ff', clock: 'cycle', period: 4, life: 1.9, rings: [
    { y: [0.4, 1.1], r: [0.2, 0.55], delay: 0 },
    { y: [0.4, 1.1], r: [0.2, 0.55], delay: 0.28 },
    { y: [0.4, 1.1], r: [0.2, 0.55], delay: 0.56 },
  ] },
  // The warden's blow: a golden shockwave when the sword is planted (1.12 s into every 8 s cycle).
  'iron-warden': { color: '#ffc247', clock: 'cycle', period: 8, life: 1.2, rings: [
    { y: [0.02, 0.05], r: [0.12, 1.0], delay: 1.12, thick: 1.4 },
    { y: [0.02, 0.3], r: [0.1, 0.7], delay: 1.2 },
  ] },
  // The guardian's bass: a pressure ring on every beat.
  bassbreaker: { color: '#ff9a3c', clock: 'beat', period: 1, life: 0.7, rings: [
    { y: [0.02, 0.04], r: [0.15, 0.98], delay: 0, thick: 1.3 },
    { y: [0.45, 0.45], r: [0.2, 0.7], delay: 0.1 },
  ] },
  // The scout's echo: three sonar rings at head height, one after the other.
  'echo-fox': { color: '#9bff9b', clock: 'cycle', period: 3, life: 1.6, rings: [
    { y: [0.75, 0.8], r: [0.12, 0.95], delay: 0 },
    { y: [0.75, 0.8], r: [0.12, 0.95], delay: 0.35 },
    { y: [0.75, 0.8], r: [0.12, 0.95], delay: 0.7 },
  ] },
  // The regent's green fire: orbs circling him and a slow ring of fire on the ground.
  'hollow-regent': { color: '#38e05a', clock: 'cycle', period: 5, life: 2.4, rings: [
    { y: [0.03, 0.03], r: [0.25, 1.0], delay: 0, thick: 1.2 },
  ], orbs: { count: 5, radius: 0.42, y: 0.55, speed: 0.35 } },
};

export interface Powers {
  readonly root: Group;
  update(id: PerformerId | null, performance: Performance | null): void;
  dispose(): void;
}

const MAX_RINGS = 4;
const MAX_ORBS = 6;

export function createPowers(): Powers {
  const root = new Group();
  root.visible = false;
  const ringGeometry = new RingGeometry(0.94, 1, 64);
  ringGeometry.rotateX(-Math.PI / 2);
  const orbGeometry = new SphereGeometry(0.035, 12, 8);
  const materials: MeshBasicMaterial[] = [];
  const material = (): MeshBasicMaterial => {
    const m = new MeshBasicMaterial({ color: '#ffffff', transparent: true, blending: AdditiveBlending, depthWrite: false, side: DoubleSide });
    materials.push(m);
    return m;
  };
  const rings = Array.from({ length: MAX_RINGS }, () => new Mesh(ringGeometry, material()));
  const orbs = Array.from({ length: MAX_ORBS }, () => new Mesh(orbGeometry, material()));
  for (const m of [...rings, ...orbs]) {
    m.visible = false;
    root.add(m);
  }

  return {
    root,
    update(id, performance) {
      root.visible = id !== null && performance !== null;
      if (!id || !performance) return;
      const spec = POWERS[id];
      const clock = spec.clock === 'beat' ? performance.beatAge : performance.tau % spec.period;
      rings.forEach((ring, i) => {
        const r = spec.rings[i];
        const age = r ? (clock - r.delay) / spec.life : -1;
        ring.visible = !!r && age >= 0 && age < 1;
        if (!ring.visible || !r) return;
        const m = ring.material as MeshBasicMaterial;
        m.color.set(spec.color);
        m.opacity = 0.75 * (1 - age) ** 1.6 * performance.envelope;
        const radius = r.r[0] + (r.r[1] - r.r[0]) * (1 - (1 - age) ** 2);
        ring.position.y = r.y[0] + (r.y[1] - r.y[0]) * age;
        ring.scale.set(radius, 1, radius);
        ring.scale.x *= r.thick ?? 1;
        ring.scale.z *= r.thick ?? 1;
      });
      orbs.forEach((orb, i) => {
        const o = spec.orbs;
        orb.visible = !!o && i < o.count;
        if (!o || !orb.visible) return;
        const a = (i / o.count + performance.tau * o.speed) * Math.PI * 2;
        orb.position.set(Math.cos(a) * o.radius, o.y + 0.05 * Math.sin(a * 2 + i), Math.sin(a) * o.radius);
        orb.scale.setScalar((0.8 + 0.6 * performance.beat) * performance.envelope);
        const m = orb.material as MeshBasicMaterial;
        m.color.set(spec.color);
        m.opacity = 0.9 * performance.envelope;
      });
    },
    dispose() {
      ringGeometry.dispose();
      orbGeometry.dispose();
      for (const m of materials) m.dispose();
    },
  };
}
