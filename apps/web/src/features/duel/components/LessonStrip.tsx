'use client';

import { useSyncExternalStore } from 'react';
import { Button, Icon, IconButton } from '@/components/ui';
import { PRESSES } from '@/engine/duel/combos';
import { useT } from '@/i18n';
import type { Lesson } from '../lib/lesson';
import { Presses } from './Presses';

/** The combo that is being learnt: its buttons light up one after the other as its blows touch. */
export function LessonStrip({ lesson }: { lesson: Lesson }) {
  const t = useT('duel');
  const { combo, at, shows, won } = useSyncExternalStore(lesson.subscribe, lesson.now, lesson.now);
  if (!combo) return null;
  const { combos } = lesson;
  // The keys of the fight must not press a button that was clicked.
  const press = (what: () => void) => (e: { currentTarget: HTMLElement }) => {
    e.currentTarget.blur();
    what();
  };
  return (
    <section aria-label={t('combos')} className="flex flex-col items-center gap-1.5 [@media(max-height:480px)]:grid [@media(max-height:480px)]:grid-cols-[1fr_auto] [@media(max-height:480px)]:gap-x-3 [@media(max-height:480px)]:gap-y-1">
      <p className="text-sm" role="status">
        <strong>{t(`combo.${combo.id}` as 'combo.plain')}</strong>{' '}
        <span className={won ? 'font-semibold text-[var(--mw-primary-text)]' : 'text-xs text-[var(--mw-text-muted)]'}>{t(won ? 'comboWon' : shows ? 'comboShows' : combo.from === 'parry' ? 'comboParry' : combo.from === 'counter' ? 'comboCounter' : 'comboYours')}</span>
      </p>
      <ol className="flex max-w-full flex-wrap justify-center gap-1">
        {combo.blows.map((blow, i) => (
          <li key={i}>
            <Presses lit={i < at} of={PRESSES[blow] ?? []} />
          </li>
        ))}
      </ol>
      <div className="pointer-events-auto flex items-center gap-1 [@media(max-height:480px)]:col-start-2 [@media(max-height:480px)]:row-span-2 [@media(max-height:480px)]:row-start-1">
        <Button className="h-11" onClick={press(() => lesson.show())} variant="ghost">
          <Icon name="play" size={16} />
          {t('comboShow')}
        </Button>
        <IconButton label={t('comboNext')} onClick={press(() => lesson.choose(combos[(combos.indexOf(combo) + 1) % combos.length]!))} size="lg">
          <Icon name="next" size={16} />
        </IconButton>
        <IconButton label={t('comboStop')} onClick={press(() => lesson.choose(null))} size="lg">
          <Icon name="close" size={16} />
        </IconButton>
      </div>
    </section>
  );
}
