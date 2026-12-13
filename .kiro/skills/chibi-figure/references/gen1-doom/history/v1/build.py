"""Chibi armoured hooded figure (green hood and cape, steel mask and armour) built in headless Blender.

Run: ~/.venvs/bpy/bin/python build.py --out <dir> [--views front,back,bl,br,fl] [--samples 32] [--res 520]
Coordinates: Z up, figure faces -Y, base top at z = 0, image-left = -X.
"""
import argparse
import math
import os
import sys

import bpy  # noqa: must precede bmesh
import bmesh
import bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- setup
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--views", default="front,back,bl,br,fl")
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--res", type=int, default=520)
ap.add_argument("--export", action="store_true")
args = ap.parse_args(argv)
os.makedirs(args.out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection


def mat(name, color, metal=0.0, rough=0.5, sheen=0.0, emit=None, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
    if coat:
        p.inputs["Coat Weight"].default_value = coat
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = 1.0
    return m


STEEL = mat("steel", (0.42, 0.43, 0.46), metal=0.85, rough=0.40, coat=0.25)
STEEL_DK = mat("steel_dark", (0.30, 0.31, 0.33), metal=1.0, rough=0.45)
CLOTH = mat("cloth", (0.065, 0.17, 0.042), rough=0.85, sheen=0.25)
GOLD = mat("gold", (1.0, 0.68, 0.12), metal=1.0, rough=0.25)
LEATHER = mat("leather", (0.22, 0.12, 0.07), rough=0.6)
BRONZE = mat("bronze", (0.16, 0.12, 0.10), metal=0.9, rough=0.4)
EYE_W = mat("eye_white", (0.80, 0.74, 0.64), rough=0.2, coat=1.0)
IRIS = mat("iris", (0.95, 0.38, 0.05), rough=0.2, coat=1.0)
PUPIL = mat("pupil", (0.03, 0.02, 0.02), rough=0.2, coat=1.0)
HOLE = mat("hole", (0.02, 0.02, 0.025), rough=0.9)


def link(obj, material=None):
    col.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def from_bm(bm, name, material=None, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return link(bpy.data.objects.new(name, me), material)


def add_mod(obj, kind, **kw):
    m = obj.modifiers.new(kind.lower(), kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


def subsurf(obj, levels=2):
    return add_mod(obj, "SUBSURF", levels=levels, render_levels=levels)


def apply_all(obj):
    bpy.context.view_layer.objects.active = obj
    for m in list(obj.modifiers):
        with bpy.context.temp_override(object=obj, active_object=obj):
            bpy.ops.object.modifier_apply(modifier=m.name)


def ellipsoid(name, center, radii, material, seg=48, rings=32, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector(radii), verts=bm.verts)
    m = Matrix.Translation(center) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return from_bm(bm, name, material)


def rbox(name, center, size, material, bevel=0.03, rot=(0, 0, 0), segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    o = from_bm(bm, name, material)
    o.location = center
    o.rotation_euler = rot
    if bevel:
        add_mod(o, "BEVEL", width=bevel, segments=segs, limit_method="NONE")
    return o


def segment(name, p0, p1, r0, r1, material, seg=32, caps=True, scale_y=1.0):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r0, radius2=r1, depth=d.length)
    bmesh.ops.scale(bm, vec=(1, scale_y, 1), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, d.length / 2), verts=bm.verts)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p0) @ q.to_matrix().to_4x4(), verts=bm.verts)
    o = from_bm(bm, name, material)
    add_mod(o, "BEVEL", width=min(r0, r1) * 0.25, segments=3, limit_method="ANGLE")
    return o


def torus(name, center, major, minor, material, scale=(1, 1, 1), rot=(0, 0, 0), seg=48):
    bm = bmesh.new()
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(16):
            b = 2 * math.pi * j / 16
            r = major + minor * math.cos(b)
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), minor * math.sin(b))))
        rings.append(ring)
    for i in range(seg):
        for j in range(16):
            a, b = rings[i], rings[(i + 1) % seg]
            bm.faces.new((a[j], b[j], b[(j + 1) % 16], a[(j + 1) % 16]))
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    m = Matrix.Translation(center) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(bm, name, material)


