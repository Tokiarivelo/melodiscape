#!/usr/bin/env node
/**
 * A duel on line between this computer and an Android phone plugged in by USB, on a line made worse on purpose (spec 20-chibi-duel, requirement 8.9): the quick channel of both is late and loses packets. Both press keys as
 * somebody in a hurry would; match after match, it counts how often a player saw the fight corrected by more than 3 ticks. The goal: less than once a second at 100 ms there and back and 2 % lost.
 * A production build must be served on this computer (`make phone`), with an API that has two fighters; both devices on the same network, or a relay.
 *   node apps/web/scripts/duel-line-check.mjs [--port=3105] [--seconds=60] [--trip=100] [--lost=2] [--two] [--blind] [--relay] [--yes]
 * The delay is set while they fight, from the trip the game itself measures; only the time after it was reached counts, and a line that was not bad enough proves nothing (exit 1 too). `--trip=250` must not hold: it shows that corrections are seen.
 * `CHROME_PATH`: another browser than Chrome.
 * `--two`: no phone, two pages of this computer; `--blind`: they draw nothing, for a computer without a graphics card, where drawing alone makes the line late. `--relay`: only through a relay, never directly. `--trip=0 --lost=0`: the line as it is. Exit 1 when the goal is not reached, or when the two no longer saw the same fight.
 */
import { chromium } from 'playwright-core';
import { options, sleep, withPhone } from './phone-tab.mjs';

const { opt, has } = options();
const port = opt('port', '3105');
const seconds = Number(opt('seconds', '60'));
const trip = Number(opt('trip', '100'));
const lost = Number(opt('lost', '2'));
const MOST = 1;

/** Before the page's own code: the quick channel waits and loses. The talk is left alone: it is sent again anyway. */
const WORSE = `(() => { ${has('relay') ? `const Plain = RTCPeerConnection; window.RTCPeerConnection = function (o) { return new Plain({ ...o, iceTransportPolicy: 'relay' }); }; window.RTCPeerConnection.prototype = Plain.prototype; window.RTCPeerConnection.generateCertificate = Plain.generateCertificate;` : ''} window.__late = 0; window.__lost = 0; const send = RTCDataChannel.prototype.send;
  RTCDataChannel.prototype.send = function (data) { if (this.label !== 'buttons' || !window.__late) return send.call(this, data);
    if (Math.random() * 100 < window.__lost) return; setTimeout(() => this.readyState === 'open' && send.call(this, data), window.__late + Math.random() * 8 - 4); }; })()`;
/** The whole game but the pictures: every draw call is left out. */
const BLIND = `for (const name of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'drawRangeElements']) WebGL2RenderingContext.prototype[name] = () => {};`;
/** Somebody in a hurry: another key every tenth of a second or so, some held, some only touched. */
const HURRY = `(() => { if (window.__hurry) return; const walk = ['KeyA', 'KeyD', 'KeyW', 'KeyS']; const blow = ['KeyF', 'KeyG', 'KeyH', 'KeyT', 'KeyR', 'KeyV', 'Space']; const key = (type, code) => window.dispatchEvent(new KeyboardEvent(type, { code, bubbles: true }));
  const go = (keys, held, rest) => { const code = keys[Math.floor(Math.random() * keys.length)]; key('keydown', code); setTimeout(() => { key('keyup', code); setTimeout(() => go(keys, held, rest), rest * (0.5 + Math.random())); }, held * (0.5 + Math.random())); };
  window.__hurry = true; go(walk, 260, 90); go(blow, 70, 130); })()`;
const TOLD = `(() => { const stage = document.querySelector('[role=img][data-ready]'); if (!stage) return null; stage.dispatchEvent(new Event('duel:tell')); return stage.dataset.line ? JSON.parse(stage.dataset.line) : null; })()`;
const NAMES = { make: /^(Make a room|Créer une salle|Hamorona efitrano)$/, join: /^(Join the room|Entrer dans la salle|Hiditra ny efitrano)$/, ready: /^(I am ready|Je suis prêt|Vonona aho)$/, again: /^(Rematch|Revanche|Avereno ny ady)$/ };

const until = async (what, look, ms = 30_000) => {
  for (const end = Date.now() + ms; Date.now() < end; await sleep(200)) {
    const found = await look().catch(() => null);
    if (found) return found;
  }
  throw new Error(`${what}: not after ${ms / 1000} s`);
};
/** The same few gestures on a page of this computer and on the phone. */
const here = async (browser) => {
  const page = await (await browser.newContext({ viewport: has('blind') ? { width: 640, height: 360 } : { width: 1280, height: 720 }, locale: 'en-US' })).newPage();
  await page.addInitScript(has('blind') ? `${WORSE};${BLIND}` : WORSE);
  return { name: 'computer', go: (url) => page.goto(url), run: (code) => page.evaluate(code), tap: (name) => page.getByRole('button', { name }).click({ timeout: 25_000 }) };
};
const phone = async (p) => {
  await p.send('Page.addScriptToEvaluateOnNewDocument', { source: WORSE });
  return { name: 'phone', go: (url) => p.send('Page.navigate', { url }), run: p.run, tap: async (name) => { if (!(await p.tap(name, 25_000))) throw new Error(`no button ${name} on the phone`); } };
};

