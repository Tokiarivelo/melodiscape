'use client';

import type { ReactNode } from 'react';
import { Button, FOCUS_RING, Skeleton } from '@/components/ui';
import { MAKING_GROUPS, MAKING_OBJECTS, makingObject } from '@/engine/making/objects';
import { useT } from '@/i18n';
import { useSongCast } from '../hooks/use-cast';
import { thumbnailOf } from '../consts/making.consts';
import type { Make } from '../lib/make';
import { shortName } from '../lib/short-name';

interface MakeChoicesProps {
  make: Make;
  onChoose(make: Make): void;
  /** `strip`: one row that scrolls sideways, over the player; `grid`: a page of cards. */
  layout: 'strip' | 'grid';
}

function Card({ title, picture, chosen, strip, onClick }: { title: string; picture: string | null | undefined; chosen: boolean; strip: boolean; onClick(): void }) {
  return (
    <button
      type="button"
      aria-pressed={chosen}
      onClick={onClick}
      className={`overflow-hidden rounded-[var(--mw-r-md)] border-2 bg-[var(--mw-surface-2)] text-left ${strip ? 'w-24 shrink-0' : 'w-full'} ${
        chosen ? 'border-[var(--mw-primary)]' : 'border-transparent hover:border-[var(--mw-border-strong)]'
      } ${FOCUS_RING}`}
    >
      {picture ? (
        // eslint-disable-next-line @next/next/no-img-element -- small same-origin picture
        <img src={picture} alt="" width={320} height={240} loading="lazy" className="aspect-[4/3] w-full object-cover" />
      ) : (
        <span className="block aspect-[4/3] w-full" />
      )}
      <span className={`block truncate px-2 py-1 ${strip ? 'text-xs' : 'text-sm font-medium'}`} title={title}>
        {title}
      </span>
    </button>
  );
}

/** The characters or the objects a song can make, as cards. */
export function MakeChoices({ make, onChoose, layout }: MakeChoicesProps) {
  const t = useT('making');
  const strip = layout === 'strip';
  const cast = useSongCast(make.kind === 'chibi');
  const row = strip ? 'flex gap-2' : 'grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5';
  const group = (key: string, title: string, cards: ReactNode) => (
    <section key={key} aria-label={title} className={strip ? 'shrink-0' : 'space-y-2'}>
      {strip ? <p className="sticky left-0 w-max pb-1 text-xs text-[var(--mw-text-muted)]">{title}</p> : <h2 className="text-lg font-semibold">{title}</h2>}
      <div className={row}>{cards}</div>
    </section>
  );

  if (make.kind === 'chibi' && cast.status === 'error') {
    return (
      <div role="alert" className="flex flex-wrap items-center gap-3 text-sm">
        <span>{t('castFailed')}</span>
        <Button variant="secondary" size="sm" onClick={cast.retry}>
          {t('retry')}
        </Button>
      </div>
    );
  }
  const chosenMember = cast.members.find((m) => m.id === make.id) ?? cast.members[0];
  const chosenObject = makingObject(make.id).id;
  return (
    <div className={strip ? 'flex gap-5 overflow-x-auto overscroll-x-contain pb-1' : 'space-y-6'}>
      {make.kind === 'chibi'
        ? group(
            'cast',
            t('group.cast'),
            cast.status === 'loading'
              ? Array.from({ length: strip ? 4 : 5 }, (_, i) => <Skeleton key={i} className={strip ? 'h-[6.25rem] w-24 shrink-0' : 'aspect-[4/3] w-full'} />)
              : cast.members.map((m) => (
                  <Card key={m.id} title={shortName(m)} picture={m.portraitUrl} chosen={m === chosenMember} strip={strip} onClick={() => onChoose({ kind: 'chibi', id: m.id })} />
                )),
          )
        : MAKING_GROUPS.map((g) =>
            group(
              g,
              t(`group.${g}`),
              MAKING_OBJECTS.filter((o) => o.group === g).map((o) => (
                <Card key={o.id} title={t(`object.${o.id}`)} picture={thumbnailOf(o.id)} chosen={o.id === chosenObject} strip={strip} onClick={() => onChoose({ kind: 'object', id: o.id })} />
              )),
            ),
          )}
    </div>
  );
}
