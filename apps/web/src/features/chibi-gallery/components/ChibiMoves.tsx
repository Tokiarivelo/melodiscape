'use client';

import { Button, FOCUS_RING } from '@/components/ui';
import { useLocale, useT } from '@/i18n';
import type { ChibiMove } from '@/xr/chibi-viewer';
import { NO_RIVAL } from '../consts/chibi-gallery.consts';
import type { Rival } from '../lib/rivals';

interface ChibiMovesProps {
  moves: readonly ChibiMove[];
  playing: string | null;
  onPlay(name: string): void;
  rivals: readonly Rival[];
  rival: Rival | null;
  /** The id of the opponent, `none` for nobody. */
  onRival(id: string): void;
}

/** The move bar of an animated figurine, under the stage and never over it: one button a move, and the name of the one being played. */
export function ChibiMoves({ moves, playing, onPlay, rivals, rival, onRival }: ChibiMovesProps) {
  const t = useT('chibi');
  const { locale } = useLocale();
  const titleOf = (move: ChibiMove) => (locale === 'fr' ? move.titleFr : move.title);
  const powers = moves.filter((m) => m.kind === 'power');
  const entrances = moves.filter((m) => m.kind === 'entrance');
  const current = moves.find((m) => m.name === playing);

  return (
    <div className="flex flex-col gap-1 border-t border-[var(--mw-border)] p-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p aria-live="polite" className="min-w-0 flex-1 truncate px-1 text-sm text-[var(--mw-text-muted)]">
          {current ? titleOf(current) : t('moveHint')}
        </p>
        {rivals.length > 0 && (
          <label className="flex min-w-0 items-center gap-2 text-sm text-[var(--mw-text-muted)]">
            {t('rival')}
            <select
              className={`h-8 min-w-0 max-w-44 truncate rounded-[var(--mw-r-sm)] border border-[var(--mw-border)] bg-[var(--mw-surface-2)] px-2 text-sm text-[var(--mw-text)] max-sm:h-11 ${FOCUS_RING}`}
              onChange={(e) => onRival(e.target.value)}
              value={rival?.id ?? NO_RIVAL}
            >
              <option value={NO_RIVAL}>{t('rivalNone')}</option>
              {rivals.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <div aria-label={t('moves')} className="flex gap-2 overflow-x-auto p-1 sm:flex-wrap" role="group">
        {moves
          .filter((move) => move.kind !== 'idle')
          .map((move) => {
            const label =
              move.kind === 'entrance' && entrances.length > 1
                ? t('move.entranceN', { number: entrances.indexOf(move) + 1 })
                : t(`move.${move.kind}`, { number: powers.indexOf(move) + 1 });
            return (
              <Button
                aria-label={`${label}: ${titleOf(move)}`}
                className="shrink-0 whitespace-nowrap max-sm:h-11"
                key={move.name}
                onClick={() => onPlay(move.name)}
                size="sm"
                title={titleOf(move)}
                variant={move.kind === 'ultimate' ? 'primary' : 'secondary'}
              >
                {label}
              </Button>
            );
          })}
      </div>
    </div>
  );
}
