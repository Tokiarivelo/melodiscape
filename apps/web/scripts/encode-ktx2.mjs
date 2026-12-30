#!/usr/bin/env node
/**
 * Encodes the surface textures to KTX2 (Basis Universal) next to their JPG (15-render-quality task 4.1b), and copies
 * the Basis transcoder that `KTX2Loader` needs into `public/basis/`.
 *
 *   BASIS_SRC=<basis_universal checkout> node apps/web/scripts/encode-ktx2.mjs [--check]
 *
 * Needs `basisu` (basis_universal v1.60, Apache-2.0) on PATH or in `BASISU`; build it once with
 * `cmake -B build <checkout> && make -C build basisu`. `BASIS_SRC` is only needed to (re)copy the transcoder from
 * `<checkout>/webgl/transcoder/build/`. `--check` encodes nothing and fails if a JPG has no KTX2 or the transcoder is
 * missing. Re-run after adding or replacing a texture in `public/textures` or `public/ground`.
 *
 * Codecs: colour maps (`*-detail`, ground tiles) ETC1S in sRGB; roughness maps ETC1S linear; normal maps UASTC
 * (ETC1S blocks break normals) with RDO + Zstandard. All with mipmaps. `-y_flip` because `TextureLoader` flips JPGs
 * (`flipY`) and `KTX2Loader` cannot, so both files map the same way on the same UVs.
 */
import { spawnSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { withoutEval } from './basis-no-eval.mjs';

const publicDir = join(dirname(fileURLToPath(import.meta.url)), '../public');
const DIRS = ['textures', 'ground'];
const TRANSCODER = ['basis_transcoder.js', 'basis_transcoder.wasm'];
const check = process.argv.includes('--check');
const basisu = process.env.BASISU ?? 'basisu';

/** basisu options for a texture, from its file name (pure). */
function codecArgs(name) {
  const common = ['-ktx2', '-mipmap', '-y_flip'];
  if (name.endsWith('-normal.jpg')) return [...common, '-uastc', '-uastc_level', '2', '-uastc_rdo_l', '1', '-normal_map'];
  if (name.endsWith('-rough.jpg')) return [...common, '-etc1s', '-q', '255', '-linear'];
  return [...common, '-etc1s', '-q', '255']; // colour: sRGB
}

const jpgs = DIRS.flatMap((dir) =>
  readdirSync(join(publicDir, dir))
    .filter((f) => f.endsWith('.jpg'))
    .map((f) => join(publicDir, dir, f)),
);

if (check) {
  const missing = jpgs.filter((jpg) => !existsSync(jpg.replace(/\.jpg$/, '.ktx2')));
  missing.push(...TRANSCODER.map((f) => join(publicDir, 'basis', f)).filter((f) => !existsSync(f)));
  if (missing.length) {
    console.error(`missing:\n${missing.join('\n')}\nrun scripts/encode-ktx2.mjs`);
    process.exit(1);
  }
  console.log(`ok: ${jpgs.length} KTX2 textures and the transcoder`);
  process.exit(0);
}

if (process.env.BASIS_SRC) {
  mkdirSync(join(publicDir, 'basis'), { recursive: true });
  for (const f of TRANSCODER) copyFileSync(join(process.env.BASIS_SRC, 'webgl/transcoder/build', f), join(publicDir, 'basis', f));
  const js = join(publicDir, 'basis', TRANSCODER[0]);
  writeFileSync(js, withoutEval(readFileSync(js, 'utf8'))); // the site forbids code made from strings
  console.log('transcoder copied to public/basis/');
}

let jpgBytes = 0;
let ktxBytes = 0;
for (const jpg of jpgs) {
  const out = jpg.replace(/\.jpg$/, '.ktx2');
  const name = jpg.slice(jpg.lastIndexOf('/') + 1);
  const run = spawnSync(basisu, [...codecArgs(name), jpg, '-output_file', out], { encoding: 'utf8' });
  if (run.status !== 0) {
    console.error(run.stdout, run.stderr);
    throw new Error(`basisu failed on ${jpg}`);
  }
  jpgBytes += statSync(jpg).size;
  ktxBytes += statSync(out).size;
  console.log(`${name} -> ${(statSync(out).size / 1024).toFixed(0)} KB`);
}
console.log(`${jpgs.length} textures: JPG ${(jpgBytes / 1024).toFixed(0)} KB, KTX2 ${(ktxBytes / 1024).toFixed(0)} KB`);
