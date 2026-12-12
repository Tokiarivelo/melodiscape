"""Step 5 of the method: inspect a generated mesh in Blender and report (never edits the raw file).

~/.venvs/bpy/bin/python inspect_mesh.py <mesh.glb|obj> <out_dir> --ref <reference image> [--height-mm 120]
- report.json / report.md: vertices, faces, loose parts, non-manifold and boundary edges, inconsistent normals,
  height and bounding box scaled to --height-mm, silhouette IoU against the reference at the fitted camera.
- renders: ref (fitted camera), front, fl, side, back, bl (white studio, vertex colours), sheet.png.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # chibi_kit, score
import bpy  # noqa: E402
import bmesh  # noqa: E402
import chibi_kit as K  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("mesh")
ap.add_argument("out")
ap.add_argument("--ref", required=True)
ap.add_argument("--height-mm", type=float, default=120.0)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--res", type=int, default=560)
ap.add_argument("--exposure", type=float, default=0.0, help="render exposure (white studio); negative = darker")
ap.add_argument("--roughness", type=float, default=None, help="override the roughness of every material (finish preview)")
ap.add_argument("--specular", type=float, default=None, help="override Specular IOR Level of every material")
ap.add_argument("--rot-z", type=float, default=None, help="force the yaw (deg) instead of fitting it")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(a.out, exist_ok=True)

K.new_scene()
if a.mesh.endswith((".glb", ".gltf")):
    bpy.ops.import_scene.gltf(filepath=a.mesh)
else:
    bpy.ops.wm.obj_import(filepath=a.mesh)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for c in list(ob.users_collection):
    if c != K.col:
        c.objects.unlink(ob)
if ob.name not in K.col.objects:
    K.col.objects.link(ob)

# ---- geometry report (before any change)
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.verts.ensure_lookup_table()
nonman = sum(1 for e in bm.edges if not e.is_manifold)
boundary = sum(1 for e in bm.edges if e.is_boundary)
wrong_norm = sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous)
# loose parts by flood fill over edges
seen, parts, sizes = set(), 0, []
for v in bm.verts:
    if v.index in seen:
        continue
    parts += 1
    stack, n = [v], 0
    seen.add(v.index)
    while stack:
        u = stack.pop()
        n += 1
        for e in u.link_edges:
            w = e.other_vert(u)
            if w.index not in seen:
                seen.add(w.index)
                stack.append(w)
    sizes.append(n)
bm.free()
me = ob.data
co = [ob.matrix_world @ v.co for v in me.vertices]
mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
ext = mx - mn

# ---- orientation: the tallest axis becomes Z, feet on z = 0, height scaled to ~3.4 scene units
axis = max(range(3), key=lambda i: ext[i])
if axis == 1:      # Y-up (glTF / TripoSR conventions) -> Z-up
    ob.matrix_world = Matrix.Rotation(math.radians(90), 4, "X") @ ob.matrix_world
elif axis == 0:
    ob.matrix_world = Matrix.Rotation(math.radians(90), 4, "Y") @ ob.matrix_world
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
co = [v.co for v in me.vertices]
mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
s = 3.4 / (mx.z - mn.z)
ctr = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
ob.matrix_world = Matrix.Scale(s, 4) @ Matrix.Translation(-ctr)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
mm_per_unit = a.height_mm / 3.4

# ---- vertex-colour material
m = bpy.data.materials.new("vcol")
m.use_nodes = True
nt = m.node_tree
p = nt.nodes["Principled BSDF"]
attr = nt.nodes.new("ShaderNodeVertexColor")
if me.color_attributes:
    attr.layer_name = me.color_attributes[0].name
    nt.links.new(attr.outputs["Color"], p.inputs["Base Color"])
p.inputs["Roughness"].default_value = 0.45
p.inputs["Coat Weight"].default_value = 0.2
if me.color_attributes:          # generated meshes carry vertex colours; authored ones keep their materials
    me.materials.clear()
    me.materials.append(m)
for poly in me.polygons:
    poly.use_smooth = True

K.studio_white()
bpy.context.scene.view_settings.exposure = a.exposure
for mt in bpy.data.materials:
    pn = mt.node_tree.nodes.get("Principled BSDF") if mt.use_nodes else None
    if pn is None:
        continue
    if a.roughness is not None:
        pn.inputs["Roughness"].default_value = a.roughness
        for l in list(pn.inputs["Roughness"].links):
            mt.node_tree.links.remove(l)
    if a.specular is not None:
        pn.inputs["Specular IOR Level"].default_value = a.specular
# ---- yaw: which way does the model face? fit_view over a full turn, keep the best silhouette
def flip():
    """Turn the model upside down about its mid-height (importers disagree on the up axis)."""
    ob.matrix_world = Matrix.Translation((0, 0, 3.4)) @ Matrix.Rotation(math.pi, 4, "X")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


if a.rot_z is None:
    loc, iou = K.fit_view(a.ref, target=(0, 0, 1.6), dist=8.0, az=range(-180, 180, 15), el=range(0, 31, 10), res=200)
    flip()
    loc2, iou2 = K.fit_view(a.ref, target=(0, 0, 1.6), dist=8.0, az=range(-180, 180, 15), el=range(0, 31, 10), res=200)
    print("upright iou %.3f, flipped iou %.3f" % (iou, iou2), flush=True)
    if iou2 > iou:
        loc, iou = loc2, iou2
    else:
        flip()
else:
    r = math.radians(a.rot_z)
    loc, iou = (8.0 * math.sin(r), -8.0 * math.cos(r), 2.5), None
az_ref = math.degrees(math.atan2(loc[0], -loc[1]))
# refine around the best azimuth
loc, iou = K.fit_view(a.ref, target=(0, 0, 1.6), dist=8.0, az=range(int(az_ref) - 12, int(az_ref) + 13, 4),
                      el=range(0, 31, 5), res=240)
az_ref = math.degrees(math.atan2(loc[0], -loc[1]))
# the "front" of the model = reference azimuth minus the reference's own 3/4 turn is unknown: views relative to ref
views = {"ref": loc}
for name, d in (("front", -20), ("fl", 25), ("side", 70), ("back", 160), ("bl", -130), ("profile_l", 90),
                ("profile_r", -90)):
    r = math.radians(az_ref + d)
    views[name] = (8.0 * math.sin(r), -8.0 * math.cos(r), 2.6)
# level orthographic front and side, same scale: compare them with the reference views at one head height
for name, d in (("front_o", 0), ("side_o", 90), ("side_or", -90)):
    r = math.radians(az_ref + d)
    views[name] = (8.0 * math.sin(r), -8.0 * math.cos(r), 1.7)
    K.TARGETS[name] = (0, 0, 1.7)
    K.ORTHO[name] = 4.3
K.VIEWS.update(views)
# oriented copy (Z up, feet at 0, 3.4 units tall) for the correction step; the raw file is never touched
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.wm.ply_export(filepath=os.path.join(a.out, "oriented.ply"), export_selected_objects=True, export_colors="SRGB",
                      forward_axis="Y", up_axis="Z", apply_modifiers=False)
K.render_views(a.out, list(views), samples=a.samples, res=a.res, target_z=1.6)
K.flatten_white(a.out, list(views))
rep = K.score_view(a.ref, a.out, "ref")

report = {
    "mesh": os.path.abspath(a.mesh), "vertices": len(me.vertices), "faces": len(me.polygons),
    "loose_parts": parts, "largest_part_share": round(max(sizes) / sum(sizes), 4),
    "small_parts_lt_1pct": sum(1 for z in sizes if z < 0.01 * sum(sizes)),
    "non_manifold_edges": nonman, "boundary_edges": boundary, "inconsistent_normal_edges": wrong_norm,
    "watertight": nonman == 0 and boundary == 0,
    "size_mm": [round((mx[i] - mn[i]) * s * mm_per_unit, 1) for i in range(3)],
    "has_vertex_colours": bool(me.color_attributes),
    "ref_camera": [round(v, 3) for v in loc], "ref_azimuth_deg": round(az_ref, 1),
    "silhouette_iou": rep["iou"], "mean_dE": rep["mean_dE"], "worst_bands": rep["worst_bands"][:3],
}
with open(os.path.join(a.out, "report.json"), "w") as f:
    json.dump(report, f, indent=1)
print(json.dumps(report, indent=1), flush=True)

from PIL import Image  # noqa: E402
names = list(views)
sheet = Image.new("RGB", (len(names) * 300 + 300, 375), "white")
sheet.paste(Image.open(a.ref).convert("RGB").resize((300, 375)), (0, 0))
for i, n in enumerate(names):
    sheet.paste(Image.open(os.path.join(a.out, n + ".png")).resize((300, 375)), (300 * (i + 1), 0))
sheet.save(os.path.join(a.out, "sheet.png"))
