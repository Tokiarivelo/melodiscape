/**
 * The spray can of the paint stage (spec 18): instead of colouring itself, the figure is painted by a can that circles
 * it and climbs from the base, spraying the colour of the part in front of its nozzle. Everything here is a pure
 * function of the paint progress, so seeking shows exactly the same can and the same painted parts.
 */
import {
  AdditiveBlending,
  BufferGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  Float32BufferAttribute,
  Group,
  LinearSRGBColorSpace,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  Points,
  PointsMaterial,
  Quaternion,
  Vector3,
} from 'three';

/** Turns the can makes round the figure over the whole paint stage. */
export const SPRAY_TURNS = 5;
/** Height bands and angle sectors of the colour map. */
export const COLOR_BANDS = 48;
export const COLOR_SECTORS = 16;
/** The can finishes its last turn after the paint stage's first 100 %: `sweepOf(1)` is 1 + 1 / turns. */
export function sweepOf(progress: number): number {
  const p = Math.min(1, Math.max(0, progress));
  return p <= 0 ? 0 : p * (1 + 1 / SPRAY_TURNS);
}

/** Can angle (turns, 0–1, 0.5 = +x) for a sweep value: the same convention as the shader's `forgeAngle`. */
export function sprayTurn(sweep: number): number {
  const t = SPRAY_TURNS * sweep;
  return t - Math.floor(t);
}

/** Height of the can (0 base, 1 top) for a sweep value. */
export function sprayLevel(sweep: number): number {
  return Math.min(1, Math.max(0, sweep));
}

export interface ColorMap {
  readonly cells: readonly Color[];
}

/** Average vertex colour per (height band, angle sector) of a model; empty cells take the colour of their band. */
export function buildColorMap(geometry: BufferGeometry, minY: number, height: number, center: { x: number; y: number }): ColorMap {
  const pos = geometry.getAttribute('position');
  const col = geometry.getAttribute('color');
  const sums = Array.from({ length: COLOR_BANDS * COLOR_SECTORS }, () => [0, 0, 0, 0]);
  const bandSums = Array.from({ length: COLOR_BANDS }, () => [0, 0, 0, 0]);
  if (pos && col) {
    for (let i = 0; i < pos.count; i++) {
      const band = Math.min(COLOR_BANDS - 1, Math.max(0, Math.floor(((pos.getY(i) - minY) / height) * COLOR_BANDS)));
      const a = Math.atan2(pos.getZ(i) - center.y, pos.getX(i) - center.x) / (Math.PI * 2) + 0.5;
      const sector = Math.min(COLOR_SECTORS - 1, Math.max(0, Math.floor(a * COLOR_SECTORS)));
      for (const acc of [sums[band * COLOR_SECTORS + sector]!, bandSums[band]!]) {
        acc[0]! += col.getX(i);
        acc[1]! += col.getY(i);
        acc[2]! += col.getZ(i);
        acc[3]! += 1;
      }
    }
  }
  const toColor = (acc: number[]): Color | null =>
    acc[3]! > 0 ? new Color().setRGB((acc[0]! / acc[3]!) * 1.3, (acc[1]! / acc[3]!) * 1.3, (acc[2]! / acc[3]!) * 1.3, LinearSRGBColorSpace) : null;
  const cells: Color[] = [];
  for (let b = 0; b < COLOR_BANDS; b++) {
    const fallback = toColor(bandSums[b]!) ?? new Color('#cfc8bc');
    for (let s = 0; s < COLOR_SECTORS; s++) cells.push(toColor(sums[b * COLOR_SECTORS + s]!) ?? fallback);
  }
  return { cells };
}

/** The paint the can sprays at a height (0–1) and an angle (turns, 0–1). */
export function sprayColorAt(map: ColorMap, level: number, turn: number): Color {
  const band = Math.min(COLOR_BANDS - 1, Math.max(0, Math.floor(level * COLOR_BANDS)));
  const sector = Math.min(COLOR_SECTORS - 1, Math.max(0, Math.floor(turn * COLOR_SECTORS)));
  return map.cells[band * COLOR_SECTORS + sector]!;
}

export interface SprayCan {
  readonly root: Group;
  /** Places the can for a paint progress; hides it before the stage and after the last turn. */
  update(progress: number, map: ColorMap, minY: number, height: number, center: { x: number; y: number }, radius: number): void;
  dispose(): void;
}

