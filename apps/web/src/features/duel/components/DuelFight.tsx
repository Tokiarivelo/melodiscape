'use client';

import { useEffect, useSyncExternalStore } from 'react';
import { Button, Icon, IconButton } from '@/components/ui';
import type { Pair } from '@/engine/duel/types';
import { useT } from '@/i18n';
import type { FightStage } from '@/xr/fight/fight-stage';
import type { BoutState } from '../hooks/use-bout';
import { useFighting } from '../hooks/use-fighting';
import type { Bout } from '../lib/bout';
import { DUMMIES } from '../lib/dummies';
import { useChoices } from '../store/choices.store';
import { BlowTold } from './BlowTold';
import { Choice } from './Choice';
import { DuelHud } from './DuelHud';
import { DuelKeys, DuelTips } from './DuelKeys';
import { DuelPanel } from './DuelPanel';
import { DuelTouch } from './DuelTouch';
import { LessonStrip } from './LessonStrip';
import { MovesBook } from './MovesBook';

interface DuelFightProps {
  readonly bout: Bout;
  readonly state: BoutState;
  readonly stage: FightStage;
  readonly names: Pair<string>;
  readonly touch: boolean;
  /** Reduced motion: the picture does not shake, nothing flashes, the camera stays where it is. */
  readonly calm: boolean;
  onAgain(): void;
  onWatch(): void;
}

/** A fight being played: the picture, the gauges, the controls, and what is asked when it stops. */
export function DuelFight({ bout, state, stage, names, touch, calm, onAgain, onWatch }: DuelFightProps) {
  const t = useT('duel');
  const { arena, hands, lesson } = bout;
  const { paused, watched, ended, pause, leave } = state;
  const { mode, muted, dummy, reach, choose } = useChoices();
  const { over } = useSyncExternalStore(arena.subscribe, arena.hud, arena.hud);
  const training = mode === 'training' && !watched;

  useFighting(stage, bout, calm);
  useEffect(() => arena.show(training && reach), [arena, training, reach]);
  useEffect(() => {
    const hidden = (): void => {
      if (document.hidden) pause(true);
    };
    document.addEventListener('visibilitychange', hidden);
    return () => document.removeEventListener('visibilitychange', hidden);
  }, [pause]);

  const winner = over === 1 ? names[0] : over === 2 ? names[1] : null;
  return (
    <>
      <DuelHud arena={arena} names={names} timed={!training} />
      <div className="absolute left-1/2 top-[max(2.25rem,calc(env(safe-area-inset-top)+1.75rem))] -translate-x-1/2">
        <IconButton className="bg-black/45" label={t('pause')} onClick={() => pause(true)} size="lg">
          <Icon name="pause" />
        </IconButton>
      </div>
      {training && (
        <div className="pointer-events-none absolute inset-x-3 top-24 flex justify-center">
          <div className="flex max-w-xl flex-col gap-1.5 rounded-[var(--mw-r-md)] bg-black/55 [@media(max-height:480px)]:[&:has(section)>p]:hidden px-3 py-1.5 text-center">
            {lesson && <LessonStrip lesson={lesson} />}
            <BlowTold arena={arena} sheet={arena.match.sheets[0]} />
          </div>
        </div>
      )}
      {touch && !watched && !paused && !ended && <DuelTouch arena={arena} hands={hands} />}
      {paused && (
        <DuelPanel title={t('paused')}>
          <Button className="h-11" onClick={() => pause(false)} variant="primary">
            {t('resume')}
          </Button>
          {training && lesson && <MovesBook lesson={lesson} onChoose={() => pause(false)} sheet={arena.match.sheets[0]} />}
          {training && <Choice label={t('dummy')} onChange={(d) => choose({ dummy: d })} options={DUMMIES.map((d) => ({ value: d, label: t(`dummy.${d}`) }))} value={dummy} />}
          <div className="grid grid-cols-2 gap-2">
            <Button className="h-11" onClick={onAgain}>
              {t('restart')}
            </Button>
            <Button className="h-11" onClick={leave}>
              {t('menu')}
            </Button>
          </div>
          {training && (
            <label className="flex h-11 items-center gap-3">
              <input checked={reach} className="h-5 w-5 accent-[var(--mw-primary)]" onChange={(e) => choose({ reach: e.target.checked })} type="checkbox" />
              {t('reach')}
            </label>
          )}
          <label className="flex h-11 items-center gap-3">
            <input checked={!muted} className="h-5 w-5 accent-[var(--mw-primary)]" onChange={(e) => choose({ muted: !e.target.checked })} type="checkbox" />
            {t('sounds')}
          </label>
          {touch ? <DuelTips /> : <DuelKeys two={mode === 'two'} />}
        </DuelPanel>
      )}
      {ended && !paused && (
        <DuelPanel low title={winner ? t('won', { name: winner }) : t('draw')}>
          <div className="flex flex-wrap justify-center gap-2">
            <Button className="h-11" onClick={onAgain} variant="primary">
              {t('rematch')}
            </Button>
            <Button className="h-11" onClick={onWatch}>
              {t('watch')}
            </Button>
            <Button className="h-11" onClick={leave}>
              {t('menu')}
            </Button>
          </div>
        </DuelPanel>
      )}
    </>
  );
}
