import { AnimationClip, NumberKeyframeTrack, Object3D } from 'three';
import { describe, expect, it, vi } from 'vitest';
import { ChibiPlayer, readMoves } from './chibi-player';

function clip(name: string, seconds: number, extras: Record<string, unknown> = {}): AnimationClip {
  const made = new AnimationClip(name, seconds, [new NumberKeyframeTrack('.position[x]', [0, seconds], [0, seconds])]);
  made.userData = extras;
  return made;
}

const IDLE = () => clip('idle', 2, { title: 'Guard', title_fr: 'Garde', kind: 'idle' });
/** Touches at 0.44: the picture held is the one of 0.5, where the burst is wide. */
const BLOW = () => clip('combo', 1, { title: 'Combo', kind: 'attack', events: [{ t: 0.44, power: 1 }] });

describe('readMoves', () => {
  it('reads the names and refuses what it does not know', () => {
    expect(readMoves([IDLE(), clip('x', 1, { title: 3, kind: 'nope' })])).toEqual([
      { name: 'idle', kind: 'idle', title: 'Guard', titleFr: 'Garde', seconds: 2 },
      { name: 'x', kind: 'attack', title: 'x', titleFr: 'x', seconds: 1 },
    ]);
  });
});

describe('ChibiPlayer', () => {
  it('holds the figure still on a blow, shakes the stage, then goes back to the guard', () => {
    const root = new Object3D();
    const onMove = vi.fn();
    const player = new ChibiPlayer(root, [IDLE(), BLOW()], false, onMove);
    expect(player.play('combo')).toBe(true);
    player.update(0.4);
    expect(root.position.x).toBeCloseTo(0.4);
    expect(player.shake()).toEqual({ x: 0, y: 0 });
    player.update(0.15);
    expect(root.position.x).toBeCloseTo(0.5);
    expect(Math.abs(player.shake().x)).toBeGreaterThan(0);
    player.update(0.05);
    expect(root.position.x).toBeCloseTo(0.5);
    for (let i = 0; i < 40; i++) player.update(0.02);
    expect(onMove.mock.calls).toEqual([['combo'], [null]]);
    expect(player.update(0.02)).toBe(true);
    expect(root.position.x).toBeLessThan(0.5);
  });

  it('is still after a move, with no shake, when motion is reduced', () => {
    const root = new Object3D();
    const player = new ChibiPlayer(root, [IDLE(), BLOW()], true);
    player.play('combo');
    player.update(0.6);
    expect(root.position.x).toBeCloseTo(0.6);
    expect(player.shake()).toEqual({ x: 0, y: 0 });
    player.update(0.5);
    expect(player.update(0.1)).toBe(false);
    expect(root.position.x).toBe(0);
  });

  it('shows one moment of a move, the same every time', () => {
    const root = new Object3D();
    const player = new ChibiPlayer(root, [IDLE(), BLOW()], true);
    for (let i = 0; i < 2; i++) {
      player.pose('combo', 0.7);
      expect(root.position.x).toBeCloseTo(0.7);
      expect([player.current, player.time]).toEqual(['combo', expect.closeTo(0.7)]);
    }
  });

  it('ignores a move the file does not have', () => {
    const player = new ChibiPlayer(new Object3D(), [IDLE()], false);
    expect(player.play('ultimate')).toBe(false);
    expect(player.update(0.1)).toBe(false);
  });

  it('shows twelve drawings a second when asked, a blow always among them', () => {
    const root = new Object3D();
    const player = new ChibiPlayer(root, [IDLE(), BLOW()], false);
    player.drawings = 12;
    player.play('combo');
    player.update(0.1);
    expect(root.position.x).toBeCloseTo(1 / 12);
    expect(player.time).toBeCloseTo(0.1);
    player.update(0.06);
    expect(root.position.x).toBeCloseTo(1 / 12);
    player.update(0.35);
    expect(root.position.x).toBeCloseTo(0.5);
  });
});
