# Chibi figure method, pipeline v2 (image-to-3D engine)

> **Not the default since 2026-12-23.** With a view sheet, follow `SKILL.md` § 2 (`ai/morpho/`). Use this guide when the owner asks for an
> engine, or when no sheet exists.

This is the method for the next generations: what to ask for, which commands to run, what each step checks, and
what was learned while building it (spec 19, decision 009, December 2026). `SKILL.md` keeps the rules, recipes and
the generation log; this file is the step-by-step guide. Code lives in this folder: `ai/` (v1 scripts, kept),
`pipeline/` (v2), `tests/`.

## 1. Why v2

Eight generations on TripoSR plateaued. TripoSR sees **one** view at a 256³ grid for the whole body, so the back,
the sides and the depth are guessed. 46 of the 58 `ai/correct_mesh.py` options compensate for that missing input:
30 for the single view, 9 for the grid and 7 for lighting drawn into the references. The other 12 are finishing and
export. v2 fixes the input instead of the output:

1. a **character identity** that every step reads and that a person locks part by part;
2. a **multi-view engine** that receives the back (and the profile, when the sheet has one);
3. **colour projected from every photo** at the camera the QA fitted, with a full-turn prior for what no photo sees;
4. **multi-angle QA** with a regression history, where metrics never replace the owner's verdict.

## 2. Before generating

### 2.1 Rights and approvals

- Licensed character (comics, films, games): personal use only. Commit it only when the owner asks, under
  `references/<gen>/`, with a README saying it is not MIT.
- A real private person (the owner included): do not commit the photo, the generated images or the model to
  git unless the owner asks; showing them in the owner's artifacts and gallery is allowed (owner, 2026-12-23).
  In the identity file, `rights.kind = personal` makes `commit_allowed` false (the validator refuses anything else).
- **Cloud engines send the images to a third party.** Ask the owner for each character before the first call. The
  tools refuse to run without `--approved`.
- Hunyuan3D licence (Tencent Hunyuan 3D 2.0 Community): excludes the EU, the UK and South Korea. The owner is
  outside them (2026-12-15).

### 2.2 The reference sheet to ask for

Image generator prompt (`LEGACY.md` § 2c keeps the same text):

> One character, 4 orthographic views side by side at the same scale: front, left profile (90°), back, front
> three-quarter. Crown and chin on the same horizontal lines in every view. Flat, even lighting, no cast shadows,
> no rim light, plain white background. Neutral pose, arms slightly away from the body, legs apart. No captions or
> labels over the figure. Plus a head-only front view and profile, at least 1024 px tall.

Why each line matters (all seen in earlier generations):

