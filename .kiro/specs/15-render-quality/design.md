# Design — 15 render quality

Plan and target feel: `docs/rendering-upgrade-plan.md` (reference project `mitsinjo-grid`, ideas and non-R3F libraries
only). This file records what the code really does and the decisions taken from it.

## Diagnosis (phase 0, 2026-12-07)

Script: `apps/web/scripts/render-diagnosis.mjs` (needs `make dev-web`; reads the dev hook `window.__mwWorld`).
Run: `MW_ANGLE=vulkan node apps/web/scripts/render-diagnosis.mjs http://localhost:3001 [--tag=… --path=…]`, then convert
the PNGs to WebP. Output in `docs/screenshots/render/`: `before-<world>-<profile>.webp`, `diagnosis-<world>.json`.
Worlds: `demo` (Neon Nocturne, default template) and `living-city` (`?template=…0004`), seeked to 60 % (0:34).
Profiles: desktop 1440×900 DPR 1; phone 390×844 DPR 3 reporting 8 cores and 4 GB (`phone-mid`) or 8 GB (`phone-high`).
GPU: Intel Iris Pro P5200 through ANGLE Vulkan.

| Fact | demo | living-city |
|---|---|---|
| Renderer pixel ratio on the phone (DPR 3) | 1 | 1 |
| Tone mapping / environment / shadow map | none / none / off | none / none / off |
| Lights | ambient 0.6 white + directional 1.2 `#c9b8ff` | same |
| Fog (near–far) | `#211a3e`, 14–58 | `#b5d5e5`, 382–1583 (phone 456–1888) |
| Visible materials | 30 Basic, 6 Shader, 1 Standard, 5 others | 72 Basic, 11 Shader, 30 Standard, 2 others |
| `toneMapped = false` | 11 | 19 |
| Draw calls / triangles (desktop) | 31 / 77 k | 109 / 7.7 M |
| Mean luminance (0–255) / share of dark pixels | 22 / 87 % | 95 / 8 % (phone 2 %) |

### Causes

1. **Pixelation: confirmed.** The canvas renders at DPR 1 on a DPR 3 phone in every profile. In production a phone gets
   DPR 1 as soon as it reports 4 GB or less (`isLowEndDevice`): Chrome rounds `deviceMemory` down to a power of two, so
   most 4–6 GB Android phones report 4. In development there is a second cause: IWER rewrites `navigator.userAgent` to
   Quest 3, so every dev profile counts as a headset. The diagnosis cannot show `high` on a phone until the tier no
   longer depends on these hints (task 1.1).
2. **"Nothing visible" on a phone: mostly layout, not light.** In Living City the scene is bright (luminance 95), but the
   Explore toolbar (view, ride, line, car and camera buttons, about 20 controls) covers roughly 60 % of the 390 px screen,
   and the diorama is small in portrait. In the default template the scene is dark by design (night, luminance 22,
   87 % dark pixels) and the diorama fills about a quarter of the canvas. New requirement 3.
3. **Flat, "old game" look: confirmed.** No tone mapping, no environment, no shadows, one white ambient. Most of the
   world is unlit: lights, IBL and shadows only reach the 30 `MeshStandardMaterial` of Living City (1 in the default
   template). Tone mapping, exposure and post-process reach everything. Lighting work pays off for city worlds;
   the default template depends on tone mapping and bloom.
4. **Performance headroom is small.** Living City draws 7.7 M triangles in 109 calls at DPR 1. Moving to DPR 2 costs 4×
   the fragments; the fps probe (requirement 2) is required, not optional.

### Decisions from the diagnosis

- Phase 1 adds the phone layout fix (requirement 3) next to the pixel ratio work.
- Tone mapping is chosen by an A/B check (ACES, AgX, Neutral) against the reference image, not set to ACES up front.
- The IBL work reuses the polished materials' `sky` texture as the single environment (requirement 5).
- `isLowEndDevice` keeps only object counts (`townInstanceCap`); the dev IWER user agent must not decide the tier.

## As built (phase 1)

- `xr/quality-tier.ts`: `qualityStore` (`?quality=`, stored choice `music-world.renderQuality`, software renderer → `low`)
  and `FpsProbe` (frame gaps over 1 s restart it, so a hidden tab is never judged slow). The world host feeds the probe
  from `onFrame` outside XR and refits the canvas when the tier changes.
