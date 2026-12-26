/**
 * The funfair layout (pure): the interior of one whole block of a city with an urban norm, laid out from its entrance
 * gate like the zoo (`engine/zoo.ts`, same local frame and gate sides). A fence closes the estate; behind the gate an alley with a
 * fountain, benches and stalls, then on one side the great wheel and the big top, on the other the carousel, the drop tower and the
 * roller coaster. The wheel and the carousel turn on the audio clock, the gondolas ride the wheel upright and the train rolls on its
 * rails (`coaster-track.ts`). Everything has its real size, in metres; on an estate too small for it all shrinks together.
 */
import type { ZooEstate } from './city';
import { COASTER_CARS } from './coaster-track';
import { TOWN_METRE } from './town';
import { ZOO_WALL_INSET, type ZooItem } from './zoo';

export const FUNFAIR_GONDOLAS = 24;
/** Turn speed of the wheel and of the carousel (rad/s): one turn in 90 s and in 12 s. */
export const FUNFAIR_WHEEL_RATE = 0.07;
export const FUNFAIR_CAROUSEL_RATE = 0.52;
/** Seconds of one drop tower ride. */
export const FUNFAIR_DROP_PERIOD = 14;
/** The room the rides need, metres. */
const ROOM = { width: 262, depth: 108 };
/** Longest side of each model as it is drawn (`scripts/blender/build_rides.py`), metres. */
const SPAN = {
  fair_gate: 17.22, fair_ferris_frame: 24, fair_ferris_wheel: 46.12, fair_ferris_gondola: 3, fair_carousel: 14.75, fair_big_top: 36,
  fair_coaster: 62, fair_coaster_car: 2.56, fair_drop_tower: 12, fair_drop_seats: 4.49, fair_paving: 212.48,
  rail_fence: 4.91, market_stall: 3.44, park_bench: 1.9, stone_fountain: 6, street_lamp: 0.75, tree_linden: 10, tree_birch: 7.5,
} as const;
/** The great wheel: height of the axle, where the gondolas hang from the middle, and from a gondola's floor to its bar. */
const WHEEL = { axle: 26.5, rim: 22.91, hang: 2.82 };

export function funfairLayout(estate: ZooEstate): ZooItem[] {
  const cx = (estate.x0 + estate.x1) / 2;
  const cz = (estate.z0 + estate.z1) / 2;
  const alongX = estate.gate >= 2;
  const width = alongX ? estate.x1 - estate.x0 : estate.z1 - estate.z0;
  const depth = alongX ? estate.z1 - estate.z0 : estate.x1 - estate.x0;
  const m = TOWN_METRE * Math.min(1, width / (ROOM.width * TOWN_METRE), depth / (ROOM.depth * TOWN_METRE)); // one metre
  const map = (lx: number, lz: number): [number, number] => {
    switch (estate.gate) {
      case 0: return [estate.x0 + lz, cz + lx];
      case 1: return [estate.x1 - lz, cz - lx];
      case 2: return [cx - lx, estate.z0 + lz];
      default: return [cx + lx, estate.z1 - lz];
    }
  };
  const [ax, az] = map(1, 0);
  const [bx, bz] = map(0, 0);
  const base = Math.atan2(-(az - bz), ax - bx);
  const out: ZooItem[] = [];
  /** `lx` aside, `lz` inward, both in metres. */
  const put = (kind: keyof typeof SPAN, lx: number, lz: number, turn = 0, extra: Partial<ZooItem> = {}): void => {
    const [x, z] = map(lx * m, lz * m);
    out.push({ kind, x, z, yaw: base + turn, size: SPAN[kind] * m, ...extra });
  };
  // fence, with a gap for the gate
  const inset = ZOO_WALL_INSET / m;
  const hw = width / m / 2 - inset;
  const back = depth / m - inset;
  const run = (from: number, to: number, fixed: number, vertical: boolean): void => {
    const n = Math.max(1, Math.ceil((to - from) / 4.5)); // the rails of a run lap those of the next
    for (let i = 0; i < n; i += 1) {
      const mid = from + ((to - from) / n) * (i + 0.5);
      if (vertical) put('rail_fence', fixed, mid, Math.PI / 2);
      else put('rail_fence', mid, fixed);
    }
  };
  run(-hw, -9.2, inset, false);
  run(9.2, hw, inset, false);
  run(inset, back, -hw, true);
  run(inset, back, hw, true);
  run(-hw, hw, back, false);
  put('fair_paving', 0, 48.3);
  put('fair_gate', 0, 3);
  // the alley
  put('stone_fountain', 0, 24);
  for (const side of [-1, 1]) {
    for (const z of [19, 29]) put('park_bench', side * 6.5, z, (side * -Math.PI) / 2);
    for (const [x, z] of [[11, 11], [16, 11], [21, 11], [26, 11]] as const) put('market_stall', side * x, z, Math.PI);
  }
  for (const x of [-126, -62, -46, -14, 14, 40, 124]) for (const z of [8, 50]) if (Math.abs(x) > 20 || z < 40) put('street_lamp', x, z);
  // shade along the fence and between the rides
  const trees = [[-126, 26], [-128, 34], [-127, 62], [-122, 84], [-104, 92], [-84, 86], [-70, 97], [-50, 92], [-12, 92], [12, 94], [46, 98], [44, 28], [60, 29], [76, 27], [99, 29], [122, 40], [125, 62], [123, 88], [106, 98], [80, 99], [-52, 27], [-66, 25]] as const;
  trees.forEach(([x, z], i) => put(i % 3 === 1 ? 'tree_birch' : 'tree_linden', x, z, i * 2.1));
  put('fair_carousel', 24, 34, 0, { spin: { rate: FUNFAIR_CAROUSEL_RATE, axis: 'y' } });
  put('fair_big_top', -92, 40);
  // the great wheel: what stands, what turns (about its axle) and the gondolas on its rim
  const [wx, wz] = [-34, 66];
  put('fair_ferris_frame', wx, wz);
  const lift = (WHEEL.axle - SPAN.fair_ferris_wheel / 2) * m;
  put('fair_ferris_wheel', wx, wz, 0, { lift, spin: { rate: FUNFAIR_WHEEL_RATE, axis: 'z', pivot: (SPAN.fair_ferris_wheel / 2) * m } });
  for (let g = 0; g < FUNFAIR_GONDOLAS; g += 1) {
    const phase = (2 * Math.PI * g) / FUNFAIR_GONDOLAS;
    put('fair_ferris_gondola', wx, wz, 0, { orbit: { cy: WHEEL.axle * m, radius: WHEEL.rim * m, phase, rate: FUNFAIR_WHEEL_RATE, hang: WHEEL.hang / SPAN.fair_ferris_gondola } });
  }
  put('fair_drop_tower', 24, 74);
  const seats = SPAN.fair_drop_seats; // from above the platform to just under the crown
  put('fair_drop_seats', 24, 74, 0, { ride: { low: 0.75 / seats, high: 38 / seats, period: FUNFAIR_DROP_PERIOD } });
  put('fair_coaster', 86, 60);
  for (let car = 0; car < COASTER_CARS; car += 1) put('fair_coaster_car', 86, 60, 0, { car });
  return out;
}
