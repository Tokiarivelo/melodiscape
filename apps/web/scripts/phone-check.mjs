#!/usr/bin/env node
/**
 * docs/phone-test.md on an Android phone plugged in by USB, in one command: opens each world in a tab of its own in the phone's Chrome, plays, pauses, seeks, runs the page's own
 * smoothness test and prints its report. A production build must be served on this computer (`make phone`, or `next build` and `next start -p 3105`).
 *   node apps/web/scripts/phone-check.mjs [out-folder] [--port=3105] [--worlds=city,rustic] [--yes]
 * It starts only when Chrome or the home screen is shown, for somebody may be using the phone (`--yes`: its owner agrees). The other tabs are never read nor closed.
 * Look at the thermal status it prints: from 3 on the phone slows itself down, and its figures are only good for a comparison at the same heat.
 */
import { execFileSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { writeFile } from 'node:fs/promises';

const args = process.argv.slice(2);
const opt = (name, otherwise) => args.find((a) => a.startsWith(`--${name}=`))?.slice(name.length + 3) ?? otherwise;
const out = args.find((a) => !a.startsWith('--')) ?? 'phone-check';
const PORT = opt('port', '3105');
const WORLDS = { city: '/play/demo', rustic: '/play/demo?template=00000000-0000-7000-8000-000000000008' };
const TOOLS = 9444; // the phone's DevTools on this computer
const MARK = `tab=phone-check-${process.pid}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const adb = (...a) => execFileSync('adb', a, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
const heat = () => adb('shell', 'dumpsys thermalservice | grep -m1 "Thermal Status"; dumpsys battery | grep temperature').replace(/\s+/g, ' ').trim();

/** Talks to the one tab that carries our mark. */
async function tab() {
  const list = await (await fetch(`http://localhost:${TOOLS}/json`)).json();
  const mine = list.find((t) => t.type === 'page' && t.url.includes(MARK));
  if (!mine) throw new Error('the tab did not open: is Chrome allowed to be debugged over USB?');
  const ws = new WebSocket(`ws://localhost:${TOOLS}/devtools/page/${mine.id}`);
  await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = () => no(new Error('no answer from the tab')); });
  let n = 0;
  const waiting = new Map();
  const errors = [];
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.method === 'Runtime.exceptionThrown') errors.push((m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text).slice(0, 200));
    const w = waiting.get(m.id);
    waiting.delete(m.id);
    if (w && m.error) w.no(new Error(m.error.message));
    else if (w) w.ok(m.result);
  };
  const send = (method, params = {}) => new Promise((ok, no) => {
    waiting.set(++n, { ok, no });
    ws.send(JSON.stringify({ id: n, method, params }));
    const id = n;
    setTimeout(() => waiting.delete(id) && no(new Error(`${method}: no answer`)), 60_000).unref();
  });
  const run = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result.value;
  };
  const touch = async ([x, y]) => {
    await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
    await sleep(70);
    await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  };
  /** Presses the button of that name (French or English) with a finger. */
  const tap = async (name, ms = 8000) => {
    for (const end = Date.now() + ms; Date.now() < end; await sleep(300)) {
      const at = await run(`(()=>{const b=[...document.querySelectorAll('button,[role=button]')].filter((b)=>b.getClientRects().length&&!b.disabled).find((b)=>${name}.test((b.getAttribute('aria-label')||b.textContent||'').trim())); if(!b) return null; b.scrollIntoView({block:'nearest'}); const r=b.getBoundingClientRect(); return [r.x+r.width/2,r.y+r.height/2]})()`).catch(() => null);
      if (at) return touch(at).then(() => true);
    }
    return false;
  };
  const bar = `[...document.querySelectorAll('input[type=range]')].find((x)=>/position/i.test(x.getAttribute('aria-label')||''))`;
  for (const d of ['Page', 'Runtime']) await send(`${d}.enable`);
  return { send, run, tap, touch, errors, song: () => run(`Number(${bar}?.value)`), bar, shot: async (file) => writeFile(file, Buffer.from((await send('Page.captureScreenshot', { format: 'jpeg', quality: 80 })).data, 'base64')) };
}

async function check(p, name) {
  await p.send('Page.navigate', { url: `http://localhost:${PORT}${WORLDS[name]}` });
  await sleep(1500);
  await p.tap(/^(Passer|Skip)$/, 6000);
  await sleep(9000); // the models of the first view
  await p.shot(`${out}/${name}-arrival.jpg`);
  if (!(await p.tap(/^(Lecture|Play)$/, 60_000))) throw new Error('no Play button');
  await sleep(2500);
  const a = await p.song();
  await p.tap(/^Pause$/);
  await sleep(600);
  const held = await p.song();
  await sleep(1200);
  const facts = { plays: a > 0, pauses: (await p.song()) === held };
  const [x, y, max] = await p.run(`(()=>{const e=${p.bar}; const b=e.getBoundingClientRect(); return [b.x+b.width/2,b.y+b.height/2,Number(e.max)]})()`);
  await p.touch([x, y]);
  await sleep(900);
  facts.seeks = Math.abs((await p.song()) - max / 2) < 1;
  await p.tap(/^(Lecture|Play)$/);
  await sleep(1500);
  await p.shot(`${out}/${name}.jpg`);
  await p.run(`navigator.clipboard && (navigator.clipboard.writeText = (t) => { window.__report = t; return Promise.resolve(); }); 1`); // read here: the clipboard of the phone is left alone
  await p.tap(/^(Vue et réglages|View and settings)$/);
  await p.tap(/Tester la fluidité|Test the smoothness/);
  if (!(await p.tap(/Copier le résultat|Copy the result/, 60_000))) throw new Error('the smoothness test did not end');
  await sleep(400);
  console.log(`\n${name}: ${JSON.stringify(facts)}${p.errors.length ? ` errors ${JSON.stringify(p.errors)}` : ''}\n${await p.run('window.__report')}`);
}

const shown = adb('shell', 'dumpsys window').match(/mCurrentFocus=.*/)?.[0] ?? '';
if (!args.includes('--yes') && !/com\.android\.chrome|launcher/.test(shown)) {
  console.error('Somebody is using the phone. Ask, then run again with --yes.');
  process.exit(4);
}
mkdirSync(out, { recursive: true });
adb('forward', `tcp:${TOOLS}`, 'localabstract:chrome_devtools_remote');
adb('reverse', `tcp:${PORT}`, `tcp:${PORT}`);
let p = null;
try {
  adb('shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', `http://localhost:${PORT}/login?${MARK}`, '-p', 'com.android.chrome', '--es', 'com.android.browser.application_id', 'melodiscape');
  await sleep(5000);
  console.log('before:', heat());
  p = await tab();
  for (const name of opt('worlds', 'city,rustic').split(',')) await check(p, name);
  console.log('\nafter:', heat());
} catch (e) {
  console.error(String(e.message ?? e));
  process.exitCode = 1;
} finally {
  await p?.send('Page.close').catch(() => undefined);
  adb('forward', '--remove', `tcp:${TOOLS}`);
  adb('reverse', '--remove', `tcp:${PORT}`);
}
process.exit();
