"""Chibi figure toolkit for headless Blender (bpy 5.x): shapes, armour plates, facets, cloth folds, materials,
studio light rig, multi-view render, export. Used by the `chibi-figure` skill; see SKILL.md there.

Usage in a character script (Z up, figure faces -Y, base top at z = 0, image-left = -X):

    import sys; sys.path.insert(0, "<path to this folder>")
    import bpy  # must be imported before bmesh
    from chibi_kit import *
    new_scene()
    SKIN = mat("steel", (0.36, 0.37, 0.39), metal=0.85, rough=0.5); fabric(SKIN, strength=0.02, ao_dark=0.55)
    ... build parts ...
    studio(); render_views(out_dir, ["front", "fl", "back", "bl", "br", "face"], samples=96, res=800)
    export(out_dir)   # chibi.glb, chibi.stl, chibi.blend
"""
import math
import os
import sys

import bpy  # noqa: F401  (must be imported before bmesh)
import bmesh
from mathutils import Matrix, Vector, noise

col = None


def new_scene():
    """Empty factory scene; sets the module-level collection used by every builder."""
    global col
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.context.scene.collection
    return bpy.context.scene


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


def rivets(points_xz, targets, r=0.017, name="rivet", material=None):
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
    return from_bm(bm, name, material)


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
    for solver in ("EXACT", "FLOAT"):   # EXACT first; FLOAT only as a fallback (check its result)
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


