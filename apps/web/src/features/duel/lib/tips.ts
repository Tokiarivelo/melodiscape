import type { Combo } from '@/engine/duel/combos';

/** The combos to speak of while one chooses: those never done before the others, the easy ones first, and a fighter's own before everybody's of the same grade. */
export function tipsOf(combos: readonly Combo[], done: readonly string[]): readonly Combo[] {
  const rank = ({ id, grade, style }: Combo): number => (done.includes(id) ? 10 : 0) + 2 * grade + (style === null ? 1 : 0);
  return [...combos].sort((a, b) => rank(a) - rank(b));
}
