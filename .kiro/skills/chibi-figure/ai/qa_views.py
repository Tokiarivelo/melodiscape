"""Multi-angle QA (spec 19, requirement 4): render a model from 8 standard views and from every reference view at its
fitted camera, score each reference view, write qa.json and sheet.png. Never edits the model.

~/.venvs/bpy/bin/python ai/qa_views.py <model.ply|glb|obj> <out_dir> --front-az DEG \
    --ref front_hi=cut.png@0 --ref rear=rear_cut.png@180 [--search 30] [--head-share 0.4] [--normalize]

- The model must be upright (Z up), as `inspect_mesh.py` writes `oriented.ply`; `--normalize` rescales it to 3.4 units
  with the feet at z = 0 without turning it (use it on corrected GLB/OBJ exports).
- `--front-az`: scene azimuth (degrees, 0 = camera on -Y, positive toward +X) the model's front faces. With an
  `inspect_mesh.py` run on a front 3/4 reference, front az = its `ref_azimuth_deg` minus the reference's own turn.
- `--ref ID=PATH@AZ`: a reference cut-out (RGBA, `cutout.py`) and the azimuth of its camera relative to the front,
  as a guess; the camera is fitted within ±`--search` degrees and the fitted value is written to qa.json (it is what
  `character_identity.json` `references[].azimuth_deg` takes).
- Views: front, threeq_l, profile_l, back, profile_r, threeq_r (12° above), top (70° above), face (close-up on the head).
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))  # chibi_kit, score
import bpy  # noqa: E402
import chibi_kit as K  # noqa: E402
import score as S  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from PIL import Image  # noqa: E402

STANDARD = (("front", 0, 12), ("threeq_l", 45, 12), ("profile_l", 90, 8), ("back", 180, 12), ("profile_r", -90, 8),
            ("threeq_r", -45, 12), ("top", 0, 70))
DIST, TARGET_Z = 8.0, 1.6


def parse_ref(s):
    ident, rest = s.split("=", 1)
    path, az = rest.rsplit("@", 1)
    return ident, path, float(az)


def cam_loc(az_deg, el_deg, dist=DIST, target=(0, 0, TARGET_Z)):
    a, e = math.radians(az_deg), math.radians(el_deg)
    t = Vector(target)
    return tuple(t + dist * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))))


def load_model(path, normalize):
    K.new_scene()
    if path.endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=path)
    elif path.endswith(".ply"):
        bpy.ops.wm.ply_import(filepath=path, forward_axis="Y", up_axis="Z")
    else:
        bpy.ops.wm.obj_import(filepath=path)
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
    if normalize:
        co = [v.co for v in ob.data.vertices]
        mn = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
        mx = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        ctr = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
        ob.matrix_world = Matrix.Scale(3.4 / (mx.z - mn.z), 4) @ Matrix.Translation(-ctr)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    if me.color_attributes:      # generated meshes: vertex colours; authored exports keep their materials
        m = bpy.data.materials.new("vcol")
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        attr = m.node_tree.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = me.color_attributes[0].name
        m.node_tree.links.new(attr.outputs["Color"], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = 0.6
        me.materials.clear()
        me.materials.append(m)
    for poly in me.polygons:
        poly.use_smooth = True
    return ob


def sheet(rows, path, cell=(240, 300)):
    w = max(len(r) for r in rows) * cell[0]
    im = Image.new("RGB", (w, len(rows) * cell[1]), "white")
    for j, r in enumerate(rows):
        for i, f in enumerate(r):
            if f and os.path.exists(f):
                t = Image.open(f).convert("RGBA")       # cut-outs keep the photo under alpha 0: show them on white
                t = Image.alpha_composite(Image.new("RGBA", t.size, "white"), t).convert("RGB")
                t.thumbnail(cell)
                im.paste(t, (i * cell[0] + (cell[0] - t.width) // 2, j * cell[1] + (cell[1] - t.height) // 2))
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("out")
    ap.add_argument("--front-az", type=float, required=True)
    ap.add_argument("--ref", action="append", default=[], type=parse_ref)
    ap.add_argument("--search", type=float, default=30.0)
    ap.add_argument("--head-share", type=float, default=0.42, help="head height / figure height, for the face close-up")
    ap.add_argument("--normalize", action="store_true")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--res", type=int, default=480)
    ap.add_argument("--exposure", type=float, default=-0.6)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.out, exist_ok=True)
    load_model(a.model, a.normalize)
    K.studio_white()
    bpy.context.scene.view_settings.exposure = a.exposure

    views, info = {}, {}
    for name, rel, el in STANDARD:
        views[name] = cam_loc(a.front_az + rel, el)
        info[name] = {"kind": "standard", "az": rel, "el": el}
    head_z = 3.4 * (1 - a.head_share / 2)
    views["face"] = cam_loc(a.front_az, 6, dist=4.2, target=(0, 0, head_z))
    K.TARGETS["face"] = (0, 0, head_z)
    info["face"] = {"kind": "standard", "az": 0, "el": 6}

    for ident, path, rel in a.ref:
        c = a.front_az + rel
        loc, _ = K.fit_view(path, target=(0, 0, TARGET_Z), dist=DIST,
                            az=range(int(round(c - a.search)), int(round(c + a.search)) + 1, 5), el=range(0, 31, 6), res=200)
        az_fit = math.degrees(math.atan2(loc[0], -loc[1])) - a.front_az
        az_fit = (az_fit + 180) % 360 - 180
        el_fit = math.degrees(math.asin((loc[2] - TARGET_Z) / DIST))
        name = "ref_" + ident
        views[name] = loc
        info[name] = {"kind": "reference", "file": os.path.abspath(path), "az": round(az_fit, 1), "el": round(el_fit, 1)}
        K.TARGETS.pop(name, None)

    K.VIEWS.update(views)
    K.render_views(a.out, list(views), samples=a.samples, res=a.res, target_z=TARGET_Z)
    K.flatten_white(a.out, list(views))

    for name, d in info.items():
        if d["kind"] != "reference":
            continue
        ref = S.load_ref(d["file"])
        rep, parts = S.score(ref, Image.open(os.path.join(a.out, name + "_rgba.png")))
        S.diff_image(parts, os.path.join(a.out, name + "_diff.png"))
        d.update({k: rep[k] for k in ("iou", "mean_dE", "missing_pct", "extra_pct")})
        d["bands"] = [b["diff"] for b in rep["bands"]]
        d["worst_cells"] = rep["worst_cells"][:3]

    qa = {"model": os.path.abspath(a.model), "front_az": a.front_az, "views": info,
          "settings": {"samples": a.samples, "res": a.res, "exposure": a.exposure}}
    with open(os.path.join(a.out, "qa.json"), "w") as f:
        json.dump(qa, f, indent=1)
    std = [os.path.join(a.out, n + ".png") for n, _, _ in STANDARD] + [os.path.join(a.out, "face.png")]
    rows = [std[:4], std[4:]]
    for name, d in info.items():
        if d["kind"] == "reference":
            rows.append([d["file"], os.path.join(a.out, name + ".png"), os.path.join(a.out, name + "_diff.png")])
    sheet(rows, os.path.join(a.out, "sheet.png"))
    for name, d in info.items():
        if d["kind"] == "reference":
            print("%-16s az %6.1f el %5.1f iou %.3f dE %s" % (name, d["az"], d["el"], d["iou"], d["mean_dE"]), flush=True)


if __name__ == "__main__":
    main()
