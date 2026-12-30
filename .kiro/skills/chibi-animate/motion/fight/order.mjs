/* Lays the triangles of each group so that neighbours follow each other (meshoptimizer, MIT): the card works out fewer points and the tables pack better. node order.mjs MODULES FOLDER: `index`, `groups.json` (how many numbers in each group) -> `out`. */
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [, , modules, folder] = process.argv;
const { MeshoptEncoder } = await import(pathToFileURL(createRequire(resolve(modules, 'x.js')).resolve('meshoptimizer')).href);
await MeshoptEncoder.ready;
const b = readFileSync(join(folder, 'index')), all = new Uint32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
let at = 0;
for (const count of JSON.parse(readFileSync(join(folder, 'groups.json'), 'utf8'))) {
  if (!count) continue;
  const mine = all.slice(at, at + count), [to] = MeshoptEncoder.reorderMesh(mine, true, true), from = new Uint32Array(all.length);
  to.forEach((now, was) => now !== 0xffffffff && (from[now] = was)); // it numbers the points again: only the order of the triangles is wanted here
  for (let i = 0; i < count; i++) all[at + i] = from[mine[i]];
  at += count;
}
writeFileSync(join(folder, 'out'), Buffer.from(all.buffer));
