import { AnimationClip, NumberKeyframeTrack, PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { filmAt, framingAt, inkBlows, shotsOf, type Stage } from './chibi-camera';

function clip(seconds: number, extras: Record<string, unknown>): AnimationClip {
  const made = new AnimationClip('m', seconds, [new NumberKeyframeTrack('.position[x]', [0, seconds], [0, 1])]);
  made.userData = extras;
  return made;
}
const ultimate = clip(8, {
  kind: 'ultimate', startup: 2, active: [[2, 6.1]], recovery: 6.1, view: [[1, 1], [2, 1.8], [7, 1.8], [8, 1]],
  events: [{ t: 1, kind: 'freeze', power: 0.3 }, { t: 3.6, kind: 'impact', power: 0.3 }, { t: 4.6, kind: 'impact', power: 1 }, { t: 5.4, kind: 'freeze', power: 0.4 }, { t: 6.1, kind: 'impact', power: 1 }],
});
const combo = clip(2.6, { kind: 'attack', startup: 0.24, active: [[0.24, 1.5]], recovery: 1.5, events: [{ t: 0.3, kind: 'impact', power: 0.4 }, { t: 1.45, kind: 'impact', power: 0.95 }] });
const power = clip(4, { kind: 'power', startup: 1, active: [[1, 2.6]], recovery: 2.6, events: [{ t: 1.2, kind: 'impact', power: 0.4 }, { t: 2.5, kind: 'impact', power: 1 }] });
const MOVES = [ultimate, combo, power, clip(4, { kind: 'entrance' }), clip(3, { kind: 'victory' }), clip(1, { kind: 'hit' }), clip(1.5, {}), clip(2, { kind: 'ultimate', events: 'broken', active: 7 })];

const stage = (over: Partial<Stage> = {}): Stage => ({ height: 1, hero: new Vector3(-0.5, 0, 0), face: new Vector3(-0.5, 0.66, 0), top: 1, front: 1.3, foe: new Vector3(0.5, 0, 0.1), aspect: 16 / 9, ...over });

describe('shotsOf', () => {
  it('covers every move from its beginning to its end, without a hole', () => {
    for (const c of MOVES) {
      const shots = shotsOf(c);
      expect(shots[0]!.from).toBe(0);
      expect(shots.at(-1)!.to).toBe(c.duration);
      shots.slice(1).forEach((s, i) => expect(s.from).toBe(shots[i]!.to));
      for (const s of shots) expect(s.to).toBeGreaterThan(s.from);
    }
  });

  it('never cuts inside a combo, and never while the blows of a power land', () => {
    const cuts = (c: AnimationClip) => shotsOf(c).slice(1).filter((s) => s.melt === 0).map((s) => s.from);
    expect(cuts(combo)).toEqual([]);
    expect(cuts(power)).toEqual([0.88]);
    for (const t of [3.6, 4.6, 6.1]) expect(cuts(ultimate).every((c) => Math.abs(c - t) > 0.3)).toBe(true);
  });

  it('shows the face on the sign, and both fighters on every blow', () => {
    const on = (c: AnimationClip, t: number) => shotsOf(c).find((s) => t < s.to)!.on;
    expect([on(ultimate, 1), on(ultimate, 1.8), on(ultimate, 3.6), on(ultimate, 5.4), on(ultimate, 6.1)]).toEqual(['face', 'body', 'duel', 'face', 'duel']);
    expect([on(power, 0.5), on(power, 1.2), on(power, 2.5)]).toEqual(['face', 'duel', 'duel']);
  });
});

describe('framingAt', () => {
  it('stays above the floor, on the same side of the fight, with what the shot is about in the picture', () => {
    for (const aspect of [16 / 9, 9 / 16]) {
      for (const c of MOVES) {
        for (let t = 0; t <= c.duration; t += 0.1) {
          const s = stage({ aspect });
          const at = framingAt(shotsOf(c), c, t, s)!;
          expect(at.eye.y).toBeGreaterThan(0.05);
          expect(at.eye.z).toBeGreaterThan(0);
          const camera = new PerspectiveCamera(at.fov, aspect, 0.01, 100);
          camera.position.copy(at.eye);
          camera.lookAt(at.look);
          camera.updateMatrixWorld();
          for (const p of at.alone ? [s.face] : [s.face, s.foe!.clone().setY(0.6)]) {
            const seen = p.clone().project(camera);
            expect(Math.max(Math.abs(seen.x), Math.abs(seen.y))).toBeLessThan(0.95);
          }
        }
      }
    }
  });

  it('keeps the head of a figure that jumps', () => {
    const s = stage({ face: new Vector3(-0.5, 1.5, 0), top: 1.85 });
    const at = framingAt(shotsOf(combo), combo, 1.2, s)!;
    const camera = new PerspectiveCamera(at.fov, s.aspect, 0.01, 100);
    camera.position.copy(at.eye);
    camera.lookAt(at.look);
    camera.updateMatrixWorld();
    expect(new Vector3(-0.5, 1.85, 0).project(camera).y).toBeLessThan(1);
  });

  it('melts into the last shot without a jump', () => {
    const shots = shotsOf(power);
    const last = shots.at(-1)!;
    const [a, b] = [last.from - 1e-4, last.from + 1e-4].map((t) => framingAt(shots, power, t, stage())!);
    expect(a!.eye.distanceTo(b!.eye)).toBeLessThan(0.01);
  });
});

describe('filmAt', () => {
  it('slows down on the last blow of a power only, and comes back to the real speed', () => {
    expect(filmAt(ultimate, 6.12).pace).toBeCloseTo(0.28);
    expect(filmAt(ultimate, 4.62).pace).toBe(1);
    expect(filmAt(ultimate, 6.6).pace).toBe(1);
    expect(filmAt(combo, 1.47).pace).toBe(1);
  });

  it('puts bars on what is told, none on a combo, and nothing at both ends', () => {
    expect(filmAt(ultimate, 3).bars).toBe(1);
    expect([filmAt(ultimate, 0).bars, filmAt(ultimate, 8).bars, filmAt(combo, 1).bars]).toEqual([0, 0, 0]);
  });

  it('draws strokes round a strong blow, none far from it', () => {
    expect(filmAt(combo, 1.45).lines).toBeCloseTo(0.95);
    expect(filmAt(combo, 0.3).lines).toBe(0);
  });
});

describe('inkBlows', () => {
  it('keeps the ends, never two that would flash', () => {
    expect(inkBlows(ultimate)).toEqual([4.6, 6.1]);
    expect(inkBlows(clip(4, { kind: 'ultimate', events: [1, 1.3, 1.6, 3].map((t) => ({ t, power: 1 })) }))).toEqual([1.6, 3]);
    expect(inkBlows(clip(4, { kind: 'entrance', events: [{ t: 1, power: 1 }] }))).toEqual([]);
  });
});
