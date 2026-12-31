'use client';

import { useEffect } from 'react';
import type { FightStage } from '@/xr/fight/fight-stage';
import type { Bout } from '../lib/bout';
import { steady } from '../lib/steady';
import { useChoices } from '../store/choices.store';

/** Puts a bout on the stage, under the hands and in the ears. `calm`: the picture does not shake, nothing flashes, the camera stays where it is. */
export function useFighting(stage: FightStage, bout: Bout, calm: boolean): void {
  const { arena, hands } = bout;
  const { muted } = useChoices();
  useEffect(() => {
    stage.run(() => (calm ? steady(arena.now()) : arena.now()));
  }, [stage, arena, calm]);
  useEffect(() => hands.listen(window), [hands]);
  useEffect(() => bout.mute(muted), [bout, muted]);
}
