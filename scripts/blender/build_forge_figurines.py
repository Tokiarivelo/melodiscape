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
from forge_face import FaceStyle, toy_face  # noqa: E402
from forge_anatomy import apply_sway, collectible, hand, limb, plate, pleats, swaying, vloft  # noqa: E402
from mathutils import Vector  # noqa: E402

BUDGET = 18000
FRONT = -1.0  # Blender -y is three.js +z: the figure faces the camera


def iron_warden() -> bpy.types.Object:
    """Iron Warden: a hooded knight who keeps the music, standing at rest with both hands on a planted longsword.

    Statue proportions (about 6.5 heads, 1 unit to the hood's peak): armoured sabatons, steel greaves with knee cops
    over dark hose, cuisses, a midnight-blue tabard with a glowing amber star-note over a fluted steel breastplate, a
    leather belt with a bronze buckle and pouch, hanging tassets, three-lame pauldrons with rivets, vambraces and
    gauntlets with fingers, a deep-teal mantle and pointed hood framing a bronze mask (brow, nose, cheekbones, glowing
    eye slits, breathing grille), and a heavy teal cape falling in folds to the heels.
    """
    b = Builder()
    leather = lin("#3b2a20")
    steel = lin("#b4bcc6")
    dark_steel = lin("#6c7480")
    hose = lin("#232a3a")
    tabard = lin("#1d2d55")
    cloth = lin("#1d5753")
    cloth_dark = lin("#143f3c")
    bronze = lin("#cf9f5f")
    bronze_dark = lin("#8a6436")
    amber = lin("#ffc247")
    F = FRONT

    # Legs: hose, cuisses, knee cops, greaves, sabatons.
    for side in (-1, 1):
        hip, knee, ankle = (0.068 * side, 0.0, 0.47), (0.074 * side, 0.012 * F, 0.27), (0.078 * side, 0.0, 0.065)
        limb(b, [hip, knee, ankle], [0.052, 0.036, 0.026], hose, seg=14)
        vloft(b, [(0.31, 0.044, 0.046, knee[0], 0.004 * F), (0.37, 0.054, 0.056, knee[0] * 0.97, 0.0), (0.45, 0.058, 0.058, hip[0], 0.0)], steel, seg=18)
        ell(b, (knee[0], 0.04 * F, 0.272), (0.036, 0.024, 0.038), steel, seg=14, rings=8)  # knee cop
        ell(b, (knee[0], 0.052 * F, 0.272), (0.014, 0.008, 0.014), bronze, seg=8, rings=5)  # cop rosette
        vloft(b, [(0.075, 0.033, 0.036, ankle[0], 0.004 * F), (0.15, 0.04, 0.046, ankle[0], 0.006 * F), (0.235, 0.039, 0.044, knee[0], 0.012 * F), (0.255, 0.034, 0.038, knee[0], 0.01 * F)], steel, seg=18)
        b.torus((ankle[0], 0.004 * F, 0.08), 0.037, 0.006, dark_steel, axis="Z", seg=18, ring=5)
        vloft(b, [(0.0, 0.0, 0.0, ankle[0], 0.03 * F), (0.004, 0.036, 0.07, ankle[0], 0.03 * F), (0.03, 0.038, 0.072, ankle[0], 0.028 * F), (0.06, 0.03, 0.04, ankle[0], 0.012 * F), (0.07, 0.0, 0.0, ankle[0], 0.012 * F)], dark_steel, seg=16, power=2.4)
        for k in range(3):  # sabaton lames
            b.torus((ankle[0], (0.05 + 0.014 * k) * F, 0.028 - 0.004 * k), 0.03 - 0.004 * k, 0.004, steel, axis="Y", seg=14, ring=4)

    # Hips, belt, tassets, tabard.
    vloft(b, [(0.43, 0.1, 0.07, 0, 0), (0.5, 0.118, 0.078, 0, 0), (0.56, 0.11, 0.075, 0, 0)], hose, seg=22)
    vloft(b, [(0.53, 0.121, 0.084, 0, 0), (0.565, 0.123, 0.086, 0, 0)], leather, seg=24)
    b.box((0, 0.088 * F, 0.548), (0.036, 0.012, 0.03), bronze, bevel=0.004)
    b.box((0, 0.093 * F, 0.548), (0.018, 0.006, 0.014), bronze_dark, bevel=0.002)
    b.box((0.09, 0.07 * F, 0.52), (0.04, 0.026, 0.04), leather, bevel=0.008)  # pouch
    for side in (-1, 1):
        for k in range(3):
            plate(b, (0.1 * side, 0.03 * F, 0.5 - 0.035 * k), (0.052 - 0.004 * k, 0.04, 0.03), steel if k % 2 == 0 else dark_steel, rot=(0, 0.35 * side, 0))
    vloft(b, [(0.16, 0.06, 0.011, 0, 0.098 * F), (0.3, 0.066, 0.012, 0, 0.092 * F), (0.45, 0.07, 0.012, 0, 0.085 * F), (0.53, 0.075, 0.012, 0, 0.082 * F)], tabard, seg=16, power=3.0, amp=0.003, seed=4)
    b.box((0, 0.1 * F, 0.17), (0.12, 0.006, 0.012), bronze, bevel=0.002)  # tabard hem

    # Torso: arming doublet, fluted breastplate, emblem.
    vloft(b, [(0.55, 0.1, 0.072, 0, 0), (0.64, 0.115, 0.085, 0, 0), (0.73, 0.138, 0.095, 0, 0), (0.79, 0.14, 0.09, 0, 0.004), (0.815, 0.09, 0.065, 0, 0.006), (0.835, 0.04, 0.04, 0, 0.006)], tabard, seg=24)
    vloft(b, [(0.565, 0.104, 0.08, 0, 0.004 * F), (0.64, 0.12, 0.092, 0, 0.006 * F), (0.72, 0.14, 0.1, 0, 0.006 * F), (0.785, 0.136, 0.092, 0, 0.002 * F), (0.8, 0.12, 0.075, 0, 0)], steel, seg=26)
    ell(b, (0, 0.098 * F, 0.68), (0.012, 0.012, 0.11), lin("#c9d0d8"), seg=10, rings=8)  # central ridge
    for side in (-1, 1):
        ell(b, (0.06 * side, 0.09 * F, 0.66), (0.006, 0.008, 0.09), dark_steel, rot=(0, 0.12 * side, 0), seg=8, rings=6)  # flutes
    b.cylinder((0, 0.106 * F, 0.715), (0, 0.118 * F, 0.715), 0.034, 0.03, amber, seg=5)  # star note
    ell(b, (0.006, 0.12 * F, 0.712), (0.009, 0.006, 0.02), amber, rot=(0, 0.2, 0), seg=8, rings=5)
    b.cylinder((0.014, 0.12 * F, 0.712), (0.014, 0.12 * F, 0.745), 0.003, 0.003, amber, seg=6)
    b.torus((0, 0.105 * F, 0.715), 0.04, 0.004, bronze, axis="Y", seg=20, ring=4)

    # Shoulders and arms: pauldrons, rerebraces, couters, vambraces, gauntlets on the sword grip.
    grip = Vector((0.0, 0.17 * F, 0.5))
    for side in (-1, 1):
        sh = Vector((0.148 * side, 0.0, 0.77))
        el = Vector((0.175 * side, 0.05 * F, 0.625))
        wr = Vector((0.03 * side, 0.15 * F, 0.53 + (0.03 if side > 0 else 0.0)))
        limb(b, [sh, el, wr], [0.042, 0.033, 0.026], hose, seg=14)
        for k in range(3):
            plate(b, (sh.x + 0.012 * side, 0.0, sh.z + 0.03 - 0.028 * k), (0.075 - 0.006 * k, 0.07 - 0.004 * k, 0.04), steel if k == 0 else (dark_steel if k == 1 else steel), rot=(0, 0.45 * side, 0), seg=18)
        for k in range(4):
            a = 0.6 + k * 0.6
            ell(b, (sh.x + 0.06 * side * math.cos(a) * 0.9, 0.06 * F * math.sin(a), sh.z + 0.045), (0.006, 0.006, 0.006), bronze, seg=6, rings=4)
        limb(b, [sh.lerp(el, 0.25), sh.lerp(el, 0.85)], [0.04, 0.036], steel, seg=16)
        ell(b, el, (0.04, 0.04, 0.04), steel, seg=14, rings=8)
        ell(b, el + Vector((0.025 * side, 0.01, 0)), (0.028, 0.012, 0.03), dark_steel, rot=(0, 0, 0.4 * side), seg=12, rings=6)  # couter wing
        limb(b, [el.lerp(wr, 0.15), el.lerp(wr, 0.9)], [0.036, 0.031], steel, seg=16)
        b.torus(tuple(el.lerp(wr, 0.92)), 0.034, 0.008, dark_steel, axis="X", seg=14, ring=5)
        fwd = (grip - wr).normalized()
        hand(b, wr, fwd, (0, F * 1.0, 0.2), (0, 0, -1 if side > 0 else 1), steel, knuckle=dark_steel, scale=1.15, curl=1.1)

    # Longsword planted before him: blade, fuller, cross, grip, pommel.
    b.box((0, 0.17 * F, 0.25), (0.034, 0.008, 0.36), lin("#d5dbe2"), bevel=0.003)
    b.box((0, 0.175 * F, 0.27), (0.008, 0.004, 0.3), dark_steel, bevel=0.001)
    vloft(b, [(0.04, 0.0, 0.0, 0, 0.17 * F), (0.07, 0.017, 0.004, 0, 0.17 * F)], lin("#d5dbe2"), seg=8)  # point
    b.box((0, 0.17 * F, 0.44), (0.17, 0.022, 0.018), bronze, bevel=0.006)
    for side in (-1, 1):
        ell(b, (0.088 * side, 0.17 * F, 0.44), (0.014, 0.014, 0.014), bronze, seg=10, rings=6)
    b.cylinder((0, 0.17 * F, 0.43), (0, 0.17 * F, 0.6), 0.016, 0.016, leather, seg=12)
    ell(b, (0, 0.17 * F, 0.615), (0.022, 0.018, 0.024), bronze, seg=14, rings=8)
    ell(b, (0, 0.188 * F, 0.615), (0.009, 0.004, 0.009), amber, seg=8, rings=5)

    # Mantle, neck, head, bronze mask, hood.
    vloft(b, [(0.75, 0.15, 0.1, 0, 0.012), (0.79, 0.185, 0.122, 0, 0.012), (0.83, 0.13, 0.1, 0, 0.014), (0.855, 0.07, 0.065, 0, 0.012)], cloth, seg=26, amp=0.006, seed=9)
    limb(b, [(0, 0.004, 0.82), (0, 0.006, 0.86)], [0.036, 0.034], hose, seg=12)
    skin = lin("#c99a74")
    beard = lin("#6d5c4c")
    toy_face(b, (0, 0.036 * F, 0.895), 0.05, FaceStyle(skin=skin, iris=lin("#4d7a96"), brow=lin("#463a30"), lips=lin("#a85a52"), lash=lin("#2a1e18"),
                                                      smile=-0.25, brow_tilt=-0.7, brow_height=-0.3, eye_size=1.0, lid=0.5, nose=1.25, jaw=1.3, brow_ridge=0.8), F)
    ell(b, (0, 0.07 * F, 0.838), (0.026, 0.022, 0.022), beard, rot=(0.3, 0, 0), seg=14, rings=8, amp=0.05, seed=3)  # chin beard
    for side in (-1, 1):
        ell(b, (0.04 * side, 0.052 * F, 0.862), (0.01, 0.026, 0.03), beard, rot=(0, 0, 0.1 * side), seg=10, rings=6, amp=0.05, seed=4 + side)  # sideburns
        ell(b, (0.036 * side, 0.058 * F, 0.838), (0.012, 0.024, 0.018), beard, seg=8, rings=5, amp=0.06, seed=8 + side)  # jaw beard
        ell(b, (0.014 * side, 0.088 * F, 0.8625), (0.016, 0.008, 0.006), beard, rot=(0, 0, -0.3 * side), seg=10, rings=5)  # moustache
    vloft(b, [(0.925, 0.05, 0.05, 0, 0.03 * F), (0.955, 0.052, 0.054, 0, 0.034 * F), (0.975, 0.045, 0.047, 0, 0.034 * F), (0.99, 0.025, 0.027, 0, 0.034 * F), (0.996, 0.0, 0.0, 0, 0.034 * F)], lin("#7a6a58"), seg=28, amp=0.003, seed=31)  # cropped hair
    vloft(b, [(0.8, 0.12, 0.1, 0, 0.03), (0.84, 0.092, 0.09, 0, 0.024), (0.88, 0.09, 0.094, 0, 0.022), (0.93, 0.088, 0.092, 0, 0.026), (0.965, 0.072, 0.078, 0, 0.036), (0.99, 0.04, 0.046, 0, 0.065), (1.0, 0.0, 0.0, 0, 0.1)], cloth, seg=28, amp=0.006, seed=7)
    for side in (-1, 1):  # hood sides falling past the cheeks
        ell(b, (0.07 * side, 0.03 * F, 0.86), (0.03, 0.045, 0.07), cloth, rot=(0.2, 0, 0.15 * side), seg=14, rings=8, amp=0.05, seed=12 + side)
    b.torus((0, 0.058 * F, 0.9), 0.072, 0.013, cloth_dark, axis="Y", seg=28, ring=6)  # hood rim framing the mask

    # Cape: heavy folds from the shoulders to the heels.
    top = [(-0.15, 0.06, 0.79), (-0.07, 0.095, 0.8), (0.0, 0.1, 0.8), (0.07, 0.095, 0.8), (0.15, 0.06, 0.79)]
    bottom = [(-0.26, 0.12, 0.04), (-0.13, 0.2, 0.035), (0.0, 0.23, 0.03), (0.13, 0.2, 0.035), (0.26, 0.12, 0.04)]
    with swaying(b, 0.8, 0.7, power=1.4):
        pleats(b, top, bottom, 11, 0.022, 0.034, cloth, seed=2.0)
        pleats(b, [(x * 0.9, y - 0.01, z) for x, y, z in top], [(x * 0.92, y - 0.02, z + 0.02) for x, y, z in bottom], 7, 0.02, 0.03, cloth_dark, seed=5.0)

    apply_sway(b)
    collectible(b, neck=0.835)
    return b.finish("iron_warden", BUDGET, ao_strength=0.3)


