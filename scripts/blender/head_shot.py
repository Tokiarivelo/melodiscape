"""Close-up shots of a forge figurine's head, to judge faces (development helper, like `preview_models.py`).

    ~/.venvs/bpy/bin/python scripts/blender/head_shot.py <model.glb> <out_prefix> [--z 0.72] [--span 0.4]

Writes `<out_prefix>-front.png` and `<out_prefix>-q.png` (three-quarter). Workbench renderer, vertex colours.
"""

from __future__ import annotations

import argparse
import sys

import bpy
from mathutils import Vector


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("glb")
    ap.add_argument("out")
    ap.add_argument("--z", type=float, default=0.72)
    ap.add_argument("--span", type=float, default=0.4)
    ap.add_argument("--size", type=int, default=560)
    args = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=args.glb)
    scene = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = args.span
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "VERTEX"
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.05, 0.2, 0.32)
    target = Vector((0.0, 0.0, args.z))
    for name, direction in (("front", Vector((0.0, -1.0, 0.0))), ("q", Vector((0.7, -1.0, 0.25)))):
        cam.location = target + direction.normalized() * 3.0
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{args.out}-{name}.png"
        bpy.ops.render.render(write_still=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
