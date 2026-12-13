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
from mathutils import Matrix, Vector, noise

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


def fabric(m, scale=420.0, strength=0.25, ao_dist=0.25, ao_dark=0.25):
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    base = p.inputs["Base Color"].default_value[:]
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 6.0
    wav = nt.nodes.new("ShaderNodeTexWave")
    wav.inputs["Scale"].default_value = scale * 0.6
    wav.inputs["Distortion"].default_value = 2.0
    mix = nt.nodes.new("ShaderNodeMath")
    mix.operation = "ADD"
    nt.links.new(tex.outputs["Fac"], mix.inputs[0])
    nt.links.new(wav.outputs["Fac"], mix.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(mix.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = ao_dist
    ramp = nt.nodes.new("ShaderNodeMixRGB")
    ramp.blend_type = "MULTIPLY"
    ramp.inputs["Color1"].default_value = base
    ramp.inputs["Fac"].default_value = 1.0
    lerp = nt.nodes.new("ShaderNodeMapRange")
    lerp.inputs["To Min"].default_value = ao_dark
    nt.links.new(ao.outputs["AO"], lerp.inputs["Value"])
    nt.links.new(lerp.outputs["Result"], ramp.inputs["Color2"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    return m


STEEL = mat("steel", (0.36, 0.37, 0.39), metal=0.85, rough=0.5, coat=0.05)
STEEL_DK = mat("steel_dark", (0.30, 0.31, 0.33), metal=1.0, rough=0.45)
CLOTH = mat("cloth", (0.085, 0.19, 0.040), rough=0.85, sheen=0.25)
fabric(CLOTH)
GOLD = mat("gold", (1.0, 0.68, 0.12), metal=1.0, rough=0.25)
LEATHER = mat("leather", (0.22, 0.12, 0.07), rough=0.6)
BRONZE = mat("bronze", (0.13, 0.085, 0.06), metal=0.75, rough=0.45)
fabric(BRONZE, scale=150, strength=0.04, ao_dist=0.08, ao_dark=0.35)
fabric(STEEL, scale=150, strength=0.02, ao_dist=0.06, ao_dark=0.55)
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


def resample(prof, step=0.035):
    """Insert points along a (r, z) profile so folds have enough rings to show."""
    out = [prof[0]]
    for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
        n = max(1, int(math.hypot(r1 - r0, z1 - z0) / step))
        for i in range(1, n + 1):
            t = i / n
            out.append((r0 + (r1 - r0) * t, z0 + (z1 - z0) * t))
    return out


def cloth_fold(a, z, n, amp, seed):
    """Irregular hanging folds: rounded crests, sharp creases, depth and phase varying with noise."""
    drift = 1.4 * noise.noise(Vector((math.cos(a) * 0.7, math.sin(a) * 0.7, z * 0.9 + seed)))
    u = a * n + drift
    v = 2.0 * abs(math.sin(u / 2.0)) - 1.0            # crease where the sine crosses zero
    depth = 0.55 + 0.45 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, seed + 7.3)))
    lumpy = 0.25 * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4, z * 3 + seed)))
    return amp * (v * depth + lumpy)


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
        if isinstance(p[0], (int, float)):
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
    """A raised armour plate: the head inflated along its normals, trimmed to a front-projected region."""
    for solver in ("EXACT", "FLOAT"):
        o = bpy.data.objects.new(name, src.data.copy())
        link(o)
        add_mod(o, "DISPLACE", strength=thick, mid_level=0.0, direction="NORMAL")
        apply_all(o)
        reg = prism(name + "_reg", region_xz, y0, y1)
        m = o.modifiers.new("bool", "BOOLEAN")
        m.operation = "INTERSECT"
        m.object = reg
        m.solver = solver
        apply_all(o)
        bpy.data.objects.remove(reg)
        if len(o.data.vertices) > 20:
            break
        print("shell_plate retry", name, flush=True)
        bpy.data.objects.remove(o)
    add_mod(o, "BEVEL", width=0.009, segments=2, limit_method="ANGLE")
    sharp(o)
    return o


BROW = [(0.62, 2.77), (0.36, 2.685), (0.075, 2.575), (0.0, 2.555)]       # angry V, image-right half
UNDER_EYE = [(0.62, 2.445), (0.10, 2.43), (0.0, 2.43)]


