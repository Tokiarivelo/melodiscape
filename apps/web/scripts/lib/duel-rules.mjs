/** The rules of a duel as they are, for a script: read from the sources without a bundler, with what the files of the fighters say of their moves. */
import { readFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { registerHooks } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';

// The rules are read as they are, one file at a time, without a bundler: their imports have no extension.
const ours = (url) => url?.includes('/apps/web/src/');
registerHooks({
  resolve: (name, context, next) => next(name.startsWith('.') && !/\.[mc]?[jt]sx?$/.test(name) && ours(context.parentURL) ? `${name}.ts` : name, context),
  load: (url, context, next) =>
    ours(url) && url.endsWith('.ts') ? { format: 'module', shortCircuit: true, source: ts.transpileModule(readFileSync(fileURLToPath(url), 'utf8'), { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText } : next(url, context),
});
const src = (file) => new URL(`../../src/${file}`, import.meta.url).href;
export const [{ begin, step }, { sheetOf }, { Computer }, { RULES }, { duelPlace, reactionsOf }, { readBlows, readMoves }, { toldClips, lengthOf }, { COMBOS, combosOf, PRESSES, rhythmOf, STEPS }, { reached, Performer }] = await Promise.all(
  ['engine/duel/fight.ts', 'engine/duel/sheet.ts', 'engine/duel/computer.ts', 'engine/duel/rules.ts', 'xr/chibi-duel.ts', 'xr/chibi-player.ts', 'xr/fight/fight-reel.ts', 'engine/duel/combos.ts', 'engine/duel/follow.ts'].map((file) => import(src(file))),
);

const GALLERY = path.resolve(import.meta.dirname, '../../../api/chibi-gallery');
export const WHO = { ondin: 'gen9-ondin', feo: 'gen11-feo', ravinala: 'gen10-ravinala', fanilo: 'gen12-fanilo', jiro: 'gen12-jiro', lokanga: 'gen12-lokanga', rivotra: 'gen12-rivotra', voninafo: 'gen12-voninafo', vavahady: 'gen13-vavahady', sakamanga: 'gen14-sakamanga', landy: 'gen15-landy', tany: 'gen16-tany', thor: 'gen3-thor', jack: 'gen5-self' };

/** The marks of the clips of a file, read in its header. */
async function clipsOf(file) {
  const bytes = await readFile(file);
  const told = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  const [first] = told.animations;
  if (toldClips(first.extras).length) return toldClips(first.extras).map(({ name, first: from, rows, ...userData }) => ({ name, userData, duration: lengthOf({ rows }), from }));
  return told.animations.map((a) => ({ name: a.name, userData: a.extras ?? {}, duration: Math.max(...a.samplers.map((s) => told.accessors[s.input].max[0])) }));
}
/** Files that are not in the gallery yet: `GEN.moves.glb` in the folder `moves`, `GEN.glb` in the folder `fights`. */
export const files = (who, { moves, fights }) => ({ moves: moves && `${moves}/${WHO[who]}.moves.glb`, fight: fights && `${fights}/${WHO[who]}.glb` });
export async function sheet(who, { moves: file, fight } = {}) {
  const at = path.join(GALLERY, WHO[who], 'anim');
  const clips = (await Promise.all([fight ?? path.join(at, 'fight.glb'), file ?? path.join(at, 'moves.glb')].map(clipsOf))).flat();
  const moves = readMoves(clips);
  return sheetOf({ moves: clips.map((clip, i) => ({ name: clip.name, rule: clip.userData.rule, kind: moves[i].kind, seconds: clip.duration, foe: duelPlace(clip), blows: readBlows(clip), reactions: reactionsOf(clip) })) });
}

