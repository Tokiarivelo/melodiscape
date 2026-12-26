"""The shops of a real town at real size (bpy 5).

    ~/.venvs/bpy/bin/python scripts/blender/build_shops.py --out <scratch> [--only shop_burger,...]

Metres, Z up, the front looks at -Y. Every brand is invented (BIG SUNNY, AURORA, GREENMART, KOBAN 24, LUMEN, VOLTA): a real chain's name, colours or
sign are trade marks and never belong in this repository. Subjects: a drive-through burger restaurant of the American roadside, a
petrol station with its canopy, a supermarket with its car park, a Japanese convenience store, a 1930s cinema with its marquee, a car
showroom, a corner bookshop with a café terrace, a covered market hall of cast iron.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from quarter_kit import GREENS, IRON, LINE, Quarter, louvres  # noqa: E402


def _sun_burger(k, x, y, z, r) -> None:
    """The mark of BIG SUNNY: a smiling burger whose top bun is a rising sun."""
    for i in range(9):
        a = math.pi * i / 8
        k.quads([[(x + r * 1.08 * math.cos(a + 0.12), y - 0.05, z + 0.12 * r + r * 1.08 * math.sin(a + 0.12)), (x + r * 1.42 * math.cos(a), y - 0.05, z + 0.12 * r + r * 1.42 * math.sin(a)), (x + r * 1.08 * math.cos(a - 0.12), y - 0.05, z + 0.12 * r + r * 1.08 * math.sin(a - 0.12)), (x + r * 1.08 * math.cos(a - 0.12), y - 0.05, z + 0.12 * r + r * 1.08 * math.sin(a - 0.12))][::-1]], "#ffb52e", "paint")
    n = 18
    t = np.linspace(0, math.pi, n + 1)
    top = [(x + r * math.cos(v), z + 0.12 * r + r * 0.92 * math.sin(v)) for v in t]
    for p, q in zip(top, top[1:]):
        k.quads([[(q[0], y - 0.07, z + 0.12 * r), (p[0], y - 0.07, z + 0.12 * r), (p[0], y - 0.07, p[1]), (q[0], y - 0.07, q[1])]], "#f0a030", "paint")
    k.block(x - r * 1.06, x + r * 1.06, y - 0.08, y, z - 0.06 * r, z + 0.12 * r, "#6fae3a", "paint")
    k.block(x - r, x + r, y - 0.08, y, z - 0.30 * r, z - 0.06 * r, "#7a3b1e", "paint")
    k.block(x - r * 0.96, x + r * 0.96, y - 0.07, y, z - 0.62 * r, z - 0.30 * r, "#f0a030", "paint")
    for s in (-1, 1):
        k.disc(x + s * r * 0.34, y - 0.07, z + r * 0.52, r * 0.1, "#3a2010")
    m = np.linspace(math.pi * 1.15, math.pi * 1.85, 9)
    k.tube([(x + r * 0.42 * math.cos(v), y - 0.09, z + r * 0.50 + r * 0.3 * math.sin(v)) for v in m], r * 0.035, "#3a2010", "paint", 6)


def shop_burger():
    """BIG SUNNY, a drive-through: a low box of warm timber and white panels under a red roof band, glass front with tables, a tower with
    the sign, a lane round the back with its menu board and window, parasols, car park."""
    k = Quarter(301)
    k.yard(-15, 15, -9.0, 15.5)
    X0, X1, D, H = -9.0, 6.0, 10.5, 4.3
    RED, CREAM = "#b3261e", "#e9e3d6"

    def f(length, side):
        if side in "fr":
            m = length if side == "f" else 5.2
            k.wall(length, 0, 0.55, [], "#8a5a3a", "batten", 0.14)
            k.glazed(m - 0.5, 0.55, 3.0, 1.55, "#2f3133", rooms=2, x0=0.25, mid=(2.3,))
            k.wall(length, 3.0, H, [], CREAM, "paint", 0.12)
            if side == "r":
                k.block(m, length, 0.0, 0.15, 0, 3.0, "#8a5a3a", "batten", "Yz")
                k.block(m + 1.2, m + 3.0, -0.35, 0.1, 1.0, 2.2, "#2f3133", "paint")  # the collection window
                k.pane_flat([(m + 1.3, -0.36, 1.1), (m + 2.9, -0.36, 1.1), (m + 2.9, -0.36, 2.1), (m + 1.3, -0.36, 2.1)], "#1a1f21", 1, 0.02, 0.98, 0.02, 2)
                k.awning(m + 0.9, m + 3.3, 2.75, 1.5, 0.45, (RED, "#f3b72e"))
        else:
            k.wall(length, 0, H, [(1.0, 2.1, 0.05, 2.3)] if side == "b" else [], CREAM, "paint", 0.14)
            if side == "b":
                k.door(1.0, 2.1, 0.05, 2.3, "#6d6f70", y=0.14)
            k.block(0, length, -0.03, 0, 0, 0.9, "#8a5a3a", "batten", "Y")
        k.block(-0.35, length + 0.35, -0.35, 0.05, H - 0.15, H + 0.85, RED, "paint")
        k.block(-0.37, length + 0.37, -0.37, 0.0, H - 0.02, H + 0.08, "#f3b72e", "lamp")
        k.quads([[(0, 0, H - 0.15), (length, 0, H - 0.15), (length, -0.35, H - 0.15), (0, -0.35, H - 0.15)][::-1]], "#d9d4c8", "paint")

    k.around(X0, X1, 0, D, f)
    k.flat_roof(X0, X1, 0, D, H + 0.2, 0.5, CREAM, "paint", coping=RED, units=3)
    k.vents(X0 + 2, X1 - 2, 3, 9, H + 0.25, 5)
    # the front: door, letters, the tower
    k.on(X0, 0, 0, lambda: (k.slide_door(5.6, 7.6, 2.35, 0.02), k.text("BIG SUNNY", 10.4, -0.37, H + 0.40, 0.62, "#ffd35a", "lamp", 0.07)))
    k.block(X0 + 0.6, X0 + 4.0, -0.55, 0.9, 0.05, 7.1, "#8a5a3a", "batten", "z")
    k.block(X0 + 0.5, X0 + 4.1, -0.65, 1.0, 7.1, 7.3, RED, "paint")
    k.on(X0 + 2.3, -0.56, 0, lambda: _sun_burger(k, 0, 0, 5.4, 1.05))
    k.on(X0 + 0.6, -0.55, 0, lambda: k.window(0.5, 2.9, 0.6, 3.0, y=-0.02, cols=2, floor=0.05, high=3))
    # terrace with parasols
    k.paving(X0 - 0.3, X1 + 0.3, -4.0, 0.0, 0.06, "#b3a794", 0.8)
    for i, x in enumerate((-3.6, -0.6, 2.4, 5.0)):
        k.lathe([(0, 0.2), (0.05, 0.2), (0.08, 0.03), (2.35, 0.025)], (x, -2.4, 0.06), "#c9c7c0", "paint", "Z", 12)
        a = np.arange(8) * math.tau / 8
        for u in range(8):
            c = (RED, "#f6f0e0")[u % 2]
            p, q = (x + 1.35 * math.cos(a[u]), -2.4 + 1.35 * math.sin(a[u]), 2.12), (x + 1.35 * math.cos(a[u] + math.tau / 8), -2.4 + 1.35 * math.sin(a[u] + math.tau / 8), 2.12)
            k.quads([[p, q, (x, -2.4, 2.55), (x, -2.4, 2.55)], [q, p, (x, -2.4, 2.54), (x, -2.4, 2.54)]], c, "cloth")
        k.lathe([(0.7, 0.0), (0.7, 0.48), (0.74, 0.48), (0.74, 0.0)], (x, -2.4, 0.06), "#e8e4da", "paint", "Z", 18)
        for s in range(4):
            t = s * math.pi / 2 + 0.7
            k.lathe([(0, 0.05), (0.42, 0.04), (0.43, 0.19), (0.47, 0.19), (0.47, 0)], (x + 0.85 * math.cos(t), -2.4 + 0.85 * math.sin(t), 0.06), ("#f3b72e", RED)[s % 2], "paint", "Z", 12)
    # the lane: arrows, menu board, bollards
    for y in (-3, 3, 9):
        k.quads([[(8.2, y, 0.06), (8.5, y, 0.06), (8.5, y + 1.6, 0.06), (8.2, y + 1.6, 0.06)], [(7.8, y + 1.6, 0.06), (8.9, y + 1.6, 0.06), (8.35, y + 2.5, 0.06), (8.35, y + 2.5, 0.06)]], LINE, "paint")
    k.block(X1 + 0.5, X1 + 0.8, 11.0, 13.6, 0.9, 2.6, "#26282a", "paint")
    k.on(X1 + 0.81, 11.1, 90, lambda: [k.block(0.1 + i * 0.8, 0.8 + i * 0.8, -0.03, 0, 1.0 + j * 0.5, 1.4 + j * 0.5, ("#f3b72e", "#c8452f", "#e8e2d2", "#6fae3a")[(i + j) % 4], "lamp") for i in range(3) for j in range(3)])
    k.on(8.4, 6.0, 90, lambda: k.car("#c9a23a"), 0.055)
    k.on(8.4, 0.4, 90, lambda: k.car("#2f4a66"), 0.055)
    k.bays(-14.6, -6.3, 7, 90, cars=0.7, seed=2)
    k.hedge(-15, -9.6, 1.0, 2.0, 0.9)
    for x, y in ((-12.6, 5.5), (-12.4, 11.0), (12.6, 12.5)):
        k.tree(x, y, 0.05, 5.6, 1.7, leaves=520)
    k.bin(-10.2, 9.0), k.bin(-10.2, 9.9, color="#7a5a30")

    def face():
        k.block(0.08, 3.52, -0.02, 0, 0.08, 3.12, RED, "paint", "Y")
        _sun_burger(k, 1.8, -0.03, 1.75, 0.85)
        k.text("DRIVE IN", 1.8, -0.03, 0.5, 0.42, "#ffd35a", "lamp", 0.04)

    k.mast_sign(12.4, -7.4, 7.2, 3.6, 3.2, face, "#c9c7c0", 1, 0.2)
    return k.end("shop_burger")


def shop_petrol():
    """AURORA, a petrol station: a flat canopy lit from below on four round posts, four pumps on their islands, a shop with a glass front,
    an air and water bay, a price totem."""
    k = Quarter(307)
    k.yard(-13, 13, -10, 11)
    TEAL, ORANGE, W = "#13576b", "#e8873a", "#eceae4"
    # canopy
    x0, x1, y0, y1, z = -9.6, 6.6, -8.6, 1.2, 5.0
    k.block(x0, x1, y0, y1, z, z + 0.9, W, "paint", "z")
    k.quads([[(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)]], "#dfe0dc", "paint")
    for a in ((x0 - 0.04, x1 + 0.04, y0 - 0.04, y0), (x0 - 0.04, x1 + 0.04, y1, y1 + 0.04), (x0 - 0.04, x0, y0, y1), (x1, x1 + 0.04, y0, y1)):
        k.block(*a, z + 0.18, z + 0.5, TEAL, "paint")
        k.block(a[0] - 0.01, a[1] + 0.01, a[2] - 0.01, a[3] + 0.01, z + 0.5, z + 0.58, ORANGE, "lamp")
    k.text("AURORA", (x0 + x1) / 2, y0 - 0.05, z + 0.34, 0.42, W, "paint", 0.05)
    for i in range(5):
        for j in range(3):
            x, y = x0 + 1.6 + i * 3.25, y0 + 1.6 + j * 3.3
            k.block(x - 0.35, x + 0.35, y - 0.35, y + 0.35, z - 0.04, z + 0.01, "#fff6e4", "lamp", "Z")
    for x in (-6.4, 3.4):
        for y in (-6.6, -0.8):
            k.lathe([(0.0, 0.3), (0.5, 0.3), (0.52, 0.2), (z, 0.2)], (x, y, 0.05), W, "paint", "Z", 18)
            k.lathe([(0.9, 0.205), (1.5, 0.205)], (x, y, 0.05), ORANGE, "paint", "Z", 18)
    # islands and pumps
    for x in (-6.4, 3.4):
        k.block(x - 0.65, x + 0.65, -6.9, -0.5, 0.05, 0.22, "#c9c6bd", "stone", "z")
        for y in (-5.2, -2.2):
            k.box((x, y, 1.0), (0.6, 0.95, 1.6), W, "paint", 0.05)
            k.box((x, y, 1.98), (0.64, 1.0, 0.42), TEAL, "paint", 0.04)
            for s in (-1, 1):
                k.on(x + s * 0.31, y - s * 0.4, 90 * s, lambda: (k.block(0.12, 0.68, -0.012, 0, 1.15, 1.5, "#101418", "screen", "Y"), k.block(0.12, 0.68, -0.012, 0, 0.35, 0.55, ORANGE, "paint", "Y")), 0.05)
                for i, c in enumerate(("#2a2c2e", "#3f8a4a", "#c8452f")):  # nozzles and hoses
                    yy = y - 0.5 * s
                    xx = x - 0.18 + i * 0.18
                    k.box((xx, yy - 0.05 * s, 1.15), (0.07, 0.12, 0.26), c, "rubber", 0.02)
                    k.tube([(xx, yy - 0.06 * s, 1.0), (xx, yy - 0.26 * s, 0.55), (xx, yy - 0.18 * s, 0.35), (xx, yy - 0.02 * s, 0.7)], 0.02, "#1b1c1e", "rubber", 6)
        k.bin(x, -3.7, 0.22, "#6d7276", 0.7)
    # shop
    X0, X1, Y0, Y1, H = -8.6, 6.0, 4.2, 10.4, 3.7

    def f(length, side):
        if side == "f":
            k.wall(length, 0, 0.45, [(9.4, 11.4, 0, 0.45)], "#7d8488", "stone", 0.12)
            k.glazed(length - 0.4, 0.45, 2.75, 1.5, "#2f3336", rooms=3, x0=0.2)
            k.wall(length, 2.75, H, [], W, "paint", 0.12)
            k.slide_door(9.4, 11.4, 2.3, 0.02)
            k.block(0, length, -0.06, 0, 2.85, 3.45, TEAL, "paint", "Y")
            k.text("SHOP & CAFE", 4.2, -0.07, 3.15, 0.4, W, "lamp", 0.04)
        else:
            k.wall(length, 0, H, [(1, 2, 0.05, 2.2)] if side == "b" else [], W, "paint", 0.14)
            if side == "b":
                k.door(1, 2, 0.05, 2.2, "#6d6f70", y=0.14)
            k.block(0, length, -0.02, 0, 0.0, 0.5, "#7d8488", "stone", "Y")

    k.around(X0, X1, Y0, Y1, f)
    k.flat_roof(X0, X1, Y0, Y1, H, 0.45, W, "paint", coping=TEAL, units=2)
    k.paving(X0 - 0.2, X1 + 0.2, 2.6, Y0, 0.05, "#a8a59d", 0.9)
    for i in range(3):  # gas bottles, logs, plants before the panes
        k.lathe([(0, 0.15), (0.45, 0.15), (0.55, 0.06), (0.62, 0.05), (0.62, 0)], (X0 + 0.8 + i * 0.36, Y0 - 0.35, 0.1), ("#c8452f", "#3f7fb0", "#c8452f")[i], "paint", "Z", 12)
    k.box((-3.4, Y0 - 0.35, 0.5), (1.6, 0.5, 0.85), "#9c7248", "wood", 0.02)
    # air, water, bay lines, cars
    k.box((10.6, 8.6, 0.75), (0.5, 0.4, 1.4), ORANGE, "paint", 0.04)
    k.tube([(10.6, 8.38, 1.0), (10.6, 8.1, 0.5), (10.3, 8.0, 0.2), (10.1, 8.3, 0.35), (10.4, 8.4, 0.8)], 0.02, "#1b1c1e", "rubber", 6)
    k.on(-3.9, -3.7, 90, lambda: k.car("#8a2a24"), 0.055)
    k.on(5.9, -5.0, 90, lambda: k.car("#e4e2dc"), 0.055)
    k.on(9.6, 4.6, 90, lambda: k.car("#3f6b5a"), 0.055)
    k.hedge(-13, -9.6, 9.6, 10.8, 1.1)
    k.tree(-11.4, 6.6, 0.05, 5.8, 1.7, leaves=520)

    def face():
        k.block(0.06, 1.94, -0.02, 0, 4.15, 5.9, TEAL, "paint", "Y")
        k.disc(1.0, -0.03, 5.05, 0.6, ORANGE)
        k.disc(1.0, -0.075, 4.92, 0.42, "#f6c98a")
        for i, (n, p) in enumerate((("SP95", "1.78"), ("SP98", "1.85"), ("GAZOLE", "1.71"), ("ELEC", "0.45"))):
            z = 3.55 - i * 0.92
            k.block(0.06, 1.94, -0.02, 0, z - 0.36, z + 0.40, "#17191b", "paint", "Y")
            k.text(n, 0.52, -0.03, z, 0.17, W)
            k.text(p, 1.42, -0.03, z, 0.32, "#ffb45a", "lamp", 0.02)

    k.mast_sign(10.6, -8.2, 0.35, 2.0, 6.0, face, "#c9c7c0", 2, 0.1)
    return k.end("shop_petrol")


def shop_market():
    """GREENMART, a supermarket: a long low hall of ribbed metal and larch with a glazed porch, trolley shelters, a car park under trees."""
    k = Quarter(311)
    k.yard(-22, 22, -20, 22.4)
    X0, X1, D, H = -20.0, 20.0, 21.0, 6.4
    G, W = "#3f7a3a", "#d6d8d4"

    def f(length, side):
        if side == "f":
            k.wall(length, 0, 1.0, [(13, 27, 0, 1.0)], "#8b8c88", "stone", 0.14)
            k.wall(length, 4.0, H, [], W, "batten", 0.1)
            for a, b in ((0.0, 13.0), (27.0, 40.0)):
                k.glazed(b - a - 0.6, 1.0, 4.0, 1.9, "#3a3f43", rooms=4, x0=a + 0.3)
            k.glazed(14, 0.05, 5.6, 2.0, "#3a3f43", rooms=3, x0=13, mid=(2.6,), y=0.3)
            k.slide_door(17.0, 19.6, 2.5, 0.2)
            k.slide_door(20.6, 23.2, 2.5, 0.2)
        else:
            holes = [(4 + i * 7, 7.4 + i * 7, 0.05, 3.6) for i in range(3)] if side == "b" else []
            k.wall(length, 0, 1.0, [(a, b, 0.05, 1.0) for a, b, _, _ in holes], "#8b8c88", "stone", 0.14)
            k.wall(length, 1.0, H, [(a, b, 1.0, d) for a, b, _, d in holes], W, "batten", 0.12)
            for h in holes:
                k.garage(*h, "#a9adab", y=0.12, boards=12)

    k.around(X0, X1, 0, D, f)
    k.roof(X0, X1, 0, D, H, 0.4, 0.25, W, "#8d8f8b", "paint", 5, 14)
    # the porch: a timber roof on slanted posts, the sign
    k.block(-9.5, 9.5, -4.2, 0.6, 5.3, 5.75, "#a9794c", "board")
    for x in (-8.6, -4.3, 4.3, 8.6):
        k.bar((x, -3.6, 0.05), (x + 0.5, -2.6, 5.35), 0.12, "#a9794c", "wood", 10)
    k.block(-7.4, 7.4, -3.4, -3.1, 5.75, 7.7, G, "paint")
    k.text("GREENMART", 0, -3.41, 6.75, 1.25, "#f4f2e6", "lamp", 0.1)
    k.on(7.4, -3.1, 180, lambda: k.text("GREENMART", 7.4, 0, 6.75, 1.25, "#f4f2e6", "paint", 0.05))
    k.paving(-20, 20, -5.0, 0.2, 0.06, "#aba79d", 1.0)
    for i in range(3):  # fruit and flowers on trestles
        for s in (-1, 1):
            x = s * (11.0 + i * 2.6)
            k.box((x, -1.3, 0.5), (2.2, 0.9, 0.9), "#8a6a45", "wood", 0.02)
            for j in range(4):
                k.clump((x - 0.8 + j * 0.53, -1.3, 1.05), (0.24, 0.4, 0.14), 26, 0.12, (("#d9702b", "#e58a3a"), ("#c8352b", "#a9282a"), ("#7fa83a", "#5d8a30"), ("#e3c33f", "#d6a92f"))[(i + j) % 4], "small", -0.4)
    for x in (-15.0, 15.0):  # trolleys in their shelter
        k.block(x - 1.4, x + 1.4, -13.4, -9.4, 2.3, 2.38, "#8fa6ac", "glass")
        for a in (-1.4, 1.4):
            for y in (-13.3, -9.5):
                k.bar((x + a, y, 0.05), (x + a, y, 2.35), 0.04, "#3a3f43", "steel", 8)
            k.bar((x + a, -13.3, 0.8), (x + a, -9.5, 0.8), 0.03, "#3a3f43", "steel", 6)
        for i in range(8):
            for a in (-0.6, 0.6):
                y = -12.9 + i * 0.38
                k.box((x + a, y, 0.75), (0.5, 0.3, 0.42), "#b9bdbf", "steel", 0.02)
                k.bar((x + a - 0.28, y - 0.2, 1.05), (x + a + 0.28, y - 0.2, 1.05), 0.022, G, "paint", 6)
                for q in (-0.2, 0.2):
                    k.bar((x + a + q, y, 0.55), (x + a + q, y, 0.1), 0.015, "#8c9092", "steel", 5)
    for row, (y, turn) in enumerate(((-17.2, 90), (-11.2, -90))):
        k.bays(-12.6, y, 10, turn, cars=0.72, seed=3 + row)
    k.lawn(-22, 22, -14.6, -13.8)
    for x in (-19.8, -9.4, -3.0, 3.4, 9.8, 19.8):
        k.tree(x, -14.2, 0.05, 5.8, 1.6, leaves=420)

    def face():
        k.block(0.06, 2.94, -0.02, 0, 0.06, 2.94, G, "paint", "Y")
        k.disc(1.5, -0.03, 1.75, 0.8, "#f4f2e6")
        k.quads([[(1.5 + 0.55 * math.cos(a), -0.08, 1.75 + 0.55 * math.sin(a) * 0.6 + 0.1 * math.cos(a)) for a in t] for t in ((3.14, 4.2, 5.3, 0.0), (0.0, 1.0, 2.1, 3.14))], "#5d9a3a", "leaf")
        k.text("GREENMART", 1.5, -0.03, 0.45, 0.3, "#f4f2e6", "lamp", 0.03)

    k.mast_sign(20.0, -18.6, 6.2, 3.0, 3.0, face, "#c9c7c0", 1, 0.17)
    return k.end("shop_market")


def shop_konbini():
    """KOBAN 24, a Japanese convenience store under two floors of flats: striped sign box lit all round, full glass front with magazine
    racks, bins, a bench, vending machines, the flats' gallery, air conditioners, a water tank, wires' pole."""
    k = Quarter(313)
    W, D, Z, S = 13.0, 11.0, 3.7, 2.9
    k.yard(-W / 2 - 1.2, W / 2 + 1.2, -5.6, D + 0.6)
    TILE, BLUE, RED = "#cfc8ba", "#1f5fa8", "#d6402f"
    top = Z + 2 * S

    def f(length, side):
        if side == "f":
            k.wall(length, 0, 0.5, [(8.4, 10.6, 0, 0.5)], "#6d7276", "stone", 0.12)
            k.glazed(length - 0.5, 0.5, 2.65, 1.6, "#dfe1de", rooms=2, x0=0.25, y=0.1)
            k.slide_door(8.4, 10.6, 2.3, 0.0, "#dfe1de")
            k.wall(length, 2.65, Z, [], TILE, "stone", 0.12)
            for i, c in enumerate(("#f4f3ee", RED, "#f4f3ee", BLUE)):
                k.block(-0.12, length + 0.12, -0.32, 0.02, 2.7 + i * 0.24, 2.7 + (i + 1) * 0.24, c, "lamp" if i % 2 == 0 else "paint")
            k.block(3.6, 9.4, -0.36, -0.3, 2.74, 3.62, "#f4f3ee", "lamp")
            k.text("KOBAN 24", 6.5, -0.37, 3.18, 0.52, BLUE, "paint", 0.03)
            k.rows(length, Z, 2, S, 4, 1.9, 2.1, TILE, "stone", 0.1, 0.16, lambda q, i, j: k.window(*q, y=0.16, cols=2, frame="#b9bcbc", glass="#1c2022", floor=q[2] - 0.1, high=S))
            for j in range(2):
                k.balcony(0.2, length - 0.2, Z + j * S + 0.02, 1.05, "bars", "#c9c4b8", "#dedcd4")
                for i in range(4):
                    k.ac(1.0 + i * 3.25, -0.75, Z + j * S + 0.1, 0)
        elif side == "b":
            k.rows(length, 0, 1, Z, 3, 1.0, 0.7, TILE, "stone", 1.6, 0.14)
            k.rows(length, Z, 2, S, 4, 0.95, 2.05, TILE, "stone", 0.05, 0.14, lambda q, i, j: k.door(*q, ("#5b7a86", "#7d5a48")[j % 2], y=0.14))
            for j in range(2):
                k.balcony(0, length, Z + j * S, 1.2, "bars", "#c9c4b8", "#8d9294")
        else:
            k.rows(length, 0, 1, Z, 2, 1.2, 0.6, TILE, "stone", 2.0, 0.14, lambda q, i, j: k.window(*q, y=0.14, frame="#dfe1de", glass="#1c2022"))
            k.rows(length, Z, 2, S, 2, 1.0, 1.1, TILE, "stone", 1.0, 0.14)
            for i, c in enumerate(("#f4f3ee", RED, "#f4f3ee", BLUE)):
                k.block(0, length * 0.55 if side == "r" else length, -0.3, 0.0, 2.7 + i * 0.24, 2.7 + (i + 1) * 0.24, c, "lamp" if i % 2 == 0 else "paint") if side == "r" else k.block(length * 0.45, length, -0.3, 0.0, 2.7 + i * 0.24, 2.7 + (i + 1) * 0.24, c, "lamp" if i % 2 == 0 else "paint")
            k.pipe_down(length - 0.4 if side == "r" else 0.4, -0.08, 0, top, "#b9b6ad")

    k.around(-W / 2, W / 2, 0, D, f)
    k.flat_roof(-W / 2, W / 2, 0, D, top, 0.6, TILE, "stone", coping="#b3afa4", units=1)
    k.box((3.6, 7.8, top + 1.7), (2.0, 1.6, 1.5), "#d9dad6", "paint", 0.05)  # the water tank on its frame
    for a in (-0.8, 0.8):
        for b in (-0.6, 0.6):
            k.bar((3.6 + a, 7.8 + b, top), (3.6 + a, 7.8 + b, top + 1.0), 0.05, "#8d9294", "steel", 6)
    for i, x in enumerate((-5.6, -4.5)):  # vending machines
        k.box((x, -0.75, 0.97), (1.0, 0.75, 1.83), (RED, BLUE)[i], "paint", 0.03)
        k.block(x - 0.42, x + 0.42, -1.14, -1.12, 1.0, 1.75, "#eef3f2", "lamp", "Y")
        for j in range(3):
            for m in range(6):
                k.lathe([(0, 0.05), (0.17, 0.05), (0.2, 0.02), (0.2, 0)], (x - 0.34 + m * 0.136, -1.16, 1.04 + j * 0.24), ("#c8452f", "#3f8a4a", "#d9a32b", "#3f7fb0", "#8a5a3a")[(m + j * 2) % 5], "paint", "Z", 8)
        k.block(x - 0.35, x + 0.35, -1.135, -1.12, 0.3, 0.55, "#17191b", "paint", "Y")
    for i, c in enumerate(("#4a7f55", "#3f7fb0", "#c9a23a")):
        k.bin(-3.3 + i * 0.7, -0.6, 0.05, c, 0.85)
    k.shelves(-W / 2 + 0.6, 1.6, 0.55, 0.1, 1.45, 3)  # magazines behind the pane
    k.bays(-6.4, -3.6, 5, 90, 2.5, 4.0, 0.0)
    k.on(0.0, -3.4, 90, lambda: k.car("#e4e2dc"), 0.055)
    k.lathe([(0, 0.16), (9.6, 0.11), (9.6, 0)], (W / 2 + 0.7, D, 0), "#a5a39c", "stone", "Z", 12)  # concrete pole, its transformer
    k.lathe([(0, 0.0), (0, 0.24), (0.8, 0.24), (0.85, 0)], (W / 2 + 0.7, D - 0.4, 7.0), "#8f9698", "steel", "Z", 14)
    for z in (8.2, 9.0):
        k.box((W / 2 + 0.7, D, z), (1.7, 0.09, 0.09), "#8d9294", "steel", 0.01)

    def face():
        k.block(0.05, 1.45, -0.02, 0, 0.05, 1.95, "#f4f3ee", "lamp", "Y")
        k.block(0.05, 1.45, -0.03, 0, 0.05, 0.5, BLUE, "paint", "Y")
        k.text("24", 0.75, -0.04, 1.2, 0.8, RED, "paint", 0.03)

    k.mast_sign(-W / 2 - 0.4, -4.8, 4.2, 1.5, 2.0, face, "#dedcd4", 1, 0.09)
    return k.end("shop_konbini")


def shop_cinema():
    """LUMEN, a picture palace of the 1930s: a curved tower of ribs and neon over a wide marquee with its bulbs and letters, a box office
    between brass doors, posters in lit frames, brick flanks with buttresses."""
    k = Quarter(317)
    W, D, H = 20.0, 30.0, 13.0
    CREAM, RED, BRICK = "#e2d8c2", "#a3271f", "#8a4a38"

    def f(length, side):
        if side == "f":
            holes = [(0.9 + i * 2.35, 2.75 + i * 2.35, 0.05, 2.6) for i in range(3)] + [(12.4 + i * 2.35, 14.25 + i * 2.35, 0.05, 2.6) for i in range(3)]
            k.wall(length, 0, 4.0, [*holes, (8.7, 11.3, 0.9, 2.6)], "#3a3330", "stone", 0.3)
            for h in holes:
                k.door(*h, "#8a6a35", y=0.3, glazed=0.75)
            k.window(8.7, 11.3, 0.9, 2.6, y=0.3, cols=3, frame="#c9a25a", floor=0, high=3)
            k.block(8.4, 11.6, -0.25, 0.05, 0.0, 0.9, RED, "stone")
            k.wall(length, 4.0, H, [], CREAM, "stone", 0.2)
            for i in range(5):  # stepped ribs on both sides of the tower
                for s in (-1, 1):
                    x = length / 2 + s * (4.2 + i * 1.25)
                    k.block(x - 0.3, x + 0.3, -0.3 + i * 0.03, 0, 5.4, H + 1.2 - i * 0.75, CREAM, "stone", "Y")
                    k.block(x - 0.06, x + 0.06, -0.36 + i * 0.03, -0.3 + i * 0.03, 5.4, H + 0.9 - i * 0.75, ("#ff5a4a", "#ffb45a")[i % 2], "lamp")
        else:
            k.wall(length, 0, H - 1.5, [(length - 3, length - 1.6, 0.05, 2.3)] if side == "b" else [], BRICK, "brick", 0.2)
            if side == "b":
                k.door(length - 3, length - 1.6, 0.05, 2.3, "#4a4c4d", y=0.2)
            n = int(length / 5)
            for i in range(n + 1):
                x = min(max(i * length / n, 0.3), length - 0.3)
                k.block(x - 0.3, x + 0.3, -0.28, 0, 0, H - 2.2, BRICK, "brick", "Yz")
                k.block(x - 0.36, x + 0.36, -0.34, 0, H - 2.2, H - 2.0, CREAM, "stone")
            k.band(length, H - 1.7, 0.25, 0.1, CREAM, "stone")

    k.around(-W / 2, W / 2, 0, D, f)
    k.flat_roof(-W / 2, W / 2, 0.2, D, H - 1.5, 0.9, BRICK, "brick", coping=CREAM, units=3)
    k.block(-W / 2, W / 2, 0.02, 0.6, H - 1.5, H, CREAM, "stone", "z")
    k.block(-W / 2 - 0.1, W / 2 + 0.1, -0.12, 0.7, H, H + 0.25, CREAM, "stone")
    # the tower: half a cylinder of ribs
    a = np.linspace(math.pi, math.tau, 15)
    for i in range(14):
        p, q = a[i], a[i + 1]
        for r0, z0, z1, c in ((2.9, 5.2, H + 5.4, CREAM), (2.3, H + 5.4, H + 6.6, CREAM), (1.6, H + 6.6, H + 7.6, CREAM)):
            k.quads([[(r0 * math.cos(p), r0 * 0.75 * math.sin(p), z0), (r0 * math.cos(q), r0 * 0.75 * math.sin(q), z0), (r0 * math.cos(q), r0 * 0.75 * math.sin(q), z1), (r0 * math.cos(p), r0 * 0.75 * math.sin(p), z1)]], c, "stone")
            k.quads([[(r0 * math.cos(p), r0 * 0.75 * math.sin(p), z1), (r0 * math.cos(q), r0 * 0.75 * math.sin(q), z1), (0, 0.6, z1), (0, 0.6, z1)]], c, "stone")
    for r0, z0, z1 in ((2.9, 5.2, H + 5.4), (2.3, H + 5.4, H + 6.6), (1.6, H + 6.6, H + 7.6)):
        k.quads([[(r0, 0, z0), (r0, 0.6, z0), (r0, 0.6, z1), (r0, 0, z1)], [(-r0, 0.6, z0), (-r0, 0, z0), (-r0, 0, z1), (-r0, 0.6, z1)], [(r0, 0.6, z0), (-r0, 0.6, z0), (-r0, 0.6, z1), (r0, 0.6, z1)]], CREAM, "stone")
    for i in range(1, 14, 2):
        x, y = 2.93 * math.cos(a[i]), 2.93 * 0.75 * math.sin(a[i])
        k.bar((x, y, 5.6), (x, y, H + 5.2), 0.07, "#ff7a5a" if i % 4 == 1 else "#ffd08a", "lamp", 6)
    k.block(-0.55, 0.55, -3.0, -2.1, 7.0, H + 4.9, RED, "paint")
    for i, c in enumerate("LUMEN"):
        k.text(c, 0, -3.01, H + 4.0 - i * 1.75, 1.35, "#ffe2a8", "lamp", 0.08)
    # marquee
    k.block(-8.4, 8.4, -3.4, 0, 4.0, 5.4, RED, "paint")
    k.quads([[(-8.3, 0, 3.99), (8.3, 0, 3.99), (8.3, -3.3, 3.99), (-8.3, -3.3, 3.99)]], "#d9c9a0", "paint")
    for i in range(14):
        for j in range(3):
            k.dome((-7.8 + i * 1.2, -0.7 - j * 1.05, 3.98), (0.09, 0.09, 0.09), "#ffe2a8", "lamp", 8, 4, (0, 0, -1))
    k.block(-7.6, 7.6, -3.46, -3.4, 4.22, 5.18, "#fff4da", "lamp")
    k.text("THE LAST LIGHTHOUSE", 0, -3.47, 4.93, 0.3, "#26282a", "paint", 0.02)
    k.text("TONIGHT 8 PM", 0, -3.47, 4.47, 0.3, RED, "paint", 0.02)
    for i in range(45):
        for z in (4.1, 5.3):
            k.box((-8.2 + i * 0.373, -3.43, z), (0.08, 0.08, 0.08), "#ffd98a", "lamp", 0.02)
    for s in (-1, 1):
        k.block(s * 9.35 - 0.5, s * 9.35 + 0.5, -0.10, 0.0, 0.9, 2.9, "#c9a25a", "steel")
        k.block(s * 9.35 - 0.42, s * 9.35 + 0.42, -0.12, -0.1, 1.0, 2.8, ("#2f5a7a", "#8a3f2a")[s > 0], "lamp", "Y")
        k.disc(s * 9.35, -0.12, 2.1, 0.26, "#f3d48a", "lamp", 0.02)
    k.paving(-W / 2, W / 2, -4.4, 0.3, 0.03, "#7d6f66", 0.7)
    return k.end("shop_cinema")


def shop_cars():
    """VOLTA, a car showroom: a tall glass box with a floating white roof and a blade of steel, cars on turntables inside and on the
    forecourt, workshop doors at the side."""
    k = Quarter(331)
    k.yard(-15, 15, -11, 18.2)
    X0, X1, D, H = -14.0, 14.0, 17.0, 6.6
    W, DARK = "#e8e9e7", "#2b2f33"

    def f(length, side):
        g = {"f": 20.0, "r": 9.0}.get(side, 0)
        if side == "f":
            k.glazed(g, 0.1, H - 0.5, 2.5, DARK, rooms=3, x0=8.0, mid=(3.0,))
            k.slide_door(17.0, 19.4, 2.5, 0.02)
            holes = [(0.7, 3.7, 0.05, 3.6), (4.3, 7.3, 0.05, 3.6)]
            k.wall(8.0, 0, H, holes, "#7c8387", "batten", 0.15)
            for h in holes:
                k.garage(*h, "#c9cccb", y=0.15, boards=7)
        elif side == "r":
            k.glazed(g, 0.1, H - 0.5, 2.5, DARK, rooms=2, x0=0.0, mid=(3.0,))
            k.block(g, length, 0, 0.15, 0, H, "#7c8387", "batten", "Yz")
        else:
            k.wall(length, 0, H, [(2 + i * 4, 4.6 + i * 4, 3.6, 4.7) for i in range(int(length / 4) - 1)], "#7c8387", "batten", 0.15)
            for i in range(int(length / 4) - 1):
                k.window(2 + i * 4, 4.6 + i * 4, 3.6, 4.7, y=0.15, cols=2)

    k.around(X0, X1, 0, D, f)
    k.block(X0 + 6.5, X1 + 1.6, -2.4, D * 0.62, H - 0.5, H + 0.25, W, "paint", "z")
    k.quads([[(X0 + 6.5, D * 0.62, H - 0.5), (X1 + 1.6, D * 0.62, H - 0.5), (X1 + 1.6, -2.4, H - 0.5), (X0 + 6.5, -2.4, H - 0.5)]], "#d8d9d6", "paint")
    k.quads([[(X0 + 6.5, -2.4, H + 0.25), (X1 + 1.6, -2.4, H + 0.25), (X1 + 1.6, D * 0.62, H + 0.25), (X0 + 6.5, D * 0.62, H + 0.25)]], "#a9aaa6", "stone")
    k.roof(X0, X1, 0.02, D, H, 0.3, 0.2, "#7c8387", "#8d8f8b", "paint", 3, 8)
    for i in range(6):
        k.dome((X0 + 9 + i * 3.4, -1.3, H - 0.5), (0.13, 0.13, 0.05), "#fff1d6", "lamp", 10, 3, (0, 0, -1))
    k.text("VOLTA", X0 + 16.0, -2.42, H - 0.13, 0.55, "#2f6fb0", "lamp", 0.08)
    k.block(X0 + 7.2, X0 + 7.8, -3.0, 0.2, 0.05, 10.2, "#b9bec2", "steel")  # the blade
    for i, c in enumerate("VOLTA"):
        k.text(c, X0 + 7.5, -3.02, 9.4 - i * 0.95, 0.42, "#2f6fb0", "lamp", 0.05)
    for i, (x, y, t, c) in enumerate(((-3.2, 4.0, 35, "#c8352b"), (3.0, 4.6, 120, "#e4e2dc"), (9.4, 4.2, 60, "#2f4a66"))):  # on their turntables, seen through the glass
        k.lathe([(0.05, 2.7), (0.22, 2.7), (0.22, 0)], (x, y, 0), W, "paint", "Z", 32)
        k.on(x, y, t, lambda c=c: k.car(c), 0.22)
    k.block(X0 + 8, X1, 0.2, 9, 0.0, 0.05, "#c9c7c0", "stone", "z")
    for i in range(8):
        k.on(-12.6 + i * 3.4, -8.2, 62, lambda i=i: k.car(("#c9a23a", "#26292c", "#8a2a24", "#b8bcc0", "#3f6b5a", "#e4e2dc", "#2f4a66", "#7a3f5a")[i]), 0.055)
    for x in (-14.2, -7.0, 0.2, 7.4, 14.4):  # banners
        k.lathe([(0, 0.05), (6.0, 0.035), (6.0, 0)], (x, -10.5, 0.05), "#d9dad6", "paint", "Z", 8)
        s = [(x + 0.04, -10.5, 3.0), (x + 0.95, -10.42, 3.0), (x + 0.95, -10.42, 5.9), (x + 0.04, -10.5, 5.9)]
        k.quads([s, s[::-1]], "#2f6fb0", "cloth")
    return k.end("shop_cars")


def shop_books():
    """A corner house of the old centre: PAGE & PLUME, books below and a café terrace, three floors of warm render with grey shutters,
    flower boxes, a slate hip roof with dormers."""
    k = Quarter(337)
    W, D, Z, S = 12.5, 11.0, 3.9, 3.0
    WALL, TRIM, SH = "#d6b48a", "#e7dcc6", "#6f8791"
    top = Z + 3 * S

    def f(length, side):
        if side in "fr":
            k.wall(length, 0, Z, [(0.5, length - 0.5, 0, Z - 0.25)], TRIM, "stone", 0.35)
            m = length / 2
            for i, (a, b) in enumerate(((0.5, m - 0.15), (m + 0.15, length - 0.5))):
                k.shop(a, b, Z - 0.3, "#234a43", (("BOOKS", "PAGE & PLUME") if side == "f" else ("MAPS", "TEA ROOM"))[i], door="rl"[i], awn=("#234a43", "#efe7d4") if side == "f" and i else None)
        else:
            k.rows(length, 0, 1, Z, 3, 1.0, 1.4, WALL, "stone", 1.2, 0.2)

        def win(q, i, j):
            k.sash(q, y=0.2, frame="#efe9da", lintel=TRIM, sill=TRIM, cols=2, floor=q[2] - 0.7, high=S)
            for s in (-1, 1):  # shutters folded against the wall
                a = q[0] - 0.58 if s < 0 else q[1] + 0.06
                k.block(a, a + 0.52, -0.06, -0.01, q[2], q[3], SH, "batten", "Y")
            if side in "fr" and (i + j) % 2 == 0:
                k.window_box(q[0], q[1], q[2] - 0.02, -0.05)

        k.rows(length, Z, 3, S, 4 if side in "fb" else 3, 1.05, 1.75, WALL, "stone", 0.7, 0.2, win)
        k.band(length, Z - 0.05, 0.28, 0.1, TRIM)
        k.quoins(length, Z + 0.3, top - 0.3, TRIM)
        k.cornice(length, top - 0.05, 0.42, 0.5, TRIM, "stone", 0)

    k.around(-W / 2, W / 2, 0, D, f)
    k.mansard(-W / 2, W / 2, 0, D, top + 0.45, 2.6, 1.7, "#4f565c", "tile", 3, 2, TRIM, "#efe9da", "#5b6268")
    k.chimney(-4.2, 5.5, top + 2.9, 2.0, 1.4, 0.7, "#9c6a50", 4)
    k.paving(-W / 2 - 0.3, W / 2 + 2.6, -3.4, 0.35, 0.03, "#a89f90", 0.7)
    k.paving(W / 2, W / 2 + 2.6, 0.35, D, 0.03, "#a89f90", 0.7)
    for i, x in enumerate((1.2, 3.0, 4.9)):  # the café
        k.lathe([(0, 0.24), (0.03, 0.24), (0.05, 0.03), (0.71, 0.025), (0.72, 0.32), (0.75, 0.32), (0.75, 0)], (x, -2.2, 0.03), "#d9d2c0", "paint", "Z", 18)
        for s in (-1, 1):
            q = x + s * 0.6
            k.lathe([(0.43, 0.0), (0.43, 0.2), (0.47, 0.2), (0.47, 0.0)][::-1], (q, -2.2, 0.03), "#a8784e", "wood", "Z", 14)
            for p in range(4):
                t = p * math.pi / 2 + 0.78
                k.bar((q + math.cos(t) * 0.14, -2.2 + math.sin(t) * 0.14, 0.47), (q + math.cos(t) * 0.2, -2.2 + math.sin(t) * 0.2, 0.03), 0.012, IRON, "paint", 5)
            k.tube([(q + s * 0.18, -2.37, 0.47), (q + s * 0.24, -2.34, 0.88), (q + s * 0.24, -2.06, 0.88), (q + s * 0.18, -2.03, 0.47)], 0.012, IRON, "paint", 6)
    for i in range(2):  # boxes of old books
        x = -4.6 + i * 1.7
        k.box((x, -0.55, 0.62), (1.4, 0.55, 0.16), "#8a6238", "wood", 0.01)
        for a in (-0.6, 0.6):
            k.box((x + a, -0.55, 0.28), (0.06, 0.5, 0.52), "#8a6238", "wood", 0.005)
        for j in range(16):
            k.box((x - 0.62 + j * 0.083, -0.55, 0.78 + 0.02 * (j % 3)), (0.06, 0.36, 0.22), ("#8a2a24", "#2f4a66", "#c9a23a", "#3f6b4a", "#e0d6bd", "#5a3a5a")[(j * 5 + i) % 6], "paint", 0.004)
    return k.end("shop_books")


def shop_halls():
    """A covered market of cast iron and brick, 1880: slender columns, tall arched glazing with green ironwork, a clerestory lantern down the
    middle, stalls under striped cloths at the doors."""
    k = Quarter(347)
    W, D, H, R = 26.0, 34.0, 6.5, 3.6
    IR, BRICK, STONE_ = "#2f5a4c", "#a5604a", "#d6c9ae"

    def f(length, side):
        n = max(3, round(length / 5.0))
        c = length / n
        mid = n // 2 if side in "fb" else -1
        for i in range(n):
            a, b = i * c + 0.55, (i + 1) * c - 0.55
            door = i == mid or (side in "rl" and i == n // 2)
            spring = H - 2.4
            topz = spring + (b - a) / 2
            k.wall(c, 0, H + 0.1, [(a, b, 0.0 if door else 1.1, topz)], BRICK, "brick", 0.35, x0=i * c)
            k.arch(a, b, spring, BRICK, "brick", STONE_, 0.35)
            lo = 2.7 if door else 1.1
            m = 6
            for u in range(m):  # glass in upright bars, cut by the arch
                p, q = a + (b - a) * u / m, a + (b - a) * (u + 1) / m
                r = (b - a) / 2
                h = [spring + math.sqrt(max(0.0, r * r - (v - (a + b) / 2) ** 2)) for v in (p, q)]
                k.pane_flat([(p, 0.3, lo), (q, 0.3, lo), (q, 0.3, h[1]), (p, 0.3, h[0])], "#33474a", 1, 0.02, 0.98, 0.02, 1)
                k.block(q - 0.03, q + 0.03, 0.22, 0.34, lo, max(h[1], lo), IR, "paint", "z") if u < m - 1 else None
            for z in (lo, spring):
                k.block(a, b, 0.2, 0.34, z - 0.06, z + 0.06, IR, "paint")
            if door:
                k.awning(a - 0.2, b + 0.2, 3.3, 2.2, 0.7, ("#2f5a4c", "#efe7d4"))
        for i in range(n + 1):  # piers
            x = min(max(i * c, 0.4), length - 0.4)
            k.block(x - 0.4, x + 0.4, -0.18, 0.05, 0, H, BRICK, "brick", "Yz")
            k.block(x - 0.46, x + 0.46, -0.24, 0.05, 0, 0.8, STONE_, "stone", "z")
            k.block(x - 0.46, x + 0.46, -0.24, 0.05, H - 0.5, H - 0.25, STONE_, "stone")
        k.cornice(length, H - 0.05, 0.4, 0.5, STONE_, "stone", 0)

    k.around(-W / 2, W / 2, 0, D, f)
    # roof: zinc slopes to a glazed lantern along Y
    a, b, t = W / 2 + 0.2, 4.0, H + R
    for s in (-1, 1):
        q = [(s * a, -0.2, H + 0.42), (s * a, D + 0.2, H + 0.42), (s * b, D + 0.2, t), (s * b, -0.2, t)]
        k.quads([q if s > 0 else q[::-1]], "#7d878b", "steel")
        n = 40
        for i in range(n + 1):
            y = -0.2 + (D + 0.4) * i / n
            k.bar((s * a, y, H + 0.45), (s * b, y, t + 0.03), 0.025, "#6d777b", "steel", 5)
        p = [(s * b, D, t), (s * b, 0, t), (s * b, 0, t + 1.5), (s * b, D, t + 1.5)]
        k.pane_flat(p if s < 0 else [p[1], p[0], p[3], p[2]], "#3d5558", 5, 0.02, 0.98, 0.02, 20)
        for i in range(21):
            y = D * i / 20
            k.block(s * b - 0.05, s * b + 0.05, y - 0.05, y + 0.05, t, t + 1.5, IR, "paint", "zZ")
        q = [(s * (b + 0.5), -0.4, t + 1.4), (s * (b + 0.5), D + 0.4, t + 1.4), (0, D + 0.4, t + 2.9), (0, -0.4, t + 2.9)]
        k.quads([q if s > 0 else q[::-1]], "#7d878b", "steel")
        k.quads([[(v[0], v[1], v[2] - 0.05) for v in (q if s < 0 else q[::-1])]], IR, "paint")
    for y, s in ((0, 1), (D, -1)):  # gables: brick below, ironwork and glass above, a clock
        g = [(-a + 0.2, y, H), (a - 0.2, y, H), (b, y, t), (-b, y, t)]
        k.quads([g[:: s]], BRICK, "brick")
        for x0, x1, h0, h1 in ((-b, 0, 1.45, 2.8), (0, b, 2.8, 1.45)):
            k.pane_flat([(x0, y, t), (x1, y, t), (x1, y, t + h1), (x0, y, t + h0)][:: s] if s > 0 else [(x1, y, t), (x0, y, t), (x0, y, t + h0), (x1, y, t + h1)], "#3d5558", 1, 0.02, 0.98, 0.02, 3)
        for i in range(-2, 3):
            k.block(i * 1.33 - 0.04, i * 1.33 + 0.04, y - 0.06, y + 0.06, t, t + 2.8 - abs(i) * 0.45, IR, "paint", "z")
    k.disc(0, -0.05, H + 2.1, 1.05, STONE_, "stone", 0.1)
    k.disc(0, -0.14, H + 2.1, 0.85, "#f4efe0", "lamp", 0.03)
    k.box((0, -0.19, H + 2.36), (0.07, 0.03, 0.55), "#26282a", "paint", 0.005)
    k.box((0.24, -0.19, H + 2.1), (0.5, 0.03, 0.07), "#26282a", "paint", 0.005)
    k.text("MARKET HALL", 0, -0.42, H + 0.2, 0.42, "#5a4a30", "paint", 0.04)
    k.paving(-W / 2 - 0.4, W / 2 + 0.4, -5.0, 0.3, 0.03, "#a89f90", 0.9)
    for i, x in enumerate((-10.6, -6.2, 6.2, 10.6)):  # stalls
        c = (("#b3392e", "#efe7d4"), ("#3f7a4d", "#efe7d4"), ("#2f5f8a", "#efe7d4"), ("#d08a2b", "#efe7d4"))[i]
        for p in (-1.4, 1.4):
            for y in (-3.6, -1.8):
                k.bar((x + p, y, 0.03), (x + p, y, 2.35), 0.03, "#c9c7c0", "steel", 6)
        k.on(x - 1.6, -1.7, 0, lambda c=c: k.awning(0, 3.2, 2.65, 2.2, 0.55, c))
        k.box((x, -2.7, 0.75), (2.7, 1.3, 0.1), "#9c7248", "wood", 0.01)
        k.block(x - 1.3, x + 1.3, -3.33, -3.3, 0.1, 0.72, c[0], "cloth")
        for j in range(8):
            k.clump((x - 1.05 + (j % 4) * 0.7, -3.0 + (j // 4) * 0.6, 0.92), (0.28, 0.24, 0.13), 24, 0.12, (("#d9702b", "#e58a3a"), ("#c8352b", "#a9282a"), ("#7fa83a", "#5d8a30"), ("#e3c33f", "#d6a92f"), ("#7a3f6a", "#5a2f50"))[(i + j) % 5], "small", -0.4)
    return k.end("shop_halls")


MODELS = {n: f for n, f in globals().items() if n.startswith("shop_") and callable(f)}
_ = (GREENS, louvres)

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