const MIST_DOTS = 36;

export function createSprayCan(): SprayCan {
  const root = new Group();
  root.visible = false;
  const can = new Group();
  can.scale.setScalar(1.6); // readable from the default camera
  root.add(can);
  const metal = new MeshStandardMaterial({ color: '#c9ced6', roughness: 0.3, metalness: 0.85 });
  const label = new MeshStandardMaterial({ color: '#ffffff', roughness: 0.5 });
  const dark = new MeshStandardMaterial({ color: '#23242a', roughness: 0.6 });
  const body = new Mesh(new CylinderGeometry(0.03, 0.03, 0.1, 20), metal);
  const band = new Mesh(new CylinderGeometry(0.0315, 0.0315, 0.05, 20), label);
  band.position.y = -0.005;
  const shoulder = new Mesh(new CylinderGeometry(0.014, 0.03, 0.022, 20), metal);
  shoulder.position.y = 0.061;
  const cap = new Mesh(new CylinderGeometry(0.012, 0.012, 0.02, 14), dark);
  cap.position.y = 0.082;
  const nozzle = new Mesh(new CylinderGeometry(0.004, 0.004, 0.014, 10), metal);
  nozzle.position.y = 0.099;
  can.add(body, band, shoulder, cap, nozzle);
  // The spray: a soft cone from the nozzle to the surface and a few drifting droplets.
  const mistMaterial = new MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.32, blending: AdditiveBlending, depthWrite: false });
  const cone = new Mesh(new ConeGeometry(0.045, 0.11, 18, 1, true), mistMaterial);
  cone.rotation.x = Math.PI; // tip at the nozzle, opening up (+y); positioned along the can's axis
  cone.position.y = 0.16;
  can.add(cone);
  const dotPositions = new Float32Array(MIST_DOTS * 3);
  const dots = new BufferGeometry();
  dots.setAttribute('position', new Float32BufferAttribute(dotPositions, 3));
  const dotMaterial = new PointsMaterial({ color: '#ffffff', size: 0.008, transparent: true, opacity: 0.9, depthWrite: false, sizeAttenuation: true });
  const droplets = new Points(dots, dotMaterial);
  can.add(droplets);
  const shared = [body.geometry, band.geometry, shoulder.geometry, cap.geometry, nozzle.geometry, cone.geometry, dots];
  const up = new Vector3(0, 1, 0);
  const aim = new Vector3();
  const place = new Vector3();

  return {
    root,
    update(progress, map, minY, height, center, radius) {
      const sweep = sweepOf(progress);
      root.visible = sweep > 0 && sweep < 1.0 + 0.5 / SPRAY_TURNS;
      if (!root.visible) return;
      const turn = sprayTurn(sweep);
      const level = sprayLevel(sweep);
      const phi = (turn - 0.5) * Math.PI * 2;
      const tint = sprayColorAt(map, level, turn);
      label.color.copy(tint);
      mistMaterial.color.copy(tint);
      dotMaterial.color.copy(tint);
      const shake = Math.sin(sweep * 900) * 0.002;
      place.set(center.x + Math.cos(phi) * (radius + 0.09), minY + level * height + 0.02 + shake, center.y + Math.sin(phi) * (radius + 0.09));
      root.position.copy(place);
      // The nozzle (the can's +y) looks at the figure's axis, tilted slightly upward.
      aim.set(-Math.cos(phi), 0.12, -Math.sin(phi)).normalize();
      can.quaternion.copy(new Quaternion().setFromUnitVectors(up, aim));
      for (let i = 0; i < MIST_DOTS; i++) {
        const k = (i / MIST_DOTS + sweep * 37) % 1;
        const spread = 0.045 * k;
        dotPositions[i * 3] = Math.cos(i * 2.399 + sweep * 50) * spread;
        dotPositions[i * 3 + 1] = 0.11 + 0.1 * k;
        dotPositions[i * 3 + 2] = Math.sin(i * 2.399 + sweep * 50) * spread;
      }
      dots.getAttribute('position').needsUpdate = true;
    },
    dispose() {
      for (const g of shared) g.dispose();
      for (const m of [metal, label, dark, mistMaterial, dotMaterial]) m.dispose();
    },
  };
}
