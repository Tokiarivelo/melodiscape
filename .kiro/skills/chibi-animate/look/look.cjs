/* Pictures of a figure as the web viewer draws it (effects, lamps and all). Blender does not show the effects: judge a move here.

ESBUILD=path/to/esbuild node look.cjs bundle                          first, and again after ANY change under apps/web/src/xr/chibi-*.ts. It stops on an error: the old bundle would show old effects.
node look.cjs shot GLB OUT.png [--size 640] [--clip x,y,w] [--side side|back|quarter] [--rival GLB] [--cinema 1 [--detail DETAIL.glb]] [--place SET.glb] clip:t,t clip:t ...
node look.cjs moves GLB OUT.png [--size 300]                          every move at six moments (at the blows first): the sheet to look at before saying done (35 s)
node look.cjs pair FULL.glb LIGHT.glb OUT.png [--size 320] [--clip ..] [clip:t,t ...]      a fight version (right) beside its full model (left): eight angles, or the moments given
node look.cjs wear OUT.png --figures DIR --clothes DIR [--size 420] [--columns 5] 'landy|idle:0|front|{"hat":"feo","top":"jiro#ff0000"}' ...      DIR/<who>.glb

--clip is a square in shares of the picture: 0.38,0.2,0.24 is the face. Two runs at once need two --port. Needs playwright and a Chromium. Without --gpu 1 no graphics card is asked for (SwiftShader, slow); with it, a laptop's card draws in seconds. */
const http = require('http'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const [, , what, ...argv] = process.argv, opt = { size: what === 'moves' ? 300 : 640, port: 3391, columns: 5 }, args = [];
for (let i = 0; i < argv.length; i++) argv[i].startsWith('--') ? (opt[argv[i].slice(2)] = argv[++i]) : args.push(argv[i]);
const Z = +opt.size, ROOT = path.resolve(__dirname, '../../../..'), OUT = path.join(require('os').tmpdir(), 'chibi-look-page.js');

function moments(glb) {
  const b = fs.readFileSync(glb), g = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)));
  return g.animations.filter((a) => a.name !== 'idle').map((a) => {
    const long = Math.max(...a.samplers.map((s) => g.accessors[s.input].max[0])), blows = (a.extras.events || []).map((e) => e.t + 0.03).slice(0, 9), keep = [];
    const far = (t) => Math.min(9, ...blows.map((x) => Math.abs(t - x)));
    const all = [...new Set([...[1, 2, 3, 4, 5, 6].map((k) => (long * k) / 6.5), ...blows].map((t) => +t.toFixed(2)))].sort((x, y) => far(x) - far(y) || x - y);
    for (const t of all) if (keep.length < 6 && keep.every((k) => Math.abs(k - t) > long * 0.09)) keep.push(t);
    return `${a.name}:${keep.sort((x, y) => x - y).join(',')}`;
  });
}