def facet_hull(planes):
    """Convex solid: a big cube trimmed by planes (point, outward normal); used to cut flat facets."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=6.0)
    bmesh.ops.translate(bm, vec=(0, 0, 2.5), verts=bm.verts)
    for co, no in planes:
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=Vector(no).normalized(), clear_outer=True)
        edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        bmesh.ops.edgeloop_fill(bm, edges=edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(bm, "facets", None, smooth=False)


def sharp(o, deg=28):
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(deg))


# flat planes of the lower mask (point, outward normal), mirrored for the cheeks and jaw
MASK_PLANES = [((0, -0.455, 2.2), (0, -1, 0.06))]
for _sx in (-1, 1):
    MASK_PLANES += [((_sx * 0.21, -0.455, 2.3), (_sx * 0.62, -0.8, -0.22)),      # cheek planes
                    ((_sx * 0.18, -0.36, 2.03), (_sx * 0.68, -0.2, -0.62)),       # jaw
                    ((_sx * 0.47, 0.0, 2.5), (1 * _sx, 0.0, 0.0))]                # flat temples
MASK_PLANES += [((0, -0.45, 1.93), (0, -0.25, -1))]                                 # chin bottom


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
    # square chin block flush with the face, fused into the head before faceting
    chin_blk = rbox("chin_blk", (0, -0.25, 1.99), (0.42, 0.44, 0.20), STEEL, bevel=0.03)
    apply_all(chin_blk)
    boolean(o, chin_blk, op="UNION")
    boolean(o, facet_hull(MASK_PLANES), op="INTERSECT")
    sharp(o)

    brow = half_to_full(BROW)
    fore = shell_plate(o, "forehead_plate", [(-0.7, 3.4)] + brow + [(0.7, 3.4)], -2.0, 0.5, thick=0.055)
    under = half_to_full(UNDER_EYE)
    low = shell_plate(o, "face_plate", under + [(0.7, 1.7), (-0.7, 1.7)], -2.0, -0.05, thick=0.03)
    # stepped "moustache" plate around the mouth and a flat chin plate, both a little prouder than the face plate
    mo = [(-0.30, 2.29), (0.30, 2.29), (0.30, 2.21), (0.25, 2.21), (0.25, 2.07), (-0.25, 2.07), (-0.25, 2.21),
          (-0.30, 2.21)]
    mplate = shell_plate(o, "mouth_plate", [(-0.30, 2.29), (0.30, 2.29), (0.30, 2.205), (-0.30, 2.205)], -2.0, -0.1, thick=0.07)
    mplate2 = rbox("mouth_plate", (0, -0.47, 2.1425), (0.50, 0.12, 0.145), STEEL, bevel=0.012)
    apply_all(mplate2)
    chin = shell_plate(o, "chin_plate", [(-0.21, 2.055), (0.21, 2.055), (0.18, 1.9), (-0.18, 1.9)], -2.0, -0.1, thick=0.045)
    parts = [o, fore, low, mplate, mplate2, chin]
    for sx in (-1, 1):   # cheekbone plates under the eyes
        ck = [(sx * 0.12, 2.405), (sx * 0.46, 2.405), (sx * 0.46, 2.30), (sx * 0.33, 2.215), (sx * 0.31, 2.215), (sx * 0.12, 2.30)]
        if sx < 0:
            ck = list(reversed(ck))
        parts.append(shell_plate(o, "cheek_plate", ck, -2.0, -0.05, thick=0.06))
    # raised rectangular frames around the eye windows (bottom and outer side show under the brow)
    for sx in (-1, 1):
        fr = [(sx * 0.42, 2.70), (sx * 0.065, 2.555), (sx * 0.065, 2.49), (sx * 0.12, 2.42), (sx * 0.42, 2.42)]
        if sx < 0:
            fr = list(reversed(fr))
        parts.append(shell_plate(o, "eye_frame", fr, -2.0, -0.1, thick=0.06))

    # eye windows: top follows the brow (angry), bottom flat
    for sx in (-1, 1):
        win = [(sx * 0.37, 2.66), (sx * 0.10, 2.565), (sx * 0.10, 2.50), (sx * 0.14, 2.455), (sx * 0.37, 2.455)]
        if sx < 0:
            win = list(reversed(win))
        for t in parts:
            boolean(t, prism("eyecut", win, -2.0, -0.22))
    mouth = [(-0.20, 2.105), (0.20, 2.105), (0.20, 2.19), (-0.20, 2.19)]
    for t in parts:
        boolean(t, prism("mouthcut", mouth, -2.0, -0.25))
    for t in parts:
        sharp(t)
        t.data.materials.clear()
        t.data.materials.append(STEEL)

    rbox("eyeback", (0, -0.235, 2.53), (0.85, 0.05, 0.3), HOLE, bevel=0.0)
    rbox("mouthback", (0, -0.27, 2.147), (0.44, 0.06, 0.12), HOLE, bevel=0.0)
    rbox("grill_bar", (0, -0.40, 2.150), (0.40, 0.03, 0.024), STEEL_DK, bevel=0.005)
    for x in (-0.12, -0.04, 0.04, 0.12):
        rbox("grill_post", (x, -0.40, 2.13), (0.03, 0.03, 0.05), STEEL_DK, bevel=0.005)

    for sx in (-1, 1):
        ex = sx * 0.245
        ellipsoid("eyeball", (ex, -0.35, 2.51), (0.125, 0.06, 0.085), EYE_W)
        ix = ex - sx * 0.035
        ellipsoid("iris", (ix, -0.405, 2.515), (0.062, 0.012, 0.068), IRIS)
        ellipsoid("pupil", (ix, -0.414, 2.515), (0.030, 0.008, 0.034), PUPIL)
        ellipsoid("glint", (ix - sx * 0.02, -0.421, 2.54), (0.011, 0.004, 0.011), mat("glint", (1, 1, 1), emit=(1, 1, 1)))

    # nose: narrow wedge from the brow point down to above the mouth
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in [(0, -0.60, 2.31), (-0.08, -0.50, 2.29), (0.08, -0.50, 2.29),
                                     (0, -0.54, 2.585), (-0.03, -0.50, 2.59), (0.03, -0.50, 2.59)]]
    for f in [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (0, 3, 5, 2), (1, 2, 5, 4)]:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    n = from_bm(bm, "nose", STEEL, smooth=False)
    add_mod(n, "BEVEL", width=0.006, segments=1, limit_method="NONE")
    parts.append(n)
    return parts



# ---------------------------------------------------------------- hood, cape, body
def build_hood():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=72, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        # pointed, slightly backward peak (rounded tip seen from behind)
        if z > 0.3:
            t = (z - 0.3) / 0.7
            v.co.z += 0.06 * t ** 3
            v.co.y += 0.20 * t ** 3
            v.co.x *= 1 - 0.08 * t ** 3
        a = math.atan2(y, x)
        k = 1.0 + 0.012 * noise.noise(Vector((x * 2.5, y * 2.5, z * 2.5)))
        if z < -0.1:                                       # gathered folds where the hood falls on the shoulders
            k += cloth_fold(a, z, 9, 0.06 * min(1.0, (-0.1 - z) / 0.6), 3.1)
        elif y > -0.2:                                     # soft creases running back over the crown
            k += cloth_fold(a * 0.5 + z, z, 3, 0.012, 5.5)
        v.co *= k
        x, y, z = v.co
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
    opening = [(0.555 * math.cos(a), 2.32 + 0.76 * math.sin(a)) for a in [2 * math.pi * i / 64 for i in range(64)]]
    boolean(hood, prism("hood_open", opening, -2.0, -0.28))
    for p in hood.data.polygons:
        p.use_smooth = True
    add_mod(hood, "BEVEL", width=0.05, segments=4, limit_method="ANGLE")
    # cloth wrinkles on the hood rim: thick rolled edge
    return hood, None


def build_cape():
    def folds(a, z, r):
        t = min(1.0, max(0.0, (1.95 - z) / 1.6))
        gather = 0.035 * math.sin(a * 14 + 0.4) * max(0.0, 1 - t * 3)      # small gathers under the hood
        # U-shaped swags hanging between the shoulders on the upper back
        back = max(0.0, math.sin(a)) ** 1.5
        swag = 0.0
        for k, z0 in enumerate((1.78, 1.58)):
            zc = z0 - 0.32 * math.cos(a - math.pi / 2) ** 2
            d = (z - zc) / 0.09
            swag += (0.07 - 0.02 * k) * math.exp(-d * d) * back
        return cloth_fold(a, z, 6, 0.04 + 0.17 * t, 1.7) * (1 - 0.6 * back * max(0.0, 1 - t * 1.6)) + gather + swag

    prof = [(0.48, 1.98), (0.68, 1.75), (0.82, 1.35), (0.92, 0.95), (1.00, 0.62), (1.06, 0.34)]
    cape = lathe("cape", resample(prof), CLOTH, seg=192, sx=1.0, sy=0.78, fn=folds, center=(0, 0.06, 0))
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
            v.co.z += 0.09 * cloth_fold(a, 0.3, 6, 1.0, 1.7) + 0.05 * math.cos(a * 3)
        if v.co.z < 1.0:
            t = (1.0 - v.co.z) / 0.8
            v.co.x -= 0.22 * t * t
    # cowl around the neck under the hood
    cowl = torus("cowl", (0, 0.04, 1.86), 0.40, 0.11, CLOTH, scale=(1.05, 0.9, 0.8))
    return cape, cowl


def build_body():
    # torso (tunic) and flared skirt with soft folds
    def tunic_folds(a, z, r):
        if 1.22 < z < 1.42:                  # fabric blousing over the belt, with small compression folds
            t = (z - 1.22) / 0.2
            puff = 0.035 * math.sin(math.pi * t) ** 0.7
            return puff + cloth_fold(a, z, 14, 0.012 * math.sin(math.pi * t), 6.1)
        if z > 1.18:
            return 0.0
        d = (1.18 - z) / 0.42
        return cloth_fold(a, z, 8, 0.015 + 0.055 * d, 4.2)

    prof = [(0.0, 1.92), (0.26, 1.91), (0.36, 1.82), (0.38, 1.60), (0.36, 1.35), (0.37, 1.18), (0.46, 1.00), (0.55, 0.82),
            (0.57, 0.76), (0.0, 0.76)]
    tunic = lathe("tunic", resample(prof, 0.03), CLOTH, seg=144, sx=1.0, sy=0.8, fn=tunic_folds, center=(0, -0.02, 0))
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


def leg(hip, knee, ankle, foot, sx, boot_name, boot_scale=1.25):
    """Armoured leg: thigh, knee cop with rim and side wing, oval greave with rims and a front ridge, big sabaton."""
    hip, knee, ankle = Vector(hip), Vector(knee), Vector(ankle)
    segment("thigh", hip, knee, 0.2, 0.18, STEEL)
    axis = (ankle - knee).normalized()
    front = (Vector((0, -1, 0)) - axis * axis.dot(Vector((0, -1, 0)))).normalized()
    side = axis.cross(front).normalized() * (1 if axis.cross(front).x * sx > 0 else -1)
    # greave: oval, flaring toward the ankle, rims at both ends, raised ridge down the front
    segment("shin", knee, ankle, 0.175, 0.205, STEEL, scale_y=0.88)
    e = Vector((0, 0, 1)).rotation_difference(axis).to_euler()
    for t, r in ((0.12, 0.185), (0.9, 0.212)):
        torus("shin_rim", knee.lerp(ankle, t), r, 0.022, STEEL, scale=(1.0, 0.9, 1.0), rot=(e.x, e.y, e.z))
    mid = knee.lerp(ankle, 0.5)
    ellipsoid("shin_ridge", mid + front * 0.165, (0.032, 0.03, (ankle - knee).length * 0.4), STEEL, rot=(e.x, e.y, e.z))
    # knee cop: domed plate with a rolled rim and a fan-shaped wing on the outer side
    ef = Vector((0, 0, 1)).rotation_difference(front).to_euler()
    ellipsoid("knee", knee + front * 0.07, (0.165, 0.165, 0.1), STEEL, rot=(ef.x, ef.y, ef.z))
    torus("knee_rim", knee + front * 0.065, 0.155, 0.026, STEEL, rot=(ef.x, ef.y, ef.z))
    ellipsoid("knee_boss", knee + front * 0.16, (0.06, 0.06, 0.03), STEEL, rot=(ef.x, ef.y, ef.z))
    ellipsoid("knee_wing", knee + side * 0.13 - front * 0.03, (0.09, 0.10, 0.028), STEEL,
              rot=(Vector((0, 0, 1)).rotation_difference(side).to_euler()))
    before = set(col.objects)
    boot(boot_name, foot)
    new = [o for o in col.objects if o not in before]
    m = Matrix.Translation(foot) @ Matrix.Scale(boot_scale, 4) @ Matrix.Translation(-Vector(foot))
    for o in new:
        o.matrix_world = m @ o.matrix_world


def build_legs():
    leg((-0.25, -0.02, 0.88), (-0.30, -0.10, 0.52), (-0.32, -0.06, 0.20), (-0.32, -0.12, 0.0), -1, "bootL")
    leg((0.25, -0.05, 0.86), (0.43, -0.44, 0.80), (0.46, -0.36, 0.58), (0.47, -0.30, 0.405), 1, "bootR")


def boot(name, base):
    """Sabaton: sole, overlapping lames down the instep, pointed toe cap, ankle ring and round ankle discs."""
    b = Vector(base)
    rbox(name + "_sole", b + Vector((0, -0.04, 0.035)), (0.30, 0.44, 0.07), STEEL, bevel=0.03)
    ellipsoid(name + "_heel", b + Vector((0, 0.07, 0.12)), (0.15, 0.14, 0.12), STEEL)
    for i in range(3):                       # lames, each overlapping the next one toward the toe
        t = i / 2
        ellipsoid(name + "_lame", b + Vector((0, -0.02 - 0.09 * t, 0.17 - 0.045 * t)),
                  (0.152 - 0.008 * i, 0.075, 0.085), STEEL, rot=(math.radians(-35 - 10 * i), 0, 0))
    ellipsoid(name + "_toe", b + Vector((0, -0.21, 0.075)), (0.13, 0.14, 0.075), STEEL, rot=(math.radians(-8), 0, 0))
    torus(name + "_cuff", b + Vector((0, 0.04, 0.24)), 0.175, 0.028, STEEL)
    for sx in (-1, 1):
        segment(name + "_ankle", b + Vector((sx * 0.13, 0.05, 0.2)), b + Vector((sx * 0.185, 0.05, 0.2)), 0.065, 0.06,
                STEEL, seg=24)
        ellipsoid(name + "_ankle_bolt", b + Vector((sx * 0.19, 0.05, 0.2)), (0.012, 0.025, 0.025), STEEL)


def curve_tube(name, pts, r, material, closed=False):
    """One smooth tube mesh through points (rolled hems, piping)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1.0)
    sp.use_cyclic_u = closed
    cu.use_fill_caps = True
    tmp = bpy.data.objects.new(name, cu)
    col.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    o = link(bpy.data.objects.new(name, me), material)
    for p in me.polygons:
        p.use_smooth = True
    return o