def face(b: Builder, c, r, skin, eye, iris, brow, lips, F, blush=None):
    """A sculpted face on the head ellipsoid centred `c` with radii `r`: jaw, cheekbones, nose, lips, almond eyes
    (white, iris, highlight, lid), brows. Realistic proportions: eyes at half the head height."""
    cx, cy, cz = c
    rx, ry, rz = r
    ell(b, c, r, skin, seg=24, rings=16)
    ell(b, (cx, cy + ry * 0.35 * F, cz - rz * 0.45), (rx * 0.72, ry * 0.62, rz * 0.5), skin, seg=18, rings=10)  # jaw
    ell(b, (cx, cy + ry * 0.92 * F, cz - rz * 0.06), (rx * 0.13, ry * 0.2, rz * 0.24), skin, rot=(-0.25, 0, 0), seg=10, rings=6)  # nose
    ell(b, (cx, cy + ry * 1.02 * F, cz - rz * 0.27), (rx * 0.09, ry * 0.08, rz * 0.06), skin, seg=8, rings=5)  # nose tip
    ell(b, (cx, cy + ry * 0.86 * F, cz - rz * 0.47), (rx * 0.3, ry * 0.08, rz * 0.06), lips, seg=12, rings=6)  # lips
    ell(b, (cx, cy + ry * 0.8 * F, cz - rz * 0.72), (rx * 0.28, ry * 0.18, rz * 0.12), skin, seg=10, rings=6)  # chin
    for side in (-1, 1):
        ex = cx + rx * 0.36 * side
        ell(b, (cx + rx * 0.55 * side, cy + ry * 0.62 * F, cz - rz * 0.12), (rx * 0.28, ry * 0.2, rz * 0.16), skin, seg=10, rings=6)  # cheekbone
        ell(b, (ex, cy + ry * 0.84 * F, cz + rz * 0.06), (rx * 0.22, ry * 0.1, rz * 0.15), lin("#f3efe8"), seg=14, rings=8)  # eye white
        ell(b, (ex, cy + ry * 0.9 * F, cz + rz * 0.05), (rx * 0.13, ry * 0.06, rz * 0.13), iris, seg=12, rings=8)
        ell(b, (ex, cy + ry * 0.94 * F, cz + rz * 0.05), (rx * 0.065, ry * 0.03, rz * 0.065), eye, seg=10, rings=6)  # pupil
        ell(b, (ex - rx * 0.05 * side, cy + ry * 0.97 * F, cz + rz * 0.11), (rx * 0.03, ry * 0.012, rz * 0.03), lin("#fbfaf6"), seg=6, rings=4)
        ell(b, (ex, cy + ry * 0.86 * F, cz + rz * 0.2), (rx * 0.25, ry * 0.08, rz * 0.05), skin, seg=12, rings=5)  # upper lid
        ell(b, (ex, cy + ry * 0.9 * F, cz + rz * 0.18), (rx * 0.21, ry * 0.03, rz * 0.02), eye, seg=10, rings=4)  # lash line
        ell(b, (ex + rx * 0.02 * side, cy + ry * 0.88 * F, cz + rz * 0.36), (rx * 0.24, ry * 0.05, rz * 0.035), brow, rot=(0, -0.15 * side, 0), seg=10, rings=5)
        ell(b, (cx + rx * 0.98 * side, cy, cz), (rx * 0.12, ry * 0.2, rz * 0.24), skin, seg=10, rings=6)  # ear
        if blush is not None:
            ell(b, (cx + rx * 0.5 * side, cy + ry * 0.7 * F, cz - rz * 0.25), (rx * 0.18, ry * 0.05, rz * 0.1), blush, seg=8, rings=5)


