/**
 * A room of two devices, seen from one of them: who is there, the way between them, what both chose, and the match that is played. No React; the page reads `seen()` and is told when it changes.
 * Side 0 made the room: it calls, chooses the place and the song, and says when a match starts.
 */
import { RULES_VERSION } from '@/engine/duel/rules';
import type { DuelSeat, DuelTold } from '@/templates/generated';
import { ROOM } from '../../consts/room.consts';
import { DirectLink, type Link, type LinkHears, type Signal } from './direct-link';
import type { Corrections } from './net-driver';
import { ServerLine, type LineEnd, type ServerLineHears } from './server-line';
import { frameButtons, frameEcho, parseTalk, readFrame, type Deal, type Start, type Talk } from './talk';

export type Verdict = 'they-left' | 'we-left' | 'cut' | 'apart' | 'versions';
/** Which relay may carry the fight when no direct way exists. `auto`: whichever answers, so that a full one does not matter. */
export type Through = 'auto' | DuelSeat['iceServers'][number]['by'];
export interface RoomSeen {
  /** Our line to the server; a word: it will not open again. */
  readonly line: 'opening' | 'open' | LineEnd;
  /** `stuck`: they are in the room, and no way to them is found. */
  readonly other: 'away' | 'finding' | 'stuck' | 'here';
  /** How the way goes, once it is open. */
  readonly path: 'direct' | 'relay' | null;
  readonly through: Through;
  /** Milliseconds for a word to go and come back. */
  readonly trip: number | null;
  /** Most ticks taken back at once in the last moments. */
  readonly back: number;
  /** Their page does not have our rules. */
  readonly versions: boolean;
  readonly mine: string;
  readonly theirs: string | null;
  readonly deal: Deal | null;
  readonly ready: { readonly mine: boolean; readonly theirs: boolean };
  /** The match that is played or was the last one played, and how it stopped before its end. */
  readonly start: Start | null;
  readonly playing: boolean;
  readonly verdict: Verdict | null;
  /** Seconds they have been silent in a fight; 0 when they are heard. */
  readonly silent: number;
}
/** The fight of our side (`net-driver.ts`). */
export interface Played {
  readonly apart: boolean;
  readonly totals: Corrections;
  hear(bytes: ArrayBuffer): boolean;
  back(): number;
}
export interface RoomTools {
  readonly line: (hears: ServerLineHears) => Pick<ServerLine, 'say' | 'renew' | 'close'>;
  readonly link: (hears: LinkHears, through: Through) => Link;
  /** Milliseconds, never back. */
  readonly now: () => number;
  /** Our page is behind another one: it does not count the silence of the other device. */
  readonly hidden: () => boolean;
  /** Another word each time the page is loaded. */
  readonly page: string;
}
const toolsOf = ({ room, token, iceServers }: DuelSeat): RoomTools => ({
  line: (hears) => new ServerLine(room, token, hears),
  link: (hears, through) => new DirectLink(iceServers.filter(({ by }) => through === 'auto' || by === through), hears),
  now: () => performance.now(),
  hidden: () => document.hidden,
  page: Math.random().toString(36).slice(2, 12) || 'page',
});
/** Moments of which the worst correction is kept: two seconds. */
const BACKS = 4;

export class Room {
  readonly side: 0 | 1;
  private readonly tools: RoomTools;
  private readonly closesAt: number;
  private readonly line: ReturnType<RoomTools['line']>;
  private readonly timer: ReturnType<typeof setInterval>;
  private readonly listeners = new Set<() => void>();
  private view: RoomSeen;

  private link: Link | null = null;
  /** Number of the call that made `link`. */
  private call = 0;
  private calledAt = -Infinity;
  private there = false;
  private seekingSince = 0;
  private renewAt = 0;
  private renewIn: number = ROOM.renew;

  private pings = 0;
  private readonly asked = new Map<number, number>();
  private backs: number[] = [];
  private beatAt: number;
  private linkHeardAt = 0;
  private playHeardAt = 0;

  /** Number of the last match, for both. */
  private n = 0;
  /** The last one that began here, and the last one we stopped: said again when a new way is found, for the first word may have been lost. */
  private begun = 0;
  private stopped: Extract<Talk, { kind: 'stop' }> | null = null;
  private theirPage: string | null = null;
  private theirReady: string | null = null;
  private myReady: { readonly words: string; readonly start: Omit<Start, 'n'> } | null = null;
  private played: Played | null = null;

