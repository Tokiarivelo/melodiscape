import { create } from 'zustand';
import { createJSONStorage, persist } from 'zustand/middleware';
import type { Level } from '@/engine/duel/computer';
import type { Mode } from '../lib/bout';
import type { Dummy } from '../lib/dummies';

export const LEVELS = ['easy', 'normal', 'hard'] as const satisfies readonly Level[];
/** `demo`, `none`, or the id of a song of the queue. */
export type Music = string;

interface Choices {
  readonly mode: Mode;
  readonly level: Level;
  /** Ids of our fighter and of the place; null: the first one. */
  readonly mine: string | null;
  readonly place: string | null;
  readonly music: Music;
  readonly muted: boolean;
  readonly dummy: Dummy;
  /** Training draws the reach of the blows. */
  readonly reach: boolean;
  choose(next: Partial<Pick<Choices, 'mode' | 'level' | 'mine' | 'place' | 'music' | 'muted' | 'dummy' | 'reach'>>): void;
}
const NOWHERE = { getItem: () => null, setItem: () => undefined, removeItem: () => undefined };
/** What was chosen last time is still chosen. */
export const useChoices = create<Choices>()(
  persist((set) => ({ mode: 'computer', level: 'easy', mine: null, place: null, music: 'demo', muted: false, dummy: 'stand', reach: false, choose: (next) => set(next) }), {
    name: 'mw.duel',
    storage: createJSONStorage(() => (typeof window === 'undefined' ? NOWHERE : window.localStorage)),
    skipHydration: true,
  }),
);
