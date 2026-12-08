#!/usr/bin/env node
/**
 * Screenshots of the world in the Walk view, at eye height, from poses you choose: the check every authored model,
 * material or template change must pass (skill `blender-3d-models` § In-app look).
 *
 * Needs a running `next dev` (port 3001 or `pnpm -C apps/web exec next dev -p 3125`) and the API.
 *   MW_ANGLE=vulkan node apps/web/scripts/walk-shots.mjs <url> <out-prefix> [playSeconds] [posesJson]
 *   e.g. node apps/web/scripts/walk-shots.mjs "http://localhost:3001/play/demo?template=<store id>" /tmp/mw/w 25 \
 *        '[{"x":-14,"z":-35,"yaw":0.3,"pitch":0.3},{"x":10,"z":-20,"yaw":2.4,"pitch":0.3}]'
 *
 * Poses are walk poses in world metres (the anchor centre is (0, -35)); yaw 0 looks toward -z, pitch is radians above
 * the horizon. `MW_ANGLE=vulkan` (or `gl`) uses the real GPU: about 30 s per run instead of minutes with swiftshader, and
 * the image matches what the user sees. Env: `W`, `H` (viewport, default 960x540), `SETTLE` (ms after each pose),
 * `MW_HIDE` (mesh name regex: one more shot per pose with those meshes hidden, e.g. `shadow-catcher`),
 * `MW_NO_KTX2=1` (JPG textures only, for a KTX2 A/B), `MW_SKY` (time of day and weather, JSON, see below).
 * The song lasts ~57 s and the world resets after it: keep `playSeconds` + poses under ~50 s.
 */
import { homedir } from "node:os";
import { join } from "node:path";
import { chromium } from "playwright-core";

const [url, prefix, playArg, posesArg] = process.argv.slice(2);
if (!url || !prefix) {
  console.error("usage: walk-shots.mjs <url> <out-prefix> [playSeconds] [posesJson]");
  process.exit(2);
}
const playSeconds = Number(playArg ?? 25);
const poses = JSON.parse(posesArg ?? '[{"yaw":0,"pitch":0.3}]');
const angle = process.env.MW_ANGLE ?? "vulkan";
const executablePath =
  process.env.MW_CHROMIUM ?? join(homedir(), ".cache/ms-playwright/chromium-1248/chrome-linux64/chrome");

const browser = await chromium.launch({
  executablePath,
  args: [`--use-angle=${angle}`, "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--enable-gpu", "--no-sandbox", "--autoplay-policy=no-user-gesture-required"],
});
const page = await browser.newPage({ locale: "en-US", viewport: { width: Number(process.env.W ?? 960), height: Number(process.env.H ?? 540) } });
page.on("console", (m) => {
  if (/error|shader|WebGL/i.test(m.text())) console.log("console:", m.text().slice(0, 600));
});
// MW_NO_KTX2=1: block the KTX2 textures, so the JPG fallback is shot (A/B of 15-render-quality task 4.1b).
if (process.env.MW_NO_KTX2) await page.route("**/*.ktx2", (route) => route.fulfill({ status: 404, body: "" }));
await page.goto(url, { waitUntil: "load" });
await page.waitForTimeout(12000);
// Buttons by visible text or accessible name (icon buttons of the player bar), in English or French; a DOM click works
// under overlays. The page opens in English (headless Chromium otherwise takes the system language).
const click = (names) =>
  page.evaluate((names) => {
    const label = (x) => `${x.textContent.trim()} ${x.getAttribute("aria-label") ?? ""}`;
    const all = [...document.querySelectorAll("button")];
    // An exact accessible name first: "Play" must not hit "Play with the notes".
    const b = all.find((x) => names.includes(x.getAttribute("aria-label")?.trim() ?? "") || names.includes(x.textContent.trim())) ?? all.find((x) => names.some((n) => label(x).includes(n)));
    b?.click();
  }, names);
