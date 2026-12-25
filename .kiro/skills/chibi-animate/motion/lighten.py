"""A lighter copy of a figure's GLB, for animation (needs bpy; the rest of this package does not).

~/.venvs/bpy/bin/python -m motion.lighten IN.glb OUT.glb [--ratio 0.28]      (from .kiro/skills/chibi-animate/)
"""
import argparse

import bpy


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--ratio", type=float, default=0.28)
    ap.add_argument("--least", type=int, default=10000, help="parts with fewer points stay whole")
    ap.add_argument("--keep", default="", help="parts whose drawing lives on flat ground, with their own share: prop_wheel=0.5,top_emblem=1")
    a = ap.parse_args()
    own = {k: float(v) for k, v in (x.split("=") for x in a.keep.split(",") if x)}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a.src, merge_vertices=True)
    n0 = n1 = 0
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        n = len(o.data.vertices)
        keep = 1.0 if n < a.least else max(a.ratio, min(2500, a.least) / n)                        # small things keep their points: a medal's red centre is flat, the decimation would eat it with its colour
        if o.name.startswith(("head", "eye")):
            keep = max(keep, min(1, 1.5 * a.ratio))                                    # the face's colour lives on its vertices
        keep = max(keep, own.get(o.name.split(".")[0], 0))
        if keep < 1:
            o.modifiers.new("d", "DECIMATE").ratio = keep
        n0, n1 = n0 + n, n1 + n * keep
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_apply=True, use_selection=True, export_vertex_color="MATERIAL", export_texcoords=False, export_animations=False)
    print("%d -> about %d vertices" % (n0, n1))


if __name__ == "__main__":
    main()
