'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import type { FighterFacts, Pair } from '@/engine/duel/types';
import type { Bout } from '../lib/bout';
import { roomBout, startOf, type Prepared } from '../lib/net/room-bout';
import type { Room, RoomSeen } from '../lib/net/room';
import { songOf } from '../lib/song';
import { useChoices } from '../store/choices.store';

export interface RoomBoutState {
  readonly bout: Bout | null;
  /** The song is on its way. */
  readonly loading: boolean;
  readonly menu: boolean;
  setMenu(on: boolean): void;
  /** Loads the song, then says that we are ready. Called by a press: the browser then lets the fight be heard. */
  ready(options?: { entrances?: boolean }): Promise<void>;
}

/** Makes our side of each match the room starts, with its sound. Nothing here can stop the fight: the other one is playing. */
export function useRoomBout(room: Room | null, seen: RoomSeen | null, facts: Pair<FighterFacts> | null): RoomBoutState {
  const [bout, setBout] = useState<Bout | null>(null);
  const [loading, setLoading] = useState(false);
  const [menu, setMenu] = useState(false);
  const audio = useRef<AudioContext | null>(null);
  const song = useRef<{ music: string; buffer: AudioBuffer | null } | null>(null);
  const prepared = useRef<Prepared | null>(null);
  const live = useRef<Bout | null>(null);
  const start = seen?.start ?? null;
  const verdict = seen?.verdict ?? null;
  const music = seen?.deal?.music ?? null;

  const ready = useCallback<RoomBoutState['ready']>(
    async ({ entrances = true } = {}) => {
      if (!room || !facts || !music) return;
      if (!audio.current && typeof AudioContext !== 'undefined') audio.current = new AudioContext();
      const heard = audio.current?.resume().catch(() => undefined);
      if (song.current?.music !== music) {
        setLoading(true);
        song.current = { music, buffer: await songOf(music) };
        setLoading(false);
      }
      await heard;
      prepared.current = { facts, song: song.current.buffer };
      room.ready(startOf(prepared.current, entrances));
    },
    [room, facts, music],
  );

  useEffect(() => {
    if (!room || !start || !prepared.current || room.seen().verdict === 'versions') return;
    const made = roomBout({
      ...prepared.current,
      room,
      start,
      audio: audio.current?.state === 'running' ? audio.current : null,
      muted: useChoices.getState().muted,
      onMenu: () => setMenu((on) => !on),
    });
    live.current = made;
    setBout(made);
    setMenu(false);
    return () => {
      live.current = null;
      room.play(null);
      made.dispose();
      setBout(null);
    };
  }, [room, start]);
  // Stopped before its end: the picture stays where it was.
  useEffect(() => {
    if (live.current && verdict) live.current.arena.paused = true;
  }, [verdict]);
  useEffect(
    () => () => {
      void audio.current?.close();
      audio.current = null;
    },
    [],
  );
  return { bout, loading, menu, setMenu, ready };
}
