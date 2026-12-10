# I47 — Music Forge: a song sculpts a figurine, builds a house, assembles a machine

> Status: spec `.kiro/specs/18-music-forge/` (2026-12-09); phase F1 shipped (`/forge`), see its design § As built.
> Owner areas: `world-builder` (engine, views, XR), `ai-director` (build director), `audio-analyst` (event mapping).
> Skills to load per phase: `new-web-feature`, `new-api-module`, `shape-kind`, `blender-3d-models`, `motion-design`,
> `design-system`, `llm-provider`, `xr-verify`, `review-change`.

## 1. Vision

Next to "a song becomes a world", Melodiscape gets a second creation: **a song becomes one object**, made in front of
the listener from the first beat to the last.

| Object family | How it is made | Example |
|---|---|---|
| **Living** (characters, animals, creatures, plants) | **Sculpt**: a big rectangular block appears, the music carves it chip by chip, rough shape first, then fine detail; then paint flows over it, then the lights come on | A chibi figurine of a hooded iron-masked sorcerer, a fox spirit, a coral dragon |
| **Buildings** (house, tower, shop, temple) | **Build**: foundation, walls, floors, rooms, furniture, roof, windows, paint — every element placed on the music, not only lifted by a crane | A two-floor house with a kitchen, a bedroom, a stair, furniture |
| **Machines** (car, robot, clock, locomotive, music box) | **Assemble**: part by part, from an exploded view to the finished machine, screws turn, gears mesh, then the machine runs | A steam locomotive, a walking robot, a music box |

The result is **one finished 3D object** on a studio stage (pedestal, key light, rim light, fog, bokeh), turning slowly,
that the user can keep, export (GLB, image), share, and place in their worlds as a landmark.

Style reference: the two images supplied by the owner (2026-12-09) — chibi proportions (head ≈ 40 % of the height),
large readable silhouettes, a mix of matte cloth, brushed metal and glowing accents, strong coloured rim light, soft
coloured fog with a shallow depth of field. **They are a style reference only**: the character shown is a third-party
licensed character. Melodiscape ships only **original characters** (see § 12 Risks, IP).

## 2. Product rules (additions to `product.md`)

1. Algorithms decide *when* (notes, beats, sections, energy); the director only chooses *what* (which object, which
   variant, which palette, which order of stages), as validated data. No LLM call in the playback loop.
2. The audio clock is the only time source. `forgeStateAt(plan, t)` is pure: seeking, pausing and scrubbing show the
   exact state of the object at `t`.
3. The object is always finished at the end of the song, whatever its length (30 s to 15 min): the timeline is
   compressed or stretched, never cut.
4. Every visible step is caused by the music: a strike, a placed part or a light comes on a note or a beat. Quiet
   passages slow the work down; a drop or a chorus speeds it up and shows a big step.
5. Same song + same object + same seed = the same making, on every device.
6. Works on the web (desktop, mobile), in VR (Quest 3, PICO) with the perf tiers of decision 006.

## 3. User experience

### 3.1 Entry

