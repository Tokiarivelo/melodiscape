'use client';

import Link from 'next/link';
import { buttonClassName, Icon } from '@/components/ui';
import { useT } from '@/i18n';
import { DUEL_PATH, DUEL_ROOM_PATH } from '../consts/library.consts';

/** The duel, from the home page: against the computer or on one screen, and on line with somebody else. */
export function DuelCard() {
  const t = useT('library');
  return (
    <section
      aria-labelledby="library-duel"
      className="flex flex-col gap-3 rounded-[var(--mw-r-lg)] border border-[var(--mw-border)] bg-[var(--mw-surface)] p-4 sm:flex-row sm:items-center sm:justify-between sm:px-6"
    >
      <div className="flex min-w-0 items-center gap-4">
        <span aria-hidden="true" className="flex size-12 shrink-0 items-center justify-center rounded-full bg-[var(--mw-surface-2)] text-[var(--mw-primary-text)]">
          <Icon name="duel" size={24} />
        </span>
        <div className="min-w-0 space-y-1">
          <h2 id="library-duel" className="text-lg font-semibold">
            {t('duel.title')}
          </h2>
          <p className="text-sm text-[var(--mw-text-muted)]">{t('duel.hint')}</p>
        </div>
      </div>
      <div className="flex shrink-0 flex-wrap gap-2">
        <Link href={DUEL_PATH} className={buttonClassName({})}>
          {t('duel.play')}
        </Link>
        <Link href={DUEL_ROOM_PATH} className={buttonClassName({ variant: 'ghost' })}>
          {t('duel.online')}
        </Link>
      </div>
    </section>
  );
}
