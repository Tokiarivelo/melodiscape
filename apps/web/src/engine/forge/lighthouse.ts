/**
 * The lighthouse of the forge (spec 18 task 9.1): a striped octagonal tower on a rocky point, built element by element —
 * rocks and platform, eight staves per course, floors and a spiral stair, the keeper's furniture, the gallery and the
 * lamp room, the keeper's hut, then the lamp. Original procedural data (`music-world.build.v1`), metres, y up, positions
 * are part centres, front toward +z (the three front staves of each course are cut away while the rooms are furnished).
 */
import type { Build } from '@/templates/generated';
import type { BuildPartData } from './build';

type Spec = Partial<BuildPartData> & Pick<BuildPartData, 'id' | 'stage' | 'color'>;

const v = (x: number, y: number, z: number) => ({ x, y, z });

const SIDES = 8;
const COURSES = 10;
const COURSE_H = 0.62;
const BASE_Y = 0.5; // top of the platform
const APOTHEM_BOTTOM = 1.25;
const APOTHEM_TOP = 0.85;
const STAVE_T = 0.16;
const TOWER_TOP = BASE_Y + COURSES * COURSE_H;
const WHITE = '#efece4';
const RED = '#b8322a';
const RED_DARK = '#9e2a23';
const STONE = '#7d7a73';
const IRON = '#2f3438';
const WOOD = '#6b4a2e';
const STEPS = 24;
const WINDOW_COURSES = [3, 6, 8] as const;

/** Distance from the axis to the face centre of a course (the tower tapers). */
export function apothemAt(course: number): number {
  return APOTHEM_BOTTOM + ((APOTHEM_TOP - APOTHEM_BOTTOM) * course) / (COURSES - 1);
}

function part(spec: Spec): BuildPartData {
  return {
    primitive: 'box',
    position: v(0, 0, 0),
    size: v(1, 1, 1),
    rotationX: 0,
    rotationY: 0,
    room: null,
    dependsOn: [],
    arrival: 'rise',
    arrivalFrom: v(0, 0, 0),
    weight: 'medium',
    cutaway: false,
    glow: false,
    motion: null,
    ...spec,
  } as BuildPartData;
}

