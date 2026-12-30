#!/usr/bin/env node
/**
 * The proof that a duel is the same fight everywhere (spec 20-chibi-duel, requirements 7.1 and 7.2): the same matches are played in each browser engine of this computer, and in Chrome on a phone plugged in by USB
 * (`--phone`); every final state must be the same to the last number. Also told: what one tick costs, and how long it takes to go back and play 8 ticks again.
 *   node apps/web/scripts/duel-engines.mjs [--phone] [--yes] [--port=3199]
 * The rules are read from `src/engine/duel/` as they are, one file at a time, without a bundler. Exit 1: an engine that says something else, or none but one that could be asked.
 */
import { spawn } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { createServer } from 'node:http';
import { homedir, tmpdir } from 'node:os';
import path from 'node:path';
import { chromium, webkit } from 'playwright-core';
import ts from 'typescript';
import { options, sleep, withPhone } from './phone-tab.mjs';

const { opt, has } = options();
const port = Number(opt('port', '3199'));
const RULES = path.resolve(import.meta.dirname, '../src/engine/duel');
const PAGE = `<!doctype html><meta charset="utf-8"><title>duel</title><script type="module">
import { Computer } from '/duel/computer';
import { begin, step, sumOf } from '/duel/fight';
import { hands, MATCH } from '/duel/fight.fixture';
const match = { ...MATCH, length: 60 * 40 };
const play = (left, right) => { let s = begin(match); for (let i = 0; i < 60 * 45; i++) s = step(match, s, [left(s), right(s)]); return s; };
const sums = [];
let ticks = 0;
const from = performance.now();
for (let seed = 1; seed <= 24; seed++) {
  const [a, b] = [new Computer('hard', 0, seed), new Computer('normal', 1, seed + 1)];
  sums.push(sumOf(play((s) => a.play(match, s), (s) => b.play(match, s))));
  sums.push(sumOf(play(hands(seed * 7), hands(seed * 11 + 3))));
  ticks += 2 * 60 * 45;
}
const tick = ((performance.now() - from) / ticks) * 1000;
const [x, y] = [hands(5), hands(9)];
let s = begin(match);
for (let i = 0; i < 600; i++) s = step(match, s, [x(), y()]);
const rows = Array.from({ length: 8 }, () => [x(), y()]);
const backs = [];
for (let i = 0; i < 400; i++) { const t = performance.now(); for (let k = 0; k < 25; k++) rows.reduce((now, row) => step(match, now, row), s); backs.push((performance.now() - t) / 25); }
backs.sort((p, q) => p - q);
const told = { sums: sums.join(','), tick, back: backs[200], slowest: backs[396] };
window.told = told;
await fetch('/told', { method: 'POST', body: JSON.stringify(told) });
</script>`;

const waiting = [];
createServer(async (req, res) => {
  const { pathname } = new URL(req.url, 'http://x');
  if (req.method === 'POST' && pathname === '/told') {
    let body = '';
    for await (const part of req) body += part;
    waiting.shift()?.(JSON.parse(body));
    return res.end();
  }
  const name = /^\/duel\/([\w.-]+)$/.exec(pathname)?.[1];
  if (!name) return res.setHeader('content-type', 'text/html').end(PAGE);
  const file = path.join(RULES, `${name}.ts`);
  if (!existsSync(file)) return res.writeHead(404).end();
  const { outputText } = ts.transpileModule(await readFile(file, 'utf8'), { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } });
  res.setHeader('content-type', 'text/javascript').end(outputText);
}).listen(port, '127.0.0.1');
const url = `http://localhost:${port}/`;
const answer = (ms = 60_000) => Promise.race([new Promise((ok) => waiting.push(ok)), sleep(ms).then(() => null)]);

const CACHE = path.join(homedir(), '.cache/ms-playwright');
const made = (start, file) => readdirSync(CACHE).filter((d) => d.startsWith(start)).map((d) => path.join(CACHE, d, file)).find(existsSync);
async function inPlaywright(engine, executablePath) {
  const browser = await engine.launch({ executablePath, headless: true });
  try {
    const page = await browser.newPage();
    const told = answer();
    await page.goto(url);
    return [await told, browser.version()];
  } finally {
    await browser.close();
  }
}
/** The Firefox of this computer, in a profile of its own: a window that is open already is left alone. */
async function inFirefox() {
  const profile = await mkdtemp(path.join(existsSync('/snap/bin/firefox') ? path.join(homedir(), 'snap/firefox/common') : tmpdir(), 'duel-'));
  const told = answer();
  const child = spawn('firefox', ['--headless', '--no-remote', '--profile', profile, url], { stdio: 'ignore', detached: true });
  try {
    return [await told, ''];
  } finally {
    try { process.kill(-child.pid); } catch { /* gone already */ }
    await sleep(800);
    await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 });
  }
}

const found = [];
const ask = async (name, work) => {
  try {
    const [told, version] = await work();
    if (!told) throw new Error('no answer');
    found.push({ name: `${name} ${version}`.trim(), ...told });
    console.log(`${name} ${version}: ${told.tick.toFixed(1)} µs a tick (computers thinking), 8 ticks again in ${told.back.toFixed(3)} ms, slowest in a hundred ${told.slowest.toFixed(3)} ms`);
  } catch (e) {
    console.log(`${name}: not asked (${String(e.message ?? e).split('\n')[0]})`);
  }
};
await ask('Chromium', () => inPlaywright(chromium, made('chromium_headless_shell', 'chrome-headless-shell-linux64/chrome-headless-shell')));
await ask('WebKit', () => inPlaywright(webkit, made('webkit-', 'pw_run.sh')));
await ask('Firefox', inFirefox);
const verdict = () => {
  const same = found.every((f) => f.sums === found[0].sums);
  console.log(same ? `${found.length} engines, ${found[0]?.sums.split(',').length} matches: the same final states` : `NOT THE SAME FIGHT: ${found.map((f) => `${f.name} ${f.sums.slice(0, 60)}`).join(' | ')}`);
  if (!same || found.length < 2) process.exitCode = 1;
};
if (!has('phone')) {
  verdict();
  process.exit();
}
await withPhone({ port, yes: has('yes') }, async (p) => {
  await ask('Phone', async () => {
    const told = answer();
    await p.send('Page.navigate', { url });
    const said = await told;
    if (said && said.back + said.slowest === 0) throw new Error('its clock is too coarse');
    return [said, await p.run(`/Chrome\\/[\\d.]+/.exec(navigator.userAgent)?.[0] ?? ''`)];
  });
  verdict();
});
