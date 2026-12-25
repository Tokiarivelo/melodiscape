# Tasks — 19 chibi pipeline v2

One task = one commit (`19-chibi-pipeline-v2: <n> <summary>`). One phase = one branch, one PR merged to `main`.

## Phase G2 — Spec, identity lock, multi-view QA (`phase-G2-chibi-pipeline-v2`)

- [x] 0.1 Spec (requirements, design, tasks), decision 009 (audit and engine comparison)
  - _Requirements: 2.4, 5.1_
- [x] 1.1 `pipeline/identity.schema.json`, `pipeline/identity.py`, Doom identity, tests
  - _Requirements: 1.1, 1.2_
- [x] 1.2 `ai/qa_views.py` (8 views + reference views) and `pipeline/regress.py` (history, regressions), tests
  - _Requirements: 4.1–4.4_
- [x] 1.3 TripoSR baseline on Doom (front + rear references) scored with the new QA; LEGACY.md § 2c updated
  - _Requirements: 2.2, 5.1_

## Phase G3 — Engine bench (`phase-G3-chibi-engine-bench`)

- [x] 2.1 Engine adapter interface and TripoSR adapter
- [x] 2.2 Multi-view engine on a free route: official `tencent/Hunyuan3D-2mv` Hugging Face Space (ZeroGPU), owner approval before sending images
- [x] 2.3 Bench report: TripoSR vs multi-view on Doom, side by side, owner verdict; Tripo API only if it fails (owner chose Hunyuan3D-2mv, 2026-12-15)
- [ ] 2.4 Head generated alone and joined under the collar
- [x] 2.5 Gallery: every figurine shows its id (`<generation>/<version>`) and the selection lives in the address (`/chibi?gen=&version=&view=`), owner request
- [x] 2.6 Colour the multi-view shape from the reference photos (`pipeline/modules/paint_views.py`): registration, visibility, prior for unseen surfaces, bake, export
- [x] 2.7 One-command pipeline (`pipeline/generate.py`) and the method guide (`METHOD.md`), owner request
- [x] 2.8 Gallery builder writes where the API reads: mirrors rebuilt generations into every local `CHIBI_GALLERY_DIR` (environment, `apps/api/.env`, running API), private sources from `~/chibi-private`, owner request
- [x] 2.9 Sheet head panels as partial views (`@TOP`), one view per point (`--winner`), `generate.py --engine-raw` / `--paint-opt`; tested on generation 8 (v3 in the gallery), owner request
- [x] 2.10 Generation 8 v4: face fixes (`--taper-panel`, `--pf-sigma`/`--pf-band`, `--part-smooth` per body part, `ai/face_shape.py` + tests), box-modelling and animation lessons from two tutorials and the files to regenerate (`references/gen8-sheet/`), owner request
- [x] 2.11 Both-axes check (`ai/axis_board.py`, `ai/face_axes.py`), grey clay compare (`sheet_compare.py --clay`), grid sheet for every generation (`ai/grid_sheet.py`), panel rows measured; `--carve-lower` kept as an option (not in any recipe), owner request
- [x] 2.12 Head modelled on the grid sheet on both axes, part by part (`ai/parts/`, `build_head.py`): skull imagined under the hair, hair as its own shell, ears, eyes, mouth, collar; one specialist skill per part; `join_head.py` puts it on a generated body, owner request
- [x] 2.13 Body modelled part by part from the full-figure panel (`build_body.py`: torso, arms, hands, fingers, legs, shoes, clothes, plinth; `front_check.png`), export (`export_parts.py`) and printable STL, specialist skills, `tests/test_parts.py`, owner request
- [x] 2.14 Hairline all around from both panels (`ai/parts/hairline.py`: face panel column by column, profile hair mask, temples narrowed in front of the side hair), colour by class per part, bare-scalp and ear checks in `head.json`, ears rebuilt (rounded outline, rim, antihelix, concha, lobe), skill `chibi-hairline`, owner request
- [x] 2.15 Head optimisation (`ai/parts/skull.py`, `sheet.py`, `hair.py`, `hairline.py`): separate skin head narrowed in front of the side hair, forehead skin under the fringe, superellipse-radius margin, nose and lips off the face base, crown smoothed as squares, occiput sloped into the neck, hair outline not a hairline, softer eyes, panel weights; skills chibi-skull, chibi-hairline, chibi-hair, owner request
- [x] 2.16 Head fixes: profile's drawn eye erased (no pale wedge from the eye to the ear), face width kink at the ear's bottom smoothed and panel choice by mesh-averaged normals (no cheek band), collar hugging the neck with a front V, sculpted curls (`hair.curls`); skills chibi-eyes, chibi-hair, chibi-clothes, owner request
- [x] 2.17 Mouth and lower face rebuilt: lip line found on both panels (warp), lips as their own volume over the skin chord subnasale -> sulcus, lip outline from colour (redder than the skin, dark corners), vermilion roll, mouth-line groove, corner pits and philtrum displaced on a conformingly refined mesh (`volume.refine`); lower face outline measured on the face panel and closed as a round chin (`sheet.lower_face`), cheek band at the lobe's width, every part warped onto the face panel's rows (`volume.front_warp`); skills chibi-mouth, chibi-skull, owner request
- [x] 2.18 Bosses between cheek and face removed: the front half of each slice takes the smoothed face width (`skull.face_width`, W - temple_d), the nose's sigma narrowed to 0.045 over its rows; per-angle review in the chibi-figure log; skill chibi-skull, owner request
- [x] 2.19 Shelf from the eyes to the ears removed: under the side hair's edge the skin takes the face panel's skin run in front of the ear (`skull.skin_width`), the face's front half capped at it, the ears' root on it; skill chibi-skull, owner request
- [x] 2.20 Every angle fixed and an automatic row check: curls as round domes with a ring groove, the ears' back a bridged cup, the neck smoothly united (no box at the nape), temple skin narrowed under the side hair, the profile's erased eye Laplace-filled; `skull.check_rows` (visible skin width vs the photo, horizontal bands) in head.json; method choice in chibi-figure § 2d; skills chibi-hair, chibi-ears, chibi-skull, chibi-eyes, owner request
- [x] 2.21 Temples and nape: the skin narrow behind the ear (no fins), the nape's cut curved and its colours blended (`volume.smooth_colours`), curls on the hair's own surface with a longer side ramp; skills chibi-hair, chibi-skull, owner request
- [x] 2.22 Side hair and fringe edge: side hair 0.018 thick at its edge (meshed, no painted skull under a ledge), curls faded over 0.025 at the fringe, only domes where the hair is thin; skill chibi-hair, owner request
- [x] 2.23 Forehead and neck root: the skin's centre front above the bare forehead no longer takes the fringe's ridge (the forehead leaned into the hair), the neck's top flares under the ear (a deep pocket behind the jaw); skill chibi-skull, owner request
- [x] 2.24 Skin colour and jaw outline: back panel exposure matched to the profile, soft class maps, plain ear backs, skin-only neck sides, lower face widths rounded (cheek-to-chin corner); skills chibi-skull, chibi-ears, owner request
- [x] 2.25 Body: shoulders, hands, feet: the head build's collar reduced to the shirt collar (it was a slab across the shoulders), the trunk capped at the chest's width above the armpit, upper arms at full radius with a lower shoulder ball, both arms alike; hands on a 3x finer grid with fingers apart and a wrist; shoes with a round sole outline, toe box, ankle collar and a white rim; shirt in the vest's V; skills chibi-torso, chibi-arm, chibi-hand, chibi-foot, chibi-clothes, owner request
- [x] 2.26 Neck, collar and garments, colour without the photo's light: every photo de-lit per material before it paints (`volume.delight`; the renderer's light makes the shadows: no stains or painted creases on the neck); the shirt collar as a stand down into the vest's neckline and a fall folded over it (it was a box round the neck), painted with the shirt's cloth only; the vest strap wrapping the top of the arm (no cut at the shoulder); the vest's back knitted from the front's knit; the wrist filling the cuff; straight trousers, both legs alike; skills chibi-figure, chibi-clothes, chibi-hand, chibi-leg, owner request
- [x] 2.27 Shirt collar joined to the clothes: built with the body as one garment on the vest (`clothes.collar`: stand round the neck, fall down to the vest then a shell on its surface, slope-corrected, points over the V), the head build writing the neck in head.json and leaving its ring collar out; the armhole covering the sleeve's top cap; neck and nape one skin tone (the throat's) faded in from the jaw and the hair; skills chibi-clothes, chibi-ears, chibi-figure, owner request
- [x] 2.28 Shirt collar folded like the reference's: a stand and wings folded over it (upright against the stand, flaring to rest on the vest's neckline), open in front, triangular points, built on its own 3x grid (thin plates), one cloth colour; skills chibi-clothes, chibi-figure, owner request
- [x] 2.29 Collar fold, shirt in the V, armhole: the collar's section a swept centre line (stand, fold with a slit, wing) with sharp points and the stand closed in front; a wide V with a ribbed edge showing the shirt's placket and buttons, the shirt one cloth colour; an egg-shaped ribbed armhole from the shoulder point to under the armpit; skills chibi-clothes, chibi-figure, owner request
- [x] 2.30 Open shirt collar redone from the reference and photos of shirt collars under a vest: one opening line through the collar and the shirt's fronts (skin in the V to the first button), broad wings with outer points, the placket and two darker buttons between them; skills chibi-clothes, chibi-figure, owner request
- [x] 2.31 Garments from sewing patterns: new skill chibi-garment-patterns and ai/parts/garment.py; the shirt collar drafted flat (stand, fall, fractions of the neck's girth) and folded on the neck (roll, drop, lay on the vest) as closed cloth sheets; the shirt assembled as one garment (body, sleeves, collar, plackets, domed buttons, skin opening); voxel collar removed; tests/test_garment.py; owner request
- [x] 2.32 Collar sewn on the shirt's opening: roll line down to the front (front neck drop, stand narrower in front), neckline forward onto the chest, each stand's end on its placket's top, stands nearly meeting, short opening, two buttons, button-down points; skills chibi-garment-patterns, chibi-figure; owner request
- [x] 2.33 Collar measured on the X, Y and Z grid (`ai/axis_grid.py`: photo and orthographic render framed alike in head units, span and top tables): body sampled under the fall's lay path, fronts on the chest, roll line falling from the back, shorter points, clearance over the vest; skills chibi-garment-patterns, chibi-figure, METHOD; owner request
- [x] 2.34 Collar laid on the vest: fall on the trunk and vest surface (ridges bridged), pulled back onto the chest (`wrap_on_body`), edge draped onto the vest, fronts turned outward; checked on the X, Y and Z grid; skills chibi-garment-patterns, chibi-figure; owner request
- [x] 2.35 Chest depth per row from the profile panel (front and back apart, under the collar); collar spread on a gentle ramp, the wrap's pull eroded then smoothed, lower front stand; checked on the X, Y and Z grid; skills chibi-torso, chibi-garment-patterns, chibi-figure; owner request
- [x] 2.36 Collar fronts laid on the chest (`ChestTable`, fixed lay angle, smoothstep blend): points within 0.01 head of the photo on the X, Y and Z grid; skills chibi-garment-patterns, chibi-figure; owner request
- [x] 2.37 Collar stand leaning back to the neck (STAND_LEAN) and a sharp point on the fall's outer edge (FALL_TIP): profile within 0.018 head of the photo; skills chibi-garment-patterns, chibi-figure; owner request
- [x] 2.38 Collar sides dropping out from the stand as a cone (DROP_OUT, faded at the fronts and the back) and the fall smoothed where the lays meet: collar top at the sides within 0.02 head of the photo; skills chibi-garment-patterns, chibi-figure; owner request
- [x] 2.39 Collar pinches removed (chest lay and wrap pull from the drop's foot), the sides' cone kept to the front sides: largest kink along the collar 0.08 → 0.008; skills chibi-garment-patterns, chibi-figure; owner request
- [x] 2.40 Gallery versions to every folder an API reads (`gallery_version.py`, keeps 3), collar points wider (fall 0.25 C), crotch read near the centre line (0.14 head higher); skills chibi-leg, chibi-garment-patterns, chibi-figure; owner request
- [x] 2.41 Anatomical modeller `ai/morpho/` (SDF volumes, eyeballs under lids, strand curls, knitted vest, drawn collar, jointed hands, printable volume), compared with the panel (`morpho.compare`), tests/test_morpho.py; skill chibi-figure § 2e; owner request
- [x] 2.42 The other characters through `ai/morpho/` (`cast/`: gen 1 and 4, 2, 3, 5), fists, crease wash, head turn, silhouette score (`cast.score`), all added to the `/chibi` gallery as `morpho-v1`; tests/test_morpho_cast.py; skill chibi-figure § 2e; owner request
- [x] 2.43 Faces on the sheet: control board `morpho/faceboard.py` (panel, model, gaps on one grid, front and profile), profile and width lines, eyes, ears, lips in profile, hairline for generations 8 and 5; empty generations 6 and 7 removed from the gallery; tests/test_faceboard.py; skill chibi-figure § 2e; owner request
- [x] 2.44 Every angle of the sheet: panels reconciled before any 3D (`morpho/panels.py`), pose fitted (`posefit.py`), five views on one board (`boards.py`), gaps fed back (`calibrate.py`), ringlets, generation 5 rebuilt; skill chibi-figure cut to one path with `PROMPTS.md`, `DIAGNOSIS.md`, `LEGACY.md`, `LOG.md`; tests/test_panels.py, tests/test_boards.py; owner request
- [x] 2.45 True angle of every drawing (`morpho/angles.py`: profile 66 degrees, three-quarter 27), tilted views redrawn at the right angle before any 3D (`rectify.py`), head from its own outlines (`oval.py`, no cheek bump), clay from every angle (`turn.py`), TripoSR on the head alone measured on the same boards and combined where two runs agree (`prior.py`), same-angle comparison (`lineup.py`); generation 5 rebuilt; tests/test_angles.py; skill chibi-figure § 2; owner request
- [x] 2.46 Generation 8 (red vest) on the same method: true angles (61 and 29 degrees), one-skin head with cheek volume (`cast/gen8.py`, `oval.CHEEK`), the face alone at every true angle (`morpho/closeface.py`), TripoSR on three heads and the whole figure, each character's own scale in every tool (`boards.use`), crossed shirt fronts; tilted drawings detected before any 3D (`morpho/tilt.py`, required by `boards` and `lineup`) and redrawn straight, compared with the model (`rectify.py`); tests/test_gen8_face.py, tests/test_tilt.py; owner request
- [x] 2.47 Generation 3 (hammer hero) again with the anatomical modeller: drawn-face options of `cast/toy.py`, helmet, wings, hair, bracers, fist, cape folds and hammer re-read on the drawing (`cast/gen3.py`), imagined straight views from its only drawing, TripoSR comparison; tests/test_morpho_cast.py; owner request
  - _Requirements: 4.6, 4.7, 5.1_

## Phase G4 — Blender modules (`phase-G4-chibi-modules`)

- [ ] 3.1 Region masks and the "no vertex outside its mask" test
- [ ] 3.2 Curls module (instanced spiral locks on the skull)
- [ ] 3.3 Ear template module
- [ ] 3.4 Eyes, clothing, shoes, materials, assembly modules

## Phase G5 — New sheet and personal character (local only)

- [ ] 4.1 Run the chosen pipeline on the owner's new sheet; nothing personal is committed
