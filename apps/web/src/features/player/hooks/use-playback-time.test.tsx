import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { AudioClock } from '../interfaces/audio.interfaces';
import { usePlaybackTime } from './use-playback-time';

describe('usePlaybackTime', () => {
  let picture: FrameRequestCallback = () => {};
  beforeEach(() => {
    vi.stubGlobal('requestAnimationFrame', (cb: FrameRequestCallback) => ((picture = cb), 1));
    vi.stubGlobal('cancelAnimationFrame', () => {});
  });
  afterEach(() => vi.unstubAllGlobals());

  const setup = () => {
    const song = { now: 0, playing: true };
    const clock = { now: () => song.now, isPlaying: () => song.playing } as unknown as AudioClock;
    let renders = 0;
    const { result } = renderHook(() => ((renders += 1), usePlaybackTime(clock)));
    const at = (now: number, playing = true): number => {
      Object.assign(song, { now, playing });
      act(() => picture(0));
      return result.current;
    };
    return { at, renders: () => renders };
  };

  it('renders 20 times a second while the song plays, whatever the screen', () => {
    const { at, renders } = setup();
    for (let i = 1; i <= 120; i += 1) at(i / 120);
    expect(renders()).toBeGreaterThanOrEqual(18);
    expect(renders()).toBeLessThanOrEqual(22);
  });

  it('is never more than a step behind, and exact when the song stops or jumps', () => {
    const { at } = setup();
    at(10);
    expect(at(10.03)).toBe(10);
    expect(at(10.06)).toBe(10.06);
    expect(at(10.07, false)).toBe(10.07); // paused: the exact place
    expect(at(3, false)).toBe(3); // moved while paused
    expect(at(42)).toBe(42);
  });
});
