/**
 * One fight on two devices. Only buttons travel. Each device plays at once with what it knows and guesses the rest (the other one goes on holding what it held); when a guess was wrong it goes back to
 * that tick, plays again with the truth, and nobody waited. No network and no clock here: packets come in and go out as numbers, so the whole of it is tested on a false line that loses and mixes them.
 * Rules and sources: `docs/fighting-game-research.md` § 2.
 */
import { clean } from './buttons';
import { begin, step, sumOf, type FightState, type Match } from './fight';
import type { Pair } from './types';

export const NET = {
  /** Ticks between a press and its blow, the same for both: most packets arrive in this time and nothing has to be guessed. */
  delay: 2,
  /** How far it may go back; further, it waits. */
  most: 8,
  /** A sum of the state is compared every so many ticks. */
  sums: 60,
  /** The one ahead waits for a tick, at most so often, when it is ahead by more than this. */
  waits: 12,
  ahead: 1,
  /** Buttons sent again in one packet, at most: two seconds. */
  again: 120,
} as const;

export interface Packet {
  /** Tick the sender is at. */
  readonly at: number;
  /** Last tick whose buttons it has from us, without a hole. */
  readonly has: number;
  /** Its buttons from tick `first` on. */
  readonly first: number;
  readonly buttons: readonly number[];
  /** By how many ticks it believes to be ahead. */
  readonly ahead: number;
  /** Sum of its state at a tick where nothing was guessed. */
  readonly sumAt: number;
  readonly sum: number;
}

export interface Told {
  readonly state: FightState;
  /** Ticks played again just now. */
  readonly back: number;
  /** Nothing moved: the other one is too late, or we were ahead. */
  readonly waits: boolean;
}

export class Session {
  /** The next tick to play; `states[i]` is the fight before tick `i`. */
  at = 0;
  /** Two devices that no longer play the same fight: the match counts for nobody. */
  apart = false;
  private readonly states: FightState[];
  private readonly mine: number[] = [];
  private readonly theirs: number[] = [];
  /** What was played for the other one, right or guessed. */
  private readonly played: number[] = [];
  private wrong = Infinity;
  private acknowledged = -1;
  private theirAt = 0;
  private theirAhead = 0;
  private waited = 0;
  private readonly sums = new Map<number, number>();
  private readonly theirSums = new Map<number, number>();

  constructor(
    private readonly match: Match,
    private readonly side: 0 | 1,
    private readonly delay: number = NET.delay,
  ) {
    this.states = [begin(match)];
    // Nothing can be pressed before the delay is over.
    for (let i = 0; i < delay; i++) for (const side of [this.mine, this.theirs]) side.push(0);
  }

  get state(): FightState {
    return this.states[this.at]!;
  }
  /** Every tick before this one is certain: a knock-out there is one. */
  get sure(): number {
    return Math.min(this.at, this.theirs.length);
  }
  /** Ticks we are ahead of the other one, as far as we know. */
  get ahead(): number {
    return this.at - this.theirAt;
  }

  /** One tick, with the buttons held now. Called at the pace of the fight. */
  advance(buttons: number): Told {
    const back = this.correct();
    this.compare();
    if (this.at - this.theirs.length >= NET.most) return { state: this.state, back, waits: true };
    // Both see the other one late; the one who sees it later than it is seen is ahead.
    if (++this.waited >= NET.waits && (this.ahead - this.theirAhead) / 2 > NET.ahead) {
      this.waited = 0;
      return { state: this.state, back, waits: true };
    }
    this.mine.push(clean(buttons));
    this.play();
    return { state: this.state, back, waits: false };
  }

  /** What to send now: everything the other one has not said it has. */
  packet(): Packet {
    const first = Math.max(this.acknowledged + 1, this.mine.length - NET.again);
    const sumAt = [...this.sums.keys()].at(-1) ?? 0;
    return { at: this.at, has: this.theirs.length - 1, first, buttons: this.mine.slice(first), ahead: this.ahead, sumAt, sum: this.sums.get(sumAt) ?? 0 };
  }

  receive({ at, has, first, buttons, ahead, sumAt, sum }: Packet): void {
    this.acknowledged = Math.max(this.acknowledged, Math.min(has, this.mine.length - 1));
    if (at >= this.theirAt) {
      this.theirAt = at;
      this.theirAhead = ahead;
    }
    if (sumAt > 0) this.theirSums.set(sumAt, sum);
    // A hole can only be older packets still on their way: they are sent again.
    if (first > this.theirs.length) return;
    for (let i = this.theirs.length - first; i < buttons.length; i++) {
      const tick = this.theirs.length;
      const real = clean(buttons[i]!);
      this.theirs.push(real);
      if (tick < this.at && this.played[tick] !== real) this.wrong = Math.min(this.wrong, tick);
    }
  }

  private correct(): number {
    if (this.wrong >= this.at) {
      this.wrong = Infinity;
      return 0;
    }
    const until = this.at;
    this.at = this.wrong;
    this.wrong = Infinity;
    const back = until - this.at;
    while (this.at < until) this.play();
    return back;
  }

  private play(): void {
    const tick = this.at;
    const theirs = this.theirs[tick] ?? this.theirs.at(-1) ?? 0;
    this.played[tick] = theirs;
    const mine = this.mine[tick] ?? 0;
    const buttons: Pair<number> = this.side === 0 ? [mine, theirs] : [theirs, mine];
    this.states[tick + 1] = step(this.match, this.states[tick]!, buttons);
    this.at = tick + 1;
    // What can no longer change is let go.
    const old = tick - NET.most - NET.sums - 1;
    if (old >= 0) delete this.states[old];
  }

  private compare(): void {
    const { sure } = this;
    const at = sure - (sure % NET.sums);
    if (at > 0 && !this.sums.has(at) && this.states[at]) this.sums.set(at, sumOf(this.states[at]!));
    for (const [tick, sum] of this.theirSums) {
      const mine = this.sums.get(tick);
      if (mine === undefined) continue;
      if (mine !== sum) this.apart = true;
      this.theirSums.delete(tick);
    }
  }
}

const HEAD = 27;
/** A packet as bytes: 27, and two for each tick not yet acknowledged. */
export function pack(p: Packet): Uint8Array<ArrayBuffer> {
  const out = new Uint8Array(HEAD + p.buttons.length * 2);
  const v = new DataView(out.buffer);
  v.setUint8(0, 1);
  v.setUint32(1, p.at);
  v.setInt32(5, p.has);
  v.setUint32(9, p.first);
  v.setInt16(13, p.ahead);
  v.setUint32(15, p.sumAt);
  v.setUint32(19, p.sum);
  v.setUint32(23, p.buttons.length);
  p.buttons.forEach((b, i) => v.setUint16(HEAD + 2 * i, b));
  return out;
}
/** Null for anything that is not a packet of ours: it comes from somebody else's device. */
export function unpack(bytes: ArrayBuffer): Packet | null {
  if (bytes.byteLength < HEAD) return null;
  const v = new DataView(bytes);
  const many = v.getUint32(23);
  if (v.getUint8(0) !== 1 || many > NET.again || bytes.byteLength !== HEAD + many * 2) return null;
  return { at: v.getUint32(1), has: v.getInt32(5), first: v.getUint32(9), ahead: v.getInt16(13), sumAt: v.getUint32(15), sum: v.getUint32(19), buttons: Array.from({ length: many }, (_, i) => v.getUint16(HEAD + 2 * i)) };
}
