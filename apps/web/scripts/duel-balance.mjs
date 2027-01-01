#!/usr/bin/env node
/**
 * Who wins, and with what: many matches of two computers of the same strength, by the rules as they are and what the files of the fighters say of their moves (spec 20-chibi-duel, phase M).
 *   node apps/web/scripts/duel-balance.mjs [--matches=400] [--level=normal] [--seconds=90] [--each] [--pair=ondin,feo | --all]
 * `--all`: every character against every other one, and what each wins over all of them.
 * Every seed is played twice, sides changed, so that the side does not favour a character. `--each`: every blow of each character. Exit 1: a character wins less than 45 % or more than 55 % of the matches,
 * a combo without the ultimate takes more than 35 % of the health, a blow is never given, or one makes more than 30 % of the damage.
 */
import { parseArgs } from 'node:util';
import { begin, Computer, files, RULES, sheet, step, WHO } from './lib/duel-rules.mjs';

const { values: opt } = parseArgs({
  options: {
    matches: { type: 'string', default: '400' }, level: { type: 'string', default: 'normal' }, seconds: { type: 'string', default: '90' }, each: { type: 'boolean', default: false },
    pair: { type: 'string', default: 'ondin,feo' }, all: { type: 'boolean', default: false }, moves: { type: 'string' }, fights: { type: 'string' },
  },
});
/** Files not in the gallery yet: `--moves=FOLDER`, `--fights=FOLDER` (`files` in `lib/duel-rules.mjs`). */
const names = opt.all ? Object.keys(WHO) : opt.pair.split(',');
const sheets = Object.fromEntries(await Promise.all(names.map(async (who) => [who, await sheet(who, files(who, opt))])));
const zero = () => ({ given: 0, touched: 0, damage: 0 });
const tallyOf = (who) => Object.fromEntries(Object.keys(sheets[who].attacks).map((n) => [n, zero()]));
const share = (n, all) => `${((100 * n) / Math.max(1, all)).toFixed(1)} %`;

/** All the matches of two characters. */
function meet(pair) {
  const tally = pair.map(tallyOf);
  const won = [0, 0];
  let [drawn, ticks, longest, knocked] = [0, 0, 0, 0];
  const worst = { damage: 0, moves: '' };
  for (let i = 0; i < Number(opt.matches); i++) {
    const order = i % 2 ? [1, 0] : [0, 1];
    const seed = 7 + 31 * (i >> 1);
    const match = { sheets: order.map((k) => sheets[pair[k]]), length: 60 * Number(opt.seconds), intro: 0 };
    // The same two players: the characters change sides.
    const players = [new Computer(opt.level, 0, seed + order[0]), new Computer(opt.level, 1, seed + order[1])];
    const combo = [[], []];
    let s = begin(match);
    while (!s.over) {
      const before = s;
      s = step(match, s, [players[0].play(match, s), players[1].play(match, s)]);
      for (const [side, me, foe] of [[0, 'a', 'b'], [1, 'b', 'a']]) {
        const rows = tally[order[side]];
        const [now, was] = [s[me], before[me]];
        if (rows[now.act] && (now.act !== was.act || now.t < was.t)) rows[now.act].given++;
        const [lost, blow] = [before[foe].health - s[foe].health, rows[now.act] ? now.act : was.act];
        if (s[foe].combo < before[foe].combo || s[foe].combo === 0) combo[side] = [];
        if (lost > 0 && rows[blow]) {
          rows[blow].touched++;
          rows[blow].damage += lost;
          combo[side].push(blow);
          longest = Math.max(longest, s[foe].combo);
          if (!combo[side].includes('ultimate') && s[foe].comboDamage > worst.damage) Object.assign(worst, { damage: s[foe].comboDamage, moves: combo[side].join(' ') });
        }
      }
    }
    ticks += s.tick;
    if (s.a.health <= 0 || s.b.health <= 0) knocked++;
    if (s.over === 3) drawn++;
    else won[order[s.over - 1]]++;
  }
  return { pair, tally, won, drawn, ticks, longest, knocked, worst };
}

const faults = [];
/** What is wrong with the blows of a character, by all it gave. */
function blowsOf(name, rows) {
  const all = Object.values(rows).reduce((sum, row) => sum + row.damage, 0);
  for (const [blow, row] of Object.entries(rows).sort((a, b) => b[1].damage - a[1].damage)) {
    if (opt.each) console.log(`  ${name.padEnd(8)} ${blow.padEnd(12)} given ${String(row.given).padStart(6)}  touched ${share(row.touched, row.given).padStart(8)}  damage ${share(row.damage, all).padStart(7)}`);
    if (row.given === 0) faults.push(`${name} never gives ${blow}`);
    if (row.damage > 0.3 * all) faults.push(`${name}: ${blow} makes ${share(row.damage, all)} of the damage`);
  }
}
const [sums, wins] = [Object.fromEntries(names.map((n) => [n, tallyOf(n)])), Object.fromEntries(names.map((n) => [n, [0, 0]]))];
for (const [i, one] of names.entries()) {
  for (const other of names.slice(i + 1)) {
    const { pair, tally, won, drawn, ticks, longest, knocked, worst } = meet([one, other]);
    const total = won[0] + won[1];
    console.log(`${opt.matches} matches, ${opt.level}: ${pair.map((n, k) => `${n} ${share(won[k], total)}`).join(', ')}, ${drawn} drawn, ${share(knocked, opt.matches)} by a knock-out, ${(ticks / 60 / opt.matches).toFixed(0)} s each`);
    console.log(`  the largest combo without the ultimate: ${worst.damage} (${share(worst.damage, RULES.health)} of the health): ${worst.moves}; the longest: ${longest} blows`);
    if (worst.damage > 0.35 * RULES.health) faults.push(`${pair.join(' and ')}: a combo takes too much`);
    pair.forEach((name, k) => {
      wins[name][0] += won[k];
      wins[name][1] += total;
      for (const [blow, row] of Object.entries(tally[k])) for (const key of Object.keys(row)) sums[name][blow][key] += row[key];
    });
  }
}
for (const name of names) {
  const [mine, all] = wins[name];
  if (opt.all) console.log(`${name.padEnd(8)} wins ${share(mine, all)} of its matches`);
  if (mine / all < 0.45 || mine / all > 0.55) faults.push(`${name} wins ${share(mine, all)}`);
  blowsOf(name, sums[name]);
}
if (faults.length) console.log(`FAULTS: ${faults.join('; ')}`);
process.exitCode = faults.length ? 1 : 0;
