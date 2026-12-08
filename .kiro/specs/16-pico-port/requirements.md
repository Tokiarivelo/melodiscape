# Requirements — 16 PICO port (native PICO OS 6 app, track A)

Melodiscape enters the PICO Space Program (track A: Kotlin + PICO Spatial SDK) as a port of the existing web and Quest
app. Source plan, gates and schedule: `docs/pico-migration-plan.md`; decision: `docs/decisions/007-pico-port.md`.
The port is the new work (built after 2026-11-18); `engine/` and the web app are reused, not rewritten.

1. **Native shell.** `apps/pico/` is an Android project on the PICO Spatial SDK (pinned BOM, public Maven; nothing
   proprietary committed) that builds a debug APK on Linux with one command (`make pico-apk`), with JVM unit tests
   (`make pico-test`). Package `cloud.melodiscape.pico`, label "Melodiscape", PICO layered launcher icon from the brand
   artwork.
2. **Web app in a spatial window.** A planar window hosts the web app in a WebView (WebGL, `AudioContext`, DOM storage),
   so the audio clock stays the only time source. Closing the window stops the song and frees the WebGL context.
3. **Safe navigation.** Only the web app's own origin loads in the window; other http(s) links open in the system
   browser; any other scheme (`intent:`, `file:`, `javascript:`) is blocked. No file or content access from the page.
   Plain http only in debug builds (local dev server).
4. **Spike before design (gate G6).** On the PICO emulator or a headset: WebGL2 available, demo song plays in sync,
   fps of the default and Living City worlds at `low`, memory, and whether a transparent window over passthrough works.
   The verdict picks architecture option 1 (WebView) or 2 (baked world, native renderer) in `design.md`.
5. **Spatial design (later phases).** Diorama in passthrough, multi-window layout (library, transport, lyrics, editor),
   hand and eye input mapped to the existing navigation commands; budget in `docs/pico-migration-plan.md` § 6.
6. **Deliverables (later phases).** Signed release APK attached to a GitHub Release by CI, testing instructions, video
   under 3 min captured on PICO OS or the emulator, `docs/pico-submission.md` with every Devpost field.
7. **Boundaries.** No PICO code in `engine/`; no secret in the APK (keys stay on the API); release key outside git;
   repository stays MIT (SDK pulled by Gradle, licence noted in `THIRD_PARTY`); only published SDK versions.