- Since ADR 011 the ratio follows the pace (`xr/sharpness.ts`). Before: `cappedPixelRatio(dpr, tier)`: `high` ≤ 2, `low` ≤ 1.25. Measured on the Intel iGPU: Living City on the phone profile is
  downgraded to `low` by the probe (1.25, 487×1055); `?quality=high` gives 2 (780×1688).
- Phone Explore toolbar: under `sm` only Explore, Walk, Ride (and Get off) stay; presets, routes, reset, View and the note
  editor open behind **More** (`aria-expanded`). After-shots: `docs/screenshots/render/after-1-*.webp`.
- No UI to choose the tier yet (only `?quality=`): added in phase 2 (account menu, task 2.5).

## Tone mapping (task 2.1, 2026-12-07)

A/B with `render-diagnosis.mjs --tone=none|aces|agx|neutral` on the desktop profile, seeked to 0:34; grids
`docs/screenshots/render/tone-ab-{demo,living}.webp`, compared with `assets/reference-image-original.png`.

| Tone mapping | Default world (luminance) | Living City (luminance) | Verdict |
|---|---|---|---|
| none (before) | 22, violet haze background | 94 | flat, highlights clip |
| ACES | 12, background crushed to black, neon dulled | 92, darker water | too dark for a night world |
| **AgX** | **17**, background dark navy near `#07051a`, city spikes roll to white like the reference | **96** | **chosen** |
| Neutral | 12, darker overall, saturation kept | 87 | second choice |

Decision: `renderer.toneMapping = AgXToneMapping` in `world-host.ts` right after `World.create` (renderer-level, so XR
too), exposure `TONE_EXPOSURE = 1` (`constants.ts`). The 11 (default) and 19 (Living City) materials with
`toneMapped = false` keep their exact colour. After-shots: `after-2.1-*.webp`. The carousel miniatures
(`miniature-stage.ts`) keep their own renderer without tone mapping.

## Environment (task 2.2)

- `xr/lighting/environment.ts`: `withFallback(load)` never rejects; a failed or empty HDR load gives a procedural
  64×32 equirectangular night gradient (`fallbackEnvironment`, page singleton). `loadSkyEnvironment()` (polished
  materials) now uses it, so reflections never vanish on a network error.
- `world-systems.ts`: the same texture becomes `scene.environment` for every PBR material without its own `envMap`,
  at `BASE_ENVIRONMENT = 0.6`, scaled by `setLightLevel` like the ambient and sun lights.
- Measured (desktop, 0:34): default world luminance 17.2 (17.1 before), Living City 97.2 (96); draw calls unchanged
  (31, 109). Shots `after-2.2-*.webp`.
- Known limit: the environment is the night-sky HDR for every template, daylight worlds included. A per-template sky
  environment (day / sunset / night) is a follow-up, not needed for phase 2.

## Lights (task 2.3)

`HemisphereLight` replaces the flat white `AmbientLight` 0.6: sky = white tinted 22 % toward `palette.secondary`, ground
= white tinted 45 % toward `palette.terrain` (`hemisphereColors`, `palette.ts`; never a dark light on night palettes),
`BASE_HEMISPHERE = 0.8` for the same average fill. `lightIntensities(level)` (pure, property-tested) drives the
hemisphere, the sun and `scene.environmentIntensity` together within `MIN..MAX_LIGHT_LEVEL`. Measured: default world 17.1,
Living City 97.3, draw calls unchanged. Shots `after-2.3-*.webp`.

## Sun shadows (task 2.4)

- `xr/lighting/sun-shadow.ts` (`SunShadow`, driven by a `SunShadowSystem` in `world-systems.ts`): on only when
  `shadowsWanted(quality, inXr)` (`high` and no XR session), so the headset and `low` keep the blob shadows. One
  2048² PCF soft map; `shadowMap.autoUpdate = false` and a refresh at most every `SHADOW_UPDATE_SEC = 0.25` s of render
  time (property-tested), so growing structures never force a shadow pass per frame. Opaque lit meshes cast and receive;
  glow, staff and notes (unlit or transparent) are untouched. The sun keeps its direction and now sits one terrain size
  away; the shadow box (`shadowBox`) covers 0.6 × terrain size each side, scaled to world units (table-top or immersive).