def boolean(target, cutter, op="DIFFERENCE"):
    m = target.modifiers.new("bool", "BOOLEAN")
    m.operation = op
    m.object = cutter
    m.solver = "EXACT"
    apply_all(target)
    bpy.data.objects.remove(cutter)


def lathe(name, profile, material, seg=64, sx=1.0, sy=1.0, fn=None, center=(0, 0, 0)):
    """Surface of revolution through (radius, z) points; fn(angle, z, r) -> r displacement."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rr = r + (fn(a, z, r) if fn else 0)
            ring.append(bm.verts.new((center[0] + rr * math.cos(a) * sx, center[1] + rr * math.sin(a) * sy, z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(seg):
            a, b = rings[k], rings[k + 1]
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(bm, name, material)


def surface_point(origin, direction, targets):
    dg = bpy.context.evaluated_depsgraph_get()
    best = None
    for t in targets:
        inv = t.matrix_world.inverted()
        o = inv @ Vector(origin)
        d = (inv.to_3x3() @ Vector(direction)).normalized()
        ev = t.evaluated_get(dg)
        ok, loc, nor, _ = ev.ray_cast(o, d)
        if ok:
            w = t.matrix_world @ loc
            n = (t.matrix_world.to_3x3() @ nor).normalized()
            dist = (w - Vector(origin)).length
            if best is None or dist < best[0]:
                best = (dist, w, n)
    return best


RIVET_MESH = None


def rivets(points_xz, targets, r=0.017, name="rivet", from_front=True, material=None):
    """Drop small domes on the surface hit by rays from the front (x, z) or arbitrary (origin, dir) pairs."""
    bpy.context.view_layer.update()
    bm = bmesh.new()
    for p in points_xz:
        if len(p) == 2:
            hit = surface_point((p[0], -3, p[1]), (0, 1, 0), targets)
        else:
            hit = surface_point(p[0], p[1], targets)
        if not hit:
            continue
        _, w, n = hit
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=10, v_segments=6, radius=r)
        q = Vector((0, 0, 1)).rotation_difference(n)
        bmesh.ops.scale(tmp, vec=(1, 1, 0.75), verts=tmp.verts)
        bmesh.ops.transform(tmp, matrix=Matrix.Translation(w) @ q.to_matrix().to_4x4(), verts=tmp.verts)
        me = bpy.data.meshes.new("t")
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return from_bm(bm, name, material or STEEL)


def arc(p0, p1, bulge, n):
    """Points on a curve from p0 to p1 bowed by bulge (x,z) at the middle."""
    out = []
    for i in range(n):
        t = i / (n - 1)
        x = p0[0] + (p1[0] - p0[0]) * t + bulge[0] * 4 * t * (1 - t)
        z = p0[1] + (p1[1] - p0[1]) * t + bulge[1] * 4 * t * (1 - t)
        out.append((x, z))
    return out


def poly(pts, n_per):
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        for i in range(n_per):
            t = i / n_per
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(pts[-1])
    return out


def mirror_x(pts):
    return pts + [(-x, z) for (x, z) in pts]


# ---------------------------------------------------------------- head / mask
HEAD_C = Vector((0, 0.0, 2.50))


def prism(name, pts_xz, y0, y1):
    """Closed prism from a convex-or-not polygon in the XZ plane, extruded along Y."""
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for (x, z) in pts_xz]
    back = [bm.verts.new((x, y1, z)) for (x, z) in pts_xz]
    n = len(pts_xz)
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(bm, name, None, smooth=False)


def shell_plate(src, name, region_xz, y0, y1, thick=0.03):
    """A raised armour plate: the head surface offset outward, trimmed to a front-projected region."""
    o = bpy.data.objects.new(name, src.data.copy())
    link(o)
    add_mod(o, "SOLIDIFY", thickness=thick, offset=1.0, use_even_offset=True)
    apply_all(o)
    boolean(o, prism(name + "_reg", region_xz, y0, y1), op="INTERSECT")
    add_mod(o, "BEVEL", width=0.009, segments=2, limit_method="ANGLE")
    for p in o.data.polygons:
        p.use_smooth = True
    return o


BROW = [(0.62, 2.77), (0.36, 2.685), (0.075, 2.575), (0.0, 2.555)]       # angry V, image-right half
UNDER_EYE = [(0.62, 2.445), (0.10, 2.43), (0.0, 2.43)]


def half_to_full(right):
    """Mirror a list of (x, z) going from the outside to the centre into a full left-to-right polyline."""
    left = [(-x, z) for (x, z) in right]
    return left + list(reversed(right))[1:]


def build_mask():
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    o = from_bm(bm, "head", STEEL)
    o.scale = (0.585, 0.55, 0.70)  # subdivision shrinks a cube by about 20 %
    o.location = HEAD_C
    subsurf(o, 4)
    apply_all(o)
    with bpy.context.temp_override(object=o, active_object=o, selected_editable_objects=[o]):
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for v in o.data.vertices:
        x, y, z = v.co
        lz = (z - HEAD_C.z) / 0.56
        if lz < 0.2:                                   # cheeks to chin: trapezoid jaw
            t = (0.2 - lz) / 1.2
            v.co.x *= 1.0 - 0.38 * t ** 1.4
            v.co.y = HEAD_C.y + (y - HEAD_C.y) * (1.0 - 0.12 * t)
        if lz > 0.4:
            v.co.y += 0.05 * (lz - 0.4)
        if y < -0.25:
            v.co.y -= 0.03
    o.data.update()
    for p in o.data.polygons:
        p.use_smooth = True

    brow = half_to_full(BROW)
    fore = shell_plate(o, "forehead_plate", [(-0.7, 3.4)] + brow + [(0.7, 3.4)], -2.0, 0.5, thick=0.055)
    under = half_to_full(UNDER_EYE)
    low = shell_plate(o, "face_plate", under + [(0.7, 1.7), (-0.7, 1.7)], -2.0, -0.05, thick=0.03)
    parts = [o, fore, low]

    # eye windows: top follows the brow (angry), bottom flat
    for sx in (-1, 1):
        win = [(sx * 0.39, 2.665), (sx * 0.09, 2.56), (sx * 0.09, 2.45), (sx * 0.39, 2.45)]
        if sx < 0:
            win = list(reversed(win))
        for t in parts:
            boolean(t, prism("eyecut", win, -2.0, -0.22))
    mouth = [(-0.17, 2.085), (0.17, 2.085), (0.17, 2.15), (-0.17, 2.15)]
    for t in parts:
        boolean(t, prism("mouthcut", mouth, -2.0, -0.25))
    for t in parts:
        for p in t.data.polygons:
            p.use_smooth = True
        t.data.materials.clear()
        t.data.materials.append(STEEL)

    rbox("eyeback", (0, -0.24, 2.53), (0.85, 0.04, 0.3), HOLE, bevel=0.0)
    rbox("mouthback", (0, -0.30, 2.117), (0.36, 0.04, 0.1), HOLE, bevel=0.0)
    rbox("grill_bar", (0, -0.38, 2.117), (0.30, 0.03, 0.022), STEEL_DK, bevel=0.005)
    for x in (-0.10, -0.035, 0.035, 0.10):
        rbox("grill_post", (x, -0.38, 2.105), (0.028, 0.03, 0.045), STEEL_DK, bevel=0.005)

    for sx in (-1, 1):
        ex = sx * 0.245
        ellipsoid("eyeball", (ex, -0.35, 2.505), (0.135, 0.06, 0.09), EYE_W)
        ix = ex - sx * 0.035
        ellipsoid("iris", (ix, -0.405, 2.515), (0.062, 0.012, 0.068), IRIS)
        ellipsoid("pupil", (ix, -0.414, 2.515), (0.030, 0.008, 0.034), PUPIL)
        ellipsoid("glint", (ix - sx * 0.02, -0.421, 2.54), (0.011, 0.004, 0.011), mat("glint", (1, 1, 1), emit=(1, 1, 1)))

    # nose: narrow wedge from the brow point down to above the mouth
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in [(0, -0.59, 2.24), (-0.07, -0.49, 2.23), (0.07, -0.49, 2.23),
                                     (0, -0.55, 2.58), (-0.035, -0.50, 2.59), (0.035, -0.50, 2.59)]]
    for f in [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (0, 3, 5, 2), (1, 2, 5, 4)]:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    n = from_bm(bm, "nose", STEEL, smooth=False)
    add_mod(n, "BEVEL", width=0.012, segments=2, limit_method="NONE")
    parts.append(n)
    # chin step
    parts.append(rbox("chin", (0, -0.325, 1.975), (0.30, 0.10, 0.12), STEEL, bevel=0.025))
    return parts



# ---------------------------------------------------------------- hood, cape, body
def build_hood():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        # pointed, slightly backward peak (rounded tip seen from behind)
        if z > 0.3:
            t = (z - 0.3) / 0.7
            v.co.z += 0.06 * t ** 3
            v.co.y += 0.20 * t ** 3
            v.co.x *= 1 - 0.08 * t ** 3
        # widen the bottom so it drapes onto the shoulders
        if z < -0.3:
            t = (-0.3 - z) / 0.7
            v.co.x *= 1 + 0.12 * t
            v.co.y *= 1 + 0.08 * t
    bmesh.ops.scale(bm, vec=(0.76, 0.78, 0.80), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0.16, 2.58), verts=bm.verts)
    hood = from_bm(bm, "hood", CLOTH)
    tip = ellipsoid("hood_tip", (0, 0.58, 3.02), (0.30, 0.30, 0.18), CLOTH, rot=(math.radians(55), 0, 0))
    boolean(hood, tip, op="UNION")
    inner = ellipsoid("hood_in", (0, 0.12, 2.55), (0.64, 0.64, 0.66), CLOTH)
    boolean(hood, inner)
    opening = [(0.555 * math.cos(a), 2.30 + 0.72 * math.sin(a)) for a in [2 * math.pi * i / 64 for i in range(64)]]
    boolean(hood, prism("hood_open", opening, -2.0, -0.28))
    for p in hood.data.polygons:
        p.use_smooth = True
    add_mod(hood, "BEVEL", width=0.05, segments=4, limit_method="ANGLE")
    # cloth wrinkles on the hood rim: thick rolled edge
    return hood, None


def build_cape():
    def folds(a, z, r):
        depth = 0.35 + max(0.0, (1.85 - z) / 1.6)
        return 0.085 * depth * math.sin(a * 8 + 0.6) + 0.03 * depth * math.sin(a * 15 + 1.3)

    prof = [(0.48, 1.98), (0.68, 1.75), (0.82, 1.35), (0.92, 0.95), (1.00, 0.62), (1.06, 0.34)]
    cape = lathe("cape", prof, CLOTH, seg=96, sx=1.0, sy=0.78, fn=folds, center=(0, 0.06, 0))
    bm = bmesh.new()
    bm.from_mesh(cape.data)
    kill = [f for f in bm.faces if f.calc_center_median().y < -0.22]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(cape.data)
    bm.free()
    for p in cape.data.polygons:
        p.use_smooth = True
    add_mod(cape, "SOLIDIFY", thickness=0.05, offset=1.0)
    subsurf(cape, 1)
    # hem sweeps: bottom of the cape flares toward the image-left side (wind)
    for v in cape.data.vertices:
        if v.co.z < 0.4:
            a = math.atan2(v.co.y, v.co.x)
            v.co.z += 0.05 * math.sin(a * 8 + 0.6) + 0.04 * math.cos(a * 3)
        if v.co.z < 1.0:
            t = (1.0 - v.co.z) / 0.8
            v.co.x -= 0.22 * t * t
    # cowl around the neck under the hood
    cowl = torus("cowl", (0, 0.04, 1.86), 0.40, 0.11, CLOTH, scale=(1.05, 0.9, 0.8))
    return cape, cowl


def build_body():
    # torso (tunic) and flared skirt with soft folds
    def tunic_folds(a, z, r):
        if z > 1.18:
            return 0.0
        d = (1.18 - z) / 0.42
        return 0.035 * d * math.sin(a * 7 + 1.0) + 0.015 * d * math.sin(a * 13)

    prof = [(0.0, 1.92), (0.26, 1.91), (0.36, 1.82), (0.38, 1.60), (0.36, 1.35), (0.37, 1.18), (0.46, 1.00), (0.55, 0.82),
            (0.57, 0.76), (0.0, 0.76)]
    tunic = lathe("tunic", prof, CLOTH, seg=72, sx=1.0, sy=0.8, fn=tunic_folds, center=(0, -0.02, 0))
    # hem: front a little lower than back
    for v in tunic.data.vertices:
        if v.co.z < 0.8:
            v.co.z -= 0.04 * max(0, -v.co.y) / 0.45
    subsurf(tunic, 1)
    belt = lathe("belt", [(0.385, 1.09), (0.40, 1.12), (0.40, 1.21), (0.385, 1.24)], LEATHER, seg=72, sx=1.0, sy=0.8,
                 center=(0, -0.02, 0))
    subsurf(belt, 1)
    # ornate buckle: gold frame with a tongue
    bk = rbox("buckle", (0, -0.335, 1.165), (0.27, 0.05, 0.19), GOLD, bevel=0.022)
    apply_all(bk)
    boolean(bk, rbox("bk_cut", (0, -0.335, 1.165), (0.18, 0.3, 0.10), None, bevel=0.0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            ellipsoid("buckle_scroll", (sx * 0.125, -0.36, 1.165 + sz * 0.085), (0.035, 0.016, 0.022), GOLD)
    rbox("tongue", (-0.02, -0.355, 1.165), (0.09, 0.02, 0.02), GOLD, bevel=0.008)
    # gold clasps and rope at the collar
    for sx in (-1, 1):
        ellipsoid("clasp", (sx * 0.25, -0.37, 1.74), (0.10, 0.045, 0.085), GOLD)
    rope = []
    for i in range(24):
        t = i / 23
        x = -0.24 + 0.48 * t
        z = 1.73 - 0.07 * 4 * t * (1 - t)
        rope.append((x, -0.385 - 0.01 * 4 * t * (1 - t), z))
    for i in range(len(rope) - 1):
        segment("rope", rope[i], rope[i + 1], 0.016, 0.016, GOLD, seg=10, caps=False)


def bands(name, p0, p1, radii, ts, minor=0.018):
    """Armour rings around a limb between p0 and p1 at fractions ts."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    e = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    for r, t in zip(radii, ts):
        torus(name, p0.lerp(p1, t), r, minor, STEEL, rot=(e.x, e.y, e.z))


