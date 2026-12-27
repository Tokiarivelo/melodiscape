/* Stores the normals of packed models on two numbers in place of three (octahedral filter of `EXT_meshopt_compression`, read by the decoder three.js
   ships): a quarter off their weight. Everything else in the file keeps its bytes. Called by `pack.mjs`; alone, on files packed before:

   node scripts/blender/pack/normals.mjs DIR/node_modules FILE.glb [FILE.glb ...]  (in place; a file that would not get lighter is left alone) */
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const EXT = 'EXT_meshopt_compression';
const BITS = 10;
const pad = (n, to = 4) => Math.ceil(n / to) * to;

/** The GLB with its normals filtered, and the widest angle (degrees) between a normal before and after. */
export function filterNormals(glb, encoder, decoder) {
  const jsonLength = glb.readUInt32LE(12);
  const json = JSON.parse(glb.subarray(20, 20 + jsonLength).toString('utf8'));
  const bin = glb.subarray(28 + jsonLength);
  const normals = new Set();
  const others = new Set();
  for (const mesh of json.meshes ?? []) for (const prim of mesh.primitives) {
    for (const [name, index] of Object.entries(prim.attributes)) (name === 'NORMAL' ? normals : others).add(json.accessors[index].bufferView);
  }
  const fresh = new Map();
  let worst = 0;
  for (const view of normals) {
    const ext = json.bufferViews[view]?.extensions?.[EXT];
    const accessors = json.accessors.filter((a) => a.bufferView === view);
    if (!ext || others.has(view) || ext.byteStride !== 8 || (ext.filter ?? 'NONE') !== 'NONE' || accessors.some((a) => a.componentType !== 5122 || !a.normalized)) continue;
    const old = new Uint8Array(ext.count * 8);
    decoder.decodeGltfBuffer(old, ext.count, 8, bin.subarray(ext.byteOffset ?? 0, (ext.byteOffset ?? 0) + ext.byteLength), ext.mode, 'NONE');
    const from = new Int16Array(old.buffer);
    const unit = new Float32Array(ext.count * 4);
    for (let i = 0; i < ext.count; i += 1) {
      const [x, y, z] = from.subarray(i * 4, i * 4 + 3);
      const l = Math.hypot(x, y, z) || 1;
      unit.set([x / l, y / l, z / l, 0], i * 4);
    }
    const coded = encoder.encodeGltfBuffer(encoder.encodeFilterOct(unit, ext.count, 8, BITS), ext.count, 8, 'ATTRIBUTES');
    if (coded.length >= ext.byteLength) continue;
    const back = new Uint8Array(ext.count * 8);
    decoder.decodeGltfBuffer(back, ext.count, 8, coded, 'ATTRIBUTES', 'OCTAHEDRAL');
    const to = new Int16Array(back.buffer);
    for (let i = 0; i < ext.count; i += 1) {
      const l = Math.hypot(to[i * 4], to[i * 4 + 1], to[i * 4 + 2]) || 1;
      let d = 0;
      for (let c = 0; c < 3; c += 1) d += (unit[i * 4 + c] - to[i * 4 + c] / l) ** 2;
      if (unit[i * 4] || unit[i * 4 + 1] || unit[i * 4 + 2]) worst = Math.max(worst, 2 * Math.asin(Math.min(1, Math.sqrt(d) / 2)) * (180 / Math.PI));
    }
    fresh.set(view, coded);
  }
  if (fresh.size === 0) return { glb, worst, changed: false };
  // the binary chunk again, view by view, in the order they lie in it
  const place = (v) => v.extensions?.[EXT] ?? v;
  const parts = [];
  let at = 0;
  for (const i of json.bufferViews.map((_, k) => k).filter((k) => place(json.bufferViews[k]).buffer === 0).sort((a, b) => (place(json.bufferViews[a]).byteOffset ?? 0) - (place(json.bufferViews[b]).byteOffset ?? 0))) {
    const v = place(json.bufferViews[i]);
    const data = fresh.get(i) ?? bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength);
    v.byteOffset = at;
    v.byteLength = data.length;
    if (fresh.has(i)) v.filter = 'OCTAHEDRAL';
    const block = Buffer.alloc(pad(data.length));
    block.set(data);
    parts.push(block);
    at += block.length;
  }
  json.buffers[0].byteLength = at;
  const text = Buffer.from(JSON.stringify(json), 'utf8');
  const head = Buffer.alloc(pad(text.length), 0x20);
  head.set(text);
  const u32 = (...n) => { const b = Buffer.alloc(n.length * 4); n.forEach((x, i) => b.writeUInt32LE(x, i * 4)); return b; };
  return { glb: Buffer.concat([u32(0x46546c67, 2, 28 + head.length + at, head.length, 0x4e4f534a), head, u32(at, 0x004e4942), ...parts]), worst, changed: true };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const [, , modules, ...files] = process.argv;
  const { MeshoptEncoder, MeshoptDecoder } = await import(pathToFileURL(createRequire(resolve(modules, 'x.js')).resolve('meshoptimizer')).href);
  await MeshoptEncoder.ready;
  await MeshoptDecoder.ready;
  for (const file of files) {
    const before = readFileSync(file);
    const { glb, worst, changed } = filterNormals(before, MeshoptEncoder, MeshoptDecoder);
    if (changed && glb.length < before.length) writeFileSync(file, glb);
    console.log(`${file}: ${(before.length / 1024).toFixed(0)} KB -> ${(Math.min(glb.length, before.length) / 1024).toFixed(0)} KB, normals within ${worst.toFixed(2)} degrees`);
  }
}