def smooth_path(pts, iters=3):
    for _ in range(iters):
        pts = [pts[0]] + [(Vector(a) + 2 * Vector(b) + Vector(c)) / 4 for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:])] + [pts[-1]]
    return [tuple(p) for p in pts]


def tube(name, pts, r, material):
    """Pipe through points, with a flange ring at each bend."""
    for p0, p1 in zip(pts[:-1], pts[1:]):
        segment(name, p0, p1, r, r, material, seg=20, caps=True)
    for p in pts[1:-1]:
        ellipsoid(name + "_elbow", p, (r * 1.05, r * 1.05, r * 1.05), material, seg=20, rings=12)
    for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        d = (Vector(q) - Vector(p)).normalized()
        e = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        torus(name + "_flange", Vector(p) + d * 0.02, r * 1.15, r * 0.35, material, rot=(e.x, e.y, e.z), seg=24)


def build_base():
    # stepped round plinth
    plinth = lathe("base", [(0, -0.25), (1.16, -0.25), (1.19, -0.22), (1.19, -0.10), (1.15, -0.07), (1.10, -0.07),
                            (1.08, -0.045), (1.08, -0.012), (1.05, 0.0), (0, 0.0)], BRONZE, seg=128)
    sharp(plinth, 40)
    ring = []
    for i in range(36):
        a = 2 * math.pi * i / 36
        ring.append(((1.13 * math.cos(a), 1.13 * math.sin(a), 0.5), (0, 0, -1)))
    rivets(ring, [plinth], r=0.016, name="base_rivets", material=BRONZE)

    # finned cylinder under the raised foot (engine-like cooling fins), cap with recessed top
    C = (0.47, -0.15, 0)
    prof = [(0, 0.0), (0.36, 0.0)]
    z = 0.0
    for i in range(4):
        prof += [(0.36, z + 0.05), (0.295, z + 0.05), (0.295, z + 0.085), (0.36, z + 0.085)]
        z += 0.085
    prof += [(0.36, 0.33), (0.295, 0.33), (0.295, 0.345), (0.385, 0.345), (0.385, 0.405), (0.30, 0.405),
             (0.285, 0.39), (0, 0.39)]
    cyl = lathe("block_cyl", prof, BRONZE, seg=96, center=C)
    add_mod(cyl, "BEVEL", width=0.006, segments=2, limit_method="ANGLE")
    sharp(cyl, 40)
    tops = [((C[0] + 0.345 * math.cos(a), C[1] + 0.345 * math.sin(a), 1.0), (0, 0, -1))
            for a in [2 * math.pi * i / 18 for i in range(18)]]
    rivets(tops, [cyl], r=0.014, name="cap_rivets", material=BRONZE)

    # slotted housing on the front-left of the cylinder ("E" profile) with a round boss on its side
    hz = math.radians(-28)
    hc = Vector((C[0] - 0.24, C[1] - 0.25, 0.2))
    rot = Matrix.Rotation(hz, 3, "Z")
    house = rbox("housing", hc, (0.26, 0.22, 0.40), BRONZE, bevel=0.012, rot=(0, 0, hz))
    apply_all(house)
    for zz in (0.085, 0.185, 0.285):
        cut = rbox("slot", hc + rot @ Vector((0.04, -0.09, zz - 0.2)), (0.22, 0.14, 0.045), None, bevel=0.0, rot=(0, 0, hz))
        apply_all(cut)
        boolean(house, cut)
    sharp(house, 40)
    side = rot @ Vector((-1, 0, 0))
    boss_c = hc + rot @ Vector((-0.13, 0.0, 0.06))
    segment("boss", boss_c, boss_c + side * 0.05, 0.055, 0.05, BRONZE, seg=24)
    ellipsoid("boss_bolt", boss_c + side * 0.055, (0.022, 0.022, 0.022), STEEL_DK)

    # pipes and junction boxes on the plinth behind the figure
    tube("pipe", [(0.12, 0.55, 0.0), (0.12, 0.55, 0.22), (0.30, 0.30, 0.22), (0.36, 0.12, 0.22)], 0.045, BRONZE)
    tube("pipe", [(-0.30, 0.62, 0.0), (-0.30, 0.62, 0.14), (-0.05, 0.62, 0.14), (-0.05, 0.62, 0.0)], 0.038, BRONZE)
    tube("pipe", [(0.62, 0.30, 0.0), (0.62, 0.30, 0.12), (0.62, 0.10, 0.12)], 0.035, BRONZE)
    for (bx, by, bw, bh, ang) in ((-0.55, 0.50, 0.24, 0.26, 35), (0.30, 0.72, 0.20, 0.18, -10)):
        a = math.radians(ang)
        bc = Vector((bx, by, bh / 2))
        b = rbox("junction", bc, (bw, 0.16, bh), BRONZE, bevel=0.01, rot=(0, 0, a))
        apply_all(b)
        out = Matrix.Rotation(a, 3, "Z") @ Vector((0, 1, 0))
        # recessed square frame on the outward face
        cut = rbox("frame_cut", bc + out * 0.08, (bw * 0.72, 0.04, bh * 0.72), None, bevel=0.0, rot=(0, 0, a))
        apply_all(cut)
        boolean(b, cut)
        rbox("frame_inner", bc + out * 0.07, (bw * 0.44, 0.02, bh * 0.44), BRONZE, bevel=0.005, rot=(0, 0, a))
        sharp(b, 40)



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
pts += poly([(-0.42, 2.86), (-0.22, 2.95), (0.0, 2.93), (0.22, 2.95), (0.42, 2.86)], 3)   # crown seam
pts += mirror_x(poly([(0.42, 2.385), (0.15, 2.385)], 5))                    # cheekbone plate top
pts += mirror_x(poly([(0.44, 2.30), (0.33, 2.235)], 2))                     # cheekbone plate lower edge
pts += poly([(-0.28, 2.27), (0.28, 2.27)], 12)                              # mouth plate outline
pts += mirror_x(poly([(0.28, 2.225), (0.23, 2.225), (0.23, 2.085)], 2))
pts += poly([(-0.20, 2.085), (0.20, 2.085)], 8)
pts += poly([(-0.15, 1.94), (0.15, 1.94)], 5)                               # chin
targets = [o for o in mask_parts]
riv = rivets(pts, targets, r=0.017, name="mask_rivets")

