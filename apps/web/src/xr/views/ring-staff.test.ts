import { describe, expect, it } from 'vitest';
import { Color, Mesh } from 'three';
import { makeTemplate } from '@/engine/__fixtures__/templates';
import { buildSpawnPlan } from '@/engine/spawn-plan';
import type { EngineAnalysis } from '@/engine/types';
import { RingStaff } from './ring-staff';

const analysis: EngineAnalysis = { durationSec: 60, tempoBpm: 120, beats: [], chords: [], energy: [], notes: [] };
const template = { ...makeTemplate(), id: 'a-world' };
const plan = buildSpawnPlan(analysis, template, 1);
const ring = new RingStaff(plan, new Color('#ffffff'));

describe('ring staff', () => {
  it('grows with the music and ends at the edge of the world', () => {
    expect(ring.radiusAt(60)).toBeGreaterThan(ring.radiusAt(30));
    expect(ring.radiusAt(30)).toBeGreaterThan(ring.radiusAt(1));
  });

  it('keeps the staff and its notes small on a small circle and grows them with it, up to full size', () => {
    expect(ring.scaleAt(1)).toBeLessThan(ring.scaleAt(30));
    expect(ring.scaleAt(30)).toBeLessThanOrEqual(ring.scaleAt(60));
    expect(ring.scaleAt(1)).toBeGreaterThan(0.29);
    expect(ring.scaleAt(60)).toBeLessThanOrEqual(1);
  });

  it('puts the playhead at its angle and the far end of the staff behind it, all on the circle', () => {
    const head = plan.staff.playheadU;
    const r = ring.radiusAt(20);
    for (const u of [head, (head + 1) / 2, 1]) {
      const p = ring.pointAt(u, 0, 20);
      expect(Math.hypot(p.x, p.z)).toBeCloseTo(r, 6);
    }
    expect(ring.angleOf(1)).toBeGreaterThan(ring.angleOf(head));
  });

  it('draws five lines and no more, their glow round each of them', () => {
    const meshes: Mesh[] = [];
    ring.object.traverse((o) => { if (o instanceof Mesh && o.geometry.getAttribute('aLine')) meshes.push(o); });
    expect(meshes).toHaveLength(2);
    for (const mesh of meshes) {
      expect(mesh.scale.toArray()).toEqual([1, 1, 1]); // (a glow stretched upwards drew five lines of its own)
      const line = mesh.geometry.getAttribute('aLine');
      const at = mesh.geometry.getAttribute('position');
      const heights = new Set<string>();
      for (let i = 0; i < line.count; i += 1) {
        heights.add(line.getX(i).toFixed(4));
        expect(Math.abs(at.getY(i) - line.getX(i))).toBeLessThan(ring.gap * 0.04);
        expect(Math.hypot(at.getX(i), at.getZ(i))).toBeCloseTo(1, 4);
      }
      expect(heights.size).toBe(5);
    }
  });

  it('rises in the last seconds, then breaks up into fireflies after the rise', () => {
    expect(ring.riseAt(10)).toBe(0);
    expect(ring.riseAt(57)).toBeCloseTo(1, 6);
    expect(ring.baseAt(57)).toBeGreaterThan(ring.baseAt(10));
    expect(ring.burstAt(10)).toBeLessThan(0);
    expect(ring.burstAt(58)).toBeGreaterThan(0);
  });
});
