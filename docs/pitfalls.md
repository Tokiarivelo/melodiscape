# Pitfalls (moved out of `docs/handoff.md` § 5 to keep the session start cheap)

Read the group of the area you touch. The few that bite every session stay in the handoff.

## API, analysis and director

- `basic-pitch` 0.4.0 requires TensorFlow < 2.15.1 (no Python 3.12 wheels): `apps/api/pyproject.toml`
  `override-dependencies` removes it and runs the bundled ONNX model. Do not "fix" that override.
- torch / torchaudio must come from the PyTorch CPU index (`[tool.uv.sources]`); a plain PyPI torch pulls ~3 GB of
  CUDA. Disk on this laptop is ~98 % full: watch `df -h` before adding models or images.
- Docker worker: librosa/numba needs `NUMBA_CACHE_DIR` (set in the Dockerfile and Compose); without it Basic Pitch fails
  with "cannot cache function ... no locator available" after minutes of Demucs.
- Never import analysis infrastructure (torch, librosa) at module level in code the API process loads.
- `.gitignore` ignores audio except `apps/api/tests/fixtures/*.{wav,mp3,flac}` and `apps/web/public/demo/*.mp3`.
- Generated TS (`templates/generated`) and `packages/schemas` come from `make schemas` — never edit by hand.
  zod does not re-check pydantic `model_validator`s (analysis invariants, zone bounds).
- Local API without Docker: `DATABASE_URL=sqlite+aiosqlite:///<file> uv run alembic upgrade head` then uvicorn;
  `next dev` with `DEV_API_URL`. Sign-in links appear in the api log (`auth.sign_in_link`, console sender).
- Rate limits (director, sign-in, publish, upload) are in memory per uvicorn worker (2 workers → up to 2×).
- Director: change any prompt → bump `PROMPT_VERSION`; mock output changes → bump `MOCK_MODEL`.
  `director/infrastructure/default_template.json` must equal the web `templates/default/living-city.json` and the store's file (tests).
- `anthropic` 2.x uses `httpx2`: mock its transport with `httpx2.MockTransport`.
- Muse and Bedrock adapters, and the SMTP sender, were never run against live services (no credentials).
- Body limits live in two places (`main.py` `path_limits` and the Caddyfile): a new upload route needs both.
- Production `create_app` raises on `SESSION_COOKIE_SECURE=false` / `http://` `PUBLIC_BASE_URL`: tests that build a
  production app must pass an https `public_base_url`.

## Web, XR and browser tests

- The world root (`WorldCanvas`) is `fixed inset-0`: in a page box it fills the nearest ancestor with `contain`,
  `transform` or `filter`, not its parent. Put `[contain:layout_paint]` on the box the world must fill (editor stage).
  World overlays can hide on a short world with `[@container_world_(max-height:…)]:hidden`. Bottom overlays of the
  world stack on `--mw-dock-h` (the editor's preview bar publishes it too), `--mw-world-tools-h` (floating Colors /
  Layers pills) and `--mw-world-lyrics-h` (lyric lines): never a fixed `bottom-NN`.
- `xr-check.mjs` ends with a console check that fails on `500` from `/api/*` when no backend runs (not an XR failure).
- `xr-check.mjs` reads `IMMERSIVE_START_Z_M` and `VR_DIORAMA_DISTANCE_M` from `xr/constants.ts`; never copy a tuned constant
  into a script (the −30 m copy failed after I35/I36). Target sliders by name (`Song position`), not `input[type=range]`.
- Seeds: anything that must stay the same during a run (seed, salt) lives outside the play page (module or
  `PlayerProvider`): the page unmounts on every visit to the library while the shared player keeps playing.
- Playwright `fill()` on the timeline is sometimes dropped once after playback (mouse and keyboard seeks work); verify
  the slider value and retry (`seekTo` in `xr-shared-player-check.mjs`). Cinema mode hides controls: move the mouse first.
- Surface textures: a new or replaced JPG in `public/textures` / `public/ground` needs its `.ktx2` (`scripts/encode-ktx2.mjs`,
  `basisu` in `~/.local/bin`), else the KTX2 one shown is stale. The transcoder is patched (`scripts/basis-no-eval.mjs`): as delivered it makes code from strings, which the CSP of the site forbids. Keep `-y_flip`: `KTX2Loader` never flips, `TextureLoader` does.
- Navigation UI must not sit at the bottom of the canvas: the player bar covers it (controls are top-right).
- Next's route announcer is an empty `role="alert"`: in browser tests select `p[role=alert]`.
- IWSDK 1.1.0: never run two `World.create` at once — use `createMusicWorld` (queued). Its canvas follows the
  window: 2D controls must be absolutely positioned above it.
- Next 16 auto-writes `apps/web/AGENTS.md` on `next dev`; disabled with `agentRules: false` — keep it off.
- `three` must stay aliased to the super-three version IWSDK depends on; bump both together.
- Colors are linear in three.js: use `lightness()` (`xr/palette.ts`) for perceived brightness factors.
- `bravura-outlines.ts` is generated: rerun `scripts/extract_bravura_glyphs.py`, never edit by hand.
- Playwright: `executablePath` `~/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome`, `--use-angle=vulkan` to
  see the world. A scratch script must import `playwright-core` by absolute path (`apps/web/node_modules/...`).