def radial_wedge(name, C, edge_fn, target, a_max=120, n=160, r0=0.25, r1=2.6, z_bottom=0.6):
    """Cutter for a mask / hood / helmet opening whose edge is a curve on the head: a solid swept by rays from C (a
    point inside the head) between the edge and far below, for azimuths +-a_max (0 = front, -Y). edge_fn(deg) -> z of
    the edge. Each edge point is ray-cast onto `target` (the shell to cut), so the cut walls are radial: the opening
    gets a rim of constant thickness all the way round. A prism along Y slices the sides obliquely instead (wide,
    slanted ledges by the ears, generation 2)."""
    C = Vector(C)
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        deg = -a_max + 2 * a_max * i / n
        ph = math.radians(deg)
        z = edge_fn(deg)
        hit = surface_point((math.sin(ph) * 3.0, -math.cos(ph) * 3.0 + C.y, z), (-math.sin(ph), math.cos(ph), 0),
                            [target])
        p = hit[1] if hit else Vector((math.sin(ph) * 0.8, -math.cos(ph) * 0.8 + C.y, z))
        top = (p - C).normalized()
        bot = (Vector((math.sin(ph) * 0.8, -math.cos(ph) * 0.8, z_bottom)) - C).normalized()
        rows.append([bm.verts.new(C + r0 * top), bm.verts.new(C + r1 * top), bm.verts.new(C + r1 * bot),
                     bm.verts.new(C + r0 * bot)])
    for a, b in zip(rows[:-1], rows[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(bm, name, None, smooth=False)


def ear(c, sx, material, size=1.0, turn_deg=20):
    """Big round chibi ear standing off the side of the head: a disc facing outward and turned forward, a hollow
    (concha), an inner fold and a root toward the head. Fuse the four parts as one group ("ear")."""
    rz = math.radians(-turn_deg * sx)
    out = Vector((math.cos(rz) * sx, math.sin(rz) * sx, 0))
    c = Vector(c)
    e = ellipsoid("ear", c, (0.075 * size, 0.14 * size, 0.17 * size), material, rot=(0, 0, rz))
    boolean(e, ellipsoid("ear_cut", c + out * 0.055 * size, (0.05 * size, 0.09 * size, 0.115 * size), material,
                         rot=(0, 0, rz)))
    fold = ellipsoid("ear_in", c + out * 0.012 * size + Vector((0, 0.01, -0.03)) * size,
                     (0.03 * size, 0.045 * size, 0.065 * size), material, rot=(0, 0, rz))
    root = ellipsoid("ear_root", c - out * 0.095 * size + Vector((0, 0.01, 0)), (0.08 * size, 0.10 * size, 0.12 * size),
                     material)
    return [e, fold, root]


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


def half_to_full(right):
    """Mirror a list of (x, z) going from the outside to the centre into a full left-to-right polyline."""
    left = [(-x, z) for (x, z) in right]
    return left + list(reversed(right))[1:]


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


def bands(name, p0, p1, radii, ts, minor=0.018, material=None):
    """Armour rings around a limb between p0 and p1 at fractions ts."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    e = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    for r, t in zip(radii, ts):
        torus(name, p0.lerp(p1, t), r, minor, material, rot=(e.x, e.y, e.z))


# ---------------------------------------------------------------- sculpt pass: drape, fuse, rolled edges, armour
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


def leg(hip, knee, ankle, foot, sx, boot_name, material, boot_scale=1.25):
    """Armoured leg: thigh, knee cop with rim and side wing, oval greave with rims and a front ridge, big sabaton."""
    hip, knee, ankle = Vector(hip), Vector(knee), Vector(ankle)
    segment("thigh", hip, knee, 0.2, 0.18, material)
    axis = (ankle - knee).normalized()
    front = (Vector((0, -1, 0)) - axis * axis.dot(Vector((0, -1, 0)))).normalized()
    side = axis.cross(front).normalized() * (1 if axis.cross(front).x * sx > 0 else -1)
    # greave: oval, flaring toward the ankle, rims at both ends, raised ridge down the front
    segment("shin", knee, ankle, 0.175, 0.205, material, scale_y=0.88)
    e = Vector((0, 0, 1)).rotation_difference(axis).to_euler()
    for t, r in ((0.12, 0.185), (0.9, 0.212)):
        torus("shin_rim", knee.lerp(ankle, t), r, 0.022, material, scale=(1.0, 0.9, 1.0), rot=(e.x, e.y, e.z))
    mid = knee.lerp(ankle, 0.5)
    ellipsoid("shin_ridge", mid + front * 0.165, (0.032, 0.03, (ankle - knee).length * 0.4), material, rot=(e.x, e.y, e.z))
    # knee cop: domed plate with a rolled rim and a fan-shaped wing on the outer side
    ef = Vector((0, 0, 1)).rotation_difference(front).to_euler()
    ellipsoid("knee", knee + front * 0.07, (0.165, 0.165, 0.1), material, rot=(ef.x, ef.y, ef.z))
    torus("knee_rim", knee + front * 0.065, 0.155, 0.026, material, rot=(ef.x, ef.y, ef.z))
    ellipsoid("knee_boss", knee + front * 0.16, (0.06, 0.06, 0.03), material, rot=(ef.x, ef.y, ef.z))
    ellipsoid("knee_wing", knee + side * 0.13 - front * 0.03, (0.09, 0.10, 0.028), material,
              rot=(Vector((0, 0, 1)).rotation_difference(side).to_euler()))
    before = set(col.objects)
    boot(boot_name, foot, material)
    new = [o for o in col.objects if o not in before]
    m = Matrix.Translation(foot) @ Matrix.Scale(boot_scale, 4) @ Matrix.Translation(-Vector(foot))
    for o in new:
        o.matrix_world = m @ o.matrix_world


def boot(name, base, material):
    """Sabaton: sole, overlapping lames down the instep, pointed toe cap, ankle ring and round ankle discs."""
    b = Vector(base)
    rbox(name + "_sole", b + Vector((0, -0.04, 0.035)), (0.30, 0.44, 0.07), material, bevel=0.03)
    ellipsoid(name + "_heel", b + Vector((0, 0.07, 0.12)), (0.15, 0.14, 0.12), material)
    for i in range(3):                       # lames, each overlapping the next one toward the toe
        t = i / 2
        ellipsoid(name + "_lame", b + Vector((0, -0.02 - 0.09 * t, 0.17 - 0.045 * t)),
                  (0.152 - 0.008 * i, 0.075, 0.085), material, rot=(math.radians(-35 - 10 * i), 0, 0))
    ellipsoid(name + "_toe", b + Vector((0, -0.21, 0.075)), (0.13, 0.14, 0.075), material, rot=(math.radians(-8), 0, 0))
    torus(name + "_cuff", b + Vector((0, 0.04, 0.24)), 0.175, 0.028, material)
    for sx in (-1, 1):
        segment(name + "_ankle", b + Vector((sx * 0.13, 0.05, 0.2)), b + Vector((sx * 0.185, 0.05, 0.2)), 0.065, 0.06,
                material, seg=24)
        ellipsoid(name + "_ankle_bolt", b + Vector((sx * 0.19, 0.05, 0.2)), (0.012, 0.025, 0.025), material)


# ---------------------------------------------------------------- studio, render, export
VIEWS = {
    "front": (0, -9.0, 2.0),
    "back": (0, 9.0, 2.0),
    "bl": (-6.3, 6.3, 2.2),   # behind, from the image-left side
    "br": (6.3, 6.3, 2.2),
    "fl": (4.5, -7.8, 3.2),   # three-quarter front, slightly from above (product-shot angle)
    "face": (0, -4.0, 2.5),   # close-up on the head
    "legs": (1.2, -4.4, 1.0),  # close-up on legs, boots and props
}
# views rendered with an orthographic camera (name -> ortho scale): front and side at one scale, no perspective
ORTHO = {}
TARGETS = {"face": (0, 0, 2.5), "legs": (0.1, 0, 0.42)}
RIG = None


def area(name, loc, target, energy, size, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.size, l.color = energy, size, color
    o = bpy.data.objects.new(name, l)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(o)
    o.parent = RIG


def studio(bg=(0.01, 0.016, 0.05), exposure=-0.9):
    """Dark-navy product-shot studio. The light rig turns with the camera so back views keep relief."""
    global RIG
    scene = bpy.context.scene
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (*bg, 1)
    RIG = bpy.data.objects.new("light_rig", None)
    col.objects.link(RIG)
    area("key", (-3.5, -5.0, 5.5), (0, 0, 1.6), 1500, 3.5)
    area("fill", (4.5, -4.0, 2.5), (0, 0, 1.6), 220, 4.0, (0.85, 0.9, 1.0))
    area("rim", (0.5, 5.0, 4.5), (0, 0, 2.0), 700, 3.0, (0.7, 0.8, 1.0))
    area("rim2", (-4.0, 3.0, 3.0), (0, 0, 1.5), 350, 2.0, (0.6, 0.7, 1.0))
    area("top", (0, -1, 7), (0, 0, 2), 400, 3.0)
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure


def studio_white(world=0.55):
    """White product-shot studio (vinyl toys): white world, soft key/fill/top/rim, a shadow-catcher floor.
    Renders are transparent: call flatten_white(out, views) after render_views to put them on white."""
    global RIG
    scene = bpy.context.scene
    w = bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = world
    RIG = bpy.data.objects.new("light_rig", None)
    col.objects.link(RIG)
    area("key", (-4.0, -5.0, 6.0), (0, 0, 1.8), 1300, 4.0)
    area("fill", (5.0, -4.0, 2.5), (0, 0, 1.6), 350, 5.0)
    area("top", (0, 1.0, 8.0), (0, 0, 2.0), 500, 5.0)
    area("rim", (2.0, 5.0, 4.0), (0, 0, 2.0), 300, 3.0)
    floor = rbox("floor", (0, 0, -0.5), (60, 60, 1.0), mat("floor", (1, 1, 1), rough=0.9), bevel=0)
    floor.is_shadow_catcher = True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.exposure = 0.0


def flatten_white(out, views):
    from PIL import Image
    for v in views:
        f = os.path.join(out, v + ".png")
        im = Image.open(f).convert("RGBA")
        im.save(os.path.join(out, v + "_rgba.png"))      # kept for score.py (alpha = silhouette)
        Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im).convert("RGB").save(f)


def fit_view(ref_path, target=(0, 0, 1.6), dist=7.6, az=range(-40, 41, 8), el=range(0, 31, 6), lens=62, res=240):
    """Find the camera that sees the figure like the reference: silhouette renders (1-sample Cycles, alpha) on an
    azimuth x elevation grid, scored with score.py (IoU after bbox alignment, so only the shape counts).
    Azimuth 0 = straight in front (-Y), positive toward the figure's left (+X). Returns (location, iou)."""
    import tempfile
    from PIL import Image
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import score as S
    scene = bpy.context.scene
    keep = (scene.render.engine, scene.render.film_transparent, scene.render.resolution_x, scene.render.resolution_y,
            scene.camera, scene.render.filepath)
    cy = scene.cycles
    keep_cy = (cy.samples, cy.use_denoising, cy.max_bounces, scene.render.use_persistent_data)
    hidden = [o for o in col.objects if o.type == "MESH" and (o.is_shadow_catcher or o.name.startswith("floor"))]
    for o in hidden:
        o.hide_render = True
    cam = bpy.data.objects.new("fitcam", bpy.data.cameras.new("fitcam"))
    col.objects.link(cam)
    cam.data.lens = lens
    scene.camera = cam
    # Workbench/EEVEE need a GPU (EGL) that headless containers lack: 1-sample Cycles, alpha is all we need
    scene.render.engine = "CYCLES"
    cy.samples, cy.use_denoising, cy.max_bounces, scene.render.use_persistent_data = 1, False, 0, True
    scene.render.film_transparent = True
    ref = S.load_ref(ref_path)
    scene.render.resolution_x, scene.render.resolution_y = (res, int(res * ref.height / ref.width))
    tmp = os.path.join(tempfile.mkdtemp(), "fit.png")
    best = (None, -1.0)
    t = Vector(target)
    for e in el:
        for a in az:
            ar, er = math.radians(a), math.radians(e)
            loc = t + dist * Vector((math.sin(ar) * math.cos(er), -math.cos(ar) * math.cos(er), math.sin(er)))
            cam.location = loc
            cam.rotation_euler = (t - loc).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            rep, _ = S.score(ref, Image.open(tmp))
            if rep["iou"] > best[1]:
                best = (tuple(round(v, 3) for v in loc), rep["iou"])
    print("fit_view best", best, "az/el grid", list(az), list(el), flush=True)
    (scene.render.engine, scene.render.film_transparent, scene.render.resolution_x, scene.render.resolution_y,
     scene.camera, scene.render.filepath) = keep
    cy.samples, cy.use_denoising, cy.max_bounces, scene.render.use_persistent_data = keep_cy
    for o in hidden:
        o.hide_render = False
    bpy.data.objects.remove(cam)
    return best


def score_view(ref_path, out, view="ref", log="scores.log"):
    """Score <out>/<view>.png (or its _rgba twin) against the reference, write <out>/<view>_diff.png, append one line
    to <out>/../scores.log so the rounds of the loop stay comparable."""
    from PIL import Image
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import score as S
    ren = os.path.join(out, view + "_rgba.png")
    ren_img = Image.open(ren) if os.path.exists(ren) else S.load_ref(os.path.join(out, view + ".png"))
    rep, parts = S.score(S.load_ref(ref_path), ren_img)
    S.diff_image(parts, os.path.join(out, view + "_diff.png"))
    wb = " ".join("%d%%:%+.1f" % (b["from_top_pct"], b["diff"]) for b in rep["worst_bands"][:3])
    line = "%s %s iou %.3f dE %s worst bands %s" % (out, view, rep["iou"], rep["mean_dE"], wb)
    print(line, flush=True)
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), log), "a") as f:
        f.write(line + "\n")
    return rep


