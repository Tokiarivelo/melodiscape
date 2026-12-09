/**
 * The cottage of the forge (spec 18 task 3.2): a one-floor house with four rooms, built element by element — slab,
 * brick courses, frames, interior walls, floors, furniture, rafters, tile rows, chimney, glazing, garden, lamps.
 * Original procedural data (`music-world.build.v1`), metres, y up, positions are part centres, front toward +z.
 */
import type { Build } from '@/templates/generated';
import type { BuildPartData } from './build';

const W = 6; // x
const D = 4.4; // z
const H = 2.4; // wall height
const T = 0.2; // wall thickness
const COURSES = 4;
const GABLE_COURSES = 4;
const BRICK = '#b5653f';
const MORTAR_DARK = '#9c5538';

type Spec = Partial<BuildPartData> & Pick<BuildPartData, 'id' | 'stage' | 'color'>;

function part(spec: Spec): BuildPartData {
  return {
    primitive: 'box',
    position: { x: 0, y: 0, z: 0 },
    size: { x: 1, y: 1, z: 1 },
    rotationX: 0,
    rotationY: 0,
    room: null,
    dependsOn: [],
    arrival: 'rise',
    arrivalFrom: { x: 0, y: 0, z: 0 },
    weight: 'medium',
    cutaway: false,
    glow: false,
    motion: null,
    ...spec,
  } as BuildPartData;
}

const v = (x: number, y: number, z: number) => ({ x, y, z });

