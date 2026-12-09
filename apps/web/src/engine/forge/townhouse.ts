/**
 * The townhouse of the forge (spec 18 task 10.2): a narrow two-floor house with six rooms, built element by element —
 * slab and front steps, brick courses floor by floor with window frames, the upper floor, interior walls and a stair,
 * furniture room by room, rafters, gables, tiles and two chimneys, glazing, door, window boxes, then the lights.
 * Original procedural data (`music-world.build.v1`), metres, y up, positions are part centres, front toward +z.
 */
import type { Build } from '@/templates/generated';
import type { BuildPartData } from './build';

const W = 4.6; // x
const D = 5.2; // z
const FH = 2.6; // floor height
const T = 0.2;
const BASE = 0.2; // slab top
const COURSES_PER_FLOOR = 3;
const BRICK = '#8e3f2f';
const BRICK_DARK = '#7a3427';
const TRIM = '#efe7d6';
const WOOD = '#6b4a2e';
const RISE = 1.6; // roof rise above the second floor
const GABLE_COURSES = 4;

type Spec = Partial<BuildPartData> & Pick<BuildPartData, 'id' | 'stage' | 'color'>;

const v = (x: number, y: number, z: number) => ({ x, y, z });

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

/** Window columns on the front and back walls, x of their centres. */
export const WINDOW_X = [-1.3, 1.3] as const;

