/** Bakes the clouds of `public/sky/clouds-*.webp` with a real march through their volume (no graphics card needed).
 *  node scripts/sky/clouds.cjs OUTDIR [WIDTH=4096] [NAME...]   `cumulus 2048` = the small clouds of `cumulus.glsl`, one a cell; needs noise.raw (python scripts/sky/noise.py OUTDIR/noise.raw) */
const fs = require('node:fs'), path = require('node:path'), http = require('node:http');
/** cover: share of the sky; thick: km; dense: how opaque; veil: ice clouds; sun: height in degrees. The sun always stands at azimuth -90 degrees (-z). */
const SKIES = {
  'fair-high': { cover: 0.47, thick: 1.6, dense: 10, veil: 0.22, sun: 42, seed: 1 },
  'fair-low': { cover: 0.45, thick: 1.4, dense: 7, veil: 0.6, sun: 7, seed: 2 },
  'broken-high': { cover: 0.58, thick: 2.4, dense: 10, veil: 0.3, sun: 42, seed: 3 },
  'broken-low': { cover: 0.56, thick: 2, dense: 8, veil: 0.7, sun: 7, seed: 4 },
  'heavy': { cover: 1.35, thick: 3, dense: 9, veil: 0, sun: 50, seed: 5 },
  'cumulus': { file: 'cumulus.glsl', cover: 0, thick: 0, dense: 0, veil: 0, sun: 42, seed: 0 },
};
(async () => {
  const [out, width = '4096', ...only] = process.argv.slice(2), W = +width, H = W / 4, TILE = 256;
  const noise = path.join(out, 'noise.raw');
  const serve = http.createServer((q, r) => (q.url === '/noise' ? fs.createReadStream(noise).pipe(r) : r.end('<canvas></canvas>'))).listen(0);
  await new Promise((k) => serve.once('listening', k));
  const b = await require('playwright').chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage();
  p.on('console', (m) => /GL Driver|GPU stall/.test(m.text()) || console.log(m.text().slice(0, 900)));
  await p.goto(`http://localhost:${serve.address().port}/`);
  for (const name of only.length ? only : Object.keys(SKIES)) {
    const t = Date.now(), s = SKIES[name], glsl = fs.readFileSync(path.join(__dirname, s.file ?? 'clouds.glsl'), 'utf8');
    const url = await p.evaluate(async ({ glsl, s, W, H, TILE }) => {
      const c = document.createElement('canvas'); c.width = TILE; c.height = TILE;
      const g = c.getContext('webgl2', { preserveDrawingBuffer: true, alpha: false }), pr = g.createProgram();
      for (const [k, src] of [[g.VERTEX_SHADER, '#version 300 es\nin vec2 p; void main() { gl_Position = vec4(p, 0, 1); }'], [g.FRAGMENT_SHADER, glsl.replace('gl_FragCoord.xy / uSize', '(gl_FragCoord.xy + uAt) / uSize').replace('uniform vec2 uSize;', 'uniform vec2 uSize, uAt;')]]) {
        const sh = g.createShader(k); g.shaderSource(sh, src); g.compileShader(sh);
        if (!g.getShaderParameter(sh, g.COMPILE_STATUS)) console.log(g.getShaderInfoLog(sh));
        g.attachShader(pr, sh);
      }
      g.linkProgram(pr); g.useProgram(pr);
      g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
      g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
      g.bindTexture(g.TEXTURE_3D, g.createTexture());
      g.texImage3D(g.TEXTURE_3D, 0, g.RGBA8, 128, 128, 128, 0, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(await (await fetch('/noise')).arrayBuffer()));
      g.generateMipmap(g.TEXTURE_3D); g.texParameteri(g.TEXTURE_3D, g.TEXTURE_MIN_FILTER, g.LINEAR);
      const u = (n) => g.getUniformLocation(pr, n), e = (s.sun * Math.PI) / 180;
      g.uniform2f(u('uSize'), W, H); g.uniform3f(u('uSun'), 0, Math.sin(e), -Math.cos(e));
      for (const [k, v] of [['uCover', s.cover], ['uThick', s.thick], ['uDense', s.dense], ['uVeil', s.veil], ['uSeed', s.seed]]) g.uniform1f(u(k), v);
      const all = document.createElement('canvas'); all.width = W; all.height = H;
      const x = all.getContext('2d');
      for (let i = 0; i < W; i += TILE) for (let j = 0; j < H; j += TILE) {
        g.uniform2f(u('uAt'), i, j); g.drawArrays(g.TRIANGLES, 0, 3); x.drawImage(c, i, H - j - TILE);
        await new Promise((r) => setTimeout(r));
      }
      return all.toDataURL('image/webp', 0.9);
    }, { glsl, s, W, H, TILE });
    fs.writeFileSync(path.join(out, `clouds-${name}.webp`), Buffer.from(url.split(',')[1], 'base64'));
    console.log(name, `${((Date.now() - t) / 1000).toFixed(0)} s`, `${(fs.statSync(path.join(out, `clouds-${name}.webp`)).size / 1024).toFixed(0)} KB`);
  }
  await b.close(); serve.close();
})();
