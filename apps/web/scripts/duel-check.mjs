#!/usr/bin/env node
/**
 * The pace of a duel on an Android phone plugged in by USB, in one command (spec 20-chibi-duel, requirement 3): opens `/duel` in a tab of its own, lets two computers fight one match after the other, counts every picture,
 * and prints the heat before, during and after. The goal: 60 pictures a second for three minutes, no more than one in a hundred later than 25 ms, on a phone that starts cold.
 * A production build must be served on this computer (`make phone`, or `next build` with WEB_PROXY_API=1 and `next start -p 3105`).
 *   node apps/web/scripts/duel-check.mjs [picture.jpg] [--port=3105] [--seconds=180] [--grade=weak|fair|strong] [--upright] [--show] [--yes]
 * The page lies on its side, as a duel is played; `--upright`: as the phone is held. `--show`: the demonstration of all their moves in place of matches. Exit 1 when the goal is not reached, or the phone was not cold: such a figure is only good for a comparison.
 */
import { heat, options, sleep, withPhone } from './phone-tab.mjs';
import { LATE_MS, pace } from '../src/lib/pace.ts';

const { opt, has, rest } = options();
const port = opt('port', '3105');
const seconds = Number(opt('seconds', '180'));
const grade = opt('grade', '');
/** Warmer than this, or already slowed down by its own guard, a phone says nothing of what it can do. */
const COLD = 360;

const cold = (told) => Number(/Status: (\d+)/.exec(told)?.[1] ?? 0) === 0 && Number(/temperature: (\d+)/.exec(told)?.[1] ?? 0) <= COLD;
const COUNT = `(() => { const gaps = []; let last = 0; window.__gaps = gaps; const next = (t) => { if (last) gaps.push(t - last); last = t; requestAnimationFrame(next); }; requestAnimationFrame(next); return 1; })()`;

await withPhone({ port, yes: has('yes') }, async (p) => {
  const before = heat();
  console.log(`before: ${before}${cold(before) ? '' : '  (NOT COLD: only good for a comparison)'}`);
  const asks = new URLSearchParams({ ...(grade && { grade }), ...(has('show') && { show: '1' }) });
  // Our own tab on our own address: what it chooses here is not what the owner chose on the site.
  await p.run(`localStorage.setItem('mw.duel', JSON.stringify({ state: { mode: 'watch', level: 'hard', music: 'none', mine: 'gen9-ondin', theirs: 'gen11-feo' }, version: 0 }))`);
  await p.send('Page.navigate', { url: `http://localhost:${port}/duel?${asks}` });
  const asked = Date.now();
  while (!(await p.run(`Boolean(document.querySelector('[data-ready]'))`).catch(() => false))) {
    if (Date.now() - asked > 90_000) throw new Error(`the duel did not begin: ${await p.run(`document.querySelector('[role=alert],[role=status]')?.textContent ?? document.title`)}`);
    await sleep(500);
  }
  console.log(`ready after ${((Date.now() - asked) / 1000).toFixed(1)} s`);
  // The screen stays lit without a finger on it; both last as long as our tab.
  await p.send('Runtime.evaluate', { userGesture: true, awaitPromise: true, expression: `(async () => { await navigator.wakeLock?.request('screen').catch(() => 0); ${has('upright') ? '' : `await document.documentElement.requestFullscreen().catch(() => 0); await screen.orientation.lock('landscape').catch(() => 0);`} })()` });
  await sleep(1500);
  const button = (name) => `[...document.querySelectorAll('button:not([role=radio])')].find((b) => /^(${name})$/.test(b.textContent.trim()))`;
  if (!has('show')) {
    await p.run(`${button('Watch|Regarder|Hijery')}.click()`);
    await p.run(`setInterval(() => { const again = ${button('Rematch|Revanche|Avereno ny ady')}; if (again) { window.__matches = (window.__matches ?? 0) + 1; again.click(); } }, 1000)`);
  }
  await sleep(1000);
  if (!has('show') && !(await p.run(`Boolean(document.querySelector('[data-testid=duel-hud]'))`))) throw new Error('the match did not begin');
  await p.run(COUNT);
  for (let left = seconds; left > 0; left -= 30) {
    await sleep(1000 * Math.min(30, left));
    console.log(`  ${seconds - Math.max(0, left - 30)} s: ${heat()}`);
  }
  if (!has('show')) console.log(`matches that came to their end: ${await p.run('window.__matches ?? 0')}`);
  const gaps = await p.run('window.__gaps.map((g) => Math.round(g * 10) / 10)');
  const told = await p.run(`(() => { const stage = document.querySelector('[data-ready]'); stage.dispatchEvent(new Event('duel:tell')); const d = JSON.parse(stage.dataset.duel); return { ...d, page: innerWidth + 'x' + innerHeight + ' @' + devicePixelRatio, seen: document.visibilityState }; })()`);
  if (rest[0]) await p.shot(rest[0]);
  const said = pace(gaps);
  console.log(`\n${told.gpu} | taken for ${told.grade} | page ${told.page}, sharpness ${told.ratio} | level ${told.level}, ${told.lamps} lamps, shadows ${told.shadows}`);
  console.log(`at most ${told.triangles} triangles and ${told.calls} calls in one picture, ${told.body} in a body`);
  console.log(`${said.fps} pictures a second, ${said.late} % later than ${LATE_MS} ms, slowest in a hundred ${said.slowest} ms, over ${said.pictures} pictures; every 30 s: ${said.slices.join(', ')}`);
  const rows = Object.entries(told.pictures).filter(([, [, late]]) => late > 0).sort((a, b) => b[1][1] - a[1][1]).slice(0, 8);
  console.log(`late while (left+right): ${rows.map(([doing, [shown, late]]) => `${doing} ${late}/${shown}`).join(', ') || 'never'}; the size of the picture changed ${told.resized} times`);
  console.log(`after: ${heat()}${p.errors.length ? `\nerrors ${JSON.stringify(p.errors)}` : ''}`);
  if (told.seen !== 'visible') throw new Error('the page was hidden: measure again');
  console.log(said.holds && cold(before) ? 'HOLDS' : said.holds ? 'holds, but the phone was not cold' : 'DOES NOT HOLD');
  if (!said.holds || !cold(before)) process.exitCode = 1;
});
