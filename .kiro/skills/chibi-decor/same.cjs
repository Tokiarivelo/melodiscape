/* Two versions of a set drawn by the code of the site, compared point by point: from the side as in a duel, then from all round as on /chibi.
node same.cjs BEFORE.glb AFTER.glb [BOARD.jpg] [--port 3460]      (ESBUILD and NODE_PATH as scripts/blender/tools/env.sh tells them)
Prints for each view how far the colours are in the mean (0-255) and the share of the points that plainly differ. BOARD: before, after, and what differs four times stronger. */
const http = require('http'), fs = require('fs'), path = require('path'), { buildSync } = require(path.join(process.env.PACK_MODULES, 'esbuild'));
const ROOT = path.resolve(__dirname, '../../..'), args = process.argv.slice(2), at = args.indexOf('--port'), port = at < 0 ? 3460 : +args.splice(at, 2)[1], PLAIN = 24;
const PAGE = `
import { NeutralToneMapping, PerspectiveCamera, Scene, WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { ChibiSet, SET_REACH } from '${ROOT}/apps/web/src/xr/chibi-set';
const W = 960, H = 540, renderer = new WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.toneMapping = NeutralToneMapping;
const views = { 'duel': [0, 0.62, 3.6, 30], 'duel, near': [0, 0.5, 2.2, 30], 'duel, left end': [-2.4, 0.62, 3.2, 30], 'duel, right end': [2.4, 0.62, 3.2, 30] };
for (const a of [0, 60, 120, 180, 240, 300]) views['round ' + a] = [4.7 * Math.sin(a * Math.PI / 180), 1.1, 4.7 * Math.cos(a * Math.PI / 180), 30, 0];
window.ready = (async () => {
  const seen = [];
  for (const url of ['/0.glb', '/1.glb']) {
    const set = await ChibiSet.load(url, new GLTFLoader()), scene = new Scene();
    if (!set) throw new Error('not a set: ' + url);
    scene.add(set.group); set.fit(1); set.sharpen(H / 2);
    seen.push(Object.entries(views).map(([name, [x, y, z, fov, to = x]]) => {
      const camera = new PerspectiveCamera(fov, W / H, 0.1, SET_REACH);
      camera.position.set(x, y, z); camera.lookAt(to, 0.5, 0);
      renderer.render(scene, camera);
      const ink = Object.assign(document.createElement('canvas'), { width: W, height: H }).getContext('2d');
      ink.drawImage(renderer.domElement, 0, 0);
      return { name, ink, told: renderer.info.render.triangles + ' / ' + renderer.info.render.calls };
    }));
  }
  const rows = seen[0].map((a, i) => {
    const b = seen[1][i], [p, q] = [a, b].map((s) => s.ink.getImageData(0, 0, W, H)), d = new ImageData(W, H);
    let sum = 0, off = 0;
    for (let k = 0; k < p.data.length; k += 4) {
      let most = 0;
      for (let c = 0; c < 3; c++) { const far = Math.abs(p.data[k + c] - q.data[k + c]); sum += far; most = Math.max(most, far); d.data[k + c] = Math.min(255, 4 * far); }
      d.data[k + 3] = 255; if (most > ${PLAIN}) off++;
    }
    const gap = Object.assign(document.createElement('canvas'), { width: W, height: H }); gap.getContext('2d').putImageData(d, 0, 0);
    document.body.append(a.ink.canvas, b.ink.canvas, gap);
    return { name: a.name, mean: sum / (W * H * 3), off: off / (W * H), before: a.told, after: b.told };
  });
  return rows;
})();`;
const js = buildSync({ stdin: { contents: PAGE, resolveDir: path.join(ROOT, 'apps/web'), loader: 'ts' }, bundle: true, write: false, format: 'iife', alias: { three: path.join(ROOT, 'apps/web/node_modules/three') }, logLevel: 'error' }).outputFiles[0].text;
(async () => {
  const serve = http.createServer((q, r) => {
    if (q.url === '/') return r.setHeader('content-type', 'text/html').end('<body style="margin:0;display:grid;grid-template-columns:repeat(3,960px)"><script src="/page.js"></script>');
    if (q.url === '/page.js') return r.end(js);
    const f = { '/0.glb': args[0], '/1.glb': args[1] }[q.url];
    return f ? fs.createReadStream(f).pipe(r) : r.writeHead(404).end();
  }).listen(port);
  const browser = await require('playwright').chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await browser.newPage({ viewport: { width: 2880, height: 540 } });
  p.on('pageerror', (e) => console.log('ERROR', e.message));
  await p.goto(`http://localhost:${port}/`);
  for (const { name, mean, off, before, after } of await p.evaluate(() => window.ready)) console.log(`  ${name.padEnd(16)} ${mean.toFixed(2)} of 255, ${(100 * off).toFixed(2)} % plainly; triangles / draws ${before} to ${after}`);
  if (args[2]) await p.screenshot({ path: args[2], fullPage: true, type: 'jpeg', quality: 85 });
  await browser.close(); serve.close();
})().catch((e) => { console.error(e.message); process.exit(1); });
