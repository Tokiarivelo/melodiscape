#!/usr/bin/env bash
# Generation 4 (Dr. Doom, AI path), exact pipeline. Run from .kiro/skills/chibi-figure.
# Setup (TripoSR clone, ~/.venvs/tsr, ~/.venvs/bpy, network hosts): SKILL.md § 1 and § 2b.
set -euo pipefail
R=references/gen4-doom-ai; OUT=${1:-/tmp/doom}
mkdir -p "$OUT"
# 1. cut-out: src/doom_ref.jpg is the product render cropped, resized to 1000 px tall, overlaid text inpainted;
#    src/doom_ref_cut.png = rembg OR distance to the navy background (per-row estimate from the border pixels that
#    match it), 9x9 opening, largest component, below 80 % height only rembg or the green cloth (floor and captions).
#    Recipe in SKILL.md § 2b step 1 (dark backgrounds).
# 4. generate
TRIPOSR_DIR=${TRIPOSR_DIR:-~/src/TripoSR} ~/.venvs/tsr/bin/python ai/run_tripo.py $R/src/doom_ref_cut.png "$OUT/gen" --res 256
# 5. inspect
~/.venvs/bpy/bin/python ai/inspect_mesh.py "$OUT/gen/raw.obj" "$OUT/inspect" --ref $R/src/doom_ref.jpg --samples 48 --res 640
# 6. correct: green cloth (hood, cape, tunic) at Lab hue 136, wider window (no skin on this figure)
~/.venvs/bpy/bin/python ai/correct_mesh.py "$OUT/inspect" $R/src/doom_ref_cut.png "$OUT/corrected" --cloth-hue 136 \
  --cloth-tol 18 --cloth-chroma 15 --name doom
# 7. verify
~/.venvs/bpy/bin/python ai/stl_check.py "$OUT/corrected/doom_120mm.stl"
~/.venvs/bpy/bin/python ai/inspect_mesh.py "$OUT/corrected/doom.glb" "$OUT/inspect_corrected" --ref $R/src/doom_ref.jpg --samples 48 --res 640
