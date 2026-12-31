/** A match being played: it asks the players for their buttons, moves the fight on at its pace, and tells the picture, the screen and the sounds. No React, no picture library. */
import { begin, step, type Body, type FightState, type Match } from '@/engine/duel/fight';
import { pictureOf, zonesOf } from '@/engine/duel/fight-view';
import { entrancesOf } from '@/engine/duel/fight-camera';
import { hudOf, sameHud, type Hud } from '@/engine/duel/hud';
import { Pace } from '@/engine/duel/pace';
import { Recorder, type Kept } from '@/engine/duel/replay';
import { RULES } from '@/engine/duel/rules';
import { sheetOf } from '@/engine/duel/sheet';
import type { DuelState, FighterFacts, Pair } from '@/engine/duel/types';

/** Who holds a side: somebody, the computer, a match seen again. */
export type Player = (match: Match, state: FightState) => number;
/** Moves the fight on by one tick. Off line it is the rules alone; on line, the session of `engine/duel/rollback.ts`. */
export interface Driver {
  readonly state: FightState;
  tick(): void;
}

export class LocalDriver implements Driver {
  state: FightState;
  readonly record = new Recorder();
  constructor(
    private readonly match: Match,
    private readonly players: Pair<Player>,
    /** Training: gives back what was lost, before each tick. */
    private readonly tend: ((state: FightState) => FightState) | null = null,
    /** Hears of each state, before anybody plays the next one. */
    private readonly seen: (state: FightState) => void = () => {},
  ) {
    this.state = begin(match);
  }
  tick(): void {
    const { match, players, tend } = this;
    const state = tend ? tend(this.state) : this.state;
    const buttons: Pair<number> = [players[0](match, state), players[1](match, state)];
    if (!state.over) this.record.add(buttons);
    this.state = step(match, state, buttons);
    this.seen(this.state);
  }
  kept(): Kept {
    return this.record.keep(this.match);
  }
}

/** Both have their gauges full again as soon as nobody is struck. */
export function tended(state: FightState): FightState {
  const calm = (f: Body): boolean => f.combo === 0 && f.y === 0 && f.act !== 'floor';
  const full = (f: Body): Body => ({ ...f, health: RULES.health, power: RULES.power.most, guard: f.act === 'dazed' ? f.guard : RULES.guard.most, escape: RULES.escape.full });
  return calm(state.a) && calm(state.b) && (state.a.health < RULES.health || state.b.health < RULES.health || state.a.power < RULES.power.most) ? { ...state, a: full(state.a), b: full(state.b) } : state;
}

export const matchOf = (facts: Pair<FighterFacts>, seconds: number, entrances = true): Match => {
  const sheets = [sheetOf(facts[0]), sheetOf(facts[1])] as const;
  return { sheets, length: Math.max(1, Math.round(seconds * 60)), intro: entrances ? entrancesOf(sheets).whole : 0 };
};

/** The last blow is seen slowly. */
const LAST = { ticks: 40, speed: 0.35 } as const;

export class Arena {
  paused = false;
  /** Training: bodies and blows are drawn with their reach. */
  private zones = false;
  private readonly pace = new Pace();
  private seen: Hud;
  private readonly listeners = new Set<() => void>();

  constructor(
    readonly match: Match,
    readonly driver: Driver,
    private readonly clock: () => number,
    /** Hears of each state that was played, once. */
    private readonly heard: (state: FightState) => void = () => {},
  ) {
    this.seen = hudOf(match, driver.state);
  }

  /** The picture of now; the fight goes on by what the clock says. */
  now(): DuelState {
    if (this.paused) this.pace.rest();
    else {
      const { over, since } = this.driver.state;
      const due = this.pace.due(this.clock(), over && since < LAST.ticks ? LAST.speed : 1);
      for (let i = 0; i < due; i++) {
        this.driver.tick();
        this.heard(this.driver.state);
      }
      if (due > 0) this.tell();
    }
    const { match, driver } = this;
    const picture = pictureOf(match, driver.state);
    return this.zones ? { ...picture, zones: zonesOf(match, driver.state) } : picture;
  }

  show(zones: boolean): void {
    this.zones = zones;
  }

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };
  hud = (): Hud => this.seen;

  private tell(): void {
    const next = hudOf(this.match, this.driver.state);
    if (sameHud(next, this.seen)) return;
    this.seen = next;
    for (const listener of this.listeners) listener();
  }
}
