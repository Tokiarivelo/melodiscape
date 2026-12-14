'use client';

import { useEffect, useRef, useState } from 'react';
import { useT } from '@/i18n';
import type { ChibiSide, ChibiViewer } from '@/xr/chibi-viewer';

interface ChibiStageProps {
  url: string;
  yaw: number;
  side: ChibiSide;
  onTriangles(count: number | null): void;
}

/** The 3D stage: mounts `xr/chibi-viewer` (browser only) and drives it; Three.js never renders in React. */
export function ChibiStage({ url, yaw, side, onTriangles }: ChibiStageProps) {
  const t = useT('chibi');
  const ref = useRef<HTMLDivElement>(null);
  const [viewer, setViewer] = useState<ChibiViewer | null>(null);
  const [loaded, setLoaded] = useState<{ url: string; ok: boolean } | null>(null);
  const state = loaded?.url !== url ? 'loading' : loaded.ok ? 'ready' : 'failed';

  useEffect(() => {
    const container = ref.current;
    if (!container) return;
    let made: ChibiViewer | null = null;
    let cancelled = false;
    void import('@/xr/chibi-viewer').then(({ createChibiViewer }) => {
      if (cancelled) return;
      made = createChibiViewer(container);
      setViewer(made);
    });
    return () => {
      cancelled = true;
      made?.dispose();
    };
  }, []);

  useEffect(() => {
    if (!viewer) return;
    let stale = false;
    void viewer.show(url, yaw).then((ok) => {
      if (stale) return;
      setLoaded({ url, ok });
      onTriangles(ok ? viewer.triangles() : null);
    });
    return () => {
      stale = true;
    };
  }, [viewer, url, yaw, onTriangles]);

  useEffect(() => {
    if (state === 'ready') viewer?.setSide(side);
  }, [viewer, side, state]);

  return (
    <div className="relative h-full w-full">
      <div aria-label={t('stage')} className="h-full w-full" ref={ref} role="img" />
      {state !== 'ready' && (
        <p
          aria-live="polite"
          className={`pointer-events-none absolute inset-x-0 top-1/2 text-center text-sm text-[var(--mw-text-muted)] ${state === 'loading' ? 'motion-safe:animate-pulse' : ''}`}
          role={state === 'failed' ? 'alert' : 'status'}
        >
          {state === 'failed' ? t('modelFailed') : t('modelLoading')}
        </p>
      )}
    </div>
  );
}
