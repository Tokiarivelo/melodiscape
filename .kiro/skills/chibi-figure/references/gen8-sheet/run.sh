#!/usr/bin/env bash
# Generation 8, v4: the toddler view sheet -> printable, textured figurine (private likeness, see README.md).
# Run from .kiro/skills/chibi-figure:  bash references/gen8-sheet/run.sh [OUT] [extra correct_mesh.py options]
# Default: starts from the committed raw TripoSR mesh (raw/oriented.ply), ~1 min of correction + ~5 min of renders.
# FRESH=1 regenerates the raw mesh with TripoSR first (TRIPOSR_DIR clone, ~40 s on a free CPU, 10 min when swapping).
set -euo pipefail
R=references/gen8-sheet; OUT=${1:-/tmp/gen8}; shift || true
PY=~/.venvs/bpy/bin/python
mkdir -p "$OUT/src"

# 1. cut-outs: the full-body figurine, then each head panel on white (crops in sheet pixels, 1312 x 1199)
$PY ai/cutout.py $R/src/sheet.png "$OUT/src" --name boy --crop 40,0,612,1199
$PY ai/cutout.py $R/src/sheet.png "$OUT/src" --name face --crop 624,82,957,541 --height 0
$PY ai/cutout.py $R/src/sheet.png "$OUT/src" --name profile --crop 975,82,1295,541 --height 0
$PY ai/cutout.py $R/src/sheet.png "$OUT/src" --name back --crop 624,612,957,1087 --height 0
$PY ai/cutout.py $R/src/sheet.png "$OUT/src" --name threeq --crop 975,615,1295,1087 --height 0
S="$OUT/src"

# 1b. grid sheet (every generation): the panels at one head height on one set of landmark lines, rows measured
$PY ai/grid_sheet.py "$OUT/grid" --panel face="$S/face_ref.jpg" --panel profile="$S/profile_ref.jpg" \
  --panel face_figurine="$S/boy_ref.jpg@8,376" --panel threeq="$S/threeq_ref.jpg@3,340" \
  --panel back="$S/back_ref.jpg@3,340" --height 500

# 2. raw shape: committed, or regenerated
if [ "${FRESH:-0}" = 1 ]; then
  TRIPOSR_DIR=${TRIPOSR_DIR:-~/src/TripoSR} ~/.venvs/tsr/bin/python ai/run_tripo.py "$S/boy_ref_cut.png" "$OUT/gen" \
    --res 256 --device "${DEVICE:-auto}"
  $PY ai/inspect_mesh.py "$OUT/gen/raw.obj" "$OUT/inspect_raw" --ref "$S/boy_ref.jpg" --samples 48 --res 640
else
  mkdir -p "$OUT/inspect_raw" && cp $R/raw/oriented.ply $R/raw/report.json "$OUT/inspect_raw/"
fi

# 3. correction: generation 7's recipe (v2) + the v4 face fixes (last two lines)
$PY ai/correct_mesh.py "$OUT/inspect_raw" "$S/boy_ref_cut.png" "$OUT/v4" --name boy \
  --finish figurine --cloth-hue 36 --cloth-tol 6 --cloth-chroma 60 --skin-even 40 --proj-facing 0.35 \
  --profile "$S/profile_ref.jpg" --profile-rows 8,340 --profile-eye 225 --front-chin 375 \
  --profile-anchor head --fit-neck --chin-share 0.374 \
  --ear 190,252,55,80 --ear-move --ear-build --ear-flare 0.65 --proj-ears \
  --fill-face 2.5 --front-fit 233 --taper-front 233 --symmetrize 2 \
  --curls 0.013 --curl-depth 0.011 --plinth \
  --proj-profile --proj-back "$S/back_ref.jpg" --proj-max-rows 425,432 --proj-free-rows 350,300 \
  --neck-skin --fit-torso --profile-final \
  --front-rows 260:295,300:333,340:375 \
  --nose 233,295,45,0.005 --mouth 235,335,53,0.005 \
  --taper-panel "$S/face_ref_cut.png@3,340" --taper-max 1.2 --pf-sigma 4 --pf-band 1.5 \
  --part-smooth face=16,jaw=24,neck=10,body=4 "$@"

# 4. checks: printable STL, the sheet's panels next to the model, every angle; then the board on both axes:
#    axis_board.py "$S/face_ref.jpg" "$OUT/v4/cmp/face.png" 3 340 OUT.png (the face panel's measured rows are 2,356)
$PY ai/stl_check.py "$OUT/v4/boy_120mm.stl"
$PY ai/sheet_compare.py "$OUT/v4/boy.glb" "$OUT/v4/cmp" --rot-z 90 --chin-share 0.374 \
  --panel face="$S/face_ref.jpg",0,3,340 --panel profile="$S/profile_ref.jpg",90,8,340 \
  --panel back="$S/back_ref.jpg",180,3,340 --panel threeq="$S/threeq_ref.jpg",35,3,340
$PY ai/qa_views.py "$OUT/v4/boy.glb" "$OUT/v4/qa" --front-az 0 --normalize --ref face="$S/boy_ref_cut.png"@0 --exposure -1.0
echo "done: $OUT/v4 (boy.glb, boy_120mm.stl, boy.blend, cmp/compare.png, qa/sheet.png)"
