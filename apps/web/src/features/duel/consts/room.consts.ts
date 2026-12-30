/** With an `id`: the room of a link; without: where one is made. */
export const ROOM_ROUTE = '/duel/room';
/** The link carries the room, never the token of a place. */
export const roomLink = (room: string): string => `${ROOM_ROUTE}?id=${encodeURIComponent(room)}`;

/** Milliseconds. */
export const ROOM = {
  /** The room looks at itself and asks the other one for an echo. */
  beat: 500,
  /** Heard nothing for so long: the direct line is dead. */
  dead: 2_500,
  /** A call without effect is made again: twice at least in the ten seconds of a fight. */
  offer: 4_000,
  /** The line to the server may be dead without knowing it: it is opened again, each time after twice as long. */
  renew: 9_000,
  /** Said to the user: no way is found. */
  stuck: 15_000,
  /** In a fight: silence is told, then the match is given to the one who stayed (requirement 8.8). */
  quiet: 1_000,
  left: 10_000,
  /** Our own page slept: that time is not the silence of the other one. */
  slept: 2_000,
} as const;

/** A song on line is cut here, as decided in `docs/multiplayer-plan.md` § 8. */
export const LONGEST_SONG_S = 180;
/** Round trips, in milliseconds: up to `good` nothing is felt; past `fair` the fight waits often. */
export const TRIP = { good: 80, fair: 160 } as const;