async function page(files, run) {
  const serve = http.createServer((q, r) => {
    const f = q.url.startsWith('/basis/') ? path.join(ROOT, 'apps/web/public', path.normalize(q.url)) : q.url === '/' ? path.join(__dirname, 'page.html') : q.url === '/page.js' ? OUT : files(q.url);
    if (!f || !fs.existsSync(f)) { r.statusCode = 404; return r.end(); }
    fs.createReadStream(f).pipe(r);
  }).listen(+opt.port);
  const browser = await require('playwright').chromium.launch({ args: opt.gpu ? ['--use-angle=vulkan', '--enable-features=Vulkan', '--ignore-gpu-blocklist', '--enable-gpu'] : ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await browser.newPage({ viewport: { width: Z, height: Z } });
  p.setDefaultTimeout(180000); // no graphics card, and a busy computer: the first picture alone can take a minute
  p.on('console', (m) => /GL Driver|GPU stall/.test(m.text()) || console.log(m.type(), m.text().slice(0, 1500)));
  p.on('pageerror', (e) => console.log('ERROR', e.message));
  await p.goto(`http://localhost:${opt.port}/`);
  const c = opt.clip?.split(',').map((x) => +x * Z), shots = [];
  const take = async (x, y, name) => shots.push([x, y, name, (await p.screenshot(c ? { clip: { x: c[0], y: c[1], width: c[2], height: c[2] } } : {})).toString('base64')]);
  await run(p, take);
  await p.setViewportSize({ width: (1 + Math.max(...shots.map((s) => s[0]))) * Z, height: (1 + Math.max(...shots.map((s) => s[1]))) * Z });
  await p.setContent('<body style="margin:0;background:#000">' + shots.map(([x, y, n, d]) => `<div style="position:absolute;left:${x * Z}px;top:${y * Z}px"><img width=${Z} src="data:image/png;base64,${d}"><b style="position:absolute;left:6px;top:4px;font:13px sans-serif;color:#fff">${n}</b></div>`).join(''));
  await p.waitForTimeout(300);
  await p.screenshot({ path: args[{ wear: 0, pair: 2 }[what] ?? 1] });
  await browser.close();
  serve.close();
}

const pose = (p, clip, t) => p.evaluate(([clip, t]) => new Promise((k) => { v.pose(clip, t); requestAnimationFrame(() => requestAnimationFrame(k)); }), [clip, +t]);

(async () => {
  if (what === 'bundle') {
    execFileSync(process.env.ESBUILD || 'esbuild', [path.join(__dirname, 'page.ts'), '--bundle', '--format=iife', '--define:import.meta.url=location.href', `--outfile=${OUT}`, `--alias:three=${ROOT}/apps/web/node_modules/three`, '--log-level=error'], { stdio: 'inherit' });
    return console.log(OUT);
  }
  if (what === 'wear')
    return page((u) => (u.startsWith('/a/') ? `${opt.figures}/${u.slice(3)}.glb` : `${opt.clothes}/${u.slice(3)}.glb`), async (p, take) => {
      let shown = '';
      for (const [i, job] of args.slice(1).entries()) {
        const [who, at, side, o] = job.split('|'), [clip, t] = at.split(':');
        if (who !== shown) await p.evaluate((u) => v.show(u, 0), '/a/' + (shown = who));
        const slots = Object.fromEntries(Object.entries(JSON.parse(o || '{}')).map(([k, x]) => { const [f, colour] = x.split('#'); return [k, { from: f === 'own' || f === 'none' ? f : '/w/' + f, colour: colour ? '#' + colour : null }]; }));
        const whole = await p.evaluate(async ([own, slots, side]) => { const ok = await v.dress(Object.keys(slots).length ? { own, slots, hair: '/w/voninafo' } : null); v.setSide(side); return ok; }, ['/w/' + who, slots, side === 'quarter' ? 'three-quarter' : side || 'front']);
        if (!whole) console.log('not whole', job);
        await pose(p, clip, t);
        await take(i % +opt.columns, Math.floor(i / +opt.columns), who + ' ' + (o || '').replace(/["{}]/g, ''));
      }
    });
  if (what === 'pair')
    return page((u) => ({ '/0.glb': args[0], '/1.glb': args[1] })[u], async (p, take) => {
      // The camera has four sides: the others are had by turning the figure.
      const angles = [[0, 'front', 0], [0, 'three-quarter', 35], [0, 'side', 90], [-55, 'side', 145], [0, 'back', 180], [180, 'three-quarter', 215], [180, 'side', 270], [70, 'three-quarter', 325]];
      const asked = args.slice(3).flatMap((r) => r.split(':')[1].split(',').map((t) => [0, opt.side === 'quarter' ? 'three-quarter' : opt.side || 'front', `${r.split(':')[0]} ${t}`, r.split(':')[0], t]));
      const all = asked.length ? asked : angles;
      for (const one of [0, 1]) {
        let yaw = null;
        for (const [i, [turn, side, name, clip = 'idle', t = 0]] of [...all.entries()].sort((a, b) => a[1][0] - b[1][0])) {
          if (turn !== yaw) await p.evaluate(([u, y]) => v.show(u, y), [`/${one}.glb`, (yaw = turn)]);
          await p.evaluate((s) => v.setSide(s), side);
          await pose(p, clip, t);
          await take(2 * (i % 4) + one, Math.floor(i / 4), `${name}${one ? ' light' : ''}`);
        }
      }
    });
  const rows = what === 'moves' ? moments(args[0]) : args.slice(2);
  return page((u) => ({ '/m.glb': args[0], '/r.glb': opt.rival, '/d.glb': opt.detail, '/p.glb': opt.place })[u], async (p, take) => {
    await p.evaluate(() => v.show('/m.glb', 0, '/d.glb'));
    if (opt.cinema) await p.evaluate(async (detail) => { v.setCinema(true); if (detail) await v.detailed(); }, !!opt.detail);
    if (opt.rival) await p.evaluate(() => v.setRival('/r.glb', 0));
    if (opt.place) await p.evaluate(() => v.setPlace('/p.glb'));
    if (opt.side) await p.evaluate((s) => v.setSide(s), opt.side === 'quarter' ? 'three-quarter' : opt.side);
    for (const [y, r] of rows.entries()) {
      const [clip, ts] = r.split(':');
      for (const [x, t] of ts.split(',').entries()) { await pose(p, clip, t); await take(x, y, `${clip} ${t}`); }
    }
  });
})().catch((e) => { console.error(e.message); process.exit(1); });