await click(["Skip", "Passer"]);
// MW_SKY='{"time":"day","mode":"rain"}': time of day (auto, day, sunset, night) and weather (auto, clear, cloudy, rain,
// storm) through the dev hook `__mwWeather` (the View menu's choices).
if (process.env.MW_SKY) {
  await page.waitForFunction(() => globalThis.__mwWeather, null, { timeout: 60000 });
  await page.evaluate((sky) => globalThis.__mwWeather.patch(sky), JSON.parse(process.env.MW_SKY));
}
await page.waitForTimeout(1000);
await click(["Play", "Lecture"]);
await page.waitForTimeout(playSeconds * 1000);
await click(["Pause"]);
console.log(
  "renderer:",
  await page.evaluate(() => {
    const gl = document.querySelector("canvas")?.getContext("webgl2");
    const e = gl?.getExtension("WEBGL_debug_renderer_info");
    return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : "?";
  }),
);
if (process.env.MW_TREES || process.env.MW_KINDS) {
  // Lists where the tree and conifer instances stand (world metres), to choose walk poses at the foot of trees.
  // MW_KINDS: a regex of mesh names to list instead (e.g. `structures:recipe:(led_screen|hologram)`).
  const found = await page.evaluate((kinds) => {
    const out = [];
    const re = new RegExp(kinds ?? "^structures:(tree|conifer)");
    try { globalThis.__mwWorld.scene.traverse((o) => {
      if (!o.isInstancedMesh) return;
      if (!re.test(o.name) && !(!kinds && o.count === 18 && o.name === "")) return;
      o.updateWorldMatrix(true, false);
      const w = o.matrixWorld.elements;
      const e = o.instanceMatrix.array;
      out.push(o.name + ":" + o.count);
      for (let k = 0; k < Math.min(o.count, 8); k++) {
        if (Math.abs(e[k * 16]) < 1e-4) continue;
        const x = e[k * 16 + 12], y = e[k * 16 + 13], z = e[k * 16 + 14];
        out.push([+(w[0] * x + w[4] * y + w[8] * z + w[12]).toFixed(1), +(w[2] * x + w[6] * y + w[10] * z + w[14]).toFixed(1), +(e[k * 16] * w[0]).toFixed(2)]);
      }
    }); } catch { /* first match is enough */ }
    return out;
  }, process.env.MW_KINDS ?? null);
  console.log(JSON.stringify(found));
}
let i = 0;
if (process.env.MW_FOCUS) {
  // MW_FOCUS=<mesh name regex>: one shot in front of each of the first instances of that mesh (MW_FOCUS_N, default 3),
  // MW_FOCUS_DIST metres away (default 9), looking back at its front (+z of the instance).
  const spots = await page.evaluate(([re, n]) => {
    const out = [];
    globalThis.__mwWorld.scene.traverse((o) => {
      if (!o.isInstancedMesh || !new RegExp(re).test(o.name)) return;
      o.updateWorldMatrix(true, false);
      const w = o.matrixWorld.elements;
      const e = o.instanceMatrix.array;
      for (let k = 0; k < Math.min(o.count, n); k++) {
        const b = k * 16;
        const x = e[b + 12], y = e[b + 13], z = e[b + 14];
        const fx = e[b + 8] * w[0] + e[b + 10] * w[8], fz = e[b + 8] * w[2] + e[b + 10] * w[10];
        const len = Math.hypot(fx, fz) || 1;
        out.push({ name: o.name, x: w[0] * x + w[4] * y + w[8] * z + w[12], z: w[2] * x + w[6] * y + w[10] * z + w[14], fx: fx / len, fz: fz / len });
      }
    });
    return out;
  }, [process.env.MW_FOCUS, Number(process.env.MW_FOCUS_N ?? 3)]);
  const dist = Number(process.env.MW_FOCUS_DIST ?? 9);
  for (const s of spots) poses.push({ x: s.x + s.fx * dist, z: s.z + s.fz * dist, yaw: Math.atan2(s.fx, s.fz), pitch: Number(process.env.MW_FOCUS_PITCH ?? 0.2), name: s.name });
  console.log(JSON.stringify(spots.map((s) => s.name)));
}
if (process.env.MW_EXPLORE) {
  // Overview in the Explore view (isometric camera), to find where trees, parks and gardens are before choosing walk poses.
  await click(["Explore", "Explorer"]);
  if (process.env.MW_VIEW) { await page.waitForTimeout(1500); await click(process.env.MW_VIEW.split(",")); }
  if (process.env.MW_ZOOM) {
    const [zx, zy, dy] = process.env.MW_ZOOM.split(",").map(Number);
    await page.mouse.move(zx, zy);
    for (let n = 0; n < 8; n++) { await page.mouse.wheel(0, dy / 8); await page.waitForTimeout(150); }
  }
  await page.waitForTimeout(Number(process.env.SETTLE ?? 4000));
  await page.screenshot({ path: `${prefix}-explore.png`, timeout: 120000 });
  console.log("shot", `${prefix}-explore.png`);
  await browser.close();
  process.exit(0);
}
for (const p of poses) {
  // Development hook `__mwNav` (navigation controller): sets the walker pose directly.
  await page.evaluate((p) => {
    const nav = globalThis.__mwNav;
    const cur = nav.walkPose ?? { x: 0, z: -35 };
    nav.walkPoseValue = { x: p.x ?? cur.x, z: p.z ?? cur.z, yaw: p.yaw ?? 0, pitch: p.pitch ?? 0 };
    nav.walkDirty = true;
  }, p);
  await page.waitForTimeout(Number(process.env.SETTLE ?? 4000));
  const file = `${prefix}-${i}.png`;
  await page.screenshot({ path: file, timeout: 120000 });
  console.log("shot", file);
  if (process.env.MW_HIDE) {
    // MW_HIDE=<mesh name regex>: the same frame again with those meshes hidden (A/B, e.g. `shadow-catcher`).
    // The song is paused, so only the hidden meshes differ between the two shots.
    const hidden = await page.evaluate((re) => {
      const found = [];
      globalThis.__mwWorld.scene.traverse((o) => {
        if (o.visible && new RegExp(re).test(o.name)) found.push(o);
      });
      for (const o of found) o.visible = false;
      globalThis.__mwHidden = found;
      return found.length;
    }, process.env.MW_HIDE);
    await page.waitForTimeout(600);
    const alt = `${prefix}-${i}-hidden.png`;
    await page.screenshot({ path: alt, timeout: 120000 });
    await page.evaluate(() => { for (const o of globalThis.__mwHidden ?? []) o.visible = true; });
    console.log("shot", alt, `(${hidden} hidden)`);
  }
  i++;
}
await browser.close();
