# Generation 3: winged-helmet hammer hero (Thor), AI generator path

**Not MIT.** Thor is a licensed character (Marvel). This folder is an internal reference for the `chibi-figure`
skill, kept at the user's request with everything: the reference photo and its cut-outs (`src/`), every generated
file of every pass (`gen/tripo_256/`), and the final model (`model/`). Not covered by the repository licence; do not
redistribute.

## Pipeline (the user's method: generate with an image-to-3D model, inspect and correct in Blender)

`run.sh src/thor_ref.jpg` replays it with the generic scripts in `../../ai/`.

| Step | What ran | Result |
|---|---|---|
| 1. Photo | rembg cut-out (the JPEG had a fake checkerboard baked in) | `src/thor_cut.png` |
| 2. Character sheet | `character.yaml`, written before generating | features to preserve |
| 3. Multi-view sheet | skipped: no image generator here | back and sides invented by the generator |
| 4. Generate | TripoSR (MIT), CPU, `--res 256`, 35 s | `gen/tripo_256/raw.obj/.glb`: 62 k verts, 125 k faces, 388 open edges |
| 5. Inspect | `inspect_mesh.py`: auto upright (0.947 vs flipped 0.722), reference azimuth 90° | `gen/tripo_256/inspect/` |
| 6. Correct | repair, smoothing, palette, cape, projection, rubber finish, 2048 bake | `model/` = `gen/tripo_256/corrected_v3/` |
| 7. Verify | `stl_check.py`, inspection of the corrected GLB | 0 non-manifold, 0 boundary, 71.9 × 94.2 × 119.6 mm |

## Passes (same raw mesh)

| Pass | Folder (`gen/tripo_256/`) | Change | IoU | Mean ΔE vs photo |
|---|---|---|---|---|
| raw | `inspect/` | generator output, vertex colours | 0.937 | 23.6 |
| 1 glossy | `corrected/`, `inspect_corrected/` | repair, photo projection, roughness 0.42 + coat | 0.938 | 20.1 |
| 2 rubber | `corrected_rubber/`, `inspect_rubber/` | 4 Laplacian passes, roughness 0.6, no coat, no sheen | 0.938 | 16.8 |
| 3 colour + cape | `corrected_v3/`, `inspect_v3/` | photo palette transfer, cape ironed, 11 folds, deep red | 0.940 | 16.8 |

User feedback: pass 1 "looks like glass, make it soft like rubber"; pass 2 "improve the cape and the colour, a bit
dull". Pass 3 lessons (dark specks in a grid = marching-cubes dimples shown by the deeper red; milky sheen after the
GLB round trip; two inspections into one folder corrupt the score) are in LEGACY.md § 2b and § 5.

Diagnostics kept: `cape_back_rubber_vs_v3.png`, `backtest/` (48 vs 512 samples), `bake_zoom.png`, `speck_zoom.png`,
`cloth_mask_photo.png`, logs, `scores.log`, `rapport.md` (French method report given to the user after pass 1).

## The same hero modelled part by part (2026-12-25, tasks 2.47 to 2.49)

`ai/morpho/cast/gen3.py`, from `ai/`: `-m morpho.cast.gen3 - OUT.blend`, then `morpho.render` and `morpho.export` (parts can be built at once with
`--parts head`, `helmet`, `body`, `cape,hammer` and put together by `morpho.join`). `model/thor.glb` above, turned, serves as the imagined
front, side and back (`src/imagined/`, listed with the pose and the gaze in `brief.json`). Then the drawing's own colours go on the parts:
`-m morpho.drawnpaint OUT.blend ../references/gen3-thor/src/thor_ref_cut.png morpho/cast/gen3-pins.json PAINTED.blend` (also writes `PAINTED_room.png`, what the steel mirrors: a web viewer needs it beside the GLB). Renders and models are not in this folder; numbers and what is left: `LOG.md`.

## Limits

Soft geometry (eyes, smile and hair locks are shallow), invented back, projected texture only as sharp as the photo,
no slicer test. Next fixes: sculpt on the mesh (eyes, smile, hair), not rebuild it.

## `morpho/`: the current figure, modelled part by part

Committed at the owner's request (2026-12-25). Same rights as the rest of this folder: **not MIT**, not for redistribution.
`model/hammer_hero.glb` (web), `model/hammer_hero_120mm.stl.zip` (print, 120 mm, closed), `triposr/hammer_hero.glb` (TripoSR's mesh, reduced, to compare), `renders/` (`drawing_*`, `model_*`, `prior_*` =
TripoSR, at the same angles; `turn.jpg`, `close.jpg`). `model/room.png` is the light its steel mirrors (`drawnpaint.room`). `drawing_*` other than `drawing_draw` are imagined views: only one drawing exists. Numbers and what is left: `../../LOG.md`.

## Animated (task 2.53)

`animated/hammer_hero.glb` (19 MB): the part-by-part model with a skeleton, a moving face and eight moves (skill `chibi-animate`), `animated/moves.jpg` shows them. Same rights as the rest of this folder: fan art, not MIT.
