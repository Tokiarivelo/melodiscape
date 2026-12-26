"""Where people live and work in a real town, at real size (bpy 5): one street never looks like the next.

    ~/.venvs/bpy/bin/python scripts/blender/build_homes.py --out <scratch> [--only home_paris,...]

Metres, Z up, the front looks at -Y, garden walls and front gardens included. Subjects: a Paris block of 1870 under zinc, three canal
houses of Amsterdam, a half-timbered row of Alsace, a machiya of Kyoto, the two-storey suburban house of Japanese animation with its
wall, gate and bicycle, a gallery block of Japanese flats, a hillside villa of white cubes in the anime manner, a Craftsman bungalow, a
clapboard family house, white flats with coloured loggias, a brick mansion block of London, a warehouse by the water, a works under
saw-tooth roofs, a greenhouse nursery, a water tower turned into a home, a Mediterranean house round its court.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from quarter_kit import GREENS, IRON, Quarter  # noqa: E402

TAU = math.tau


def _iron_balcony(k, a, b, z, out=0.7, color=IRON) -> None:
    """A stone slab with a wrought rail of bars and rings."""
    k.block(a, b, -out, 0.02, z - 0.16, z, "#d8ccb2", "stone")
    k.block(a + 0.03, b - 0.03, -out + 0.03, -out + 0.07, z + 0.92, z + 0.97, color, "paint")
    k.block(a + 0.03, b - 0.03, -out + 0.03, -out + 0.07, z + 0.10, z + 0.14, color, "paint")
    n = max(2, int((b - a) / 0.16))
    for i in range(n + 1):
        x = a + 0.05 + (b - a - 0.1) * i / n
        k.bar((x, -out + 0.05, z), (x, -out + 0.05, z + 0.95), 0.009, color, "paint", 4)
        if i % 2 == 0 and i < n:
            t = np.linspace(0, TAU, 7)
            k.tube([(x + 0.08 + 0.065 * math.cos(v), -out + 0.05, z + 0.52 + 0.14 * math.sin(v)) for v in t], 0.008, color, "paint", 4)
    for x in (a + 0.05, b - 0.05):
        k.bar((x, -out + 0.05, z + 0.94), (x, 0, z + 0.94), 0.014, color, "paint", 4)


def home_paris():
    """A Paris block of 1870: shops and a carriage door, a stone front with a running balcony at the second and fifth floors, tall
    windows with shutters, a zinc attic with dormers, brick stacks."""
    k = Quarter(501)
    W, D, Z, S = 21.0, 14.0, 4.2, 3.25
    ST, TR = "#d9cbab", "#e6dbc2"
    F = 5
    top = Z + F * S

    def f(length, side):
        if side == "f":
            k.wall(length, 0, Z, [(0.6, 7.6, 0, Z - 0.35), (8.9, 12.1, 0.02, 3.7), (13.4, 20.4, 0, Z - 0.35)], ST, "ashlar", 0.4)
            k.shop(0.6, 7.6, Z - 0.35, "#6b2430", "BOULANGERIE", door="r", awn=("#6b2430", "#f1e6cc"))
            k.shop(13.4, 20.4, Z - 0.35, "#1f3a56", "FROMAGER", door="l")
            k.door(8.9, 12.1, 0.02, 3.7, "#2f4a3c", y=0.4, glazed=0.0)
            for x in (9.7, 11.3):
                for z in (0.9, 2.2):
                    k.box((x, 0.36, z + 0.25), (1.1, 0.05, 0.95), "#2f4a3c", "paint", 0.03)
            k.shelves(1.0, 6.0, 0.85, 0.05, 1.3, 3, ("#c98a45", "#d9a05a", "#b87838", "#e2b878"))
        else:
            k.wall(length, 0, Z, [], ST, "ashlar", 0.3)

        def win(q, i, j):
            k.window(*q, y=0.24, cols=2, rows=3, frame="#ece6d6", floor=q[2] - 0.05, high=S)
            k.block(q[0] - 0.18, q[0], -0.05, 0, q[2], q[3], TR, "stone"), k.block(q[1], q[1] + 0.18, -0.05, 0, q[2], q[3], TR, "stone")
            k.block(q[0] - 0.24, q[1] + 0.24, -0.10, 0, q[3], q[3] + 0.26, TR, "stone")
            if j in (0, 1, 2) and side in "f":
                k.block(q[0] - 0.36, q[1] + 0.36, -0.26, 0, q[3] + 0.26, q[3] + 0.36, TR, "stone")
                for x in (q[0] - 0.2, q[1] + 0.06):
                    k.block(x, x + 0.14, -0.2, 0, q[3] - 0.08, q[3] + 0.26, TR, "stone")
            for s in (-1, 1):  # folded shutters
                x = q[0] - 0.22 - 0.36 if s < 0 else q[1] + 0.22
                if side in "fb" and j not in (1, 4):
                    k.block(x, x + 0.36, -0.05, -0.01, q[2] + 0.02, q[3], "#c9cbc4", "batten", "Y")
            if j not in (1, 4) and side == "f":
                k.on(0, 0.12, 0, lambda: _iron_balcony(k, q[0] - 0.05, q[1] + 0.05, q[2], 0.2))

        k.rows(length, Z, F, S, 7 if side in "fb" else 4, 1.15, 2.35, ST, "ashlar", 0.25, 0.24, win)
        k.band(length, Z - 0.1, 0.4, 0.22, TR)
        if side == "f":
            for j in (1, 4):
                _iron_balcony(k, 0.1, length - 0.1, Z + j * S + 0.22, 0.85)
                for i in range(15):
                    x = 0.4 + i * (length - 0.8) / 14
                    k.block(x - 0.09, x + 0.09, -0.55, 0, Z + j * S - 0.28, Z + j * S + 0.06, TR, "stone")
        k.cornice(length, top - 0.1, 0.6, 0.65, TR, "stone", 0.6)

    k.around(-W / 2, W / 2, 0, D, f)
    k.mansard(-W / 2, W / 2, 0, D, top + 0.55, 3.0, 1.35, "#66717a", "steel", 6, 3, TR)
    for x in (-W / 2 + 0.6, W / 2 - 1.7):
        k.chimney(x + 0.5, 7.0, top + 3.0, 2.6, 0.7, 3.2, "#b0654a", 5)
    k.chimney(1.5, 8.6, top + 3.3, 1.8, 1.8, 0.7, "#b0654a", 5)
    k.paving(-W / 2, W / 2, -2.4, 0.35, 0.03, "#a5a097", 1.0)
    return k.end("home_paris")


def home_canal():
    """Three canal houses of Amsterdam, one step, one neck, one bell gable: tall white windows, hoisting beams, steps with railings, a
    bicycle."""
    k = Quarter(503)
    D, Z, S = 12.5, 0.9, 3.15
    x = -9.3
    specs = ((6.0, "#6b3d30", "step", 4, "#243b33"), (5.8, "#3f3a38", "neck", 4, "#6b2430"), (6.8, "#8c5a44", "bell", 3, "#1f3a56"))
    W = sum(s[0] for s in specs)
    for n, (w, br, gable, F, door) in enumerate(specs):
        top = Z + F * S
        white = "#eeeadf"

        def front():
            k.block(-0.0, w, -0.07, 0, 0, Z, "#8d877c", "stone")
            nw = 3

            def win(q, i, j):
                if j == 0 and i == (0 if n != 1 else 2):
                    k.block(q[0] - 0.14, q[1] + 0.14, -0.08, 0.25, q[3] - 0.0, q[3] + 0.22, white, "stone")
                    k.door(q[0], q[1], Z, q[3] - 0.55, door, y=0.25, glazed=0.2)
                    k.window(q[0], q[1], q[3] - 0.55, q[3], y=0.25, cols=2, frame=white)
                    for s in range(5):
                        k.block(q[0] - 0.25, q[1] + 0.25, -0.28 * (5 - s), 0, 0, Z * (s + 1) / 5, "#9d9788", "stone", "z")
                    for e in (q[0] - 0.22, q[1] + 0.22):
                        k.tube([(e, -1.35, 0.0), (e, -1.35, 0.95), (e, -0.1, Z + 0.95)], 0.02, IRON, "paint", 6)
                    return
                k.window(*q, y=0.1, cols=2, bars=[0.36, 0.68], frame=white, floor=q[2] - 0.6, high=S, wide=0.08)
                k.block(q[0] - 0.05, q[1] + 0.05, -0.08, 0.1, q[2] - 0.1, q[2], white, "stone")
                k.block(q[0] - 0.05, q[1] + 0.05, -0.02, 0, q[3], q[3] + 0.25, "#7d3a2a", "brick")

            k.rows(w, Z, F, S, nw, 1.12, 2.15, br, "brick", 0.55, 0.12, win)
            # the gable hides the roof
            z, m = top, w / 2
            if gable == "step":
                N = 6
                for i in range(N):
                    h = w / 2 * (1 - i / (N + 0.2))
                    k.block(m - h, m + h, 0, 0.3, z + i * 0.62, z + (i + 1) * 0.62 + 0.01, br, "brick")
                    for e in (-1, 1):
                        k.block(m + e * h - (0.5 if e > 0 else 0.06), m + e * h + (0.06 if e > 0 else 0.5), -0.06, 0.36, z + (i + 1) * 0.62, z + (i + 1) * 0.62 + 0.12, white, "stone")
                peak = z + N * 0.62
            else:
                nk = 1.45 if gable == "neck" else 1.7
                peak = z + 3.7
                k.block(m - nk, m + nk, 0, 0.3, z, peak, br, "brick")
                t = np.linspace(0, 1, 12)
                for e in (-1, 1):  # the scrolls or the bell's curve
                    curve = [(nk + (m - nk) * (1 - math.sin(v * math.pi / 2)), z + 2.7 * v ** (0.8 if gable == "bell" else 1.3)) for v in t]
                    for (p, a), (q, b) in zip(curve, curve[1:]):
                        r = [(m + e * nk, 0, a), (m + e * p, 0, a), (m + e * q, 0, b), (m + e * nk, 0, b)]
                        k.quads([r[:: e]], br if gable == "bell" else white, "brick" if gable == "bell" else "stone")
                    k.tube([(m + e * p, 0.05, a) for p, a in curve], 0.11, white, "stone", 6)
                h = np.linspace(0, math.pi, 11)
                k.quads([[(m, -0.05, peak), (m + (nk + 0.15) * math.cos(p), -0.05, peak + 0.85 * math.sin(p)), (m + (nk + 0.15) * math.cos(q), -0.05, peak + 0.85 * math.sin(q)), (m, -0.05, peak)] for p, q in zip(h, h[1:])], white, "stone")
                k.quads([[(m + (nk + 0.15) * math.cos(p), -0.05, peak + 0.85 * math.sin(p)), (m + (nk + 0.15) * math.cos(p), 0.35, peak + 0.85 * math.sin(p)), (m + (nk + 0.15) * math.cos(q), 0.35, peak + 0.85 * math.sin(q)), (m + (nk + 0.15) * math.cos(q), -0.05, peak + 0.85 * math.sin(q))] for p, q in zip(h, h[1:])], white, "stone")
                k.block(m - nk - 0.2, m + nk + 0.2, -0.12, 0.35, peak - 0.12, peak + 0.06, white, "stone")
            k.on(m - 0.55, -0.04, 0, lambda: k.window(0, 1.1, z + 0.5, z + 2.1, y=0, cols=2, rows=2, frame=white))
            k.box((m, -0.55, peak - 0.45), (0.16, 1.3, 0.2), "#4a3a2c", "wood", 0.02)
            k.tube([(m, -1.1, peak - 0.55), (m, -1.1, peak - 0.85), (m + 0.06, -1.1, peak - 0.95), (m, -1.1, peak - 1.02), (m - 0.07, -1.1, peak - 0.94)], 0.018, IRON, "steel", 5)

        k.on(x, 0, 0, front)
        # roof: ridge from front to back
        rz = top + 3.4
        for e in (-1, 1):
            ex, m = x + w / 2 + e * w / 2, x + w / 2
            q = [(ex, 0.15, top), (ex, D, top), (m, D, rz), (m, 0.15, rz)]
            k.quads([q if e > 0 else q[::-1]], ("#5b4a44", "#4d545a", "#7d4434")[n], "tile")
        for y, e in ((D, -1),):
            q = [(x, y, top), (x + w, y, top), (x + w / 2, y, rz)]
            k.quads([[*q, q[2]][:: e]], br, "brick")
        k.on(x + w, D, 180, lambda: k.rows(w, 0, F, (top) / F, 2, 1.1, 1.7, br, "brick", 1.0, 0.15))
        if n != 1:
            k.on(x if n == 0 else x + w, D if n == 0 else 0, -90 if n == 0 else 90, lambda: k.rows(D, Z - 0.9, F, S, 4, 1.0, 1.9, br, "brick", 1.45, 0.12, lambda q, i, j: k.window(*q, y=0.12, cols=2, bars=[0.6], frame="#eeeadf", floor=q[2] - 0.6, high=S), top - (Z - 0.9) - F * S))
        if n == 1:
            for e in (0, w):  # taller than its neighbour: the wall above it
                q = [(x + e, 0, top - S), (x + e, D, top - S), (x + e, D, top), (x + e, 0, top)]
                k.quads([q if e else q[::-1]], br, "brick")
        k.chimney(x + w / 2 + 1.2, 7.5, rz - 1.4, 2.2, 0.9, 0.7, br, 2)
        x += w
    k.paving(-W / 2, W / 2, -3.0, 0.2, 0.03, "#8d6a5a", 0.5)

    def bike():
        for a in (-0.52, 0.52):
            t = np.linspace(0, TAU, 21)
            k.tube([(a + 0.33 * math.cos(v), 0, 0.35 + 0.33 * math.sin(v)) for v in t], 0.018, "#17181a", "rubber", 6)
            for v in t[:-1:2]:
                k.bar((a, 0, 0.35), (a + 0.32 * math.cos(v), 0, 0.35 + 0.32 * math.sin(v)), 0.003, "#b9bdbf", "steel", 3)
        for p, q in (((-0.52, 0.35), (-0.15, 0.82)), ((-0.15, 0.82), (-0.05, 0.32)), ((-0.05, 0.32), (-0.52, 0.35)), ((-0.05, 0.32), (0.38, 0.85)), ((-0.15, 0.78), (0.38, 0.85)), ((0.38, 0.95), (0.52, 0.35))):
            k.bar((p[0], 0, p[1]), (q[0], 0, q[1]), 0.02, "#2f6f5a", "paint", 6)
        k.box((-0.18, 0, 0.92), (0.24, 0.14, 0.06), "#26282a", "rubber", 0.02)
        k.bar((0.36, -0.28, 1.02), (0.36, 0.28, 1.02), 0.013, "#b9bdbf", "steel", 5)

    k.on(-0.4, -0.45, 6, bike, 0.03)
    k.on(5.0, -0.5, -4, bike, 0.03)
    return k.end("home_canal")


def home_timber():
    """Three half-timbered houses of Alsace, each its own colour: jettied floors, crossed braces, carved windows with shutters and
    geraniums, steep roofs of flat tiles, a wrought sign."""
    k = Quarter(509)
    D, Z, S = 11.0, 3.1, 2.75
    OAK = "#5a4030"
    specs = ((6.2, "#d9a23c", "#8a2a24", 2, "WINSTUB"), (5.4, "#7fa3b5", "#3f5a6a", 3, None), (7.0, "#c9705a", "#e9dcc0", 2, "BRETZEL"))
    W = sum(s[0] for s in specs)
    x = -W / 2
    for n, (w, col, sh, F, sign) in enumerate(specs):
        top = Z + F * S
        peak = top + w * 0.72

        def front():
            k.wall(w, 0, Z, [(0.5, 1.7, 0.05, 2.4), (2.3, w - 0.5, 0.75, 2.4)], "#cbb58f", "ashlar", 0.3)
            k.door(0.5, 1.7, 0.05, 2.4, sh if n != 2 else "#6b3d2a", y=0.3, glazed=0.4)
            k.window(2.3, w - 0.5, 0.75, 2.4, y=0.3, cols=3, rows=2, frame=OAK, floor=0, high=Z)
            for j in range(F):
                out = -0.32 * (j + 1)
                z = Z + j * S

                def storey():
                    k.block(-0.0, w, -0.02, 0.4, z - 0.08, z + 0.16, OAK, "wood")
                    for i in range(int(w / 0.62)):  # joist ends under the jetty
                        k.block(0.2 + i * 0.62, 0.36 + i * 0.62, 0.0, 0.42, z - 0.26, z - 0.08, OAK, "wood")
                    m = 2 if w < 6.5 else 3
                    c = w / m
                    holes = [(i * c + (c - 1.1) / 2, i * c + (c + 1.1) / 2, z + 0.95, z + 2.3) for i in range(m)]
                    k.wall(w, z + 0.1, z + S, holes, col, "stone", 0.16)
                    k.quads([[(0, 0, z - 0.08), (w, 0, z - 0.08), (w, 0.4, z - 0.08), (0, 0.4, z - 0.08)][::-1]], OAK, "wood")
                    posts = sorted({0.09, w - 0.09, *[v for h in holes for v in (h[0] - 0.09, h[1] + 0.09)]})
                    for p in posts:
                        k.beam((p, z + 0.16), (p, z + S - 0.1), 0.17, 0.05, OAK)
                    for h in (z + 0.92, z + 2.36):
                        k.beam((0, h), (w, h), 0.14, 0.05, OAK)
                    for p, q in zip(posts, posts[1:]):
                        if q - p > 0.55:
                            if any(abs(p - (h[0] - 0.09)) < 0.01 for h in holes):  # St Andrew's cross under the window
                                k.beam((p, z + 0.2), (q, z + 0.9), 0.11, 0.045, OAK), k.beam((q, z + 0.2), (p, z + 0.9), 0.11, 0.045, OAK)
                            else:
                                k.beam((p, z + 0.2), (q, z + S - 0.15), 0.13, 0.045, OAK)
                    for h in holes:
                        k.casement(h, 0.14, "#efe8d6", (2, 3), floor=z, high=S, shutters=sh, flowers=True)
                    for s in (0.0, w):  # the sides of the jetty
                        q = [(s, 0, z - 0.08), (s, 0.32 * (j + 1) + 0.1, z - 0.08), (s, 0.32 * (j + 1) + 0.1, z + S), (s, 0, z + S)]
                        k.quads([q if s else q[::-1]], col, "stone")

                k.on(0, out, 0, storey)
            out = -0.32 * F

            def gable():
                q = [(0, 0, top), (w, 0, top), (w / 2, 0, peak), (w / 2, 0, peak)]
                k.quads([q], col, "stone")
                k.beam((0, top + 0.08), (w, top + 0.08), 0.18, 0.05, OAK)
                for t in (0.36, 0.68):
                    h = top + (peak - top) * t
                    k.beam((w / 2 * t, h), (w - w / 2 * t, h), 0.14, 0.05, OAK)
                k.beam((w / 2, top), (w / 2, peak - 0.1), 0.15, 0.05, OAK)
                for e in (-1, 1):
                    k.beam((w / 2 + e * 0.1, top + (peak - top) * 0.36), (w / 2 + e * w * 0.24, top + 0.1), 0.12, 0.045, OAK)
                    k.on(0, -0.02, 0, lambda: k.window(w / 2 + (0.18 if e > 0 else -0.92), w / 2 + (0.92 if e > 0 else -0.18), top + (peak - top) * 0.36 + 0.12, top + (peak - top) * 0.36 + 1.0, y=0, cols=2, frame="#efe8d6"))

            k.on(0, out, 0, gable)
            if sign:
                k.bar((w - 0.3, -0.35, Z - 0.35), (w - 0.3, -1.5, Z - 0.35), 0.025, IRON, "paint", 6)
                t = np.linspace(0, 4.2, 14)
                k.tube([(w - 0.3, -0.75 - (0.3 - 0.055 * v) * math.cos(v), Z - 0.62 + (0.3 - 0.055 * v) * math.sin(v)) for v in t], 0.014, IRON, "paint", 5)
                k.box((w - 0.3, -1.1, Z - 0.75), (0.05, 0.75, 0.5), sh, "paint", 0.02)
                k.on(w - 0.27, -1.1, 90, lambda: k.text(sign, 0, 0, Z - 0.75, 0.13, "#f0d9a0"))

        k.on(x, 0, 0, front)
        y0 = -0.32 * F - 0.35
        m = x + w / 2
        for e in (-1, 1):
            ex = m + e * (w / 2 + 0.12)
            q = [(ex, y0, top - 0.12), (ex, D, top - 0.12), (m, D, peak + 0.05), (m, y0, peak + 0.05)]
            k.quads([q if e > 0 else q[::-1]], ("#8a4a34", "#7a4030", "#935239")[n], "tile")
            u = [(a, b, c - 0.14) for a, b, c in q]
            k.quads([u[::-1] if e > 0 else u], "#4a3a2c", "board")
            k.quads([[(ex, y0, top - 0.28), (m, y0, peak - 0.1), (m, y0, peak + 0.06), (ex, y0, top - 0.12)][:: -e]], OAK, "wood")
        k.tube([(m, y0, peak + 0.06), (m, D, peak + 0.06)], 0.1, "#7a4030", "stone", 7)
        k.on(x + w, D, 180, lambda: (k.rows(w, 0, F + 1, top / (F + 1), 2, 1.0, 1.3, col, "stone", 0.9, 0.15), k.quads([[(0, 0, top), (w, 0, top), (w / 2, 0, peak), (w / 2, 0, peak)]], col, "stone")))
        for e, s in ((x, -1), (x + w, 1)):
            if (n, s) in ((0, -1), (2, 1)):
                k.on(e, D if s < 0 else 0, 90 * s, lambda: [k.casement(h, 0.14, "#efe8d6", (2, 3), floor=h[2] - 0.8, high=S, shutters=sh) for h in k.rows(D, 0, F + 1, top / (F + 1), 3, 1.0, 1.35, col, "stone", 0.95, 0.14, lambda *a: None)])
                continue
            q = [(e, 0, 0), (e, D, 0), (e, D, top), (e, 0, top)]
            k.quads([q if s > 0 else q[::-1]], col, "stone")
        k.chimney(m + 0.9, 6.5, peak - 2.0, 2.6, 0.8, 0.8, "#9c6a50", 2)
        x += w
    k.paving(-W / 2, W / 2, -3.2, 0.3, 0.03, "#9a8c7c", 0.45)
    for s, r in ((-W / 2 + 2.0, 0.34), (1.0, 0.3)):
        k.barrel(s, -0.75, 0.03, 0.75, r)
        k.clump((s, -0.75, 1.0), (r, r, 0.28), 60, 0.16, ("#5d7f3b", "#c9283a", "#4c6c30", "#e0566a"), "small", -0.5)
    return k.end("home_timber")


def _kawara(k, x0, x1, y0, y1, eave, ridge, over=0.8, verge=0.35, color="#4f565d", hip=0.0) -> None:
    """A Japanese roof of grey pantiles: slopes, round ridge courses with end tiles, exposed rafters."""
    k.slopes(x0, x1, y0, y1, eave, ridge, over, verge, color, "tile", "#3d4349", "#8a6a48", "#6d5a48", hip)
    ym = (y0 + y1) / 2
    a, b = x0 - verge + hip, x1 + verge - hip
    for i, r in enumerate((0.17, 0.13)):
        k.tube([(a, ym, ridge + 0.08 + i * 0.17), (b, ym, ridge + 0.08 + i * 0.17)], r, color, "stone", 8)
    for x in (a, b):
        k.box((x, ym, ridge + 0.2), (0.16, 0.5, 0.55), color, "stone", 0.06)
    s = (ridge - eave) / ((y1 - y0) / 2)
    n = int((x1 - x0 + 2 * verge) / 0.45)
    for e in (-1, 1):
        y = ym + e * ((y1 - y0) / 2 + over)
        for i in range(n):
            x = x0 - verge + 0.2 + i * 0.45
            k.bar((x, y, eave - over * s - 0.17), (x, y - e * over * 1.1, eave - 0.17), 0.04, "#8a6a48", "wood", 4)


def home_machiya():
    """A machiya of Kyoto: dark cedar, a lattice of slender bars, plaster above with an insect-cage window, a long pent roof, indigo
    curtains at the door, bamboo screens, lanterns, a pine leaning over the wall."""
    k = Quarter(521)
    W, D = 10.5, 14.0
    CE, PL = "#4a3426", "#dcd2bc"
    x0, x1 = -W / 2, W / 2 - 2.6

    def f(length, side):
        if side == "f":
            k.block(0, length, -0.05, 0.1, 0, 0.35, "#8d877c", "stone")
            k.block(0, length, 0.15, 0.2, 0.35, 2.7, "#241a13", "wood", "Y")
            for a, b in ((0.1, 2.9), (4.7, length - 0.1)):  # lattices, a lamp-lit paper screen behind
                k.block(a, b, 0.10, 0.14, 0.5, 2.55, "#e9d9ae", "lamp", "Y")
                for z in (0.45, 1.1, 1.8, 2.5):
                    k.block(a, b, -0.03, 0.05, z, z + 0.07, CE, "wood")
                for i in range(int((b - a) / 0.09)):
                    k.block(a + i * 0.09, a + i * 0.09 + 0.035, -0.06, 0.0, 0.45, 2.57, CE, "wood", "zZ")
            k.block(2.9, 3.05, -0.06, 0.2, 0.0, 2.75, CE, "wood"), k.block(4.55, 4.7, -0.06, 0.2, 0.0, 2.75, CE, "wood")
            for i in range(4):  # noren
                a = 3.08 + i * 0.37
                q = [(a, -0.09, 1.45), (a + 0.33, -0.12, 1.42), (a + 0.33, -0.07, 2.35), (a, -0.07, 2.35)]
                k.quads([q, q[::-1]], "#26386a", "cloth")
            k.disc(3.8, -0.13, 1.98, 0.17, "#efe9da", "cloth", 0.01)
            k.wall(length, 3.2, 5.3, [(0.8, 3.0, 3.75, 4.75), (4.6, 6.9, 3.75, 4.75)], PL, "stone", 0.15)
            for a, b in ((0.8, 3.0), (4.6, 6.9)):
                k.block(a, b, 0.1, 0.15, 3.75, 4.75, "#241a13", "wood", "Y")
                for i in range(int((b - a) / 0.16)):
                    k.block(a + 0.04 + i * 0.16, a + 0.12 + i * 0.16, 0.0, 0.08, 3.75, 4.75, PL, "stone", "zZ")
            for x in (0.07, length / 2, length - 0.07):
                k.block(x - 0.07, x + 0.07, -0.03, 0.1, 2.7, 5.4, CE, "wood")
        else:
            k.wall(length, 0, 5.3, [(1.5, 3.5, 3.6, 4.7)] if side == "b" else [], PL, "stone", 0.15)
            k.block(0, length, -0.04, 0, 0, 2.6, CE, "batten", "Y")
            for i in range(int(length / 1.8) + 1):
                x = min(max(i * 1.8, 0.07), length - 0.07)
                k.block(x - 0.07, x + 0.07, -0.06, 0, 0, 5.3, CE, "wood", "Y")
            if side == "b":
                k.window(1.5, 3.5, 3.6, 4.7, y=0.15, cols=2, frame=CE)

    k.around(x0, x1, 0, D, f)
    _kawara(k, x0, x1, 0, D, 5.35, 8.6, 0.9, 0.3)
    for e, x in ((-1, x0), (1, x1)):
        k.gable_end(x, 0, D, 5.3, 8.5, PL, "stone", e)
    q = [(x0 - 0.25, -1.35, 2.55), (x1 + 0.25, -1.35, 2.55), (x1 + 0.25, 0.05, 3.25), (x0 - 0.25, 0.05, 3.25)]
    k.quads([q], "#4f565d", "tile")
    k.quads([[(a, b, c - 0.1) for a, b, c in q[::-1]]], "#6d5a48", "board")
    k.quads([[(x0 - 0.25, -1.35, 2.45), (x1 + 0.25, -1.35, 2.45), (x1 + 0.25, -1.35, 2.56), (x0 - 0.25, -1.35, 2.56)]], CE, "wood")
    for x in (x0 + 2.6, x0 + 5.0):  # paper lanterns
        k.lathe([(0, 0.06), (0.03, 0.14), (0.12, 0.19), (0.27, 0.21), (0.42, 0.19), (0.51, 0.14), (0.54, 0.06)], (x, -0.75, 1.85), "#e8a05a", "lamp", "Z", 14)
        k.bar((x, -0.75, 2.38), (x, -0.75, 2.8), 0.008, "#26282a", "paint", 4)
        for z in (1.85, 2.39):
            k.lathe([(-0.02, 0.08), (0.03, 0.08), (0.03, 0.0)], (x, -0.75, z), "#26282a", "paint", "Z", 10)
    # the court beside the house: a wall under tiles, a gate, a pine, stones, a stone lantern
    a, b = x1 + 0.1, W / 2
    k.block(a, b, 0.0, 0.22, 0, 1.9, PL, "stone", "z")
    k.block(a, b, -0.03, 0.25, 0, 0.7, CE, "batten", "z")
    for e in (-1, 1):
        q = [(a, 0.11 + e * 0.38, 1.88), (b + 0.05, 0.11 + e * 0.38, 1.88), (b + 0.05, 0.11, 2.15), (a, 0.11, 2.15)]
        k.quads([q if e < 0 else q[::-1]], "#4f565d", "tile")
    k.tube([(a, 0.11, 2.17), (b + 0.05, 0.11, 2.17)], 0.08, "#4f565d", "stone", 7)
    k.block(b - 0.2, b, 0.2, D, 0, 1.9, CE, "batten", "z")
    k.lawn(a, b - 0.2, 0.3, D, "#66733c")
    for i in range(6):
        k.rock(a + 0.9 + 0.35 * math.sin(i * 1.7), 1.0 + i * 1.1, 0.04, 0.32, "#8d8b85")
    k.tube([(a + 1.5, 3.4, 0), (a + 1.35, 3.1, 1.2), (a + 1.7, 2.4, 2.3), (a + 1.3, 1.5, 3.1), (a + 1.6, 0.4, 3.6)], [0.17, 0.15, 0.12, 0.09, 0.05], "#6d5445", "bark", 8)
    for c, r in (((a + 1.7, 2.6, 2.7), 0.8), ((a + 1.1, 1.5, 3.4), 0.85), ((a + 1.6, 0.2, 3.9), 0.9), ((a + 2.0, 3.4, 1.9), 0.6)):
        k.clump(c, (r, r, 0.3), 110, 0.26, ("#3f5c34", "#4a6b3a", "#34502c"), "needle", -0.3)
    k.lathe([(0, 0.24), (0.12, 0.24), (0.16, 0.1), (0.75, 0.09), (0.8, 0.22), (0.86, 0.22), (0.86, 0.14), (1.12, 0.14), (1.14, 0.34), (1.24, 0.28), (1.36, 0.08), (1.46, 0.0)], (a + 0.6, 5.0, 0.04), "#a29d92", "stone", "Z", 6)
    k.paving(-W / 2, W / 2, -2.0, 0.05, 0.03, "#9d988c", 0.8)
    return k.end("home_machiya")


def home_anime():
    """The house of every Japanese animation: two storeys of cream render and blue tiles, a balcony with the washing, a block wall with a
    gate and letter box, a small car port with a kei car, a persimmon, a bicycle, power pole and wires."""
    k = Quarter(523)
    W, D = 14.0, 15.0
    CR, BL, TR = "#e9dfc8", "#3f6288", "#8a6a4a"
    k.yard(-W / 2, W / 2, -5.0, D - 5, "#a39c8e", False)
    k.lawn(-W / 2 + 0.3, 1.8, -4.7, -0.3)
    S = 2.8

    def f(length, side):
        n = {"f": 3, "b": 3, "r": 2, "l": 2}[side]

        def win(q, i, j):
            big = side == "f" and (i, j) != (2, 0)
            k.window(*q, y=0.13, cols=2, frame="#d9dcda", floor=q[2] - (0.1 if big else 0.9), high=S)
            k.block(q[0] - 0.06, q[1] + 0.06, -0.04, 0.13, q[2] - 0.06, q[2], "#d9dcda", "paint")
            if big or i == 0:  # shutter box beside the window
                k.block(q[1] + 0.02, q[1] + 0.5, -0.09, 0, q[2], q[3], "#c9c4b6", "paint")

        if side == "f":
            c = length / 3
            holes = [(0.5, 2.6, 0.45, 2.45), (c + 0.4, c + 2.4, 0.45, 2.45), (0.5, 2.5, S + 0.45, S + 2.45), (c + 0.4, c + 2.4, S + 0.45, S + 2.45), (2 * c + 0.7, 2 * c + 1.9, S + 1.0, S + 2.1)]
            door = (2 * c + 0.7, 2 * c + 1.9, 0.3, 2.45)
            k.wall(length, 0.3, 2 * S, [*holes, door], CR, "stone", 0.13)
            for i, h in enumerate(holes):
                win(h, i % 2, 0)
            k.door(*door, "#6b4530", y=0.13, glazed=0.35)
            k.block(door[0] - 0.4, door[1] + 0.4, -1.2, 0, 0, 0.28, "#a29d92", "stone", "z")
        else:
            k.wall(length, 0.3, 2 * S, [(0.9, 2.0, 1.5, 2.3), (length - 2.4, length - 0.9, S + 1.0, S + 2.1)], CR, "stone", 0.13)
            for h in ((0.9, 2.0, 1.5, 2.3), (length - 2.4, length - 0.9, S + 1.0, S + 2.1)):
                win(h, 1, 1)
        k.block(-0.02, length + 0.02, -0.03, 0, 0, 0.3, "#9d998f", "stone")
        k.band(length, S - 0.05, 0.12, 0.05, TR, "wood")
        k.pipe_down(length - 0.15, -0.06, 0.3, 2 * S, "#d9dcda")

    X0, X1, Y1 = -4.8, 4.4, 7.4
    k.around(X0, X1, 0, Y1, f)
    _kawara(k, X0, X1, 0, Y1, 2 * S + 0.05, 2 * S + 2.5, 0.65, 0.6, BL, 2.4)
    # porch and pent roof over the ground floor
    q = [(X1 - 3.2, -1.5, 2.55), (X1 + 0.3, -1.5, 2.55), (X1 + 0.3, 0, 3.0), (X1 - 3.2, 0, 3.0)]
    k.quads([q], BL, "tile"), k.quads([[(a, b, c - 0.09) for a, b, c in q[::-1]]], TR, "board")
    k.block(X1 - 3.2, X1 + 0.3, -1.52, -1.45, 2.42, 2.57, TR, "wood")
    for x in (X1 - 3.0, X1 + 0.1):
        k.block(x - 0.06, x + 0.06, -1.42, -1.3, 0.28, 2.46, TR, "wood")
    # the balcony and its washing
    k.block(X0 + 0.2, X0 + 5.7, -1.25, 0, S - 0.02, S + 0.14, "#d9d6cb", "stone")
    k.on(X0 + 0.2, -1.25, 0, lambda: (k.block(0, 5.5, 0, 0.05, S + 1.0, S + 1.08, "#d9dcda", "paint"), [k.block(i * 0.13, i * 0.13 + 0.03, 0.01, 0.04, S + 0.12, S + 1.02, "#d9dcda", "paint", "zZ") for i in range(43)]))
    for x in (X0 + 0.3, X0 + 5.6):
        k.block(x - 0.05, x + 0.05, -1.22, -1.12, 0, S, "#d9dcda", "paint")
    k.bar((X0 + 0.4, -0.75, S + 1.95), (X0 + 5.4, -0.75, S + 1.95), 0.02, "#9fb7c9", "paint", 6)
    for i, (w, h, c) in enumerate(((0.9, 1.2, "#f1efe6"), (0.55, 0.7, "#6f9ac0"), (0.55, 0.65, "#d98f9c"), (1.1, 1.25, "#e8dfa8"), (0.5, 0.6, "#8fb08a"))):
        a = X0 + 0.6 + i * 1.0
        z = S + 1.94
        s = [(a, -0.75, z - h), (a + w * 0.9, -0.70, z - h), (a + w * 0.9, -0.75, z), (a, -0.75, z)]
        k.quads([s, s[::-1]], c, "cloth")
    k.ac(X0 + 5.0, -0.35, S + 0.15), k.ac(X1 + 0.35, 5.5, 0.05, 90)
    k.disc(X0 + 7.0, -0.0, 2 * S - 0.3, 0.01, CR)
    # wall, gate, letter box, name plate
    BLK = "#a7a59c"
    for a, b in ((-W / 2, 1.2), (3.2, 3.5)):
        k.block(a, b, -5.0, -4.85, 0, 1.35, BLK, "ashlar", "z")
        k.block(a - 0.02, b + 0.02, -5.03, -4.82, 1.35, 1.42, "#bdb9ae", "stone")
    for a in ((-W / 2, -W / 2 + 0.15, -4.85, D - 5), (W / 2 - 0.15, W / 2, -1.0, D - 5), (-W / 2, W / 2, D - 5.15, D - 5)):
        k.block(*a, 0, 1.35, BLK, "ashlar", "z")
    for x in (1.2, 3.2):
        k.block(x - 0.18, x + 0.18, -5.08, -4.76, 0, 1.65, "#8d6a52", "brick", "z")
    for i in range(12):
        x = 1.45 + i * 0.145
        k.bar((x, -4.95, 0.12), (x, -4.95, 1.2 + 0.1 * math.sin(i * math.pi / 11)), 0.012, "#3a3d40", "paint", 4)
    for z in (0.15, 1.1):
        k.block(1.4, 3.05, -4.97, -4.93, z, z + 0.04, "#3a3d40", "paint")
    k.box((0.8, -5.08, 1.05), (0.4, 0.18, 0.3), "#c8352b", "paint", 0.03)
    # car port and kei car
    k.block(3.7, W / 2, -4.9, 0.8, 2.35, 2.42, "#9fb4bb", "glass")
    for x, y in ((3.8, -4.7), (3.8, 0.6), (W / 2 - 0.2, -4.7), (W / 2 - 0.2, 0.6)):
        k.bar((x, y, 0), (x, y, 2.36), 0.045, "#d9dcda", "steel", 8)

    def kei():
        k.box((0, 0, 0.72), (3.3, 1.44, 0.85), "#e8c34a", "paint", 0.14)
        k.box((-0.25, 0, 1.38), (2.35, 1.34, 0.62), "#15191c", "glass", 0.12)
        k.box((-0.3, 0, 1.69), (2.2, 1.3, 0.09), "#e8c34a", "paint", 0.04)
        for s in (-1, 1):
            for a in (-1.1, 1.1):
                k.lathe([(-0.09, 0), (-0.09, 0.28), (0.09, 0.28), (0.09, 0)], (a, s * 0.66, 0.29), "#17181a", "rubber", "Y", 16)
                k.lathe([(-0.10, 0), (-0.10, 0.17), (0.10, 0.17), (0.10, 0)], (a, s * 0.66, 0.29), "#c9cccb", "steel", "Y", 12)
            k.box((1.63, s * 0.5, 0.82), (0.06, 0.24, 0.2), "#fff1d6", "lamp", 0.03), k.box((-1.64, s * 0.58, 0.9), (0.05, 0.16, 0.32), "#c3241c", "lamp", 0.03)
            k.box((-0.1, s * 0.675, 1.35), (0.07, 0.03, 0.6), "#e8c34a", "paint", 0.005)

    k.on(5.4, -2.6, -90, kei, 0.055)
    # garden: persimmon, azaleas, stones, the pole with its wires
    k.tree(-5.4, -2.6, 0.05, 4.6, 1.5, ("#5a7a34", "#6b8a3a", "#c8642b"), leaves=420)
    for x, r in ((-3.4, 0.5), (-2.2, 0.4), (-0.6, 0.45)):
        k.clump((x, -4.2, 0.35), (r, 0.4, 0.4), 70, 0.17, ("#4d6b2f", "#c9507a", "#5f7c38"), "small", -0.6)
    for i in range(6):
        k.rock(2.2 + 0.12 * math.sin(i * 2), -4.2 + i * 0.62, 0.05, 0.27, "#9d998f")
    k.lathe([(0, 0.15), (8.6, 0.1), (8.6, 0)], (-W / 2 - 0.0, D - 5.3, 0), "#a5a39c", "stone", "Z", 12)
    k.lathe([(0, 0.0), (0, 0.22), (0.7, 0.22), (0.75, 0)], (-W / 2 + 0.35, D - 5.3, 6.4), "#8f9698", "steel", "Z", 14)
    for z in (7.4, 8.2):
        k.box((-W / 2, D - 5.3, z), (0.09, 1.6, 0.09), "#8d9294", "steel", 0.01)
    t = np.linspace(0, 1, 8)
    k.tube([(-W / 2 + (X0 + W / 2) * v, D - 5.3 - 3.2 * v, 7.3 - 1.7 * v - 0.9 * v * (1 - v)) for v in t], 0.012, "#26282a", "rubber", 4)
    return k.end("home_anime")


def home_danchi():
    """A gallery block of flats, Japan 1978: five floors, outside corridors with doors at the back, balconies with quilts and air
    conditioners in front, a stair tower with its number, a water tank."""
    k = Quarter(541)
    W, D, S, F = 30.0, 10.5, 2.85, 5
    CR, TR = "#d9d2c0", "#7a9a8a"
    k.yard(-W / 2 - 0.4, W / 2 + 2.6, -4.6, D + 1.6, "#9a958a")
    top = F * S + 0.3

    def f(length, side):
        if side == "f":
            n = 6
            c = length / n

            def win(q, i, j):
                k.window(*q, y=0.15, cols=2 if q[1] - q[0] < 2 else 4, frame="#c9cccb", floor=q[2] - 0.05, high=S)

            k.rows(length, 0.3, F, S, n, 3.6, 2.05, CR, "stone", 0.12, 0.15, win)
            for j in range(F):
                z = 0.3 + j * S
                k.block(0, length, -1.35, 0, z - 0.02, z + 0.14, "#c9c3b4", "stone")
                k.block(0, length, -1.38, -1.28, z - 0.12, z + 0.22, CR, "stone")
                k.block(0.02, length - 0.02, -1.34, -1.31, z + 0.2, z + 0.95, TR if (j % 2 == 0) else "#c9d4cd", "paint")
                k.block(0, length, -1.38, -1.28, z + 1.05, z + 1.12, "#c9cccb", "paint")
                for i in range(n + 1):
                    x = min(max(i * c, 0.08), length - 0.08)
                    k.block(x - 0.06, x + 0.06, -1.36, 0, z, z + S, CR, "stone", "z")
                for i in range(n):
                    x = i * c
                    k.ac(x + 0.65, -0.3, z + 0.14)
                    if (i * 3 + j * 5) % 4 == 0:  # quilts in the sun
                        col = ("#e9e2ee", "#d99aa8", "#8fa8d0", "#efe3b8")[(i + j) % 4]
                        q = [(x + 1.5, -1.42, z + 0.42), (x + 2.9, -1.42, z + 0.42), (x + 2.9, -1.42, z + 1.14), (x + 1.5, -1.42, z + 1.14)]
                        k.quads([q], col, "cloth"), k.quads([[(x + 1.5, -1.42, z + 1.145), (x + 2.9, -1.42, z + 1.145), (x + 2.9, -1.24, z + 1.145), (x + 1.5, -1.24, z + 1.145)]], col, "cloth")
                    elif (i + j) % 3 == 0:
                        k.bar((x + 1.2, -0.8, z + 2.2), (x + 4.5, -0.8, z + 2.2), 0.018, "#9fb7c9", "paint", 5)
                        for u in range(4):
                            a = x + 1.4 + u * 0.75
                            q = [(a, -0.8, z + 2.18 - 0.7 - 0.1 * (u % 2)), (a + 0.55, -0.78, z + 1.45), (a + 0.55, -0.8, z + 2.18), (a, -0.8, z + 2.18)]
                            k.quads([q, q[::-1]], ("#f1efe6", "#6f9ac0", "#d9b86a", "#c9d4cd")[(u + i) % 4], "cloth")
        elif side == "b":
            n = 6
            c = length / n
            for j in range(F):
                z = 0.3 + j * S
                holes = [q for i in range(n) for q in ((i * c + 0.6, i * c + 1.5, z + 0.05, z + 2.1), (i * c + 2.3, i * c + 3.9, z + 1.0, z + 2.0))]
                k.wall(length, z, z + S, holes, CR, "stone", 0.15)
                for i, q in enumerate(holes):
                    (k.door(*q, ("#4a7a8a", "#8a5a4a", "#5a6a4a")[j % 3], y=0.15) if i % 2 == 0 else k.window(*q, y=0.15, cols=2, frame="#c9cccb"))
                k.block(0, length, -1.4, 0, z - 0.02, z + 0.12, "#c9c3b4", "stone")
                k.block(0, length, -1.42, -1.32, z, z + 1.1, CR, "stone", "z") if j else None
                for i in range(n):
                    k.box((i * c + 3.1, -0.7, z + S - 0.12), (0.9, 0.16, 0.08), "#fff3dc", "lamp", 0.01)
        else:
            k.wall(length, 0, top, [], CR, "stone", 0.1)
            if side == "l":
                k.text("7", length / 2, -0.03, top - 2.4, 2.6, "#5a7a8a", "paint", 0.04)

    k.around(-W / 2, W / 2, 0, D, f)
    k.block(-W / 2, W / 2, 0, 0.1, 0, 0.3, "#8d897e", "stone")
    k.flat_roof(-W / 2, W / 2, 0, D, top, 0.5, CR, "stone", coping="#b3afa4", units=0)
    x0, x1 = W / 2, W / 2 + 2.4  # stairs

    def stair(length, side):
        k.rows(length, 0, F, S + 0.06, 1, 1.2, 1.1, CR, "stone", 1.2, 0.15, lambda q, i, j: k.window(*q, y=0.15, rows=2, frame="#c9cccb"))
        k.wall(length, F * (S + 0.06), top + 2.4, [], CR, "stone", 0.15)

    k.around(x0, x1, 3.0, D + 1.4, stair, "frb")
    k.quads([[(x0, 3.0, top), (x0, 3.0, top + 2.4), (x0, D + 1.4, top + 2.4), (x0, D + 1.4, top)]], CR, "stone")
    k.block(x0 - 0.1, x1 + 0.1, 2.9, D + 1.5, top + 2.4, top + 2.6, "#b3afa4", "stone")
    k.lathe([(0, 0.0), (0.0, 1.2), (1.8, 1.2), (2.1, 0.5), (2.15, 0.0)], (-6, 6.4, top + 1.0), "#c9d4d6", "paint", "Z", 20)
    for a in range(4):
        t = a * TAU / 4 + 0.78
        k.bar((-6 + math.cos(t), 6.4 + math.sin(t), top), (-6 + math.cos(t), 6.4 + math.sin(t), top + 1.0), 0.06, "#8d9294", "steel", 6)
    k.hedge(-W / 2, -3, -4.4, -3.6, 0.9), k.hedge(0, W / 2, -4.4, -3.6, 0.9)
    for x in (-11, 6.5):
        k.tree(x, -3.0, 0.05, 6.0, 1.7, ("#e6b8c4", "#dca4b4", "#efd0d8"), leaves=520)  # cherries in flower
    for i in range(8):
        for a in (-0.45, 0.45):
            t = np.linspace(0, TAU, 13)
            k.tube([(W / 2 + 0.4 + i * 0.27, 0.6 + a + 0.3 * math.cos(v), 0.36 + 0.3 * math.sin(v)) for v in t], 0.015, "#17181a", "rubber", 4)
        k.tube([(W / 2 + 0.4 + i * 0.27, 0.15, 0.36), (W / 2 + 0.4 + i * 0.27, 0.45, 0.8), (W / 2 + 0.4 + i * 0.27, 0.9, 0.85), (W / 2 + 0.4 + i * 0.27, 1.05, 0.36)], 0.018, ("#c8352b", "#3f7fb0", "#c9cccb", "#4a7f55")[i % 4], "paint", 5)
    return k.end("home_danchi")


def home_villa_white():
    """The rich friend's villa of an animation: white terraces round a palm court and a pool, blue pantile caps, tall arched windows, a
    round stair tower, steps between flower beds, wrought gates."""
    k = Quarter(547)
    W, D = 30.0, 25.0
    WH, BL, TR = "#f0ece2", "#3f74a0", "#d9cfba"
    k.lawn(-W / 2, W / 2, -8.0, D - 8.0, "#5f8038")
    S = 3.4

    def body(length, side, F=2, big=True):
        n = max(2, round(length / 3.0))

        def win(q, i, j):
            sp = q[3] - (q[1] - q[0]) / 2
            k.arch(q[0], q[1], sp, WH, "stone", TR, 0.25, wide=0.16, out=0.04)
            k.window(*q, y=0.25, cols=2, bars=[0.62], frame="#f4f2ea", floor=q[2] - 0.1, high=S)
            if j:
                k.on(0, 0.0, 0, lambda: _iron_balcony(k, q[0] - 0.2, q[1] + 0.2, q[2], 0.5, "#3a4a5a"))

        k.rows(length, 0.3, F, S, n, 1.35, 2.5, WH, "stone", 0.25, 0.25, win)
        k.block(-0.05, length + 0.05, -0.05, 0, 0, 0.3, TR, "stone")
        k.band(length, S + 0.2, 0.2, 0.08, TR)
        k.cornice(length, 0.3 + F * S - 0.15, 0.35, 0.4, TR, "stone", 0)

    top = 0.3 + 2 * S
    k.around(-13, 1.5, 4.0, 15.0, body)
    k.slopes(-13, 1.5, 4.0, 15.0, top + 0.15, top + 2.8, 0.55, 0.55, BL, hip=5.2)
    k.around(1.5, 13, 7.0, 15.5, lambda length, side: body(length, side, 1), "frb")
    k.block(1.5, 13, 7.0, 15.5, 0.3 + S, 0.3 + S + 0.25, TR, "stone")
    k.on(1.5, 7.0, 0, lambda: k.rail([(0.2, 0.1), (11.3, 0.1), (11.3, 8.3)], 0.3 + S + 0.25, "bars", "#3a4a5a"))
    # the round tower
    n = 24
    a = np.linspace(0, TAU, n + 1)
    T = top + 2.6
    for p, q in zip(a, a[1:]):
        g = 0.4 < ((p + math.pi / 2) % TAU) < 0.9 or 5.3 < ((p + math.pi / 2) % TAU) < 5.95 or ((p + math.pi / 2) % TAU) < 0.2
        P = lambda t, z, r=2.5: (2.4 + r * math.cos(t), 4.6 + r * math.sin(t), z)
        if g:
            k.quads([[P(p, 0), P(q, 0), P(q, 1.6), P(p, 1.6)], [P(p, T - 1.0), P(q, T - 1.0), P(q, T), P(p, T)]], WH, "stone")
            k.pane_flat([P(p, 1.6, 2.42), P(q, 1.6, 2.42), P(q, T - 1.0, 2.42), P(p, T - 1.0, 2.42)], "#1c2a33", 1, 0.02, 0.98, 0.02, 1)
        else:
            k.quads([[P(p, 0), P(q, 0), P(q, T), P(p, T)]], WH, "stone")
    k.lathe([(T - 0.1, 2.5), (T, 2.95), (T + 0.12, 2.95), (T + 2.6, 0.12), (T + 2.7, 0.0)], (2.4, 4.6, 0), BL, "tile", "Z", 24)
    k.dome((2.4, 4.6, T + 2.8), (0.16, 0.16, 0.22), "#d9b04a", "steel", 10, 7)
    # terrace, pool, steps
    k.paving(1.0, 13.6, -4.5, 7.0, 0.1, "#d3c9b6", 0.9)
    ba._pool(k, 5.0, 12.4, -2.6, 2.4, 0.34, 0.35, "#e2dac8")
    for i, x in enumerate((5.6, 7.6, 9.6)):
        ba._lounger(k, x, 4.6, 0.12, 90)
    k.lathe([(0, 0.05), (2.4, 0.035)], (11.8, 4.8, 0.1), "#c9c7c0", "paint", "Z", 8)
    t = np.arange(8) * TAU / 8
    for u in range(8):
        p, q = (11.8 + 1.5 * math.cos(t[u]), 4.8 + 1.5 * math.sin(t[u]), 2.25), (11.8 + 1.5 * math.cos(t[u] + TAU / 8), 4.8 + 1.5 * math.sin(t[u] + TAU / 8), 2.25)
        k.quads([[p, q, (11.8, 4.8, 2.75), (11.8, 4.8, 2.75)], [q, p, (11.8, 4.8, 2.74), (11.8, 4.8, 2.74)]], (BL, "#f1efe6")[u % 2], "cloth")
    k.paving(-7.2, -4.8, -8.0, 4.0, 0.1, "#d3c9b6", 0.8)
    for x in (-7.9, -4.1):
        for i in range(5):
            k.clump((x, -6.6 + i * 2.1, 0.32), (0.42, 0.85, 0.34), 80, 0.17, ("#5f7c38", ("#c9507a", "#e8d9ee", "#e3a52b", "#8d5bb5", "#f3ece4")[i], "#4d6b2f"), "small", -0.6)
    k.block(-7.2, -4.8, 2.6, 4.0, 0, 0.3, TR, "stone", "z")
    # palms
    for x, y, h in ((-10.6, -3.6, 6.4), (-1.4, -4.4, 7.4), (13.6, 5.6, 5.6)):
        p = [(x + 0.25 * math.sin(v * 2), y, h * v) for v in np.linspace(0, 1, 7)]
        k.tube(p, [0.24, 0.2, 0.18, 0.17, 0.16, 0.15, 0.17], "#8a735c", "bark", 9)
        for i in range(17):
            az, up = i * 2.4, 0.75 - 0.075 * i
            path = [np.array([x + 0.25 * math.sin(2), y, h]) + np.array([math.cos(az) * r, math.sin(az) * r, up * r * 1.3 - 0.21 * r * r]) for r in np.linspace(0, 2.5, 8)]
            side = np.array([-math.sin(az), math.cos(az), 0])
            for a_, b_ in zip(path, path[1:]):
                for s in (-1, 1):
                    w0, w1 = 0.42, 0.42
                    q = [tuple(a_), tuple(b_), tuple(b_ + side * s * w1 + (0, 0, -0.16)), tuple(a_ + side * s * w0 + (0, 0, -0.16))]
                    k.quads([q, q[::-1]], ("#5d7f3b", "#4d6f33", "#6b8a42")[i % 3], "leaf")
    # wall and gates
    for a_, b_ in ((-W / 2, -7.6), (-4.4, W / 2)):
        k.block(a_, b_, -8.0, -7.75, 0, 1.1, WH, "stone", "z")
        k.block(a_ - 0.05, b_ + 0.05, -8.06, -7.69, 1.1, 1.22, TR, "stone")
    for x in (-7.6, -4.4):
        k.block(x - 0.3, x + 0.3, -8.2, -7.55, 0, 2.3, WH, "stone", "z")
        k.block(x - 0.38, x + 0.38, -8.28, -7.47, 2.3, 2.44, TR, "stone")
        k.dome((x, -7.87, 2.66), (0.2, 0.2, 0.22), "#ffe6b8", "lamp", 12, 8)
    for i in range(18):
        x = -7.2 + i * 0.141
        k.bar((x, -7.87, 0.1), (x, -7.87, 1.7 + 0.35 * math.sin(i * math.pi / 17)), 0.014, "#3a4a5a", "paint", 4)
    k.hedge(-W / 2 + 0.2, -W / 2 + 1.0, -7.4, D - 8.4, 1.5, 460), k.hedge(W / 2 - 1.0, W / 2 - 0.2, 7.0, D - 8.4, 1.5, 200)
    return k.end("home_villa_white", reach=2.0)


def home_bungalow():
    """A Craftsman bungalow of California: a low gable with knee braces over a deep porch on tapered posts, shingles and river stone, a
    rocking chair, a picket fence, a drive with a pick-up."""
    k = Quarter(557)
    W, D = 18.0, 20.0
    SG, TR, SN = "#6f7f64", "#e9e2d0", "#8d8676"
    k.lawn(-W / 2, W / 2, -7.0, D - 7.0)
    k.paving(4.9, W / 2 - 0.3, -7.0, 8.0, 0.08, "#a8a59d", 2.4)
    X0, X1, Y0, Y1, B, E = -8.0, 4.0, 0.0, 11.0, 0.7, 3.5

    def f(length, side):
        k.block(-0.03, length + 0.03, -0.05, 0, 0, B, SN, "rubble")
        holes = {"f": [(1.2, 3.8, B + 0.6, B + 2.2), (5.4, 6.6, B, B + 2.2), (8.2, 10.8, B + 0.6, B + 2.2)]}.get(side, [(1.5 + i * 3.0, 3.0 + i * 3.0, B + 0.8, B + 2.2) for i in range(int((length - 1) / 3.0))])
        k.wall(length, B, E, holes, SG, "paint", 0.14), k.lap(length, B, E, holes, SG, 0.15)
        for h in holes:
            if h[2] == B:
                k.door(*h, "#8a3a2a", y=0.14, glazed=0.35)
            else:
                k.window(*h, y=0.14, cols=3 if h[1] - h[0] > 2 else 2, bars=[0.7], frame=TR, floor=B, high=2.8)
            for e in ((h[0] - 0.14, h[0]), (h[1], h[1] + 0.14)):
                k.block(*e, -0.05, 0, h[2] - 0.05, h[3], TR, "wood")
            k.block(h[0] - 0.22, h[1] + 0.22, -0.07, 0, h[3], h[3] + 0.18, TR, "wood")
            k.block(h[0] - 0.2, h[1] + 0.2, -0.08, 0, h[2] - 0.12, h[2], TR, "wood") if h[2] > B else None

    k.around(X0, X1, Y0, Y1, f)
    k.slopes(X0, X1, Y0 - 2.6, Y1, E - 0.45, E + 3.3, 0.7, 0.8, "#5a4a42")
    for e, x in ((-1, X0), (1, X1)):
        q = [(x, Y0, E - 0.05), (x, Y1, E - 0.05), (x, (Y1 - 2.6) / 2 + 0, E + 3.15)]
        k.quads([[*q, q[2]][:: e]], SG, "paint")
        k.on(x, Y0 if e > 0 else Y1 - 2.6, 90 * e, lambda: k.lap(Y1 - 2.6, E + 0.5, E + 0.5, [], SG, 0.15, 2.6))
        for y in (Y0 + 0.3, (Y1 - 2.6) / 2, Y1 - 0.8):  # knee braces
            z = E - 0.4 + 3.75 * (1 - abs(y - (Y1 - 2.6) / 2) / 7.0)
            k.bar((x, y, z - 0.25), (x + e * 0.75, y, z - 0.25), 0.06, TR, "wood", 4), k.bar((x, y, z - 0.95), (x + e * 0.65, y, z - 0.3), 0.05, TR, "wood", 4)
    # porch
    k.block(X0, X1, -2.6, 0, 0, B, SN, "rubble", "zZ")
    k.block(X0 - 0.05, X1 + 0.05, -2.7, 0, B - 0.08, B, "#8a7a68", "board")
    k.block(X0, X1, -2.6, -2.35, E - 0.82, E - 0.52, TR, "wood")
    for x in (X0 + 0.4, X0 + 4.4, X0 + 7.6, X1 - 0.4):
        k.block(x - 0.4, x + 0.4, -2.75, -2.05, 0, B + 0.95, SN, "rubble", "z")
        k.block(x - 0.46, x + 0.46, -2.81, -1.99, B + 0.95, B + 1.06, "#b3ab98", "stone")
        q = lambda s, z: [(x - s, -2.4 - s, z), (x + s, -2.4 - s, z), (x + s, -2.4 + s, z), (x - s, -2.4 + s, z)]
        lo, hi = q(0.27, B + 1.06), q(0.18, E - 0.80)
        k.quads([[lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]] for i in range(4)], TR, "wood")
    for a, b in ((X0 + 0.8, X0 + 4.0), (X0 + 8.0, X1 - 0.8)):
        k.block(a, b, -2.45, -2.35, B + 0.8, B + 0.88, TR, "wood"), k.block(a, b, -2.45, -2.35, B + 0.12, B + 0.2, TR, "wood")
        for i in range(int((b - a) / 0.16)):
            k.block(a + i * 0.16, a + i * 0.16 + 0.06, -2.43, -2.37, B + 0.2, B + 0.8, TR, "wood", "zZ")
    for i in range(4):
        k.block(X0 + 4.9, X0 + 7.1, -2.7 - 0.32 * (4 - i), -2.7, 0, B * (i + 1) / 5 + 0.08, "#a29d92", "stone", "z")
    k.paving(X0 + 5.2, X0 + 6.8, -7.0, -4.0, 0.08, "#b0a999", 0.8)
    for x in (X0 + 2.0, X0 + 9.6):  # rocking chairs
        k.box((x, -1.2, B + 0.42), (0.6, 0.55, 0.06), "#a8784e", "wood", 0.01), k.box((x, -0.92, B + 0.85), (0.58, 0.06, 0.85), "#a8784e", "wood", 0.01, ("X", -12))
        for s in (-0.28, 0.28):
            k.tube([(x + s, -1.75, B + 0.13), (x + s, -1.3, B + 0.03), (x + s, -0.85, B + 0.05), (x + s, -0.5, B + 0.17)], 0.025, "#a8784e", "wood", 5)
            k.bar((x + s, -1.4, B + 0.05), (x + s, -1.4, B + 0.7), 0.022, "#a8784e", "wood", 5), k.bar((x + s, -1.45, B + 0.7), (x + s, -0.9, B + 0.7), 0.025, "#a8784e", "wood", 5)
    k.block(X1, X1 + 0.75, 5.8, 7.1, 0, E + 3.6, SN, "rubble", "z")
    k.chimney(X1 + 0.38, 6.45, E + 3.5, 0.5, 0.6, 0.9, SN, 1)

    def pickup():
        C = "#5f8f93"
        k.box((0, 0, 0.72), (4.9, 1.85, 0.62), C, "paint", 0.12)
        k.box((1.6, 0, 1.02), (1.6, 1.75, 0.28), C, "paint", 0.12)
        k.box((0.15, 0, 1.38), (1.5, 1.6, 0.62), "#15191c", "glass", 0.14), k.box((0.1, 0, 1.68), (1.35, 1.55, 0.1), C, "paint", 0.05)
        for s in (-1, 1):
            k.box((-1.55, s * 0.86, 1.12), (1.75, 0.09, 0.32), C, "paint", 0.03)
            for a in (-1.5, 1.6):
                k.lathe([(-0.12, 0), (-0.12, 0.38), (0.12, 0.38), (0.12, 0)], (a, s * 0.86, 0.39), "#17181a", "rubber", "Y", 18), k.lathe([(-0.13, 0), (-0.13, 0.2), (0.13, 0.2), (0.13, 0)], (a, s * 0.86, 0.39), "#d9dcda", "chrome", "Y", 14)
            k.dome((2.42, s * 0.62, 0.92), (0.07, 0.13, 0.13), "#fff1d6", "lamp", 12, 6, (1, 0, 0))
        k.box((-2.4, 0, 1.12), (0.08, 1.7, 0.32), C, "paint", 0.02), k.box((-1.55, 0, 0.98), (1.7, 1.6, 0.05), "#8a6a45", "wood", 0.005)
        for x in (2.52, -2.52):
            k.box((x, 0, 0.55), (0.1, 1.8, 0.16), "#d9dcda", "chrome", 0.03)

    k.on(6.8, -2.0, -90, pickup, 0.09)
    for a, b in ((-W / 2, X0 + 5.0), (X0 + 7.0, 4.7)):  # pickets
        for i in range(int((b - a) / 0.15)):
            x = a + 0.05 + i * 0.15
            k.block(x, x + 0.08, -6.95, -6.92, 0.08, 0.9 + 0.06 * (i % 2), "#f0ede2", "paint", "z")
        for z in (0.3, 0.72):
            k.block(a, b, -6.92, -6.88, z, z + 0.07, "#f0ede2", "paint")
    k.tree(-7.0, -4.7, 0.05, 7.2, 2.3, leaves=640), k.tree(-5.5, 12.0 - 0.6, 0.05, 6.2, 1.5, leaves=420)
    for i in range(8):
        k.clump((X0 + 0.6 + i * 0.55 + (2.9 if i > 5 else 0), -3.35, 0.32), (0.4, 0.35, 0.36), 55, 0.17, ("#4d6b2f", ("#7fa0d0", "#c9507a")[i % 2], "#5f7c38"), "small", -0.6)
    k.lathe([(0, 0.045), (1.05, 0.045)], (4.3, -6.7, 0), TR, "wood", "Z", 6), k.box((4.3, -6.75, 1.2), (0.22, 0.48, 0.24), "#c9cccb", "steel", 0.08)
    return k.end("home_bungalow")


def home_family():
    """A family house of New England: white clapboard, black shutters, a dormered roof, a columned porch, a double garage with a basketball
    hoop, a maple in autumn, a mown lawn with a path."""
    k = Quarter(563)
    W, D = 22.0, 20.0
    WH, SH, RF = "#eceae0", "#2f3a3f", "#4d4a4a"
    k.lawn(-W / 2, W / 2, -8.0, D - 8.0, "#5d7f35")
    S, B = 2.8, 0.45
    X0, X1, Y1 = -10.0, 3.0, 9.0
    top = B + 2 * S

    def f(length, side):
        k.block(-0.02, length + 0.02, -0.04, 0, 0, B, "#8d6a5a", "brick")

        def win(q, i, j):
            if side == "f" and i == 2 and j == 0:
                k.door(q[0], q[1], B + 0.02, q[3], "#8a2a24", y=0.14, glazed=0.25)
                return
            k.sash(q, y=0.14, frame="#f4f2ea", lintel=None, sill=None, cols=2, floor=q[2] - 0.8, high=S)
            k.block(q[0] - 0.08, q[1] + 0.08, -0.05, 0.02, q[3], q[3] + 0.12, "#f4f2ea", "wood"), k.block(q[0] - 0.08, q[1] + 0.08, -0.07, 0.02, q[2] - 0.08, q[2], "#f4f2ea", "wood")
            for s in (-1, 1):
                a = q[0] - 0.5 if s < 0 else q[1] + 0.1
                k.block(a, a + 0.4, -0.05, 0, q[2], q[3], SH, "batten", "Y")

        k.lap(length, B, top, k.rows(length, B, 2, S, 5 if side in "fb" else 3, 1.0, 1.65, WH, "paint", 0.75, 0.14, win), WH)
        for x in (0.0, length - 0.16):
            k.block(x, x + 0.16, -0.05, 0.02, B, top, "#f4f2ea", "wood")
        k.band(length, top - 0.42, 0.25, 0.08, "#f4f2ea", "wood")

    k.around(X0, X1, 0, Y1, f)
    k.slopes(X0, X1, 0, Y1, top, top + 3.6, 0.45, 0.35, RF)
    for e, x in ((-1, X0), (1, X1)):
        k.gable_end(x, 0, Y1, top, top + 3.5, WH, "paint", e)
        k.on(x, 0 if e > 0 else Y1, 90 * e, lambda: k.lap(Y1, top, top, [], WH, gable=3.5))
    for x in (-7.8, -3.5, 0.8):  # dormers

        def dormer():
            k.wall(1.7, top + 0.35, top + 1.95, [(0.4, 1.3, top + 0.6, top + 1.75)], WH, "paint", 0.12)
            k.sash((0.4, 1.3, top + 0.6, top + 1.75), y=0.12, frame="#f4f2ea", lintel=None, sill=None, cols=2)
            k.quads([[(0, 0, top + 1.95), (1.7, 0, top + 1.95), (0.85, 0, top + 2.6), (0.85, 0, top + 2.6)]], WH, "paint")
            for s in (-1, 1):
                a = 0.85 + s * 0.85
                q = [(a, 0, top + 0.35), (a, 2.2, top + 1.95), (a, 0, top + 1.95)]
                k.quads([[*q, q[2]][:: s]], WH, "paint")
                q = [(0.85 + s * 1.05, -0.15, top + 1.82), (0.85 + s * 1.05, 2.3, top + 1.82), (0.85, 3.0, top + 2.68), (0.85, -0.15, top + 2.68)]
                k.quads([q if s > 0 else q[::-1]], RF, "tile")

        k.on(x - 0.85, 0.55, 0, dormer)
    k.chimney(X0 + 0.9, 4.5, top + 2.6, 2.2, 0.9, 1.2, "#8d4f3f", 2)
    # porch
    cx = (X0 + X1) / 2
    k.block(cx - 1.9, cx + 1.9, -1.7, 0, 0, B, "#8d6a5a", "brick", "z")
    for i in range(2):
        k.block(cx - 1.4, cx + 1.4, -2.3 + i * 0.3, -1.7, 0, B * (i + 1) / 3, "#a29d92", "stone", "z")
    for x in (cx - 1.65, cx + 1.65):
        k.lathe([(0, 0.18), (0.1, 0.18), (0.14, 0.12), (2.3, 0.1), (2.36, 0.16), (2.45, 0.16)], (x, -1.5, B), "#f4f2ea", "paint", "Z", 16)
    k.block(cx - 2.0, cx + 2.0, -1.8, 0, B + 2.45, B + 2.75, "#f4f2ea", "wood")
    q = [(cx - 2.0, -1.8, B + 2.75), (cx + 2.0, -1.8, B + 2.75), (cx, -1.8, B + 3.6)]
    k.quads([[*q, q[2]]], "#f4f2ea", "wood")
    for s in (-1, 1):
        q = [(cx + s * 2.15, -1.95, B + 2.7), (cx + s * 2.15, 0, B + 2.7), (cx, 0, B + 3.7), (cx, -1.95, B + 3.7)]
        k.quads([q if s > 0 else q[::-1]], RF, "tile")
    # garage
    G0, G1, E = 3.0, 9.6, 3.1

    def g(length, side):
        if side == "f":
            holes = [(0.45, 3.05, 0.05, 2.25), (3.55, 6.15, 0.05, 2.25)]
            k.wall(length, 0, E, holes, WH, "paint", 0.14)
            k.lap(length, 0.05, E, holes, WH)
            for h in holes:
                k.garage(*h, "#f4f2ea", y=0.14, boards=4)
        else:
            k.wall(length, 0, E, [(2.0, 3.2, 1.2, 2.3)], WH, "paint", 0.14), k.sash((2.0, 3.2, 1.2, 2.3), y=0.14, frame="#f4f2ea", lintel=None, sill=None)
            k.lap(length, 0.05, E, [(2.0, 3.2, 1.2, 2.3)], WH)

    k.around(G0, G1, 1.5, 8.5, g, "frb")
    k.slopes(G0, G1, 1.5, 8.5, E, E + 2.3, 0.4, 0.3, RF)
    k.gable_end(G1, 1.5, 8.5, E, E + 2.2, WH, "paint", 1), k.on(G1, 1.5, 90, lambda: k.lap(7.0, E, E, [], WH, gable=2.2))
    k.box(((G0 + G1) / 2, 1.15, E + 0.35), (1.7, 0.05, 1.05), "#f1efe6", "paint", 0.02)
    k.tube([((G0 + G1) / 2 + 0.23 * math.cos(v), 0.88 + 0.23 * math.sin(v), E + 0.02) for v in np.linspace(0, TAU, 13)], 0.015, "#d2622b", "steel", 5)
    k.paving(3.3, 9.3, -8.0, 1.5, 0.08, "#8f8c86", 3.0)
    k.on(4.8, -2.4, -90, lambda: k.car("#6a1f24"), 0.09)
    k.paving(cx - 0.7, cx + 0.7, -8.0, -2.3, 0.08, "#b0a999", 0.7)
    k.tree(-7.6, -5.0, 0.05, 8.2, 2.7, ("#c8642b", "#d98a2f", "#b0452a"), leaves=820)
    k.tree(-9.2, 10.6, 0.05, 8.0, 2.2, leaves=520)
    for x in (*np.arange(X0 + 0.6, cx - 2.2, 0.9), *np.arange(cx + 2.4, X1 - 0.2, 0.9)):
        k.clump((float(x), -0.6, 0.45), (0.5, 0.42, 0.45), 70, 0.17, GREENS, "small", -0.7)
    k.block(-9.4, -9.25, -7.6, -7.45, 0, 1.0, "#f4f2ea", "wood", "z"), k.box((-9.32, -7.6, 1.12), (0.22, 0.48, 0.24), "#c8352b", "paint", 0.07)
    return k.end("home_family")


def home_loggias():
    """New flats on stilts of glass: white render, deep loggias whose side walls are painted yellow, coral and teal, no two floors alike, a
    planted roof, bicycles at the door."""
    k = Quarter(569)
    W, D, Z, S, F = 25.0, 15.0, 3.8, 3.05, 7
    WH = "#eceae4"
    C = ("#e3b23c", "#d9705a", "#3f8f92", "#8fb06a")
    top = Z + F * S

    def f(length, side):
        k.glazed(length - 1.0, 0.1, Z - 0.3, 2.1, "#33373a", rooms=3, x0=0.5, y=1.2 if side == "f" else 0.3)
        for i in range(int(length / 5) + 1):
            x = min(max(i * length / int(length / 5), 0.35), length - 0.35)
            k.block(x - 0.35, x + 0.35, 0, 0.7, 0, Z, WH, "stone", "zZ")
        n = round(length / 4.15)
        c = length / n
        for j in range(F):
            z = Z + j * S
            deep = [(i, (i * 7 + j * 5 + (0 if side == "f" else 2)) % 5 < 3) for i in range(n)]
            holes = [(i * c + 0.3, (i + 1) * c - 0.3, z + 0.2, z + S - 0.12) if d else (i * c + 1.1, (i + 1) * c - 1.1, z + 0.2, z + 2.45) for i, d in deep]
            k.wall(length, z, z + S, holes, WH, "stone", 0.22)
            for (i, d), q in zip(deep, holes):
                if not d:
                    k.window(*q, y=0.22, cols=2, frame="#33373a", floor=q[2], high=S)
                    k.on(0, 0.08, 0, lambda: k.rail([(q[0] + 0.02, 0), (q[1] - 0.02, 0)], q[2], "glass", "#33373a", 0.95))
                    continue
                col = C[(i + 2 * j + (1 if side in "rl" else 0)) % 4]
                a, b, y1 = q[0], q[1], 1.6
                k.quads([[(a, y1, q[2]), (a, 0.2, q[2]), (a, 0.2, q[3]), (a, y1, q[3])][::-1], [(b, y1, q[2]), (b, 0.2, q[2]), (b, 0.2, q[3]), (b, y1, q[3])], [(a, 0.2, q[3]), (b, 0.2, q[3]), (b, y1, q[3]), (a, y1, q[3])][::-1]], col, "stone")
                k.quads([[(a, 0.2, q[2]), (b, 0.2, q[2]), (b, y1, q[2]), (a, y1, q[2])]], "#a8784e", "board")
                k.on(0, y1 - 0.12, 0, lambda: k.window(a, b, q[2], q[3], y=0.12, cols=3, frame="#33373a", floor=q[2], high=S))
                k.on(0, 0.08, 0, lambda: k.rail([(a + 0.02, 0), (b - 0.02, 0)], q[2], "glass", "#33373a", 1.0))
                if (i + j) % 2:
                    k.clump((a + 0.5, 0.6, q[2] + 0.55), (0.3, 0.3, 0.5), 45, 0.2, GREENS, "broad", -0.6)
        k.block(-0.02, length + 0.02, -0.02, 0.25, top, top + 0.7, WH, "stone")

    k.around(-W / 2, W / 2, 0, D, f)
    k.block(-W / 2, W / 2, 0, D, Z - 0.3, Z + 0.02, WH, "stone")
    k.block(-W / 2 + 0.25, W / 2 - 0.25, 0.25, D - 0.25, top + 0.1, top + 0.3, "#6d6a5f", "stone", "z")
    k.block(3.5, 9.5, 5, 10, top + 0.3, top + 3.0, "#33373a", "batten", "z")
    for i in range(22):  # the garden on the roof
        x, y = -W / 2 + 1.5 + (i * 5.3) % 14, 1.6 + (i * 3.7) % 11.6
        (k.grass(x, y, top + 0.3, 0.8) if i % 3 else k.shrub(x, y, top + 0.3, 0.7, 0.9, n=60))
    for i in range(7):
        k.panel(4.2 + (i % 4) * 1.2, 11.6 if i < 4 else 13.4, top + 0.3)
    k.paving(-W / 2 - 0.3, W / 2 + 0.3, -3.0, 1.2, 0.03, "#b3aea4", 1.4)
    for i in range(7):
        k.tube([(-9.5 + i * 0.75, -1.6, 0.03), (-9.5 + i * 0.75, -1.6, 0.8), (-9.5 + i * 0.75, -0.9, 0.8), (-9.5 + i * 0.75, -0.9, 0.03)], 0.025, "#b9bdbf", "steel", 6)
    for x in (4.0, 9.5):
        k.block(x - 1.0, x + 1.0, -2.6, -1.4, 0, 0.5, "#8a8780", "stone", "z")
        k.tree(x, -2.0, 0.5, 5.2, 1.5, leaves=460)
    return k.end("home_loggias")


def home_mansion():
    """A red mansion block of Kensington, 1895: bands of white stone, polygonal bays up five floors under pointed roofs, Dutch gables,
    an arched porch, area railings."""
    k = Quarter(571)
    W, D, Z, S, F = 23.0, 14.0, 3.9, 3.3, 5
    BR, ST = "#a34a36", "#e3dac4"
    top = Z + (F - 1) * S

    def f(length, side):
        if side == "f":
            k.wall(length, 0, Z, [(10.0, 13.0, 0.05, 3.3), (0.9, 1.9, 0.9, 3.1), (length - 1.9, length - 0.9, 0.9, 3.1), (7.9, 9.0, 0.9, 3.1), (14.0, 15.1, 0.9, 3.1)], ST, "ashlar", 0.3)
            k.arch(10.0, 13.0, 1.9, ST, "stone", "#cfc3a8", 0.3, wide=0.35, out=0.08, rise=1.4)
            k.door(10.6, 12.4, 0.3, 2.6, "#24443a", y=0.6, glazed=0.45)
            k.block(10.0, 13.0, 0.3, 0.9, 0.0, 0.3, "#a29d92", "stone")
            for q in ((0.9, 1.9, 0.9, 3.1), (length - 1.9, length - 0.9, 0.9, 3.1), (7.9, 9.0, 0.9, 3.1), (14.0, 15.1, 0.9, 3.1)):
                k.sash(q, y=0.3, frame="#f0ede2", lintel=None, sill=ST, floor=0.3)
            holes = [q for j in range(F - 1) for q in ((10.2, 11.2, Z + j * S + 0.7, Z + j * S + 2.7), (11.8, 12.8, Z + j * S + 0.7, Z + j * S + 2.7), (0.6, 1.5, Z + j * S + 0.7, Z + j * S + 2.7), (length - 1.5, length - 0.6, Z + j * S + 0.7, Z + j * S + 2.7), (8.2, 9.1, Z + j * S + 0.7, Z + j * S + 2.7), (13.9, 14.8, Z + j * S + 0.7, Z + j * S + 2.7))]
            k.wall(length, Z, top, holes, BR, "brick", 0.22)
            for q in holes:
                k.sash(q, y=0.22, frame="#f0ede2", lintel=ST, sill=ST, cols=2, floor=q[2] - 0.7, high=S)
            for j in range(F - 1):
                k.band(length, Z + j * S - 0.05, 0.3, 0.06, ST), k.band(length, Z + j * S + 1.6, 0.12, 0.03, ST)
        else:
            k.rows(length, 0, F, top / F, 7 if side == "b" else 4, 1.05, 1.9, BR, "brick", 0.8, 0.2, lambda q, i, j: k.sash(q, y=0.2, frame="#f0ede2", lintel=ST, sill=ST, high=S))
        k.cornice(length, top - 0.1, 0.4, 0.5, ST, "stone", 0)

    k.around(-W / 2, W / 2, 0, D, f)
    for cx in (-W / 2 + 4.7, W / 2 - 4.7):  # bays
        r = 2.6
        pts = [(cx - r, 0.0), (cx - r * 0.55, -1.25), (cx + r * 0.55, -1.25), (cx + r, 0.0)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, by - ay)
            t = math.degrees(math.atan2(by - ay, bx - ax))

            def face():
                m = 2 if L > 2 else 1
                w = 1.0 if m == 2 else 0.9
                k.wall(L, 0, Z, [((i + 0.5) * L / m - w / 2, (i + 0.5) * L / m + w / 2, 0.9, 3.1) for i in range(m)], ST, "ashlar", 0.2)
                k.rows(L, Z, F - 1, S, m, w, 2.0, BR, "brick", 0.7, 0.2, lambda q, i, j: k.sash(q, y=0.2, frame="#f0ede2", lintel=ST, sill=ST, cols=2, floor=q[2] - 0.7, high=S))
                for i in range(m):
                    k.sash(((i + 0.5) * L / m - w / 2, (i + 0.5) * L / m + w / 2, 0.9, 3.1), y=0.2, frame="#f0ede2", lintel=None, sill=ST)
                for j in range(F - 1):
                    k.band(L, Z + j * S - 0.05, 0.3, 0.06, ST, "stone", False), k.band(L, Z + j * S + 1.6, 0.12, 0.03, ST, "stone", False)
                k.band(L, top - 0.1, 0.5, 0.3, ST, "stone", False)

            k.on(ax, ay, t, face)
        e = [(cx - r - 0.25, 0.3), (cx - r * 0.55 - 0.15, -1.55), (cx + r * 0.55 + 0.15, -1.55), (cx + r + 0.25, 0.3), (cx + r * 0.55, 1.9), (cx - r * 0.55, 1.9)]
        k.quads([[(*e[i], top + 0.42), (*e[(i + 1) % 6], top + 0.42), (cx, 0.2, top + 4.6), (cx, 0.2, top + 4.6)] for i in range(6)], "#5b6268", "tile")
        k.bar((cx, 0.2, top + 4.5), (cx, 0.2, top + 5.6), 0.04, "#5d8274", "steel", 6), k.dome((cx, 0.2, top + 5.0), (0.16, 0.16, 0.16), "#5d8274", "steel", 10, 6)
    k.slopes(-W / 2, W / 2, 0, D, top + 0.35, top + 4.6, 0.25, 0.0, "#5b6268")
    for e, x in ((-1, -W / 2), (1, W / 2)):
        k.gable_end(x, 0, D, top, top + 4.5, BR, "brick", e)

    def dutch():  # the gable over the door
        t = np.linspace(0, 1, 14)
        half = [2.6 * (1 - 0.62 * v) + 0.32 * math.sin(v * math.pi * 3) * (1 - v) for v in t]
        z = [top + 0.3 + 4.3 * v for v in t]
        for (p, a), (q, b) in zip(zip(half, z), zip(half[1:], z[1:])):
            k.quads([[(-p, 0, a), (p, 0, a), (q, 0, b), (-q, 0, b)]], BR, "brick")
        for s in (-1, 1):
            k.tube([(s * p, 0.0, a) for p, a in zip(half, z)], 0.13, ST, "stone", 6)
        k.block(-half[-1] - 0.15, half[-1] + 0.15, -0.12, 0.3, z[-1], z[-1] + 0.2, ST, "stone")
        k.quads([[(-1.0, 0, z[-1] + 0.2), (1.0, 0, z[-1] + 0.2), (0, 0, z[-1] + 0.9), (0, 0, z[-1] + 0.9)]], ST, "stone")
        for a in (-1.35, 0.25):
            k.on(a, -0.03, 0, lambda: k.sash((0, 1.1, top + 1.0, top + 2.7), y=0.0, frame="#f0ede2", lintel=ST, sill=ST, cols=2))
        k.disc(0, -0.02, top + 3.6, 0.4, ST, "stone", 0.06)

    k.on(0, -0.02, 0, dutch)
    for x in (-9.0, 0, 9.0):
        k.chimney(x, 8.8, top + 3.2, 3.2, 1.8, 0.8, BR, 5)
    k.paving(-W / 2, W / 2, -3.4, 0, 0.03, "#a5a097", 0.9)
    for a, b in ((-W / 2, -1.7), (1.7, W / 2)):
        k.block(a, b, -2.3, -2.1, 0.03, 0.25, ST, "stone", "z")
        for i in range(int((b - a) / 0.17)):
            x = a + 0.08 + i * 0.17
            k.bar((x, -2.2, 0.2), (x, -2.2, 1.25), 0.012, IRON, "paint", 4)
        k.block(a, b, -2.22, -2.18, 1.1, 1.15, IRON, "paint")
    return k.end("home_mansion")


def works_warehouse():
    """A brick warehouse by the water, 1880: five floors of small arched windows with iron shutters, loading doors one above the other
    under a hoist, a painted name faded by the rain, a cobbled quay with barrels, crates and bollards."""
    k = Quarter(577)
    W, D, S, F = 20.0, 15.0, 3.5, 4
    BR, ST = "#7d4838", "#b9ae98"
    top = F * S + 1.5

    def f(length, side):
        n = 6 if side in "fb" else 4
        load = side in "f"

        def win(q, i, j):
            if load and i in (2, 3):
                return
            sp = q[3] - 0.35
            k.arch(q[0], q[1], sp, BR, "brick", "#6b3a2c", 0.3, wide=0.24, rise=0.35)
            k.window(q[0], q[1], q[2], q[3], y=0.28, cols=2, rows=3, frame="#3f4a48", floor=q[2] - 1, high=S)
            k.block(q[0] - 0.08, q[1] + 0.08, -0.08, 0.1, q[2] - 0.14, q[2], ST, "stone")
            if (i + j) % 2 == 0:
                for s in (-1, 1):
                    a = q[0] - 0.62 if s < 0 else q[1] + 0.04
                    k.block(a, a + 0.58, -0.07, -0.02, q[2], sp + 0.2, "#4a6a5c", "steel", "Y")

        k.rows(length, 0.4, F, S, n, 1.2, 2.1, BR, "brick", 0.9, 0.3, win, 1.1, lambda i, j: load and i in (2, 3))
        k.block(-0.02, length + 0.02, -0.06, 0, 0, 0.4, ST, "stone")
        if load:
            for j in range(F):
                z = 0.4 + j * S
                a, b = length / 2 - 1.3, length / 2 + 1.3
                k.block(a - 0.2, b + 0.2, -0.05, 0, z, z + 2.9, ST, "stone")
                k.block(a, length / 2 - 0.02, -0.1, -0.04, z + 0.1, z + 2.7, "#5a4632", "batten"), k.block(length / 2 + 0.02, b, -0.1, -0.04, z + 0.1, z + 2.7, "#5a4632", "batten")
                k.block(a - 0.3, b + 0.3, -0.7, 0, z - 0.02, z + 0.1, "#6b563e", "board") if j else None
            k.block(length / 2 - 1.9, length / 2 + 1.9, -1.7, 0.3, top + 0.4, top + 2.4, "#5a4632", "batten")
            for s in (-1, 1):
                q = [(length / 2 + s * 2.2, -1.95, top + 2.3), (length / 2 + s * 2.2, 1.6, top + 2.3), (length / 2, 1.6, top + 3.5), (length / 2, -1.95, top + 3.5)]
                k.quads([q if s > 0 else q[::-1]], "#4d545a", "tile")
            q = [(length / 2 - 1.9, -1.7, top + 2.4), (length / 2 + 1.9, -1.7, top + 2.4), (length / 2, -1.7, top + 3.42)]
            k.quads([[*q, q[2]]], "#5a4632", "batten")
            k.bar((length / 2, -1.4, top + 0.5), (length / 2, -1.4, 5.2), 0.02, "#8a7a5a", "cloth", 5)
            k.box((length / 2, -1.4, 4.9), (1.0, 0.8, 0.7), "#a8784e", "wood", 0.03)
            k.quads([[(0.8, -0.012, top - 1.02), (7.3, -0.012, top - 1.02), (7.3, -0.012, top - 0.18), (0.8, -0.012, top - 0.18)]], "#a59a86", "paint")
            k.text("HARBOUR", 4.05, -0.015, top - 0.6, 0.55, "#4a3a34", "paint", 0.012)
            k.quads([[(12.7, -0.012, top - 1.02), (19.2, -0.012, top - 1.02), (19.2, -0.012, top - 0.18), (12.7, -0.012, top - 0.18)]], "#a59a86", "paint")
            k.text("STORES 9", 15.95, -0.015, top - 0.6, 0.55, "#4a3a34", "paint", 0.012)
        k.cornice(length, top - 0.05, 0.3, 0.5, BR, "brick", 0.5)
        for x in (0.3, length - 0.3):
            k.block(x - 0.3, x + 0.3, -0.12, 0, 0, top, BR, "brick", "Yz")

    k.around(-W / 2, W / 2, 0, D, f)
    k.slopes(-W / 2, W / 2, 0, D, top + 0.35, top + 4.0, 0.3, 0.1, "#565d63")
    for e, x in ((-1, -W / 2), (1, W / 2)):
        k.gable_end(x, 0, D, top + 0.2, top + 3.9, BR, "brick", e)
    k.paving(-W / 2 - 0.5, W / 2 + 0.5, -5.0, 0, 0.03, "#7f7a70", 0.4)
    for i, (x, y) in enumerate(((-8.4, -1.4), (-7.7, -1.2), (-8.0, -2.1), (7.8, -1.6))):
        k.barrel(x, y, 0.03)
    k.barrel(-8.05, -1.55, 0.88)
    for x, y, z, s in ((5.0, -1.4, 0.03, 1.1), (6.2, -1.5, 0.03, 1.0), (5.5, -1.45, 1.13, 0.9), (-5.2, -1.3, 0.03, 1.2)):
        k.box((x, y, z + s / 2), (s, s, s), "#a8784e", "wood", 0.02)
        for e in (-1, 1):
            k.box((x + e * s * 0.46, y - s / 2 - 0.02, z + s / 2), (0.09, 0.04, s), "#8a6038", "wood", 0.005), k.box((x, y - s / 2 - 0.02, z + s / 2 + e * s * 0.46), (s, 0.04, 0.09), "#8a6038", "wood", 0.005)
    for x in (-6, 0, 6):
        k.lathe([(0, 0.26), (0.06, 0.26), (0.1, 0.17), (0.5, 0.15), (0.55, 0.26), (0.68, 0.24), (0.74, 0.0)], (x, -4.4, 0.03), "#26282a", "cast", "Z", 14)
    return k.end("works_warehouse")


def works_factory():
    """A works under five saw-tooth roofs with a tall brick stack, a gatehouse with a clock, big steel windows, a yard with a lorry,
    pipes and a silo."""
    k = Quarter(587)
    W, D, H = 38.0, 30.0, 6.4
    BR, FR = "#8d5340", "#41504f"
    k.yard(-W / 2, W / 2, -9.0, D - 9.0, "#6d6a66")
    X0, X1, D1 = -17.0, 13.0, 17.0

    def f(length, side):
        n = round(length / 5)
        c = length / n
        holes = [(i * c + 0.7, (i + 1) * c - 0.7, 1.3, 5.2) for i in range(n) if not (side == "f" and i == 4)]
        if side == "f":
            holes.append((4 * c + 0.5, 5 * c - 0.5, 0.05, 4.4))
        k.wall(length, 0, H, holes, BR, "brick", 0.3)
        for h in holes:
            if h[2] < 1:
                k.garage(*h, "#5f7f8a", y=0.3, boards=9)
            else:
                k.window(*h, y=0.3, cols=6, rows=5, frame=FR, floor=0, high=6, wide=0.045)
                k.block(h[0] - 0.1, h[1] + 0.1, -0.08, 0.1, h[2] - 0.15, h[2], "#b9ae98", "stone")
            k.block(h[0] - 0.15, h[1] + 0.15, -0.05, 0, h[3], h[3] + 0.4, "#6b3a2c", "brick")
        for i in range(n + 1):
            x = min(max(i * c, 0.35), length - 0.35)
            k.block(x - 0.35, x + 0.35, -0.2, 0, 0, H - 0.4, BR, "brick", "Yz"), k.block(x - 0.42, x + 0.42, -0.27, 0, H - 0.4, H - 0.2, "#b9ae98", "stone")
        k.band(length, H - 0.12, 0.2, 0.12, "#b9ae98")

    k.around(X0, X1, 0, D1, f)
    k.sawtooth(X0, X1, 0, D1, H, 5, 2.8, "#6f6a62", BR, FR)
    k.block(X0 + 6.0, X0 + 17.0, -0.24, 0, 5.62, 6.18, "#d8ccb2", "stone")
    k.text("NORTHLIGHT WORKS", X0 + 11.5, -0.25, 5.9, 0.42, "#2f3a3f", "paint", 0.03)
    # stack
    k.block(14.2, 17.6, 9.0, 12.4, 0, 3.2, BR, "brick", "z"), k.block(14.0, 17.8, 8.8, 12.6, 3.2, 3.5, "#b9ae98", "stone")
    k.lathe([(3.5, 1.45), (24.0, 0.95), (24.1, 1.15), (24.8, 1.2), (25.2, 1.3), (25.6, 1.25), (25.6, 0.8), (24.5, 0.75)], (15.9, 10.7, 0), "#94563f", "brick", "Z", 24)
    for z in (9, 15, 21):
        k.lathe([(z, 1.49 - (z - 3.5) * 0.0244), (z + 0.16, 1.49 - (z - 3.5) * 0.0244)], (15.9, 10.7, 0), "#4a4d50", "steel", "Z", 24)
    for z, c in ((22.2, "#e6e4dc"), (22.9, "#c8452f"), (23.6, "#e6e4dc")):
        k.lathe([(z - 0.7, 1.02 - (z - 22.9) * 0.0244 + 0.02), (z, 1.0 - (z - 22.9) * 0.0244 + 0.015)], (15.9, 10.7, 0), c, "paint", "Z", 24)
    # silo and pipes
    k.lathe([(1.6, 0.25), (3.2, 1.5), (9.0, 1.5), (9.8, 0.6), (9.9, 0.0)], (15.6, 4.2, 0), "#c3c7c8", "steel", "Z", 24)
    for i in range(4):
        t = i * TAU / 4 + 0.78
        k.bar((15.6 + 1.35 * math.cos(t), 4.2 + 1.35 * math.sin(t), 0), (15.6 + 1.35 * math.cos(t), 4.2 + 1.35 * math.sin(t), 4.0), 0.08, "#8d9294", "steel", 8)
    k.tube([(13.0, 4.2, 5.4), (14.2, 4.2, 5.4), (14.2, 4.2, 9.6), (15.6, 4.2, 10.3)], 0.2, "#b06a3a", "steel", 10)
    k.tube([(13.0, 10.7, 4.6), (14.6, 10.7, 4.6)], 0.42, "#8d9294", "steel", 14)

    def lorry():
        k.box((2.9, 0, 1.55), (1.9, 2.35, 2.2), "#d08a2b", "paint", 0.16), k.box((3.1, 0, 2.05), (1.6, 2.38, 0.8), "#15191c", "glass", 0.08)
        k.box((-1.2, 0, 2.05), (5.8, 2.45, 2.5), "#e6e4dc", "paint", 0.05), k.box((0, 0, 0.7), (7.4, 1.0, 0.25), "#26282a", "steel", 0.03)
        for s in (-1, 1):
            k.box((-1.2, s * 1.235, 2.2), (3.4, 0.02, 0.8), "#d08a2b", "paint", 0.004)
            for a in (-2.9, -1.7, 2.8):
                k.lathe([(-0.15, 0), (-0.15, 0.5), (0.15, 0.5), (0.15, 0)], (a, s * 1.02, 0.52), "#17181a", "rubber", "Y", 18), k.lathe([(-0.16, 0), (-0.16, 0.26), (0.16, 0.26), (0.16, 0)], (a, s * 1.02, 0.52), "#c9cccb", "steel", "Y", 12)
            k.box((3.87, s * 0.85, 1.0), (0.05, 0.4, 0.22), "#fff1d6", "lamp", 0.03)

    k.on(5.4, -4.6, 25, lorry, 0.055)
    # gatehouse
    k.around(-17, -12, -8.0, -4.0, lambda length, side: (k.wall(length, 0, 3.2, [(0.9, length - 0.9, 1.0, 2.5)], BR, "brick", 0.2), k.window(0.9, length - 0.9, 1.0, 2.5, y=0.2, cols=3, rows=2, frame=FR)))
    for s in range(4):
        c = [(-17.4, -8.4), (-11.6, -8.4), (-11.6, -3.6), (-17.4, -3.6)]
        a, b = c[s], c[(s + 1) % 4]
        k.quads([[(*a, 3.2), (*b, 3.2), (-14.5, -6.0, 4.9), (-14.5, -6.0, 4.9)]], "#5b6268", "tile")
    for x in (-10.6, -3.4):
        k.block(x - 0.4, x + 0.4, -8.9, -8.1, 0, 2.8, BR, "brick", "z"), k.block(x - 0.5, x + 0.5, -9.0, -8.0, 2.8, 3.0, "#b9ae98", "stone"), k.dome((x, -8.5, 3.25), (0.22, 0.22, 0.24), "#ffe6b8", "lamp", 12, 7)
    k.block(-3.0, W / 2, -8.7, -8.45, 0, 2.0, BR, "brick", "z"), k.block(-3.0, W / 2, -8.76, -8.39, 2.0, 2.12, "#b9ae98", "stone")
    for i in range(3):
        k.bin(9.5 + i * 0.9, -1.0, 0.05, ("#3f6b4f", "#4a5a6a", "#7a5a30")[i])
    for i in range(5):
        k.box((-1.5 + (i % 3) * 1.25, -1.2, 0.12 + (i // 3) * 0.14), (1.2, 1.0, 0.13), "#a8875e", "wood", 0.01)
    return k.end("works_factory", reach=2.0)


def works_greenhouse():
    """A nursery: two long glasshouses, rows of young plants, a timber shop, a windmill pump, a delivery van, polytunnel ribs."""
    k = Quarter(593)
    W, D = 30.0, 26.0
    k.lawn(-W / 2, W / 2, -5.0, D - 5, "#6b7a44")
    k.paving(-2.0, 2.0, -5.0, D - 5.5, 0.07, "#b0a58e", 1.0)
    G, FR = "#7f9aa3", "#eceee8"
    for x0 in (-13.5, 3.5):
        x1, y0, y1, e, r = x0 + 9.5, 3.0, 19.0, 2.4, 4.6
        m = (x0 + x1) / 2
        k.block(x0, x1, y0, y1, 0, 0.55, "#9c5a44", "brick", "z")
        n = 12
        for i in range(n):
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            for s, x in ((-1, x0), (1, x1)):
                q = [(x, a, 0.55), (x, b, 0.55), (x, b, e), (x, a, e)]
                k.quads([q[:: s], [(x, a, e), (x, b, e), (m, b, r), (m, a, r)][:: s]], G, "glass")
        for i in range(n + 1):
            y = y0 + (y1 - y0) * i / n
            k.tube([(x0, y, 0.5), (x0, y, e), (m, y, r), (x1, y, e), (x1, y, 0.5)], 0.045, FR, "paint", 5)
        for y, s in ((y0, 1), (y1, -1)):
            k.quads([[(x0, y, 0.55), (x1, y, 0.55), (x1, y, e), (x0, y, e)][:: s], [(x0, y, e), (x1, y, e), (m, y, r), (m, y, r)][:: s]], G, "glass")
            for i in range(1, 8):
                x = x0 + 9.5 * i / 8
                k.bar((x, y, 0.55), (x, y, e + (r - e) * (1 - abs(x - m) / 4.75)), 0.03, FR, "paint", 5)
        k.block(m - 0.6, m + 0.6, y0 - 0.06, y0 + 0.02, 0.05, 2.25, "#4a7a5c", "batten")
        for z in (e, 0.6):
            for x in (x0, x1):
                k.bar((x, y0, z), (x, y1, z), 0.05, FR, "paint", 5)
        k.bar((m, y0, r), (m, y1, r), 0.06, FR, "paint", 6)
        for j in range(2):  # benches of plants inside
            for i in range(7):
                k.clump((x0 + 2.4 + j * 4.7, y0 + 1.4 + i * 2.2, 1.1), (1.4, 0.95, 0.5), 60, 0.22, (("#5f7c38", "#4d6b2f"), ("#6b8a3a", "#d9705a"), ("#5d7f3b", "#e3c33f"), ("#4c6c30", "#8d5bb5"))[(i + j) % 4], "broad", -0.4)
    for i in range(5):  # flower beds outside
        for s in (-1, 1):
            x = s * 5.2
            k.block(x - 2.6, x + 2.6, -3.9 + i * 1.25, -3.1 + i * 1.25, 0, 0.12, "#5a4632", "stone", "z")
            k.clump((x, -3.5 + i * 1.25, 0.28), (2.6, 0.36, 0.2), 130, 0.15, ("#5f7c38", ("#d8434f", "#e3c33f", "#c9507a", "#8d5bb5", "#f3ece4")[(i + (s > 0) * 2) % 5], "#4d6b2f"), "small", -0.5)
    k.around(9.0, 14.5, -4.0, 0.6, lambda length, side: (k.wall(length, 0, 2.7, [(0.7, length - 0.7, 0.9, 2.2)], "#a8784e", "board", 0.12), k.window(0.7, length - 0.7, 0.9, 2.2, y=0.12, cols=3, frame="#4a7a5c")))
    k.slopes(9.0, 14.5, -4.0, 0.6, 2.7, 4.3, 0.4, 0.3, "#5a7a5c")
    for e, x in ((-1, 9.0), (1, 14.5)):
        k.gable_end(x, -4.0, 0.6, 2.7, 4.2, "#a8784e", "board", e)
    k.block(9.6, 13.9, -4.10, -4.03, 2.2, 2.55, "#f0ede2", "paint"), k.text("GARDEN SHOP", 11.75, -4.11, 2.37, 0.24, "#3f6b4a")
    for a in range(4):  # the wind pump
        t = a * TAU / 4 + 0.78
        k.bar((-11.5 + 1.0 * math.cos(t), -1.0 + 1.0 * math.sin(t), 0), (-11.5 + 0.15 * math.cos(t), -1.0 + 0.15 * math.sin(t), 8.0), 0.05, "#8d9294", "steel", 6)
        for z in (2, 4, 6):
            u = t + TAU / 4
            r0 = 1.0 - 0.85 * z / 8
            k.bar((-11.5 + r0 * math.cos(t), -1 + r0 * math.sin(t), z), (-11.5 + r0 * math.cos(u), -1 + r0 * math.sin(u), z), 0.025, "#8d9294", "steel", 5)
    for i in range(14):
        t = i * TAU / 14
        c, s = math.cos(t), math.sin(t)
        q = [(-11.5 + 0.35 * c, -1.3, 8.1 + 0.35 * s), (-11.5 + 1.4 * c - 0.2 * s, -1.22, 8.1 + 1.4 * s + 0.2 * c), (-11.5 + 1.4 * c + 0.2 * s, -1.38, 8.1 + 1.4 * s - 0.2 * c), (-11.5 + 0.35 * c, -1.3, 8.1 + 0.35 * s)]
        k.quads([q, q[::-1]], "#c9cccb", "steel")
    k.quads([[(-11.5, -0.7, 8.0), (-11.5, 0.9, 7.6), (-11.5, 0.9, 8.7), (-11.5, -0.7, 8.2)], [(-11.5, -0.7, 8.2), (-11.5, 0.9, 8.7), (-11.5, 0.9, 7.6), (-11.5, -0.7, 8.0)]], "#c8452f", "steel")
    return k.end("works_greenhouse")


def home_courtyard():
    """A house of the south round its court: white lime walls, blue shutters and door, a pergola under a vine, an outside stair, clay pots,
    an olive tree, a flat roof with a dovecote, bougainvillea over the wall."""
    k = Quarter(599)
    W, D = 17.0, 16.0
    WH, BL = "#efe9db", "#2f6f9c"
    k.paving(-W / 2, W / 2, -4.0, D - 4, 0.05, "#c9bda4", 0.8)

    def f(F):
        def g(length, side):
            n = max(1, round(length / 3.0))

            def win(q, i, j):
                k.window(*q, y=0.32, cols=2, rows=2, frame=BL, floor=q[2] - 0.8, high=3)
                for s in (-1, 1):
                    a = q[0] - 0.5 if s < 0 else q[1] + 0.02
                    k.block(a, a + 0.48, -0.07, -0.01, q[2], q[3], BL, "batten", "Y")
                if j and i % 2 == 0:
                    k.window_box(q[0], q[1], q[2] - 0.02, -0.03)

            k.rows(length, 0, F, 3.1, n, 0.95, 1.35, WH, "stone", 1.0, 0.32, win)
            k.block(-0.03, length + 0.03, -0.03, 0.3, F * 3.1 - 0.02, F * 3.1 + 0.55, WH, "stone")
            k.block(-0.02, length + 0.02, -0.02, 0, 0, 0.4, "#b9c4c4", "stone")
        return g

    k.around(-7.5, 0.0, 3.0, 11.0, f(2)), k.block(-7.4, -0.1, 3.1, 10.9, 6.2, 6.3, "#c9bda4", "stone")
    k.around(0.0, 7.6, 5.0, 11.0, f(1), "frb"), k.block(0.0, 7.5, 5.1, 10.9, 3.1, 3.2, "#c9bda4", "stone")
    k.on(-5.0, 2.95, 0, lambda: (k.block(-0.2, 1.4, -0.03, 0.02, 0, 2.45, "#d9cfba", "stone"), k.block(0, 1.2, -0.07, -0.02, 0.05, 2.25, BL, "batten")))
    for i in range(12):  # stair to the roof of the low wing
        k.block(6.9 - i * 0.42, 7.4 - i * 0.42 + 0.02, 3.9, 5.0, 0, 3.1 * (i + 1) / 12, WH, "stone", "z")
    # pergola
    for x in (-7.0, -3.6, -0.3):
        k.bar((x, 0.4, 0), (x, 0.4, 2.6), 0.07, "#8a6a48", "wood", 7)
        k.bar((x, 0.0, 2.6), (x, 3.0, 2.75), 0.06, "#8a6a48", "wood", 6)
    for i in range(9):
        k.bar((-7.4 + 0.0, 0.2 + i * 0.33, 2.72 + i * 0.01), (0.1, 0.2 + i * 0.33, 2.72 + i * 0.01), 0.03, "#8a6a48", "wood", 5)
    k.clump((-3.7, 1.5, 2.9), (3.8, 1.5, 0.28), 420, 0.24, ("#5f7c38", "#6b8a3a", "#4d6b2f"), "broad", -0.7)
    for i in range(12):
        k.clump((-6.6 + (i * 2.3) % 6.2, 0.5 + (i * 1.1) % 2.2, 2.45), (0.09, 0.09, 0.16), 12, 0.07, ("#5a2f50", "#6b3a62"), "small", -0.9)
    k.box((-3.6, 1.4, 0.76), (1.8, 0.8, 0.06), "#a8784e", "wood", 0.01)
    for x in (-4.3, -2.9):
        k.box((x, 1.4, 0.4), (0.08, 0.6, 0.7), "#a8784e", "wood", 0.01)
        for s in (-1, 1):
            k.box((x + 0.2, 1.4 + s * 0.75, 0.46), (0.42, 0.4, 0.05), BL, "wood", 0.01), k.box((x + 0.2, 1.4 + s * 0.94, 0.75), (0.42, 0.04, 0.5), BL, "wood", 0.01)
            for a in (0.03, 0.37):
                k.bar((x + a, 1.4 + s * 0.6, 0.05), (x + a, 1.4 + s * 0.6, 0.45), 0.018, BL, "wood", 5)
    # walls, gate, pots, trees
    for a, b in ((-W / 2, -1.4), (0.6, W / 2)):
        k.block(a, b, -4.0, -3.65, 0, 1.6, WH, "stone", "z")
    for x in (-W / 2, W / 2 - 0.35):
        k.block(x, x + 0.35, -3.65, D - 4, 0, 1.6, WH, "stone", "z")
    for i in range(10):
        k.block(-1.35 + i * 0.19, -1.2 + i * 0.19, -3.88, -3.82, 0.1, 1.5 + 0.12 * math.sin(i * math.pi / 9), BL, "wood", "z")
    for i, (x, y, r) in enumerate(((-5.9, 2.5, 0.3), (-3.0, 2.6, 0.26), (0.7, 3.4, 0.34), (2.4, 4.6, 0.28), (5.6, 3.4, 0.36), (-0.4, 2.4, 0.22))):
        k.lathe([(0, r * 0.6), (r * 0.5, r * 0.85), (r * 1.4, r), (r * 1.6, r * 1.12), (r * 1.7, r * 1.1), (r * 1.7, r * 0.85), (r * 1.4, 0.0)], (x, y, 0.05), "#b5653f", "stone", "Z", 16)
        k.clump((x, y, r * 1.7 + 0.35), (r, r, 0.35), 55, 0.17, ("#5d7f3b", ("#c9283a", "#e0566a", "#f3ece4", "#d98fb4")[i % 4], "#4c6c30"), "small", -0.6)
    k.tree(4.4, 0.4, 0.05, 4.4, 1.8, ("#8a9a72", "#75875e", "#9aa884"), "#8a7a68", leaves=620)
    k.clump((7.0, -3.7, 1.7), (1.6, 0.5, 0.75), 260, 0.18, ("#b8357a", "#d0508f", "#5f7c38", "#a92c6c"), "small", -0.8)
    k.clump((-7.4, -3.6, 1.6), (1.2, 0.45, 0.6), 160, 0.18, ("#b8357a", "#d0508f", "#5f7c38", "#a92c6c"), "small", -0.8)
    k.block(-6.6, -5.2, 8.2, 9.6, 6.3, 8.4, WH, "stone", "z"), k.block(-6.75, -5.05, 8.05, 9.75, 8.4, 8.55, "#b5653f", "tile")
    for i in range(3):
        for j in range(3):
            k.block(-6.4 + i * 0.4, -6.18 + i * 0.4, 8.17, 8.21, 6.9 + j * 0.45, 7.15 + j * 0.45, "#26282a", "wood")
    k.rock(6.6, -2.4, 0.05, 0.4), k.shrub(6.0, -2.6, 0.05, 0.5, 0.7)
    return k.end("home_courtyard")


MODELS = {n: f for n, f in globals().items() if n.startswith(("home_", "works_")) and callable(f)}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
