'use client';

import type { ReactNode } from 'react';
import { useDockHeightVar } from '../hooks/use-dock-height';

/** Bottom frame of the play pages: holds the transport dock and publishes its height (`--mw-dock-h`). */
export function DockFrame({ children }: { children: ReactNode }) {
  const ref = useDockHeightVar();
  return (
    <div
      ref={ref}
      data-cinema-fade
      className="absolute inset-x-0 bottom-0 z-10 border-t border-[var(--mw-border)] bg-[var(--mw-surface)]/95 pb-[env(safe-area-inset-bottom)] max-md:bg-[var(--mw-surface)]/70 max-md:backdrop-blur-xl max-md:backdrop-saturate-150"
    >
      {children}
    </div>
  );
}
