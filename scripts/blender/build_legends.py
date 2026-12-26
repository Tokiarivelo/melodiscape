"""Buildings out of tales, at a believable size (bpy 5): haunted manor, castle, wizard's tower, mushroom house, Statue of Liberty.

    ~/.venvs/bpy/bin/python scripts/blender/build_legends.py --out <scratch> [--only castle,...]

Metres, Z up, the front looks at -Y. Subjects: a Second Empire house left alone for sixty years; a white limestone castle of the Loire
on its rock; a crooked stone tower with a room on struts; a fly agaric someone moved into; the statue of Bartholdi on Hunt's pedestal.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_hamlet import gabled_dormer, lancet  # noqa: E402, F401
from build_street import flower, shade, slat, stone, upright, words  # noqa: E402
from hamlet_kit import IRON, OAK, PLASTER, SHAKE, SLATE, noise  # noqa: E402
from legend_kit import Legend, off_plumb  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from real_kit import srgb  # noqa: E402
from sculpt_kit import chain, cone, ease, ell, slab_box, smax, smin  # noqa: E402

TAU = math.tau


# -- the manor -----------------------------------------------------------------------------------------------------------
def haunted_manor():
    """16.5 x 13 m, the tower's spike at 20 m: ash-grey weatherboards with the paint gone, a slate mansard with dormers under iron
    lace, a square tower with a steep bell roof, a veranda of turned posts missing some, shutters hanging, windows boarded up."""
    k = Legend(66)
    BD, TR, ROOF = "#65635f", "#a9a294", ("#3a3d47", "#33363f", "#454852", "#2e3139", "#4d4c55", "#40434f")
    X0, X1, Y0, Y1, B, E = -7.6, 5.0, -4.4, 4.8, 0.95, 7.7

    def hood(a, b, d):  # the heavy head of a window
        k.block(a - 0.24, b + 0.24, -0.16, 0, d + 0.10, d + 0.26, TR, "wood")
        k.block(a - 0.32, b + 0.32, -0.24, 0, d + 0.26, d + 0.34, TR, "wood")
        m = (a + b) / 2
        k.quads([[(a - 0.32, -0.20, d + 0.34), (b + 0.32, -0.20, d + 0.34), (m, -0.20, d + 0.66), (m, -0.20, d + 0.66)], [(a - 0.32, 0, d + 0.34), (a - 0.32, -0.2, d + 0.34), (m, -0.2, d + 0.66), (m, 0, d + 0.66)], [(m, 0, d + 0.66), (m, -0.2, d + 0.66), (b + 0.32, -0.2, d + 0.34), (b + 0.32, 0, d + 0.34)]], TR, "wood")
        for x in (a - 0.15, b + 0.15):
            k.box((x, -0.10, d - 0.02), (0.13, 0.20, 0.32), TR, "wood", 0.03)

    def window(q, i, floor):
        a, b, c, d = q
        k.casement(q, 0.09, TR, (1, 2), 2, floor=floor, high=3.1, sill=TR)
        for x in (a - 0.09, b + 0.09):
            k.block(x - 0.09, x + 0.09, -0.05, 0, c - 0.05, d + 0.10, TR, "wood")
        hood(a, b, d)
        way = i % 5
        for s, x in ((-1, a - 0.20), (1, b + 0.20)):  # louvred shutters, some askew, some gone
            if (way == 2 and s < 0) or (way == 4):
                continue
            lean = 0.0 if way != 1 or s < 0 else 9.0
            keep = k.at.copy()
            k.at = keep @ Matrix.Translation((x, -0.06, d)) @ Matrix.Rotation(math.radians(lean * s), 4, "Y")
            w = 0.50
            cx, h = s * w / 2, d - c
            for e in (0.035, w - 0.035):
                k.box((s * e, 0, -h / 2), (0.07, 0.045, h), "#2e2a33", "wood", 0.006)
            for z in (-0.05, -h / 2, -h + 0.05):
                k.box((cx, 0, z), (w, 0.045, 0.10), "#2e2a33", "wood", 0.006)
            for z in np.arange(-h + 0.14, -0.12, 0.075):
                if k.rnd.random() < 0.90:
                    k.box((cx, 0, z), (w - 0.13, 0.012, 0.075), shade("#2e2a33", k.rnd.uniform(0.8, 1.3)), "wood", 0.002, ("X", 32))
            k.at = keep
        if way == 3:
            for z in (c + 0.35, c + 0.95, c + 1.5):
                off_plumb(k, (a - 0.12, -0.09, z), (b + 0.12, -0.09, z + k.rnd.normal(0, 0.10)), 0.18, 0.03, (0, -1, 0), "#7a6a55")

    count = [0]

    def face(L, s):
        n = {"f": 4, "b": 5, "l": 4, "r": 4}[s]
        xs = [L * (i + 0.5) / n for i in range(n)]
        lo = [(x - 0.52, x + 0.52, 1.75, 3.85) for x in xs]
        up = [(x - 0.50, x + 0.50, 5.05, 6.95) for x in xs]
        if s == "f":
            lo[2] = (xs[2] - 0.62, xs[2] + 0.62, B, 3.70)
        k.wall(L, B, E, lo + up, shade(BD, 0.6), "wood", 0.18, (TR, "wood"))
        k.clapboards(L, B, E - 0.6, lo + up, BD)
        for i, q in enumerate(lo + up):
            if s == "f" and i == 2:
                k.planks(*q[:2], q[2] + 0.05, q[3], "#3a2530", y=0.10, light=False)
                hood(q[0], q[1], q[3])
                k.block(q[0] - 0.18, q[0], -0.05, 0, B, q[3] + 0.1, TR, "wood")
                k.block(q[1], q[1] + 0.18, -0.05, 0, B, q[3] + 0.1, TR, "wood")
                continue
            count[0] += 1
            window(q, count[0] * 2 + (s == "r"), B if i < n else 4.35)
        for x in (0.0, L - 0.22):
            k.block(x, x + 0.22, -0.045, 0, B, E, TR, "wood")
        k.block(0, L, -0.07, 0, 4.18, 4.42, TR, "wood")
        k.block(-0.10, L + 0.10, -0.10, 0, 0, B, "#6e6a64", "rubble", "Y")
        k.block(-0.12, L + 0.12, -0.13, 0, B - 0.10, B + 0.04, TR, "wood", "Y")
        # the great cornice and its brackets in pairs
        k.block(-0.08, L + 0.08, -0.08, 0, E - 0.60, E - 0.10, TR, "wood", "Y")
        k.block(-0.75, L + 0.75, -0.75, 0, E - 0.10, E + 0.06, TR, "wood", "Y")
        k.block(-0.85, L + 0.85, -0.85, 0, E + 0.06, E + 0.16, shade(TR, 0.9), "wood", "Y")
        m = max(2, round(L / 1.55))
        for i in range(m + 1):
            for e in (-0.13, 0.13):
                x = min(max(L * i / m + e, 0.1), L - 0.1)
                k.box((x, -0.30, E - 0.24), (0.11, 0.56, 0.26), TR, "wood", 0.03)
                k.box((x, -0.14, E - 0.48), (0.11, 0.24, 0.26), TR, "wood", 0.03)
    k.around(X0, X1, Y0, Y1, face)
    levels = [(-0.80, E + 0.16), (-0.10, E + 0.75), (0.75, E + 3.0), (1.05, E + 3.5)]
    k.hip_roof(X0, X1, Y0, Y1, levels, ROOF, 0.19, 0.22, 0.014, 0.03, "#4a4d55")
    T = E + 3.5
    k.block(X0 + 0.85, X1 - 0.85, Y0 + 0.85, Y1 - 0.85, T - 0.04, T + 0.18, TR, "wood")
    k.cresting(X0 + 0.95, X1 - 0.95, Y0 + 0.95, Y1 - 0.95, T + 0.18, 0.75, miss=0.12)
    for x in (-5.4, -2.6, 0.4):
        gabled_dormer(k, x, Y0 - 0.05, E + 0.75, 1.45, 1.55, 2.2, TR, ROOF, BD, TR, "#4a4d55", (1, 2), TR)
    k.on(X0, 0.2, -90, lambda: [gabled_dormer(k, x, -0.05, E + 0.75, 1.45, 1.55, 2.2, TR, ROOF, BD, TR, "#4a4d55", (1, 2), TR) for x in (-2.0, 2.0)])
    k.on(X1, 0.2, 90, lambda: [gabled_dormer(k, x, -0.05, E + 0.75, 1.45, 1.55, 2.2, TR, ROOF, BD, TR, "#4a4d55", (1, 2), TR) for x in (1.6,)])
    k.stack(-5.0, 2.2, T - 0.5, T + 3.0, 1.15, 0.75, "#4f423c", pots=2, clay="#6b4a3c")
    k.stack(2.2, 2.6, T - 0.5, T + 2.6, 1.15, 0.75, "#4f423c", pots=1, clay="#6b4a3c")
    # the tower
    tx0, tx1, ty0, ty1, H = 3.9, 7.7, -6.4, -2.6, 13.2

    def tower(L, s):
        c = L / 2
        w = [(c - 0.52, c + 0.52, 1.75, 3.85), (c - 0.50, c + 0.50, 5.05, 6.95), (c - 0.95, c - 0.15, 9.4, 11.3), (c + 0.15, c + 0.95, 9.4, 11.3)] if s != "b" else [(c - 0.95, c - 0.15, 9.6, 11.3), (c + 0.15, c + 0.95, 9.6, 11.3)]
        k.wall(L, B, H, w, shade(BD, 0.6), "wood", 0.18, (TR, "wood"))
        k.clapboards(L, B, H - 0.6, w, BD)
        for i, q in enumerate(w):
            if q[3] - q[2] < 2 and i > 1 or s == "b":
                k.casement(q, 0.09, TR, (1, 2), 1, floor=8.6, high=3.0, sill=TR)
                hood(*q[:2], q[3]) if False else k.block(q[0] - 0.1, q[1] + 0.1, -0.12, 0, q[3] + 0.05, q[3] + 0.2, TR, "wood")
            else:
                window(q, i + (3 if s == "f" else 0), B if i == 0 else 4.35)
        for x in (0.0, L - 0.24):
            k.block(x, x + 0.24, -0.045, 0, B, H, TR, "wood")
        for z in (4.18, 8.05):
            k.block(-0.05, L + 0.05, -0.12, 0, z, z + 0.26, TR, "wood", "Y")
        k.block(-0.10, L + 0.10, -0.10, 0, 0, B, "#6e6a64", "rubble", "Y")
        k.block(-0.70, L + 0.70, -0.70, 0, H - 0.10, H + 0.08, TR, "wood", "Y")
        for x in np.linspace(0.12, L - 0.12, 6):
            k.box((x, -0.28, H - 0.24), (0.12, 0.52, 0.28), TR, "wood", 0.03)
            k.box((x, -0.13, H - 0.50), (0.12, 0.22, 0.28), TR, "wood", 0.03)
    k.around(tx0, tx1, ty0, ty1, tower)
    k.hip_roof(tx0, tx1, ty0, ty1, [(-0.72, H + 0.08), (0.05, H + 0.65), (0.62, H + 2.4), (1.15, H + 4.2), (1.62, H + 5.2)], ROOF, 0.19, 0.20, 0.014, 0.03, "#4a4d55")
    k.cresting(tx0 + 1.55, tx1 - 1.55, ty0 + 1.55, ty1 - 1.55, H + 5.2, 0.5)
    cx, cy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    k.finial(cx, cy, H + 5.4, 0.9, "#23262a")
    k.box((cx, cy, H + 6.9), (1.0, 0.03, 0.04), "#23262a", "cast", 0.004, ("Z", 25))
    for i, (sd) in enumerate((("f", -90), ("r", 0))):  # a round light in the tower's roof
        dx, dy = ((0, -1), (1, 0))[i]
        k.lathe([(0.0, 0.52), (0.22, 0.52), (0.24, 0.36), (0.0, 0.34)] if i else [(0.0, 0.52), (-0.22, 0.52), (-0.24, 0.36), (0.0, 0.34)], (cx + dx * 1.35, cy + dy * 1.35, H + 1.75), TR, "wood", "X" if i else "Y", 24)
        k.lathe([(0.12, 0.36), (0.12, 0.0)] if i else [(-0.12, 0.36), (-0.12, 0.0)], (cx + dx * 1.35, cy + dy * 1.35, H + 1.75), "#1a1c20", "glass", "X" if i else "Y", 20)
    # the veranda
    vx0, vx1, vy = X0 - 0.2, 3.55, Y0 - 2.7
    deck = B - 0.08
    for x in np.arange(vx0, vx1, 0.155):
        if k.rnd.random() < 0.95:
            slat(k, (x, vy, deck + k.rnd.normal(0, 0.006)), (x, Y0, deck + k.rnd.normal(0, 0.006)), 0.148, 0.04, (0, 0, 1), shade("#6b6156", k.rnd.uniform(0.72, 1.18)), "wood")
    k.block(vx0, vx1, vy + 0.05, vy + 0.10, 0.05, deck - 0.04, "#3b3733", "wood")
    for x in np.arange(vx0 + 0.1, vx1, 0.19):  # lattice under the deck
        slat(k, (x, vy + 0.03, 0.05), (min(x + 0.75, vx1), vy + 0.03, 0.80), 0.045, 0.012, (0, -1, 0), TR, "wood")
    zc = 3.95
    sag = lambda x: -0.10 * math.sin(math.pi * (x - vx0) / (vx1 - vx0)) ** 2
    door = X0 + (X1 - X0) * 2.5 / 4
    posts = [vx0 + 0.12, -5.6, -3.4, door - 1.0, door + 1.0, vx1 - 0.12]
    for x in posts:
        s = sag(x)
        k.box((x, vy + 0.12, deck + 0.42), (0.20, 0.20, 0.84), TR, "wood", 0.012)
        k.lathe([(deck + 0.84, 0.085), (deck + 0.90, 0.10), (deck + 0.96, 0.06), (deck + 1.3, 0.092), (deck + 1.7, 0.07), (deck + 2.25, 0.055), (deck + 2.32, 0.09), (deck + 2.38, 0.06)], (x, vy + 0.12, 0), TR, "wood", "Z", 14)
        k.box((x, vy + 0.12, (deck + 2.38 + zc + s) / 2), (0.16, 0.16, zc + s - deck - 2.38), TR, "wood", 0.012)
        for e in (-1, 1):  # pierced brackets
            t = np.linspace(0, math.pi / 2, 10)
            if vx0 < x + e * 0.5 < vx1 and k.rnd.random() < 0.85:
                k.tube(np.column_stack([x + e * (0.08 + 0.52 * (1 - np.cos(t))), np.full(10, vy + 0.12), zc + s - 0.12 - 0.52 * (1 - np.sin(t))]), 0.028, TR, "wood", 6)
                k.tube([(x + e * (0.24 + 0.09 * math.cos(q)), vy + 0.12, zc + s - 0.26 + 0.09 * math.sin(q)) for q in np.linspace(0, TAU, 12)], 0.016, TR, "wood", 5, False)
    for a, b in zip(posts[:-1], posts[1:]):
        slat(k, (a, vy + 0.12, zc + sag(a) - 0.02), (b, vy + 0.12, zc + sag(b) - 0.02), 0.22, 0.20, (0, -1, 0), TR, "wood")
        if abs((a + b) / 2 - door) < 0.5:
            continue
        gone = a == posts[1]
        for z in (deck + 0.14, deck + 0.80):
            if not gone or z < 1:
                slat(k, (a + 0.1, vy + 0.12, z), (b - 0.1, vy + 0.12, z), 0.09, 0.07, (0, -1, 0), TR, "wood")
        for x in np.arange(a + 0.22, b - 0.15, 0.16):
            if k.rnd.random() < (0.45 if gone else 0.88):
                k.lathe([(deck + 0.16, 0.024), (deck + 0.30, 0.036), (deck + 0.5, 0.020), (deck + 0.62, 0.032), (deck + 0.78, 0.022)], (x, vy + 0.12, 0), TR, "wood", "Z", 7)
    up = np.array([0, 3.15, 0.85]) / math.hypot(3.15, 0.85)
    k.tiles((vx0 - 0.3, vy - 0.32, zc + 0.12), (1, 0, 0), up, vx1 - vx0 + 0.45, math.hypot(3.15, 0.85), ROOF, 0.19, 0.22, 0.014, 0.05, -0.0)
    k.deck([(vx0 - 0.3, vy - 0.32, zc + 0.10), (vx1 + 0.15, vy - 0.32, zc + 0.10), (vx1 + 0.15, Y0, zc + 0.95), (vx0 - 0.3, Y0, zc + 0.95)], ROOF)
    k.block(vx0 - 0.32, vx1 + 0.17, vy - 0.40, vy - 0.30, zc + 0.0, zc + 0.14, TR, "wood")
    for s, x in ((-1, vx0 - 0.28), (1, vx1 + 0.13)):
        q = [(x, vy - 0.3, zc + 0.05), (x, Y0, zc + 0.05), (x, Y0, zc + 0.92), (x, vy - 0.3, zc + 0.10)]
        k.quads([q if s > 0 else q[::-1]], BD, "board")
    for i in range(5):  # steps, one of them gone through
        z = deck - 0.17 * (i + 1)
        for j in range(2):
            if (i, j) != (2, 1):
                off_plumb(k, (door - 1.05, vy - 0.14 - 0.27 * i - 0.13 * j, z + 0.02), (door + 1.05, vy - 0.14 - 0.27 * i - 0.13 * j, z + 0.02), 0.125, 0.04, (0, 0, 1), "#6b6156", amount=0.008)
    for x in (door - 1.08, door + 1.08):
        slat(k, (x, vy, deck - 0.12), (x, vy - 1.45, 0.02), 0.26, 0.05, (1, 0, 0), TR, "wood")
    # dead creepers, tall dry grass, leaves gone to seed
    dead = ("#5b4c39", "#6d5a41", "#4a3f33")
    k.on(tx0, ty0, 0, lambda: k.climber([(0.2, 0), (0.35, 2.2), (0.15, 4.8), (0.8, 7.4), (0.5, 9.0)], 0.55, dead, n=46, y=-0.12))
    k.on(X0, Y1, -90, lambda: k.climber([(1.0, 0), (1.3, 2.5), (0.7, 4.9), (2.0, 6.8)], 0.6, dead, n=46, y=-0.10))
    for i in range(150):
        s = int(k.rnd.random() * 4)
        t = k.rnd.random()
        x, y = ((X0 + 12.6 * t, vy - 0.25 - k.rnd.random() * 0.5), (tx1 + 0.2 + k.rnd.random() * 0.4, ty0 + 11 * t), (X0 + 12.6 * t, Y1 + 0.2 + k.rnd.random() * 0.4), (X0 - 0.3 - k.rnd.random() * 0.4, Y0 + 9 * t))[s]
        if abs(x - door) < 1.2 and y < Y0:
            continue
        k.grass(x, y, 0, k.rnd.uniform(0.4, 0.95), ("#6d6844", "#7d754c", "#565636"), 4)
    for i in range(6):
        k.box((door + k.rnd.normal(0, 0.12), vy - 2.0 - i * 0.62, 0.02), (k.rnd.uniform(0.8, 1.1), 0.52, 0.07), shade("#77736b", k.rnd.uniform(0.8, 1.1)), "stone", 0.02, ("Z", k.rnd.normal(0, 7)))
    return k.done("haunted_manor", 1.5)


# -- the castle ----------------------------------------------------------------------------------------------------------
def castle():
    """64 m across its rock, the flag at 62 m: white limestone, blue slate, a curtain with four round towers, a gatehouse with two, a
    keep with steep roofs and stone dormers, the great tower with its gallery."""
    k = Legend(7)
    W, T = "#cdc3ad", "#ded6c3"
    BL = ("#46566b", "#3d4c60", "#526379", "#394557", "#5b6a7c", "#495a66")
    G = 6.0  # the court
    pts = [(-21, -15.5), (21, -15.5), (25, 6), (11, 22), (-12, 22), (-25, 6)]
    k.mound(33, G, lambda a: 28.3 + 0.7 * math.sin(a * 3 + 1), 1.7, 1.0, na=144, nr=40)
    C = 9.0
    for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):  # the curtain, seen from both sides
        d = np.subtract(b, a)
        L = float(np.hypot(*d))
        ang = math.degrees(math.atan2(d[1], d[0]))
        def run(x0, x1):
            k.on(*(np.array(a) + d / L * x0), ang, lambda: (k.wall(x1 - x0, G - 3.0, G + C, [], W, "stone", 0.3), k.block(-0.0, x1 - x0, -0.35, 0, G - 3, G + 0.6, shade(W, 0.93), "stone", "Y"), k.battlement(x1 - x0, G + C, W, T), k.block(0, x1 - x0, 0.15, 1.9, G + C - 0.35, G + C, "#8f8878", "stone"), k.quads([[(x1 - x0, 1.6, G), (0, 1.6, G), (0, 1.6, G + C - 0.3), (x1 - x0, 1.6, G + C - 0.3)]], W, "stone"), [k.block(x - 0.07, x + 0.07, -0.05, 0.05, G + 4.2, G + 5.7, "#15171a", "plain") for x in np.arange(3.5, x1 - x0 - 2, 4.4)]))
        if i == 0:
            run(0, L / 2 - 5.2)
            run(L / 2 + 5.2, L)
        else:
            run(0, L)
    for i, (x, y) in enumerate(pts):
        big = i in (0, 1)
        k.round_tower(x, y, 3.5 if big else 3.1, G - 3.2, G + (15.5 if big else 13.8), 10.5 if big else 9.0, W, T, BL, courses=(G + 5.2, G + 10.0), windows=[(q, G + 6.6, 0.85, 1.9) for q in (-120, -60, 60, 150)], slit=[(q, G + 3.0) for q in (-90, -20, 200)], flag="#2f5fae" if big else None)
    # gatehouse
    for s in (-1, 1):
        k.round_tower(s * 5.0, -17.0, 2.9, G - 3.0, G + 16.5, 9.5, W, T, BL, courses=(G + 5.5, G + 11.0), windows=[(-90, G + 7.0, 0.85, 1.9), (-90 + s * 60, G + 7.0, 0.85, 1.9)], slit=[(-90, G + 3.0)])
    a, b, sp = 2.4, 5.6, G + 3.2
    def gate():
        top = k.arch(a, b, sp, W, "stone", T, 1.6, wide=0.45, n=18, out=0.12)
        k.wall(8, G - 3.0, G + 13.0, [(a, b, G, top)], W, "stone", 1.6)
        k.battlement(8, G + 13.0, W, T)
        for x in (3.0, 5.0):
            k.light(x, G + 7.6, 0.9, 2.1, T)
        for x in np.linspace(a + 0.2, b - 0.2, 8):  # the portcullis, half up
            k.box((x, 0.55, G + 3.4), (0.10, 0.10, 3.4), "#26282a", "cast", 0.01)
            k.lathe([(G + 1.45, 0.0), (G + 1.72, 0.07)], (x, 0.55, 0), "#26282a", "cast", "Z", 6)
        for z in np.arange(G + 2.1, G + 5.0, 0.55):
            k.box(((a + b) / 2, 0.55, z), (b - a, 0.09, 0.09), "#26282a", "cast", 0.01)
        k.planks(a, (a + b) / 2, G, G + 4.8, "#4d3a2a", y=1.45, light=False)
        k.planks((a + b) / 2, b, G, G + 4.8, "#4d3a2a", y=1.45, light=False)
        # the arms over the gate
        t = np.linspace(-math.pi / 2, 0, 9)
        half = np.column_stack([0.75 * np.cos(t) ** 0.8, 1.15 * np.sin(t)])
        sh = np.vstack([half, [(0.75, 0.55), (-0.75, 0.55)], (half * (-1, 1))[::-1][:-1]])
        k.plate(sh * 1.18, 0.20, T, "stone", upright((4, -0.05, G + 6.55)))
        k.plate(sh, 0.10, "#2f5fae", "paint", upright((4, -0.17, G + 6.55)))
        k.star(upright((4, -0.24, G + 6.55)), 0.45, "#d9b84e", 0.04)
    k.on(-4, -18.2, 0, gate)
    k.block(-4, 4, -16.6, -13.5, G + 12.2, G + 13.0, "#8f8878", "stone")
    k.on(4, -13.5, 180, lambda: k.wall(8, G, G + 13.0, [(2.4, 5.6, G, G + 4.6)], W, "stone", 0.5))
    # the ramp up to the gate, cobbled
    way = lambda y: G * min(1, max(0, (y + 40.5) / 12.5)) + 0.05  # level to the edge of the rock, then down
    for j in range(49):
        y = -19.0 - 0.44 * j
        slope = math.degrees(math.atan2(G, 12.5)) if -40.5 < y < -28.0 else 0
        for i in range(7):
            k.box((-2.2 + 0.71 * i + 0.35 * (j % 2) - 0.12 + k.rnd.normal(0, 0.02), y, way(y) - 0.08 + k.rnd.normal(0, 0.015)), (0.68, 0.47, 0.22), shade("#8d8677", k.rnd.uniform(0.8, 1.14)), "stone", 0.05, ("X", slope))
    for s in (-1, 1):  # the causeway's walls
        top = [(-26.5, G + 0.95), (-28.0, G + 0.95), (-40.0, 0.95)]
        o, i = s * 2.85, s * 2.45
        for (ya, za), (yb, zb) in zip(top[:-1], top[1:]):
            q = [(o, ya, -0.3), (o, yb, -0.3), (o, yb, zb), (o, ya, za)]
            p = [(i, y, z) for _, y, z in q]
            k.quads([q[::-1] if s > 0 else q, p if s > 0 else p[::-1]], W, "stone")
            c = [(s * 2.95, ya, za), (s * 2.95, yb, zb), (s * 2.35, yb, zb), (s * 2.35, ya, za)]
            up = [(x, y, z + 0.14) for x, y, z in c]
            k.quads([up[::-1] if s > 0 else up, [c[0], c[1], up[1], up[0]][:: -1 if s > 0 else 1], [c[2], c[3], up[3], up[2]][:: -1 if s > 0 else 1]], T, "stone")
        k.box((s * 2.65, -40.2, 0.75), (0.85, 0.85, 1.7), T, "stone", 0.04)
        k.dome((s * 2.65, -40.2, 1.60), (0.36, 0.36, 0.42), T, "stone", 18, 7)
    # the keep
    x0, x1, y0, y1, E = -10.0, 9.0, 0.5, 13.0, G + 20.5

    def hall(L, s):
        n = max(2, round(L / 3.9))
        k.wall(L, G, E, [], W, "stone")
        for i in range(n):
            x = L * (i + 0.5) / n
            for z, h in ((G + 5.0, 2.4), (G + 10.0, 3.0), (G + 15.4, 2.4)):
                k.light(x, z, 1.15, h, T)
        k.quoins(L, G, E, T, 0.6, 0.05)
        for z in (G + 4.0, G + 9.0, G + 14.4):
            k.block(-0.12, L + 0.12, -0.12, 0, z, z + 0.28, T, "stone", "Y")
        for i in range(round(L / 0.75)):
            k.box((L * (i + 0.5) / round(L / 0.75), -0.18, E - 0.35), (0.30, 0.36, 0.5), T, "stone", 0.05)
        k.block(-0.45, L + 0.45, -0.45, 0, E - 0.10, E + 0.25, T, "stone", "Y")
    k.around(x0, x1, y0, y1, hall)
    k.on(-0.5 - 2.0, y0, 0, lambda: (k.block(-0.4, 4.4, -0.35, 0, G, G + 4.3, T, "stone"), k.planks(0.6, 2.0, G + 0.3, G + 3.4, "#4d3a2a", y=-0.38, light=False), k.planks(2.0, 3.4, G + 0.3, G + 3.4, "#4d3a2a", y=-0.38, light=False), [k.block(0.0 - i * 0.3, 4.0 + i * 0.3, -1.0 - i * 0.35, -0.3, G, G + 0.36 - i * 0.12, T, "stone") for i in range(3)]))
    k.hip_roof(x0, x1, y0, y1, [(-0.45, E + 0.25), (0.35, E + 1.4), (6.24, E + 12.2)], BL, 0.58, 0.55, 0.036, 0.04, "#5d6875", flat=False)
    for x in (x0 + 6.24, x1 - 6.24):
        k.finial(x, (y0 + y1) / 2, E + 12.3, 1.0)

    def dormer(x):  # a stone lucarne: window, pilasters, a gable with its ball
        z = E + 0.25
        k.wall(2.6, z, z + 3.0, [], T, "stone", 0.2, x0=x - 1.3)
        k.light(x, z + 0.55, 1.0, 2.1, T)
        for s in (-1, 1):
            k.box((x + s * 1.15, -0.10, z + 1.6), (0.28, 0.24, 3.2), T, "stone", 0.03)
            k.lathe([(0, 0.12), (0.2, 0.17), (0.9, 0.05), (1.3, 0.0)], (x + s * 1.15, -0.05, z + 3.2), T, "stone", "Z", 10)
        k.block(x - 1.4, x + 1.4, -0.16, 0.1, z + 3.0, z + 3.2, T, "stone")
        k.gable(2.6, z + 3.2, z + 5.4, (), T, "stone") if False else k.quads([[(x - 1.3, -0.02, z + 3.2), (x + 1.3, -0.02, z + 3.2), (x, -0.02, z + 5.5), (x, -0.02, z + 5.5)]], T, "stone")
        k.lathe([(0, 0.10), (0.15, 0.2), (0.35, 0.2), (0.5, 0.06), (1.2, 0.0)], (x, 0, z + 5.4), T, "stone", "Z", 12)
        L = math.hypot(1.45, 2.55)
        for s in (-1, 1):
            u = np.array([-s * 1.45, 0, 2.55]) / L
            ex = x + s * 1.45
            k.tiles((ex, 0.0 if s > 0 else 4.0, z + 3.0), (0, s, 0), u, 4.0, L, BL, 0.50, 0.48, 0.032)
            q = [(ex, 0, z + 2.98), (ex, 4.0, z + 2.98), (x, 4.0, z + 5.52), (x, 0, z + 5.52)]
            k.deck(q if s > 0 else q[::-1], BL)
            q = [(x + s * 1.3, 0, z), (x + s * 1.3, 4, z), (x + s * 1.3, 4, z + 3.0), (x + s * 1.3, 0, z + 3.0)]
            k.quads([q if s > 0 else q[::-1]], T, "stone")
    k.on(x0, y0, 0, lambda: [dormer(x) for x in (3.6, 9.5, 15.4)])
    k.on(x1, y1, 180, lambda: [dormer(x) for x in (3.6, 9.5, 15.4)])
    for x, y in ((x0, y0), (x1, y0), (x0, y1)):  # turrets hung on the corners
        k.round_tower(x, y, 1.55, E - 5.0, E + 3.0, 7.5, W, T, BL, gallery=0, corbel=2.6, windows=[(math.degrees(math.atan2(y - 6.7, x + 0.5)) + q, E - 2.6, 0.6, 1.5) for q in (-35, 35)], gauge=0.52, w=0.52)
    k.round_tower(x1 + 1.5, y1 - 1.0, 4.4, G, G + 36, 17.5, W, T, BL, gallery=0.85, courses=(G + 9, G + 20.5, G + 28), windows=[(q, z, 1.05, 2.4) for z in (G + 12, G + 22.5, G + 29.5) for q in (-90, -20, 60, 150)], flag="#2f5fae")
    k.round_tower(x1 + 6.4, y1 - 2.2, 1.7, G + 16, G + 41, 8.0, W, T, BL, gallery=0, corbel=3.4, windows=[(-60, G + 24, 0.6, 1.5), (0, G + 30, 0.6, 1.5), (-60, G + 37, 0.7, 1.6)], courses=(G + 34.5,), gauge=0.52, w=0.52)
    k.round_tower(x0 - 0.6, 6.5, 2.3, G, G + 27, 10.0, W, T, BL, gallery=0.4, courses=(G + 9, G + 18), windows=[(q, z, 0.7, 1.7) for z in (G + 5.5, G + 13, G + 20) for q in (-110, 180)])
    # a chapel and a hall against the curtain
    k.around(-20.5, -12.5, 7.5, 15.5, lambda L, s: (k.wall(L, G, G + 7.5, [], W, "stone"), [lancet(k, L * (i + 0.5) / 3, G + 2.0, 1.0, 3.6, color=T) for i in range(3)], k.block(-0.3, L + 0.3, -0.3, 0, G + 7.4, G + 7.7, T, "stone", "Y")))
    k.hip_roof(-20.5, -12.5, 7.5, 15.5, [(-0.3, G + 7.7), (3.9, G + 15.5)], BL, 0.56, 0.52, 0.034, 0.05, "#5d6875", flat=False)
    k.finial(-16.5, 11.5, G + 15.4, 0.8)
    k.around(12.0, 20.5, -9.0, -2.5, lambda L, s: (k.wall(L, G, G + 5.0, [], W, "stone"), [k.light(L * (i + 0.5) / 3, G + 1.6, 0.9, 1.9, T) for i in range(3)]))
    k.hip_roof(12.0, 20.5, -9.0, -2.5, [(-0.4, G + 5.0), (3.2, G + 9.8)], BL, 0.56, 0.52, 0.034, 0.05, "#5d6875", flat=False)
    # trees and grass
    for x, y, h, s in ((-15.5, -8, 6.5, 1.8), (-18, 0, 8.0, 2.1), (-8.5, -9.5, 5.0, 1.5), (18, 4, 7.0, 1.9)):
        k.tree(x, y, G, h, s, leaves=300, size=0.88)
    for x, y in ((-29.5, -7), (-25.5, -19), (13, -29.2), (25, 18.5)):
        r = math.hypot(x, y)
        k.tree(x, y, G * max(0, min(1, (33 - r) / 5.5)) * 0.62, 6.5 + (x * 7 % 3), 2.0, leaves=300, size=0.88)
    k.tufts(90, lambda: (lambda a, r: (r * math.cos(a), r * math.sin(a), G - 0.03))(-math.pi / 2 + 0.13 + (TAU - 0.26) * k.rnd.random(), 26.5 + 1.6 * k.rnd.random()), 0.8)
    for i in range(12):
        a = TAU * k.rnd.random()
        k.rock(32.2 * math.cos(a), 32.2 * math.sin(a), 0.1, k.rnd.uniform(0.5, 1.6), shade("#8a8478", k.rnd.uniform(0.8, 1.1)))
    k.dress(0, W)
    return k.done("castle", 3.0)


# -- the wizard's tower ----------------------------------------------------------------------------------------------------
def wizard_tower():
    """12 m wide, 35 m high and out of plumb: a rubble shaft, a stair outside on brackets with its rope, a half-timbered room standing out
    on struts with a balcony all round, a purple hat of shingles whose tip has given up, brass stars, a telescope, lanterns, ivy."""
    k = Legend(13)
    ST = "#8c8375"
    HAT = ("#4b3f78", "#3f3568", "#5a4c8a", "#372f5c", "#64548f", "#46406f", "#514a86")
    k.mound(6.2, 1.1, 4.4, 4.0, 0.5, na=120, nr=24)
    prof = lambda z: 3.35 - 0.95 * ease(np.array(z / 9.0)) + 0.06 * np.sin(z * 0.9)
    zs = np.linspace(0.6, 17.0, 30)
    k.laid_stones([(float(prof(z)), z) for z in zs], color=ST)
    for z in (6.2, 12.6):
        r = float(prof(z))
        k.lathe([(z, r - 0.05), (z + 0.03, r + 0.14), (z + 0.24, r + 0.16), (z + 0.32, r - 0.05)], (0, 0, 0), "#a59b88", "stone", "Z", 48)
    # great stones at the foot
    for j in range(3):
        for i in range(22):
            a = TAU * (i + 0.5 * (j % 2)) / 22
            keep = k.at.copy()
            k.at = keep @ Matrix.Rotation(a, 4, "Z")
            stone(k, 0, float(prof(1.2 + j * 0.5)) - 0.02, 1.05 + j * 0.46, 0.94, 0.34, 0.46, shade("#8d8575", k.rnd.uniform(0.76, 1.14)))
            k.at = keep
    # door at the front
    def door():
        t = np.linspace(0, math.pi, 12)
        for i in range(11):
            a0, a1 = t[i] + 0.02, t[i + 1] - 0.02
            o = [(math.cos(a) * r * 0.95, 2.95 + math.sin(a) * r) for r, q in ((0.80, (a0, a1)), (1.18, (a1, a0))) for a in q]
            k.plate(np.array(o)[::-1] if False else np.array([o[0], o[3], o[2], o[1]]), 0.55, shade("#a59b88", k.rnd.uniform(0.82, 1.1)), "stone", upright((0, -0.10, 0)), bevel=0.03)
        for s in (-1, 1):
            for j in range(4):
                k.box((s * 0.95, -0.10, 1.34 + j * 0.46), (0.42 + 0.12 * (j % 2), 0.55, 0.44), shade("#a59b88", k.rnd.uniform(0.82, 1.1)), "stone", 0.03)
        k.planks(-0.78, 0.78, 1.12, 3.72, "#5b3a5c", y=-0.12, arch=0.62)
        k.box((0, -0.75, 1.05), (2.6, 1.3, 0.22), "#8d8575", "stone", 0.05)
        k.box((0, -1.25, 0.82), (2.9, 1.3, 0.24), "#857d6e", "stone", 0.05)
        k.lantern(1.45, -0.02, 3.1, 1.6)
        k.star(upright((0, -0.42, 4.38)), 0.28, "#c9a24a", 0.05)
    k.facing(0, 0, float(prof(2.5)), -90, door)
    # stair: from the right of the door, once round and a bit, up to the balcony
    A0, A1, Z0, Z1 = math.radians(-38), math.radians(300), 1.2, 16.6
    n = 66
    for i in range(n):
        t = i / (n - 1)
        a, z = A0 + (A1 - A0) * t, Z0 + (Z1 - Z0) * t
        r = float(prof(z))
        d, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        slat(k, d * (r - 0.1) + (0, 0, z), d * (r + 1.05) + (0, 0, z + k.rnd.normal(0, 0.01)), 0.36, 0.08, (0, 0, 1), shade("#6f5a43", k.rnd.uniform(0.78, 1.2)), "wood")
        if i % 3 == 0:
            slat(k, d * (r + 0.95) + (0, 0, z - 0.05), d * (r - 0.05) + (0, 0, z - 0.95), 0.12, 0.10, side, "#4d3e30", "wood")
            k.tube([d * (r + 0.98) + (0, 0, z), d * (r + 1.0) + side * k.rnd.normal(0, 0.03) + (0, 0, z + 1.05)], 0.040, "#5a4837", "wood", 7)
    rail = [(np.array([math.cos(a), math.sin(a), 0]) * (float(prof(z)) + 1.0) + (0, 0, z + 0.98 - 0.10 * math.sin(math.pi * ((i / 6) % 1)) ** 2)) for i, (a, z) in enumerate((A0 + (A1 - A0) * i / 132, Z0 + (Z1 - Z0) * i / 132) for i in range(133))]
    k.tube(rail, 0.028, "#a8946a", "cloth", 7)
    # windows in the shaft
    for deg, z, w in ((-120, 5.0, 0.8), (-75, 9.6, 0.9), (20, 7.8, 0.8), (150, 8.4, 0.8), (-150, 11.4, 0.85), (70, 3.4, 0.7), (-20, 13.6, 0.8), (200, 14.2, 0.8)):
        k.facing(0, 0, float(prof(z)) + 0.03, deg, lambda: k.light(0, z, w, w * 2.0, "#a59b88"))
    # the room on its struts
    R, F, T = 3.75, 17.2, 21.6
    for i in range(16):
        a = TAU * (i + 0.5) / 16
        d = np.array([math.cos(a), math.sin(a), 0])
        side = (-math.sin(a), math.cos(a), 0)
        r = float(prof(14.6))
        k.tube([d * (r - 0.05) + (0, 0, 14.5), d * (r + 0.55) + (0, 0, 15.5), d * (R + 0.9) + (0, 0, F - 0.35)], [0.15, 0.14, 0.12], "#4a3b2e", "wood", 8)
        slat(k, d * (r - 0.1) + (0, 0, F - 0.25), d * (R + 1.35) + (0, 0, F - 0.25), 0.20, 0.22, side, "#4a3b2e", "wood")
    k.lathe([(F - 0.13, 2.0), (F - 0.13, R + 1.30), (F - 0.02, R + 1.30), (F - 0.02, R - 0.2)], (0, 0, 0), "#6f5a43", "board", "Z", 48)
    m = 12
    ang = [TAU * (i + 0.5) / m for i in range(m + 1)]
    for i in range(m):
        p, q = [np.array([R * math.cos(a), R * math.sin(a)]) for a in ang[i : i + 2]]
        L = float(np.linalg.norm(q - p))
        h = [(L / 2 - 0.42, L / 2 + 0.42, F + 1.35, F + 2.95)] if i % 3 != 1 else [(L / 2 - 0.45, L / 2 + 0.45, F, F + 2.3)] if i == 7 else []
        def bay():
            k.frame_wall(L, F, T, [0.08, L - 0.08], (F + 1.2, F + 3.1), () if h else (((0.2, F + 1.2), (L - 0.2, F + 3.1)), ((L - 0.2, F + 1.2), (0.2, F + 3.1))), h, "#d8cba9", w=0.18)
            for w in h:
                if w[2] > F:
                    k.casement(w, 0.09, "#6a4c74", (2, 4), 1, floor=F, high=4)
                else:
                    k.planks(*w, "#5b3a5c", y=0.10)
        k.on(p[0], p[1], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), bay)
        # rail of the balcony
        P, Q = p * (R + 1.18) / R, q * (R + 1.18) / R
        for t in np.linspace(0, 1, 7)[:-1]:
            e = P + (Q - P) * t
            k.lathe([(F, 0.035), (F + 0.3, 0.055), (F + 0.55, 0.03), (F + 0.95, 0.04)], (e[0], e[1], 0), "#5a4837", "wood", "Z", 7)
        slat(k, (*P, F + 0.98), (*Q, F + 0.98), 0.14, 0.07, (0, 0, 1), "#5a4837", "wood")
        slat(k, (*P, F + 0.14), (*Q, F + 0.14), 0.10, 0.06, (0, 0, 1), "#5a4837", "wood")
    # the hat
    hat = [(R + 1.30, T - 0.35), (R + 0.55, T + 0.10), (R - 0.35, T + 1.2), (2.45, T + 3.4), (1.55, T + 6.2), (0.85, T + 9.4), (0.36, T + 12.4), (0.10, T + 14.0)]
    k.lathe([(T - 0.5, R - 0.3), (T - 0.48, R + 1.22), (T - 0.36, R + 1.30)], (0, 0, 0), "#4a3b2e", "wood", "Z", 48)
    first = len(k.v)
    k.spun_tiles(hat, (0, 0, 0), HAT, 0.24, 0.26, 0.022, 0.05, 1.5, seg=44)
    hr = lambda z: float(np.interp(z, [q[1] for q in hat], [q[0] for q in hat]))
    for i in range(30):
        z = T + 0.7 + 10.0 * (i / 30) ** 1.15
        a = i * 2.399963
        r = hr(z) + 0.07
        nz = (hr(z - 0.1) - hr(z + 0.1)) / 0.2
        n = np.array([math.cos(a), math.sin(a), nz])
        k.star(upright((r * math.cos(a), r * math.sin(a), z), tuple(n / np.linalg.norm(n))), 0.17 + 0.17 * k.rnd.random(), turn=k.rnd.random() * 2)
    k.lathe([(T + 0.92, hr(T + 0.92) + 0.03), (T + 0.95, hr(T + 0.95) + 0.12), (T + 1.32, hr(T + 1.32) + 0.12), (T + 1.36, hr(T + 1.36) + 0.03)], (0, 0, 0), "#b8923c", "steel", "Z", 48)
    k.lathe([(-0.15, 0.10), (0, 0.22), (0.2, 0.26), (0.4, 0.2), (0.5, 0.0)], (0, 0, T + 14.0), "#d9b84e", "steel", "Z", 18)
    k.star(upright((0, 0, T + 14.95)), 0.42, "#e2c25c", 0.07)

    def curl(v):
        t = np.clip((v[:, 2] - (T + 4.0)) / 10.5, 0, 1.15)
        o = v.copy()
        o[:, 0] += 3.6 * t**2.2
        o[:, 2] -= 3.4 * t**3.4
        return o
    k.bend(first, curl)
    # a chimney pipe with its hat, a telescope, a weather vane of a moon
    k.tube([(-2.0, 1.6, T + 0.9), (-2.5, 2.0, T + 2.4), (-2.5, 2.0, T + 4.2), (-2.3, 1.9, T + 4.9)], 0.17, "#4b4d50", "cast", 12)
    k.lathe([(0, 0.34), (0.22, 0.0)], (-2.28, 1.88, T + 5.05), "#4b4d50", "cast", "Z", 14)
    def scope():
        for a in (-90, 30, 150):
            q = math.radians(a)
            k.bar((0, 0, F + 1.25), (0.42 * math.cos(q), 0.42 * math.sin(q), F), 0.03, "#5a4837", "wood", 7)
        d = np.array([0.35, -0.75, 0.55])
        d /= np.linalg.norm(d)
        c = np.array([0, 0, F + 1.4])
        for s0, s1, r in ((-0.65, 0.0, 0.075), (0.0, 0.6, 0.10), (0.6, 1.15, 0.125)):
            k.bar(c + d * s0, c + d * s1, r, "#b8923c", "steel", 16)
    k.place(scope, (1.2, -4.35, 0))
    for deg in (-60, 30, 120, 210):
        a = math.radians(deg)
        k.on((R + 1.25) * math.cos(a), (R + 1.25) * math.sin(a), deg + 90, lambda: k.lantern(0, 0.15, F - 0.75, 1.6))
    for deg, p in ((-140, [(0, 0.8), (0.3, 3.0), (-0.2, 6.0), (0.5, 9.0)]), (100, [(0, 0.8), (-0.3, 4.0), (0.4, 8.0), (0.1, 12.0)]), (-55, [(0, 1), (0.2, 2.5), (-0.2, 4.6)])):
        k.facing(0, 0, 2.95, deg, lambda: k.climber(p, 0.85, n=95, y=0.05))
    k.tufts(170, lambda: (lambda a, r: (r * math.cos(a), r * math.sin(a), 1.02 - max(0, r - 4.5) * 0.35))(TAU * k.rnd.random(), 3.6 + 1.7 * k.rnd.random()), 0.45)
    for i in range(9):
        a = i * 2.4
        k.rock(5.6 * math.cos(a), 5.6 * math.sin(a), 0.2, k.rnd.uniform(0.3, 0.7))
    lean = lambda v: np.column_stack([v[:, 0] + 0.55 * np.sin(np.clip(v[:, 2] - 1, 0, 99) / 17 * math.pi) * (v[:, 2] < 18) + 0.55 * math.sin(math.pi * 17 / 17) * (v[:, 2] >= 18), v[:, 1], v[:, 2]])
    k.bend(0, lean)
    return k.done("wizard_tower", 1.4)


# -- the mushroom house ----------------------------------------------------------------------------------------------------
def mushroom_house():
    """8 m across, 7.6 m high: a fly agaric with a limewashed foot, a round-headed blue door, round windows, a crooked chimney, warts that
    stand on the cap, gills under it, small ones in the grass."""
    k = Legend(29)
    k.mound(4.6, 0.35, 3.3, 2.2, 0.25, "#64803a", na=110, nr=20)
    foot = lambda P: smax(np.hypot(P[:, 0], P[:, 1]) - (2.02 + 0.52 * ease((1.3 - P[:, 2]) / 1.4) + 0.10 * np.sin(P[:, 2] * 2.4 + 0.5) + 0.045 * np.sin(3 * np.arctan2(P[:, 1], P[:, 0]) + 1) + 0.012 * noise(P[:, 0] * 5 + P[:, 2] * 3, 1) + 0.010 * noise(P[:, 1] * 6 - P[:, 2] * 4, 2)), np.maximum(P[:, 2] - 4.4, 0.1 - P[:, 2]), 0.1)
    s = k.solid(foot, (-3, -3, 0), (3, 3, 4.6), 0.09, 0.7)
    tone = lambda P, N: srgb("#e6dcc4") * (0.90 + 0.10 * np.clip((P[:, 2] - 0.2) / 0.9, 0, 1) - 0.16 * np.clip((0.75 - P[:, 2]) / 0.6, 0, 1) + 0.03 * noise(P[:, 0] * 4 + P[:, 1] * 3, 3))[:, None]
    k.put(s, "#e6dcc4", "stone", tint=tone)
    # the skirt under the cap
    na = 120
    a = np.linspace(0, TAU, na, endpoint=False)
    rows = [(2.05, 3.62), (2.35, 3.52), (2.66, 3.28), (2.78, 3.05)]
    v = np.vstack([np.column_stack([(r + (0.05 * i) * np.sin(a * 17) + 0.05 * i * noise(a * 6, 2)) * np.cos(a), (r + (0.05 * i) * np.sin(a * 17) + 0.05 * i * noise(a * 6, 2)) * np.sin(a), z + 0.02 * i * np.sin(a * 9)]) for i, (r, z) in enumerate(rows)])
    q = np.arange(4 * na).reshape(4, na)
    f = np.stack([q[1:], np.roll(q[1:], -1, 1), np.roll(q[:-1], -1, 1), q[:-1]], -1).reshape(-1, 4)
    k.add(np.vstack([v, v]), np.vstack([f, f[:, ::-1] + len(v)]), "#e9e0c9", "skin")
    # the cap: a turned shape, uneven
    nr = 64
    t = np.linspace(0, 1, nr)
    A, S = np.meshgrid(np.linspace(0, TAU, 180, endpoint=False), t)
    wob = 1 + 0.035 * noise(A * 2, 1) * S + 0.012 * noise(A * 7, 4) * S
    ph = S * math.radians(82)
    r = 4.25 * np.sin(ph) / math.sin(math.radians(82)) * wob
    z = 6.95 - 3.15 * (1 - np.cos(ph)) / (1 - math.cos(math.radians(82))) - 0.14 * S**14 + 0.05 * noise(r * 2 + A * 3, 2) * S
    v = np.stack([r * np.cos(A), r * np.sin(A), z], -1)
    q = np.arange(nr * 180).reshape(nr, 180)
    f = np.stack([q[:-1], q[1:], np.roll(q[1:], -1, 1), np.roll(q[:-1], -1, 1)], -1).reshape(-1, 4)
    k.add(v.reshape(-1, 3), f, "#a8211b", "skin", rank=0)
    c = srgb("#a5180f")[None] * (1 - S.reshape(-1, 1)) + srgb("#c23a1c")[None] * S.reshape(-1, 1)
    c = c * (0.9 + 0.13 * noise(A * 23, 1).reshape(-1, 1) * S.reshape(-1, 1) ** 3 + 0.08 * noise(v[..., 0] * 3 + v[..., 1] * 2.2, 6).reshape(-1, 1))
    k.c[-1] = np.clip(c, 0, 1)
    rim = v[-1]
    under = [(1.0, 0.0), (0.965, -0.10), (0.90, -0.02), (0.72, 0.22), (0.50, 0.30)]
    u = np.stack([np.column_stack([rim[:, 0] * e, rim[:, 1] * e, rim[:, 2] + d]) for e, d in under])
    q = np.arange(len(under) * 180).reshape(-1, 180)
    f = np.stack([q[:-1], q[1:], np.roll(q[1:], -1, 1), np.roll(q[:-1], -1, 1)], -1).reshape(-1, 4)
    k.add(u.reshape(-1, 3), f, "#dccfb0", "skin", rank=0)
    k.c[-1][:360] = srgb("#c23a1c")
    n = 170
    for i in range(n):  # gills
        g = TAU * i / n
        d, side = np.array([math.cos(g), math.sin(g)]), np.array([-math.sin(g), math.cos(g)]) * 0.012
        R = np.interp(g, a, np.hypot(rim[:: 180 // na if 180 % na == 0 else 1, 0][:na], rim[:: 1, 1][:na])) if False else np.hypot(*rim[int(i * 180 / n)][:2])
        zr = rim[int(i * 180 / n)][2]
        long = 0.52 if i % 2 == 0 else 0.74
        p = [(R * 0.955, zr - 0.06), (R * 0.90, zr - 0.14), (R * long, zr + 0.08), (R * long, zr + 0.34), (R * 0.90, zr + 0.02)]
        m = len(p)
        w = np.array([(*(d * x + side * e), y) for e in (-1, 1) for x, y in p])
        k.add(w, [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1)), *[(j, j + m, (j + 1) % m + m, (j + 1) % m) for j in range(m)]], shade("#e6dabd", 0.9 + 0.15 * (i % 3) / 2), "skin", rank=2)
    # warts
    for i in range(92):
        S0 = math.sqrt((i + 0.6) / 92) * 0.94
        g = i * 2.399963 + k.rnd.normal(0, 0.12)
        j, l = int(S0 * (nr - 1)), int(g / TAU * 180) % 180
        p = v[j, l]
        tu, tv = v[min(j + 1, nr - 1), l] - v[max(j - 1, 0), l], v[j, (l + 1) % 180] - v[j, l - 1]
        nn = np.cross(tu, tv)
        nn /= max(np.linalg.norm(nn), 1e-9)
        size = k.rnd.uniform(0.09, 0.27) * (1.15 - 0.4 * S0)
        ph = k.rnd.random(4) * 6
        M = np.array(Matrix.Identity(3))
        e1 = np.cross(nn, (0, 0, 1) if abs(nn[2]) < 0.9 else (1, 0, 0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(nn, e1)
        b = np.linspace(0, TAU, 14, endpoint=False)
        out = 1 + 0.16 * np.sin(b * 3 + ph[0]) + 0.12 * np.sin(b * 5 + ph[1])
        rings = [(1.10, -0.05), (1.0, 0.16), (0.78, 0.33), (0.42, 0.42), (0.0, 0.44)]
        w = np.vstack([p + size * ((e1[None] * np.cos(b)[:, None] + e2[None] * np.sin(b)[:, None]) * (out * rr)[:, None] + nn * hh) for rr, hh in rings])
        f = [(x * 14 + y, x * 14 + (y + 1) % 14, (x + 1) * 14 + (y + 1) % 14, (x + 1) * 14 + y) for x in range(4) for y in range(14)]
        if np.dot(np.cross(e1, e2), nn) < 0:
            f = [o[::-1] for o in f]
        k.add(w, f, shade("#efe6cf", k.rnd.uniform(0.88, 1.03)), "stone")
    # door
    def door():
        t = np.linspace(0, math.pi, 10)
        for i in range(9):
            a0, a1 = t[i] + 0.025, t[i + 1] - 0.025
            o = np.array([(math.cos(b) * rr, 1.75 + math.sin(b) * rr) for rr, b in ((0.62, a0), (0.90, a0), (0.90, a1), (0.62, a1))])
            k.plate(o, 0.45, shade("#9a917f", k.rnd.uniform(0.82, 1.14)), "stone", upright((0, -0.06, 0)), bevel=0.03)
        for s in (-1, 1):
            for j in range(4):
                stone(k, s * 0.76, -0.06, 0.55 + j * 0.33, 0.30 + 0.06 * (j % 2), 0.45, 0.32, shade("#9a917f", k.rnd.uniform(0.82, 1.14)))
        k.planks(-0.61, 0.61, 0.40, 2.36, "#2f6f86", y=-0.10, arch=0.55)
        k.lantern(1.12, 0.10, 2.35, 1.2)
        k.box((0, -0.55, 0.36), (1.7, 0.75, 0.14), "#8d8575", "stone", 0.05)
    k.facing(0, 0, 2.36, -90, door)

    def porthole():
        k.lathe([(0.10, 0.40), (-0.16, 0.40), (-0.20, 0.44), (-0.20, 0.56), (-0.14, 0.60), (0.12, 0.60)], (0, 0, 2.30), "#7a5a3c", "wood", "Y", 32)
        k.pane_flat([(-0.42, -0.04, 1.88), (0.42, -0.04, 1.88), (0.42, -0.04, 2.72), (-0.42, -0.04, 2.72)], "#15181a", 1, 0.3, 0.8, 0.1)
        k.box((0, -0.08, 2.30), (0.05, 0.05, 0.82), "#7a5a3c", "wood", 0.006)
        k.box((0, -0.08, 2.30), (0.82, 0.05, 0.05), "#7a5a3c", "wood", 0.006)
        k.window_box(-0.55, 0.55, 1.56, 0.0)
    for deg in (-150, -30, 60, 150):
        k.facing(0, 0, 2.13, deg, porthole)
    # chimney
    z = 5.4
    for j in range(14):
        h = 0.17
        cx, cy = 1.55 + 0.05 * math.sin(j * 0.6), 0.85 + 0.05 * math.cos(j * 0.5)
        for i in range(8):
            a0 = TAU * (i + 0.5 * (j % 2)) / 8
            keep = k.at.copy()
            k.at = keep @ Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(a0, 4, "Z")
            stone(k, 0, 0.27, z + h / 2, 0.25, 0.20, h * 1.02, shade("#8a8071", k.rnd.uniform(0.78, 1.15)))
            k.at = keep
        z += h
    k.lathe([(z, 0.44), (z + 0.10, 0.46), (z + 0.12, 0.2)], (1.55, 0.9, 0), "#9a917f", "stone", "Z", 14)
    k.lathe([(0, 0.17), (0.4, 0.13), (0.42, 0.17), (0.50, 0.17), (0.5, 0.11)], (1.55, 0.9, z + 0.1), "#a65f42", "stone", "Z", 16)

    def small(x, y, s, lean=0.0):
        keep = k.at.copy()
        k.at = keep @ Matrix.Translation((x, y, 0.15)) @ Matrix.Rotation(lean, 4, "Y") @ Matrix.Scale(s, 4)
        k.lathe([(0, 0.17), (0.12, 0.14), (0.5, 0.10), (0.85, 0.09)], (0, 0, 0), "#e9e0c9", "skin", "Z", 14)
        k.lathe([(0.60, 0.10), (0.56, 0.19), (0.50, 0.21)], (0, 0, 0), "#e9e0c9", "skin", "Z", 14)
        k.lathe([(0.80, 0.09), (0.74, 0.42), (0.78, 0.47), (0.90, 0.43), (1.03, 0.28), (1.10, 0.12), (1.12, 0.0)], (0, 0, 0), "#b3261b", "skin", "Z", 22)
        for i in range(12):
            g, rr = i * 2.4, 0.40 * math.sqrt((i + 0.5) / 12)
            k.dome((rr * math.cos(g), rr * math.sin(g), 1.115 - 1.05 * rr**2), (0.035, 0.035, 0.022), "#efe6cf", "stone", 8, 3)
        k.at = keep
    for x, y, s, l in ((-2.9, -2.2, 0.85, 0.12), (-3.35, -1.6, 0.5, -0.2), (2.7, -2.6, 0.65, -0.1), (3.25, -1.9, 1.0, 0.1), (3.5, 1.2, 0.6, 0), (-3.2, 1.8, 0.75, 0.1), (0.8, 3.7, 0.6, 0)):
        small(x, y, s, l)
    k.flags([(0, -3.0), (0.15, -4.5)], 0.9)
    for i in range(190):
        g = TAU * k.rnd.random()
        r = k.rnd.uniform(2.6, 4.2)
        if abs(g - TAU * 0.75) > 0.24:
            k.grass(r * math.cos(g), r * math.sin(g), 0.30 - max(0, r - 3.4) * 0.28, k.rnd.uniform(0.25, 0.5), ("#5f7f36", "#73913f", "#87994a"), 4)
            if k.rnd.random() < 0.25:
                h = k.rnd.uniform(0.28, 0.45)
                p = np.array([r * math.cos(g), r * math.sin(g), 0.28 - max(0, r - 3.4) * 0.28])
                k.tube([p, p + (0.02, 0, h)], 0.006, "#5f7f36", "leaf", 4)
                flower(k, p + (0.02, 0, h), 0.055, ("#f4efe6", "#e6b93b", "#a57bd0", "#d9627f")[int(k.rnd.random() * 4)], "#e2b93b", 7)
    return k.done("mushroom_house", 1.1)


# -- the statue ------------------------------------------------------------------------------------------------------------
def statue_of_liberty():
    """Bartholdi's statue (46 m, heel to flame) on Hunt's pedestal (47 m with its foundation, 27 m wide): copper gone green, the stola in
    deep folds, the cloak from the left shoulder, seven rays, the tablet, the torch with its gilded flame."""
    k = Legend(1886)
    GR, LT = "#b5a791", "#c9bca5"
    lv = [(13.6, 0, 3.2), (12.9, 3.2, 9.0), (11.6, 9.0, 12.4), (10.6, 12.4, 15.0)]
    for h, z0, z1 in lv:
        k.around(-h, h, -h, h, lambda L, s: (k.wall(L, z0, z1, [], GR, "stone"), k.block(-0.3, L + 0.3, -0.3, 0, z1 - 0.35, z1, LT, "stone", "Y")))
        k.quads([[(-h, -h, z1), (h, -h, z1), (h, h, z1), (-h, h, z1)]], LT, "stone")
        k.around(-h, h, -h, h, lambda L, s: [k.block(L * (i + 0.12) / 9, L * (i + 0.88) / 9, -0.16, 0, z0 + 0.5, z1 - 0.75, shade(GR, 0.95), "stone") for i in range(9)])
    # the tapered shaft
    f = lambda z: 9.6 - 2.45 * (z - 15) / 27.0
    zs = [15.0, 19.0, 25.5, 34.5, 38.5, 42.0]

    def shaft(L, s):
        pass
    for z0, z1 in zip(zs[:-1], zs[1:]):
        for turn in (0, 90, 180, 270):
            def side():
                a, b = f(z0), f(z1)
                if z0 != 25.5:
                    k.quads([[(-a, -a, z0), (a, -a, z0), (b, -b, z1), (-b, -b, z1)]], GR, "stone")
                else:  # the loggia: four pillars in a deep recess
                    for x0, x1 in ((-1.0, -0.62), (0.62, 1.0)):
                        k.quads([[(x0 * a, -a, z0), (x1 * a, -a, z0), (x1 * b, -b, z1), (x0 * b, -b, z1)]], GR, "stone")
                    w, d = 0.62, 2.6
                    k.quads([[(-w * a, -a + d, z0), (w * a, -a + d, z0), (w * b, -a + d, z1), (-w * b, -a + d, z1)]], shade(GR, 0.7), "stone")
                    k.quads([[(-w * a, -a, z0), (w * a, -a, z0), (w * a, -a + d, z0), (-w * a, -a + d, z0)], [(-w * b, -a + d, z1), (w * b, -a + d, z1), (w * b, -b, z1), (-w * b, -b, z1)], [(-w * a, -a, z0), (-w * a, -a + d, z0), (-w * b, -a + d, z1), (-w * b, -b, z1)], [(w * a, -a + d, z0), (w * a, -a, z0), (w * b, -b, z1), (w * b, -a + d, z1)]], shade(GR, 0.85), "stone")
                    for i in range(4):
                        x = (-0.465 + 0.31 * i) * a
                        k.lathe([(z0, 0.62), (z0 + 0.5, 0.62), (z0 + 0.52, 0.50), (z1 - 1.0, 0.43), (z1 - 0.9, 0.58), (z1 - 0.5, 0.66)], (x, -a + 0.95, 0), LT, "stone", "Z", 20)
                        k.box((x, -a + 0.95, z1 - 0.25), (1.45, 1.45, 0.5), LT, "stone", 0.04)
                        k.box((x, -a + 0.95, z0 + 0.15), (1.45, 1.45, 0.3), LT, "stone", 0.04)
                    k.block(-w * b, w * b, -b - 0.1, -b + 0.4, z1 - 0.05, z1 + 0.6, LT, "stone")
                    for i in range(3):
                        k.block((-0.31 + 0.31 * i) * a - 0.9, (-0.31 + 0.31 * i) * a + 0.9, -a + d - 0.08, -a + d, z0 + 0.8, z1 - 2.0, "#23262a", "glass")
                for i in range(5):  # rusticated blocks at the corners
                    zz = z0 + (z1 - z0) * (i + 0.5) / 5
                    for sx in (-1, 1):
                        e = f(zz)
                        k.box((sx * (e - 0.75), -e + 0.02, zz), (1.5 + 0.4 * (i % 2), 0.28, (z1 - z0) / 5 - 0.12), LT, "stone", 0.05)
            k.on(0, 0, turn, side)
        k.around(-f(z1) - 0.25, f(z1) + 0.25, -f(z1) - 0.25, f(z1) + 0.25, lambda L, s: k.block(-0.12, L + 0.12, -0.12, 0.3, z1 - 0.22, z1 + 0.22, LT, "stone", "Y"))
    h = 7.15
    for i, (e, a, b) in enumerate(((0.35, 42.0, 42.5), (0.9, 42.5, 43.0), (1.5, 43.0, 43.5))):
        k.block(-h - e, h + e, -h - e, h + e, a, b, LT, "stone")
    k.around(-h - 1.35, h + 1.35, -h - 1.35, h + 1.35, lambda L, s: (k.block(0, L, 0, 0.35, 43.5, 44.7, GR, "stone"), k.block(-0.1, L + 0.1, -0.1, 0.45, 44.7, 44.95, LT, "stone"), [k.box((x, 0.1, 42.2), (0.45, 0.9, 0.6), LT, "stone", 0.05) for x in np.linspace(1.0, L - 1.0, 14)]))
    k.block(-6.2, 6.2, -6.2, 6.2, 43.5, 46.2, GR, "stone")
    k.block(-6.5, 6.5, -6.5, 6.5, 46.2, 46.8, LT, "stone")
    Z = 46.8

    ridge = lambda t: 1.09 - np.sqrt(np.sin(t) ** 2 + 0.07)  # rounded valleys, narrow crests
    def robe(P):
        x, y, z = P.T
        t = np.arctan2(y, x)
        hs = np.array([0, 2, 6, 12, 17, 20.5, 23.5, 26.3, 27.8, 29.0])
        rx = np.interp(z, hs, [5.3, 5.15, 4.75, 4.15, 3.65, 3.35, 3.50, 3.55, 2.55, 1.45])
        ry = np.interp(z, hs, [4.7, 4.5, 4.1, 3.55, 3.05, 2.65, 2.60, 2.25, 1.75, 1.35])
        c, s = np.cos(t), np.sin(t)
        R = 1 / np.sqrt((c / rx) ** 2 + (s / ry) ** 2)
        knee = 0.55 * np.exp(-(((t + 1.05) / 0.35) ** 2) - ((z - 10.5) / 4.0) ** 2)  # her left knee under the cloth, the right foot behind
        low = ease((19.5 - z) / 7.0)
        drop = 0.62 * (ridge(8.5 * t + 0.5 * np.sin(z * 0.21) + 0.25 * np.sin(3 * t)) - 0.36) * low * (0.75 + 0.25 * np.sin(5 * t + 1))
        drop += 0.20 * (ridge(19 * t + 0.8 * np.sin(z * 0.3)) - 0.36) * low
        # the cloak: from the left shoulder down to the right hip, its hem standing out
        hem = 9.6 + 3.6 * np.sin(t + 0.35) + 0.45 * np.sin(9 * t)
        over = ease((z - hem) / 0.35) * ease((26.8 - z) / 2.0)
        sweep = 0.36 * (ridge(0.55 * z + 2.3 * np.cos(t + 0.5) + 0.35 * np.sin(4 * t)) - 0.36) + 0.16 * (ridge(1.25 * z + 4.2 * np.cos(t + 0.45)) - 0.36)
        chest = 0.40 * (np.exp(-(((x - 1.25) / 1.0) ** 2) - ((z - 23.6) / 1.2) ** 2) + np.exp(-(((x + 1.25) / 1.0) ** 2) - ((z - 23.6) / 1.2) ** 2)) * (y < 0)
        r = R + knee + drop * (1 - 0.55 * over) + over * (0.42 + sweep) + chest
        return smax((np.hypot(x, y) - r) * 0.72, np.maximum(-z, z - 28.6), 0.3)

    def arm(P):  # the right one, up; its sleeve falls back in rings
        d = chain(P, [(-2.9, 0.1, 25.6, 1.35), (-4.0, 0.0, 28.6, 1.30), (-4.55, -0.25, 31.6, 1.02), (-4.75, -0.55, 34.8, 0.78), (-4.85, -0.8, 37.6, 0.55)], 4)
        z = P[:, 2]
        t = np.arctan2(P[:, 1], P[:, 0] + 4.2)
        fold = 0.34 * (ridge(1.15 * z + 1.4 * np.cos(t)) - 0.36) * ease((33.0 - z) / 1.2)
        return d - fold - 0.30 * ease((32.6 - z) / 0.5)

    def left(P):
        d = chain(P, [(2.8, 0.0, 25.6, 1.40), (4.1, -0.3, 22.4, 1.30), (4.5, -1.2, 19.9, 1.12), (3.6, -3.0, 19.3, 0.80), (2.8, -4.0, 19.4, 0.55)], 4)
        t = P[:, 2] * 1.05 + P[:, 1] * 0.7
        return d - 0.30 * (ridge(t) - 0.36) * ease((P[:, 1] + 2.9) / 0.8) - 0.22 * ease((P[:, 1] + 2.6) / 0.4)
    body = lambda P: smin(smin(robe(P), arm(P), 0.9), left(P), 0.7)
    lo, hi = (-7.0, -6.2, -0.2), (6.6, 6.0, 38.6)

    def patina(P, N):
        z = P[:, 2]
        run = noise(np.arctan2(P[:, 1], P[:, 0]) * 26, 2) * 0.5 + noise(np.arctan2(P[:, 1], P[:, 0]) * 9 + z * 0.12, 5) * 0.5
        c = srgb("#76a893")[None] * (0.92 + 0.12 * run + 0.10 * N[:, 2])[:, None]
        dark = np.clip(0.35 * noise(P[:, 0] * 1.3 + z * 0.4, 8) + 0.30 * run - 0.12, 0, 0.5)[:, None]
        return c * (1 - dark) + srgb("#4f6f5e")[None] * dark
    base = Matrix.Translation((0, 0, Z))
    k.at = base
    k.put(k.solid(body, lo, hi, 0.13, 0.55), "#76a893", "stone", tint=patina, tol=0.2)

    # the head, turned from its own frame: centre at z 31.4
    H = np.array([0.0, -0.35, 31.3])

    def head(P):
        q = P - H
        x, y, z = q.T
        ax = np.abs(x)
        d = ell(q, (0, 0.10, 0.45), (1.58, 1.80, 1.78))
        d = smin(d, ell(q, (0, -0.42, -0.95), (1.12, 1.25, 1.35)), 0.7)  # jaw and cheeks
        d = smin(d, ell(q, (0, -1.38, -1.92), (0.42, 0.36, 0.34)), 0.35)  # chin
        d = smax(d, -ell(np.column_stack([ax, y, z]), (0.56, -1.92, -0.12), (0.40, 0.34, 0.25)), 0.22)  # sockets
        d = smin(d, ell(np.column_stack([ax, y, z]), (0.56, -1.42, -0.14), (0.29, 0.24, 0.17)), 0.05)  # balls of the eyes
        d = smin(d, cone(np.column_stack([ax, y, z]), (0.10, -1.72, 0.20), (0.86, -1.50, 0.22), 0.10, 0.06), 0.18)  # brow
        d = smin(d, cone(q, (0, -1.70, 0.15), (0, -2.06, -0.86), 0.13, 0.20), 0.14)  # a straight Greek nose
        d = smin(d, ell(np.column_stack([ax, y, z]), (0.17, -1.82, -0.90), (0.14, 0.16, 0.12)), 0.08)
        d = smin(d, ell(q, (0, -1.72, -1.27), (0.40, 0.17, 0.085)), 0.07)
        d = smin(d, ell(q, (0, -1.69, -1.45), (0.33, 0.18, 0.10)), 0.05)
        d = smin(d, cone(q, (0, 0.15, -1.2), (0, 0.45, -3.4), 0.98, 1.10), 0.5)  # neck
        hair = ell(q, (0, 0.42, 0.55), (1.95, 1.85, 1.72)) + 0.12 * np.abs(np.sin(4.2 * z + 3.0 * np.arctan2(y, ax) * 1.6)) + 0.04 * np.sin(11 * z + 9 * ax)
        line = y + 1.18 - 0.62 * np.clip(-z + 0.3, 0, 1.6) - 0.10 * ax  # hair stops before the face
        hair = smax(hair, -line - 0.0, 0.10)
        hair = smin(hair, ell(q, (0, 2.05, -0.35), (0.85, 0.75, 0.70)) + 0.06 * np.abs(np.sin(9 * z)), 0.3)  # the knot
        return smin(d, hair, 0.04)
    k.put(k.solid(head, (-2.4, -3.0, 27.6), (2.4, 3.2, 33.8), 0.055, 0.55), "#76a893", "stone", tint=patina, tol=0.2)
    keep = k.at.copy()
    # the diadem and its rays
    k.at = keep @ Matrix.Translation(tuple(H + (0, 0.10, 1.15))) @ Matrix.Rotation(math.radians(-14), 4, "X")
    k.lathe([(-0.15, 1.72), (-0.10, 1.98), (0.62, 2.10), (0.70, 2.20), (0.82, 2.20), (0.84, 1.95), (0.3, 1.6)], (0, 0, 0), "#76a893", "stone", "Z", 48)
    for i in range(25):
        a = math.radians(-90 + (i - 12) * 7.2)
        k.box((2.06 * math.cos(a), 2.06 * math.sin(a), 0.27), (0.16, 0.17, 0.44), "#20302b", "glass", 0.02, ("Z", math.degrees(a)))
    for i in range(7):
        b = math.radians((i - 3) * 26)
        d = np.array([math.sin(b), -0.10, math.cos(b)])
        s = np.array([math.cos(b), 0, -math.sin(b)])
        n = np.array([0, 1, 0.0])
        p, q = d * (1.95 if abs(i - 3) < 3 else 2.0) + (0, 0, 0.1), d * 5.4 + (0, 0, 0.1)
        ring = [(0.34, 0), (0, 0.16), (-0.34, 0), (0, -0.16)]
        v = np.vstack([[p + s * u + n * w for u, w in ring], [q]])
        f = [(j, (j + 1) % 4, 4) for j in range(4)]
        k.add(np.vstack([v, v]), [*f, *[(c + 5, b_ + 5, a_ + 5) for a_, b_, c in f]], "#7fb09b", "stone")
    k.at = keep
    # the tablet in the crook of the arm
    at = upright((3.55, -3.35, 21.6), (0.28, -0.93, 0.24)) @ Matrix.Rotation(math.radians(-14), 4, "Z")
    w, t = 2.05, 3.6
    k.plate(np.array([(-w, -t), (w, -t), (w, t), (-w, t)]), 0.62, "#76a893", "stone", at, bevel=0.10)
    for i, s in enumerate(("JULY", "IV", "MDCCLXXVI")):
        words(k, s, 0.62 if i < 2 else 0.46, "#4f6f5e", at @ Matrix.Translation((0, 0, 0.315)), 1.5 - i * 1.15, matter="stone")
    for i in range(4):  # her fingers over its edge
        k.tube([at @ Vector(p) for p in ((-w + 0.35, -t + 0.6 + i * 0.36, 0.42), (-w - 0.12, -t + 0.6 + i * 0.36, 0.30), (-w - 0.16, -t + 0.6 + i * 0.36, -0.30))], 0.17, "#76a893", "stone", 9)
    # the hand and the torch
    c = np.array([-4.9, -0.95, 0])
    hand = lambda P: smin(ell(P, (c[0], c[1], 38.35), (0.58, 0.52, 0.66)), np.minimum.reduce([cone(P, (c[0] - 0.45, c[1] - 0.42, 37.98 + i * 0.27), (c[0] + 0.42, c[1] - 0.52, 38.04 + i * 0.27), 0.17, 0.14) for i in range(4)]), 0.08)
    k.put(k.solid(hand, (c[0] - 1, c[1] - 1, 37.4), (c[0] + 1, c[1] + 1, 39.3), 0.05, 0.6), "#76a893", "stone", tint=patina, tol=0.2)
    k.lathe([(36.6, 0.0), (36.7, 0.22), (37.2, 0.26), (39.2, 0.36), (39.9, 0.62), (40.2, 0.75), (40.7, 1.25), (40.95, 1.72), (41.1, 1.78), (41.2, 1.78), (41.2, 1.0)], (c[0], c[1], 0), "#76a893", "stone", "Z", 32)
    k.lathe([(41.2, 0.95), (41.8, 0.85), (42.2, 1.05), (42.35, 1.05), (42.4, 0.6)], (c[0], c[1], 0), "#7fb09b", "stone", "Z", 28)
    for i in range(20):
        a = TAU * i / 20
        k.bar((c[0] + 1.66 * math.cos(a), c[1] + 1.66 * math.sin(a), 41.2), (c[0] + 1.66 * math.cos(a), c[1] + 1.66 * math.sin(a), 42.0), 0.04, "#7fb09b", "stone", 6)
    k.tube([(c[0] + 1.66 * math.cos(a), c[1] + 1.66 * math.sin(a), 42.0) for a in np.linspace(0, TAU, 33)], 0.05, "#7fb09b", "stone", 6, False)

    def flame(P):
        z = P[:, 2] - 42.3
        q = P[:, :2] - c[:2] - np.column_stack([0.18 * np.sin(z * 1.3), 0.12 * np.sin(z * 1.7 + 1)]) * np.clip(z / 3, 0, 1)[:, None]
        r = 1.02 * np.sin(np.clip((z + 0.5) / 4.4, 0, 1) * math.pi) ** 0.8 * (1.15 - 0.22 * z)
        t = np.arctan2(q[:, 1], q[:, 0])
        return (np.hypot(*q.T) - r * (1 + 0.16 * np.sin(5 * t + z * 1.9)) + 0.02) * 0.6
    k.put(k.solid(flame, (c[0] - 1.7, c[1] - 1.7, 42.2), (c[0] + 1.7, c[1] + 1.7, 46.4), 0.07, 0.6), "#d9a83a", "steel", tol=0.2)
    # her feet, the broken chain
    for x, y in ((1.7, -4.9), (-2.4, -4.2)):
        k.put(k.solid(lambda P: smin(ell(P, (x, y, 0.42), (0.75, 1.35, 0.48)), ell(P, (x, y - 0.9, 0.28), (0.62, 0.55, 0.26)), 0.2), (x - 1, y - 1.8, 0), (x + 1, y + 1.6, 1.1), 0.09), "#76a893", "stone", tint=patina, tol=0.2)
    k.at = Matrix.Identity(4)
    k.dress(0, GR)
    return k.done("statue_of_liberty", 3.0)


MODELS = {n: globals()[n] for n in ("haunted_manor", "castle", "wizard_tower", "mushroom_house", "statue_of_liberty")}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
