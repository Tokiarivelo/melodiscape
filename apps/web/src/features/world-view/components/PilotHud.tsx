"use client";

import { useEffect, useRef, useState, type ReactElement } from "react";
import type { PilotClass } from "@/engine/pilot";
import { useT } from "@/i18n";
import type { WorldHandle } from "@/xr/world-host";
import { withoutKey } from "../lib/keys-help";

/** Times a second the figures are read: faster cannot be read. */
const RATE = 8;
/** Then the keys are known, and the dials behind them are wanted (ms). */
const HINT_MS = 12_000;
const COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"] as const;

/** Speed, height and heading of the vehicle one drives, and its keys for whoever has a keyboard. On an upright phone they stand over the stick: the vehicle is in the middle. */
export function PilotHud({ handle, piloting, canStand }: { handle: Pick<WorldHandle, "pilotDials">; piloting: PilotClass; /** F gets one up in this one. */ canStand: boolean }): ReactElement {
  const t = useT("world");
  const onGround = piloting === "road" || piloting === "boat"; // F steps out of these
  const speed = useRef<HTMLSpanElement>(null);
  const height = useRef<HTMLSpanElement>(null);
  const heading = useRef<HTMLSpanElement>(null);
  const [known, setKnown] = useState<PilotClass | null>(null);
  useEffect(() => {
    const timer = setTimeout(() => setKnown(piloting), HINT_MS);
    return () => clearTimeout(timer);
  }, [piloting]);
  useEffect(() => {
    const read = (): void => {
      const d = handle.pilotDials();
      if (!d) return;
      if (speed.current) speed.current.textContent = String(d.kmh);
      if (height.current) height.current.textContent = d.altitude === null ? "" : `${d.altitude} m`;
      if (heading.current) heading.current.textContent = COMPASS[Math.round(d.heading / 45) % 8]!;
    };
    read();
    const timer = setInterval(read, 1000 / RATE);
    return () => clearInterval(timer);
  }, [handle]);
  return (
    <div
      className="pointer-events-none absolute bottom-[calc(var(--mw-dock-h,5rem)+var(--mw-world-tools-h,0px)+var(--mw-world-lyrics-h,0px)+0.75rem)] left-1/2 z-10 flex -translate-x-1/2 flex-col items-center gap-1.5 [@media(pointer:coarse)]:bottom-[calc(var(--mw-dock-h,5rem)+var(--mw-world-tools-h,0px)+13.25rem)] [@media(pointer:coarse)_and_(orientation:portrait)]:left-4 [@media(pointer:coarse)_and_(orientation:portrait)]:translate-x-0 [@media(pointer:coarse)_and_(orientation:landscape)]:bottom-[calc(var(--mw-dock-h,5rem)+0.75rem)]"
      data-hands="vehicle"
      data-testid="pilot-hud"
    >
      <p className="flex items-baseline gap-3 rounded-full border border-white/15 bg-black/50 px-4 py-1.5 text-white backdrop-blur max-sm:gap-2 max-sm:px-3">
        <span className="whitespace-nowrap">
          <span className="text-xl font-semibold tabular-nums max-sm:text-lg" ref={speed}>0</span>
          <span className="ml-1 text-xs text-white/70">{t("pilot.speedUnit")}</span>
        </span>
        <span className="whitespace-nowrap text-sm tabular-nums empty:hidden" ref={height} title={t("pilot.altitude")} />
        <span className="w-6 text-center text-sm text-white/80" ref={heading} title={t("pilot.heading")} />
      </p>
      <p className={`max-w-[min(92vw,46rem)] rounded-lg bg-black/40 px-3 py-1 text-center text-xs text-white/75 backdrop-blur transition-opacity duration-700 motion-reduce:transition-none [@media(pointer:coarse)]:hidden ${known === piloting ? "opacity-0" : ""}`}>
        {canStand || onGround ? t(`pilot.keys.${piloting}`) : withoutKey(t(`pilot.keys.${piloting}`), "F")}
      </p>
    </div>
  );
}
