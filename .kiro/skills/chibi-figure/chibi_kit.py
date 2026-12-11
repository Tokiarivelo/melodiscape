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


# ---------------------------------------------------------------- studio, render, export
VIEWS = {
    "front": (0, -9.0, 2.0),
    "back": (0, 9.0, 2.0),
    "bl": (-6.3, 6.3, 2.2),   # behind, from the image-left side
    "br": (6.3, 6.3, 2.2),
    "fl": (4.5, -7.8, 3.2),   # three-quarter front, slightly from above (product-shot angle)
    "face": (0, -4.0, 2.5),   # close-up on the head
}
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


def render_views(out, views, samples=32, res=520, target_z=1.6, face_z=2.5):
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
        tgt = Vector((0, 0, face_z if v == "face" else target_z))
        cam.location = loc
        cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        cam_data.lens = 85 if v == "face" else 62
        scene.render.filepath = os.path.join(out, v + ".png")
        bpy.ops.render.render(write_still=True)
        print("rendered", v, flush=True)


def export(out, name="chibi"):
    """GLB (colours), STL (printing; overlapping shells, slicers union them) and the .blend."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.select_set(o.type == "MESH")
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ".glb"), use_selection=True, export_apply=True)
    bpy.ops.wm.stl_export(filepath=os.path.join(out, name + ".stl"), export_selected_objects=True, apply_modifiers=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, name + ".blend"))


def scale_group(objs, factor, pivot):
    """Chibi proportions: scale a finished group (the head) around a pivot (the neck)."""
    m = Matrix.Translation(pivot) @ Matrix.Scale(factor, 4) @ Matrix.Translation(-Vector(pivot))
    for o in objs:
        o.matrix_world = m @ o.matrix_world
