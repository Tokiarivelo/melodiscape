# Game dev terms for prompting Melodiscape agents

A shared vocabulary for asking an agent (Claude Code, Kiro, Codex…) for a precise change in a Melodiscape world.
"Make it look better" makes the agent guess; "height fog from `lighting/air.ts`, denser near the water" does not.

Each term has: what it is, where Melodiscape stands on it today, and a prompt written for this repository
(IWSDK on Three.js r185 through `super-three`, two render tiers, Quest and PICO headsets, worlds driven by a song).

Inspired by Mark Fulton's Canva guide *60 Game Dev Terms That Get You a Better Game From AI* (Dec 2026), whose first
twelve terms come from a reel by ali.builds.things. The term list follows that guide; the explanations and prompts are
rewritten for Melodiscape and checked against the sources at the end. Rules in `.kiro/steering/` always win over this
file.

## End every prompt with this

> Change only this one thing. Keep both render tiers working: `high` on desktop and phone, `low` on the headset
> (≥ 72 fps, < 100 draw calls, < 500 k triangles, `make pico-budget`). Keep the world deterministic: same song and
> seed, same world, and `stateAt(t)` after a seek equals the state after playing. Show me the same Walk view shot
> before and after.

Then ask for one term at a time, so each change can be judged on its own.

## What was corrected from the source guide

| Source guide said | For Melodiscape | Why |
|---|---|---|
| Keep 60 fps on a mid-range phone | ≥ 72 fps on Quest (13.7 ms a frame), 90 Hz only if the budget holds | Meta's WebXR workflow; `tech.md` § Performance budget |
| ACES filmic tone mapping | AgX for worlds, Khronos PBR Neutral for object viewers (already in use) | ACES washes out bright yellow, green and cyan (Khronos); `world-host.ts`, `machine-viewer.ts` |
| Bloom, AO, god rays, LUT as post-process passes | Post-process runs only in `high`, outside XR; in the headset, fake them in materials | `xr/post/render-path.ts`; Three.js forum threads on EffectComposer in WebXR |
| GTAO ambient occlusion | Bake AO in Blender into `aoMap` instead | GTAO blackened the additive glow and Living City (`xr/post/composer.ts`) |
| Screen shake, FOV kick, look-ahead, spring arm | Never move the headset camera; use them only in the flat view and in chibi films | Meta comfort guide: keep accelerations brief and rare, use vignettes during movement |
| Delta time from the frame clock | Visuals follow the song clock; `performance.now()` only times frames | ADR 006; seek equivalence tests (`tech.md` § Testing) |
| Instanced mesh only | `InstancedMesh` per shape kind, `BatchedMesh` per material at `low` without multiview | `tech.md`; `xr/views/instance-batch.ts`; Three.js docs |
| Draco or Meshopt | Meshopt for models, KTX2 (Basis Universal) for textures, < 256 MB of textures | Meta best practices; `xr/textures/`; `chibi-viewer.ts` |
| PCFSoftShadowMap is deprecated | Correct: deprecated with `WebGLRenderer` since r182; use `PCFShadowMap` (the default) or `VSMShadowMap` | Three.js migration guide and `WebGLRenderer` docs |

---

## 1. Make it look real

### 1. Procedural noise
Smooth random values (often several octaves added together, fBm) that break up large flat surfaces.
**Melodiscape:** terrain plates, sea and sand. Seed it from the world seed, never `Math.random`.
> Break up the terrain plate with fBm noise seeded from the world seed (`engine/prng.ts`): three octaves for
> colour, brightness and small bumps, so no tiling shows from the Walk view.

### 2. Normal mapping
A texture that bends the lighting per pixel to show cracks and dents without extra triangles.
**Melodiscape:** the cheapest detail at `low`; bake it from the high model in Blender (`realistic-objects`).
> Bake a normal map from the high-poly version of this model in headless Blender and apply it to the `low` model.
> Check it at walking distance and from 1 m in the headset.

