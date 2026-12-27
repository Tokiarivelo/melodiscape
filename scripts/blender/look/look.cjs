/* Pictures of models with the materials and the light of the app (Blender's own preview shows neither). No graphics card needed.

ESBUILD=path/to/esbuild NODE_PATH=... node scripts/blender/look/look.cjs OUT.jpg [--models DIR] [--size 640x420] [--time day|sunset|night] [--livery '#d94b3a'] [--columns 3] NAME[:VIEW[:ZOOM[:AIM]]] ...
  VIEW  front34 (default) side rear34 top low front rear under, or x,y,z            ZOOM 1 = the whole model
  AIM   the point looked at, in shares of its size from the middle of its base: 0,0.5,0 (default); 0.4,0.5,0 = towards the nose
  @transit:LINE,U,OFF,Y,AU,AOFF,AY,T   the metro (LINE 0..) or the cable car (9) of a city in place: eye and aim along, across and above the first
                station (or from the lower terminal), song time T
  @town=ID:X,Y,Z,AX,AY,AZ[:SECONDS]   a whole world of the store (living-city, ...) as the Walk view draws it: eye and aim in plate units
  @seat=KIND:YAW,PITCH,FOV[,X,Y,Z][:T]   a vehicle from its seat (car train cable balloon heli plane boat sub bathy diver zeppelin saucer galleon, or one of FLYER_KINDS in ride-seats.ts): head turned to the right and up (degrees), eye
                moved forward, up and right (metres); KIND from `ride-cabins.ts`
  @deck=KIND:YAW,PITCH,FOV,X,Z   the same cabin, standing at the free place nearest to X, Z (metres; `cabin-decks.json`)
  @town=ID/ROUTE/SHOT:YAW,PITCH[:SECONDS]   the same world from a vehicle (car, metro-A, cable, balloon, heli, plane, boat, ...-1; tour-0 to tour-2 in a world without a town): SHOT `seat`, or a
                shot of `ride-shots.ts` (front, chase, window, burner, ...). Several of one world in one call share its loading.
  @town=ID/KIND-SLOT/follow:AHEAD,UP,SIDE[:SECONDS]   something that drives in that world (car-3, bicycle-0) or stands or flies there (magic_tree-2, dragon-0), seen from beside it (metres)
  @town=ID/zoo/estate:X,Y,Z,AX,AY,AZ[:SECONDS]   the zoo or the funfair (fair) seen from its gate: metres aside, up and inward
  --cards FILE.webp   the portraits of the trees for the distance (`tree-cards.ts`): run it again after any change of a tree
Each NAME is `NAME.glb` in DIR (default apps/web/public/models); NAME~1 and NAME~2: as drawn from the middle distance and from afar. */
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os'), { execFileSync } = require('child_process');
const argv = process.argv.slice(2), opt = { size: '640x420', time: 'day', livery: '#d94b3a', columns: 3 }, args = [];
for (let i = 0; i < argv.length; i++) argv[i].startsWith('--') ? (opt[argv[i].slice(2)] = argv[++i]) : args.push(argv[i]);
const ROOT = path.resolve(__dirname, '../../..'), PUBLIC = path.join(ROOT, 'apps/web/public'), DIR = opt.models || path.join(PUBLIC, 'models'), [W, H] = opt.size.split('x').map(Number);
const VIEWS = { front34: [0.8, 0.38, 0.8], side: [0, 0.12, 1], rear34: [-0.8, 0.38, 0.8], top: [0.01, 1, 0.01], low: [0.8, 0.04, 0.7], front: [1, 0.1, 0], rear: [-1, 0.1, 0], under: [0.6, -0.45, 0.8] };
(async () => {
  const js = path.join(os.tmpdir(), `model-look-${process.pid}.js`);
  execFileSync(process.env.ESBUILD || 'esbuild', [path.join(__dirname, 'page.ts'), '--bundle', '--format=iife', `--outfile=${js}`, `--alias:three=${ROOT}/apps/web/node_modules/three`, `--alias:@=${ROOT}/apps/web/src`, '--log-level=error', '--define:process.env.NODE_ENV="production"'], { stdio: 'inherit' });
  const serve = http.createServer((q, r) => {
    const u = q.url.split('?')[0], f = u === '/' ? null : u === '/page.js' ? js : u.startsWith('/template/') ? path.join(ROOT, 'apps/api/music_world/templates/infrastructure/featured', path.basename(u)) : u.startsWith('/models/') ? path.join(DIR, path.basename(u)) : path.join(PUBLIC, path.normalize(u));
    if (u === '/') return r.end('<!doctype html><body style="margin:0;overflow:hidden"><script src="/page.js"></script>');
    if (!fs.existsSync(f)) { r.statusCode = 404; return r.end(); }
    fs.createReadStream(f).pipe(r);
  }).listen(0);
  await new Promise((k) => serve.once('listening', k));
  const b = await require('playwright').chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: W, height: H } });
  p.on('console', (m) => /GL Driver|GPU stall|404/.test(m.text()) || console.log(m.type(), m.text().slice(0, 1800)));
  p.on('pageerror', (e) => console.log('ERROR', e.message));
  await p.goto(`http://localhost:${serve.address().port}/`);
  if (opt.cards) { // the far trees: node look.cjs --cards apps/web/public/textures/tree-cards.webp
    fs.writeFileSync(opt.cards, Buffer.from((await p.evaluate(() => cards(512))).split(',')[1], 'base64'));
    await b.close();
    serve.close();
    return fs.unlinkSync(js);
  }
  const shots = [];
  for (const a of args.slice(1)) {
    const [name, view = 'front34', zoom = '1', aim = '0,0.5,0'] = a.split(':');
    console.log(await p.evaluate((x) => draw(...x), [name, opt.time, VIEWS[view] || view.split(',').map(Number), +zoom, aim.split(',').map(Number), opt.livery]));
    shots.push([name, (await p.screenshot({ type: 'jpeg', quality: 92 })).toString('base64')]);
  }
  const n = Math.min(+opt.columns, shots.length);
  await p.setViewportSize({ width: n * W, height: Math.ceil(shots.length / n) * H });
  await p.setContent('<body style="margin:0;background:#000">' + shots.map(([t, d], i) => `<div style="position:absolute;left:${(i % n) * W}px;top:${Math.floor(i / n) * H}px"><img width=${W} src="data:image/jpeg;base64,${d}"><b style="position:absolute;left:6px;top:4px;color:#fff;font:13px sans-serif;text-shadow:0 0 3px #000">${t}</b></div>`).join(''));
  await p.waitForTimeout(200);
  await p.screenshot({ path: args[0], type: 'jpeg', quality: 88 });
  await b.close();
  serve.close();
  fs.unlinkSync(js);
})();