def lyra_strand() -> bpy.types.Object:
    """Lyra Strand: a young bard who fights with sound, playing her lyre-shield.

    Statue proportions (about 7 heads): soft suede boots with folded cuffs, cream leggings, a plum tunic-dress flared to
    mid-thigh with gold trim and a knotted gold sash, a cropped cyan shoulder cape, bare forearms with leather bracers,
    a sculpted face (almond green eyes, freckled cheeks, soft lips), copper hair to the shoulders with a long side
    braid tied by a glowing ring, and a lyre-shield on her left forearm (two curved gold horns, a crossbar, a sound box,
    five glowing strings) that her right hand plucks.
    """
    b = Builder()
    boot = lin("#5a3a2e")
    suede = lin("#6e4a3a")
    legs = lin("#e6d8bf")
    tunic = lin("#6a2c6c")
    tunic_dark = lin("#4e1f52")
    gold = lin("#d9b45a")
    cape = lin("#27879a")
    skin = lin("#efc5a3")
    hair = lin("#b0502a")
    hair_dark = lin("#8a3a1e")
    cyan = lin("#8ff3ff")
    leather = lin("#6b4630")
    F = FRONT

    for side in (-1, 1):
        hip, knee, ankle = (0.055 * side, 0.0, 0.49), (0.06 * side, 0.01 * F, 0.28), (0.064 * side, 0.0, 0.06)
        limb(b, [hip, knee, ankle], [0.046, 0.032, 0.022], legs, seg=14)
        vloft(b, [(0.0, 0.0, 0.0, ankle[0], 0.026 * F), (0.004, 0.03, 0.06, ankle[0], 0.026 * F), (0.03, 0.032, 0.062, ankle[0], 0.02 * F), (0.07, 0.028, 0.032, ankle[0], 0.004 * F), (0.2, 0.033, 0.036, knee[0], 0.006 * F), (0.235, 0.037, 0.04, knee[0], 0.008 * F)], boot, seg=16)
        vloft(b, [(0.215, 0.04, 0.043, knee[0], 0.008 * F), (0.25, 0.046, 0.048, knee[0], 0.009 * F), (0.262, 0.04, 0.042, knee[0], 0.009 * F)], suede, seg=16, amp=0.002, seed=side)

    # Tunic-dress, sash, trim.
    vloft(b, [(0.36, 0.15, 0.115, 0, 0.004), (0.42, 0.125, 0.09, 0, 0), (0.5, 0.11, 0.075, 0, 0), (0.58, 0.095, 0.065, 0, 0), (0.66, 0.12, 0.075, 0, 0), (0.73, 0.13, 0.078, 0, 0.004), (0.77, 0.1, 0.065, 0, 0.006), (0.79, 0.04, 0.035, 0, 0.006)], tunic, seg=28, amp=0.004, seed=6)
    b.torus((0, 0.004, 0.365), 0.135, 0.006, gold, axis="Z", seg=32, ring=4)
    vloft(b, [(0.55, 0.1, 0.07, 0, 0), (0.585, 0.1, 0.07, 0, 0)], gold, seg=24)
    ell(b, (0.07, 0.07 * F, 0.56), (0.02, 0.012, 0.016), gold, seg=8, rings=5)
    chain(b, [(0.07, 0.072 * F, 0.55), (0.08, 0.08 * F, 0.48), (0.075, 0.09 * F, 0.42)], 0.008, 0.005, gold, seg=6)
    ell(b, (0, 0.06 * F, 0.72), (0.035, 0.01, 0.05), tunic_dark, seg=10, rings=6)  # neckline
    for k in range(5):
        ell(b, ((k - 2) * 0.05, 0.1 * F if abs(k - 2) < 2 else 0.08 * F, 0.4), (0.012, 0.01, 0.04), tunic_dark, seg=8, rings=5)  # skirt folds

    # Cape on the shoulders.
    vloft(b, [(0.64, 0.125, 0.085, 0, 0.03), (0.7, 0.14, 0.092, 0, 0.022), (0.75, 0.115, 0.075, 0, 0.012), (0.78, 0.055, 0.042, 0, 0.01)], cape, seg=26, amp=0.005, seed=4)
    with swaying(b, 0.74, 0.26, power=1.2):
        pleats(b, [(-0.12, 0.07, 0.74), (0.0, 0.09, 0.75), (0.12, 0.07, 0.74)], [(-0.15, 0.1, 0.52), (0.0, 0.13, 0.5), (0.15, 0.1, 0.52)], 7, 0.016, 0.024, cape, seed=3.0)
    ell(b, (0, 0.062 * F, 0.765), (0.016, 0.01, 0.016), cyan, seg=10, rings=6)  # clasp

    # Arms: left holds the lyre before the hip, right plucks its strings.
    lyre = Vector((-0.07, 0.15 * F, 0.5))
    for side in (-1, 1):
        sh = Vector((0.125 * side, 0.004, 0.74))
        el = Vector((0.16 * side, 0.04 * F, 0.6)) if side < 0 else Vector((0.15, 0.06 * F, 0.6))
        wr = Vector((-0.1, 0.12 * F, 0.5)) if side < 0 else Vector((0.0, 0.17 * F, 0.53))
        limb(b, [sh, el, wr], [0.034, 0.025, 0.019], skin, seg=12)
        ell(b, sh + Vector((0.005 * side, 0, 0.005)), (0.042, 0.042, 0.036), tunic, seg=14, rings=8)  # sleeve cap
        limb(b, [sh, sh.lerp(el, 0.6)], [0.037, 0.031], tunic, seg=14)
        limb(b, [el.lerp(wr, 0.45), el.lerp(wr, 0.92)], [0.023, 0.021], leather, seg=12)  # bracer
        if side < 0:
            hand(b, wr, (0, F * 1.0, 0.3), (-1, 0, 0), (0, 0, 1), skin, scale=0.95, curl=0.8)
        else:
            hand(b, wr, (-0.6, F * 0.6, -0.4), (0, F * 1.0, 0.5), (0, 0, 1), skin, scale=0.95, curl=0.35)

    sx, sy, sz = lyre.x, lyre.y, lyre.z
    for side in (-1, 1):
        chain(b, [(sx + 0.045 * side, sy, sz - 0.07), (sx + 0.085 * side, sy, sz), (sx + 0.065 * side, sy, sz + 0.08), (sx + 0.095 * side, sy, sz + 0.13)], 0.014, 0.008, gold, seg=10)
        ell(b, (sx + 0.095 * side, sy, sz + 0.135), (0.012, 0.012, 0.012), gold, seg=8, rings=5)
    b.cylinder((sx - 0.08, sy, sz + 0.09), (sx + 0.08, sy, sz + 0.09), 0.009, 0.009, gold, seg=10)
    vloft(b, [(sz - 0.1, 0.0, 0.0, sx, sy), (sz - 0.095, 0.05, 0.02, sx, sy), (sz - 0.06, 0.06, 0.022, sx, sy), (sz - 0.05, 0.0, 0.0, sx, sy)], lin("#8a5a2c"), seg=16)  # sound box
    for i in range(5):
        x = sx - 0.036 + i * 0.018
        b.cylinder((x, sy, sz - 0.055), (x, sy, sz + 0.09), 0.0025, 0.0025, cyan, seg=5)

    # Neck, head, face, hair.
    limb(b, [(0, 0.004, 0.77), (0, 0.006, 0.84)], [0.03, 0.026], skin, seg=14)
    ell(b, (0, 0.03 * F, 0.775), (0.05, 0.03, 0.022), skin, seg=14, rings=6)  # collarbones
    toy_face(b, (0, 0.004, 0.89), 0.05, FaceStyle(skin=skin, iris=lin("#2f8f5a"), brow=lin("#6a2a14"), lips=lin("#d0607a"), blush=lin("#f0a090"),
                                                    smile=0.6, open_mouth=0.0, brow_tilt=0.25, brow_height=0.3, eye_size=1.1, lid=0.25, nose=0.8), F)
    for side in (-1, 1):  # freckles on the cheeks
        for k in range(3):
            ell(b, (0.03 * side + (k - 1) * 0.007 * side, 0.038 * F, 0.872 + 0.005 * (k % 2)), (0.0017, 0.0012, 0.0017), lin("#c08660"), seg=6, rings=4)
    vloft(b, [(0.94, 0.057, 0.062, 0, 0.008), (0.955, 0.055, 0.06, 0, 0.004), (0.975, 0.045, 0.05, 0, 0.0), (0.99, 0.024, 0.028, 0, 0.0), (0.996, 0.0, 0.0, 0, 0.0)], hair, seg=30, amp=0.003, seed=21)  # cap
    vloft(b, [(0.875, 0.05, 0.044, 0, 0.02), (0.915, 0.055, 0.05, 0, 0.016), (0.945, 0.055, 0.056, 0, 0.012)], hair_dark, seg=26, amp=0.003, seed=22)  # nape and back of the skull under the cap
    for k in range(19):  # long hair: strands rooted on the skull, flowing back and down over the shoulders (swaying)
        th = math.radians(-150 + k * 300 / 18)  # 0 = straight behind the head
        sx_, cy_ = math.sin(th), math.cos(th)
        flare = 1.0 + 0.1 * abs(cy_)
        pts = [(0.05 * sx_ * 0.95, 0.004 + 0.05 * cy_ * 0.95, 0.925), (0.056 * sx_ * flare, 0.004 + 0.056 * cy_ * flare, 0.895),
               (0.062 * sx_ * flare, 0.004 + 0.06 * cy_ * flare + 0.006, 0.84), (0.064 * sx_ * flare, 0.004 + 0.056 * cy_ * flare + 0.012, 0.77 - 0.012 * abs(sx_))]
        with swaying(b, 0.93, 0.18):
            chain(b, pts, 0.0125, 0.007, hair if k % 2 else hair_dark, seg=8)
    ell(b, (-0.006, 0.045 * F, 0.955), (0.058, 0.02, 0.034), hair, rot=(0.35, 0.0, -0.16), seg=20, rings=10, amp=0.05, seed=26)  # swept fringe
    ell(b, (0.032, 0.046 * F, 0.95), (0.02, 0.012, 0.024), hair_dark, rot=(0.1, 0.0, -0.3), seg=12, rings=6, amp=0.06, seed=27)
    ell(b, (-0.036, 0.047 * F, 0.95), (0.018, 0.012, 0.022), hair, rot=(0.1, 0.0, 0.3), seg=12, rings=6, amp=0.06, seed=28)
    for side in (-1, 1):
        for k in range(4):  # locks over the ears to the shoulders
            chain(b, [(0.055 * side, 0.01 * F + k * 0.012, 0.9), (0.066 * side, 0.005 + k * 0.012, 0.84), (0.06 * side, 0.012 + k * 0.012, 0.79)], 0.012, 0.006, hair if k % 2 else hair_dark, seg=6)
    braid = [(0.06, 0.02 * F, 0.8), (0.075, 0.035 * F, 0.74), (0.08, 0.045 * F, 0.68), (0.078, 0.05 * F, 0.62), (0.074, 0.05 * F, 0.57)]
    for i, (bx, by, bz) in enumerate(braid):
        for k in (-1, 1):
            ell(b, (bx + 0.006 * k, by, bz + 0.012 * k), (0.018 - i * 0.002, 0.016 - i * 0.002, 0.026), hair if k < 0 else hair_dark, rot=(0, 0.5 * k, 0), seg=10, rings=6)
    b.torus((0.074, 0.05 * F, 0.55), 0.016, 0.005, cyan, axis="Z", seg=14, ring=4)
    chain(b, [(0.074, 0.05 * F, 0.545), (0.078, 0.052 * F, 0.51)], 0.012, 0.004, hair, seg=8)

    apply_sway(b)
    collectible(b, neck=0.8)
    return b.finish("lyra_strand", BUDGET, ao_strength=0.25)