- IWER: panel clicks need `MW_ANGLE=vulkan` for `xr-check.mjs`. Dev-only globals `window.__mwWorld` /
  `__mwXRDevice` are read by it; keep them development-only. The VR panel has only 4 template slots.
- Panel text uses the bundled MSDF Inter font: no U+2212 minus or other missing glyphs (rendered as boxes).
- Auth: every web call with a body goes through `apiFetch` (`src/lib/api-client.ts`), or signed-in users get
  `403 CSRF_FAILED`. Tests use `base_url="https://test"` so the `Secure` cookies are sent.

- Headless Chromium picks the system language (often `fr`): Playwright scripts that click by label must open the page
  with `locale: 'en-US'` (`xr-check.mjs`, `blank-ratio.mjs` do).

- Stripes on flat ground seen from far (lawns, river) are depth fighting, not shadows: stacked ground layers need
  depth resolution, which the orbit near plane gives (`orbitNear` in the navigation system). Do not set `camera.near`
  elsewhere for orbit views, and keep the fixed near plane in walk, ride and XR.

- `SunShadow` lets only lit opaque materials cast: an unlit mesh that should cast (city buildings) needs
  `markShadowCaster`. A/B shots of shadow catchers must hide the casters, not the catchers (`markCasters` re-shows them).

## Tooling, infra and process

- pnpm is v12 here: offline installs need `--offline --trust-lockfile`; `pnpm run` may auto-install first (verify-deps).
- Do not add a `packageManager` field to `package.json` (corepack download times out here).
- No repo Prettier config: format with `npx prettier --print-width 120 --single-quote` on the files you touch only.
- Do not `pkill -f "<pattern>"` from the agent shell: it kills the shell itself; keep PIDs.
- New external origin in the web app (CDN, presigned S3 URLs) → extend the Caddy CSP, or it is blocked silently.
- Never `docker volume prune` on the server (pgdata, storage, Let's Encrypt certificates).
- Deadline: Kiroween submission **2026-12-04 14:00 PT**; demo audio must be royalty-free.

## Added 2026-11-24 (tooling session)

- pnpm is v12 here: offline installs need `--offline --trust-lockfile`; `pnpm run` may auto-install first (verify-deps).
  Never interrupt a running `pnpm install` (it half-breaks `node_modules`).
- Old `pgdata` volume + changed `POSTGRES_PASSWORD` → `make db-password`.

- **Plans with roads (circular, free)**: any new placement (lot, garden, prop, lamp, signal) must pass `onStreet(city, x, z, radius)`; the old grid lines of a free plan are invisible, never place anything on them. Followed vehicle ≠ drawn vehicle when a street car only exists after its note lands: the roadster is drawn from the route pose.

## Lyrics (Whisper)

- faster-whisper 1.2.1 decodes a file path with PyAV and passes `metadata_errors`, which PyAV 19 removed: every
  transcription failed silently (`analysis.lyrics_asr_failed error=TypeError`, 0 lines). `whisper_lyrics.py` hands it
  a 16 kHz mono array instead; never give it a path again.
- A sung voice gets a high `no_speech_prob` (0.65-0.87) with correct words: only drop a segment as silence when the
  words are doubtful too (`is_sung_text`). Model `base` ~40 s per 4-min song (CPU), `small` ~250 s and far closer text.
- Blender from snap: `/snap/bin/blender` is the `snap` launcher, which cannot start in the bwrap jail. The converter
  runs `/snap/blender/current/blender` (resolved) and binds its folder read only (`blender_binary`). Blender 5 imports
  a broken OBJ as an empty scene without error: `blender_convert.py` exits when no mesh has a face.
- `xr/sharpness.ts` starts again after a gap of 400 ms: at 3 pictures a second it never asks for fewer pixels (measured 2026-12-29, sharpness stayed at 2).

## Duel (2026-12-31)

- After any change of `rules.ts`, `sheet.ts` or `commands.ts`: `node scripts/duel-combos.mjs --write` (from `apps/web`), raise `RULES_VERSION`, then `duel-balance.mjs`. The times of the combos are made by the rules.
- A combo is shown to a character only if its powers allow it (`combosOf(sheet)`): a new fighter without blows of its own needs its rhythm in `combo-times.ts`, or it plays by the water's times and a demonstration may miss. `combos.test.ts` tells.
- `/duel` draws the opponent by chance: a measure passes by `?show=1`, `?at=`, or writes `theirs` in `mw.duel`.
- Two init scripts joined without `;` for `addInitScript` fail in silence: several runs of a measure had their option off. Check that an option of a measure did something before reading its number.
- `duel-line-check.mjs` without a graphics card: `--blind`, or the time to draw is counted as the time of the line. It needs the API **and Redis** (rooms); without Redis `POST /api/duels` answers 500.
- A control read once a picture loses a touch shorter than a picture: keep what was pressed until it is read (`hands.ts`).
