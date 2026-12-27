/* Packs GLB models for the web: indexed, quantised (position 14 bits, normal 10 on two numbers (`normals.mjs`), colour 12)
   and compressed with meshopt (`EXT_meshopt_compression`, read by the decoder three.js ships). About a fifth of the exported file, no visible change.

   npm i --prefix DIR @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer      (once, outside the repository; all MIT)
   NODE_PATH is not read by ES modules: run it as  node scripts/blender/pack/pack.mjs DIR/node_modules FILE.glb [FILE.glb ...]  (in place) */
import { createRequire } from 'node:module';
import { readFileSync, statSync, writeFileSync } from 'node:fs';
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
for (const file of files) {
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
    }
  }
  await doc.transform(weld(), prune({ keepAttributes: true, keepLeaves: true }), reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeColor: 12, pattern: /^(POSITION|NORMAL|COLOR_0)$/ }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(file, doc);
  writeFileSync(file, filterNormals(readFileSync(file), MeshoptEncoder, MeshoptDecoder).glb);
  console.log(`${file}: ${(before / 1024).toFixed(0)} KB -> ${(statSync(file).size / 1024).toFixed(0)} KB`);
}
