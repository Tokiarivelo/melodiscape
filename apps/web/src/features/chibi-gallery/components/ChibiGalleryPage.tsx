'use client';

import Link from 'next/link';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { AUTH_ROUTES, useSession, type SessionApi } from '@/features/auth';
import { Badge, Button, buttonClassName, FOCUS_RING, Panel, PanelHeader, Segmented, Skeleton } from '@/components/ui';
import { useT } from '@/i18n';
import { useMediaQuery } from '@/lib/use-media-query';
import type { ChibiSide } from '@/xr/chibi-viewer';
import type { ChibiGalleryApi, Generation, GenerationVersion } from '../api/chibi-gallery.api';
import { CHIBI_SIDES, CINEMA_BY_DEFAULT } from '../consts/chibi-gallery.consts';
import { useChibiGallery } from '../hooks/use-chibi-gallery';
import {
  readSelectionFromUrl,
  selectionLink,
  writeSelectionToUrl,
  type ChibiSelection,
} from '../lib/selection-url';
import { NO_PLACE, OWN_PLACE, placeUrlOf, rivalFor, rivalsOf, type Rival } from '../lib/rivals';
import { checkedPicks, dressRequest, readPicks, wardrobeOf, writePicks, type OutfitPicks, type Wardrobe } from '../lib/wardrobe';
import { ChibiStage } from './ChibiStage';
import { ChibiWardrobe } from './ChibiWardrobe';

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
 * The selection lives in the address (`?gen=<generation id>&version=<version id>&view=<side>&wear=<outfit>`, see `lib/selection-url`):
 * a link opens the same figurine at the same view; an unknown id falls back to the latest generation or version.
 */
export function ChibiGalleryPage({ api, sessionApi }: ChibiGalleryPageProps) {
  const t = useT('chibi');
  const gallery = useChibiGallery(api);
  const session = useSession(sessionApi);
  // Signed out: the API's 404 would read as a dead page, so point to the sign-in page instead.
  const signedOut = session.status === 'ready' && !session.user && gallery.status === 'error';
  const [selection, setSelection] = useState<ChibiSelection>(readSelectionFromUrl);
  const generation =
    gallery.generations.find((g) => g.id === selection.generation) ?? gallery.generations.at(-1) ?? null;
  const version = generation?.versions.find((v) => v.id === selection.version) ?? generation?.versions.at(-1) ?? null;
  const rivals = useMemo(() => rivalsOf(gallery.generations), [gallery.generations]);
  const wardrobe = useMemo(() => wardrobeOf(gallery.generations), [gallery.generations]);
  const wears = Boolean(version?.wearUrl);
  const wear = selection.wear;
  const picks = useMemo(() => (wears ? checkedPicks(readPicks(wear), wardrobe) : {}), [wears, wear, wardrobe]);
  const side: ChibiSide = selection.side ?? 'front';
  const resolved: ChibiSelection = { generation: generation?.id ?? null, version: version?.id ?? null, side, rival: selection.rival, wear: writePicks(picks) };

  // The address always names what is shown (ids resolved, defaults written), once the gallery is loaded.
  useEffect(() => {
    if (resolved.generation) writeSelectionToUrl(resolved);
  }, [resolved.generation, resolved.version, resolved.side, resolved.rival, resolved.wear]); // eslint-disable-line react-hooks/exhaustive-deps

  const choose = (patch: Partial<ChibiSelection>) => setSelection({ ...resolved, ...patch });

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
                <li id={`chibi-${g.id}`} key={g.id}>
                  <button
                    aria-current={g.id === generation.id ? 'true' : undefined}
                    className={`${ROW} ${g.id === generation.id ? 'bg-[var(--mw-surface-2)] text-[var(--mw-primary-text)]' : ''}`}
                    onClick={() => choose({ generation: g.id, version: null, wear: null })}
                    type="button"
                  >
                    <span className="font-mono tabular-nums text-[var(--mw-text-muted)]">{g.number}</span>
                    <span className="flex min-w-0 flex-1 flex-col">
                      <span className="truncate" title={g.title}>
                        {g.title}
                      </span>
                      <span className="truncate font-mono text-xs text-[var(--mw-text-muted)]" title={g.id}>
                        {g.id}
                      </span>
                    </span>
                    {!g.filesAvailable && <Badge>{t('noFiles')}</Badge>}
                  </button>
                </li>
              ))}
            </ul>
          </Panel>
          <GenerationView
            generation={generation}
            onPicks={(p) => choose({ wear: writePicks(p) })}
            onRival={(id) => choose({ rival: id })}
            onSide={(s) => choose({ side: s })}
            onVersion={(v) => choose({ version: v })}
            picks={picks}
            rival={rivalFor(rivals, generation.id, selection.rival)}
            rivals={rivals}
            side={side}
            version={version}
            wardrobe={wardrobe}
          />
        </div>
      )}
    </div>
  );
}

