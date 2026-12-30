#!/usr/bin/env node
/**
 * docs/phone-test.md on an Android phone plugged in by USB, in one command: opens each world in a tab of its own in the phone's Chrome, plays, pauses, seeks, runs the page's own
 * smoothness test and prints its report. A production build must be served on this computer (`make phone`, or `next build` and `next start -p 3105`).
 *   node apps/web/scripts/phone-check.mjs [out-folder] [--port=3105] [--worlds=city,rustic] [--yes]
 * It starts only when Chrome or the home screen is shown, for somebody may be using the phone (`--yes`: its owner agrees). The other tabs are never read nor closed.
 * Look at the thermal status it prints: from 3 on the phone slows itself down, and its figures are only good for a comparison at the same heat.
 */
import { mkdirSync } from 'node:fs';
import { heat, options, sleep, withPhone } from './phone-tab.mjs';

const { opt, has, rest } = options();
const out = rest[0] ?? 'phone-check';
const PORT = opt('port', '3105');
const WORLDS = { city: '/play/demo', rustic: '/play/demo?template=00000000-0000-7000-8000-000000000008' };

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

mkdirSync(out, { recursive: true });
await withPhone({ port: PORT, yes: has('yes') }, async (p) => {
  console.log('before:', heat());
  for (const name of opt('worlds', 'city,rustic').split(',')) await check(p, name);
  console.log('\nafter:', heat());
});
