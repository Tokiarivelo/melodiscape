#!/usr/bin/env bash
# Generation 3 (Thor), exact pipeline. Run from .kiro/skills/chibi-figure; the reference photo is src/thor_ref.jpg.
# Setup (TripoSR clone, ~/.venvs/tsr, ~/.venvs/bpy, network hosts): SKILL.md § 1 and LEGACY.md § 2b.
set -euo pipefail
PHOTO=${1:?reference photo (jpg/png)}; OUT=${2:-/tmp/thor}
mkdir -p "$OUT"
# 1. cut-out (white background: rembg OR distance to the white; no caption, no crop)
~/.venvs/bpy/bin/python ai/cutout.py "$PHOTO" "$OUT/src" --name thor
CUT="$OUT/src/thor_ref_cut.png"; PHOTO="$OUT/src/thor_ref.jpg"
# 2. character sheet: references/gen3-thor/character.yaml (written by hand before generating)
# 4. generate (raw files are never edited)
TRIPOSR_DIR=${TRIPOSR_DIR:-~/src/TripoSR} ~/.venvs/tsr/bin/python ai/run_tripo.py "$CUT" "$OUT/gen" --res 256 --device ${DEVICE:-auto}
# 5. inspect: orientation, reference camera, report, sheet, oriented.ply
~/.venvs/bpy/bin/python ai/inspect_mesh.py "$OUT/gen/raw.obj" "$OUT/inspect" --ref "$PHOTO" --samples 48 --res 640
# 6. correct: repair, smoothing, photo palette, cape ironed + folded (red, Lab hue 35), projection, rubber finish, bake
~/.venvs/bpy/bin/python ai/correct_mesh.py "$OUT/inspect" "$CUT" "$OUT/corrected" --finish rubber --smooth 4 --cloth-hue 35 --name thor
# 7. verify
~/.venvs/bpy/bin/python ai/stl_check.py "$OUT/corrected/thor_120mm.stl"
~/.venvs/bpy/bin/python ai/inspect_mesh.py "$OUT/corrected/thor.glb" "$OUT/inspect_corrected" --ref "$PHOTO" --samples 48 --res 640
