/** The bout of a room: the same match on both devices, ours to play on one side. */
import type { Match } from '@/engine/duel/fight';
import type { FighterFacts, Pair } from '@/engine/duel/types';
import { LONGEST_SONG_S } from '../../consts/room.consts';
import { Bout, songMatch } from '../bout';
import { Hands } from '../hands';
import { NetDriver } from './net-driver';
import type { Room } from './room';
import type { Start } from './talk';

/** A number of all that two fighters can do: when it is not the same for both, neither are their files. */
function sumOfSheets(sheets: Match['sheets']): number {
  const text = JSON.stringify(sheets);
  let sum = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) sum = Math.imul(sum ^ text.charCodeAt(i), 0x01000193);
  return sum >>> 0;
}
export interface Prepared {
  readonly facts: Pair<FighterFacts>;
  readonly song: AudioBuffer | null;
}
/** What the match would be by our own files. */
export function startOf({ facts, song }: Prepared, entrances: boolean): Omit<Start, 'n'> {
  const { sheets, length, intro } = songMatch(facts, song && Math.min(song.duration, LONGEST_SONG_S), entrances);
  return { length, intro, sum: sumOfSheets(sheets) };
}

interface RoomBoutAsked extends Prepared {
  readonly room: Room;
  readonly start: Start;
  readonly audio: AudioContext | null;
  readonly muted: boolean;
  readonly onMenu: () => void;
}
export function roomBout({ facts, song, room, start, audio, muted, onMenu }: RoomBoutAsked): Bout {
  const match = { ...songMatch(facts, null, false), length: start.length, intro: start.intro };
  const hands = new Hands(false, onMenu);
  const driver = new NetDriver(match, room.side, () => hands.read(0), (packet) => room.send(start.n, packet));
  room.play(driver);
  return new Bout({ match, driver, hands, song, audio, muted });
}
