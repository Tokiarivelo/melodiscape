import { Color } from 'three';
import { describe, expect, it } from 'vitest';
import { hslHex, mixHex } from './color';
import { mulberry32 } from './prng';

// The engine must not import three, but its colours must stay what three's Color gave (rainbow notes, sky.ts).
describe('engine colour helpers match three.js Color (colour management on)', () => {
  const rng = mulberry32(7);

  it('hslHex = Color.setHSL().getHexString()', () => {
    for (let i = 0; i < 500; i++) {
      const [h, s, l] = [rng() * 3 - 1, rng() * 1.2 - 0.1, rng() * 1.2 - 0.1];
      expect(hslHex(h, s, l)).toBe(`#${new Color().setHSL(h, s, l).getHexString()}`);
    }
  });

  it('mixHex = new Color(a).lerp(new Color(b), k).getHexString(), for #rgb and #rrggbb', () => {
    const hex = () => `#${Math.floor(rng() * 0x1000000).toString(16).padStart(6, '0')}`;
    for (let i = 0; i < 500; i++) {
      const a = i % 5 === 0 ? `#${hex().slice(1, 4)}` : hex();
      const b = hex();
      const k = rng();
      expect(mixHex(a, b, k)).toBe(`#${new Color(a).lerp(new Color(b), k).getHexString()}`);
    }
  });

  it('rejects a target that is not hex, and falls back to the target for a source that is not', () => {
    expect(() => mixHex('#fff', 'red', 0.5)).toThrow(RangeError);
    expect(mixHex('not-a-colour', '#336699', 0.2)).toBe('#336699');
  });
});