async function check(host, guest) {
  const both = [host, guest];
  const site = `http://localhost:${port}/duel/room`;
  await host.go(site);
  await host.tap(NAMES.make);
  const id = await until('the room', () => host.run(`new URLSearchParams(location.search).get('id')`));
  await guest.go(`${site}?id=${id}`);
  await guest.tap(NAMES.join);
  const seen = await until('a way between them', async () => { const s = await host.run(TOLD); return s?.other === 'here' && s.path && s.trip !== null && s; });
  // No song: two minutes, the same for all runs.
  await host.run(`(() => { const s = document.querySelector('select'); Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set.call(s, 'none'); s.dispatchEvent(new Event('change', { bubbles: true })); })()`);
  await sleep(4000);
  console.log(`they met: ${seen.path}; wanted: ${trip ? `${trip} ms there and back, ${lost} % lost` : 'the line as it is'}`);
  let late = trip ? Math.max(1, trip / 2 - 5) : 0;
  const worsen = () => Promise.all(both.map((one) => one.run(`window.__late = ${late}; window.__lost = ${lost}`)));
  await worsen();
  const sums = both.map(() => ({ ticks: 0, seen: 0, waits: 0 }));
  const trips = [];
  let settled = !trip;
  let hurt = 0;
  let most = 0;
  let left = seconds;
  for (let match = 1; left > 0; match++) {
    for (const one of both) await one.tap(match === 1 ? NAMES.ready : NAMES.again);
    await until('the match', async () => (await Promise.all(both.map((one) => one.run(TOLD)))).every((s) => s?.playing && s.start.n === match && s.totals?.ticks > 5));
    for (const one of both) await one.run(HURRY);
    let last = null;
    let from = settled ? both.map(() => ({ ticks: 0, seen: 0, waits: 0 })) : null;
    for (let waited = 0; ; ) {
      await sleep(1000);
      if (from) left--;
      else if (++waited > 25) throw new Error(`the line never came to ${trip} ms`);
      const now = await Promise.all(both.map((one) => one.run(TOLD)));
      if (now.some((s) => s.verdict)) throw new Error(`the match stopped: ${now.map((s) => s.verdict)}`);
      last = now;
      if (trip) {
        late = Math.max(1, late + (trip - now[0].trip) / 4);
        await worsen();
      }
      if (!from && Math.abs(now[0].trip - trip) <= 0.08 * trip) {
        settled = true;
        from = now.map((s) => s.totals);
      } else if (from) {
        trips.push(now[0].trip);
        most = Math.max(most, ...now.map((s) => s.back ?? 0));
      }
      if (now.every((s) => !s.playing) || left <= -30 || (left <= 0 && now.every((s) => s.playing))) break;
    }
    last.forEach(({ totals }, i) => { for (const k of ['ticks', 'seen', 'waits']) sums[i][k] += totals[k] - (from?.[i][k] ?? totals[k]); });
    hurt += (await host.run(`[...document.querySelectorAll('[data-testid=duel-hud] [role=meter].h-3')].map((m) => 100 - Number(m.getAttribute('aria-valuenow')))`)).reduce((a, b) => a + b, 0);
    if (left > 0) await sleep(3500);
  }
  const middle = [...trips].sort((a, b) => a - b)[Math.floor(trips.length / 2)];
  console.log(`there and back during the fight: ${middle} ms in the middle, ${Math.max(...trips)} ms at most; most ticks taken back at once: ${most}; health lost by both: ${hurt}`);
  const rates = sums.map(({ ticks, seen: n, waits }, i) => {
    const played = ticks / 60;
    console.log(`${both[i].name.padEnd(8)} ${played.toFixed(0)} s played, ${n} corrections of more than 3 ticks: ${(n / played).toFixed(2)} a second; waited ${((100 * waits) / (ticks + waits)).toFixed(1)} % of the time`);
    return n / played;
  });
  const bad = middle >= 0.9 * trip && hurt > 0;
  const holds = bad && Math.max(...rates) < MOST;
  console.log(!bad ? 'PROVES NOTHING: the line was too good, or nobody was hit' : holds ? 'HOLDS' : 'DOES NOT HOLD');
  if (!holds) process.exitCode = 1;
}

const browser = await chromium.launch({ ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { channel: 'chrome' }), args: [...(has('blind') ? [] : ['--use-angle=vulkan', '--enable-features=Vulkan']), '--ignore-gpu-blocklist'] });
if (has('two')) await check(await here(browser), await here(browser)).finally(() => browser.close());
else await withPhone({ port, yes: has('yes') }, async (p) => check(await here(browser), await phone(p)).finally(() => browser.close()));
