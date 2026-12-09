---
inclusion: fileMatch
fileMatchPattern: "apps/pico/**"
---

# PICO app (`apps/pico/`) — Kotlin, PICO Spatial SDK

Spec: `.kiro/specs/16-pico-port/`. Decision: `docs/decisions/007-pico-port.md`. Plan: `docs/pico-migration-plan.md`.

## Build and tools

- Linux builds: JDK 17, Android SDK 35, `make pico-apk` (debug APK), `make pico-test` (JVM tests). Do not commit
  `local.properties`, `build/`, `.gradle/`, APKs or keystores (git-ignored).
- Web build in the APK (task 3.2): `make pico-web-bundle`, then `make pico-apk WEB_BUNDLE=1` (or `pico-webprobe`);
  `BundledWeb` serves a file only when the server's `/pico-bundle.txt` has the same hash (hashed `_next/static` at once).
  Release APKs take the web build from the server's Dockerfile (`make pico-web-bundle-docker`, CI `pico-bundle.yml` on
  `v*` tags), never from a host build: only the same image guarantees the same hashes as the deployed site.
- CI: `.github/workflows/pico.yml` runs both targets on every change under `apps/pico/` and keeps the debug APK as an
  artefact. Release signing comes only from the `PICO_KEYSTORE_BASE64`, `PICO_KEYSTORE_PASSWORD`, `PICO_KEY_ALIAS`,
  `PICO_KEY_PASSWORD` environment variables (`docs/github-secrets-config.md` § PICO app); never a signing file in git.
- Emulator, install and screenshots need Windows or macOS (`pico-cli emulator start`, `pico-cli app install`,
  `pico-cli capture screenshot`); use the `pico-*` skills from `pico-cli setup` for those steps.
- Versions are pinned in `gradle/libs.versions.toml` (Spatial SDK BOM). Upgrade only to SDK versions published by PICO;
  never use unreleased PICO tools or features (competition rule).
- Proprietary SDK artefacts are never committed or vendored: Gradle fetches them. Record any new dependency and its
  licence in `apps/pico/THIRD_PARTY.md`; no GPL/AGPL.

## Code

- Kotlin, official code style. Package `cloud.melodiscape.pico`: `platform/` (SDK entry points, keep thin), `web/`
  (WebView host and its policies), later `bridge/` (JS ↔ Kotlin contract) and `spatial/` (windows, diorama, input).
- Logic that can be pure (URL policy, bridge message parsing, layout maths) is a plain Kotlin class with JUnit tests in
  `app/src/test/`; Android and SDK calls stay in thin composables or classes around it.
- The PICO UI stack ships its own `androidx.compose.ui` build: keep the template's `resolutionStrategy` excludes and
  import Compose from what the BOM brings; check a Compose API exists in it (`javap` on the cached AAR) before using it.
- WebView: JavaScript and DOM storage on; no file or content access; mixed content never; cleartext only in the debug
  manifest; WebView debugging only in debug builds. Every WebView is paused and destroyed when its window closes.
- No secret in the APK: LLM and storage keys stay on the API. The release signing key and its passwords stay outside git
  (CI secrets).
- The web app stays the source of the world: no world logic in Kotlin. If option 2 (baked world) is chosen, the engine
  exports data at build time; Kotlin only plays it against the audio clock.
- UI strings in `res/values/strings.xml` (English); user-visible names say "Melodiscape".
