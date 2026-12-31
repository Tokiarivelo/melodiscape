import { describe, expect, it, vi } from 'vitest';
import { BUTTON } from '@/engine/duel/buttons';
import { directions } from '../components/DuelTouch';
import { Hands, padButtons } from './hands';

const { left, right, up, down, light, heavy, power, guard, punch, kick } = BUTTON;
const pad = (pressed: readonly number[], axes: readonly number[] = [0, 0]) => ({ axes, buttons: Array.from({ length: 17 }, (_, i) => ({ pressed: pressed.includes(i), touched: false, value: 0 })) });
const key = (type: string, code: string, more = {}): KeyboardEvent => new KeyboardEvent(type, { code, cancelable: true, ...more });

describe('the hands of the players', () => {
  it('two share a keyboard, one has all of it', () => {
    const [two, one] = [new Hands(true, () => {}, () => []), new Hands(false, () => {}, () => [])];
    const off = [two.listen(window), one.listen(window)];
    for (const code of ['KeyD', 'KeyF', 'ArrowLeft', 'Numpad0']) window.dispatchEvent(key('keydown', code));
    expect([two.read(0), two.read(1)]).toEqual([right | light, left | guard]);
    expect(one.read(0)).toBe(right | light | left | guard);
    window.dispatchEvent(key('keyup', 'KeyD'));
    expect(two.read(0)).toBe(light);
    window.dispatchEvent(new Event('blur'));
    expect(two.read(1)).toBe(0);
    off.forEach((stop) => stop());
    window.dispatchEvent(key('keydown', 'KeyD'));
    expect(two.read(0)).toBe(0);
  });
  it('leaves the shortcuts of the browser alone, and pauses with Escape', () => {
    const pause = vi.fn();
    const hands = new Hands(false, pause, () => []);
    const stop = hands.listen(window);
    const shortcut = key('keydown', 'KeyF', { ctrlKey: true });
    window.dispatchEvent(shortcut);
    expect([hands.read(0), shortcut.defaultPrevented]).toEqual([0, false]);
    window.dispatchEvent(key('keydown', 'Escape'));
    window.dispatchEvent(key('keydown', 'Escape', { repeat: true }));
    expect(pause).toHaveBeenCalledTimes(1);
    stop();
  });
  it('reads a gamepad: cross, stick, blows, and its pause once a press', () => {
    expect(padButtons(pad([14, 2, 3]))).toBe(left | light | heavy);
    expect(padButtons(pad([4], [0.9, -0.8]))).toBe(right | up | power | heavy);
    const pause = vi.fn();
    const pads = [pad([9])];
    const hands = new Hands(true, pause, () => pads);
    hands.read(0);
    hands.read(0);
    expect(pause).toHaveBeenCalledTimes(1);
    pads[0] = pad([1]);
    expect([hands.read(0), hands.read(1)]).toEqual([power, 0]);
  });
  it('has a punch and a kick for each hand, on every device', () => {
    const [two, one] = [new Hands(true, () => {}, () => []), new Hands(true, () => {}, () => [pad([6, 7])])];
    const stop = two.listen(window);
    for (const code of ['KeyR', 'KeyV', 'KeyU', 'KeyM']) window.dispatchEvent(key('keydown', code));
    expect([two.read(0), two.read(1)]).toEqual([punch | kick, punch | kick]);
    expect(one.read(0) | one.read(1)).toBe(punch | kick);
    stop();
  });
  it('hears a touch that is over before anybody looked, once', () => {
    const hands = new Hands(true, () => {}, () => []);
    const stop = hands.listen(window);
    hands.finger(1, punch);
    hands.finger(1, null);
    for (const type of ['keydown', 'keyup']) window.dispatchEvent(key(type, 'KeyM'));
    expect([hands.read(0), hands.read(1), hands.read(0), hands.read(1)]).toEqual([punch, kick, 0, 0]);
    stop();
  });
  it('holds several fingers at once', () => {
    const hands = new Hands(false, () => {}, () => []);
    hands.finger(1, right);
    hands.finger(2, heavy);
    expect(hands.read(0)).toBe(right | heavy);
    hands.finger(1, null);
    expect(hands.read(0)).toBe(heavy);
    hands.letGo();
    expect(hands.read(0)).toBe(0);
  });
  it('the cross has eight directions and a quiet middle', () => {
    expect(directions(0.05, 0.1)).toBe(0);
    expect([directions(1, 0), directions(-1, 0.1), directions(0, -1), directions(0.1, 1)]).toEqual([right, left, up, down]);
    expect([directions(0.7, 0.7), directions(-0.7, -0.7)]).toEqual([right | down, left | up]);
  });
});
