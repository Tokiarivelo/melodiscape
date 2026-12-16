"""Put a head built by build_head.py on a generated body: scale it to the body's head height, place it on the body's
head, cut the body's own head off under the chin and close the cut, export GLB / STL / blend.

~/.venvs/bpy/bin/python join_head.py BODY.glb HEAD.ply OUT_DIR --chin-share 0.374 [--rot-z 90] [--cut 1.06]
    [--name boy]
--chin-share: chin height as a share of the body from the top (correct_mesh.py's chin_share_from_top): the head's
hair top -> chin (1 head unit) becomes that share of the body's height.
--rot-z: the body's face azimuth (0 = facing -Y, 90 = facing +X); the head is turned to it.
--cut: the body is cut at this many head heights under the hair top (1.06: just under the chin, above the
collar); the head's neck goes on down into the body, so the cut is hidden inside the collar.
The head is placed on the body's head: same centre across, same mid-depth of the skull (rows 0.35-0.6 of the head).
Two closed shells (body, head) in one STL: slicers print the overlap as one volume.
"""
import argparse
import math
import os
import sys

import bpy  # noqa: F401  (before bmesh)
import bmesh
import numpy as np
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("body")
ap.add_argument("head")
ap.add_argument("out")
ap.add_argument("--chin-share", type=float, required=True)
ap.add_argument("--rot-z", type=float, default=90.0)
ap.add_argument("--cut", type=float, default=1.06)
ap.add_argument("--name", default="figure")
ap.add_argument("--height-mm", type=float, default=120.0)
a = ap.parse_args(argv)
os.makedirs(a.out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a.body)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
body = bpy.context.view_layer.objects.active
body.name = "body"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
co = np.array([v.co[:] for v in body.data.vertices])
zmax, zmin = co[:, 2].max(), co[:, 2].min()
hh = a.chin_share * (zmax - zmin)
zchin = zmax - hh

bpy.ops.wm.ply_import(filepath=a.head)
head = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
head.name = "head"
hco = np.array([v.co[:] for v in head.data.vertices])
# turn the head (built facing +X) to the body's face azimuth, scale to head height, chin on the chin row
rz = math.radians(a.rot_z - 90.0)
R = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
fwd = R @ np.array([1.0, 0, 0])
side = R @ np.array([0, 1.0, 0])
hco_w = (hco @ R.T) * hh
hco_w[:, 2] += zchin


def band(c, z0, z1):
    return c[(c[:, 2] > z0) & (c[:, 2] < z1)]


zb0, zb1 = zmax - 0.6 * hh, zmax - 0.35 * hh
bb, hb = band(co, zb0, zb1), band(hco_w, zb0, zb1)
off = np.zeros(3)
for axis in (fwd, side):
    pb, ph = bb @ axis, hb @ axis
    off += axis * (((pb.max() + pb.min()) / 2) - ((ph.max() + ph.min()) / 2))
hco_w += off
for v, c in zip(head.data.vertices, hco_w):
    v.co = c
head.data.update()

# cut the body under the chin and close the cut
zcut = zmax - a.cut * hh
bm = bmesh.new()
bm.from_mesh(body.data)
# the GLB importer splits vertices at UV seams: weld them first (UVs are per corner, they stay)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, zcut), plane_no=(0, 0, 1), clear_outer=True)
edges = [e for e in bm.edges if e.is_boundary]
if edges:
    bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bm.normal_update()
bm.to_mesh(body.data)
bm.free()
body.data.update()

# head material: its vertex colours
m = bpy.data.materials.new("head_skin")
m.use_nodes = True
bs = m.node_tree.nodes["Principled BSDF"]
ca = m.node_tree.nodes.new("ShaderNodeVertexColor")
ca.layer_name = head.data.color_attributes[0].name
m.node_tree.links.new(ca.outputs["Color"], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.8
bs.inputs["Specular IOR Level"].default_value = 0.15
head.data.materials.clear()
head.data.materials.append(m)
for o in (head, body):
    for p in o.data.polygons:
        p.use_smooth = True

stem = os.path.join(a.out, a.name)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=stem + ".glb", export_format="GLB", use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=stem + ".blend")
# STL in mm: both shells, the figure's height scaled to --height-mm, base at z = 0
s = a.height_mm / (zmax - zmin)
for o in (head, body):
    o.matrix_world = Matrix.Diagonal((s, s, s, 1.0)) @ Matrix.Translation((0, 0, -zmin))
bpy.ops.wm.stl_export(filepath=stem + "_%dmm.stl" % round(a.height_mm), export_selected_objects=True, apply_modifiers=True)
print("head height %.4f, chin z %.4f, cut z %.4f, head offset %s" % (hh, zchin, zcut, np.round(off, 4).tolist()))
