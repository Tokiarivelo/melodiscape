import { existsSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

// 15-render-quality task 4.1b: every surface JPG ships with its KTX2 twin, and the transcoder is served.
// When a texture is added or replaced, run `scripts/encode-ktx2.mjs` (see its header).
const publicDir = join(__dirname, '../../../public');

describe('KTX2 surface texture files', () => {
  for (const dir of ['textures', 'ground']) {
    it(`public/${dir}: each .jpg has a .ktx2 next to it`, () => {
      const files = readdirSync(join(publicDir, dir));
      const jpgs = files.filter((f) => f.endsWith('.jpg'));
      expect(jpgs.length).toBeGreaterThan(0);
      const missing = jpgs.filter((f) => !files.includes(f.replace(/\.jpg$/, '.ktx2')));
      expect(missing).toEqual([]);
    });
  }

  it('serves the Basis transcoder from public/basis', () => {
    for (const f of ['basis_transcoder.js', 'basis_transcoder.wasm', 'LICENSE.md']) {
      expect(existsSync(join(publicDir, 'basis', f))).toBe(true);
    }
  });
});