def pauldron(sx):
    c = Vector((sx * 0.46, 0.0, 1.70))
    tilt = sx * math.radians(28)
    ellipsoid("pauldron", c, (0.25, 0.25, 0.21), STEEL, rot=(0, tilt, 0))
    for i, (r, dz) in enumerate([(0.245, -0.10), (0.225, -0.18)]):
        ellipsoid("pauldron_plate", c + Vector((sx * (0.04 + 0.03 * i), 0, dz)), (r, r, 0.07), STEEL, rot=(0, tilt, 0))


def build_arms():
    for sx in (-1, 1):
        pauldron(sx)
    # image-left arm: hanging, slightly bent, fist low and forward
    L = [(-0.55, 0.0, 1.62), (-0.70, -0.03, 1.33), (-0.64, -0.12, 0.98)]
    segment("upperarm", L[0], L[1], 0.155, 0.145, STEEL)
    ellipsoid("elbow", L[1], (0.165, 0.165, 0.165), STEEL)
    segment("forearm", L[1], L[2], 0.17, 0.205, STEEL)
    bands("bracer_ring", L[1], L[2], (0.178, 0.186, 0.194), (0.25, 0.42, 0.59), minor=0.02)
    torus("cuff", L[2], 0.2, 0.03, STEEL, rot=(math.radians(-12), math.radians(8), 0))
    fist("fist_l", (-0.63, -0.15, 0.86), facing=Vector((0.4, -0.6, 0.0)), up=Vector((0, 0, 1)))
    # image-right arm: bent, fist raised to chest level
    R = [(0.55, 0.0, 1.62), (0.80, 0.02, 1.36), (1.00, -0.14, 1.46)]
    segment("upperarm", R[0], R[1], 0.155, 0.145, STEEL)
    ellipsoid("elbow", R[1], (0.17, 0.17, 0.17), STEEL)
    segment("forearm", R[1], R[2], 0.17, 0.205, STEEL)
    fist("fist_r", (1.07, -0.2, 1.50), facing=Vector((-0.3, -0.8, 0.0)), up=Vector((0, 0, 1)))