  constructor(seat: DuelSeat, first: { fighter: string; deal: Deal }, tools: RoomTools = toolsOf(seat)) {
    this.side = seat.side === 0 ? 0 : 1;
    this.tools = tools;
    this.beatAt = tools.now();
    this.view = {
      line: 'opening', other: 'away', path: null, through: 'auto', trip: null, back: 0, versions: false, mine: first.fighter, theirs: null, deal: this.side === 0 ? first.deal : null,
      ready: { mine: false, theirs: false }, start: null, playing: false, verdict: null, silent: 0,
    };
    this.closesAt = Date.parse(seat.closesAt);
    this.line = tools.line({ told: (message) => this.told(message), lost: () => this.see({ line: 'opening' }), ended: (why) => this.ended(why) });
    this.timer = setInterval(() => this.beat(), ROOM.beat);
  }

  seen = (): RoomSeen => this.view;
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  /** What we want now. Whoever is ready has chosen: only side 0 can still change the place or the song, and both must then say it again. */
  choose({ fighter, deal }: { fighter?: string; deal?: Deal }): void {
    if (fighter && fighter !== this.view.mine) {
      this.see({ mine: fighter });
      this.sayMe();
    }
    const old = this.view.deal;
    if (deal && this.side === 0 && (deal.place !== old?.place || deal.music !== old?.music)) {
      this.see({ deal });
      this.say({ kind: 'deal', deal });
    }
  }
  /** Another relay, for our end of the way; one that is good for one of us is good for both. The way is made again. */
  relay(through: Through): void {
    if (through === this.view.through || this.view.playing) return;
    this.link?.close();
    this.link = null;
    this.seekingSince = this.tools.now();
    this.see({ through });
    // Only side 0 calls; it hears that we are here again when our line is opened again.
    if (this.side === 1) this.line.renew();
    else if (this.there) this.ring();
  }
  /** Everything is loaded and we want to fight: what the match would be, by our own files. Side 0's numbers are the ones played. */
  ready(start: Omit<Start, 'n'>): void {
    const words = this.words();
    if (!words) return;
    this.myReady = { words, start };
    this.sayMe();
    this.see({});
    this.begin();
  }
  /** Our side of the match is made: the other one's buttons go there. */
  play(played: Played | null): void {
    this.played = played;
  }
  send(n: number, packet: Uint8Array): void {
    this.link?.fight(frameButtons(n, packet));
  }
  /** For the measuring script. */
  totals(): Corrections | null {
    return this.played?.totals ?? null;
  }
  /** The end was reached and seen: nobody can lose it by leaving now. */
  finish(): void {
    if (this.view.playing) this.see({ playing: false, silent: 0 });
  }
  /** Gives this match up; we stay in the room. */
  giveUp(): void {
    if (this.view.playing) this.stop('left', 'we-left');
  }
  /** Back to the choices. */
  clear(): void {
    if (!this.view.playing) this.see({ start: null, verdict: null });
  }
  /** Leaves for good: the room is over for both. */
  leave(): void {
    this.giveUp();
    this.line.say({ kind: 'leave' });
    this.close();
  }
  /** The page goes away; the place stays ours. */
  close(): void {
    clearInterval(this.timer);
    this.line.close();
    this.link?.close();
    this.link = null;
    this.listeners.clear();
  }

  // ---- the server's line

  private told(message: DuelTold): void {
    switch (message.kind) {
      case 'entered':
        this.see({ line: 'open' });
        return;
      case 'other':
        if (message.here && !this.there) this.seekingSince = this.tools.now();
        this.there = message.here;
        // Heard a moment ago, the way is good: only a line to the server was cut.
        if (message.here && this.side === 0 && !this.heardLately()) this.ring();
        this.see({});
        return;
      case 'closed':
        // At the end of its time a room closes under two who still play: the fight does not need it.
        if (this.view.playing && Date.now() < this.closesAt - ROOM.left) this.verdict('they-left');
        return;
      default:
        this.signal(message);
    }
  }
  private ended(why: LineEnd): void {
    this.there = false;
    this.see({ line: why });
  }

