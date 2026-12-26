#!/usr/bin/env bash
# Builds models side by side (four at once) into $WORK/out:   run.sh build_hamlet village_well village_chapel
. "$(dirname "$0")/env.sh"; cd "$REPO"
export SCRIPT="scripts/blender/${1%.py}.py"; shift
printf '%s\n' "$@" | xargs -P"${JOBS:-4}" -I{} sh -c 'timeout "${LIMIT:-110}" "$PY" -W ignore "$SCRIPT" --out "$WORK/out" --only {} 2>&1 | grep -E "triangles|Error|line " | tail -4 || true; [ -f "$WORK/out/{}.glb" ] || echo "MISSING {}: stopped or failed"'
