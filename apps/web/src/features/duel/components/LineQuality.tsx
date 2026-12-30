'use client';

import { useT } from '@/i18n';
import { TRIP } from '../consts/room.consts';

interface LineQualityProps {
  readonly trip: number | null;
  /** How it goes; only before a fight. */
  readonly path?: 'direct' | 'relay' | null;
  /** Ticks taken back at once in the last moments; only in a fight. */
  readonly back?: number;
  /** In a fight: the figures alone. */
  readonly short?: boolean;
}
const LOOK = { good: 'bg-[var(--mw-secondary)]', fair: 'bg-[var(--mw-accent)]', poor: 'bg-[var(--mw-danger)]' } as const;

/** How good the way between both devices is: the time of a word there and back, and how far the fight had to go back. */
export function LineQuality({ trip, path = null, back = 0, short = false }: LineQualityProps) {
  const t = useT('duel');
  const kind = trip === null ? null : trip <= TRIP.good ? 'good' : trip <= TRIP.fair ? 'fair' : 'poor';
  const whole = kind ? `${t(`line.${kind}`, { trip: trip! })}${back ? ` · ${t('line.back', { count: back })}` : ''}${path ? ` · ${t(`line.${path}`)}` : ''}` : t('line.none');
  return (
    <p className="flex items-center gap-2 tabular-nums" title={whole}>
      <span aria-hidden className={`h-2.5 w-2.5 shrink-0 rounded-full ${kind ? LOOK[kind] : 'border border-[var(--mw-border-strong)]'}`} />
      {short ? (
        <>
          <span aria-hidden>{kind ? t('line.short', { trip: trip!, back }) : t('line.dash')}</span>
          <span className="sr-only">{whole}</span>
        </>
      ) : (
        whole
      )}
    </p>
  );
}
