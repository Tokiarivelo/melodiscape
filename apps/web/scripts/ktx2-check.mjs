#!/usr/bin/env node
/**
 * Browser check of the KTX2 surface textures (15-render-quality task 4.1b). Opens a world, plays a few seconds, then
 * lists the texture files fetched and the maps in the scene (compressed or not), and fails on a page error, a failed
 * `.ktx2` or transcoder request, or when no compressed map is in the scene. `--jpg` blocks every `.ktx2` request (the
 * fallback path; then it requires JPG maps and no compressed one). `--shot=<file.png>` saves a screenshot for A/B.
 *
 *   MW_ANGLE=vulkan node apps/web/scripts/ktx2-check.mjs [url] [--jpg] [--shot=<png>]
 *
 * Default url: Living City demo on the dev server (`http://localhost:3001/play/demo?template=…0004`).
 */
import { homedir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const args = process.argv.slice(2);
const url =
  args.find((a) => !a.startsWith('--')) ?? 'http://localhost:3001/play/demo?template=00000000-0000-7000-8000-000000000004';
const jpgOnly = args.includes('--jpg');
const shot = args.find((a) => a.startsWith('--shot='))?.slice('--shot='.length);
const angle = process.env.MW_ANGLE ?? 'vulkan';
const executablePath =
  process.env.MW_CHROMIUM ?? join(homedir(), '.cache/ms-playwright/chromium-1248/chrome-linux64/chrome');

const browser = await chromium.launch({
  executablePath,
  args: [`--use-angle=${angle}`, '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'],
});
const page = await browser.newPage({ locale: 'en-US', viewport: { width: 1280, height: 720 } });
const errors = [];
const fetched = [];
page.on('pageerror', (e) => errors.push(String(e)));
page.on('response', (r) => {
  const path = new URL(r.url()).pathname;
  if (/\/(textures|ground|basis)\//.test(path)) fetched.push(`${r.status()} ${path}`);
  const blocked = jpgOnly && path.endsWith('.ktx2');
  if (r.status() >= 400 && !blocked && /\.(ktx2|jpg|wasm)$|basis_transcoder/.test(path)) errors.push(`${r.status()} ${path}`);
});
if (jpgOnly) await page.route('**/*.ktx2', (route) => route.fulfill({ status: 404, body: '' }));

let failed = false;
try {
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForFunction(() => globalThis.__mwWorld, null, { timeout: 120000 });
  await page.getByRole('button', { name: 'Play', exact: true }).click({ timeout: 60000 });
  await page.waitForTimeout(12000);
  const maps = await page.evaluate(() => {
    const seen = new Map();
    globalThis.__mwWorld.scene.traverse((o) => {
      const materials = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : [];
      for (const m of materials) {
        for (const key of ['map', 'normalMap', 'roughnessMap']) {
          const t = m[key];
          if (!t || seen.has(t.uuid)) continue;
          seen.set(t.uuid, {
            key,
            compressed: Boolean(t.isCompressedTexture),
            size: t.image ? `${t.image.width}x${t.image.height}` : '?',
            anisotropy: t.anisotropy,
            colorSpace: t.colorSpace,
          });
        }
      }
    });
    return [...seen.values()];
  });
  if (shot) await page.screenshot({ path: shot });
  console.log('fetched:', fetched.length ? `\n  ${[...new Set(fetched)].join('\n  ')}` : 'none');
  console.log('maps in scene:', JSON.stringify(maps, null, 1));
  const compressed = maps.filter((m) => m.compressed).length;
  if (errors.length) throw new Error(`errors:\n${errors.join('\n')}`);
  if (!jpgOnly && compressed === 0) throw new Error('no compressed (KTX2) map in the scene');
  if (jpgOnly && compressed > 0) throw new Error('compressed maps although .ktx2 was blocked');
  console.log(`PASS ${jpgOnly ? 'JPG fallback' : 'KTX2'}: ${maps.length} maps, ${compressed} compressed`);
} catch (e) {
  failed = true;
  console.error(`FAIL ${e.message}`);
} finally {
  await browser.close();
}
process.exit(failed ? 1 : 0);
