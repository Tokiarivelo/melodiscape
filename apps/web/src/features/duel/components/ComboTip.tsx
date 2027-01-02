'use client';

import { useEffect, useMemo, useState } from 'react';
import { Icon, IconButton } from '@/components/ui';
import { combosOf, PRESSES, toldOf } from '@/engine/duel/combos';
import { sheetOf } from '@/engine/duel/sheet';
import type { FighterFacts } from '@/engine/duel/types';
import { useT } from '@/i18n';
import { TIP_STAYS_S } from '../consts/duel.consts';
import { tipsOf } from '../lib/tips';
import { useChoices } from '../store/choices.store';
import { Presses } from './Presses';

interface ComboTipProps {
  /** What the files of our fighter say; null while they load: the last one stays. */
  readonly facts: FighterFacts | null;
  /** Nothing changes by itself. */
  readonly calm: boolean;
}

/** While one chooses: a combo our fighter can do, with its buttons. Another one comes after a while, until the user asks for the next. */
export function ComboTip({ facts, calm }: ComboTipProps) {
  const t = useT('duel');
  const { done } = useChoices();
  const [last, setLast] = useState(facts);
  if (facts && facts !== last) setLast(facts);
  const sheet = useMemo(() => last && sheetOf(last), [last]);
  const tips = useMemo(() => (sheet ? tipsOf(combosOf(sheet), done) : []), [sheet, done]);
  const [at, setAt] = useState(0);
  const [held, setHeld] = useState(false);
  const turning = !calm && !held && tips.length > 1;
  useEffect(() => {
    if (!turning) return;
    const timer = window.setInterval(() => setAt((n) => n + 1), TIP_STAYS_S * 1000);
    return () => window.clearInterval(timer);
  }, [turning]);
  const combo = tips[at % Math.max(1, tips.length)];
  if (!sheet || !combo) return null;
  const damage = toldOf(sheet, combo)?.damage;
  return (
    <section aria-label={t('comboTip')} className="flex items-center gap-2 rounded-[var(--mw-r-sm)] bg-[var(--mw-surface-2)] py-1.5 pl-3 pr-1" onFocus={() => setHeld(true)} onPointerEnter={() => setHeld(true)}>
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <p className="text-xs text-[var(--mw-text-muted)]">
          {t('comboTip')} · <strong className="text-[var(--mw-text)]">{t(`combo.${combo.id}` as 'combo.plain')}</strong>
          {/* A phone on its side has no room for more than the name and the buttons. */}
          <span className="[@media(max-height:480px)]:hidden">
            {' '}
            · {t(`from.${combo.from}`)} · {t(`grade.${combo.grade}`)}
            {damage !== undefined && ` · ${t('comboTakes', { damage })}`}
          </span>
        </p>
        <p className="flex flex-wrap gap-1">
          {combo.blows.map((blow, i) => (
            <Presses key={i} of={PRESSES[blow] ?? []} />
          ))}
        </p>
      </div>
      <IconButton
        label={t('comboNext')}
        onClick={() => {
          setHeld(true);
          setAt((n) => n + 1);
        }}
        size="lg"
      >
        <Icon name="next" size={16} />
      </IconButton>
    </section>
  );
}
