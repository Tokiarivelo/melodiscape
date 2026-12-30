import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { ServerLine } from './server-line';

class Socket {
  readyState: number = WebSocket.CONNECTING;
  readonly sent: unknown[] = [];
  onopen: WebSocket['onopen'] = null;
  onmessage: WebSocket['onmessage'] = null;
  onclose: WebSocket['onclose'] = null;
  close = vi.fn();
  constructor(readonly path: string) {}
  send(text: string): void {
    this.sent.push(JSON.parse(text));
  }
  opens(): void {
    this.readyState = WebSocket.OPEN;
    this.onopen?.call(this as never, {} as never);
  }
  tells(message: unknown): void {
    this.onmessage?.call(this as never, { data: typeof message === 'string' ? message : JSON.stringify(message) } as never);
  }
  ends(code: number): void {
    this.readyState = WebSocket.CLOSED;
    this.onclose?.call(this as never, { code } as never);
  }
}
const sockets: Socket[] = [];
const hears = { told: vi.fn(), lost: vi.fn(), ended: vi.fn() };
const make = (): ServerLine => new ServerLine('a b', 'secret', hears, (path) => sockets[sockets.push(new Socket(path)) - 1]! as unknown as WebSocket);
beforeEach(() => void vi.useFakeTimers());
afterEach(() => {
  sockets.length = 0;
  vi.clearAllMocks();
  vi.useRealTimers();
});

it('says its token first, never in the address, and hears only what is known', () => {
  const line = make();
  expect(line.say({ kind: 'leave' })).toBe(false);
  sockets[0]!.opens();
  expect(sockets[0]!.path).toBe('/api/duels/a%20b/line');
  expect(sockets[0]!.sent).toEqual([{ kind: 'enter', token: 'secret' }]);
  for (const wrong of ['{', { kind: 'win' }, { kind: 'other' }]) sockets[0]!.tells(wrong);
  expect(hears.told).not.toHaveBeenCalled();
  sockets[0]!.tells({ kind: 'other', here: true });
  expect(hears.told).toHaveBeenCalledWith({ kind: 'other', here: true });
  expect(line.say({ kind: 'leave' })).toBe(true);
});

it('opens itself again, later each time, until it has entered', () => {
  make();
  for (const [i, wait] of [400, 800, 1600].entries()) {
    sockets[i]!.ends(1006);
    vi.advanceTimersByTime(wait - 1);
    expect(sockets).toHaveLength(i + 1);
    vi.advanceTimersByTime(1);
    expect(sockets).toHaveLength(i + 2);
  }
  expect(hears.lost).toHaveBeenCalledTimes(3);
  sockets[3]!.opens();
  sockets[3]!.tells({ kind: 'entered', side: 0 });
  sockets[3]!.ends(1012);
  vi.advanceTimersByTime(400);
  expect(sockets).toHaveLength(5);
  sockets[4]!.ends(4429);
  vi.advanceTimersByTime(14_000);
  expect(sockets).toHaveLength(5);
});

it.each([[1000, 'gone'], [4404, 'gone'], [4409, 'elsewhere'], [4400, 'refused']] as const)('does not open again after %i', (code, why) => {
  const line = make();
  sockets[0]!.ends(code);
  line.renew();
  vi.advanceTimersByTime(60_000);
  expect(hears.ended).toHaveBeenCalledExactlyOnceWith(why);
  expect(sockets).toHaveLength(1);
});
