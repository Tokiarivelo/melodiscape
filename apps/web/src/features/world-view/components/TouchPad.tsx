"use client";

import { useRef, useState, type PointerEvent as ReactPointerEvent, type ReactElement } from "react";
import type { PilotClass } from "@/engine/pilot";
import { useT } from "@/i18n";
import type { GameKey, WorldHandle } from "@/xr/world-host";
import { CameraIcon, DownIcon, PegmanIcon, UpIcon } from "./NavIcons";

type PadHandle = Pick<WorldHandle, "holdKey" | "moveStick" | "setRideStanding" | "setRideChase">;

/** Above the player bar and the lines of the song, clear of the rounded corners of a phone. */
const FOOT = "bottom-[calc(var(--mw-dock-h,5rem)+var(--mw-world-tools-h,0px)+0.75rem)]";
/** Only where fingers do the work: a mouse and a keyboard have their own controls. */
const TOUCH = "hidden [@media(pointer:coarse)]:block";
const ROUND =
  "pointer-events-auto flex touch-none select-none items-center justify-center rounded-full border border-white/25 bg-black/45 text-white backdrop-blur " +
  "active:bg-[var(--mw-accent)] active:text-black focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--mw-accent)]";
/** Way of the thumb from the middle to the rim (px). */
const REACH = 52;

/** The finger keeps the control even when it slides off it; it may already be gone. */
function capture(e: ReactPointerEvent): void {
  try {
    e.currentTarget.setPointerCapture?.(e.pointerId);
  } catch {
    // lifted before we heard of it: its pointerup follows
  }
}

/** The stick under the left thumb: it comes to where the thumb lands, and walks, steers or drives. */
function Stick({ handle, label }: { handle: PadHandle; label: string }): ReactElement {
  const from = useRef<{ id: number; x: number; y: number } | null>(null);
  const [base, setBase] = useState<{ x: number; y: number } | null>(null);
  const [knob, setKnob] = useState({ x: 0, y: 0 });
  const move = (e: ReactPointerEvent): void => {
    const p = from.current;
    if (!p || p.id !== e.pointerId) return;
    const [dx, dy] = [e.clientX - p.x, e.clientY - p.y];
    const k = Math.min(1, REACH / Math.max(1e-6, Math.hypot(dx, dy)));
    setKnob({ x: dx * k, y: dy * k });
    handle.moveStick((dx * k) / REACH, (-dy * k) / REACH);
  };
  const end = (e: ReactPointerEvent): void => {
    if (from.current?.id !== e.pointerId) return;
    from.current = null;
    setBase(null);
    setKnob({ x: 0, y: 0 });
    handle.moveStick(0, 0);
  };
  return (
    <div
      aria-label={label}
      className={`pointer-events-auto absolute left-0 ${FOOT} h-48 [@media(orientation:landscape)]:h-40 w-[42%] max-w-72 touch-none select-none ${TOUCH}`}
      data-testid="touch-stick"
      onLostPointerCapture={end}
      onPointerCancel={end}
      onPointerDown={(e) => {
        if (from.current) return;
        const r = e.currentTarget.getBoundingClientRect();
        capture(e);
        from.current = { id: e.pointerId, x: e.clientX, y: e.clientY };
        setBase({ x: e.clientX - r.left, y: e.clientY - r.top });
      }}
      onPointerMove={move}
      onPointerUp={end}
      role="group"
    >
      <div
        className={`absolute h-32 w-32 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white/30 bg-black/25 backdrop-blur-sm ${base ? "" : "left-24 bottom-0 !translate-y-0 opacity-80"}`}
        style={base ? { left: base.x, top: base.y } : undefined}
      >
        <div
          className={`absolute left-1/2 top-1/2 h-14 w-14 rounded-full border border-white/40 ${base ? "bg-[var(--mw-accent)]" : "bg-white/35"}`}
          style={{ transform: `translate(calc(-50% + ${knob.x}px), calc(-50% + ${knob.y}px))` }}
        />
      </div>
    </div>
  );
}

