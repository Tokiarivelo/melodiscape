'use client';

import { useEffect, type RefObject } from 'react';
import type { FightStage } from '@/xr/fight/fight-stage';
import { frameOf, type Screen } from '../lib/frame';

/** Keeps both fighters in what the controls leave of the page. */
export function useFrame(stage: FightStage | null, box: RefObject<HTMLElement | null>, screen: Screen, touch: boolean): void {
  useEffect(() => {
    const container = box.current;
    if (!stage || !container) return;
    const fit = (): void => stage.reserve(frameOf(screen, touch, container.clientWidth, container.clientHeight));
    fit();
    window.addEventListener('resize', fit);
    return () => window.removeEventListener('resize', fit);
  }, [stage, box, screen, touch]);
}
