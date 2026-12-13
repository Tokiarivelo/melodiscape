"""Starter chibi: copy this file next to your references, then replace each part with the subject's.

Run: ~/.venvs/bpy/bin/python template_chibi.py --out <dir> [--views front,fl,back] [--samples 24] [--res 500] [--export]
     [--ref reference.jpg]   (fits the camera to the reference, renders it as view "ref" and prints its score)
Proportions (chibi): head (with hood or hair) about 45 % of the figure height, base top at z = 0, head top near 3.4.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402,F401  (before bmesh)
import chibi_kit as K  # noqa: E402
from chibi_kit import (cloth_fold, ellipsoid, fabric, lathe, mat, new_scene, prism, boolean, render_views,  # noqa: E402
                       resample, scale_group, segment, studio, export, subsurf, add_mod, Vector, cloth_drape, fuse,
                       leg)

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--views", default="front,fl,back")
ap.add_argument("--samples", type=int, default=24)
ap.add_argument("--res", type=int, default=500)
ap.add_argument("--export", action="store_true")
ap.add_argument("--sculpt", action="store_true", help="cloth drape on the cape + fuse the body into one volume")
ap.add_argument("--ref", default=None, help="reference image: fit the 'ref' camera to it, render and score that view")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

new_scene()
SKIN = mat("skin", (0.80, 0.55, 0.42), rough=0.5)
CLOTH = fabric(mat("cloth", (0.10, 0.12, 0.30), rough=0.85, sheen=0.25))
METAL = fabric(mat("metal", (0.36, 0.37, 0.39), metal=0.85, rough=0.5), scale=150, strength=0.02, ao_dark=0.55)
BASE = fabric(mat("base", (0.13, 0.085, 0.06), metal=0.75, rough=0.45), scale=150, strength=0.04, ao_dark=0.35)
EYE = mat("eye", (0.05, 0.04, 0.04), rough=0.2, coat=1.0)

# head: big and round, built at natural size then scaled around the neck
head = ellipsoid("head", (0, 0, 2.5), (0.5, 0.46, 0.55), SKIN)
eyes = [ellipsoid("eye", (sx * 0.19, -0.43, 2.48), (0.07, 0.03, 0.09), EYE) for sx in (-1, 1)]
hood = ellipsoid("hood", (0, 0.12, 2.58), (0.62, 0.62, 0.66), CLOTH)
boolean(hood, ellipsoid("hood_in", (0, 0.10, 2.55), (0.54, 0.54, 0.6), CLOTH))
opening = [(0.48 * math.cos(a), 2.4 + 0.6 * math.sin(a)) for a in [2 * math.pi * i / 64 for i in range(64)]]
boolean(hood, prism("hood_open", opening, -2.0, -0.2))
scale_group([head, hood] + eyes, 1.25, (0, -0.05, 1.86))

# tunic with irregular folds below the waist
tunic_prof = [(0.0, 1.92), (0.3, 1.9), (0.36, 1.6), (0.36, 1.2), (0.5, 0.95), (0.56, 0.78), (0.0, 0.78)]
tunic = lathe("tunic", resample(tunic_prof, 0.03), CLOTH, seg=144, sy=0.8,
              fn=lambda a, z, r: cloth_fold(a, z, 8, 0.015 + 0.05 * max(0.0, (1.2 - z) / 0.42), 4.2) if z < 1.2 else 0.0)
subsurf(tunic, 1)

# cape behind, open at the front, deep folds growing toward the hem
cape = lathe("cape", resample([(0.48, 1.95), (0.7, 1.6), (0.9, 1.0), (1.0, 0.4)]), CLOTH, seg=192, sy=0.78,
             fn=lambda a, z, r: cloth_fold(a, z, 6, 0.04 + 0.15 * min(1.0, (1.95 - z) / 1.6), 1.7), center=(0, 0.06, 0))
import bmesh  # noqa: E402
bm = bmesh.new()
bm.from_mesh(cape.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < -0.22], context="FACES")
bm.to_mesh(cape.data)
bm.free()
add_mod(cape, "SOLIDIFY", thickness=0.05, offset=1.0)

# chunky limbs: radius about a third of the torso width
for sx in (-1, 1):
    segment("arm", (sx * 0.4, 0, 1.75), (sx * 0.6, -0.05, 1.1), 0.15, 0.17, METAL)
    ellipsoid("hand", (sx * 0.62, -0.08, 1.0), (0.15, 0.15, 0.15), SKIN)
    leg((sx * 0.22, 0, 0.85), (sx * 0.24, -0.06, 0.5), (sx * 0.25, -0.04, 0.2), (sx * 0.25, -0.1, 0.0), sx,
        "boot", METAL)

lathe("base", [(0, -0.25), (1.16, -0.25), (1.19, -0.2), (1.19, -0.08), (1.1, -0.04), (1.05, 0.0), (0, 0.0)], BASE, seg=128)

if args.sculpt:
    names = ("tunic", "hood", "arm", "thigh", "shin", "knee", "boot")
    body_cols = [o for o in K.col.objects if o.type == "MESH" and o.name.split(".")[0].startswith(names)]
    cloth_drape(cape, body_cols, pin_z=1.75, frames=24, wind=(25.0, 0.3), stiffness=40.0, bending=4.0, keep=0.45)
    fuse(body_cols + [cape], "body", voxel=0.012,
         group_of=lambda o: next((g for g in ("knee", "shin", "boot", "thigh") if o.name.startswith(g)), o.name.split(".")[0]))

studio()
views = args.views.split(",")
if args.ref:
    K.VIEWS["ref"], _ = K.fit_view(args.ref, target=(0, 0, 1.6), dist=8.0)
    views = ["ref"] + [v for v in views if v != "ref"]
render_views(args.out, views, samples=args.samples, res=args.res)
if args.ref:
    K.score_view(args.ref, args.out, "ref")
if args.export:
    export(args.out)
