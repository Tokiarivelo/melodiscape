/**
 * The fight version of a chibi (skill `chibi-animate` § 5m, spec `20-chibi-duel`): one body at three levels over the same points, the face that moves in one piece, every effect in one store.
 * What the file says of itself is data: checked, never trusted.
 */
import type { Mesh, Object3D, SkinnedMesh } from 'three';

/**
 * In the order they are drawn: what lies on the floor, water and dust and their own light over it, then the rest of the light. Then what is solid, in a table of its own: bodies drawn in ink, some with
 * bones of their own, and stone.
 */
export const FIGHT_KINDS = ['floor', 'matter', 'light', 'ink', 'stone'] as const;
export const SOLID_KINDS: readonly FightKind[] = ['ink', 'stone'];
export type FightKind = (typeof FIGHT_KINDS)[number];

/** For each move, the first triangle of its effects and how many. */
export type FightRanges = ReadonlyMap<string, readonly [first: number, count: number]>;

export interface FightTold {
  ranges: Readonly<Record<FightKind, FightRanges>>;
  /** Triangles of the effects at the worst moment of all the moves. */
  effects: number;
}

export interface FightParts {
  /** The finest first. */
  levels: SkinnedMesh[];
  plinth: SkinnedMesh | null;
  face: Mesh | null;
  store: Partial<Record<FightKind, SkinnedMesh>>;
}

const VERSION = 1;
const whole = (n: unknown): n is number => typeof n === 'number' && Number.isInteger(n) && n >= 0;

function rangesOf(value: unknown): FightRanges {
  if (typeof value !== 'object' || value === null) return new Map();
  return new Map(
    Object.entries(value).filter((row): row is [string, [number, number]] => Array.isArray(row[1]) && row[1].length === 2 && row[1].every(whole)),
  );
}

/** The marks of a fight version in the extras of its scene; null for any other file. */
export function readFight(extras: unknown): FightTold | null {
  const told = (extras as { fight?: Record<string, unknown> } | null | undefined)?.fight;
  if (!told || told.version !== VERSION) return null;
  const ranges = (told.ranges ?? {}) as Partial<Record<FightKind, unknown>>;
  return { ranges: { floor: rangesOf(ranges.floor), matter: rangesOf(ranges.matter), light: rangesOf(ranges.light), ink: rangesOf(ranges.ink), stone: rangesOf(ranges.stone) }, effects: whole(told.effects) ? told.effects : 0 };
}

/** The pieces of a fight version; null when its body is missing. */
export function fightParts(root: Object3D): FightParts | null {
  const named = (name: string): SkinnedMesh | null => {
    const node = root.getObjectByName(name) as SkinnedMesh | undefined;
    return node?.isMesh ? node : null;
  };
  const levels: SkinnedMesh[] = [];
  for (let i = 0; ; i++) {
    const level = named(`fight_body_${i}`);
    if (!level) break;
    levels.push(level);
  }
  if (levels.length === 0) return null;
  const store: FightParts['store'] = {};
  for (const kind of FIGHT_KINDS) {
    const mesh = named(`fx_${kind}`);
    if (mesh?.isSkinnedMesh) store[kind] = mesh;
  }
  return { levels, plinth: named('fight_plinth'), face: named('fight_face'), store };
}

/** Shows one level and takes the others out of the figure; they share its points, so nothing is lost for the card. Answers the level shown. */
export function keepLevel(parts: FightParts, wanted: number): number {
  const kept = Math.min(parts.levels.length - 1, Math.max(0, wanted));
  parts.levels.forEach((mesh, i) => {
    if (i !== kept) mesh.removeFromParent();
  });
  return kept;
}
