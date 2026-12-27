/** What stands near a place, without looking at all there is: things sorted by squares of the ground. Pure. */

/** The box of a thing on the ground: x0, z0, x1, z1. */
export type Box = readonly [number, number, number, number];

export interface NearGrid<T> {
  /** Does one of the things whose box is within `reach` of (x, z) answer yes? (A thing may be asked twice.) */
  some(x: number, z: number, reach: number, ask: (thing: T) => boolean): boolean;
}

/** So many questions about one list are answered by going through it: the squares would cost more (the list changes while a town is built). */
const FEW = 24;
const key = (i: number, j: number): number => (i + 32_768) * 65_536 + j + 32_768;

/** `cell`: side of a square, about the size of the things. */
export function nearGrid<T>(things: readonly T[], box: (thing: T) => Box, cell: number): NearGrid<T> {
  let asked = 0;
  let squares: Map<number, T[]> | null = null;
  const at = (v: number): number => Math.floor(v / cell);
  const sort = (): Map<number, T[]> => {
    const all = new Map<number, T[]>();
    for (const thing of things) {
      const [x0, z0, x1, z1] = box(thing);
      for (let i = at(x0); i <= at(x1); i += 1) {
        for (let j = at(z0); j <= at(z1); j += 1) {
          const k = key(i, j);
          const list = all.get(k);
          if (list) list.push(thing);
          else all.set(k, [thing]);
        }
      }
    }
    return all;
  };
  return {
    some(x, z, reach, ask) {
      if (squares === null) {
        asked += 1;
        if (asked <= FEW || things.length <= FEW) return things.some(ask);
        squares = sort();
      }
      for (let i = at(x - reach); i <= at(x + reach); i += 1) {
        for (let j = at(z - reach); j <= at(z + reach); j += 1) {
          if (squares.get(key(i, j))?.some(ask)) return true;
        }
      }
      return false;
    },
  };
}