function Hold({ handle, code, label, big = false, children }: { handle: PadHandle; code: GameKey; label: string; big?: boolean; children: ReactElement }): ReactElement {
  const release = (): void => handle.holdKey(code, false);
  return (
    <button
      aria-label={label}
      className={`${ROUND} ${big ? "h-[4.5rem] w-[4.5rem]" : "h-14 w-14"}`}
      onBlur={release}
      onContextMenu={(e) => e.preventDefault()}
      onLostPointerCapture={release}
      onPointerCancel={release}
      onPointerDown={(e) => {
        capture(e);
        handle.holdKey(code, true);
      }}
      onPointerUp={release}
      type="button"
    >
      {children}
    </button>
  );
}

const GasIcon = (): ReactElement => (
  <svg aria-hidden="true" className="h-8 w-8" fill="none" stroke="currentColor" strokeLinejoin="round" strokeWidth={1.8} viewBox="0 0 24 24"><path d="M8 3h8l1.5 18h-11zM9 8h6M8.7 12h6.6M8.4 16h7.2" /></svg>
);
const BrakeIcon = (): ReactElement => (
  <svg aria-hidden="true" className="h-7 w-7" fill="none" stroke="currentColor" strokeLinejoin="round" strokeWidth={1.8} viewBox="0 0 24 24"><path d="M4 6h16l-1.5 9h-13zM9 6v9M15 6v9M12 15v6" /></svg>
);

interface TouchPadProps {
  handle: PadHandle;
  mode: "walk" | "ride";
  /** What is driven: its buttons differ. */
  piloting?: PilotClass;
  /** On foot in the cabin: the stick walks, nothing is driven. */
  standing: boolean;
  chase: boolean;
  /** One can get up here, or sit down again (getting in and out is in the bar, with its name). */
  stand: string | null;
}

/** The controls of a touch screen, where the thumbs are: the stick on the left, power and height on the right. A drag anywhere else looks round. */
export function TouchPad({ handle, mode, piloting, standing, chase, stand }: TouchPadProps): ReactElement {
  const t = useT("world");
  const hands = mode === "ride" && !standing ? piloting : undefined;
  const flies = hands === "plane" || hands === "hover";
  return (
    <div className="pointer-events-none absolute inset-0 z-10" data-hands="touch" data-testid="touch-pad">
      <Stick handle={handle} label={t(hands ? "pilot.stick" : "pilot.walkStick")} />
      <div className={`absolute right-[max(0.75rem,env(safe-area-inset-right))] ${FOOT} ${TOUCH}`}>
        <div className="flex items-end gap-2.5">
          <div className="flex flex-col gap-2.5 [@media(orientation:landscape)_and_(max-height:30rem)]:flex-row">
            {stand && (
              <button aria-label={stand} aria-pressed={standing} className={`${ROUND} h-14 w-14`} onClick={() => handle.setRideStanding(!standing)} type="button">
                <PegmanIcon className="h-7 w-7" />
              </button>
            )}
            {mode === "ride" && (
              <button aria-label={t("pilot.camera")} className={`${ROUND} h-14 w-14`} onClick={() => handle.setRideChase(!chase)} type="button">
                <CameraIcon className="h-7 w-7" />
              </button>
            )}
            {hands && hands !== "hover" && (
              <Hold code="KeyS" handle={handle} label={t(hands === "plane" ? "pilot.slower" : "pilot.brake")}><BrakeIcon /></Hold>
            )}
            {mode === "walk" && <Hold code="ShiftLeft" handle={handle} label={t("pilot.run")}><span className="text-xs font-semibold">{t("pilot.run")}</span></Hold>}
          </div>
          <div className="flex flex-col gap-2.5">
            {hands === "hover" && (
              <>
                <Hold big code="Space" handle={handle} label={t("pilot.up")}><UpIcon className="h-8 w-8" /></Hold>
                <Hold big code="ShiftLeft" handle={handle} label={t("pilot.down")}><DownIcon className="h-8 w-8" /></Hold>
              </>
            )}
            {hands && hands !== "hover" && <Hold big code="KeyW" handle={handle} label={t(flies ? "pilot.faster" : "pilot.gas")}><GasIcon /></Hold>}
            {mode === "walk" && <Hold big code="Space" handle={handle} label={t("pilot.jump")}><UpIcon className="h-8 w-8" /></Hold>}
          </div>
        </div>
      </div>
    </div>
  );
}
