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


def lyra_strand() -> bpy.types.Object:
    """Lyra Strand: a young bard who fights with sound. About 1 unit tall, head and hair 42 % of it.

    Parts: soft boots with folded cuffs, cream leggings, a short plum tunic with a gold sash, a cropped cyan shoulder
    cape, a round face with big dark eyes, a copper bob with a long side braid tied by a glowing ring, and a lyre-shaped
    shield on her left arm (two curved horns, a crossbar, five glowing strings).
    """
    b = Builder()
    boot = lin("#5b3a5e")
    legs = lin("#e9dcc4")
    tunic = lin("#6b2f6e")
    gold = lin("#d9b45a")
    cape = lin("#2a8a9a")
    skin = lin("#f0c9a8")
    hair = lin("#b5552a")
    eye = lin("#2a1b26")
    cyan = lin("#8ff3ff")
    y = FRONT

    for side in (-1, 1):
        x = 0.075 * side
        ell(b, (x, 0.015 * y, 0.04), (0.06, 0.085, 0.045), boot, seg=14, rings=8)
        b.cylinder((x, 0, 0.05), (x, 0, 0.16), 0.05, 0.055, boot, seg=14)
        b.torus((x, 0, 0.165), 0.056, 0.014, tint(boot, 3), axis="Z", seg=16, ring=5)  # folded cuff
        b.cylinder((x, 0, 0.16), (x * 0.9, 0, 0.27), 0.04, 0.045, legs, seg=12)

    b.cylinder((0, 0, 0.22), (0, 0, 0.44), 0.175, 0.12, tunic, seg=24)  # flared tunic
    ell(b, (0, 0, 0.42), (0.13, 0.1, 0.1), tunic, seg=18, rings=10)
    b.torus((0, 0, 0.33), 0.142, 0.018, gold, axis="Z", seg=26, ring=6)  # sash
    ell(b, (0.11, 0.1 * y, 0.31), (0.03, 0.02, 0.06), gold, rot=(0, 0.4, 0), seg=8, rings=5)  # sash knot
    ell(b, (0, 0.03, 0.43), (0.19, 0.12, 0.08), cape, seg=20, rings=8, amp=0.01, seed=4)  # cropped cape
    ell(b, (0, 0.11, 0.35), (0.16, 0.035, 0.12), cape, seg=16, rings=8, amp=0.012, seed=5)

    for side in (-1, 1):
        chain(b, [(0.14 * side, 0, 0.44), (0.19 * side, 0.02 * y, 0.36), (0.2 * side, 0.06 * y, 0.3)], 0.035, 0.03, tunic, seg=12)
        ell(b, (0.2 * side, 0.07 * y, 0.28), (0.035, 0.035, 0.035), skin, seg=10, rings=6)

    # Lyre shield on the left arm, facing the front.
    sx, sy, sz = -0.24, 0.12 * y, 0.33
    for side in (-1, 1):
        chain(b, [(sx + 0.07 * side, sy, sz - 0.1), (sx + 0.11 * side, sy, sz), (sx + 0.09 * side, sy, sz + 0.1),
                  (sx + 0.12 * side, sy, sz + 0.15)], 0.022, 0.014, gold, seg=8)
    b.cylinder((sx - 0.1, sy, sz + 0.1), (sx + 0.1, sy, sz + 0.1), 0.014, 0.014, gold, seg=8)  # crossbar
    ell(b, (sx, sy, sz - 0.11), (0.08, 0.025, 0.03), gold, seg=12, rings=6)  # sound box
    for i in range(5):
        x = sx - 0.05 + i * 0.025
        b.cylinder((x, sy, sz - 0.09), (x, sy, sz + 0.09), 0.004, 0.004, cyan, seg=5)

    ell(b, (0, 0, 0.66), (0.2, 0.185, 0.2), skin, seg=26, rings=16)  # head
    for side in (-1, 1):
        ell(b, (0.07 * side, 0.172 * y, 0.65), (0.03, 0.012, 0.042), eye, seg=10, rings=6)
        ell(b, (0.06 * side, 0.18 * y, 0.665), (0.008, 0.005, 0.008), lin("#f6f2ea"), seg=6, rings=4)  # eye light
        ell(b, (0.12 * side, 0.15 * y, 0.6), (0.025, 0.008, 0.015), lin("#e8a090"), seg=8, rings=4)  # cheek
    ell(b, (0, 0.03, 0.69), (0.215, 0.205, 0.19), hair, seg=26, rings=14, amp=0.012, seed=21)  # bob
    ell(b, (0, 0.12 * y, 0.77), (0.18, 0.07, 0.05), hair, rot=(0.3, 0, 0), seg=20, rings=8, amp=0.015, seed=22)  # fringe
    for side in (-1, 1):
        ell(b, (0.19 * side, 0.03 * y, 0.6), (0.05, 0.07, 0.12), hair, seg=12, rings=8, amp=0.01, seed=23 + side)
    braid = [(0.2, 0.05 * y, 0.56), (0.23, 0.07 * y, 0.46), (0.24, 0.06 * y, 0.37), (0.235, 0.05 * y, 0.3)]
    for i, (bx, by, bz) in enumerate(braid):
        ell(b, (bx, by, bz), (0.04 - i * 0.004, 0.04 - i * 0.004, 0.05), tint(hair, i), seg=10, rings=6)
    b.torus((0.235, 0.05 * y, 0.27), 0.026, 0.008, cyan, axis="Z", seg=12, ring=4)  # glowing braid ring

    return b.finish("lyra_strand", BUDGET, ao_strength=0.22)


