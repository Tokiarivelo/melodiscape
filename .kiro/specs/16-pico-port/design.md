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
