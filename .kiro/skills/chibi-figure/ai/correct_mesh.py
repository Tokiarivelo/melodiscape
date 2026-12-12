"""Step 5 of the method (correction) + step 6 (export), on a copy of the generated mesh.

~/.venvs/bpy/bin/python correct_mesh.py <inspect_dir> <reference cut-out RGBA png> <out_dir> [--tex 2048] [--height-mm 120]
<inspect_dir> holds oriented.ply + report.json from inspect_mesh.py (fitted reference camera).
1. repair for printing: drop loose parts < 1 %, fill holes, consistent normals -> watertight check
2. project the reference image onto the faces that see the reference camera (sharp face, eyes, emblems), blended
   with the generator's vertex colours elsewhere (facing ratio x visibility x photo alpha)
3. bake the blend into one texture on a smart-UV layout; export GLB (texture), STL (mm) and .blend
Finish: --finish rubber (default: satin soft vinyl, roughness 0.6, specular 0.35, no coat, no sheen) and --smooth N
volume-preserving Laplacian passes. Low roughness + coat + generator ripples read as glass.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # chibi_kit, score
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image  # noqa: E402
import chibi_kit as K  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("inspect_dir")
ap.add_argument("cut")
ap.add_argument("out")
ap.add_argument("--tex", type=int, default=2048)
ap.add_argument("--height-mm", type=float, default=120.0)
ap.add_argument("--finish", choices=("rubber", "gloss"), default="rubber",
                help="rubber: satin soft-vinyl look of designer toys (default); gloss: lacquered")
ap.add_argument("--smooth", type=int, default=4, help="volume-preserving Laplacian passes against generator ripples")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
os.makedirs(a.out, exist_ok=True)
rep = json.load(open(os.path.join(a.inspect_dir, "report.json")))

K.new_scene()
scene = bpy.context.scene
bpy.ops.wm.ply_import(filepath=os.path.join(a.inspect_dir, "oriented.ply"), forward_axis="Y", up_axis="Z")
ob = [o for o in scene.objects if o.type == "MESH"][0]
me = ob.data

# ---------------------------------------------------------------- 1. repair
bm = bmesh.new()
bm.from_mesh(me)
islands, seen = [], set()
for v in bm.verts:
    if v in seen:
        continue
    isl, stack = [], [v]
    seen.add(v)
    while stack:
        u = stack.pop()
        isl.append(u)
        for e in u.link_edges:
            w = e.other_vert(u)
            if w not in seen:
                seen.add(w)
                stack.append(w)
    islands.append(isl)
total = sum(len(i) for i in islands)
drop = [v for i in islands if len(i) < 0.01 * total for v in i]
bmesh.ops.delete(bm, geom=drop, context="VERTS")
holes_before = sum(1 for e in bm.edges if e.is_boundary)
bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
# generator ripples catch sharp highlights (the "glass" look): a few volume-preserving Laplacian passes
for _ in range(a.smooth):
    bmesh.ops.smooth_laplacian_vert(bm, verts=bm.verts, lambda_factor=0.35, lambda_border=0.0, use_x=True, use_y=True,
                                    use_z=True, preserve_volume=True)
nonman_after = sum(1 for e in bm.edges if not e.is_manifold)
bm.to_mesh(me)
bm.free()
for p in me.polygons:
    p.use_smooth = True
print("repair: dropped %d verts, filled %d boundary edges, non-manifold after %d" % (len(drop), holes_before, nonman_after),
      flush=True)

# ---------------------------------------------------------------- 2. projection of the reference photo
ref = Image.open(a.cut).convert("RGBA")
RW, RH = ref.size
alpha = np.asarray(ref)[..., 3]
ys, xs = np.nonzero(alpha > 128)
px0, px1, py0, py1 = xs.min(), xs.max(), ys.min(), ys.max()

cam = bpy.data.objects.new("refcam", bpy.data.cameras.new("refcam"))
K.col.objects.link(cam)
cam.data.lens = 62
loc = Vector(rep["ref_camera"])
cam.location = loc
cam.rotation_euler = (Vector((0, 0, 1.6)) - loc).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = RW, RH
bpy.context.view_layer.update()

co = np.array([v.co[:] for v in me.vertices])
nor = np.array([v.normal[:] for v in me.vertices])
uvc = np.array([world_to_camera_view(scene, cam, Vector(c))[:2] for c in co])     # 0..1, origin bottom-left
cx0, cx1 = uvc[:, 0].min(), uvc[:, 0].max()
cy0, cy1 = uvc[:, 1].min(), uvc[:, 1].max()
# the photo is not framed like the camera: map the camera silhouette box onto the photo's figure box (same height,
# centres aligned), the way score.py aligns them
s = (py1 - py0) / ((cy1 - cy0) * RH)
pxu = ((uvc[:, 0] - (cx0 + cx1) / 2) * RW * s + (px0 + px1) / 2)                      # photo pixels
pyu = (py1 - (uvc[:, 1] - cy0) * RH * s)
proj_uv = np.stack([pxu / RW, 1 - pyu / RH], 1)

tree = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
w = np.zeros(len(co))
for i, (c, n) in enumerate(zip(co, nor)):
    d = loc - Vector(c)
    dist = d.length
    d.normalize()
    facing = Vector(n).dot(d)
    if facing <= 0.15:
        continue
    hit = tree.ray_cast(Vector(c) + d * 0.004, d, dist)
    if hit[0] is not None:
        continue
    xi, yi = int(np.clip(pxu[i], 0, RW - 1)), int(np.clip(pyu[i], 0, RH - 1))
    w[i] = min(1.0, (facing - 0.15) / 0.35) * (alpha[yi, xi] / 255.0)
print("projection covers %.0f %% of the vertices" % (100 * (w > 0.5).mean()), flush=True)

proj = me.uv_layers.new(name="proj")
loop_v = np.empty(len(me.loops), dtype=np.int64)
me.loops.foreach_get("vertex_index", loop_v)
proj.data.foreach_set("uv", proj_uv[loop_v].astype(np.float32).ravel())
wa = me.color_attributes.new("projw", "FLOAT_COLOR", "POINT")
wa.data.foreach_set("color", np.repeat(w[:, None], 4, 1).astype(np.float32).ravel())
vcol_name = [c.name for c in me.color_attributes if c.name != "projw"][0]

img = bpy.data.images.load(os.path.abspath(a.cut))
m = bpy.data.materials.new("projected")
m.use_nodes = True
nt = m.node_tree
pr = nt.nodes["Principled BSDF"]
uvn = nt.nodes.new("ShaderNodeUVMap")
uvn.uv_map = "proj"
tx = nt.nodes.new("ShaderNodeTexImage")
tx.image = img
tx.extension = "EXTEND"
nt.links.new(uvn.outputs["UV"], tx.inputs["Vector"])
vc = nt.nodes.new("ShaderNodeVertexColor")
vc.layer_name = vcol_name
wn = nt.nodes.new("ShaderNodeVertexColor")
wn.layer_name = "projw"
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
nt.links.new(wn.outputs["Color"], mix.inputs["Factor"])
nt.links.new(vc.outputs["Color"], mix.inputs[6])
nt.links.new(tx.outputs["Color"], mix.inputs[7])
nt.links.new(mix.outputs[2], pr.inputs["Base Color"])
if a.finish == "rubber":
    # soft vinyl / rubber: satin, weak specular, no varnish. No sheen and no subsurface: glTF does not carry
    # subsurface, and KHR_materials_sheen comes back as Sheen Weight 1.0 with a white tint, a milky veil.
    pr.inputs["Roughness"].default_value = 0.6
    pr.inputs["Specular IOR Level"].default_value = 0.35
    pr.inputs["Coat Weight"].default_value = 0.0
    pr.inputs["Sheen Weight"].default_value = 0.0
    pr.inputs["Subsurface Weight"].default_value = 0.0
else:
    pr.inputs["Roughness"].default_value = 0.42
    pr.inputs["Coat Weight"].default_value = 0.25
me.materials.clear()
me.materials.append(m)

# ---------------------------------------------------------------- 3. bake to one texture, export
bake_uv = me.uv_layers.new(name="bake")
me.uv_layers.active = bake_uv
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
bpy.ops.object.mode_set(mode="OBJECT")
baked = bpy.data.images.new("thor_baked", a.tex, a.tex)
tb = nt.nodes.new("ShaderNodeTexImage")
tb.image = baked
for n in nt.nodes:
    n.select = False
tb.select = True
nt.nodes.active = tb
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=8, use_clear=True)
baked.filepath_raw = os.path.join(a.out, "thor_baked.png")
baked.file_format = "PNG"
baked.save()
print("baked", a.tex, flush=True)

# final material: baked texture on the bake UVs only
for n in list(nt.nodes):
    if n not in (pr, nt.nodes["Material Output"], tb):
        nt.nodes.remove(n)
uvb = nt.nodes.new("ShaderNodeUVMap")
uvb.uv_map = "bake"
nt.links.new(uvb.outputs["UV"], tb.inputs["Vector"])
nt.links.new(tb.outputs["Color"], pr.inputs["Base Color"])
me.uv_layers.remove(me.uv_layers["proj"])
for c in list(me.color_attributes):
    me.color_attributes.remove(c)
bpy.data.objects.remove(cam)
ob.name = "thor"

bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(a.out, "thor.glb"), use_selection=True, export_apply=True)
mm = a.height_mm / 3.4
ob.scale = (mm, mm, mm)
bpy.ops.wm.stl_export(filepath=os.path.join(a.out, "thor_%dmm.stl" % a.height_mm), export_selected_objects=True,
                      apply_modifiers=True)
ob.scale = (1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, "thor.blend"))
json.dump({"dropped_verts": len(drop), "filled_boundary_edges": holes_before, "non_manifold_after": nonman_after,
           "watertight": nonman_after == 0, "projection_share": round(float((w > 0.5).mean()), 3),
           "height_mm": a.height_mm, "finish": a.finish, "smooth_passes": a.smooth}, open(os.path.join(a.out, "correction.json"), "w"), indent=1)
print("exported", flush=True)
