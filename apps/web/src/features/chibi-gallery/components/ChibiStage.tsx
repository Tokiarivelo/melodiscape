'use client';

import { useEffect, useRef, useState } from 'react';
import { useReducedMotion } from '@/features/theme';
import { useT } from '@/i18n';
import type { ChibiMove, ChibiSide, ChibiViewer, DressRequest } from '@/xr/chibi-viewer';
import type { Rival } from '../lib/rivals';
import { ChibiMoves } from './ChibiMoves';

interface ChibiStageProps {
  url: string;
  yaw: number;
  side: ChibiSide;
  onTriangles(count: number | null): void;
  rivals: readonly Rival[];
  rival: Rival | null;
  onRival(id: string): void;
  /** Clothes to put on; null for the figure's own. */
  dress: DressRequest | null;
  /** False when a piece could not be loaded. */
  onDressed(whole: boolean): void;
}

/** The 3D stage: mounts `xr/chibi-viewer` (browser only) and drives it; Three.js never renders in React. An animated figure gets its move bar. */
export function ChibiStage({ url, yaw, side, onTriangles, rivals, rival, onRival, dress, onDressed }: ChibiStageProps) {
  const t = useT('chibi');
  const calm = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const [viewer, setViewer] = useState<ChibiViewer | null>(null);
  const [loaded, setLoaded] = useState<{ url: string; ok: boolean } | null>(null);
  const [moves, setMoves] = useState<ChibiMove[]>([]);
  const [playing, setPlaying] = useState<string | null>(null);
  const state = loaded?.url !== url ? 'loading' : loaded.ok ? 'ready' : 'failed';

  useEffect(() => {
    const container = ref.current;
    if (!container) return;
    let made: ChibiViewer | null = null;
    let cancelled = false;
    void import('@/xr/chibi-viewer').then(({ createChibiViewer }) => {
      if (cancelled) return;
      made = createChibiViewer(container, { calm, onMove: setPlaying });
      setViewer(made);
    });
    return () => {
      cancelled = true;
      made?.dispose();
      setViewer(null);
    };
  }, [calm]);

  useEffect(() => {
    if (!viewer) return;
    let stale = false;
    void viewer.show(url, yaw).then((ok) => {
      if (stale) return;
      setLoaded({ url, ok });
      setMoves(ok ? viewer.moves() : []);
      onTriangles(ok ? viewer.triangles() : null);
    });
    return () => {
      stale = true;
    };
  }, [viewer, url, yaw, onTriangles]);

  useEffect(() => {
    if (state === 'ready') viewer?.setSide(side);
  }, [viewer, side, state]);

  const animated = state === 'ready' && moves.length > 0;
  useEffect(() => {
    if (animated) void viewer?.setRival(rival?.url ?? null, rival?.yaw ?? 0);
  }, [viewer, animated, rival?.url, rival?.yaw]);

  const worn = useRef(false);
  useEffect(() => {
    if (!animated || !viewer || (!dress && !worn.current)) return;
    worn.current = dress !== null;
    let stale = false;
    void viewer.dress(dress).then((whole) => {
      if (!stale) onDressed(whole);
    });
    return () => {
      stale = true;
    };
  }, [viewer, animated, url, dress, onDressed]);

  return (
    <div className="relative flex h-full w-full flex-col">
      <div aria-label={t('stage')} className="min-h-0 w-full flex-1" ref={ref} role="img" />
      {animated && <ChibiMoves moves={moves} onPlay={(name) => viewer?.play(name)} onRival={onRival} playing={playing} rival={rival} rivals={rivals} />}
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