export function cottage(): Build {
  const parts: BuildPartData[] = [];
  const add = (spec: Spec) => parts.push(part(spec));

  add({ id: 'slab', stage: 'ground', color: '#8f8a82', position: v(0, 0.1, 0), size: v(W + 0.6, 0.2, D + 0.6), arrival: 'pour', weight: 'heavy' });
  add({ id: 'path', stage: 'ground', color: '#a89f90', position: v(0, 0.03, D / 2 + 1.1), size: v(1, 0.06, 1.6), arrival: 'pour', weight: 'medium', dependsOn: ['slab'] });

  // Walls, course by course, all four sides (the front ones are cut away while the rooms are furnished).
  const ch = H / COURSES;
  for (let c = 0; c < COURSES; c++) {
    const y = 0.2 + ch * (c + 0.5);
    const below = c === 0 ? ['slab'] : [`wall_back_${c - 1}`];
    const color = c % 2 ? MORTAR_DARK : BRICK;
    add({ id: `wall_back_${c}`, stage: 'structure', color, position: v(0, y, -D / 2 + T / 2), size: v(W, ch, T), dependsOn: below, weight: c === 0 ? 'heavy' : 'medium' });
    add({ id: `wall_left_${c}`, stage: 'structure', color, position: v(-W / 2 + T / 2, y, 0), size: v(T, ch, D - 2 * T), dependsOn: [`wall_back_${c}`], weight: 'medium' });
    add({ id: `wall_right_${c}`, stage: 'structure', color, position: v(W / 2 - T / 2, y, 0), size: v(T, ch, D - 2 * T), dependsOn: [`wall_back_${c}`], weight: 'medium' });
    // The front wall leaves a door gap in its first three courses.
    if (c < 3) {
      add({ id: `wall_front_l_${c}`, stage: 'structure', color, position: v(-W / 4 - 0.25, y, D / 2 - T / 2), size: v(W / 2 - 0.5, ch, T), dependsOn: [`wall_left_${c}`], weight: 'light', cutaway: true });
      add({ id: `wall_front_r_${c}`, stage: 'structure', color, position: v(W / 4 + 0.25, y, D / 2 - T / 2), size: v(W / 2 - 0.5, ch, T), dependsOn: [`wall_right_${c}`], weight: 'light', cutaway: true });
    } else {
      add({ id: `wall_front_${c}`, stage: 'structure', color, position: v(0, y, D / 2 - T / 2), size: v(W, ch, T), dependsOn: [`wall_front_l_${c - 1}`, `wall_front_r_${c - 1}`], weight: 'medium', cutaway: true });
    }
  }
  add({ id: 'door_frame', stage: 'structure', color: '#6b4a2e', position: v(0, 0.2 + 0.95, D / 2 - T / 2), size: v(1.0, 1.9, T * 1.2), arrival: 'unfold', weight: 'light', dependsOn: ['wall_front_l_2'] });
  for (const [i, x] of [-2, 2].entries()) {
    add({ id: `window_frame_${i}`, stage: 'structure', color: '#efe7d6', position: v(x, 1.5, -D / 2 + T / 2), size: v(1, 0.9, T * 1.3), arrival: 'unfold', weight: 'light', dependsOn: ['wall_back_2'] });
  }

  // Rooms: two interior walls, four floors.
  add({ id: 'inner_wall_x', stage: 'rooms', color: '#e8dfcf', position: v(0, 0.2 + H / 2, 0), size: v(W - 2 * T, H, 0.12), dependsOn: ['wall_left_0'], weight: 'heavy' });
  add({ id: 'inner_wall_z', stage: 'rooms', color: '#e8dfcf', position: v(0.6, 0.2 + H / 2, -D / 4), size: v(0.12, H, D / 2 - T), dependsOn: ['inner_wall_x'], weight: 'medium' });
  const rooms = [
    { id: 'kitchen', name: 'Kitchen', x: -W / 4 + 0.3, z: -D / 4, w: W / 2 + 0.4, color: '#d9d4c7' },
    { id: 'bath', name: 'Bathroom', x: W / 4 + 0.3, z: -D / 4, w: W / 2 - 0.8, color: '#bcd3d8' },
    { id: 'living', name: 'Living room', x: -W / 4, z: D / 4, w: W / 2 - T, color: '#b98a5c' },
    { id: 'bedroom', name: 'Bedroom', x: W / 4, z: D / 4, w: W / 2 - T, color: '#a7764d' },
  ];
  for (const r of rooms) {
    add({ id: `floor_${r.id}`, stage: 'rooms', room: r.id, color: r.color, position: v(r.x, 0.22, r.z), size: v(r.w - 0.1, 0.04, D / 2 - T - 0.1), arrival: 'grow', weight: 'light', dependsOn: ['inner_wall_x'] });
  }

  // Furniture, room by room.
  const furniture: (Omit<Spec, 'stage'> & { room: string })[] = [
    { id: 'counter', room: 'kitchen', color: '#7d8a93', position: v(-W / 2 + 1.0, 0.65, -D / 2 + 0.55), size: v(1.6, 0.9, 0.6) },
    { id: 'stove', room: 'kitchen', color: '#3c4148', position: v(-W / 2 + 2.2, 0.65, -D / 2 + 0.55), size: v(0.6, 0.9, 0.6) },
    { id: 'table', room: 'kitchen', color: '#8a5a34', position: v(-0.9, 0.6, -0.75), size: v(1.0, 0.08, 0.7), arrival: 'drop', arrivalFrom: v(0, 1.4, 0) },
    { id: 'chair_a', room: 'kitchen', color: '#6b4a2e', position: v(-1.55, 0.45, -0.75), size: v(0.4, 0.5, 0.4), arrival: 'slide', arrivalFrom: v(-0.8, 0, 0) },
    { id: 'chair_b', room: 'kitchen', color: '#6b4a2e', position: v(-0.25, 0.45, -0.75), size: v(0.4, 0.5, 0.4), arrival: 'slide', arrivalFrom: v(0.8, 0, 0) },
    { id: 'bathtub', room: 'bath', color: '#f2f4f5', position: v(W / 2 - 0.9, 0.5, -D / 2 + 0.6), size: v(1.4, 0.55, 0.7) },
    { id: 'sink', room: 'bath', color: '#e6eaec', position: v(1.1, 0.75, -1.2), size: v(0.5, 0.15, 0.4), arrival: 'drop', arrivalFrom: v(0, 1, 0) },
    { id: 'sofa', room: 'living', color: '#4f6d8a', position: v(-W / 4, 0.55, D / 2 - 0.7), size: v(1.8, 0.7, 0.8), arrival: 'slide', arrivalFrom: v(0, 0, 1.5) },
    { id: 'rug', room: 'living', color: '#a8443c', position: v(-W / 4, 0.25, 0.7), size: v(1.6, 0.02, 1.0), arrival: 'unfold' },
    { id: 'tv_stand', room: 'living', color: '#3b2a20', position: v(-W / 2 + 0.5, 0.5, 0.75), size: v(0.4, 0.6, 1.0) },
    { id: 'bed', room: 'bedroom', color: '#e9e2d4', position: v(W / 4 + 0.3, 0.5, D / 2 - 1.1), size: v(1.5, 0.5, 2.0), arrival: 'drop', arrivalFrom: v(0, 1.5, 0) },
    { id: 'blanket', room: 'bedroom', color: '#6e5aa8', position: v(W / 4 + 0.3, 0.78, D / 2 - 0.85), size: v(1.5, 0.06, 1.3), arrival: 'unfold' },
    { id: 'wardrobe', room: 'bedroom', color: '#7a5233', position: v(W / 2 - 0.45, 1.1, 0.4), size: v(0.6, 1.8, 0.9), arrival: 'slide', arrivalFrom: v(1.2, 0, 0) },
  ];
  for (const f of furniture) {
    add({ ...f, id: f.id, stage: 'furniture', color: f.color, arrival: f.arrival ?? 'drop', arrivalFrom: f.arrivalFrom ?? v(0, 1.2, 0), weight: 'detail', dependsOn: [`floor_${f.room}`] });
  }

  // Roof: rafters, then tile rows on each slope, then the chimney.
  const ridge = 0.2 + H + 1.4;
  const slope = Math.atan2(1.4, D / 2 + 0.3);
  const rafterLen = Math.hypot(1.4, D / 2 + 0.3);
  for (let i = 0; i < 5; i++) {
    const x = -W / 2 + (i * W) / 4;
    for (const side of [-1, 1]) {
      add({ id: `rafter_${i}_${side < 0 ? 'b' : 'f'}`, stage: 'roof', color: '#6b4a2e', position: v(x, (ridge + 0.2 + H) / 2, (side * (D / 2 + 0.3)) / 2), size: v(0.12, 0.12, rafterLen), rotationX: side * slope, arrival: 'drop', arrivalFrom: v(0, 2, 0), weight: 'heavy', dependsOn: [`wall_back_${COURSES - 1}`] });
    }
  }
  // Gable walls: stepped brick courses close the attic triangle at each end, under the tiles (task 10.1).
  for (const [side, x] of [['l', -W / 2 + T / 2], ['r', W / 2 - T / 2]] as const) {
    for (let k = 0; k < GABLE_COURSES; k++) {
      const h = 1.4 / GABLE_COURSES;
      const depth = D * (1 - (k + 0.5) / GABLE_COURSES);
      add({ id: `gable_${side}_${k}`, stage: 'roof', color: k % 2 ? MORTAR_DARK : BRICK, position: v(x, 0.2 + H + h * (k + 0.5), 0), size: v(T, h, depth), dependsOn: [k === 0 ? `wall_${side === 'l' ? 'left' : 'right'}_${COURSES - 1}` : `gable_${side}_${k - 1}`], weight: 'medium' });
    }
  }
  const ROWS = 4;
  for (let r = 0; r < ROWS; r++) {
    for (const side of [-1, 1]) {
      const t = (r + 0.5) / ROWS;
      add({ id: `tiles_${side < 0 ? 'b' : 'f'}_${r}`, stage: 'roof', color: r % 2 ? '#7c2f25' : '#8e372b', position: v(0, 0.2 + H + 1.4 * (1 - t) + 0.12, side * (D / 2 + 0.3) * t), size: v(W + 0.5, 0.08, rafterLen / ROWS + 0.05), rotationX: side * slope, arrival: 'slide', arrivalFrom: v(0, 0.6, side * 0.8), weight: 'light', dependsOn: ['rafter_0_b'] });
    }
  }
  add({ id: 'chimney', stage: 'roof', color: '#8d5a3d', position: v(W / 2 - 1.1, ridge - 0.2, -0.7), size: v(0.5, 1.4, 0.5), weight: 'heavy', dependsOn: ['tiles_b_0'] });

  // Finish: glazing, door, fence, garden.
  for (const [i, x] of [-2, 2].entries()) {
    add({ id: `glass_${i}`, stage: 'finish', color: '#2f6f95', position: v(x, 1.5, -D / 2 + T / 2), size: v(0.8, 0.7, T * 1.4), arrival: 'grow', weight: 'light', dependsOn: [`window_frame_${i}`] });
  }
  add({ id: 'door', stage: 'finish', color: '#2e5a43', position: v(0, 0.2 + 0.9, D / 2 - T / 2), size: v(0.9, 1.8, T * 1.5), arrival: 'unfold', weight: 'medium', dependsOn: ['door_frame'] });
  for (let i = 0; i < 8; i++) {
    const x = -W / 2 - 0.3 + (i * (W + 0.6)) / 7;
    add({ id: `fence_${i}`, stage: 'finish', color: '#efe7d6', position: v(x, 0.4, D / 2 + 2.0), size: v(0.1, 0.8, 0.1), weight: 'light', dependsOn: ['path'] });
  }
  for (const [i, x] of [-2.2, -1.2, 1.2, 2.2].entries()) {
    add({ id: `bush_${i}`, stage: 'finish', primitive: 'cylinder', color: '#3f7d3a', position: v(x, 0.35, D / 2 + 0.7), size: v(0.7, 0.7, 0.7), arrival: 'grow', weight: 'detail', dependsOn: ['slab'] });
  }

  // Lights, room by room, then the porch.
  for (const r of rooms) {
    add({ id: `lamp_${r.id}`, stage: 'lights', room: r.id, primitive: 'cylinder', color: '#ffd890', position: v(r.x, 0.2 + H - 0.15, r.z), size: v(0.3, 0.2, 0.3), arrival: 'drop', arrivalFrom: v(0, 0.4, 0), weight: 'medium', glow: true, dependsOn: [`floor_${r.id}`] });
  }
  add({ id: 'porch_lamp', stage: 'lights', primitive: 'cylinder', color: '#ffc247', position: v(0.8, 2.2, D / 2 + 0.05), size: v(0.18, 0.25, 0.18), weight: 'heavy', glow: true, dependsOn: ['door'] });

  return {
    schema: 'music-world.build.v1',
    id: 'cottage',
    name: 'Cottage',
    family: 'build',
    stages: [
      { id: 'ground', weight: 0.7 },
      { id: 'structure', weight: 2 },
      { id: 'rooms', weight: 1 },
      { id: 'furniture', weight: 1.6 },
      { id: 'roof', weight: 1.6 },
      { id: 'finish', weight: 1.1 },
      { id: 'lights', weight: 0.8 },
    ],
    rooms: rooms.map(({ id, name }) => ({ id, name })),
    parts,
  } as Build;
}
