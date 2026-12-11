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
    o.scale = (0.47, 0.44, 0.56)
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
    fore = shell_plate(o, "forehead_plate", [(-0.7, 3.4)] + brow + [(0.7, 3.4)], -2.0, 0.5, thick=0.035)
    under = half_to_full(UNDER_EYE)
    low = shell_plate(o, "face_plate", under + [(0.7, 1.7), (-0.7, 1.7)], -2.0, -0.05, thick=0.03)
    parts = [o, fore, low]

    # eye windows: top follows the brow (angry), bottom flat
    for sx in (-1, 1):
        win = [(sx * 0.40, 2.70), (sx * 0.085, 2.578), (sx * 0.085, 2.445), (sx * 0.40, 2.445)]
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
        ellipsoid("eyeball", (ex, -0.36, 2.52), (0.17, 0.08, 0.12), EYE_W)
        ix = ex - sx * 0.035
        ellipsoid("iris", (ix, -0.435, 2.51), (0.052, 0.012, 0.06), IRIS)
        ellipsoid("pupil", (ix, -0.444, 2.51), (0.026, 0.008, 0.03), PUPIL)
        ellipsoid("glint", (ix - sx * 0.018, -0.451, 2.532), (0.010, 0.004, 0.010), EYE_W)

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
    parts.append(rbox("chin", (0, -0.36, 1.985), (0.28, 0.10, 0.10), STEEL, bevel=0.03))
    return parts