- Fog already follows the world span (`fogRange`, `scale.ts`); nothing to change.
- Measured (desktop, headless Playwright on the iGPU, absolute fps not meaningful there): default world 29.5 → 29 fps,
  Living City 3 → 2.7 fps, draw calls 109 → 132 on refresh frames. Shot `after-2.4-living-city-low-vs-high.webp`.
- Known limit: the ground of the current worlds is unlit (Basic/Shader materials), so shadows fall on buildings and
  props but not on the terrain; a lit ground (or a shadow-receiving shader chunk) is a follow-up for phase 3.

## Exposure and quality switch (task 2.5)

- `fx.exposure` (pydantic `Fx`, 0.5–2, default 1; schemas regenerated): `templateExposure()` (`world-systems.ts`,
  property-tested) sets `renderer.toneMappingExposure = TONE_EXPOSURE × fx.exposure` in `setScene`. The default
  template keeps the default (1), so it needs no change.
- Account menu (since ADR 012 **3D quality: Auto / Light / High**, `features/theme/components/QualityChoice.tsx`, en/fr/mg) reads
  `qualityStore` with `useSyncExternalStore` and stores the choice (`qualityStore.choose`), which the fps probe never
  overrides. This closes the "no UI to choose the tier" note of phase 1.

## Post-process spike (task 3.1)

Question: can the IWSDK render call be replaced by a composer outside XR, without patching `@iwsdk/core`?

Probe (runtime, Playwright on `/play/demo`, wrapping `renderer.render` for one second): 20 frames → 20 calls, all
`render(world.scene, world.camera)` to the screen (no render target), called from three's `onAnimationFrame`
(`renderer.setAnimationLoop`) inside IWSDK's `render`. No other pass, `autoClear = true`.

Answer: **yes**. `xr/post/` wraps the instance method `renderer.render`: when the render path is `post` (pure selector:
`high` tier, no XR session presenting, post enabled) and the call is the world scene and camera to the screen, it runs the
composer instead; the composer's own `RenderPass` calls the original method (re-entrancy guard). Any other call (XR,
miniatures, a render target) goes straight through, so entering VR restores the direct path on the next frame.

Library: three's own `examples/jsm/postprocessing` (`EffectComposer`, `RenderPass`, `GTAOPass`, `UnrealBloomPass`,
`SMAAPass`, `ShaderPass` + `VignetteShader`, `OutputPass`), MIT, shipped with three: no new dependency and no
super-three version mismatch, unlike the `postprocessing` package. `OutputPass` applies the renderer tone mapping (AgX)
and sRGB, so the composer path looks like the direct one before the effects.

## Post-process as built (task 3.2)

- `xr/post/render-path.ts` (pure, tested without WebGL): `renderPath({ quality, inXr, reducedEffects })` is `post` only in
  `high`, outside XR, effects not reduced (the account menu's "Reduce effects" also turns it off); `wrapRender`
  intercepts `renderer.render(world.scene, world.camera)` to the screen and runs the composer, everything else passes
  through; `postBloom(fx)` keeps `fx.bloom` on `flat` worlds and none on `polished` ones.
- `xr/post/composer.ts`: scene → clamp (NaN/Inf, max 12) → `UnrealBloomPass` (threshold 1, strength `fx.bloom × 0.25`)
  → `SMAAPass` → vignette. Installed in `world-systems.ts` next to the sun shadows, disposed with them.
- **Tone mapping kept per material.** An `OutputPass` tone-maps every pixel, including `toneMapped = false` materials
  (sky, glow, staff): Living City turned grey. three applies per-material tone mapping and the sRGB output only to the
  screen or an XR target, so the composer's two targets are flagged `isXRRenderTarget` with `SRGBColorSpace` (without
  the colour space three throws `fromXYZ` of undefined). The scene pass then matches the direct render pixel for pixel,
  and only the opted-out HDR glow exceeds 1: the bloom picks the neon, never lit surfaces. **Risk**: this relies on
  three internals; recheck with `render-diagnosis.mjs` (low vs high) on every three upgrade. Guarded by a test:
  `COMPOSER_CHECKED_THREE_REVISION` (`xr/post/composer-revision.ts`, r185) must equal three's `REVISION`, so an upgrade
  fails `render-path.test.ts` until the render is rechecked and the number bumped.
