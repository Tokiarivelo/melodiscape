'use client';

import { useEffect, useRef } from 'react';
import { rehearsalAt, rehearse } from '@/engine/duel/rehearsal';
import type { DuelState, FighterFacts, Pair } from '@/engine/duel/types';
import type { FightStage } from '@/xr/fight/fight-stage';
import { Stopwatch } from '../lib/stopwatch';

interface Wanted {
  /** Off while a match is played. */
  readonly on: boolean;
  readonly playing: boolean;
  /** Where it begins, in seconds. */
  readonly start: number;
  /** Reduced motion: a blow does not shake the picture. */
  readonly calm: boolean;
}
const STEADY = { x: 0, y: 0 } as const;

/** Behind the menu the two show all their blows, for ever. */
export function useRehearsal(stage: FightStage | null, facts: Pair<FighterFacts> | null, { on, playing, start, calm }: Wanted): void {
  const watch = useRef<{ facts: unknown; clock: Stopwatch } | null>(null);
  useEffect(() => {
    if (!stage || !facts || !on) return;
    if (watch.current?.facts !== facts) watch.current = { facts, clock: new Stopwatch(start) };
    const { clock } = watch.current;
    const play = rehearse(facts);
    const now = (): DuelState => {
      const state = rehearsalAt(play, clock.now());
      return calm ? { ...state, shake: STEADY } : state;
    };
    if (playing) {
      clock.start();
      stage.run(now);
    } else stage.still(now());
    return () => clock.stop();
  }, [stage, facts, on, playing, start, calm]);
}