def fist(name, c, facing, up):
    c = Vector(c)
    f = facing.normalized()
    side = f.cross(up).normalized()
    ellipsoid(name, c, (0.16, 0.16, 0.165), STEEL)
    for i in range(4):
        o = (i - 1.5) * 0.068
        p = c + f * 0.12 + up * (0.05 - abs(o) * 0.2) + side * o
        ellipsoid(name + "_k", p, (0.05, 0.05, 0.05), STEEL)
        segment(name + "_f", p, p - up * 0.12 + f * 0.01, 0.046, 0.042, STEEL, seg=16)
    ellipsoid(name + "_thumb", c + f * 0.10 - up * 0.08 - side * 0.11, (0.07, 0.05, 0.05), STEEL)


def build_legs():
    # image-left leg: standing on the base
    hipL, kneeL, ankleL = (-0.25, -0.02, 0.88), (-0.30, -0.10, 0.50), (-0.32, -0.06, 0.14)
    segment("thigh", hipL, kneeL, 0.2, 0.18, STEEL)
    ellipsoid("knee", (kneeL[0], kneeL[1] - 0.08, kneeL[2]), (0.18, 0.13, 0.17), STEEL)
    segment("shin", kneeL, ankleL, 0.18, 0.2, STEEL)
    bands("shin_ring", kneeL, ankleL, (0.19, 0.2), (0.45, 0.75), minor=0.02)
    boot("bootL", (-0.32, -0.12, 0.0))
    # image-right leg: raised, foot on the machine block
    hipR, kneeR, ankleR = (0.25, -0.02, 0.88), (0.42, -0.24, 0.76), (0.46, -0.14, 0.50)
    segment("thigh", hipR, kneeR, 0.2, 0.18, STEEL)
    ellipsoid("knee", (kneeR[0], kneeR[1] - 0.07, kneeR[2] + 0.02), (0.19, 0.14, 0.19), STEEL)
    segment("shin", kneeR, ankleR, 0.18, 0.2, STEEL)
    boot("bootR", (0.47, -0.20, 0.37))