- **Deviations from requirement 7.** No ambient occlusion: `GTAOPass` blackened the additive staff and notes and
  rendered Living City black, and needs a second geometry pass (Living City draws 7.7 M triangles); baked AO in the
  authored models is left to phase 4. Bloom on `polished` worlds is half the template's (`POLISHED_BLOOM_SHARE` 0.5).
  It was first off (grey haze blamed on the photographic sky); measured on 2026-12-07 after the tone-mapping fix, the
  Living City scene pass has no sky pixel above 1 (3 % of the frame above 1: staff ring, lamps), and a full-strength
  bloom left the sky clean. The photo sky shader now clamps its output to 1 (lightning flash included), so it can never
  cross the threshold.
- Measured (desktop, headless iGPU, relative only): default world 26 → 20 fps, Living City 3.1 → 3.0 fps. Shot
  `after-3.2-low-vs-high.webp`. The fake bloom of `fx-view.ts` (additive halos) stays: it is what XR and `low` show.

## XR verification (task 3.3, 2026-12-07, IWER in headless Chromium on the Intel iGPU)

Enter VR (IWER, Quest 3 profile) and exit through `session.end()`, five times, on `/play/demo?quality=high`, counting
`renderer.render` calls for 2 s in each state:

| State | World renders | Composer pass renders | Shadow map |
|---|---|---|---|
| Desktop before VR | 168 | 1512 | on |
| In VR (×5) | 62–71 | **0** | **off** |
| After VR (×5) | 158–166 | 1422–1494 | on |

- The post path and the shadows switch off on the first XR frame and come back on the first frame after exit, every time.
- Memory: geometries 24 → 44 and textures 23 → 34 on the first entry (IWSDK controllers and the VR panel), then stable
  over the five round trips: no leak.
- The console warning `WebGLRenderer: Can't change size while VR device is presenting` came from IWER: on session end
  it fires a window `resize` before three stops presenting, and IWSDK's resize handler calls `setSize`. three refused it
  anyway; `dropResizeWhilePresenting` (`world-host.ts`) now drops it silently, and `fit()` refits on the way back.
  Checked: two enter/exit rounds in `low` and `high`, no warning.
- Not done here: Quest Browser fps (no headset on this machine; requirement 9 asks for it before any Quest release).

## Texture filtering per tier (task 4.1a, 2026-12-08)

`xr/textures/texture-quality.ts` holds the page's shared textures (`textureQuality.track(texture)`): the polished detail
maps (`loadDetailMaps`) and the ground tiles (`environment-view.ts`, before at a fixed 8). Anisotropy is 4 on `high`
and 1 on `low` (`ANISOTROPY`); three clamps it to the GPU maximum at upload. A tier change sets the new value on every
tracked texture and uploads the loaded ones again once (filtering is fixed at upload). XR keeps the tier it has: the
light path comes from the tier, not from the session. KTX2 (4.1b): § KTX2 surface textures.

## Shadows on the ground (task 4.1c, 2026-12-08)

The ground stays unlit on purpose: its vertex colours carry the look (and the mountain haze), and a lit material would
shift every colour of the default world. Instead `xr/lighting/shadow-catcher.ts` adds a *shadow catcher*: a mesh that
shares the ground geometry with a `ShadowMaterial` (opacity `SHADOW_CATCHER_OPACITY = 0.35`, no depth write, polygon
offset towards the camera), so only the sun's shadow is drawn over the unchanged colours. Catchers sit on the plate top
(`terrain-view.ts`), the city ground (`city-view.ts`, same `uReveal` radius as the streets: no shadow on ground not yet
revealed) and the territory (mountains, roads out). `SunShadow` shows them on each shadow refresh and hides them when
shadows go off (`low`, XR, dispose), so `low` and the headset pay no draw call. Worlds: `groundCatchesShadows(template)`
= polished, or a town or city off the plate (same rule as the photographic sky); Neon Nocturne keeps its look.
Meadow rocks (instanced decor) are left out. Checked with `render-diagnosis.mjs` (Living City, 0:34, `high` vs `low`,
GTX 960M): three `ShadowMaterial`s in the scene, no new artefact; the stripes on lawns and river are in both tiers
(pre-existing z-fighting of the environment ground with the city ground), and building shadows are faint at overview
distance. A close Walk view check during playback is still to do.

## Materials decisions (tasks 4.1b and 4.1d, 2026-12-08)

