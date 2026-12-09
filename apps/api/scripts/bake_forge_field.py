"""Bake a sculpt object of the music forge (spec 18 task 1.2) from its authored GLB.

Usage: uv run python scripts/bake_forge_field.py <model.glb> <out dir> [--size 96] [--regions 96]

Writes `<out dir>/field.bin` (RGBA8 volume, x fastest) and `<out dir>/field.json` (size, bounds, block, regions).
Both are generated files: never edit or read them by hand, bake again.
"""

import argparse
import json
import time
from pathlib import Path

from music_world.forge.domain.field_bake import bake_field, world_triangles
from music_world.models.domain.glb import read_glb


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--size", type=int, default=96)
    parser.add_argument("--regions", type=int, default=96)
    args = parser.parse_args()
    started = time.perf_counter()
    tris = world_triangles(read_glb(args.model.read_bytes()))
    baked = bake_field(tris, size=args.size, regions=args.regions)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "field.bin").write_bytes(baked.volume.tobytes())
    meta = {**baked.meta, "source": args.model.name}
    (args.out / "field.json").write_text(json.dumps(meta, separators=(",", ":")) + "\n")
    took = time.perf_counter() - started
    print(f"{args.model.name}: {meta['size']} voxels, {len(meta['regions'])} regions, {took:.1f} s")


if __name__ == "__main__":
    main()
