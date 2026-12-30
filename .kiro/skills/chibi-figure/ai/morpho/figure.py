"""Builds the whole figure part by part and writes a .blend (Cycles materials) ready to render and export.

~/.venvs/bpy/bin/python -m morpho.figure SHEET.png OUT.blend [--parts head,hair,...] [--fine 1.0]   (from ai/)
"""
import argparse
import math
import time

import bpy  # noqa: I001  (before bmesh)
import numpy as np

from . import cloth, hair, hand, head, paint
from .kit import V, evaluate, grad, mesh, relax, smooth01
from .paint import srgb, to_linear

# the head's place on the figure: its frame's origin (figure frame) and its lean, read on the front panel
HEAD_AT, HEAD_ROLL = V(-5, -112, 783.5), 4.6
HEAD_YAW, YAW_AT = 1.0, 100.0        # the face turns a little to the image's left, about the skull's axis: features and ears tell it
PANEL = dict(cx=318, cy=296.5, roll=-4.6, scale=1.0)
# the front panel's rows the volumes do not follow: the profile has the nose and the mouth a little higher (z, panel minus head)
ROWS = [(-160, 0), (-150, 0), (-134, -2), (-122, -3), (-115.5, -5), (-103, -2.6), (-98.5, -2.2), (-91, -6), (-80, -6.4), (-72, -6), (-66, -4),
        (-57, -3.5), (-44, -2.5), (-25, 0), (160, 0)]
CAST = ""                                                    # the cast module that builds through this one (gen8)
MAT = dict(skin=dict(rough=0.52, sss=0.10, spec=0.20), eye=dict(rough=0.10, coat=1.0), hair=dict(rough=0.30, spec=0.6),
           mass=dict(rough=0.95, spec=0.05), wool=dict(rough=0.92, spec=0.12, sheen=0.25), cotton=dict(rough=0.85, spec=0.15),
           denim=dict(rough=0.9, spec=0.12), leather=dict(rough=0.34, spec=0.5), rubber=dict(rough=0.6, spec=0.3),
           lacquer=dict(rough=0.22, spec=0.5), button=dict(rough=0.3, spec=0.5),
           toyeye=dict(rough=0.22, spec=0.25), toyskin=dict(rough=0.50, spec=0.25, sss=0.06), toyhair=dict(rough=0.36, spec=0.45), feather=dict(rough=0.42, spec=0.5),
           mirror=dict(rough=0.20, metal=0.95, spec=0.6),
           chrome=dict(rough=0.27, metal=0.72, spec=0.6),
           steel=dict(rough=0.40, metal=0.55, spec=0.6), gold=dict(rough=0.32, metal=0.6, spec=0.6), bronze=dict(rough=0.45, metal=0.55),
           cape=dict(rough=0.8, spec=0.15, sheen=0.3), paint=dict(rough=0.38, spec=0.45, coat=0.15), stone=dict(rough=0.75, spec=0.3),
           foil=dict(rough=0.36, metal=0.30, spec=0.6), neon=dict(rough=0.45, spec=0.2, glow=(0.05, 0.42, 1.0)))


