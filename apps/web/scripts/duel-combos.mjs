#!/usr/bin/env node
/**
 * Does each combo of the training page really hold, and what is it worth? The rules play it: every blow is asked at every tick after the one before, and what touches is kept (spec 20-chibi-duel, phase M).
 *   node apps/web/scripts/duel-combos.mjs COMBOS.json [--moves=FOLDER] [--drafts=FILE] [--json=OUT] [--most=525]
 * COMBOS.json: [{ "who": "all" | "ondin" | "feo", "name": "...", "from": "near" | "corner" | "parry" | "counter", "blows": "light light2 launcher jump airlight" }]
 * `window`: how many ticks the hardest button may be pressed at. Exit 1: a combo that does not hold to its end, or one without the ultimate that takes more than `--most`.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { begin, RULES, sheet, step, WHO } from './lib/duel-rules.mjs';

const { values: opt, positionals: [file] } = parseArgs({ allowPositionals: true, options: { moves: { type: 'string' }, drafts: { type: 'string' }, json: { type: 'string' }, most: { type: 'string', default: String(0.35 * RULES.health) } } });
const B = { back: 1, ahead: 2, up: 4, down: 8, light: 16, heavy: 32, power: 64, guard: 128, throw: 256 };
const both = 'light+heavy';
/** What is pressed for each blow. */
const ASK = {
  light: 'light', light2: 'light', light3: 'light', heavy: 'heavy', axe: 'heavy', elbow: 'ahead+light', hook: 'back+light', launcher: 'ahead+heavy', backfist: 'back+heavy', low: 'down+light', sweep: 'down+heavy', knee: 'guard+heavy',
  jump: 'up', dash: 'ahead,,ahead', weave: 'down,,down', backdash: 'back,,back', airlight: 'light', airheavy: 'heavy', dive: 'down+heavy', airthrow: 'throw', headbutt: 'light', flyknee: 'heavy', slide: 'down+heavy', body: 'light', lunge: 'heavy',
  riposte: 'light', answer: 'heavy', power1: 'power', power2: 'down+power', strike: 'power+heavy', ultimate: 'power+heavy', own: both, ownf: `ahead+${both}`, ownb: `back+${both}`, ownd: `down+${both}`, ownrun: both, ownair: both,
};
const bits = (keys) => keys.split('+').filter(Boolean).reduce((sum, key) => sum | B[key], 0);
const STILL = new Set(['jump', 'dash', 'weave', 'backdash']);
const LATEST = 46;

function start(match, { from }) {
  const s = begin(match);
  const x = from === 'corner' ? RULES.stage : 320;
  Object.assign(s.a, { x: x - 640, power: RULES.power.most });
  s.b.x = x;
  if (from !== 'parry' && from !== 'counter') return [s];
  // The other one gives a heavy blow: it is parried, or stopped in its sign.
  const out = [];
  for (let d = 1; d < 24; d++) {
    let t = s;
    for (let i = 0; i < 30; i++) {
      if (from === 'counter' && i === d) break;
      t = step(match, t, [from === 'parry' && i >= d ? B.guard : 0, i < 2 ? B.heavy : 0]);
      if (t.a.act === 'parry') break;
    }
    if (from === 'counter' ? t.b.act === 'heavy' : t.a.act === 'parry') out.push(t);
  }
  return out.slice(0, 12);
}
/** The state at the end of the blow asked `d` ticks later, or null when it does not go on from the one before. */
function ask(match, node, blow, d) {
  const presses = ASK[blow].split(',').map(bits);
  const { combo } = node.b;
  let s = node;
  for (let i = 0; i < d; i++) s = step(match, s, [0, 0]);
  for (const [i, keys] of presses.entries()) for (let n = i === presses.length - 1 ? 3 : 1; n > 0; n--) s = step(match, s, [keys, 0]);
  const strikes = match.sheets[0].attacks[blow]?.strikes.length ?? 0;
  // The ultimate is what a certain blow becomes when it touches.
  const gives = blow === 'ultimate' ? blow : match.sheets[0].attacks[blow]?.gives;
  for (let i = 0; i < 120; i++) {
    if (combo > 0 && s.b.combo === 0) return null;
    if (STILL.has(blow) && s.a.act === blow) return s;
    if (gives ? s.a.act === gives && s.b.combo > combo : s.a.act === blow && s.a.touched === 1 && s.b.combo >= combo + strikes) return s;
    if (i > 6 && ['idle', 'land'].includes(s.a.act)) return null;
    s = step(match, s, [0, 0]);
  }
  return null;
}
/** The whole of it, by the way whose hardest button is the easiest. */
function play(match, nodes, blows) {
  let best = null;
  const go = (s, i, window, times) => {
    if (best && window <= best.window) return;
    if (i === blows.length) {
      let [end, damage] = [s, s.b.comboDamage];
      for (let n = 0; n < 900 && end.b.combo > 0; n++) {
        end = step(match, end, [0, 0]);
        damage = Math.max(damage, end.b.comboDamage);
      }
      best = { window, damage, times, hits: s.b.combo };
      return;
    }
    const good = [];
    for (let d = 0; d < LATEST; d++) {
      const next = ask(match, s, blows[i], d);
      if (next) good.push([d, next]);
      else if (good.length) break;
    }
    // A blow that is waited for, a few ways of it, is enough to find one that goes on.
    const tried = new Set([0, 0.25, 0.5, 0.75, 1].map((share) => Math.round(share * (good.length - 1))));
    for (const k of tried) if (good[k]) go(good[k][1], i + 1, i === 0 ? window : Math.min(window, good.length), [...times, good[k][0]]);
  };
  for (const s of nodes) go(s, 0, LATEST, []);
  return best;
}

const drafts = opt.drafts ? JSON.parse(readFileSync(opt.drafts, 'utf8')) : {};
const sheets = Object.fromEntries(await Promise.all(Object.keys(WHO).map(async (who) => [who, await sheet(who, { moves: opt.moves && `${opt.moves}/${who}_moves.glb`, drafts: drafts[who] })])));
const told = [];
for (const combo of JSON.parse(readFileSync(file, 'utf8'))) {
  for (const who of combo.who === 'all' ? Object.keys(WHO) : [combo.who]) {
    const match = { sheets: [sheets[who], sheets[who]], length: 1e6, intro: 0 };
    const blows = combo.blows.split(' ');
    const got = play(match, start(match, combo), blows);
    const large = got && !blows.includes('ultimate') && got.damage > Number(opt.most);
    if (!got || large) process.exitCode = 1;
    told.push({ ...combo, who, ...got });
    console.log(`${who.padEnd(6)} ${combo.name.padEnd(22)} ${(combo.from ?? 'near').padEnd(8)} ${got ? `${String(got.damage).padStart(4)}  ${String(got.hits).padStart(2)} blows  window ${String(got.window).padStart(2)}  ${got.times.join(' ')}` : 'DOES NOT HOLD'}${large ? '  TOO MUCH' : ''}   ${combo.blows}`);
  }
}
if (opt.json) writeFileSync(opt.json, JSON.stringify(told, null, 1));
