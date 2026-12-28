import { renderHook } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { pageLoadSalt, usePlaySeed } from './use-play-seed';

describe('usePlaySeed', () => {
  it('shows the world of the first run before Play, then gives each run its own', () => {
    const { result, rerender } = renderHook(({ run }) => usePlaySeed(run, 1234, () => 99), { initialProps: { run: 0 } });
    const first = result.current;
    rerender({ run: 1 });
    expect(result.current).toBe(first); // nothing is built again at the first Play
    rerender({ run: 2 });
    const second = result.current;
    expect(second).not.toBe(first);
    rerender({ run: 1 });
    expect(result.current).toBe(first); // a run keeps its seed (pause / resume, re-render)
  });

  it('differs between page loads (salt) and between songs', () => {
    const a = renderHook(() => usePlaySeed(1, 1234, () => 1)).result.current;
    const b = renderHook(() => usePlaySeed(1, 1234, () => 2)).result.current;
    const c = renderHook(() => usePlaySeed(1, 4321, () => 1)).result.current;
    expect(new Set([a, b, c]).size).toBe(3);
  });

  it('keeps the seed of a run when the play page mounts again (shared player: library and back)', () => {
    const before = renderHook(() => usePlaySeed(3, 1234));
    const seed = before.result.current;
    before.unmount(); // leave the play page; the song goes on in the mini player
    const after = renderHook(() => usePlaySeed(3, 1234)); // come back during the same run
    expect(after.result.current).toBe(seed);
    expect(pageLoadSalt()).toBe(pageLoadSalt()); // drawn once per page load
  });
});
