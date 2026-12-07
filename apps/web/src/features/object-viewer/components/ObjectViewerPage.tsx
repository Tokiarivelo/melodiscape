"use client";

import { useMemo, useState } from "react";
import { useT } from "@/i18n";
import { categoryOf, fileLabel, kindOfFile, modelsByCategory } from "@/xr/object-catalog";
import type { ViewerSide } from "@/xr/object-viewer";
import Link from "next/link";
import { LIBRARY_ROUTE, VIEWER_PAINTS, VIEWER_SIDES } from "../consts/object-viewer.consts";
import { ModelStage } from "./ModelStage";

interface ObjectViewerPageProps {
  /** File to show first (`car_sedan`); unknown or absent → the first file of the list. */
  initialModel: string | null;
  /** Files present in a world: only those are listed; null → every model. */
  only: readonly string[] | null;
  /** The world page it was opened from (a path of this site, already checked with `safeBackHref`); null → the library. */
  backHref?: string | null;
}

const PILL =
  "rounded-full border border-[var(--mw-border-strong)] px-3 py-1.5 text-sm text-[var(--mw-text)] hover:bg-[var(--mw-surface-2)] " +
  "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-focus)] disabled:opacity-40";
const ACTIVE = "bg-[var(--mw-primary)] text-[var(--mw-on-primary)] border-transparent hover:bg-[var(--mw-primary-hover)]";

/**
 * Object viewer page: the models of the worlds sorted by category in a side list, one shown at a time in a light 3D stage
 * (orbit with the mouse, fixed views of each side, car paints). Away from the world, so turning round a model stays smooth.
 */
