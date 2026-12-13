# Generation 4: hooded armoured villain (Dr. Doom), AI generator path

**Not MIT.** Dr. Doom is a licensed character (Marvel) and the reference is a commercial product render. This folder
is an internal reference for the `chibi-figure` skill, committed with everything at the user's request: the photo
(`src/doom_full.jpg`), the cut-outs, every generated file (`gen/tripo_256/`) and the final model (`model/`). Not
covered by the repository licence; do not redistribute. Generation 1 built the same character by hand from primitives
(`../gen1-doom/`): compare the two paths.

| Step | What ran | Result |
|---|---|---|
| 1. Photo | crop, resize, overlaid text inpainted; rembg OR navy-background distance (rembg alone lost the dark cape and left arm) | `src/doom_ref_cut.png`, `src/cut_check.png` |
| 2. Character sheet | `character.yaml` | cloth hue 136 (green) |
| 4. Generate | TripoSR, CPU, 87 s (model load 65 s) | 64 k verts, 129 k faces, 5 parts, 378 open edges |
| 5. Inspect | auto upright (0.946 vs 0.731), azimuth 90° | raw IoU 0.952, ΔE 27.1 |
| 6. Correct | repair, palette, cloth (40 % of vertices) ironed + folded, cleanup, projection 27 %, rubber, bake | `model/` |
| 7. Verify | `stl_check.py` | 0 non-manifold, 0 boundary, 74.3 × 76.5 × 120 mm |

Corrected: IoU 0.944, ΔE 25.8 (the photo is lit on a dark studio set, the renders on white: ΔE stays high).
Face mask, orange eyes, gold collar discs and buckle, belt, gauntlets and pedestal come back from the photo
projection; the back is invented.

Found on the way (in SKILL.md): the cut-out recipe for dark backgrounds; `--name` for the output files; touching
sheets merged by the STL (ironed cloth on the body) made 3 non-manifold edges → final cleanup re-closes them; cloth
detection on mesh-smoothed colours. Limits: dark patches on the back of the cape (generator geometry dents), fist tip
clipped by the photo edge, soft rivets.
