'use client';

import { Kbd } from '@/components/ui';
import { BUTTON } from '@/engine/duel/buttons';
import { useT } from '@/i18n';

const WAYS = [[BUTTON.right, '→'], [BUTTON.left, '←'], [BUTTON.up, '↑'], [BUTTON.down, '↓']] as const;
const BLOWS = ['punch', 'kick', 'light', 'heavy', 'power', 'throw', 'guard'] as const;

/** What is pressed, seen by somebody who looks to the right: arrows, then the buttons by their names; several: one after the other. */
export function Presses({ of, lit = false }: { of: readonly number[]; lit?: boolean }) {
  const t = useT('duel');
  const words = of.filter(Boolean).map((held) => [...WAYS.filter(([bit]) => held & bit).map(([, arrow]) => arrow), ...BLOWS.filter((b) => held & BUTTON[b]).map((b) => t(`button.${b}`))].join(' + '));
  return (
    <span className={`inline-flex gap-1 whitespace-nowrap ${lit ? '[&>kbd]:border-[var(--mw-primary)] [&>kbd]:bg-[var(--mw-primary)] [&>kbd]:text-[var(--mw-on-primary)]' : ''}`}>
      {words.map((word, i) => (
        <Kbd key={i}>{word}</Kbd>
      ))}
    </span>
  );
}
