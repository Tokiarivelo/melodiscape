"""Generation 2: smooth vinyl chibi (star-spangled shield hero). Personal use, see SKILL.md § 0."""
import argparse
import math
import os
import sys

sys.path.insert(0, "/home/user/melodiscape/.kiro/skills/chibi-figure")
import bpy  # noqa: E402,F401
import bmesh  # noqa: E402
import chibi_kit as K  # noqa: E402
from chibi_kit import (ellipsoid, lathe, mat, new_scene, prism, boolean, render_views, segment, export, subsurf,  # noqa: E402
                       add_mod, Vector, rbox, shell_plate, torus, curve_tube, apply_all)
from mathutils import Matrix  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--views", default="ref")
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--res", type=int, default=500)
ap.add_argument("--export", action="store_true")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

new_scene()


def vinyl(name, c, rough=0.32, metal=0.0, coat=0.35):
    return mat(name, c, metal=metal, rough=rough, coat=coat)


SKIN = vinyl("skin", (0.80, 0.47, 0.34), rough=0.45, coat=0.1)
HELM = vinyl("helmet", (0.035, 0.20, 0.72))
SUIT = vinyl("suit", (0.03, 0.15, 0.62), rough=0.4)
WHITE = vinyl("white", (0.80, 0.80, 0.82))
RED = vinyl("red_metal", (0.55, 0.015, 0.02), rough=0.25, metal=0.75, coat=0.6)
RED_M = vinyl("red", (0.50, 0.02, 0.03), rough=0.4)
BOOT = vinyl("boot", (0.075, 0.032, 0.026), rough=0.45)
BELT = vinyl("belt", (0.15, 0.115, 0.10), rough=0.5)
BUCKLE = vinyl("buckle", (0.45, 0.45, 0.47), rough=0.35, metal=0.3)
EYE = vinyl("eye", (0.006, 0.004, 0.004), rough=0.18, coat=0.6)
IRIS = vinyl("iris", (0.055, 0.022, 0.01), rough=0.18, coat=0.6)
GLINT = mat("glint", (1, 1, 1), emit=(1, 1, 1))
STRAP = vinyl("strap", (0.12, 0.085, 0.07), rough=0.55)

HC = Vector((0, 0, 2.50))           # head centre
HR = (0.86, 0.80, 0.86)             # head radii

# ------------------------------------------------------------------ head
head = ellipsoid("head", HC, HR, SKIN, seg=96, rings=64)
# chubby lower face: one smooth skin volume (ball + full cheeks/chin), then the mask is that skin inflated, so it
# follows the face instead of a separate ball (a mask on a ball read as a helmet with jowls underneath)
face = ellipsoid("face", (0, -0.30, 1.92), (0.60, 0.50, 0.36), SKIN, seg=96, rings=64)
head = K.fuse([head, face], "head", voxel=0.012, blend_rings=8, smooth_factor=1.0, smooth_repeat=20)
add_mod(head, "SMOOTH", factor=1.0, iterations=10)
apply_all(head)
helmet = bpy.data.objects.new("helmet", head.data.copy())
K.link(helmet)
helmet.data.materials.clear()
helmet.data.materials.append(HELM)
add_mod(helmet, "DISPLACE", strength=0.035, mid_level=0.0, direction="NORMAL")
apply_all(helmet)


def edge_z(x):
    """Lower edge of the mask/helmet seen from the front (mask dips under the eyes, rises over the ears)."""
    ax = abs(x)
    # continuous across the nose bridge, a full blue band under each eye, rising over the ears
    pts = [(0.0, 1.89), (0.20, 1.895), (0.36, 1.905), (0.50, 1.96), (0.62, 2.06), (0.75, 2.19), (0.86, 2.32), (1.0, 2.42)]
    for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
        if ax <= x1:
            t = (ax - x0) / (x1 - x0)
            t = t * t * (3 - 2 * t)
            return z0 + (z1 - z0) * t
    return pts[-1][1]


xs = [-1.1 + 2.2 * i / 88 for i in range(89)]
face_open = [(x, edge_z(x)) for x in xs] + [(1.1, 1.0), (-1.1, 1.0)]
boolean(helmet, prism("face_open", face_open, -2.0, 0.22))
# eye windows (rounded rectangles) through the mask
for sx in (-1, 1):
    cx, cz, hw, hh, rr = 0.34 * sx, 2.17, 0.19, 0.178, 0.12
    win = []
    for k, (ox, oz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        c = (cx + ox * (hw - rr), cz + oz * (hh - rr))
        a0 = [0, 90, 180, 270][k]
        for j in range(9):
            a = math.radians(a0 + 90 * j / 8)
            win.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)))
    boolean(helmet, prism("eye_win", win, -2.0, -0.2))
