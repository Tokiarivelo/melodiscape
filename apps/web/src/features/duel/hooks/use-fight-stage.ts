'use client';

import { useEffect, useRef, useState, type RefObject } from 'react';
import { rehearsalAt, rehearse, type Rehearsal } from '@/engine/duel/rehearsal';
import type { DuelState, Pair } from '@/engine/duel/types';
import type { DeviceGrade } from '@/xr/device-grade';
import type { FightStage } from '@/xr/fight/fight-stage';
import type { DuelFighter } from '../lib/fighters';
import { Stopwatch } from '../lib/stopwatch';

interface Wanted {
  readonly fighters: Pair<DuelFighter> | null;
  readonly place: string | null;
  readonly playing: boolean;
  /** Where the rehearsal begins, in seconds. */
  readonly start: number;
  /** Reduced motion: a blow does not shake the picture. */
  readonly calm: boolean;
  readonly grade: DeviceGrade | null;
}

export interface FightStageState {
  readonly status: 'loading' | 'ready' | 'failed';
  retry(): void;
}

const STEADY = { x: 0, y: 0 } as const;

/** Mounts the stage (`xr/fight/fight-stage`, browser only) in `box`, loads the two fighters and plays their rehearsal. Three.js stays in `xr/`. */
export function useFightStage(box: RefObject<HTMLElement | null>, { fighters, place, playing, start, calm, grade }: Wanted): FightStageState {
  const [stage, setStage] = useState<FightStage | null>(null);
  const [round, setRound] = useState(0);
  const [loaded, setLoaded] = useState<{ key: string; play: Rehearsal | null } | null>(null);
  const watch = useRef<Stopwatch | null>(null);
  const key = fighters ? `${fighters.map((f) => f.url).join('|')}|${place ?? ''}|${round}` : '';
  const play = loaded?.key === key ? loaded.play : null;

  useEffect(() => {
    const container = box.current;
    if (!container) return;
    let made: FightStage | null = null;
    let gone = false;
    void import('@/xr/fight/fight-stage').then(({ createFightStage }) => {
      if (gone) return;
      made = createFightStage(container, { grade });
      setStage(made);
    });
    return () => {
      gone = true;
      made?.dispose();
      setStage(null);
      setLoaded(null);
    };
  }, [box, grade]);

  useEffect(() => {
    if (!stage || !fighters) return;
    let stale = false;
    void stage
      .load([fighters[0], fighters[1]], place)
      .catch(() => null)
      .then((facts) => {
        if (stale) return;
        watch.current = new Stopwatch(start);
        setLoaded({ key, play: facts && rehearse(facts) });
      });
    return () => {
      stale = true;
    };
    // `key` stands for the fighters, the place and the try.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage, key, start]);

  useEffect(() => {
    const clock = watch.current;
    if (!stage || !play || !clock) return;
    const now = (): DuelState => {
      const state = rehearsalAt(play, clock.now());
      return calm ? { ...state, shake: STEADY } : state;
    };
    if (playing) {
      clock.start();
      stage.run(now);
    } else stage.still(now());
    return () => clock.stop();
  }, [stage, play, playing, calm]);

  return { status: loaded?.key !== key ? 'loading' : loaded.play ? 'ready' : 'failed', retry: () => setRound((r) => r + 1) };
}
