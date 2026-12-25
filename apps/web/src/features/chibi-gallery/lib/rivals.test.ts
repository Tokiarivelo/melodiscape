import { describe, expect, it } from 'vitest';
import type { Generation } from '../api/chibi-gallery.api';
import { rivalFor, rivalsOf } from './rivals';

const version = (id: string, modelUrl: string | null) => ({ id, label: id, note: '', modelUrl, yaw: 0, images: [], metrics: [] });
const generation = (id: string, ...versions: ReturnType<typeof version>[]) =>
  ({ id, number: 1, title: id, date: '', method: '', rights: '', summary: '', filesAvailable: true, versions }) as unknown as Generation;

describe('opponents', () => {
  const rivals = rivalsOf([generation('a', version('v1', '/a')), generation('b', version('v1', '/b'), version('anim', '/b2')), generation('c', version('anim', '/c'))]);

  it('are the figures that move', () => expect(rivals.map((r) => [r.id, r.url])).toEqual([['b', '/b2'], ['c', '/c']]));

  it('are never the figure on stage unless asked', () => {
    expect(rivalFor(rivals, 'b', null)?.id).toBe('c');
    expect(rivalFor(rivals, 'b', 'b')?.id).toBe('b');
    expect(rivalFor(rivals, 'b', 'unknown')?.id).toBe('c');
    expect(rivalFor(rivals, 'b', 'none')).toBeNull();
    expect(rivalFor([], 'b', null)).toBeNull();
  });
});
