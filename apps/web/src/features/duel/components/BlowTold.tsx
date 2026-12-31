'use client';

import { useEffect, useState } from 'react';
import type { AttackName, Sheet } from '@/engine/duel/sheet';
import { useT } from '@/i18n';
import type { Arena } from '../lib/arena';
import { useBlowName } from '../hooks/use-blow-name';
import { toldOf } from '../lib/dummies';

/** What a throw or the ultimate becomes is told with what began it. */
const AFTER: ReadonlySet<string> = new Set(['throwing', 'throwingf', 'throwingb', 'takingdown', 'airthrowing', 'ultimate', 'burst', 'weave', 'feint']);
const signed = (n: number): string => (n > 0 ? `+${n}` : String(n));

/** Training: what our last blow is made of, in sixtieths of a second. */
export function BlowTold({ arena, sheet }: { arena: Arena; sheet: Sheet }) {
  const t = useT('duel');
  const name = useBlowName(sheet.style);
  const [last, setLast] = useState<AttackName | null>(null);
  useEffect(() => {
    let frame = 0;
    const look = (): void => {
      const { act } = arena.driver.state.a;
      if (act in sheet.attacks && !AFTER.has(act)) setLast(act as AttackName);
      frame = requestAnimationFrame(look);
    };
    frame = requestAnimationFrame(look);
    return () => cancelAnimationFrame(frame);
  }, [arena, sheet]);
  const told = last && toldOf(sheet, last);
  if (!told) return <p className="text-xs">{t('trainHelp')}</p>;
  const { sign, hurts, rest, damage, touched, guarded } = told;
  return (
    <p className="text-xs tabular-nums">
      <strong>{name(last)}</strong> {t('blowTold', { sign, hurts, rest, damage })} {touched === null ? t('blowThrows') : t('blowTouched', { ticks: signed(touched) })} {touched !== null && t('blowGuarded', { ticks: signed(guarded) })}
    </p>
  );
}
