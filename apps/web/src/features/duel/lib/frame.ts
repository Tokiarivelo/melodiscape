import type { Edges } from '@/xr/fight/fight-stage';

export type Screen = 'menu' | 'fight' | 'watch' | 'ended';
/** What the controls take of the page, so that no fighter ever stands behind them. */
export function frameOf(screen: Screen, touch: boolean, width: number, height: number): Edges {
  const upright = height > width;
  if (screen === 'menu') return upright || width < 900 ? { top: 56, right: 0, bottom: upright ? Math.round(0.56 * height) : 0, left: upright ? 0 : Math.min(380, Math.round(0.48 * width)) } : { top: 40, right: 0, bottom: 0, left: 420 };
  if (screen === 'ended') return { top: 56, right: 0, bottom: 140, left: 0 };
  if (screen === 'watch') return { top: 72, right: 0, bottom: 0, left: 0 };
  if (!touch) return { top: 72, right: 0, bottom: 0, left: 0 };
  return upright ? { top: 104, right: 0, bottom: 236, left: 0 } : { top: 40, right: 128, bottom: 0, left: 128 };
}
