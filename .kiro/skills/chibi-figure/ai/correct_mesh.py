"""Step 5 of the method (correction) + step 6 (export), on a copy of the generated mesh.

~/.venvs/bpy/bin/python correct_mesh.py <inspect_dir> <reference cut-out RGBA png> <out_dir> [--tex 2048] [--height-mm 120]
<inspect_dir> holds oriented.ply + report.json from inspect_mesh.py (fitted reference camera).
1. repair for printing: drop loose parts < 1 %, fill holes, consistent normals -> watertight check
2. project the reference image onto the faces that see the reference camera (sharp face, eyes, emblems), blended
   with the generator's vertex colours elsewhere (facing ratio x visibility x photo alpha)
3. bake the blend into one texture on a smart-UV layout; export GLB (texture), STL (mm) and .blend
Finish: --finish rubber (default: satin soft vinyl, roughness 0.6, specular 0.35, no coat, no sheen), --finish figurine
(matte painted figurine, roughness 0.8, specular 0.15) and --smooth N
volume-preserving Laplacian passes. Low roughness + coat + generator ripples read as glass.
Colour: --palette K transfers the photo's palette (Lab clusters) onto the washed-out generator colours.
Cloth: --cloth-hue H (Lab hue of the cape) irons the cloth, gives it the photo's cloth colour and sculpts folds.
A final cleanup merges touching sheets as the STL will and re-closes any non-manifold edge (always watertight).
Outputs are named --name (thor -> thor.glb, thor_120mm.stl, thor.blend, thor_baked.png).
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
ap.add_argument("--name", default="chibi", help="output file stem (thor -> thor.glb, thor_120mm.stl)")
ap.add_argument("--tex", type=int, default=2048)
ap.add_argument("--height-mm", type=float, default=120.0)
ap.add_argument("--finish", choices=("rubber", "figurine", "gloss"), default="rubber",
                help="rubber: satin soft-vinyl look of designer toys (default); figurine: matte painted PVC/resin (roughness 0.8, specular 0.15; dark hair stays black instead of turning into grey glass); gloss: lacquered")
ap.add_argument("--palette", type=int, default=8, help="photo palette clusters for the colour transfer (0: off)")
ap.add_argument("--palette-strength", type=float, default=0.85)
ap.add_argument("--cloth-hue", type=float, default=None, help="Lab hue (deg) of the cloth to fold, e.g. 35 for a red cape")
ap.add_argument("--cloth-tol", type=float, default=10.0, help="hue tolerance (deg): full weight within it, none at twice")
ap.add_argument("--cloth-chroma", type=float, default=30.0, help="minimum chroma of the cloth (skin is ~25-35)")
ap.add_argument("--cloth-smooth", type=int, default=20, help="Laplacian passes on the cloth only, before the folds")
ap.add_argument("--cloth-shade", type=float, default=0.3, help="share of the generator's baked shading kept on the cloth")
ap.add_argument("--folds", type=int, default=11, help="folds per full turn around the body axis")
ap.add_argument("--fold-depth", type=float, default=0.022, help="fold depth at the hem, share of the figure height")
ap.add_argument("--despeckle", type=int, default=2, help="passes snapping outlier pits/spikes to their neighbours")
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

# ---------------------------------------------------------------- 1b. colours: photo palette, cloth folds
from skimage.color import rgb2lab, lab2rgb
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree


def lin2srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def srgb2lin(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4))


vattr = [c for c in me.color_attributes if c.domain == "POINT"][0]
nv = len(me.vertices)
from scipy import sparse
_ev = np.zeros(len(me.edges) * 2, np.int64)
me.edges.foreach_get("vertices", _ev)
_ev = _ev.reshape(-1, 2)
_A = sparse.coo_matrix((np.ones(len(_ev) * 2), (np.r_[_ev[:, 0], _ev[:, 1]], np.r_[_ev[:, 1], _ev[:, 0]])), (nv, nv)).tocsr()
_A = _A + sparse.identity(nv, format="csr")
_A = sparse.diags(1.0 / np.asarray(_A.sum(1)).ravel()) @ _A


def mesh_smooth(x, n):
    """Average a per-vertex field over the mesh neighbours n times (umbrella operator)."""
    for _ in range(n):
        x = _A @ x
    return x

vlin = np.zeros(nv * 4, np.float32)
vattr.data.foreach_get("color", vlin)
vlin = vlin.reshape(-1, 4)
vlab = rgb2lab(lin2srgb(vlin[:, :3])[None])[0]
photo = np.asarray(Image.open(a.cut).convert("RGBA")).astype(float) / 255
plab = rgb2lab(photo[..., :3])[photo[..., 3] > 0.5]
palette_log = []
if a.palette:
    # generators wash colours out (lower chroma, hue drift: a red cape turns pink). Cluster both colour sets, send
    # each vertex cluster to the nearest photo cluster (lightness counts half) and shift by the cluster difference,
    # soft-weighted, so the local variation of the vertex colours is kept.
    rng = np.random.default_rng(0)
    sub = plab[rng.choice(len(plab), min(30000, len(plab)), replace=False)]
    W = np.array([0.5, 1.0, 1.0])
    P, _ = kmeans2(sub * W, a.palette, minit="++", seed=1)
    V, lab_v = kmeans2(vlab * W, a.palette, minit="++", seed=1)
    match = cKDTree(P).query(V)[1]
    delta = (P[match] - V) / W
    d2 = ((vlab * W)[:, None, :] - V[None]) ** 2
    wgt = np.exp(-d2.sum(2) / (2 * 12.0 ** 2))
    wgt /= wgt.sum(1, keepdims=True) + 1e-9
    # smooth the shift over the mesh: a per-vertex shift turns noisy vertices into dark specks
    vlab = vlab + a.palette_strength * mesh_smooth(wgt @ delta, 8)
    for j in range(a.palette):
        palette_log.append({"from": (V[j] / W).round(1).tolist(), "to": (P[match[j]] / W).round(1).tolist(),
                            "share": round(float((lab_v == j).mean()), 3)})
    print("palette transfer:", "; ".join("%s->%s" % (e["from"], e["to"]) for e in palette_log), flush=True)

fold_share = 0.0
if a.cloth_hue is not None:
    # cloth region by hue and chroma, smoothed over the mesh so the folds fade out instead of stepping
    # detect on mesh-smoothed colours: the generator paints dark, greyish shadow patches on the hidden side that
    # would fall out of the hue/chroma window and keep their dirty colour
    det = mesh_smooth(vlab, 15)
    hue = np.degrees(np.arctan2(det[:, 2], det[:, 1]))
    dh = np.abs((hue - a.cloth_hue + 180) % 360 - 180)
    chroma = np.hypot(det[:, 1], det[:, 2])
    cloth = np.clip((2 * a.cloth_tol - dh) / a.cloth_tol, 0, 1) * np.clip((chroma - a.cloth_chroma) / 10, 0, 1)
    cloth = np.clip(1.5 * mesh_smooth(cloth, 6), 0, 1)
    # cloth colour: the photo's own cloth colour (median of its cloth pixels), keeping only the smooth variation of
    # the generator colours, so the hidden side gets the same deep colour and no specks
    ph = np.degrees(np.arctan2(plab[:, 2], plab[:, 1]))
    pc = (np.abs((ph - a.cloth_hue + 180) % 360 - 180) < a.cloth_tol) & (np.hypot(plab[:, 1], plab[:, 2]) > a.cloth_chroma)
    target = np.median(plab[pc], 0)
    soft = mesh_smooth(vlab, 10)
    cl = target + np.c_[a.cloth_shade * (soft[:, 0] - np.average(soft[:, 0], weights=cloth + 1e-6)), np.zeros((nv, 2))]
    vlab = vlab + (0.85 * cloth)[:, None] * (cl - vlab)
    print("cloth colour Lab", target.round(1), "from %d photo pixels" % pc.sum(), flush=True)
    co = np.array([v.co[:] for v in me.vertices])
    # cloth is smooth: iron out the marching-cubes dimples (a dark cloth shows them as a grid of specks) before folding
    for _ in range(a.cloth_smooth):
        co = co + (0.5 * cloth)[:, None] * (mesh_smooth(co, 1) - co)
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    nor = np.array([v.normal[:] for v in me.vertices])
    H = co[:, 2].max() - co[:, 2].min()
    zc = co[cloth > 0.5, 2]
    ztop, zbot = np.percentile(zc, 98), np.percentile(zc, 1)
    ramp = np.clip((ztop - co[:, 2]) / (ztop - zbot), 0, 1) ** 1.3       # folds open towards the hem
    theta = np.arctan2(co[:, 1], co[:, 0])
    wave = np.sin(a.folds * theta + 1.7 * np.sin(2.3 * theta + 4 * co[:, 2] / H))   # slightly irregular folds
    off = mesh_smooth(a.fold_depth * H * cloth * ramp * wave, 3)
    # displace along mesh-smoothed normals: raw generator normals are noisy and dig pits (dark specks in renders)
    ns = mesh_smooth(nor, 12)
    ns /= np.linalg.norm(ns, axis=1, keepdims=True) + 1e-9
    co = co + ns * off[:, None]
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()
    # shade the valleys and deepen the hem a little: depth the bake keeps
    vlab[:, 0] -= cloth * (4.0 * ramp * (1 - wave) + 3.0 * ramp)
    fold_share = float((cloth > 0.5).mean())
    print("cloth folds on %.0f %% of the vertices (hem %.2f..top %.2f)" % (100 * fold_share, zbot, ztop), flush=True)

# despeckle: isolated pits and spikes (generator noise, deepened by the folds) render as dark specks. Snap vertices
# whose offset from their neighbours' mean, along the smoothed normal, is an outlier
co = np.array([v.co[:] for v in me.vertices])
ns = mesh_smooth(np.array([v.normal[:] for v in me.vertices]), 6)
ns /= np.linalg.norm(ns, axis=1, keepdims=True) + 1e-9
snapped = 0
for _ in range(a.despeckle):
    avg = mesh_smooth(co, 1)
    d = ((co - avg) * ns).sum(1)
    out = np.abs(d) > 3 * d.std()
    co[out] = avg[out]
    snapped += int(out.sum())
me.vertices.foreach_set("co", co.astype(np.float32).ravel())
me.update()
print("despeckle: %d vertex moves" % snapped, flush=True)
vlin[:, :3] = srgb2lin(lab2rgb(vlab[None])[0])
vattr.data.foreach_set("color", vlin.astype(np.float32).ravel())
# moves can collapse slivers: dissolve degenerate faces, merge what touches, re-close, so the STL stays watertight
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
# merge what touches, as the STL will (ironed cloth can lie on the body): then cut out and re-close any edge that
# ends up shared by more than two faces
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
for _ in range(8):
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bad = {v for e in bm.edges if not e.is_manifold and not e.is_boundary for v in e.verts}
    bad |= {v for v in bm.verts if not v.is_manifold and not v.is_boundary}
    if not bad:
        break
    bmesh.ops.delete(bm, geom=list(bad), context="VERTS")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
nonman_after = sum(1 for e in bm.edges if not e.is_manifold)
bm.to_mesh(me)
bm.free()
me.update()
print("after cleanup: %d vertices, non-manifold %d" % (len(me.vertices), nonman_after), flush=True)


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
if a.finish in ("rubber", "figurine"):
    # soft vinyl / rubber: satin, weak specular, no varnish. No sheen and no subsurface: glTF does not carry
    # subsurface, and KHR_materials_sheen comes back as Sheen Weight 1.0 with a white tint, a milky veil.
    pr.inputs["Roughness"].default_value = 0.6 if a.finish == "rubber" else 0.8
    pr.inputs["Specular IOR Level"].default_value = 0.35 if a.finish == "rubber" else 0.15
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
baked = bpy.data.images.new(a.name + "_baked", a.tex, a.tex)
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
baked.filepath_raw = os.path.join(a.out, a.name + "_baked.png")
baked.file_format = "PNG"
baked.save()
# fill every unbaked texel with the nearest baked colour: smart UV on a noisy mesh makes many tiny islands, and the
# renderer's filtering pulls the black gutter into them (dark specks along island edges)
from scipy import ndimage
tex = np.asarray(Image.open(baked.filepath_raw).convert("RGB"))
empty = tex.sum(2) == 0
idx = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
tex = tex[idx[0], idx[1]]
Image.fromarray(tex).save(baked.filepath_raw)
baked.reload()
print("gutter filled: %.0f %% of the texels" % (100 * empty.mean()), flush=True)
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
ob.name = a.name

bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(a.out, a.name + ".glb"), use_selection=True, export_apply=True)
mm = a.height_mm / 3.4
ob.scale = (mm, mm, mm)
bpy.ops.wm.stl_export(filepath=os.path.join(a.out, "%s_%dmm.stl" % (a.name, a.height_mm)), export_selected_objects=True,
                      apply_modifiers=True)
ob.scale = (1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, a.name + ".blend"))
json.dump({"dropped_verts": len(drop), "filled_boundary_edges": holes_before, "non_manifold_after": nonman_after,
           "watertight": nonman_after == 0, "projection_share": round(float((w > 0.5).mean()), 3),
           "height_mm": a.height_mm, "finish": a.finish, "smooth_passes": a.smooth,
           "palette": palette_log, "cloth_hue": a.cloth_hue, "folds": a.folds, "fold_depth": a.fold_depth,
           "cloth_share": round(fold_share, 3)}, open(os.path.join(a.out, "correction.json"), "w"), indent=1)
print("exported", flush=True)
