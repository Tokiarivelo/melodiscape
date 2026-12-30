/**
 * What a duel is at one moment, and what a fighter's file says of its moves. The picture is drawn from a `DuelState` and nothing else
 * (`xr/fight/fight-stage.ts`): the rehearsal writes it (`rehearsal.ts`), and so does a fight (`fight-view.ts`). Lengths are in heights of a fighter, times in seconds.
 */
export type DuelMoveKind = 'idle' | 'entrance' | 'attack' | 'power' | 'ultimate' | 'hit' | 'down' | 'victory';

export interface DuelMove {
  readonly name: string;
  readonly kind: DuelMoveKind;
  readonly seconds: number;
  /** Where the other one stands for this move: degrees from the front towards the left, and how far. */
  readonly foe: { readonly azimuth: number; readonly distance: number };
  /** When both hold still for a moment, and how strongly, 0-1. */
  readonly blows: readonly { readonly t: number; readonly power: number }[];
  /** What it does to the one who takes it. */
  readonly reactions: readonly { readonly t: number; readonly move: 'hit' | 'down'; readonly push: number }[];
}

export interface FighterFacts {
  readonly moves: readonly DuelMove[];
}

export interface FighterState {
  readonly move: string;
  /** Seconds into the move. */
  readonly t: number;
  /** What it leaves, while the two are mixed. */
  readonly from: { readonly move: string; readonly t: number } | null;
  /** Share of `move` in that mix, 0-1. */
  readonly mix: number;
  /** Place on the line of the fight, and above the floor. */
  readonly x: number;
  readonly y: number;
  /** Degrees it is turned: 0 faces the picture, 90 the right. */
  readonly turn: number;
}

/** The one on the left first. */
export type Pair<T> = readonly [T, T];

export type SparkKind = 'struck' | 'guarded' | 'parried' | 'burst' | 'thrown';
/** The last blow, where it was given. */
export interface Spark {
  readonly kind: SparkKind;
  readonly x: number;
  readonly y: number;
  /** Seconds since. */
  readonly age: number;
  /** 0-1. */
  readonly power: number;
}

/** Where a body can be struck, or where a blow strikes: what training draws on demand. On the line, in heights of a fighter. */
export interface Zone {
  readonly kind: 'body' | 'blow';
  readonly left: number;
  readonly right: number;
  readonly low: number;
  readonly high: number;
}

export interface DuelState {
  readonly fighters: Pair<FighterState>;
  /** How far the picture is thrown by a blow. */
  readonly shake: { readonly x: number; readonly y: number };
  readonly spark: Spark | null;
  /** The camera comes near this place of the line, by this share: the sign of an ultimate. */
  readonly near: { readonly x: number; readonly share: number } | null;
  readonly zones?: readonly Zone[];
}
