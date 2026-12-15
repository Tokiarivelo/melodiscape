"""Collapse-decimate a GLB to about N faces (bpy). raw.glb stays untouched.

~/.venvs/bpy/bin/python pipeline/engines/decimate.py IN.glb OUT.glb N
"""

import sys

import bpy  # noqa: I001  (bpy before bmesh)
import bmesh


def main() -> None:
    src, dst, target = sys.argv[1], sys.argv[2], int(sys.argv[3])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        # Weld exact duplicates (harmless when the importer already did it).
        bm = bmesh.new()
        bm.from_mesh(o.data)
        nv = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        print(f"{o.name}: welded {nv} -> {len(bm.verts)} vertices")
        bm.to_mesh(o.data)
        bm.free()
        n = len(o.data.polygons)
        m = o.modifiers.new("decimate", "DECIMATE")
        m.ratio = min(1.0, target / max(n, 1))
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier="decimate")
        print(f"{o.name}: {n} -> {len(o.data.polygons)} faces")
        # Flat faces make the glTF exporter split every vertex (3 a face): the file triples and the inspection
        # counts each triangle as a loose part. Smooth shading keeps the vertices shared.
        o.data.shade_smooth()
    bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB")


if __name__ == "__main__":
    main()
