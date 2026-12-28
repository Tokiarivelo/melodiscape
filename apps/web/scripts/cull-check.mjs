#!/usr/bin/env node
/**
 * Is a picture the same when the instances out of sight are not drawn (`xr/shapes/lod-twins.ts` `cullTwins`)? In the Walk
 * view, for several directions, the same instant is drawn with and without culling and the two pictures are compared byte
 * by byte; then both are timed (the read back waits for the graphics card). Exits 1 when a pixel differs.
 *
 * Needs `next dev` (hooks `__mwWorld`, `__mwNav`, `__mwTwins`) and the API. About a minute:
 *   MW_CHROMIUM=/usr/bin/google-chrome-stable node apps/web/scripts/cull-check.mjs [baseUrl] [--template=<store id>]
 *     [--quality=high] [--at=0.6] [--yaws=0,1.6,3.1,4.7] [--shot=file.png]
 */
import { writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const args = process.argv.slice(2);
const base = args.find((a) => !a.startsWith('--')) ?? 'http://localhost:3001';
const opt = (k, d) => args.find((a) => a.startsWith(`--${k}=`))?.slice(k.length + 3) ?? d;
const template = opt('template', '00000000-0000-7000-8000-000000000004'); // Living City
const yaws = opt('yaws', '0,1.6,3.1,4.7').split(',').map(Number);
const browser = await chromium.launch({
  executablePath: process.env.MW_CHROMIUM ?? join(homedir(), '.cache/ms-playwright/chromium-1248/chrome-linux64/chrome'),
  args: [`--use-angle=${process.env.MW_ANGLE ?? 'vulkan'}`, '--enable-features=Vulkan', '--ignore-gpu-blocklist', '--enable-gpu', '--autoplay-policy=no-user-gesture-required'],
});
const page = await (await browser.newContext({ locale: 'en-US', viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 })).newPage();
page.on('pageerror', (e) => console.error('page error:', String(e).slice(0, 300)));
await page.goto(`${base}/play/demo?template=${template}&quality=${opt('quality', 'high')}`, { waitUntil: 'load' });
await page.waitForFunction(() => globalThis.__mwWorld && globalThis.__mwNav && globalThis.__mwTwins, null, { timeout: 60_000 });
await page.waitForTimeout(4000);
// Through the page itself: a heavy town leaves no quiet picture for a click of the mouse to wait for.
await page.evaluate((at) => {
  for (const name of ['Skip', 'Hide this hint']) [...document.querySelectorAll('button')].find((b) => (b.getAttribute('aria-label') ?? b.textContent.trim()) === name)?.click();
  const bar = document.querySelector('input[aria-label="Song position"]');
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(bar, String(Number(bar.max) * at));
  for (const type of ['input', 'change']) bar.dispatchEvent(new Event(type, { bubbles: true }));
}, Number(opt('at', '0.6')));
await page.evaluate(() => globalThis.__mwNav.setMode('walk'));
await page.waitForTimeout(9000); // landing, models, shaders

let wrong = 0;
for (const yaw of yaws) {
  await page.evaluate((y) => {
    const nav = globalThis.__mwNav;
    nav.walkPoseValue = { ...(nav.walkPose ?? { x: 0, z: -35 }), yaw: y, pitch: 0.1 };
    nav.walkDirty = true;
  }, yaw);
  await page.waitForTimeout(1500);
  const r = await page.evaluate(() => {
    const { renderer, scene, camera } = globalThis.__mwWorld;
    const twins = globalThis.__mwTwins;
    const gl = renderer.getContext();
    const w = gl.drawingBufferWidth;
    const h = gl.drawingBufferHeight;
    const picture = (on, shadows) => {
      twins.on = on;
      if (shadows) renderer.shadowMap.needsUpdate = true;
      renderer.render(scene, camera);
      const pixels = new Uint8Array(w * h * 4);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
      return pixels;
    };
    const differ = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2]) n += 1; return n; };
    const time = (on) => { const t = performance.now(); for (let i = 0; i < 8; i += 1) picture(on, false); return +((performance.now() - t) / 8).toFixed(1); };
    const triangles = (on) => { renderer.info.autoReset = false; renderer.info.reset(); picture(on, false); const n = renderer.info.render.triangles; renderer.info.autoReset = true; return n; };
    picture(false, true);
    const every = picture(false, true);
    const again = picture(false, true);
    const culled = picture(true, true);
    const lit = every.reduce((n, v) => n + (v > 8 ? 1 : 0), 0) / every.length;
    const out = { noise: differ(every, again), differ: differ(every, culled), lit: +lit.toFixed(2), trianglesAll: triangles(false), trianglesSeen: triangles(true), msAll: time(false), msSeen: time(true) };
    twins.on = true;
    return out;
  });
  wrong += r.differ > r.noise ? 1 : 0;
  console.log(`yaw ${yaw}: ${JSON.stringify(r)}`);
}
if (opt('shot', '')) {
  const data = await page.evaluate(() => { const { renderer, scene, camera } = globalThis.__mwWorld; renderer.render(scene, camera); return renderer.domElement.toDataURL('image/png'); });
  await writeFile(opt('shot', ''), Buffer.from(data.split(',')[1], 'base64'));
}
console.log(await page.evaluate(() => { const gl = globalThis.__mwWorld.renderer.getContext(); return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL); }));
await browser.close();
process.exit(wrong ? 1 : 0);