- New entry in the shell next to "World": **Forge** (`/forge`, i18n en/fr/mg: "Forge" / "Atelier" / "Fanaovana").
- Step 1: pick a song (library, upload, demo song).
- Step 2: pick a family (Sculpt / Build / Assemble) and an object from the **Forge catalog** (cards with a turntable
  thumbnail), or "Let the AI choose" (the director picks the object and variant that fit the song's mood).
- Step 3: play. The transport dock is the player's dock (same component), plus a **stage bar** above the timeline:
  coloured segments `Block · Rough · Detail · Paint · Light · Reveal` (sculpt) or `Ground · Structure · Rooms ·
  Furniture · Roof · Finish · Light` (build) or `Parts · Sub-assemblies · Body · Wiring · Finish · Run` (assemble).
- Click a stage segment = seek to its start. Scrubbing replays the making backwards and forwards (pure state).

### 3.2 The making, family by family

**Sculpt (living things)**

| Stage | Song part (default) | What is seen |
|---|---|---|
| Block | intro, first bars | A raw block (stone, clay, wood or ice by palette) drops on the pedestal on the first downbeat, dust puff |
| Rough-out | first verse | Big flat cuts: the silhouette appears (head, hood, shoulders, arms). Large chips fly on kick and bass notes |
| Refine | pre-chorus, chorus | Smaller cuts: face planes, folds of the cloth, fingers, chain links. Chips smaller and faster on hi-hats and melody notes |
| Detail | second verse / bridge | Rivets, eyes, engraved patterns, texture marks of the chisel fade into a smooth surface |
| Paint | second chorus | Colour flows from the base up over the clay, stroke by stroke (one stroke per melody phrase), materials switch from clay to cloth / metal / skin |
| Light | bridge / build-up | Lights come on one by one on beats: key, coloured rim, eye glow, emissive runes, fog, bokeh |
| Reveal | final chorus, outro | Turntable spin, camera orbit, sparkles on the drop, title card "Sculpted by <song>" |

A visible **tool** (chisel and mallet, then a rasp, then a brush, then a light wand) hits where each step happens, on
the beat. It is a simple authored prop animated by the engine, no character needed.

**Build (houses and buildings)**

| Stage | What is seen |
|---|---|
| Ground | Site marking, digging, foundation slab poured (kick = concrete pour pulses) |
| Structure | Ground-floor walls rise course by course (one course of bricks per bar), door and window frames, floor slab, upper-floor walls, stair |
| Rooms | Interior walls cut the floors into rooms; each room gets its floor (tiles, wood) |
| Furniture | Each room is furnished piece by piece: kitchen, table and chairs, sofa, bed, lamps, shelves, rugs — pieces slide or drop in on melody notes |
| Roof | Rafters, then tiles row by row (hi-hat = one tile row segment), chimney |
| Finish | Windows glazed, plaster, paint, garden, fence, mailbox |
| Light | Interior lights switch on room by room, porch light, smoke from the chimney, reveal orbit |

A **cutaway**: during Rooms and Furniture the front walls and the upper floor are shown in section (cut plane) so the
interior is visible; the cut closes at Finish. The crane of the world stays for heavy parts (roof trusses), but most
parts arrive by **placing** (slide, drop, rise from the floor, unfold).

**Assemble (machines)**

| Stage | What is seen |
|---|---|
| Parts | All parts lie in an exploded view around the pedestal (like an exploded technical drawing), each one appearing on a note |
| Sub-assemblies | Small groups come together: wheel + axle, piston + cylinder, gear train; screws spin in on hi-hats |
| Body | Chassis or frame, then sub-assemblies dock into it along their assembly axis |
| Wiring / pipes | Cables and pipes draw themselves along their path (line growth on sustained notes) |
| Finish | Panels and covers close, paint, decals |
| Run | Lights and the machine start: wheels turn on the beat, pistons pump with the kick, gears with the tempo |

### 3.3 After the song

- The finished object stays on the stage: orbit, zoom, change light preset, change background.
- Actions: **Save to my collection** (project), **Export GLB** (the final object with materials), **Snapshot** (PNG, 4K
  on desktop), **Place in a world** (becomes a landmark recipe usable by templates; built in phase 11: `recipe:forge_<id>`, opened on the polished village), **Replay** with another seed.
- Collection page: grid of the user's forged objects with the song they came from.

### 3.4 VR / MR (Quest 3, PICO)

- The pedestal stands on a table in front of the user at arm's length (figurine scale ≈ 30–40 cm), passthrough on when
  available; the house is a 60 cm dollhouse, the machine a 50 cm model.
- Grab and turn the object; pinch to scale it up to real size (house walk-in at the end, if the perf tier allows).
- Chips and sparks are cheap instanced particles; no full-screen effects on the low tier.

## 4. Music → making: the event compiler (pure)

New pure module `apps/web/src/engine/forge/` (no Three.js, no DOM), mirrored where needed by Python for the director
prompt summary.

```text
analysis (notes, stems, beats, sections, energy, key) + ForgeObject (stages, steps) + ForgePlan (director data)
        └─ compileForgeTimeline() ─► ForgeTimeline   (once, when the song and object are known; worker if > 5 ms)
                                        └─ forgeStateAt(timeline, t) ─► ForgeState   (every frame, pure, O(log n))
```

### 4.1 Stages to song sections

- Sections from the analysis (`structure.py` spans with labels) are mapped to stages with the director's
  `stage_sections` (validated) or the default table of § 3.2.
- Each stage gets a time span proportional to its sections; a stage never gets less than 6 % of the song nor less than
  4 s; minimum spans are taken from the longest stage.
- Songs without clear sections (one long section): stages split by energy curve quantiles.

### 4.2 Strikes (events) from notes

Each stage has a number of **steps** (carve regions, parts, paint strokes, lights) from the object data. The compiler
picks **event onsets** inside the stage span and assigns steps to them in the object's order:

| Source | Used for |
|---|---|
| Kick / bass onsets (drums and bass stems) | Big steps: rough cuts, walls, chassis, sub-assembly docking |
| Snare / hi-hat onsets | Small steps: chips, tile rows, screws, brick courses |
| Melody notes (vocals, other) | Detail steps: refine cuts, furniture pieces, paint strokes, decals |
| Sustained notes (duration > 0.6 s) | Continuous growth: paint flow, cables, pipes, glazing |
| Downbeats of a new section | Stage transitions, camera moves, light switches |
| Energy (RMS curve) | Step size and particle amount; speed of the tool animation |
| Key and mode (harmony) | Palette mood offered to the director (minor = colder light), never the shape |

- If a stage has more steps than onsets, steps are grouped (several regions per strike); if fewer, steps are split
  into sub-steps (partial progress) so that every onset still does something visible.
- Every event has a short ease (60–180 ms, `motion-design` skill) starting on the onset, so a strike *lands* on the
  beat.
- Output: sorted arrays `eventTime[]`, `eventStep[]`, `eventAmount[]` per channel; `forgeStateAt` uses a binary search
  and interpolates the eases. Property tests: monotonic progress, state at 0 = start, state at the end = finished,
  determinism, seek-invariance (`stateAt(t)` independent of history).

## 5. Sculpt technique (living objects)

### 5.1 Choice

The carving must look like matter being removed, not like a morph. Recommended technique: **signed distance field
(SDF) carving**, with the authored mesh as the final look.

1. **Offline (asset build)**: each sculpt object is an authored GLB (Blender pipeline, `blender-3d-models` skill). A
   script bakes from it:
   - a **target SDF** volume `d(x)` (64³ on low tier, 96³ on high tier, 8-bit quantised, in the block's bounding box);
   - a **carve order** volume `τ(x) ∈ [0, 1]`: when the matter near `x` reaches its final surface. Order = coarse first
     (distance from the block surface, low-frequency of the shape), then by importance: torso → limbs → head → face →
     ornaments last (artist-painted importance groups in Blender, vertex groups `carve_0 … carve_5`);
   - the **block** dimensions (bounding box + margin, rounded to look like a quarried block);
   - a **region table** (≤ 256 regions): centroid, normal, `τ` range — for chips particles and the tool position.
   Stored as `public/forge/<object>/sdf.bin` (RG8, ≤ 1.8 MB at 96³) + `regions.json`, generated, never hand edited,
   never read by agents.
2. **Runtime field**: at progress `p(t)` of the carve stages,
   `D(x, p) = max(block(x), d(x) − R · (1 − ease((p − τ(x)) / w)))` where `R` is the block margin and `w` the softness of
   the cut front. Regions whose order is not yet reached are still inside the block; regions passed are at their final
   surface. Coarse-to-fine comes for free from the order volume.
3. **Rendering, high tier** (desktop, good phones): ray-marched in a fragment shader on the block's bounding box only
   (sphere tracing in the 3D texture, ≤ 48 steps, early exit), clay/stone material with triplanar chisel-mark noise
   that fades as `p − τ` grows. Depth is written so the tool, chips and pedestal intersect correctly.
4. **Rendering, low tier** (Quest, PICO, low phones): the same field meshed with **surface nets** in a web worker on
   each strike (≈ 4–8 ms for 64³, at most 10 times a second, last result kept), drawn as a normal mesh. Identical look
   at reading distance, no ray marching.
5. **Hand-over to the authored mesh**: at the end of Detail, the field surface and the authored mesh coincide (same
   source). A 300 ms dithered cross-fade switches to the authored GLB, which carries UVs, normals and materials for the
   Paint stage.

Rejected: (a) morphing a block-shaped copy of the final mesh — concave parts (between arms and body) fold and overlap,
it reads as melting, not carving; (b) real-time CSG on meshes — too slow and unstable on Quest; (c) a pre-rendered
video — not scrubbable in 3D, not VR.

### 5.2 Chips, dust, tool

- **Chips**: one InstancedMesh pool (≤ 1 500 on high, 400 on low) of 4 low-poly chip shapes; each strike emits chips
  from its region centroid along the region normal, simple ballistic motion computed from `t − eventTime` (pure, no
  simulation state), fade on the pedestal.
- **Dust**: a few billboard sprites per big strike.
- **Tool**: authored chisel + mallet, rasp, brush, light wand; positioned at the active region, swing animation
  phase-locked to the next event time so the hit lands on the onset.

### 5.3 Paint stage

- The authored GLB carries a per-vertex **paint order** attribute (baked: bottom to top, then by material island) and
  its final materials.
- Shader: `paintFront(t)` from the timeline; above the front the surface stays clay; at the front a brush-stroke noise
  edge; below, the final material. One stroke group per melody phrase.
- Material set needed by figurines: cloth with sheen (hood, cape), brushed and polished metal (mask, armour), leather,
  skin, glass eyes with a glint, emissive runes. Uses `MeshPhysicalMaterial` (sheen, clearcoat) on high tier,
  `MeshStandardMaterial` with baked approximations on low tier (decision 006).

### 5.4 Light stage and stage set

- Studio rig (`xr/lighting` extension): key (warm), fill (soft), **rim in the palette colour** (green in the reference),
  eye glow emissive, under-light from the pedestal, hemisphere ambient.
- Background: gradient sky, fog cards with soft noise, bokeh sprites in the palette colour; depth of field (bokeh post
  pass) on the high tier only; bloom on emissive accents (existing `xr/post`).
- Each light switches on with a 400 ms ease on a downbeat during the Light stage; the reveal orbit is a camera path of
  the `motion-design` skill (ease-in-out, ≥ 4 s).

## 6. Build technique (houses and buildings)

### 6.1 Build contract `music-world.build.v1`

`ShapeRecipe` part trees stop at 48 nodes (`MAX_NODES`): a furnished house needs hundreds of parts. New contract (Pydantic
source in `apps/api/music_world/schemas/build.py`, JSON schema generated by `make schemas`, TS types generated):

```text
BuildObject
  id, name, family: "build" | "assemble", footprint, height, budget (triangles, parts ≤ 600)
  components: { <component id>: ShapeRecipe | ModelRef }          # reusable: brick course, chair, gear, screw…
  parts: [ BuildPart ]                                             # ≤ 600
  rooms: [ { id, name, floor, bounds } ]                           # build family only
  stages: [ { id, name, steps } ]                                  # ordered
BuildPart
  id, component, transform (position, rotation, scale), material override
  stage, room?, order (within stage), depends_on: [part id]        # DAG, validated acyclic
  arrival: "rise" | "drop" | "slide" | "unfold" | "crane" | "screw" | "dock" | "grow" | "pour"
  arrival_from: Vec3 (slide/dock direction or exploded position), weight: "heavy" | "medium" | "light" | "detail"
  cutaway: bool                                                     # hidden by the cut plane during Rooms/Furniture
```

- Validation: acyclic DAG, every `depends_on` placed in an earlier or the same stage, triangles of all instances within
  budget, components from the closed list (ShapeRecipe language or a catalog GLB), no free code.
- The **weight** chooses the music source (§ 4.2): heavy = kick/bass, medium = snare, light = hi-hat, detail = melody.

### 6.2 Authoring

- Blender: `scripts/blender/build_forge_houses.py` builds the house from a component kit (wall segments, brick
  courses, window frames, stair, roof tiles, furniture set) and **exports the build data** from object custom
  properties (`stage`, `room`, `order`, `arrival`, `depends_on`) into a `build.json` next to the GLB of the components.
- Furniture library (shared with worlds): kitchen counter, table, chair, sofa, bed, wardrobe, shelf, lamp, rug, plant
  pot, TV, bath, sink — CC0-quality authored models, each ≤ 2 k triangles.
- First objects: **cottage** (1 floor + attic, 4 rooms, ~220 parts), **townhouse** (2 floors, 6 rooms, ~380 parts),
  **lighthouse** (tower, stairs, lamp room, ~180 parts).

### 6.3 Runtime

- `xr/forge/build-view.ts`: one InstancedMesh per component (parts sharing a component share draws), state from
  `forgeStateAt`: per part `progress ∈ [0, 1]`, interpolated arrival transform (eased, small overshoot for drops, spin
  for screws), hidden before its event.
- Cut plane: a clipping plane on cutaway parts during Rooms/Furniture, animated closed at Finish; the camera moves room
  by room following the furnishing order (`motion-design` camera recipes).
- Pour and grow arrivals (concrete slab, hedge) use a vertex-shader clip height, no geometry change.
- Interior lights in the Light stage: one point light per floor at most, room glow via emissive window panes.

## 7. Assemble technique (machines)

- Same `music-world.build.v1` contract, `family: "assemble"`. Each part has an **exploded position** (`arrival_from`)
  computed in Blender from its assembly axis (offset along the axis + radial spread), and `depends_on` from the
  sub-assembly tree.
- Parts stage: all parts fade in at their exploded positions, one per note, as an exploded technical view (thin dotted
  guide lines to their final place, drawn with the existing line renderer).
- Sub-assemblies and Body: parts travel along their axis to their place (`dock`), screws `screw` (rotation + travel),
  gears `dock` then mesh.
- Wiring: cables and pipes are `grow` parts on a path (tube geometry with a clip parameter), driven by sustained notes.
- Run stage: **motion hooks** in the object data (closed list): `spin(axis, per_beat)`, `piston(axis, stroke, on:
  kick)`, `swing(axis, angle, per_bar)`, `blink(on: hihat)`, `smoke(rate: energy)`. Evaluated purely from `t` and the
  beat grid.
- First objects: **steam locomotive** (~300 parts), **walking robot** (~200 parts, an original design), **music box**
  (~120 parts, the cylinder pins play the song's melody notes visually — a signature moment).

## 8. Content: the Forge catalog

| Family | First set (phase) | Later |
|---|---|---|
| Sculpt | 3 original chibi figurines (F2): *Iron Warden* (hooded figure, riveted metal mask, chain clasp, belt — an original design in the style of the reference, distinct face, emblem and colours), *Fox Spirit* (animal, flowing tails), *Coral Diver* (ties to the Nemo reef) | Dragon, astronaut, ghost (Halloween), bust of a musician, a pet from a photo (P2, see § 10.3) |
| Build | Cottage, townhouse, lighthouse (F3) | Temple, castle keep, skyscraper floor by floor |
| Assemble | Music box, locomotive, walking robot (F4) | Guitar, synth, car, airplane |

Each catalog entry: `forge/catalog.json` (id, family, thumbnail, triangle and size budget per tier, stages, palette
slots, variant slots), validated by the API like templates.

**Variants** (chosen by the director or the user): palette (material colours per slot), accessory toggles (cape,
chain, emblem, hat; chimney, balcony, garden; decals, lights), block material (stone, clay, wood, ice, crystal),
pedestal style, light preset. Variants never change geometry outside the authored options.

## 9. AI director: `build director` (data only)

- New use case `DirectForge` in `apps/api/music_world/director/` (skill `llm-provider`): input = song summary
  (tempo, key, mode, energy curve summary, sections, mood tags — never full lyrics), family or "any", the catalog
  (ids, variant slots); output = `ForgePlan` (`music-world.forge-plan.v1`):
  `object_id`, `variant` (palette per slot from the template palette rules, accessories, block material, light preset),
  `stage_sections` (which sections each stage takes), `title` (≤ 40 chars), `seed`.
- Prompt `forge-v1`; deterministic **mock** (mood → object and palette table) used in tests, offline and as the last
  fallback; Muse → Bedrock → mock chain; spend cap shared with layouts; cached per (song, family, object or any).
- Stored like layouts (spec 17): table `forge_plans` (project or demo audio hash, object, plan, provider, model, prompt
  version, edited flag); Regenerate and Edit (owner) as in spec 17.
- Validation on read and write: object exists, variant values in their slot lists, stage sections cover the song.

## 10. Later directions (P2, not in the first cut)

1. **Parametric figurine kit** `music-world.figure.v1`: a closed language (body proportions, head shape, hood/hair,
   mask, armour pieces, accessories from kits; each kit piece an SDF primitive group) so the director can *compose* a new
   original figurine; the SDF is built in a worker, the paint uses procedural materials. Validated, bounded, no free
   geometry from the model.
2. **Image to figurine**: the user's own photo (pet, self) → third-party image-to-3D service → imported through the
   existing model import pipeline (decision 003, moderation spec 10). Needs a provider choice, cost and privacy review
   (open question).
3. **In-world forging**: a landmark of a world is built with the Build technique when the camera gets close (reuse
   `build-view.ts` inside `structure-view.ts`).
4. **Multiplayer**: friends listen together and see the same making (pure state makes it trivial to sync on time).
5. **Print**: export a watertight STL of the figurine for 3D printing.

## 11. Architecture and files

### 11.1 Backend (`apps/api`, Clean Architecture, skill `new-api-module`)

| Path | Content |
|---|---|
| `music_world/schemas/build.py`, `forge.py` | `BuildObject`, `BuildPart`, `ForgeCatalogEntry`, `ForgePlan` (+ `make schemas`) |
| `music_world/forge/domain/` | catalog rules, variant validation, stage-section coverage, DAG check |
| `music_world/forge/application/` | `ListForgeCatalog`, `GetForgePlan` (get or generate), `SaveForgePlan`, `SaveForgedObject`, ports |
| `music_world/forge/infrastructure/` | SQLAlchemy stores (`forge_plans`, `forged_objects`), migration `0010_forge` |
| `music_world/forge/interfaces/http.py` | `GET /forge/catalog`, `POST /projects/{id}/forge-plans`, `PUT …/forge-plans/{key}`, `POST /demo/forge-plans`, `GET/POST /projects/{id}/forged-objects` |
| `music_world/director/…` | `DirectForge`, prompt `forge-v1`, mock |

### 11.2 Web (`apps/web/src`, skills `new-web-feature`, `design-system`)

| Path | Content |
|---|---|
| `engine/forge/timeline.ts` | `compileForgeTimeline` (sections → stages, onsets → events) |
| `engine/forge/state.ts` | `forgeStateAt` (pure), per family state shapes |
| `engine/forge/sculpt-field.ts` | CPU field evaluation for the low tier (shared with the worker) |
| `engine/forge/build-dag.ts` | Topological order, stage/onset assignment for parts |
| `xr/forge/sculpt-view.ts` | SDF ray-march material (high), surface-nets mesh (low), cross-fade, chips, tool |
| `xr/forge/surface-nets.worker.ts` | Worker meshing of the carved field |
| `xr/forge/build-view.ts`, `assemble-view.ts` | Instanced parts, arrivals, cut plane, motion hooks |
| `xr/forge/stage-set.ts` | Pedestal, studio lights, fog, bokeh, reveal camera |
| `features/forge/` | `ForgePage` (catalog → play), `StageBar`, `ForgeCollection`, hooks `useForgePlan`, `useForgeTimeline`, api, i18n en/fr/mg |
| `app/forge/page.tsx`, `app/forge/[id]/page.tsx` | Thin pages |

### 11.3 Assets and scripts

| Path | Content |
|---|---|
| `scripts/blender/build_forge_figurines.py` | Figurines: model, materials, carve groups, paint order attribute, GLB |
| `scripts/blender/build_forge_houses.py`, `build_forge_machines.py` | Kits, build data export (`build.json`) |
| `scripts/forge/bake_sdf.py` | GLB → `sdf.bin` (target SDF + carve order) + `regions.json` (Python, numpy; MIT/BSD deps only) |
| `apps/web/public/forge/<id>/` | `model.glb`, `sdf.bin`, `regions.json`, `build.json`, `thumb.webp` (generated: add to the never-read lists) |

### 11.4 Performance budget (per tier)

| Item | High (desktop) | Low (Quest 3 / PICO / phone) |
|---|---|---|
| Figurine final mesh | ≤ 80 k triangles | ≤ 25 k (LOD baked by the Blender script) |
| SDF volume | 96³ ray-marched, ≤ 48 steps | 64³ surface nets, ≤ 10 remeshes/s, ≤ 8 ms each in a worker |
| Build / machine | ≤ 600 parts, ≤ 40 draw calls | ≤ 400 parts, ≤ 25 draw calls |
| Particles | 1 500 chips + 40 dust | 400 chips + 10 dust |
| Post | bloom + DOF | bloom only (or none on PICO `low`) |
| Frame | 60 fps desktop | 72 fps Quest / PICO (`xr-verify`) |

## 12. Risks and mitigations

| Risk | Mitigation |
|---|---|
| **IP**: the reference images show a licensed character and a branded game ad | Style reference only; original names, faces, emblems, colours; review each figurine against the reference before commit (`review-change`); no logos, no character names from third parties in data, prompts or docs |
| Ray marching too slow on mid GPUs | Tier switch to surface nets; bounding box only; step cap; measure in F1 |
| Carving reads as melting | Stepped progress per strike with a fast ease, chisel-mark noise, flat cut planes in rough-out (quantise `d` to planes in early orders), chips |
| Field/mesh mismatch at hand-over | Both from the same GLB; bake test compares the field surface with the mesh (Hausdorff ≤ 1 voxel) |
| Few notes (ambient song) or very many (drum and bass) | Grouping and splitting of steps (§ 4.2); beats as fallback onsets |
| House parts count and draw calls | Components instanced; furniture shared; LOD; hidden-until-event parts cost no draw |
| Generated asset size | Budget per object (GLB ≤ 3 MB, SDF ≤ 1.8 MB); lazy load per object; Caddy cache headers (B4) |
| Scope versus PICO deadline (2027-02-01) | F1–F2 are the demo-worthy slice (one figurine sculpted by the demo song); F3+ after the PICO submission unless time allows |

## 13. Phases (one phase = one branch `phase-F<n>-<slug>`, one PR; one task = one commit)

Priorities follow `docs/roadmap.md`: the PICO port stays first; Forge starts as P1 with a demo slice.

### F0 — Spec and decisions (`phase-F0-forge-spec`) — P1

- 0.1 Spec `18-music-forge` (requirements from §§ 2–4, design from §§ 5–11, tasks from this section).
- 0.2 Decision record `docs/decisions/008-forge-sdf-carving.md` (SDF carving vs morph vs CSG, tiers).
- 0.3 Art direction: one board of 3 original figurines (front/side sketches, palettes) under `docs/reference/forge/`,
  IP check written in the decision.
- 0.4 `product.md`, `structure.md`, `tech.md` additions (Forge rules, new folders, never-read generated files in
  `.claude/settings.json`, `.cursorignore`, `.geminiignore`, `.codeiumignore`, `.aiderignore`).

### F1 — Vertical slice: a block carved by the music (`phase-F1-forge-slice`) — P1

- 1.1 `engine/forge/timeline.ts` + `state.ts` for the sculpt family; unit and property tests (§ 4.2).
- 1.2 `scripts/forge/bake_sdf.py` on a test GLB (existing animal model) → `sdf.bin`, `regions.json`; tests.
- 1.3 `sculpt-view.ts` high tier: ray-marched carved field, clay material, depth write.
- 1.4 Low tier: surface-nets worker + mesh path; tier switch; parity test of the two at fixed `t`.
- 1.5 Chips pool and the chisel tool phase-locked to events.
- 1.6 `features/forge` minimal page: demo song + test object + stage bar, seek and scrub; i18n; tests.
- 1.7 Perf check (desktop, mid phone, IWER), screenshots in `docs/screenshots/forge/`, docs, PR.

### F2 — Figurines: paint, light, reveal (`phase-F2-forge-figurines`) — P1

- 2.1 Blender `build_forge_figurines.py`: *Iron Warden* (chibi, hooded, riveted mask, chain clasp, belt), carve groups,
  paint order, LODs; Walk-view style shots checked (`blender-3d-models` skill).
- 2.2 Paint stage shader (front, stroke edge, clay → final materials); sheen and metal materials per tier.
- 2.3 Stage set: pedestal, studio rig with palette rim, fog cards, bokeh, bloom, DOF (high).
- 2.4 Light stage events and reveal camera (`motion-design`), title card.
- 2.5 *Fox Spirit* and *Coral Diver*; catalog JSON + API `GET /forge/catalog` + schema.
- 2.6 Save to collection, Snapshot, Export GLB; API `forged_objects`, migration; tests.
- 2.7 XR: tabletop pedestal, grab/turn, Quest/PICO perf (`xr-verify`), docs, PR.

### F3 — Build: houses with rooms and furniture (`phase-F3-forge-build`) — P1/P2

- 3.1 `music-world.build.v1` contract (Pydantic, DAG validation, budget), `make schemas`; tests.
- 3.2 `engine/forge/build-dag.ts`: stage/order/weight → events; tests (DAG order respected at every `t`).
- 3.3 Furniture and wall kits in Blender; `build_forge_houses.py` exports *cottage*; `build.json`.
- 3.4 `build-view.ts`: instanced parts, arrivals (rise, drop, slide, unfold, crane, pour, grow).
- 3.5 Cutaway plane and room-by-room camera; interior lights.
- 3.6 *Townhouse* and *lighthouse*; catalog; perf on low tier; docs, PR.

### F4 — Assemble: machines part by part (`phase-F4-forge-assemble`) — P2

- 4.1 Exploded positions and sub-assembly tree export in Blender; *music box* first.
- 4.2 `assemble-view.ts`: exploded view, guide lines, dock and screw arrivals, cable growth.
- 4.3 Motion hooks (spin, piston, swing, blink, smoke) from the beat grid; music box pins from melody notes.
- 4.4 *Locomotive*, *walking robot*; catalog; perf; docs, PR.

### F5 — AI director for the Forge (`phase-F5-forge-director`) — P1 (can run in parallel with F3)

- 5.1 `ForgePlan` schema, `DirectForge` use case, prompt `forge-v1`, mock, fallback chain, spend cap; tests.
- 5.2 Store, regenerate, edit (spec 17 pattern), migration; routes; tests.
- 5.3 Web: "Let the AI choose", variant editor (palette slots, accessories, block material, light preset); i18n.
- 5.4 Live check script `scripts/forge-live-check.mts` (every family × demo song), docs, PR.

### F6 — Integration and polish (`phase-F6-forge-polish`) — P2

- 6.1 Place a forged object in a world as a landmark (template recipe referencing the GLB).
- 6.2 Collection page, sharing a forged object page, store thumbnails.
- 6.3 Demo video segment (skills `video-scriptwriter`, `motion-design`), Devpost text (`docs/hackathon-submission.md`).
- 6.4 Quest 3 and PICO human checks (`docs/handoff.md` next actions).

## 14. Tests (per `testing.md`)

- Engine: unit tests per function; property tests (`fast-check`): `forgeStateAt` monotonic, start and end states,
  determinism, seek-invariance, every part placed after its dependencies, every onset used or grouped.
- Bake: SDF vs mesh distance test, region table bounds, size budget.
- API: schema validation (DAG cycles, budgets, variant slots), use cases with fakes, routes, migration up/down.
- Web: component tests for `StageBar`, `ForgePage`, collection; i18n keys en/fr/mg.
- Visual: screenshot checks of each stage at fixed `t` for each catalog object (desktop + low tier).
- XR: `xr-verify` in IWER, then human Quest 3 and PICO runs.

## 15. Open questions (to copy into `docs/open-questions.md` at F0, defaults applied)

1. Family names in the UI: Sculpt / Build / Assemble (default) or one "Forge" with automatic family.
2. Block material default: stone (default), clay, wood by palette?
3. Image-to-figurine provider (§ 10.2): out of scope until a provider, cost and privacy review is approved (default: no).
4. Export formats beyond GLB and PNG (STL for printing, turntable MP4): later (default: GLB + PNG only).
5. Is Forge part of the PICO submission demo? Default: yes if F2 is merged before 2027-01-15, else world only.
