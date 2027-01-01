import { describe, expect, it } from 'vitest';
import { CHANCE, pairOf, redrawn, type DuelFighter } from './fighters';

const all = ['ondin', 'feo', 'jiro', 'lokanga', 'vavahady'].map((id): DuelFighter => ({ id, title: id, url: '', moves: '', yaw: 0, place: null, portrait: null }));
const ids = (...told: Parameters<typeof pairOf>): string[] | undefined => pairOf(...told)?.map((f) => f.id);

describe('who stands on the stage', () => {
  it('takes the opponent that is chosen, the same fighter too', () => {
    expect(ids(all, 'feo', 'jiro', 0.9)).toEqual(['feo', 'jiro']);
    expect(ids(all, 'feo', 'feo', 0.9)).toEqual(['feo', 'feo']);
  });
  it('draws every other one and never ours', () => {
    const drawn = new Set(Array.from({ length: 50 }, (_, i) => ids(all, 'jiro', CHANCE, i / 50)![1]));
    expect(drawn).toEqual(new Set(['ondin', 'feo', 'lokanga', 'vavahady']));
    expect(ids(all, 'vavahady', CHANCE, 0.999)).toEqual(['vavahady', 'ondin']);
  });
  it('keeps the one it drew while we look for ours', () => {
    for (const mine of ['ondin', 'feo', 'jiro']) expect(ids(all, mine, CHANCE, 0.7)![1]).toBe('lokanga');
  });
  it('falls back when the one of last time has left, and is the same each time without luck', () => {
    expect(ids(all, 'gone', 'gone', 0.5)).toEqual(['ondin', 'jiro']);
    expect(ids(all, null, 'jiro', null)).toEqual(['ondin', 'feo']);
    expect(pairOf(all.slice(0, 1), null, CHANCE, 0)).toBeNull();
  });
  it('draws another one the next time', () => {
    for (let i = 0; i < 100; i++) expect(Math.floor(redrawn(i / 100, 5) * 5 + 1e-9)).not.toBe(Math.floor((i / 100) * 5 + 1e-9));
  });
});
