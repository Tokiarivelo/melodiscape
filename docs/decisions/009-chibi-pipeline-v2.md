# 009. Chibi pipeline v2: multi-view reconstruction, identity lock, modular corrections
**Date:** 2026-12-15 · **Status:** Accepted
## Context
Eight chibi generations used TripoSR (one view, marching cubes at 256³ over the whole body) and `ai/correct_mesh.py`
(1,979 lines, 58 options run in one fixed order, no tests). 46 of the options compensate for missing input: 30 for
the single view (profile, fill, taper, torso and neck fits, panel projections), 9 for the grid resolution (curls,
ears, cloth ironing, despeckle), 7 for lighting drawn into the references (skin evening, palette, hair lightness).
Since generation 6 the same defects remain: dark collar line, nape and back collar, curls as bumps, flat pale ears,
guessed legs and shoes. Automatic metrics passed defects a person saw (IoU noise floor ~0.94; the board samples three
profile rows).
## Decision
- Fix the input, not the output: a multi-view engine receives front, side and back views; the head may be generated
  alone at the same grid for 3–4× the detail.
- Engines are adapters, chosen by a bench on the same references and QA. Candidates, from their documentation
  (2026-12-15): Tripo multiview API (2–4 labelled views, front required, credits), TRELLIS image-large
  (`run_multi_image`, MIT, CUDA), Hunyuan3D-2mv (front/left/back/right, Tencent community licence excluding the EU,
  the UK and South Korea; allowed for this owner), Meshy multi-image (1–4 images, credits). TRELLIS.2 documents a
  single image only: a candidate for heads, not for multi-view.
- This laptop (GTX 960M 2 GB, 15 GB RAM, 6 GB free disk) runs only TripoSR; Hunyuan3D-2mv's turbo checkpoint alone
  is 4.93 GB. Multi-view runs go to a free remote route first; the Tripo key only if that fails (owner).
- `character_identity.json` (JSON Schema) is the shared reference; parts are locked after the owner's verdict.
- Corrections become Blender modules with region masks; QA renders 8 views plus every reference view and flags
  regressions against the previous run.
- The existing scripts stay until the new path wins on several reference characters.
## Consequences
Generations depend on a remote GPU or API for the reconstruction step. Reference sheets must be orthographic, at one
scale, with flat lighting. Personal likeness data stays out of the repository; the versioned bench uses the licensed
Thor and Doom references already committed at the owner's request.

Bench 1 (2026-12-15, Doom, front + back views): the free route works. The official `tencent/Hunyuan3D-2mv` Space
returned a shape in 3.4 s of GPU (minutes in the queue), with the hood peak, the cape folds and a sharper mask that
TripoSR misses; silhouette IoU is level (front 0.927 vs 0.951, back 0.892 vs 0.882). Its textured endpoint fails, so
colour is our job (photo projection). Engine choice waits for the owner's verdict and a second character.

Owner verdict (2026-12-15): Hunyuan3D-2mv through the Space is the engine. Colour is projected from the reference
photos at the cameras the QA fits (`paint_views.py`); surfaces no photo sees take their part from the TripoSR mesh
(aligned by ICP) and their shade from the photos. Method guide: `.kiro/skills/chibi-figure/METHOD.md`.
