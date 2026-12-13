# Generation 2 reference — star-spangled shield hero, smooth vinyl chibi (Captain America)

Reference output of the `chibi-figure` skill in the **smooth vinyl** style (§ 4c of `../../SKILL.md`; the generation
log is § 7). Kept so later vinyl chibis reuse the face/mask recipe, the build and the renders.

**Licence:** this folder is **not** covered by the repository's MIT licence. The character is the property of its
rights holders; this is non-commercial fan art kept only as a modelling reference. Do not ship it in the app, sell it
or reuse the character design. The third-party product photo used as reference is not stored here.

## Contents

| Path | What |
|---|---|
| `build.py` | Final (V3) script: `~/.venvs/bpy/bin/python build.py --out out --views ref,front,face,ear --samples 48 --res 720 [--export]`; `FIT_REF=photo.jpg` fits the `ref` camera to a reference photo |
| `model/chibi.glb` | V3 model with colours (fused body, crisp mask shell, emblem, eyes, wings, shield) |
| `model/chibi.blend` | V3 Blender scene (white studio, shadow catcher, cameras) |
| `model/chibi.stl.zip` | V3 printable STL (unzip, 99 MB) |
| `renders/` | V3 Cycles renders: ref (product-shot angle), front, fl, face, ear, legs, back, bl, br; `sheet.png`; `face_history.png` (face V1 → V2 → V3); `ref_rgba.png` (alpha, for `score.py`) |
| `history/v1` | V1 renders and script: assembled primitives (user: "loose parts", "the face is not the same") |
| `history/v2` | V2 renders and script: fused body, added cheeks (jowls over the mask), mask fused with the skin (pink fringe) |
| `history/build_v3a.py`, `build_v3b.py` | Intermediate V3 scripts (inflated-skin mask with a Y-prism opening, before the radial cut and real ears) |

## What changed from V2 to V3 (the likeness fixes)

- Skin = head ball + lower-face volume, fused; the mask is that skin inflated by 0.035 and stays a separate shell.
- Face opening cut with `radial_wedge`: even rim, continuous across the nose, climbing over the ears.
- Eye windows smaller than the eyes, cut through the skin too, a black socket behind; near-black eyes.
- Ears from `K.ear`: a disc with a hollow and an inner fold, its root fused into the head.
- Scripts in `history/` still point at the original scratch paths; `build.py` finds `chibi_kit` two folders up.
