#!/usr/bin/env node
/**
 * Lighter lists of triangles for each model with matters, one file beside it (`village_well.lod`): what is seen from afar is drawn with as few triangles as
 * leave its shape within about one pixel of the true one. The vertices stay those of the model, only the lists change (`baked-lods.ts` reads them).
 *   . scripts/blender/tools/env.sh; node scripts/blender/lods/build.mjs [NAME ...]      (all of them without a name; a quarter of a second each)
 */
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, '../../..');
const WORK = process.env.WORK ?? '/tmp/mw-models';
const MODELS = join(ROOT, 'apps/web/public/models');
const need = createRequire(join(process.env.PACK_MODULES ?? `${WORK}/node/node_modules`, 'x.js'));
const { MeshoptSimplifier, MeshoptEncoder } = need('meshoptimizer');
await MeshoptSimplifier.ready; await MeshoptEncoder.ready;
mkdirSync(WORK, { recursive: true });
const bundle = join(WORK, 'lods-raw.mjs');
execFileSync(process.env.ESBUILD ?? 'esbuild', [join(HERE, 'raw.ts'), '--bundle', '--format=esm', `--outfile=${bundle}`, `--alias:three=${ROOT}/apps/web/node_modules/three`, `--alias:@=${ROOT}/apps/web/src`, '--log-level=error', '--define:process.env.NODE_ENV="production"'], { stdio: 'inherit' });
globalThis.self ??= globalThis;
const { raw, LEAVES } = await import(bundle);

/** Metres the shape may be off, from which list of the file each level starts, and what it must save (a level that saves little is left out: the one before it goes on). */
const LEVELS = [{ off: 0.008, from: 0, worth: 0.2 }, { off: 0.03, from: 1, worth: 0.35 }, { off: 0.15, from: 2, worth: 0.7 }, { off: 0.5, from: 2, worth: 0.6 }];
/** From this size of flaw on, what simplifying leaves (hundreds of separate boxes) is melted on a grid as well. */
const MELT = 0.1;

/** One vertex for each cell, matter and side of the compass: walls stay flat, a roof never melts into a wall. */
function melt(list, { position, normal, matter }, cell) {
  const first = new Map(); const to = new Map(); const out = []; const seen = new Set();
  const rep = (v) => {
    let r = to.get(v);
    if (r !== undefined) return r;
    const [nx, ny, nz] = normal ? [normal[v * 3], normal[v * 3 + 1], normal[v * 3 + 2]] : [0, 1, 0];
    const [ax, ay, az] = [Math.abs(nx), Math.abs(ny), Math.abs(nz)];
    const side = ax > ay && ax > az ? (nx > 0 ? 0 : 1) : ay > az ? (ny > 0 ? 2 : 3) : nz > 0 ? 4 : 5;
    const key = `${Math.round(position[v * 3] / cell)},${Math.round(position[v * 3 + 1] / cell)},${Math.round(position[v * 3 + 2] / cell)},${side},${matter[v]}`;
    r = first.get(key);
    if (r === undefined) first.set(key, (r = v));
    to.set(v, r);
    return r;
  };
  for (let i = 0; i < list.length; i += 3) {
    const [a, b, c] = [rep(list[i]), rep(list[i + 1]), rep(list[i + 2])];
    if (a === b || b === c || a === c) continue;
    const key = [a, b, c].sort((x, y) => x - y).join();
    if (seen.has(key)) continue;
    seen.add(key); out.push(a, b, c);
  }
  return Uint32Array.from(out);
}

function lighter(list, model, off) {
  const leaves = []; const solid = [];
  for (let i = 0; i < list.length; i += 3) (LEAVES.includes(model.matter[list[i]]) ? leaves : solid).push(list[i], list[i + 1], list[i + 2]);
  let kept = Uint32Array.from(solid);
  if (kept.length > 0) kept = MeshoptSimplifier.simplify(kept, model.position, 3, 0, off, ['ErrorAbsolute', 'Prune'])[0];
  if (off >= MELT && kept.length > 0) { const m = melt(kept, model, off * 1.2); if (m.length > 0 && m.length < kept.length * 0.9) kept = m; }
  const out = new Uint32Array(kept.length + leaves.length); out.set(kept); out.set(leaves, kept.length);
  return out;
}

const names = process.argv.slice(2).length ? process.argv.slice(2) : readdirSync(MODELS).filter((f) => f.endsWith('.glb') && !/^(making|cabin)_/.test(f)).map((f) => f.slice(0, -4)); // (a machine alone on its stage, the inside of a vehicle: never seen from afar)
let bytes = 0;
for (const name of names) {
  const data = readFileSync(join(MODELS, `${name}.glb`)); const file = join(MODELS, `${name}.lod`);
  const model = await raw(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength)).catch((e) => (console.log(name, 'not read:', e.message), null));
  if (existsSync(file)) rmSync(file);
  if (!model) continue;
  let before = model.lists[0].length; const kept = [];
  for (const { off, from, worth } of LEVELS) {
    const start = Math.min(before, model.lists[from].length);
    const list = lighter(model.lists[from], model, off);
    const good = list.length > 0 && list.length < start * worth && start - list.length > 3 * 100;
    kept.push(good ? list : null);
    before = good ? list.length : start;
  }
  if (kept.every((l) => l === null)) { console.log(name.padEnd(26), model.triangles, 'nothing to save'); continue; }
  const parts = kept.map((l) => l && Buffer.from(MeshoptEncoder.encodeGltfBuffer(new Uint8Array(l.buffer), l.length, 4, 'TRIANGLES')));
  const head = Buffer.from(JSON.stringify({ vertices: model.position.length / 3, triangles: model.triangles, levels: kept.map((l, i) => l && [l.length, parts[i].length]) }));
  const size = Buffer.alloc(4); size.writeUInt32LE(head.length);
  const all = Buffer.concat([size, head, ...parts.filter(Boolean)]);
  writeFileSync(file, all); bytes += all.length;
  console.log(name.padEnd(26), String(model.triangles).padStart(7), 'lists', model.lists.map((l) => l.length / 3).join(' '), '->', kept.map((l) => (l ? l.length / 3 : '=')).join(' '), `${(all.length / 1024).toFixed(0)} kB`);
}
console.log(`${names.length} models, ${(bytes / 1e6).toFixed(2)} MB`);
