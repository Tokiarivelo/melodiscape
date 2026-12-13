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
    torus("cuff", R[2], 0.2, 0.03, STEEL, rot=(math.radians(70), math.radians(60), 0))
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


