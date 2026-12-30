import { describe, expect, it } from 'vitest';
import { begin, step, sumOf, type FightState } from './fight';
import { dice, hands, MATCH } from './fight.fixture';
import { NET, pack, Session, unpack, type Packet } from './rollback';

interface Line {
  /** Ticks a packet takes, how much more at worst, and lost in a hundred. */
  readonly takes: number;
  readonly jitter: number;
  readonly lost: number;
}
/** Two devices on a false line, each with its own hands. `slow`: the second one plays a tick less in so many. */
function online(line: Line, ticks: number, seed: number, slow = 0): { sessions: [Session, Session]; backs: number[]; waits: number; behind: number } {
  const sessions: [Session, Session] = [new Session(MATCH, 0), new Session(MATCH, 1)];
  const [a, b] = [hands(seed), hands(seed + 5)];
  const roll = dice(seed + 9);
  const way: { to: 0 | 1; at: number; bytes: ArrayBuffer }[] = [];
  const backs: number[] = [];
  let waits = 0;
  let behind = 0;
  for (let now = 0; now < ticks; now++) {
    for (const side of [0, 1] as const) {
      const arrived = way.filter((p) => p.to === side && p.at <= now);
      for (const p of arrived) {
        way.splice(way.indexOf(p), 1);
        sessions[side].receive(unpack(p.bytes)!);
      }
      if (side === 1 && slow && now % slow === 0) continue;
      const told = sessions[side].advance(side === 0 ? a() : b());
      if (told.waits) waits++;
      else backs.push(told.back);
      if (roll(100) >= line.lost) way.push({ to: side === 0 ? 1 : 0, at: now + line.takes + (line.jitter ? roll(line.jitter + 1) : 0), bytes: pack(sessions[side].packet()).buffer });
    }
    behind = Math.max(behind, Math.abs(sessions[0].at - sessions[1].at));
  }
  return { sessions, backs, waits, behind };
}
/** The fight both must have played: what each pressed, delay included, with nothing between them. */
function truth(ticks: number, session: Session): FightState {
  const { mine, theirs } = session as unknown as { mine: number[]; theirs: number[] };
  let s = begin(MATCH);
  for (let i = 0; i < ticks; i++) s = step(MATCH, s, [mine[i]!, theirs[i]!]);
  return s;
}
const stateAt = (session: Session, tick: number): FightState => (session as unknown as { states: FightState[] }).states[tick]!;

describe('one fight on two devices', () => {
  it.each([
    ['side by side', { takes: 1, jitter: 0, lost: 0 }],
    ['100 ms there and back, 2 % lost', { takes: 3, jitter: 1, lost: 2 }],
    ['200 ms, uneven, 10 % lost', { takes: 6, jitter: 3, lost: 10 }],
  ])('%s: both play the same one, which is the true one', (_, line) => {
    for (const seed of [11, 42]) {
      const { sessions } = online(line, 1500, seed);
      const sure = Math.min(sessions[0].sure, sessions[1].sure);
      expect(sure).toBeGreaterThan(1200);
      const real = truth(sure, sessions[0]);
      expect(sumOf(stateAt(sessions[0], sure))).toBe(sumOf(real));
      expect(sumOf(stateAt(sessions[1], sure))).toBe(sumOf(real));
      expect(sessions.map((s) => s.apart)).toEqual([false, false]);
    }
  });

  it('at 100 ms and 2 % lost, goes back by more than 3 ticks less than once a second', () => {
    const { backs, waits } = online({ takes: 3, jitter: 1, lost: 2 }, 3600, 5);
    expect(backs.filter((n) => n > 3).length / 120).toBeLessThan(1);
    expect(Math.max(...backs)).toBeLessThanOrEqual(NET.most);
    expect(waits).toBeLessThan(40);
  });

  it('waits for a device that is slower, so that neither runs away', () => {
    const { sessions, behind } = online({ takes: 3, jitter: 0, lost: 0 }, 2400, 8, 40);
    expect(behind).toBeLessThanOrEqual(NET.most + 2);
    expect(Math.abs(sessions[0].at - sessions[1].at)).toBeLessThan(6);
  });

  it('stops where it is when the other one is silent, and goes on when it speaks again', () => {
    const [one, two] = [new Session(MATCH, 0), new Session(MATCH, 1)];
    for (let i = 0; i < 60; i++) one.advance(0);
    expect(one.at).toBe(NET.most + NET.delay);
    for (let i = 0; i < 8; i++) two.advance(16);
    one.receive(two.packet());
    expect(one.advance(0).waits).toBe(false);
  });

  it('says so when the two fights are no longer the same', () => {
    const { sessions } = online({ takes: 2, jitter: 0, lost: 0 }, 400, 3);
    const packet: Packet = { ...sessions[1].packet(), sumAt: 360, sum: 12345 };
    sessions[0].receive(packet);
    sessions[0].advance(0);
    expect(sessions[0].apart).toBe(true);
  });

  it('packs a packet into a few bytes, and refuses anything else', () => {
    const packet: Packet = { at: 1000, has: -1, first: 998, buttons: [0, 511, 16], ahead: -3, sumAt: 960, sum: 4294967295 };
    const bytes = pack(packet);
    expect(bytes.byteLength).toBeLessThan(40);
    expect(unpack(bytes.buffer)).toEqual(packet);
    expect(unpack(new ArrayBuffer(3))).toBeNull();
    expect(unpack(bytes.slice(0, 30).buffer)).toBeNull();
    const wrong = bytes.slice();
    wrong[0] = 9;
    expect(unpack(wrong.buffer)).toBeNull();
  });
});
