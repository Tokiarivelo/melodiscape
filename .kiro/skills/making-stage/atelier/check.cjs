/* node check.cjs OUT_DIR thumbs [ID ...]     each thing made in the page; its picture goes to OUT_DIR/vignettes/ID.jpg
   node check.cjs OUT_DIR page PREFIX         desktop and phone pictures of the page, errors, width; plays, seeks and takes a song of one's own
   --port N for several at once. No graphics card (SwiftShader): about 5 s a thing. */
const http = require('http'), fs = require('fs'), path = require('path');
const argv = process.argv.slice(2), p0 = argv.indexOf('--port'), PORT = p0 < 0 ? 3611 : +argv.splice(p0, 2)[1], [DIR, what, ...rest] = argv;
(async () => {
  // as the host serves it, WebAssembly refused
  if (what === 'page' && !rest.length) rest.push(path.join(DIR, '..', 'page'));
  const POLICY = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data: blob:; media-src 'self' data: blob:; connect-src 'self'";
  const serve = http.createServer((q, r) => {
    const f = path.join(DIR, path.normalize(q.url.split('?')[0] === '/' ? '/index.html' : q.url.split('?')[0]));
    if (!fs.existsSync(f)) { r.statusCode = 404; return r.end(); }
    if (f.endsWith('.html')) r.setHeader('content-type', 'text/html; charset=utf-8');
    r.setHeader('content-security-policy', POLICY);
    fs.createReadStream(f).pipe(r);
  }).listen(PORT);
  const browser = await require('playwright').chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
  const open = async (options, hash = '') => {
    const p = await (await browser.newContext(options)).newPage();
    p.on('console', (m) => m.type() === 'error' && !/ERR_|GL Driver|404/.test(m.text()) && console.log('CONSOLE', m.text().slice(0, 600)));
    p.on('pageerror', (e) => console.log('ERROR', e.stack.slice(0, 900)));
    await p.goto(`http://localhost:${PORT}/${hash}`, { waitUntil: 'domcontentloaded' });
    await p.waitForFunction(() => atelier.state().ready, null, { timeout: 120000 });
    return p;
  };
  if (what === 'thumbs') {
    const p = await open({ viewport: { width: 480, height: 460 } });
    await p.addStyleTag({ content: '#told,#bar,#wait{visibility:hidden}#stage{height:360px!important;min-height:0!important;width:480px}' });
    fs.mkdirSync(path.join(DIR, 'vignettes'), { recursive: true });
    for (const { id, kind } of await p.evaluate(() => atelier.items)) {
      if (rest.length && !rest.includes(id)) continue;
      const from = Date.now();
      await p.evaluate(([id, k]) => atelier.open(id, k), [id, kind !== 'chibi' ? 0.8 : { ondin: 0.55, tany: 0.67 }[id] ?? 0.62]);
      if (!(await p.evaluate(() => atelier.state().ready))) { console.log('NOT READ', id); continue; }
      await p.waitForTimeout(700);
      await p.screenshot({ path: path.join(DIR, 'vignettes', `${id}.jpg`), type: 'jpeg', quality: 86, clip: kind === 'chibi' ? { x: 24, y: 32, width: 432, height: 296 } : { x: 0, y: 0, width: 480, height: 360 } });
      console.log(id, Date.now() - from, 'ms');
    }
  } else {
    for (const [name, options] of [['desktop', { viewport: { width: 1280, height: 800 } }], ['phone', { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }]]) {
      const p = await open(options, rest[1] ? '#' + rest[1] : '');
      await p.waitForTimeout(1200);
      await p.screenshot({ path: `${rest[0]}-${name}-1.jpg`, type: 'jpeg', quality: 85 });
      console.log(name, 'width', await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]));
      await p.click('#play');
      await p.waitForFunction(() => atelier.state().playing, null, { timeout: 60000 });
      await p.waitForTimeout(1500);
      console.log(name, JSON.stringify(await p.evaluate(() => atelier.state())));
      await p.evaluate(() => atelier.at(40));
      await p.waitForTimeout(1500);
      await p.screenshot({ path: `${rest[0]}-${name}-2.jpg`, type: 'jpeg', quality: 85 });
      console.log(name, JSON.stringify(await p.evaluate(() => atelier.state())));
      if (name === 'desktop') {
        const rate = 22050, wav = Buffer.alloc(44 + rate * 60);  // clicks at 100 a minute, 30 s
        wav.write('RIFF', 0); wav.writeUInt32LE(36 + rate * 60, 4); wav.write('WAVEfmt ', 8); wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22);
        wav.writeUInt32LE(rate, 24); wav.writeUInt32LE(rate * 2, 28); wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34); wav.write('data', 36); wav.writeUInt32LE(rate * 60, 40);
        for (let i = 0; i < rate * 30; i++) wav.writeInt16LE(Math.round(20000 * Math.exp(-(i % (rate * 0.6)) / 900) * Math.sin(i * 0.05)), 44 + i * 2);
        await p.setInputFiles('#own', { name: 'essai.wav', mimeType: 'audio/wav', buffer: wav });
        await p.waitForFunction(() => atelier.state().playing, null, { timeout: 60000 });
        console.log(await p.textContent('#song'));
      }
      await p.evaluate(() => { document.querySelector('#play').click(); for (const i of document.images) i.loading = 'eager'; });
      await p.waitForTimeout(1500);
      await p.screenshot({ path: `${rest[0]}-${name}-all.jpg`, type: 'jpeg', quality: 80, fullPage: true });
      await p.close();
    }
  }
  await browser.close();
  serve.close();
})().catch((e) => { console.error(e.stack); process.exit(1); });
