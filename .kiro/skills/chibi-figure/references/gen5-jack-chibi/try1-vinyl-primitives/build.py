"""Smooth vinyl chibi from a selfie (generation 5): curly high-top hair, short sides, calm brown eyes, goatee,
charcoal tee with red lettering. Head and bust from the photo; legs, shoes and pose invented (the photo is a bust)."""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, "/home/user/melodiscape/.kiro/skills/chibi-figure")
import bpy  # noqa: E402,F401
import chibi_kit as K  # noqa: E402
from chibi_kit import (ellipsoid, lathe, mat, new_scene, segment, export, subsurf, add_mod, Vector, rbox,  # noqa: E402
                       shell_plate, torus, curve_tube, apply_all, boolean)

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--views", default="ref")
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--res", type=int, default=500)
ap.add_argument("--export", action="store_true")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

new_scene()
random.seed(7)


def vinyl(name, c, rough=0.45, metal=0.0, coat=0.0):
    return mat(name, c, metal=metal, rough=rough, coat=coat)


# colours measured on the photo (linear), a little more saturated for vinyl
SKIN = vinyl("skin", (0.17, 0.073, 0.040), rough=0.5)
SKIN_D = vinyl("skin_shadow", (0.30, 0.115, 0.065), rough=0.5)
LIPS = vinyl("lips", (0.20, 0.07, 0.055), rough=0.45)
HAIR = vinyl("hair", (0.012, 0.012, 0.014), rough=0.55)
FADE = vinyl("fade", (0.018, 0.016, 0.015), rough=0.75)
BEARD = vinyl("beard", (0.025, 0.02, 0.018), rough=0.75)
WHITE_E = vinyl("sclera", (0.78, 0.74, 0.70), rough=0.2, coat=0.5)
IRIS = vinyl("iris", (0.10, 0.04, 0.015), rough=0.15, coat=0.6)
PUPIL = vinyl("pupil", (0.006, 0.004, 0.003), rough=0.15, coat=0.6)
GLINT = mat("glint", (1, 1, 1), emit=(1, 1, 1))
TEE = vinyl("tee", (0.06, 0.058, 0.064), rough=0.8)
RED = vinyl("letters", (0.55, 0.02, 0.04), rough=0.5)
JEANS = vinyl("jeans", (0.035, 0.05, 0.09), rough=0.8)
SHOE = vinyl("shoe", (0.70, 0.70, 0.70), rough=0.5)
SOLE = vinyl("sole", (0.05, 0.05, 0.05), rough=0.6)
BASE = vinyl("base", (0.10, 0.10, 0.11), rough=0.35, coat=0.3)

HC = Vector((0, 0, 2.50))           # head centre
HR = (0.86, 0.80, 0.84)             # head radii

# ------------------------------------------------------------------ head: ball + broad lower face (full cheeks, jaw)
head = ellipsoid("head", HC, HR, SKIN, seg=96, rings=64)
face = ellipsoid("face", (0, -0.26, 1.95), (0.66, 0.52, 0.40), SKIN, seg=96, rings=64)
head = K.fuse([head, face], "head", voxel=0.012, blend_rings=8, smooth_factor=1.0, smooth_repeat=20)
add_mod(head, "SMOOTH", factor=1.0, iterations=10)
apply_all(head)


def on_face(x, z, lift=0.0, target=None):
    """Point on the front of the head at (x, z), pushed out by lift along the surface normal."""
    hit = K.surface_point((x, -3.0, z), (0, 1, 0), [target or head])
    return hit[1] + hit[2] * lift, hit[2]


# ------------------------------------------------------------------ hair
# short sides and back (fade): the head inflated, cut below the hairline by a radial wedge
HAIRLINE = [(0, 2.98), (22, 2.96), (36, 2.90), (46, 2.74), (56, 2.66), (70, 2.52), (84, 2.40), (100, 2.34),
            (130, 2.14), (160, 2.00), (180, 1.98)]