interface RivalProps {
  rivals: readonly Rival[];
  rival: Rival | null;
  onRival(id: string): void;
}

interface WearProps {
  wardrobe: Wardrobe;
  picks: OutfitPicks;
  onPicks(picks: OutfitPicks): void;
}

interface GenerationViewProps extends RivalProps, WearProps {
  generation: Generation;
  version: GenerationVersion | null;
  side: ChibiSide;
  onVersion(id: string): void;
  onSide(side: ChibiSide): void;
}

function GenerationView({ generation, version, side, onVersion, onSide, ...stage }: GenerationViewProps) {
  const t = useT('chibi');
  const versions = generation.versions;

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
        <ChibiId generation={generation.id} rival={null} side={side} version={version?.id ?? null} wear={writePicks(stage.picks)} />
        {generation.summary && <p className="text-sm">{generation.summary}</p>}
      </div>

      {!generation.filesAvailable && <p className="text-sm text-[var(--mw-text-muted)]">{t('filesMissing')}</p>}

      {versions.length > 1 && (
        <div className="max-w-full overflow-x-auto">
          <Segmented
            label={t('versions')}
            onChange={onVersion}
            options={versions.map((v) => ({ value: v.id, label: v.label }))}
            value={version?.id ?? ''}
          />
        </div>
      )}
      {version && <VersionView key={`${generation.id}/${version.id}`} generation={generation.id} onSide={onSide} side={side} version={version} {...stage} />}
    </section>
  );
}

interface VersionViewProps extends RivalProps, WearProps {
  generation: string;
  version: GenerationVersion;
  side: ChibiSide;
  onSide(side: ChibiSide): void;
}

