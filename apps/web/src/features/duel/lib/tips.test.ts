import { describe, expect, it } from 'vitest';
import { COMBOS } from '@/engine/duel/combos';
import { tipsOf } from './tips';

describe('tipsOf', () => {
  const dance = COMBOS.filter((c) => c.style !== 'water');
  it("begins with what is easy and the fighter's own, and leaves for the end what was done", () => {
    const tips = tipsOf(dance, ['onbeat']);
    expect(tips).toHaveLength(dance.length);
    expect(tips[0]).toMatchObject({ grade: 1, style: 'dance' });
    expect(tips.at(-1)!.id).toBe('onbeat');
    const grades = tips.slice(0, -1).map((c) => c.grade);
    expect(grades).toEqual([...grades].sort());
  });
  it('shows them all again once everything was done', () => {
    expect(tipsOf(dance, dance.map((c) => c.id))).toHaveLength(dance.length);
  });
});
