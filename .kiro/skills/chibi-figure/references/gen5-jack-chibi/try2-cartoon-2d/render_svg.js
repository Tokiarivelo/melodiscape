const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [svgPath, pngPath] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 900, height: 1200 }, deviceScaleFactor: 1 });
  await p.setContent(`<html><body style="margin:0">${fs.readFileSync(svgPath, 'utf8')}</body></html>`);
  await p.screenshot({ path: pngPath, clip: { x: 0, y: 0, width: 900, height: 1200 } });
  await b.close();
})();
