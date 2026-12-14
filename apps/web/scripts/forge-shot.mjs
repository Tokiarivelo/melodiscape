/**
 * Screenshot of the forge page with the browser console errors (development helper).
 *   MW_ANGLE=vulkan node scripts/forge-shot.mjs "http://localhost:3001/forge?object=lyra-strand" /tmp/forge.png [waitMs]
 */
import { homedir } from "node:os";
import { join } from "node:path";
import { chromium } from "playwright-core";

const [url, out, wait = "8000"] = process.argv.slice(2);
const angle = process.env.MW_ANGLE ?? "vulkan";
const browser = await chromium.launch({
  executablePath: process.env.MW_CHROMIUM ?? join(homedir(), ".cache/ms-playwright/chromium-1248/chrome-linux64/chrome"),
  args: [`--use-angle=${angle}`, "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--enable-gpu", "--no-sandbox"],
});
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
page.on("console", (m) => {
  if (m.type() === "error" || m.type() === "warning") console.log(`[${m.type()}] ${m.text().slice(0, 400)}`);
});
await page.goto(url, { waitUntil: "networkidle" });
await page.waitForTimeout(Number(wait));
await page.screenshot({ path: out });
await browser.close();