def hairline(deg):
    a = abs(deg)
    for (a0, z0), (a1, z1) in zip(HAIRLINE[:-1], HAIRLINE[1:]):
        if a <= a1:
            t = (a - a0) / (a1 - a0)
            t = t * t * (3 - 2 * t)
            return z0 + (z1 - z0) * t
    return HAIRLINE[-1][1]


print("STAGE fade = bpy.d", flush=True)
fade = bpy.data.objects.new("fade", head.data.copy())
K.link(fade)
fade.data.materials.clear()
fade.data.materials.append(FADE)
add_mod(fade, "DISPLACE", strength=0.022, mid_level=0.0, direction="NORMAL")
apply_all(fade)
boolean(fade, rbox("seam_cut", (0, 0.75, 1.45), (0.12, 0.9, 1.0), None, bevel=0))
boolean(fade, K.radial_wedge("hair_cut", (0, 0.0, 2.45), hairline, fade, a_max=179.5, n=160, z_bottom=0.4))
add_mod(fade, "BEVEL", width=0.02, segments=3, limit_method="ANGLE", angle_limit=math.radians(40))

# curly high top: a core mound and tight curls over it, taller at the front, narrower than the head
print("STAGE core = ellip", flush=True)
core = ellipsoid("hair_core", (0.0, -0.06, 3.02), (0.80, 0.80, 0.52), HAIR, seg=64, rings=48)
curls = [core]
n = 520
for i in range(n):
    # Fibonacci points on the upper half of the mound
    zf = 1 - 1.35 * (i + 0.5) / n   # 1 .. -0.35: curls below the mound's equator too (no smooth band)
    r = math.sqrt(max(0.0, 1 - zf * zf))
    th = i * math.pi * (3 - math.sqrt(5))
    x, y = r * math.cos(th), r * math.sin(th)
    front = max(0.0, -y)            # the front rises higher (the photo's high top leans forward)
    c = Vector((x * 0.80, y * 0.80 - 0.06, 3.02 + zf * ((0.52 + 0.16 * front) if zf > 0 else 0.52)))
    rr = random.uniform(0.07, 0.125)
    curls.append(ellipsoid("curl", c + Vector([random.uniform(-0.02, 0.02) for _ in range(3)]),
                           (rr, rr, rr * 0.9), HAIR, seg=16, rings=12))
print("STAGE hair = K.fus", flush=True)
for k in range(26):
    a = math.radians(-62 + 124 * k / 25 + random.uniform(-2, 2))
    rr = random.uniform(0.08, 0.12)
    hit = K.surface_point((math.sin(a) * 3, -math.cos(a) * 3, 2.98 + random.uniform(-0.05, 0.03)),
                          (-math.sin(a), math.cos(a), 0), [head])
    if hit:
        curls.append(ellipsoid("curl", hit[1] + hit[2] * 0.04, (rr, rr, rr * 0.9), HAIR, seg=16, rings=12))
hair = K.fuse(curls, "hair", voxel=0.02, blend_rings=1, smooth_factor=0.4, smooth_repeat=2, group_of=lambda o: "hair")

