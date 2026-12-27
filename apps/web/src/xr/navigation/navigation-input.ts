/**
 * Navigation input (08-navigation-mode requirements 2, 3): pointer, wheel and key events turned into deltas that the
 * navigation system drains once per frame. `NavigationInput` has no DOM dependency; `bindNavigationInput` attaches it
 * to the canvas and the window.
 */
import type { FlyKeys } from "./orbit-camera";

/** Mouse buttons (`PointerEvent.button`). */
const BUTTON_LEFT = 0;
const BUTTON_RIGHT = 2;

/** Deltas since the last frame, written by `drain` into a caller-owned object (no per-frame allocation). */
export interface NavigationDelta {
  orbitX: number;
  orbitY: number;
  panX: number;
  panY: number;
  /** Multiplicative distance factor (1 = no zoom). */
  zoom: number;
  /** True when the user moved the camera by pointer, wheel or keys since the last drain. */
  moved: boolean;
  keys: FlyKeys;
}

export function emptyDelta(): NavigationDelta {
  return {
    orbitX: 0,
    orbitY: 0,
    panX: 0,
    panY: 0,
    zoom: 1,
    moved: false,
    keys: { forward: 0, right: 0, turn: 0, tilt: 0, zoom: 0, fast: false },
  };
}

interface Pointer {
  x: number;
  y: number;
  pan: boolean;
}

/** Codes of the held movement keys (`KeyboardEvent.code`), requirement 3.1. */
const MOVE_KEYS: ReadonlySet<string> = new Set([
  "KeyW",
  "KeyA",
  "KeyS",
  "KeyD",
  "KeyQ",
  "KeyE",
  "KeyZ",
  "Equal",
  "NumpadAdd",
  "Minus",
  "NumpadSubtract",
  "ShiftLeft",
  "ShiftRight",
  "ArrowLeft",
  "ArrowRight",
  "ArrowUp",
  "ArrowDown",
]);

/** Keys of the hands and of the actions, as in most games: up or jump, get in and out, camera, autopilot. */
const GAME_KEYS: ReadonlySet<string> = new Set(["Space", "KeyF", "KeyV", "KeyX"]);

/** What a vehicle does with the hands: wheels (and hulls, trains), a plane, or something that may stand still in the air. */
export type HandsKind = "ground" | "plane" | "hover";

export interface Hands {
  gas: number;
  steer: number;
  lift: number;
  brake: boolean;
  boost: boolean;
  hold: boolean;
}

/** Share of the way of a stick that means nothing (a thumb is never quite still); the rest is spread again from 0 to 1. */
const STICK_DEAD = 0.14;
/** A stick pushed so far makes one run. */
const STICK_RUN = 0.94;
/** Speed of the view under the right stick of a gamepad (pixels of a drag a picture). */
const PAD_LOOK_PX = 13;

/** A stick (each axis -1 to 1) without its dead middle, round. */
export function stickOf(x: number, y: number): [number, number] {
  const far = Math.hypot(x, y);
  if (!(far > STICK_DEAD)) return [0, 0];
  const k = Math.min(1, (far - STICK_DEAD) / (1 - STICK_DEAD)) / far;
  return [x * k, y * k];
}

export function isNavigationKey(code: string): boolean {
  return MOVE_KEYS.has(code);
}

/** Buttons of a gamepad (standard layout) and the keys they stand for. */
const PAD_BUTTONS: ReadonlyArray<readonly [number, string]> = [[0, "Space"], [1, "ShiftLeft"], [2, "KeyX"], [3, "KeyF"], [10, "ShiftLeft"], [11, "KeyV"], [12, "ArrowUp"], [13, "ArrowDown"], [14, "ArrowLeft"], [15, "ArrowRight"]];

export class NavigationInput {
  private readonly pointers = new Map<number, Pointer>();
  private readonly held = new Set<string>();
  private orbitX = 0;
  private orbitY = 0;
  private panX = 0;
  private panY = 0;
  private zoomFactor = 1;
  private moved = false;
  /** The stick under the left thumb (to the right, forward), and the one of a gamepad. */
  private thumb: [number, number] = [0, 0];
  private pad: { stick: [number, number]; gas: number; codes: Set<string> } | null = null;
  /** The keys drive a vehicle: they no longer move the traveller, and the arrows no longer turn the head. */
  driving = false;
  /** Space was pressed since the last picture (a jump). */
  private sprung = false;
  /** Spread and midpoint of the last two-pointer frame. */
  private spread = 0;
  private midX = 0;
  private midY = 0;

