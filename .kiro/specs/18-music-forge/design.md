# Design — 18 music forge

Detailed plan: `docs/improvements/i47-music-forge.md` (§ 4 event compiler, § 5 sculpt, § 6–7 build and assemble,
§ 11 files and budgets). Decision: `docs/decisions/008-forge-sdf-carving.md`.

## Overview

```
analysis (sections, beats, kicks, notes by stem, energy)  +  forge object (field.json: stages, regions)
   └─ engine/forge/timeline.ts  compileForgeTimeline()  ─►  ForgeTimeline (stage spans, events)
        └─ engine/forge/state.ts  forgeStateAt(timeline, t)  ─►  ForgeState (stage, block drop, rough, fine, …)
             ├─ xr/forge/sculpt-view.ts   tier high: ray-marched field   (Data3DTexture RGBA8)
             └─ xr/forge/sculpt-view.ts   tier low : surface nets mesh   (xr/forge/surface-nets.worker.ts)
```

## Carved field

The baked volume covers the block with a margin; texel channels (8 bit):

| Channel | Meaning |
|---|---|
| R | `d(x)`: signed distance to the authored surface, `(v / 255 · 2 − 1) · dMax` |
| G | `c(x)`: signed distance to the rough shape (blurred target, never inside the final: `c ≤ d`) |
| B | `τ(x)`: carve order of the region nearest `x`, 0 first, 1 last |

At progress `rough(t)` and `fine(t)` (0 → 1 + w), with `s(p) = smoothstep(0, 1, (p − τ) / w)`:

`D(x) = max(block(x), c(x) − R · (1 − s(rough)), d(x) − R · (1 − s(fine)))`

`block(x)` is the analytic box SDF; `R` the block margin. Before any step `D = block`; after Rough the rough shape; after
Detail `D = d` (since `c ≤ d`). Regions are k-means clusters of surface samples; τ sweeps round the figure, top to bottom.

## Timeline

- Stage spans: sections mapped in order to the stage list (default weights per stage), clamped to the minimum span.
- Events per stage from its channel (`heavy`: kicks and bass, `light`: drums, `detail`: vocals and other), thinned to a
  minimum gap of 0.12 s, falling back to beats, then a 0.5 s grid.
- Progress of a carving channel is stepped: event `k` of `N` moves it from `k / N` to `(k + 1) / N` with an ease of
  `min(0.15 s, gap / 2)`.
- `forgeStateAt` binary-searches the events: `O(log n)`, no history.

## Files (phase 1)

| Path | Role |
|---|---|
| `engine/forge/types.ts`, `timeline.ts`, `state.ts`, `field.ts`, `surface-nets.ts` | Pure logic |
| `scripts/forge/bake_field.py` | GLB → `field.bin` + `field.json` (numpy, scipy) |
| `xr/forge/sculpt-view.ts`, `sculpt-material.ts`, `chips.ts`, `surface-nets.worker.ts` | Rendering |
| `features/forge/` + `app/forge/page.tsx` | Page, stage bar |

## As built

### Phase 1 (`phase-F1-forge-slice`)

- Bake: `apps/api/scripts/bake_forge_field.py` → `music_world/forge/domain/field_bake.py` (numpy, scipy). Distance from
  200 k area-weighted surface samples, sign by the vote of 8 nearest normals (normals flipped for inward meshes); rough
  `c = min(gauss(d, 3 voxels), d)`; 96 k-means regions ordered by 4 height bands then azimuth. Lion study: 96×46×47
  voxels, 830 KB, 2.7 s. Test: sphere within one voxel.
- Engine `engine/forge/`: `timeline.ts`, `state.ts` (pure, property-tested), `field.ts` (CPU field, `surfaceAlong`),
  `surface-nets.ts`, `mesh-carved.ts` (lattice sampling, stride 2), `chips.ts` (chips and chisel from `t`).
- Low tier meshing: first version (trilinear + boxed arrays) 30–95 ms; lattice sampling and typed buffers bring it to
  5–7 ms warm on desktop (Quest expected ~3×, in a worker, ≤ 10 remeshes/s).
- View `xr/forge/`: `forge-stage.ts` (pedestal, key and rim lights, block drop), `sculpt-material.ts` (48-step ray march,
  chisel-mark noise fading with the fine pass, `gl_FragDepth`), `mesher.ts` + worker, `chips-view.ts`.
