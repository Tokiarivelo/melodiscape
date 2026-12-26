"""Build the towers of the skyline headlessly with Blender (bpy 5): the high buildings of `build_city.py` at their real size, floor by floor,
plus the bank, the church and the shopping centre.

    ~/.venvs/bpy/bin/python scripts/blender/build_towers.py [--out apps/web/public/models] [--only city_artdeco]

A tower is judged by its outline against the sky, by the rhythm of its piers and floors, and by its foot in the street: every one has a
real entrance and a real roof. Original compositions in the manner of the epochs named in the docstrings. Metres, front to -Y.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from build_architecture import run  # noqa: E402
from town_kit import IRON, STONE, Town  # noqa: E402


def done(k: Town, name: str, reach: float = 3.0, hollow: float = 0.55):
    return k.finish(name, hollow=hollow, reach=reach, rays=18, ground=True)


def _lobby(k, x0, x1, y0, y1, high, wall=STONE, frame="#7a5f34", bay=4.6, glass="#20272b", matter="stone", cornice=True, deep=0.7):
    """The foot of a tower: tall openings between piers all round, revolving doors in the middle of the front."""

    def f(length, side):
        n = max(3, round(length / bay)) | 1
        c = length / n
        holes = [(i * c + 0.55, (i + 1) * c - 0.55, 0.05 if side == "f" and i == n // 2 else 0.6, high - 1.5) for i in range(n)]
        k.wall(length, 0, high, holes, wall, matter, deep)
        for q in holes:
            if q[2] < 0.1:
                k.window(q[0], q[1], 3.0, q[3], y=deep, cols=3, frame=frame, glass=glass, floor=0, high=high)
                m = (q[0] + q[1]) / 2
                k.lathe([(0, 1.05), (2.75, 1.05), (2.75, 1.15), (3.0, 1.15), (3.0, 0.0)], (m, deep + 0.35, 0.05), frame, "steel", "Z", 24)
                for a in range(4):
                    t = a * math.pi / 2 + 0.5
                    k.bar((m + math.cos(t) * 0.95, deep + 0.35 + math.sin(t) * 0.95, 0.1), (m + math.cos(t) * 0.95, deep + 0.35 + math.sin(t) * 0.95, 2.8), 0.03, frame, "steel", 6)
                k.block(q[0] - 0.4, q[1] + 0.4, -1.7, 0.1, 3.25, 3.45, frame, "steel")
                k.block(q[0], q[1], -1.5, 0.0, 3.22, 3.25, "#ffe2b8", "lamp", "Z")
            else:
                k.window(*q, y=deep, cols=max(2, round((q[1] - q[0]) / 1.5)), bars=[0.62], frame=frame, glass=glass, floor=0, high=high)
            k.block(q[0] - 0.55, q[0] - 0.3, -0.12, 0, 0, high - 0.6, wall, matter, "Yz")
            k.block(q[1] + 0.3, q[1] + 0.55, -0.12, 0, 0, high - 0.6, wall, matter, "Yz")
        if cornice:
            k.cornice(length, high - 0.7, 0.55, 0.8, wall, matter, 0, dentils=True)

    k.around(x0, x1, y0, y1, f)


def _levels(z0, z1, s=3.75):
    return np.linspace(z0, z1, max(1, round((z1 - z0) / s)) + 1)


def _plant(k, x0, x1, y0, y1, z, n=3, high=3.2, color="#77797a"):
    """The machine floor of a roof: louvred walls, cooling towers."""
    k.around(x0, x1, y0, y1, lambda length, s: k.wall(length, z, z + high, [], color, "batten"))
    k.deck(x0, x1, y0, y1, z + high, "#5f6263")
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        k.unit(x, (y0 + y1) / 2, z + high, min(2.4, (x1 - x0) / n * 0.7))


def city_artdeco():
    """A limestone tower of 1931: a five-storey base, wings that step back three times, a shaft of unbroken piers with grey metal spandrels,
    a crown of steel fins and glass in tiers, a mooring mast lit from inside."""
    k = Town(101)
    L, G = "#c9bea8", "#7d8084"
    a = 14.5
    _lobby(k, -a, a, -a, a, 9.0, L)

    def tier(hx, hy, z0, z1, bay=2.0, pier=1.15, corner=2.4):
        k.around(-hx, hx, -hy, hy, lambda length, s: k.piers(length, _levels(z0, z1), bay, pier, 0.35, L, G, lights=2, frame="#5d6165", head=0.55, corner=corner, between="steel"))

    def ledge(hx, hy, z, rim=1.1):
        k.around(-hx, hx, -hy, hy, lambda length, s: (k.block(0, length, 0, 0.35, z, z + rim, L, "stone", "z"), k.band(length, z + rim - 0.25, 0.25, 0.08, "#d8cfbc")))
        k.deck(-hx + 0.35, hx - 0.35, -hy + 0.35, hy - 0.35, z + 0.03)

    tier(a, a, 9.0, 24.0)
    ledge(a, a, 24)
    tier(12.6, 11.4, 24.0, 46.0)
    ledge(12.6, 11.4, 46)
    tier(10.8, 9.6, 46.0, 72.0)
    ledge(10.8, 9.6, 72)
    tier(9.2, 8.0, 72.0, 122.0, 1.9, 1.0, 2.2)
    for sx in (-1, 1):  # the wings of the shaft stop lower than its middle
        for sy in (-1, 1):
            for i in range(3):
                k.block(sx * (9.2 - i * 1.0) - 0.45, sx * (9.2 - i * 1.0) + 0.45, sy * (8.0 + 0.02) - 0.18, sy * (8.0 + 0.02) + 0.18, 100, 123.6 + i * 1.5, "#d8cfbc", "stone")
    ledge(9.2, 8.0, 122, 1.6)
    z = 122.0
    for h, r in ((7.0, 6.6), (6.0, 5.4), (5.0, 4.3)):  # the crown
        k.around(-r, r, -r * 0.9, r * 0.9, lambda length, s, z=z, h=h: k.piers(length, _levels(z, z + h, 2.4), 1.2, 0.5, 0.25, "#c4c8ca", "#8f959a", "#2c3f50", 1, "#c4c8ca", 0.8, "steel", corner=0.9, between="steel"))
        z += h
        k.block(-r - 0.25, r + 0.25, -r * 0.9 - 0.25, r * 0.9 + 0.25, z, z + 0.5, "#d3d7d9", "steel")
    n = 16
    for h, r0, r1 in ((9.0, 2.9, 2.5), (3.0, 2.2, 1.6), (2.0, 1.4, 0.8)):  # the lantern
        k.lathe([(0, r0 - 0.12), (h, r1 - 0.12)], (0, 0, z), "#ffe6b8", "lamp", "Z", n)
        for i in range(n):
            t = i * math.tau / n
            k.bar((math.cos(t) * r0, math.sin(t) * r0, z), (math.cos(t) * r1, math.sin(t) * r1, z + h), 0.13, "#c4c8ca", "steel", 6)
        for q in np.linspace(0, 1, max(2, int(h / 1.5))):
            r = r0 + (r1 - r0) * q
            k.lathe([(-0.12, r), (-0.12, r + 0.12), (0.12, r + 0.12), (0.12, r)], (0, 0, z + h * q), "#d3d7d9", "steel", "Z", n)
        z += h
        k.lathe([(0, r1 + 0.3), (0.35, r1 + 0.3), (0.5, 0.0)], (0, 0, z), "#d3d7d9", "steel", "Z", n)
    k.mast(0, 0, z + 0.3, 17, 0.55)
    return done(k, "city_artdeco")


def city_chrysler():
    """A brick tower of 1930 crowned with stainless steel: white brick piers and dark spandrels, corner quoins of grey brick, winged ornaments
    on the ledge, seven tiers of rising arches with triangular lit windows on each face, a needle."""
    k = Town(103)
    B, G, S = "#c7c2b7", "#6f7275", "#c9ced1"
    a = 13.5
    _lobby(k, -a, a, -a, a, 8.0, "#3b3a3c", "#c9a45c")

    def tier(h, z0, z1, bay=2.1, pier=0.95, corner=2.6):
        k.around(-h, h, -h, h, lambda length, s: (k.piers(length, _levels(z0, z1), bay, pier, 0.3, B, G, lights=2, frame="#4d5154", head=0.55, corner=corner, matter="brick", between="paint"), [k.block(p, p + corner * 0.62, -0.03, 0, z, z + 0.9, "#8d8d8b", "brick", "Y") for z in np.arange(z0 + 0.5, z1 - 1, 1.8) for p in (0, length - corner * 0.62)]))

    def ledge(h, z, rim=1.1):
        k.around(-h, h, -h, h, lambda length, s: (k.block(0, length, 0, 0.35, z, z + rim, B, "brick", "z"), k.band(length, z + rim - 0.2, 0.2, 0.08, S, "steel")))
        k.deck(-h + 0.35, h - 0.35, -h + 0.35, h - 0.35, z + 0.03)

    tier(a, 8, 34)
    ledge(a, 34)
    tier(11.4, 34, 58)
    ledge(11.4, 58)
    tier(9.0, 58, 112, 2.0, 0.9, 2.4)
    ledge(9.0, 112, 1.4)
    for sx in (-1, 1):  # steel eagles' heads, reduced to a beak and two wings
        for sy in (-1, 1):
            d = np.array([sx, sy]) / math.sqrt(2)
            for z in (112.6, 58.6):
                h = 9.0 if z > 100 else 11.4
                p = np.array([sx * h, sy * h])
                k.tube([(*p, z), (*(p + d * 1.2), z + 0.25), (*(p + d * 2.4), z + 0.1), (*(p + d * 3.0), z - 0.35)], np.array([0.75, 0.62, 0.40, 0.08]), S, "steel", 10)
    # the crown: on every face seven arches one inside the other, each further back and higher
    zc = 113.0
    for t in range(7):
        q = t / 6
        half = 8.2 * (1 - q) ** 0.80 + 1.15
        z0, rise = zc + 25 * q**1.12, half * 1.5 + 2.5
        back = half
        m = 26
        u = np.linspace(math.pi, 0, m + 1)
        X, Z = np.cos(u) * half, z0 + np.sin(u) * rise

        def face(length=0, X=X, Z=Z, half=half, z0=z0, rise=rise, back=back, t=t):
            zb = z0 - (0 if t == 0 else rise * 0.7)
            pts = [(-half, -back, zb), *[(x, -back, z) for x, z in zip(X, Z)], (half, -back, zb)]
            c = (0, -back, z0)
            k.add([c, *pts], [(0, i + 1, i) for i in range(1, len(pts))], S, "steel")
            # the vault behind the arch, down to the next one
            k.quads([[(X[i], -back, Z[i]), (X[i + 1], -back, Z[i + 1]), (X[i + 1], 0, Z[i + 1]), (X[i], 0, Z[i])] for i in range(m)], ("#c2c8cc", "#d2d7da")[t % 2], "steel")
            for w, o in ((0.30, 0.10), (0.12, 0.2)):  # its double rim
                k.quads([[(X[i] * (1 - w / half), -back - o, z0 + (Z[i] - z0) * (1 - w / rise)), (X[i + 1] * (1 - w / half), -back - o, z0 + (Z[i + 1] - z0) * (1 - w / rise)), (X[i + 1], -back - o, Z[i + 1]), (X[i], -back - o, Z[i])] for i in range(m)], "#dfe3e5", "steel")
                k.quads([[(X[i], -back - o, Z[i]), (X[i + 1], -back - o, Z[i + 1]), (X[i + 1], -back, Z[i + 1]), (X[i], -back, Z[i])] for i in range(m)], "#dfe3e5", "steel")
            n = max(3, 9 - t)
            for i in range(n):  # triangular windows like the rays of a sun
                g = math.pi * (i + 0.5) / n
                w = math.pi / n * 0.32
                r0, r1 = 0.60, 0.88
                p = [(-math.cos(g - w) * half * r0, z0 + math.sin(g - w) * rise * r0), (-math.cos(g + w) * half * r0, z0 + math.sin(g + w) * rise * r0), (-math.cos(g) * half * r1, z0 + math.sin(g) * rise * r1)]
                k.add([(x, -back - 0.05, z) for x, z in p], [(0, 1, 2)], "#ffe9bd", "lamp")
                e = [(x * 1.0 + (x - sum(v[0] for v in p) / 3) * 0.28, z + (z - sum(v[1] for v in p) / 3) * 0.28) for x, z in p]
                k.add([(x, -back - 0.03, z) for x, z in e], [(0, 1, 2)], "#5e6569", "steel")

        for s in range(4):
            k.on(0, 0, s * 90, face)
    zt = zc + 25 + 1.15 * 1.5 + 2.5
    k.lathe([(-3.0, 1.5), (0.0, 1.0), (5.0, 0.55), (14.0, 0.22), (26.0, 0.05), (26.0, 0.0)], (0, 0, zt), S, "steel", "Z", 12)
    return done(k, "city_chrysler")


def city_stepped_tower():
    """A slab of the thirties (Rockefeller Center): Indiana limestone in thin unbroken piers from the pavement to the sky, cast aluminium
    spandrels, the ends stepping back in shallow leaves, roof gardens on the wings."""
    k = Town(107)
    L, G = "#c3b69d", "#8a8f92"
    leaves = ((15.0, 8.5, 8.0, 40), (13.4, 7.6, 40, 72), (11.6, 6.8, 72, 100), (9.6, 6.0, 100, 122))
    _lobby(k, -15.0, 15.0, -8.5, 8.5, 8.0, L, "#8a6d3c")
    for hx, hy, z0, z1 in leaves:
        k.around(-hx, hx, -hy, hy, lambda length, s, z0=z0, z1=z1: k.piers(length, _levels(z0, z1), 1.65, 0.9, 0.42, L, G, lights=1, frame="#4f5356", head=0.56, corner=1.5, between="steel", rib=0.12))
        k.around(-hx, hx, -hy, hy, lambda length, s, z1=z1: (k.block(0, length, 0, 0.4, z1, z1 + 1.4, L, "stone", "z"), k.band(length, z1 + 1.15, 0.25, 0.07, "#d6cbb4")))
        k.deck(-hx + 0.4, hx - 0.4, -hy + 0.4, hy - 0.4, z1 + 0.05, "#6d705f")
        if z1 < 120:
            for s in (-1, 1):
                for i in range(5):
                    k.shrub(s * (hx - 1.0), -hy + 1.3 + i * (2 * hy - 2.6) / 4, z1 + 0.6, 0.55, 1.4)
    _plant(k, -6.5, 6.5, -3.6, 3.6, 122.05, 3, 4.0, "#a99e88")
    k.text("CENTER", 0, -3.65, 124.1, 1.8, "#ff5a3c", "lamp")
    k.mast(4.5, 0, 126, 12, 0.25)
    # the low wings with their gardens
    for s in (-1, 1):
        k.block(s * 15.0 - 2.2, s * 15.0 + 2.2, -11.2, -8.5, 0, 7.0, L, "stone", "z")
        k.bed(s * 15.0 - 2.0, s * 15.0 + 2.0, -11.0, -8.7, 7.0, 9, tall=1.1)
    k.paving(-12.6, 12.6, -11.5, -8.0, 0.05, "#aaa69c", 1.4)
    return done(k, "city_stepped_tower")


def city_crown_tower():
    """A tower of terracotta and limestone with a gilded crown: arcaded base, a shaft with projecting corner turrets, a colonnade under a
    steep pyramid of gold tiles with dormers and a lantern."""
    k = Town(109)
    L, R, G = "#cdbfa3", "#5f6f66", "#c99a3c"
    a = 11.5
    _lobby(k, -a, a, -a, a, 9.0, L)
    k.around(-a, a, -a, a, lambda length, s: k.piers(length, _levels(9, 27), 2.3, 1.1, 0.4, L, R, lights=2, corner=2.6, between="paint"))
    k.around(-a, a, -a, a, lambda length, s: k.cornice(length, 27, 0.9, 1.4, L, "stone", 1.1, dentils=True))
    k.deck(-a, a, -a, a, 28.4)
    b = 10.0
    k.around(-b, b, -b, b, lambda length, s: (k.piers(length, _levels(28.4, 94), 2.1, 0.95, 0.4, L, R, lights=2, corner=2.6, between="paint", rib=0.13), [k.band(length, z, 0.4, 0.16, "#dccfb5") for z in (48, 70, 90)]))
    for sx in (-1, 1):  # turrets on the corners
        for sy in (-1, 1):
            x, y = sx * b, sy * b
            k.lathe([(0, 1.5), (62, 1.5), (62.4, 1.85), (63.2, 1.85), (63.2, 1.35), (68, 1.35), (68.3, 1.6), (68.9, 1.6), (72.0, 0.35), (74.5, 0.0)], (x, y, 30), L, "stone", "Z", 12)
            k.lathe([(0, 1.62), (3.1, 0.38), (5.6, 0.03)], (x, y, 98.95), G, "steel", "Z", 12)
            for i in range(8):
                t = i * math.tau / 8
                k.bar((x + math.cos(t) * 1.45, y + math.sin(t) * 1.45, 93.4), (x + math.cos(t) * 1.45, y + math.sin(t) * 1.45, 97.9), 0.14, L, "stone", 6)
    k.around(-b, b, -b, b, lambda length, s: k.cornice(length, 94, 1.1, 1.6, L, "stone", 1.0, dentils=True))
    k.deck(-b, b, -b, b, 95.6)
    c = 7.6

    def colonnade(length, side):
        n = 6
        w = length / n
        holes = [(i * w + 0.42, (i + 1) * w - 0.42, 96.6, 103.0) for i in range(n)]
        k.wall(length, 95.6, 104.2, holes, L, "stone", 0.7)
        for q in holes:
            k.arch(q[0], q[1], 102.1, L, "stone", "#dccfb5", 0.7, 0.88, 10, 0.2)
            k.window(*q, y=0.7, cols=2, rows=3, frame="#6d5a30", glass="#3a3226", floor=96, high=8)
        for i in range(n + 1):
            x = min(max(i * w, 0.3), length - 0.3)
            k.lathe([(0, 0.42), (0.4, 0.42), (0.5, 0.30), (6.0, 0.25), (6.1, 0.42), (6.6, 0.45)], (x, -0.25, 95.9), L, "stone", "Z", 12)
        k.cornice(length, 104.0, 0.8, 1.2, L, "stone", 0.8, dentils=True)

    k.around(-c, c, -c, c, colonnade)
    z0, z1, r1 = 105.2, 123.0, 1.5
    rows, cols = 22, 16
    for s in range(4):  # the pyramid, tile by tile

        def slope(s=s):
            for j in range(rows):
                u, v = j / rows, (j + 1) / rows
                r, q = c + 0.35 + (r1 - c - 0.35) * u, c + 0.35 + (r1 - c - 0.35) * v
                zz, ww = z0 + (z1 - z0) * u, z0 + (z1 - z0) * v
                n = max(3, round(cols * (1 - u * 0.75)))
                for i in range(n):
                    f, g = i / n * 2 - 1, (i + 1) / n * 2 - 1
                    col = ("#c99a3c", "#d6aa4a", "#bd8d32", "#cfa243")[(i * 5 + j * 3) % 4]
                    k.quads([[(f * r, -r - 0.05, zz), (g * r, -r - 0.05, zz), (g * q, -q + 0.02, ww), (f * q, -q + 0.02, ww)]], col, "steel")
            for x, h in ((-3.0, 107.0), (3.0, 107.0), (0, 112.0)):
                r = c + 0.35 + (r1 - c - 0.35) * (h - z0) / (z1 - z0)
                k.block(x - 0.7, x + 0.7, -r - 0.1, -r + 1.9, h, h + 1.9, L, "stone")
                k.quads([[(x - 0.45, -r - 0.12, h + 0.2), (x + 0.45, -r - 0.12, h + 0.2), (x + 0.45, -r - 0.12, h + 1.6), (x - 0.45, -r - 0.12, h + 1.6)]], "#ffd890", "lamp")
                k.add([(x - 0.9, -r - 0.2, h + 1.9), (x + 0.9, -r - 0.2, h + 1.9), (x, -r - 0.2, h + 2.9), (x - 0.9, -r + 2.4, h + 1.9), (x + 0.9, -r + 2.4, h + 1.9), (x, -r + 2.4, h + 2.9)], [(0, 1, 2), (0, 2, 5, 3), (2, 1, 4, 5)], G, "steel")

        k.on(0, 0, s * 90, slope)
    for i in range(8):
        t = i * math.tau / 8 + 0.39
        k.bar((math.cos(t) * 1.5, math.sin(t) * 1.5, 123), (math.cos(t) * 1.5, math.sin(t) * 1.5, 127.5), 0.18, L, "stone", 8)
    k.lathe([(0, 0.95), (4.5, 0.95)], (0, 0, 123), "#ffd890", "lamp", "Z", 12)
    k.lathe([(0, 2.0), (0.5, 2.0), (0.6, 1.75), (2.6, 1.0), (4.0, 0.2), (12, 0.05), (12, 0)], (0, 0, 127.5), G, "steel", "Z", 16)
    k.block(-2, 2, -2, 2, 122.7, 123.0, L, "stone")
    return done(k, "city_crown_tower")


def city_skyscraper():
    """A black tapering tower of 1969: floors of bronze glass between black belts, five stacked diagonal braces on each face with their
    knots, a white travertine foot with a sunken court, two banded antennas."""
    k = Town(113)
    B, Z0, Z1 = "#232426", 9.0, 150.0
    N = 10

    def half(z):
        t = (np.asarray(z, float) - Z0) / (Z1 - Z0)
        return 15.5 + (9.8 - 15.5) * t, 10.0 + (6.2 - 10.0) * t

    def loop(z, out=0.0):
        hx, hy = half(z)
        u = np.linspace(-1, 1, N + 1)[:-1]
        p = np.vstack([np.column_stack([u * hx, np.full(N, -hy - out)]), np.column_stack([np.full(N, hx + out), u * hy]), np.column_stack([-u * hx, np.full(N, hy + out)]), np.column_stack([np.full(N, -hx - out), -u * hy])])
        return np.column_stack([p, np.full(len(p), z)])

    lev = np.linspace(Z0, Z1, 39)
    k.storeys(loop, lev, "#3a342c", B, 0.95, None, 0.10, 2, frame=B)
    cuts = np.linspace(Z0, Z1, 6)
    for s in range(4):  # the braces, the belts at their knots, the corner columns
        def face(s=s):
            for a, b in zip(cuts, cuts[1:]):
                w0, w1 = (half(a)[s % 2], half(b)[s % 2])
                d0, d1 = (half(a)[1 - s % 2], half(b)[1 - s % 2])
                for g in (-1, 1):
                    k.ribbon([(g * w0 * (1 - 2 * t), -(d0 + (d1 - d0) * t) - 0.35, a + (b - a) * t) for t in np.linspace(0, 1, 9)], [(1, 0, 0.45 * g)] * 9, 1.25, 0.45, B, "paint", [(0, -1, 0)] * 9)
                k.block(-w1 - 0.4, w1 + 0.4, -d1 - 0.62, -d1, b - 0.9, b + 0.7, B, "paint")
                m = (a + b) / 2
                k.block(-1.2, 1.2, -(d0 + d1) / 2 - 0.68, -(d0 + d1) / 2 - 0.2, m - 1.4, m + 1.4, B, "paint")
            for t in (-1, -0.6, -0.2, 0.2, 0.6, 1):
                k.ribbon([(t * half(z)[s % 2], -half(z)[1 - s % 2] - 0.18, z) for z in cuts], [(1, 0, 0)] * 6, 0.85 if abs(t) == 1 else 0.5, 0.35, B, "paint", [(0, -1, 0)] * 6)

        k.on(0, 0, s * 90, face)
    hx, hy = half(Z1)
    k.around(-hx, hx, -hy, hy, lambda length, s: k.wall(length, Z1, Z1 + 6.5, [], B, "batten"))
    k.deck(-hx, hx, -hy, hy, Z1 + 5.6)
    for x in (-5.2, 5.2):
        for a, b, r, c in ((0, 6, 1.1, "#c9ccce"), (6, 14, 0.75, "#e8e6e0"), (14, 20, 0.6, "#c23a2a"), (20, 27, 0.45, "#e8e6e0"), (27, 33, 0.3, "#c23a2a"), (33, 40, 0.14, "#e8e6e0")):
            k.lathe([(a, r), (b, r * 0.92), (b, 0)], (x, 0, Z1 + 5.6), c, "paint", "Z", 12)
        for b in (14, 27, 40):
            k.dome((x + 0.5 * (b < 40), 0, Z1 + 5.6 + b), (0.35, 0.35, 0.4), "#ff3b26", "lamp", 10, 6)
    _lobby(k, -15.5, 15.5, -10.0, 10.0, 9.0, "#d6cfbf", "#2a2c2e", 5.2, cornice=False)
    k.block(-16.2, 16.2, -10.7, 10.7, 8.4, 9.3, B, "paint")
    return done(k, "city_skyscraper")


def city_glass_tower():
    """An office tower of today in three glass leaves of different heights that slide past one another, white fins on one, bronze on the other,
    a sky garden between them, a lit crown."""
    k = Town(127)

    def leaf(x0, x1, y0, y1, z0, z1, glass, slab, fins, frame):
        n = [max(2, round(v / 1.55)) for v in (x1 - x0, y1 - y0)]

        def loop(z, out=0.0):
            u, v = np.linspace(x0, x1, n[0] + 1)[:-1], np.linspace(y0, y1, n[1] + 1)[:-1]
            p = np.vstack([np.column_stack([u, np.full(len(u), y0 - out)]), np.column_stack([np.full(len(v), x1 + out), v]), np.column_stack([x1 + x0 - u, np.full(len(u), y1 + out)]), np.column_stack([np.full(len(v), x0 - out), y1 + y0 - v])])
            return np.column_stack([p, np.full(len(p), z)])

        k.storeys(loop, _levels(z0, z1, 3.9), glass, slab, 0.75, fins, 0.07, 3, frame=frame)
        k.deck(x0, x1, y0, y1, z1, "#6b6e6f")
        k.around(x0, x1, y0, y1, lambda length, s: (k.quads([q for i in range(max(1, round(length / 3.1))) for a, b in [(length * i / round(length / 3.1) + 0.04, length * (i + 1) / round(length / 3.1) - 0.04)] for q in ([(a, 0.02, z1), (b, 0.02, z1), (b, 0.02, z1 + 3.2), (a, 0.02, z1 + 3.2)], [(b, 0.05, z1), (a, 0.05, z1), (a, 0.05, z1 + 3.2), (b, 0.05, z1 + 3.2)])], "#8fa9b4", "glass"), k.block(0, length, 0, 0.14, z1 + 3.2, z1 + 3.36, slab, "paint"), k.block(0, length, -0.08, 0.1, z1 - 0.1, z1 + 0.12, "#ffe2b8", "lamp")))

    leaf(-11, 3.2, -10, 5.5, 8, 128, "#46667c", "#d7dadb", 0.42, "#d7dadb")
    leaf(3.2, 11, -6.5, 10, 8, 104, "#54707a", "#8a6d4c", 0.30, "#8a6d4c")
    leaf(-7.5, 3.2, 5.5, 11, 8, 80, "#3d5566", "#c3c7c9", None, "#3a3f43")
    _lobby(k, -11, 11, -10, 11, 8.0, "#4a4e51", "#c9ccce", 5.5, cornice=False, matter="paint")
    k.deck(-11.0, 11.0, -10, 11, 8.02, "#7a7c78")
    k.rail([(3.4, -9.9), (10.9, -9.9), (10.9, -6.6)], 8.05, "glass")
    k.tree(7.3, -8.2, 8, 6.0, 1.7, leaves=600)
    k.bed(4.2, 10.2, -9.6, -6.9, 8.05, 14)
    for z, x0, x1, y0, y1 in ((80, -7.2, 2.9, 5.8, 10.7),):
        k.bed(x0, x1, y0 + 0.4, y1 - 0.4, z + 0.05, 16, tall=1.3)
        k.tree(-3, 8.2, z, 5.5, 1.6, leaves=600)
    _plant(k, -8.5, 0.5, -7.5, 3.0, 128.05, 3, 2.8)
    _plant(k, 5.0, 9.5, -4.0, 7.0, 104.05, 2, 2.6)
    k.mast(-4, -2, 131, 16, 0.4)
    k.block(2.4, 9.8, -13.4, -10, 3.9, 4.3, "#c9ccce", "paint")
    k.block(2.7, 9.5, -13.1, -10.2, 3.86, 3.9, "#ffe9c8", "lamp", "Z")
    return done(k, "city_glass_tower")


def city_glass_slab():
    """An International Style slab (1952): a thin curtain wall of green glass with polished mullions over a low podium on round columns, a
    roof garden, the machine floor behind a lattice of louvres."""
    k = Town(131)
    hx, hy, z0, z1 = 14.5, 6.6, 9.5, 92.0
    n, m = 19, 9

    def loop(z, out=0.0):
        u, v = np.linspace(-hx, hx, n + 1)[:-1], np.linspace(-hy, hy, m + 1)[:-1]
        p = np.vstack([np.column_stack([u, np.full(n, -hy - out)]), np.column_stack([np.full(m, hx + out), v]), np.column_stack([-u, np.full(n, hy + out)]), np.column_stack([np.full(m, -hx - out), -v])])
        return np.column_stack([p, np.full(len(p), z)])

    k.storeys(loop, _levels(z0, z1, 3.6), "#4a6a66", "#3f5c57", 1.05, 0.17, 0.02, 2, slab_matter="paint", frame="#d3d7d8")
    k.around(-hx, hx, -hy, hy, lambda length, s: (k.wall(length, z1, z1 + 5.5, [], "#7c8583", "batten"), k.band(length, z1 + 5.4, 0.3, 0.1, "#c9ced0", "steel"), k.band(length, z1 - 0.1, 0.25, 0.2, "#c9ced0", "steel")))
    k.deck(-hx, hx, -hy, hy, z1 + 5.2)
    for i in range(4):
        k.unit(-9 + i * 6, 0, z1 + 5.2, 2.2)
    # the podium: a storey of glass on columns, round a court
    P = "#c9c6be"
    k.block(-16, 16, -11.5, 10.5, 5.2, 5.7, P, "stone")
    k.around(-15.6, 15.6, -11.1, 10.1, lambda length, s: (k.wall(length, 5.7, 9.0, [(0.3, length - 0.3, 6.1, 8.7)], P, "stone", 0.15), k.window(0.3, length - 0.3, 6.1, 8.7, y=0.15, cols=round(length / 1.6), rooms=round(length / 6), glass="#3f5a56", frame="#c9ced0", floor=5.7, high=3.3)))
    k.deck(-15.6, 15.6, -11.1, 10.1, 9.0, "#6f735f")
    k.around(-15.6, 15.6, -11.1, 10.1, lambda length, s: k.block(0, length, 0, 0.3, 9.0, 9.7, P, "stone"))
    for x in np.linspace(-14.5, 14.5, 7):
        for y in (-10.2, 9.2):
            k.lathe([(0, 0.36), (5.2, 0.36)], (x, y, 0), "#d3d7d8", "steel", "Z", 20)
    k.around(-11.5, 11.5, -6.0, 6.0, lambda length, s: k.window(0, length, 0.05, 5.2, y=0, cols=round(length / 1.9), rooms=round(length / 6), bars=[0.55], glass="#28322f", frame="#c9ced0", floor=0, high=5.4))
    k.paving(-16, 16, -11.8, 10.8, 0.06, "#b9b4a8", 1.6)
    k.bed(-15, -3, -10.6, -7.6, 9.0, 24, tall=1.0)
    k.bed(3, 15, -10.6, -7.6, 9.0, 24, tall=1.0)
    for x in (-10, 9):
        k.tree(x, -9.2, 9.0, 5.2, 1.7, leaves=600)
    return done(k, "city_glass_slab")


def _round(rx, ry, power, n):
    a = np.arange(n) * math.tau / n
    c, s = np.cos(a), np.sin(a)
    return np.column_stack([np.sign(c) * np.abs(c) ** (2 / power) * rx, np.sign(s) * np.abs(s) ** (2 / power) * ry])


def city_round_tower():
    """A round tower of flats: scalloped balconies of white concrete like the petals of a corn cob over a spiral car park, a round lit
    restaurant on the roof."""
    k = Town(137)
    P, R = 16, 9.4
    C = "#dcd8ce"

    def petals(z, r=R, amp=1.55, sub=5, out=0.0):
        a = np.arange(P * sub) * math.tau / (P * sub)
        w = np.abs(np.sin(a * P / 2)) ** 0.75
        rr = r + amp * w + out
        return np.column_stack([np.cos(a) * rr, np.sin(a) * rr, np.full(len(a), z)])

    def core(z, out=0.0, r=8.6, n=48):
        a = np.arange(n) * math.tau / n
        return np.column_stack([np.cos(a) * (r + out), np.sin(a) * (r + out), np.full(n, z)])

    # the car park: open rings, a car's nose on each
    for j in range(8):
        z = 6.0 + j * 2.7
        k.loft([petals(z - 0.3), petals(z)], C, "paint")
        k.cap(petals(z - 0.3), "#a8a49b", "stone", True)
        k.cap(petals(z), "#8f8c85", "stone")
        k.loft([petals(z), petals(z + 0.55)], C, "paint")
        k.loft([petals(z, out=-0.12), petals(z + 0.55, out=-0.12)], C, "paint", inward=True)
        k.loft([core(z, r=3.6, n=24), core(z + 2.4, r=3.6, n=24)], "#8f8c85", "stone")
        for i in range(P):
            if (i * 5 + j * 3) % 4 == 0:
                continue
            t = (i + 0.5) * math.tau / P
            c = ("#8a2a24", "#26292c", "#b8bcc0", "#2f4a66", "#e4e2dc")[(i + j * 2) % 5]
            k.on(math.cos(t) * 8.1, math.sin(t) * 8.1, math.degrees(t), lambda z=z, c=c: (k.box((0, 0, z + 0.55), (3.6, 1.65, 0.62), c, "paint", 0.12), k.box((-0.35, 0, z + 1.05), (1.9, 1.4, 0.5), "#16191c", "glass", 0.14), k.box((0, 0, z + 0.2), (2.9, 1.7, 0.36), "#17181a", "rubber", 0.05)))
    z = 6.0 + 8 * 2.7
    lev = np.linspace(z, z + 84, 29)
    k.storeys(core, lev, "#4d6470", C, 0.25, None, 0.02, 3, frame="#c9ccce")
    for u in lev:
        k.loft([petals(u - 0.22), petals(u)], C, "paint")
        k.cap(petals(u - 0.22), "#bfbbb1", "paint", True)
        k.cap(petals(u), "#a8a49b", "stone")
        if u < lev[-1]:
            k.loft([petals(u, out=-0.06), petals(u + 0.38, out=-0.06)], C, "paint")
            k.tube(np.vstack([petals(u + 1.0, out=-0.1), petals(u + 1.0, out=-0.1)[:1]]), 0.03, "#5a5e60", "paint", 5, False)
    for i in range(P):  # the walls between the flats
        t = i * math.tau / P
        k.on(0, 0, math.degrees(t), lambda: k.block(8.4, R + 0.25, -0.09, 0.09, z, lev[-1], C, "paint", "zZ"))
    zt = lev[-1]
    k.storeys(lambda q, out=0.0: core(q, out, 7.2, 40), [zt, zt + 3.4, zt + 6.8], "#6a5030", "#c9ccce", 0.3, 0.12, 0.3, 5, frame="#c9ccce")
    k.loft([core(zt + 6.8, 0.8, 7.2, 40), core(zt + 7.4, 0.8, 7.2, 40)], C, "paint")
    k.cap(core(zt + 7.4, 0.8, 7.2, 40), "#6b6e6f", "stone")
    k.lathe([(0, 2.6), (4.0, 2.6), (4.0, 0)], (0, 0, zt + 7.4), C, "paint", "Z", 24)
    k.mast(0, 0, zt + 11.4, 14, 0.4)
    # the foot
    k.storeys(lambda q, out=0.0: core(q, out, 8.0, 40), [0, 5.7], "#2a3236", "#7a7c7a", 0.35, 0.1, 0.1, 4, frame="#c9ccce")
    k.cap(core(0.06, 3.0, 8.6, 48), "#a9a69f", "stone")
    k.loft([core(0, 3.0), core(0.06, 3.0)], "#8f8c85", "stone")
    for i in range(8):
        t = i * math.tau / 8 + 0.2
        k.bar((math.cos(t) * 9.6, math.sin(t) * 9.6, 0), (math.cos(t) * 9.6, math.sin(t) * 9.6, 5.7), 0.4, C, "paint", 14)
    return done(k, "city_round_tower")


def city_oval_block():
    """An oval office block: ribbons of white metal and glass that swell and thin as they go round, the top floors set back behind a
    planted terrace, a glass drum over the hall."""
    k = Town(139)
    N, rx, ry = 72, 15.0, 11.4

    def loop(z, out=0.0, k0=1.0):
        t = (z - 5) / 40
        s = 1 + 0.05 * math.sin(math.pi * np.clip(t, 0, 1)) - 0.03 * t
        return np.column_stack([_round(rx * s * k0 + out, ry * s * k0 + out, 2.35, N), np.full(N, z)])

    lev = np.linspace(5.4, 41.4, 10)
    k.storeys(loop, lev, "#4c6a78", "#e2e0da", 1.15, None, 0.16, 3, frame="#8d9498")
    a = np.arange(N + 1) * math.tau / N
    for j, z in enumerate(lev[1:-1]):  # the ribbons: an eyebrow whose depth goes round in a wave
        d = 0.55 + 0.45 * np.sin(a * 2 + j * 0.7)
        p = np.vstack([loop(z), loop(z)[:1]])
        nrm = np.column_stack([np.cos(a), np.sin(a) * rx / ry, np.zeros(N + 1)])
        nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        k.ribbon(p + nrm * (d[:, None] / 2 + 0.05) + (0, 0, 0.05), nrm, d + 0.1, 0.16, "#eceae4", "paint", np.tile((0, 0, 1.0), (N + 1, 1)))
    k.cap(loop(41.4, 0.16), "#6f735f", "stone")
    k.loft([loop(41.4, 0.16), loop(42.3, 0.16)], "#e2e0da", "paint")
    k.loft([loop(41.4, -0.1), loop(42.3, -0.1)], "#e2e0da", "paint", inward=True)
    k.storeys(lambda z, out=0.0: np.column_stack([_round(rx * 0.76 + out, ry * 0.72 + out, 2.35, 48), np.full(48, z)]), [41.4, 45.2, 49.0], "#5a7480", "#e2e0da", 0.5, 0.2, 0.25, 4, frame="#c9ccce")
    k.cap(np.column_stack([_round(rx * 0.76 + 0.5, ry * 0.72 + 0.5, 2.35, 48), np.full(48, 49.4)]), "#77797a", "stone")
    k.loft([np.column_stack([_round(rx * 0.76 + 0.5, ry * 0.72 + 0.5, 2.35, 48), np.full(48, z)]) for z in (49.0, 49.4)], "#e2e0da", "paint")
    for i in range(3):
        k.unit(-5 + i * 5, 1.5, 49.4, 2.3)
    for i in range(30):  # the garden of the terrace
        t = i * math.tau / 30 + 0.1
        k.shrub(math.cos(t) * 13.0, math.sin(t) * 9.7, 41.5, 0.55, 1.1)
    _s = lambda z, out=0.0: np.column_stack([_round(12.6 + out, 9.2 + out, 2.35, 48), np.full(48, z)])
    k.storeys(_s, [0.0, 5.0], "#28343a", "#8d8f8e", 0.2, 0.12, 0.1, 6, frame="#c9ccce")
    k.cap(loop(5.4, 0.2), "#d6d2c8", "paint", True)
    k.loft([loop(5.0, 0.2), loop(5.4, 0.2)], "#e2e0da", "paint")
    for i in range(14):
        t = i * math.tau / 14
        q = _round(14.0, 10.5, 2.35, 14)[i]
        k.lathe([(0, 0.32), (5.0, 0.42)], (*q, 0), "#dcd9d1", "paint", "Z", 16)
    k.cap(np.column_stack([_round(15.8, 12.2, 2.35, 48), np.full(48, 0.06)]), "#b3aea4", "stone")
    k.loft([np.column_stack([_round(15.8, 12.2, 2.35, 48), np.full(48, z)]) for z in (0, 0.06)], "#8f8c85", "stone")
    return done(k, "city_oval_block")


def city_curved_tower():
    """A tower bent like a sail along its length: convex front of blue glass, concave back, the two ends as thin white blades that run past the
    roof, an inclined top."""
    k = Town(149)
    n, R = 26, 26.0
    half = math.radians(33)
    zt = 118.0

    def loop(z, out=0.0):
        t = np.linspace(-half, half, n + 1)
        f = np.column_stack([np.sin(t) * (R + out), -np.cos(t) * (R + out) + R - 6.5])
        g = np.column_stack([np.sin(t) * (R - 12.5 - out) * 1.22, -np.cos(t) * (R - 12.5 - out) + R - 6.5 - 0.6])[::-1]
        p = np.vstack([f, g])
        return np.column_stack([p, np.full(len(p), z)])

    lev = np.linspace(7.0, zt, 31)
    k.storeys(loop, lev, "#48708c", "#c9d0d4", 0.7, None, 0.10, 3, frame="#8d9aa2")
    top = loop(zt)
    lift = top.copy()
    lift[:, 2] = zt + 3.0 + 9.0 * (lift[:, 0] - lift[:, 0].min()) / np.ptp(lift[:, 0])
    k.loft([top, lift], "#9fb3bf", "glass")
    k.loft([top, lift], "#9fb3bf", "glass", inward=True)
    k.tube(np.vstack([lift, lift[:1]]), 0.16, "#dfe3e5", "paint", 6, False)
    k.deck(-9, 9, -4.5, 3.5, zt + 0.02)
    _plant(k, -6, 6, -3.8, 1.5, zt + 0.05, 3, 2.6)
    for i in range(0, 2 * n + 2, 3):
        k.bar(top[i], lift[i], 0.08, "#dfe3e5", "paint", 6)
    for e in (0, n + 1):  # the blades at the ends
        s = -1 if e == 0 else 1
        a, b = loop(0)[0 if s < 0 else n], loop(0)[-1 if s < 0 else n + 1]
        d = (b - a) / np.linalg.norm(b - a)
        o = np.array([d[1], -d[0], 0]) * (1 if np.dot([d[1], -d[0]], [s, 0]) > 0 else -1)
        a, b = a - d * 1.6, b + d * 1.0
        h = zt + (5.0 if s < 0 else 15.0)
        c = [a + o * 0.15, b + o * 0.15, b + o * 0.85, a + o * 0.85]
        for i in range(4):
            p, q = c[i], c[(i + 1) % 4]
            z = [0, 30, 60, 90, h]
            k.quads([[(*(p[:2] if s > 0 else q[:2]), u), (*(q[:2] if s > 0 else p[:2]), u), (*(q[:2] if s > 0 else p[:2]), v), (*(p[:2] if s > 0 else q[:2]), v)] for u, v in zip(z, z[1:])], "#e6e5e0", "paint")
        k.quads([[(*v[:2], h) for v in (c if s > 0 else c[::-1])]], "#e6e5e0", "paint")
    k.storeys(lambda z, out=0.0: loop(z, out - 1.4), [0.0, 6.5], "#26343d", "#8d8f8e", 0.2, 0.1, 0.05, 6, frame="#c9ccce")
    k.loft([loop(6.5, 0.2), loop(7.0, 0.2)], "#e6e5e0", "paint")
    k.quads([[loop(6.5, 0.2)[2 * n + 1 - i], loop(6.5, 0.2)[2 * n - i], loop(6.5, 0.2)[i + 1], loop(6.5, 0.2)[i]] for i in range(n)], "#d6d2c8", "paint")
    for i in range(0, n + 1, 4):
        k.lathe([(0, 0.35), (6.5, 0.42)], (*loop(0, -0.5)[i][:2], 0), "#dcd9d1", "paint", "Z", 14)
    k.block(-4, 4, -10.8, -6.0, 4.0, 4.3, "#dfe3e5", "paint")
    k.block(-3.7, 3.7, -10.5, -6.2, 3.96, 4.0, "#ffe9c8", "lamp", "Z")
    k.paving(-14.5, 14.5, -10.9, 3.0, 0.05, "#b3aea4", 1.5)
    return done(k, "city_curved_tower")


def city_prism_tower():
    """A crystal: a square foot that turns into an octagon and back into a square set at 45 degrees, eight tall triangles of glass that each
    mirror another part of the sky, steel on the edges, a lit crown and a needle."""
    k = Town(151)
    h, z0, z1 = 12.0, 14.0, 138.0
    m = 8  # panes on each of the eight sides

    def ring(z, out=0.0):
        t = np.clip((z - z0) / (z1 - z0), 0, 1)
        a = h * np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
        b = h * np.array([(0, -1), (1, 0), (0, 1), (-1, 0)], float)
        p = []
        for i in range(4):  # corners shrink to the middles
            p.append(a[i] * (1 - t) + b[i - 1] * t)
            p.append(a[i] * (1 - t) + b[i] * t)
        p = np.array(p)
        r = np.vstack([p[i] + (p[(i + 1) % 8] - p[i]) * np.linspace(0, 1, m + 1)[:-1, None] for i in range(8)])
        if out:
            r = r * (1 + out / np.maximum(np.linalg.norm(r, axis=1), 1e-6))[:, None]
        return np.column_stack([r, np.full(len(r), z)])

    lev = np.linspace(z0, z1, 34)
    k.storeys(ring, lev, "#4a7184", "#6f8b98", 0.45, None, 0.03, 2, frame="#9fb0b8", only=lambda i, j: np.linalg.norm(ring(lev[j] + 0.4)[i] - ring(lev[j] + 0.4)[(i + 1) % (8 * m)]) > 0.25)
    for i in range(4):
        a = h * np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)[i]
        for q in (h * np.array([(0, -1), (1, 0), (0, 1), (-1, 0)], float)[j] for j in (i - 1, i)):
            k.bar((*a, z0), (*q, z1), 0.22, "#dfe5e8", "steel", 8)
    top = ring(z1, 0.1)
    k.loft([top, ring(z1, 0.1) + (0, 0, 1.4)], "#c8f0f5", "lamp")
    k.loft([ring(z1, 0.1) + (0, 0, 1.4), ring(z1, 0.1) + (0, 0, 4.4)], "#8fa9b4", "glass")
    k.loft([ring(z1, 0.1) + (0, 0, 1.4), ring(z1, 0.1) + (0, 0, 4.4)], "#8fa9b4", "glass", inward=True)
    b = h * np.array([(0, -1), (1, 0), (0, 1), (-1, 0)], float)
    for i in range(4):
        p, q = b[i], b[(i + 1) % 4]
        k.bar((*p, z1 + 4.4), (*q, z1 + 4.4), 0.2, "#dfe5e8", "steel", 8)
    k.cap(ring(z1) - (0, 0, 0.1), "#6b6e6f", "stone")
    k.on(0, 0, 45, lambda: _plant(k, -5, 5, -5, 5, z1, 2, 3.0))
    k.mast(0, 0, z1 + 3, 30, 0.7)
    # the foot: a screen of glass blades
    k.around(-h, h, -h, h, lambda length, s: (k.window(0.3, length - 0.3, 0.05, z0 - 1.0, y=0.6, cols=12, rows=3, rooms=5, glass="#2b4350", frame="#9fb0b8", floor=0, high=6.5), k.block(0, length, 0, 0.7, z0 - 1.0, z0, "#c3ced3", "paint"), [k.quads([[(x, 0.05, 0.3), (x + 0.42, 0.45, 0.3), (x + 0.42, 0.45, z0 - 1), (x, 0.05, z0 - 1)][:: g] for g in (1, -1)], "#9fc0c8", "glass") for x in np.arange(0.5, length - 0.6, 0.85) if s != "f" or abs(x - length / 2) > 2.6]))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.block(sx * h - 0.5, sx * h + 0.5, sy * h - 0.5, sy * h + 0.5, 0, z0, "#c3ced3", "steel", "z")
    k.block(-2.6, 2.6, -h - 2.4, -h + 0.4, 4.4, 4.7, "#dfe5e8", "paint")
    k.block(-2.4, 2.4, -h - 2.2, -h + 0.2, 4.36, 4.4, "#e6f7fa", "lamp", "Z")
    k.paving(-h - 1.2, h + 1.2, -h - 2.6, h + 0.8, 0.05, "#b3b1aa", 1.6)
    return done(k, "city_prism_tower")


def city_bank():
    """A temple of money: steps, a portico of six fluted Corinthian columns under a carved pediment, bronze doors, a rusticated body with tall
    windows, a balustrade, a low dome with a lantern."""
    k = Town(157)
    L, B = "#cfc6b4", "#6d5230"
    W, D, P = 14.4, 12.0, 1.5
    for i in range(9):
        y = -4.1 + i * 0.32
        k.block(-W / 2, W / 2, y, 0.5, P * i / 9, P * (i + 1) / 9, L, "stone", "Yz")
    zc, H = P, 8.4
    for i in range(6):  # the columns, fluted
        x = -W / 2 + 0.95 + i * (W - 1.9) / 5
        y = -0.55
        k.block(x - 0.62, x + 0.62, y - 0.62, y + 0.62, zc, zc + 0.18, L, "stone", "z")
        k.lathe([(0.18, 0.60), (0.26, 0.64), (0.36, 0.60), (0.40, 0.52), (0.46, 0.55), (0.54, 0.55), (0.60, 0.47)], (x, y, zc), L, "stone", "Z", 24)
        n = 72
        a = np.arange(n) * math.tau / n
        fl = 1 - 0.055 * np.clip(np.cos(a * 20), 0, 1) ** 0.6 * 1.0
        s = [np.column_stack([np.cos(a) * r * fl + x, np.sin(a) * r * fl + y, np.full(n, zc + z)]) for z, r in ((0.60, 0.47), (2.8, 0.465), (5.2, 0.435), (7.35, 0.395))]
        k.loft(s, L, "stone")
        k.lathe([(7.35, 0.42), (7.42, 0.45), (7.48, 0.40), (7.9, 0.46), (8.18, 0.62), (8.22, 0.62)], (x, y, zc), L, "stone", "Z", 24)
        for r, z, m, h, o in ((0.42, 7.5, 10, 0.34, 0.16), (0.44, 7.74, 10, 0.36, 0.24)):  # acanthus leaves
            for j in range(m):
                t = (j + (0.5 if z > 7.6 else 0)) * math.tau / m
                c, q = math.cos(t), math.sin(t)
                k.quads([[(x + c * r - q * 0.12, y + q * r + c * 0.12, zc + z), (x + c * r + q * 0.12, y + q * r - c * 0.12, zc + z), (x + c * (r + o) + q * 0.06, y + q * (r + o) - c * 0.06, zc + z + h), (x + c * (r + o) - q * 0.06, y + q * (r + o) + c * 0.06, zc + z + h)][:: g] for g in (1, -1)], L, "stone")
        k.block(x - 0.62, x + 0.62, y - 0.62, y + 0.62, zc + 8.22, zc + H, L, "stone")
    # the entablature and the pediment
    z = zc + H
    k.block(-W / 2, W / 2, -1.15, 1.8, z, z + 0.75, L, "stone")
    k.on(-W / 2, -1.15, 0, lambda: (k.band(W, z + 0.24, 0.02, 0.03, L), k.band(W, z + 0.5, 0.02, 0.05, L)))
    k.block(-W / 2 + 0.05, W / 2 - 0.05, -1.10, 1.8, z + 0.75, z + 1.6, L, "stone")
    k.text("SAVINGS BANK", 0, -1.10, z + 1.17, 0.5, "#8f8570", "stone", 0.04)
    k.on(-W / 2, -1.15, 0, lambda: k.cornice(W, z + 1.6, 0.6, 0.6, L, "stone", 0, dentils=True))
    zp, rp, hw = z + 2.2, 2.3, W / 2 + 0.6
    k.add([(-hw + 0.5, -1.1, zp), (hw - 0.5, -1.1, zp), (0, -1.1, zp + rp - 0.12)], [(0, 1, 2)], L, "stone")
    for g in (-1, 1):
        q = [(g * hw, zp), (0, zp + rp), (0, zp + rp + 0.42), (g * hw, zp + 0.42)]
        front = [(x, -1.75, y) for x, y in q]
        back = [(x, 1.8, y) for x, y in q]
        k.quads([front if g < 0 else front[::-1]], L, "stone")
        k.quads([[front[3], front[2], back[2], back[3]][:: 1 if g < 0 else -1]], "#8f8f88", "steel")
        k.quads([[front[0], back[0], back[1], front[1]][:: 1 if g < 0 else -1], [front[0], front[3], back[3], back[0]][:: 1 if g < 0 else -1]], L, "stone")
        for i in range(24):
            t = (i + 0.5) / 24
            k.block(g * hw * (1 - t) - 0.08, g * hw * (1 - t) + 0.08, -1.55, -1.1, zp + rp * t - 0.16, zp + rp * t + 0.02, L, "stone")
    k.lathe([(-0.14, 0.0), (-0.16, 0.5), (-0.10, 0.62), (-0.18, 0.72), (0, 0.80)], (0, -1.12, zp + 0.95), L, "stone", "Y", 28)  # a medallion with sheaves
    for g in (-1, 1):
        for i in range(7):
            k.tube([(g * (1.0 + i * 0.32), -1.14, zp + 0.18), (g * (1.25 + i * 0.36), -1.22, zp + 0.55 + 0.35 * (1 - i / 7)), (g * (1.5 + i * 0.4), -1.14, zp + 0.5 + 0.55 * (1 - i / 7))], np.array([0.06, 0.13, 0.04]), L, "stone", 7)
    # the wall behind the portico, and the body
    top = zc + H + 2.2

    def f(length, side):
        n = 5 if side == "f" else 4
        c = length / n
        holes = [(i * c + c / 2 - 0.85, i * c + c / 2 + 0.85, P if (side == "f" and i == 2) else P + 1.4, P + 6.6) for i in range(n)]
        k.wall(length, 0, top, holes, L, "stone", 0.45)
        for q in holes:
            t = k.arch(q[0], q[1], P + 5.75, L, "stone", L, 0.45, 0.85, 14, 0.3)
            if q[2] == P:
                k.block(q[0], q[1], 0.35, 0.45, P, P + 4.4, B, "steel", "Yz")
                for u in (0, 1):
                    for v in range(4):
                        a = q[0] + 0.12 + u * 0.8
                        k.box((a + 0.33, 0.34, P + 0.62 + v * 1.02), (0.6, 0.05, 0.84), "#7d6038", "steel", 0.02)
                        k.lathe([(-0.06, 0.0), (-0.04, 0.12), (0.0, 0.16)], (a + 0.33, 0.32, P + 0.62 + v * 1.02), B, "steel", "Y", 14)
                k.window(q[0], q[1], P + 4.4, t, y=0.4, cols=3, frame=B, floor=P)
            else:
                k.window(q[0], q[1], q[2], t, y=0.45, cols=3, rows=4, frame=B, floor=P, high=6.5, glass="#1c211f")
                k.block(q[0] - 0.2, q[1] + 0.2, -0.22, 0, q[2] - 0.28, q[2], L, "stone", "Y")
        if side != "f":
            for z in np.arange(P + 0.1, top - 2.4, 0.62):
                for a, b in zip([0, *[h[1] + 0.35 for h in holes]], [*[h[0] - 0.35 for h in holes], length]):
                    k.block(a, b, -0.06, 0, z + 0.02, z + 0.60, L, "stone", "Y")
            k.cornice(length, top - 0.6, 0.6, 0.7, L, "stone", 0, dentils=True)
        k.band(length, 0, P, 0.12, L)

    k.around(-W / 2, W / 2, 1.8, 1.8 + D, f)
    k.deck(-W / 2, W / 2, 1.8, 1.8 + D, top + 0.05)

    def balusters(length, side):
        n = round(length / 0.42)
        k.block(0, length, 0.1, 0.5, top + 0.05, top + 0.28, L, "stone")
        k.block(0, length, 0.08, 0.52, top + 1.05, top + 1.22, L, "stone")
        for i in range(n + 1):
            x = 0.2 + (length - 0.4) * i / n
            if i % 8 == 0:
                k.block(x - 0.22, x + 0.22, 0.07, 0.53, top + 0.05, top + 1.3, L, "stone")
            else:
                k.lathe([(0, 0.08), (0.12, 0.08), (0.3, 0.12), (0.5, 0.06), (0.65, 0.06), (0.77, 0.09)], (x, 0.3, top + 0.28), L, "stone", "Z", 8)

    k.around(-W / 2, W / 2, 1.8, 1.8 + D, balusters, "rbl")
    cy = 1.8 + D / 2 + 0.4
    k.lathe([(0, 4.4), (1.9, 4.4), (1.9, 4.75), (2.2, 4.75), (2.2, 4.3)], (0, cy, top), L, "stone", "Z", 40)
    for i in range(16):
        t = i * math.tau / 16
        k.on(math.cos(t) * 4.36, cy + math.sin(t) * 4.36, math.degrees(t) + 90, lambda: k.window(-0.45, 0.45, top + 0.55, top + 1.6, y=-0.08, cols=2, frame=B, floor=top))
    m = 13
    prof = [(2.2 + math.sin(i / m * math.pi / 2) * 3.0, math.cos(i / m * math.pi / 2) * 4.25 + 0.001) for i in range(m + 1)]
    k.lathe(prof, (0, cy, top), "#6d9484", "paint", "Z", 48)
    for i in range(16):
        t = i * math.tau / 16
        k.tube([(math.cos(t) * (r + 0.02), cy + math.sin(t) * (r + 0.02), top + z) for z, r in prof[:-1]], 0.07, "#5f8576", "paint", 6, False)
    for i in range(8):
        t = i * math.tau / 8
        k.bar((math.cos(t) * 0.8, cy + math.sin(t) * 0.8, top + 5.1), (math.cos(t) * 0.8, cy + math.sin(t) * 0.8, top + 6.7), 0.09, L, "stone", 8)
    k.lathe([(0, 0.5), (1.6, 0.5)], (0, cy, top + 5.1), "#ffe2b0", "lamp", "Z", 12)
    k.lathe([(0, 1.05), (0.2, 1.05), (0.9, 0.35), (1.0, 0.1), (2.2, 0.03), (2.2, 0)], (0, cy, top + 6.7), "#6d9484", "paint", "Z", 20)
    for x in (-W / 2 - 0.0, W / 2 - 0.9):  # lamps on the cheeks of the steps
        k.block(x, x + 0.9, -4.2, -1.2, 0, P + 0.1, L, "stone", "z")
        q = x + 0.45
        k.lathe([(0, 0.3), (0.15, 0.3), (0.3, 0.08), (2.4, 0.06), (2.5, 0.14)], (q, -3.6, P + 0.1), "#2c2f30", "cast", "Z", 12)
        k.dome((q, -3.6, P + 2.85), (0.26, 0.26, 0.3), "#ffe6c0", "lamp", 16, 10)
        k.dome((q, -3.6, P + 2.80), (0.26, 0.26, 0.24), "#ffe6c0", "lamp", 16, 6, (0, 0, -1))
    return done(k, "city_bank", 2.2, 0.6)


def city_church():
    """A parish church of brick and stone: a west tower with a belfry and a slated broach spire, a rose window over a deep porch, a nave with
    buttresses and pointed windows of coloured glass, a steep slate roof."""
    k = Town(163)
    R, L, T = "#8d5140", "#cbbfa6", "#4a5058"
    W, D, E = 9.4, 15.0, 7.2  # nave
    ridge = E + 6.0

    def lancet(a, b, z0, spring, wall, matter="brick", deep=0.35, glass=("#7a2f3a", "#2f4a7a", "#b98a34", "#2f6a4d"), y=0.0):
        """A pointed window: two arcs of a radius equal to its width."""
        w, c = b - a, (a + b) / 2
        top = spring + w * 0.866
        n = 7
        t = np.linspace(0, math.pi / 3, n + 1)
        lx, lz = b - w * np.cos(t), spring + w * np.sin(t)
        rx = a + w * np.cos(t)
        for i in range(n):
            k.quads([[(lx[i], y, lz[i]), (lx[i + 1], y, lz[i + 1]), (lx[i + 1], y, top), (lx[i], y, top)], [(rx[i + 1], y, lz[i + 1]), (rx[i], y, lz[i]), (rx[i], y, top), (rx[i + 1], y, top)]], wall, matter)
            k.quads([[(lx[i + 1], y, lz[i + 1]), (lx[i], y, lz[i]), (lx[i], y + deep, lz[i]), (lx[i + 1], y + deep, lz[i + 1])], [(rx[i], y, lz[i]), (rx[i + 1], y, lz[i + 1]), (rx[i + 1], y + deep, lz[i + 1]), (rx[i], y + deep, lz[i])]], L, "stone")
            for x, s in ((lx, -1), (rx, 1)):  # the stone ring
                o = [(x[j] + s * 0.22 * math.cos(t[j]), lz[j] + 0.22 * math.sin(t[j]) + 0.02) for j in (i, i + 1)]
                q = [(x[i], y - 0.05, lz[i]), (x[i + 1], y - 0.05, lz[i + 1]), (o[1][0], y - 0.05, o[1][1]), (o[0][0], y - 0.05, o[0][1])]
                k.quads([q if s < 0 else q[::-1]], L, "stone")
                q = [(o[0][0], y - 0.05, o[0][1]), (o[1][0], y - 0.05, o[1][1]), (o[1][0], y, o[1][1]), (o[0][0], y, o[0][1])]
                k.quads([q if s < 0 else q[::-1]], L, "stone")
        for x in (a - 0.24, b + 0.02):
            k.block(x, x + 0.22, y - 0.05, y, z0, spring, L, "stone", "Y")
        k.block(a - 0.3, b + 0.3, y - 0.14, y, z0 - 0.2, z0, L, "stone", "Y")
        rows, cols = max(3, round((top - z0) / 0.5)), max(2, round(w / 0.32))
        for j in range(rows):  # leaded glass
            for i in range(cols):
                u, v = a + w * i / cols, a + w * (i + 1) / cols
                p, q = z0 + (top - z0) * j / rows, z0 + (top - z0) * (j + 1) / rows
                g = glass[(i * 2 + j * 3 + (i * j) % 3) % 4] if 0 < j < rows - 1 and (i + j) % 2 else "#6f7a72"
                k.quads([[(u, y + deep - 0.02, p), (v, y + deep - 0.02, p), (v, y + deep - 0.02, q), (u, y + deep - 0.02, q)]], g, "glass")
            k.block(a, b, y + deep - 0.05, y + deep, z0 + (top - z0) * j / rows - 0.015, z0 + (top - z0) * j / rows + 0.015, "#2a2b2c", "paint", "YxX")
        k.quads([[(a, y + deep + 0.05, z0), (b, y + deep + 0.05, z0), (b, y + deep + 0.05, top), (a, y + deep + 0.05, top)]], "#241f1c", "plain")
        for i in range(1, cols):
            k.block(a + w * i / cols - 0.015, a + w * i / cols + 0.015, y + deep - 0.05, y + deep, z0, top, "#2a2b2c", "paint", "YzZ")
        if w > 1.3:
            k.block(c - 0.07, c + 0.07, y + deep - 0.14, y + deep, z0, spring + w * 0.45, L, "stone", "YzZ")
        return top

    x0, y0 = -W / 2 - 1.0, 0.0
    bays = 5

    def flank(length, side):
        c = length / bays
        holes = [(i * c + c / 2 - 0.62, i * c + c / 2 + 0.62, 2.0, 5.0 + 1.24 * 0.866) for i in range(bays)]
        k.wall(length, 0, E, holes, R, "brick", 0.35, (L, "stone"))
        for q in holes:
            lancet(q[0], q[1], 2.0, 5.0, R)
        for i in range(bays + 1):  # buttresses with weathered tops
            x = min(max(i * c, 0.35), length - 0.35)
            k.block(x - 0.35, x + 0.35, -0.95, 0, 0, 3.0, R, "brick", "Yz")
            k.block(x - 0.35, x + 0.35, -0.60, 0, 3.0, 5.4, R, "brick", "Yz")
            for a, b, z, h in ((-0.99, -0.58, 3.0, 0.55), (-0.64, 0.0, 5.4, 0.9)):
                k.add([(x - 0.4, a, z), (x + 0.4, a, z), (x + 0.4, b, z + h), (x - 0.4, b, z + h), (x - 0.4, b, z), (x + 0.4, b, z)], [(0, 1, 2, 3), (0, 3, 4), (1, 5, 2)], L, "stone")
        k.band(length, 1.2, 0.18, 0.08, L)
        k.band(length, E - 0.25, 0.25, 0.14, L)
        k.tube([(0, -0.62, E + 0.02), (length, -0.62, E + 0.02)], 0.07, "#4a4d4f", "paint", 8)

    k.around(x0, x0 + W, y0, y0 + D, flank, "rl")

    def gable(length, side):
        door = (length / 2 - 1.1, length / 2 + 1.1, 0.3, 3.0 + 2.2 * 0.866)
        holes = [door] if side == "f" else [(length / 2 - 1.3, length / 2 + 1.3, 2.2, 5.0)]
        k.wall(length, 0, E, holes, R, "brick", 0.6, (L, "stone"))
        n = 14
        for i in range(n):  # the triangle, in strips so that its shade is fine
            a, b = i / n, (i + 1) / n
            u, v = length / 2 * a, length / 2 * b
            k.quads([[(u, 0, E + (ridge - E) * a), (length - u, 0, E + (ridge - E) * a), (length - v, 0, E + (ridge - E) * b), (v, 0, E + (ridge - E) * b)]], R, "brick")
        if side == "f":
            lancet(door[0], door[1], 0.3, 3.0, R, deep=0.6, glass=("#5a4a3a",) * 4)
            for s in (0, 1):
                k.block(door[0] + 0.02 + s * 1.1, door[0] + 1.08 + s * 1.1, 0.46, 0.56, 0.3, 3.0, "#5a3a26", "wood", "Yz")
                for z in (0.8, 2.4):
                    k.block(door[0] + 0.1 + s * 1.1, door[0] + 0.95 + s * 1.1, 0.44, 0.46, z, z + 0.08, IRON, "cast")
            for i in range(3):
                k.block(door[0] - 0.6 - i * 0.2, door[1] + 0.6 + i * 0.2, -0.5 - i * 0.34, 0, 0.3 - (i + 1) * 0.1, 0.3 - i * 0.1, L, "stone", "Yz")
            c, zr, r = length / 2, E + 1.4, 1.35  # the rose
            k.lathe([(-0.02, 0), (-0.02, r)], (c, 0, zr), "#5a6a78", "glass", "Y", 40)
            for q, w in ((r, 0.16), (0.42, 0.09)):
                k.tube([(c + math.cos(t) * q, -0.06, zr + math.sin(t) * q) for t in np.linspace(0, math.tau, 41)], w, L, "stone", 8, False)
            for i in range(12):
                t = i * math.tau / 12
                k.bar((c + math.cos(t) * 0.42, -0.06, zr + math.sin(t) * 0.42), (c + math.cos(t) * r, -0.06, zr + math.sin(t) * r), 0.05, L, "stone", 6)
                g = t + math.tau / 24
                p = [(c + math.cos(g + o) * q, -0.04, zr + math.sin(g + o) * q) for o, q in ((-0.18, 0.55), (0.18, 0.55), (0.2, 1.15), (-0.2, 1.15))]
                k.quads([p, p[::-1]], ("#8a2f3a", "#2f4a8a", "#b98a34")[i % 3], "glass")
        else:
            lancet(length / 2 - 1.3, length / 2 + 1.3, 2.2, 5.0 - 2.6 * 0.866 + 0.0, R)

    k.around(x0, x0 + W, y0, y0 + D, gable, "fb")
    o, m = 0.65, x0 + W / 2  # the slate roof
    for g in (-1, 1):
        e = m + g * (W / 2 + o)
        zl = E - (ridge - E) / (W / 2) * o
        n = 12
        for j in range(n):
            a, b = j / n, (j + 1) / n
            q = [(e + (m - e) * a, -0.35, zl + (ridge - zl) * a + 0.12), (e + (m - e) * a, D + 0.35, zl + (ridge - zl) * a + 0.12), (e + (m - e) * b, D + 0.35, zl + (ridge - zl) * b + 0.12), (e + (m - e) * b, -0.35, zl + (ridge - zl) * b + 0.12)]
            k.quads([q if g > 0 else q[::-1]], T, "tile")
        for y in (-0.36, D + 0.36):  # stone copings on the gables
            k.quads([[(e, y, zl - 0.1), (m, y, ridge - 0.12), (m, y, ridge + 0.3), (e, y, zl + 0.3)][:: 1 if (g < 0) == (y < 0) else -1]], L, "stone")
            y1 = y + (0.36 if y < 0 else -0.36)
            q = [(e, y, zl + 0.3), (m, y, ridge + 0.3), (m, y1, ridge + 0.3), (e, y1, zl + 0.3)]
            k.quads([q if (g < 0) == (y < 0) else q[::-1]], L, "stone")
        k.quads([[(m + g * W / 2, -0.3, E - 0.05), (m + g * W / 2, D + 0.3, E - 0.05), (e, D + 0.3, zl + 0.05), (e, -0.3, zl + 0.05)][:: 1 if g < 0 else -1]], "#5b4636", "wood")
    k.tube([(m, -0.35, ridge + 0.14), (m, D + 0.35, ridge + 0.14)], 0.13, "#7a4a3a", "stone", 8)
    for y in (-0.2, D + 0.2):
        k.block(m - 0.07, m + 0.07, y - 0.07, y + 0.07, ridge + 0.2, ridge + 1.5, L, "stone")
        k.block(m - 0.4, m + 0.4, y - 0.07, y + 0.07, ridge + 0.95, ridge + 1.1, L, "stone")
    # the tower at the corner of the front
    s, tx, ty = 4.0, x0 + W - 0.4, -0.6
    zb, zt = 13.0, 18.4

    def tower(length, side):
        c = length / 2
        low = [(c - 0.45, c + 0.45, 3.0, 6.0 + 0.78)] if side in "fr" else []
        bell = [(c - 1.25, c - 0.2, zb + 0.6, zb + 3.6 + 0.9), (c + 0.2, c + 1.25, zb + 0.6, zb + 3.6 + 0.9)]
        k.wall(length, 0, zt, [*low, *bell], R, "brick", 0.4, (L, "stone"))
        for q in low:
            lancet(q[0], q[1], 3.0, 6.0, R)
        for q in bell:
            w = q[1] - q[0]
            lancet(q[0], q[1], q[2], q[3] - w * 0.866, R, glass=("#2b2826",) * 4)
            for i in range(9):  # louvres of the belfry
                z = q[2] + 0.1 + i * 0.36
                k.quads([[(q[0], 0.08, z), (q[1], 0.08, z), (q[1], 0.32, z + 0.26), (q[0], 0.32, z + 0.26)]], "#6a5a4a", "wood")
        for z, h, o in ((1.2, 0.2, 0.1), (8.2, 0.26, 0.14), (zb - 0.1, 0.3, 0.18)):
            k.band(length, z, h, o, L)
        k.cornice(length, zt - 0.2, 0.35, 0.6, L, "stone", 0.5)
        for a in (0.0, length - 0.55):
            for z, o in ((8.2, 0.5), (zb, 0.32), (zt - 0.3, 0.18)):
                k.block(a, a + 0.55, -o, 0, 0 if z == 8.2 else (8.2 if z == zb else zb), z, R, "brick", "Yz")
                k.quads([[(a - 0.04, -o - 0.04, z), (a + 0.59, -o - 0.04, z), (a + 0.59, 0, z + 0.5), (a - 0.04, 0, z + 0.5)]], L, "stone")
        k.lathe([(-0.08, 0.0), (-0.08, 0.78), (-0.14, 0.78), (-0.14, 0.9), (0, 0.9)], (c, 0, 10.6), "#e9e3d2", "paint", "Y", 32)  # the clock
        for i in range(12):
            t = i * math.tau / 12
            k.bar((c + math.sin(t) * 0.60, -0.09, 10.6 + math.cos(t) * 0.60), (c + math.sin(t) * 0.72, -0.09, 10.6 + math.cos(t) * 0.72), 0.02, IRON, "paint", 5)
        k.bar((c, -0.10, 10.6), (c + 0.30, -0.10, 10.85), 0.028, IRON, "paint", 5)
        k.bar((c, -0.10, 10.6), (c - 0.12, -0.10, 11.18), 0.02, IRON, "paint", 5)

    k.around(tx, tx + s, ty, ty + s, tower)
    cx, cy, zs = tx + s / 2, ty + s / 2, zt + 0.4
    a = np.arange(8) * math.tau / 8 + math.pi / 8
    n, hs, r0 = 14, 13.5, s / 2 / math.cos(math.pi / 8) + 0.12
    for j in range(n):
        u, v = j / n, (j + 1) / n
        k.quads([[(cx + math.cos(a[i]) * r0 * (1 - u), cy + math.sin(a[i]) * r0 * (1 - u), zs + hs * u), (cx + math.cos(a[(i + 1) % 8]) * r0 * (1 - u), cy + math.sin(a[(i + 1) % 8]) * r0 * (1 - u), zs + hs * u), (cx + math.cos(a[(i + 1) % 8]) * r0 * (1 - v), cy + math.sin(a[(i + 1) % 8]) * r0 * (1 - v), zs + hs * v), (cx + math.cos(a[i]) * r0 * (1 - v), cy + math.sin(a[i]) * r0 * (1 - v), zs + hs * v)] for i in range(8)], T if j % 3 else "#5a6068", "tile")
    for i in range(8):
        k.bar((cx + math.cos(a[i]) * r0, cy + math.sin(a[i]) * r0, zs), (cx, cy, zs + hs), 0.07, "#6b7078", "steel", 5)
    for sx in (-1, 1):  # the broaches and small pinnacles
        for sy in (-1, 1):
            px, py = cx + sx * (s / 2 - 0.05), cy + sy * (s / 2 - 0.05)
            k.lathe([(0, 0.34), (1.3, 0.30), (1.35, 0.42), (1.5, 0.42), (3.2, 0.0)], (px, py, zt + 0.2), L, "stone", "Z", 8)
    k.deck(tx - 0.2, tx + s + 0.2, ty - 0.2, ty + s + 0.2, zt + 0.4, "#6b6e6f")
    k.bar((cx, cy, zs + hs - 0.2), (cx, cy, zs + hs + 1.7), 0.04, "#c9a24a", "steel", 6)
    k.bar((cx - 0.4, cy, zs + hs + 1.15), (cx + 0.4, cy, zs + hs + 1.15), 0.035, "#c9a24a", "steel", 6)
    k.dome((cx, cy, zs + hs), (0.16, 0.16, 0.16), "#c9a24a", "steel", 12, 8)
    for q in ((x0 - 0.4, -1.6), (x0 + 1.5, -1.9)):
        k.shrub(*q, 0, 0.7, 1.1)
    k.paving(m - 1.6, m + 1.6, -3.0, -0.6, 0.02, "#a39d92", 0.8)
    return done(k, "city_church", 2.0, 0.6)


def city_mall():
    """A shopping centre on its own block: two wings of shop fronts round a glazed hall under a wave of timber, a parking court with trees,
    lamps and cars in front."""
    k = Town(167)
    W, D = 62.0, 24.0
    y0, H = 4.0, 9.6
    C, T = "#d3cfc5", "#a8784e"

    def front(length, side):
        n = 6
        c = length / n
        holes = [(i * c + 0.3, (i + 1) * c - 0.3, 0.0, 4.3) for i in range(n)]
        k.wall(length, 0, H, holes, C, "stone", 0.4)
        names = ("FASHION", "MUSIC", "SPORT") if side == "f" else ("",) * 3
        cols = ("#2a2d30", "#7a2a2a", "#23415c", "#2d5a46", "#6a4a7a", "#3a3a3a")
        for i, q in enumerate(holes):
            if side == "f":
                k.shop(q[0], q[1], 4.3, cols[(i + int(k.at[0][3])) % 6], names[i // 2] if i % 2 == 0 else ("SHOES", "BOOKS", "TOYS")[i // 2], door="rl"[i % 2], high=4.6, lamps=False, riser=0.25)
            else:
                k.quads([[(q[0], 0.4, 0), (q[1], 0.4, 0), (q[1], 0.4, 4.3), (q[0], 0.4, 4.3)]], "#8f8c85", "batten")
        m = int(length / 0.9)
        for i in range(m):  # upright fins of wood over the shops
            x = 0.45 + i * 0.9
            h = 0.6 + 0.35 * math.sin(i * 0.55)
            k.block(x - 0.06, x + 0.06, -h * 0.8, 0, 5.0, H - 0.5, T, "wood", "Y")
        k.band(length, 4.55, 0.3, 1.5 if side == "f" else 0.1, "#3a3d40", "paint")
        k.band(length, H - 0.3, 0.5, 0.35, "#3a3d40", "paint")

    for x0, x1 in ((-W / 2, -10.0), (10.0, W / 2)):
        k.around(x0, x1, y0, y0 + D, front, "f" + ("l" if x0 < 0 else "r") + "b")
        k.flat_roof(x0, x1, y0, y0 + D, H, 0.6, C, "stone", C, units=4)
        for i in range(24):
            k.panel(x0 + 2.0 + (i % 12) * 1.3, y0 + 3 + (i // 12) * 2.0, H + 0.05)
    # the hall: glass, a roof that rises and falls on tree-shaped columns
    n = 40
    xs = np.linspace(-13, 13, n + 1)

    def wave(x, y):
        return 11.6 + 2.0 * math.cos(x / 13 * math.pi) + 0.7 * math.sin(y * 0.22)

    ys = np.linspace(y0 - 5.0, y0 + D + 1, 22)
    for z, c, m, g in ((0.0, "#c9ccce", "steel", 1), (-0.45, T, "wood", -1)):
        k.quads([[(a, c0, wave(a, c0) + z), (b, c0, wave(b, c0) + z), (b, d0, wave(b, d0) + z), (a, d0, wave(a, d0) + z)][::g] for a, b in zip(xs, xs[1:]) for c0, d0 in zip(ys, ys[1:])], c, m)
    for y in (ys[0], ys[-1]):
        k.quads([[(a, y, wave(a, y) - 0.45), (b, y, wave(b, y) - 0.45), (b, y, wave(b, y)), (a, y, wave(a, y))][:: 1 if y < 10 else -1] for a, b in zip(xs, xs[1:])], T, "wood")
    for x in (-13, 13):
        k.quads([[(x, a, wave(x, a) - 0.45), (x, b, wave(x, b) - 0.45), (x, b, wave(x, b)), (x, a, wave(x, a))][:: 1 if x > 0 else -1] for a, b in zip(ys, ys[1:])], T, "wood")
    for x in np.arange(-12.4, 12.5, 1.55):
        k.tube([(x, y, wave(x, y) - 0.6) for y in ys], 0.09, "#8a5f38", "wood", 6, False)
    for y in (y0, y0 + D):
        def glass(y=y):
            m = 12
            for i in range(m):
                a, b = 20.0 * i / m, 20.0 * (i + 1) / m
                h = min(wave(a - 10, y), wave(b - 10, y)) - 0.6
                if i in (5, 6) and y == y0:
                    k.window(a, b, 0.05, 2.9, y=0, cols=2, frame="#3a3d40", glass="#2a363b", floor=0, high=5)
                    k.window(a, b, 2.9, h, y=0, bars=[0.5], frame="#3a3d40", glass="#3c525c", floor=0, high=5)
                else:
                    k.window(a, b, 0.05, h, y=0, bars=[0.25, 0.5, 0.75], frame="#3a3d40", glass="#3c525c", floor=0, high=5)
        k.on(-10 if y == y0 else 10, y, 0 if y == y0 else 180, glass)
    for x in (-9.2, -3.2, 3.2, 9.2):
        y = y0 - 3.4
        k.bar((x, y, 0), (x, y, 7.0), 0.26, "#8a5f38", "wood", 12)
        for a in range(6):
            t = a * math.tau / 6
            q = (x + math.cos(t) * 2.2, y + math.sin(t) * 1.3)
            k.tube([(x, y, 6.6), (x + math.cos(t) * 0.7, y + math.sin(t) * 0.5, 8.6), (*q, wave(*q) - 0.45)], np.array([0.17, 0.14, 0.10]), "#8a5f38", "wood", 8)
    k.text("GALLERIA", 0, y0 - 5.05, wave(0, y0 - 5) - 1.25, 1.35, "#ffe9c4", "lamp")
    k.block(-4.6, 4.6, y0 - 5.0, y0 - 4.9, wave(0, y0 - 5) - 2.1, wave(0, y0 - 5) - 1.95, "#8a5f38", "wood")
    # the court: bays, islands of trees, lamps, cars
    yb = -25.0
    k.deck(-W / 2, W / 2, yb, y0 - 7.0, 0.03, "#4a4b4d")
    k.paving(-W / 2, W / 2, y0 - 7.0, y0, 0.12, "#b3aea4", 1.8)
    cols = ("#b8bcc0", "#26292c", "#8a2a24", "#2f4a66", "#e4e2dc", "#55595c", "#6f7f5a")
    for r, y in enumerate((-7.0, -15.2, -22.2)):
        for i in range(21):
            x = -28.5 + i * 2.7
            if abs(x) < 1.6:
                continue
            isle = i in (3, 17, 7, 13) and r == 1
            k.block(x - 1.39, x - 1.31, y - 2.4, y + 2.4, 0.035, 0.045, "#d9d8d2", "paint", "z")
            if isle:
                k.block(x - 1.2, x + 1.2, y - 2.3, y + 2.3, 0.03, 0.2, "#a9a59c", "stone", "z")
                k.bed(x - 1.05, x + 1.05, y - 2.1, y + 2.1, 0.16, 8)
                k.tree(x, y, 0.15, 6.4, 1.9, leaves=700)
            elif (i * 7 + r * 5) % 5 < 3:
                k.on(x, y, 90 if (i + r) % 3 else -90, lambda i=i, r=r: k.car(cols[(i * 3 + r) % 7]), 0.04)
    for x in (-20, 0, 20):
        for y in (-11.2, -19):
            k.bar((x, y, 0), (x, y, 7.5), 0.07, "#3a3d40", "paint", 8)
            for g in (-1, 1):
                k.box((x + g * 0.75, y, 7.5), (1.3, 0.28, 0.08), "#3a3d40", "paint", 0.02)
                k.box((x + g * 0.95, y, 7.45), (0.8, 0.2, 0.03), "#fff0d4", "lamp", 0.0)
    k.bed(-W / 2 + 0.3, -4.0, yb + 0.2, yb + 1.6, 0.05, 40)
    k.bed(4.0, W / 2 - 0.3, yb + 0.2, yb + 1.6, 0.05, 40)
    return done(k, "city_mall", 3.0, 0.55)


MODELS = {f.__name__: f for f in (city_artdeco, city_chrysler, city_stepped_tower, city_crown_tower, city_skyscraper, city_glass_tower, city_glass_slab, city_round_tower, city_oval_block, city_curved_tower, city_prism_tower, city_bank, city_church, city_mall)}

if __name__ == "__main__":
    raise SystemExit(run(MODELS))