function VersionView({ generation, version, side, onSide, rivals, rival, onRival, wardrobe, picks, onPicks }: VersionViewProps) {
  const t = useT('chibi');
  const [triangles, setTriangles] = useState<number | null>(null);
  const onTriangles = useCallback((count: number | null) => setTriangles(count), []);
  const [whole, setWhole] = useState(true);
  // On by itself only where a graphics card is likely; the user's choice wins.
  const strong = useMediaQuery(CINEMA_BY_DEFAULT, false);
  const [chosen, setChosen] = useState<boolean | null>(null);
  const [slow, setSlow] = useState(false);
  const [twos, setTwos] = useState(false);
  /** The light version of the duels in place of the full model, to compare them in the same light. */
  const [fight, setFight] = useState(false);
  const shown = fight && version.fightUrl ? version.fightUrl : version.modelUrl;
  const cinema = chosen ?? strong;
  const own = version.placeUrl ?? null;
  const [placeOf, setPlaceOf] = useState(OWN_PLACE);
  const place = placeUrlOf(rivals, own, placeOf);
  const places = rivals.filter((r) => r.place !== null && r.place !== own);
  const onCinemaLost = useCallback(() => {
    setChosen(false);
    setSlow(true);
  }, []);
  // The light body is one piece: it wears its own clothes only.
  const light = shown !== version.modelUrl;
  const dress = useMemo(() => (light ? null : dressRequest(version.wearUrl ?? null, picks, wardrobe)), [light, version.wearUrl, picks, wardrobe]);
  const metrics = [
    ...version.metrics,
    ...(version.modelUrl && triangles !== null ? [{ label: t('triangles'), value: triangles.toLocaleString() }] : []),
  ];

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_300px]">
        {shown ? (
          <Panel
            header={
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--mw-border)] p-2">
                <span className="px-1 text-sm font-medium">{t('model')}</span>
                <div className="flex flex-wrap items-center gap-2">
                  {(own !== null || places.length > 0) && (
                    <label className="flex items-center gap-2 text-sm text-[var(--mw-text-muted)]">
                      {t('place')}
                      <select className="h-8 rounded-[var(--mw-r-sm)] border border-[var(--mw-border-strong)] bg-[var(--mw-surface)] px-2 text-[var(--mw-text)] max-sm:h-11" onChange={(e) => setPlaceOf(e.target.value)} value={placeOf}>
                        <option value={OWN_PLACE}>{own ? t('placeOwn') : t('placeStudio')}</option>
                        {own && <option value={NO_PLACE}>{t('placeStudio')}</option>}
                        {places.map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.title}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  {version.fightUrl && (
                    <Button aria-pressed={fight} className="max-sm:h-11 aria-pressed:border-[var(--mw-primary)] aria-pressed:text-[var(--mw-primary-text)]" onClick={() => setFight(!fight)} size="sm" title={t('fightHint')} variant={fight ? 'secondary' : 'ghost'}>
                      {t('fight')}
                    </Button>
                  )}
                  {cinema && version.wearUrl && (
                    <Button aria-pressed={twos} className="max-sm:h-11 aria-pressed:border-[var(--mw-primary)] aria-pressed:text-[var(--mw-primary-text)]" onClick={() => setTwos(!twos)} size="sm" title={t('twosHint')} variant={twos ? 'secondary' : 'ghost'}>
                      {t('twos')}
                    </Button>
                  )}
                  <Button
                    aria-pressed={cinema}
                    className="max-sm:h-11 aria-pressed:border-[var(--mw-primary)] aria-pressed:text-[var(--mw-primary-text)]"
                    onClick={() => {
                      setSlow(false);
                      setChosen(!cinema);
                    }}
                    size="sm"
                    title={t('cinemaHint')}
                    variant={cinema ? 'secondary' : 'ghost'}
                  >
                    {t('cinema')}
                  </Button>
                  <Segmented
                    label={t('views')}
                    onChange={onSide}
                    options={CHIBI_SIDES.map((s) => ({ value: s, label: t(`side.${s}`) }))}
                    value={side}
                  />
                </div>
                {slow && (
                  <p className="w-full px-1 text-xs text-[var(--mw-text-muted)]" role="status">
                    {t('cinemaLost')}
                  </p>
                )}
              </div>
            }
            label={t('model')}
          >
            <div className="h-[56dvh] min-h-[320px] lg:h-[520px]">
              <ChibiStage cinema={cinema} detail={light ? null : (version.detailUrl ?? null)} dress={dress} onCinemaLost={onCinemaLost} onDressed={setWhole} onRival={onRival} onTriangles={onTriangles} place={place} rival={rival} rivals={rivals} side={side} twos={twos} url={shown} yaw={version.yaw} />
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

      {version.modelUrl && version.wearUrl && !light && <ChibiWardrobe id={generation} onPicks={onPicks} picks={picks} wardrobe={wardrobe} whole={whole} />}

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

/** The figurine's id (`<generation>/<version>`, the address's `gen` and `version`) and a button copying its link. */
function ChibiId({ generation, version, side, rival, wear }: ChibiSelection & { generation: string }) {
  const t = useT('chibi');
  const [copied, setCopied] = useState(false);
  const id = version ? `${generation}/${version}` : generation;
  const copy = () => {
    void navigator.clipboard?.writeText(selectionLink({ generation, version, side, rival, wear })).then(
      () => setCopied(true),
      () => setCopied(false),
    );
  };
  return (
    <p className="flex flex-wrap items-center gap-2 text-xs">
      <span className="text-[var(--mw-text-muted)]">{t('idLabel')}</span>
      <code className="rounded-[var(--mw-r-sm)] bg-[var(--mw-surface-2)] px-2 py-0.5 font-mono" data-chibi-id={id}>
        {id}
      </code>
      <Button className="max-sm:h-10" onClick={copy} size="sm" variant="ghost">
        {t('copyLink')}
      </Button>
      <span aria-live="polite" className="text-[var(--mw-text-muted)]">
        {copied ? t('linkCopied') : ''}
      </span>
    </p>
  );
}
