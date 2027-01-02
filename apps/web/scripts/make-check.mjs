#!/usr/bin/env node
/**
 * The play page making a character or an object (`?make=`), looked at in a real browser without the API: the public cast is served from the gallery folder.
 *   node apps/web/scripts/make-check.mjs OUT_PREFIX desktop|phone MAKE [MAKE…]        MAKE: world, chibi, chibi:gen11-feo, object:castle…
 * For each: the page before the song, then ten seconds after Play; prints the page width, what covers the stage and the errors. Env: MW_BASE (default :3125), MW_LOCALE.
 */
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";

const { chromium } = createRequire(import.meta.url)("playwright");
const [out, size, ...makes] = process.argv.slice(2);
const base = process.env.MW_BASE ?? "http://localhost:3125";
const gallery = new URL("../../api/chibi-gallery/", import.meta.url).pathname;
const members = readdirSync(gallery).sort((a, b) => a.localeCompare(b, "en", { numeric: true })).flatMap((id) => {
  const file = join(gallery, id, "manifest.json");
  const told = existsSync(file) ? JSON.parse(readFileSync(file, "utf8")) : {};
  const version = told.versions?.find((v) => v.id === told.cast?.version);
  if (!version || told.cast.only) return [];
  const at = (name) => (name ? `/api/chibi/cast/${id}/${name}` : null);
  return [{ id, title: told.title, modelUrl: at(version.model), yaw: version.yaw ?? 0, detailUrl: at(version.detail), placeUrl: at(version.place), portraitUrl: at(told.cast.portrait) }];
});
const phone = size === "phone";
const browser = await chromium.launch({ args: ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"] });
for (const make of makes) {
  const page = await browser.newPage({ viewport: phone ? { width: 390, height: 844 } : { width: 1280, height: 760 }, isMobile: phone, hasTouch: phone, locale: "fr-FR" });
  await page.context().addCookies([{ name: "mw_locale", value: process.env.MW_LOCALE ?? "fr", url: base }]);
  page.on("console", (m) => m.type() === "error" && process.env.MW_LOUD && console.log(m.text().slice(0, 300)));
  page.on("pageerror", (e) => console.log(make, "ERR", e.message.slice(0, 300)));
  await page.route("**/api/chibi/cast**", (route) => {
    const path = new URL(route.request().url()).pathname.replace("/api/chibi/cast", "").slice(1);
    if (!path) return route.fulfill({ json: { members } });
    const [id, name] = path.split("/");
    if (!name) return route.abort();
    const version = JSON.parse(readFileSync(join(gallery, id, "manifest.json"), "utf8")).cast.version;
    return route.fulfill({ path: join(gallery, id, version, name) });
  });
  await page.goto(`${base}/play/demo${make === "world" ? "" : `?make=${make}`}`, { waitUntil: "domcontentloaded", timeout: 60000 });
  const name = make.replace(/\W+/g, "-");
  const stage = page.locator('[role="img"][aria-label^="Scène"]');
  if (make !== "world") {
    await stage.waitFor({ timeout: 60000 });
    await page.waitForFunction(() => !document.querySelector('[aria-busy="true"]'), null, { timeout: 60000 }).catch(() => console.log(make, "ERR never ready"));
  }
  await page.waitForTimeout(make === "world" ? 15000 : 1500);
  await page.screenshot({ path: `${out}-${size}-${name}-0.png` });
  await page.getByRole("button", { name: "Passer" }).click({ timeout: 1000 }).catch(() => undefined);
  await page.getByRole("button", { name: "Lecture", exact: true }).click({ timeout: 10000 }).catch((e) => console.log(make, "no play button", e.message.slice(0, 80)));
  await page.waitForTimeout(Number(process.env.MW_PLAY ?? 10) * 1000);
  await page.mouse.move(200, 300);
  await page.screenshot({ path: `${out}-${size}-${name}-1.png` });
  console.log(make, await page.evaluate(() => [innerWidth, document.documentElement.scrollWidth, document.documentElement.style.getPropertyValue("--mw-dock-h"), location.search]));
  await page.close();
}
await browser.close();
