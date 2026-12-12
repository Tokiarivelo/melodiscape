"""Printability check of an STL: merge coincident vertices, count non-manifold and boundary edges, size in mm.

~/.venvs/bpy/bin/python stl_check.py model.stl
"""
import sys, bpy, bmesh
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=sys.argv[-1])
ob = bpy.context.scene.objects[0]
bm = bmesh.new(); bm.from_mesh(ob.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
nm = sum(1 for e in bm.edges if not e.is_manifold); bd = sum(1 for e in bm.edges if e.is_boundary)
dims = ob.dimensions
print("STL faces %d, non-manifold %d, boundary %d, size mm %.1f x %.1f x %.1f, volume ok %s" % (
    len(bm.faces), nm, bd, dims.x, dims.y, dims.z, bm.calc_volume() > 0))
