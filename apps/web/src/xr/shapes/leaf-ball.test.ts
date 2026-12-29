import { BoxGeometry, BufferAttribute, Uint8BufferAttribute } from 'three';
import { describe, expect, it } from 'vitest';
import { leafBall } from './leaf-ball';
import { MATTER, MATTER_ATTRIBUTE } from './matter-shading';

const thing = (matter: number) => {
  const g = new BoxGeometry(2, 1, 2).translate(0, 0.5, 0);
  const n = g.getAttribute('position').count;
  g.setAttribute(MATTER_ATTRIBUTE, new Uint8BufferAttribute(new Uint8Array(n).fill(matter), 1));
  g.setAttribute('color', new BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => [0.1, 0.4, 0.2][i % 3]!), 3));
  return g;
};

describe('a bush seen from afar', () => {
  it('is a ball of twenty triangles in its box, as green as its leaves', () => {
    const ball = leafBall(thing(MATTER.sprig))!;
    expect(ball.index!.count).toBe(60);
    ball.computeBoundingBox();
    const { min, max } = ball.boundingBox!;
    expect(min.y).toBeGreaterThanOrEqual(0);
    expect(max.y).toBeLessThanOrEqual(1);
    expect(max.x - min.x).toBeGreaterThan(1.4);
    const [r, g, b] = [0, 1, 2].map((k) => ball.getAttribute('color').getComponent(0, k));
    expect(g!).toBeGreaterThan(1.5 * Math.max(r!, b!));
  });

  it('is not for a wall, nor for a car', () => {
    expect(leafBall(thing(MATTER.brick))).toBeNull();
    expect(leafBall(new BoxGeometry())).toBeNull();
  });
});