| Request | Failure it avoids |
|---|---|
| a true 90° profile | the sides are seen by no photo: they are filled or guessed (bench 2: 66 % of Doom's vertices unseen with front + back only) |
| one scale, common rows | the engine blends two sizes (Doom's rear came out 25 % too big when scaled by height) |
| flat light, no shadows | drawn shadows become texture (the collar line of generations 7 and 8) |
| arms away, legs apart | an arm in front of the cape paints the cape grey from the side (bench 2) |
| no labels | label pills project as stray flecks |
| head ≥ 1024 px | the face is the likeness; a 201 px render loses the legs and base in the cut-out |

### 2.3 Character identity

`references/<gen>/character_identity.json`, checked with
`python pipeline/identity.py FILE --root <repo>` (schema `pipeline/identity.schema.json`):

- every value has a `source` (a reference id or `measured:<what>`), otherwise it is `null`. Nothing is guessed;
- reference azimuths stay `null` until `ai/qa_views.py` fits them;
- colours are measured on the photo in Lab (`hex`, `lab_hue_deg`, `lab_chroma`);
- a part (`head`, `face`, `hair`, `ears`, `body`, `clothes`, `shoes`, `accessories`, `base`) moves from `todo` to
  `validated` or `locked` only with `verdict_by`: a person, never a metric. `identity.locked_parts()` lists what
  corrections must leave alone.

Example: `references/gen4-doom-ai/character_identity.json`.

## 3. Setup (once per machine)

| Environment | For | Install |
|---|---|---|
| `~/.venvs/bpy` | Blender steps, QA, painting, tests | `uv venv -p 3.13 ~/.venvs/bpy && uv pip install -p ~/.venvs/bpy/bin/python bpy pillow "rembg[cpu]" numpy scipy scikit-image jsonschema` |
| `~/.venvs/hf` | Hugging Face Space client | `uv venv -p 3.12 ~/.venvs/hf && uv pip install -p ~/.venvs/hf/bin/python gradio_client pillow numpy` |
| `~/.venvs/tsr` | TripoSR (baseline and colour prior) | `LEGACY.md` § 2b step 4 |

Override the interpreters with `BPY_PYTHON`, `HF_PYTHON`, `TSR_PYTHON`. This laptop (GTX 960M 2 GB, 15 GB RAM,
6 GB free disk) runs only TripoSR locally; Hunyuan3D-2mv's turbo checkpoint alone is 4.93 GB and TRELLIS needs CUDA.

## 4. The run, step by step

### 4.0 One command

```bash
python pipeline/generate.py OUT --engine hunyuan2mv-space --approved \
  --ref front_hi=src/front_cut.png@-20 --ref rear=src/rear_cut.png@180 \
  --engine-view front=front_hi --engine-view back=rear --scale-by top-width \
  --paint front_hi,rear --prior PRIOR/oriented.ply@110 --name doom --head-share 0.4 \
  [--baseline OLD/qa.json] [--only engine,inspect,qa_shape,paint,qa_paint] [--force] [--dry-run]
```

It runs the steps below, each in its own folder under `OUT` (`engine/`, `inspect/`, `qa_shape/`, `paint/`,
`qa_paint/`). A step whose output exists is skipped, so a failed run resumes. `--dry-run` prints the commands, and
`run.json` keeps the commands, timings and IoU / ΔE per reference view. Run the steps by hand when one needs
tuning.

### 4.1 Cut-outs

`ai/cutout.py photo.jpg out --name x [--crop …] [--mode combined --de 10]` → `x_ref_cut.png` (RGBA). Look at
`x_ref_check.png` (cut on magenta). Small renders on a dark set lose dark parts: `--mode combined` keeps the most.

### 4.2 Engine (`pipeline/engines/`)

```bash
python pipeline/engines/run.py hunyuan2mv-space OUT/engine --view front=FRONT_CUT --view back=BACK_CUT \
  --approved --decimate 200000 -- --scale-by top-width
```

- Every engine is an adapter with one contract: `views/` (what the engine saw), `raw.glb` (never edited),
  `engine.json` (model, views, scales, parameters, timings). Engines: `triposr` (local, front only, MIT) and
  `hunyuan2mv-space` (official `tencent/Hunyuan3D-2mv` Space, free ZeroGPU, anonymous quota).
- Views go in **orthogonal only** (front, left, back, right). A 3/4 render is not a profile; leave it out.
- `prep.py` puts every view on one scale: the front fills a 1024 px canvas, and the others get the same top row and
  the same height (`height`) or the same width over the top 30 % (`top-width`, for a cut that lost its legs or
  base). Look at `views/` before trusting a run.
- The Space returns ~1.8 M faces in 3.4 s of GPU, plus up to 4 minutes in the queue. A first call can fail on the
  queue: run it again. Its textured endpoint fails ("Unknown format for load: ply"), so colour is step 4.5.
- `--decimate 200000` writes `raw_200000.glb` (welded, smooth-shaded; a flat-shaded export splits every vertex and
  triples the file).
- Fallback when the free route fails: the Tripo multiview API with the owner's key (2–4 views, front required).

### 4.3 Orientation

`ai/inspect_mesh.py OUT/engine/raw_200000.glb OUT/inspect --ref FRONT_CUT --samples 16 --res 400` → `oriented.ply`
(Z up, feet at z = 0, 3.4 units tall) and `report.json`. The figure's front azimuth is
`ref_azimuth_deg − (relative azimuth of that reference)`; for Doom, −4 − (−20) = 16.

### 4.4 Shape QA

```bash
~/.venvs/bpy/bin/python ai/qa_views.py OUT/inspect/oriented.ply OUT/qa_shape --front-az 16 --search 40 \
  --head-share 0.4 --ref front_hi=FRONT_CUT@-20 --ref rear=BACK_CUT@180 [...]
```

Eight standard views (front, both 3/4, both profiles, back, top, face close-up), plus every reference at its own
fitted camera (± `--search`, 5° steps): IoU, width per height band, ΔE per cell, then `qa.json` and `sheet.png`.
About 9 minutes for 4 references on this laptop.

- An untextured shape scores ΔE ~60: compare IoU only, and judge relief on **grey clay** renders at fixed angles
  (white on the white studio shows nothing).
- Silhouette IoU does not see relief. TripoSR keeps the best front IoU (the one view it saw) while its back is a
  smooth dome.
- A fitted azimuth or elevation at the edge of the search window is not a measurement.

### 4.5 Colour (`pipeline/modules/paint_views.py`)

```bash
~/.venvs/bpy/bin/python pipeline/modules/paint_views.py OUT/inspect/oriented.ply OUT/paint --front-az 16 \
  --view front_hi=FRONT_CUT@-19@6 --view rear=BACK_CUT@-170@18 \
  --prior TRIPOSR/inspect/oriented.ply@110 --name doom
```

Views take the relative azimuth and elevation that the shape QA fitted (`qa.json`, `views.ref_*`). For each photo:

1. **Registration.** Around the given camera (± 6°, 2° then 1° steps), the model's silhouette is rasterised and
   matched to the photo's alpha by scale (0.8–1.2) and an FFT cross-correlation of the masks. The best IoU wins.
   A cut that lost part of the figure still slides into place. Check `check_<id>.png` (green outline).
2. **Weights.** Each vertex counts only if it is visible (ray cast), inside the eroded alpha (`--erode 3`) and
   facing the camera (`facing^--power 3`). The weight ramps up over `--edge 0.02` figure heights from the photo's
   outline, so a few pixels of misregistration there do not carry one part's colour onto its neighbour.
3. **Photo background.** Transparent pixels take the nearest figure colour before the texture is sampled.
   Otherwise triangles on the outline pull the cut-out's background RGB in (grey and pink smears).
4. **Unseen surfaces: the prior.** A coloured mesh of the same figure that covers the full turn (TripoSR's
   `oriented.ply` at its own front azimuth) is turned by the difference of front azimuths and fitted by trimmed ICP
   (similarity, 15 iterations; Doom: median distance 0.053 units). The nearest prior vertex says which part it is,
   and its colour is snapped onto the photos' palette (k-means in Lab), so the shade comes from the photo. Without
   a prior, the fill takes the nearest seen vertices that face the same way, then diffuses along the mesh.
5. **Photo vs prior on grazing surfaces.** Where the camera grazes (`facing < --grazing 0.6`) and the photo
   contradicts the prior (ΔE > `--conflict 25`), the photo is dropped. This catches a part that stands in front of
   another in the photo (Doom's arm before the cape) and lands on the surface behind it on the model.
6. Blend = Σ wᵢ·photoᵢ + w_fill·fill (normalised per vertex). Smart UV, a 2048 bake with the gutter filled, a soft
   vinyl finish (roughness 0.6, specular 0.35, no coat). Outputs: `<name>.glb`, `<name>_120mm.stl`,
   `<name>.blend`, `paint.json` (registration, coverage, conflicts per view).

**Sheets with head panels** (generation 8, v3). Give a panel cut at the chest as a partial view: `--view
face=FACE_CUT@0@0@0.55` (or `--ref face=FACE_CUT@0@0.55` in `generate.py`): only the model above 0.55 of its
height is matched to the panel, and the QA does not score it. Several views of one point: only those within
`--winner 0.75` of the best (weight × photo resolution) count, so the close-up panel wins the face and two drawings
are never averaged (doubled eyes and mouth otherwise). Leave the 3/4 panel out of the face (its switch with the face
panel mid-cheek stretched an eye) and raise `--power` to 5 (`--paint-opt power=5`). Projected colour does not make a
face: on TripoSR's flat face the eyes and mouth stay blurred. Sculpt the face first, or use a multi-view shape.

What did not work (bench 2, kept so nobody tries it again):

| Tried | Result |
|---|---|
| fill by diffusion along the mesh only | the cape's unseen side took the armour's grey |
| fill from the nearest seen vertices facing the same way | the shoulder plates face the same way: grey patches on the hood and cape |
| cross-view check against the other views diffused over the mesh | the back view, diffused, is green everywhere: the front lost its armour (16 622 vertices dropped) |

### 4.6 Final QA and regressions

- `ai/qa_views.py OUT/paint/<name>.glb OUT/qa_paint …` with the same references as the shape QA.
- `python pipeline/regress.py BEFORE/qa.json AFTER/qa.json --history history.jsonl --label vN [--verdict "…"]`
  flags any reference view whose IoU drops more than 0.01, whose ΔE rises more than 2, or whose band moves more
  than 3 points away from the reference. It exits 1 on a regression.
- History lines keep the automatic metrics and the owner's verdict apart. A part is locked in the identity only
  with a person's verdict.

### 4.7 Gallery and log

- Add the run to `scripts/chibi/build_gallery.py`, then `python3 scripts/chibi/build_gallery.py`. Sources go under
  `references/` or the git-ignored study folder `docs/reference/figurines/copies/`. The API reads
  `apps/api/chibi-gallery/` live.
- `build_gallery.py` also copies the rebuilt generations into every folder an API on this machine reads
  (`CHIBI_GALLERY_DIR` from the environment, `apps/api/.env` and the running API processes; `--mirror DIR` adds one,
  `--no-mirror` skips it) and prints `mirrored N generation(s) to <folder>`. It never deletes what only a mirror holds,
  nor shrinks a generation there. Private sources default to `CHIBI_PRIVATE_DIR`, else `~/chibi-private`. Without it,
  `/chibi?gen=<new>` silently falls back to the latest generation the API knows (2026-12-15: bench 1 opened gen 8).
- Each figurine's id is `<generation id>/<version id>`. Link to it with
  `/chibi?gen=<generation>&version=<version>&view=front|three-quarter|side|back`.
- Append the run to `LOG.md` (bench or generation entry): input, steps, numbers, what failed and what fixed
  it.

## 5. Numbers so far (Doom, licensed, personal use)

| Run | Engine and colour | IoU front / front lo / rear 3/4 / rear | ΔE front / rear | Notes |
|---|---|---|---|---|
| bench 0 | TripoSR 256, 1 view, vertex colours | 0.951 / 0.811 / 0.837 / 0.882 | 18.9 / 20.0 | smooth dome hood, flat cape, smeared face |
| bench 1 | Hunyuan3D-2mv front + back, shape only | 0.927 / 0.803 / 0.838 / 0.892 | n/a | hood peak, cape folds, crisp mask; a small hole in the cape back |
| gen 8 v3 | TripoSR raw + `paint_views.py` (figurine, face, profile, back panels) | 0.897 (raw 0.908) | 20.4 (raw 19.8) | colours in place on every side; face blurred, below the v1 path's v2 (sculpted face) |
| bench 2 | bench 1 + `paint_views.py` (front, rear, TripoSR prior) | 0.928 / 0.805 / 0.832 / 0.893 | 17.5 / 19.7 (front lo 23.3, rear 3/4 26.3) | painted mask, gold, belt and armour; thin streaks on the right cape side; STL closed |

## 6. Limits and next steps

- Without a generator, the figure can be modelled part by part on the grid sheet (`LEGACY.md` § 2d, `ai/parts/`,
  one specialist skill per part): skull first, hair on it, ears, eyes, mouth, collar; torso, arms, hands, fingers,
  legs, shoes, clothes, plinth. Exact where a panel shows the part, chibi ratios where none does.

- Box-modelling lessons (two tutorial videos) and per-body-part optimisation: `references/gen8-sheet/README.md` § 3-4.
  The v1 corrections there (`--taper-panel`, `--pf-sigma`, `--part-smooth`) are the first per-part steps that the
  phase G4 modules will take over with region masks. A shape to animate (Mixamo or Blender rig) needs an A/T-pose
  sheet, a plinth apart and ~20 k faces.

- With front + back only, two thirds of the surface is seen by no photo. **The orthographic sheet with a profile
  (§ 2.2) is the next big gain**: it gives the engine its side view and the painter its side colours.
- The shape still carries generator defects (the hole in the cape back, a lumpy hem). Phase G4 turns the v1
  corrections into Blender modules with region masks (hole filling, plinth, curls, ears, finish) that respect the
  identity's locked parts.
- Head alone (task 2.4): generate the head from the head panels at the same grid and join it under the collar for
  3–4× the detail.
- Photos carry their studio lighting (highlights and shadows are baked into the colour). Flat-lit sheets avoid it.

## 7. Checklist for the next generation

- [ ] Rights settled. Owner approval recorded for any cloud engine.
- [ ] Grid sheet built and sent to the owner (`ai/grid_sheet.py`, `LEGACY.md` § 2 step 0b): panel rows measured,
      disagreements between panels listed. Every later check runs on both axes (`ai/axis_board.py`), and on the built parts
      on X, Y and Z in head units (`ai/axis_grid.py`).
- [ ] Orthographic flat-lit sheet with a profile (§ 2.2); cut-outs checked on magenta.
- [ ] `character_identity.json` valid, every value sourced.
- [ ] `pipeline/generate.py … --dry-run` reviewed, then run.
- [ ] `engine/views/` checked (one scale, same top row).
- [ ] `paint/check_<id>.png` outlines on the figure; `paint.json` shows unseen share and conflicts.
- [ ] Grey clay and textured renders at 7 angles looked at, the right side and the back included.
- [ ] `qa_paint` against the previous run with `regress.py`; history line written.
- [ ] Gallery entry built; `LOG.md` entry appended; owner's verdict per part recorded in the identity.