  /** Right / middle button or Shift + left drag pans; left drag orbits (requirement 2.1). */
  pointerDown(
    id: number,
    x: number,
    y: number,
    button: number,
    shift: boolean,
  ): void {
    this.pointers.set(id, { x, y, pan: button !== BUTTON_LEFT || shift });
    if (this.pointers.size === 2) this.updatePair();
  }

  pointerMove(id: number, x: number, y: number): void {
    const p = this.pointers.get(id);
    if (!p) return;
    const dx = x - p.x;
    const dy = y - p.y;
    p.x = x;
    p.y = y;
    if (this.pointers.size === 1) {
      if (dx === 0 && dy === 0) return;
      if (p.pan) {
        this.panX += dx;
        this.panY += dy;
      } else {
        this.orbitX += dx;
        this.orbitY += dy;
      }
      this.moved = true;
    } else if (this.pointers.size === 2) {
      const prevSpread = this.spread;
      const prevX = this.midX;
      const prevY = this.midY;
      this.updatePair();
      // Two fingers: pinch zooms by spread ratio, the midpoint pans.
      if (prevSpread > 0 && this.spread > 0)
        this.zoomFactor *= prevSpread / this.spread;
      this.panX += this.midX - prevX;
      this.panY += this.midY - prevY;
      this.moved = true;
    }
  }

  /** Mouse look with a locked pointer (no button, no screen edge): relative motion in pixels. */
  look(dx: number, dy: number): void {
    if (dx === 0 && dy === 0) return;
    this.orbitX += dx;
    this.orbitY += dy;
    this.moved = true;
  }

  pointerUp(id: number): void {
    this.pointers.delete(id);
    if (this.pointers.size === 2) this.updatePair();
  }

  /** Wheel zoom: positive delta (scroll down) zooms out. */
  wheel(factor: number): void {
    if (!(factor > 0) || factor === 1) return;
    this.zoomFactor *= factor;
    this.moved = true;
  }

  /** The stick on the screen: to the right and forward, -1 to 1; (0, 0) when the thumb leaves it. */
  stick(right: number, forward: number): void {
    this.thumb = stickOf(right, forward);
  }

  /** What the hands ask of a vehicle now, from the keys, the stick on the screen and a gamepad. */
  hands(kind: HandsKind): Hands {
    const on = (code: string): number => (this.held.has(code) || this.pad?.codes.has(code) ? 1 : 0);
    const one = (v: number): number => Math.max(-1, Math.min(1, v));
    const [sx, sy] = [one(this.thumb[0] + (this.pad?.stick[0] ?? 0)), one(this.thumb[1] + (this.pad?.stick[1] ?? 0))];
    const flies = kind !== "ground";
    const arrows = on("ArrowUp") - on("ArrowDown");
    const shift = Math.max(on("ShiftLeft"), on("ShiftRight"));
    const pedals = Math.max(on("KeyW"), on("KeyZ")) - on("KeyS") + (this.pad?.gas ?? 0);
    return {
      gas: one(pedals + (flies ? 0 : arrows) + (kind === "plane" ? 0 : sy)),
      steer: one(on("KeyD") - on("KeyA") + on("ArrowRight") - on("ArrowLeft") + sx),
      lift: flies ? one(on("Space") - shift + arrows + (kind === "plane" ? sy : 0)) : 0,
      brake: !flies && on("Space") === 1,
      boost: !flies && shift === 1,
      hold: false,
    };
  }

  /** Space since the last call. */
  takeJump(): boolean {
    const jump = this.sprung;
    this.sprung = false;
    return jump;
  }

  /**
   * A gamepad with the usual layout: left stick to move, right stick to look, triggers for power and brake, A / B up and down (jump),
   * Y in and out, right-hand stick pressed for the camera, X for the autopilot. `act` is told each action once.
   */
  readPad(pad: Pick<Gamepad, "axes" | "buttons" | "mapping" | "connected"> | null | undefined, act: (code: string) => void): void {
    if (!pad?.connected || pad.mapping !== "standard") {
      this.pad = null;
      return;
    }
    const before = this.pad?.codes ?? new Set<string>();
    const codes = new Set<string>();
    for (const [button, code] of PAD_BUTTONS) if (pad.buttons[button]?.pressed) codes.add(code);
    for (const code of codes) if (!before.has(code) && GAME_KEYS.has(code)) { if (code === "Space") this.sprung = true; else act(code); }
    const [lx, ly] = stickOf(pad.axes[2] ?? 0, pad.axes[3] ?? 0);
    if (lx !== 0 || ly !== 0) this.look(lx * PAD_LOOK_PX, ly * PAD_LOOK_PX);
    this.pad = { stick: stickOf(pad.axes[0] ?? 0, -(pad.axes[1] ?? 0)), gas: (pad.buttons[7]?.value ?? 0) - (pad.buttons[6]?.value ?? 0), codes };
  }

