/* Pictures of a making as the web page draws it, at chosen moments of a made-up song (96 s, 120 beats a minute; a chibi is made at 42 s).

ESBUILD=path/to/esbuild node look.cjs bundle                      first, and again after ANY change under apps/web/src/xr or src/engine/making.
node look.cjs shot CHIBI.glb OUT.png [--size 640x400] [--columns 3] [--place SET.glb] [--detail DETAIL.glb] t t t ...
node look.cjs shot machine:FILE.glb OUT.png t t ...              a machine of separate pieces (scripts/blender/making_kit.py), made at about 69 s
node look.cjs shot building:villa_concrete OUT.png t t ...       a model of apps/web/public/models taken to pieces; vehicle:car_sedan
--front DEG: side seen last; --paint '#a01018': body of a vehicle. --calm 1: reduced motion. --bare 1: the first picture alone, nothing written on it (a card of the choice: 640x480 at 66 s, then webp 320x240). --port N for two runs at once. No graphics card (SwiftShader): about 2 s a picture. */
const http = require('http'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const [, , what, ...argv] = process.argv, opt = { size: '640x400', port: 3591, columns: 3 }, args = [];
for (let i = 0; i < argv.length; i++) argv[i].startsWith('--') ? (opt[argv[i].slice(2)] = argv[++i]) : args.push(argv[i]);
const [W, H] = opt.size.split('x').map(Number), ROOT = path.resolve(__dirname, '../../../..'), OUT = path.join(require('os').tmpdir(), 'making-look-page.js');

(async () => {
  if (what === 'bundle') {
    execFileSync(process.env.ESBUILD || 'esbuild', [path.join(__dirname, 'page.ts'), '--bundle', '--format=iife', '--define:import.meta.url=location.href', `--outfile=${OUT}`, `--alias:three=${ROOT}/apps/web/node_modules/three`, '--log-level=error'], { stdio: 'inherit' });
    return console.log(OUT);
  }
  const [, kind, what_] = /^(machine|building|vehicle):(.+)$/.exec(args[0]) ?? [];
  const files = { '/page.js': OUT, '/m.glb': what_ ?? args[0], '/p.glb': opt.place, '/d.glb': opt.detail };
  const serve = http.createServer((q, r) => {
    const url = q.url.split('?')[0];
    if (url === '/') return r.end('<!doctype html><body style="margin:0;background:#000"><script src="/page.js"></script>');
    const f = files[url] ?? (/^\/(models|making)\/[\w-]+\.glb$/.test(url) ? path.join(ROOT, 'apps/web/public', url) : null);
    if (!f || !fs.existsSync(f)) { r.statusCode = 404; return r.end(); }
    fs.createReadStream(f).pipe(r);
  }).listen(+opt.port);
  const browser = await require('playwright').chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await browser.newPage({ viewport: { width: W, height: H } });
  p.on('console', (m) => /GL Driver|GPU stall/.test(m.text()) || console.log(m.type(), m.text().slice(0, 2500)));
  p.on('pageerror', (e) => console.log('ERROR', e.stack.slice(0, 1200)));
  await p.goto(`http://localhost:${opt.port}/?${kind ? 'object' : ''}${opt.calm ? '&calm' : ''}`);
  const long = await p.evaluate(async ([place, detail, kind, name, front, paint]) => {
    if (kind) {
      const from = performance.now();
      if (!(await v.show(kind === 'machine' ? { kind, url: '/m.glb', front: +front } : { kind, model: name, front: +front, paint }, madeUpSong()))) throw new Error('not read');
      return Math.round(performance.now() - from);
    }
    v.setCinema(true);
    await v.show('/m.glb', 0, detail ? '/d.glb' : null);
    if (place) await v.setPlace('/p.glb');
    const from = performance.now();
    if (!v.perform(madeUpSong())) throw new Error('no moves');
    return Math.round(performance.now() - from);
  }, [!!opt.place, !!opt.detail, kind, what_, opt.front ?? 0, opt.paint]);
  console.log('ready in', long, 'ms');
  const shots = [];
  for (const t of args.slice(2)) {
    const told = await p.evaluate(async (t) => { v.at(t); await new Promise((k) => setTimeout(k, 30)); const { chapter, share, move } = v.performing(); return `${t} ${chapter ?? move ?? 'made'} ${share.toFixed(2)}`; }, +t);
    shots.push([told, (await p.screenshot()).toString('base64')]);
  }
  if (opt.bare) { fs.writeFileSync(args[1], Buffer.from(shots[0][1], 'base64')); await browser.close(); return serve.close(); }
  const n = Math.min(+opt.columns, shots.length);
  await p.setViewportSize({ width: n * W, height: Math.ceil(shots.length / n) * H });
  await p.setContent('<body style="margin:0;background:#000;font-size:0">' + shots.map(([name, d]) => `<div style="display:inline-block;position:relative"><img width=${W} src="data:image/png;base64,${d}"><b style="position:absolute;left:6px;top:4px;font:12px sans-serif;color:#fff">${name}</b></div>`).join(''));
  await p.waitForTimeout(200);
  await p.screenshot({ path: args[1] });
  await browser.close();
  serve.close();
})().catch((e) => { console.error(e.message); process.exit(1); });