add_mod(helmet, "BEVEL", width=0.03, segments=4, limit_method="ANGLE", angle_limit=math.radians(40))

# eyes: big glossy black domes with a highlight
for sx in (-1, 1):
    ex = 0.34 * sx
    ellipsoid("socket", (ex, -0.60, 2.16), (0.22, 0.10, 0.21), EYE)
    ellipsoid("eye", (ex, -0.640, 2.17), (0.212, 0.17, 0.202), IRIS, seg=64, rings=48)
    ellipsoid("pupil", (ex, -0.646, 2.185), (0.206, 0.17, 0.192), EYE, seg=64, rings=48)
    ellipsoid("glint", (ex - 0.075, -0.772, 2.25), (0.045, 0.025, 0.05), GLINT)
    ellipsoid("glint2", (ex + 0.075, -0.772, 2.10), (0.02, 0.015, 0.02), GLINT)

# nose, smile, ears
def ball_y(x, z):
    """Front surface of the skin head at (x, z)."""
    k = 1 - (x / HR[0]) ** 2 - ((z - HC.z) / HR[2]) ** 2
    return -HR[1] * math.sqrt(max(0.0, k))


smile = []
for x in [-0.085 + 0.17 * i / 14 for i in range(15)]:
    z = 1.80 + 1.6 * x * x
    hit = K.surface_point((x, -2.0, z), (0, 1, 0), [head])
    smile.append((x, hit[1].y - 0.003, z))
curve_tube("smile", smile, 0.0065, vinyl("mouth", (0.25, 0.08, 0.06), rough=0.6))
for sx in (-1, 1):
    ear = ellipsoid("ear", (0.85 * sx, 0.06, 2.06), (0.09, 0.15, 0.17), SKIN)
    ellipsoid("ear_in", (0.90 * sx, 0.05, 2.06), (0.04, 0.08, 0.10), SKIN)

# raised white "A" on the forehead (three puffy strokes following the helmet)
A = [((-0.31, 2.47), (-0.17, 2.47), (0.06, 3.14), (-0.08, 3.14)),
     ((0.31, 2.47), (0.17, 2.47), (-0.06, 3.14), (0.08, 3.14)),
     ((-0.17, 2.66), (0.17, 2.66), (0.15, 2.77), (-0.15, 2.77))]
for i, q in enumerate(A):
    p = shell_plate(helmet, "A%d" % i, list(q), -2.0, -0.2, thick=0.075)
    p.data.materials.clear()
    p.data.materials.append(WHITE)
    add_mod(p, "BEVEL", width=0.034, segments=5, limit_method="NONE")

A_parts = [o for o in K.col.objects if o.name.split(".")[0] in ("A0", "A1", "A2")]
K.fuse(A_parts, "A", voxel=0.006, blend_rings=2, smooth_factor=0.5, smooth_repeat=3, group_of=lambda o: "A")

# wings: three white feathers per side, swept back
for sx in (-1, 1):
    for k in range(3):
        z = 2.92 - 0.11 * k
        z = 2.86 - 0.12 * k
        L = 0.36 - 0.07 * k
        ang = math.radians(28 * sx)          # splay outward toward the back
        cy = 0.10 + 0.05 * k
        f = ellipsoid("wing", (sx * (HR[0] - 0.02) + math.sin(ang) * L * 0.6, cy + math.cos(ang) * L * 0.6, z),
                      (0.055, L, 0.07), WHITE, rot=(math.radians(-30 - 6 * k), 0, -ang))
# side grooves framing the forehead panel (raised piping)
for sx in (-1, 1):
    x0 = 0.47 * sx
    pts = []
    for i in range(40):
        t = math.radians(-3 + 138 * i / 39)   # from the brow, over the top, to the back
        zc, yc = math.sin(t), -math.cos(t)
        k = math.sqrt(max(0.0, 1 - (x0 / (HR[0] + 0.035)) ** 2))
        pts.append((x0, yc * (HR[1] + 0.035) * k * 1.012, HC.z + 0.02 + zc * (HR[2] + 0.03) * k * 1.012))
    curve_tube("groove", pts, 0.022, HELM)

