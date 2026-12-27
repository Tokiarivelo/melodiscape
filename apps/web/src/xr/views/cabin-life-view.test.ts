import { BoxGeometry, BufferAttribute, type BufferGeometry, Group, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { cabinLife, type CabinDial, type CabinSeat } from '@/engine/cabin-life';
import { LOD_ATTRIBUTE, MATTER, MATTER_ATTRIBUTE } from '../shapes/matter-shading';
import { CabinDials, horizonGeometry, needleMatrix } from './cabin-dials';
import { CrewSwarms, peopleGeometry, seatMatrix, turnHeads, WHOLE_REACH } from './cabin-people';

const dial: CabinDial = { at: [1, 2, 3], right: [0, 0, 1], up: [0, 1, 0], r: 0.05, from: -128, to: 128, shows: 'speed', rest: 0.5 };
const seat = (x: number, who = 'guest_reader'): CabinSeat => ({ who, at: [x, 1, 0], forward: [-1, 0, 0], up: [0, 1, 0], look: 0 });

/** A person of two boxes: a whole one (rank 2) and its plain form (rank 3). */
function person(): BufferGeometry {
  const g = new BoxGeometry(0.4, 1, 0.4, 2, 1, 1);
  const n = g.getAttribute('position').count;
  g.setAttribute('color', new BufferAttribute(new Float32Array(n * 3).fill(0.5), 3));
  g.setAttribute(MATTER_ATTRIBUTE, new BufferAttribute(new Float32Array(n).fill(MATTER.cloth), 1));
  g.setAttribute(LOD_ATTRIBUTE, new BufferAttribute(new Float32Array(n).map((_, i) => (i < n - 4 ? 2 : 3)), 1));
  return g;
}

describe('dials of a cabin', () => {
  it('a needle points up at rest and to the right after a quarter of a turn', () => {
    const tip = (angle: number): Vector3 => new Vector3(0, 1, 0).applyMatrix4(needleMatrix(dial, angle, 1, 0)).sub(new Vector3(0, 0, 0).applyMatrix4(needleMatrix(dial, angle, 1, 0)));
    expect(tip(0).y).toBeCloseTo(dial.r, 6);
    expect(tip(Math.PI / 2).z).toBeCloseTo(dial.r, 6);
    expect(needleMatrix(dial, 1, 1, 0).determinant()).toBeGreaterThan(0);
  });

  it('all needles are one draw call, an altimeter has two hands, an empty cabin draws nothing', () => {
    const dials = new CabinDials({ dials: [dial, { ...dial, shows: 'alt' }], horizons: [] }, () => undefined);
    expect(dials.object.children).toHaveLength(1);
    expect((dials.object.children[0] as unknown as { count: number }).count).toBe(3);
    dials.update({ speed: 1, bend: 0, alt: 30, climb: 0, hx: 1, hz: 0 }, 0, 0, 2);
    dials.dispose();
    expect(new CabinDials({ dials: [], horizons: [] }, () => undefined).object.children).toHaveLength(0);
  });

  it('a horizon is a quad of its size', () => {
    const g = horizonGeometry([{ at: [0, 0, 0], right: [0, 0, 1], up: [0, 1, 0], w: 0.2, h: 0.1, round: false }]);
    g.computeBoundingBox();
    expect(g.boundingBox!.getSize(new Vector3()).toArray()).toEqual([0, expect.closeTo(0.1, 6), expect.closeTo(0.2, 6)]);
  });
});

describe('people of a cabin', () => {
  it('sit in the frame of their seat', () => {
    const m = seatMatrix(seat(2));
    expect(new Vector3(1, 0, 0).applyMatrix4(m).toArray()).toEqual([1, 1, 0]);
    expect(m.determinant()).toBeCloseTo(1, 9);
  });

  it('are one mesh: whole near the eye, plain further back, two copies in other clothes', () => {
    const files = new Map([['guest_reader', person()]]);
    const near = peopleGeometry([{ seat: seat(1), index: 0 }], files, [0, 1, 0])!;
    const far = peopleGeometry([{ seat: seat(1 + WHOLE_REACH), index: 0 }], files, [0, 1, 0])!;
    expect(near.index!.count).toBeGreaterThan(far.index!.count);
    const two = peopleGeometry([{ seat: seat(1), index: 0 }, { seat: seat(1.8), index: 1 }], files, [0, 1, 0])!;
    const color = two.getAttribute('color');
    expect(color.getX(0)).not.toBeCloseTo(color.getX(color.count - 1), 3);
    expect(two.getAttribute('mwHead').getW(color.count - 1)).toBe(1);
    expect(peopleGeometry([{ seat: seat(1, 'nobody'), index: 0 }], files, [0, 1, 0])).toBeNull();
  });

  it('turn their heads without a clock of their own', () => {
    const { seats } = cabinLife('airship');
    const [a, b] = [new Float32Array(24), new Float32Array(24)];
    turnHeads(seats, 12.5, a);
    turnHeads(seats, 12.5, b);
    expect(a).toEqual(b);
    turnHeads(seats, 20, b);
    expect(a).not.toEqual(b);
  });

  it('a town asks one swarm for each person its craft carry', () => {
    const parent = new Group();
    const crews = new CrewSwarms(parent, ['airship_cargo', 'airship_cargo', 'boat_sail'], { value: 0 });
    const kinds = new Set(cabinLife('airship_cargo').seats.map((s) => s.who));
    expect((crews as unknown as { swarms: Map<string, { capacity: number }> }).swarms.size).toBe(kinds.size);
    crews.begin();
    crews.board('airship_cargo', { x: 1, y: 2, z: 3, yaw: 0.5 } as never, 1);
    crews.end();
    crews.dispose();
  });
});
