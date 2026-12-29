---
name: xr-verify
description: Verify a Melodiscape XR or rendering change in the IWER emulator and on a Meta Quest — enter VR, controls, sync after pause/seek, draw calls, fps, memory, dispose. Use after any change in apps/web/src/xr, the engine rendering path, templates or shapes, and before a demo or deployment. Invoke automatically when this applies, without being asked, whatever the agent.
---

# XR verification

Rules: `xr-iwsdk.md`, `tech.md` (performance budget).

1. **Desktop**: `next dev --experimental-https`; open `/play/demo`. Check the default look against the reference
   (see `world-template` checklist).
1b. **Walk view look** (any change to models, materials, shaders, lights or weather): run
   `MW_ANGLE=vulkan node apps/web/scripts/walk-shots.mjs "http://localhost:3001/play/demo?template=<store id>" <scratch>/w 25 '<poses>'`
   (real GPU, ~30 s; poses `{"x","z","yaw","pitch"}` in world metres, anchor centre (0, -35)), read every shot and check
   `blender-3d-models` § 4b: no grain or shimmer up close, believable glass and night light, surfaces with matter, right
   scale. Fix and shoot again until it passes; record which times of day and weathers were seen.
2. **IWER** (dev mode installs it): click Enter VR; Play mode; Left Shift + WASD to move; toggle hands vs controllers;
   check the diorama is at table height in front of the user and the spatial panel works (play/pause, seek, template).
3. **Sync**: play 10 s, pause, seek back 5 s, resume — notes and structures must match exactly (no duplicate or
   missing structures). Seek to the end and to 0.
4. **Budget** (log once per second in dev): `renderer.info.render.calls` < 100, triangles, `renderer.info.memory`
   (geometries/textures stable over time — no leak after 3 seeks and a template switch).
5. **Quest**: open the HTTPS dev or deployed URL in Quest Browser (same network, accept the certificate), Enter VR,
   check ≥ 72 fps (Quest Browser performance HUD or `metavr` tooling if installed), pinch threshold, readability of
   note glyphs at 1 m.
6. **Dispose**: navigate away and back 5 times; no WebGL context warnings in the console. Automated with the shared
   player (song playing across routes, world identical after a return, VR on the returned world):
   `MW_ANGLE=vulkan node apps/web/scripts/xr-shared-player-check.mjs http://localhost:3001`.
7. **A change meant only to draw less** (culling, levels, sorting): prove the picture is the same before giving a time. The script draws one
   instant with and without culling, compares every pixel, then times both in turns (about a minute, real graphics card):
   `MW_CHROMIUM=/usr/bin/google-chrome-stable node apps/web/scripts/cull-check.mjs http://localhost:3001 --yaws=0,1.6,3.1,4.7`.
8. **A change of light, air or matter**: the same instant and place, before and after, at three hours, then the graphics card timed alone (its own clock, a busy computer does not change it):
   `MW_CHROMIUM=/usr/bin/google-chrome-stable node apps/web/scripts/look-shots.mjs <scratch>/a --compare --time --hours=day,sunset,night --poses='[{"x":-45,"z":-60,"yaw":3.9}]'`.
   The default world must give 0 different pixels.
9. **A real phone**, plugged in by USB: `node apps/web/scripts/phone-check.mjs <scratch>/phone` with a production build served on port 3105. Never while somebody uses it; compare only at the same thermal status.
10. Record results (date, device, fps, draw calls) in the spec `design.md` performance section and in the handoff.
