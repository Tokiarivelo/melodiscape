/**
 * An Android phone plugged in by USB: opens one tab of its own in the phone's Chrome, on a page served by this computer, and talks to it. Used by `phone-check.mjs` and `duel-check.mjs`.
 * It starts only when Chrome or the home screen is shown, for somebody may be using the phone (`yes`: its owner agrees). The other tabs are never read nor closed.
 */
import { execFileSync } from 'node:child_process';
import { writeFile } from 'node:fs/promises';

const TOOLS = 9444; // the phone's DevTools on this computer
const MARK = `tab=phone-check-${process.pid}`;
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const adb = (...a) => execFileSync('adb', a, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
export const heat = () => adb('shell', 'dumpsys thermalservice | grep -m1 "Thermal Status"; dumpsys battery | grep temperature').replace(/\s+/g, ' ').trim();

/** The arguments of a script: `--name=value`, `--name`, and the others in order. */
export function options(args = process.argv.slice(2)) {
  return {
    opt: (name, otherwise) => args.find((a) => a.startsWith(`--${name}=`))?.slice(name.length + 3) ?? otherwise,
    has: (name) => args.includes(`--${name}`),
    rest: args.filter((a) => !a.startsWith('--')),
  };
}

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

/** Opens our tab, gives it to `work`, then closes it and takes back what was opened on both sides, whatever happened. Ends the program. */
export async function withPhone({ port, yes }, work) {
  const shown = adb('shell', 'dumpsys window').match(/mCurrentFocus=.*/)?.[0] ?? '';
  if (!yes && !/com\.android\.chrome|launcher/.test(shown)) {
    console.error('Somebody is using the phone. Ask, then run again with --yes.');
    process.exit(4);
  }
  adb('forward', `tcp:${TOOLS}`, 'localabstract:chrome_devtools_remote');
  adb('reverse', `tcp:${port}`, `tcp:${port}`);
  let p = null;
  try {
    adb('shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', `http://localhost:${port}/login?${MARK}`, '-p', 'com.android.chrome', '--es', 'com.android.browser.application_id', 'melodiscape');
    await sleep(5000);
    p = await tab();
    await work(p);
  } catch (e) {
    console.error(String(e.message ?? e));
    process.exitCode = 1;
  } finally {
    await p?.send('Page.close').catch(() => undefined);
    adb('forward', '--remove', `tcp:${TOOLS}`);
    adb('reverse', '--remove', `tcp:${port}`);
  }
  process.exit();
}
