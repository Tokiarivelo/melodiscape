# Tasks — 18 music forge

One task = one commit (`18-music-forge: <n> <summary>`). One phase = one branch, one PR merged to `main`.

## Phase 0 — Spec and decisions (`phase-F0-forge-spec`)

- [x] 0.1 Plan `docs/improvements/i47-music-forge.md`, spec (requirements, design, tasks), decision 008, open question
  on third-party characters, product rule
  - _Requirements: 1–5_

## Phase 1 — Vertical slice: a block carved by the music (`phase-F1-forge-slice`)

- [x] 1.1 Engine `engine/forge`: types, `compileForgeTimeline`, `forgeStateAt`; unit and property tests
  - _Requirements: 1_
- [x] 1.2 Bake script `scripts/forge/bake_field.py` (GLB → `field.bin`, `field.json`), tests, first baked object; never-read lists
  - _Requirements: 2.5, 4.2_
- [x] 1.3 Engine `field.ts` (CPU sampling of the carved field) and `surface-nets.ts`; tests
  - _Requirements: 2.2, 2.3, 2.6_
- [x] 1.4 View tier `high`: ray-marched field material, pedestal, block drop
  - _Requirements: 2.1, 2.6_
- [x] 1.5 View tier `low`: surface-nets worker path and tier switch
  - _Requirements: 2.6, 5.1_
- [x] 1.6 Chips and chisel phase-locked to the events
  - _Requirements: 2.4_
- [x] 1.7 `features/forge` page `/forge`: demo song, stage bar, seek; i18n en/fr/mg; tests
  - _Requirements: 3_
- [x] 1.8 Check (desktop, low tier), docs, handoff, PR
  - _Requirements: 5_

## Phase 2 — Figurines: paint, light, reveal (`phase-F2-forge-figurines`)

- [x] 2.1 Original figurine *Iron Warden* (`scripts/blender/build_forge_figurines.py`), baked field, `make forge-figurines`
  - _Requirements: 2.5, 4.1_
- [x] 2.2 Paint stage: hand-over from the carved field to the model, paint front from the base up
  - _Requirements: 2.5_
- [x] 2.3 Light and reveal stages: studio lights on the beats, glowing accents, turntable reveal
  - _Requirements: 1.2_
- [x] 2.4 Forge catalog and object picker on `/forge`; docs, PR
  - _Requirements: 3_

## Phase 3 — Build: a house element by element (`phase-F3-forge-build`)

- [x] 3.1 Build contract `music-world.build.v1` (Pydantic + TS), DAG and budget validation
- [x] 3.2 Engine: build timeline (parts on events in dependency order) and the procedural cottage (walls, rooms, furniture, roof)
- [x] 3.3 Build view: instanced parts, arrivals, cutaway; family switch on `/forge`; docs, PR

## Phase 4 — Assemble: a machine part by part (`phase-F4-forge-assemble`)

- [x] 4.1 Music box: parts with exploded positions and sub-assemblies, motion hooks of the Run stage
- [x] 4.2 Assemble view (exploded view, docking, run) on `/forge`; docs, PR

## Phase 5 — Forge director (`phase-F5-forge-director`)

- [x] 5.1 API `forge` module: `ForgePlan` schema, deterministic mood mock, `POST /api/forge/plan`; tests
- [x] 5.2 Web: "Let the AI choose" on `/forge`; docs, PR

## Phase 6 — Keep and share (`phase-F6-forge-polish`)

- [x] 6.1 Snapshot (PNG) and export (GLB) of the finished object
- [x] 6.2 Docs, open questions, handoff, PR

## Phase 7 — Original cast (`phase-F7-forge-cast`, open question 30 answered: original characters)

- [x] 7.1 Three original figurines (Lyra Strand the bard, Bassbreaker the speaker guardian, Echo the fox scout):
  Blender models, baked fields, catalog, i18n, director cast by mood
- [x] 7.2 Muse forge director (open question 31 answered: Muse Spark contributor): prompt, cache, spend cap, mock
  fallback, provider shown on `/forge`; docs, PR

## Phase 8 — Machine mechanics (`phase-F8-forge-mechanics`, plan i47 § Assemble)

- [x] 8.1 Drum pins from the melody notes of the Run stage and comb teeth plucked on their notes
  - [x] Engine `engine/forge/drum-pins.ts` (pure, property-tested): pluck per melody note, pin angle from the drum spin
  - [x] View: pins as one InstancedMesh following the drum; teeth lift from `toothLift` instead of the beat piston
    (pass the analysis to `setBuild`; drum spec exported by `music-box.ts`)
  - _Requirements: 1.2, 1.5_
- [x] 8.2 Exploded-view dotted guide lines (Parts stage until docked) and a cable growing along a path on sustained
  notes in the Wiring stage; docs, PR
  - _Requirements: 1.2, 1.3_

## Phase 9 — Collection, lighthouse, VR tabletop (`phase-F9-forge-collection`, plan i47 § 3.3, 3.4, 6.2)