# chibi proportions: the head (hood + mask) is scaled up around the neck
HEAD_SCALE = 1.2
PIVOT = Vector((0, -0.05, 1.86))
M = Matrix.Translation(PIVOT) @ Matrix.Scale(HEAD_SCALE, 4) @ Matrix.Translation(-PIVOT)
head_objs = set(n for n in ("hood", "hood_rim", "mask_rivets"))
for o in col.objects:
    if o.type == "MESH" and (o.name.split(".")[0] in head_objs or o in mask_parts or o.name.split(".")[0] in (
            "eyeback", "mouthback", "grill_bar", "grill_post", "eyeball", "iris", "pupil", "glint", "head", "forehead_plate", "face_plate", "mouth_plate", "chin_plate", "eye_frame", "cheek_plate")):
        o.matrix_world = M @ o.matrix_world



def cloth_drape(cloth_obj, colliders, pin_z, frames=60, wind=(0.0, 0.0), bending=0.4, out_log=True, stiffness=12.0, keep=0.0, smooth_iters=25):
    """Drop a sheet under gravity onto collider objects; the top (z > pin_z) stays pinned. Bakes the result into the mesh."""
    scene = bpy.context.scene
    saved = [(m.type, {k: getattr(m, k) for k in ("thickness", "offset", "levels", "render_levels") if hasattr(m, k)})
             for m in cloth_obj.modifiers]
    for m in list(cloth_obj.modifiers):
        cloth_obj.modifiers.remove(m)
    rest = [v.co.copy() for v in cloth_obj.data.vertices]
    vg = cloth_obj.vertex_groups.new(name="pin")
    vg.add([v.index for v in cloth_obj.data.vertices if v.co.z > pin_z], 1.0, "REPLACE")
    for c in colliders:
        c.modifiers.new("collision", "COLLISION")
        c.collision.thickness_outer = 0.02
        c.collision.cloth_friction = 8.0
    cm = cloth_obj.modifiers.new("cloth", "CLOTH")
    st = cm.settings
    st.quality = 6
    st.mass = 0.25
    st.tension_stiffness = st.compression_stiffness = stiffness
    st.shear_stiffness = stiffness * 0.5
    st.bending_stiffness = bending
    st.air_damping = 1.5
    st.pin_stiffness = 2.0
    st.vertex_group_mass = "pin"
    cm.collision_settings.distance_min = 0.012
    cm.collision_settings.use_self_collision = True
    cm.collision_settings.self_distance_min = 0.008
    cm.point_cache.frame_start, cm.point_cache.frame_end = 1, frames
    if wind != (0.0, 0.0):
        bpy.ops.object.effector_add(type="WIND", location=(3.0, 0.0, 0.6), rotation=(0, math.radians(-90), 0))
        f = bpy.context.active_object                  # blowing toward -X (image-left)
        f.name = "wind"
        f.field.strength = wind[0]
        f.field.flow = wind[1]
    scene.frame_start, scene.frame_end = 1, frames
    for fr in range(1, frames + 1):
        scene.frame_set(fr)
        if out_log and fr % 10 == 0:
            print("cloth frame", fr, flush=True)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(cloth_obj.evaluated_get(dg))
    old = cloth_obj.data
    cloth_obj.modifiers.clear()
    cloth_obj.data = me
    bpy.data.meshes.remove(old)
    if len(me.vertices) == len(rest):
        # keep only the broad drape: smooth the displacement field, then add a share of it to the sculpted shape
        delta = [v.co - r for v, r in zip(me.vertices, rest)]
        nbrs = [[] for _ in me.vertices]
        for e in me.edges:
            a, b = e.vertices
            nbrs[a].append(b)
            nbrs[b].append(a)
        for _ in range(smooth_iters):
            delta = [(d + sum((delta[j] for j in nb), Vector()) / max(1, len(nb))) * 0.5 if nb else d
                     for d, nb in zip(delta, nbrs)]
        for v, r, d in zip(me.vertices, rest, delta):
            v.co = r + d * (1.0 - keep)
    for c in colliders:
        for m in list(c.modifiers):
            if m.type == "COLLISION":
                c.modifiers.remove(m)
    for o in [o for o in col.objects if o.name.startswith("wind")]:
        bpy.data.objects.remove(o)
    scene.frame_set(1)
    for kind, kw in saved:
        m = cloth_obj.modifiers.new(kind.lower(), kind)
        for k, v in kw.items():
            setattr(m, k, v)
    for p in cloth_obj.data.polygons:
        p.use_smooth = True


