// Decodes .ktx2 files with the transcoder of the page, for `ktx2-assets.test.ts`: node [--disallow-code-generation-from-strings] scripts/decode-ktx2.mjs <basis_transcoder.js> <file.ktx2>…
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import Module from 'node:module';
import { dirname, join, resolve } from 'node:path';

const [transcoder, ...files] = process.argv.slice(2).map((f) => resolve(f));
const RGBA32 = 13;
const loaded = new Module(transcoder); // a classic script inside an ES package: `import` would read it as a module
loaded.filename = transcoder;
loaded._compile(readFileSync(transcoder, 'utf8'), transcoder);
loaded.exports({ wasmBinary: readFileSync(join(dirname(transcoder), 'basis_transcoder.wasm')) }).then((basis) => {
  basis.initializeBasis();
  for (const file of files) {
    const ktx2 = new basis.KTX2File(new Uint8Array(readFileSync(file)));
    if (!ktx2.isValid() || !ktx2.startTranscoding()) throw new Error(`cannot read ${file}`);
    const { origWidth, origHeight } = ktx2.getImageLevelInfo(0, 0, 0);
    const pixels = new Uint8Array(ktx2.getImageTranscodedSizeInBytes(0, 0, 0, RGBA32));
    if (!ktx2.transcodeImage(pixels, 0, 0, 0, RGBA32, 0, -1, -1)) throw new Error(`cannot decode ${file}`);
    ktx2.close();
    ktx2.delete();
    console.log(JSON.stringify({ width: origWidth, height: origHeight, levels: new Set(pixels).size, hash: createHash('sha256').update(pixels).digest('hex').slice(0, 16) }));
  }
});
