#!/usr/bin/env bash
# Generation 4 (Dr. Doom, AI path), exact pipeline. Run from .kiro/skills/chibi-figure.
# Setup (TripoSR clone, ~/.venvs/tsr, ~/.venvs/bpy, network hosts): SKILL.md § 1 and LEGACY.md § 2b.
set -euo pipefail
R=references/gen4-doom-ai; OUT=${1:-/tmp/doom}
mkdir -p "$OUT"
# 1. cut-out: crop, resize, inpaint the overlaid captions, rembg OR distance to the navy background, green cloth kept
#    near the floor. Writes $OUT/src/doom_ref.jpg (the --ref), doom_ref_cut.png, doom_ref_check.png (look at it).
~/.venvs/bpy/bin/python ai/cutout.py $R/src/doom_full.jpg "$OUT/src" --name doom --crop 300,60,2420,3500 \
  --erase 1200,3240,1600,3460 --keep-hue 136
CUT="$OUT/src/doom_ref_cut.png"; REF="$OUT/src/doom_ref.jpg"
# 4. generate
TRIPOSR_DIR=${TRIPOSR_DIR:-~/src/TripoSR} ~/.venvs/tsr/bin/python ai/run_tripo.py "$CUT" "$OUT/gen" --res 256 --device ${DEVICE:-auto}
# 5. inspect
~/.venvs/bpy/bin/python ai/inspect_mesh.py "$OUT/gen/raw.obj" "$OUT/inspect" --ref "$REF" --samples 48 --res 640
# 6. correct: green cloth (hood, cape, tunic) at Lab hue 136, wider window (no skin on this figure)
~/.venvs/bpy/bin/python ai/correct_mesh.py "$OUT/inspect" "$CUT" "$OUT/corrected" --cloth-hue 136 \
  --cloth-tol 18 --cloth-chroma 15 --name doom
# 7. verify
~/.venvs/bpy/bin/python ai/stl_check.py "$OUT/corrected/doom_120mm.stl"
~/.venvs/bpy/bin/python ai/inspect_mesh.py "$OUT/corrected/doom.glb" "$OUT/inspect_corrected" --ref "$REF" --samples 48 --res 640
