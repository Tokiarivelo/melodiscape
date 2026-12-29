#!/usr/bin/env bash
# Packs the running gear of the vehicles a song builds and puts it where the making reads it:   ship_mechanics.sh mech_saloon mech_van
. "$(dirname "$0")/env.sh"; cd "$REPO"
for n in "$@"; do cp "$WORK/out/$n.glb" "$WORK/pk/"; done
printf '%s\n' "$@" | xargs -P4 -I{} sh -c 'node scripts/blender/pack/pack.mjs "$PACK_MODULES" "$WORK/pk/{}.glb" | tail -1 | sed "s#.*/pk/##"'
for n in "$@"; do cp "$WORK/pk/$n.glb" apps/web/public/making/; done
