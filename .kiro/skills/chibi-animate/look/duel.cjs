/* A duel as the site shows it, picture by picture: the real rules, the real stage, a fight written as buttons. The same film every time, however slow the machine.

ESBUILD=path/to/esbuild node duel.cjs bundle                          first, and again after any change under apps/web/src/{engine/duel,xr}
node duel.cjs OUT.mp4 SCENE.json [--left ondin] [--right feo] [--place ondin] [--frame 1280x720] [--fps 30] [--from 0] [--to 180] [--zones 1]
node duel.cjs OUT.jpg SCENE.json ... [--every 2] [--columns 6] [--width 320]          a board: one tick in `every`, with what both do and how far they are in it

SCENE.json: { "a": "right+heavy:2 0:40 ...", "b": "...", "from": { "a": { "x": -300 } }, "entrances": true }     buttons:ticks one after the other; x in thousandths of a height, the middle is 0
--moves-left FILE, --moves-right FILE: short moves that are not in the gallery yet. */
const http = require('http'), fs = require('fs'), os = require('os'), path = require('path'), { spawn, execFileSync } = require('child_process');
const opt = { left: 'ondin', right: 'feo', place: 'ondin', frame: '1280x720', fps: 30, every: 2, columns: 6, width: 320, from: 0, to: 180, port: 3440 }, args = [];
for (let i = 2; i < process.argv.length; i++) process.argv[i].startsWith('--') ? (opt[process.argv[i].slice(2)] = process.argv[++i]) : args.push(process.argv[i]);
const ROOT = path.resolve(__dirname, '../../../..'), PAGE = path.join(os.tmpdir(), 'chibi-duel-page.js');
const WHO = { ondin: 'gen9-ondin', feo: 'gen11-feo', ravinala: 'gen10-ravinala', fanilo: 'gen12-fanilo', jiro: 'gen12-jiro', lokanga: 'gen12-lokanga', rivotra: 'gen12-rivotra', voninafo: 'gen12-voninafo', vavahady: 'gen13-vavahady', sakamanga: 'gen14-sakamanga', landy: 'gen15-landy', tany: 'gen16-tany', thor: 'gen3-thor', jack: 'gen5-self' }, file = (who, name) => path.join(ROOT, 'apps/api/chibi-gallery', WHO[who], 'anim', name);
const BUTTON = { left: 1, right: 2, up: 4, down: 8, light: 16, heavy: 32, power: 64, guard: 128, throw: 256, punch: 512, kick: 1024 };
const script = (text = '') => text.split(/\s+/).filter(Boolean).map((row) => { const [b, n] = row.split(':'); return [b === '0' ? 0 : b.split('+').reduce((sum, name) => { if (!BUTTON[name]) throw new Error(`no button ${name}`); return sum | BUTTON[name]; }, 0), +n]; });

(async () => {
  if (args[0] === 'bundle') {
    execFileSync(process.env.ESBUILD || 'esbuild', [path.join(__dirname, 'duel-page.ts'), '--bundle', '--format=iife', '--define:import.meta.url=location.href', `--outfile=${PAGE}`, `--alias:three=${ROOT}/apps/web/node_modules/three`, '--log-level=error'], { stdio: 'inherit' });
    return console.log(PAGE);
  }
  const [out, told] = args, board = /\.jpe?g$/.test(out), [W, H] = opt.frame.split('x').map(Number);
  const list = told === 'moves' ? opt.list.split(',') : null, scene = list ? {} : JSON.parse(fs.readFileSync(told, 'utf8'));
  if (!list) Object.assign(scene, { a: script(scene.a), b: script(scene.b) });
  const files = { '/page.js': PAGE, '/a.glb': file(opt.left, 'fight.glb'), '/b.glb': file(opt.right, 'fight.glb'), '/a-moves.glb': opt['moves-left'] ?? file(opt.left, 'moves.glb'), '/b-moves.glb': opt['moves-right'] ?? file(opt.right, 'moves.glb'), '/place.glb': file(opt.place, 'set.glb') };
  const serve = http.createServer((q, r) => {
    if (q.url === '/') return r.setHeader('content-type', 'text/html').end('<body style="margin:0"><div id="s" style="width:100vw;height:100vh"></div><script src="/page.js"></script>');
    const f = files[q.url] ?? (q.url.startsWith('/basis/') ? path.join(ROOT, 'apps/web/public', path.normalize(q.url)) : null);
    if (!f || !fs.existsSync(f)) return r.writeHead(404).end();
    fs.createReadStream(f).pipe(r);
  }).listen(+opt.port);
  const browser = await require('playwright').chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await browser.newPage({ viewport: { width: W, height: H } });
  p.setDefaultTimeout(180000);
  p.on('console', (m) => /GL Driver|GPU stall|404/.test(m.text()) || console.log(m.type(), m.text().slice(0, 800)));
  p.on('pageerror', (e) => console.log('ERROR', e.message));
  await p.goto(`http://localhost:${opt.port}/`);
  await p.evaluate(() => window.ready);
  if (!list) await p.evaluate((s) => window.scene(s), scene);
  const step = board ? +opt.every : 60 / +opt.fps, stills = [];
  const film = board ? null : spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', opt.fps, '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = film && new Promise((k) => film.on('close', k));
  for (const name of list ?? []) {
    const ticks = await p.evaluate(([n, side]) => window.move(n, side), [name, opt.by === 'right' ? 1 : 0]);
    opt.columns = ticks.length;
    let at = 0;
    for (const t of ticks) {
      const { picture, told } = await p.evaluate(([n, s]) => window.go(n, false, s), [t - at, 0.1]);
      stills.push([picture, (at ? '' : name + ' ') + told]);
      at = t;
    }
  }
  if (+opt.from) await p.evaluate(([n, s]) => window.go(n, false, s), [+opt.from, 9]);
  // The last blow is seen slowly, as on the page (`arena.ts`).
  let due = 0, pace = 1;
  for (let t = +opt.from; !list && t < +opt.to; ) {
    due += step * pace;
    const n = Math.floor(due), { picture, told, slow } = await p.evaluate(([n, z, s]) => window.go(n, z, s), [n, !!opt.zones, step / 60]);
    due -= n;
    t += n;
    pace = slow && !board ? 0.35 : 1;
    if (board) stills.push([picture, told]);
    else if (!film.stdin.write(Buffer.from(picture, 'base64'))) await new Promise((k) => film.stdin.once('drain', k));
  }
  film?.stdin.end();
  await done;
  if (board) {
    const w = +opt.width, h = Math.round((w * H) / W), n = +opt.columns;
    await p.setViewportSize({ width: n * w, height: Math.ceil(stills.length / n) * h });
    await p.setContent('<body style="margin:0;background:#000">' + stills.map(([d, name], i) => `<div style="position:absolute;left:${(i % n) * w}px;top:${Math.floor(i / n) * h}px"><img width=${w} height=${h} src="data:image/jpeg;base64,${d}"><b style="position:absolute;left:4px;top:2px;font:11px sans-serif;color:#fff;text-shadow:0 0 3px #000">${name}</b></div>`).join(''));
    await p.waitForTimeout(200);
    await p.screenshot({ path: out, type: 'jpeg', quality: 88 });
  }
  await browser.close();
  serve.close();
  console.log(out);
})().catch((e) => { console.error(e.message); process.exit(1); });