export function lighthouse(): Build {
  const parts: BuildPartData[] = [];
  const add = (spec: Spec) => parts.push(part(spec));

  // Ground: rocks of the point, then the round platform.
  const rocks = [
    { x: -2.4, z: 1.2, d: 1.5, h: 0.6 },
    { x: -1.6, z: -1.9, d: 1.8, h: 0.7 },
    { x: 1.1, z: -2.3, d: 1.6, h: 0.55 },
    { x: 2.9, z: -0.8, d: 1.4, h: 0.5 },
    { x: 3.4, z: 1.6, d: 1.2, h: 0.4 },
    { x: 0.6, z: 2.6, d: 1.3, h: 0.45 },
    { x: -0.9, z: 2.9, d: 0.9, h: 0.3 },
    { x: -3.2, z: -0.5, d: 1.0, h: 0.35 },
  ];
  rocks.forEach((r, i) => {
    add({ id: `rock_${i}`, stage: 'ground', primitive: 'cylinder', color: i % 2 ? '#6c6a64' : '#5d5c57', position: v(r.x, r.h / 2, r.z), size: v(r.d, r.h, r.d * 0.85), rotationY: i * 0.7, arrival: 'rise', weight: 'heavy' });
  });
  add({ id: 'platform', stage: 'ground', primitive: 'cylinder', color: STONE, position: v(0, BASE_Y / 2, 0), size: v(3.4, BASE_Y, 3.4), arrival: 'pour', weight: 'heavy', dependsOn: ['rock_0', 'rock_1'] });
  add({ id: 'hut_slab', stage: 'ground', color: '#8f8a82', position: v(2.7, 0.35, 0.6), size: v(2.0, 0.3, 1.8), arrival: 'pour', weight: 'medium', dependsOn: ['rock_3'] });

  // Structure: the tower, course by course, eight staves each; red and white bands of two courses.
  const faceWidth = (a: number) => 2 * (a + STAVE_T / 2) * Math.tan(Math.PI / SIDES) + 0.02;
  for (let c = 0; c < COURSES; c++) {
    const a = apothemAt(c);
    const y = BASE_Y + COURSE_H * (c + 0.5);
    const band = Math.floor(c / 2) % 2 ? RED : WHITE;
    for (let s = 0; s < SIDES; s++) {
      const angle = (s * 2 * Math.PI) / SIDES;
      const front = s === 0 || s === 1 || s === SIDES - 1;
      add({
        id: `stave_${c}_${s}`,
        stage: 'structure',
        color: band === RED && s % 2 ? RED_DARK : band,
        position: v(Math.sin(angle) * a, y, Math.cos(angle) * a),
        size: v(faceWidth(a), COURSE_H, STAVE_T),
        rotationY: angle,
        dependsOn: [c === 0 ? 'platform' : `stave_${c - 1}_${s}`],
        weight: s === 4 ? 'heavy' : c % 2 ? 'light' : 'medium',
        cutaway: front,
      });
    }
  }
  add({ id: 'door_frame', stage: 'structure', color: WOOD, position: v(0, BASE_Y + 0.9, APOTHEM_BOTTOM + 0.1), size: v(0.9, 1.8, 0.1), arrival: 'unfold', weight: 'light', dependsOn: ['stave_2_0'] });
  for (const [i, c] of WINDOW_COURSES.entries()) {
    const a = apothemAt(c) + STAVE_T / 2 + 0.03;
    add({ id: `window_frame_${i}`, stage: 'structure', color: WHITE, position: v(-a, BASE_Y + COURSE_H * (c + 0.5), 0), size: v(0.08, 0.5, 0.42), arrival: 'unfold', weight: 'light', dependsOn: [`stave_${c}_6`] });
  }

  // Rooms: three floors and the spiral stair winding round a central post.
  const rooms = [
    { id: 'store', name: 'Store room', course: 0 },
    { id: 'quarters', name: "Keeper's quarters", course: 4 },
    { id: 'watch', name: 'Watch room', course: 8 },
  ];
  add({ id: 'newel', stage: 'rooms', primitive: 'cylinder', color: '#8b8780', position: v(0, BASE_Y + (COURSES * COURSE_H) / 2, 0), size: v(0.22, COURSES * COURSE_H, 0.22), arrival: 'grow', weight: 'heavy', dependsOn: ['platform'] });
  for (const r of rooms) {
    const d = 2 * apothemAt(r.course) - 0.1;
    add({ id: `floor_${r.id}`, stage: 'rooms', room: r.id, primitive: 'cylinder', color: r.id === 'store' ? '#8f8a82' : '#a7764d', position: v(0, BASE_Y + r.course * COURSE_H + 0.04, 0), size: v(d, 0.08, d), arrival: 'grow', weight: 'medium', dependsOn: ['newel'] });
  }
  for (let i = 0; i < STEPS; i++) {
    const angle = (i * 2 * Math.PI * 3) / STEPS; // three turns
    const r = 0.55;
    add({ id: `step_${i}`, stage: 'rooms', color: i % 2 ? '#8c6a4a' : '#7a5a3d', position: v(Math.sin(angle) * r, BASE_Y + 0.2 + i * ((COURSES - 1.2) * COURSE_H / STEPS), Math.cos(angle) * r), size: v(0.22, 0.06, 0.6), rotationY: (angle + Math.PI / 2) % (2 * Math.PI), arrival: 'slide', arrivalFrom: v(Math.sin(angle) * 0.6, 0, Math.cos(angle) * 0.6), weight: 'detail', dependsOn: [i === 0 ? 'newel' : `step_${i - 1}`] });
  }

  // Furniture: barrels and a coil of rope downstairs, a bunk and a table upstairs, a chart desk in the watch room.
  const furniture: (Omit<Spec, 'stage'> & { room: string })[] = [
    { id: 'barrel_a', room: 'store', primitive: 'cylinder', color: '#7a5233', position: v(-0.75, BASE_Y + 0.33, -0.45), size: v(0.4, 0.5, 0.4) },
    { id: 'barrel_b', room: 'store', primitive: 'cylinder', color: '#6b4a2e', position: v(-0.35, BASE_Y + 0.33, -0.85), size: v(0.4, 0.5, 0.4) },
    { id: 'rope', room: 'store', primitive: 'cylinder', color: '#c9a86a', position: v(0.75, BASE_Y + 0.14, -0.5), size: v(0.5, 0.12, 0.5), arrival: 'unfold' },
    { id: 'bunk', room: 'quarters', color: '#e9e2d4', position: v(-0.55, BASE_Y + 4 * COURSE_H + 0.3, -0.5), size: v(0.6, 0.3, 1.2) },
    { id: 'blanket', room: 'quarters', color: '#3f6d8a', position: v(-0.55, BASE_Y + 4 * COURSE_H + 0.47, -0.4), size: v(0.6, 0.05, 0.9), arrival: 'unfold' },
    { id: 'table', room: 'quarters', color: '#8a5a34', position: v(0.6, BASE_Y + 4 * COURSE_H + 0.45, -0.35), size: v(0.5, 0.06, 0.5) },
    { id: 'stove', room: 'quarters', primitive: 'cylinder', color: IRON, position: v(0.45, BASE_Y + 4 * COURSE_H + 0.3, 0.45), size: v(0.3, 0.5, 0.3) },
    { id: 'chart_desk', room: 'watch', color: '#7a5233', position: v(-0.4, BASE_Y + 8 * COURSE_H + 0.4, -0.35), size: v(0.6, 0.06, 0.4) },
    { id: 'logbook', room: 'watch', color: '#a8443c', position: v(-0.4, BASE_Y + 8 * COURSE_H + 0.45, -0.35), size: v(0.2, 0.04, 0.15), arrival: 'unfold' },
  ];
  for (const f of furniture) {
    add({ ...f, id: f.id, stage: 'furniture', color: f.color, arrival: f.arrival ?? 'drop', arrivalFrom: f.arrivalFrom ?? v(0, 0.8, 0), weight: 'detail', dependsOn: [`floor_${f.room}`] });
  }

  // Roof: gallery deck and railing, the lamp room glazing and its iron frame, the dome and the vane.
  const gy = TOWER_TOP + 0.06;
  const last = `stave_${COURSES - 1}_4`;
  add({ id: 'gallery', stage: 'roof', primitive: 'cylinder', color: IRON, position: v(0, gy, 0), size: v(2.6, 0.12, 2.6), arrival: 'drop', arrivalFrom: v(0, 1.2, 0), weight: 'heavy', dependsOn: [last] });
  const POSTS = 12;
  for (let i = 0; i < POSTS; i++) {
    const angle = (i * 2 * Math.PI) / POSTS;
    add({ id: `rail_post_${i}`, stage: 'roof', primitive: 'cylinder', color: IRON, position: v(Math.sin(angle) * 1.22, gy + 0.3, Math.cos(angle) * 1.22), size: v(0.05, 0.5, 0.05), arrival: 'grow', weight: 'detail', dependsOn: ['gallery'] });
  }
  add({ id: 'rail_ring', stage: 'roof', primitive: 'cylinder', color: IRON, position: v(0, gy + 0.55, 0), size: v(2.5, 0.04, 2.5), arrival: 'drop', arrivalFrom: v(0, 0.5, 0), weight: 'light', dependsOn: ['rail_post_0'] });
  add({ id: 'lamp_base', stage: 'roof', primitive: 'cylinder', color: WHITE, position: v(0, gy + 0.3, 0), size: v(1.5, 0.5, 1.5), weight: 'heavy', dependsOn: ['gallery'] });
  add({ id: 'lamp_glass', stage: 'roof', primitive: 'cylinder', color: '#9fd3e6', position: v(0, gy + 1.0, 0), size: v(1.4, 0.9, 1.4), arrival: 'grow', weight: 'medium', dependsOn: ['lamp_base'] });
  for (let i = 0; i < 6; i++) {
    const angle = (i * 2 * Math.PI) / 6;
    add({ id: `mullion_${i}`, stage: 'roof', color: IRON, position: v(Math.sin(angle) * 0.71, gy + 1.0, Math.cos(angle) * 0.71), size: v(0.05, 0.9, 0.05), rotationY: angle, arrival: 'grow', weight: 'detail', dependsOn: ['lamp_base'] });
  }
  add({ id: 'dome', stage: 'roof', primitive: 'cylinder', color: RED_DARK, position: v(0, gy + 1.6, 0), size: v(1.6, 0.3, 1.6), arrival: 'drop', arrivalFrom: v(0, 1, 0), weight: 'heavy', dependsOn: ['lamp_glass'] });
  add({ id: 'dome_cap', stage: 'roof', primitive: 'cylinder', color: RED_DARK, position: v(0, gy + 1.85, 0), size: v(0.8, 0.2, 0.8), arrival: 'drop', arrivalFrom: v(0, 0.8, 0), weight: 'medium', dependsOn: ['dome'] });
  add({ id: 'vane', stage: 'roof', primitive: 'cylinder', color: IRON, position: v(0, gy + 2.15, 0), size: v(0.05, 0.4, 0.05), arrival: 'grow', weight: 'light', dependsOn: ['dome_cap'] });
  add({ id: 'vane_arrow', stage: 'roof', color: IRON, position: v(0, gy + 2.3, 0), size: v(0.5, 0.06, 0.03), arrival: 'screw', weight: 'detail', dependsOn: ['vane'] });

  // Finish: the door, window glass, the keeper's hut beside the tower, a path and a bench.
  add({ id: 'door', stage: 'finish', color: '#2e5a43', position: v(0, BASE_Y + 0.85, APOTHEM_BOTTOM + 0.14), size: v(0.75, 1.7, 0.08), arrival: 'unfold', weight: 'medium', dependsOn: ['door_frame'] });
  for (const [i, c] of WINDOW_COURSES.entries()) {
    add({ id: `glass_${i}`, stage: 'finish', color: '#2f6f95', position: v(-(apothemAt(c) + STAVE_T / 2 + 0.05), BASE_Y + COURSE_H * (c + 0.5), 0), size: v(0.06, 0.4, 0.32), arrival: 'grow', weight: 'light', dependsOn: [`window_frame_${i}`] });
  }
  add({ id: 'hut_walls', stage: 'finish', color: WHITE, position: v(2.7, 1.1, 0.6), size: v(1.8, 1.2, 1.6), weight: 'heavy', dependsOn: ['hut_slab'] });
  add({ id: 'hut_roof_l', stage: 'finish', color: RED, position: v(2.7, 1.95, 0.2), size: v(2.0, 0.1, 1.05), rotationX: -0.6, arrival: 'drop', arrivalFrom: v(0, 1, 0), weight: 'medium', dependsOn: ['hut_walls'] });
  add({ id: 'hut_roof_r', stage: 'finish', color: RED, position: v(2.7, 1.95, 1.0), size: v(2.0, 0.1, 1.05), rotationX: 0.6, arrival: 'drop', arrivalFrom: v(0, 1, 0), weight: 'medium', dependsOn: ['hut_walls'] });
  add({ id: 'hut_door', stage: 'finish', color: '#2e5a43', position: v(2.3, 0.95, 1.42), size: v(0.5, 0.9, 0.06), arrival: 'unfold', weight: 'light', dependsOn: ['hut_walls'] });
  add({ id: 'hut_window', stage: 'finish', color: '#2f6f95', position: v(3.1, 1.2, 1.42), size: v(0.45, 0.4, 0.06), arrival: 'grow', weight: 'light', dependsOn: ['hut_walls'] });
  for (let i = 0; i < 4; i++) {
    add({ id: `path_${i}`, stage: 'finish', color: '#a89f90', position: v(0.2 + i * 0.12, 0.53, 1.95 + i * 0.5), size: v(0.6, 0.06, 0.4), rotationY: 0.2, arrival: 'pour', weight: 'detail', dependsOn: ['platform'] });
  }
  add({ id: 'bench', stage: 'finish', color: WOOD, position: v(-1.3, 0.72, 1.1), size: v(0.9, 0.08, 0.3), rotationY: -0.8, arrival: 'drop', arrivalFrom: v(0, 0.8, 0), weight: 'detail', dependsOn: ['platform'] });

  // Lights: room lamps up the tower, the hut window, then the great lamp.
  for (const r of rooms) {
    add({ id: `lamp_${r.id}`, stage: 'lights', room: r.id, primitive: 'cylinder', color: '#ffd890', position: v(0.6, BASE_Y + (r.course + 1) * COURSE_H, 0.3), size: v(0.18, 0.14, 0.18), arrival: 'drop', arrivalFrom: v(0, 0.3, 0), weight: 'medium', glow: true, dependsOn: [`floor_${r.id}`] });
  }
  add({ id: 'hut_light', stage: 'lights', color: '#ffc247', position: v(3.1, 1.2, 1.46), size: v(0.38, 0.33, 0.03), arrival: 'grow', weight: 'light', glow: true, dependsOn: ['hut_window'] });
  add({ id: 'great_lamp', stage: 'lights', primitive: 'cylinder', color: '#fff2b0', position: v(0, gy + 1.0, 0), size: v(0.6, 0.6, 0.6), arrival: 'grow', weight: 'heavy', glow: true, dependsOn: ['lamp_glass'] });

  return {
    schema: 'music-world.build.v1',
    id: 'lighthouse',
    name: 'Lighthouse',
    family: 'build',
    stages: [
      { id: 'ground', weight: 0.8 },
      { id: 'structure', weight: 2.2 },
      { id: 'rooms', weight: 1.2 },
      { id: 'furniture', weight: 0.9 },
      { id: 'roof', weight: 1.5 },
      { id: 'finish', weight: 1.1 },
      { id: 'lights', weight: 0.8 },
    ],
    rooms: rooms.map(({ id, name }) => ({ id, name })),
    parts,
  } as Build;
}
