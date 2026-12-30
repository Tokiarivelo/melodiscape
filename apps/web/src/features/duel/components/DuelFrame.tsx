'use client';

import Link from 'next/link';
import type { ReactNode, RefObject } from 'react';
import { Button, FOCUS_RING, Icon, StaffLoader } from '@/components/ui';
import type { Pair } from '@/engine/duel/types';
import { useT } from '@/i18n';
import { GLASS_PANEL, GLASS_PILL } from '@/lib/glass';

interface DuelFrameProps {
  /** Where the stage draws. */
  readonly box: RefObject<HTMLDivElement | null>;
  readonly names: Pair<string>;
  readonly ready: boolean;
  /** Null while a fight takes the whole page. */
  readonly header: { readonly title: string; readonly under: string | null; readonly href: string; readonly back: string; readonly tools?: ReactNode } | null;
  readonly trouble: { readonly text: string; readonly retry: (() => void) | null } | null;
  /** A panel stands beside the fighters: the loader stays out of it. */
  readonly panel: boolean;
  readonly children?: ReactNode;
}

/** The page of every duel: the picture everywhere, a small header, and what is missing said in the middle. */
export function DuelFrame({ box, names, ready, header, trouble, panel, children }: DuelFrameProps) {
  const t = useT('duel');
  return (
    <main className="relative h-dvh w-full select-none overflow-hidden bg-[var(--mw-bg)] text-[var(--mw-text)]">
      <div aria-label={t('stage', { left: names[0], right: names[1] })} className="absolute inset-0" data-ready={ready || undefined} ref={box} role="img" />
      {header && (
        <header className="absolute left-[max(0.75rem,env(safe-area-inset-left))] top-[max(0.75rem,env(safe-area-inset-top))] flex max-w-[calc(100%-1.5rem)] items-center gap-2">
          <Link aria-label={header.back} className={`${GLASS_PILL} inline-flex h-11 w-11 shrink-0 items-center justify-center ${FOCUS_RING}`} href={header.href} title={header.back}>
            <Icon name="back" />
          </Link>
          <div className={`${GLASS_PILL} min-w-0 px-4 py-1`}>
            <h1 className="truncate text-sm font-semibold">{header.title}</h1>
            {header.under && <p className="truncate text-xs text-[var(--mw-text-muted)]">{header.under}</p>}
          </div>
          {header.tools}
        </header>
      )}
      {!ready && (
        <div className={`absolute inset-0 grid place-items-center p-6 ${trouble || !panel ? '' : 'portrait:bottom-[56%] landscape:left-1/2'}`}>
          {trouble ? (
            <div className={`${GLASS_PANEL} flex max-w-sm flex-col items-center gap-3 p-5 text-center text-sm`} role="alert">
              <p>{trouble.text}</p>
              {trouble.retry && (
                <Button className="h-11" onClick={trouble.retry} variant="primary">
                  {t('retry')}
                </Button>
              )}
            </div>
          ) : (
            <StaffLoader label={t('loading')} />
          )}
        </div>
      )}
      {children}
    </main>
  );
}
