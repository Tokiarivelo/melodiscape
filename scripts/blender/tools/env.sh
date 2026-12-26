# Where the tools are and where the unfinished models go. Source it, or let the scripts beside it do so.
#   WORK     scratch folder, outside the repository (default: /tmp/mw-models): out/ = models as built, pk/ = models packed
#   PY       python with bpy 5 (default ~/.venvs/bpy)          ESBUILD, NODE_PATH, PACK_MODULES   set by setup.sh in $WORK/node
REPO="$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)"
export REPO WORK="${WORK:-/tmp/mw-models}"
export PY="${PY:-$HOME/.venvs/bpy/bin/python}"
export PACK_MODULES="${PACK_MODULES:-$WORK/node/node_modules}"
export ESBUILD="${ESBUILD:-$PACK_MODULES/.bin/esbuild}"
export NODE_PATH="$PACK_MODULES:$(npm root -g)"
mkdir -p "$WORK/out" "$WORK/pk"
