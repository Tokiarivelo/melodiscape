'use client';

import Link from 'next/link';
import { useCallback, useState } from 'react';
import { AUTH_ROUTES, useSession, type SessionApi } from '@/features/auth';
import { Badge, buttonClassName, FOCUS_RING, Panel, PanelHeader, Segmented, Skeleton } from '@/components/ui';
import { useT } from '@/i18n';
import type { ChibiSide } from '@/xr/chibi-viewer';
import type { ChibiGalleryApi, Generation, GenerationVersion } from '../api/chibi-gallery.api';
import { CHIBI_SIDES } from '../consts/chibi-gallery.consts';
import { useChibiGallery } from '../hooks/use-chibi-gallery';
import { ChibiStage } from './ChibiStage';

interface ChibiGalleryPageProps {
  /** Injected in tests. */
  api?: ChibiGalleryApi;
  sessionApi?: SessionApi;
}

const ROW =
  `flex w-full items-center gap-3 rounded-[var(--mw-r-sm)] px-3 py-2 text-left text-sm min-h-11 hover:bg-[var(--mw-surface-2)] ${FOCUS_RING}`;

/**
 * Moderators' gallery of the chibi figurine generations: a list of generations, then for the chosen one its versions,
 * the 3D model on a studio stage with fixed views, its scores and notes, and the comparison images.
 * Everything comes from `/api/admin/chibi`, which answers 404 to anyone who is not a moderator.
 */
export function ChibiGalleryPage({ api, sessionApi }: ChibiGalleryPageProps) {
  const t = useT('chibi');
  const gallery = useChibiGallery(api);
  const session = useSession(sessionApi);
  // Signed out: the API's 404 would read as a dead page, so point to the sign-in page instead.
  const signedOut = session.status === 'ready' && !session.user && gallery.status === 'error';
  const [chosen, setChosen] = useState<string | null>(null);
  const generation = gallery.generations.find((g) => g.id === chosen) ?? gallery.generations.at(-1) ?? null;

  return (
    <div className="flex flex-col gap-4">
      <header className="flex flex-col gap-1">
        <h1 className="text-2xl font-semibold">{t('title')}</h1>
        <p className="text-sm text-[var(--mw-text-muted)]">{t('intro')}</p>
      </header>

      {gallery.status === 'loading' && (
        <div aria-busy="true" className="grid gap-4 lg:grid-cols-[260px_minmax(0,1fr)]" role="status">
          <span className="sr-only">{t('loading')}</span>
          <Skeleton className="h-64" />
          <Skeleton className="h-[420px]" />
        </div>
      )}
      {signedOut && (
        <div className="flex flex-col items-start gap-3">
          <p>{t('signInNeeded')}</p>
          <Link className={buttonClassName({ variant: 'primary' })} href={AUTH_ROUTES.signIn}>
            {t('signIn')}
          </Link>
        </div>
      )}
      {gallery.status === 'error' && !signedOut && (
        <p className="text-[var(--mw-danger)]" role="alert">
          {t.error(gallery.errorKey ?? 'UNKNOWN')}
        </p>
      )}
      {gallery.status === 'ready' && gallery.generations.length === 0 && <p>{t('empty')}</p>}

      {gallery.status === 'ready' && generation && (
        <div className="grid gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
          <Panel header={<PanelHeader title={t('generations')} />} label={t('generations')}>
            <ul className="flex flex-col gap-1 p-2">
              {gallery.generations.map((g) => (
                <li key={g.id}>
                  <button
                    aria-current={g.id === generation.id ? 'true' : undefined}
                    className={`${ROW} ${g.id === generation.id ? 'bg-[var(--mw-surface-2)] text-[var(--mw-primary-text)]' : ''}`}
                    onClick={() => setChosen(g.id)}
                    type="button"
                  >
                    <span className="font-mono tabular-nums text-[var(--mw-text-muted)]">{g.number}</span>
                    <span className="min-w-0 flex-1 truncate" title={g.title}>
                      {g.title}
                    </span>
                    {!g.filesAvailable && <Badge>{t('noFiles')}</Badge>}
                  </button>
                </li>
              ))}
            </ul>
          </Panel>
          <GenerationView generation={generation} key={generation.id} />
        </div>
      )}
    </div>
  );
}

