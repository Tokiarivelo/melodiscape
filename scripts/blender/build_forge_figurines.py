"""Forge figurines (spec 18 phase 2): original chibi characters sculpted by the music.

Usage:
    ~/.venvs/bpy/bin/python scripts/blender/build_forge_figurines.py [--out apps/web/public/forge] [--only iron_warden]

Each figurine is written to `<out>/<id>/model.glb` (one mesh, vertex colours, front toward +z in three.js), then baked
into its carved field with `apps/api/scripts/bake_forge_field.py` (`make forge-figurines`).

Originals only (spec 18 requirement 4.1): no third-party character, face, emblem or name. Chibi proportions (head about
40 % of the height), big readable silhouette, matte cloth, brushed metal and glowing accents.

Colour contract with the forge paint shader (`xr/forge/paint-material.ts`): unsaturated light greys are metal,
bright saturated amber or cyan glows, everything else is cloth or leather.
"""

from __future__ import annotations

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_models as bm  # noqa: E402
from build_models import Builder, bpy, tint  # noqa: E402
from build_ocean import chain, ell, lin  # noqa: E402

BUDGET = 14000
FRONT = -1.0  # Blender -y is three.js +z: the figure faces the camera


def iron_warden() -> bpy.types.Object:
    """Iron Warden: a small hooded knight who keeps the music. About 1 unit tall, head and hood 45 % of it.

    Parts: boots, steel greaves, midnight-blue tunic with a steel breastplate, leather belt with a bronze buckle, a
    glowing amber star-note emblem, rounded pauldrons, steel gauntlets, a deep-teal cape and pointed hood, a smooth
    bronze mask with a single glowing visor slit and a ring of rivets.
    """
    b = Builder()
    leather = lin("#3b2a20")
    steel = lin("#a7afb8")
    dark_steel = lin("#6f7782")
    tunic = lin("#24345a")
    cloth = lin("#1f5a56")
    bronze = lin("#d6aa6c")
    amber = lin("#ffc247")
    y = FRONT

    for side in (-1, 1):
        x = 0.085 * side
        ell(b, (x, 0.012 * y * -1, 0.04), (0.07, 0.095, 0.05), tint(leather, side), seg=14, rings=8)
        b.cylinder((x, 0, 0.06), (x, 0, 0.21), 0.052, 0.058, dark_steel, seg=14)
        ell(b, (x, 0.03 * y, 0.15), (0.05, 0.03, 0.05), steel, seg=12, rings=6)  # knee guard

    ell(b, (0, 0, 0.33), (0.17, 0.13, 0.16), tunic, seg=20, rings=12)
    ell(b, (0, 0.075 * y, 0.36), (0.14, 0.085, 0.12), steel, seg=22, rings=12)
    b.torus((0, 0, 0.235), 0.158, 0.026, leather, axis="Z", seg=28, ring=8)
    b.box((0, 0.168 * y, 0.235), (0.06, 0.02, 0.05), bronze, bevel=0.006)
    b.cylinder((0, 0.125 * y, 0.38), (0, 0.142 * y, 0.38), 0.038, 0.034, amber, seg=5)  # five-point star note
    ell(b, (0, 0.135 * y, 0.38), (0.012, 0.01, 0.03), amber, seg=8, rings=4)
    ell(b, (0, 0.095, 0.27), (0.21, 0.05, 0.25), cloth, seg=18, rings=10, amp=0.01, seed=3)  # cape

    for side in (-1, 1):
        sx = 0.19 * side
        ell(b, (sx, 0, 0.455), (0.085, 0.085, 0.06), steel, seg=16, rings=8)
        ell(b, (sx, 0, 0.44), (0.06, 0.06, 0.045), dark_steel, seg=12, rings=6)
        chain(b, [(0.2 * side, 0, 0.42), (0.24 * side, 0.01 * y, 0.34), (0.26 * side, 0.03 * y, 0.28)], 0.042, 0.038, tunic, seg=12)
        ell(b, (0.262 * side, 0.04 * y, 0.255), (0.05, 0.048, 0.055), steel, seg=14, rings=8)  # gauntlet
        b.torus((0.255 * side, 0.03 * y, 0.3), 0.044, 0.01, dark_steel, axis="Z", seg=16, ring=5)

    ell(b, (0, -0.04 * y, 0.71), (0.245, 0.235, 0.275), cloth, seg=26, rings=16, amp=0.012, seed=7)  # hood
    ell(b, (0, 0.0, 0.5), (0.235, 0.2, 0.09), tint(cloth, 5), seg=24, rings=10, amp=0.01, seed=9)  # cowl on the shoulders
    for side in (-1, 1):  # folds falling from the hood
        ell(b, (0.2 * side, 0.02 * y, 0.6), (0.06, 0.07, 0.16), cloth, rot=(0, 0.25 * side, 0), seg=12, rings=8, amp=0.01, seed=11 + side)
    chain(b, [(0, -0.1 * y, 0.86), (0, -0.17 * y, 0.94), (0, -0.24 * y, 0.97)], 0.07, 0.01, cloth, seg=10)
    b.torus((0, 0.185 * y, 0.68), 0.168, 0.02, tint(cloth, 2), axis="Y", seg=28, ring=6)  # hood rim
    ell(b, (0, 0.12 * y, 0.675), (0.165, 0.125, 0.175), bronze, seg=24, rings=14)  # mask
    b.box((0, 0.246 * y, 0.705), (0.2, 0.02, 0.034), amber, bevel=0.01)  # visor slit
    b.box((0, 0.238 * y, 0.745), (0.23, 0.035, 0.03), lin("#a9824e"), bevel=0.012)  # brow ridge
    for side in (-1, 1):  # cheek plates
        ell(b, (0.08 * side, 0.205 * y, 0.625), (0.045, 0.018, 0.05), lin("#c49a60"), rot=(0, 0, 0.3 * side), seg=10, rings=6)
    ell(b, (0, 0.235 * y, 0.62), (0.018, 0.02, 0.06), lin("#9a7444"), seg=8, rings=5)  # nose ridge
    for i in range(8):
        a = math.pi * (0.15 + 0.7 * i / 7)
        rx = math.cos(a) * 0.15
        rz = 0.675 - math.sin(a) * 0.15
        ell(b, (rx, 0.2 * y, rz), (0.012, 0.012, 0.012), dark_steel, seg=6, rings=4)

    return b.finish("iron_warden", BUDGET, ao_strength=0.25)


FIGURINES = {"iron_warden": iron_warden}


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="apps/web/public/forge")
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)
    names = [n for n in FIGURINES if not args.only or n in args.only.split(",")]
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obj = FIGURINES[name]()
        folder = os.path.join(args.out, name.replace("_", "-"))
        os.makedirs(folder, exist_ok=True)
        tris, size = bm.export(obj, folder)
        os.replace(os.path.join(folder, f"{name}.glb"), os.path.join(folder, "model.glb"))
        print(f"{name}: {tris} triangles, {size} bytes, budget {BUDGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
