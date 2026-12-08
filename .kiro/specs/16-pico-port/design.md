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

Consequences for 2.2 and 2.3: the horizon alone is 12× the triangle target, so **2.3 is needed whatever 2.2 does**
(impostor cards or one low-poly merged ring at `low`). Then the car GLBs (a low LOD at `low`), then building and tree
caps. Draw calls are only 9 over the target: merging same-material decor (lamps, territory) closes it.
