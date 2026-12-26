"""Parts built in separate processes into one figure (the first file keeps the scene, its lights and its shots; from the others only the meshes it does not have yet).

~/.venvs/bpy/bin/python -m morpho.join HEAD.blend BODY.blend ... OUT.blend        (from ai/)
"""
import sys
from os.path import abspath

import bpy


def main():
    first, *others, out = map(abspath, sys.argv[1:])
    bpy.ops.wm.open_mainfile(filepath=first)
    have, col = {o.name for o in bpy.data.objects}, bpy.context.scene.collection
    for path in others:
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = [n for n in src.objects if n not in have]
        for o in dst.objects:
            if o and o.type == "MESH":
                col.objects.link(o)
                have.add(o.name)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=False)


if __name__ == "__main__":
    main()