# ------------------------------------------------------------------ face
print("STAGE EZ, EX = 2.1", flush=True)
EZ, EX = 2.13, 0.33
for sx in (-1, 1):
    x = EX * sx
    p, nrm = on_face(x, EZ)
    c = p + nrm * -0.05
    ellipsoid("sclera", c, (0.20, 0.09, 0.12), WHITE_E, seg=48, rings=32)
    pi, _ = on_face(x + 0.01 * sx, EZ - 0.005, 0.03)
    ellipsoid("iris", pi + Vector((0, 0.035, 0)), (0.11, 0.06, 0.11), IRIS, seg=48, rings=32)
    ellipsoid("pupil", pi + Vector((0, 0.028, 0.0)), (0.065, 0.045, 0.065), PUPIL, seg=32, rings=24)
    ellipsoid("glint", pi + Vector((-0.045 * sx + 0.02, -0.03, 0.045)), (0.03, 0.015, 0.03), GLINT)
    # heavy calm upper lid: a skin roll over the top third of the eye, outer corner slightly lower
    lid_c, _ = on_face(x + 0.01 * sx, EZ + 0.135, 0.0)
    ellipsoid("lid", lid_c + Vector((0, 0.02, 0)), (0.225, 0.08, 0.062), SKIN, rot=(0, math.radians(-8 * sx), 0))
    lo_c, _ = on_face(x, EZ - 0.15, 0.0)
    ellipsoid("lid_lo", lo_c + Vector((0, 0.045, 0)), (0.17, 0.04, 0.025), SKIN)
    # brows: thick, almost straight, rising a little toward the middle
    brow = []
    for k in range(12):
        t = k / 11
        bx = sx * (0.14 + 0.30 * t)
        bz = 2.37 - 0.03 * t + 0.02 * math.sin(math.pi * t)
        q, nb = on_face(bx, bz, 0.004)
        brow.append(tuple(q))
    curve_tube("brow", brow, 0.02, HAIR)

# nose: broad, round tip and wings
p, nrm = on_face(0, 1.96)
ellipsoid("nose", p + nrm * 0.0, (0.14, 0.08, 0.08), SKIN)
for sx in (-1, 1):
    q, nq = on_face(0.10 * sx, 1.93)
    ellipsoid("nose_wing", q + nq * 0.01, (0.065, 0.055, 0.055), SKIN)
p, nrm = on_face(0, 2.07)
segment("nose_bridge", p + nrm * -0.02, p + nrm * -0.02 + Vector((0, -0.05, -0.10)), 0.05, 0.07, SKIN)

# mouth: full lips, a calm closed smile
lips_c, nl = on_face(0, 1.78)
ellipsoid("lip_up", lips_c + Vector((0, 0.005, 0.02)), (0.17, 0.04, 0.026), LIPS)
ellipsoid("lip_lo", lips_c + Vector((0, 0.0, -0.022)), (0.15, 0.045, 0.034), LIPS)
line = []
for k in range(15):
    x = -0.20 + 0.40 * k / 14
    z = 1.778 + 1.4 * x * x + (0.012 if abs(x) > 0.15 else 0.0) * (abs(x) - 0.15) / 0.05
    q, _ = on_face(x, z, 0.048 * math.cos(x / 0.20 * math.pi / 2) ** 0.5 + 0.006)
    line.append(tuple(q))
curve_tube("mouth_line", line, 0.006, vinyl("mouth", (0.12, 0.035, 0.03), rough=0.6))

# goatee: chin beard, a thin moustache at the corners, stubble on the jaw
def patch(name, pts, thick, m):
    o = shell_plate(head, name, pts, -2.0, -0.1, thick=thick)
    o.data.materials.clear()
    o.data.materials.append(m)
    return o


patch("goatee", [(-0.19, 1.675), (-0.10, 1.695), (0.0, 1.69), (0.10, 1.695), (0.19, 1.675), (0.16, 1.60), (0.07, 1.56),
                 (-0.07, 1.56), (-0.16, 1.60)], 0.010, BEARD)
patch("soul_patch", [(-0.05, 1.735), (0.05, 1.735), (0.04, 1.70), (-0.04, 1.70)], 0.012, BEARD)

for sx in (-1, 1):
    K.ear((0.85 * sx, 0.06, 2.10), sx, SKIN, size=0.95)

# ------------------------------------------------------------------ body: charcoal tee, dark jeans, sneakers
print("STAGE torso = lath", flush=True)
torso = lathe("torso", [(0.0, 0.86), (0.44, 0.86), (0.52, 1.0), (0.56, 1.22), (0.53, 1.45), (0.40, 1.62), (0.0, 1.66)],
              TEE, seg=96, sy=0.80)
subsurf(torso, 2)
apply_all(torso)
torus("collar", (0, -0.02, 1.62), 0.25, 0.04, TEE, scale=(1, 0.9, 1))
neck = segment("neck", (0, 0.0, 1.55), (0, 0.0, 1.80), 0.24, 0.24, SKIN)

