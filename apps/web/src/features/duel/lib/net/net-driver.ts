/** A fight on two devices, moved on at the pace of the page. What is only guessed is shown, but for the end of the match (requirement 8.6): the picture holds still for a few ticks until it is certain. */
import { begin, type FightState, type Match } from '@/engine/duel/fight';
import { pack, Session, unpack } from '@/engine/duel/rollback';
import type { Driver } from '../arena';

/** Corrections of more ticks than this are seen. */
const SEEN = 3;
/** Since the beginning: ticks played, corrections that were seen, ticks waited. */
export interface Corrections {
  readonly ticks: number;
  readonly seen: number;
  readonly waits: number;
}

export class NetDriver implements Driver {
  state: FightState;
  private readonly session: Session;
  private most = 0;
  private seen = 0;
  private waits = 0;

  constructor(
    match: Match,
    side: 0 | 1,
    private readonly hands: () => number,
    private readonly send: (packet: Uint8Array) => void,
  ) {
    this.session = new Session(match, side);
    this.state = begin(match);
  }

  tick(): void {
    const { session } = this;
    const { state, back, waits } = session.advance(this.hands());
    this.send(pack(session.packet()));
    this.most = Math.max(this.most, back);
    if (back > SEEN) this.seen++;
    if (waits) this.waits++;
    if (!state.over || session.sure >= session.at - state.since) this.state = state;
  }
  /** False for anything that is not a packet. */
  hear(bytes: ArrayBuffer): boolean {
    const packet = unpack(bytes);
    if (packet) this.session.receive(packet);
    return packet !== null;
  }
  /** The two devices no longer play the same fight. */
  get apart(): boolean {
    return this.session.apart;
  }
  get totals(): Corrections {
    return { ticks: this.session.at, seen: this.seen, waits: this.waits };
  }
  /** Most ticks taken back at once since it was last asked. */
  back(): number {
    const { most } = this;
    this.most = 0;
    return most;
  }
}
