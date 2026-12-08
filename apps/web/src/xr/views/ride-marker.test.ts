import { Box3 } from 'three';
import { describe, expect, it } from 'vitest';
import { RideMarker, markerGeometry } from './ride-marker';

describe('RideMarker (V01 halo)', () => {
  it('is hidden without a vehicle, follows it, scales with its size and is a pure function of the time', () => {
    const m = new RideMarker();
    expect(m.object.visible).toBe(false);
    m.update({ x: 1, y: 2, z: 3 }, 0.1, 5);
    expect(m.object.visible).toBe(true);
    expect(m.object.children).toHaveLength(1); // ring and arrow: one mesh, one draw call
    const halo = m.object.children[0]!;
    expect(halo.position.toArray()).toEqual([1, 2, 3]);
    const small = halo.scale.x;
    m.update({ x: 1, y: 2, z: 3 }, 0.2, 5);
    expect(halo.scale.x).toBeCloseTo(small * 2, 9);
    m.update({ x: 1, y: 2, z: 3 }, 0.1, 5);
    expect(halo.scale.x).toBe(small); // same time, same picture
    m.update(null, 0, 5);
    expect(m.object.visible).toBe(false);
    m.dispose();
  });

  it('holds the ring round the vehicle and the arrow above it, in vehicle lengths', () => {
    const g = markerGeometry();
    const box = new Box3().setFromBufferAttribute(g.getAttribute('position') as never);
    expect(box.min.y).toBeCloseTo(0, 6); // the ring lies on the ground
    expect(box.max.x).toBeCloseTo(1.05 * 1.1, 6); // ring outer radius
    expect(box.max.y).toBeGreaterThan(1.4); // the arrow floats above the vehicle
    g.dispose();
  });
});
