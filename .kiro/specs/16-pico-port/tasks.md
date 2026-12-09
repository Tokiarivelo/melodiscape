# Tasks — 16 PICO port

One task = one commit (`16-pico-port: <n> <summary>`). One phase = one branch, one PR merged to `main`.
Owner: `world-builder` (Kotlin shell, bridge) with the human for device and emulator steps. Gates G1–G4: human
(`docs/pico-migration-plan.md` § 1).

## Phase P1 — Shell APK (`phase-P1-pico-shell`)

- [x] 1.1 `apps/pico/` from the `pico-cli` planar template (SDK 6.3.4): web app in a WebView window, `NavigationPolicy`
  (same origin in app, http(s) out, other schemes blocked) with JVM tests, layered icon from `brand/icon-512.png`,
  `make pico-apk` / `make pico-test`; debug and release APK build on Linux
  - _Requirements: 1, 2, 3, 7_
- [x] 1.2 Docs: ADR `007-pico-port.md`, steering `pico-android.md` (+ `rules.md`, `structure.md`, `tech.md`), plan G5
  update (APK builds on Linux), open questions (G1, G2), handoff, PR merged
- [ ] 1.3 **Human machine (Windows SSD or Mac)**: `pico-cli emulator start`, `pico-cli app install`, launch, play the
  demo song, screenshots of the library, player and default world; spike G6 numbers (WebGL2, sync, fps at `low`,
  memory, transparent window) written in `design.md` § Spike; verdict option 1 or 2
  - _Requirements: 4_

## Phase P2 — Linux track: everything that needs no Windows, Mac or headset (`phase-P2-pico-linux`)

Why now: the PICO emulator needs Windows or macOS (task 1.3), but the work below is needed whatever spike G6 decides,
and it all runs on this Linux laptop (JDK 17, Android SDK, KVM present, ~16 GB free disk: check `df -h` before 2.5).
Order = priority. Each task: one commit, tests of the touched area, docs in the same commit.

- [x] 2.1 **Headset budget baseline.** Extend `apps/web/scripts/render-diagnosis.mjs` (or a sibling script) to print, for
  the default world and Living City at `?quality=low`, draw calls, triangles drawn, geometries, textures and JS heap
  after the world is built, in the Explore Overview and one Walk pose. Numbers in `design.md` § Budget baseline next to
  the targets (plan § 6, O1: < 100 draw calls, < 500 k triangles, ≥ 72 fps on device). No rendering change yet.
  - _Done when_: the table exists and the script reruns it in one command (`make` target or documented line).
  - _Requirements: 5_
- [x] 2.2 **Cut Living City triangles (O2).** Instance caps per town model at `low` (`townInstanceCap`), distance LOD
  or simpler stand-ins for far town models, merge static decor that shares a material. Determinism kept
  (`worldStateAt` pure, same seed → same world); skill `world-base` and `xr-verify` apply. Before/after numbers (2.1)
  and screenshots (`walk-shots.mjs`, `render-diagnosis.mjs`) must show the look kept up close.
  - _Done when_: Living City at `low` is under 500 k triangles and 100 draw calls in the Overview, tests pass.
  - _Requirements: 5, 7_
- [x] 2.3 **Horizon impostors (only if 2.2 is not enough).** Far horizon content (`horizon-view.ts`) as cards or one
  merged mesh at `low`. Same done-when as 2.2 for the default world too.
  - _Requirements: 5_
- [x] 2.4 **CI for the PICO app.** `.github/workflows/pico.yml`: on PRs and pushes touching `apps/pico/**`, set up
  JDK 17 + Android SDK 35, cache Gradle, run `make pico-test` and `make pico-apk`, upload the debug APK as an artefact.
  Release signing config in `app/build.gradle.kts` read from env vars (keystore base64, passwords, alias) and used only
  when they are set; secrets listed in `docs/github-secrets-config.md`; no key in git. The release upload to a GitHub
  Release stays for phase P5.
  - _Done when_: the workflow is green on the PR, the APK artefact downloads, a build without the secrets still works.
  - _Requirements: 6, 7_
- [x] 2.5 **WebView probe on a stock Android emulator (partial G6, functional only).** The Spatial APK does not start on
  stock Android (PICO runtime, `arm64-v8a` only), so: move the WebView settings of `WebAppWindow.kt` into one plain
  function (`web/WebViewSetup.kt`) and add a small module `apps/pico/webprobe/` (plain Android activity, x86_64 + arm64,
  same function, same `NavigationPolicy`). Run it on the installed `android-36` image (`emulator`, KVM) against the dev
  server (`http://10.0.2.2:3001`) and the public URL. Check: WebGL2 context, demo song plays after Play and stays in
  sync after pause/seek, localStorage keeps the render quality, external links leave the app, a transparent page
  background shows through. Results in `design.md` § Stock Android probe (fps here says nothing about the headset).
  - _Done when_: the checklist is filled with evidence (screenshots under `docs/screenshots/pico/`, logcat lines).
  - _Requirements: 2, 3, 4_
- [x] 2.6 **Embed mode in the web app.** `?embed=pico` (and the PICO app adds it to `WEB_URL`): no app shell chrome
  that duplicates the PICO window (caption, outer frame), page background transparent where the world is not drawn,
  feature-detected in `apps/web/src/features/`, nothing in `engine/`. Tests (vitest) and a 1280×800 screenshot.
  - _Done when_: the probe (2.5) shows the embed layout; web tests, lint, `tsc`, `validate-architecture.sh` pass.
  - _Requirements: 2, 7_
- [x] 2.7 Docs, handoff, PR merged (phase end).

## Phase P3 — On PICO OS (needs task 1.3's machine or a headset)

- [ ] 3.1 Spike G6 verdict (task 1.3), then fps of the default and Living City worlds after P2 on the emulator or a
  headset; fix what misses the budget
  - _Requirements: 4, 5_
- [ ] 3.2 Bundle the web build in the APK (O6: no network on the first frame) and memory under 256 MB of textures (O7)
  - Bundle part done on Linux (2026-12-09, design.md § Web build in the APK): first world 7.7 → 6.4 s on a phone at
    20 Mbps, page transfer 5.7 → 0.1 MB. Left: emulator timing and O7 on PICO OS
  - _Requirements: 5_

Not to start before the spike: the native renderer (option 2) and the spatial design (passthrough diorama, windows,
hand and eye input, plan phases P3–P4): both are judged on PICO OS.

Later phases (P4 spatial design and director windows, P5 CI release, P6 video and submission) are written from
`docs/pico-migration-plan.md` § 7 when P3 ends.
