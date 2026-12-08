#!/usr/bin/env node
/**
 * IWER check of the shared player (U3 `PlayerProvider`: the song keeps playing across routes, the world is created on
 * the play page and disposed on leave). Covers skill `xr-verify` steps 3 and 6 for it, which `xr-check.mjs` (one page
 * visit) does not:
 *   1. leave the play page for the library and come back 5 times while the song plays: one canvas, the song keeps its
 *      time (no restart), the mini player runs in between, geometries / textures stable, no WebGL context warning;
 *   2. same run, same time: the world after a return is the one that was left (seed kept, no duplicate or missing);
 *   3. VR on the returned world: X pauses and A resumes the shared player, leaving VR keeps its state.
 *
 *   pnpm -C apps/web exec next dev -p 3001   (or any running dev server)
 *   MW_ANGLE=vulkan node apps/web/scripts/xr-shared-player-check.mjs [baseUrl]
 */
import { homedir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const base = process.argv.slice(2).find((a) => !a.startsWith('--')) ?? 'http://localhost:3001';
const angle = process.env.MW_ANGLE ?? 'swiftshader';
const executablePath =
  process.env.MW_CHROMIUM ?? join(homedir(), '.cache/ms-playwright/chromium-1248/chrome-linux64/chrome');
const VISITS = 5;

function check(name, ok, detail = '') {
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ` — ${detail}` : ''}`);
  if (!ok) throw new Error(`check failed: ${name}`);
}

const browser = await chromium.launch({
  executablePath,
  args: [`--use-angle=${angle}`, '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'],
});
const page = await browser.newPage({ locale: 'en-US', viewport: { width: 1280, height: 720 } });
const errors = [];
const glWarnings = [];
page.on('pageerror', (e) => errors.push(String(e)));
page.on('console', (m) => {
  const text = m.text();
  if (/WebGL|context lost|too many active/i.test(text)) glWarnings.push(`${m.type()}: ${text.slice(0, 200)}`);
  if (m.type() === 'error' && !text.startsWith('Failed to load resource')) errors.push(text);
});

/** Waits for a play-page world that is not one of the worlds already seen, and for a few of its frames. */
async function freshWorld() {
  await page.waitForFunction(() => globalThis.__mwWorld && !globalThis.__mwWorld.__seen, null, { timeout: 120000 });
  await page.evaluate(async () => {
    const world = globalThis.__mwWorld;
    world.__seen = true;
    const start = world.renderer.info.render.frame;
    const t0 = performance.now();
    while (world.renderer.info.render.frame < start + 10 && performance.now() - t0 < 20000) {
      await new Promise((r) => requestAnimationFrame(r));
    }
  });
}
/** Cinema mode fades the play-page controls while the song plays untouched: a mouse move brings them back. */
let wakeX = 600;
async function wake() {
  wakeX = wakeX === 600 ? 640 : 600;
  await page.mouse.move(wakeX, 300);
  await page.waitForTimeout(600);
}
const songTime = async () => Number(await page.getByRole('slider', { name: 'Song position' }).inputValue());
const playLabel = () =>
  page.locator('button[aria-label="Play"], button[aria-label="Pause"]').first().getAttribute('aria-label');
const memory = () =>
  page.evaluate(() => {
    const m = globalThis.__mwWorld.renderer.info.memory;
    return { geometries: m.geometries, textures: m.textures };
  });
const canvases = () => page.locator('canvas').count();
/**
 * What the world shows: visible instances and meshes under the music world, and a sum over the instance matrices
 * (instances not landed yet are hidden by a zero scale, so the matrices carry what is on screen).
 */
const signature = () =>
  page.evaluate(() => {
    const root = globalThis.__mwWorld.scene.getObjectByName('music-world');
    let instances = 0;
    let meshes = 0;
    let matrices = 0;
    const byMesh = {};
    root.traverseVisible((o) => {
      if (o.isInstancedMesh) {
        instances += o.count;
        const a = o.instanceMatrix.array;
        let sum = 0;
        for (let i = 0; i < o.count * 16; i++) sum += Math.abs(a[i]);
        matrices += sum;
        const key = o.name || o.parent?.name || 'unnamed';
        byMesh[key] = Math.round(((byMesh[key] ?? 0) + sum) * 100) / 100;
      } else if (o.isMesh) meshes += 1;
    });
    return { instances, meshes, matrices: Math.round(matrices), byMesh };
  });
const meshDiff = (a, b) =>
  Object.keys({ ...a.byMesh, ...b.byMesh })
    .filter((k) => Math.abs((a.byMesh[k] ?? 0) - (b.byMesh[k] ?? 0)) > 0.01)
    .map((k) => `${k}: ${a.byMesh[k]} vs ${b.byMesh[k]}`)
    .join('; ');
const same = (a, b) => a.instances === b.instances && a.meshes === b.meshes && meshDiff(a, b) === '';
const frames = (n) =>
  page.evaluate(async (count) => {
    const world = globalThis.__mwWorld;
    const start = world.renderer.info.render.frame;
    while (world.renderer.info.render.frame < start + count) await new Promise((r) => setTimeout(r, 16));
  }, n);

/**
 * Seeks with the timeline and waits until it shows that time. Playwright's `fill` on this React range input is sometimes
 * dropped once after playback (mouse and keyboard seeks are not: checked by hand), so it is retried.
 */
async function seekTo(value) {
  const slider = page.getByRole('slider', { name: 'Song position' });
  for (let attempt = 0; attempt < 3; attempt++) {
    await slider.fill(value);
    await frames(5);
    if (Number(await slider.inputValue()) === Number(value)) break;
  }
  check(`seek: the timeline reads ${value} s`, Number(await slider.inputValue()) === Number(value));
  await frames(20);
}

let failed = false;
try {
  await page.goto(`${base}/play/demo`, { waitUntil: 'domcontentloaded' });
  await page.getByRole('button', { name: 'Play', exact: true }).waitFor({ timeout: 120000 });
  await freshWorld();
  await page.getByRole('button', { name: 'Play', exact: true }).click();
  await page.waitForTimeout(3000);
  check('demo: the shared player starts the song', (await playLabel()) === 'Pause', `t = ${(await songTime()).toFixed(2)} s`);

  // 1. Leave and come back while playing.
  const mems = [];
  for (let visit = 1; visit <= VISITS; visit++) {
    const before = await songTime();
    await wake();
    await page.getByRole('link', { name: 'Back to the library' }).click();
    await page.waitForURL((u) => u.pathname === '/', { timeout: 30000 });
    const mini = page.getByRole('region', { name: 'Now playing' });
    await mini.waitFor({ timeout: 15000 });
    await page.waitForTimeout(1500);
    check(`visit ${visit}: library shows no world canvas and the mini player`, (await canvases()) === 0);
    await mini.getByRole('link', { name: /^Open the world of/ }).click();
    await page.waitForURL((u) => u.pathname === '/play/demo', { timeout: 30000 });
    await freshWorld();
    const after = await songTime();
    check(
      `visit ${visit}: back on the play page, one canvas, the song went on (no restart)`,
      (await canvases()) === 1 && after > before + 1 && (await playLabel()) === 'Pause',
      `${before.toFixed(2)} → ${after.toFixed(2)} s`,
    );
    mems.push(await memory());
  }
  const [first] = mems;
  const last = mems[mems.length - 1];
  check(
    `dispose: geometries and textures stable over ${VISITS} returns`,
    Math.abs(last.geometries - first.geometries) <= 2 && last.textures === first.textures,
    `${JSON.stringify(first)} → ${JSON.stringify(last)}`,
  );
  check('dispose: no WebGL context warning', glWarnings.length === 0, glWarnings.join(' | '));

  // 2. Same run, same time: the world after a return is the one that was left (the run's seed does not change because
  // the play page was mounted again; `usePlaySeed`). Paused, so both sides read the same clock.
  await wake();
  await page.locator('button[aria-label="Pause"]').first().click();
  await frames(10);
  // A round time, so the timeline shows exactly that instant (spikes and the staff pulse change within 10 ms).
  const at = `${Math.floor(await songTime()) - 1}.00`;
  await seekTo(at);
  const left = await signature();
  await wake();
  await page.getByRole('link', { name: 'Back to the library' }).click();
  await page.waitForURL((u) => u.pathname === '/', { timeout: 30000 });
  await page.getByRole('region', { name: 'Now playing' }).getByRole('link', { name: /^Open the world of/ }).click();
  await page.waitForURL((u) => u.pathname === '/play/demo', { timeout: 30000 });
  await freshWorld();
  await frames(20);
  check('sync: a paused song is still paused at the same time after a return', (await playLabel()) === 'Play' && (await songTime()) === Number(at), `t = ${await songTime()} s`);
  const returned = await signature();
  check(
    'sync: the returned world is the one that was left (same run, same time)',
    same(left, returned),
    `t = ${at} s, ${returned.instances} instances; ${meshDiff(left, returned) || 'identical'}`,
  );
  // Control: the signature has to change with the song time, or the comparison above would prove nothing.
  await seekTo('2.00');
  const early = await signature();
  check('sync: the world signature follows the song time (control)', !same(early, returned), `t = 2.00 s, ${early.instances} instances`);
  await seekTo(at);

  // 3. VR on the returned world drives the shared player.
  await wake();
  await page.getByRole('button', { name: 'Enter VR' }).click();
  await page.getByRole('button', { name: 'Exit VR' }).waitFor({ timeout: 30000 });
  await frames(20);
  const press = async (hand, id) => {
    await page.evaluate(([h, b]) => globalThis.__mwXRDevice.controllers[h].updateButtonValue(b, 1), [hand, id]);
    await frames(4);
    await page.evaluate(([h, b]) => globalThis.__mwXRDevice.controllers[h].updateButtonValue(b, 0), [hand, id]);
    await frames(4);
  };
  await press('right', 'a-button');
  await frames(60);
  check('vr: A resumes the shared player', (await playLabel()) === 'Pause', `t = ${(await songTime()).toFixed(2)} s`);
  await press('left', 'x-button');
  const paused = await songTime();
  await frames(30);
  check('vr: X pauses it, time frozen', (await playLabel()) === 'Play' && (await songTime()) === paused);
  // The IWER overlay covers the page in a session: click through the DOM, as xr-check.mjs does.
  await page.getByRole('button', { name: 'Exit VR' }).evaluate((button) => button.click());
  await page.getByRole('button', { name: 'Enter VR' }).waitFor({ timeout: 30000 });
  check('vr: leaving VR keeps the paused song', (await playLabel()) === 'Play' && (await songTime()) === paused);

  check('console: no page errors', errors.length === 0, errors.slice(0, 5).join(' | '));
} catch (e) {
  failed = true;
  console.error(String(e.message ?? e));
} finally {
  await browser.close();
}
process.exit(failed ? 1 : 0);
