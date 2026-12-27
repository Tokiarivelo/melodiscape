import { describe, expect, it } from 'vitest';
import { DEMO_ANALYSIS } from './__fixtures__/demo-analysis';
import { cityOf } from './city';
import { drive, HANDS_OFF, PILOTS, type PilotState } from './pilot';
import { pilotWorld } from './pilot-world';
import type { CabinKind } from './ride-seats';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { buildSpawnPlan } from './spawn-plan';
import { cableCar, metroLines, metroLoop } from './transit';
import { deckGap, transitSolids } from './transit-solids';
import type { WorldTemplate } from './types';

const template = JSON.parse(readFileSync(join(__dirname, '../../../api/music_world/templates/infrastructure/featured/living-city.json'), 'utf8')) as WorldTemplate;
const plan = buildSpawnPlan(DEMO_ANALYSIS, template, 7);
const city = cityOf(plan.template, plan.seed);
const metre = 0.04;
const { decks, posts } = transitSolids(city, true);
/** The town without its houses: only the transit stands in the way. */
const sky = (kind: CabinKind) => pilotWorld({ kind, city, size: 1, metro: true, metre, start: { x: 0, y: 4, z: 0 }, foot: 0, solids: () => [], built: () => 1, rail: undefined });
const at = (more: Partial<PilotState>): PilotState => ({ x: 0, y: 0, z: 0, yaw: 0, pitch: 0, roll: 0, speed: 0, climb: 0, turn: 0, down: false, way: 0, ...more });
const touches = (kind: CabinKind, s: PilotState): boolean => decks.some((d) => s.y < d.top && s.y + PILOTS[kind].high * metre > d.low && deckGap(d, s.x, s.z) < d.half);
const line = metroLines(city)[0]!;
/** The first line, and a place on it between two stations and two columns, far from where another line crosses. */
const deck = decks[0]!;
const middle = { x: 54.6 * metre, z: deck.az };
const across = Math.atan2(deck.bz - deck.az, deck.bx - deck.ax) + Math.PI / 2;
const before = (metres: number) => ({ x: middle.x - Math.cos(across) * metres * metre, z: middle.z - Math.sin(across) * metres * metre });
const passed = (s: PilotState): number => ((s.x - middle.x) * Math.cos(across) + (s.z - middle.z) * Math.sin(across)) / metre;

describe('what the transit puts in the way', () => {
  it('has the viaducts, the stations and the cable car, and no metro where there is none', () => {
    const rails = (line.height * city.transitScale);
    expect(deck.low).toBeLessThan(rails);
    expect(deck.top).toBeGreaterThan(rails);
    expect(deck.low).toBeGreaterThan(3 * metre);
    const without = transitSolids(city, false);
    expect(without.decks.length).toBeLessThan(decks.length);
    expect(without.decks.length > 0).toBe(cableCar(city) !== null);
    expect(metroLoop(city) === null || decks.length > metroLines(city).length).toBe(true);
    expect(transitSolids(city, true)).toBe(transitSolids(city, true));
    expect(posts.every((p) => p.top > 0 && p.r > 0)).toBe(true);
  });

  it.each(['heli', 'plane', 'jet', 'blimp', 'giant'] as const)('stops a %s at the height of the rails, whatever the hands do', (kind) => {
    const world = sky(kind);
    for (const aside of [0, 0.4, -0.7]) {
      for (const hands of [{ gas: 1 }, { gas: 1, steer: 0.2 }, { gas: 1, lift: -0.15 }]) {
        let s = at({ ...before(110), y: deck.low, yaw: across + aside, speed: PILOTS[kind].cruise ?? 10 });
        for (let i = 0; i < 600; i += 1) {
          s = drive(kind, s, { ...HANDS_OFF, ...hands }, 1 / 30, world);
          expect(touches(kind, s), `${kind} ${aside} ${JSON.stringify(hands)} at ${i}`).toBe(false);
        }
      }
    }
  });

  it('lets a helicopter pass over it, and under it between two columns', () => {
    const world = sky('heli');
    const cross = (y: number): number => {
      let s = at({ ...before(40), y, yaw: across });
      for (let i = 0; i < 240; i += 1) s = drive('heli', s, { ...HANDS_OFF, gas: 0.6 }, 1 / 30, world);
      return passed(s);
    };
    expect(cross(deck.top + 0.05)).toBeGreaterThan(20);
    expect(cross((deck.low + deck.top) / 2)).toBeLessThan(0);
    const under = deck.low - PILOTS.heli.high * metre - 0.01;
    if (under > 0) expect(cross(under)).toBeGreaterThan(20);
  });

  it('is come down on, never through', () => {
    const world = sky('heli');
    let s = at({ ...middle, y: deck.top + 0.6 });
    for (let i = 0; i < 300; i += 1) s = drive('heli', s, { ...HANDS_OFF, lift: -1 }, 1 / 30, world);
    expect(s.y).toBeGreaterThanOrEqual(deck.top);
    expect(s.y).toBeLessThan(deck.top + 0.05);
  });

  it('a plane whose pilot lets go climbs over it', () => {
    let s = at({ ...before(125), y: deck.low, yaw: across, speed: 30 });
    for (let i = 0; i < 450; i += 1) s = drive('plane', s, HANDS_OFF, 1 / 30, sky('plane'));
    expect(passed(s)).toBeGreaterThan(0);
    expect(s.y).toBeGreaterThan(deck.top);
  });
});
