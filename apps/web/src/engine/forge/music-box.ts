/**
 * The music box of the forge (spec 18 task 4.1): an original machine assembled part by part. Its parts pop in around
 * the pedestal as an exploded view, dock into the case in order (case, drum, comb, gears, axles, crank, lid, dancer),
 * then run on the beat grid: the drum and gears turn, the comb teeth pluck on every beat, the dancer spins, the star
 * blinks. Procedural `music-world.build.v1` data, metres, y up, front toward +z (open front to see the mechanism).
 */
import type { Build } from '@/templates/generated';
import type { BuildPartData } from './build';
import type { MachineMechanics } from './mechanics';

type Spec = Partial<BuildPartData> & Pick<BuildPartData, 'id' | 'stage' | 'color'>;

const v = (x: number, y: number, z: number) => ({ x, y, z });
const AXIS_Z = Math.PI / 2; // rotationX that turns a cylinder's axis from y to z
const WOOD = '#7a4a2b';
const WOOD_DARK = '#5c3720';
const BRASS = '#c9a24e';
const STEEL = '#b9c0c8';

function part(spec: Spec): BuildPartData {
  return {
    primitive: 'box',
    position: v(0, 0, 0),
    size: v(1, 1, 1),
    rotationX: 0,
    rotationY: 0,
    room: null,
    dependsOn: [],
    arrival: 'dock',
    arrivalFrom: v(0, 1, 0),
    weight: 'medium',
    cutaway: false,
    glow: false,
    motion: null,
    ...spec,
  } as BuildPartData;
}

const TEETH = 10;
const DRUM_SPIN = 0.125;

/** Drum pins play the melody on the comb; a brass band runs from the spring to the gear train (phase 8). */
export const MUSIC_BOX_MECHANICS: MachineMechanics = {
  drum: { partId: 'drum', toothIds: Array.from({ length: TEETH }, (_, i) => `tooth_${i}`), radius: 0.18, spin: DRUM_SPIN, lift: 0.02 },
  cables: [
    {
      id: 'spring_band',
      stage: 'wiring',
      points: [v(-0.62, 0.22, -0.2), v(-0.5, 0.11, -0.36), v(-0.1, 0.1, -0.41), v(0.35, 0.13, -0.41), v(0.55, 0.3, -0.41)],
      radius: 0.016,
      color: '#a8874a',
    },
  ],
};

