/** What the players press, from every kind of device, as the buttons of the fight. Keys are places on the keyboard, not letters: the same hand on every layout. */
import { BUTTON } from '@/engine/duel/buttons';

type Keys = Readonly<Record<string, number>>;
const { left, right, up, down, light, heavy, power, guard, throw: grab, punch, kick } = BUTTON;

/** Two players share a keyboard: one on its left half, one on its right half and the arrows. Alone, both halves are ours. */
export const KEYS: readonly [Keys, Keys] = [
  { KeyA: left, KeyD: right, KeyW: up, KeyS: down, KeyF: light, KeyG: heavy, KeyH: power, KeyT: grab, KeyR: punch, KeyV: kick, Space: guard },
  {
    ArrowLeft: left, ArrowRight: right, ArrowUp: up, ArrowDown: down, KeyJ: light, KeyK: heavy, KeyL: power, KeyI: grab, KeyU: punch, KeyM: kick, KeyO: guard,
    Numpad1: light, Numpad2: heavy, Numpad3: power, Numpad5: grab, Numpad4: punch, Numpad6: kick, Numpad0: guard,
  },
];
/** What the help shows: one key for each button, the same order everywhere. */
export const SHOWN = [
  { button: 'punch', keys: ['KeyR', 'KeyU'] },
  { button: 'kick', keys: ['KeyV', 'KeyM'] },
  { button: 'light', keys: ['KeyF', 'KeyJ'] },
  { button: 'heavy', keys: ['KeyG', 'KeyK'] },
  { button: 'power', keys: ['KeyH', 'KeyL'] },
  { button: 'throw', keys: ['KeyT', 'KeyI'] },
  { button: 'guard', keys: ['Space', 'KeyO'] },
] as const;

/** Buttons of a gamepad (standard layout), and how far a stick goes before it counts. */
const PAD: Readonly<Record<number, number>> = { 0: grab, 1: power, 2: light, 3: heavy, 4: power | heavy, 5: guard, 6: punch, 7: kick, 12: up, 13: down, 14: left, 15: right };
export const PAD_PAUSE = 9;
const STICK = 0.5;
type PadLike = Pick<Gamepad, 'axes' | 'buttons'>;
export function padButtons({ axes, buttons }: PadLike): number {
  let held = 0;
  buttons.forEach((b, i) => {
    if (b.pressed) held |= PAD[i] ?? 0;
  });
  const [x = 0, y = 0] = axes;
  return held | (x < -STICK ? left : x > STICK ? right : 0) | (y < -STICK ? up : y > STICK ? down : 0);
}

export class Hands {
  /** What each finger holds on the screen. */
  private readonly fingers = new Map<number, number>();
  private readonly keys = new Set<string>();
  /** Pressed since each side was last read: a touch shorter than a picture of a slow phone counts all the same. */
  private readonly fresh: [number, number] = [0, 0];
  private paused = false;

  constructor(
    private readonly two: boolean,
    private readonly pause: () => void,
    private readonly pads: () => readonly (PadLike | null)[] = () => (typeof navigator === 'undefined' || !navigator.getGamepads ? [] : navigator.getGamepads()),
  ) {}

  /** Buttons of a side at this moment; alone, everything is for side 0. */
  read(side: 0 | 1): number {
    let held = this.fresh[side] | (side === 0 ? this.touched() : 0);
    this.fresh[side] = 0;
    for (const [half, keys] of KEYS.entries()) if (!this.two || half === side) for (const key of this.keys) held |= keys[key] ?? 0;
    const pads = this.pads().filter((p): p is PadLike => p !== null);
    for (const [i, pad] of pads.entries()) if (!this.two || i === side) held |= padButtons(pad);
    if (side === 0) {
      const asked = pads.some((p) => p.buttons[PAD_PAUSE]?.pressed);
      if (asked && !this.paused) this.pause();
      this.paused = asked;
    }
    return held;
  }

  /** A finger on the touch controls, or gone (null). Answers all that is held there. */
  finger(id: number, buttons: number | null): number {
    if (buttons === null) this.fingers.delete(id);
    else {
      this.fingers.set(id, buttons);
      this.fresh[0] |= buttons;
    }
    return this.touched();
  }
  letGo(): void {
    this.fingers.clear();
    this.fresh.fill(0);
  }
  private touched(): number {
    let held = 0;
    for (const buttons of this.fingers.values()) held |= buttons;
    return held;
  }

  /** Listens to the keyboard until the answer is called. */
  listen(target: Window): () => void {
    const down = (e: KeyboardEvent): void => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.code === 'Escape' || e.code === 'KeyP') {
        if (!e.repeat) this.pause();
        return;
      }
      if (!KEYS.some((keys) => e.code in keys)) return;
      e.preventDefault();
      this.keys.add(e.code);
      for (const [half, keys] of KEYS.entries()) this.fresh[this.two && half === 1 ? 1 : 0] |= keys[e.code] ?? 0;
    };
    const letGo = (e: KeyboardEvent): void => void this.keys.delete(e.code);
    const none = (): void => {
      this.keys.clear();
      this.fresh.fill(0);
    };
    target.addEventListener('keydown', down);
    target.addEventListener('keyup', letGo);
    target.addEventListener('blur', none);
    return () => {
      none();
      target.removeEventListener('keydown', down);
      target.removeEventListener('keyup', letGo);
      target.removeEventListener('blur', none);
    };
  }
}
