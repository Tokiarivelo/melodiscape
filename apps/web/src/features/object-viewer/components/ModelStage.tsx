"use client";

import { useEffect, useRef, useState } from "react";
import { useT } from "@/i18n";
import type { ObjectViewer, ViewerSide } from "@/xr/object-viewer";

interface ModelStageProps {
  file: string | null;
  side: ViewerSide;
  paint: readonly [number, number, number];
  onStats(stats: { triangles: number; size: [number, number, number] } | null): void;
}

/** The 3D stage of the object viewer: mounts `xr/object-viewer` (loaded in the browser only) and drives it. */
export function ModelStage({ file, side, paint, onStats }: ModelStageProps) {
  const t = useT("world");
  const ref = useRef<HTMLDivElement>(null);
  const [viewer, setViewer] = useState<ObjectViewer | null>(null);
  // The file whose load has finished and how: while it differs from `file`, the stage is loading.
  const [loaded, setLoaded] = useState<{ file: string; ok: boolean } | null>(null);
  const state = !file || loaded?.file !== file ? "loading" : loaded.ok ? "ready" : "failed";

  useEffect(() => {
    const container = ref.current;
    if (!container) return;
    let made: ObjectViewer | null = null;
    let cancelled = false;
    void import("@/xr/object-viewer").then(({ createObjectViewer }) => {
      if (cancelled) return;
      made = createObjectViewer(container);
      setViewer(made);
    });
    return () => {
      cancelled = true;
      made?.dispose();
    };
  }, []);

  useEffect(() => {
    if (!viewer || !file) return;
    let stale = false;
    void viewer.show(file).then((ok) => {
      if (stale) return;
      setLoaded({ file, ok });
      onStats(ok ? viewer.stats() : null);
    });
    return () => {
      stale = true;
    };
  }, [viewer, file, onStats]);

  useEffect(() => {
    if (state === "ready") viewer?.setSide(side);
  }, [viewer, side, state]);

  useEffect(() => {
    viewer?.setPaint(paint);
  }, [viewer, paint]);

  return (
    <div className="relative h-full w-full">
      <div aria-label={t("objects.stage")} className="h-full w-full" ref={ref} role="img" />
      {state !== "ready" && (
        <p
          aria-live="polite"
          className={`pointer-events-none absolute inset-x-0 top-1/2 text-center text-sm text-[var(--mw-text-muted)] ${state === "loading" ? "animate-pulse" : ""}`}
          role={state === "failed" ? "alert" : "status"}
        >
          {state === "failed" ? t("objects.failed") : t("objects.loading")}
        </p>
      )}
    </div>
  );
}