def boot(name, base):
    b = Vector(base)
    rbox(name, b + Vector((0, -0.02, 0.10)), (0.32, 0.46, 0.2), STEEL, bevel=0.08)
    ellipsoid(name + "_toe", b + Vector((0, -0.21, 0.09)), (0.155, 0.12, 0.10), STEEL)
    torus(name + "_cuff", b + Vector((0, 0.03, 0.22)), 0.18, 0.03, STEEL)



def build_base():
    lathe("base", [(0, -0.25), (1.15, -0.25), (1.18, -0.20), (1.18, -0.05), (1.12, 0.0), (0, 0.0)], BRONZE, seg=96)
    # machine block under the raised foot: stacked discs with slots
    for i, (r, z0, z1) in enumerate([(0.34, 0.0, 0.08), (0.30, 0.08, 0.14), (0.32, 0.14, 0.20), (0.30, 0.20, 0.26),
                                     (0.32, 0.26, 0.32), (0.33, 0.32, 0.37)]):
        lathe("block%d" % i, [(0, z0), (r, z0), (r, z1), (0, z1)], BRONZE, seg=64, center=(0.45, -0.12, 0))
    rbox("block_slot", (0.45, -0.44, 0.18), (0.22, 0.06, 0.28), BRONZE, bevel=0.01)
    ellipsoid("bolt", (0.45, -0.475, 0.30), (0.025, 0.012, 0.025), STEEL_DK)


