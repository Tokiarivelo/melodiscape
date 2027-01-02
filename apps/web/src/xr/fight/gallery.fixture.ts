/** The fighters of the gallery as the rules know them, read from their own files: for the tests that must hold for the game as it is. */
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { sheetOf, type Sheet } from '../../engine/duel/sheet';
import type { FighterFacts } from '../../engine/duel/types';
import { duelPlace, reactionsOf } from '../chibi-duel';
import { readBlows, readMoves } from '../chibi-player';
import { lengthOf, toldClips } from './fight-reel';

const GALLERY = path.resolve(process.cwd(), '../api/chibi-gallery');
interface Header {
  readonly animations: readonly { readonly name: string; readonly extras?: Record<string, unknown>; readonly samplers: readonly { readonly input: number }[] }[];
  readonly accessors: readonly { readonly max: readonly number[] }[];
}
function clipsOf(file: string) {
  const bytes = readFileSync(file);
  const told = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString()) as Header;
  const reel = toldClips(told.animations[0]?.extras);
  if (reel.length) return reel.map(({ name, rows, ...userData }) => ({ name, userData: userData as Record<string, unknown>, duration: lengthOf({ rows }) }));
  return told.animations.map((a) => ({ name: a.name, userData: a.extras ?? {}, duration: Math.max(...a.samplers.map((s) => told.accessors[s.input]!.max[0]!)) }));
}
export function factsOf(who: string): FighterFacts {
  const clips = ['fight.glb', 'moves.glb'].flatMap((name) => clipsOf(path.join(GALLERY, who, 'anim', name)));
  const moves = readMoves(clips as never);
  return {
    moves: clips.map((clip, i) => ({ name: clip.name, rule: clip.userData.rule, kind: moves[i]!.kind, seconds: clip.duration, foe: duelPlace(clip as never), blows: readBlows(clip as never), reactions: reactionsOf(clip as never) })),
  } as FighterFacts;
}
/** Those without blows of their own: everybody's combos must hold for them too, whatever their powers. */
export const PLAIN: Readonly<Record<string, Sheet>> = Object.fromEntries(
  ['gen10-ravinala', 'gen12-fanilo', 'gen12-jiro', 'gen12-lokanga', 'gen12-rivotra', 'gen12-voninafo', 'gen13-vavahady', 'gen14-sakamanga', 'gen15-landy', 'gen16-tany', 'gen3-thor', 'gen5-self'].map((who) => [who, sheetOf(factsOf(who))]),
);
export const FIGHTERS: Readonly<Record<'water' | 'dance', Sheet>> = { water: sheetOf(factsOf('gen9-ondin')), dance: sheetOf(factsOf('gen11-feo')) };
