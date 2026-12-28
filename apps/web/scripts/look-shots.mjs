#!/usr/bin/env node
/**
 * The same instant and the same place, at several hours of the day: the pictures to put side by side before and after a
 * change of light, air or material (docs/game-dev-terms.md: "show me the same Walk view shot before and after").
 * With `--compare`, each picture is taken twice in one page, the look terms off then on (`__mwLook`, development only); `--time` times them in turns.
 * With `--each`, it is taken with everything, then once without each named term: which one is guilty of what I see?
 *
 * Needs `next dev` (hooks `__mwWorld`, `__mwNav`, `__mwWeather`, `__mwLook`) and the API. About a minute for six pictures:
 *   MW_CHROMIUM=/usr/bin/google-chrome-stable node apps/web/scripts/look-shots.mjs <out-prefix> [--base=http://localhost:3001]
 *     [--template=<store id>] [--quality=high] [--at=0.6] [--hours=day,sunset,night] [--mode=clear] [--poses='[{"x":0,"z":-35,"yaw":0}]']
 *     [--compare[=air,shadow]] [--each=contact,shadow] [--time] [--edges] [--view=walk] [--size=1280x720]
 *     [--probe='<expression read in the page at each pose>']
 */
import { writeFile } from 'node:fs/promises';
import { homedir, tmpdir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const args = process.argv.slice(2);
const prefix = args.find((a) => !a.startsWith('--'));
if (!prefix) {
  console.error('usage: look-shots.mjs <out-prefix> [--hours=day,sunset,night] [--poses=JSON] [--compare]');
  process.exit(2);
}
const opt = (k, d) => args.find((a) => a.startsWith(`--${k}=`))?.slice(k.length + 3) ?? d;
const compare = args.some((a) => a === '--compare' || a.startsWith('--compare='));
const terms = opt('compare', '').split(',').filter(Boolean);
const timed = args.includes('--time');
const probe = opt('probe', '');
const each = opt('each', '').split(',').filter(Boolean);
const [width, height] = opt('size', '1280x720').split('x').map(Number);
const poses = JSON.parse(opt('poses', '[{"yaw":0},{"yaw":2.4}]'));
// One profile kept between runs: its cache of compiled shaders saves most of a minute the second time.
const browser = await chromium.launchPersistentContext(opt('profile', join(tmpdir(), 'mw-look-profile')), {
  locale: 'en-US',
  viewport: { width, height },
  deviceScaleFactor: 1,
  executablePath: process.env.MW_CHROMIUM ?? join(homedir(), '.cache/ms-playwright/chromium-1248/chrome-linux64/chrome'),
  args: [`--use-angle=${process.env.MW_ANGLE ?? 'vulkan'}`, '--enable-features=Vulkan', '--ignore-gpu-blocklist', '--enable-gpu', '--autoplay-policy=no-user-gesture-required'],
});
const page = browser.pages()[0] ?? (await browser.newPage());
const began = Date.now();
const say = (s) => console.log(`${((Date.now() - began) / 1000).toFixed(0)} s: ${s}`);
page.on('pageerror', (e) => console.error('page error:', String(e).slice(0, 300)));
page.on('console', (m) => { if (/THREE|shader|WebGL/i.test(m.text()) && m.type() === 'error') console.error('console:', m.text().slice(0, 900)); });
await page.goto(`${opt('base', 'http://localhost:3001')}/play/demo?template=${opt('template', '00000000-0000-7000-8000-000000000004')}&quality=${opt('quality', 'high')}`, { waitUntil: 'load' });
await page.waitForFunction(() => globalThis.__mwWorld && globalThis.__mwNav && globalThis.__mwWeather, null, { timeout: 60_000 });
await page.waitForTimeout(4000);
await page.evaluate((at) => {
  for (const name of ['Skip', 'Hide this hint']) [...document.querySelectorAll('button')].find((b) => (b.getAttribute('aria-label') ?? b.textContent.trim()) === name)?.click();
  const bar = document.querySelector('input[aria-label="Song position"]');
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(bar, String(Number(bar.max) * at));
  for (const type of ['input', 'change']) bar.dispatchEvent(new Event(type, { bubbles: true }));
}, Number(opt('at', '0.6')));
await page.evaluate(([mode, edges]) => {
  globalThis.__mwNav.setMode(mode);
  if (edges && globalThis.__mwLook) globalThis.__mwLook.edges = 'always';
}, [opt('view', 'walk'), args.includes('--edges')]);
await page.waitForTimeout(Number(opt('load', '9000'))); // landing, models, shaders
say('walking');

/** Draws now, with these terms on or off (null = all as they are), and gives the picture. */
const shoot = (on) => page.evaluate(({ on, terms }) => {
  const { renderer, scene, camera } = globalThis.__mwWorld;
  const look = globalThis.__mwLook;
  if (look && on !== null) for (const k of terms.length ? terms : Object.keys(look).filter((k) => k !== 'edges')) look[k] = on;
  renderer.shadowMap.needsUpdate = true;
  renderer.render(scene, camera);
  renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/jpeg', 0.93);
}, { on, terms });
/** Milliseconds of the graphics card (its own clock: a busy computer does not change it), then of the processor; the middle of 9 pictures. */
const time = (on) => page.evaluate(async ({ on, terms }) => {
  const { renderer, scene, camera } = globalThis.__mwWorld;
  const look = globalThis.__mwLook;
  if (look && on !== null) for (const k of terms.length ? terms : Object.keys(look).filter((k) => k !== 'edges')) look[k] = on;
  const gl = renderer.getContext();
  const timer = gl.getExtension('EXT_disjoint_timer_query_webgl2');
  const middle = (list) => +list.sort((a, b) => a - b)[list.length >> 1].toFixed(1);
  const cpu = [];
  const gpu = [];
  renderer.render(scene, camera);
  for (let i = 0; i < 9; i += 1) {
    const q = timer && gl.createQuery();
    if (q) gl.beginQuery(timer.TIME_ELAPSED_EXT, q);
    const t = performance.now();
    renderer.render(scene, camera);
    cpu.push(performance.now() - t);
    if (!q) continue;
    gl.endQuery(timer.TIME_ELAPSED_EXT);
    while (!gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) await new Promise((ok) => setTimeout(ok, 4));
    gpu.push(gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6);
    gl.deleteQuery(q);
  }
  return `${gpu.length ? middle(gpu) : '?'}+${middle(cpu)}`;
}, { on, terms });
const save = async (name, url) => writeFile(`${prefix}-${name}.jpg`, Buffer.from(url.split(',')[1], 'base64'));

for (const hour of opt('hours', 'day,sunset,night').split(',')) {
  await page.evaluate(([time, mode]) => globalThis.__mwWeather.patch({ time, mode }), [hour, opt('mode', 'clear')]);
  await page.waitForTimeout(2500);
  say(hour);
  for (const [i, pose] of poses.entries()) {
    await page.evaluate((p) => {
      const nav = globalThis.__mwNav;
      nav.walkPoseValue = { ...(nav.walkPose ?? { x: 0, z: -35 }), pitch: 0.12, ...p };
      nav.walkDirty = true;
    }, pose);
    await page.waitForTimeout(1200);
    if (probe) console.log(JSON.stringify(await page.evaluate(probe), null, 1));
    if (each.length) {
      await save(`${hour}-${i}-all`, await shoot(null));
      for (const term of each) {
        await page.evaluate((k) => void (globalThis.__mwLook[k] = false), term);
        await page.waitForTimeout(700);
        await save(`${hour}-${i}-no-${term}`, await shoot(null));
        await page.evaluate((k) => void (globalThis.__mwLook[k] = true), term);
      }
      say(`${hour} ${i}: all, then without ${each.join(', ')}`);
      continue;
    }
    if (!compare) {
      await save(`${hour}-${i}`, await shoot(null));
      say(`${hour} ${i}${timed ? `: ${await time(null)} ms` : ''}`);
      continue;
    }
    for (const [name, on] of [['before', false], ['after', true]]) {
      await shoot(on);
      await page.waitForTimeout(700); // the page itself fits the shadows again
      await save(`${hour}-${i}-${name}`, await shoot(on));
    }
    if (!timed) {
      say(`${hour} ${i}`);
      continue;
    }
    const ms = { before: [], after: [] };
    for (let k = 0; k < 2; k += 1) { ms.before.push(await time(false)); ms.after.push(await time(true)); }
    say(`${hour} ${i}: ms (card+processor) before ${ms.before.join(' ')}, after ${ms.after.join(' ')}`);
  }
}
await browser.close();
