/** What a player can ask of a fighter: eleven bits, the same for a keyboard, a pad, a thumb on glass and a headset. This is all that ever travels between two devices. */
export const BUTTON = { left: 1, right: 2, up: 4, down: 8, light: 16, heavy: 32, power: 64, guard: 128, throw: 256, punch: 512, kick: 1024 } as const;
export type Button = keyof typeof BUTTON;

export const ALL_BUTTONS = 2047;
/** Buttons that start something: they are remembered for a moment when they come too early. */
export const BLOWS = BUTTON.light | BUTTON.heavy | BUTTON.power | BUTTON.throw | BUTTON.punch | BUTTON.kick;

const SIDES = BUTTON.left | BUTTON.right;
const UPDOWN = BUTTON.up | BUTTON.down;
/** Two opposite directions are none, or a keyboard could do what a stick cannot. */
export function clean(buttons: number): number {
  let b = buttons & ALL_BUTTONS;
  if ((b & SIDES) === SIDES) b &= ~SIDES;
  if ((b & UPDOWN) === UPDOWN) b &= ~UPDOWN;
  return b;
}
