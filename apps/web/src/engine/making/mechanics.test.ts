import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { apartOf, AXLES, BODY, CABIN, ENGINE, FRAME, LIGHTS, placeOf, ROAD_CHAPTERS, ROAD_VEHICLES, roundAt, stepOf, wayOf, WHEELS, WINDOWS, type Found, type Whole } from './mechanics';
import { MAKING_OBJECTS } from './objects';

const car: Whole = { min: [-2.3, 0, -1.1], max: [2.3, 1.45, 1.1], flank: 0.9 };
const saloon = ROAD_VEHICLES.car_sedan!;
const piece = (matter: Found['matter'], min: Found['min'], max: Found['max'], covered = false): Found => ({ matter, min, max, covered });
const chapter = (p: Found): number => placeOf(p, saloon, car).chapter;

describe('mechanics', () => {
  it('has a file of running gear for every vehicle it knows, and knows every road vehicle on offer', () => {
    for (const [id, { gear, axles, r }] of Object.entries(ROAD_VEHICLES)) {
      expect(existsSync(join(process.cwd(), 'public/making', `${gear}.glb`)), id).toBe(true);
      expect(axles[0]! - axles[1]!).toBeGreaterThan(5 * r);
    }
    const unknown = MAKING_OBJECTS.filter((o) => o.group === 'road' && !(o.id in ROAD_VEHICLES)).map((o) => o.id);
    expect(unknown).toEqual(['metro_head']); // It rolls on rails: `machines.ts`.
  });

  it('reads what the modeller wrote on a part', () => {
    expect(stepOf(0)).toEqual({ chapter: ENGINE, order: 0, way: { from: [0, 0.85, 0], spin: 0, runs: null, until: null } });
    const screw = stepOf(3 * 10000 + 7 * 64 + 4 + 8 + 32);
    expect([screw.chapter, screw.order, screw.way.spin, screw.way.runs]).toEqual([AXLES, 7, 5, 'z']);
    expect(screw.way.from[2]).toBeGreaterThan(0);
    expect(stepOf(FRAME * 10000 + 6).way.until).toBe('wheels');
    expect(stepOf(7).way.until).toBe('frame');
    expect([16, 32, 48].map((bits) => stepOf(bits).way.runs)).toEqual(['x', 'z', 'y']);
  });

  it('begins with the engine and ends with the lights', () => {
    expect(ROAD_CHAPTERS.map((c) => c.id)).toEqual(['engine', 'gearbox', 'chassis', 'axles', 'wheels', 'cabin', 'body', 'windows', 'lights']);
    expect(ROAD_CHAPTERS.reduce((sum, c) => sum + c.weight, 0)).toBeCloseTo(1);
  });

  it('knows a wheel, a seat, a panel, a pane and a lamp by their place', () => {
    const tyre = placeOf(piece('rubber', [1.15, 0, 0.68], [1.81, 0.67, 0.9]), saloon, car);
    const rim = placeOf(piece('chrome', [1.25, 0.1, 0.72], [1.71, 0.57, 0.88]), saloon, car);
    expect(tyre.chapter).toBe(WHEELS);
    expect(rim.with).toBe(tyre.with);
    expect(placeOf(piece('rubber', [1.15, 0, -0.9], [1.81, 0.67, -0.68]), saloon, car).with).not.toBe(tyre.with);
    expect(chapter(piece('leather', [-0.4, 0.3, 0.1], [0.3, 1.1, 0.6], true))).toBe(CABIN);
    expect(chapter(piece('livery', [-0.4, 0.3, 0.47], [0.9, 1.35, 0.9]))).toBe(BODY);
    expect(chapter(piece('glass', [0.2, 0.9, -0.7], [1, 1.4, 0.7]))).toBe(WINDOWS);
    expect(chapter(piece('lamp', [2.1, 0.6, 0.5], [2.2, 0.7, 0.7]))).toBe(LIGHTS);
  });

  it('puts the shell on before its doors, whatever most of it is made of', () => {
    const shell = placeOf(piece('rubber', [-2.2, 0.15, -0.9], [1.4, 1.43, 0.9]), saloon, car);
    const door = placeOf(piece('livery', [-0.4, 0.3, 0.47], [0.9, 1.35, 0.9]), saloon, car);
    expect([shell.chapter, door.chapter]).toEqual([BODY, BODY]);
    expect(shell.order).toBeLessThan(door.order);
  });

  it('brings a door from its side and the shell from above', () => {
    const at = { chapter: BODY, with: null, order: 0 };
    expect(wayOf(at, { min: [-0.4, 0.3, -0.9], max: [0.9, 1.35, -0.47] }, car).from[2]).toBeLessThan(-0.5);
    expect(wayOf(at, { min: [-2.2, 0.15, -0.9], max: [1.4, 1.43, 0.9] }, car).from).toEqual([0, expect.any(Number), 0]);
  });

  it('opens with the body above its wheels', () => {
    expect(apartOf(BODY, [0, 0.8, 0.5], car, [1.5, 0.6, 0])[1]).toBeGreaterThan(apartOf(CABIN, [0, 0.8, 0.5], car, [1.5, 0.6, 0])[1]);
    expect(apartOf(WHEELS, [1.5, 0.3, -0.8], car, [1.5, 0.6, 0])).toEqual([0, 0, -0.62]);
  });

  it('never looks along the nose, and ends on the good side', () => {
    for (let k = 0; k <= 1; k += 0.01) expect(Math.abs(roundAt(k))).toBeLessThanOrEqual(65);
    expect(roundAt(1)).toBeCloseTo(0);
  });
});
