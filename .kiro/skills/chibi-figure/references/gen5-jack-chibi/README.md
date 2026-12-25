# Generation 5: the repository owner's own chibi (personal likeness, NOT MIT)

This folder holds the owner's selfie, an image-generator chibi sheet made from it, and every model and render
derived from them. It is a personal likeness, committed at the owner's request as a reference for the
`chibi-figure` skill. It is **not** covered by the repository's MIT licence: do not reuse, ship or publish it.

| Folder | What |
|---|---|
| `src/` | `selfie.jpg` (the photo), `sheet.png` (chibi figurine + face / profile / back / 3/4 views from an image generator), `view_*.png` (the four views cropped), `me_ref*.{jpg,png}` (cutout.py output) |
| `try1-vinyl-primitives/` | First attempt straight from the selfie: a smooth-vinyl chibi built from primitives (`build.py`, renders `r1`..`r4`, `final/` GLB/STL/.blend). Looked generic, not like the owner. |
| `try2-cartoon-2d/` | Second attempt: an SVG cartoon traced from the selfie (`cartoon.py` + `render_svg.js`, hair/skin masks). Also generic. |
| `ai/` | Final path: TripoSR on the figurine from `sheet.png` (`gen/`), inspection (`inspect/`), correction and export (`corrected/me_chibi.glb`, `me_chibi_120mm.stl`, `.blend`), check renders (`inspect_corrected/`). |
| `morpho/` | **Current figure** (v4, modelled part by part, `ai/morpho/cast/gen5.py`): `model/gen5_jack.glb` (web), `model/gen5_jack_120mm.stl.zip` (print, 120 mm, closed); `renders/`: `drawing_model_triposr.png` (each drawing, the model and TripoSR's head at the same angle), `turnaround.png`, `closeups.png`, `redrawn_views.png` (the tilted drawings redrawn at the right angle). |

Reproduce the AI path with `run.sh` (see LEGACY.md § 2b). Lessons are in LOG.md, generation 5.

**v2 (colour and finish, at the owner's request: "darker like the references, hair and face look like glass, should be
soft like real figurines")**: the baked texture was already dark (median L 4 on the texture); the renders were washed
out by the white studio (median L 42 vs 26 on the reference) and the satin specular turned black curls into grey
glass. `correct_mesh.py --finish figurine` (roughness 0.8, specular 0.15) and inspection at `--exposure -0.6`:
render median L 24.6, ΔE 23.8 → 19.4 (`ai/sweep.png`: A baseline, B exposure, C matte + exposure (kept), D darker).
Model: `ai/corrected_v2/`, renders `ai/inspect_v2/`, `ai/views_v2.png`, `ai/headcmp_v2.png`.

**v3 (task 2.44, 2026-12-24, every angle of the sheet)**: `bash run-morpho.sh OUT_DIR` reconciles the sheet (`src/views.json`), builds the figure with
`ai/morpho/cast/gen5.py`, measures it on five views and exports it. Mean outline 0.939, skin 0.762. Replaced by v4.

**v4 (task 2.45, 2026-12-24, true angles)**: same command. `src/marks.json` holds the landmarks that give each drawing's real angle; the head comes from its own outlines, the relief of the brow
and sockets from TripoSR (`cast/gen5.json`, `relief`). Mean outline 0.955. Files in `morpho/`, committed at the owner's request (2026-12-25).
Lessons: `../../LOG.md` (last entries) and `../../DIAGNOSIS.md`.
