/* Fewer triangles for the tables written by `thin.py` (meshoptimizer, MIT): node thin.mjs MODULES FOLDER. Each job: where its numbers lie in the three tables, how many triangles, how far a surface may move. */
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [, , modules, folder] = process.argv;
const { MeshoptSimplifier } = await import(pathToFileURL(createRequire(resolve(modules, 'x.js')).resolve('meshoptimizer')).href);
await MeshoptSimplifier.ready;
const table = (name, Kind) => { const b = readFileSync(join(folder, name)); return new Kind(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
const all = { index: table('index', Uint32Array), points: table('points', Float32Array), extra: table('extra', Float32Array) };
const told = [], kept = [];
for (const job of JSON.parse(readFileSync(join(folder, 'jobs.json'), 'utf8'))) {
  const [index, points, extra] = ['index', 'points', 'extra'].map((k) => all[k].slice(job[k][0], job[k][0] + job[k][1]));
  const [out, error] = MeshoptSimplifier.simplifyWithAttributes(index, points, 3, extra, job.weights.length, job.weights, null, Math.min(index.length, job.triangles * 3), job.error, job.flags);
  kept.push(Buffer.from(out.slice().buffer));
  told.push([out.length, error]);
}
writeFileSync(join(folder, 'out'), Buffer.concat(kept));
console.log(JSON.stringify(told));
