#!/usr/bin/env bash
# Generation 5, AI path: the user's chibi figurine sheet (made with an image generator from the selfie) -> 3D.
# Run from .kiro/skills/chibi-figure. TripoSR clone in $TRIPOSR_DIR (default ~/src/TripoSR), DEVICE=cuda for a GPU.
set -euo pipefail
R=references/gen5-jack-chibi; OUT=${1:-/tmp/jack}
mkdir -p "$OUT"
~/.venvs/bpy/bin/python ai/cutout.py $R/src/sheet.png "$OUT/src" --name me --crop 0,0,612,1286
CUT="$OUT/src/me_ref_cut.png"; REF="$OUT/src/me_ref.jpg"
TRIPOSR_DIR=${TRIPOSR_DIR:-~/src/TripoSR} ~/.venvs/tsr/bin/python ai/run_tripo.py "$CUT" "$OUT/gen" --res 256 --device ${DEVICE:-auto}
~/.venvs/bpy/bin/python ai/inspect_mesh.py "$OUT/gen/raw.obj" "$OUT/inspect" --ref "$REF" --samples 48 --res 640
~/.venvs/bpy/bin/python ai/correct_mesh.py "$OUT/inspect" "$CUT" "$OUT/corrected" --name me_chibi --finish figurine
~/.venvs/bpy/bin/python ai/stl_check.py "$OUT/corrected/me_chibi_120mm.stl"
~/.venvs/bpy/bin/python ai/inspect_mesh.py "$OUT/corrected/me_chibi.glb" "$OUT/inspect_corrected" --ref "$REF" --samples 48 --res 640 --exposure -0.6
