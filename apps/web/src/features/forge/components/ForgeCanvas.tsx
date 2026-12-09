'use client';

import { useEffect, useRef, useState } from 'react';
import type { ForgeField } from '@/engine/forge/field';
import type { ForgeTimeline } from '@/engine/forge/types';
import type { AudioClock } from '@/features/player';
import { useT } from '@/i18n';
import type { RenderQuality } from '@/xr/quality-tier';
import type { ForgeStage } from '@/xr/forge/forge-stage';

interface ForgeCanvasProps {
  field: ForgeField;
  timeline: ForgeTimeline;
  /** Authored model of the paint stage, or null. */
  modelUrl: string | null;
  clock: AudioClock | null;
  quality: RenderQuality;
  /** Called when the stage holding the playhead changes. */
  onStage(index: number): void;
  /** Called when the whole second of the playhead changes (time label). */
  onSecond(sec: number): void;
}

/** Mounts the forge stage (`xr/forge`, browser only) and draws it on every frame at the audio clock time. */
export function ForgeCanvas({ field, timeline, modelUrl, clock, quality, onStage, onSecond }: ForgeCanvasProps) {
  const t = useT('forge');
  const ref = useRef<HTMLDivElement>(null);
  const [stage, setStage] = useState<ForgeStage | null>(null);
  const [failed, setFailed] = useState(false);
  const qualityRef = useRef(quality);
  qualityRef.current = quality;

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
  useEffect(() => stage?.setMaking(field, timeline, modelUrl), [stage, field, timeline, modelUrl]);

  useEffect(() => {
    if (!stage) return;
    let last = -1;
    let second = -1;
    let frame = requestAnimationFrame(function draw() {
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
      frame = requestAnimationFrame(draw);
    });
    return () => cancelAnimationFrame(frame);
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
