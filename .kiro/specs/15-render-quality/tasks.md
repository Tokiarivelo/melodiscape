# Tasks — 15 render quality

One task = one commit (`15-render-quality: <n> <summary>`). One phase = one branch, one PR merged to `main`.
Owner: `world-builder`. Each phase ends with before/after shots from `apps/web/scripts/render-diagnosis.mjs`.

## Phase 0 — Diagnosis (`phase-R01-render-quality`)

- [x] 0.1 Diagnosis script, before-screenshots (demo and Living City, phone and desktop), findings in design.md § Diagnosis
  - _Requirements: 1_

## Phase 1 — Resolution, tiers, phone layout (`phase-R01-render-quality`)

- [x] 1.1 `xr/quality-tier.ts`: `RenderQuality` (`high` / `low`), storage key `music-world.renderQuality`, `?quality=`, software-renderer check, pure fps probe verdict; tests (fast-check: verdict, user choice never overridden)
  - _Requirements: 2_
- [x] 1.2 `cappedPixelRatio(dpr, tier)`: `high` ≤ 2, `low` ≤ 1.25, ≥ 1; world host applies the tier and the probe downgrade without reload; `isLowEndDevice` only for object counts; tests
  - _Requirements: 2, 9_
- [x] 1.3 Phone Explore layout: controls collapse behind one menu under 600 px, diorama framed for portrait (skill `design-system`); tests; after-shots
  - _Requirements: 3_
- [x] 1.4 Docs (ADR `docs/decisions/006-render-quality-tiers.md`, `README.md` storage key, `tech.md`), handoff, PR merged

## Phase 2 — Tone, environment, lights, shadows (`phase-R09-render-lighting`)

- [x] 2.1 Tone mapping A/B (ACES, AgX, Neutral) on both worlds against the reference image (skill `world-template`); renderer tone mapping and exposure; `toneMapped = false` fixes; after-shots
  - _Requirements: 4_
- [x] 2.2 `xr/lighting/environment.ts`: one prefiltered environment for `scene.environment` and the polished materials, procedural fallback, dispose; tests
  - _Requirements: 5, 8_
- [x] 2.3 Hemisphere light from the palette; `setLightLevel` on every light; property test
  - _Requirements: 6_
- [x] 2.4 `xr/lighting/sun-shadow.ts`: `high` only, terrain and static decor, bounded update cadence; fog range from `worldSpan` (existing `fogRange`); tests
  - _Requirements: 6, 8, 9_
- [x] 2.5 Optional `fx.exposure` (schema, `make schemas`, default template), docs, handoff, PR merged
  - _Requirements: 4_

## Phase 3 — Post-process (`phase-R10-render-postprocess`)

- [x] 3.1 Spike: can the IWSDK render call be replaced by a composer outside XR? Record the answer in design.md
  - _Requirements: 7_
- [x] 3.2 `xr/post/composer.ts` (`postprocessing`, licence-checked AO, bloom, SMAA, vignette) and a pure render-path selector; tests (never in XR, dispose)
  - _Requirements: 7, 8_
- [x] 3.3 IWER enter/exit VR check (skill `xr-verify`), fx-view and spec 04 deviation notes, docs, PR merged
  - _Requirements: 7, 9_

## Phase 4 — Materials and verification (later)

- [x] 4.1 Remaining surfaces to PBR with KTX2 textures and anisotropy per tier (skill `blender-3d-models` for baked maps)
  - _Requirements: 5, 9_
  - [x] 4.1a Anisotropy per tier (`xr/textures/texture-quality.ts`: 4 on `high`, 1 on `low`, follows tier changes) for detail maps and ground tiles; tests
  - [x] 4.1b KTX2 (Basis) versions of `public/textures` and `public/ground` with JPG fallback (`basisu` v1.60, `scripts/encode-ktx2.mjs`, `xr/textures/surface-texture.ts`, transcoder in `public/basis/`); tests; `ktx2-check.mjs` (design § KTX2 surface textures)
  - [x] 4.1c Shadows on the unlit ground in polished and city worlds on `high` (shadow catchers on the plate top, city ground and territory); tests
  - [x] 4.1d Baked AO for authored models: already in the vertex colours (`Builder.finish`); no normal maps by the model contract (design § Materials decisions)
- [x] 4.3 Lawn and river stripes in far orbit views (ground layers z-fighting): near plane scaled with the orbit distance (`orbitNear`, `ORBIT_NEAR_SHARE`); tests; before/after Explore shots (design § Depth precision in orbit views)
  - _Requirements: 9_
- [x] 4.4 Building shadows on the ground in the Walk view: city buildings (unlit) flagged as casters (`markShadowCaster`, worlds whose ground catches shadows); `walk-shots.mjs` plays in English and takes `MW_HIDE` A/B shots; tests (design § Building shadows in the Walk view)
  - _Requirements: 6_
- [ ] 4.2 Measure both tiers on a mid phone and a Quest 3, restore the Quest budget before any Quest release (human)
  - _Requirements: 9_

## Phase O2 — The look of a game (`phase-O2-game-look`, from `docs/game-dev-terms.md`)

- [x] 5.1 `look-shots.mjs`: the same instant and place with and without each term, graphics card timed alone; lamp pools follow the hour while the song is paused
  - _Requirements: 9_
- [x] 5.2 Shadows fitted round the viewer, coloured by the sky, drawn only with what stands in their box and in a lighter shape; tests
  - _Requirements: 6, 9_
- [x] 5.3 Air that takes the colour of the sky behind each thing, sun through the leaves; tests
  - _Requirements: 6_
- [x] 5.4 Blades of grass round a walker; tests
  - _Requirements: 5, 9_
- [x] 5.5 The lens: contact, shafts, colours of the hour, smooth edges for the machines that have the time; tests
  - _Requirements: 7, 9_

## Phase O3 — a world for every device (owner, 2026-12-29)

Measured on the owner's phone (TCL T702W, Mali-G57 MC2, 4 GB): Living City at 3 to 9 pictures a second, 1.9 GB of buffers. Design § A world for every device.

- [x] 6.1 One copy of each model, in small numbers; the light tier keeps only the vertices it draws; tests
- [x] 6.2 The sharpness also helps a device at three pictures a second; tests
- [x] 6.3 Near before far, woods by sides, noise read in a small cube, levels by the size of a pixel; tests
- [x] 6.4 No hole in the program of a wall; leaves and forests in two steps, outline then colour; the ground by tiles; tests
- [x] 6.5 Nothing that stands still is worked out again; a far bush is a ball; the plain is never white while its texture comes; tests
- [x] 6.6 `phone-check.mjs`: the phone test over USB in one command; shadows with a matter of their own; before and after in `design.md`

## Phase O4 — the demo is the Living City (owner, 2026-12-29)

- [x] 7.1 Living City as the only built-in world, its centre standing at the first second, the walk beginning at its best place, a clear evening; the plate world out of the product; tests
- [x] 7.2 The start place holds in every city (metro counted by its apparent size, plan of the demo brought with the page, towers loaded first), no street lamp before the eyes; cover and README picture of the new place; tests
- [x] 7.3 The demo measured on the owner's phone (`phone-check.mjs`): works, as fast as the same town before this phase; still slow, next step in `design.md`
- [x] 7.4 Compressed textures under the security rule of the site: the transcoder makes no code from strings any more; `csp-check.mjs` opens a page under that rule; test