# ---------------------------------------------------------------- build
mask_parts = build_mask()
hood, rim = build_hood()
cape, cowl = build_cape()
build_body()
build_arms()
build_legs()
build_base()

# rivets along the mask seams (front view coordinates)
pts = []
pts += [(x, z + 0.035) for (x, z) in poly(half_to_full(BROW[:3]), 4)]          # brow plate edge
pts += arc((-0.36, 2.90), (0.36, 2.90), (0, 0.10), 11)                      # forehead seam
pts += [(x, z - 0.03) for (x, z) in poly([(-0.40, 2.445), (-0.10, 2.43)], 4)]  # under-eye plate edge
pts += [(x, z - 0.03) for (x, z) in poly([(0.40, 2.445), (0.10, 2.43)], 4)]
pts += mirror_x(poly([(0.40, 2.36), (0.33, 2.20), (0.24, 2.04)], 3))        # cheek seams
pts += poly([(-0.20, 2.19), (0.20, 2.19)], 8)                               # around the mouth
pts += mirror_x(poly([(0.21, 2.17), (0.21, 2.05)], 2))
pts += poly([(-0.20, 2.045), (0.20, 2.045)], 8)
targets = [o for o in mask_parts]
riv = rivets(pts, targets, r=0.017, name="mask_rivets")

