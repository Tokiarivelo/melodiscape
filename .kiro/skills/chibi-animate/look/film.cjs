/* A film of a figure's moves as the cinema mode shows them, picture by picture: same film every time, however slow the machine. Free tools only (Chromium, ffmpeg).

node film.cjs OUT.mp4 GLB --play entrance,combo,ultimate [--rival GLB] [--detail DETAIL.glb] [--rival-detail DETAIL.glb] [--place SET.glb] [--frame 1280x720] [--fps 24] [--jobs 3] [--dense 2] [--tail 0.6] [--twos 1] [--plain 1]
node film.cjs OUT.jpg ...the same...  [--every 6]                      a storyboard: one picture in `every`, to judge the camera before the film (about 1 s a picture with no graphics card)
--dense 2 draws four pixels for one, then halves the picture: clean outlines, four times slower. For the final film only.

`node look.cjs bundle` first, and after any change under apps/web/src/xr/chibi-*.ts. Each move is filmed by its own browser, `--jobs` at a time, then joined with straight cuts.
Another edit (dissolves, titles, music, a colour table): keep the parts with --keep DIR and see the skill `chibi-cinema` § 7. */
const http = require('http'), fs = require('fs'), os = require('os'), path = require('path'), { spawn, execFileSync } = require('child_process');
const opt = { frame: '1280x720', fps: 24, jobs: 3, dense: 1, tail: 0.6, every: 6, port: 3420 }, args = [];
for (let i = 2; i < process.argv.length; i++) process.argv[i].startsWith('--') ? (opt[process.argv[i].slice(2)] = process.argv[++i]) : args.push(process.argv[i]);
const [out, glb] = args, [W, H] = opt.frame.split('x').map(Number), board = /\.jpe?g$/.test(out), moves = opt.play.split(',');
const PAGE = path.join(os.tmpdir(), 'chibi-look-page.js'), dir = opt.keep || fs.mkdtempSync(path.join(os.tmpdir(), 'chibi-film-'));
fs.mkdirSync(dir, { recursive: true });

async function shoot(move, n) {
  const files = { '/page.js': PAGE, '/m.glb': glb, '/r.glb': opt.rival, '/d.glb': opt.detail, '/e.glb': opt['rival-detail'], '/p.glb': opt.place };
  const serve = http.createServer((q, r) => {
    if (q.url === '/film') { r.setHeader('content-type', 'text/html'); return r.end('<body style="margin:0"><div id="s" style="width:100vw;height:100vh"></div><script>window.film=1</script><script src="/page.js"></script>'); }
    if (!files[q.url]) { r.statusCode = 404; return r.end(); }
    fs.createReadStream(files[q.url]).pipe(r);
  }).listen(+opt.port + n);
  const browser = await require('playwright').chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: +opt.dense });
  p.on('console', (m) => /GL Driver|GPU stall|404/.test(m.text()) || console.log(m.type(), m.text().slice(0, 800)));
  p.on('pageerror', (e) => console.log('ERROR', e.message));
  await p.goto(`http://localhost:${+opt.port + n}/film`);
  await p.evaluate(async ([move, o]) => {
    v.advance(0, false);
    await v.show('/m.glb', 0, o.detail ? '/d.glb' : null);
    if (!o.plain) v.setCinema(true);
    if (o.place && !(await v.setPlace('/p.glb'))) console.log('no place');
    if (o.twos) v.setTwos(true);
    if (o.rival) await v.setRival('/r.glb', 0, o['rival-detail'] ? '/e.glb' : null);
    await v.detailed();
    v.play(v.moves().find((m) => m.kind === 'idle').name);
    for (let i = 0; i < 24; i++) v.advance(0.05, false);
    v.play(move);
  }, [move, opt]);
  const began = Date.now();
  const part = path.join(dir, `${String(n).padStart(2, '0')}-${move}.mp4`), stills = [];
  const film = board ? null : spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', opt.fps, '-i', '-', '-vf', `scale=${W}:${H}:flags=area`, '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', part], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = film && new Promise((k) => film.on('close', k));
  for (let i = 0, after = 0; after <= opt.tail * opt.fps && i < 60 * opt.fps; i++) {
    const keep = !board || i % +opt.every === 0;
    const [picture, t, busy] = await p.evaluate(([s, keep]) => { v.advance(s, keep); return [keep ? document.querySelector('canvas').toDataURL('image/jpeg', 0.96).split(',')[1] : '', v.time(), window.move !== null]; }, [1 / opt.fps, keep]);
    if (!busy) after++;
    if (!keep) continue;
    const bytes = Buffer.from(picture, 'base64');
    if (board) { const f = path.join(dir, `${n}-${String(i).padStart(4, '0')}.jpg`); fs.writeFileSync(f, bytes); stills.push([f, `${move} ${busy ? t.toFixed(2) : 'after'}`]); }
    else if (!film.stdin.write(bytes)) await new Promise((k) => film.stdin.once('drain', k));
  }
  console.log(move, `${((Date.now() - began) / 1000).toFixed(0)} s`);
  film?.stdin.end();
  await done;
  await browser.close();
  serve.close();
  return board ? stills : part;
}

(async () => {
  const parts = [], todo = moves.map((m, n) => [m, n]);
  await Promise.all(Array.from({ length: Math.min(+opt.jobs, todo.length) }, async () => { for (let job; (job = todo.shift()); ) parts[job[1]] = await shoot(...job); }));
  if (board) {
    const stills = parts.flat(), across = 6, w = 320, h = Math.round((w * H) / W);
    const browser = await require('playwright').chromium.launch(), p = await browser.newPage({ viewport: { width: across * w, height: Math.ceil(stills.length / across) * h } });
    await p.setContent('<body style="margin:0;background:#000">' + stills.map(([f, name], i) => `<div style="position:absolute;left:${(i % across) * w}px;top:${Math.floor(i / across) * h}px"><img width=${w} height=${h} src="data:image/jpeg;base64,${fs.readFileSync(f, 'base64')}"><b style="position:absolute;left:4px;top:2px;font:11px sans-serif;color:#fff;text-shadow:0 0 3px #000">${name}</b></div>`).join(''));
    await p.waitForTimeout(300);
    await p.screenshot({ path: out, type: 'jpeg', quality: 90 });
    await browser.close();
  } else {
    const list = path.join(dir, 'parts.txt');
    fs.writeFileSync(list, parts.map((f) => `file '${path.resolve(f)}'`).join('\n'));
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', out], { stdio: 'inherit' });
  }
  if (!opt.keep) fs.rmSync(dir, { recursive: true });
  console.log(out);
})().catch((e) => { console.error(e.message); process.exit(1); });