- **Authored models (4.1d)**: AO is already baked into the vertex colours of every GLB by `Builder.finish`
  (`scripts/blender/build_models.py`, `ao_strength`, default 0.45). Baked normal maps are not added: the model contract
  (skill `blender-3d-models` § 0) is one mesh, vertex colours, no material and no texture, with fine detail drawn in
  the shader (`authoredBuildingMaterial`, the polished detail maps). A per-model texture would add a texture bind per
  kind and break the one-draw-call merge of `bakeModel`. The plan's step 3 is answered by the existing bake.
- **KTX2 (4.1b)**: done 2026-12-08, see § KTX2 surface textures below (open question 26 answered by the owner).

## Depth precision in orbit views (task 4.3, 2026-12-08)

The stripes on lawns and the river of Living City (both tiers) were depth fighting, not shadows: Explore orbits ~450 m
from the plate with the immersive near plane of 0.15 m and a far plane of 3600 m, so the depth buffer resolves only
~8 cm there (z^2 / (near x 2^24)). The plate top, the territory and the city ground share the same height and the river
sits 7 cm above them. Hiding the plate top removed most stripes (probe in Explore, GTX 960M).
Fix: the navigation system sets `near = max(cameraNear(mode), distance x ORBIT_NEAR_SHARE)` (`orbitNear`, share 1 %)
for orbit poses (Explore, cinematic), with the camera's real distance (`viewDistanceScale`). It writes the projection
only when the value changes. Walk, ride and XR get the fixed near plane back (WebXR takes `depthNear` from this camera).
At 450 m the near plane is 4.4 m and the resolution ~3 mm: no stripes in `low` or `high`, nothing clipped in the frame.
No polygon offset or height change on the ground layers: the river and the shadow catchers keep their order.

## Building shadows in the Walk view (task 4.4, 2026-12-08)

The close Walk view check left open by 4.1c showed no building shadow on the ground. `markCasters` lets only lit opaque
materials cast (`isShadowMaterial`), and the city buildings use the unlit window shader (`MeshBasicMaterial`): 21
building meshes never entered the shadow map, only trees, cars and props did. Fix: an opaque unlit mesh can carry
`userData.mwCastsShadow` (`markShadowCaster`); `SunShadow` lets it cast, never receive (an unlit surface shows no
shadow). `structure-view.ts` flags the building meshes (base and variants) only when `groundCatchesShadows(template)`,
so Neon Nocturne is unchanged. Cost: the instanced buildings in the shadow pass, refreshed at most 4 times a second, `high` only.
Checked in Living City at 0:22 (GTX 960M, `high`): the street beside the towers lies in their shadow, the Explore
overview shows short shadows at the building bases and no artefact.
Ways of checking: `walk-shots.mjs` opened the page in the system language and its "Play" click hit "Play with the
notes", so earlier Walk shots were taken at 0:00; it now opens in English, matches accessible names exactly, and
`MW_HIDE=<regex>` takes the same frame again with those meshes hidden. Do not A/B the catchers with it:
`markCasters` shows them again within 0.25 s; hide the casters instead (`MW_HIDE='^structures:building'`).

## KTX2 surface textures (task 4.1b, 2026-12-08)

- **Files**: each `public/textures/*.jpg` (15 maps, 256²) and `public/ground/*.jpg` (5 tiles, 512²) has a `.ktx2` twin
  made by `scripts/encode-ktx2.mjs` with `basisu` v1.60 (basis_universal, Apache-2.0, built from source into
  `~/.local/bin`). Colour maps and ground tiles: ETC1S `-q 255` sRGB; roughness: ETC1S `-linear`; normal maps: UASTC
  level 2 with RDO 1 and `-normal_map` (ETC1S blocks break normals). All with mipmaps and `-y_flip`: `TextureLoader`
  flips JPGs (`flipY`), `KTX2Loader` cannot flip, so the stored data is flipped once at encode time and both files map
  the same way. Checked by unpacking with `basisu -unpack`: against its JPG each map is 35–40 dB PSNR once flipped back
  (about 20 dB unflipped, so the flip is right).
- **Runtime**: `xr/textures/surface-texture.ts` — `enableKtx2(renderer)` (world host, once per page, after the world
  is created; a renderer that cannot report formats keeps the JPG path) builds a `KTX2Loader` with the transcoder from
  `public/basis/` (prebuilt basis_universal v1.60 transcoder, `LICENSE.md` there). `loadSurfaceTexture(stem)` tries
  `<stem>.ktx2`, falls back to `<stem>.jpg` on any error, then sets repeat, colour space and the tier anisotropy
  (`textureQuality.track`). Detail maps (`loadDetailMaps`) and ground tiles (`groundTexture`, now a cached promise; a
  tile that loads after the landscape changed is dropped) use it.
