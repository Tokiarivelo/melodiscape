import { describe, expect, it } from 'vitest';
import { PLAN_IDS } from '@/engine/base-plan';
import { buildCity, onStreet } from '@/engine/city';
import { buildCityGeometry } from './city-geometry';
import { Builder, DAY_TONE } from './ground-builder';
import { MATTER } from './matter-shading';
import { buildRamparts } from './rampart-geometry';
import { metroLines, metroLoop } from '@/engine/transit';
import { buildPlanGeometry, loopTunnels, wallSegments } from './wall-geometry';

const city = (id: (typeof PLAN_IDS)[number]) => buildCity(7, 84, false, 2, false, 'city', undefined, undefined, undefined, id);

describe('plan walls and keep (14-base-plans 1.2)', () => {
  it('a gate stands where a street crosses a wall, and nowhere else', () => {
    const c = city('citadel');
    for (const w of c.walls) {
      const segs = wallSegments(c, w);
      expect(segs.some((s) => s.gate)).toBe(true);
      expect(segs.some((s) => !s.gate)).toBe(true);
      for (const s of segs) expect(s.gate).toBe(onStreet(c, (s.x0 + s.x1) / 2, (s.z0 + s.z1) / 2, 0.2));
    }
  });

  it('the walls add geometry, within the budget, in the one ground mesh', () => {
    for (const id of PLAN_IDS) {
      const c = city(id);
      const b = new Builder(DAY_TONE);
      buildPlanGeometry(b, c);
      const tris = b.indices.length / 3;
      if (c.walls.length > 0 || c.keep > 0) expect(tris, id).toBeGreaterThan(200);
      else expect(tris, id).toBe(0);
      expect(tris, id).toBeLessThan(12000);
      expect(buildCityGeometry(c).index!.count % 3).toBe(0);
    }
  });

  it('the ring plan draws exactly what it drew before', () => {
    const a = buildCityGeometry(buildCity(7, 84, false, 2, false, 'city'));
    const b = buildCityGeometry(city('ring'));
    expect(b.index!.count).toBe(a.index!.count);
  });

  it('a metro line that crosses a wall runs through a tunnel: a lintel above the train, the street left open', () => {
    const base = city('districts'); // a walled plan that keeps its grid, so the metro runs
    const c = { ...base, walls: base.walls.map((w) => ({ ...w, height: 2 })) }; // walls taller than the train
    const lines = metroLines(c);
    expect(lines.length).toBeGreaterThan(0);
    const plain = new Builder(DAY_TONE);
    buildPlanGeometry(plain, c);
    const tunnelled = new Builder(DAY_TONE);
    buildPlanGeometry(tunnelled, c, lines);
    expect(tunnelled.indices.length).toBeGreaterThan(plain.indices.length);
    expect(tunnelled.indices.length / 3).toBeLessThan(12000);
  });
});

describe('ramparts', () => {
  it('one mesh a wall, a matter to each surface, every block seen from outside', () => {
    const c = city('citadel');
    const walls = buildRamparts(c);
    expect(walls).toHaveLength(c.walls.length);
    const g = walls[0]!.geometry;
    const [p, n, m] = [g.getAttribute('position'), g.getAttribute('normal'), g.getAttribute('_matter')];
    expect(m.count).toBe(p.count);
    expect(new Set(Array.from(m.array))).toEqual(new Set([MATTER.plain, MATTER.rubble, MATTER.tile, MATTER.wood]));
    // the great face of the wall looks away from the town, the inner one toward it
    const r = c.walls[0]!.radius;
    let [out, wrong] = [0, 0];
    for (let i = 0; i < p.count; i += 3) {
      const [x, z] = [p.getX(i), p.getZ(i)];
      const side = (n.getX(i) * x + n.getZ(i) * z) / Math.hypot(x, z);
      if (Math.hypot(x, z) < r + c.walls[0]!.thick * 0.49 || Math.abs(n.getY(i)) > 0.2 || p.getY(i) > 0.3) continue;
      if (side > 0.7) out += 1;
      if (side < -0.7 && Math.hypot(x, z) > r + c.walls[0]!.thick) wrong += 1;
    }
    expect(out).toBeGreaterThan(50);
    expect(wrong).toBeLessThan(out);
  });

  it('a street passes under an arch, and the plain ground no longer draws the walls', () => {
    const c = city('citadel');
    expect(buildCityGeometry(c, DAY_TONE, [], [], true).index!.count).toBeLessThan(buildCityGeometry(c).index!.count);
    for (const id of PLAN_IDS) expect(buildRamparts(city(id))).toHaveLength(city(id).walls.length);
  });
});

describe('metro loop under walls (14-base-plans 8.5)', () => {
  it('draws a lintel wherever the loop crosses a wall, and nothing when it does not', () => {
    for (const id of PLAN_IDS) {
      const c = city(id);
      const loop = metroLoop(c);
      if (!loop) continue;
      const b = new Builder(DAY_TONE);
      let tunnels = 0;
      for (const w of c.walls) tunnels += loopTunnels(b, c, w, loop);
      expect(b.indices.length > 0, id).toBe(tunnels > 0);
    }
  });
  it('a synthetic loop that crosses the citadel walls gets one lintel per crossing', () => {
    const c = city('citadel');
    const w = c.walls[0]!;
    const r0 = w.radius - 0.8;
    const r1 = w.radius + 0.8;
    const pts: [number, number][] = [[r0, 0], [r1, 0], [r1, 0.3], [r0, 0.3], [r0, 0]];
    const cum = [0, 1.6, 1.9, 3.5, 3.8];
    const b = new Builder(DAY_TONE);
    const n = loopTunnels(b, c, w, { id: 'C', pts, cum, length: 3.8, height: 0.2, stations: [], pillars: [] });
    expect(n).toBe(2);
    expect(b.indices.length / 3).toBeGreaterThan(10);
  });
});
