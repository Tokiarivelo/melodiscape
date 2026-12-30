'use client';

import Link from 'next/link';
import { useMemo, useRef, useState } from 'react';
import { Button, FOCUS_RING, Icon, IconButton, Segmented, StaffLoader } from '@/components/ui';
import type { Pair } from '@/engine/duel/types';
import { shortName, useCast } from '@/features/making';
import { useReducedMotion } from '@/features/theme';
import { useT } from '@/i18n';
import { GLASS_PANEL, GLASS_PILL } from '@/lib/glass';
import type { DeviceGrade } from '@/xr/device-grade';
import { GUARD_AT_S, LIBRARY_ROUTE } from '../consts/duel.consts';
import { useFightStage } from '../hooks/use-fight-stage';
import { fightersOf, type DuelFighter } from '../lib/fighters';

interface DuelPageProps {
  /** Draws as a device of this grade would (`?grade=`); null reads the device. */
  grade?: DeviceGrade | null;
  /** Holds this second of the rehearsal (`?at=`), to look at one moment; null plays. */
  at?: number | null;
}

/** The rehearsal of a duel: two fighters of the cast in one of their places, seen from the side. The picture fills the page; the controls stay at its edges. */
export function DuelPage({ grade = null, at = null }: DuelPageProps) {
  const t = useT('duel');
  const calm = useReducedMotion();
  const cast = useCast(true);
  const box = useRef<HTMLDivElement>(null);
  const [swapped, setSwapped] = useState(false);
  const [home, setHome] = useState<string | null>(null);
  /** Null until the user decides. */
  const [asked, setAsked] = useState<boolean | null>(null);
  const playing = asked ?? (at === null && !calm);
  const all = useMemo(() => fightersOf(cast.members, shortName), [cast.members]);
  const pair = useMemo<Pair<DuelFighter> | null>(() => {
    const [a, b] = all;
    if (!a || !b) return null;
    return swapped ? [b, a] : [a, b];
  }, [all, swapped]);
  const places = all.slice(0, 2).filter((f) => f.place);
  const place = places.find((f) => f.id === home) ?? places[0] ?? null;
  const stage = useFightStage(box, { fighters: pair, place: place?.place ?? null, playing, start: at ?? (calm ? GUARD_AT_S : 0), calm, grade });
  const names = { left: pair?.[0].title ?? '', right: pair?.[1].title ?? '' };
  const failed = cast.status === 'error' || (pair !== null && stage.status === 'failed');
  const missing = cast.status === 'ready' && !pair;
  const ready = pair !== null && stage.status === 'ready';

  return (
    <main className="relative h-dvh w-full overflow-hidden bg-[var(--mw-bg)] text-[var(--mw-text)]">
      <div aria-label={t('stage', names)} className="absolute inset-0" data-ready={ready || undefined} ref={box} role="img" />
      <header className="absolute left-[max(0.75rem,env(safe-area-inset-left))] top-[max(0.75rem,env(safe-area-inset-top))] flex max-w-[calc(100%-1.5rem)] items-center gap-2">
        <Link aria-label={t('back')} className={`${GLASS_PILL} inline-flex h-11 w-11 shrink-0 items-center justify-center ${FOCUS_RING}`} href={LIBRARY_ROUTE} title={t('back')}>
          <Icon name="back" />
        </Link>
        <div className={`${GLASS_PILL} min-w-0 px-4 py-1`}>
          <h1 className="truncate text-sm font-semibold">{t('title')}</h1>
          {pair && <p className="truncate text-xs text-[var(--mw-text-muted)]">{t('versus', names)}</p>}
        </div>
      </header>
      {!ready && (
        <div className="absolute inset-0 grid place-items-center p-6">
          {failed || missing ? (
            <div className={`${GLASS_PANEL} flex max-w-sm flex-col items-center gap-3 p-5 text-center text-sm`} role="alert">
              <p>{t(missing ? 'empty' : cast.status === 'error' ? 'castFailed' : 'failed')}</p>
              {failed && (
                <Button className="h-11" onClick={cast.status === 'error' ? cast.retry : stage.retry} variant="primary">
                  {t('retry')}
                </Button>
              )}
            </div>
          ) : (
            <StaffLoader label={t('loading')} />
          )}
        </div>
      )}
      {ready && (
        <div className="pointer-events-none absolute inset-x-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] flex flex-wrap items-center justify-center gap-2 landscape:justify-between">
          <div className={`${GLASS_PILL} pointer-events-auto flex items-center gap-1 p-1`}>
            <IconButton label={t(playing ? 'pause' : 'play')} onClick={() => setAsked(!playing)} size="lg" variant="filled">
              <Icon name={playing ? 'pause' : 'play'} />
            </IconButton>
            <IconButton label={t('swap')} onClick={() => setSwapped((s) => !s)} pressed={swapped} size="lg">
              <Icon name="swap" />
            </IconButton>
          </div>
          {places.length > 1 && place && (
            <div className="pointer-events-auto">
              <Segmented label={t('place')} onChange={setHome} options={places.map((f) => ({ value: f.id, label: f.title }))} value={place.id} />
            </div>
          )}
        </div>
      )}
    </main>
  );
}
