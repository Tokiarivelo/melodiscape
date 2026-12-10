'use client';

import Link from 'next/link';
import { Badge } from '@/components/ui/Badge';
import { Button, buttonClassName } from '@/components/ui/Button';
import { Ghost } from '@/components/ui/Ghost';
import { Skeleton } from '@/components/ui/Skeleton';
import { useLocale, useT } from '@/i18n';
import { FORGE_CATALOG, FORGE_ROUTE, SIGN_IN_ROUTE, placeHref, replayHref } from '../consts/forge.consts';
import { useCollection, type CollectionApi } from '../hooks/use-collection';

/** `/forge/collection`: the objects the signed-in user kept from the forge, newest first (spec 18 task 9.3). */
export function CollectionPage({ api }: { api?: CollectionApi }) {
  const t = useT('forge');
  const { locale } = useLocale();
  const { status, items, errorCode, removing, remove, retry } = useCollection(api);
  const date = new Intl.DateTimeFormat(locale, { dateStyle: 'medium' });

  return (
    <main className="mx-auto flex min-h-dvh w-full max-w-5xl flex-col gap-4 p-4 sm:p-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">{t('collection.title')}</h1>
        <Link href={FORGE_ROUTE} className={buttonClassName({ variant: 'primary' })}>
          {t('collection.forgeMore')}
        </Link>
      </header>

      {status === 'loading' && (
        <ul aria-busy="true" aria-label={t('collection.loading')} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <li key={i}>
              <Skeleton className="h-36 rounded-[var(--mw-r-md)]" />
            </li>
          ))}
        </ul>
      )}

      {status === 'signedOut' && (
        <section className="flex flex-col items-center gap-3 py-12 text-center">
          <Ghost mood="asleep" size={64} />
          <p>{t('collection.signedOut')}</p>
          <Link href={SIGN_IN_ROUTE} className={buttonClassName()}>
            {t('collection.signIn')}
          </Link>
        </section>
      )}

      {status === 'error' && (
        <div role="alert" className="flex flex-wrap items-center gap-3 text-[var(--mw-danger)]">
          <p>{t.error(errorCode)}</p>
          <Button size="sm" onClick={retry}>
            {t('collection.retry')}
          </Button>
        </div>
      )}

      {status === 'ready' && items.length === 0 && (
        <section className="flex flex-col items-center gap-3 py-12 text-center">
          <Ghost mood="idle" size={64} />
          <p>{t('collection.empty')}</p>
        </section>
      )}

      {status === 'ready' && errorCode && (
        <p role="alert" className="text-sm text-[var(--mw-danger)]">
          {t.error(errorCode)}
        </p>
      )}

      {status === 'ready' && items.length > 0 && (
        <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => {
            const entry = FORGE_CATALOG.find((e) => e.id === item.objectId);
            return (
              <li
                key={item.id}
                className="flex flex-col gap-2 rounded-[var(--mw-r-md)] border border-[var(--mw-border)] bg-[var(--mw-surface)] p-3"
              >
                <div className="flex items-center gap-2">
                  {/* The rim colour is the object's own data colour, not a UI colour. */}
                  <span aria-hidden className="size-3 shrink-0 rounded-full" style={{ background: item.rim }} />
                  <h2 className="truncate font-semibold" title={item.title}>
                    {item.title}
                  </h2>
                </div>
                <p className="flex flex-wrap items-center gap-2 text-xs text-[var(--mw-text-muted)]">
                  {entry && <Badge>{t(entry.name)}</Badge>}
                  <Badge tone="secondary">{t(`family.${item.family}`)}</Badge>
                </p>
                <p className="truncate text-sm" title={item.songTitle}>
                  {t('collection.fromSong', { song: item.songTitle })}
                </p>
                <p className="text-xs text-[var(--mw-text-muted)]">{date.format(new Date(item.createdAt))}</p>
                <div className="mt-auto flex flex-wrap gap-2 pt-1">
                  {entry && (
                    <Link href={replayHref(entry.id)} className={buttonClassName({ size: 'sm' })}>
                      {t('collection.replay')}
                    </Link>
                  )}
                  {entry && placeHref(entry.id) && (
                    <Link
                      href={placeHref(entry.id)!}
                      className={buttonClassName({ size: 'sm' })}
                      aria-label={t('placeLabel', { title: item.title })}
                    >
                      {t('place')}
                    </Link>
                  )}
                  <Button
                    size="sm"
                    variant="ghost"
                    busy={removing === item.id}
                    onClick={() => remove(item.id)}
                    aria-label={t('collection.removeLabel', { title: item.title })}
                  >
                    {t('collection.remove')}
                  </Button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </main>
  );
}
