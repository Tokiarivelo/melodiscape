/* Packs GLB models for the web: indexed, quantised (position 14 bits of the mesh; what is small in the cabin of a craft over 40 m is a mesh of its own, or its dials would sink in
   their board, normal 10 on two numbers (`normals.mjs`), colour 12)
   and compressed with meshopt (`EXT_meshopt_compression`, read by the decoder three.js ships). About a fifth of the exported file, no visible change.

   npm i --prefix DIR @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer      (once, outside the repository; all MIT)
   NODE_PATH is not read by ES modules: run it as  node scripts/blender/pack/pack.mjs DIR/node_modules FILE.glb [FILE.glb ...]  (in place) */
import { createRequire } from 'node:module';
import { existsSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { filterNormals } from './normals.mjs';

const [, , modules, ...files] = process.argv;
const need = createRequire(resolve(modules, 'x.js'));
const load = (name) => import(pathToFileURL(need.resolve(name)).href).then((m) => (m.default && Object.keys(m).length <= 2 ? { ...m.default, ...m } : m));
const { NodeIO } = await load('@gltf-transform/core');
const { ALL_EXTENSIONS, EXTMeshoptCompression } = await load('@gltf-transform/extensions');
const { weld, reorder, quantize, prune } = await load('@gltf-transform/functions');
const { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer');
await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
/** Small triangles near the instruments (`_life`: NAME.life.json beside the build) into a second mesh, with its own box and so its own steps. */
function ownCabin(doc, mesh) {
  const [prim] = mesh.listPrimitives();
  const at = prim.getAttribute('POSITION');
  const long = Math.max(...at.getMax([]).map((v, i) => v - at.getMin([])[i]));
  if (long < 40 || mesh.listPrimitives().length > 1 || !cabin) return;
  const index = prim.getIndices();
  const near = [], rest = [];
  const p = [0, 0, 0];
  for (let i = 0; i < index.getCount(); i += 3) {
    const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let j = 0; j < 3; j += 1) {
      at.getElement(index.getScalar(i + j), p);
      for (let k = 0; k < 3; k += 1) { lo[k] = Math.min(lo[k], p[k]); hi[k] = Math.max(hi[k], p[k]); }
    }
    const inside = lo.every((v, k) => v > cabin[0][k]) && hi.every((v, k) => v < cabin[1][k]);
    (inside ? near : rest).push(index.getScalar(i), index.getScalar(i + 1), index.getScalar(i + 2));
  }
  const buffer = doc.getRoot().listBuffers()[0];
  const fresh = (list) => {
    const known = new Map();
    const order = list.map((v) => known.get(v) ?? (known.set(v, known.size), known.size - 1));
    const q = doc.createPrimitive().setMaterial(prim.getMaterial()).setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(order)).setBuffer(buffer));
    for (const name of prim.listSemantics()) {
      const from = prim.getAttribute(name);
      const size = from.getElementSize();
      const array = new (from.getArray().constructor)(known.size * size);
      const source = from.getArray();
      for (const [a, b] of known) for (let k = 0; k < size; k += 1) array[b * size + k] = source[a * size + k];
      q.setAttribute(name, doc.createAccessor().setType(from.getType()).setNormalized(from.getNormalized()).setArray(array).setBuffer(buffer));
    }
    return q;
  };
  const node = doc.getRoot().listNodes().find((n) => n.getMesh() === mesh);
  const deck = doc.createNode('cabin').setMesh(doc.createMesh('cabin').addPrimitive(fresh(near))).setMatrix(node.getMatrix());
  doc.getRoot().listScenes()[0].addChild(deck);
  mesh.addPrimitive(fresh(rest)).removePrimitive(prim);
  prim.dispose();
}

/** The box round the instruments of a craft, two metres larger, in the frame of the file. */
function cabinBox(file) {
  const life = file.replace(/\/pk\/([^/]+)\.glb$/, '/out/$1.life.json');
  if (life === file || !existsSync(life)) return null;
  const dials = JSON.parse(readFileSync(life, 'utf8')).dials;
  if (dials.length === 0) return null;
  return [Math.min, Math.max].map((f, side) => [0, 1, 2].map((k) => f(...dials.map((d) => d[k])) + (side ? 1.2 : -1.2)));
}

let cabin = null;
for (const file of files) {
  cabin = cabinBox(file);
  const before = statSync(file).size;
  const doc = await io.read(file);
  if (doc.getRoot().listExtensionsUsed().some((e) => e.extensionName === 'EXT_meshopt_compression')) {
    console.log(`${file}: already packed`);
    continue;
  }
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      for (const name of ['_MATTER', '_LOD']) {
        const whole = prim.getAttribute(name);
        if (whole) whole.setArray(Uint8Array.from(whole.getArray(), Math.round));
      }
      const step = prim.getAttribute('_STEP'); // the order of assembly (`mech_kit.py`), up to 39 999
      if (step) step.setArray(Uint16Array.from(step.getArray(), Math.round));
    }
  }
  await doc.transform(weld());
  for (const mesh of doc.getRoot().listMeshes()) ownCabin(doc, mesh);
  await doc.transform( prune({ keepAttributes: true, keepLeaves: true }), reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeColor: 12, pattern: /^(POSITION|NORMAL|COLOR_0)$/ }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(file, doc);
  writeFileSync(file, filterNormals(readFileSync(file), MeshoptEncoder, MeshoptDecoder).glb);
  console.log(`${file}: ${(before / 1024).toFixed(0)} KB -> ${(statSync(file).size / 1024).toFixed(0)} KB`);
}
