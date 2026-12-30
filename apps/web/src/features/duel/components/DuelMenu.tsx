'use client';

import { Button, Icon } from '@/components/ui';
import { useQueue } from '@/features/queue';
import { useT } from '@/i18n';
import { GLASS_PANEL } from '@/lib/glass';
import { MODES } from '../lib/bout';
import type { DuelFighter } from '../lib/fighters';
import { LEVELS, useChoices } from '../store/choices.store';
import { Choice } from './Choice';
import { DuelKeys, DuelTips } from './DuelKeys';

interface DuelMenuProps {
  readonly fighters: readonly DuelFighter[];
  readonly mine: string;
  readonly places: readonly DuelFighter[];
  readonly place: string | null;
  /** There is a keyboard: its keys are shown, and two can share it. */
  readonly keyboard: boolean;
  /** The fighters are on the stage. */
  readonly ready: boolean;
  /** The song is on its way. */
  readonly busy: boolean;
  onStart(): void;
}

/** Who, where, how: beside the fighters on a wide screen, under them on a phone. */
export function DuelMenu({ fighters, mine, places, place, keyboard, ready, busy, onStart }: DuelMenuProps) {
  const t = useT('duel');
  const { mode, level, music, choose } = useChoices();
  const modes = MODES.filter((m) => keyboard || m !== 'two');
  const shown = modes.includes(mode) ? mode : 'computer';
  const { current, history } = useQueue();
  const songs = [current, ...history.slice(-8).reverse()].filter((s, i, all) => s && s.id !== 'demo' && all.findIndex((o) => o?.id === s.id) === i);
  return (
    <section
      aria-label={t('menu')}
      className={`${GLASS_PANEL} absolute inset-x-2 bottom-2 flex max-h-[56%] flex-col text-sm landscape:inset-x-auto landscape:bottom-3 landscape:left-3 landscape:top-16 landscape:max-h-none landscape:w-[min(26rem,46%)] sm:portrait:mx-auto sm:portrait:max-w-xl`}
    >
      <div className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4">
        <Choice label={t('mode')} onChange={(m) => choose({ mode: m })} options={modes.map((m) => ({ value: m, label: t(`mode.${m}`) }))} value={shown} />
        {(shown === 'computer' || shown === 'watch') && <Choice label={t('level')} onChange={(l) => choose({ level: l })} options={LEVELS.map((l) => ({ value: l, label: t(`level.${l}`) }))} value={level} />}
        {fighters.length > 1 && <Choice label={t('fighter')} onChange={(id) => choose({ mine: id })} options={fighters.map((f) => ({ value: f.id, label: f.title }))} value={mine} />}
        {places.length > 1 && place && <Choice label={t('place')} onChange={(id) => choose({ place: id })} options={places.map((f) => ({ value: f.id, label: f.title }))} value={place} />}
        <label className="flex flex-col gap-1.5">
          <span className="text-xs text-[var(--mw-text-muted)]">{t('music')}</span>
          <select className="h-11 rounded-[var(--mw-r-sm)] border border-[var(--mw-border-strong)] bg-[var(--mw-surface)] px-3" onChange={(e) => choose({ music: e.target.value })} value={music === 'none' || songs.some((s) => s!.id === music) ? music : 'demo'}>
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
      <div className="p-4 pt-2">
        <Button busy={busy} className="h-12 w-full" disabled={!ready} onClick={onStart} variant="primary">
          {t(shown === 'training' ? 'train' : shown === 'watch' ? 'look' : 'fight')}
        </Button>
      </div>
    </section>
  );
}
