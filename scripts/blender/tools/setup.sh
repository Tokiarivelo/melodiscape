#!/usr/bin/env bash
# Once per machine (a few minutes, about 500 MB): Blender as a python module, and the packer and bundler, all outside the repository.
set -eu
. "$(dirname "$0")/env.sh"
[ -x "$PY" ] || { uv venv -p 3.13 "$HOME/.venvs/bpy" && uv pip install -p "$PY" bpy numpy pillow scikit-image; }
[ -x "$ESBUILD" ] || npm i --silent --prefix "$WORK/node" @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer esbuild
"$PY" -c 'import bpy; print("blender", bpy.app.version_string)'
"$ESBUILD" --version
node -e 'require("playwright"); console.log("playwright ok")'
