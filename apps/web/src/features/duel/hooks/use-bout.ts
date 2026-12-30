'use client';

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import type { Kept } from '@/engine/duel/replay';
import type { FighterFacts, Pair } from '@/engine/duel/types';
import { loadDemoBuffer, loadProjectAudio } from '@/features/player';
import { Bout } from '../lib/bout';
import { useChoices } from '../store/choices.store';

export interface BoutState {
  readonly bout: Bout | null;
  /** The song is being loaded. */
  readonly starting: boolean;
  readonly paused: boolean;
  /** Looked at, not played: seen again, or two computers. */
  readonly watched: boolean;
  /** The winner is known and shown. */
  readonly ended: boolean;
  /** A new fight, or one that was kept, with the same choices. Called by a press: the browser then lets it be heard. */
  start(facts: Pair<FighterFacts>, options?: { again?: Kept; entrances?: boolean; touch?: boolean }): Promise<void>;
  pause(on: boolean): void;
  leave(): void;
}

const songOf = (music: string): Promise<AudioBuffer | null> => (music === 'none' ? Promise.resolve(null) : music === 'demo' ? loadDemoBuffer() : loadProjectAudio(music));

const NOTHING = (): (() => void) => () => undefined;
/** The fight on the stage, its sound and its pause. A song that cannot be loaded is a fight without a song. */
export function useBout(): BoutState {
  const [bout, setBout] = useState<Bout | null>(null);
  const [watched, setWatched] = useState(false);
  const [starting, setStarting] = useState(false);
  const [paused, setPaused] = useState(false);
  const live = useRef<Bout | null>(null);
  const audio = useRef<AudioContext | null>(null);
  const song = useRef<{ music: string; buffer: AudioBuffer | null } | null>(null);
  const asked = useRef(0);

  const put = useCallback((next: Bout | null) => {
    live.current?.dispose();
    live.current = next;
    setBout(next);
    setPaused(false);
  }, []);
  const pause = useCallback((on: boolean) => {
    const now = live.current;
    if (!now || (on && now.arena.hud().ended)) return;
    now.arena.paused = on;
    setPaused(on);
    void (on ? audio.current?.suspend() : audio.current?.resume());
  }, []);

  const start = useCallback<BoutState['start']>(
    async (facts, { again, entrances, touch = false } = {}) => {
      const mine = ++asked.current;
      const { mode, level, music, muted } = useChoices.getState();
      if (!audio.current && typeof AudioContext !== 'undefined') audio.current = new AudioContext();
      const heard = audio.current?.resume().catch(() => undefined);
      if (song.current?.music !== music) {
        setStarting(true);
        const buffer = await songOf(music).catch(() => null);
        if (mine !== asked.current) return;
        song.current = { music, buffer };
        setStarting(false);
      }
      await heard;
      if (mine !== asked.current) return;
      const next = new Bout({
        facts,
        // Two cannot share one screen under their thumbs.
        mode: touch && mode === 'two' ? 'computer' : mode,
        level,
        dummy: () => useChoices.getState().dummy,
        song: song.current.buffer,
        // A browser that refuses the sound still has a fight, on the clock of the page.
        audio: audio.current?.state === 'running' ? audio.current : null,
        muted,
        again,
        entrances,
        onPause: () => pause(!live.current?.arena.paused),
      });
      setWatched(Boolean(again) || mode === 'watch');
      put(next);
    },
    [pause, put],
  );
  const leave = useCallback(() => {
    asked.current++;
    setStarting(false);
    put(null);
    void audio.current?.suspend();
  }, [put]);

  useEffect(
    () => () => {
      asked.current++;
      live.current?.dispose();
      live.current = null;
      void audio.current?.close();
      audio.current = null;
    },
    [],
  );
  const arena = bout?.arena;
  const ended = useSyncExternalStore(arena?.subscribe ?? NOTHING, () => arena?.hud().ended ?? false, () => false);
  return { bout, starting, paused, watched, ended, start, pause, leave };
}