- **Cost**: GPU memory of these maps from about 12 MB (RGBA8 + mips) to about 1.75 MB (BC1/ETC2 for ETC1S, BC7/ASTC
  for UASTC), no JPG decode on the main thread. Download grows: 704 KB of KTX2 instead of 411 KB of JPG, plus the
  transcoder (770 KB, cached). Worth it for the Quest/PICO path and for larger maps later.
- **Checks**: `ktx2-assets.test.ts` (every JPG has its KTX2, transcoder present), `surface-texture.test.ts` (order and
  fallback); `scripts/ktx2-check.mjs` (Living City: 13 of 17 scene maps compressed, the 4 others are generated canvas
  textures; `--jpg` blocks KTX2 and requires the fallback); `xr-check.mjs` 30/30 with KTX2. Scene A/B shots
  (`walk-shots.mjs` with `MW_NO_KTX2=1`) are not comparable pixel by pixel: notes and instances land at slightly different
  times between runs, so the texture comparison is done on the unpacked files instead.
- **Adding a texture**: put the JPG in `public/textures` or `public/ground`, run `node apps/web/scripts/encode-ktx2.mjs`
  (`BASIS_SRC=<checkout>` only to refresh the transcoder); the asset test fails until the KTX2 exists.

## Only what the camera sees (O1, 2026-12-28)

- `cullTwins(scene)` (`xr/shapes/lod-twins.ts`), installed by `installMusicSystems`: at each picture `scene.onBeforeRender` hands the
  real camera to every `LodTwins` of the scene, which puts the instances it sees first in the buffers and draws only those. The test
  is made after the scene and the camera have moved, before the buffers are sent: no picture is late, nothing pops at the edge.
  `onBeforeShadow` / `onAfterShadow` give the shadow map all of them. A headset keeps what either eye sees. The box of a
  model, wide enough to turn on itself, is 1.25 times its real one (wind, swimming, propellers move points in the shader). Buffers are written again only when an instance, the
  camera or the town has moved.
- A new repeated model goes through `LodTwins` / `MatterSwarm` and gets this for nothing; a plain `InstancedMesh` with
  `frustumCulled = false` draws all its copies. The trains (`transit-view.ts`, 80,000 triangles a car, 36 cars) moved to it.
- Proof: `apps/web/scripts/cull-check.mjs` draws the same instant with and without culling and compares every pixel. Living City, Walk,
  `high`, 1280x720, GTX 960M, four directions: **0 pixel differs**, 16.1 M triangles become 6.3 to 6.7 M (settled views), 11 to 35 % less time a
  picture (the card was at 87 °C, its clock moves: take the times as a range).
- Tried and dropped: drawing near levels first to save covered pixels: 78.3 ms against 78.1 ms.
- A world kept off the page (`world-keepalive.ts`) rests: `renderPath` answers `rest`, its views and shadows stop
  (`MusicScene.setResting`). Miniatures draw only on the screen and when something moved; a figure scrolled away waits.
- Still slow, not solved here: the song that makes a chibi (`?make=chibi`) in cinema mode draws the scene five times a picture (three shadow
  lamps, hollows, picture: about 730 draws). On this laptop it runs near 11 pictures a second, so `FrameBudget` gives the cinema look
  up after a few seconds; at a pixel ratio of 1 its first step (`pixels`) changes nothing.
- The player's clock (`use-playback-time.ts`) rendered the bar at every picture; it now renders 20 times a second while the song plays (less than a pixel of slider), and at once when it stops or jumps.

## The look of a game (phase O2, 2026-12-28)

From `docs/game-dev-terms.md`, compared with what the worlds under an open sky already had. Kept before: noise, PBR matters, AgX, bloom, HDRI, levels of
detail, wet streets. Added, each a switch of `lighting/look.ts` (`LOOK`, `__mwLook` in development):

