'use client';

import { useEffect, useState, useSyncExternalStore, type PointerEvent, type ReactNode } from 'react';
import { BUTTON } from '@/engine/duel/buttons';
import { useT } from '@/i18n';
import type { Arena } from '../lib/arena';
import type { Hands } from '../lib/hands';

const { left, right, up, down, light, heavy, power, guard, throw: grab, punch, kick } = BUTTON;
/** Share of the cross round its middle that asks for nothing. */
const DEAD = 0.22;
/** tan(22.5°): eight directions of the same width. */
const DIAGONAL = 0.414;

/** Directions under a thumb, from the middle of the cross (-1 to 1, down is more). */
export function directions(x: number, y: number): number {
  if (Math.hypot(x, y) < DEAD) return 0;
  const across = Math.abs(x) > DIAGONAL * Math.abs(y) ? (x < 0 ? left : right) : 0;
  const along = Math.abs(y) > DIAGONAL * Math.abs(x) ? (y < 0 ? up : down) : 0;
  return across | along;
}

/** The controls under the thumbs: a cross on the left, blows on the right. Each finger holds its own, several at once. */
export function DuelTouch({ hands, arena, side = 0 }: { hands: Hands; arena: Arena; side?: 0 | 1 }) {
  const t = useT('duel');
  const [pressed, setDown] = useState(0);
  const { sides } = useSyncExternalStore(arena.subscribe, arena.hud, arena.hud);
  const write = (finger: number, bits: number | null): void => setDown(hands.finger(finger, bits));
  useEffect(() => () => hands.letGo(), [hands]);
  const cross = (e: PointerEvent<HTMLElement>): void => {
    const box = e.currentTarget.getBoundingClientRect();
    write(e.pointerId, directions(((e.clientX - box.left) / box.width) * 2 - 1, ((e.clientY - box.top) / box.height) * 2 - 1));
  };
  const take = (e: PointerEvent<HTMLElement>): void => {
    e.preventDefault();
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const letGo = (e: PointerEvent<HTMLElement>): void => write(e.pointerId, null);
  const blow = (bits: number, label: string, look = ''): ReactNode => (
    <button
      aria-label={label}
      className={`flex h-14 w-14 touch-none select-none items-center justify-center rounded-full border border-white/40 text-[0.7rem] font-semibold ${(pressed & bits) === bits ? 'bg-[var(--mw-primary)] text-[var(--mw-on-primary)]' : `bg-black/45 ${look}`}`}
      onContextMenu={(e) => e.preventDefault()}
      onPointerCancel={letGo}
      onPointerDown={(e) => {
        take(e);
        write(e.pointerId, bits);
      }}
      onPointerUp={letGo}
      type="button"
    >
      {label}
    </button>
  );
  const me = sides[side];
  return (
    <div className="pointer-events-none absolute inset-x-0 bottom-0 flex items-end justify-between px-[max(0.75rem,env(safe-area-inset-left))] pb-[max(1rem,env(safe-area-inset-bottom))]" data-testid="duel-touch">
      <div
        aria-label={t('cross')}
        className="pointer-events-auto relative h-32 w-32 touch-none select-none rounded-full border border-white/40 bg-black/35"
        onContextMenu={(e) => e.preventDefault()}
        onPointerCancel={letGo}
        onPointerDown={(e) => {
          take(e);
          cross(e);
        }}
        onPointerMove={(e) => e.currentTarget.hasPointerCapture?.(e.pointerId) && cross(e)}
        onPointerUp={letGo}
        role="application"
      >
        {([['left-1 top-1/2 -translate-y-1/2 rotate-180', left], ['right-1 top-1/2 -translate-y-1/2', right], ['left-1/2 top-1 -translate-x-1/2 -rotate-90', up], ['bottom-1 left-1/2 -translate-x-1/2 rotate-90', down]] as const).map(([place, bit]) => (
          <span aria-hidden className={`absolute flex h-9 w-9 items-center justify-center ${place}`} key={bit}>
            <span className={`h-0 w-0 border-y-8 border-l-[12px] border-y-transparent ${pressed & bit ? 'border-l-[var(--mw-primary-text)]' : 'border-l-white/80'}`} />
          </span>
        ))}
      </div>
      <div className="pointer-events-auto grid grid-cols-3 gap-2 landscape:grid-cols-4">
        {me.power >= 300 ? blow(power | heavy, t('button.ultimate'), 'text-[var(--mw-primary-text)]') : <span />}
        {blow(power, t('button.power'), me.power >= 100 ? '' : 'opacity-60')}
        {me.canAwake ? blow(guard | power, t('button.awake'), 'text-[var(--mw-accent)]') : blow(grab, t('button.throw'))}
        {blow(guard, t('button.guard'))}
        {blow(punch, t('button.punch'))}
        {blow(kick, t('button.kick'))}
        <span className="landscape:hidden" />
        {blow(light, t('button.light'))}
        {blow(heavy, t('button.heavy'))}
      </div>
    </div>
  );
}
