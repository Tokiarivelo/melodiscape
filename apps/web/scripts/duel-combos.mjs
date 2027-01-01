#!/usr/bin/env node
/**
 * Does each combo of training (`src/engine/duel/combos.ts`) really hold, when is each button pressed, and what is it worth? The rules play it: every blow is asked at every tick after the one before, and what touches is kept.
 *   node apps/web/scripts/duel-combos.mjs [--only=ID,ID] [--write] [--who=NAME] [--moves=FOLDER] [--fights=FOLDER] [--most=525]
 * `window`: how many ticks the hardest button may be pressed at. `--write`: `src/engine/duel/combo-times.ts`, to be done after any change of the rules or of the moves of a character (a test asks for it).
 * `--worst`: in place of all that, looks for the largest combo there is, whoever could play it: every blow after every blow, the best ones kept at each step.
 * A character without blows of its own is held to everybody's combos; those its first power changes, or forbids, are written by the instants of that power (`rhythmOf`).
 * Exit 1: another combo that does not hold to its end, or one without the ultimate that takes more than `--most`.
 */
import { writeFileSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { begin, COMBOS, files, PRESSES, reached, rhythmOf, RULES, sheet, step, WHO } from './lib/duel-rules.mjs';

const { values: opt } = parseArgs({ options: { moves: { type: 'string' }, fights: { type: 'string' }, only: { type: 'string' }, write: { type: 'boolean', default: false }, worst: { type: 'boolean', default: false }, who: { type: 'string' }, most: { type: 'string', default: String(0.35 * RULES.health) } } });
const LATEST = 46;
const [GUARD, HEAVY] = [128, 32];
const only = opt.only?.split(',');

/** The states a combo may begin from: `placed` and `answers` of `features/duel/lib/lesson.ts` say the same. */
function start(match, { from }) {
  let s = begin(match);
  const x = from === 'corner' ? RULES.stage : 320;
  Object.assign(s.a, { x: x - 640, power: RULES.power.most });
  s.b.x = x;
  if (from !== 'parry' && from !== 'counter') return s;
  const sign = match.sheets[1].attacks.heavy.strikes[0].from;
  for (let i = 0; i < 40; i++) {
    s = step(match, s, [from === 'parry' && s.b.act === 'heavy' && s.b.t >= sign - 4 ? GUARD : 0, i < 2 ? HEAVY : 0]);
    if (from === 'parry' ? s.a.act === 'parry' : s.b.act === 'heavy') return s;
  }
  throw new Error(`no ${from}`);
}
/** The state at the end of the blow asked `d` ticks later, or null when it does not go on from the one before. */
function ask(match, node, blow, d) {
  const { combo } = node.b;
  const presses = PRESSES[blow];
  const keys = [...Array(d).fill(0), ...presses.slice(0, -1), ...Array(3).fill(presses.at(-1))];
  let s = node;
  for (const key of keys) s = step(match, s, [key, 0]);
  for (let i = 0; i < 80; i++) {
    if (combo > 0 && s.b.combo < combo) return null;
    if (reached(match.sheets[0], blow, s.a, s.b, combo)) return s;
    if (i > 6 && ['idle', 'land'].includes(s.a.act)) return null;
    s = step(match, s, [0, 0]);
  }
  return null;
}
/** The whole of it, by the way whose hardest button is the easiest. */
function play(match, first, blows) {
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
    // A few ways of a blow that is waited for are enough to find one that goes on: the middle one first, it forgives most.
    const tried = new Set([0.5, 0.25, 0.75, 0, 1].map((share) => Math.round(share * (good.length - 1))));
    for (const k of tried) if (good[k]) go(good[k][1], i + 1, i === 0 ? window : Math.min(window, good.length), [...times, good[k][0]]);
  };
  go(first, 0, LATEST, []);
  return best;
}