def bassbreaker() -> bpy.types.Object:
    """Bassbreaker: a stocky guardian machine built from studio speaker cabinets, fists down, ready to drop the bass.

    Hard-surface proportions (1 unit tall, 0.7 wide): heavy block feet with toe plates, hydraulic shins with chrome
    pistons, a walnut cabinet chest with charcoal baffle, a 12-inch woofer (surround, ribbed cone, dust cap) inside a
    glowing orange ring, two tweeters, bolts in the corners, a perforated grille band, shoulder cabinets with port
    holes, jointed arms with ribbed hoses, three-finger fists, a domed head with a cyan visor, studio headphones.
    """
    b = Builder()
    wood = lin("#6a4026")
    wood_dark = lin("#4c2c18")
    charcoal = lin("#2a2d34")
    grille = lin("#3b3f48")
    steel = lin("#b8c0c8")
    chrome = lin("#d9dee4")
    rubber = lin("#1c1d21")
    orange = lin("#ff8a2a")
    teal = lin("#8ff3ff")
    F = FRONT

    for side in (-1, 1):
        x = 0.13 * side
        b.box((x, 0.015 * F, 0.04), (0.15, 0.2, 0.08), charcoal, bevel=0.018)
        b.box((x, 0.1 * F, 0.035), (0.14, 0.04, 0.06), steel, bevel=0.012)  # toe plate
        for k in range(2):
            ell(b, (x + (k - 0.5) * 0.08, 0.122 * F, 0.04), (0.008, 0.005, 0.008), chrome, seg=6, rings=4)
        b.box((x, 0.0, 0.15), (0.11, 0.11, 0.2), charcoal, bevel=0.02)  # shin housing, standing in the foot
        for k in (-1, 1):
            b.cylinder((x + 0.035 * k, 0.06 * F, 0.09), (x + 0.035 * k, 0.06 * F, 0.25), 0.012, 0.012, chrome, seg=10)  # pistons
            b.cylinder((x + 0.035 * k, 0.06 * F, 0.17), (x + 0.035 * k, 0.06 * F, 0.27), 0.017, 0.017, steel, seg=10)
        ell(b, (x, 0.0, 0.27), (0.06, 0.06, 0.05), steel, seg=14, rings=8)  # knee
        b.box((x, 0.0, 0.31), (0.12, 0.11, 0.06), charcoal, bevel=0.015)

    # Cabinet chest.
    b.box((0, 0.0, 0.5), (0.46, 0.32, 0.36), wood, bevel=0.03)
    b.box((0, 0.0, 0.5), (0.47, 0.25, 0.3), wood_dark, bevel=0.02)  # side panels inset
    b.box((0, 0.155 * F, 0.5), (0.4, 0.03, 0.32), grille, bevel=0.015)
    for cx in (-1, 1):
        for cz in (-1, 1):
            ell(b, (0.175 * cx, 0.172 * F, 0.5 + 0.135 * cz), (0.009, 0.006, 0.009), chrome, seg=8, rings=4)
    b.cylinder((0, 0.165 * F, 0.47), (0, 0.18 * F, 0.47), 0.135, 0.135, charcoal, seg=36)
    b.torus((0, 0.18 * F, 0.47), 0.13, 0.014, orange, axis="Y", seg=36, ring=6)
    b.torus((0, 0.176 * F, 0.47), 0.11, 0.012, rubber, axis="Y", seg=32, ring=6)  # surround
    for k in range(5):  # ribbed cone
        r = 0.095 - k * 0.016
        b.torus((0, (0.168 - k * 0.006) * F, 0.47), r, 0.004, grille, axis="Y", seg=28, ring=4)
    ell(b, (0, 0.16 * F, 0.47), (0.1, 0.03, 0.1), grille, seg=24, rings=10)
    ell(b, (0, 0.19 * F, 0.47), (0.032, 0.018, 0.032), steel, seg=14, rings=8)  # dust cap
    for side in (-1, 1):
        b.cylinder((0.13 * side, 0.165 * F, 0.625), (0.13 * side, 0.175 * F, 0.625), 0.03, 0.03, charcoal, seg=16)
        ell(b, (0.13 * side, 0.178 * F, 0.625), (0.022, 0.012, 0.022), steel, seg=12, rings=6)  # tweeter dome
    for k in range(13):  # perforated band
        ell(b, ((k - 6) * 0.026, 0.172 * F, 0.36), (0.006, 0.004, 0.006), rubber, seg=6, rings=4)
    b.box((0, 0.0, 0.69), (0.3, 0.24, 0.04), charcoal, bevel=0.012)  # top plate / neck ring

    # Shoulders and arms.
    for side in (-1, 1):
        sx = 0.29 * side
        b.box((sx, 0.0, 0.63), (0.13, 0.2, 0.13), wood, bevel=0.02)
        b.cylinder((sx, 0.1 * F, 0.63), (sx, 0.102 * F, 0.63), 0.035, 0.035, rubber, seg=16)  # bass port
        b.torus((sx, 0.102 * F, 0.63), 0.035, 0.006, steel, axis="Y", seg=16, ring=4)
        el = Vector((0.34 * side, 0.02 * F, 0.46))
        wr = Vector((0.35 * side, 0.06 * F, 0.31))
        limb(b, [Vector((sx, 0, 0.58)), el, wr], [0.045, 0.042, 0.038], charcoal, seg=14)
        for k in range(5):  # ribbed hose
            p = Vector((sx, 0, 0.58)).lerp(el, 0.15 + k * 0.17)
            b.torus(tuple(p), 0.048, 0.006, steel, axis="Z", seg=14, ring=4)
        ell(b, el, (0.05, 0.05, 0.05), steel, seg=14, rings=8)
        b.box((wr.x, wr.y, wr.z - 0.03), (0.11, 0.11, 0.1), charcoal, bevel=0.025)  # fist
        for k in range(3):
            b.box((wr.x + (k - 1) * 0.034, wr.y + 0.055 * F, wr.z - 0.03), (0.028, 0.03, 0.08), charcoal, bevel=0.01)  # fingers
            ell(b, (wr.x + (k - 1) * 0.034, wr.y + 0.072 * F, wr.z), (0.01, 0.006, 0.01), chrome, seg=6, rings=4)  # knuckle studs
        b.box((wr.x - 0.05 * side, wr.y + 0.02 * F, wr.z - 0.02), (0.03, 0.04, 0.05), charcoal, bevel=0.01)  # thumb

    # Head with visor and headphones.
    limb(b, [(0, 0, 0.7), (0, 0, 0.74)], [0.05, 0.05], steel, seg=14)
    ell(b, (0, 0, 0.82), (0.115, 0.11, 0.1), charcoal, seg=24, rings=14)
    vloft(b, [(0.76, 0.1, 0.1, 0, 0), (0.79, 0.112, 0.108, 0, 0)], steel, seg=24)  # jaw ring
    b.box((0, 0.098 * F, 0.83), (0.16, 0.03, 0.05), teal, bevel=0.012)
    b.box((0, 0.088 * F, 0.83), (0.18, 0.03, 0.07), rubber, bevel=0.015)  # visor frame
    b.torus((0, 0, 0.84), 0.135, 0.016, steel, axis="Y", seg=28, ring=6)
    for side in (-1, 1):
        b.cylinder((0.11 * side, 0, 0.82), (0.155 * side, 0, 0.82), 0.06, 0.056, wood, seg=20)
        b.cylinder((0.155 * side, 0, 0.82), (0.16 * side, 0, 0.82), 0.05, 0.05, charcoal, seg=20)
        b.torus((0.158 * side, 0, 0.82), 0.045, 0.008, orange, axis="X", seg=18, ring=4)

    collectible(b, neck=0.72)
    return b.finish("bassbreaker", BUDGET, ao_strength=0.28)


