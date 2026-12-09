'use client';

import { useEffect, useRef, useState } from 'react';
import type { BuildTimeline } from '@/engine/forge/build';
import type { ForgeField } from '@/engine/forge/field';
import type { MachineMechanics } from '@/engine/forge/mechanics';
import type { ForgeAnalysis, ForgeTimeline } from '@/engine/forge/types';
import type { Build } from '@/templates/generated';
import type { AudioClock } from '@/features/player';
import { useT } from '@/i18n';
import type { RenderQuality } from '@/xr/quality-tier';
import type { ForgeStage } from '@/xr/forge/forge-stage';

/** What the stage makes: a sculpt (carved field, optional paint model) or a build (parts of a build object). */
export type ForgeMaking =
  | { readonly kind: 'sculpt'; readonly field: ForgeField; readonly timeline: ForgeTimeline; readonly modelUrl: string | null }
  | {
      readonly kind: 'build';
      readonly object: Build;
      readonly timeline: BuildTimeline;
      readonly analysis: ForgeAnalysis;
      readonly mechanics: MachineMechanics;
    };

interface ForgeCanvasProps {
  making: ForgeMaking;
  /** Rim colour chosen by the forge plan, or null for the default. */
  rim?: string | null;
  clock: AudioClock | null;
  quality: RenderQuality;
  /** Called when the stage holding the playhead changes. */
  onStage(index: number): void;
  /** Called when the whole second of the playhead changes (time label). */
  onSecond(sec: number): void;
  /** Receives the stage once it exists (snapshot and export actions). */
  onReady?(stage: ForgeStage | null): void;
}

/** Mounts the forge stage (`xr/forge`, browser only) and draws it on every frame at the audio clock time. */
export function ForgeCanvas({ making, rim = null, clock, quality, onStage, onSecond, onReady }: ForgeCanvasProps) {
  const t = useT('forge');
  const ref = useRef<HTMLDivElement>(null);
  const [stage, setStage] = useState<ForgeStage | null>(null);
  const [failed, setFailed] = useState(false);
  const qualityRef = useRef(quality);
  useEffect(() => {
    qualityRef.current = quality;
  }, [quality]);

  useEffect(() => {
    const container = ref.current;
    if (!container) return;
    let made: ForgeStage | null = null;
    let cancelled = false;
    import('@/xr/forge/forge-stage')
      .then(({ createForgeStage }) => {
        if (cancelled) return;
        made = createForgeStage(container, qualityRef.current);
        setStage(made);
      })
      .catch(() => setFailed(true));
    return () => {
      cancelled = true;
      made?.dispose();
    };
  }, []);

  useEffect(() => stage?.setQuality(quality), [stage, quality]);
  useEffect(() => {
    onReady?.(stage);
    return () => onReady?.(null);
  }, [stage, onReady]);
  useEffect(() => {
    if (!stage) return;
    if (making.kind === 'sculpt') stage.setMaking(making.field, making.timeline, making.modelUrl);
    else stage.setBuild(making.object, making.timeline, making.analysis, making.mechanics);
  }, [stage, making]);
  useEffect(() => {
    if (stage && rim) stage.setRim(rim);
  }, [stage, rim, making]);

  useEffect(() => {
    if (!stage) return;
    let last = -1;
    let second = -1;
    // The stage's loop runs in the page and inside a headset (XR session frames).
    stage.setLoop(() => {
      const now = clock?.now() ?? 0;
      const state = stage.update(now);
      if (Math.floor(now) !== second) {
        second = Math.floor(now);
        onSecond(second);
      }
      if (state && state.stageIndex !== last) {
        last = state.stageIndex;
        onStage(last);
      }
    });
    return () => stage.setLoop(null);
  }, [stage, clock, onStage, onSecond]);

  return (
    <div ref={ref} role="img" aria-label={t('canvasLabel')} className="absolute inset-0">
      {failed && (
        <p role="alert" className="absolute inset-x-4 top-20 text-center text-[var(--mw-danger)]">
          {t('webglError')}
        </p>
      )}
    </div>
  );
}
