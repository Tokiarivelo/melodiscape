import { describe, expect, it } from 'vitest';
import { JUDGED, SmoothEdges } from './smooth-edges';

const play = (edges: SmoothEdges, ms: number, frames = JUDGED) => {
  for (let i = 0; i < frames; i += 1) edges.frame(ms);
  return edges.on;
};

describe('smooth edges', () => {
  it('come to a machine that holds 60 pictures a second, not to one that struggles', () => {
    expect(play(new SmoothEdges(), 16.7)).toBe(true);
    expect(play(new SmoothEdges(), 60, JUDGED * 5)).toBe(false);
  });
  it('are taken back for good when they cost the pace', () => {
    const edges = new SmoothEdges();
    play(edges, 16.7);
    expect(play(edges, 25)).toBe(false);
    expect(play(edges, 16.7, JUDGED * 10)).toBe(false); // never on and off
  });
  it('wait for a machine that is busy at first, and forgive a hidden tab and a few late pictures', () => {
    const edges = new SmoothEdges();
    play(edges, 40, JUDGED * 3); // models are loading
    expect(play(edges, 16.7)).toBe(true);
    edges.frame(5000);
    for (let i = 0; i < JUDGED; i += 1) edges.frame(i % 20 === 0 ? 40 : 16.7);
    expect(edges.on).toBe(true);
  });
});