export function townhouse(): Build {
  const parts: BuildPartData[] = [];
  const add = (spec: Spec) => parts.push(part(spec));

  // Ground: slab, front steps, pavement.
  add({ id: 'slab', stage: 'ground', color: '#8f8a82', position: v(0, BASE / 2, 0), size: v(W + 0.4, BASE, D + 0.4), arrival: 'pour', weight: 'heavy' });
  add({ id: 'pavement', stage: 'ground', color: '#a39c90', position: v(0, 0.03, D / 2 + 1.0), size: v(W + 1.2, 0.06, 1.4), arrival: 'pour', weight: 'medium', dependsOn: ['slab'] });
  for (let i = 0; i < 3; i++) {
    add({ id: `step_front_${i}`, stage: 'ground', color: '#b3ab9e', position: v(0, 0.06 + i * 0.07, D / 2 + 0.5 - i * 0.22), size: v(1.3, 0.12 + i * 0.02, 0.3), weight: 'light', dependsOn: ['pavement'] });
  }

  // Structure: brick courses floor by floor, all four sides; the front ones are the cutaway.
  const ch = FH / COURSES_PER_FLOOR;
  const total = 2 * COURSES_PER_FLOOR;
  for (let c = 0; c < total; c++) {
    const y = BASE + ch * (c + 0.5);
    const color = c % 2 ? BRICK_DARK : BRICK;
    const below = (side: string) => (c === 0 ? ['slab'] : [`wall_${side}_${c - 1}`]);
    add({ id: `wall_back_${c}`, stage: 'structure', color, position: v(0, y, -D / 2 + T / 2), size: v(W, ch, T), dependsOn: below('back'), weight: c % COURSES_PER_FLOOR === 0 ? 'heavy' : 'medium' });
    add({ id: `wall_left_${c}`, stage: 'structure', color, position: v(-W / 2 + T / 2, y, 0), size: v(T, ch, D - 2 * T), dependsOn: [`wall_back_${c}`] });
    add({ id: `wall_right_${c}`, stage: 'structure', color, position: v(W / 2 - T / 2, y, 0), size: v(T, ch, D - 2 * T), dependsOn: [`wall_back_${c}`] });
    add({ id: `wall_front_${c}`, stage: 'structure', color, position: v(0, y, D / 2 - T / 2), size: v(W, ch, T), dependsOn: [`wall_left_${c}`, `wall_right_${c}`], weight: 'light', cutaway: true });
    if (c === COURSES_PER_FLOOR - 1) {
      add({ id: 'floor_upper', stage: 'structure', color: '#a7764d', position: v(0, BASE + FH, 0), size: v(W - 2 * T, 0.12, D - 2 * T), arrival: 'drop', arrivalFrom: v(0, 1.5, 0), weight: 'heavy', dependsOn: [`wall_back_${c}`, `wall_left_${c}`, `wall_right_${c}`] });
    }
  }
  const floors = [0, 1] as const;
  for (const f of floors) {
    const y = BASE + f * FH + 1.5;
    WINDOW_X.forEach((x, i) => {
      for (const [face, z] of [['f', D / 2 - T / 2], ['b', -D / 2 + T / 2]] as const) {
        add({ id: `frame_${face}_${f}_${i}`, stage: 'structure', color: TRIM, position: v(x, y, z), size: v(0.9, 1.1, T * 1.3), arrival: 'unfold', weight: 'light', dependsOn: [`wall_${face === 'f' ? 'front' : 'back'}_${f * COURSES_PER_FLOOR + 1}`], cutaway: face === 'f' });
      }
    });
  }
  add({ id: 'door_frame', stage: 'structure', color: TRIM, position: v(0, BASE + 1.05, D / 2 - T / 2), size: v(1.1, 2.1, T * 1.3), arrival: 'unfold', weight: 'light', dependsOn: ['wall_front_1'] });

  // Rooms: interior walls on both floors, a stair, six floors.
  for (const f of floors) {
    const y = BASE + f * FH + FH / 2 + (f ? 0.06 : 0);
    add({ id: `inner_x_${f}`, stage: 'rooms', color: '#e8dfcf', position: v(0.3, y, -0.4), size: v(W - 2 * T - 0.6, FH - 0.1, 0.12), dependsOn: [f ? 'floor_upper' : 'slab'], weight: 'heavy' });
    add({ id: `inner_z_${f}`, stage: 'rooms', color: '#e8dfcf', position: v(0.7, y, -D / 4 - 0.2), size: v(0.12, FH - 0.1, D / 2 - T - 0.4), dependsOn: [`inner_x_${f}`] });
  }
  const STAIR = 9;
  for (let i = 0; i < STAIR; i++) {
    add({ id: `stair_${i}`, stage: 'rooms', color: i % 2 ? '#8c6a4a' : '#7a5a3d', position: v(-W / 2 + 0.55, BASE + (i + 0.5) * (FH / STAIR), D / 2 - 0.6 - i * 0.32), size: v(0.7, 0.08, 0.34), arrival: 'slide', arrivalFrom: v(0.6, 0, 0), weight: 'detail', dependsOn: [i === 0 ? 'slab' : `stair_${i - 1}`] });
  }
  const rooms = [
    { id: 'hall', name: 'Hall', f: 0, x: -1.0, z: 1.2, w: 2.2, d: 2.6, color: '#b98a5c' },
    { id: 'living', name: 'Living room', f: 0, x: 1.1, z: 1.2, w: 1.9, d: 2.6, color: '#a7764d' },
    { id: 'kitchen', name: 'Kitchen', f: 0, x: -0.6, z: -1.6, w: 2.9, d: 1.8, color: '#d9d4c7' },
    { id: 'bedroom', name: 'Bedroom', f: 1, x: 0.4, z: 1.2, w: 3.4, d: 2.6, color: '#a7764d' },
    { id: 'bath', name: 'Bathroom', f: 1, x: 1.5, z: -1.6, w: 1.3, d: 1.8, color: '#bcd3d8' },
    { id: 'study', name: 'Study', f: 1, x: -0.6, z: -1.6, w: 2.9, d: 1.8, color: '#b98a5c' },
  ];
  for (const r of rooms) {
    const y = BASE + r.f * FH + (r.f ? 0.08 : 0.02);
    add({ id: `floor_${r.id}`, stage: 'rooms', room: r.id, color: r.color, position: v(r.x, y, r.z), size: v(r.w - 0.1, 0.04, r.d - 0.1), arrival: 'grow', weight: 'light', dependsOn: [`inner_x_${r.f}`] });
  }

  // Furniture, room by room.
  const top = (f: number, h: number) => BASE + f * FH + (f ? 0.1 : 0.04) + h / 2;
  const furniture: (Omit<Spec, 'stage'> & { room: string })[] = [
    { id: 'coat_rack', room: 'hall', primitive: 'cylinder', color: WOOD, position: v(-1.6, top(0, 1.6), 2.0), size: v(0.12, 1.6, 0.12) },
    { id: 'hall_rug', room: 'hall', color: '#3f6d8a', position: v(-0.6, top(0, 0.02), 1.5), size: v(1.0, 0.02, 1.6), arrival: 'unfold' },
    { id: 'sofa', room: 'living', color: '#4f6d8a', position: v(1.3, top(0, 0.7), 1.9), size: v(1.4, 0.7, 0.7), arrival: 'slide', arrivalFrom: v(0, 0, 1.2) },
    { id: 'armchair', room: 'living', color: '#a8443c', position: v(1.6, top(0, 0.7), 0.6), size: v(0.7, 0.7, 0.7), arrival: 'slide', arrivalFrom: v(1, 0, 0) },
    { id: 'counter', room: 'kitchen', color: '#7d8a93', position: v(-1.2, top(0, 0.9), -2.15), size: v(1.8, 0.9, 0.6) },
    { id: 'kitchen_table', room: 'kitchen', color: '#8a5a34', position: v(0.1, top(0, 0.75), -1.5), size: v(0.9, 0.75, 0.7) },
    { id: 'bed', room: 'bedroom', color: '#e9e2d4', position: v(0.6, top(1, 0.5), 1.4), size: v(1.5, 0.5, 2.0), arrival: 'drop', arrivalFrom: v(0, 1.2, 0) },
    { id: 'blanket', room: 'bedroom', color: '#6e5aa8', position: v(0.6, top(1, 0.06) + 0.5, 1.6), size: v(1.5, 0.06, 1.4), arrival: 'unfold' },
    { id: 'wardrobe', room: 'bedroom', color: '#7a5233', position: v(1.75, top(1, 1.9), 0.5), size: v(0.6, 1.9, 0.9), arrival: 'slide', arrivalFrom: v(1, 0, 0) },
    { id: 'bathtub', room: 'bath', color: '#f2f4f5', position: v(1.5, top(1, 0.55), -1.9), size: v(1.1, 0.55, 0.7) },
    { id: 'desk', room: 'study', color: '#8a5a34', position: v(-0.9, top(1, 0.75), -2.05), size: v(1.4, 0.75, 0.6) },
    { id: 'bookshelf', room: 'study', color: '#5c3720', position: v(0.2, top(1, 1.8), -2.2), size: v(0.8, 1.8, 0.35), arrival: 'slide', arrivalFrom: v(0, 0, -0.8) },
  ];
  for (const f of furniture) {
    add({ ...f, id: f.id, stage: 'furniture', color: f.color, arrival: f.arrival ?? 'drop', arrivalFrom: f.arrivalFrom ?? v(0, 1.0, 0), weight: 'detail', dependsOn: [`floor_${f.room}`] });
  }

  // Roof: rafters, gables, tile rows on each slope, two chimneys.
  const eaves = BASE + 2 * FH;
  const half = D / 2 + 0.3;
  const slope = Math.atan2(RISE, half);
  const rafterLen = Math.hypot(RISE, half);
  const lastCourse = total - 1;
  for (let i = 0; i < 4; i++) {
    const x = -W / 2 + (i * W) / 3;
    for (const side of [-1, 1]) {
      add({ id: `rafter_${i}_${side < 0 ? 'b' : 'f'}`, stage: 'roof', color: WOOD, position: v(x, eaves + RISE / 2, (side * half) / 2), size: v(0.12, 0.12, rafterLen), rotationX: side * slope, arrival: 'drop', arrivalFrom: v(0, 2, 0), weight: 'heavy', dependsOn: [`wall_back_${lastCourse}`] });
    }
  }
  for (const [side, x] of [['l', -W / 2 + T / 2], ['r', W / 2 - T / 2]] as const) {
    for (let k = 0; k < GABLE_COURSES; k++) {
      const h = RISE / GABLE_COURSES;
      add({ id: `gable_${side}_${k}`, stage: 'roof', color: k % 2 ? BRICK_DARK : BRICK, position: v(x, eaves + h * (k + 0.5), 0), size: v(T, h, D * (1 - (k + 0.5) / GABLE_COURSES)), dependsOn: [k === 0 ? `wall_${side === 'l' ? 'left' : 'right'}_${lastCourse}` : `gable_${side}_${k - 1}`] });
    }
  }
  const ROWS = 5;
  for (let r = 0; r < ROWS; r++) {
    for (const side of [-1, 1]) {
      const t = (r + 0.5) / ROWS;
      add({ id: `tiles_${side < 0 ? 'b' : 'f'}_${r}`, stage: 'roof', color: r % 2 ? '#3d4650' : '#4a545f', position: v(0, eaves + RISE * (1 - t) + 0.12, side * half * t), size: v(W + 0.4, 0.08, rafterLen / ROWS + 0.05), rotationX: side * slope, arrival: 'slide', arrivalFrom: v(0, 0.6, side * 0.8), weight: 'light', dependsOn: ['rafter_0_b'] });
    }
  }
  for (const [i, x] of [-W / 2 + 0.3, W / 2 - 0.3].entries()) {
    add({ id: `chimney_${i}`, stage: 'roof', color: BRICK_DARK, position: v(x, eaves + RISE - 0.1, -0.4), size: v(0.45, 1.3, 0.6), weight: 'heavy', dependsOn: ['tiles_b_0'] });
  }

  // Finish: glazing, the door, window boxes with flowers, a lamp post.
  for (const f of floors) {
    WINDOW_X.forEach((x, i) => {
      for (const face of ['f', 'b'] as const) {
        const z = face === 'f' ? D / 2 - T / 2 : -D / 2 + T / 2;
        add({ id: `glass_${face}_${f}_${i}`, stage: 'finish', color: '#2f6f95', position: v(x, BASE + f * FH + 1.5, z), size: v(0.7, 0.9, T * 1.45), arrival: 'grow', weight: 'light', dependsOn: [`frame_${face}_${f}_${i}`] });
      }
      add({ id: `box_${f}_${i}`, stage: 'finish', color: WOOD, position: v(x, BASE + f * FH + 0.9, D / 2 + 0.12), size: v(0.9, 0.2, 0.22), arrival: 'slide', arrivalFrom: v(0, 0, 0.6), weight: 'detail', dependsOn: [`frame_f_${f}_${i}`] });
      add({ id: `flowers_${f}_${i}`, stage: 'finish', color: f ? '#d86aa8' : '#e8b33a', position: v(x, BASE + f * FH + 1.07, D / 2 + 0.12), size: v(0.8, 0.14, 0.18), arrival: 'grow', weight: 'detail', dependsOn: [`box_${f}_${i}`] });
    });
  }
  add({ id: 'door', stage: 'finish', color: '#1f4e6b', position: v(0, BASE + 1.0, D / 2 - T / 2), size: v(0.95, 2.0, T * 1.5), arrival: 'unfold', weight: 'medium', dependsOn: ['door_frame'] });
  add({ id: 'lamp_post', stage: 'finish', primitive: 'cylinder', color: '#2f3438', position: v(W / 2 + 0.3, 1.1, D / 2 + 1.3), size: v(0.1, 2.2, 0.1), arrival: 'grow', weight: 'medium', dependsOn: ['pavement'] });

  // Lights: one lamp per room, the door lamp, then the street lamp.
  for (const r of rooms) {
    add({ id: `lamp_${r.id}`, stage: 'lights', room: r.id, primitive: 'cylinder', color: '#ffd890', position: v(r.x, BASE + r.f * FH + FH - 0.2, r.z), size: v(0.28, 0.18, 0.28), arrival: 'drop', arrivalFrom: v(0, 0.4, 0), weight: 'medium', glow: true, dependsOn: [`floor_${r.id}`] });
  }
  add({ id: 'door_lamp', stage: 'lights', primitive: 'cylinder', color: '#ffc247', position: v(0.8, BASE + 2.2, D / 2 + 0.06), size: v(0.18, 0.25, 0.18), weight: 'heavy', glow: true, dependsOn: ['door'] });
  add({ id: 'street_light', stage: 'lights', primitive: 'cylinder', color: '#fff2b0', position: v(W / 2 + 0.3, 2.3, D / 2 + 1.3), size: v(0.3, 0.3, 0.3), weight: 'heavy', glow: true, dependsOn: ['lamp_post'] });

  return {
    schema: 'music-world.build.v1',
    id: 'townhouse',
    name: 'Townhouse',
    family: 'build',
    stages: [
      { id: 'ground', weight: 0.6 },
      { id: 'structure', weight: 2.2 },
      { id: 'rooms', weight: 1.1 },
      { id: 'furniture', weight: 1.4 },
      { id: 'roof', weight: 1.5 },
      { id: 'finish', weight: 1.1 },
      { id: 'lights', weight: 0.8 },
    ],
    rooms: rooms.map(({ id, name }) => ({ id, name })),
    parts,
  } as Build;
}
