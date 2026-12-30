/** Two rooms, a server and a way between them that is late, loses and can be cut, all on the clock of the test (`vi.useFakeTimers`). */
import { dice } from '@/engine/duel/fight.fixture';
import type { DuelSeat, DuelTold } from '@/templates/generated';
import type { LinkHears } from './direct-link';
import { Room, type RoomTools } from './room';
import type { ServerLineHears } from './server-line';

export interface World {
  readonly rooms: [Room, Room];
  /** Milliseconds one way, and how many of a hundred quick packets are lost. */
  late: number;
  lost: number;
  /** Nothing goes between the two devices any more. */
  cut: boolean;
  /** This device reaches nobody at all. */
  readonly off: [boolean, boolean];
  readonly hidden: [boolean, boolean];
  /** Relays each side asked for, one for each way it made. */
  readonly through: [string[], string[]];
  /** What the server was asked to hand over. */
  readonly calls: string[];
  /** The page of this side is loaded again. */
  again(side: 0 | 1): Room;
  close(): void;
}
export const DEAL = { place: 'ondin', music: 'none' } as const;
const FIGHTERS = ['ondin', 'feo'] as const;

export function world({ late = 20, lost = 0, seed = 7 } = {}): World {
  const roll = dice(seed);
  const lines: [ServerLineHears | null, ServerLineHears | null] = [null, null];
  const links: [{ call: number; hears: LinkHears; open: boolean } | null, { call: number; hears: LinkHears; open: boolean } | null] = [null, null];
  let pages = 0;
  const other = (side: 0 | 1): 0 | 1 => (side === 0 ? 1 : 0);

  const tools = (side: 0 | 1): RoomTools => {
    let calling = 0;
    return {
      page: `page-${++pages}`,
      now: () => performance.now(),
      hidden: () => w.hidden[side],
      line(hears) {
        const tell = (to: 0 | 1, message: DuelTold): void => {
          const line = lines[to];
          setTimeout(() => {
            if (line && lines[to] === line && !w.off[to]) line.told(message);
          }, 5);
        };
        const enter = (): void => {
          if (w.off[side]) return void setTimeout(enter, 400);
          lines[side] = hears;
          tell(side, { kind: 'entered', side });
          if (!lines[other(side)]) return;
          tell(side, { kind: 'other', here: true });
          tell(other(side), { kind: 'other', here: true });
        };
        setTimeout(enter, 5);
        return {
          say(message) {
            if (lines[side] !== hears || w.off[side]) return false;
            w.calls.push(`${side} ${message.kind}`);
            if (message.kind === 'leave') tell(other(side), { kind: 'closed' });
            else if (message.kind !== 'enter') {
              calling = message.call;
              tell(other(side), message);
            }
            return true;
          },
          renew() {
            lines[side] = null;
            hears.lost();
            setTimeout(enter, 5);
          },
          close: () => void (lines[side] = null),
        };
      },
      link(hears, through) {
        w.through[side].push(through);
        const mine = { call: -1, hears, open: false };
        links[side] = mine;
        const theirs = (): (typeof links)[0] => {
          const them = links[other(side)];
          return them && them.call === mine.call && mine.open && links[side] === mine && !w.cut && !w.off[0] && !w.off[1] ? them : null;
        };
        /** A browser looks for a way as long as the call is not given up. */
        const opens = (): void => {
          const them = links[other(side)];
          if (links[side] !== mine || !them || them.call !== mine.call) return;
          if (w.cut || w.off[0] || w.off[1]) return void setTimeout(opens, 300);
          mine.open = them.open = true;
          hears.opened();
          them.hears.opened();
        };
        const go = (wait: number, work: () => void): void => {
          if (theirs()) setTimeout(() => theirs() && work(), wait);
        };
        return {
          get open() {
            return mine.open;
          },
          path: () => Promise.resolve(w.through.some((all) => all.at(-1) !== 'auto') ? 'relay' : 'direct'),
          offer() {
            hears.signal({ kind: 'offer', sdp: 'o' });
            mine.call = calling;
          },
          hear(signal) {
            if (signal.kind === 'answer') setTimeout(opens, 2 * w.late);
            if (signal.kind !== 'offer') return;
            hears.signal({ kind: 'answer', sdp: 'a' });
            mine.call = calling;
          },
          /** Sent again until it arrives, or until this way is given up. */
          talk(text) {
            const say = (): void => {
              const them = theirs();
              if (them) them.hears.talk(text);
              else if (mine.open) setTimeout(say, 100);
            };
            setTimeout(say, w.late);
          },
          fight(bytes) {
            if (roll(100) >= w.lost) go(w.late + roll(8), () => theirs()!.hears.fight(bytes.slice().buffer));
          },
          close() {
            mine.open = false;
            if (links[side] === mine) links[side] = null;
          },
        };
      },
    };
  };
  const seat = (side: 0 | 1): DuelSeat => ({ room: 'r', side, token: `t${side}`, iceServers: [], closesAt: new Date(Date.now() + 3 * 3600_000).toISOString() });
  const enter = (side: 0 | 1): Room => new Room(seat(side), { fighter: FIGHTERS[side], deal: DEAL }, tools(side));
  const w: World = {
    rooms: [] as unknown as [Room, Room],
    late, lost, cut: false, off: [false, false], hidden: [false, false], through: [[], []], calls: [],
    again(side) {
      w.rooms[side].close();
      return (w.rooms[side] = enter(side));
    },
    close: () => w.rooms.forEach((room) => room.close()),
  };
  w.rooms.push(enter(0), enter(1));
  return w;
}