# chibi proportions: the head (hood + mask) is scaled up around the neck
HEAD_SCALE = 1.2
PIVOT = Vector((0, -0.05, 1.86))
M = Matrix.Translation(PIVOT) @ Matrix.Scale(HEAD_SCALE, 4) @ Matrix.Translation(-PIVOT)
head_objs = set(n for n in ("hood", "hood_rim", "mask_rivets"))
for o in col.objects:
    if o.type == "MESH" and (o.name.split(".")[0] in head_objs or o in mask_parts or o.name.split(".")[0] in (
            "eyeback", "mouthback", "grill_bar", "grill_post", "eyeball", "iris", "pupil", "glint", "head", "forehead_plate", "face_plate")):
        o.matrix_world = M @ o.matrix_world

for o in list(col.objects):
    if o.type == "MESH" and o.modifiers:
        pass

# ---------------------------------------------------------------- lights, world, cameras
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.016, 0.05, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0


def area(name, loc, target, energy, size, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA")
    l.energy = energy
    l.size = size
    l.color = color
    o = bpy.data.objects.new(name, l)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(o)


area("key", (-3.5, -5.0, 5.5), (0, 0, 1.6), 1500, 3.5)
area("fill", (4.5, -4.0, 2.5), (0, 0, 1.6), 220, 4.0, (0.85, 0.9, 1.0))
area("rim", (0.5, 5.0, 4.5), (0, 0, 2.0), 700, 3.0, (0.7, 0.8, 1.0))
area("rim2", (-4.0, 3.0, 3.0), (0, 0, 1.5), 350, 2.0, (0.6, 0.7, 1.0))
area("top", (0, -1, 7), (0, 0, 2), 400, 3.0)

VIEWS = {
    "front": (0, -9.0, 2.0),
    "back": (0, 9.0, 2.0),
    "bl": (-6.3, 6.3, 2.2),   # behind, seen from the image-left side
    "br": (6.3, 6.3, 2.2),
    "fl": (4.5, -7.8, 3.2),
    "face": (0, -4.0, 2.5),
}

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
col.objects.link(cam)
scene.camera = cam

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.render.resolution_x = args.res
scene.render.resolution_y = int(args.res * 1.25)
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.view_settings.look = "None"
scene.view_settings.exposure = -0.9

for v in args.views.split(","):
    loc = Vector(VIEWS[v])
    tgt = Vector((0, 0, 2.5 if v == "face" else 1.6))
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 85 if v == "face" else 62
    scene.render.filepath = os.path.join(args.out, v + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", v, flush=True)

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dbg.py")).read()) if os.environ.get("DBG") else None
if args.export:
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(o.type == "MESH")
    bpy.ops.export_scene.gltf(filepath=os.path.join(args.out, "chibi.glb"), use_selection=True, export_apply=True)
    bpy.ops.wm.stl_export(filepath=os.path.join(args.out, "chibi.stl"), export_selected_objects=True, apply_modifiers=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(args.out, "chibi.blend"))
    print("exported", flush=True)
