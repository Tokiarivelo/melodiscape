#!/usr/bin/env node
/**
 * Opens a page of a production build under the security rule of the site (the Content-Security-Policy of `infra/Caddyfile`), which neither `next dev` nor `next start` sends, and
 * prints what it blocks: a thing that works here and not online is most often that. Exit code 1 when something is blocked. About 40 s.
 *   MW_CHROMIUM=/usr/bin/google-chrome-stable node apps/web/scripts/csp-check.mjs [picture.jpg] [--base=http://localhost:3105] [--path=/play/demo] [--wait=30] [--swap=/basis/x.js:local-file]
 */
import { readFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const args = process.argv.slice(2);
const opt = (k, d) => args.find((a) => a.startsWith(`--${k}=`))?.slice(k.length + 3) ?? d;
const picture = args.find((a) => !a.startsWith('--'));
const rule = readFileSync(new URL('../../../infra/Caddyfile', import.meta.url), 'utf8').match(/Content-Security-Policy "([^"]+)"/)[1];
const browser = await chromium.launch({
  executablePath: process.env.MW_CHROMIUM,
  args: [`--use-angle=${process.env.MW_ANGLE ?? 'vulkan'}`, '--enable-features=Vulkan', '--ignore-gpu-blocklist', '--enable-gpu', '--autoplay-policy=user-gesture-required'],
});
const page = await browser.newPage({ viewport: { width: 960, height: 540 }, locale: 'en-US' });
const blocked = [];
page.on('pageerror', (e) => blocked.push(String(e).slice(0, 220)));
page.on('console', (m) => { if (/Content.Security.Policy/i.test(m.text())) blocked.push(m.text().slice(0, 220)); });
await page.route('**/*', async (route) => {
  if (route.request().resourceType() !== 'document') return route.continue();
  const answer = await route.fetch();
  return route.fulfill({ response: answer, headers: { ...answer.headers(), 'content-security-policy': rule } });
});
const [swapped, by] = opt('swap', '').split(':');
if (swapped) await page.route(`**${swapped}`, (route) => route.fulfill({ body: readFileSync(by), contentType: 'text/javascript' }));
await page.goto(opt('base', 'http://localhost:3105') + opt('path', '/play/demo'), { waitUntil: 'load' });
await page.getByRole('button', { name: 'Skip' }).click({ timeout: 6000 }).catch(() => undefined);
await page.waitForTimeout(Number(opt('wait', '30')) * 1000);
if (picture) await page.screenshot({ path: picture, type: 'jpeg', quality: 90 });
await browser.close();
console.log(blocked.length ? `blocked (${blocked.length}):\n${[...new Set(blocked)].join('\n')}` : 'nothing blocked');
process.exit(blocked.length ? 1 : 0);
