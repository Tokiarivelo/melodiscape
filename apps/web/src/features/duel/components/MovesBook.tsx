'use client';

import { useSyncExternalStore } from 'react';
import { FOCUS_RING, Icon } from '@/components/ui';
import { COMBO_TIMES } from '@/engine/duel/combo-times';
import { PRESSES, type Combo } from '@/engine/duel/combos';
import { COMMANDS, GOES_ON, type With } from '@/engine/duel/commands';
import { BUTTON } from '@/engine/duel/buttons';
import type { AttackName, Sheet } from '@/engine/duel/sheet';
import { useT } from '@/i18n';
import { useBlowName } from '../hooks/use-blow-name';
import type { Lesson } from '../lib/lesson';
import { useChoices } from '../store/choices.store';
import { Presses } from './Presses';

const HELD: Readonly<Record<With, number>> = { ahead: BUTTON.right, behind: BUTTON.left, up: BUTTON.up, down: BUTTON.down, guard: BUTTON.guard };
/** The places a blow is given from; a string says nothing that is not said standing. */
const PLACES = ['stand', 'dash', 'backdash', 'weave', 'air', 'parry', 'floor'] as const;
/** What the same button gives when it is pressed again. */
const AGAIN = [...new Set(Object.values(GOES_ON).flat())];
const FOLD = `flex h-11 cursor-pointer items-center gap-2 ${FOCUS_RING}`;

/** Every combo and every blow of a fighter, with its buttons. A combo that is chosen is shown, then asked for. */
export function MovesBook({ lesson, sheet, onChoose }: { lesson: Lesson; sheet: Sheet; onChoose(): void }) {
  const t = useT('duel');
  const name = useBlowName(sheet.style);
  const { done } = useChoices();
  const { combo: chosen } = useSyncExternalStore(lesson.subscribe, lesson.now, lesson.now);
  const { combos } = lesson;
  const stand = new Set(COMMANDS.stand.map(([blow]) => blow));
  const line = (blow: AttackName, buttons: number, key: string | number) => (
    <li className="flex items-center justify-between gap-3 px-2 py-1 text-xs" key={key}>
      {name(blow)}
      <Presses of={[buttons]} />
    </li>
  );
  const row = (combo: Combo) => {
    const damage = COMBO_TIMES[sheet.style ?? '']?.[combo.id]?.damage;
    return (
      <li key={combo.id}>
        <button
          aria-pressed={chosen === combo}
          className={`flex min-h-11 w-full flex-wrap items-center gap-x-2 gap-y-1 rounded-[var(--mw-r-sm)] px-2 py-1.5 text-left hover:bg-[var(--mw-surface-2)] ${chosen === combo ? 'bg-[var(--mw-surface-2)]' : ''} ${FOCUS_RING}`}
          onClick={() => {
            lesson.choose(combo);
            lesson.show();
            onChoose();
          }}
          type="button"
        >
          <span className="font-medium">{t(`combo.${combo.id}` as 'combo.plain')}</span>
          {done.includes(combo.id) && (
            <span className="inline-flex items-center gap-1 text-xs text-[var(--mw-primary-text)]">
              <Icon name="check" size={14} />
              {t('comboDone')}
            </span>
          )}
          <span className="ml-auto text-xs tabular-nums text-[var(--mw-text-muted)]">
            {t(`from.${combo.from}`)} · {t(`grade.${combo.grade}`)}
            {damage !== undefined && ` · ${damage}`}
          </span>
          <span className="flex w-full flex-wrap gap-1">
            {combo.blows.map((blow, i) => (
              <Presses key={i} of={PRESSES[blow] ?? []} />
            ))}
          </span>
        </button>
      </li>
    );
  };
  return (
    <div className="flex flex-col">
      <details open>
        <summary className={FOLD}>
          <Icon name="layers" size={18} />
          {t('combos')}
          <span className="ml-auto text-xs tabular-nums text-[var(--mw-text-muted)]">{t('combosDone', { count: combos.filter((c) => done.includes(c.id)).length, all: combos.length })}</span>
        </summary>
        <p className="pb-1 text-xs text-[var(--mw-text-muted)]">{t('combosHelp')}</p>
        <ul className="flex flex-col gap-0.5">{combos.map(row)}</ul>
      </details>
      <details>
        <summary className={FOLD}>
          <Icon name="duel" size={18} />
          {t('moves')}
        </summary>
        {PLACES.map((where) => (
          <section className="pb-2" key={where}>
            <h3 className="py-1 text-xs text-[var(--mw-text-muted)]">{t(`where.${where}`)}</h3>
            <ul>
              {COMMANDS[where]
                .filter(([blow]) => sheet.attacks[blow] && (where === 'stand' || !stand.has(blow)))
                .map(([blow, buttons, held], i) => line(blow, buttons | (held ? HELD[held] : 0), i))}
            </ul>
          </section>
        ))}
        <section className="pb-2">
          <h3 className="py-1 text-xs text-[var(--mw-text-muted)]">{t('where.again')}</h3>
          <ul>{AGAIN.map((blow) => line(blow, PRESSES[blow]?.[0] ?? 0, blow))}</ul>
        </section>
      </details>
    </div>
  );
}
