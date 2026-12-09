#!/usr/bin/env node
/**
 * Writes `public/pico-bundle.txt` after `next build` (16-pico-port task 3.2, O6): one line `<sha256> <path>` per static
 * file the PICO app may carry in its APK — every `public/` file and every `.next/static/` file (served at `/_next/static/`).
 *
 * The APK keeps the copy made with its own build; the server serves the copy of the build it runs. The app serves a
 * file from the APK only when both lines agree, so a redeployed server never gets a stale model or song from an old APK.
 *
 *   pnpm -C apps/web build && node apps/web/scripts/pico-bundle-manifest.mjs
 */
import { createHash } from "node:crypto";
import { readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const web = fileURLToPath(new URL("..", import.meta.url));
const OUT = "pico-bundle.txt";

/** Every file under `dir`, as URL paths under `prefix`; dotfiles and the manifest itself are left out. */
function walk(dir, prefix) {
  const lines = [];
  for (const name of readdirSync(dir)) {
    if (name.startsWith(".")) continue;
    const path = join(dir, name);
    if (statSync(path).isDirectory()) {
      lines.push(...walk(path, prefix));
      continue;
    }
    const url = `${prefix}/${relative(prefix === "" ? join(web, "public") : join(web, ".next/static"), path).split(sep).join("/")}`;
    if (url === `/${OUT}`) continue;
    lines.push(`${createHash("sha256").update(readFileSync(path)).digest("hex")} ${url}`);
  }
  return lines;
}

let lines;
try {
  lines = [...walk(join(web, "public"), ""), ...walk(join(web, ".next/static"), "/_next/static")];
} catch (error) {
  console.error(`pico-bundle-manifest: run \`next build\` first (${error.message})`);
  process.exit(1);
}
lines.sort((a, b) => a.slice(65).localeCompare(b.slice(65)));
writeFileSync(join(web, "public", OUT), `${lines.join("\n")}\n`);
console.log(`pico-bundle-manifest: ${lines.length} files -> public/${OUT}`);
