#!/usr/bin/env bash
# Web build for a bundled PICO APK (16-pico-port 3.2), made exactly as the server makes it: the build stage of
# infra/docker/web.Dockerfile, then `.next/static` and `public/` (with pico-bundle.txt) copied into apps/web.
# Same commit + same Dockerfile = the same hashed files as the deployed server (design.md § Web build in the APK).
#   apps/pico/scripts/web-bundle-from-docker.sh   (from the repository root; `make pico-web-bundle-docker`)
set -euo pipefail

root=$(git rev-parse --show-toplevel)
cd "$root"
image=melodiscape-web-build:pico-bundle

DOCKER_BUILDKIT=1 docker build --quiet -f infra/docker/web.Dockerfile --target build -t "$image" . >/dev/null
container=$(docker create "$image")
trap 'docker rm -f "$container" >/dev/null' EXIT

rm -rf apps/web/.next/static
mkdir -p apps/web/.next
docker cp "$container:/repo/apps/web/.next/static" apps/web/.next/static
docker cp "$container:/repo/apps/web/public/pico-bundle.txt" apps/web/public/pico-bundle.txt
# public/ is the checkout's own (git-tracked); only the manifest comes from the build. Check both agree.
missing=0
while read -r hash path; do
  case "$path" in /_next/static/*) file="apps/web/.next/static/${path#/_next/static/}" ;; *) file="apps/web/public$path" ;; esac
  if [[ ! -f "$file" ]] || [[ "$(sha256sum "$file" | cut -d' ' -f1)" != "$hash" ]]; then
    echo "web-bundle-from-docker: $path differs from the build" >&2
    missing=$((missing + 1))
  fi
done < apps/web/public/pico-bundle.txt
[[ $missing -eq 0 ]] || { echo "web-bundle-from-docker: $missing files differ" >&2; exit 1; }
echo "web-bundle-from-docker: $(wc -l < apps/web/public/pico-bundle.txt) files ready in apps/web (.next/static, public)"
