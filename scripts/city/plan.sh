#!/usr/bin/env bash
# The plan of a city seen from above, as a picture, and its figures:   scripts/city/plan.sh OUT.png [SEED] [TEMPLATE]
. "$(dirname "$0")/../blender/tools/env.sh"; cd "$REPO"
"$ESBUILD" scripts/city/plan-picture.ts --bundle --platform=node --format=cjs --alias:@=./apps/web/src --outfile="$WORK/plan-picture.cjs" --log-level=error || exit 1
node "$WORK/plan-picture.cjs" "$@" || exit 1
node -e 'const {chromium}=require("playwright");(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1600,height:1600}});await p.goto("file://"+require("path").resolve(process.argv[1].replace(/\.png$/,".svg")));await p.screenshot({path:process.argv[1]});await b.close()})()' "$1"
