/**
 * The cable car of an island: from the coast road at the foot of the mountain up to its top, over the woods and the cliffs. The towers stand
 * where the rope would come too near the ground, as an engineer sets them. Pure in the coast.
 */
import { edgeAt, type Coast } from './coast';
import { islandGround } from './relief';
import type { CableCar } from './transit';

/** Beyond the last lot: past the coast road and its verge (plate units, times the scale of the coast). */
const FOOT = 0.95;
/** The tower of a terminal, of the summit and of the slope, and the room under the rope (a cabin hangs 0.15 below it). */
const FOOT_TOWER = 0.62;
const TOP_TOWER = 0.42;
const SLOPE_TOWER = 0.8;
const ROOM = 0.36;
/** Sag of a span, as a share of its length; slow enough to look at the bay. */
const SAG = 0.022;
const SPEED = 0.34;
const STEPS = 160;
const known = new WeakMap<Coast, CableCar>();

export function coastCable(coast: Coast): CableCar {
  const seen = known.get(coast);
  if (seen) return seen;
  const k = coast.scale;
  const ground = islandGround(coast);
  const peak = coast.peaks[0]!;
  // The top of the mountain: the highest ground near its axis.
  let top: [number, number] = [peak.x, peak.z];
  let high = -Infinity;
  const reach = peak.r * 0.45;
  for (let i = -24; i <= 24; i += 1) {
    for (let j = -24; j <= 24; j += 1) {
      const [x, z] = [peak.x + (i / 24) * reach, peak.z + (j / 24) * reach];
      const y = ground(x, z);
      if (y > high) [high, top] = [y, [x, z]];
    }
  }
  const angle = Math.atan2(top[1], top[0]);
  const from = edgeAt(coast, angle) + FOOT * k;
  const foot: [number, number] = [Math.cos(angle) * from, Math.sin(angle) * from];
  const length = Math.hypot(top[0] - foot[0], top[1] - foot[1]);
  const at = (u: number): [number, number] => [foot[0] + (top[0] - foot[0]) * u, foot[1] + (top[1] - foot[1]) * u];
  const towers = [{ u: 0, y: ground(...foot) + FOOT_TOWER * k }, { u: 1, y: high + TOP_TOWER * k }];
  for (let round = 0; round < 6; round += 1) {
    let worst = 0;
    let where = -1;
    for (let i = 1; i < STEPS; i += 1) {
      const u = i / STEPS;
      const n = towers.findIndex((p) => p.u > u);
      const [a, b] = [towers[n - 1]!, towers[n]!];
      const f = (u - a.u) / (b.u - a.u);
      if ((b.u - u) * length < 0.5 * k || (u - a.u) * length < 0.5 * k) continue; // the tower itself holds it there
      const rope = a.y + (b.y - a.y) * f - SAG * (b.u - a.u) * length * Math.sin(Math.PI * f);
      const short = ground(...at(u)) + ROOM * k - rope;
      if (short > worst) [worst, where] = [short, u];
    }
    if (where < 0) break;
    towers.push({ u: where, y: ground(...at(where)) + SLOPE_TOWER * k });
    towers.sort((p, q) => p.u - q.u);
  }
  if (towers.length === 2) { // one tower at least: a single span looks like a wire
    const u = 0.4;
    towers.splice(1, 0, { u, y: Math.max(ground(...at(u)) + SLOPE_TOWER * k, towers[0]!.y + (towers[1]!.y - towers[0]!.y) * u) });
  }
  const pylons = towers.map((p) => at(p.u));
  const car: CableCar = {
    pylons,
    side: 0.1 * k,
    height: towers[0]!.y,
    tops: towers.map((p) => p.y),
    feet: pylons.map((p) => ground(...p)),
    sag: 0,
    sags: towers.slice(1).map((p, i) => SAG * (p.u - towers[i]!.u) * length),
    speed: SPEED,
    arc: towers.map((p) => p.u * length),
    length,
  };
  known.set(coast, car);
  return car;
}

/** Does a tree of height `tall` standing at a point of the ground touch the towers, the terminals or the way of the cabins? */
export function underCable(coast: Coast, x: number, y: number, z: number, tall: number): boolean {
  const car = coastCable(coast);
  const k = coast.scale;
  const [a, b] = [car.pylons[0]!, car.pylons.at(-1)!];
  if (Math.hypot(x - a[0], z - a[1]) < 0.55 * k || Math.hypot(x - b[0], z - b[1]) < 0.5 * k) return true;
  if (car.pylons.some((p) => Math.hypot(x - p[0], z - p[1]) < 0.14 * k)) return true;
  const u = ((x - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / car.length;
  const off = Math.abs((x - a[0]) * (b[1] - a[1]) - (z - a[1]) * (b[0] - a[0])) / car.length;
  if (u < 0 || u > car.length || off > 0.26 * k) return false;
  let i = 1;
  while (i < car.arc.length - 1 && car.arc[i]! < u) i += 1;
  const f = (u - car.arc[i - 1]!) / (car.arc[i]! - car.arc[i - 1]!);
  const rope = car.tops![i - 1]! + (car.tops![i]! - car.tops![i - 1]!) * f - car.sags![i - 1]! * Math.sin(Math.PI * f);
  return y + tall > rope - 0.2 * k;
}
