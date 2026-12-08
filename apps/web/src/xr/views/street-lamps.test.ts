import { describe, expect, it } from 'vitest';
import { lampGeometry } from './street-lamps';

describe('lampGeometry (headset tier lamp)', () => {
  it('holds the dark post and the lit glass in one geometry, coloured per vertex', () => {
    const g = lampGeometry();
    const color = g.getAttribute('color');
    const reds = new Set<number>();
    for (let i = 0; i < color.count; i += 1) reds.add(Math.round(color.getX(i) * 100));
    expect(reds.size).toBe(2); // iron and glass
    expect(Math.max(...reds)).toBeGreaterThan(100); // the glass glows above white
    g.dispose();
  });
});
