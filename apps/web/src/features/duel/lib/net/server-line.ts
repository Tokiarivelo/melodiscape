/** Our line to the server: it only says who is there and hands over what two devices need to find each other. It opens itself again until the room is over. */
import { DuelToldSchema, type DuelSaid, type DuelTold } from '@/templates/generated';

export type LineEnd = 'gone' | 'elsewhere' | 'refused';
export interface ServerLineHears {
  told(message: DuelTold): void;
  /** Cut; it is being opened again. */
  lost(): void;
  /** It will not open again. */
  ended(why: LineEnd): void;
}
/** Close codes of the API (`PROJECT.md` § 9). */
const ENDS: Readonly<Record<number, LineEnd>> = { 1000: 'gone', 4400: 'refused', 4404: 'gone', 4409: 'elsewhere' };
const TOO_MANY = 4429;
const WAITS = { first: 400, most: 5_000, tooMany: 15_000 } as const;
type SocketLike = Pick<WebSocket, 'readyState' | 'send' | 'close' | 'onopen' | 'onmessage' | 'onclose'>;

export class ServerLine {
  private socket: SocketLike | null = null;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private wait: number = WAITS.first;
  private over = false;

  constructor(
    private readonly room: string,
    private readonly token: string,
    private readonly hears: ServerLineHears,
    private readonly make: (path: string) => SocketLike = (path) => new WebSocket(new URL(path, location.href.replace(/^http/, 'ws'))),
  ) {
    this.open();
  }

  /** False when it is not open: what is said now would be lost. */
  say(message: DuelSaid): boolean {
    if (this.socket?.readyState !== WebSocket.OPEN) return false;
    this.socket.send(JSON.stringify(message));
    return true;
  }
  /** Opens again at once: after a sleep a line can be dead and not know it. */
  renew(): void {
    if (this.over) return;
    this.drop();
    this.hears.lost();
    this.open();
  }
  close(): void {
    this.over = true;
    this.drop();
  }

  private drop(): void {
    clearTimeout(this.timer);
    const old = this.socket;
    this.socket = null;
    if (!old) return;
    old.onopen = old.onmessage = old.onclose = null;
    old.close();
  }
  private open(): void {
    const socket = this.make(`/api/duels/${encodeURIComponent(this.room)}/line`);
    this.socket = socket;
    socket.onopen = () => socket.send(JSON.stringify({ kind: 'enter', token: this.token } satisfies DuelSaid));
    socket.onmessage = ({ data }: MessageEvent) => {
      const told = typeof data === 'string' ? DuelToldSchema.safeParse(json(data)).data : undefined;
      if (!told) return;
      if (told.kind === 'entered') this.wait = WAITS.first;
      this.hears.told(told);
    };
    socket.onclose = ({ code }: CloseEvent) => {
      if (this.over || this.socket !== socket) return;
      this.socket = null;
      const end = ENDS[code];
      if (end) {
        this.over = true;
        this.hears.ended(end);
        return;
      }
      this.hears.lost();
      this.timer = setTimeout(() => this.open(), code === TOO_MANY ? WAITS.tooMany : this.wait);
      this.wait = Math.min(WAITS.most, this.wait * 2);
    };
  }
}
function json(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}
