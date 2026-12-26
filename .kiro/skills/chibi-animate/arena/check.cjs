/* The arena page tested as the public host serves it (strict content policy), on a desktop and on a phone, then timed on a processor four times slower.

node check.cjs DIR OUT_PREFIX [--perf]        DIR: what build.py wrote. Writes OUT_PREFIXd1.png, d2, d3 (cinema), m1, m2, m3 and prints what must be read:
  dressed [bad hidden, own disabled, page width, window width, buttons under 44 px]  ->  [true, false, W, W, 0]        `ERR` lines and "content policy" lines must not exist. */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs');
const [, , DIR, OUT, PERF] = process.argv, PORT = 8147;
const TYPES = { html: 'text/html', js: 'text/javascript', jpg: 'image/jpeg' };
const POLICY = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data: blob:; connect-src 'self'";
const ready = (p) => p.waitForFunction(() => document.querySelector('#load').hidden, null, { timeout: 60000 });

async function look(b, w, h, n, who, rival) {
  const p = await b.newPage({ viewport: { width: w, height: h }, isMobile: n === 'm', hasTouch: n === 'm' });
  p.on('pageerror', (e) => console.log(n, 'ERR', e.message));
  p.on('console', (m) => /GL Driver|GPU stall|fonts/.test(m.text()) || (m.type() === 'error' && console.log(n, m.text().slice(0, 250))));
  await p.goto(`http://localhost:${PORT}/#${who}`, { waitUntil: 'domcontentloaded' });
  await ready(p);
  await p.waitForTimeout(900);
  await p.selectOption('#rival', rival);
  await ready(p);
  if ((await p.inputValue('#rival')) !== rival) console.log(n, 'ERR the opponent did not come');
  await p.evaluate(() => arena.pose('power_1', 1.3));
  await p.waitForTimeout(500);
  await p.screenshot({ path: OUT + n + '1.png' });
  await p.selectOption('#s-top', 'rivotra');
  await p.waitForTimeout(300);
  await p.selectOption('#s-hat', n === 'd' ? 'jiro' : 'feo');
  await p.evaluate(() => { const c = document.querySelectorAll('#slots input')[2]; c.value = '#2f7a52'; c.dispatchEvent(new Event('change')); });
  await p.waitForTimeout(1500);
  await p.evaluate(() => arena.pose('idle', 0));
  await p.waitForTimeout(500);
  console.log(n, 'dressed', await p.evaluate(() => [document.querySelector('#bad').hidden, document.querySelector('#own').disabled, document.documentElement.scrollWidth, innerWidth,
    [...document.querySelectorAll('button,select')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).length]));
  await p.screenshot({ path: OUT + n + '2.png', fullPage: true });
  await p.click('#ways button:nth-child(2)');
  await p.waitForTimeout(800);
  console.log(n, await p.evaluate(() => [document.querySelector('#title').textContent, document.querySelector('#say').textContent]));
  if ((await p.isChecked('#cinema')) !== (n === 'd')) console.log(n, 'ERR the cinema mode is on for a large screen with a mouse, off on a phone');
  await p.evaluate(() => { const c = document.querySelector('#cinema'); c.checked || c.click(); arena.pose('ultimate', 1); });
  await p.evaluate(() => arena.detailed());
  console.log(n, 'place', await p.evaluate(async () => [document.querySelector('#place').options.length, await arena.setPlace(document.querySelector('#place').value === 'own' ? 'landy/set.glb' : null)]));
  await p.waitForTimeout(1500);
  await p.screenshot({ path: OUT + n + '3.png' });
  console.log(n, 'cinema', await p.evaluate(() => [document.querySelector('#cinema').checked, document.querySelector('#paced').hidden, document.documentElement.scrollWidth, innerWidth]));
  await p.click('#who button:nth-child(1)');
  await ready(p);
  console.log(n, 'switched', await p.evaluate(() => [document.querySelector('#rival').value, document.querySelector('#own').disabled]));
}

async function time(b) {
  const p = await b.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  await p.addInitScript(() => {
    window.ms = []; window.calls = 0;
    const next = requestAnimationFrame.bind(window);
    window.requestAnimationFrame = (f) => next((t) => { const a = performance.now(); f(t); ms.push(performance.now() - a); });
    for (const n of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) { const o = WebGL2RenderingContext.prototype[n]; WebGL2RenderingContext.prototype[n] = function (...a) { calls++; return o.apply(this, a); }; }
  });
  const c = await p.context().newCDPSession(p);
  for (const [who, rival] of [['landy', 'sakamanga'], ['vavahady', 'feo'], ['ravinala', 'jiro']]) {
    await p.goto('about:blank');
    await p.goto(`http://localhost:${PORT}/#${who}`);
    await ready(p);
    await p.selectOption('#rival', rival);
    await ready(p);
    await c.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    for (const m of ['power_1', 'ultimate']) {
      await p.evaluate((m) => { ms.length = 0; calls = 0; arena.play(m); }, m);
      await p.waitForTimeout(7000);
      console.log(who, rival, m, await p.evaluate(() => { const a = ms.filter((x) => x > 0.3).sort((x, y) => x - y), q = (k) => +(a[Math.floor(a.length * k)] || 0).toFixed(1); return { frames: a.length, median: q(0.5), p95: q(0.95), drawsPerFrame: Math.round(calls / a.length), triangles: arena.triangles() }; }));
    }
    await c.send('Emulation.setCPUThrottlingRate', { rate: 1 });
  }
}

(async () => {
  const s = http.createServer((q, r) => {
    const f = DIR + (q.url === '/' ? '/index.html' : q.url.split('?')[0]);
    if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'content-security-policy': POLICY, 'content-type': TYPES[f.split('.').pop()] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(r);
  }).listen(PORT);
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  if (PERF) await time(b);
  else await Promise.all([look(b, 1280, 860, 'd', 'landy', 'sakamanga'), look(b, 390, 844, 'm', 'sakamanga', 'landy')]);
  await b.close();
  s.close();
})().catch((e) => { console.log(e.message); process.exit(1); });