/** Never the ultimate, nor the awakening: what is left must stay under `--most`. */
const LEFT_OUT = new Set(['strike', 'ultimate', 'burst']);
function worst(match, first) {
  let rows = [{ s: first, blows: [] }];
  let best = { damage: 0, blows: [] };
  for (let depth = 0; depth < 14 && rows.length; depth++) {
    const next = [];
    for (const { s, blows } of rows) {
      for (const name of Object.keys(PRESSES)) {
        if (LEFT_OUT.has(name)) continue;
        for (const d of [0, 3, 6, 9, 13, 18, 24]) {
          const got = ask(match, s, name, d);
          if (!got || (depth > 0 && blows.length && got.b.combo < s.b.combo)) continue;
          next.push({ s: got, blows: [...blows, name], damage: got.b.comboDamage });
        }
      }
    }
    const seen = new Set();
    // Two ways to the same place are one; what has not struck yet has its chance.
    rows = next.sort((x, y) => y.damage - x.damage).filter(({ s }) => {
      const key = [s.a.act, s.a.chain, s.b.combo, s.b.comboDamage, s.b.juggle, s.b.act, s.a.power].join();
      return !seen.has(key) && seen.add(key);
    }).slice(0, 70);
    for (const row of rows) if (row.damage > best.damage) best = row;
  }
  return best;
}
if (opt.worst) {
  for (const who of Object.keys(WHO).filter((w) => !opt.who || w === opt.who)) {
    const mine = await sheet(who, files(who, opt));
    const match = { sheets: [mine, mine], length: 1e6, intro: 0 };
    for (const from of ['near', 'corner', 'parry', 'counter']) {
      const { damage, blows } = worst(match, start(match, { from }));
      if (damage > Number(opt.most)) process.exitCode = 1;
      console.log(`${who.padEnd(6)} ${from.padEnd(8)} ${damage} (${((100 * damage) / RULES.health).toFixed(1)} %)  ${blows.join(' ')}`);
    }
  }
  process.exit();
}

const told = {};
for (const who of Object.keys(WHO).filter((w) => !opt.who || w === opt.who)) {
  const mine = await sheet(who, files(who, opt));
  const match = { sheets: [mine, mine], length: 1e6, intro: 0 };
  const rows = (told[rhythmOf(mine)] ??= {});
  for (const combo of COMBOS.filter((c) => c.style === null || c.style === mine.style)) {
    if (only && !only.includes(combo.id)) continue;
    const got = play(match, start(match, combo), combo.blows);
    const large = got && !combo.blows.includes('ultimate') && got.damage > Number(opt.most);
    // A character without blows of its own: only what its first power changes is written, the rest is the water's.
    const own = mine.style || combo.blows.includes('power1');
    if (large || (!got && !own)) process.exitCode = 1;
    else if (!got) rows[combo.id] = null;
    else if (own) rows[combo.id] = { times: got.times, damage: got.damage, window: got.window };
    console.log(`${who.padEnd(6)} ${combo.id.padEnd(12)} ${combo.from.padEnd(8)} ${got ? `${String(got.damage).padStart(4)}  ${String(got.hits).padStart(2)} blows  window ${String(got.window).padStart(2)}  ${got.times.join(' ')}` : own ? 'never' : 'DOES NOT HOLD'}${large ? '  TOO MUCH' : ''}   ${combo.blows.join(' ')}`);
  }
}
if (opt.write && !process.exitCode && !only && !opt.who) {
  const same = (id, r) => r && JSON.stringify(r) === JSON.stringify(told.water[id]);
  const kept = Object.entries(told).map(([key, rows]) => [key, Object.entries(rows).filter(([id, r]) => key === 'water' || key === 'dance' || !same(id, r))]).filter(([, rows]) => rows.length);
  const lines = kept.map(([style, rows]) => `  ${style}: {\n${rows.map(([id, r]) => `    ${id}: ${r ? `{ times: [${r.times.join(', ')}], damage: ${r.damage}, window: ${r.window} }` : 'null'},`).join('\n')}\n  },`);
  writeFileSync(new URL('../src/engine/duel/combo-times.ts', import.meta.url), `/** Written by \`scripts/duel-combos.mjs --write\` from the rules and the files of the fighters: ticks between a step that is done and the next button, what the whole takes, and how many ticks its hardest button leaves. */
export interface ComboTold {
  readonly times: readonly number[];
  readonly damage: number;
  readonly window: number;
}
/** By style, then by the rhythm of the first power (\`rhythmOf\`): only what is not the water's; null: that fighter cannot do it. */
export const COMBO_TIMES: Readonly<Record<string, Readonly<Record<string, ComboTold | null>>>> = {
${lines.join('\n')}
};
`);
}