  key(code: string, down: boolean): void {
    if (code === "Space" && down && !this.held.has(code)) this.sprung = true;
    if (!MOVE_KEYS.has(code) && code !== "Space") return;
    if (down) this.held.add(code);
    else this.held.delete(code);
  }

  /** Releases everything: window blur (requirement 3.5), XR session, mode switch. */
  clear(): void {
    this.pointers.clear();
    this.held.clear();
    this.thumb = [0, 0];
    this.pad = null;
    this.sprung = false;
    this.reset();
  }

  /** True while a pointer is down (dragging). */
  get dragging(): boolean {
    return this.pointers.size > 0;
  }

  drain(out: NavigationDelta): NavigationDelta {
    const k = out.keys;
    const has = (code: string): number => (this.held.has(code) ? 1 : 0);
    const [sx, sy] = [this.thumb[0] + (this.pad?.stick[0] ?? 0), this.thumb[1] + (this.pad?.stick[1] ?? 0)];
    const one = (v: number): number => Math.max(-1, Math.min(1, v));
    k.forward = this.driving ? 0 : one(Math.sign(has("KeyW") + has("KeyZ")) - has("KeyS") + sy);
    k.right = this.driving ? 0 : one(has("KeyD") - has("KeyA") + sx);
    k.turn = has("KeyE") - has("KeyQ") + (this.driving ? 0 : has("ArrowRight") - has("ArrowLeft"));
    k.tilt = this.driving ? 0 : has("ArrowUp") - has("ArrowDown");
    k.zoom =
      Math.sign(has("Equal") + has("NumpadAdd")) -
      Math.sign(has("Minus") + has("NumpadSubtract"));
    k.fast = this.held.has("ShiftLeft") || this.held.has("ShiftRight") || Math.hypot(sx, sy) > STICK_RUN;
    out.orbitX = this.orbitX;
    out.orbitY = this.orbitY;
    out.panX = this.panX;
    out.panY = this.panY;
    out.zoom = this.zoomFactor;
    out.moved =
      this.moved ||
      k.forward !== 0 ||
      k.right !== 0 ||
      k.turn !== 0 ||
      k.tilt !== 0 ||
      k.zoom !== 0;
    this.reset();
    return out;
  }

  private reset(): void {
    this.orbitX = 0;
    this.orbitY = 0;
    this.panX = 0;
    this.panY = 0;
    this.zoomFactor = 1;
    this.moved = false;
  }

  private updatePair(): void {
    const [a, b] = [...this.pointers.values()];
    if (!a || !b) return;
    this.spread = Math.hypot(a.x - b.x, a.y - b.y);
    this.midX = (a.x + b.x) / 2;
    this.midY = (a.y + b.y) / 2;
  }
}

/** True when keyboard shortcuts must not fire: focus in a text field, a select or an editable element (3.3). */
export function isEditableTarget(target: EventTarget | null): boolean {
  if (!target || typeof (target as { tagName?: unknown }).tagName !== "string")
    return false;
  const el = target as HTMLElement;
  if (el.isContentEditable) return true;
  // A form that keeps the arrow keys for its sliders (player shortcuts: OWN_ARROWS_ATTR).
  if (typeof el.closest === "function" && el.closest("[data-own-arrows]")) return true;
  const tag = el.tagName;
  if (tag === "TEXTAREA" || tag === "SELECT") return true;
  if (tag !== "INPUT") return false;
  // Buttons and sliders do not take text: the seek slider keeps the camera keys working.
  const type = (el as HTMLInputElement).type;
  return ![
    "button",
    "checkbox",
    "radio",
    "range",
    "reset",
    "submit",
    "color",
    "file",
    "image",
  ].includes(type);
}

/** Keyboard events with a modifier (except Shift) are left to the browser and the page. */
export function hasCommandModifier(
  event: Pick<KeyboardEvent, "ctrlKey" | "altKey" | "metaKey">,
): boolean {
  return event.ctrlKey || event.altKey || event.metaKey;
}

