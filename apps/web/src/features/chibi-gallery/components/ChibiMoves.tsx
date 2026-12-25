'use client';

import { Button } from '@/components/ui';
import { useLocale, useT } from '@/i18n';
import type { ChibiMove } from '@/xr/chibi-viewer';

interface ChibiMovesProps {
  moves: readonly ChibiMove[];
  playing: string | null;
  onPlay(name: string): void;
}

/** The move bar of an animated figurine, under the stage and never over it: one button a move, and the name of the one being played. */
export function ChibiMoves({ moves, playing, onPlay }: ChibiMovesProps) {
  const t = useT('chibi');
  const { locale } = useLocale();
  const titleOf = (move: ChibiMove) => (locale === 'fr' ? move.titleFr : move.title);
  const powers = moves.filter((m) => m.kind === 'power');
  const current = moves.find((m) => m.name === playing);

  return (
    <div className="flex flex-col gap-1 border-t border-[var(--mw-border)] p-2">
      <p aria-live="polite" className="truncate px-1 text-sm text-[var(--mw-text-muted)]">
        {current ? titleOf(current) : t('moveHint')}
      </p>
      <div aria-label={t('moves')} className="flex gap-2 overflow-x-auto p-1 sm:flex-wrap" role="group">
        {moves
          .filter((move) => move.kind !== 'idle')
          .map((move) => {
            const label = t(`move.${move.kind}`, { number: powers.indexOf(move) + 1 });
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