| Term | Where | Tier |
|---|---|---|
| 5 shadows | `sun-shadow.ts`: box of 110 m in front of a walker (it was 168 m on the centre of the town: 8 cm a point, none near its edge), opened with the height of the eye, moved by whole points; map 4096 where textures of 16384 exist; both faces cast (a car has no floor); soft edge | `high` |
| 5 colour of a shadow | `shadow-catcher.ts` multiplies the ground by `GROUND_SHADE` (light of the sky ÷ light of sun and sky, half of its blue) | `high` |
| 10 air | `air-fog.ts` completes the fog chunks of three once: one array of 28 numbers shared by every material; colour of the sky behind the thing, layer on the ground | all |
| 6 leaves | `matter-shading.ts`, `SUN_THROUGH` | all |
| grass | `lawn-map.ts` (the ground of the town drawn from above on the processor: green, height) and `grass.ts` (two rings, 27,920 tufts of 6 blades, placed in the shader) | `high` |
| 4 contact, 18 shafts, 19 grade | `post/lens.ts`, from the depth of the scene pass; replaces clamp and vignette under an open sky | `high` |
| edges | `post/smooth-edges.ts`: 4 samples a pixel only on a machine that holds 60 pictures a second, taken back for good if it loses them | `high` |

- The sun has meshes of its own (`castShadows` in `lod-twins.ts`), which hold only what stands in the box of its map, in a shape made for it (`shadow-shape.ts`: corners gathered in cells of 7.5 or 15 cm, a point of the map; a car goes from 211,000 triangles to a few thousand). In the town centre the map goes from 12.0 to 5.2 M triangles, at its edge from 7.1 to 3.1 M. The shapes are made by short turns after the town shows; `requestIdleCallback` never fires on a machine that is late, and that is the one that needs them.
- Graphics card alone (GTX 960M, 86 °C, 1280 × 720, Walk, timer queries): everything but the edges 69 → 75 ms and 40 → 46 ms, about +6 ms, of which the air 2, the grass 0 to 2, the lens under 1; the edges alone +31 and +17 ms, hence their rule. Tier `low`: 26 → 28 ms, within the noise.
- The default world (plate, no open sky) and the sea floor keep clamp and vignette, their fog and the 35 % shadow. The sea only gains the finer shadow map (its plants shade each other more sharply).
- A trap: white paint in a shadow looks lit when black asphalt is next to it. Read the pixels (200 in the sun, 100 in the shade) before "curing" it.
- Not done: reflections in wet streets, triplanar mountains, depth of field, blades in the open land outside the town.

## A world for every device (phase O3, 2026-12-29)

Measured first, on the owner's phone (TCL T702W, Mali-G57 MC2, 4 GB) and computer (GTX 960M), then cured in the order of what it cost.

| What was wrong | Cure | Where |
|---|---|---|
| Each detailed model kept three times, in numbers four times too wide | one indexed copy, normals and colours on 16 bits, matters on 8; the flat copy only for who asks; a fitted model shares all but its places; the light tier keeps the vertices it draws | `model-parts.ts`, `model-catalog.ts`, `baked-lods.ts` `lightened` |
| `discard` in the program of every wall (leaves, holograms): the card worked out every hidden pixel | a program without it for what is solid (`MatterOptions.cut`, `splitCuts`); what has holes in two steps, outline then colour | `matter-shading.ts`, `matter-building.ts`, `depth-first.ts` |
| Sky, land and mountains drawn first, then hidden | near before far (`DRAW_ORDER`), the sky last at the end of the depth | `draw-order.ts` |
| Twenty noises a pixel on the mountains, each eight random numbers | read in a cube of 64 cells; a grain finer than a pixel is not worked out | `noise-texture.ts`, `great-range.ts` |
| 34,651 trees drawn behind the viewer; the whole ground too | woods by sides of the town, ground, land and viaducts by tiles | `forest-cards.ts`, `tiled-mesh.ts` `drawByTiles` |
| Levels of detail the same on a phone and a wide screen | their distances follow the size of a pixel; whole parts leave sooner on a weak device only | `detail.ts` |
| Sharpness never fell at three pictures a second, nor after a change of view | windows of five slow pictures; asked again when the view changes | `sharpness.ts` |
| Things that throw shadows shared the matter of the thing itself: three.js looked for programs at each picture | one small matter for all of them | `lod-twins.ts` `CASTER` |
| The plain white while its texture comes (older than this phase) | the colour of the land until then | `environment-view.ts` |

Before and after, same instant, same place, in turns:

