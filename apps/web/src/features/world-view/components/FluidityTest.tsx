"use client";

import { useEffect, useState, type ReactElement } from "react";
import { Button } from "@/components/ui";
import { useT } from "@/i18n";
import { GLASS_PANEL } from "@/lib/glass";
import type { CameraMode } from "@/xr/navigation/navigation-controller";
import type { WorldHandle } from "@/xr/world-host";
import { FLUIDITY, paceOf, reportOf, verdictOf, type FluidityStep } from "../lib/fluidity";

type Mode = "explore" | "walk" | "ride";
const NAMES = { explore: "nav.explore", walk: "nav.walk", ride: "nav.ride" } as const;
const TONE = { good: "text-[var(--mw-secondary)]", fair: "text-[var(--mw-text)]", poor: "text-[var(--mw-danger)]" } as const;

interface FluidityTestProps {
  handle: WorldHandle;
  /** The mode to go back to, and those to visit. */
  mode: CameraMode;
  modes: readonly Mode[];
  onClose(): void;
}

/** Visits each way of being in the world and times its pictures on this device: what one can send to whoever makes it faster. A small card above the player, the world stays in view. */
export function FluidityTest({ handle, mode, modes, onClose }: FluidityTestProps): ReactElement {
  const t = useT("world");
  const [round, setRound] = useState(0);
  const [step, setStep] = useState(0);
  const [done, setDone] = useState<FluidityStep[]>([]);
  const [copied, setCopied] = useState<"yes" | "no" | null>(null);
  const [{ home, visit }] = useState({ home: mode, visit: modes }); // as they were when it began
  const over = step >= visit.length;

  useEffect(() => {
    const now = visit[step];
    if (!now) return;
    handle.setCameraMode(now);
    const times: number[] = [];
    let raf = 0;
    let [began, last] = [0, 0];
    const picture = (at: number): void => {
      began ||= at;
      const gone = (at - began) / 1000;
      if (gone > FLUIDITY.settle && last > 0) times.push(at - last);
      last = at;
      if (gone < FLUIDITY.settle + FLUIDITY.measure) {
        raf = requestAnimationFrame(picture);
        return;
      }
      const result = { mode: now, ...paceOf(times), readings: handle.readings() };
      setDone((all) => [...all, result]);
      setStep(step + 1);
      if (step + 1 >= visit.length) handle.setCameraMode(home);
    };
    raf = requestAnimationFrame(picture);
    return () => cancelAnimationFrame(raf);
  }, [handle, step, round, home, visit]);

  const text = (): string => reportOf(done, { width: window.innerWidth, height: window.innerHeight, world: new URLSearchParams(window.location.search).get("template") ?? "default" });
  const copy = (): void => {
    void Promise.resolve(navigator.clipboard?.writeText(text())).then(() => setCopied(navigator.clipboard ? "yes" : "no"), () => setCopied("no"));
  };
  const close = (): void => {
    if (!over) handle.setCameraMode(home);
    onClose();
  };

  return (
    <section aria-label={t("fluid.title")} data-cinema-keep className={`fixed inset-x-2 bottom-[calc(var(--mw-dock-h,5rem)+0.5rem)] z-30 mx-auto max-h-[46dvh] max-w-md space-y-3 overflow-y-auto p-4 text-sm text-[var(--mw-text)] ${GLASS_PANEL}`}>
      <h2 className="font-semibold">{t("fluid.title")}</h2>
      {!over && <p role="status">{t("fluid.running", { step: t(NAMES[visit[step]!]) })}</p>}
      {!over && !handle.readings().playing && <p className="text-xs text-[var(--mw-text-muted)]">{t("fluid.paused")}</p>}
      <ul className="space-y-2">
        {done.map((r) => (
          <li key={r.mode}>
            <span className="flex justify-between gap-3">
              <span>{t(NAMES[r.mode as Mode])}</span>
              <span className={`tabular-nums ${TONE[verdictOf(r.fps)]}`}>{`${t(`fluid.${verdictOf(r.fps)}`)} · ${t("fluid.rate", { fps: r.fps })}`}</span>
            </span>
            <span className="block text-xs text-[var(--mw-text-muted)]">{t("fluid.detail", { worst: r.worst, triangles: Math.round(r.readings.triangles / 1000), sharpness: r.readings.sharpness, screen: Math.round(r.readings.screen * 100) / 100 })}</span>
          </li>
        ))}
      </ul>
      {copied && <p role="status">{t(copied === "yes" ? "fluid.copied" : "fluid.copyFailed")}</p>}
      {copied === "no" && <pre className="select-all whitespace-pre-wrap text-xs">{text()}</pre>}
      <div className="flex flex-wrap gap-2">
        {over && <Button onClick={copy}>{t("fluid.copy")}</Button>}
        {over && (
          <Button onClick={() => { setDone([]); setCopied(null); setStep(0); setRound(round + 1); }} variant="secondary">
            {t("fluid.again")}
          </Button>
        )}
        <Button onClick={close} variant="secondary">{t(over ? "fluid.close" : "fluid.stop")}</Button>
      </div>
    </section>
  );
}
