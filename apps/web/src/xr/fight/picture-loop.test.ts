import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { PictureLoop } from './picture-loop';

let asked: Map<number, FrameRequestCallback>;
beforeEach(() => {
  asked = new Map();
  let id = 0;
  vi.stubGlobal('requestAnimationFrame', (draw: FrameRequestCallback) => (asked.set(++id, draw), id));
  vi.stubGlobal('cancelAnimationFrame', (gone: number) => void asked.delete(gone));
});
afterEach(() => vi.unstubAllGlobals());
const pictures = (n: number): void => {
  for (let i = 0; i < n; i++) {
    const all = [...asked.values()];
    asked.clear();
    all.forEach((draw) => draw(i));
  }
};

it('starts again after it was stopped between two pictures', () => {
  const draw = vi.fn(() => true);
  const loop = new PictureLoop(draw);
  loop.start();
  loop.start();
  pictures(3);
  expect(draw).toHaveBeenCalledTimes(3);
  loop.stop();
  pictures(3);
  expect(draw).toHaveBeenCalledTimes(3);
  // New fighters were loaded: the picture that was taken back must not keep the loop from going on.
  loop.start();
  pictures(2);
  expect(draw).toHaveBeenCalledTimes(5);
});

it('stops by itself when nothing is left to draw, and can start again', () => {
  let more = false;
  const loop = new PictureLoop(() => more);
  loop.start();
  pictures(1);
  expect(asked.size).toBe(0);
  more = true;
  loop.start();
  pictures(1);
  expect(asked.size).toBe(1);
});
