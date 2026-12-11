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