  // ---- the way between both

  /** Side 0 calls; what is left of the call before is dropped. */
  private ring(): void {
    this.calledAt = this.tools.now();
    this.open(this.call + 1).offer();
  }
  private open(call: number): Link {
    this.link?.close();
    this.call = call;
    this.asked.clear();
    const mine: Link = this.tools.link({
      signal: (signal) => void (this.link === mine && this.line.say({ ...signal, call } as Signal)),
      opened: () => {
        if (this.link !== mine) return;
        this.linkHeardAt = this.tools.now();
        this.renewIn = ROOM.renew;
        this.say({ kind: 'hello', rules: RULES_VERSION, page: this.tools.page, n: this.n });
        this.ping();
        void mine.path().then((path) => this.link === mine && this.see({ path }));
      },
      talk: (text) => {
        if (this.link !== mine) return;
        this.linkHeardAt = this.tools.now();
        const talk = parseTalk(text);
        if (talk) this.hear(talk);
      },
      fight: (bytes) => void (this.link === mine && this.frame(bytes)),
    }, this.view.through);
    this.link = mine;
    return mine;
  }
  private signal(signal: Signal): void {
    if (signal.kind === 'offer') {
      if (this.side === 1) this.open(signal.call).hear(signal);
    } else if (signal.call === this.call) this.link?.hear(signal);
  }
  private heardLately(): boolean {
    return Boolean(this.link?.open) && this.tools.now() - this.linkHeardAt < 2 * ROOM.beat;
  }
  private ping(): void {
    const id = ++this.pings;
    this.asked.set(id, this.tools.now());
    if (this.asked.size > 20) this.asked.delete(this.asked.keys().next().value!);
    this.link?.fight(frameEcho(2, id));
  }
  private frame(bytes: ArrayBuffer): void {
    const now = this.tools.now();
    const frame = readFrame(bytes);
    if (!frame) return;
    this.linkHeardAt = now;
    if (frame.kind === 'buttons') {
      if (!this.view.start || frame.n !== (this.view.start.n & 255) || !this.played?.hear(frame.packet)) return;
      this.playHeardAt = now;
      if (this.view.silent) this.see({ silent: 0 });
    } else if (frame.kind === 'ping') this.link?.fight(frameEcho(3, frame.id));
    else {
      const at = this.asked.get(frame.id);
      if (at === undefined) return;
      this.asked.delete(frame.id);
      const { trip } = this.view;
      this.see({ trip: Math.round(trip === null ? now - at : trip + (now - at - trip) / 4) });
    }
  }

  // ---- what both say

  private say(talk: Talk): void {
    this.link?.talk(JSON.stringify(talk));
  }
  private sayMe(): void {
    this.say({ kind: 'me', fighter: this.view.mine, ready: this.myReady?.words ?? null });
  }
  private hear(talk: Talk): void {
    switch (talk.kind) {
      case 'hello': {
        const again = this.theirPage !== null && this.theirPage !== talk.page;
        this.theirPage = talk.page;
        this.n = Math.max(this.n, talk.n);
        if (again) this.theirReady = null;
        // Loaded again, their page knows nothing of the fight: they left it.
        if (again && this.view.playing) this.stop('waited', 'they-left');
        this.see({ versions: talk.rules !== RULES_VERSION, ...(again && { theirs: null }) });
        this.sayMe();
        if (this.stopped?.n === this.n) this.say(this.stopped);
        if (this.side === 0) {
          if (this.view.deal) this.say({ kind: 'deal', deal: this.view.deal });
          // The first one may have been lost with the way it was said on.
          if (this.view.playing && this.view.start) this.say({ kind: 'start', start: this.view.start });
        }
        return;
      }
      case 'me':
        this.theirReady = talk.ready;
        this.see({ theirs: talk.fighter });
        this.begin();
        return;
      case 'deal':
        if (this.side === 1) this.see({ deal: talk.deal });
        return;
      case 'start':
        if (this.side === 1 && talk.start.n > this.begun) this.go(talk.start);
        return;
      case 'stop':
        if (talk.n !== this.view.start?.n || !this.view.playing) return;
        this.verdict(talk.why === 'left' ? 'they-left' : talk.why === 'waited' ? 'we-left' : talk.why);
    }
  }
  /** The next match in words, the same for both. A change of anything makes the words of before worth nothing. */
  private words(): string | null {
    const { mine, theirs, deal } = this.view;
    return theirs && deal ? [this.n + 1, ...(this.side === 0 ? [mine, theirs] : [theirs, mine]), deal.place ?? '', deal.music].join('|') : null;
  }
  private begin(): void {
    const words = this.words();
    if (this.side !== 0 || this.view.versions || this.view.playing || !words || this.myReady?.words !== words || this.theirReady !== words) return;
    const start = { ...this.myReady.start, n: this.n + 1 };
    this.say({ kind: 'start', start });
    this.go(start);
  }
  private go(start: Start): void {
    const same = this.myReady?.start.sum === start.sum;
    this.n = this.begun = start.n;
    this.played = null;
    this.playHeardAt = this.tools.now();
    this.backs = [];
    this.see({ start, playing: same, verdict: null, silent: 0, back: 0 });
    if (!same) this.stop('versions', 'versions');
  }
  private stop(why: Extract<Talk, { kind: 'stop' }>['why'], verdict: Verdict): void {
    this.stopped = { kind: 'stop', n: this.begun, why };
    this.say(this.stopped);
    this.verdict(verdict);
  }
  private verdict(verdict: Verdict): void {
    this.see({ playing: false, verdict, silent: 0 });
  }

