/** One bout from the first press to the last: its sound, its clock, its players and its arena. Made by a press of the user, so that the browser lets it be heard; `dispose` gives everything back. */
import { Computer, type Level } from '@/engine/duel/computer';
import type { Temper } from '@/engine/duel/temper';
import type { FightState, Match } from '@/engine/duel/fight';
import { rowsOf, type Kept } from '@/engine/duel/replay';
import type { FighterFacts, Pair } from '@/engine/duel/types';
import { Arena, LocalDriver, matchOf, tended, type Driver, type Player } from './arena';
import type { Dummy } from './dummies';
import { Hands } from './hands';
import { Lesson } from './lesson';
import { SongClock } from './song-clock';
import { Sounds } from './sounds';

export const MODES = ['computer', 'two', 'training', 'watch'] as const;
export type Mode = (typeof MODES)[number];
/** Without a song a match lasts so many seconds. */
export const PLAIN_SECONDS = 120;

export interface BoutAsked {
  readonly facts: Pair<FighterFacts>;
  readonly mode: Mode;
  readonly level: Level;
  /** How the computer fights; null: as it likes. */
  readonly temper?: Temper | null;
  readonly dummy: () => Dummy;
  readonly song: AudioBuffer | null;
  readonly audio: AudioContext | null;
  readonly muted: boolean;
  /** A match to see again in place of a new one. */
  readonly again?: Kept | null;
  readonly entrances?: boolean;
  readonly onPause: () => void;
  /** Training: a combo was done. */
  readonly onDone?: (combo: string) => void;
}

interface Parts {
  readonly match: Match;
  readonly driver: Driver;
  readonly hands: Hands;
  readonly song: AudioBuffer | null;
  readonly audio: AudioContext | null;
  readonly muted: boolean;
  readonly kept?: () => Kept | null;
  readonly lesson?: Lesson | null;
}
export class Bout {
  readonly arena: Arena;
  readonly hands: Hands;
  /** The match as its buttons, to see it again; null when it was not kept. */
  readonly kept: () => Kept | null;
  /** Training only. */
  readonly lesson: Lesson | null;
  private readonly sounds: Sounds | null;
  private source: AudioBufferSourceNode | null = null;

  constructor({ match, driver, hands, song, audio, muted, kept = () => null, lesson = null }: Parts) {
    this.lesson = lesson;
    this.hands = hands;
    this.kept = kept;
    const clock = audio ? new SongClock(audio) : null;
    this.sounds = audio ? new Sounds(audio) : null;
    this.arena = new Arena(match, driver, () => clock?.now() ?? performance.now() / 1000, (state: FightState) => this.sounds?.hear(state));
    this.mute(muted);
    if (!audio || !song) return;
    this.source = audio.createBufferSource();
    this.source.buffer = song;
    const quieter = audio.createGain();
    quieter.gain.value = 0.7;
    this.source.connect(quieter).connect(audio.destination);
    this.source.start();
  }

  mute(muted: boolean): void {
    if (this.sounds) this.sounds.muted = muted;
  }
  dispose(): void {
    this.source?.stop();
    this.source?.disconnect();
    this.sounds?.dispose();
  }
}

/** As long as its song, entrances included; without one, as long as it was decided. */
export function songMatch(facts: Pair<FighterFacts>, seconds: number | null, entrances: boolean): Match {
  const plain = matchOf(facts, seconds ?? PLAIN_SECONDS, entrances);
  return seconds === null ? plain : { ...plain, length: Math.max(600, plain.length - plain.intro) };
}

/** Everything on this device: against the computer, two on one keyboard, training, or a match looked at. */
export function localBout({ facts, mode, level, temper = null, dummy, song, audio, muted, again = null, entrances = true, onPause, onDone }: BoutAsked): Bout {
  const training = mode === 'training' && !again;
  const match = again ? { ...matchOf(facts, 0), length: again.length, intro: again.intro, skips: true } : training ? matchOf(facts, 60 * 60, false) : { ...songMatch(facts, song?.duration ?? null, entrances), skips: true };
  const hands = new Hands(mode === 'two' && !again, onPause);
  const lesson = training ? new Lesson(match, onDone) : null;
  const mine: Player = () => hands.read(0);
  const players = again ? replayers(again) : lesson ? ([lesson.ours(mine), lesson.theirs(dummy)] as const) : playersOf(hands, mode, level, temper);
  const driver = new LocalDriver(match, players, lesson && ((state) => lesson.tend(tended(state))), (state) => lesson?.see(state));
  return new Bout({ match, driver, hands, song: training ? null : song, audio, muted, kept: () => driver.kept(), lesson });
}

function playersOf(hands: Hands, mode: Mode, level: Level, temper: Temper | null): Pair<Player> {
  const mine: Player = () => hands.read(0);
  if (mode === 'two') return [mine, () => hands.read(1)];
  const seed = (Date.now() % 1_000_003) + 1;
  const computer = (side: 0 | 1): Player => {
    const one = new Computer(level, side, seed + side, side === 1 ? temper : null);
    return (match, state) => one.play(match, state);
  };
  return [mode === 'watch' ? computer(0) : mine, computer(1)];
}

/** Both sides read from a match that was kept; when it is over nobody presses anything. */
function replayers(kept: Kept): Pair<Player> {
  const rows = rowsOf(kept) ?? [];
  const at = (side: 0 | 1): Player => {
    let i = 0;
    return () => rows[i++]?.[side] ?? 0;
  };
  return [at(0), at(1)];
}
