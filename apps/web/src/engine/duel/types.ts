/**
 * What a duel is at one moment, and what a fighter's file says of its moves. The picture is drawn from a `DuelState` and nothing else
 * (`xr/fight/fight-stage.ts`): the rehearsal writes it (`rehearsal.ts`), and so does a fight (`fight-view.ts`). Lengths are in heights of a fighter, times in seconds.
 */
import type { Shot } from './fight-camera';
export type DuelMoveKind = 'idle' | 'entrance' | 'attack' | 'power' | 'ultimate' | 'hit' | 'down' | 'victory';

export interface DuelMove {
  readonly name: string;
  /** The rules of a blow only this character has, as its file writes them (`own.ts` reads and checks them). */
  readonly rule?: unknown;
  /** How far in front its limb is when it strikes, in heights: for the picture. */
  readonly touch?: number;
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

/** A body that was struck goes on shaking by itself. */
export interface Jolt {
  /** Seconds since the blow, how strong (0-1), and to which side. */
  readonly t: number;
  readonly size: number;
  readonly side: number;
  /** Off the ground: the limbs beat the air. */
  readonly flies: boolean;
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
  /** It has not come in yet. */
  readonly away?: boolean;
  readonly jolt?: Jolt | null;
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

/** A mark of the fight on its place (`Scar`), in heights and seconds. */
export interface Ruin {
  readonly x: number;
  readonly power: number;
  readonly age: number;
  /** The same for the same blow, 0-1: the shape of its cracks. */
  readonly seed: number;
}
export interface DuelState {
  readonly fighters: Pair<FighterState>;
  /** How far the picture is thrown by a blow. */
  readonly shake: { readonly x: number; readonly y: number };
  readonly spark: Spark | null;
  /** What the camera is asked to show in place of the plain picture of the fight. */
  readonly shot: Shot | null;
  readonly zones?: readonly Zone[];
  /** What was broken on the floor, and seconds since each blow that the heap at each end took. */
  readonly ruins?: readonly Ruin[];
  readonly heaps?: Pair<readonly number[]>;
}