def bassbreaker() -> bpy.types.Object:
    """Bassbreaker: a stocky guardian machine built from speaker cabinets. About 1 unit tall and 0.8 wide.

    Parts: block feet, short piston legs, a big walnut-and-charcoal cabinet chest with a round woofer cone behind a
    glowing orange ring, two tweeter domes, chunky arms ending in square fists with knuckle studs, a small round head
    with a visor screen, and headphones with a curved band.
    """
    b = Builder()
    wood = lin("#6a4026")
    charcoal = lin("#2c2f36")
    grille = lin("#3a3e46")
    steel = lin("#b3bac2")
    orange = lin("#ff8a2a")
    teal = lin("#8ff3ff")
    y = FRONT

    for side in (-1, 1):
        x = 0.14 * side
        b.box((x, 0.02 * y, 0.045), (0.16, 0.2, 0.09), charcoal, bevel=0.02)
        b.cylinder((x, 0, 0.09), (x, 0, 0.2), 0.05, 0.05, steel, seg=14)
        b.torus((x, 0, 0.15), 0.055, 0.012, charcoal, axis="Z", seg=14, ring=5)

    b.box((0, 0, 0.4), (0.5, 0.34, 0.42), wood, bevel=0.04)  # cabinet chest
    b.box((0, 0.165 * y, 0.4), (0.42, 0.03, 0.34), grille, bevel=0.02)  # front baffle
    b.cylinder((0, 0.17 * y, 0.38), (0, 0.19 * y, 0.38), 0.14, 0.14, charcoal, seg=28)
    b.torus((0, 0.19 * y, 0.38), 0.135, 0.018, orange, axis="Y", seg=28, ring=6)  # glowing ring
    ell(b, (0, 0.17 * y, 0.38), (0.1, 0.05, 0.1), grille, seg=20, rings=10)  # woofer cone
    ell(b, (0, 0.215 * y, 0.38), (0.035, 0.02, 0.035), steel, seg=12, rings=6)  # dust cap
    for side in (-1, 1):
        ell(b, (0.15 * side, 0.18 * y, 0.55), (0.03, 0.02, 0.03), steel, seg=12, rings=6)  # tweeters

    for side in (-1, 1):
        sx = 0.3 * side
        ell(b, (sx, 0, 0.55), (0.1, 0.11, 0.09), charcoal, seg=16, rings=8)
        chain(b, [(sx, 0, 0.53), (sx + 0.05 * side, 0.02 * y, 0.4), (sx + 0.06 * side, 0.05 * y, 0.28)], 0.06, 0.055, wood, seg=12)
        b.box((sx + 0.06 * side, 0.06 * y, 0.21), (0.15, 0.15, 0.13), charcoal, bevel=0.03)  # fist
        for k in range(3):
            ell(b, (sx + 0.06 * side + (k - 1) * 0.045, 0.14 * y, 0.24), (0.016, 0.012, 0.016), steel, seg=8, rings=4)

    ell(b, (0, 0, 0.72), (0.16, 0.15, 0.15), charcoal, seg=24, rings=14)  # head
    b.box((0, 0.135 * y, 0.73), (0.2, 0.04, 0.07), teal, bevel=0.015)  # visor screen
    b.torus((0, 0, 0.74), 0.19, 0.022, steel, axis="Y", seg=24, ring=6)  # headphone band over the head
    for side in (-1, 1):
        b.cylinder((0.15 * side, 0, 0.72), (0.2 * side, 0, 0.72), 0.075, 0.07, wood, seg=18)  # ear cups
        b.torus((0.2 * side, 0, 0.72), 0.06, 0.01, orange, axis="X", seg=16, ring=5)

    return b.finish("bassbreaker", BUDGET, ao_strength=0.25)