export function musicBox(): Build {
  const parts: BuildPartData[] = [];
  const add = (spec: Spec) => parts.push(part(spec));

  // Case.
  add({ id: 'base', stage: 'body', color: WOOD_DARK, position: v(0, 0.05, 0), size: v(1.7, 0.1, 1.0), arrivalFrom: v(0, -0.6, 0), weight: 'heavy' });
  add({ id: 'wall_back', stage: 'body', color: WOOD, position: v(0, 0.45, -0.47), size: v(1.7, 0.7, 0.06), arrivalFrom: v(0, 0.2, -1.2), weight: 'heavy', dependsOn: ['base'] });
  add({ id: 'wall_left', stage: 'body', color: WOOD, position: v(-0.82, 0.45, 0), size: v(0.06, 0.7, 0.88), arrivalFrom: v(-1.3, 0.2, 0), weight: 'heavy', dependsOn: ['base'] });
  add({ id: 'wall_right', stage: 'body', color: WOOD, position: v(0.82, 0.45, 0), size: v(0.06, 0.7, 0.88), arrivalFrom: v(1.3, 0.2, 0), weight: 'heavy', dependsOn: ['base'] });

  // Sub-assemblies: drum, comb, gears, spring.
  add({ id: 'drum', stage: 'subassemblies', primitive: 'cylinder', color: BRASS, position: v(-0.25, 0.42, 0), size: v(0.36, 0.78, 0.36), rotationX: AXIS_Z, arrivalFrom: v(-0.4, 1.3, 0.6), weight: 'heavy', dependsOn: ['base'], motion: { kind: 'spin', axis: 'y', amount: DRUM_SPIN } });
  add({ id: 'comb_block', stage: 'subassemblies', color: STEEL, position: v(0.2, 0.3, 0), size: v(0.26, 0.12, 0.8), arrivalFrom: v(0.9, 1.0, 0.7), weight: 'medium', dependsOn: ['base'] });
  for (let i = 0; i < TEETH; i++) {
    const z = -0.34 + (i * 0.68) / 9;
    add({ id: `tooth_${i}`, stage: 'subassemblies', color: i % 2 ? STEEL : '#d4d9de', position: v(0.03, 0.39 - i * 0.004, z), size: v(0.26 - i * 0.012, 0.018, 0.05), arrival: 'slide', arrivalFrom: v(0.7, 0.6 + i * 0.04, 0), weight: 'detail', dependsOn: ['comb_block'], motion: { kind: 'piston', axis: 'y', amount: 0.015 } });
  }
  const gears = [
    { d: 0.34, x: 0.55, y: 0.3 },
    { d: 0.22, x: 0.55, y: 0.56 },
    { d: 0.16, x: 0.38, y: 0.66 },
  ];
  gears.forEach((g, i) => {
    add({ id: `gear_${i}`, stage: 'subassemblies', primitive: 'cylinder', color: i % 2 ? BRASS : '#b08a3c', position: v(g.x, g.y, -0.38), size: v(g.d, 0.05, g.d), rotationX: AXIS_Z, arrival: 'screw', arrivalFrom: v(0.6 + i * 0.3, 0.9, -0.6), weight: 'light', dependsOn: ['wall_back'], motion: { kind: 'spin', axis: 'y', amount: 0.25 / g.d * 0.2 } });
  });
  add({ id: 'spring', stage: 'subassemblies', primitive: 'cylinder', color: '#8f969e', position: v(-0.62, 0.3, -0.2), size: v(0.24, 0.16, 0.24), arrivalFrom: v(-1.2, 0.8, -0.5), weight: 'medium', dependsOn: ['base'] });

  // Wiring: axles and the crank.
  add({ id: 'drum_axle', stage: 'wiring', primitive: 'cylinder', color: STEEL, position: v(-0.25, 0.42, 0), size: v(0.04, 0.9, 0.04), rotationX: AXIS_Z, arrival: 'grow', weight: 'light', dependsOn: ['drum'] });
  add({ id: 'gear_axle', stage: 'wiring', primitive: 'cylinder', color: STEEL, position: v(0.55, 0.43, -0.2), size: v(0.035, 0.45, 0.035), rotationX: AXIS_Z, arrival: 'grow', weight: 'light', dependsOn: ['gear_0'] });
  add({ id: 'crank_axle', stage: 'wiring', primitive: 'cylinder', color: STEEL, position: v(0.9, 0.42, 0), size: v(0.04, 0.16, 0.04), rotationX: AXIS_Z, rotationY: Math.PI / 2, arrival: 'screw', arrivalFrom: v(0.5, 0, 0), weight: 'medium', dependsOn: ['wall_right'] });
  add({ id: 'crank_arm', stage: 'wiring', color: BRASS, position: v(0.99, 0.42, 0), size: v(0.04, 0.34, 0.05), arrivalFrom: v(0.8, 0.4, 0), weight: 'medium', dependsOn: ['crank_axle'], motion: { kind: 'spin', axis: 'x', amount: 0.25 } });

  // Finish: lid, stage, dancer, star.
  add({ id: 'lid', stage: 'finish', color: WOOD, position: v(0, 0.83, 0), size: v(1.76, 0.06, 1.04), arrival: 'unfold', weight: 'heavy', dependsOn: ['wall_back', 'wall_left', 'wall_right'] });
  add({ id: 'dancer_stage', stage: 'finish', primitive: 'cylinder', color: '#e8d6b0', position: v(0, 0.89, 0.05), size: v(0.34, 0.06, 0.34), arrival: 'drop', arrivalFrom: v(0, 0.8, 0), weight: 'medium', dependsOn: ['lid'], motion: { kind: 'spin', axis: 'y', amount: 0.25 } });
  add({ id: 'dancer_body', stage: 'finish', primitive: 'cylinder', color: '#d86aa8', position: v(0, 1.02, 0.05), size: v(0.14, 0.22, 0.14), arrival: 'drop', arrivalFrom: v(0, 0.9, 0), weight: 'detail', dependsOn: ['dancer_stage'], motion: { kind: 'spin', axis: 'y', amount: 0.25 } });
  add({ id: 'dancer_head', stage: 'finish', primitive: 'cylinder', color: '#f1d3bd', position: v(0, 1.17, 0.05), size: v(0.09, 0.09, 0.09), arrival: 'drop', arrivalFrom: v(0, 0.9, 0), weight: 'detail', dependsOn: ['dancer_body'], motion: { kind: 'spin', axis: 'y', amount: 0.25 } });
  add({ id: 'star', stage: 'finish', primitive: 'cylinder', color: '#ffc247', position: v(0, 0.62, 0.5), size: v(0.12, 0.03, 0.12), rotationX: AXIS_Z, arrival: 'drop', arrivalFrom: v(0, 0.5, 0.4), weight: 'detail', glow: true, dependsOn: ['base'], motion: { kind: 'blink', axis: 'y', amount: 1 } });

  return {
    schema: 'music-world.build.v1',
    id: 'music_box',
    name: 'Music box',
    family: 'assemble',
    stages: [
      { id: 'parts', weight: 1.3 },
      { id: 'body', weight: 0.9 },
      { id: 'subassemblies', weight: 1.6 },
      { id: 'wiring', weight: 0.7 },
      { id: 'finish', weight: 1 },
      { id: 'run', weight: 1.6 },
    ],
    rooms: [],
    parts,
  } as Build;
}