if not os.environ.get("NO_CLOTH"):
    COLLIDE = ("hood", "cowl", "tunic", "belt", "pauldron", "pauldron_plate", "upperarm", "elbow", "forearm", "fist_l",
               "fist_r", "thigh", "knee", "shin", "bootL", "bootR", "base", "block_cyl", "housing", "pipe", "junction")
    colliders = [o for o in col.objects if o.type == "MESH" and o.name.split(".")[0] in COLLIDE]
    cloth_drape(cape, colliders, pin_z=1.70, frames=int(os.environ.get("CLOTH_FRAMES", "24")), wind=(25.0, 0.3),
                stiffness=40.0, bending=4.0, keep=float(os.environ.get("CLOTH_KEEP", "0.45")))



def fuse(objs, name, voxel=0.012, blend_rings=3, smooth_factor=0.7, smooth_repeat=6, group_of=None):
    """Fuse many parts into one sculpt-like volume: voxel remesh, colours taken back from the nearest original part,
    junctions between former parts smoothed into soft fillets."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    mats, src = [], bmesh.new()
    owner_layer = src.faces.layers.int.new("owner")
    for k, o in enumerate(objs):
        ev = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev)
        me.transform(o.matrix_world)
        m = o.material_slots[0].material if o.material_slots else None
        if m not in mats:
            mats.append(m)
        tmp = bmesh.new()
        tmp.from_mesh(me)
        lay = tmp.faces.layers.int.new("owner")
        for f in tmp.faces:
            f[lay] = k
        tmp.to_mesh(me)
        tmp.free()
        src.from_mesh(me)
        bpy.data.meshes.remove(me)
    owner_layer = src.faces.layers.int.get("owner")
    src.faces.ensure_lookup_table()
    # parts of one group (a limb and its rings, a fist and its fingers) are one owner: no smoothing between them
    gid = {}
    groups = [gid.setdefault(group_of(o) if group_of else k, len(gid)) for k, o in enumerate(objs)]
    face_owner = [groups[f[owner_layer]] for f in src.faces]
    obj_of_group = {}
    for k, g in enumerate(groups):
        obj_of_group.setdefault(g, k)
    obj_mat = [mats.index(o.material_slots[0].material if o.material_slots else None) for o in objs]
    tree = BVHTree.FromBMesh(src)
    me = bpy.data.meshes.new(name)
    src.to_mesh(me)
    src.free()
    fused = bpy.data.objects.new(name, me)
    col.objects.link(fused)
    add_mod(fused, "REMESH", mode="VOXEL", voxel_size=voxel, adaptivity=0.0)
    apply_all(fused)
    me = fused.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    vown = np.empty(n, dtype=np.int32)
    for i in range(n):
        hit = tree.find_nearest(Vector(co[i]))
        vown[i] = face_owner[hit[2]] if hit[2] is not None else 0
    ev = np.empty(len(me.edges) * 2, dtype=np.int32)
    me.edges.foreach_get("vertices", ev)
    ev = ev.reshape(-1, 2)
    # junction vertices: an edge joins two different original parts; grow the zone ring by ring with falloff
    w = np.zeros(n)
    seam = vown[ev[:, 0]] != vown[ev[:, 1]]
    w[ev[seam].ravel()] = 1.0
    for r in range(blend_rings):
        grow = np.maximum(w[ev[:, 0]], w[ev[:, 1]]) * (1.0 - 1.0 / (blend_rings + 1))
        np.maximum.at(w, ev[:, 0], grow)
        np.maximum.at(w, ev[:, 1], grow)
    vg = fused.vertex_groups.new(name="junction")
    for i in np.nonzero(w > 0.01)[0]:
        vg.add([int(i)], float(w[i]), "REPLACE")
    # face material: majority material of its vertices
    for m in mats:
        me.materials.append(m)
    vmat = np.array([obj_mat[obj_of_group[g]] for g in range(len(gid))])[vown]
    pv = np.empty(sum(len(p.vertices) for p in me.polygons), dtype=np.int32)
    me.polygons.foreach_get("vertices", pv)
    loop_total = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("loop_total", loop_total)
    starts = np.concatenate(([0], np.cumsum(loop_total)[:-1]))
    fm = np.array([np.bincount(vmat[pv[s:s + t]]).argmax() for s, t in zip(starts, loop_total)], dtype=np.int32)
    me.polygons.foreach_set("material_index", fm)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    add_mod(fused, "SMOOTH", factor=smooth_factor, iterations=smooth_repeat, vertex_group="junction")
    add_mod(fused, "CORRECTIVE_SMOOTH", factor=0.15, iterations=2, smooth_type="SIMPLE")
    apply_all(fused)
    for o in objs:
        bpy.data.objects.remove(o)
    print("fused", name, len(fused.data.vertices), "verts", len(fused.data.polygons), "faces", flush=True)
    return fused


def boundary_loops(me):
    """Ordered vertex chains along the open edges of a mesh."""
    from collections import defaultdict
    count = defaultdict(int)
    for p in me.polygons:
        for k in p.edge_keys:
            count[k] += 1
    adj = defaultdict(list)
    for (a, b), c in count.items():
        if c == 1:
            adj[a].append(b)
            adj[b].append(a)
    seen, loops = set(), []
    for start in list(adj):
        if start in seen:
            continue
        chain, prev, cur = [start], None, start
        seen.add(start)
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            seen.add(cur)
            chain.append(cur)
        loops.append(chain)
    return loops


if not os.environ.get("NO_EDGES"):
    # rolled rim around the hood opening: rays from the front just outside the opening ellipse
    hood_o = next(o for o in col.objects if o.name == "hood")
    bpy.context.view_layer.update()
    ez, ex, ezr = 1.86 + (2.32 - 1.86) * HEAD_SCALE, 0.555 * HEAD_SCALE, 0.76 * HEAD_SCALE
    rim_pts = []
    for i in range(121):
        a = math.radians(-60 + 300 * i / 120)       # skip the open bottom of the opening
        x, z = ex * 1.05 * math.cos(a), ez + ezr * 1.03 * math.sin(a)
        hit = surface_point((x, -3, z), (0, 1, 0), [hood_o])
        if hit:
            rim_pts.append(tuple(hit[1] + hit[2] * 0.012 + Vector((0, 0.02, 0))))
    if len(rim_pts) > 10:
        curve_tube("hood_rimroll", smooth_path(rim_pts, 4), 0.042, CLOTH)
    # rolled hem along the cape's open edges (front edges and hem; the top stays under the hood)
    me = cape.data
    for chain in boundary_loops(me):
        pts = [cape.matrix_world @ me.vertices[i].co for i in chain]
        pts = [p for p in pts if p.z < 1.75]
        if len(pts) > 8:
            curve_tube("cape_hem", smooth_path([tuple(p + Vector((0, 0.025, 0)) if p.y > 0 else p) for p in pts], 2),
                       0.03, CLOTH)


if not os.environ.get("NO_FUSE"):
    FUSE = ("cape", "hood", "cowl", "tunic", "pauldron", "upperarm", "elbow", "forearm", "bracer_ring", "cuff",
            "fist_l", "fist_r", "thigh", "knee", "shin", "bootL", "bootR")
    body_parts = [o for o in col.objects if o.type == "MESH" and o.name.split(".")[0].startswith(FUSE)]
    print("fusing", len(body_parts), "parts", flush=True)
    GROUPS = {"pauldron": "pauldron", "upperarm": "arm", "elbow": "arm", "forearm": "arm", "bracer_ring": "arm",
              "cuff": "arm", "fist_l": "fist", "fist_r": "fist", "thigh": "leg", "knee": "leg", "shin": "leg",
              "bootL": "boot", "bootR": "boot"}

    def group_of(o):
        n = o.name.split(".")[0]
        for k, g in GROUPS.items():
            if n.startswith(k):
                return g
        return n
    body = fuse(body_parts, "body", voxel=float(os.environ.get("VOXEL", "0.009")), group_of=group_of)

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
    o.parent = RIG


RIG = bpy.data.objects.new("light_rig", None)   # studio lights turn with the camera, like a product shoot
col.objects.link(RIG)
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
    "legs": (1.2, -4.4, 1.0),   # close-up on legs, boots and the machine block
}
TARGETS = {"face": (0, 0, 2.5), "legs": (0.1, 0, 0.42)}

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
    RIG.rotation_euler = (0, 0, math.atan2(loc.x, -loc.y))
    tgt = Vector(TARGETS.get(v, (0, 0, 1.6)))
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 85 if v in TARGETS else 62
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
