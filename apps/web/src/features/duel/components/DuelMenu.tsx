'use client';

import Link from 'next/link';
import { Button, buttonClassName, Icon } from '@/components/ui';
import { TEMPERS } from '@/engine/duel/temper';
import { useQueue } from '@/features/queue';
import type { FighterFacts } from '@/engine/duel/types';
import { useT } from '@/i18n';
import { MENU_BODY, MENU_PANEL, SELECT } from '../consts/panel.consts';
import { ROOM_ROUTE } from '../consts/room.consts';
import { MODES } from '../lib/bout';
import { CHANCE, type DuelFighter } from '../lib/fighters';
import { LEVELS, useChoices } from '../store/choices.store';
import { Choice } from './Choice';
import { ComboTip } from './ComboTip';
import { DuelKeys, DuelTips } from './DuelKeys';
import { FighterPick } from './FighterPick';
import { PlacePick } from './PlacePick';

interface DuelMenuProps {
  readonly fighters: readonly DuelFighter[];
  readonly mine: string;
  /** The opponent: an id, or `CHANCE`; and the name of the one who is there. */
  readonly theirs: string;
  readonly drawn: string;
  readonly places: readonly DuelFighter[];
  readonly place: string | null;
  /** What our fighter can do, once its files are there; `calm`: nothing moves by itself. */
  readonly facts: FighterFacts | null;
  readonly calm: boolean;
  /** There is a keyboard: its keys are shown, and two can share it. */
  readonly keyboard: boolean;
  /** The fighters are on the stage. */
  readonly ready: boolean;
  /** The song is on its way. */
  readonly busy: boolean;
  onOpponent(id: string): void;
  onStart(): void;
}

/** Who, where, how: beside the fighters on a wide screen, under them on a phone. */
export function DuelMenu({ fighters, mine, theirs, drawn, places, place, facts, calm, keyboard, ready, busy, onOpponent, onStart }: DuelMenuProps) {
  const t = useT('duel');
  const { mode, level, temper, music, choose } = useChoices();
  const modes = MODES.filter((m) => keyboard || m !== 'two');
  const shown = modes.includes(mode) ? mode : 'computer';
  const { current, history } = useQueue();
  const songs = [current, ...history.slice(-8).reverse()].filter((s, i, all) => s && s.id !== 'demo' && all.findIndex((o) => o?.id === s.id) === i);
  return (
    <section aria-label={t('menu')} className={MENU_PANEL}>
      <div className={MENU_BODY}>
        <Choice label={t('mode')} onChange={(m) => choose({ mode: m })} options={modes.map((m) => ({ value: m, label: t(`mode.${m}`) }))} value={shown} />
        <FighterPick fighters={fighters} label={t('fighter')} onChange={(id) => choose({ mine: id })} value={mine} />
        <FighterPick chance={{ value: CHANCE, title: t('random'), drawn }} fighters={fighters} label={t(shown === 'two' ? 'opponent.two' : 'opponent')} onChange={onOpponent} value={theirs} />
        {places.length > 1 && place && <PlacePick onChange={(id) => choose({ place: id })} places={places} value={place} />}
        {(shown === 'computer' || shown === 'watch') && <Choice label={t('level')} onChange={(l) => choose({ level: l })} options={LEVELS.map((l) => ({ value: l, label: t(`level.${l}`) }))} value={level} />}
        {shown === 'computer' && (
          <label className="flex flex-col gap-1.5">
            <span className="text-xs text-[var(--mw-text-muted)]">{t('temper')}</span>
            <select className={SELECT} onChange={(e) => choose({ temper: e.target.value as typeof temper })} value={temper}>
              {(['any', ...TEMPERS] as const).map((v) => (
                <option key={v} value={v}>
                  {t(`temper.${v}`)}
                </option>
              ))}
            </select>
          </label>
        )}
        <label className="flex flex-col gap-1.5">
          <span className="text-xs text-[var(--mw-text-muted)]">{t('music')}</span>
          <select className={SELECT} onChange={(e) => choose({ music: e.target.value })} value={music === 'none' || songs.some((s) => s!.id === music) ? music : 'demo'}>
            <option value="demo">{t('music.demo')}</option>
            {songs.map((s) => (
              <option key={s!.id} value={s!.id}>
                {s!.title}
              </option>
            ))}
            <option value="none">{t('music.none')}</option>
          </select>
          <span className="text-xs text-[var(--mw-text-muted)]">{t('musicHelp')}</span>
        </label>
        <details>
          <summary className="flex h-11 cursor-pointer items-center gap-2">
            <Icon name={keyboard ? 'keyboard' : 'help'} size={18} />
            {t('controls')}
          </summary>
          {keyboard ? <DuelKeys two={mode === 'two'} /> : <DuelTips />}
        </details>
      </div>
      <div className="px-4 pt-2">
        <ComboTip calm={calm} facts={facts} />
      </div>
      <div className="flex gap-2 p-4 pt-2">
        <Button busy={busy} className="h-12 flex-1" disabled={!ready} onClick={onStart} variant="primary">
          {t(shown === 'training' ? 'train' : shown === 'watch' ? 'look' : 'fight')}
        </Button>
        <Link className={buttonClassName({ className: 'h-12' })} href={ROOM_ROUTE}>
          <Icon name="world" size={18} />
          {t('online')}
        </Link>
      </div>
    </section>
  );
}