def echo_fox() -> bpy.types.Object:
    """Echo: a red fox scout who hears every note, standing upright on digitigrade legs, whistle in paw.

    Real red-fox features at statue proportions (1 unit to the ear tips): long tapered muzzle with a black nose and
    dark lip line, white cheeks, throat and chest, amber almond eyes with black tear marks, tall ears black at the back
    with cream fur inside, black "stockings" on the legs and forearms, ragged fur tufts at the cheeks, elbows and chest,
    a long bushy tail with a white tip, a green scarf with a knotted tail, a leather satchel on a strap, a glowing whistle.
    """
    b = Builder()
    fur = lin("#cf5f22")
    fur_light = lin("#e07a35")
    cream = lin("#f1e4cf")
    black = lin("#2a1d18")
    scarf = lin("#2f7a4e")
    leather = lin("#7a4e2c")
    amber = lin("#ffc247")
    eye = lin("#d99a2b")
    F = FRONT

    for side in (-1, 1):  # digitigrade legs: thigh, hock, long foot
        hip, knee, hock, paw = (0.06 * side, 0.01, 0.47), (0.07 * side, 0.06 * F, 0.32), (0.072 * side, 0.03, 0.14), (0.07 * side, 0.03 * F, 0.03)
        ell(b, (hip[0], 0.02, 0.42), (0.06, 0.07, 0.09), fur, seg=16, rings=10, amp=0.06, seed=side)  # haunch
        limb(b, [hip, knee], [0.05, 0.034], fur, seg=14)
        limb(b, [knee, hock, paw], [0.032, 0.022, 0.02], black, seg=12)
        ell(b, (paw[0], 0.045 * F, 0.02), (0.03, 0.045, 0.02), black, seg=12, rings=6)
        for k in range(3):
            ell(b, (paw[0] + (k - 1) * 0.016, 0.085 * F, 0.016), (0.009, 0.012, 0.01), black, seg=6, rings=4)

    # Body: chest, belly, back.
    vloft(b, [(0.44, 0.09, 0.075, 0, 0.01), (0.52, 0.1, 0.08, 0, 0.005), (0.6, 0.11, 0.085, 0, 0), (0.68, 0.11, 0.08, 0, 0.005), (0.73, 0.08, 0.065, 0, 0.012), (0.76, 0.05, 0.05, 0, 0.02)], fur, seg=24, amp=0.004, seed=3)
    vloft(b, [(0.47, 0.05, 0.02, 0, 0.07 * F), (0.56, 0.065, 0.025, 0, 0.078 * F), (0.66, 0.07, 0.03, 0, 0.075 * F), (0.72, 0.05, 0.03, 0, 0.06 * F)], cream, seg=18, amp=0.006, seed=5)
    for k in range(6):  # chest ruff tufts
        ell(b, ((k - 2.5) * 0.02, 0.09 * F, 0.68 + 0.01 * math.sin(k)), (0.018, 0.012, 0.03), cream, rot=(0.3, 0, (k - 2.5) * 0.2), seg=8, rings=5, amp=0.15, seed=k)

    # Scarf, strap, satchel.
    vloft(b, [(0.72, 0.075, 0.07, 0, 0.012), (0.75, 0.08, 0.075, 0, 0.012), (0.77, 0.065, 0.062, 0, 0.014)], scarf, seg=24, amp=0.004, seed=8)
    ell(b, (0.03, 0.08 * F, 0.735), (0.022, 0.014, 0.018), scarf, seg=10, rings=6)
    chain(b, [(0.035, 0.085 * F, 0.73), (0.05, 0.1 * F, 0.66), (0.06, 0.1 * F, 0.6)], 0.016, 0.012, scarf, seg=8)
    chain(b, [(0.025, 0.085 * F, 0.73), (0.02, 0.098 * F, 0.67)], 0.014, 0.011, scarf, seg=8)
    strap = [(-0.08, 0.06 * F, 0.73), (-0.02, 0.095 * F, 0.64), (0.06, 0.09 * F, 0.55), (0.11, 0.04 * F, 0.49)]
    chain(b, strap, 0.008, 0.008, leather, seg=6)
    b.box((0.115, 0.01 * F, 0.47), (0.05, 0.1, 0.075), leather, bevel=0.012)
    b.box((0.118, 0.012 * F, 0.497), (0.054, 0.104, 0.03), lin("#5e3a1f"), bevel=0.008)
    ell(b, (0.143, 0.012 * F, 0.488), (0.004, 0.008, 0.008), amber, seg=6, rings=4)

    # Arms: fur upper arm, black forearm, paw with fingers; left raises the whistle to the muzzle.
    for side in (-1, 1):
        sh = Vector((0.1 * side, 0.01, 0.71))
        el = Vector((0.13 * side, 0.04 * F, 0.58)) if side > 0 else Vector((-0.11, 0.08 * F, 0.62))
        wr = Vector((0.12 * side, 0.08 * F, 0.5)) if side > 0 else Vector((-0.04, 0.12 * F, 0.72))
        limb(b, [sh, el], [0.036, 0.028], fur, seg=12)
        ell(b, el + Vector((0.01 * side, 0.01, -0.005)), (0.02, 0.016, 0.016), fur_light, seg=8, rings=5, amp=0.2, seed=side * 3)  # elbow tuft
        limb(b, [el, wr], [0.026, 0.02], black, seg=12)
        if side > 0:
            hand(b, wr, (0, F * 0.3, -1), (0, F * 1.0, 0), (-1, 0, 0), black, scale=0.85, curl=0.7)
        else:
            hand(b, wr, (0.5, F * 0.5, 0.7), (-0.5, F * 0.5, 0), (0, 0, 1), black, scale=0.85, curl=1.0)
    b.cylinder((-0.035, 0.11 * F, 0.72), (0.0, 0.128 * F, 0.8), 0.009, 0.008, amber, seg=8)  # whistle from the paw to the muzzle

    # Tail: long, bushy, white tip, sweeping behind and to one side.
    tail = [(0.0, 0.07, 0.47), (0.06, 0.15, 0.41), (0.14, 0.21, 0.34), (0.22, 0.23, 0.27), (0.29, 0.2, 0.23), (0.33, 0.15, 0.22)]
    radii = [0.03, 0.055, 0.072, 0.07, 0.055, 0.034]
    with swaying(b, 0.0, 0.42, origin=tail[0], power=1.3):
        limb(b, tail[:5], radii[:5], fur, seg=18)
        limb(b, tail[4:], radii[4:], cream, seg=18)
        for i in range(1, 5):  # fur tufts along the brush
            tx, ty, tz = tail[i]
            ell(b, (tx, ty + 0.01, tz + radii[i] * 0.6), (radii[i] * 0.5, radii[i] * 0.4, radii[i] * 0.35), fur_light, seg=10, rings=6, amp=0.2, seed=50 + i)
        ell(b, (0.345, 0.13, 0.22), (0.028, 0.026, 0.026), cream, seg=10, rings=6, amp=0.2, seed=49)

    # Head: skull, long muzzle, cheeks, eyes, ears.
    limb(b, [(0, 0.015, 0.75), (0, 0.0, 0.8)], [0.045, 0.042], fur, seg=12)
    ell(b, (0, 0.0, 0.85), (0.07, 0.07, 0.062), fur, seg=22, rings=14)
    chain(b, [(0, 0.04 * F, 0.83), (0, 0.128 * F, 0.822)], 0.036, 0.014, fur, seg=18)  # tapering muzzle
    chain(b, [(0, 0.05 * F, 0.806), (0, 0.124 * F, 0.806)], 0.028, 0.011, cream, seg=14)  # lighter underside
    ell(b, (0, 0.06 * F, 0.846), (0.024, 0.03, 0.016), fur_light, rot=(-0.2, 0, 0), seg=12, rings=6)  # stop between the eyes
    ell(b, (0, 0.134 * F, 0.823), (0.017, 0.015, 0.014), black, seg=10, rings=6)  # nose
    chain(b, [(0.0, 0.13 * F, 0.8), (0.022, 0.09 * F, 0.802), (0.04, 0.05 * F, 0.81)], 0.003, 0.003, black, seg=5)
    chain(b, [(0.0, 0.13 * F, 0.8), (-0.022, 0.09 * F, 0.802), (-0.04, 0.05 * F, 0.81)], 0.003, 0.003, black, seg=5)
    for side in (-1, 1):
        ell(b, (0.055 * side, 0.02 * F, 0.818), (0.026, 0.026, 0.022), cream, seg=12, rings=8, amp=0.12, seed=60 + side)  # cheek ruff
        ell(b, (0.07 * side, 0.005 * F, 0.81), (0.016, 0.014, 0.02), cream, rot=(0, 0.6 * side, 0), seg=8, rings=5, amp=0.15, seed=62 + side)
        ex = 0.03 * side
        ell(b, (ex, 0.058 * F, 0.86), (0.023, 0.013, 0.018), eye, rot=(0, 0, -0.3 * side), seg=14, rings=8)
        ell(b, (ex, 0.067 * F, 0.86), (0.008, 0.006, 0.014), lin("#120c08"), seg=10, rings=6)
        ell(b, (ex - 0.006 * side, 0.072 * F, 0.866), (0.005, 0.003, 0.005), lin("#fbfaf6"), seg=6, rings=4)
        ell(b, (ex, 0.06 * F, 0.871), (0.022, 0.008, 0.006), black, rot=(0, 0, -0.3 * side), seg=10, rings=4)  # dark lid line
        chain(b, [(ex + 0.012 * side, 0.058 * F, 0.852), (ex + 0.008 * side, 0.08 * F, 0.83)], 0.003, 0.002, black, seg=5)  # tear mark
        base = Vector((0.04 * side, 0.005, 0.895))
        tip = Vector((0.075 * side, 0.02, 1.0))
        vloft(b, [(0.89, 0.034, 0.016, base.x, base.y), (0.94, 0.028, 0.013, base.x * 1.3, 0.01), (0.985, 0.012, 0.007, tip.x * 0.96, 0.018), (1.0, 0.0, 0.0, tip.x, 0.02)], lambda p, n: black if p.z > 0.955 else fur, seg=14)
        ell(b, (base.x * 1.2, 0.006 * F, 0.935), (0.016, 0.005, 0.034), cream, rot=(0, 0.35 * side, 0), seg=10, rings=6, amp=0.1, seed=70 + side)  # inner ear fur

    apply_sway(b)
    collectible(b, neck=0.78)
    return b.finish("echo_fox", BUDGET, ao_strength=0.25)