export function ObjectViewerPage({ initialModel, only, backHref = null }: ObjectViewerPageProps) {
  const t = useT("world");
  const groups = useMemo(() => modelsByCategory(only ? new Set(only) : undefined), [only]);
  const files = useMemo(() => groups.flatMap((g) => g.files), [groups]);
  const [file, setFile] = useState<string | null>(initialModel && files.includes(initialModel) ? initialModel : (files[0] ?? null));
  const [side, setSide] = useState<ViewerSide>("three-quarter");
  const [paint, setPaint] = useState(VIEWER_PAINTS[0]!);
  const [stats, setStats] = useState<{ triangles: number; size: [number, number, number] } | null>(null);
  const [open, setOpen] = useState<ReadonlySet<string>>(() => new Set(file ? [categoryOf(file)] : groups.map((g) => g.category)));

  const at = file ? files.indexOf(file) : -1;
  const step = (d: number): void => {
    if (files.length === 0) return;
    const next = files[(((at + d) % files.length) + files.length) % files.length]!;
    setFile(next);
    setSide("three-quarter");
    setOpen((o) => new Set([...o, categoryOf(next)]));
  };
  const isCar = file !== null && kindOfFile(file) === "car";

  return (
    <div className="flex h-dvh w-full flex-col bg-[var(--mw-bg)] text-[var(--mw-text)] md:flex-row">
      <nav aria-label={t("objects.list")} className="max-h-[40dvh] shrink-0 overflow-y-auto border-b border-[var(--mw-border)] bg-[var(--mw-surface)] p-3 md:max-h-none md:w-72 md:border-b-0 md:border-r">
        <Link
          className="mb-3 inline-flex items-center gap-1 rounded-full border border-[var(--mw-border-strong)] px-3 py-1.5 text-sm hover:bg-[var(--mw-surface-2)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-focus)]"
          href={backHref ?? LIBRARY_ROUTE}
        >
          <span aria-hidden="true">←</span>
          {backHref ? t("objects.backToWorld") : t("objects.backToLibrary")}
        </Link>
        <h1 className="px-1 pb-1 text-lg font-semibold">{t("objects.title")}</h1>
        <p className="px-1 pb-3 text-xs text-[var(--mw-text-muted)]">{only ? t("objects.inWorld", { count: files.length }) : t("objects.all", { count: files.length })}</p>
        {groups.length === 0 && <p className="px-1 text-sm">{t("objects.empty")}</p>}
        {groups.map((g) => {
          const expanded = open.has(g.category);
          return (
            <section className="mb-1" key={g.category}>
              <button
                aria-expanded={expanded}
                className="flex w-full items-center justify-between rounded-[var(--mw-r-sm)] px-2 py-2 text-left text-sm font-medium hover:bg-[var(--mw-surface-2)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--mw-focus)]"
                onClick={() => setOpen((o) => { const n = new Set(o); if (expanded) n.delete(g.category); else n.add(g.category); return n; })}
                type="button"
              >
                <span>{t(`objects.category.${g.category}`)}</span>
                <span className="font-mono text-xs tabular-nums text-[var(--mw-text-muted)]">{g.files.length}</span>
              </button>
              {expanded && (
                <ul className="mb-2 ml-2 space-y-0.5">
                  {g.files.map((f) => (
                    <li key={f}>
                      <button
                        aria-current={f === file ? "true" : undefined}
                        className={`w-full truncate rounded-[var(--mw-r-sm)] px-2 py-1.5 text-left text-sm capitalize focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--mw-focus)] ${f === file ? "bg-[var(--mw-primary)] text-[var(--mw-on-primary)]" : "hover:bg-[var(--mw-surface-2)]"}`}
                        onClick={() => { setFile(f); setSide("three-quarter"); }}
                        title={fileLabel(f)}
                        type="button"
                      >
                        {fileLabel(f)}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          );
        })}
      </nav>
      <main className="relative min-h-0 flex-1">
        <ModelStage file={file} onStats={setStats} paint={paint.rgb} side={side} />
        <div className="pointer-events-none absolute inset-x-0 top-0 flex flex-wrap items-center gap-2 p-3">
          <button aria-label={t("objects.previous")} className={`${PILL} pointer-events-auto bg-[var(--mw-surface)]`} disabled={files.length < 2} onClick={() => step(-1)} type="button">‹</button>
          <span className="pointer-events-auto truncate text-base font-semibold capitalize">{file ? fileLabel(file) : ""}</span>
          <button aria-label={t("objects.next")} className={`${PILL} pointer-events-auto bg-[var(--mw-surface)]`} disabled={files.length < 2} onClick={() => step(1)} type="button">›</button>
          {stats && (
            <span className="font-mono text-xs tabular-nums text-[var(--mw-text-muted)]">
              {t("objects.stats", { triangles: Math.round(stats.triangles) })}
            </span>
          )}
        </div>
        <div className="absolute inset-x-0 bottom-0 flex flex-wrap items-center gap-2 p-3">
          <div aria-label={t("objects.sides")} className="flex flex-wrap gap-2" role="group">
            {VIEWER_SIDES.map((s) => (
              <button aria-pressed={side === s} className={`${PILL} bg-[var(--mw-surface)] ${side === s ? ACTIVE : ""}`} key={s} onClick={() => setSide(s)} type="button">
                {t(`objects.side.${s}`)}
              </button>
            ))}
          </div>
          {isCar && (
            <div aria-label={t("objects.paint")} className="flex gap-2" role="group">
              {VIEWER_PAINTS.map((p) => (
                <button
                  aria-label={t(`objects.paint.${p.id}`)}
                  aria-pressed={paint.id === p.id}
                  className={`h-8 w-8 rounded-full border-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--mw-focus)] ${paint.id === p.id ? "border-[var(--mw-text)]" : "border-[var(--mw-border-strong)]"}`}
                  key={p.id}
                  onClick={() => setPaint(p)}
                  style={{ background: p.css }}
                  type="button"
                />
              ))}
            </div>
          )}
          <p className="w-full text-xs text-[var(--mw-text-muted)]">{t("objects.hint")}</p>
        </div>
      </main>
    </div>
  );
}
