import type { Edges } from '@/xr/fight/fight-stage';

/** `lesson`: a fight with what is learnt written above it. */
export type Screen = 'menu' | 'fight' | 'lesson' | 'watch' | 'ended';
/** What the controls take of the page, so that no fighter ever stands behind them. */
export function frameOf(screen: Screen, touch: boolean, width: number, height: number): Edges {
  const upright = height > width;
  if (screen === 'menu') return upright || width < 900 ? { top: 56, right: 0, bottom: upright ? Math.round(0.56 * height) : 0, left: upright ? 0 : Math.min(430, Math.round(0.48 * width)) } : { top: 40, right: 0, bottom: 0, left: 450 };
  if (screen === 'ended') return { top: 56, right: 0, bottom: 140, left: 0 };
  if (screen === 'watch') return { top: 72, right: 0, bottom: 0, left: 0 };
  const lesson = screen === 'lesson';
  if (!touch) return { top: lesson ? 200 : 72, right: 0, bottom: 0, left: 0 };
  return upright ? { top: lesson ? 250 : 104, right: 0, bottom: 236, left: 0 } : { top: lesson ? 128 : 40, right: 170, bottom: 0, left: 128 };
}