/** Wheel delta → zoom factor (`deltaMode` 1 = lines, 2 = pages). */
export function wheelFactor(
  deltaY: number,
  deltaMode: number,
  perPixel: number,
): number {
  const px =
    deltaMode === 1 ? deltaY * 16 : deltaMode === 2 ? deltaY * 400 : deltaY;
  return Math.exp(Math.max(-400, Math.min(400, px)) * perPixel);
}

/**
 * Attaches the input to the canvas and the window. Events are taken only while `isEnabled()` (explore mode, not in
 * XR); returns the function that removes every listener (requirement 6.3).
 */
export function bindNavigationInput(
  canvas: HTMLElement,
  input: NavigationInput,
  isEnabled: () => boolean,
  options: {
    wheelPerPixel: number;
    win?: Window;
    lockLook?: (button: number) => boolean;
    /** The keys that belong to the game now (on foot, in a vehicle): the shortcuts of the page do not see them. */
    claims?: (code: string) => boolean;
    /** Get in or out (F), camera (V), autopilot (X). */
    act?: (code: string) => void;
  },
): () => void {
  const win = options.win ?? window;
  const down = (e: PointerEvent): void => {
    if (!isEnabled()) return;
    // Walk mode: holding a button locks the pointer, so the head turns without end (360°, up and down).
    if (e.pointerType === "mouse" && options.lockLook?.(e.button) === true) {
      canvas.requestPointerLock?.();
      return;
    }
    input.pointerDown(e.pointerId, e.clientX, e.clientY, e.button, e.shiftKey);
    canvas.setPointerCapture?.(e.pointerId);
  };
  const locked = (): boolean =>
    canvas.ownerDocument?.pointerLockElement === canvas;
  const move = (e: PointerEvent): void => {
    if (!isEnabled()) return;
    if (locked()) input.look(e.movementX, e.movementY);
    else input.pointerMove(e.pointerId, e.clientX, e.clientY);
  };
  const up = (e: PointerEvent): void => {
    if (locked()) canvas.ownerDocument.exitPointerLock();
    input.pointerUp(e.pointerId);
    if (canvas.hasPointerCapture?.(e.pointerId))
      canvas.releasePointerCapture(e.pointerId);
  };
  const wheel = (e: WheelEvent): void => {
    if (!isEnabled()) return;
    e.preventDefault(); // the page must not scroll while zooming the camera
    input.wheel(wheelFactor(e.deltaY, e.deltaMode, options.wheelPerPixel));
  };
  const menu = (e: Event): void => {
    if (isEnabled()) e.preventDefault(); // right-drag pans
  };
  const keyDown = (e: KeyboardEvent): void => {
    if (
      !isEnabled() ||
      hasCommandModifier(e) ||
      isEditableTarget(e.target) ||
      !isNavigationKey(e.code)
    )
      return;
    if (e.code.startsWith("Arrow") && options.lockLook?.(BUTTON_RIGHT) === true)
      e.preventDefault(); // arrows look, the page must not scroll
    input.key(e.code, true);
  };
  const keyUp = (e: KeyboardEvent): void => input.key(e.code, false);
  const claim = (e: KeyboardEvent): void => {
    if (!isEnabled() || hasCommandModifier(e) || isEditableTarget(e.target) || options.claims?.(e.code) !== true) return;
    e.preventDefault(); // Space must not press a focused button nor scroll the page
    e.stopImmediatePropagation();
    if (e.type === "keyup") input.key(e.code, false);
    else if (GAME_KEYS.has(e.code) && e.code !== "Space") {
      if (!e.repeat) options.act?.(e.code);
    } else input.key(e.code, true);
  };
  const blur = (): void => input.clear();

  canvas.addEventListener("pointerdown", down);
  canvas.addEventListener("pointermove", move);
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("wheel", wheel, { passive: false });
  canvas.addEventListener("contextmenu", menu);
  win.addEventListener("keydown", claim, true);
  win.addEventListener("keyup", claim, true);
  win.addEventListener("keydown", keyDown);
  win.addEventListener("keyup", keyUp);
  win.addEventListener("blur", blur);
  return () => {
    canvas.removeEventListener("pointerdown", down);
    canvas.removeEventListener("pointermove", move);
    canvas.removeEventListener("pointerup", up);
    canvas.removeEventListener("pointercancel", up);
    canvas.removeEventListener("wheel", wheel);
    canvas.removeEventListener("contextmenu", menu);
    win.removeEventListener("keydown", claim, true);
    win.removeEventListener("keyup", claim, true);
    win.removeEventListener("keydown", keyDown);
    win.removeEventListener("keyup", keyUp);
    win.removeEventListener("blur", blur);
    input.clear();
  };
}