  // ---- the time that goes by

  private beat(): void {
    const { now: clock, hidden } = this.tools;
    const now = clock();
    const slept = now - this.beatAt > ROOM.slept;
    this.beatAt = now;
    if (slept) {
      this.linkHeardAt = Math.max(this.linkHeardAt, now - ROOM.beat);
      this.playHeardAt = now;
      this.renewAt = 0;
    }
    if (hidden()) this.playHeardAt = now;

    if (this.link?.open) {
      if (now - this.linkHeardAt > ROOM.dead) {
        this.link.close();
        this.link = null;
        this.seekingSince = now;
        // Is it them or us? Our line to the server, opened again, will tell.
        this.renewAt = now;
      } else this.ping();
    }
    if (!this.link?.open) this.seek(now, slept);
    if (this.view.playing) this.watch(now);
    this.see({});
  }
  /** No way to them: side 0 calls again, and a line to the server that may be dead is opened again. */
  private seek(now: number, slept: boolean): void {
    if (this.there && this.side === 0 && now - this.calledAt > ROOM.offer) this.ring();
    if (!slept && !this.there) return;
    if (!this.renewAt) this.renewAt = slept ? now : now + this.renewIn;
    if (now < this.renewAt) return;
    this.renewIn *= 2;
    this.renewAt = now + this.renewIn;
    this.line.renew();
  }
  private watch(now: number): void {
    if (this.played) {
      this.backs = [...this.backs.slice(1 - BACKS), this.played.back()];
      this.see({ back: Math.max(...this.backs) });
      if (this.played.apart) {
        this.stop('apart', 'apart');
        return;
      }
    }
    const quiet = now - this.playHeardAt;
    this.see({ silent: quiet > ROOM.quiet ? Math.floor(quiet / 1000) : 0 });
    // Without the server either, we are the one who is cut off.
    if (quiet > ROOM.left) this.stop('waited', this.view.line === 'open' || this.link?.open ? 'they-left' : 'cut');
  }

  private see(next: Partial<RoomSeen>): void {
    const { link, there, view } = this;
    const other = link?.open ? 'here' : !there ? 'away' : this.tools.now() - this.seekingSince > ROOM.stuck ? 'stuck' : 'finding';
    this.view = { ...view, ...next, other, ...(other !== 'here' && { trip: null, path: null }) };
    const words = this.words();
    const mine = words !== null && this.myReady?.words === words;
    const theirs = words !== null && this.theirReady === words;
    if (mine !== view.ready.mine || theirs !== view.ready.theirs) this.view = { ...this.view, ready: { mine, theirs } };
    if ((Object.keys(view) as (keyof RoomSeen)[]).every((key) => this.view[key] === view[key])) this.view = view;
    else for (const listener of this.listeners) listener();
  }
}
