'use client';

import { useSyncExternalStore } from 'react';
import type { SideHud } from '@/engine/duel/hud';
import type { Pair } from '@/engine/duel/types';
import { useT } from '@/i18n';
import type { Arena } from '../lib/arena';

interface DuelHudProps {
  readonly arena: Arena;
  readonly names: Pair<string>;
  /** Training has no end: no time is shown. */
  readonly timed: boolean;
}

const time = (seconds: number): string => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
const BARS = [0, 1, 2] as const;

/** Gauges and time, at the top. Nothing here is blurred nor moves by itself but the part of the health just lost: a phone has a fight to draw. */
export function DuelHud({ arena, names, timed }: DuelHudProps) {
  const t = useT('duel');
  const hud = useSyncExternalStore(arena.subscribe, arena.hud, arena.hud);
  return (
    <div className="pointer-events-none absolute inset-x-0 top-0 mx-auto grid max-w-5xl grid-cols-[1fr_auto_1fr] gap-2 px-[max(0.75rem,env(safe-area-inset-left))] pt-[max(0.5rem,env(safe-area-inset-top))]" data-testid="duel-hud">
      <Side hud={hud.sides[0]} name={names[0]} />
      <p className="min-w-14 text-center font-mono text-xl font-semibold tabular-nums [text-shadow:0_1px_4px_black]" aria-hidden={!timed}>
        {timed ? time(hud.seconds) : t('endless')}
      </p>
      <Side hud={hud.sides[1]} name={names[1]} right />
    </div>
  );
}

function Side({ hud, name, right = false }: { hud: SideHud; name: string; right?: boolean }) {
  const t = useT('duel');
  const from = right ? 'origin-left' : 'origin-right';
  const low = hud.health <= 30;
  return (
    <section aria-label={name} className={`flex min-w-0 flex-col gap-1 [text-shadow:0_1px_4px_black] ${right ? 'items-end text-right' : ''}`}>
      <div aria-label={t('health')} aria-valuemax={100} aria-valuemin={0} aria-valuenow={hud.health} className="relative h-3 w-full overflow-hidden rounded-[var(--mw-r-sm)] border border-black/60 bg-black/60 sm:h-4" role="meter">
        <div className={`absolute inset-0 ${from} bg-[var(--mw-danger)] transition-transform delay-300 duration-500 motion-reduce:transition-none`} style={{ transform: `scaleX(${hud.health / 100})` }} />
        <div className={`absolute inset-0 ${from} ${low ? 'bg-[var(--mw-accent)]' : 'bg-[var(--mw-secondary)]'}`} style={{ transform: `scaleX(${hud.health / 100})` }} />
      </div>
      <div className={`flex w-full items-center gap-2 ${right ? 'flex-row-reverse' : ''}`}>
        <p className="truncate text-xs font-semibold sm:text-sm" title={name}>
          {name}
        </p>
        <div aria-label={t('guardGauge')} aria-valuemax={100} aria-valuemin={0} aria-valuenow={hud.guard} className="h-1 w-10 shrink-0 overflow-hidden rounded-full bg-black/60 sm:w-16" role="meter">
          <div className={`h-full ${from} bg-[var(--mw-text)]`} style={{ transform: `scaleX(${hud.guard / 100})` }} />
        </div>
        <span className={`h-2.5 w-2.5 shrink-0 rotate-45 border border-white/70 ${hud.escape ? 'bg-[var(--mw-text)]' : 'bg-black/60'}`} title={t('escapeReady')} />
      </div>
      <div aria-label={t('power')} aria-valuemax={300} aria-valuemin={0} aria-valuenow={hud.power} className={`flex w-2/3 gap-1 ${right ? 'flex-row-reverse' : ''}`} role="meter">
        {BARS.map((i) => {
          const share = Math.min(100, Math.max(0, hud.power - 100 * i));
          return (
            <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-black/60" key={i}>
              <span className={`block h-full ${from === 'origin-left' ? 'origin-right' : 'origin-left'} ${share === 100 ? 'bg-[var(--mw-primary)]' : 'bg-[var(--mw-primary-text)]/60'}`} style={{ transform: `scaleX(${share / 100})` }} />
            </span>
          );
        })}
      </div>
      <p className="h-5 whitespace-nowrap text-sm font-bold text-[var(--mw-primary-text)]">
        {hud.combo > 0 && <span className="tabular-nums">{t('combo', { count: hud.combo, damage: hud.damage })} </span>}
        {hud.said ? t(`said.${hud.said}`) : hud.awake ? t('awakened') : ''}
      </p>
    </section>
  );
}
