import { describe, expect, it } from 'vitest';
import type { TerritorySign } from '../shapes/territory-geometry';
import { signBoardsGeometry } from './city-view';

const sign = (text: TerritorySign['text'], x: number): TerritorySign => ({ text, x, z: 0, y: 1, nx: 0, nz: 1 });

describe('signBoardsGeometry', () => {
  it('puts every board in one geometry, each on its text row of the atlas', () => {
    const texts: TerritorySign['text'][] = ['WELCOME', 'SAFE TRAVELS'];
    const g = signBoardsGeometry([sign('WELCOME', 0), sign('SAFE TRAVELS', 3), sign('WELCOME', 6)], texts)!;
    const uv = g.getAttribute('uv');
    const position = g.getAttribute('position');
    expect(position.count).toBe(12); // three 4-vertex boards
    const rows = [0, 1, 2].map((b) => {
      const v = [0, 1, 2, 3].map((k) => uv.getY(b * 4 + k));
      return [Math.min(...v), Math.max(...v)];
    });
    expect(rows[0]).toEqual([0.5, 1]); // WELCOME: top half of the canvas (flipY)
    expect(rows[1]).toEqual([0, 0.5]);
    expect(rows[2]).toEqual([0.5, 1]);
    expect(position.getX(8)).toBeCloseTo(6 - 0.75); // the third board stands at its own place
  });

  it('has nothing to draw without signs', () => {
    expect(signBoardsGeometry([], [])).toBeNull();
  });
});