def hollow_regent() -> bpy.types.Object:
    """The Hollow Regent: an original masked sovereign who rules a silent kingdom and steals its music as green fire.

    Collectible proportions after `collectible`. Own design, no third-party character: a plum-black hood and floor-length
    robe with verdigris hems, blackened plate with gold filigree, spiked tri-plate pauldrons, a broken gold clef on the
    chest, and a pale porcelain mask (no mouth, no rivets) with a single crescent eye-band glowing green, a crown of five
    thin spires and a gold-mended crack down its left side. Left palm raised with a green orb in two orbit rings; right
    hand on a tall staff crowned by a hooked headpiece holding a green crystal.
    """
    b = Builder()
    robe = lin("#221626")
    robe_dark = lin("#160e19")
    verdigris = lin("#3f9c86")
    plate_c = lin("#3a3d46")
    plate_light = lin("#5a5f6b")
    gold = lin("#d4ad52")
    porcelain = lin("#dcd5c6")
    porcelain_dark = lin("#a9a195")
    green = lin("#7dff6a")
    staff_wood = lin("#2c1f1a")
    F = FRONT

    # Robe to the floor, verdigris hem, front slit with an underrobe.
    with swaying(b, 0.5, 0.5, power=1.6):
        vloft(b, [(0.0, 0.2, 0.17, 0, 0.01), (0.05, 0.19, 0.16, 0, 0.008), (0.2, 0.16, 0.13, 0, 0.004), (0.35, 0.13, 0.1, 0, 0), (0.48, 0.11, 0.08, 0, 0), (0.56, 0.105, 0.074, 0, 0)], robe, seg=32, amp=0.006, seed=2)
        vloft(b, [(0.0, 0.205, 0.175, 0, 0.01), (0.022, 0.203, 0.173, 0, 0.01)], verdigris, seg=32)
        vloft(b, [(0.005, 0.05, 0.012, 0, 0.165 * F), (0.25, 0.04, 0.012, 0, 0.13 * F), (0.48, 0.03, 0.012, 0, 0.085 * F)], plate_c, seg=12, power=3.0)
        for k in range(7):  # robe folds
            a = math.pi * (0.15 + 0.7 * k / 6)
            x, y = math.cos(a) * 0.17, math.sin(a) * 0.14
            chain(b, [(x * 0.62, y * 0.62, 0.45), (x * 0.85, y * 0.85, 0.2), (x * 1.08, y * 1.08, 0.02)], 0.012, 0.024, robe_dark, seg=8)

    # Belt, torso plate, gorget, emblem.
    vloft(b, [(0.53, 0.112, 0.08, 0, 0), (0.57, 0.114, 0.082, 0, 0)], gold, seg=26)
    vloft(b, [(0.56, 0.1, 0.075, 0, 0.003 * F), (0.65, 0.12, 0.088, 0, 0.005 * F), (0.73, 0.14, 0.095, 0, 0.005 * F), (0.79, 0.135, 0.088, 0, 0.002 * F), (0.815, 0.09, 0.065, 0, 0), (0.835, 0.045, 0.04, 0, 0.004)], plate_c, seg=26)
    for k in range(3):
        vloft(b, [(0.79 + 0.012 * k, 0.1 - 0.015 * k, 0.075 - 0.01 * k, 0, 0.004), (0.8 + 0.012 * k, 0.098 - 0.015 * k, 0.074 - 0.01 * k, 0, 0.004)], gold if k == 1 else plate_light, seg=22)  # gorget lames
    for side in (-1, 1):  # filigree arcs
        chain(b, [(0.03 * side, 0.086 * F, 0.6), (0.09 * side, 0.082 * F, 0.66), (0.1 * side, 0.084 * F, 0.74)], 0.005, 0.004, gold, seg=6)
    chain(b, [(0.0, 0.103 * F, 0.66), (0.0, 0.107 * F, 0.74), (0.02, 0.106 * F, 0.765), (0.03, 0.104 * F, 0.745), (0.012, 0.104 * F, 0.725)], 0.007, 0.005, gold, seg=8)  # clef stem and curl
    chain(b, [(0.0, 0.105 * F, 0.66), (-0.022, 0.104 * F, 0.675), (-0.015, 0.104 * F, 0.7)], 0.006, 0.004, gold, seg=8)
    b.box((0.012, 0.109 * F, 0.7), (0.02, 0.006, 0.004), robe_dark, bevel=0.001)  # the break in the clef

    # Pauldrons with spikes, arms.
    for side in (-1, 1):
        sh = Vector((0.15 * side, 0.0, 0.77))
        for k in range(3):
            plate(b, (sh.x + 0.014 * side, 0.0, sh.z + 0.004 - 0.024 * k), (0.07 - 0.006 * k, 0.066 - 0.004 * k, 0.026), plate_light if k == 0 else (verdigris if k == 2 else plate_c), rot=(0, 0.5 * side, 0), seg=18)
        for k in range(3):  # spikes along the pauldron's ridge, pointing out
            chain(b, [(sh.x + (0.012 + 0.02 * k) * side, (k - 1) * 0.03, sh.z + 0.012 - 0.006 * k), (sh.x + (0.075 + 0.02 * k) * side, (k - 1) * 0.04, sh.z + 0.026 - 0.006 * k)], 0.011, 0.0015, gold, seg=8)
    # Left arm raised, palm up with the orb.
    sh, el, wr = Vector((-0.15, 0.0, 0.76)), Vector((-0.22, 0.04 * F, 0.64)), Vector((-0.2, 0.15 * F, 0.66))
    limb(b, [sh, el, wr], [0.042, 0.034, 0.028], robe, seg=14)
    ell(b, el.lerp(wr, 0.6), (0.04, 0.04, 0.036), robe, seg=14, rings=8, amp=0.08, seed=13)  # sleeve bell
    limb(b, [el.lerp(wr, 0.3), wr], [0.03, 0.026], plate_c, seg=14)
    hand(b, wr, (0.2, F * 0.9, 0.1), (0, 0, -1), (1, 0, 0), plate_c, knuckle=gold, scale=1.1, curl=0.35)
    # Right arm on the staff.
    staff_x, staff_y = 0.22, 0.08 * F
    sh, el, wr = Vector((0.15, 0.0, 0.76)), Vector((0.21, 0.03 * F, 0.63)), Vector((staff_x - 0.01, staff_y, 0.6))
    limb(b, [sh, el, wr], [0.042, 0.034, 0.028], robe, seg=14)
    limb(b, [el.lerp(wr, 0.3), wr], [0.03, 0.026], plate_c, seg=14)
    hand(b, wr, (1, 0, 0), (0, F * 1.0, 0), (0, 0, 1), plate_c, knuckle=gold, scale=1.1, curl=1.1)
    # Neck, hood, mask with the crescent eye-band, spire crown, mended crack.
    limb(b, [(0, 0.004, 0.82), (0, 0.006, 0.86)], [0.036, 0.034], robe_dark, seg=12)
    vloft(b, [(0.75, 0.16, 0.11, 0, 0.012), (0.79, 0.18, 0.12, 0, 0.014), (0.83, 0.12, 0.1, 0, 0.016), (0.85, 0.07, 0.068, 0, 0.014)], robe, seg=26, amp=0.006, seed=9)  # mantle
    ell(b, (0, 0.008, 0.905), (0.058, 0.064, 0.072), robe_dark, seg=20, rings=14)
    ell(b, (0, 0.036 * F, 0.9), (0.054, 0.042, 0.068), porcelain, seg=24, rings=16)
    ell(b, (0, 0.074 * F, 0.912), (0.046, 0.008, 0.012), robe_dark, seg=18, rings=6)  # eye-band groove
    for k in range(9):  # crescent eye-band, rising toward the temples
        t = (k - 4) / 4
        ell(b, (t * 0.04, (0.078 - 0.012 * t * t) * F, 0.912 + 0.008 * t * t), (0.007, 0.005, 0.005 + 0.002 * (1 - abs(t))), green, seg=8, rings=5)
    ell(b, (0, 0.04 * F, 0.872), (0.044, 0.04, 0.036), porcelain, seg=20, rings=10)  # jaw, narrower than the cheeks
    ell(b, (0, 0.072 * F, 0.858), (0.026, 0.014, 0.016), porcelain, seg=12, rings=6)  # chin
    ell(b, (0, 0.082 * F, 0.894), (0.008, 0.008, 0.024), porcelain, rot=(-0.12, 0, 0), seg=10, rings=6)  # nose bridge
    ell(b, (0, 0.088 * F, 0.872), (0.011, 0.01, 0.011), porcelain, seg=10, rings=6)  # nose tip
    for side in (-1, 1):
        ell(b, (0.034 * side, 0.066 * F, 0.886), (0.02, 0.012, 0.014), porcelain, rot=(0, 0, 0.35 * side), seg=12, rings=6)  # cheekbone
        chain(b, [(0.05 * side, 0.066 * F, 0.926), (0.03 * side, 0.078 * F, 0.932), (0.008 * side, 0.082 * F, 0.926)], 0.006, 0.005, porcelain_dark, seg=6)  # brow arc
        chain(b, [(0.03 * side, 0.078 * F, 0.904), (0.034 * side, 0.082 * F, 0.886), (0.03 * side, 0.08 * F, 0.866)], 0.0022, 0.0014, green, seg=5)  # tear track of green fire
    chain(b, [(-0.018, 0.078 * F, 0.855), (0.0, 0.082 * F, 0.851), (0.018, 0.078 * F, 0.855)], 0.0025, 0.0025, porcelain_dark, seg=5)  # closed lips, a faint line
    chain(b, [(-0.026, 0.072 * F, 0.95), (-0.03, 0.08 * F, 0.92), (-0.022, 0.08 * F, 0.895), (-0.03, 0.074 * F, 0.87), (-0.024, 0.066 * F, 0.85)], 0.0022, 0.0018, gold, seg=5)  # mended crack
    for k in range(5):  # spire crown on the brow
        t = (k - 2) / 2
        h = 0.06 - 0.018 * abs(t)
        base = (t * 0.032, (0.05 - 0.01 * abs(t)) * F, 0.95)
        chain(b, [base, (base[0] * 1.15, base[1] * 0.9, 0.95 + h)], 0.007, 0.0012, gold if k != 2 else porcelain, seg=6)
    vloft(b, [(0.8, 0.12, 0.1, 0, 0.032), (0.84, 0.094, 0.09, 0, 0.026), (0.88, 0.092, 0.094, 0, 0.024), (0.93, 0.09, 0.092, 0, 0.028), (0.965, 0.074, 0.08, 0, 0.038), (0.99, 0.042, 0.048, 0, 0.066), (1.0, 0.0, 0.0, 0, 0.1)], robe, seg=28, amp=0.006, seed=7)
    for side in (-1, 1):
        ell(b, (0.066 * side, 0.03 * F, 0.86), (0.02, 0.034, 0.06), robe, rot=(0.2, 0, 0.15 * side), seg=14, rings=8, amp=0.05, seed=12 + side)
    b.torus((0, 0.058 * F, 0.9), 0.072, 0.007, verdigris, axis="Y", seg=28, ring=6)  # hood edge

    apply_sway(b)
    collectible(b, neck=0.835)
    # Built after the warp, in final coordinates, so they stay straight: the staff and the orb of green fire.
    k, wide = 0.58 / 0.835, 1.22

    def at(x, y, z):
        return Vector((x * wide, y * wide, z * k))

    sx, sy = staff_x * wide, staff_y * wide
    b.cylinder((sx, sy, 0.0), (sx, sy, 1.0), 0.013, 0.013, staff_wood, seg=12)
    for z in (0.2, 0.42, 0.62, 0.86):
        b.torus((sx, sy, z), 0.016, 0.005, gold, axis="Z", seg=14, ring=4)
    chain(b, [(sx, sy, 0.99), (sx + 0.05, sy, 1.06), (sx + 0.03, sy, 1.12), (sx - 0.02, sy, 1.1)], 0.015, 0.007, gold, seg=10)  # hooked headpiece
    ell(b, (sx + 0.014, sy, 1.05), (0.022, 0.022, 0.036), green, rot=(0, 0.3, 0), seg=6, rings=4)  # crystal
    orb = at(-0.19, 0.2 * F, 0.72)
    ell(b, orb, (0.045, 0.045, 0.045), green, seg=18, rings=12)
    ell(b, orb, (0.056, 0.056, 0.056), lin("#3fd94e"), seg=14, rings=8, amp=0.22, seed=17)  # flame skin
    b.torus(tuple(orb), 0.075, 0.004, green, axis="Z", seg=30, ring=4)
    b.torus(tuple(orb), 0.067, 0.0035, green, axis="X", seg=28, ring=4)
    for i in range(5):  # rising sparks
        ell(b, (orb.x + 0.03 * math.cos(i * 1.3), orb.y + 0.02 * math.sin(i * 2.1), orb.z + 0.06 + 0.022 * i), (0.007, 0.007, 0.011), green, seg=6, rings=4)
    return b.finish("hollow_regent", BUDGET, ao_strength=0.3)


FIGURINES = {"iron_warden": iron_warden, "lyra_strand": lyra_strand, "bassbreaker": bassbreaker, "echo_fox": echo_fox, "hollow_regent": hollow_regent}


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