- Page `/forge` (`features/forge`, route `(bare)/forge`, `?quality=low|high`): demo song, stage bar, Space and arrows;
  namespace `forge` en/fr/mg. The dev server started before the namespace existed answered 500 until restarted (stale
  module graph); the page test renders it in the three locales.
- Not checked yet: the look on a GPU (human: open `/forge` and `/forge?quality=low`), Quest and PICO.

### Phase 2 (`phase-F2-forge-figurines`)

- *Iron Warden* (original: hooded little knight, bronze mask with an amber visor slit, star-note emblem, teal cape),
  `scripts/blender/build_forge_figurines.py`, 7 652 triangles, two Blender preview rounds (first round read as a
  diving helmet: hood draped with a cowl and folds, mask lighter with a brow ridge). Field 71×96×64.
- Paint (`xr/forge/paint-material.ts`): the GLB replaces the carved surface once the fine pass is done; the paint front
  rises with the paint steps over a clay colour, with a jagged stroke edge; metal and glow read from the vertex colour.
- Light and reveal (`engine/forge/lighting.ts`): rim, glowing accents and the under-light come on in order with the
  light steps (8 bars spread over the stage); the Reveal stage turns the figure once.
- Catalog and picker on `/forge` (`?object=iron-warden|lion-study`).
- Not seen in the app yet (dev server needs a restart for the new namespace): the paint and light look on a GPU.

### Phase 3 (`phase-F3-forge-build`)

- Contract `music-world.build.v1` (`apps/api/music_world/schemas/build.py`, generated `Build` / `BuildSchema`): bounded
  box and cylinder parts with stage, room, `dependsOn` (must be listed earlier: acyclic by construction, never in a
  later stage), arrival, weight, cutaway, glow, motion; `rotationX` added for roof slopes.
- `engine/forge/build.ts`: stage spans from the object's stage weights; each part takes the onset of its weight
  (heavy kicks and bass, medium drums, light drums and other, detail vocals and other) nearest its slot, then a beat,
  then the slot; list order keeps dependencies first (property test). Arrivals: rise, grow, pour (from the base), drop
  (small bounce), slide, dock, unfold, screw.
- `engine/forge/cottage.ts`: 110+ parts — slab, path, four brick courses per wall with a door gap, frames, two
  interior walls, four rooms with floors (kitchen, bathroom, living room, bedroom), 13 pieces of furniture, 10 tilted
  rafters, 8 tile rows, chimney, glazing, door, fence, bushes, room lamps and a porch lamp.
- `xr/forge/build-view.ts`: one InstancedMesh per primitive (lit) plus one unlit for lamps; the front walls are hidden
  during the rooms and furniture stages (cutaway).

### Phase 4 (`phase-F4-forge-assemble`)

- `engine/forge/music-box.ts`: original music box (case, brass drum, comb with 10 teeth, three gears, spring, axles,
  crank, lid, spinning dancer, blinking star), open front to show the mechanism.
- Assemble family: during the Parts stage every part pops in at its exploded position (`arrivalFrom`), one per light
  or detail onset (`partAppear`), then docks in its own stage; motions (`engine/forge/motion.ts`: spin, piston,
  swing, blink) start at the Run stage, from the beat phase.
- Guide lines, cables and drum pins: done in phase 8.

### Phase 5 (`phase-F5-forge-director`)

- Contract `music-world.forge-plan.v1` (`schemas/forge.py`): request = song summary (duration, tempo, minor, mean
  energy; never lyrics) and a family or `any`; plan = object, family, rim colour, block material, title, seed,
  provider `mock`.
- `forge/domain/plan.py`: deterministic mood director (tempo ≥ 110, energy ≥ 0.5, mode): calm minor → Iron Warden in
  ice or stone under a cold rim, lively major → cottage in warm light, fast and loud → music box. Hypothesis test:
  same summary, same plan; object of the asked family.
- `POST /api/forge/plan` (`forge/interfaces/http.py`, no auth, no spend). No LLM yet: a Muse / Bedrock prompt behind
  the same contract is open question 31.
- Web: "Let the AI choose" on `/forge` sets the object, the title and the rim colour; on failure the current object
  stays with an alert.

### Phase 7 (`phase-F7-forge-cast`)

