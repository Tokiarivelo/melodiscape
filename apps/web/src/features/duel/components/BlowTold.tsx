'use client';

import { useEffect, useState } from 'react';
import type { AttackName, Sheet } from '@/engine/duel/sheet';
import { useT } from '@/i18n';
import type { Arena } from '../lib/arena';
import { toldOf } from '../lib/dummies';

const BLOWS = ['light', 'light2', 'light3', 'heavy', 'launcher', 'low', 'sweep', 'airlight', 'airheavy', 'throw', 'power1', 'power2', 'strike'] as const satisfies readonly AttackName[];
type Told = (typeof BLOWS)[number];
const signed = (n: number): string => (n > 0 ? `+${n}` : String(n));

/** Training: what our last blow is made of, in sixtieths of a second. */
export function BlowTold({ arena, sheet }: { arena: Arena; sheet: Sheet }) {
  const t = useT('duel');
  const [last, setLast] = useState<Told | null>(null);
  useEffect(() => {
    let frame = 0;
    const look = (): void => {
      const { act } = arena.driver.state.a;
      if ((BLOWS as readonly string[]).includes(act)) setLast(act as Told);
      frame = requestAnimationFrame(look);
    };
    frame = requestAnimationFrame(look);
    return () => cancelAnimationFrame(frame);
  }, [arena]);
  const told = last && toldOf(sheet, last);
  if (!told) return <p className="text-xs">{t('trainHelp')}</p>;
  const { sign, hurts, rest, damage, touched, guarded } = told;
  return (
    <p className="text-xs tabular-nums">
      <strong>{t(`blow.${last}`)}</strong> {t('blowTold', { sign, hurts, rest, damage })} {touched === null ? t('blowThrows') : t('blowTouched', { ticks: signed(touched) })} {last !== 'throw' && t('blowGuarded', { ticks: signed(guarded) })}
    </p>
  );
}
