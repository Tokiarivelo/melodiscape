import { describe, expect, it } from 'vitest';
import type { Generation } from '../api/chibi-gallery.api';
import { checkedPicks, dressRequest, randomOutfit, readPicks, wardrobeOf, wholeOutfit, writePicks, type WearSlot } from './wardrobe';

const figure = (id: string, ...slots: WearSlot[]): Generation => ({
  id, number: 1, title: id.toUpperCase(), date: '', method: '', rights: '', summary: '', filesAvailable: true,
  versions: [{ id: 'anim', label: '', note: '', modelUrl: `/${id}.glb`, yaw: 0, images: [], metrics: [], wearUrl: `/${id}/wear.glb`, detailUrl: null, placeUrl: null, fightUrl: null, movesUrl: null, wearItems: slots.map((slot) => ({ slot, title: `${id} ${slot}`, titleFr: `${slot} ${id}` })) }],
});
const all = wardrobeOf([figure('a', 'hat', 'hair', 'top', 'prop_r'), figure('b', 'top', 'shoes', 'prop_l'), figure('gen12-voninafo', 'hair', 'top')]);

describe('wardrobe', () => {
  it('sorts every piece by slot; what is held fits either hand', () => {
    expect(all.top.map((o) => o.id)).toEqual(['a', 'b', 'gen12-voninafo']);
    expect(all.prop_r.map((o) => o.id)).toEqual(['a', 'b']);
    expect(all.prop_l.map((o) => o.id)).toEqual(['a', 'b']);
    expect(all.cape).toEqual([]);
  });

  it('drops what does not exist or cannot be taken off', () => {
    const picks = checkedPicks({ hat: { from: 'none', colour: null }, top: { from: 'none', colour: null }, shoes: { from: 'ghost', colour: null }, bottom: { from: 'own', colour: null } }, all);
    expect(picks).toEqual({ hat: { from: 'none', colour: null } });
  });

  it('asks the viewer for files, and keeps the own clothes when nothing is chosen', () => {
    expect(dressRequest('/a/wear.glb', {}, all)).toBeNull();
    expect(dressRequest(null, { hat: { from: 'none', colour: null } }, all)).toBeNull();
    expect(dressRequest('/a/wear.glb', { top: { from: 'b', colour: '#ff0000' }, hat: { from: 'own', colour: '#00ff00' } }, all)).toEqual({
      own: '/a/wear.glb',
      hair: '/gen12-voninafo/wear.glb',
      slots: { top: { from: '/b/wear.glb', colour: '#ff0000' }, hat: { from: 'own', colour: '#00ff00' } },
    });
  });

  it('takes a whole outfit: empties what its owner does not wear, never the hair', () => {
    const picks = wholeOutfit('b', all);
    expect(picks.top?.from).toBe('b');
    expect(picks.hat?.from).toBe('none');
    expect(picks.hair).toBeUndefined();
    expect(picks.bottom).toBeUndefined();
  });

  it('round-trips through the address and drops nonsense', () => {
    const picks = { hat: { from: 'gen11-feo', colour: '#ff00aa' }, top: { from: 'none', colour: null } };
    expect(writePicks(picks)).toBe('hat.gen11-feo.ff00aa~top.none');
    expect(readPicks('hat.gen11-feo.ff00aa~top.none')).toEqual(picks);
    expect(readPicks('nose.a~hat~top.b.red')).toEqual({ top: { from: 'b', colour: null } });
    expect(writePicks({ hat: { from: 'own', colour: null } })).toBeNull();
  });

  it('draws a random outfit that is always valid', () => {
    for (const r of [0, 0.5, 0.999]) {
      const picks = randomOutfit(all, () => r);
      expect(checkedPicks(picks, all)).toEqual(picks);
    }
  });
});
