"""Build the streets of an old city headlessly with Blender (bpy 5): walk-ups, shops, lofts, hotels, a bank, a church, a garage, a mall.

    ~/.venvs/bpy/bin/python scripts/blender/build_town.py [--out apps/web/public/models] [--only city_brownstone]

They replace the block models of `build_city.py` under the same names. Real metres, front to -Y, about 14 m wide so that they stand at
their real size on a lot of 16 m. What makes each one true is written in its docstring; the pieces are in `town_kit.py`.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from build_architecture import run  # noqa: E402
from town_kit import IRON, STONE, Town  # noqa: E402

CREAM = "#e6dfce"


def done(k: Town, name: str, reach: float = 1.8, hollow: float = 0.62):
    return k.finish(name, hollow=hollow, reach=reach, rays=20, ground=True)


def _rear(k, floors, z0, s, n, color, matter="brick", w=1.0, h=1.6, frame="#cfc9bb", ac=3, y=0.16):
    """The plain back and sides of a walk-up: sash windows, a down pipe."""

    def f(length, side):
        m = n if side == "b" else max(1, n - 2)
        c = length / m
        holes = [(i * c + (c - w) / 2, i * c + (c + w) / 2, z0 + j * s + 0.85, z0 + j * s + 0.85 + h) for j in range(floors) for i in range(m)]
        k.wall(length, 0, z0 + floors * s + 0.02, holes, color, matter, y)
        for i, q in enumerate(holes):
            k.sash(q, y=y, frame=frame, lintel=None, floor=q[2] - 0.8, high=s, ac=(i * 7) % 5 < 1 and ac)
        k.pipe_down(0.35, -0.07, 0, z0 + floors * s, "#4a4c4d")

    return f


def city_brownstone():
    """Three brownstone houses (Harlem, Brooklyn): high stoop to an arched door with its hood, tall parlour windows, sashes that get lower
    floor by floor, brown sandstone in three tones, a bracketed iron cornice in one line."""
    k = Town(41)
    D, W = 11.0, 4.9
    tones = ("#7a5240", "#8a6350", "#6a4637")
    doors = ("#2c1c14", "#1f3a33", "#5a1f1c")
    P, S = 1.5, 3.35
    for i, c in enumerate(tones):
        x = (i - 1.5) * W

        def front(c=c, i=i):
            door = (0.55, 1.95, P, P + 3.1)
            base = [(2.45, 3.35, 0.25, 1.15), (3.55, 4.45, 0.25, 1.15)]
            par = [(2.42, 3.32, P + 0.45, P + 3.1), (3.56, 4.46, P + 0.45, P + 3.1)]
            up = [(a, a + 0.98, P + 3.9 + j * S, P + 3.9 + j * S + (2.15, 1.95, 1.6)[j]) for j in range(3) for a in (0.62, 1.98 + 0.02, 3.42)]
            top = P + 3.55 + 3 * S
            k.wall(W, 0, top, [door, *base, *par, *up], c, "stone", 0.26)
            k.arch(door[0], door[1], P + 2.4, c, "stone", c, 0.26, 0.7)
            k.door(door[0], door[1], P, P + 2.35, doors[i], y=0.24, glazed=0.45)
            k.window(door[0], door[1], P + 2.35, P + 3.1, y=0.24, frame=doors[i], floor=P)
            for a in (door[0] - 0.34, door[1] + 0.06):  # pilasters and the hood of the door
                k.block(a, a + 0.28, -0.16, 0, P, P + 2.9, c, "stone", "Yz")
            for a in (door[0] - 0.40, door[1] + 0.02):
                k.block(a, a + 0.36, -0.24, 0, P + 2.9, P + 3.18, c, "stone", "Y")
            k.block(door[0] - 0.50, door[1] + 0.50, -0.42, 0, P + 3.18, P + 3.42, c, "stone", "Y")
            for q in base:
                k.window(*q, y=0.26, frame="#d9d2c2", floor=-1.0)
                for b in range(8):
                    k.bar((q[0] + 0.06 + b * 0.112, 0.06, q[2]), (q[0] + 0.06 + b * 0.112, 0.06, q[3]), 0.011, IRON, "paint", 5)
            for n, q in enumerate([*par, *up]):
                k.sash(q, y=0.24, frame=("#d9d2c2", "#2a2b2c", "#e6dfce")[i], lintel=c, sill=c, hood=n < 5, high=S, ac=n in (4 + i, 9 - i))
            k.band(W, P - 0.1, 0.22, 0.09, c, ends=False)
            k.band(W, P + 3.52, 0.16, 0.08, c, ends=False)
            k.cornice(W, top - 0.02, 0.62, 0.85, ("#3a2b22", "#4a3528", "#2f2b28")[i], "paint", 0.62, ends=False, dentils=True)
            k.block(0.004, 0.05, -0.012, 0.0, P, top, "#4d352a", "stone", "Y")
            k.stoop(door[0] - 0.05, door[1] + 0.05, P, 2.7, c)

        k.on(x, 0, 0, front)
        top = P + 3.55 + 3 * S
        k.chimney(x + 0.6, 6.2, top + 0.3, 1.5, color="#6b4234")
        k.bed(x + 2.5, x + W - 0.25, -1.9, -0.5, 0, 5)
        k.rail([(x + 2.35, -2.05), (x + W - 0.05, -2.05)], 0.0, "bars", IRON, 0.95)
    top = P + 3.55 + 3 * S
    k.around(-1.5 * W, 1.5 * W, 0, D, _rear(k, 4, P, S, 6, "#7a4a3a"), "rbl")
    k.flat_roof(-1.5 * W, 1.5 * W, 0.0, D, top, 0.55, "#7a4a3a", units=0)
    k.bulkhead(1.2, 5.0, top + 0.05, color="#7a4a3a")
    k.vents(-6, 6, 3, 10, top + 0.05, 7)
    return done(k, "city_brownstone")


def city_townhouse_row():
    """A terrace of four painted houses (Notting Hill, San Francisco): each its own colour, two storeys of bay windows, a panelled door
    over a few steps, white mouldings, gables and parapets in turn."""
    k = Town(43)
    W, D = 3.9, 9.5
    cols = ("#c98f86", "#7fa3a0", "#d2aa62", "#dfdbd0")
    doors = ("#24364a", "#7a2620", "#2c4a35", "#2a2b2e")
    B, S = 0.7, 3.1
    top = B + 3 * S
    for i, c in enumerate(cols):
        x = (i - 2) * W

        def front(c=c, i=i):
            door = (0.35, 1.32, B, B + 2.75)
            up = [(0.42, 1.25, B + S * j + 0.75, B + S * j + 2.45) for j in (1, 2)]
            att = [(2.02, 2.72, B + 2 * S + 0.8, B + 2 * S + 2.45), (2.86, 3.52, B + 2 * S + 0.8, B + 2 * S + 2.45)]
            k.wall(W, 0, top, [door, *up, *att], c, "paint", 0.2)
            k.door(door[0], door[1], B, B + 2.15, doors[i], y=0.2, glazed=0.0)
            for a, b in ((0.18, 0.95), (1.1, 2.0)):  # its panels
                k.block(door[0] + 0.2, door[1] - 0.2, 0.185, 0.22, B + a, B + b, doors[i], "wood", "Y")
            k.window(door[0], door[1], B + 2.15, B + 2.75, y=0.2, frame=CREAM, floor=B)
            for a in (door[0] - 0.2, door[1] + 0.04):
                k.block(a, a + 0.16, -0.08, 0, B, B + 2.8, CREAM, "paint", "Y")
            k.block(door[0] - 0.32, door[1] + 0.32, -0.5, 0, B + 2.8, B + 2.95, CREAM, "paint", "Y")
            for q in [*up, *att]:
                k.sash(q, y=0.2, frame=CREAM, lintel=CREAM, sill=CREAM, high=S)
            for j in (0, 1):
                k.bay(1.72, 3.72, B + S * j, B + S * (j + 1), 0.8, CREAM if i % 2 else c, frame=CREAM)
            k.block(1.72, 3.72, -0.5, 0, 0, B, "#8d877c", "stone", "Y")
            k.band(W, B - 0.08, 0.16, 0.06, CREAM, "paint", False)
            k.cornice(W, top - 0.02, 0.42, 0.6, CREAM, "paint", 0.45, ends=False, dentils=True)
            n = 4
            for s in range(n):
                k.block(door[0] - 0.12, door[1] + 0.12, -0.32 * (n - s), 0, B * s / n, B * (s + 1) / n, "#a9a49a", "stone", "Yz")
            for a in (door[0] - 0.16, door[1] + 0.12):
                k.bar((a, -1.2, 0), (a, -1.2, 1.1), 0.02, IRON, "paint", 6)
                k.bar((a, -1.2, 1.1), (a, 0, 1.7), 0.02, IRON, "paint", 6)
            k.pipe_down(W - 0.1, -0.06, 0, top, "#d8d2c4")
            k.box((door[1] + 0.28, -0.06, B + 2.0), (0.12, 0.12, 0.24), "#ffd9a0", "lamp", 0.01)

        k.on(x, 0, 0, front)
        r = top + 0.55
        if i % 2 == 0:  # a slated roof with a dormer
            x0, x1 = x, x + W
            k.quads([[(x0, 0.0, r), (x1, 0.0, r), (x1, 3.6, r + 2.2), (x0, 3.6, r + 2.2)], [(x1, D, r), (x0, D, r), (x0, 3.6, r + 2.2), (x1, 3.6, r + 2.2)]], "#4a4e55", "tile")
            k.quads([[(x0, D, r - 0.6), (x0, 0, r - 0.6), (x0, 0, r), (x0, 3.6, r + 2.2), ][:4], [(x0, D, r - 0.6), (x0, 0, r), (x0, 3.6, r + 2.2), (x0, D, r)]], c, "paint")
            k.quads([[(x1, 0, r - 0.6), (x1, D, r - 0.6), (x1, 3.6, r + 2.2), (x1, 0, r)], [(x1, D, r - 0.6), (x1, D, r), (x1, 3.6, r + 2.2), (x1, 3.6, r + 2.19)]], c, "paint")
            m = (x0 + x1) / 2
            k.on(m - 0.7, 0.75, 0, lambda r=r: (k.wall(1.4, r, r + 1.55, [(0.2, 1.2, r + 0.45, r + 1.4)], CREAM, "paint", 0.1), k.window(0.2, 1.2, r + 0.45, r + 1.4, y=0.1, cols=2, frame=CREAM, floor=r - 0.3)))
            for s, a in ((-1, m - 0.7), (1, m + 0.7)):
                k.quads([[(a, 0.75, r + 0.4), (a, 3.3, r + 1.95), (a, 0.75, r + 1.55), (a, 0.75, r + 1.5)][:: s]], CREAM, "paint")
            k.quads([[(m - 0.85, 0.6, r + 1.52), (m, 0.6, r + 2.05), (m, 3.4, r + 2.05), (m - 0.85, 3.4, r + 1.52)], [(m, 0.6, r + 2.05), (m + 0.85, 0.6, r + 1.52), (m + 0.85, 3.4, r + 1.52), (m, 3.4, r + 2.05)], [(m - 0.7, 0.75, r + 1.55), (m + 0.7, 0.75, r + 1.55), (m, 0.75, r + 2.0), (m, 0.75, r + 2.0)]], "#4a4e55", "tile")
        else:
            k.flat_roof(x + 0.02, x + W - 0.02, 0.0, D, top + 0.05, 0.7, c, "paint", CREAM, units=0)
        k.chimney(x + W, 5.6, r + 0.1, 2.6, 0.7, 1.3, "#8a5546", 2)
        k.bed(x + 1.65, x + W - 0.2, -2.0, -0.95, 0, 4)
        k.rail([(x + 1.55, -2.1), (x + W - 0.05, -2.1)], 0, "bars", IRON, 0.9)
    k.around(-2 * W, 2 * W, 0, D, _rear(k, 3, B, S, 8, "#b9a894", "paint", ac=None), "rbl")
    return done(k, "city_townhouse_row")


def city_tenement():
    """A red-brick tenement of the Lower East Side: shops at street level under a cast-iron beam, five floors of paired sashes with stone
    lintels, fire escapes down the middle of the face, a heavy pressed-metal cornice."""
    k = Town(47)
    W, D, Z, S, F = 12.6, 13.0, 4.0, 3.15, 5
    R = "#8c3f30"
    top = Z + F * S

    def front():
        n = 6
        c = W / n
        holes = [(i * c + 0.55, i * c + 1.55, Z + j * S + 0.85, Z + j * S + 2.6) for j in range(F) for i in range(n)]
        k.wall(W, Z, top + 0.1, holes, R, "brick", 0.24)
        for i, q in enumerate(holes):
            k.sash(q, y=0.22, frame=("#e2dccd", "#2f3a35")[i % 6 in (2, 3)], lintel="#c9bda6", sill="#c9bda6", hood=i < n, high=S, ac=(i * 11) % 7 == 1)
        for j in range(1, F):
            k.band(W, Z + j * S + 0.12, 0.10, 0.03, "#c9bda6", ends=False)
        k.quoins(W, Z + 0.3, top - 0.3, "#c9bda6")
        k.fire_escape(c * 2 + 0.2, c * 4 - 0.2, [Z + j * S + 0.62 for j in range(F)])
        k.cornice(W, top, 0.75, 1.15, "#55624f", "paint", 0.85, dentils=True)
        k.band(W, Z - 0.05, 0.3, 0.14, "#3c3f41", "paint")
        for x in (0.0, W / 2 - 0.65, W / 2 + 0.35, W - 0.3):
            k.block(x, x + 0.3, -0.05, 0.4, 0, Z, "#3c3f41", "paint", "Yz")
        k.shop(0.3, W / 2 - 0.65, Z - 0.1, "#233f58", "BOOKS", awn=("#2f4f6b", "#e9e2d2"))
        k.shop(W / 2 + 0.65, W - 0.3, Z - 0.1, "#7a2a22", "BAKERY", door="l", awn=("#8c2f28", "#efe6d2"))
        k.door(W / 2 - 0.35, W / 2 + 0.35 + 0.0, 0.05, 2.5, "#2a2523", y=0.4, glazed=0.4)
        k.wall(0.7, 2.5, Z, [], "#3c3f41", "paint", x0=W / 2 - 0.35, y=0.4)

    k.on(-W / 2, 0, 0, front)
    k.around(-W / 2, W / 2, 0, D, _rear(k, F, Z, S, 6, "#83493a"), "rbl")
    k.flat_roof(-W / 2, W / 2, 0, D, top, 1.0, "#83493a", units=1)
    k.tank(-2.6, 8.2, top + 0.05)
    k.bulkhead(1.8, 6.5, top + 0.05, color="#83493a")
    k.chimney(5.2, 10.5, top, 2.2, color="#83493a")
    k.vents(-5, 5, 2, 12, top + 0.05, 8)
    k.paving(-W / 2, W / 2, -2.0, 0.35, 0.03, "#a9a69f", 1.2)
    return done(k, "city_tenement")


def city_brick_apartment():
    """A Manhattan side-street block of brown brick: limestone base with an entrance canopy, six floors, brick soldier courses, a fire
    escape on the flank, water tank and stair head on the roof."""
    k = Town(53)
    W, D, Z, S, F = 13.4, 12.6, 4.1, 3.1, 6
    R, L = "#97583f", "#c4b89f"
    top = Z + F * S

    def f(length, side):
        n = 5 if side in "fb" else 4
        c = length / n
        base = [(i * c + 0.55, (i + 1) * c - 0.55, 0.9, Z - 0.75) for i in range(n) if not (side == "f" and i == 2)]
        if side == "f":
            base.append((2 * c + 0.4, 3 * c - 0.4, 0.05, Z - 0.75))
        k.wall(length, 0, Z, base, L, "stone", 0.32)
        for q in base:
            if q[2] < 0.5:
                k.door(q[0], q[1], 0.05, 2.5, "#3a2a1f", y=0.32, glazed=0.6)
                k.window(q[0], q[1], 2.5, q[3], y=0.32, frame="#3a2a1f", floor=0)
            else:
                k.window(*q, y=0.32, cols=2, bars=[0.72], floor=0.1, high=3.8)
                k.block(q[0] - 0.1, q[1] + 0.1, -0.08, 0, q[2] - 0.12, q[2], L, "stone", "Y")
        for z in (0.5, 1.7, 2.9):
            k.block(0, length, -0.004, 0, z, z + 0.02, "#857b68", "stone", "Y")
        k.band(length, Z - 0.05, 0.34, 0.16, L)
        w = 1.45
        holes = [(i * c + (c - w) / 2, i * c + (c + w) / 2, Z + j * S + 0.8, Z + j * S + 2.5) for j in range(F) for i in range(n)]
        k.wall(length, Z, top + 0.05, holes, R, "brick", 0.22)
        for i, q in enumerate(holes):
            k.sash(q, y=0.2, frame="#2b2f30", cols=2, lintel=None, sill=L, high=S, ac=(i * 13) % 6 == 2)
            for t in range(9):  # a soldier course over it
                x = q[0] - 0.1 + t * (w + 0.2) / 9
                k.block(x + 0.01, x + (w + 0.2) / 9 - 0.01, -0.02, 0, q[3], q[3] + 0.24, ("#8a4a34", "#7d4430", "#94543a")[t % 3], "stone", "Y")
        k.band(length, Z + S * (F - 1) + 0.1, 0.2, 0.08, L)
        k.cornice(length, top, 0.45, 0.7, L, "stone", 0, dentils=True)
        if side == "r":
            k.fire_escape(c + 0.3, 3 * c - 0.3, [Z + j * S + 0.55 for j in range(F)])

    k.around(-W / 2, W / 2, 0, D, f)
    for x in (-1.5, 1.5):  # the canopy to the kerb
        k.bar((x, -2.6, 0), (x, -2.6, 2.75), 0.035, "#b98f45", "steel", 8)
    k.quads([[(-1.6, -2.7, 2.75), (0, -2.7, 3.25), (0, 0, 3.25), (-1.6, 0, 2.75)][::-1], [(0, -2.7, 3.25), (1.6, -2.7, 2.75), (1.6, 0, 2.75), (0, 0, 3.25)][::-1], [(-1.6, -2.7, 2.75), (1.6, -2.7, 2.75), (0, -2.7, 3.25), (0, -2.7, 3.25)], [(-1.6, 0, 2.74), (1.6, 0, 2.74), (1.6, -2.7, 2.74), (-1.6, -2.7, 2.74)][::-1]], "#1f4036", "cloth")
    for a, b in (((-1.6, -2.71), (1.6, -2.71)), ((-1.61, 0), (-1.61, -2.7)), ((1.61, -2.7), (1.61, 0))):
        k.quads([[(*a, 2.45), (*b, 2.45), (*b, 2.76), (*a, 2.76)], [(*b, 2.45), (*a, 2.45), (*a, 2.76), (*b, 2.76)]], "#1f4036", "cloth")
    k.flat_roof(-W / 2, W / 2, 0, D, top, 1.1, R, coping=L, units=2)
    k.tank(-3.2, 8.4, top + 0.05, 1.7, 3.4)
    k.bulkhead(1.4, 6.6, top + 0.05, 3.2, 3.8, 2.8, R)
    k.vents(-5, 5, 2, 11, top + 0.05, 8)
    for x in (-4.6, 4.6):
        k.box((x, -1.0, 0.3), (1.6, 0.7, 0.6), "#5b5f60", "stone", 0.03)
        k.shrub(x, -1.0, 0.55, 0.62, 0.8)
    k.paving(-W / 2, W / 2, -2.9, 0.3, 0.03, "#a9a69f", 1.2)
    return done(k, "city_brick_apartment")


def city_loft():
    """A SoHo loft: a cast-iron front of slender columns and great arched windows painted cream, storey over storey between its cornices, on
    a body of red brick with steel windows and a loading platform."""
    k = Town(59)
    W, D, Z, S, F = 13.6, 13.0, 4.6, 4.0, 4
    I = "#d6cfbd"
    top = Z + F * S

    def column(x, z0, z1, r=0.17):
        h = z1 - z0
        k.block(x - r * 1.5, x + r * 1.5, -0.42, 0.02, z0, z0 + 0.42, I, "paint", "Yz")
        k.lathe([(0.42, r * 1.3), (0.50, r * 1.3), (0.56, r), (h - 0.42, r * 0.86), (h - 0.38, r * 1.05), (h - 0.28, r * 1.05), (h - 0.14, r * 1.5), (h, r * 1.55)], (x, -0.2, z0), I, "paint", "Z", 16)

    def front():
        n = 5
        c = W / n
        for j in range(F):
            z = Z + j * S
            holes = [(i * c + 0.32, (i + 1) * c - 0.32, z + 0.55, z + 3.35) for i in range(n)]
            k.wall(W, z, z + S, holes, I, "paint", 0.3)
            for q in holes:
                t = k.arch(q[0], q[1], z + 2.75, I, "paint", I, 0.3, 0.6, 12, 0.16)
                k.window(q[0], q[1], q[2], t, y=0.3, cols=2, bars=[0.5, 0.78], frame="#3b3f3e", floor=z + 0.05, high=S, wide=0.06)
                k.block(q[0], q[1], -0.03, 0.0, z + 0.12, z + 0.45, I, "paint", "Y")
            for i in range(n + 1):
                column(min(max(i * c, 0.26), W - 0.26), z + 0.02, z + S - 0.52)
            k.cornice(W, z + S - 0.54, 0.5, 0.5, I, "paint", 0, dentils=True)
        k.cornice(W, top, 0.95, 1.3, I, "paint", 0.9, dentils=True)
        for i in range(n + 1):
            x = min(max(i * c, 0.24), W - 0.24)
            k.block(x - 0.2, x + 0.2, -0.32, 0.3, 0, Z - 0.05, I, "paint", "Yz")
            k.block(x - 0.12, x + 0.12, -0.36, -0.32, 0.5, Z - 0.7, I, "paint", "Y")
        k.cornice(W, Z - 0.45, 0.6, 0.5, I, "paint", 0, dentils=True)
        k.shop(0.44, 2 * c - 0.2, Z - 0.4, "#2b2f31", "GALLERY", high=4.4)
        k.shop(3 * c + 0.2, W - 0.44, Z - 0.4, "#2b2f31", "STUDIO", door="l", high=4.4)
        k.shop(2 * c + 0.2, 3 * c - 0.2, Z - 0.4, "#2b2f31", None, door="c", lamps=False, high=4.4)

    def f(length, side):
        n = 4
        c = length / n
        holes = [(i * c + 0.55, (i + 1) * c - 0.55, z, z + 2.5) for j in range(F + 1) for i in range(n) for z in [1.1 if j == 0 else Z + (j - 1) * S + 0.8]]
        k.wall(length, 0, top + 0.05, holes, "#8a4434", "brick", 0.3)
        for q in holes:
            k.window(*q, y=0.3, cols=4, rows=4, frame="#33413c", floor=q[2] - 0.8, high=S, wide=0.045)
            k.block(q[0] - 0.1, q[1] + 0.1, -0.06, 0.3, q[2] - 0.14, q[2], "#a89c88", "stone", "Y")
            k.arch(q[0], q[1], q[3] - 0.3, "#8a4434", "brick", "#7a3a2c", 0.3, 0.3, 8, 0.26, out=0.02)
        for j in range(1, F + 1):  # the stars of the tie rods
            for i in range(1, n):
                k.lathe([(-0.05, 0.0), (-0.05, 0.05), (0.0, 0.20)], (i * c, 0, Z + (j - 1) * S + 0.15), "#2c2a29", "cast", "Y", 8)

    k.on(-W / 2, 0, 0, front)
    k.around(-W / 2, W / 2, 0, D, f, "rbl")
    k.flat_roof(-W / 2, W / 2, 0.05, D, top, 1.2, "#8a4434", units=2)
    k.tank(3.0, 8.6, top + 0.05, 1.6, 3.2)
    k.bulkhead(-4.4, 7.0, top + 0.05, 3.0, 3.6, 3.0, "#8a4434")
    k.vents(-5, 5, 2, 11, top + 0.05, 6)
    k.paving(-W / 2, W / 2, -2.0, 0.3, 0.03, "#8f8b84", 0.8)
    return done(k, "city_loft")


def city_hotel():
    """A grand hotel of the twenties: rusticated limestone base with a glazed iron marquee, a shaft of buff brick with quoins, French
    balconies, a crown of arched windows under a copper mansard, and its tall lit sign on the corner."""
    k = Town(61)
    W, D, Z, S, F = 14.0, 12.4, 5.0, 3.2, 8
    R, L = "#b98d66", "#d0c5ae"
    top = Z + F * S

    def f(length, side):
        n = 5
        c = length / n
        base = [(i * c + 0.5, (i + 1) * c - 0.5, 0.05 if (side == "f" and i == 2) else 0.8, 4.0) for i in range(n)]
        k.wall(length, 0, Z, base, L, "stone", 0.4)
        for i, q in enumerate(base):
            k.arch(q[0], q[1], 4.0 - 0.7, L, "stone", L, 0.4, 0.7, 14, 0.3)
            if q[2] < 0.5:
                k.door(q[0], q[1], 0.05, 2.7, "#7a5a2a", y=0.4, glazed=0.85)
                k.window(q[0], q[1], 2.7, 4.0, y=0.4, cols=3, frame="#7a5a2a", floor=0, high=4.5)
            else:
                k.window(*q, y=0.4, cols=2, bars=[0.68], frame="#2a2c2d", floor=0, high=4.5)
        for z in np.arange(0.55, 4.6, 0.52):
            for a, b in zip([0, *[h[1] for h in base]], [*[h[0] for h in base], length]):
                k.block(a, b, -0.05, 0, z + 0.02, z + 0.48, L, "stone", "Y")
        k.cornice(length, Z - 0.4, 0.4, 0.6, L, dentils=True)
        w = 1.15
        holes = [(i * c + (c - w) / 2, i * c + (c + w) / 2, Z + j * S + (0.35 if j in (0, 5) else 0.8), Z + j * S + 2.55) for j in range(F) for i in range(n)]
        k.wall(length, Z, top, holes, R, "brick", 0.24)
        for i, q in enumerate(holes):
            j, m = divmod(i, n)
            k.sash(q, y=0.22, frame="#e8e2d4", lintel=L, sill=L, hood=j in (0, 5), high=S, floor=Z + j * S + 0.1)
            if j in (0, 5):
                k.balcony(q[0] - 0.35, q[1] + 0.35, q[2] - 0.05, 0.55, "bars", L, IRON, high=0.95, thick=0.16)
        k.quoins(length, Z + 0.4, top - 0.4, L)
        k.band(length, Z + S * 5 - 0.05, 0.26, 0.14, L)
        k.cornice(length, top - 0.05, 0.8, 1.0, L, "stone", 0.7, dentils=True)

    k.around(-W / 2, W / 2, 0, D, f)
    # the mansard: copper gone green, dormers, a crest
    a, b, h, e = W / 2, D, 3.6, 1.35
    zt = top + 0.95
    lo = [(-a, 0, zt), (a, 0, zt), (a, b, zt), (-a, b, zt)]
    hi = [(-a + e, e, zt + h), (a - e, e, zt + h), (a - e, b - e, zt + h), (-a + e, b - e, zt + h)]
    for i in range(4):
        p, q, r, s = (np.array(v, float) for v in (lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
        m = round(np.linalg.norm(q - p) / 0.6)
        for t in range(m):
            u, v = t / m, (t + 1) / m
            k.quads([[p + (q - p) * u, p + (q - p) * v, s + (r - s) * v, s + (r - s) * u]], ("#6f9484", "#688d7e", "#759a89")[t % 3], "paint")
            k.bar(p + (q - p) * u, s + (r - s) * u, 0.03, "#5e8475", "paint", 5)

    def dormers(length, side):
        c = length / 5
        for i in range(1, 4) if side in "rl" else range(5):
            x = (i + 0.5) * c
            if not 1.6 < x < length - 1.6:
                continue
            k.on(x - 0.75, 0.15, 0, lambda: (k.wall(1.5, zt, zt + 2.5, [(0.25, 1.25, zt + 0.35, zt + 2.2)], L, "stone", 0.12), k.arch(0.25, 1.25, zt + 1.75, L, "stone", L, 0.12, 0.45, 10, 0.12), k.window(0.25, 1.25, zt + 0.35, zt + 2.2, y=0.12, cols=2, bars=[0.6], frame="#e8e2d4", floor=zt - 0.4)))
            k.quads([[(x - 0.75, 1.2, zt), (x - 0.75, 0.15, zt), (x - 0.75, 0.15, zt + 2.5), (x - 0.75, 1.2, zt + 2.5)], [(x + 0.75, 0.15, zt), (x + 0.75, 1.2, zt), (x + 0.75, 1.2, zt + 2.5), (x + 0.75, 0.15, zt + 2.5)]], L, "stone")
            k.block(x - 0.9, x + 0.9, 0.02, 1.25, zt + 2.5, zt + 2.66, "#5e8475", "paint")

    k.around(-a, a, 0, b, dormers)
    k.deck(-a + e, a - e, e, b - e, zt + h, "#6a6c6b")
    k.around(-a + e, a - e, e, b - e, lambda l, s: k.rail([(0, 0), (l, 0)], zt + h, "bars", "#3b4a44", 0.7))
    k.unit(0, 7, zt + h, 1.8)
    k.chimney(-3.6, 8.5, zt + h, 1.8, color=R)
    # the marquee of iron and glass, hung on chains, and the sign down the corner
    k.block(-2.2, 2.2, -2.3, 0, 3.05, 3.32, "#7a5a2a", "steel")
    k.block(-2.1, 2.1, -2.2, -0.1, 3.02, 3.05, "#ffe6bd", "lamp", "Z")
    for i in range(12):
        k.dome((-2.03 + i * 0.369, -2.32, 3.18), (0.05, 0.05, 0.05), "#ffd48a", "lamp", 8, 5, (0, -1, 0))
    for x in (-1.9, 1.9):
        k.bar((x, -2.0, 3.3), (x, 0, 4.9), 0.02, "#7a5a2a", "steel", 6)
    k.text("GRAND HOTEL", 0, -2.31, 3.52, 0.36, "#f0cf86", "lamp")
    zs = Z + 2.0
    k.block(a + 0.12, a + 1.42, -0.32, -0.02, zs, zs + 12.4, "#54201c", "paint")
    for x in (a + 0.12, a + 1.36):
        k.block(x, x + 0.06, -0.36, -0.32, zs, zs + 12.4, "#ffcf7a", "lamp", "Y")
    k.text("HOTEL", a + 0.77, -0.33, zs + 6.2, 1.15, "#ffe9c4", "lamp", down=True, gap=1.95)
    k.on(a + 0.77, 0.0, 180, lambda: k.text("HOTEL", 0, -0.0, zs + 6.2, 1.15, "#ffe9c4", "lamp", down=True, gap=1.95))
    for z in (zs + 1, zs + 6, zs + 11.4):
        k.bar((a, 0.4, z), (a + 0.8, -0.1, z), 0.04, IRON, "paint", 6)
    k.paving(-a, a, -3.0, 0.3, 0.03, "#b3aea4", 1.0)
    for x in (-5.2, -3.4, 3.4, 5.2):
        k.lathe([(0, 0.36), (0.7, 0.45), (0.76, 0.45), (0.76, 0.38), (0.6, 0.0)], (x, -0.75, 0.03), "#3a3d3e", "stone", "Z", 18)
        k.clump((x, -0.75, 1.35), 0.55, 220, 0.2, ("#3c5a2c", "#4c6c34"), "small", -0.9)
    return done(k, "city_hotel")


def city_shop():
    """A corner coffee house: green shop fronts round the corner with brass lamps and a striped awning, two floors of old brick with
    painted sashes and flower boxes, tables on the pavement."""
    k = Town(67)
    W, D, Z, S = 11.4, 10.0, 4.0, 3.2
    G, R = "#24463b", "#9c5a44"
    top = Z + 2 * S

    def f(length, side):
        if side in "fr":
            m = 2
            c = length / m
            for i in range(m + 1):
                x = min(max(i * c, 0.22), length - 0.22)
                k.block(x - 0.22, x + 0.22, -0.06, 0.45, 0, Z, G, "paint", "Yz")
                k.block(x - 0.13, x + 0.13, -0.09, -0.06, 0.4, Z - 0.8, G, "paint", "Y")
            for i in range(m):
                k.shop(i * c + (0.44 if i == 0 else 0.22), (i + 1) * c - (0.44 if i == m - 1 else 0.22), Z - 0.08, G, ("COFFEE", "ROASTERS")[i] if side == "f" else ("CAKES", "TEA")[i], door="r" if i == 0 else "l", awn=("#2f5a4b", "#efe7d4"), text="#e9c987")
            k.band(length, Z - 0.1, 0.28, 0.2, G, "paint")
        else:
            k.wall(length, 0, Z + 0.2, [(length / 2 - 0.5, length / 2 + 0.5, 0.05, 2.2)], R, "brick", 0.2)
            k.door(length / 2 - 0.5, length / 2 + 0.5, 0.05, 2.2, "#3a3230", y=0.2)
        n = 4
        c = length / n
        holes = [(i * c + (c - 1.1) / 2, i * c + (c + 1.1) / 2, Z + j * S + 0.8, Z + j * S + 2.6) for j in range(2) for i in range(n)]
        k.wall(length, Z + 0.18, top + 0.05, holes, R, "brick", 0.22)
        for i, q in enumerate(holes):
            k.sash(q, y=0.2, frame="#e8e2d2", lintel="#d2c7af", sill="#d2c7af", hood=i < n, high=S)
            if side in "fr" and i < n:  # flower boxes
                k.block(q[0] - 0.05, q[1] + 0.05, -0.34, -0.10, q[2] - 0.28, q[2] - 0.02, "#3b3a37", "wood")
                k.clump(((q[0] + q[1]) / 2, -0.24, q[2] + 0.06), (0.6, 0.18, 0.24), 70, 0.17, ("#4d6b2f", "#a8433f", "#5f7c38", "#c9606a"), "small", -0.6)
        k.quoins(length, Z + 0.4, top - 0.2, "#d2c7af")
        k.cornice(length, top, 0.5, 0.7, "#d2c7af", "stone", 0.6, dentils=True)

    k.around(-W / 2, W / 2, 0, D, f)
    k.flat_roof(-W / 2, W / 2, 0, D, top, 0.95, R, coping="#d2c7af", units=1)
    k.chimney(-3.8, 7.6, top, 2.4, 1.1, 0.7, R, 3)
    k.bulkhead(1.0, 5.4, top + 0.05, color=R)
    k.vents(-4, 4, 2, 9, top + 0.05, 5)
    k.paving(-W / 2 - 0.2, W / 2 + 2.0, -2.8, 0.3, 0.03, "#a6a199", 0.9)
    k.paving(W / 2 - 0.3, W / 2 + 2.0, 0.3, D, 0.03, "#a6a199", 0.9)
    for x in (-3.7, -1.5, 1.6):  # tables and chairs
        k.lathe([(0, 0.22), (0.03, 0.22), (0.05, 0.035), (0.70, 0.03), (0.72, 0.34), (0.75, 0.34), (0.75, 0.0)], (x, -2.0, 0.03), "#d8d3c7", "paint", "Z", 20)
        for s in (-1, 1):
            q = x + s * 0.62
            k.lathe([(0.44, 0.0), (0.44, 0.2), (0.47, 0.2), (0.47, 0.0)][::-1], (q, -2.0, 0.03), "#a8784e", "wood", "Z", 16)
            for p in range(4):
                t = p * math.pi / 2 + 0.78
                k.bar((q + math.cos(t) * 0.14, -2 + math.sin(t) * 0.14, 0.47), (q + math.cos(t) * 0.2, -2 + math.sin(t) * 0.2, 0.03), 0.012, IRON, "paint", 5)
            k.tube([(q + s * 0.18, -2.17, 0.47), (q + s * 0.24, -2.14, 0.88), (q + s * 0.24, -1.86, 0.88), (q + s * 0.18, -1.83, 0.47)], 0.012, IRON, "paint", 6)
    return done(k, "city_shop")


def city_retail_row():
    """A parade of three neighbourhood shops under flats: each its own front, colours and awning, one storey of painted brick above with
    round-headed windows, a stepped parapet with a date stone."""
    k = Town(71)
    W, D, Z, S = 15.6, 9.0, 4.1, 3.3
    top = Z + S
    names = (("GROCER", "#2d5a3a", ("#3f7a4d", "#f0ead8")), ("FLOWERS", "#7a4560", ("#b0688c", "#f3e6ea")), ("RECORDS", "#26364f", None))
    walls = ("#a5604a", "#d9d2c1", "#8d4637")

    def front():
        c = W / 3
        for i, (n, col, awn) in enumerate(names):
            x = i * c
            holes = [(x + a, x + a + 1.05, Z + 0.75, Z + 2.65) for a in (0.55, 2.075, 3.6)]
            k.wall(c, Z, top + 0.9, holes, walls[i], "brick" if i != 1 else "paint", 0.22, x0=x)
            for q in holes:
                k.arch(q[0], q[1], Z + 2.2, walls[i], "brick" if i != 1 else "paint", CREAM, 0.22, 0.45, 10, 0.16)
                k.sash(q, y=0.2, frame=CREAM, lintel=None, sill=CREAM, high=S)
            k.shop(x + 0.3, x + c - 0.3, Z - 0.05, col, n, door="rlr"[i], awn=awn)
            for a in (x, x + c - 0.3):
                k.block(a, a + 0.3, -0.05, 0.4, 0, Z, CREAM if i == 1 else "#4a4c4d", "stone", "Yz")
            k.band(c, Z - 0.08, 0.26, 0.16, CREAM, "stone", False, x)
            k.cornice(c, top + 0.6, 0.35, 0.5, CREAM, "stone", 0, False, x, dentils=True)
            m = x + c / 2
            k.block(m - 1.2, m + 1.2, 0.0, 0.3, top + 1.1, top + 1.9, walls[i], "brick" if i != 1 else "paint", "z")
            k.block(m - 1.3, m + 1.3, -0.08, 0.38, top + 1.9, top + 2.04, CREAM, "stone")
            k.text(("1908", "1911", "1923")[i], m, 0.0, top + 1.5, 0.32, CREAM, "stone")

    k.on(-W / 2, 0, 0, front)
    k.around(-W / 2, W / 2, 0, D, _rear(k, 1, Z, S, 6, "#96604c", ac=None), "rbl")
    k.flat_roof(-W / 2, W / 2, 0.02, D, top, 0.9, "#96604c", units=3)
    for i in (1, 2):
        k.block(-W / 2 + i * W / 3 - 0.15, -W / 2 + i * W / 3 + 0.15, 0.3, D - 0.3, top, top + 0.7, "#96604c", "brick", "z")
    k.chimney(-2.8, 6.4, top, 2.0)
    k.chimney(2.4, 6.4, top, 2.0)
    k.paving(-W / 2, W / 2, -2.5, 0.35, 0.03, "#a9a69f", 1.2)
    for i in range(6):  # the grocer's crates and the florist's buckets
        x = -W / 2 + 0.8 + i * 0.55
        k.box((x, -0.42, 0.62), (0.5, 0.42, 0.16), "#a8784e", "wood", 0.01)
        k.quads([[(x - 0.24, -0.62, 0.69), (x + 0.24, -0.62, 0.69), (x + 0.24, -0.22, 0.72), (x - 0.24, -0.22, 0.72)]], ("#c8452f", "#d99a2b", "#6f9a35", "#b8c43c", "#8a2f4a", "#d9702b")[i], "leaf")
    k.box((-W / 2 + 2.2, -0.42, 0.28), (3.4, 0.4, 0.52), "#6b4d33", "wood", 0.01)
    for i in range(5):
        x = -1.9 + i * 0.5
        k.lathe([(0, 0.13), (0.34, 0.18), (0.34, 0.15), (0.1, 0.0)], (x, -0.5, 0.03), "#9aa3a6", "steel", "Z", 14)
        k.clump((x, -0.5, 0.62), (0.22, 0.22, 0.2), 45, 0.15, (("#d06a86", "#6f8a3a"), ("#e3c33f", "#6f8a3a"), ("#c4524a", "#5d7c35"), ("#efe7e0", "#6f8a3a"), ("#8a5fa8", "#5d7c35"))[i], "small", -0.6)
    return done(k, "city_retail_row")


def city_lit_apartment():
    """A pre-war block of flats of eleven floors: limestone base, buff brick with pale piers and spandrels, two stacks of bay windows,
    setback top with terraces, a tower for the water tank."""
    k = Town(73)
    W, D, Z, S, F = 14.2, 12.0, 4.4, 3.15, 9
    R, L = "#b59a78", "#cfc3aa"
    top = Z + F * S

    def f(length, side, z0=0.0, floors=F, base=True, n=None):
        n = n or (6 if side in "fb" else 5)
        c = length / n
        z = z0
        if base:
            holes = [(i * c + 0.45, (i + 1) * c - 0.45, 0.8 if not (side == "f" and i in (2, 3)) else 0.05, Z - 0.8) for i in range(n)]
            k.wall(length, 0, Z, holes, L, "stone", 0.35)
            for q in holes:
                if q[2] < 0.5:
                    k.door(q[0], q[1], 0.05, 2.5, "#2b2622", y=0.35, glazed=0.7)
                    k.window(q[0], q[1], 2.5, q[3], y=0.35, floor=0, high=4)
                else:
                    k.window(*q, y=0.35, cols=2, bars=[0.7], floor=0, high=4)
            k.cornice(length, Z - 0.32, 0.3, 0.45, L, dentils=False, brackets=0)
            z = Z
        bays = (1, 4) if side == "f" and floors == F else ()
        w = 1.35
        holes = [(i * c + (c - w) / 2, i * c + (c + w) / 2, z + j * S + 0.8, z + j * S + 2.5) for j in range(floors) for i in range(n) if i not in bays]
        k.wall(length, z, z + floors * S, holes, R, "brick", 0.24)
        for i, q in enumerate(holes):
            k.sash(q, y=0.22, frame="#3a423e", cols=1 + (i % 3 == 0), lintel=L if j_of(q, z) in (0, floors - 1) else None, sill=L, high=S, ac=(i * 17) % 9 == 4)
        for i in bays:
            for j in range(floors - 1):
                k.bay(i * c + 0.12, (i + 1) * c - 0.12, z + j * S, z + (j + 1) * S, 0.62, L, "stone", cap="#8f8670", frame="#3a423e")
        for j in (1, floors - 1):
            k.band(length, z + j * S, 0.24, 0.10, L)
        k.cornice(length, z + floors * S - 0.05, 0.5, 0.7, L, "stone", 0.6 if floors == F else 0, dentils=True)

    def j_of(q, z):
        return int((q[2] - z) // S)

    k.around(-W / 2, W / 2, 0, D, f)
    k.flat_roof(-W / 2, W / 2, 0, D, top, 1.05, R, coping=L, units=0)
    zz = top + 0.05
    k.around(-W / 2 + 2, W / 2 - 2, 2.2, D - 1.6, lambda l, s: f(l, s, zz, 2, False, 4 if s in "fb" else 3))
    k.flat_roof(-W / 2 + 2, W / 2 - 2, 2.2, D - 1.6, zz + 2 * S, 0.9, R, coping=L, units=1)
    k.tank(-2.0, 6.6, zz + 2 * S + 0.05, 1.6, 3.2, 3.2)
    k.bulkhead(0.8, 5.0, zz + 2 * S + 0.05, 3, 3.6, 3, R)
    for i in range(7):
        k.shrub(-W / 2 + 1.0, 1.2 + i * 1.5, zz + 0.3, 0.42, 0.9)
        k.shrub(-W / 2 + 1.6 + i * 1.8, 1.0, zz + 0.3, 0.42, 0.9)
    k.awning(-1.6, 1.6, 3.4, 2.4, 0.4, ("#4a1f24",), 9.0, 0.3)
    k.paving(-W / 2, W / 2, -2.6, 0.3, 0.03, "#a9a69f", 1.2)
    return done(k, "city_lit_apartment", 2.2)


def city_balcony_block():
    """A slab of flats of the sixties made new: white render, a deep balcony to every flat with glass or slatted wood in turn, blinds,
    washing and plants, a planted roof."""
    k = Town(79)
    W, D, Z, S, F = 14.4, 11.0, 3.6, 3.0, 8
    P, T = "#dcd8ce", "#a8784e"
    top = Z + F * S

    def front(length, side):
        n = 4
        c = length / n
        if side == "f":
            k.wall(length, 0, Z, [(0.5, 5.8, 0.05, Z - 0.6), (6.6, 8.4, 0.05, Z - 0.6), (9.2, length - 0.5, 0.9, Z - 0.6)], "#6f7274", "tile", 0.4)
            k.window(0.5, 5.8, 0.05, Z - 0.6, y=0.4, cols=4, floor=0)
            k.door(6.6, 8.4, 0.05, Z - 0.6, "#2b2d2f", y=0.4, glazed=0.8)
            k.window(9.2, length - 0.5, 0.9, Z - 0.6, y=0.4, cols=4, floor=0)
            k.block(6.0, 9.0, -1.6, 0.0, Z - 0.5, Z - 0.3, "#c9c5bb", "stone")
        else:
            k.wall(length, 0, Z, [(i * c + 0.6, i * c + 2.4, 0.8, 2.4) for i in range(n)], "#6f7274", "tile", 0.3)
            for i in range(n):
                k.window(i * c + 0.6, i * c + 2.4, 0.8, 2.4, y=0.3, cols=2, floor=0)
        holes = []
        for j in range(F):
            for i in range(n):
                z = Z + j * S
                holes += [(i * c + 0.35, i * c + 2.35, z + 0.08, z + 2.45), (i * c + 2.6, i * c + 3.3, z + 0.9, z + 2.45)]
        k.wall(length, Z, top + 0.1, holes, P, "paint", 0.2)
        for t, q in enumerate(holes):
            z = Z + int((q[2] - Z) // S) * S
            k.window(*q, y=0.2, cols=2 if t % 2 == 0 else 1, floor=z + 0.05, high=S)
        for j in range(F):
            z = Z + j * S
            for i in range(n):
                a, b = i * c + 0.16, (i + 1) * c - 0.16
                k.balcony(a, b, z, 1.5, "glass" if (i + j) % 3 else "bars", "#cfcbc1", "#4a4d4f", thick=0.2)
                u = k.rnd.random()
                if (i + j) % 3 == 0:  # slats on the bars
                    for s in range(8):
                        k.block(a + 0.02, b - 0.02, -1.53, -1.50, z + 0.12 + s * 0.11, z + 0.20 + s * 0.11, T, "wood")
                if u < 0.45:
                    k.shrub(a + 0.4, -1.1, z + 0.35, 0.26, 0.5, n=40)
                    k.lathe([(0, 0.16), (0.34, 0.2), (0.34, 0.0)], (a + 0.4, -1.1, z), "#a65f42", "stone", "Z", 12)
                if 0.3 < u < 0.7:
                    k.box((b - 0.6, -0.7, z + 0.36), (0.55, 0.55, 0.06), T, "wood", 0.01)
                    k.box((b - 0.6, -0.45, z + 0.62), (0.55, 0.05, 0.5), T, "wood", 0.01)
                    for s in (-0.24, 0.24):
                        k.block(b - 0.6 + s - 0.02, b - 0.6 + s + 0.02, -0.95, -0.42, z, z + 0.34, "#4a4d4f", "paint")
                if i:
                    k.block(i * c - 0.05, i * c + 0.05, -1.5, 0, z, z + 2.8, P, "paint", "Yz")

    def flank(length, side):
        holes = [(length / 2 - 0.6, length / 2 + 0.6, Z + j * S + 0.9, Z + j * S + 2.4) for j in range(F)]
        k.wall(length, 0, top + 0.1, holes, "#8f5b45", "brick", 0.2)
        for q in holes:
            k.window(*q, y=0.2, floor=q[2] - 0.85, high=S)

    k.around(-W / 2, W / 2, 0, D, front, "fb")
    k.around(-W / 2, W / 2, 0, D, flank, "rl")
    k.flat_roof(-W / 2, W / 2, 0, D, top, 0.8, P, "paint", "#8c8f90", units=2)
    k.bulkhead(-1.6, 4.0, top + 0.05, 3.4, 3.4, 2.7, "#c9c5bb", "paint")
    for i in range(12):
        k.panel(-W / 2 + 1.3 + (i % 6) * 1.1, 1.8 + (i // 6) * 1.7, top + 0.05)
    k.bed(-W / 2 + 0.3, -1.5, -3.2, -1.8, 0.0, 14)
    k.bed(2.0, W / 2 - 0.3, -3.2, -1.8, 0.0, 14)
    k.paving(-1.3, 1.8, -3.4, 0.3, 0.03, "#a9a69f", 0.9)
    k.tree(-W / 2 + 1.6, -2.6, 0, 6.5, 1.7, leaves=900)
    return done(k, "city_balcony_block", 2.2)


def city_garage():
    """An open parking deck clad in upright fins of anodised metal that ripple across the face, concrete decks and lit ceilings behind
    them, a glass stair tower with its sign, parked cars on the roof."""
    k = Town(83)
    W, D, S, F = 15.0, 13.0, 3.0, 5
    top = S * F
    C = "#b1ada5"
    for j in range(F + 1):
        z = j * S
        if j:
            k.block(-W / 2, W / 2, 0, D, z - 0.32, z, C, "stone")
            k.quads([[(-W / 2 + 0.3, D - 0.3, z - 0.325), (W / 2 - 0.3, D - 0.3, z - 0.325), (W / 2 - 0.3, 0.3, z - 0.325), (-W / 2 + 0.3, 0.3, z - 0.325)]], "#8b8882", "stone")
        else:
            k.deck(-W / 2, W / 2, 0, D, 0.02, "#6d6b67")
        for x0, x1, y0, y1 in ((-W / 2, W / 2, 0, 0.16), (-W / 2, W / 2, D - 0.16, D), (-W / 2, -W / 2 + 0.16, 0, D), (W / 2 - 0.16, W / 2, 0, D)):
            if j:
                k.block(x0, x1, y0, y1, z, z + 0.95, C, "stone", "z")
        if j < F:
            for x in (-W / 2 + 0.6, -2.4, 2.4, W / 2 - 0.6):
                for y in (0.6, D / 2, D - 0.6):
                    k.block(x - 0.25, x + 0.25, y - 0.25, y + 0.25, z, z + S - 0.32, C, "stone", "zZ")
            for x in (-5.2, 0, 5.2):
                for y in (2.6, 6.5, 10.4):
                    k.block(x - 0.75, x + 0.75, y - 0.06, y + 0.06, z + S - 0.42, z + S - 0.34, "#fff3dc", "lamp", "Z")

    cols = ("#b8bcc0", "#26292c", "#8a2a24", "#2f4a66", "#e4e2dc", "#55595c")
    for j in range(F + 1):
        for i in range(5):
            if (i * 7 + j * 5) % 4 == 0 and j < F:
                continue
            for y, t in ((2.7, 90), (D - 2.7, -90)):
                if j == F and i == 0 and y > 5:
                    continue
                k.on(-W / 2 + 1.8 + i * 2.75, y, t, lambda: k.car(cols[(i * 3 + j + int(y)) % 6]), j * S + 0.01)
    # the fins: their depth and lean go in waves across the face
    def fins(length, side):
        n = int(length / 0.42)
        for i in range(n + 1):
            x = 0.1 + (length - 0.2) * i / n
            for z0, z1 in ((S - 0.2, S * 3), (S * 3, top + 1.1)):
                m = (z0 + z1) / 2
                a = 0.24 + 0.20 * math.sin(x * 0.75 + m * 0.32 + (0 if side == "f" else 2))
                lean = 0.20 * math.cos(x * 0.6 + m * 0.4)
                c = ("#b98a52", "#a97a45", "#c79a63", "#9c7040")[(i * 3 + int(m)) % 4]
                k.quads([[(x, -0.10, z0), (x + lean, -0.10 - a, z0), (x + lean, -0.10 - a, z1 - 0.05), (x, -0.10, z1 - 0.05)][:: s] for s in (1, -1)], c, "steel")
        for z in (S - 0.1, S * 2, S * 3, S * 4, top + 0.9):
            k.block(0, length, -0.12, -0.06, z, z + 0.07, "#4a4d4f", "paint")

    k.around(-W / 2, W / 2, 0, D, fins, "frbl")
    # the stair tower
    x0, x1 = W / 2 - 3.2, W / 2 + 0.35
    k.on(x0, -1.1, 0, lambda: (k.wall(x1 - x0, 0, top + 3.4, [(0.3, x1 - x0 - 0.3, 0.05, top + 2.6)], "#3a3d40", "paint", 0.15), [k.window(0.3, x1 - x0 - 0.3, 0.05 + j * S, min(top + 2.6, (j + 1) * S), y=0.15, cols=3, glass="#4a5a5f", floor=j * S, high=S) for j in range(F + 1)]))
    k.block(x0, x1, -0.75, 1.6, 0, top + 3.38, "#3a3d40", "paint", "yz")
    for x in (x0, x1):
        k.quads([[(x, -1.1, 0), (x, -0.7, 0), (x, -0.7, top + 3.4), (x, -1.1, top + 3.4)][:: 1 if x == x1 else -1]], "#3a3d40", "paint")
    k.block(x0 - 0.02, x1 + 0.02, -1.12, 1.62, top + 3.4, top + 3.5, "#2a2c2e", "paint")
    k.block(x0 + 0.5, x1 - 0.5, -1.32, -1.1, top - 1.7, top + 0.75, "#1f5fae", "paint")
    k.text("P", (x0 + x1) / 2, -1.33, top - 0.48, 1.7, "#ffffff", "lamp")
    k.block(-W / 2 + 0.8, -W / 2 + 6.6, -0.5, 0.2, 2.45, 2.85, "#f2b52b", "paint")
    k.text("ENTRANCE  2.10 m", -W / 2 + 3.7, -0.5, 2.65, 0.26, "#1c1d1f")
    for x in (-W / 2 + 3.6,):
        k.box((x, -0.6, 0.55), (0.3, 0.25, 1.05), "#e0a020", "paint", 0.03)
        k.bar((x + 0.1, -0.6, 0.95), (x + 2.6, -0.6, 0.95), 0.045, "#e6e4de", "paint", 8)
    return done(k, "city_garage", 2.4, 0.55)


MODELS = {f.__name__: f for f in (city_brownstone, city_townhouse_row, city_tenement, city_brick_apartment, city_loft, city_hotel, city_shop, city_retail_row, city_lit_apartment, city_balcony_block, city_garage)}

if __name__ == "__main__":
    raise SystemExit(run(MODELS))
