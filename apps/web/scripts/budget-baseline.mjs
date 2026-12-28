#!/usr/bin/env node
/**
 * Headset budget baseline (16-pico-port task 2.1): for the default world and Living City at `?quality=low`, prints draw
 * calls, triangles drawn, geometries, textures and JS heap after the world is built, in the Explore Overview and in one
 * Walk pose, next to the PICO targets (plan § 6, O1). No rendering change: it only reads `renderer.info`.
 *
 * Needs a running `next dev` (the `__mwWorld` / `__mwNav` hooks exist only in development) and the API (Living City is
 * a store template):
 *   make pico-budget [BUDGET_URL=http://localhost:3001]
 *   MW_ANGLE=vulkan node apps/web/scripts/budget-baseline.mjs [baseUrl] [--out=docs/screenshots/budget]
 *     [--worlds=default,living-city] [--at=0.6] [--quality=low] [--top=15]
 *
 * Viewport 1280x720 at DPR 1 (a planar PICO window of that size). Writes `budget-<world>-<view>.png` and
 * `budget-baseline.json` under `--out`, and a Markdown table on stdout (paste it into the spec's design.md).
 */
import { mkdir, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const args = process.argv.slice(2);
const base = args.find((a) => !a.startsWith('--')) ?? 'http://localhost:3001';
const opt = (k, d) => args.find((a) => a.startsWith(`--${k}=`))?.slice(k.length + 3) ?? d;
const out = opt('out', 'docs/screenshots/budget');
const at = Number(opt('at', '0.6'));
const quality = opt('quality', 'low');
const topN = Number(opt('top', '15'));
const WORLDS = {
  default: '/play/demo',
  'living-city': '/play/demo?template=00000000-0000-7000-8000-000000000004',
};
const worlds = opt('worlds', Object.keys(WORLDS).join(',')).split(',');
const TARGET = { drawCalls: 100, triangles: 500_000 };
const executablePath =
  process.env.MW_CHROMIUM ?? join(homedir(), '.cache/ms-playwright/chromium-1248/chrome-linux64/chrome');
const angle = process.env.MW_ANGLE ?? 'vulkan';

const browser = await chromium.launch({
  executablePath,
  args: [
    `--use-angle=${angle}`,
    '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist',
    '--enable-gpu',
    '--enable-precise-memory-info',
    '--autoplay-policy=no-user-gesture-required',
  ],
});
await mkdir(out, { recursive: true });
const rows = [];

/** Renderer counters of the next rendered frames (median over a few, so one odd frame does not count). */
const measure = (page) =>
  page.evaluate(
    () =>
      new Promise((done) => {
        const r = globalThis.__mwWorld.renderer;
        const samples = [];
        let t0 = 0;
        const tick = (t) => {
          if (!t0) t0 = t;
          samples.push({ calls: r.info.render.calls, triangles: r.info.render.triangles });
          if (samples.length < 30) return requestAnimationFrame(tick);
          const mid = (k) => samples.map((s) => s[k]).sort((a, b) => a - b)[samples.length >> 1];
          done({
            drawCalls: mid('calls'),
            triangles: mid('triangles'),
            geometries: r.info.memory.geometries,
            textures: r.info.memory.textures,
            programs: r.info.programs?.length ?? null,
            heapMB: performance.memory ? +(performance.memory.usedJSHeapSize / 2 ** 20).toFixed(1) : null,
            fps: +((samples.length - 1) / ((t - t0) / 1000)).toFixed(1),
            pixelRatio: r.getPixelRatio(),
          });
        };
        requestAnimationFrame(tick);
      }),
  );

for (const world of worlds) {
  if (!(world in WORLDS)) throw new Error(`unknown world ${world}`);
  const ctx = await browser.newContext({ locale: 'en-US', viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)));
  const url = base + WORLDS[world] + (WORLDS[world].includes('?') ? '&' : '?') + `quality=${quality}`;
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForFunction(() => globalThis.__mwWorld && globalThis.__mwNav, null, { timeout: 120_000 });
  await page.waitForTimeout(6000);
  for (const n of ['Skip', 'Hide this hint']) await page.getByRole('button', { name: n }).dispatchEvent('click', {}, { timeout: 1500 }).catch(() => {});
  await page.getByRole('button', { name: 'Explore' }).dispatchEvent('click', {}, { timeout: 3000 }).catch(() => errors.push('no Explore button'));
  // Seek to where the world is built (worldStateAt is pure: a seek shows the same world as playing there).
  const seek = await page.getByRole('slider', { name: 'Song position' }).first().boundingBox({ timeout: 3000 }).catch(() => null);
  if (seek) await page.mouse.click(seek.x + seek.width * at, seek.y + seek.height / 2);
  else errors.push('no seek slider');
  await page.getByRole('button', { name: 'View and settings' }).dispatchEvent('click', {}, { timeout: 3000 }).catch(() => errors.push('no view panel')); // the views are in this panel
  await page.getByRole('button', { name: 'Overview', exact: true }).dispatchEvent('click', {}, { timeout: 3000 }).catch(() => errors.push('no Overview view'));
  await page.keyboard.press('Escape'); // the panel must not be in the picture
  await page.waitForTimeout(8000); // camera glide, model loads, shader compiles

  const views = {};
  views.overview = await measure(page);
  // Where the triangles come from: visible meshes by triangles × instances (instanced meshes are not frustum-culled).
  const top = await page.evaluate((topN) => {
    const by = new Map();
    globalThis.__mwWorld.scene.traverseVisible((o) => {
      if (!o.isMesh || !o.geometry) return;
      const g = o.geometry;
      const tris = (g.index ? g.index.count : (g.attributes.position?.count ?? 0)) / 3;
      const n = o.isInstancedMesh ? o.count : 1;
      const key = (o.name || o.parent?.name || '(unnamed)').replace(/:\d+$/, '');
      const e = by.get(key) ?? { name: key, triangles: 0, meshes: 0, instances: 0, twoPass: 0 };
      // A transparent double-sided material is drawn twice (back faces, then front faces).
      for (const m of Array.isArray(o.material) ? o.material : [o.material]) if (m.transparent && m.side === 2 && !m.forceSinglePass) e.twoPass += 1;
      e.triangles += tris * n;
      e.meshes += 1;
      e.instances += n;
      by.set(key, e);
    });
    return [...by.values()].sort((a, b) => b.triangles - a.triangles).slice(0, topN);
  }, topN);
  await page.screenshot({ path: join(out, `budget-${world}-overview.png`) });
  // Walk view at the walker's start pose (the anchor side of the plate), looking along the world.
  await page.evaluate(() => globalThis.__mwNav.setMode('walk'));
  await page.waitForTimeout(6000); // landing animation
  views.walk = await measure(page);
  await page.screenshot({ path: join(out, `budget-${world}-walk.png`) });
  const gpu = await page.evaluate(() => {
    const gl = globalThis.__mwWorld.renderer.getContext();
    const d = gl.getExtension('WEBGL_debug_renderer_info');
    return d ? gl.getParameter(d.UNMASKED_RENDERER_WEBGL) : 'masked';
  });
  for (const [view, m] of Object.entries(views)) rows.push({ world, view, ...m, gpu, errors, ...(view === 'overview' ? { top } : {}) });
  console.error(world, JSON.stringify(views), errors.length ? errors : '');
  console.error(`  top meshes: ${top.slice(0, 8).map((t) => `${t.name} ${Math.round(t.triangles / 1e3)}k×${t.instances}`).join(', ')}`);
  await ctx.close();
}
await browser.close();

const fmt = (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(2)} M` : n >= 1e3 ? `${Math.round(n / 1e3)} k` : String(n));
const ok = (v, max) => (v < max ? '✓' : '✗');
console.log(`| World (\`?quality=${quality}\`) | View | Draw calls (< ${TARGET.drawCalls}) | Triangles (< 500 k) | Geometries | Textures | JS heap MB | fps (laptop) |`);
console.log('|---|---|---|---|---|---|---|---|');
for (const r of rows)
  console.log(
    `| ${r.world} | ${r.view} | ${r.drawCalls} ${ok(r.drawCalls, TARGET.drawCalls)} | ${fmt(r.triangles)} ${ok(r.triangles, TARGET.triangles)} | ${r.geometries} | ${r.textures} | ${r.heapMB ?? '?'} | ${r.fps} |`,
  );
console.log(`\nGPU: ${rows[0]?.gpu ?? '?'} · ANGLE ${angle} · 1280x720 DPR ${rows[0]?.pixelRatio ?? '?'}`);
await writeFile(join(out, 'budget-baseline.json'), JSON.stringify({ base, quality, angle, rows }, null, 2) + '\n');
