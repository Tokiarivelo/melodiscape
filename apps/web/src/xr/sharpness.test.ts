import { describe, expect, it } from 'vitest';
import { SHARPNESS, Sharpness, sharpestOf } from './sharpness';

/** A device that needs `fixed` ms a picture and `pixels` ms more at a ratio of 1, on a 60 Hz screen. */
function play(device: { fixed: number; pixels: number }, screen: number, seconds: number, quality: 'low' | 'high' = 'low') {
  const s = new Sharpness(screen, quality);
  let [t, changes] = [0, 0];
  const late: number[] = [];
  while (t < seconds * 1000) {
    const work = device.fixed + device.pixels * s.ratio ** 2;
    const ms = Math.max(1, Math.ceil(work / 16.67)) * 16.67;
    t += ms;
    if (t > seconds * 500) late.push(s.ratio);
    if (s.frame(t) !== null) changes += 1;
  }
  return { ratio: s.ratio, changes, late };
}

describe('how sharp the world is drawn', () => {
  it('goes up to the screen on a fast phone, and stays there', () => {
    const { ratio, changes } = play({ fixed: 4, pixels: 1.5 }, 2.75, 60);
    expect(ratio).toBe(2);
    expect(changes).toBeLessThan(5);
  });

  it('gives up pixels on a phone that is short of them, until it is smooth, without swinging to and fro', () => {
    const { ratio, late } = play({ fixed: 5, pixels: 8 }, 3, 120);
    expect(5 + 8 * ratio ** 2).toBeLessThanOrEqual(16.7);
    expect(ratio).toBeGreaterThanOrEqual(SHARPNESS.least);
    expect(late.filter((r) => 5 + 8 * r ** 2 > 16.7).length / late.length).toBeLessThan(0.1);
  });

  it('keeps its sharp picture when fewer pixels would not make it faster', () => {
    expect(play({ fixed: 45, pixels: 0.5 }, 2.75, 60).ratio).toBe(1.5);
  });

  it('never draws finer than a plain screen, nor softer than the page', () => {
    expect(play({ fixed: 2, pixels: 1 }, 1, 30)).toMatchObject({ ratio: 1, changes: 0 });
    expect(play({ fixed: 10, pixels: 60 }, 3, 60).ratio).toBeLessThan(1.15);
    expect(sharpestOf(Number.NaN)).toBe(1);
    expect(new Sharpness(3, 'high').ratio).toBe(2);
    expect(new Sharpness(2.75, 'low').ratio).toBe(1.5);
  });

  it('does not judge a device by a page that was hidden or a model that arrives', () => {
    const s = new Sharpness(3, 'low');
    for (let t = 0; t < 60_000; t += 2000) expect(s.frame(t)).toBeNull();
  });
});
