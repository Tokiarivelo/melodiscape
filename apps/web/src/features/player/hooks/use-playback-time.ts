'use client';

import { useEffect, useState } from 'react';
import type { AudioClock } from '../interfaces/audio.interfaces';

/**
 * While the song plays, the bar and the clock face move by less than a pixel in this time (seconds): drawing them at every
 * picture took a tenth of the page's script time next to a 3D world, for nothing to see.
 */
export const UI_STEP_SEC = 0.05;

/** Song time for the 2D UI (slider, label), read from the audio clock: 20 times a second while it plays, exact as soon as it stops or jumps. */
export function usePlaybackTime(clock: AudioClock): number {
  const [time, setTime] = useState(0);
  useEffect(() => {
    let frame = 0;
    let shown = Number.NaN;
    const tick = () => {
      frame = requestAnimationFrame(tick);
      const now = clock.now();
      if (now === shown || (clock.isPlaying() && Math.abs(now - shown) < UI_STEP_SEC)) return;
      shown = now;
      setTime(now);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [clock]);
  return time;
}
