#!/usr/bin/env bash
# Packs built models (about a fifth of the size, nothing lost to the eye) and puts them in the app:   ship.sh village_well village_chapel
. "$(dirname "$0")/env.sh"; cd "$REPO"
for n in "$@"; do cp "$WORK/out/$n.glb" "$WORK/pk/"; done
printf '%s\n' "$@" | xargs -P4 -I{} sh -c 'node scripts/blender/pack/pack.mjs "$PACK_MODULES" "$WORK/pk/{}.glb" | tail -1 | sed "s#.*/pk/##"'
for n in "$@"; do
  size=$(stat -c %s "$WORK/pk/$n.glb")
  [ "$size" -le $((4 * 1024 * 1024)) ] && cp "$WORK/pk/$n.glb" apps/web/public/models/ || echo "NOT SHIPPED $n: $size bytes, the limit is 4 MiB (asset-budget.test.ts)"
done
node scripts/blender/lods/build.mjs "$@" | tail -"$(($# + 1))" # lighter lists for the distance (NAME.lod), always made again with the model
