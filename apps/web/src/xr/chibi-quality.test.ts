import { describe, expect, it } from 'vitest';
import { FrameBudget } from './chibi-quality';

function run(budget: FrameBudget, seconds: number, frames: number): (string | null)[] {
  return Array.from({ length: frames }, () => budget.add(seconds)).filter((step) => step !== null);
}

describe('FrameBudget', () => {
  it('gives up pixels, then the cinema mode, then shadows, then nothing more, when frames stay late', () => {
    expect(run(new FrameBudget(), 1 / 20, 500)).toEqual(['pixels', 'cinema', 'shadows']);
  });

  it('changes nothing for a smooth picture, one slow frame or a hidden tab', () => {
    const budget = new FrameBudget();
    expect(run(budget, 1 / 60, 200)).toEqual([]);
    expect([budget.add(0.2), budget.add(5)]).toEqual([null, null]);
    expect(run(budget, 1 / 60, 200)).toEqual([]);
  });
});
