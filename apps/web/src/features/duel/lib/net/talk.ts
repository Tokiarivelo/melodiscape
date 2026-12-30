/** What two devices say to each other on the direct line, beside the buttons. It comes from somebody else's device: read with care, shown as text. */
import { z } from 'zod';

/** Letters, digits, `-` and `_`: an id may end in an address of ours. */
const id = z.string().regex(/^[\w-]{1,64}$/);
const whole = z.number().int().min(0);
export const DealSchema = z.object({ place: id.nullable(), music: id });
/** What the maker of the room chooses for both: the place and the song. Its name is read in our own catalogue, never said. */
export type Deal = Readonly<z.infer<typeof DealSchema>>;
export const StartSchema = z.object({ n: whole, length: whole.min(1).max(60 * 60 * 10), intro: whole.max(60 * 30), sum: whole });
/** One match, the same for both: its number, its ticks, and a sum of what both fighters can do. */
export type Start = Readonly<z.infer<typeof StartSchema>>;

const TalkSchema = z.discriminatedUnion('kind', [
  /** First words of every new way. `page` changes when the page was loaded again: its fight is lost. `n`: the last match it knows of. */
  z.object({ kind: z.literal('hello'), rules: whole, page: id, n: whole }),
  /** `ready`: the match it is ready for, in its own words; so a change by either makes both ready again. */
  z.object({ kind: z.literal('me'), fighter: id, ready: z.string().max(400).nullable() }),
  z.object({ kind: z.literal('deal'), deal: DealSchema }),
  z.object({ kind: z.literal('start'), start: StartSchema }),
  /** `left`: I leave this match. `waited`: you were silent for too long. `apart`: we no longer see the same fight. `versions`: our fighters are not the same. */
  z.object({ kind: z.literal('stop'), n: whole, why: z.enum(['left', 'waited', 'apart', 'versions']) }),
]);
export type Talk = z.infer<typeof TalkSchema>;

const LONGEST = 4_000;
export function parseTalk(text: string): Talk | null {
  if (text.length > LONGEST) return null;
  try {
    return TalkSchema.safeParse(JSON.parse(text)).data ?? null;
  } catch {
    return null;
  }
}

/** First byte of what goes on the quick channel. A packet of buttons also carries the number of its match: one of the match before may still be on its way. */
export const FRAME = { buttons: 1, ping: 2, pong: 3 } as const;
export function frameButtons(n: number, packet: Uint8Array): Uint8Array<ArrayBuffer> {
  const out = new Uint8Array(packet.length + 2);
  out[0] = FRAME.buttons;
  out[1] = n & 255;
  out.set(packet, 2);
  return out;
}
export function frameEcho(kind: 2 | 3, id: number): Uint8Array<ArrayBuffer> {
  const out = new Uint8Array(5);
  out[0] = kind;
  new DataView(out.buffer).setUint32(1, id);
  return out;
}
export type Frame = { readonly kind: 'buttons'; readonly n: number; readonly packet: ArrayBuffer } | { readonly kind: 'ping' | 'pong'; readonly id: number };
export function readFrame(bytes: ArrayBuffer): Frame | null {
  const v = new DataView(bytes);
  const kind = bytes.byteLength > 1 ? v.getUint8(0) : 0;
  if (kind === FRAME.buttons) return { kind: 'buttons', n: v.getUint8(1), packet: bytes.slice(2) };
  if ((kind === FRAME.ping || kind === FRAME.pong) && bytes.byteLength === 5) return { kind: kind === FRAME.ping ? 'ping' : 'pong', id: v.getUint32(1) };
  return null;
}