# red lettering across the chest
bpy.ops.object.text_add(location=(0, 0, 0))
txt = bpy.context.object
txt.data.body = "MATH"
txt.data.extrude = 0.02
txt.data.size = 0.24
txt.data.align_x = "CENTER"
bpy.ops.object.convert(target="MESH")
txt.name = "letters"
txt.data.materials.append(RED)
txt.rotation_euler = (math.radians(90), 0, 0)
txt.location = (0, -0.44, 1.12)
add_mod(txt, "SIMPLE_DEFORM", deform_method="BEND", angle=math.radians(-40), deform_axis="Z")

hips = ellipsoid("hips", (0, 0.0, 0.72), (0.50, 0.40, 0.24), JEANS)
for sx in (-1, 1):
    segment("leg", (0.24 * sx, 0.0, 0.70), (0.27 * sx, -0.02, 0.24), 0.20, 0.18, JEANS)
    torus("hem", (0.27 * sx, -0.02, 0.25), 0.17, 0.035, JEANS)
    rbox("shoe", (0.28 * sx, -0.10, 0.13), (0.36, 0.58, 0.24), SHOE, bevel=0.11, segs=5)
    rbox("sole", (0.28 * sx, -0.10, 0.03), (0.38, 0.60, 0.06), SOLE, bevel=0.025, segs=3)
    # arms: short sleeves, skin forearms, relaxed hands by the hips
    segment("sleeve", (0.50 * sx, 0.02, 1.50), (0.68 * sx, 0.02, 1.22), 0.17, 0.16, TEE)
    torus("sleeve_hem", (0.68 * sx, 0.02, 1.22), 0.14, 0.03, TEE, rot=(0, math.radians(-35 * sx), 0))
    segment("arm", (0.66 * sx, 0.02, 1.24), (0.76 * sx, -0.04, 0.92), 0.12, 0.11, SKIN)
    ellipsoid("hand", (0.79 * sx, -0.06, 0.82), (0.14, 0.13, 0.16), SKIN)

lathe("base", [(0.0, -0.10), (0.95, -0.10), (1.0, -0.06), (1.0, 0.0), (0.0, 0.0)], BASE, seg=96)

for o in list(K.col.objects):
    if o.type == "MESH" and o.name.split(".")[0] in ("torso", "hips", "leg", "sleeve", "arm", "hand", "neck"):
        if not any(m.type == "SUBSURF" for m in o.modifiers):
            subsurf(o, 1)

if os.environ.get("NO_FUSE") is None:
    FUSE = ("head", "ear", "ear_in", "ear_root", "neck", "lid", "lid_lo", "nose", "nose_wing", "nose_bridge",
            "arm", "hand")
    parts = [o for o in K.col.objects if o.type == "MESH" and o.name.split(".")[0] in FUSE]
    K.fuse(parts, "skin", voxel=float(os.environ.get("VOXEL", "0.008")), blend_rings=4, smooth_factor=0.8,
           smooth_repeat=8, group_of=lambda o: {"ear_in": "ear", "ear_root": "ear", "nose_wing": "nose",
                                                 "nose_bridge": "nose"}.get(o.name.split(".")[0], o.name))

K.studio_white()
K.VIEWS.update({"ref": (1.6, -7.4, 3.0), "front": (0, -7.6, 2.4), "fl": (4.0, -6.9, 3.1), "side": (7.6, 0, 2.6),
                "back": (0, 7.6, 2.6), "bl": (-5.3, 5.3, 2.8), "face": (0.0, -5.0, 2.45)})
K.TARGETS["face"] = (0, 0, 2.45)
render_views = K.render_views
render_views(args.out, args.views.split(","), samples=args.samples, res=args.res, target_z=1.7)
K.flatten_white(args.out, args.views.split(","))
if args.export:
    export(args.out, "me_chibi")