# ------------------------------------------------------------------ body
torso = lathe("torso", [(0.0, 0.88), (0.40, 0.88), (0.50, 1.0), (0.54, 1.22), (0.50, 1.45), (0.36, 1.62), (0.0, 1.66)],
              SUIT, seg=96, sy=0.78)
subsurf(torso, 2)
apply_all(torso)
star = []
for i in range(10):
    a = math.pi / 2 + i * math.pi / 5
    r = 0.21 if i % 2 == 0 else 0.085
    star.append((r * math.cos(a), 1.22 + r * math.sin(a)))
sp = shell_plate(torso, "star", star, -2.0, -0.1, thick=0.03)
sp.data.materials.clear()
sp.data.materials.append(WHITE)
for k, x0 in enumerate((-0.13, -0.045, 0.045)):
    st = shell_plate(torso, "stripe", [(x0, 0.9), (x0 + 0.085, 0.9), (x0 + 0.085, 1.02), (x0, 1.02)], -2.0, -0.1, thick=0.012)
    st.data.materials.clear()
    st.data.materials.append(WHITE if k == 1 else RED_M)

# belt, buckle, pouches
belt = lathe("belt", [(0.49, 0.80), (0.53, 0.82), (0.53, 0.94), (0.49, 0.96)], BELT, seg=96, sy=0.80)
subsurf(belt, 1)
rbox("buckle", (0, -0.44, 0.88), (0.30, 0.06, 0.16), BUCKLE, bevel=0.03)
rbox("buckle_in", (0, -0.47, 0.88), (0.18, 0.02, 0.07), BELT, bevel=0.01)
for sx in (-1, 1):
    rbox("pouch", (0.36 * sx, -0.33, 0.87), (0.14, 0.09, 0.15), BELT, bevel=0.03, rot=(0, 0, -0.55 * sx))
# shoulder straps and backpack
for sx in (-1, 1):
    curve_tube("strap", [(0.20 * sx, -0.30, 1.55), (0.30 * sx, -0.10, 1.66), (0.34 * sx, 0.20, 1.55), (0.30 * sx, 0.40, 1.25)], 0.03, STRAP)
rbox("pack", (0, 0.45, 1.25), (0.56, 0.22, 0.46), STRAP, bevel=0.07)

hips = ellipsoid("hips", (0, 0.0, 0.70), (0.50, 0.40, 0.24), SUIT)
for sx in (-1, 1):
    segment("leg", (0.24 * sx, 0.0, 0.65), (0.28 * sx, -0.03, 0.30), 0.19, 0.17, SUIT)
    boot = rbox("boot", (0.29 * sx, -0.08, 0.15), (0.36, 0.56, 0.30), BOOT, bevel=0.13, segs=5)
    torus("cuff", (0.285 * sx, -0.03, 0.31), 0.165, 0.045, RED_M, scale=(1, 1.05, 1))

# arms: left (+X) fist by the belt, right (-X) behind the shield
segment("uparm", (0.50, 0.02, 1.48), (0.74, 0.02, 1.12), 0.15, 0.14, SUIT)
segment("forearm", (0.74, 0.02, 1.12), (0.84, -0.12, 0.95), 0.14, 0.13, SUIT)
ellipsoid("elbow", (0.74, 0.02, 1.12), (0.145, 0.145, 0.145), SUIT)
segment("cuffL", (0.82, -0.10, 0.99), (0.86, -0.15, 0.90), 0.15, 0.19, RED)
ellipsoid("fist", (0.89, -0.17, 0.82), (0.22, 0.21, 0.21), RED)
for k in range(4):
    ellipsoid("knuckle", (0.84 + 0.02 * k, -0.33, 0.90 - 0.06 * k), (0.06, 0.05, 0.04), RED)
segment("uparmR", (-0.50, 0.02, 1.48), (-0.74, 0.0, 1.12), 0.15, 0.14, SUIT)
segment("forearmR", (-0.74, 0.0, 1.12), (-0.90, -0.15, 1.0), 0.14, 0.13, SUIT)
ellipsoid("elbowR", (-0.74, 0.0, 1.12), (0.145, 0.145, 0.145), SUIT)
ellipsoid("fistR", (-0.93, -0.18, 0.98), (0.17, 0.16, 0.16), RED)

# ------------------------------------------------------------------ shield: shallow dome, four rings and a star
SR, SH, ST = 0.86, 0.15, 0.05


def dome(r):
    return SH * (1 - (r / SR) ** 2)