def render_views(out, views, samples=32, res=520, target_z=1.6):
    scene = bpy.context.scene
    os.makedirs(out, exist_ok=True)
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    col.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = res
    scene.render.resolution_y = int(res * 1.25)
    for v in views:
        loc = Vector(VIEWS[v])
        RIG.rotation_euler = (0, 0, math.atan2(loc.x, -loc.y))
        tgt = Vector(TARGETS.get(v, (0, 0, target_z)))
        cam.location = loc
        cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        cam_data.lens = 85 if v in TARGETS else 62
        cam_data.type = "ORTHO" if v in ORTHO else "PERSP"
        if v in ORTHO:
            cam_data.ortho_scale = ORTHO[v]
        scene.render.filepath = os.path.join(out, v + ".png")
        bpy.ops.render.render(write_still=True)
        print("rendered", v, flush=True)


def export(out, name="chibi"):
    """GLB (colours), STL (printing; overlapping shells, slicers union them) and the .blend."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:   # never the studio floor / shadow catcher (generation 2 shipped a 60 x 60 slab)
        o.select_set(o.type == "MESH" and not o.is_shadow_catcher and not o.name.startswith("floor"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ".glb"), use_selection=True, export_apply=True)
    bpy.ops.wm.stl_export(filepath=os.path.join(out, name + ".stl"), export_selected_objects=True, apply_modifiers=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, name + ".blend"))


def scale_group(objs, factor, pivot):
    """Chibi proportions: scale a finished group (the head) around a pivot (the neck)."""
    m = Matrix.Translation(pivot) @ Matrix.Scale(factor, 4) @ Matrix.Translation(-Vector(pivot))
    for o in objs:
        o.matrix_world = m @ o.matrix_world
