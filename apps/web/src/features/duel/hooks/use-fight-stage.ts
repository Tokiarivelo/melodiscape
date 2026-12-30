'use client';

import { useEffect, useState, type RefObject } from 'react';
import type { FighterFacts, Pair } from '@/engine/duel/types';
import type { DeviceGrade } from '@/xr/device-grade';
import type { FightStage } from '@/xr/fight/fight-stage';
import type { DuelFighter } from '../lib/fighters';

interface Wanted {
  readonly fighters: Pair<DuelFighter> | null;
  readonly place: string | null;
  readonly grade: DeviceGrade | null;
}

export interface FightStageState {
  readonly status: 'loading' | 'ready' | 'failed';
  readonly stage: FightStage | null;
  /** What the files of the two on the stage say of their moves, once they are there. */
  readonly facts: Pair<FighterFacts> | null;
  retry(): void;
}

/** Mounts the stage (`xr/fight/fight-stage`, browser only) in `box` and loads the two fighters and their place. Three.js stays in `xr/`. */
export function useFightStage(box: RefObject<HTMLElement | null>, { fighters, place, grade }: Wanted): FightStageState {
  const [stage, setStage] = useState<FightStage | null>(null);
  const [round, setRound] = useState(0);
  const [loaded, setLoaded] = useState<{ key: string; facts: Pair<FighterFacts> | null } | null>(null);
  const key = fighters ? `${fighters.map((f) => `${f.url}+${f.moves}`).join('|')}|${place ?? ''}|${round}` : '';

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
        if (!stale) setLoaded({ key, facts });
      });
    return () => {
      stale = true;
    };
    // `key` stands for the fighters, the place and the try.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage, key]);

  const facts = loaded?.key === key ? loaded.facts : null;
  return { status: loaded?.key !== key ? 'loading' : facts ? 'ready' : 'failed', stage, facts, retry: () => setRound((r) => r + 1) };
}
