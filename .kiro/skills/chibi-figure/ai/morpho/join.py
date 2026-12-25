"""Parts built in separate processes into one figure (the first file keeps the scene and its shots).

~/.venvs/bpy/bin/python -m morpho.join HEAD.blend BODY.blend ... OUT.blend        (from ai/)
"""
import sys

import bpy


def main():
    first, *others, out = sys.argv[1:]
    bpy.ops.wm.open_mainfile(filepath=first)
    col = bpy.context.scene.collection
    for path in others:
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o and o.name not in col.objects:
                col.objects.link(o)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=False)


if __name__ == "__main__":
    main()
