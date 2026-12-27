/**
 * Walking about in the vehicle one travels in. Where one can stand was measured on the models (`scripts/blender/tools/decks.mjs` -> `cabin-decks.json`): a grid of
 * cells, each with the height of the eye over it, that stops at the seats, the bulkheads and the panes. Where nobody can stand up (a car, a glider) the traveller
 * leans in the seat instead. Pure functions in the frame of the cabin: metres, x forward, y up, z to the right.
 */
import table from './cabin-decks.json';
import type { CabinKind, SeatVec } from './ride-seats';

export interface CabinDeck {
  /** Middle of the first cell, and the lowest eye. */
  readonly x: number;
  readonly z: number;
  readonly y: number;
  /** One line for each step to the right, one character for each step forward: height of the eye over `y` in steps, `.` where one cannot stand. */
  readonly rows: readonly string[];
}

export const DECK_CELL = table.cell;
const CODE = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz';
/** How far the head goes from its seat when there is no room to stand up. */
export const LEAN_REACH = 0.15;

/** The floor of a cabin; null where one stays seated. */
export const deckOf = (kind: CabinKind): CabinDeck | null => (table.decks as Partial<Record<CabinKind, CabinDeck>>)[kind] ?? null;

function cellAt(deck: CabinDeck, col: number, row: number): number | null {
  const n = CODE.indexOf(deck.rows[row]?.[col] ?? '.');
  return n < 0 ? null : deck.y + n * table.rise;
}

/** Height of the eye of somebody who stands at (x, z); null where one cannot. */
export const standAt = (deck: CabinDeck, x: number, z: number): number | null => cellAt(deck, Math.round((x - deck.x) / DECK_CELL), Math.round((z - deck.z) / DECK_CELL));

/** Where one stands on getting up from the seat: the nearest free place. */
export function getUp(deck: CabinDeck, eye: SeatVec): SeatVec {
  let best: SeatVec = eye;
  let near = Infinity;
  deck.rows.forEach((line, row) => {
    for (let col = 0; col < line.length; col += 1) {
      const y = cellAt(deck, col, row);
      if (y === null) continue;
      const at = [deck.x + col * DECK_CELL, y, deck.z + row * DECK_CELL] as const;
      const d = Math.hypot(at[0] - eye[0], at[2] - eye[2]);
      if (d < near) [best, near] = [at, d];
    }
  });
  return best;
}

/** How far one steps aside, without being asked, to go round the corner of a seat (cells). */
const ASIDE = 6;

/** Which way (-1, 1) is the nearest opening for somebody stopped at (x, z) on their way by (sx, sz), one of them 0; 0 when there is none. */
function opening(deck: CabinDeck, x: number, z: number, sx: number, sz: number): number {
  const free = [true, true];
  for (let n = 1; n <= ASIDE; n += 1) {
    for (const [i, side] of [[0, 1], [1, -1]] as const) {
      const [ax, az] = sx !== 0 ? [x, z + side * n * DECK_CELL] : [x + side * n * DECK_CELL, z];
      free[i] = free[i]! && standAt(deck, ax, az) !== null;
      if (free[i] && standAt(deck, ax + sx * DECK_CELL, az + sz * DECK_CELL) !== null) return side;
    }
  }
  return 0;
}

/** One goes `dx` forward and `dz` to the right, along the walls when they are in the way and round the corners of the seats. */
export function walkOn(deck: CabinDeck, from: SeatVec, dx: number, dz: number): SeatVec {
  const steps = Math.max(1, Math.ceil(Math.hypot(dx, dz) / (DECK_CELL / 2)));
  let [x, y, z] = from;
  const go = (sx: number, sz: number): boolean => {
    const next = standAt(deck, x + sx, z + sz);
    if (next === null) return false;
    [x, y, z] = [x + sx, next, z + sz];
    return true;
  };
  const [sx, sz] = [dx / steps, dz / steps];
  for (let i = 0; i < steps; i += 1) {
    const along = sx !== 0 && go(sx, 0);
    const across = sz !== 0 && go(0, sz);
    // stopped where one was heading: a step aside, if there is a way there
    if (!along && Math.abs(sx) > 2 * Math.abs(sz)) go(0, opening(deck, x, z, Math.sign(sx), 0) * Math.abs(sx));
    if (!across && Math.abs(sz) > 2 * Math.abs(sx)) go(opening(deck, x, z, 0, Math.sign(sz)) * Math.abs(sz), 0);
  }
  return [x, y, z];
}

/** The head of somebody who stays seated: it follows the keys within a hand's breadth. */
export function leanOn(eye: SeatVec, from: SeatVec, dx: number, dz: number): SeatVec {
  const [x, z] = [from[0] + dx - eye[0], from[2] + dz - eye[2]];
  const k = Math.min(1, LEAN_REACH / Math.max(Math.hypot(x, z), 1e-9));
  return [eye[0] + x * k, eye[1], eye[2] + z * k];
}
