'use client';

import { useEffect, useSyncExternalStore } from 'react';
import { Button, Icon, IconButton } from '@/components/ui';
import type { Pair } from '@/engine/duel/types';
import { useT } from '@/i18n';
import type { FightStage } from '@/xr/fight/fight-stage';
import { ROOM } from '../consts/room.consts';
import { useFighting } from '../hooks/use-fighting';
import type { Bout } from '../lib/bout';
import type { RoomSeen } from '../lib/net/room';
import { useChoices } from '../store/choices.store';
import { DuelHud } from './DuelHud';
import { DuelKeys, DuelTips } from './DuelKeys';
import { DuelPanel } from './DuelPanel';
import { DuelTouch } from './DuelTouch';
import { LineQuality } from './LineQuality';

interface RoomFightProps {
  readonly bout: Bout;
  readonly seen: RoomSeen;
  readonly side: 0 | 1;
  readonly stage: FightStage;
  readonly names: Pair<string>;
  readonly touch: boolean;
  readonly calm: boolean;
  readonly menu: boolean;
  /** The next match is being prepared. */
  readonly busy: boolean;
  onMenu(on: boolean): void;
  /** The end was reached. */
  onOver(): void;
  onGiveUp(): void;
  onAgain(): void;
  /** Back to the choices. */
  onBack(): void;
  onLeave(): void;
}

/** A fight with somebody on another device. It never stops for one of the two: the menu lies over it. */
export function RoomFight({ bout, seen, side, stage, names, touch, calm, menu, busy, onMenu, onOver, onGiveUp, onAgain, onBack, onLeave }: RoomFightProps) {
  const t = useT('duel');
  const { arena, hands } = bout;
  const { muted, choose } = useChoices();
  const { over, ended } = useSyncExternalStore(arena.subscribe, arena.hud, arena.hud);
  const { trip, back, silent, verdict, ready, other, versions } = seen;
  const known = over !== 0;
  useFighting(stage, bout, calm);
  useEffect(() => {
    if (known) onOver();
  }, [known, onOver]);

  const done = verdict !== null || ended;
  const winner = over === 1 ? names[0] : over === 2 ? names[1] : null;
  const title = verdict ? t(`verdict.${verdict}`) : winner ? t('won', { name: winner }) : t('draw');
  const here = other === 'here';
  return (
    <>
      <DuelHud arena={arena} names={names} timed />
      <div className="absolute left-1/2 top-[max(2.25rem,calc(env(safe-area-inset-top)+1.75rem))] flex -translate-x-1/2 flex-col items-center gap-1">
        <IconButton className="bg-black/45" label={t('menu')} onClick={() => onMenu(!menu)} size="lg">
          <Icon name="menu" />
        </IconButton>
        <div className="rounded-full bg-black/45 px-2.5 py-0.5 text-xs">
          <LineQuality back={back} short trip={trip} />
        </div>
      </div>
      {silent > 0 && !done && (
        <div className="pointer-events-none absolute inset-x-3 top-1/3 flex justify-center" role="status">
          <p className="rounded-[var(--mw-r-md)] bg-black/70 px-4 py-2 text-center text-sm">{t('room.silent', { count: Math.max(0, ROOM.left / 1000 - silent) })}</p>
        </div>
      )}
      {touch && !menu && !done && <DuelTouch arena={arena} hands={hands} side={side} />}
      {menu && !done && (
        <DuelPanel title={t('menu')}>
          <p className="text-center text-[var(--mw-text-muted)]">{t('room.goesOn')}</p>
          <Button className="h-11" onClick={() => onMenu(false)} variant="primary">
            {t('resume')}
          </Button>
          <Button className="h-11" onClick={onGiveUp}>
            {t('room.giveUp')}
          </Button>
          <label className="flex h-11 items-center gap-3">
            <input checked={!muted} className="h-5 w-5 accent-[var(--mw-primary)]" onChange={(e) => choose({ muted: !e.target.checked })} type="checkbox" />
            {t('sounds')}
          </label>
          {touch ? <DuelTips /> : <DuelKeys two={false} />}
        </DuelPanel>
      )}
      {done && (
        <DuelPanel low title={title}>
          {(ready.theirs || !here) && (
            <p className="text-center" role="status">
              {t(here ? 'room.wantsAgain' : other === 'away' ? 'room.cut' : `room.${other}`)}
            </p>
          )}
          <div className="flex flex-wrap justify-center gap-2">
            <Button busy={busy || ready.mine} className="h-11" disabled={!here || versions || verdict === 'versions'} onClick={onAgain} variant="primary">
              {t(ready.mine ? 'room.waitReady' : 'rematch')}
            </Button>
            <Button className="h-11" onClick={onBack}>
              {t('room.choices')}
            </Button>
            <Button className="h-11" onClick={onLeave}>
              {t('room.leave')}
            </Button>
          </div>
        </DuelPanel>
      )}
    </>
  );
}
