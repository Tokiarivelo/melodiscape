'use client';

import Link from 'next/link';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { compileBuildTimeline } from '@/engine/forge/build';
import { compileForgeTimeline } from '@/engine/forge/timeline';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { IconButton } from '@/components/ui/IconButton';
import { Segmented } from '@/components/ui/Segmented';
import { Skeleton } from '@/components/ui/Skeleton';
import { Timecode } from '@/components/ui/Timecode';
import { DEMO_SONG } from '@/features/player';
import { useT } from '@/i18n';
import { parseQuality } from '@/xr/quality-tier';
import {
  COLLECTION_ROUTE,
  DEFAULT_FORGE_OBJECT,
  FORGE_CATALOG,
  LIBRARY_ROUTE,
  SIGN_IN_ROUTE,
  SEEK_STEP_SEC,
  isForgeObject,
  placeHref,
  stageKey,
  type ForgeObjectId,
} from '../consts/forge.consts';
import { requestForgePlan, saveToCollection } from '../api/forge.api';
import { ApiError } from '@/lib/api-error';
import { useForgeAudio } from '../hooks/use-forge-audio';
import { useForgeField } from '../hooks/use-forge-field';
import { buildObjectOf, mechanicsOf } from '../lib/build-objects';
import { downloadUrl } from '../lib/download';
import type { ForgeStage, XrMode } from '@/xr/forge/forge-stage';
import { ForgeCanvas, type ForgeMaking } from './ForgeCanvas';
import { StageBar } from './StageBar';

/** Rim light colour when no plan chose one (the forge stage default). */
const DEFAULT_RIM = '#58f0a0';

const FOCUS =
  'focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-focus)]';

