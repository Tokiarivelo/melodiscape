/* An animated figure in half its size, with nothing lost: every table of the file compressed by meshopt (`EXT_meshopt_compression`), which is plain glTF: any
   viewer with that decoder opens it, which a zipped file does not allow.

   node pack_figure.mjs MODULES IN.glb OUT.glb [IN.glb OUT.glb ...]      MODULES: a node_modules folder that holds `meshoptimizer` (MIT; `scripts/blender/tools/setup.sh` puts it beside esbuild)
   Each file is opened again and compared with the one it comes from before it is written. */
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [, , modules, ...files] = process.argv;
const home = createRequire(resolve(modules, 'x.js')).resolve('meshoptimizer');
const { MeshoptEncoder, MeshoptDecoder } = await import(pathToFileURL(home).href);
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);

const WIDE = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 }, BYTES = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
const NAME = 'EXT_meshopt_compression';

function open(path) {
  const raw = readFileSync(path), n = raw.readUInt32LE(12);
  return { g: JSON.parse(raw.subarray(20, 20 + n)), bin: raw.subarray(28 + n), size: raw.length };
}

/** The same triangles in the same order; each may begin at another of its points. */
function sameFaces(a, b, wide) {
  const read = (x) => (wide === 2 ? new Uint16Array(x.buffer.slice(x.byteOffset, x.byteOffset + x.length)) : new Uint32Array(x.buffer.slice(x.byteOffset, x.byteOffset + x.length)));
  const x = read(a), y = read(b);
  for (let k = 0; k < x.length; k += 3) if (![0, 1, 2].some((q) => [0, 1, 2].every((i) => x[k + i] === y[k + ((q + i) % 3)]))) return false;
  return true;
}

function pack(src, out) {
  const { g, bin, size } = open(src);
  const of = new Map(g.accessors.map((a) => [a.bufferView, a])), faces = new Set(g.meshes.flatMap((m) => m.primitives.map((p) => g.accessors[p.indices].bufferView)));
  const parts = [];
  let at = 0, plain = 0;
  const add = (b) => { const o = at, more = (4 - (b.length % 4)) % 4; parts.push(b, Buffer.alloc(more)); at += b.length + more; return o; };
  g.bufferViews.forEach((v, i) => {
    const a = of.get(i), data = bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength);
    const wide = v.byteStride ?? (a ? WIDE[a.type] * BYTES[a.componentType] : 0);
    const count = wide ? v.byteLength / wide : 0; // several tables of one width may lie in one view
    const mode = !a ? null : faces.has(i) ? (count % 3 ? null : 'TRIANGLES') : wide % 4 ? null : 'ATTRIBUTES';
    const small = mode && Buffer.from(MeshoptEncoder.encodeGltfBuffer(data, count, wide, mode, 0));
    if (!small || small.length >= data.length) return void Object.assign(v, { byteOffset: add(data) });
    const back = new Uint8Array(count * wide);
    MeshoptDecoder.decodeGltfBuffer(back, count, wide, small, mode);
    if (mode === 'TRIANGLES' ? !sameFaces(back, data, wide) : Buffer.compare(back, data)) throw new Error(`${src}: table ${i} did not come back as it was`);
    v.extensions = { [NAME]: { buffer: 0, byteOffset: add(small), byteLength: small.length, byteStride: wide, count, mode } };
    Object.assign(v, { buffer: 1, byteOffset: plain });
    plain += Math.ceil(v.byteLength / 4) * 4;
  });
  g.buffers = [{ byteLength: at }, { byteLength: plain, extensions: { [NAME]: { fallback: true } } }];
  for (const k of ['extensionsUsed', 'extensionsRequired']) g[k] = [...new Set([...(g[k] ?? []), NAME])];
  const text = Buffer.from(JSON.stringify(g)), json = Buffer.concat([text, Buffer.alloc((4 - (text.length % 4)) % 4, ' ')]), head = Buffer.alloc(20), body = Buffer.alloc(8);
  head.write('glTF'); head.writeUInt32LE(2, 4); head.writeUInt32LE(28 + json.length + at, 8); head.writeUInt32LE(json.length, 12); head.write('JSON', 16);
  body.writeUInt32LE(at); body.write('BIN\0', 4);
  writeFileSync(out, Buffer.concat([head, json, body, ...parts]));
  console.log(out.split('/').slice(-2).join('/'), size, '->', 28 + json.length + at);
}

for (let i = 0; i < files.length; i += 2) pack(files[i], files[i + 1]);