- [x] 9.1 Lighthouse (build family): procedural `engine/forge/lighthouse.ts` (tower courses, spiral stair, gallery,
  lamp room, keeper's hut, rocks), catalog, i18n, director cast; tests
  - _Requirements: 1.2, 1.4, 4.1_
- [x] 9.2 API collection: `forged_objects` table (migration), `GET/POST /api/forge/collection`,
  `DELETE /api/forge/collection/{id}` (signed-in owner only, bounded per user); tests
  - _Requirements: 3_
- [x] 9.3 Web: "Save to my collection" on `/forge` after the song, collection page `/forge/collection` (grid, replay,
  delete, empty state); i18n en/fr/mg; tests
  - _Requirements: 3.1, 3.2_
- [x] 9.4 VR tabletop: "Enter VR" on `/forge` (WebXR `immersive-vr` / `immersive-ar` with passthrough when offered),
  the pedestal at arm's length on a table, object scale by family (figurine 35 cm, house 60 cm, machine 50 cm); pure
  placement with tests; docs, PR
  - _Requirements: 5.1_

## Phase 10 — Houses (`phase-F10-forge-houses`, plan i47 § 6.2)

- [x] 10.1 Cottage gable walls: the attic triangles under the roof are closed (stepped brick courses at each end, in
  the roof stage before the tiles); tests
  - _Requirements: 1.2_
- [x] 10.2 Townhouse (build family): two floors, six rooms, stair, procedural like the lighthouse; catalog, i18n,
  director; tests; docs, PR
  - _Requirements: 1.2, 1.4, 4.1_

## Phase 11 — Place in a world (`phase-F11-forge-place`, plan i47 § 3.3)

- [x] 11.1 Forge models: a forged object becomes an authored model kind `recipe:forge_<id>` (houses, lighthouse and
  music box from their procedural builders, figurines from their own GLB) through the same parts loader as `/models`,
  so polished worlds draw it like any authored model; editor catalog; tests
  - _Requirements: 1.2, 4.1_
- [x] 11.2 "Place in a world" on `/forge` (finished) and `/forge/collection`: opens the editor on a polished village
  (`/editor?from=rustic-village&place=forge_<id>`), which adds the recipe and a landmark built by the notes at the
  centre, selected; i18n en/fr/mg; tests; docs, PR
  - _Requirements: 3.1, 3.2_

## Phase 12 — Print and handle (`phase-F12-forge-print`, plan i47 § 10.5, § 3.4)

- [x] 12.1 Print export, pure: binary STL writer (`engine/forge/stl.ts`, Z up, millimetres, base at z = 0) and an
  edge check (every edge shared by exactly two triangles); the carved figurine (surface nets at full resolution) is
  watertight, build objects are closed part shells; tests
  - _Requirements: 1.5_
- [x] 12.2 Web: "Export for 3D print (STL)" on `/forge` (figurine 120 mm tall, house and machine 150 mm wide);
  i18n en/fr/mg; tests
  - _Requirements: 3.1, 3.2_
- [x] 12.3 VR tabletop handling: grab and move the object with a squeeze, turn it with the thumbstick, two-hand squeeze
  to scale it from the tabletop size up to real size; pure handling state with tests, wired to the XR controllers;
  docs, PR (headset check: human)
  - _Requirements: 5.1_

## Phase 13 — Collectible figurines (`phase-F13-forge-figurines`, owner request 2026-12-10)

- [x] 13.1 Premium collectible look for the four figurines (anatomy toolkit `scripts/blender/forge_anatomy.py`: vertical
  lofts, limbs, hands with fingers, cloth pleats, sculpted faces, then the `collectible` warp: big head, stocky body)
  and a fifth original figurine, *The Hollow Regent* (catalog, i18n, director cast `forge-v4`, model catalog, bake);
  re-baked with `make forge-figurines`; tests
  - _Requirements: 2.1, 2.5, 4.1, 4.2_
- [x] 13.2 Docs, handoff, PR
  - _Requirements: 4.1_

## Phase 14 — Faces and anatomy of the figurines (`phase-F14-forge-faces`, owner request 2026-12-11)

- [x] 14.1 Stylised collectible faces (`scripts/blender/forge_face.py`: `FaceStyle` + `toy_face`, big eyes with catch-lights,
  lids, tilted brows, small nose, lips, cheeks, ears; `scripts/blender/head_shot.py` for head close-ups). Lyra Strand and
  the Iron Warden get a real face (the warden: bearded veteran under the hood), the Regent's mask is sculpted (brow arcs,
  cheekbones, nose, jaw, green tear tracks), Echo gets a tapered muzzle and bigger eyes. Original designs, no likeness
  of any existing character. Re-baked with `make forge-figurines`.
  - _Requirements: 2.1, 4.1_
- [x] 14.2 Spray can for the paint stage (`spray-can.ts`, spiral sweep in `paint-material.ts`, colour per part); sculpt shader
  fix for three 0.185.
- [x] 14.3 Nothing floats (`check_figurine.py`, `make forge-check`, hair strands rooted on the skull, face from `front_at`),
  swaying capes, hair and tails (`_SWAY`), encore dance and powers per figurine (`performance.ts`, `powers.ts`), skill
  `forge-figurine`
  - _Requirements: 2.1, 4.1_
- [x] 14.4 Sculpted and painted faces (`forge_face.py`: one skin surface, features as bumps and dents, painted brows, lips,
  lash lines, freckles, beard), references downloaded outside the repository, budget 40 000 triangles
  - _Requirements: 2.1, 4.1_
- [x] 14.5 Reusable chibi reference rebuild skill (`chibi-reference-rebuild`): private/original rights gate, normalized
  front/rear measurements, silhouette-first hood/cape/mask workflow, multi-view iteration, attachment and local-viewer gates
  - _Requirements: 2.1, 4.1_
