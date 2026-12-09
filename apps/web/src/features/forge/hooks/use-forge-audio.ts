'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { AudioPlayer, loadDemoBuffer, type AudioClock } from '@/features/player';

export interface ForgeAudio {
  readonly ready: boolean;
  readonly playing: boolean;
  readonly duration: number;
  /** The audio clock: the only time source of the forge stage (requirement 1.5). */
  readonly clock: AudioClock | null;
  toggle(): void;
  seek(sec: number): void;
}

/** The demo song on a Web Audio clock (phase 1 of spec 18 plays the demo song only). */
export function useForgeAudio(): ForgeAudio {
  const ctxRef = useRef<AudioContext | null>(null);
  const [player, setPlayer] = useState<AudioPlayer | null>(null);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let made: AudioPlayer | null = null;
    const ctx = new AudioContext();
    ctxRef.current = ctx;
    loadDemoBuffer()
      .then((buffer) => {
        if (cancelled) return;
        made = new AudioPlayer(ctx, buffer);
        setPlayer(made);
      })
      .catch((error: unknown) => console.error('[forge] could not prepare the song', error));
    return () => {
      cancelled = true;
      made?.stop();
      void ctx.close();
    };
  }, []);

  // The song ends on its own: follow the clock, not a timer.
  useEffect(() => {
    if (!player || !playing) return;
    let frame = requestAnimationFrame(function check() {
      if (!player.isPlaying()) setPlaying(false);
      else frame = requestAnimationFrame(check);
    });
    return () => cancelAnimationFrame(frame);
  }, [player, playing]);

  const toggle = useCallback(() => {
    if (!player) return;
    if (player.isPlaying()) {
      player.pause();
      setPlaying(false);
    } else {
      void ctxRef.current?.resume();
      player.play();
      setPlaying(true);
    }
  }, [player]);

  const seek = useCallback((sec: number) => player?.seek(Math.max(0, Math.min(sec, player.duration()))), [player]);

  return { ready: player !== null, playing, duration: player?.duration() ?? 0, clock: player, toggle, seek };
}