def ring(name, r0, r1, m, lift=0.0):
    n = 10
    top = [(r0 + (r1 - r0) * i / n, dome(r0 + (r1 - r0) * i / n) + lift) for i in range(n + 1)]
    prof = top + [(r1, dome(r1) - ST), (r0, dome(r0) - ST), top[0]]
    return lathe(name, prof, m, seg=128)


shield = [ring("sh_outer", 0.68, SR, RED), ring("sh_white", 0.50, 0.68, WHITE), ring("sh_red", 0.33, 0.50, RED),
          ring("sh_blue", 0.0, 0.33, vinyl("shield_blue", (0.03, 0.12, 0.55), rough=0.25, metal=0.6, coat=0.6))]
shield.append(lathe("sh_back", [(r, dome(r) - ST - 0.008) for r in [SR * i / 24 for i in range(25)]], RED, seg=128))
rim = torus("sh_rim", (0, 0, dome(SR) - ST * 0.5), SR, ST * 0.55, RED, seg=128)
shield.append(rim)
star_pts = []
for i in range(10):
    a = math.pi / 2 + i * math.pi / 5
    r = 0.27 if i % 2 == 0 else 0.11
    star_pts.append((r * math.cos(a), r * math.sin(a)))
bm = bmesh.new()
vt = [bm.verts.new((x, y, SH + 0.02)) for x, y in star_pts]
vb = [bm.verts.new((x, y, SH - 0.03)) for x, y in star_pts]
bm.faces.new(vt)
bm.faces.new(list(reversed(vb)))
for i in range(10):
    j = (i + 1) % 10
    bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
st = K.from_bm(bm, "sh_star", WHITE, smooth=False)
add_mod(st, "BEVEL", width=0.012, segments=3, limit_method="NONE")
shield.append(st)
n = Vector((-0.70, -0.71, 0.0)).normalized()
q = Vector((0, 0, 1)).rotation_difference(n)
M = Matrix.Translation((-1.02, -0.30, 0.92)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(8), 4, "Z")
for o in shield:
    o.matrix_world = M @ o.matrix_world

# smooth everything that is still faceted
for o in list(K.col.objects):
    if o.type == "MESH" and not o.name.startswith(("A", "star", "stripe", "sh_star", "buckle", "pouch", "boot", "pack")):
        if not any(m.type == "SUBSURF" for m in o.modifiers):
            subsurf(o, 1)


# ------------------------------------------------------------------ fuse: one moulded volume, soft fillets
FUSE = ("head", "ear", "torso", "hips", "leg", "boot", "cuff", "uparm", "forearm",
        "elbow", "fist", "knuckle")
if os.environ.get("NO_FUSE") is None:
    parts = [o for o in K.col.objects if o.type == "MESH" and o.name.split(".")[0] in FUSE + ("uparmR", "forearmR", "elbowR", "fistR", "cuffL", "ear_in")]
    # one group per part (soft fillet at every join), except pieces of one material that must stay one piece
    K.fuse(parts, "body", voxel=float(os.environ.get("VOXEL", "0.008")), blend_rings=4, smooth_factor=0.8, smooth_repeat=8,
           group_of=lambda o: {"knuckle": "fist", "ear_in": "ear"}.get(o.name.split(".")[0], o.name))

K.studio_white()
K.VIEWS["ref"] = (2.2, -7.2, 3.1)
K.VIEWS["fl"] = (4.0, -6.9, 3.1)
K.VIEWS["front"] = (0, -7.6, 2.4)
K.VIEWS["back"] = (0, 7.6, 2.6)
K.VIEWS["bl"] = (-5.3, 5.3, 2.8)
K.VIEWS["br"] = (5.3, 5.3, 2.8)
K.VIEWS["face"] = (1.3, -5.0, 2.5)
K.TARGETS["face"] = (0, 0, 2.3)
K.TARGETS["legs"] = (0, 0, 0.6)
K.VIEWS["legs"] = (1.2, -4.6, 1.2)
if os.environ.get("FIT_REF"):
    loc, iou = K.fit_view(os.environ["FIT_REF"], target=(0, 0, 1.62), dist=7.53)
    K.VIEWS["ref"] = loc
    print("ref camera", loc, "silhouette iou", iou, flush=True)
render_views(args.out, args.views.split(","), samples=args.samples, res=args.res, target_z=1.62)
K.flatten_white(args.out, args.views.split(","))
if args.export:
    export(args.out)
