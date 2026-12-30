import { describe, expect, expectTypeOf, it } from 'vitest';
import { DuelSaidSchema, DuelTold, DuelToldSchema } from './generated';

describe('the messages of a duel line', () => {
  it('keeps the kinds apart', () => {
    expect(DuelToldSchema.parse({ kind: 'other', here: true })).toEqual({ kind: 'other', here: true });
    expect(DuelSaidSchema.safeParse({ kind: 'candidate', call: 1, candidate: '', sdpMid: '0', sdpMLineIndex: 0 }).success).toBe(true);
    for (const wrong of [{ kind: 'other' }, { kind: 'offer' }, { kind: 'buttons', here: true }, { kind: 'closed', more: 1 }, null]) expect(DuelToldSchema.safeParse(wrong).success).toBe(false);
  });
  it('is typed by kind', () => {
    expectTypeOf<DuelTold>().not.toBeAny();
    expectTypeOf<Extract<DuelTold, { kind: 'other' }>>().toEqualTypeOf<{ kind: 'other'; here: boolean }>();
  });
});