def echo_fox() -> bpy.types.Object:
    """Echo: a fox scout who hears every note. About 1 unit tall to the ear tips, head 45 % of it.

    Parts: dark paws, orange fur with a cream muzzle, chest and tail tip, big triangular ears with dark tips, a green
    scarf with a long tail, a leather satchel strap and bag, a bushy tail curled to one side, a small glowing whistle.
    """
    b = Builder()
    fur = lin("#d9692a")
    cream = lin("#f2e2c8")
    dark = lin("#3a2620")
    scarf = lin("#2f7a4e")
    leather = lin("#7a4e2c")
    amber = lin("#ffc247")
    eye = lin("#1e1a16")
    y = FRONT

    for side in (-1, 1):
        x = 0.07 * side
        ell(b, (x, 0.02 * y, 0.035), (0.055, 0.075, 0.04), dark, seg=12, rings=8)
        b.cylinder((x, 0, 0.05), (x, 0, 0.2), 0.045, 0.055, fur, seg=12)

    ell(b, (0, 0, 0.32), (0.15, 0.125, 0.16), fur, seg=22, rings=12)  # body
    ell(b, (0, 0.08 * y, 0.32), (0.09, 0.06, 0.12), cream, seg=16, rings=10)  # chest
    b.torus((0, 0, 0.45), 0.12, 0.03, scarf, axis="Z", seg=24, ring=7)  # scarf
    chain(b, [(0.06, 0.1 * y, 0.44), (0.09, 0.13 * y, 0.36), (0.1, 0.12 * y, 0.28)], 0.03, 0.022, scarf, seg=8)
    strap = [(-0.11, 0.07 * y, 0.43), (-0.03, 0.125 * y, 0.36), (0.07, 0.12 * y, 0.28), (0.14, 0.05 * y, 0.26)]
    chain(b, strap, 0.012, 0.012, leather, seg=6)  # satchel strap across the chest
    b.box((0.15, 0.02 * y, 0.25), (0.07, 0.12, 0.09), leather, bevel=0.015)  # satchel
    b.box((0.15, 0.02 * y, 0.29), (0.075, 0.125, 0.02), tint(leather, 4), bevel=0.006)  # flap

    for side in (-1, 1):
        chain(b, [(0.12 * side, 0, 0.42), (0.17 * side, 0.03 * y, 0.34), (0.17 * side, 0.06 * y, 0.28)], 0.035, 0.03, fur, seg=10)
        ell(b, (0.17 * side, 0.07 * y, 0.265), (0.032, 0.032, 0.03), dark, seg=10, rings=6)
    b.cylinder((-0.17, 0.11 * y, 0.27), (-0.13, 0.17 * y, 0.31), 0.012, 0.01, amber, seg=8)  # whistle in the paw

    tail = [(0.06, 0.13, 0.2), (0.16, 0.2, 0.24), (0.23, 0.2, 0.33), (0.25, 0.15, 0.43), (0.24, 0.1, 0.5)]
    for i, (tx, ty, tz) in enumerate(tail):
        r = (0.05, 0.075, 0.08, 0.065, 0.04)[i]
        ell(b, (tx, ty, tz), (r, r, r * 1.2), cream if i == 4 else fur, seg=12, rings=8, amp=0.01, seed=30 + i)

    ell(b, (0, 0, 0.64), (0.2, 0.18, 0.17), fur, seg=26, rings=16)  # head
    ell(b, (0, 0.14 * y, 0.6), (0.09, 0.09, 0.07), cream, seg=18, rings=10)  # muzzle
    ell(b, (0, 0.225 * y, 0.61), (0.025, 0.02, 0.02), dark, seg=10, rings=6)  # nose
    for side in (-1, 1):
        ell(b, (0.15 * side, 0.08 * y, 0.6), (0.07, 0.06, 0.06), cream, seg=12, rings=8)  # cheek fluff
        ell(b, (0.075 * side, 0.165 * y, 0.68), (0.026, 0.012, 0.036), eye, seg=10, rings=6)
        ell(b, (0.067 * side, 0.175 * y, 0.693), (0.007, 0.004, 0.007), lin("#f6f2ea"), seg=6, rings=4)
        ear = [(0.11 * side, 0, 0.76), (0.15 * side, 0.01, 0.88), (0.17 * side, 0.02, 0.98)]
        chain(b, ear, 0.075, 0.012, fur, seg=10)
        chain(b, [(0.148 * side, 0.03 * y, 0.86), (0.165 * side, 0.025 * y, 0.95)], 0.028, 0.008, dark, seg=8)

    return b.finish("echo_fox", BUDGET, ao_strength=0.22)


FIGURINES = {"iron_warden": iron_warden, "lyra_strand": lyra_strand, "bassbreaker": bassbreaker, "echo_fox": echo_fox}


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