function GenerationView({ generation }: { generation: Generation }) {
  const t = useT('chibi');
  const versions = generation.versions;
  const [versionId, setVersionId] = useState(versions.at(-1)?.id ?? '');
  const version = versions.find((v) => v.id === versionId) ?? versions.at(-1) ?? null;

  return (
    <section aria-labelledby="chibi-generation" className="flex min-w-0 flex-col gap-4">
      <div className="flex flex-col gap-2">
        <h2 className="text-lg font-semibold" id="chibi-generation">
          {t('generationTitle', { number: generation.number, title: generation.title })}
        </h2>
        <p className="flex flex-wrap items-center gap-2 text-xs text-[var(--mw-text-muted)]">
          <span>{generation.date}</span>
          <span aria-hidden="true">·</span>
          <span>{generation.method}</span>
          <Badge tone="danger">{generation.rights}</Badge>
        </p>
        {generation.summary && <p className="text-sm">{generation.summary}</p>}
      </div>

      {!generation.filesAvailable && <p className="text-sm text-[var(--mw-text-muted)]">{t('filesMissing')}</p>}

      {versions.length > 1 && (
        <div className="max-w-full overflow-x-auto">
          <Segmented
            label={t('versions')}
            onChange={setVersionId}
            options={versions.map((v) => ({ value: v.id, label: v.label }))}
            value={version?.id ?? ''}
          />
        </div>
      )}
      {version && <VersionView version={version} key={`${generation.id}/${version.id}`} />}
    </section>
  );
}

function VersionView({ version }: { version: GenerationVersion }) {
  const t = useT('chibi');
  const [side, setSide] = useState<ChibiSide>('front');
  const [triangles, setTriangles] = useState<number | null>(null);
  const onTriangles = useCallback((count: number | null) => setTriangles(count), []);
  const metrics = [
    ...version.metrics,
    ...(version.modelUrl && triangles !== null ? [{ label: t('triangles'), value: triangles.toLocaleString() }] : []),
  ];

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_300px]">
        {version.modelUrl ? (
          <Panel
            header={
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--mw-border)] p-2">
                <span className="px-1 text-sm font-medium">{t('model')}</span>
                <Segmented
                  label={t('views')}
                  onChange={setSide}
                  options={CHIBI_SIDES.map((s) => ({ value: s, label: t(`side.${s}`) }))}
                  value={side}
                />
              </div>
            }
            label={t('model')}
          >
            <div className="h-[56dvh] min-h-[320px] lg:h-[520px]">
              <ChibiStage onTriangles={onTriangles} side={side} url={version.modelUrl} yaw={version.yaw} />
            </div>
          </Panel>
        ) : (
          <p className="text-sm text-[var(--mw-text-muted)]">{t('noModel')}</p>
        )}
        <Panel header={<PanelHeader title={version.label} />} label={version.label}>
          <dl className="flex flex-col gap-2 p-3 text-sm">
            {metrics.map((m) => (
              <div className="flex justify-between gap-3 border-b border-[var(--mw-border)] pb-2" key={m.label}>
                <dt className="text-[var(--mw-text-muted)]">{m.label}</dt>
                <dd className="text-right font-mono tabular-nums">{m.value}</dd>
              </div>
            ))}
          </dl>
          {version.note && <p className="px-3 pb-3 text-sm text-[var(--mw-text-muted)]">{version.note}</p>}
          {version.modelUrl && (
            <p className="px-3 pb-3">
              <a className={`text-sm underline ${FOCUS_RING}`} download href={version.modelUrl}>
                {t('download')}
              </a>
            </p>
          )}
        </Panel>
      </div>

      {version.images.map((image) => (
        <figure className="flex flex-col gap-2" key={image.url}>
          <figcaption className="text-sm font-medium">{image.caption}</figcaption>
          <a
            className={`block overflow-x-auto rounded-[var(--mw-r-md)] border border-[var(--mw-border)] ${FOCUS_RING}`}
            href={image.url}
            rel="noreferrer"
            target="_blank"
          >
            {/* eslint-disable-next-line @next/next/no-img-element -- private, cookie-guarded API image: no Next optimiser */}
            <img alt={image.caption} className="block h-auto w-full min-w-[640px]" loading="lazy" src={image.url} />
          </a>
        </figure>
      ))}
    </div>
  );
}
