import { Color } from 'three';
import { describe, expect, it } from 'vitest';
import { COLOR_BANDS, COLOR_SECTORS, SPRAY_TURNS, sprayColorAt, sprayLevel, sprayTurn, sweepOf } from './spray-can';

describe('spray can sweep (spec 18, paint stage)', () => {
  it('is idle before the stage and finishes its last turn after 100 %', () => {
    expect(sweepOf(0)).toBe(0);
    expect(sweepOf(1)).toBeCloseTo(1 + 1 / SPRAY_TURNS);
    expect(sweepOf(-1)).toBe(0);
  });

  it('is monotonic, so a painted point never un-paints', () => {
    let last = 0;
    for (let i = 0; i <= 100; i++) {
      const s = sweepOf(i / 100);
      expect(s).toBeGreaterThanOrEqual(last);
      last = s;
    }
  });

  it('climbs from the base to the top and turns SPRAY_TURNS times', () => {
    expect(sprayLevel(0)).toBe(0);
    expect(sprayLevel(1.2)).toBe(1);
    expect(sprayTurn(0.2)).toBeCloseTo(0);
    expect(sprayTurn(0.1)).toBeCloseTo(0.5);
  });

  it('sprays the colour of the cell in front of the nozzle', () => {
    const cells = Array.from({ length: COLOR_BANDS * COLOR_SECTORS }, (_, i) => new Color().setRGB(i / 1000, 0, 0));
    const map = { cells };
    expect(sprayColorAt(map, 0, 0).r).toBeCloseTo(0);
    expect(sprayColorAt(map, 0.5, 0.5).r).toBeCloseTo(cells[Math.floor(0.5 * COLOR_BANDS) * COLOR_SECTORS + Math.floor(0.5 * COLOR_SECTORS)]!.r);
    expect(sprayColorAt(map, 1, 1)).toBe(cells[cells.length - 1]);
  });
});
