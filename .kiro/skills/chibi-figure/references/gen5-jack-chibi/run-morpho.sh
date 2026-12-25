#!/usr/bin/env bash
# The whole path of SKILL.md § 2 for this chibi: sheet reconciled, built, measured on every angle, exported.
#   bash run-morpho.sh OUT_DIR          (about 6 minutes on 4 cores, 16 GB, no GPU)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "${1:?output folder}"
out=$(cd "$1" && pwd)
py=${BPY_PYTHON:-$HOME/.venvs/bpy/bin/python}
sheet=$here/src/sheet.png
cd "$here/../../ai"

$py -m morpho.panels "$here/src/views.json" "$out/panels"
$py -m morpho.tilt "$out/panels" --marks "$here/src/marks.json" --who gen5          # which drawings are tilted; boards and lineup ask for it
$py -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').crop((0, 0, 611, 1286)).save(sys.argv[2])" "$sheet" "$out/figure.png"

$py -m morpho.cast.gen5 "$sheet" "$out/head.blend" --panels "$out/panels" --parts head,hair & a=$!
$py -m morpho.cast.gen5 "$sheet" "$out/body.blend" --panels "$out/panels" --parts shirt,arms,legs & b=$!
wait $a; wait $b
$py -m morpho.join "$out/head.blend" "$out/body.blend" "$out/figure.blend"

$py -m morpho.posefit "$out/figure.blend" "$out/figure.png" --who gen5 --panels "$out/panels"
$py -m morpho.boards "$out/figure.blend" "$out/panels" "$out/board.png" --who gen5 --hero "$out/figure.png" --marks "$here/src/marks.json"
# next round: python -m morpho.calibrate "$out/board.json" morpho/cast/gen5.json --only hair --gain 0.6, then run again

# the relief borrowed from TripoSR is already in gen5.json; to learn it again (needs huggingface.co, LEGACY.md § 2b): run_tripo.py on the head cut-outs, morpho.prior, morpho.prior --teach

$py -m morpho.lineup "$out/figure.blend" "$out/panels" "$out/lineup" --who gen5 --marks "$here/src/marks.json"
$py -m morpho.render "$out/figure.blend" "$out/turnaround.png" --shots front,quarter,side,back --res 1400 --samples 32
$py -m morpho.render "$out/figure.blend" "$out/heads.png" --shots head,head_side,head_back,head_quarter_r --res 900 --samples 32
$py -m morpho.render "$out/figure.blend" "$out/closeups.png" --shots face,ear,arms,shoes --res 900 --samples 24
$py -m morpho.cast.gen5 "$sheet" "$out/web.blend" --panels "$out/panels" --curls 0.17 --fine 0.75
$py -m morpho.export "$out/web.blend" "$out/gen5_jack.glb" --decimate 0.13
$py -m morpho.export "$out/figure.blend" "$out/gen5_jack_120mm.stl" --height-mm 120