- Open question 30 answered by the owner: original characters only. Three new figurines in
  `scripts/blender/build_forge_figurines.py`: **Lyra Strand** (bard heroine, lyre shield with glowing strings, copper
  bob and braid), **Bassbreaker** (guardian machine built from speaker cabinets, glowing woofer ring, headphones),
  **Echo** (fox scout, scarf, satchel, whistle). 4.7k–6.2k triangles, fields baked (`make forge-figurines`).
  Seen in Blender previews (two rounds: headphone band, tail, fringe fixed); not yet seen carved on a GPU.
- Open question 31 answered: Muse. Docs checked 2026-12-09 (dev.meta.ai/docs models, pricing, chat completions): no
  "amber" model exists; the owner's "amber" is read as **`muse-ember-1.1`** (cheapest Standard id, $0.07 / $0.35 per
  1M tokens, Meta does not train on inputs), default of `META_FORGE_MODEL`; `muse-spark-1.3-contributor` ($0.10 /
  $0.20) can be set instead.
- `forge/application/use_cases/plan_forge.py`: cache (model + prompt version + family + summary) → Muse under a daily
  spend cap → mood mock. The model picks from a closed `objectId` enum filtered by family; any invalid reply or error
  falls back to the mock (Hypothesis test on arbitrary replies). Prompt `forge-v1` (`forge/application/prompt.py`)
  sends numbers only. `POST /api/forge/plan` is rate limited per user or IP. Plan gains `provider: muse` and `model`.
- Web: a badge under the title says who chose ("Chosen by Muse (muse-ember-1.1)" or the mood director).
- Not done: a live call with the real key (the API needs `META_API_KEY`; run `/forge` → "Let the AI choose" once).

### Phase 8 (`phase-F8-forge-mechanics`)

- `engine/forge/mechanics.ts`: `MachineMechanics` (drum spec, cable specs) carried beside the build object, so the
  `music-world.build.v1` contract is unchanged; the music box exports `MUSIC_BOX_MECHANICS`, the page picks it with
  `mechanicsOf(id)` (`features/forge/lib/build-objects.ts`) and passes it with the analysis to `setBuild`.
- Drum pins (`engine/forge/drum-pins.ts`, pure, property-tested): every vocal note of the Run stage (the `other` stem
  when there are no vocals) plucks one of the 10 teeth by pitch rank (low → long tooth 0); its pin sits at the angle
  the beat-driven spin brings to the comb on that note (merged per tooth on 96 angle buckets, at most 160 pins). The
  view draws the pins as one InstancedMesh in a frame that follows the drum's place and turn; a plucked tooth springs
  up 2 cm and settles over 0.18 s instead of pumping on every beat.
- Guide lines: one dashed `LineSegments` (assemble family) joins every exploded or docking part to its final place,
  and empties once it is in place.
- Cables: a `TubeGeometry` along a Catmull-Rom path, revealed by draw range during its stage; the growth curve weighs
  held notes (≥ 0.6 s) four times the rest, monotone, 0 at the stage start, 1 at its end (property test). The music
  box has a brass band from the spring to the gear train in the Wiring stage.
- Not seen on a GPU yet (human: `/forge?object=music-box`, watch the Parts stage and the Run stage).

### Phase 9 (`phase-F9-forge-collection`)

