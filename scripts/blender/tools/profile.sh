#!/usr/bin/env bash
# Where the time of a slow build goes:   profile.sh build_legends castle
. "$(dirname "$0")/env.sh"; cd "$REPO"
"$PY" -W ignore -m cProfile -o "$WORK/p.prof" "scripts/blender/${1%.py}.py" --out "$WORK/out" --only "$2" 2>&1 | tail -4
python3 -c "import pstats; pstats.Stats('$WORK/p.prof').sort_stats('cumtime').print_stats(28)" | tail -34 | cut -c1-130
