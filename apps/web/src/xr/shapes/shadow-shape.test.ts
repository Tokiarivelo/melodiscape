import { BufferAttribute, BufferGeometry, SphereGeometry, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { shadowIndex, whenFree } from './shadow-shape';

describe('the shape a model shows to the sun', () => {
  it('has far fewer triangles, keeps the outline, and moves no corner by more than a cell', () => {
    const ball = new SphereGeometry(1, 200, 100); // 2 m wide, facets of 3 cm
    const light = shadowIndex(ball, 1, 0.1)!;
    expect(light.length).toBeLessThan(0.3 * ball.index!.count);
    const shape = new BufferGeometry().setAttribute('position', ball.getAttribute('position')).setIndex(new BufferAttribute(light, 1));
    const p = new Vector3();
    let area = 0; // seen from above
    const at = (i: number) => p.fromBufferAttribute(shape.getAttribute('position') as BufferAttribute, light[i]!);
    for (let t = 0; t < light.length; t += 3) {
      const [a, b, c] = [at(t).clone(), at(t + 1).clone(), at(t + 2).clone()];
      area += Math.abs((b.x - a.x) * (c.z - a.z) - (c.x - a.x) * (b.z - a.z)) / 4; // each point is covered twice
    }
    expect(area).toBeGreaterThan(0.93 * Math.PI);
    expect(area).toBeLessThan(1.02 * Math.PI);
  });
  it('leaves alone what is small, what is large and what has no list', () => {
    expect(shadowIndex(new SphereGeometry(1, 8, 6), 1, 0.1)).toBeNull();
    expect(shadowIndex(new SphereGeometry(1, 200, 100), 100, 0.1)).toBeNull(); // a dome of 200 m
    expect(shadowIndex(new SphereGeometry(1, 200, 100).toNonIndexed(), 1, 0.1)).toBeNull();
  });
  it('is made a little later, in order', async () => {
    const done: number[] = [];
    await new Promise<void>((ok) => {
      for (const n of [1, 2, 3]) whenFree(() => void (done.push(n), n === 3 && ok()));
      expect(done).toEqual([]);
    });
    expect(done).toEqual([1, 2, 3]);
  });
});