- `engine/forge/lighthouse.ts`: original lighthouse (build family, ~190 parts): rocks and a round platform, a tapered
  octagonal tower of 10 courses × 8 staves in red and white bands (the three front staves of each course are the
  cutaway), three floors (store room, keeper's quarters, watch room) round a newel with a 24-step spiral stair, nine
  pieces of furniture, gallery with railing, lamp room glazing and mullions, dome and vane, the keeper's hut, a path, a
  bench, room lamps and the great lamp. Rotations stay in the contract's ±7 rad bound (stair angles wrap).
- The mood director's build family picks the cottage or the lighthouse by seed; the Muse prompt lists it
  (`forge-v2`).
- Collection (task 9.2): contract `music-world.forge-collection.v1` (`ForgedObjectCreate`, `ForgedObject`,
  `ForgedObjectList` in `schemas/forge.py`); `forge/domain/collection.py` (record, `MAX_PER_USER = 100`), port
  `ForgedObjectRepository`, use cases `SaveForgedObject` / `ListForgedObjects` / `DeleteForgedObject`
  (`application/use_cases/collection.py`), SQLAlchemy and in-memory stores (`infrastructure/collection_store.py`),
  table `forged_objects` (migration `0010_forged_objects`). Routes: `GET`, `POST /api/forge/collection`,
  `DELETE /api/forge/collection/{id}`, signed in (401), CSRF on writes, another user's id is 404, full is 409
  `FORGE_COLLECTION_FULL`.
- Web collection (task 9.3): `listCollection` / `saveToCollection` / `deleteFromCollection` (`features/forge/api`,
  parsed with the generated `ForgeCollectionSchema`), hook `use-collection.ts` (loading, ready, signed out on 401,
  error with retry, delete with a busy button), page `/forge/collection` (`app/(shell)/forge/collection`,
  `CollectionPage`: grid 1/2/3 columns, rim swatch, object and family badges, song, date, Replay → `/forge?object=`,
  Remove; Ghost empty and signed-out states). `/forge` gains *Save to my collection* (primary) beside a link to the
  collection; signed out it links to `/sign-in`; a save belongs to the object it kept. en / fr / mg.
- VR tabletop (task 9.4): `xr/forge/tabletop.ts` (pure): real size by family (figurine 35 cm high, house 60 cm and
  machine 50 cm footprint), pedestal top at 0.8 m, 0.55 m in front in `local-floor` space. The forge stage puts the
  pedestal, the object and the under-light in one `stageRoot` that the placement scales and moves; `enterXr(mode,
  family)` requests the session (`immersive-ar` passthrough first, background and fog off, else `immersive-vr`), the
  session's `end` restores the desktop view. The draw loop is `renderer.setAnimationLoop` (`setLoop`), so frames keep
  coming from the XR session while presenting; the audio clock stays the only time source. `/forge` shows *View on my
  table* / *View in VR* (key `V`) only when `bestXrMode()` finds a session. The renderer has `alpha` for passthrough.
- Not done: grab, turn and pinch-to-scale in the headset, the house walk-in; not yet checked in IWER or on a Quest
  (human, skill `xr-verify`: `/forge?object=lighthouse`, enter, stand, walk round the table, exit).

### Phase 10 (`phase-F10-forge-houses`)

- Cottage gable walls (task 10.1): four stepped brick courses at each end (`gable_l_*`, `gable_r_*`, roof stage,
  each course on the one below, narrowing toward the ridge) close the attic triangles that the forge viewer showed open.
- Townhouse (task 10.2): `engine/forge/townhouse.ts`, ~125 parts — slab, front steps and pavement, six brick courses
  (three a floor) with the upper floor dropped in after the third, front and back window frames on both floors, a
  9-step stair, interior walls per floor, six rooms (hall, living room, kitchen; bedroom, bathroom, study), 12 pieces
  of furniture, rafters, gable walls, slate tile rows, two chimneys, glazing, window boxes with flowers, door, lamp post,
  room lamps. Director build family: cottage, lighthouse or townhouse by seed; Muse prompt `forge-v3`.
- Seen in the forge viewer artifact (shape and colour check), not yet on `/forge` with a GPU.

### Phase 11 (`phase-F11-forge-place`)

- Forge models (task 11.1): `xr/shapes/forge-models.ts`. A placeable forge object is the authored model kind
  `recipe:forge_<id>` (`MODELS`, natural colours): `loadModelParts('forge_<id>')` makes the houses, the lighthouse and
  the music box from their `music-world.build.v1` builder at the final pose (one part per stage, colours as vertex
  colours, box / 16-sided cylinder like the build view) and loads the four figurines from `/forge/<id>/model.glb`. So
  `loadModelFile`, `fitModel`, the object editor's parts and polished worlds draw them like any GLB, with no file in
  `/models` (the preload and the `/models` file tests skip `forge_*`). The lion study (carved field only) is not
  placeable. The editor catalog lists them with a 1.5 m landmark stub (`FORGE_FOOTPRINT`).
- Place in a world (task 11.2): `placeHref(id)` (`features/forge/consts`) links *Place in a world* on `/forge` and on
  each kept object of `/forge/collection` to `/editor?from=rustic-village&place=forge_<id>` (the featured polished
  village, where authored models are drawn). The editor's store creation calls `placeForgeLandmark`
  (`template-editor/lib/placed-edit.ts`): the recipe stub is added and a placed object stands at the centre with
  `appear: "notes"` (the onset of a note builds it), scale 2 for a figurine (a statue) and 1.5 for a house or a
  machine; it is selected, a toast says so (or that it could not be placed), and `place` is dropped from the address
  so a reload does not add a second one. Saving the template keeps it like any map edit; nothing new on the API.
- Not checked: the landmark in a browser with a GPU (dev server stale), its size next to the village houses.

### Phase 12 (`phase-F12-forge-print`)

- Print export (task 12.1): `engine/forge/print.ts`, pure. `encodeStl` writes a binary STL (forge y up → printer
  z up as x, −z, y; millimetres; centred on x / y; base at z = 0; facet normals from the winding). `openEdges` counts
  edges used by an odd number of triangles (positions welded by value), 0 = watertight. The carved figurine is
  `meshCarved(field, 1, 1, 1)` (surface nets at full resolution, closed while the block stays inside the baked
  bounds: tested on a baked sphere); a build object is `buildPrintMesh` (each part a closed box or capped 16-sided
  cylinder at its final pose; the slicer unions overlapping shells). Figurines with a painted model still print the
  carved stone, which matches the model within a voxel (requirement 2.5).
- Page (task 12.2): *Export for 3D print (STL)* on `/forge` (`ForgeStage.exportStl(family)`), 120 mm tall for a
  figurine, 150 mm wide for a house or a machine (`PRINT_SIZE_MM`).
- Handling (task 12.3): `xr/forge/handling.ts`, pure. One squeeze (xr-standard button 1) grabs the whole stage and
  it follows the grip with the offset it had; the thumbstick x turns it (1.6 rad/s, dead zone 0.2); two squeezes
  scale it by the change of the hands' distance, clamped from half the tabletop size up to real size (`REAL_SIZE`:
  1.8 m figure, 8 m walk-in house; a real music box is smaller than its table model, so its top stays the table
  size). `readHands` reads grip poses from the XR frame; the stage steps it each frame while presenting and resets
  the pose when the session ends. Property test: the scale stays within its limits, the pose stays finite.
