# Design — 16 PICO port

Plan and gates: `docs/pico-migration-plan.md`. Decision record: `docs/decisions/007-pico-port.md`.

## Toolchain (measured 2026-12-08 on the Linux laptop)

- `pico-cli project create --sdk-type spatial --template planar` works on Linux and downloads template 6.3 (Spatial
  SDK BOM `com.pico.spatial:bom:6.3.4`, AGP 8.13.2, Kotlin 2.1.20, Gradle wrapper 8.13, `minSdk`/`targetSdk` 35,
  `arm64-v8a` only). The SDK comes from the public Maven `https://artifact.bytedance.com/repository/Volcengine`: no
  proprietary file is committed, Gradle fetches it.
- JDK 17 + Android SDK 35 on Linux build the debug APK (~34 MB, mostly the SDK's dex) and an unsigned release APK.
- Still Windows/macOS only: `primer-cli env setup` and the PICO emulator (gate G5). Install, launch and screenshots need
  that machine or a headset (`pico-cli app install`, `pico-cli capture screenshot`).

## Shell (phase P1)

```
apps/pico/app/src/main/java/cloud/melodiscape/pico/
  platform/SpatialApplication.kt   launch(::mainApp)           (template)
  platform/LaunchActivity.kt       SpatialLaunchActivity        (template)
  Main.kt                          DefaultWindowContainer { PicoTheme { WebAppWindow(BuildConfig.WEB_URL) } }
  web/WebAppWindow.kt              AndroidView(WebView): settings, navigation, release
  web/NavigationPolicy.kt          pure origin check, JVM-tested
```

- The PICO UI stack ships its own build of `androidx.compose.ui` (2.2.3, the template excludes Google's); it includes
  `AndroidView` with `onRelease`, which hosts the WebView. `onRelease` pauses and destroys the WebView: one WebGL
  context per window, freed on close (spec 15 req. 9).
- `WEB_URL` is a BuildConfig field, default `https://melodiscape.cloud`; `-Pmelodiscape.webUrl=http://10.0.2.2:3001`
  points a debug build at a dev server on the emulator's host (cleartext allowed by `src/debug/AndroidManifest.xml`
  only).
- Window: planar, 1280×800 dp, dynamic world scale, material background; the page's own background stays dark.
- `mediaPlaybackRequiresUserGesture = false`: the web player already starts the song from its own Play button; the
  WebView must not add a second gesture requirement on top of the `AudioContext` resume.
- WebView debugging only in debug builds (`chrome://inspect` over adb).

## Open after P1

- Spike G6 (task 1.3) decides option 1 or 2 (plan § 4). Until then no embed mode in the web app: the desktop layout
  fits a 1280×800 dp window; the embed mode (no app shell, transparent background, bridge) is designed from the spike's
  screenshots.

## Budget baseline (task 2.1, 2026-12-08)

`make pico-budget BUDGET_URL=http://localhost:3001` (script `apps/web/scripts/budget-baseline.mjs`, needs `next dev` and
the API) loads each world at `?quality=low`, 1280×720 DPR 1, seeks to 60 % of the demo song, and reads
`renderer.info` (median of 30 frames) in the Explore **Overview** and at the walker's start pose (**Walk**). Output: the
table below on stdout, `docs/screenshots/budget/budget-baseline.json` (with the 15 heaviest meshes) and one screenshot per
world and view. Targets: plan § 6, O1 (< 100 draw calls, < 500 k triangles drawn, ≥ 72 fps on device).

| World (`?quality=low`) | View | Draw calls (< 100) | Triangles (< 500 k) | Geometries | Textures | JS heap MB | fps (laptop) |
|---|---|---|---|---|---|---|---|
| default | overview | 31 ✓ | 77 k ✓ | 24 | 4 | 138 | 60 |
| default | walk | 31 ✓ | 77 k ✓ | 24 | 4 | 133 | 60 |
| living-city | overview | 109 ✗ | 8.54 M ✗ | 102 | 28 | 269 | 22 |
| living-city | walk | 103 ✗ | 8.54 M ✗ | 102 | 28 | 236 | 26 |

GPU: GTX 960M through ANGLE Vulkan (laptop fps are only a trend; device fps come in P3).

Where Living City's triangles go (Overview, triangles × instances; instanced meshes are not frustum-culled, so Walk draws
the same total):

