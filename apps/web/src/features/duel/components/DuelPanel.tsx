'use client';

import { useEffect, useRef, type ReactNode } from 'react';
import { GLASS_PANEL } from '@/lib/glass';

interface DuelPanelProps {
  readonly title: string;
  readonly children: ReactNode;
  /** `low`: under the fighters, who are still to be seen. */
  readonly low?: boolean;
}

/** What is asked between two fights (pause, end). The keyboard goes to its first button. */
export function DuelPanel({ title, children, low = false }: DuelPanelProps) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => box.current?.querySelector('button')?.focus(), []);
  return (
    <div className={`absolute inset-0 flex justify-center p-3 ${low ? 'pointer-events-none items-end pb-[max(1rem,env(safe-area-inset-bottom))]' : 'items-center bg-black/40'}`}>
      <div aria-label={title} aria-modal={!low} className={`${GLASS_PANEL} pointer-events-auto flex max-h-full w-full max-w-md flex-col gap-3 overflow-y-auto p-5 text-sm [&>*]:shrink-0`} ref={box} role="dialog">
        <h2 className="text-center text-lg font-semibold">{title}</h2>
        {children}
      </div>
    </div>
  );
}