- Not checked: printing a file in a slicer, handling on a headset (human, skill `xr-verify`).

### Phase 13 (`phase-F13-forge-figurines`)

- Owner request: "more realistic and beautiful", then a reference image of a premium collectible style (third-party
  characters, not reproduced: requirement 4.1). Chosen look (owner): that *style* on our original cast.
- `scripts/blender/forge_anatomy.py`: `vloft` (vertical sections, squarable), `limb` (radius per joint), `hand` (palm,
  four three-phalanx fingers, thumb, gauntlet knuckles), `pleats` (cloth folds), `plate`, and `collectible(b, neck)`,
  a vertex warp run before `finish`: the body below the neck is squashed to 0.58 high and widened 1.22×, the head
  (hood, hair, ears) scaled 2.2× about the neck, blended over 0.035 so collars stay joined. Props that must stay
  straight across the neck (the Regent's staff and orb) are built after the warp in final coordinates.
- The figures are first modelled at statue proportions (about 7 heads), then warped: Iron Warden (greaves, cuisses,
  fluted breastplate, three-lame pauldrons, gauntlets on a planted longsword, hood framing a bronze mask, eleven cape
  folds), Lyra Strand (`face` helper: jaw, cheekbones, nose, lips, almond eyes with iris, pupil, highlight, lids,
  brows; hair cap, back hair, swept fringe, braid with a glowing ring; lyre with five glowing strings), Bassbreaker
  (ribbed woofer, tweeters, bolts, pistons, ribbed hoses, three-finger fists), Echo (digitigrade legs, black stockings,
  long muzzle, amber eyes, black-tipped ears with cream inner fur, smooth white-tipped brush).
- *The Hollow Regent* (`hollow-regent`, new): an original masked sovereign — plum-black hood and floor robe with
  verdigris hems, blackened plate with gold filigree, spiked tri-plate pauldrons, a broken gold clef emblem, a pale
  porcelain mask with no mouth and no rivets, a single crescent eye-band glowing green, a crown of five spires and a
  gold-mended crack, a green orb in two orbit rings, a staff with a hooked headpiece and a green crystal. Director:
  loud slow minor songs (`forge-v4`).
- Budget 18 000 triangles (was 14 000); GLBs 0.46–0.71 MB (were 0.17–0.28 MB), fields re-baked at 96 voxels.
- Seen: Blender previews (front, three-quarter). Not seen: `/forge` with the GPU paint stage and lights.

### Phase 14 (`phase-F14-forge-faces`)

- Faces are numbers, not meshes copied from a reference: `FaceStyle` (skin, iris, brow, lips, smile, brow tilt, lid,
  jaw, brow ridge…) drives `toy_face`, so each character differs while sharing a toy-like, readable head. Owner's
  reference images were used for the *level of finish* only (big eyes, smooth head, clear expression), never copied.
- Brow tilt: negative = stern (inner ends down), positive = hopeful. Eyes sit about 0.06 head-widths below the head centre.
- Seen: Blender head close-ups and front / three-quarter previews. Not seen: the `/forge` paint stage and lights, a phone.
  Lyra and the Warden still hit the 18 000-triangle cap (decimation); hair and torso of Lyra are the next candidates for polish.

### Phase 14b: the spray can paints the figure (owner request 2026-12-11)

- The paint stage no longer colours the model by itself: a spray can (`xr/forge/spray-can.ts`) circles it
  (`SPRAY_TURNS` = 5 over the stage) and climbs from the base. The shader (`paint-material.ts`, `uSweep`) paints a point
  once the can has passed in front of it, so the result is a pure function of the paint progress (seek-safe, monotonic).
- The can, its label and its mist take the colour of the part in front of the nozzle: `buildColorMap` averages the
  model's vertex colours per height band and angle sector (48 × 16).
- Seen: Lyra Strand at 0:33 and 0:37 in Chromium (Vulkan). Not seen: Quest, the other four figures, low tier.

### Phase 14c: attachments, sway, encore (owner requests 2026-12-11)

- `scripts/blender/check_figurine.py` (`make forge-check`) groups the mesh islands into clusters that touch; every figurine
  must be one cluster. It found, and the build now fixes: lips, nose and chin floating off the face (`front_at`), the warden's
  sword, bassbreaker's feet, echo's whistle and nose, the regent's spikes and filigree. Long hair of Lyra is now strands
  rooted on the skull. Known false positive: the inner rings of Bassbreaker's woofer (buried in its dome).
- Loose cloth and hair carry a `_SWAY` vertex weight (0 pinned, 1 free): capes, hair, the fox tail, the regent's robe. The
  paint material moves them with `uSwayT` (audio clock) × weight² × `uSwayAmp`.
- Encore (`engine/forge/performance.ts`, `xr/forge/powers.ts`): after the Reveal turntable (6 s, or half of a short stage),
  while the music goes on, each figure dances and sends its power (table in the `forge-figurine` skill). Pure functions of
  `t`; `lighting.ts` turns the figure over `turnShareOf(timeline)` of the Reveal stage.
- Seen: Lyra Strand at 0:53 and 0:55 (rings, twirl, hair). Not seen in the app: the other four encores, VR tabletop (no sway or
  encore there), the low tier.

### Phase 14d: sculpted faces (owner request 2026-12-11)

- The face is no longer built from ellipsoids stuck on a ball: `forge_face.py` builds one dense skin surface with
  sculpted and painted features (see the `forge-figurine` skill § 4). Lyra Strand and the Iron Warden (painted beard)
  use it; the figurines' triangle budget is 40 000 (was 18 000) so the head is not decimated.
- References downloaded outside the repository (`docs/reference/figurines/`, git-ignored, `SOURCES.md`): 24 CC BY 4.0
  chibi and cartoon GLB (vinish.dev) and the CC0 KayKit Adventurers pack. Studied only.
- Seen: head close-ups and the app (Lumière stage, Chromium). Not seen: Quest, phone, the Regent's and Echo's faces
  (unchanged).

### Phase 14e: chibi reference rebuild workflow (owner request 2026-12-11)

- The generic `chibi-reference-rebuild` skill records a complete front/rear matching workflow: rights and storage gate,
  normalized measurements, criteria for rebuilding instead of patching, silhouette-first geometry order, connected hood
  and cape grids, inset face/mask details, hand-pose axes, multi-view iteration and attachment/local-viewer completion gates.
- Private character studies remain git-ignored and local-only. The tracked skill contains no protected name, likeness,
  costume, image or exact private measurement; product figurines remain original under requirement 4.1.
- Seen: four Blender front/3q/rear iteration rounds and local Chromium at 1280×800 and 390×844. Not seen: Quest.