/** `/forge`: the demo song carves a block into a figure on a pedestal (spec 18 phase 1). */
export function ForgePage({
  quality: qualityParam = null,
  object: objectParam = null,
}: {
  quality?: string | null;
  object?: string | null;
}) {
  const t = useT('forge');
  const [objectId, setObjectId] = useState<ForgeObjectId>(isForgeObject(objectParam) ? objectParam : DEFAULT_FORGE_OBJECT);
  const entry = FORGE_CATALOG.find((e) => e.id === objectId)!;
  const [stageApi, setStageApi] = useState<ForgeStage | null>(null);
  const [exporting, setExporting] = useState(false);
  const snapshot = useCallback(() => {
    if (stageApi) downloadUrl(stageApi.snapshot(), `${objectId}.png`);
  }, [stageApi, objectId]);
  const exportGlb = useCallback(() => {
    if (!stageApi) return;
    setExporting(true);
    stageApi
      .exportGlb()
      .then((buffer) => {
        const url = URL.createObjectURL(new Blob([buffer], { type: 'model/gltf-binary' }));
        downloadUrl(url, `${objectId}.glb`);
        URL.revokeObjectURL(url);
      })
      .catch((error: unknown) => console.error('[forge] export failed', error))
      .finally(() => setExporting(false));
  }, [stageApi, objectId]);
  const exportStl = useCallback(() => {
    const buffer = stageApi?.exportStl(entry.family);
    if (!buffer) return;
    const url = URL.createObjectURL(new Blob([buffer], { type: 'model/stl' }));
    downloadUrl(url, `${objectId}.stl`);
    URL.revokeObjectURL(url);
  }, [stageApi, objectId, entry.family]);
  const [plan, setPlan] = useState<{ title: string; rim: string; by: string } | null>(null);
  const [planState, setPlanState] = useState<'idle' | 'busy' | 'error'>('idle');
  const choose = useCallback(() => {
    setPlanState('busy');
    requestForgePlan(DEMO_SONG.analysis)
      .then((p) => {
        setObjectId(p.objectId);
        setPlan({
          title: p.title,
          rim: p.rim,
          by: p.provider === 'muse' ? t('chosenByMuse', { model: p.model }) : t('chosenByMood'),
        });
        setPlanState('idle');
      })
      // The demo never breaks: the current object stays and a short message says why.
      .catch(() => setPlanState('error'));
  }, []);
  const [saved, setSaved] = useState<{
    objectId: ForgeObjectId;
    status: 'idle' | 'busy' | 'saved' | 'signedOut' | 'error';
    code?: string;
  }>({ objectId, status: 'idle' });
  // A save belongs to the object it kept: picking another object shows the button again.
  const saveState = saved.objectId === objectId ? saved : { objectId, status: 'idle' as const, code: undefined };
  const keep = useCallback(() => {
    const setSaveState = (state: Omit<typeof saved, 'objectId'>) => setSaved({ objectId, ...state });
    setSaveState({ status: 'busy' });
    saveToCollection({
      objectId,
      family: entry.family,
      title: (plan?.title ?? t(entry.name)).slice(0, 40),
      rim: plan?.rim ?? DEFAULT_RIM,
      blockMaterial: 'stone',
      seed: 0,
      songId: null,
      songTitle: DEMO_SONG.title.slice(0, 120),
    })
      .then(() => setSaveState({ status: 'saved' }))
      .catch((e: unknown) => {
        if (e instanceof ApiError && e.status === 401) setSaveState({ status: 'signedOut' });
        else setSaveState({ status: 'error', code: e instanceof ApiError ? e.code : 'UNKNOWN' });
      });
  }, [objectId, entry, plan, t]);
  // VR tabletop (task 9.4): offered only when the browser has a WebXR session to give.
  const [xrMode, setXrMode] = useState<XrMode | null>(null);
  const [xrError, setXrError] = useState(false);
  useEffect(() => {
    let alive = true;
    void import('@/xr/forge/forge-stage')
      .then(({ bestXrMode }) => bestXrMode())
      .then((mode) => alive && setXrMode(mode))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, []);
  const enterXr = useCallback(() => {
    if (!stageApi || !xrMode) return;
    setXrError(false);
    stageApi.enterXr(xrMode, entry.family).catch(() => setXrError(true));
  }, [stageApi, xrMode, entry]);
  const load = useForgeField(entry.family === 'sculpt' ? objectId : null);
  const audio = useForgeAudio();
  const [stageIndex, setStageIndex] = useState(0);
  const [now, setNow] = useState(0);
  const quality = parseQuality(qualityParam) ?? 'high';
  const { analysis } = DEMO_SONG;
  const buildObject = useMemo(() => (entry.family === 'sculpt' ? null : buildObjectOf(entry.id)), [entry]);
  const sculptTimeline = useMemo(() => compileForgeTimeline(analysis), [analysis]);
  const buildTimeline = useMemo(
    () => (buildObject ? compileBuildTimeline(analysis, buildObject) : null),
    [analysis, buildObject],
  );
  const timeline = buildTimeline ?? sculptTimeline;
  const making = useMemo<ForgeMaking | null>(() => {
    if (buildObject && buildTimeline) {
      return { kind: 'build', object: buildObject, timeline: buildTimeline, analysis, mechanics: mechanicsOf(entry.id) };
    }
    if (load.status !== 'ready') return null;
    return {
      kind: 'sculpt',
      field: load.field,
      timeline: sculptTimeline,
      modelUrl: entry.model ? `/forge/${objectId}/model.glb` : null,
    };
  }, [buildObject, buildTimeline, load, sculptTimeline, entry, objectId, analysis]);
  const status = buildObject ? 'ready' : load.status;
  const { clock, toggle, seek } = audio;

  const onKey = useCallback(
    (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.code === 'Space') {
        e.preventDefault();
        toggle();
      } else if (e.key === 'v' || e.key === 'V') {
        enterXr();
      } else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        const step = (e.shiftKey ? 3 : 1) * SEEK_STEP_SEC * (e.key === 'ArrowRight' ? 1 : -1);
        seek((clock?.now() ?? 0) + step);
      }
    },
    [toggle, seek, clock, enterXr],
  );
  useEffect(() => {
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onKey]);

  return (
    <main className="relative h-dvh w-full overflow-hidden bg-[var(--mw-bg)] text-[var(--mw-text)]">
      {making && (
        <ForgeCanvas
          making={making}
          rim={plan?.rim ?? null} clock={clock} quality={quality} onStage={setStageIndex} onSecond={setNow} onReady={setStageApi} />
      )}
      {status === 'loading' && <Skeleton className="absolute inset-0" />}
      {status === 'error' && (
        <p role="alert" className="absolute inset-x-4 top-24 text-center text-[var(--mw-danger)]">
          {t('loadError')}
        </p>
      )}

      <header className="absolute inset-x-0 top-0 flex items-center gap-3 p-3 pt-[max(0.75rem,env(safe-area-inset-top))]">
        <Link href={LIBRARY_ROUTE} className={`rounded-full px-3 py-2 text-sm hover:bg-[var(--mw-surface-2)] ${FOCUS}`}>
          {t('back')}
        </Link>
        <div className="min-w-0">
          <h1 className="truncate text-lg font-semibold" title={t('title')}>
            {t('title')}
          </h1>
          <p className="flex min-w-0 items-center gap-2 text-xs text-[var(--mw-text-muted)]">
            <span className="truncate">{plan?.title ?? t('subtitle', { song: DEMO_SONG.title })}</span>
            {plan && <Badge tone="secondary">{plan.by}</Badge>}
          </p>
        </div>
        <div className="ml-auto flex max-w-[60%] items-center gap-2 overflow-x-auto">
          <Button size="sm" busy={planState === 'busy'} disabled={planState === 'busy'} onClick={choose}>
            {t('aiChoose')}
          </Button>
          <Segmented
            label={t('object')}
            value={objectId}
            onChange={setObjectId}
            options={FORGE_CATALOG.map((e) => ({ value: e.id, label: t(e.name) }))}
          />
        </div>
      </header>

      {planState === 'error' && (
        <p role="alert" className="absolute inset-x-4 top-20 text-center text-sm text-[var(--mw-danger)]">
          {t('aiError')}
        </p>
      )}
      <section
        aria-label={t('transport')}
        className="absolute inset-x-2 bottom-2 flex flex-col gap-2 rounded-[var(--mw-r-md)] border border-[var(--mw-border)] bg-[var(--mw-surface)] p-2 pb-[max(0.5rem,env(safe-area-inset-bottom))] sm:inset-x-4 sm:bottom-4"
      >
        <div className="flex items-center gap-2">
          <IconButton
            label={audio.playing ? t('pause') : t('play')}
            variant="filled"
            size="lg"
            disabled={!audio.ready}
            aria-busy={!audio.ready}
            onClick={toggle}
          >
            <Icon name={audio.playing ? 'pause' : 'play'} />
          </IconButton>
          <p aria-live="polite" className="min-w-0 flex-1 truncate text-sm">
            {t('nowStage', { stage: t(stageKey(timeline.stages[stageIndex]?.id ?? 'block')) })}
          </p>
          <span className="font-mono text-xs tabular-nums text-[var(--mw-text-muted)]">
            <Timecode seconds={now} label={t('elapsed')} /> / <Timecode seconds={audio.duration} label={t('total')} />
          </span>
        </div>
        <StageBar timeline={timeline} current={stageIndex} onSeek={seek} />
        <div className="flex flex-wrap items-center justify-end gap-2">
          <p aria-live="polite" className="mr-auto min-w-0 truncate text-xs text-[var(--mw-text-muted)]">
            {saveState.status === 'saved' && (
              <Link href={COLLECTION_ROUTE} className={`underline ${FOCUS}`}>
                {t('saved')}
              </Link>
            )}
            {saveState.status === 'signedOut' && (
              <Link href={SIGN_IN_ROUTE} className={`underline ${FOCUS}`}>
                {t('saveSignIn')}
              </Link>
            )}
          </p>
          {saveState.status === 'error' && (
            <p role="alert" className="text-xs text-[var(--mw-danger)]">
              {t.error(saveState.code)}
            </p>
          )}
          <Button size="sm" variant="primary" busy={saveState.status === 'busy'} disabled={saveState.status === 'saved'} onClick={keep}>
            {t('save')}
          </Button>
          <Link href={COLLECTION_ROUTE} className={`rounded-full px-3 py-1.5 text-sm hover:bg-[var(--mw-surface-2)] ${FOCUS}`}>
            {t('collection.link')}
          </Link>
          {placeHref(objectId) && (
            <Link href={placeHref(objectId)!} className={`rounded-full px-3 py-1.5 text-sm hover:bg-[var(--mw-surface-2)] ${FOCUS}`}>
              {t('place')}
            </Link>
          )}
          {xrMode && (
            <Button size="sm" disabled={!stageApi} onClick={enterXr} aria-keyshortcuts="V">
              {t(xrMode === 'immersive-ar' ? 'enterMr' : 'enterVr')}
            </Button>
          )}
          {xrError && (
            <p role="alert" className="text-xs text-[var(--mw-danger)]">
              {t('xrError')}
            </p>
          )}
          <Button size="sm" disabled={!stageApi} onClick={snapshot}>
            {t('snapshot')}
          </Button>
          <Button size="sm" disabled={!stageApi || exporting} busy={exporting} onClick={exportGlb}>
            {t('exportGlb')}
          </Button>
          <Button size="sm" disabled={!stageApi} onClick={exportStl} title={t('exportStlHint')}>
            {t('exportStl')}
          </Button>
        </div>
      </section>
    </main>
  );
}
