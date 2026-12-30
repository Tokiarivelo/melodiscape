import { describe, expect, it } from 'vitest';
import { begin, step, sumOf } from './fight';
import { hands, MATCH } from './fight.fixture';
import { Recorder, replay, rowsOf } from './replay';
import type { Pair } from './types';

describe('a match that was kept', () => {
  it('is the same match, to the last number, and light', () => {
    const [a, b] = [hands(12), hands(31)];
    const recorder = new Recorder();
    let state = begin(MATCH);
    for (let i = 0; i < 6000; i++) {
      const buttons: Pair<number> = [a(), b()];
      recorder.add(buttons);
      state = step(MATCH, state, buttons);
    }
    const kept = JSON.parse(JSON.stringify(recorder.keep(MATCH)));
    expect(sumOf(replay(MATCH, rowsOf(kept)!))).toBe(sumOf(state));
    // Hands far quicker than any: 100 seconds.
    expect(JSON.stringify(kept).length).toBeLessThan(25_000);
  });
  it('is refused under other rules, and says nothing for nonsense', () => {
    const kept = new Recorder().keep(MATCH);
    expect(rowsOf({ ...kept, rules: 0 })).toBeNull();
    expect(rowsOf({ ...kept, sides: ['x!,', '9'] })).toEqual([]);
  });
});
