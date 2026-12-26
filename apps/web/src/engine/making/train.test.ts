import { describe, expect, it } from 'vitest';
import { layMovement, MOVEMENT, turnOf, TOOTH, type Wheel } from './train';

const wheels = layMovement();
const TAU = Math.PI * 2;
/** How far a tooth is from the direction `way`, in teeth, -0.5 to 0.5. */
const toothAt = (w: Wheel, way: number, turn: number): number => {
  const k = ((way - turnOf(w, turn)) * w.teeth) / TAU;
  return k - Math.round(k);
};

describe('the movement', () => {
  it('has every wheel at the distance its teeth ask for, a tooth in a gap whatever the turn', () => {
    for (const arbor of MOVEMENT) {
      if (!arbor.from) continue;
      const driver = wheels.filter((w) => w.arbor === arbor.from)[arbor.on]!;
      const driven = wheels.find((w) => w.arbor === arbor.id)!;
      expect(driven.level).toBe(driver.level);
      expect(Math.hypot(driven.x - driver.x, driven.z - driver.z)).toBeCloseTo(driver.radius + driven.radius);
      const way = Math.atan2(-(driven.z - driver.z), driven.x - driver.x);
      for (const turn of [0, 0.3, 1.7, 9]) expect(Math.abs(toothAt(driver, way, turn) + toothAt(driven, way + Math.PI, turn))).toBeCloseTo(0.5, 4);
    }
  });
  it('lets no two wheels of one storey run into each other', () => {
    const clash: string[] = [];
    wheels.forEach((a, i) =>
      wheels.slice(i + 1).forEach((b) => {
        if (a.level !== b.level || a.arbor === b.arbor) return;
        const meshed = MOVEMENT.some((m) => (m.id === a.arbor && m.from === b.arbor) || (m.id === b.arbor && m.from === a.arbor));
        if (!meshed && Math.hypot(a.x - b.x, a.z - b.z) < a.radius + b.radius + 3 * TOOTH) clash.push(`${a.arbor}/${a.teeth} ${b.arbor}/${b.teeth}`);
      }),
    );
    expect(clash).toEqual([]);
  });
  it('lets no arbor go through a wheel of another', () => {
    const clash: string[] = [];
    for (const a of wheels) for (const b of wheels) if (a.arbor !== b.arbor && a.level === b.level && Math.hypot(a.x - b.x, a.z - b.z) < a.radius * 0.2) clash.push(`${a.arbor} ${b.arbor}`);
    expect(clash).toEqual([]);
  });
  it('stays on the plate', () => {
    for (const w of wheels) expect(Math.hypot(w.x, w.z) + w.radius).toBeLessThan(1.6);
  });
});
