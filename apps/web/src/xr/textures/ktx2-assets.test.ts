import { execFileSync } from 'node:child_process';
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

  it('decodes under the security rule of the site, which forbids code made from strings', () => {
    const script = join(__dirname, '../../../scripts/decode-ktx2.mjs');
    const files = ['textures/bark-detail.ktx2', 'ground/meadow.ktx2'].map((f) => join(publicDir, f));
    const said = execFileSync(process.execPath, ['--disallow-code-generation-from-strings', script, join(publicDir, 'basis/basis_transcoder.js'), ...files], { encoding: 'utf8' });
    const [bark, meadow] = said.trim().split('\n').map((line) => JSON.parse(line) as { width: number; height: number; levels: number });
    expect(bark).toMatchObject({ width: 256, height: 256 });
    expect(meadow).toMatchObject({ width: 512, height: 512 });
    expect(meadow!.levels).toBeGreaterThan(50); // a picture, not a flat colour
  });
});
