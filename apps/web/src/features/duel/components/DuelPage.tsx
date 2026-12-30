'use client';

import Link from 'next/link';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Button, FOCUS_RING, Icon, IconButton, StaffLoader } from '@/components/ui';
import type { Kept } from '@/engine/duel/replay';
import type { Pair } from '@/engine/duel/types';
import { shortName, useCast } from '@/features/making';
import { useReducedMotion } from '@/features/theme';
import { useT } from '@/i18n';
import { GLASS_PANEL, GLASS_PILL } from '@/lib/glass';
import { useMediaQuery } from '@/lib/use-media-query';
import type { DeviceGrade } from '@/xr/device-grade';
import { GUARD_AT_S, LIBRARY_ROUTE } from '../consts/duel.consts';
import { useBout } from '../hooks/use-bout';
import { useFightStage } from '../hooks/use-fight-stage';
import { useRehearsal } from '../hooks/use-rehearsal';
import { fightersOf, type DuelFighter } from '../lib/fighters';
import { frameOf } from '../lib/frame';
import { useChoices } from '../store/choices.store';
import { DuelFight } from './DuelFight';
import { DuelMenu } from './DuelMenu';

interface DuelPageProps {
  /** Draws as a device of this grade would (`?grade=`); null reads the device. */
  grade?: DeviceGrade | null;
  /** Only looks at the rehearsal, held at this second (`?at=`); null: the game. */
  at?: number | null;
  /** Only the rehearsal, playing, without the menu (`?show=1`): for the measures. */
  show?: boolean;
}

/** The duel: two fighters of the cast in one of their places, seen from the side. The picture fills the page; behind the menu they show what they can do. */
export function DuelPage({ grade = null, at = null, show = false }: DuelPageProps) {
  const t = useT('duel');
  const calm = useReducedMotion();
  const touch = useMediaQuery('(pointer: coarse)', false);
  const cast = useCast(true);
  const box = useRef<HTMLDivElement>(null);
  const { mine, place: home } = useChoices();
  /** Null until the user decides. */
  const [asked, setAsked] = useState<boolean | null>(null);
  const [kept, setKept] = useState<Kept | null>(null);
  const fight = useBout();
  const { bout } = fight;
  const looked = at !== null || show;
  const playing = asked ?? (at === null && !calm);

  const all = useMemo(() => fightersOf(cast.members, shortName), [cast.members]);
  const pair = useMemo<Pair<DuelFighter> | null>(() => {
    const us = all.find((f) => f.id === mine) ?? all[0];
    const them = all.find((f) => f !== us);
    return us && them ? [us, them] : null;
  }, [all, mine]);
  const places = all.filter((f) => f.place);
  const place = places.find((f) => f.id === home) ?? places[0] ?? null;
  const { stage, facts, status, retry } = useFightStage(box, { fighters: pair, place: place?.place ?? null, grade });
  const names: Pair<string> = [pair?.[0].title ?? '', pair?.[1].title ?? ''];
  const failed = cast.status === 'error' || (pair !== null && status === 'failed');
  const missing = cast.status === 'ready' && !pair;
  const ready = pair !== null && status === 'ready';

  useEffect(() => void useChoices.persist.rehydrate(), []);
  useRehearsal(stage, facts, { on: !bout, playing, start: at ?? (calm ? GUARD_AT_S : 0), calm });
  useEffect(() => {
    const container = box.current;
    if (!stage || !container) return;
    const screen = looked ? 'watch' : !bout ? 'menu' : fight.ended ? 'ended' : fight.watched ? 'watch' : 'fight';
    const fit = (): void => stage.reserve(frameOf(screen, touch, container.clientWidth, container.clientHeight));
    fit();
    window.addEventListener('resize', fit);
    return () => window.removeEventListener('resize', fit);
  }, [stage, bout, fight.ended, fight.watched, touch, looked]);

  return (
    <main className="relative h-dvh w-full select-none overflow-hidden bg-[var(--mw-bg)] text-[var(--mw-text)]">
      <div aria-label={t('stage', { left: names[0], right: names[1] })} className="absolute inset-0" data-ready={ready || undefined} ref={box} role="img" />
      {!bout && (
        <header className="absolute left-[max(0.75rem,env(safe-area-inset-left))] top-[max(0.75rem,env(safe-area-inset-top))] flex max-w-[calc(100%-1.5rem)] items-center gap-2">
          <Link aria-label={t('back')} className={`${GLASS_PILL} inline-flex h-11 w-11 shrink-0 items-center justify-center ${FOCUS_RING}`} href={LIBRARY_ROUTE} title={t('back')}>
            <Icon name="back" />
          </Link>
          <div className={`${GLASS_PILL} min-w-0 px-4 py-1`}>
            <h1 className="truncate text-sm font-semibold">{t('title')}</h1>
            {pair && <p className="truncate text-xs text-[var(--mw-text-muted)]">{t('versus', { left: names[0], right: names[1] })}</p>}
          </div>
          {ready && (
            <div className={GLASS_PILL}>
              <IconButton label={t(playing ? 'pauseShow' : 'play')} onClick={() => setAsked(!playing)} size="lg">
                <Icon name={playing ? 'pause' : 'play'} />
              </IconButton>
            </div>
          )}
        </header>
      )}
      {!ready && (
        <div className={`absolute inset-0 grid place-items-center p-6 ${looked || failed || missing ? '' : 'portrait:bottom-[56%] landscape:left-1/2'}`}>
          {failed || missing ? (
            <div className={`${GLASS_PANEL} flex max-w-sm flex-col items-center gap-3 p-5 text-center text-sm`} role="alert">
              <p>{t(missing ? 'empty' : cast.status === 'error' ? 'castFailed' : 'failed')}</p>
              {failed && (
                <Button className="h-11" onClick={cast.status === 'error' ? cast.retry : retry} variant="primary">
                  {t('retry')}
                </Button>
              )}
            </div>
          ) : (
            <StaffLoader label={t('loading')} />
          )}
        </div>
      )}
      {!looked && !bout && pair && !failed && (
        <DuelMenu busy={fight.starting} fighters={all} keyboard={!touch} mine={pair[0].id} onStart={() => facts && void fight.start(facts, { touch })} place={place?.id ?? null} places={places} ready={ready} />
      )}
      {bout && stage && facts && (
        <DuelFight
          bout={bout}
          calm={calm}
          names={names}
          onAgain={() => void fight.start(facts, { entrances: false, touch })}
          onWatch={() => {
            const again = fight.watched && kept ? kept : bout.kept();
            setKept(again);
            void fight.start(facts, { again });
          }}
          stage={stage}
          state={fight}
          touch={touch}
        />
      )}
    </main>
  );
}
