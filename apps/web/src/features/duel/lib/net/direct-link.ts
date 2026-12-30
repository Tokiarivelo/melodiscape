/**
 * The way from one device to the other (WebRTC), with two channels: a quick one for the buttons, where a lost packet is never sent again (the next one carries the same buttons), and a sure one for the talk.
 * One object for one call: when it dies, the room makes another, with the next number.
 */
import type { DuelSaid, DuelSeat } from '@/templates/generated';

export type Signal = Extract<DuelSaid, { kind: 'offer' | 'answer' | 'candidate' }>;
type Bare<T> = T extends unknown ? Omit<T, 'call'> : never;
/** Without the number of the call: the room writes it. */
export type BareSignal = Bare<Signal>;
export interface LinkHears {
  /** To be handed to the other device by the server. */
  signal(signal: BareSignal): void;
  opened(): void;
  talk(text: string): void;
  fight(bytes: ArrayBuffer): void;
}
export interface Link {
  readonly open: boolean;
  /** Straight from one to the other, or carried by a relay; null when the browser does not say. */
  path(): Promise<'direct' | 'relay' | null>;
  /** The maker of the room calls. */
  offer(): void;
  hear(signal: BareSignal): void;
  talk(text: string): void;
  fight(bytes: Uint8Array<ArrayBuffer>): void;
  close(): void;
}
/** Packets that wait here are already late: better none than old ones. */
const FULL = 4_096;

export class DirectLink implements Link {
  private readonly peer: RTCPeerConnection;
  private readonly quick: RTCDataChannel;
  private readonly sure: RTCDataChannel;
  /** Signals are taken one after the other: an address means nothing before the offer it belongs to. */
  private turn: Promise<void> = Promise.resolve();
  private closed = false;

  constructor(
    ice: DuelSeat['iceServers'],
    private readonly hears: LinkHears,
  ) {
    this.peer = new RTCPeerConnection({ iceServers: ice.map(({ urls, username, credential }) => ({ urls, username: username ?? undefined, credential: credential ?? undefined })) });
    // Both ends make both channels: nobody waits for the other one to announce them.
    this.quick = this.peer.createDataChannel('buttons', { negotiated: true, id: 0, ordered: false, maxRetransmits: 0 });
    this.sure = this.peer.createDataChannel('talk', { negotiated: true, id: 1 });
    this.quick.binaryType = 'arraybuffer';
    const opened = (): void => {
      if (this.open) hears.opened();
    };
    this.quick.onopen = this.sure.onopen = opened;
    this.quick.onmessage = ({ data }: MessageEvent) => void (data instanceof ArrayBuffer && hears.fight(data));
    this.sure.onmessage = ({ data }: MessageEvent) => void (typeof data === 'string' && hears.talk(data));
    this.peer.onicecandidate = ({ candidate }) => {
      if (!candidate || this.closed) return;
      const { candidate: address, sdpMid, sdpMLineIndex, usernameFragment } = candidate;
      hears.signal({ kind: 'candidate', candidate: address, sdpMid, sdpMLineIndex, usernameFragment: usernameFragment ?? null });
    };
  }

  get open(): boolean {
    return !this.closed && this.quick.readyState === 'open' && this.sure.readyState === 'open';
  }
  async path(): Promise<'direct' | 'relay' | null> {
    const all = await this.peer.getStats().catch(() => null);
    if (!all) return null;
    const rows = new Map<string, Record<string, unknown>>();
    all.forEach((row: Record<string, unknown>) => rows.set(String(row.id), row));
    const pairs = [...rows.values()].filter((row) => row.type === 'candidate-pair' && row.state === 'succeeded');
    const used = rows.get(String([...rows.values()].find((row) => row.type === 'transport')?.selectedCandidatePairId)) ?? pairs.find((row) => row.nominated);
    if (!used) return null;
    return [used.localCandidateId, used.remoteCandidateId].some((id) => rows.get(String(id))?.candidateType === 'relay') ? 'relay' : 'direct';
  }
  offer(): void {
    this.next(async () => {
      await this.peer.setLocalDescription(await this.peer.createOffer());
      this.hears.signal({ kind: 'offer', sdp: this.peer.localDescription!.sdp });
    });
  }
  hear(signal: BareSignal): void {
    this.next(async () => {
      if (signal.kind === 'candidate') {
        await this.peer.addIceCandidate({ candidate: signal.candidate, sdpMid: signal.sdpMid, sdpMLineIndex: signal.sdpMLineIndex, usernameFragment: signal.usernameFragment });
        return;
      }
      await this.peer.setRemoteDescription({ type: signal.kind, sdp: signal.sdp });
      if (signal.kind === 'answer') return;
      await this.peer.setLocalDescription(await this.peer.createAnswer());
      this.hears.signal({ kind: 'answer', sdp: this.peer.localDescription!.sdp });
    });
  }
  talk(text: string): void {
    if (this.open) this.sure.send(text);
  }
  fight(bytes: Uint8Array<ArrayBuffer>): void {
    if (this.open && this.quick.bufferedAmount < FULL) this.quick.send(bytes);
  }
  close(): void {
    this.closed = true;
    this.quick.onopen = this.sure.onopen = this.quick.onmessage = this.sure.onmessage = this.peer.onicecandidate = null;
    this.peer.close();
  }

  /** A signal that cannot be used is dropped: the room sees that nothing opens, and tries again. */
  private next(work: () => Promise<void>): void {
    this.turn = this.turn.then(() => (this.closed ? undefined : work())).catch(() => undefined);
  }
}
