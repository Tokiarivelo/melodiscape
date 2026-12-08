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

## Phase P2 — Headset path budget (after the spike)

- [ ] 2.1 Embed mode in the web app (`?embed=pico`: no app shell, transparent background), feature-detected, no PICO
  code in `engine/`; tests
  - _Requirements: 2, 7_
- [ ] 2.2 Optimization O1–O4, O6–O7 (plan § 6) measured in the emulator for the default and Living City worlds
  - _Requirements: 5_

Later phases (P3 spatial design, P4 director and editor windows, P5 CI release, P6 video and submission) are written
when P2 ends, from `docs/pico-migration-plan.md` § 7.
