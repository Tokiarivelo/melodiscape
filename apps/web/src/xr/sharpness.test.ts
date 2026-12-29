import { describe, expect, it } from 'vitest';
import { SHARPNESS, Sharpness, sharpestOf } from './sharpness';

const PHONE = 412 * 915;

/** A device that needs `fixed` ms a picture and `pixels` ms more at a ratio of 1, on a 60 Hz screen. */
function play(device: { fixed: number; pixels: number }, screen: number, seconds: number) {
  const s = new Sharpness({ screen, points: PHONE, grade: 'fair' });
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
    expect(play({ fixed: 45, pixels: 0.5 }, 2.75, 60).ratio).toBe(new Sharpness({ screen: 2.75, points: PHONE, grade: 'fair' }).ratio);
  });

  it('never draws finer than a plain screen, nor softer than the page', () => {
    expect(play({ fixed: 2, pixels: 1 }, 1, 30)).toMatchObject({ ratio: 1, changes: 0 });
    expect(play({ fixed: 10, pixels: 60 }, 3, 60).ratio).toBeLessThan(1.15);
    expect(sharpestOf(Number.NaN)).toBe(1);
    expect(new Sharpness({ screen: 3, points: PHONE, grade: 'strong' })).toMatchObject({ ratio: 2, sharpest: true });
    expect(new Sharpness({ screen: 3, points: PHONE, grade: 'weak' }).ratio).toBe(1.25);
  });

  it('starts where the device settled the last time, within what this screen allows', () => {
    expect(new Sharpness({ screen: 3, points: PHONE, grade: 'weak', last: 1.7 }).ratio).toBe(1.7);
    expect(new Sharpness({ screen: 1, points: PHONE, grade: 'strong', last: 1.7 }).ratio).toBe(1);
  });

  it('goes under the page only on a screen so large that the picture stays fine', () => {
    const slow = (points: number) => {
      const s = new Sharpness({ screen: 1, points, grade: 'weak' });
      for (let t = 0; t < 60_000; t += 5 + (points / 1e6) * 30 * s.ratio ** 2) s.frame(t);
      return s.ratio;
    };
    expect(slow(1280 * 720)).toBe(1);
    const wide = slow(2560 * 1440);
    expect(wide).toBeLessThan(0.75);
    expect(wide ** 2 * 2560 * 1440).toBeGreaterThan(1.2e6);
  });

  it('helps a device in great trouble too: three pictures a second, some of them half a second long', () => {
    const s = new Sharpness({ screen: 3, points: PHONE, grade: 'weak', last: 2 });
    const work = (n: number): number => (n % 3 === 0 ? 1.6 : 1) * (60 + 75 * s.ratio ** 2);
    for (let [t, n] = [0, 0]; t < 60_000; n += 1) s.frame((t += work(n)));
    expect(s.ratio).toBeLessThan(1.15);
  });

  it('asks again when the view changes: from above the shapes cost, on foot the pixels', () => {
    const s = new Sharpness({ screen: 2, points: PHONE, grade: 'strong' });
    let t = 0;
    for (; t < 20_000; ) s.frame((t += 60 + 0.5 * s.ratio ** 2));
    expect(s.ratio).toBe(2);
    s.again();
    for (const end = t + 8_000; t < end; ) s.frame((t += 20 + 12 * s.ratio ** 2));
    expect(s.ratio).toBeLessThan(1.3);
  });

  it('does not blur a smooth world for one picture that was late', () => {
    const s = new Sharpness({ screen: 2, points: PHONE, grade: 'strong' });
    for (let [t, n] = [0, 0]; t < 60_000; n += 1) s.frame((t += n % 60 === 59 ? 1200 : 16.67));
    expect(s.ratio).toBe(2);
  });

  it('does not judge a device by a page that was hidden', () => {
    const s = new Sharpness({ screen: 3, points: PHONE, grade: 'fair' });
    for (let t = 0; t < 60_000; t += 2000) expect(s.frame(t)).toBeNull();
  });
});