| | Before | After |
|---|---|---|
| Phone, Living City: explore / walk / ride | 3 / 9 / 3 pictures a second | 13 / 24 / 23 |
| Phone, Sunlit Village | 7 / 11 / 9 | 25 to 39 / 45 to 48 / 36 to 38 |
| Phone, default plate world | 60 / 60 | 60 / 60 |
| Computer, `high`, graphics card, town centre / lawn | 62 / 38 ms | 34 / 19 ms |
| Computer, `low`, town centre | 51 ms | 18 ms |
| Buffers kept by Living City at `low` | 1.86 GB | 0.58 GB |

- The phone was hot (thermal status 3) in every run, before and after. The picture was compared at each step (52 to 73 dB, the difference of two JPEG files), at both tiers and in six worlds.
- **Tried and left**: a depth pass for every wall (no gain once they have no `discard`); bringing all levels nearer when a device is slow (a car in pieces at five metres for a quarter of the triangles).
- Left to do for the great town on a weak phone: about 1 M triangles and 200 to 350 draws remain; more than half of the triangles are behind other buildings (`hidden`, measured), so the next step is not to draw what is hidden.
- `scripts/phone-check.mjs` does docs/phone-test.md over USB in one command.

## The demo is the Living City (phase O4, 2026-12-29)

Owner: "the official demo is not beautiful, remove it and put the Living City"; "a place where one can see the beauty of the town, not under the metro". Three things hid it:

| At the first second | Now |
|---|---|
| No building: the city was empty and the notes built it | `STANDING_CITIES` (`engine/city.ts`): the scenery of the city stands (110 of its 258 lots, the innermost first), all its streets are drawn; the notes build the rest |
| The walk began under a viaduct | `engine/viewpoint.ts`: pavements judged by the towers seen above the roofs, the open street, the houses that frame it, and the metro kept away; a quick look at all, a careful one at the best eight, 12 to 28 ms; another city for another seed, so no place is written by hand |
| Night, rain and storm: the first chords of the demo song are minor and loud | the weather of the music comes in over 14 s (`OPENING_SEC`), the hour of this city is the evening (`BEST_HOUR`) |

- `BUILTIN_TEMPLATES` and the last fallback of the director are the Living City; three equal files, two tests. The plate world stays as `templates/default/test-plate.json` for the tests: light, and saved copies of it still open.
- The price: the demo is a heavy town in place of a light plate: about 72 MB of models at the first visit, 13 to 24 pictures a second on the owner's phone where the plate had 60.
- The plan of the demo's town comes with the page (`features/player/demo/living-city.layout.json`, seed 162, chosen among 400 cities, then by eye). It used to come from
  the server after the page: the walk began at the best place of a first town, and another one was then drawn, often with a viaduct over the viewer. For every
  other song, who has not walked yet is put at the new beginning (`updateWalkBounds`).
- Measured on the owner's phone (2026-12-30, TCL T702W, production build, `low`), explore / walk / ride: 15 / 20 / 25 pictures a second at thermal status 3, as the same town before this phase (13 / 24 / 23 at the same status); play, pause and seek
  are right. Minutes earlier, the skin of the phone at 56 °C and its status going from 3 to 4: 3 / 9 / 11. **Heat alone divides the speed by two to five**: compare only at the same status. 1.0 to 1.4 M triangles, 243 to 388 draws: what is hidden behind the houses is still drawn.
- Seen online after `v1.8.2`, older than this phase (since 2026-12-08): no KTX2 texture ever came. The Basis transcoder builds its bindings with `new Function`, which the CSP of `infra/Caddyfile` forbids; its workers died, and the loader waited for ever, so the JPG
  did not come either. The two builders are plain closures now (`scripts/basis-no-eval.mjs`), the decoded pixels are the same bytes, and the rule of the site is not weakened. First view of the demo with and without them: 54 dB, hardly a difference; bark, foliage, metal, paint
  and the plain gain it from near. `scripts/csp-check.mjs` opens any page under the rule of the site: run it before a release.
- Street lamps count too (2026-12-30): one stood 0.96 m from the viewer and cut the picture in two, for the choice of the place knew the trees, the signals and the billboards but not the lamps
  (`lampSpots`). And only what is **before** the viewer bars the view: a signal behind the back used to refuse good places. Over 24 towns, slender things in the middle of the first view: 19 before the second rule, 6 after.
  The demo now begins on a pavement, the street open to the sunset; seen at 1280x720, 1024x1024 and 390x844, on `high`.