| Mesh group | Triangles | Instances | Share |
|---|---|---|---|
| `horizon` (3 meshes: far hills, forest, mountains) | 5.86 M | 1 599 | 69 % |
| `structures:building` (21 town models) | 545 k | 296 | 6 % |
| `structures:car*` (4 car GLBs, ~33 k triangles each) | 939 k | 28 | 11 % |
| `street-lamps` | 114 k | 948 | 1 % |
| trees and conifers (5 models) | 404 k | 55 | 5 % |
| rest (transit, city ground, territory, notes…) | ~680 k | — | 8 % |

Consequences for 2.2 and 2.3: the horizon alone is 12× the triangle target, so **2.3 is needed whatever 2.2 does**.

## Headset tier cuts (tasks 2.2 and 2.3, 2026-12-08)

Everything below applies only at `?quality=low` (or a stored `low` choice, or the fps probe's downgrade) and only when a
world is built: a tier change mid-song shows at the next world build. `high` is unchanged. Placement is unchanged too:
every rng draw still happens (same seed, same world), only what is drawn gets lighter.

| Cut | Where | Effect on Living City |
|---|---|---|
| Model LOD: every authored model a world view loads (`loadModelFile(file, base, detail)`) is simplified to at most `LOD_MAX_TRIANGLES.low` = 300 triangles | `xr/shapes/lod.ts`, `xr/shapes/qem.ts`; views pass `modelDetailOf(qualityStore.quality)` | buildings 545 k → 89 k, cars 939 k → ≤ 8 k (28 × 300), trees and bushes 440 k → < 30 k |
| Horizon: procedural shapes instead of authored models, `HORIZON_LOW_SHARE` = 10 % of the placements (2.3) | `views/horizon-view.ts` | 5.86 M → 44 k |
| Mountains: `MOUNTAIN_GRID.low` = 8 cells instead of 18 (same height field, pines, passes, signs) | `shapes/territory-geometry.ts` | 88 k → 38 k |
| Street lanterns (5 sides, no corner frames), traffic signals (5 sides, 5-sided lenses, no visors) | `views/street-lamps.ts`, `views/city-view.ts` | 214 k → 94 k |
| No rail sleepers on the viaducts | `views/transit-view.ts` | 104 k → 30 k |
| Transparent double-sided materials (staff, staff ring, environment, ride marker) drawn in one pass | `xr/low-tier.ts`, `systems/world-systems.ts`, `world-host.ts` | 109 → 96 draw calls |

**Simplifier.** Quadric error edge collapse (Garland–Heckbert), half-edge variant: positions are welded first (the
authored models are flat-shaded), a position collapses onto a neighbour so no vertex is invented and colours, uv and
normals survive; open borders get a perpendicular plane, flipping collapses are refused. Models over 8 k triangles are
first thinned by vertex clustering on a fine grid (`QEM_INPUT_MAX`); clustering alone is the last resort. The six extreme
vertices stay in the buffer (drawn by no triangle) so the bounding box, which every model fitter scales by, stays the
authored one. Rejected on the way, from Walk shots: coarse clustering alone (holes in walls), a per-axis grid (walls
smeared into fans), and the box not kept (a lost spire scaled the whole building up into the street). meshoptimizer would
have done the collapse, but adding a dependency was not allowed in this session: the in-house version is 200 lines,
deterministic and tested (`lod.test.ts`).

**Results** (`make pico-budget`, GTX 960M, 1280×720 DPR 1, `?quality=low`):

| World | View | Draw calls | Triangles | Heap MB | Before (2.1) |
|---|---|---|---|---|---|
| default | overview / walk | 25 ✓ | 73 k ✓ | 138 | 31 / 77 k |
| living-city | overview | 96 ✓ | 473 k ✓ | 259 | 109 / 8.54 M |
| living-city | walk | 90 ✓ | 473 k ✓ | 202 | 103 / 8.54 M |

Look: the Walk shot at the start pose matches the 2.1 baseline (`docs/screenshots/budget/budget-living-city-walk.png`
against its 2.1 version in git); the Overview keeps the mountain ring and its pines, the far forest is sparser.

**IWER** (`MW_ANGLE=vulkan MW_QUALITY=low node apps/web/scripts/xr-check.mjs`; `MW_QUALITY` added for this): the default
world passes session, locomotion, placement, multiview, panel, hands and the VR budget (70 calls). Living City in VR at
`low`: 124 calls, 530 k triangles (at `high`: 150 calls, 12.7 M): the VR panel, controllers and the immersive-scale world
add ~28 calls; closing that gap is P3 work on the device (task 3.1). The memory check (+1 geometry after 3 seeks) fails at
`high` and `low` alike: it predates this phase.

## Embed mode (task 2.6, 2026-12-08)

The PICO app opens `embedUrl(WEB_URL)` (`apps/pico/web-shared/…/EmbedUrl.kt`: adds `embed=pico` once, before any
fragment, never over an explicit `embed=`). The web app reads it in `features/embed` (`resolveEmbedMode`, kept in
`sessionStorage` because in-app links drop the query) and sets `<html data-embed="pico">`; `globals.css` then makes `html`
and `body` transparent and hides the top bar's app name and frame line (the PICO caption shows both). The world canvas is
unchanged (opaque sky); the pages around it show the window's material. Nothing in `engine/` or `xr/`.

Evidence (desktop Chromium, 1280×800, `omitBackground`): `docs/screenshots/pico/embed-library-1280x800.png`,
`embed-library-after-nav-1280x800.png` (the store `/templates`, reached without the query: still embedded), `embed-player-1280x800.png`;
body background `rgba(0, 0, 0, 0)`, no horizontal scroll. On a device: § Stock Android probe (task 2.5).

## Stock Android probe (task 2.5, 2026-12-08)

Run on a **real Android phone over adb** instead of the `android-36` emulator image (owner's choice in session):
TCL T702W, Android 14, arm64-v8a, Mali-G57 MC2, Android System WebView 158.0.8127.92. `make pico-webprobe`, then
`adb install -r apps/pico/webprobe/build/outputs/apk/debug/webprobe-debug.apk`, `adb reverse tcp:3001 tcp:3001` (the dev
server is `http://localhost:3001` on the phone), `adb shell am start -n cloud.melodiscape.pico.webprobe/.ProbeActivity --es
url <url>`. The checks drive the WebView over its DevTools socket (`adb forward tcp:9333
localabstract:webview_devtools_remote_<pid>`, Playwright `connectOverCDP`). The probe opens `embedUrl(url)` as the PICO
app does. fps on a phone says nothing about the headset and is not recorded.

| Check | Result | Evidence |
|---|---|---|
| WebGL2 context | ✓ `WebGL2RenderingContext`, renderer `Mali-G57 MC2` | CDP |
| Demo song plays after Play | ✓ song time 8.10 → 11.13 s over 3 s of wall time | CDP, `probe-player-playing.webp` |
| Sync after pause / seek | ✓ paused 12.19 s stays 12.19 s after 2 s; seek −5 s → 7.19 s; 3 s more play → 10.29 s | CDP |
| localStorage keeps the render quality | ✓ `music-world.renderQuality=low` set, app force-stopped and restarted: pixel ratio 1.25 (`low`) instead of 2 | CDP |
| External links leave the app | ✓ `https://example.com` opens in Chrome; logcat `I MelodiscapeWeb: external link opened in the system browser` | `probe-external-link.webp` |
| Other schemes blocked | ✓ `intent://…` stays in the page; logcat `W MelodiscapeWeb: blocked navigation to a non-http(s) URL` | logcat |
| Transparent page background | ✓ the probe's magenta window shows around the library cards; `body` background `rgba(0, 0, 0, 0)`; top bar without the app name | `probe-library-transparent.webp` |
| Public URL | ✓ `https://melodiscape.cloud/play/demo?embed=pico`: WebGL2, 5 s of play → 5.02 s (the deployed v1.2.0 has no embed mode yet) | `probe-public-url.webp` |

All shots in `docs/screenshots/pico/` (540 px wide WebP).

## VR budget at the low tier (P3 prep without a headset, 2026-12-08)

IWER on the laptop (`MW_ANGLE=vulkan MW_QUALITY=low`, `apps/web/scripts/xr-check.mjs`). IWER renders each eye with its
own draw call, as PICO does unless its browser exposes `OCULUS_multiview` (super-three takes its multiview path only
with that extension; to check on the headset in 3.1). On a failed budget the check now prints the calls per frame by
object (renderer tally), and the memory check runs one warm-up round of seeks first.

| Change (all tiers unless noted) | Calls per eye saved |
|---|---|
| Tunnel signs: one mesh, texts on one atlas (`signBoardsGeometry`) | 7 |
| Ring staff: the four G clefs as one `InstancedMesh` | 3 |
| Traffic lights: the three lenses as one `InstancedMesh` (instance `k · lights + i`) | 2 |
| Ride marker: ring and arrow in one geometry, the whole halo scaled by the pulse | 1 |
| `low`: street lamp post and glass in one vertex-coloured geometry (`lampGeometry`) | 1 |
| `low`: horizon draws its first two kinds (`HORIZON_LOW_KINDS`), the third is placed but not drawn | 1 |

| Living City, `low` | Before | After |
|---|---|---|
| VR on entry (both eyes) | 124 calls, 530 k | **98 calls, 491 k** ✓ |
| VR while playing, panel and controllers (both eyes) | — (the check stopped earlier) | **170** ✗ |
| Desktop Overview at 60 % (`make pico-budget`) | 96 calls, 473 k | 81 calls, 453 k |

The default world passes all 32 IWER checks at `low` (60 calls in VR) and `high` (72). The memory "leak" (+1 geometry
after the first seeks) is the first draw of a kind no note had built yet: one warm-up round absorbs it, the measured
round stays flat at both tiers.

**Left for P3 (decision in 3.1):** while the town plays, every authored model is one `InstancedMesh`, so one call per
model and per eye: 18 building models, 6 tree species, 4 cars, 2 conifers, scaffold, crane, shadows (≈ 43 per eye).
If PICO's browser has `OCULUS_multiview`, both eyes cost one call and Living City is ≈ 85 calls. If not, the next cut is
one `BatchedMesh` per class of model at `low` (buildings, trees, cars; `WEBGL_multi_draw`), whose shaders (windows,
sway, car shading) need the batching chunks. Open question 29.

## Batched models at the low tier (2026-12-08)

`xr/views/instance-batch.ts`. At `low`, and only where the browser has no `OCULUS_multiview`, every kind with several
model meshes (building models, tree species, car bodies, conifers, billboards) draws through one `BatchedMesh` per
material (`WEBGL_multi_draw`): buildings have up to three (procedural windows, authored, authored curved). The structure
view still writes its InstancedMeshes; `InstanceBatch` takes them out of the scene and copies their live instances
(matrix, colour) after each update; a model that loads while paused is caught before the next frame (`onBeforeRender`,
then a microtask). Geometries are made compatible (`batchableGeometries`: same attributes, missing colour white, all
indexed). Shaders name the instance through `MW_INSTANCE_MATRIX`, `MW_INSTANCE_ID`, `MW_INSTANCE_COLOR`
(`shapes/instance-glsl.ts`), so the window, sway, swim, advert, car and part-texture patches work for both meshes.

| Living City, `low` | Before | After |
|---|---|---|
| Desktop Overview at 60 % (`make pico-budget`) | 81 calls | **53** (453 k triangles) |
| VR while playing, panel and controllers (both eyes) | 170 | **120** ✗ |
| VR on entry | 98 | 98 |

Same picture in the Walk and Overview shots; seeks leak nothing (one-time +2 textures when a batch first draws); the
default world passes 32/32 IWER checks at both tiers; every VR program, the batched ones included, compiles under the
multiview rewrite (`xr-check.mjs` now puts it after the shader's own `#extension` lines).

**Not batched where multiview exists:** there both eyes cost one call already, and super-three's multiview path with
multi-draw is unchecked on a headset. **Left (≈ 10 calls per eye over):** fixed scenery and VR chrome, about one call
each: staff notes and glows (7), ring staff (5), environment (4), weather (3), the IWSDK panel (3) and controllers (2),
city, lamps, territory, horizon, fx, realm glow (2 each). Open question 29.

## Web build in the APK (task 3.2, bundle part, 2026-12-09)

O6 without the emulator: the APK can carry the web build and answer the heavy requests itself, on the app's own origin,
so nothing in the page changes (same URLs, same storage, same cookies).

- `apps/web/scripts/pico-bundle-manifest.mjs` (`pnpm -C apps/web pico-manifest`, run by `web.Dockerfile` after the
  build) writes `public/pico-bundle.txt`: `<sha256> <path>` for every `public/` file and every `.next/static/` file
  (`/_next/static/…`). Git-ignored; the server serves its own copy at `/pico-bundle.txt`.
- Gradle `-Pmelodiscape.webBundle=true` (`make pico-web-bundle`, then `make pico-apk WEB_BUNDLE=1`) syncs `public/` and
  `.next/static/` into `assets/web/`. aapt's default ignore pattern drops `_*` folders (all of `_next/`), so the bundle
  sets its own pattern; already compressed formats are stored, GLB stays deflated (23 → 36 MB if stored).
- `BundledWeb` (web-shared, used by the app and the probe) answers `shouldInterceptRequest` on a WebView worker thread;
  `BundlePolicy` (pure, `BundlePolicyTest`) decides: same origin, GET, no query, a file the APK carries. Content-hashed
  `/_next/static/` files are served at once; any other file waits (≤ 4.5 s) for the server's manifest, fetched once in
  the background, and is served only when both hashes agree. A redeployed server therefore never gets an old model or
  song from an old APK, and a server built from another commit simply loads everything from the network.
- HTML and `/api` always come from the server: the first frame still needs the HTML (≈ 0.1 MB). A fully offline first
  frame would need a static shell, not planned.

Evidence (TCL T702W, Android 14, probe APK with the bundle vs without, `next start` of the same build over
`adb reverse`, CDP throttling 20 Mbps / 60 ms, cache off, 3 runs each):

| | First world (median) | Page network transfer |
|---|---|---|
| Without bundle | 7.7 s | 5.7 MB |
| With bundle (25.7 MB APK, 311 files) | 6.4 s | 0.1 MB |

The rest of the 6.4 s is the phone building the world, not loading. Demo song from the APK plays in sync (3.06 → 6.12 s
over 3 s). Shot: `docs/screenshots/pico/probe-bundled-world.webp`. Left in 3.2: the emulator timing (target < 5 s) and
O7 (textures under 256 MB), both on PICO OS.

**CI (2026-12-09).** `.github/workflows/pico-bundle.yml` builds the bundled APK on every `v*` tag (the deploy's
trigger), on demand, and on PRs that touch the bundle path. The web files come from the build stage of
`infra/docker/web.Dockerfile` (`make pico-web-bundle-docker`, `apps/pico/scripts/web-bundle-from-docker.sh`): the deploy
builds that same image on the server, so the APK and the site share their hashed files. The script checks the
checkout's `public/` against the build's manifest, and the workflow checks the APK holds every manifest file.
Reproducibility, measured locally: the Docker build (node 22, Alpine) and a host build (node 24, glibc) of one commit
agree on every `public/` file and every chunk but one; the Next build ID folder (3 small manifests) and that chunk
differ and load from the network. `LICENSE.md` files are not in the image (`.dockerignore`), so not in its manifest.