### 3. Roughness map
Per-pixel shininess: low values are glossy, high values are matte.
**Melodiscape:** keep true values per matter (`pro-render` skill).
> Give this vehicle a roughness map with true values per matter (bare metal, paint, rubber, glass, dust), and a
> metalness map that matches. Pack roughness and metalness in one KTX2 texture.

### 4. Ambient occlusion
Darkening where light is blocked: creases, contact points, under objects.
**Melodiscape:** baked in the models. Between things, `post/lens.ts` darkens contacts at half size in `high`, read from the depth already
drawn (three's GTAO was rejected: it drew the scene again and blackened the glow).
> Bake ambient occlusion for this model in Blender into its `aoMap` (second UV set) and add a soft contact shadow
> under it. In `high`, `LOOK.contact` does the contacts between objects: do not add a second pass.

### 5. Soft directional shadows
One sun light whose shadow map has blurred edges, so objects sit on the ground.
**Melodiscape:** `lighting/sun-shadow.ts` (the box follows the viewer: `shadowFocus`) and `shadow-catcher.ts` (the ground is multiplied by the light
left by the sky, `GROUND_SHADE`: blue at noon, violet in the evening). Shadow passes count against the draw call budget.
> Fit the sun's shadow camera tightly around the area the player sees, use `PCFShadowMap` with a radius for soft
> edges, and tune bias and normal bias until there is no acne or peter-panning. At `low`, update the shadow only
> when the sun moves.

### 6. Subsurface scattering
Light passing through thin or soft matter: leaves, petals, cloth, skin, wax.
**Melodiscape:** cheap back-lighting in the shader, not a real simulation: leaves in `matter-shading.ts` (`SUN_THROUGH`), blades in `grass.ts`, skin in
the chibi cinema mode.
> Fake subsurface scattering on leaves and sails: when the sun is behind them, add a warm transmitted tint scaled
> by thickness. Use `MeshPhysicalMaterial` transmission only at `high`.

### 7. Planar reflection
A second render of the scene, mirrored, for a perfect reflection on a flat surface.
**Melodiscape:** in the headset this means a third and fourth eye render: avoid it at `low`.
> At `high` only, give the lake a half-resolution planar reflection with ripple distortion and Fresnel fade. At
> `low`, reflect the environment map instead.

### 8. Water caustics
The moving net of light on the floor under water.
**Melodiscape:** the sea worlds (`i32-nemo-underwater`, `i37-ocean-currents`).
> Project animated caustics on everything below the water surface: two scrolling layers at different speeds and
> directions, faded with depth, timed on the song clock so a seek shows the same pattern.

### 9. Fresnel rim light
A bright edge where a surface turns away from the camera, separating it from the background.
**Melodiscape:** useful on chibi figures and note shapes against dark skies.
> Add a Fresnel rim to the chibi figure, tinted by the sky colour from `lighting/air.ts`, stronger on the edges
> facing away from the camera; the front of the face stays unchanged.

### 10. Volumetric fog
Fog with depth that light can shine through.
**Melodiscape:** real volumetrics are too heavy for Quest; `lighting/air-fog.ts` gives every material of three a layer on the ground and the colour
of the sky behind each thing, with no pass, on every device.
> Make the fog denser near the ground and the water and thinner with height, using the one air in
> `lighting/air.ts`, so the horizon fades into it. No ray-marched volume at `low`.

### 11. Emissive bloom
Bright parts (neon, fire, glowing notes) bleeding light around their edges.
**Melodiscape:** `fx.bloom` in the template; the bloom pass only exists in `high` outside XR.
> Mark the neon signs and note glow as emissive above 1 with `toneMapped = false` so the `high` bloom picks only
> them. For the headset, add a soft additive halo sprite instead of a bloom pass.

### 12. Tone mapping
How very bright and very dark values are fitted into the screen's range.
**Melodiscape:** AgX in worlds, PBR Neutral in object viewers. Exposure in `xr/constants.ts`.
> Keep AgX tone mapping and tune `toneMappingExposure` so the night background stays near its palette colour and
> the staff stays bright. Show the same frame with Neutral so I can compare.

---

## 2. Light and materials

### 13. PBR materials
Materials described by physical numbers (base colour, roughness, metalness, normal) so they react to any light.
**Melodiscape:** `fx.material` in the template; use few maps per material on the headset.
> List every mesh in this world still using a basic or unlit material that should be PBR, and convert them with
> shared materials, at most base colour + normal + packed roughness/metalness.

### 14. HDRI environment map
A 360° high dynamic range image that lights the scene and fills reflections.
**Melodiscape:** `lighting/environment.ts` and `sky-panorama.ts`; free CC0 HDRIs from Poly Haven.
> Light this world with a CC0 late-afternoon HDRI from Poly Haven through PMREM, use it for reflections and fill,
> and point the sun light where the HDRI's sun is.

### 15. Triplanar mapping
Projecting a texture from three axes and blending them, so steep slopes do not stretch.
**Melodiscape:** mountains and cliffs (`world-landscape`).
> Use triplanar mapping on the mountains: rock on steep slopes, grass or sand on flat ground, with a noisy blend
> seeded from the world seed.

### 16. GPU particles
Many small sprites moved in the vertex shader rather than on the CPU.
**Melodiscape:** `fx.particles` (`arcs`, `dust`); transparent particles are the worst overdraw on Quest.
> Move the `dust` particles to the GPU: one points or instanced mesh, position from the song time in the shader,
> soft edges, fixed count from the template budget, no allocation while playing.

### 17. Decals
Flat images projected onto a surface: marks, stains, signs.
**Melodiscape:** road markings, posters and wear in Living City.
> Add decals for road marks and wall posters with `DecalGeometry`, seeded placement, a hard cap on the count, and
> polygon offset so they never flicker.

### 18. God rays
Visible shafts of light through gaps, trees or windows.
**Melodiscape:** `LOOK.shafts` in `post/lens.ts`, a quarter-size pass only at `high`; in the headset, use soft cone meshes.
> At `high` outside XR, add god rays from the sun only when it is near the view. In the headset, use additive
> cone meshes faded by view angle.

### 19. Colour grading (LUT)
One colour transform applied to the whole image, like a film look.
**Melodiscape:** `GRADES` in `post/lens.ts` develops each hour (noon, evening, night) in `high`; grading by song mood belongs to the palette first.
> Derive three looks from the song mood (warm, cold, faded) in the palette generator first. If a LUT pass is still
> needed, add it at `high` outside XR only.

### 20. Cel shading
Lighting cut into a few flat bands, often with outlines, for a cartoon look.
**Melodiscape:** the chibi figures and `fx.material: flat`.
> Give the chibi figure three light bands and a back-face outline of constant screen width, without touching the
> world's PBR materials.

### 21. Parallax layers
Background layers that move at different speeds to suggest depth.
**Melodiscape:** in 3D this is the horizon: far ranges, mid hills, near props.
> Build the horizon in three distance layers (far range, hills, near props), each cheaper than the one before,
> with no visible seam all around.

---

## 3. Feel

### 22. Coyote time
A short grace period to still jump after leaving a ledge.
**Melodiscape:** only if Walk mode gets jumping (`i43-walk-pegman`).
> If Walk mode gets a jump, allow it for 0.1 s after leaving the ground, never after a jump already started.

### 23. Jump buffering
Remembering a jump pressed slightly too early and doing it on landing.
> Buffer a jump pressed up to 0.1 s before landing and perform it on the first grounded frame.

### 24. Variable jump height
A short tap gives a small hop, holding gives a full jump.
> Cut the upward speed when the jump button is released early, and fall slightly faster than you rise.

### 25. Acceleration curves
How quickly movement reaches top speed and stops.
**Melodiscape:** in the headset, keep accelerations short and rare (Meta comfort guide); `locomotion.ts`.
> Ease Walk mode on the flat screen with a short acceleration and deceleration. In the headset keep glide speed
> constant, with a comfort vignette while moving.

### 26. Hit stop
Freezing the action for a few frames when a blow lands so it feels heavy.
**Melodiscape:** already in the chibi duels (`chibi-player.ts`), timed to the beat.
> Make chibi hit stop land on the beat: short on light hits, longer on heavy ones, effects and music keep running.

### 27. Trauma-based screen shake
Shake that grows with each hit (trauma) and decays smoothly, using trauma squared.
**Melodiscape:** stage shake in duels and films only; never the headset camera; off with reduced motion.
> Drive the chibi stage shake by a trauma value that decays within half a second, shake = trauma², disabled when
> motion is reduced and never applied to the XR camera.

### 28. Squash and stretch
Shapes flatten on impact and stretch at speed while keeping their volume.
**Melodiscape:** notes landing on the staff, chibi landings, beat pulse.
> Squash each note shape when it lands on the staff and stretch it while it falls, volume preserved, timed on the
> song clock so seeking gives the same pose.

### 29. Invincibility frames
A short window after a hit or during a dodge when no damage is taken.
> Give the chibi duel a short invulnerability window after a hit, visible as a flash, and show it in debug mode.

### 30. Forgiving hitboxes
Hit areas smaller than the art for danger, bigger than the art for pickups and buttons.
**Melodiscape:** pinch and ray targets in XR (`picking.ts`, `pinch.ts`).
> Make the XR pick targets of small objects larger than their mesh, and draw all targets in debug mode.

---

## 4. Camera (flat view and films only)

### 31. Look-ahead and dead zone
A follow camera that ignores tiny moves and leads in the direction of travel.
> In the flat Explore view, give the follow camera a small dead zone and look-ahead in the direction of travel,
> frame-rate independent.

### 32. Spring arm camera
A third-person camera that pulls in when something is between it and the target.
> For the flat third-person view, pull the camera in fast when a building blocks it and ease it back slowly, never
> clipping through geometry.

### 33. FOV kick
Widening the field of view briefly at high speed.
**Melodiscape:** never in the headset (the field of view is the lens); flat view and films only.
> Add a short FOV kick to the flat view on a boost, eased back, disabled with reduced motion and in XR.

---

## 5. Life and layout

### 34. Finite state machine
An agent that is in exactly one state at a time, with explicit transitions.
**Melodiscape:** city life (`crowd.ts`, `fleet.ts`, `cabin-life.ts`), chibi moves.
> Write this agent's behaviour as a state machine (idle, walk, wait, react to the beat), list every transition,
> and show the state above it in debug mode.

### 35. Navmesh pathfinding
A mesh of walkable areas used to find paths around obstacles.
> Build a walkable area for pedestrians from the street plan, path them on it, and refresh paths a few times a
> second spread across agents.

### 36. Steering behaviours
Simple rules (seek, avoid, keep apart, align) that give groups natural motion.
**Melodiscape:** fish schools in the sea worlds, birds, crowds.
> Move the fish school with seek, separation, alignment and obstacle avoidance, deterministic from the seed and the
> song time.

### 37. Telegraph
A clear warning before an action so it reads as fair.
**Melodiscape:** in a music world the beat itself is the telegraph.
> Telegraph each chibi attack one beat ahead: a wind-up pose, a sound and a ground mark.

### 38. Vision cone
What an agent can see in front of it, blocked by walls.
> Give guards a vision cone with a line-of-sight check and a detection meter that fills over time.

### 39. Director
A system that watches pacing and decides when to add or remove intensity.
**Melodiscape:** the music already sets pacing; the AI director (`director/`) chooses the world.
> Drive spawn intensity from the song's energy curve and sections from the analysis, with calm stretches in quiet
> sections and peaks on the chorus.

### 40. Seeded procedural generation
Generation from a seed, so the same seed always gives the same result.
**Melodiscape:** non-negotiable; `engine/prng.ts` (`mulberry32`), property tests for determinism.
> Generate this layout from one seeded generator from `engine/prng.ts`, never `Math.random`, and add a property
> test that the same seed gives the same layout.

### 41. Wave function collapse
Placing tiles one by one under adjacency rules until the whole grid fits.
**Melodiscape:** a candidate for districts and street blocks (`city-plan` skill).
> Try wave function collapse for one district from a small tile set with explicit adjacency rules, retry on
> contradiction, seeded, and keep every street connected.

### 42. Poisson disc sampling
Random points that never fall closer than a set distance.
**Melodiscape:** trees, rocks, coral, props.
> Scatter trees and rocks with seeded Poisson disc sampling: smaller spacing in forests, larger in fields, none on
> roads or the staff path.

---

## 6. Keep people listening

### 43. Core loop
The few actions repeated for the whole experience.
**Melodiscape:** pick a song, watch it become a world, explore, collect, share.
> Write Melodiscape's core loop in one line, list what I built that does not serve it, and say what you would cut.

### 44. Onboarding
Teaching by doing instead of with text.
> Make the first 30 s of the first world teach one gesture at a time (look, point, pinch, move) without pop-ups,
> skippable for returning players.

### 45. Difficulty curve
How challenge rises, with easier stretches between peaks.
**Melodiscape:** the song's sections already give the curve.
> Put every intensity number of the duel in one config and follow the song's sections, easier after each peak.

### 46. Dynamic difficulty adjustment
Quietly easing off when the player struggles.
> After three lost duels in a row, lower the opponent's damage a little and say nothing; reset after a win.

### 47. Risk and reward
Better rewards in harder places.
> Put the rarest collectible of each world off the easy path, visible from afar before the player commits.

### 48. Combo multiplier
Score that grows while a streak lasts.
**Melodiscape:** on-beat actions.
> Count a combo for actions that land on the beat within a tolerance, show a draining bar and raise the note pitch
> with each step.

### 49. Loot table with a pity timer
Weighted odds for drops, with a guaranteed rare drop after a run of bad luck.
**Melodiscape:** playlist inventory and collectibles (`i40-playlist-inventory-realm`, `object-inventory.ts`).
> Make collectible drops a weighted table with a pity counter, seeded per player, and simulate 10 000 draws in a
> test to check the real odds.

### 50. Meta progression
Lasting progress kept between sessions.
> Let every finished song unlock something permanent and small for the inventory, saved server side.

---

## 7. Run smoothly

### 51. Song time, not frame time (delta time)
Movement scaled by elapsed time so speed does not depend on frame rate. In Melodiscape, visuals are a function of
the song time.
> Check that every animation in this view is a function of the song time (`stateAt(t)`), clamp frame steps after a
> hidden tab, and add a seek-equivalence property test.

### 52. Fixed timestep
Simulation in fixed steps with an accumulator, rendering interpolated between the last two states.
> Run the boat and car physics on a fixed 60 Hz step with an accumulator, cap the catch-up steps to avoid the
> spiral of death, and interpolate the drawn positions.

### 53. Object pooling
Reusing objects instead of creating and destroying them.
**Melodiscape:** no per-note meshes; instances are reused.
> Pool the falling note instances: allocate at load from the template budget, reset fully on reuse, report the
> pool use in debug mode.

### 54. Instancing and batching
`InstancedMesh` draws many copies of one geometry in one call; `BatchedMesh` draws different geometries that share
one material in one call.
> Count draw calls in this world, put every repeated shape kind in one `InstancedMesh`, and at `low` without
> multiview batch the rest per material through `xr/views/instance-batch.ts`.

### 55. Level of detail (LOD)
Simpler versions of a model with distance.
**Melodiscape:** `xr/shapes/lod.ts` (`modelDetailOf`, 300 triangles at `low`).
> Add LOD levels to this model through `lod.ts`, with a gap between switch distances so it never flickers.

### 56. Texture and mesh compression
Smaller GPU-ready textures and smaller meshes.
**Melodiscape:** KTX2 (Basis Universal) textures, Meshopt models, < 256 MB of textures.
> Convert this world's textures to KTX2 (UASTC for normal maps, ETC1S for colour), pack the models with Meshopt,
> and report download size and texture memory before and after.

### 57. Spatial partitioning
Splitting space into cells so each object only checks its neighbours.
> Use a uniform grid for picking and collision in Living City and report checks per frame with 500 agents.

### 58. Multiview
Rendering both eyes in one draw call (`OCULUS_multiview` on Quest Browser).
**Melodiscape:** detected in `instance-batch.ts`.
> Check whether this shader works with multiview on Quest Browser and keep the `low` batch path for browsers
> without it.

### 59. Fixed foveated rendering
Rendering the edges of the view at lower resolution in the headset, nearly invisible to the eye.
> Set `renderer.xr.setFoveation()` for the headset tier and measure the gain with OVR Metrics Tool.

### 60. Frame budget
The time one frame may take: 13.7 ms at 72 Hz, 11.1 ms at 90 Hz. First find whether the CPU or the GPU is the limit.
> Profile this world on the headset: is it CPU, vertex or fragment bound (Meta's WebXR performance workflow)? Fix
> the biggest cost first and re-run `make pico-budget`.

---

## 8. Headset comfort

### 61. Comfort vignette
Darkening the edges of the view during artificial movement to cut optic flow.
> Add a comfort vignette during glide locomotion in XR, with a setting to turn it off.

### 62. Snap turn and teleport
Turning in fixed steps and moving by jumps, so the eyes see no smooth artificial motion.
**Melodiscape:** snap turn in `locomotion.ts`.
> Offer teleport next to glide in XR, and keep snap turn as the default for seated players.

---

## 9. Music to world

Terms from the analysis stack (librosa, Demucs, Basic Pitch; ADR 001) that the director and the engine use.

### 63. Onset
The start of a note or sound event, found as peaks in an onset strength envelope (spectral flux).
> Spawn a shape on each onset of the drum stem, sized by the onset strength.

### 64. Beat and tempo
The regular pulse of the song and its speed in BPM.
> Pulse the staff glow on every beat (`fx.beatPulse`) and accent the downbeats.

### 65. Stems
The song separated into vocals, drums, bass and other (Demucs).
> Map the bass stem to terrain ridges, drums to spikes and vocals to clouds in this template.

### 66. Pitch and velocity
Which note (MIDI 0–127) and how hard it is played (0–1), from transcription.
> Make note height follow velocity and colour follow pitch register.

### 67. Sections
Intro, verse, chorus, bridge, outro, found from the song structure.
> Change the sky and fog on each section boundary, strongest on the chorus.

### 68. Energy curve
How loud and dense the song is over time.
> Scale particle count and bloom with the energy curve, within the template budget.

---

## 10. Later: multiplayer

Plan for the chibi duels, teams and clans: `docs/multiplayer-plan.md`.

### 69. Authoritative server
The server decides what happened; clients send inputs only.

### 70. Client-side prediction and reconciliation
Your own avatar moves at once and is corrected when the server's answer arrives.

### 71. Entity interpolation
Other players are drawn slightly in the past, blended between the last two server updates.

---

## Sources

Read for this file (December 2026):

- Three.js migration guide (r182: `PCFSoftShadowMap` deprecated with `WebGLRenderer`): https://github.com/mrdoob/three.js/wiki/Migration-Guide
- Three.js `WebGLRenderer` docs (tone mapping options, shadow map types): https://threejs.org/docs/pages/WebGLRenderer.html
- Three.js `XRManager` docs (foveation, framebuffer scale): https://threejs.org/docs/pages/XRManager.html
- Three.js `BatchedMesh` docs: https://threejs.org/docs/pages/BatchedMesh.html
- Meta, WebXR performance best practices: https://developers.meta.com/horizon/documentation/web/webxr-perf-bp/
- Meta, WebXR performance optimization workflow: https://developers.meta.com/horizon/documentation/web/webxr-perf-workflow/
- Meta, locomotion comfort and usability: https://developers.meta.com/horizon/design/locomotion-comfort-usability/
- Khronos, PBR Neutral tone mapper: https://www.khronos.org/news/press/khronos-pbr-neutral-tone-mapper-released-for-true-to-life-color-rendering-of-3d-products
- Glenn Fiedler, Fix Your Timestep: https://gafferongames.com/post/fix_your_timestep/
- librosa onset detection: https://librosa.org/doc/latest/onset.html

Further reading listed by the source guide: Game Programming Patterns (Robert Nystrom), Fast-Paced Multiplayer
(Gabriel Gambetta), Wave Function Collapse (mxgmn on GitHub), Jason Davies' Poisson disc demo.