def turn(v, deg):
    """About the skull's upright axis."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    y = v[:, 1] - YAW_AT
    return np.stack([c * v[:, 0] + s * y, c * y - s * v[:, 0] + YAW_AT, v[:, 2]], 1)


def to_figure(v, yaw=True):
    a = math.radians(HEAD_ROLL)
    c, s = math.cos(a), math.sin(a)
    if yaw:
        v = turn(v, HEAD_YAW)
    return np.stack([c * v[:, 0] - s * v[:, 2], v[:, 1], s * v[:, 0] + c * v[:, 2]], 1) + HEAD_AT


def to_head(v):
    a = math.radians(HEAD_ROLL)
    c, s = math.cos(a), math.sin(a)
    q = v - HEAD_AT
    return turn(np.stack([c * q[:, 0] + s * q[:, 2], q[:, 1], -s * q[:, 0] + c * q[:, 2]], 1), -HEAD_YAW)


def material(name, rough, spec=0.4, coat=0.0, sss=0.0, sheen=0.0, metal=0.0, glow=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    a = t.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    t.links.new(a.outputs[0], b.inputs["Base Color"])
    for k, val in {"Roughness": rough, "Specular IOR Level": spec, "Coat Weight": coat, "Coat Roughness": 0.02, "Subsurface Weight": sss,
                   "Subsurface Scale": 5.0, "Sheen Weight": sheen, "Metallic": metal}.items():
        b.inputs[k].default_value = val
    if glow:                                             # gives light by itself, in the file too (`emissiveFactor`)
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*glow, 1), 1.0
    if sss:                                              # no gleam in the nostrils, between the lips, in the ear's bowl
        m1 = t.nodes.new("ShaderNodeMapRange")
        m1.inputs["From Min"].default_value, m1.inputs["From Max"].default_value = 0.10, 0.42
        m1.inputs["To Max"].default_value = spec
        sep = t.nodes.new("ShaderNodeSeparateColor")
        t.links.new(a.outputs[0], sep.inputs[0])
        t.links.new(sep.outputs[0], m1.inputs["Value"])
        t.links.new(m1.outputs[0], b.inputs["Specular IOR Level"])
    b.inputs["Subsurface Radius"].default_value = (1, 0.35, 0.2)
    return m


def add(name, v, faces, col, mat):
    col = np.broadcast_to(np.asarray(col, float), (len(v), 3))
    faces = faces if isinstance(faces, list) else [faces]
    me = bpy.data.meshes.new(name)
    n = [np.full(len(f), f.shape[1]) for f in faces]
    n = np.concatenate(n)
    idx = np.concatenate([f.ravel() for f in faces])
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    me.loops.add(len(idx))
    me.loops.foreach_set("vertex_index", idx.astype(np.int32))
    me.polygons.add(len(n))
    me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]].astype(np.int32))
    me.update(calc_edges=True)
    me.validate()
    me.shade_smooth()
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[np.clip(col, 0, 1), np.ones(len(v))].astype(np.float32).ravel())
    me.materials.append(bpy.data.materials.get(mat) or material(mat, **MAT[mat]))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def recalc(o):
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()


def bust(q):
    return head.skin(to_head(q), ears=False, detail=False)


def push(P, lift):
    """Moves cloth out of the vest and the neck: a collar lies on what is under it."""
    P = P.copy()
    for field, gap in ((cloth.trunk_field, lift), (bust, 2.5), (cloth.trunk_field, lift)):
        for _ in range(12):
            d = evaluate(field, P)
            bad = d < gap
            if not bad.any():
                break
            P[bad] += grad(field, P[bad]) * np.minimum(gap - d[bad], 4)[:, None]
    return P


def build(sheet, out, parts, fine=1.0, curls=1.0):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    say = lambda s: print("%6.1f s  %s" % (time.time() - t0, s), flush=True)
    photo = paint.FacePhoto(sheet, PANEL["cx"], PANEL["cy"], PANEL["roll"], PANEL["scale"],
                            lambda z: -2.0 - 2.4 * smooth01((-z - 15) / 25) * smooth01((z + 150) / 25), rows=ROWS)
    want = lambda k: not parts or k in parts
    if want("head"):
        v, f = mesh(head.skin, (-185, -95, -262), (185, 255, 235), 1.4 / fine)
        v = relax(v, f, 3)
        n = grad(head.skin, v)
        add("head", to_figure(v), f, paint.head_skin(v, n, photo), "skin")
        for s, side in ((-1, "r"), (1, "l")):
            v, f = mesh(lambda P: head.eyeball(P, s), (s * 55 - 40, head.EYE["y"] - 48.8, -40), (s * 55 + 40, head.EYE["y"] + 41.2, 40), 0.9)
            add("eye_" + side, to_figure(v), f, paint.eye(v, s), "eye")
            v, f = hair.lashes(s)
            recalc(add("lashes_" + side, to_figure(v), f, (0.006,) * 3, "hair"))
        say("head")
    if want("hair"):
        h = hair.build(density=curls, K=22 if curls >= 1 else 13, thick=1.0 if curls >= 1 else 1.7)
        v, f = h["cap"]
        add("hair_mass", to_figure(v), f, (0.006, 0.004, 0.0035), "mass")
        v, q, tone = h["curls"]
        add("curls", to_figure(v), q, np.outer(0.18 + 2.9 * tone ** 2.2, to_linear(srgb(62, 43, 37))), "hair")
        say("hair, %d vertices" % len(v))
    if want("vest"):
        v, q, c = cloth.vest()
        recalc(add("vest", v, q, c, "wool"))
        for i, (v2, q2) in enumerate(cloth.collar(push, bust)):
            recalc(add("shirt_%d" % i, v2, q2, cloth.khaki(v2), "cotton"))
        for i, (x, z) in enumerate(cloth.BUTTONS):
            y = min(cloth.front_of(f, np.array([x]), np.array([z]), g)[0] for f, g in ((cloth.trunk_field, -7.5), (bust, 3.2)))
            y -= cloth.lap(x - 14, z) - 2.6 if x > 14 else 0                # on the upper front
            v2, q2, t2 = cloth.button((x, y - 5.6, z), (0, -1, 0.35))
            recalc(add("button_%d" % i, v2, [q2, t2], to_linear(srgb(120, 108, 84)), "button"))
        say("vest and shirt")
    if want("arms"):
        for s, side in ((-1, "r"), (1, "l")):
            for i, (G, _) in enumerate(cloth.sleeve(s)):
                v, q, t = cloth.caps(G)
                recalc(add(("sleeve_", "cuff_")[i] + side, v, [q, t], cloth.khaki(v), "cotton"))
            lo, hi = sorted((cloth.CX + s * 118, cloth.CX + s * 205))
            v, f = mesh(hand.skin, (lo, -60, 212), (hi, 45, 404), 0.9)
            v = relax(v, f, 2)
            add("hand_" + side, v, f, hand.colour(v, photo.base), "skin")
        say("arms and hands")
    if want("legs"):
        v, f = mesh(cloth.trousers, (-150, -110, 20), (158, 112, 330), 1.7)
        v = relax(v, f, 2)
        add("trousers", v, f, cloth.denim(v), "denim")
        for s, side in ((-1, "r"), (1, "l")):
            lo, hi = sorted((cloth.CX + s * 15, cloth.CX + s * 200))
            v, f = mesh(lambda P: cloth.shoe(P, s), (lo, -150, -25), (hi, 75, 85), 1.0)
            add("shoe_" + side, v, f, cloth.shoe_colour(v, s), "leather")
            v, f = mesh(lambda P: cloth.sole(P, s), (lo, -150, -25), (hi, 75, 8), 1.0)
            add("sole_" + side, v, f, to_linear(srgb(232, 218, 202)), "rubber")
        v, q, t = cloth.plinth()
        recalc(add("plinth", v, [q, t], to_linear(srgb(34, 33, 34)), "lacquer"))
        say("legs, shoes, plinth")
    if CAST:
        bpy.context.scene["cast"] = CAST                      # the export then reads that character's own tables
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    say("saved " + out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--curls", type=float, default=1.0, help="share of the strands (0.25: a light web model, thicker strands)")
    a = ap.parse_args()
    build(a.sheet, a.out, [p for p in a.parts.split(",") if p], a.fine, a.curls)
