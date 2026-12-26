"""The public buildings of a real town at real size (bpy 5).

    ~/.venvs/bpy/bin/python scripts/blender/build_civic.py --out <scratch> [--only civic_school,...]

Metres, Z up, the front looks at -Y. Subjects: a brick primary school with its playground, a general hospital with an ambulance porch and a
helipad, a fire station with a hose tower, a police station, a museum behind a portico, a terminus railway station under a glazed
vault, an oval football ground with its four masts, a town hall with a belfry.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from quarter_kit import LINE, Quarter  # noqa: E402

TAU = math.tau


def _cross(k, x, y, z, r, color, matter="lamp") -> None:
    k.block(x - r / 3, x + r / 3, y - 0.08, y, z - r, z + r, color, matter, "Y")
    k.block(x - r, x + r, y - 0.08, y, z - r / 3, z + r / 3, color, matter, "Y")


def _clock(k, x, y, z, r, rim="#d6c9ae") -> None:
    k.disc(x, y, z, r * 1.16, rim, "stone", 0.12)
    k.disc(x, y - 0.12, z, r, "#f4efe0", "lamp", 0.03)
    for i in range(12):
        a = TAU * i / 12
        k.box((x + r * 0.84 * math.sin(a), y - 0.16, z + r * 0.84 * math.cos(a)), (0.05 * r + 0.02, 0.03, 0.05 * r + 0.02), "#26282a", "paint", 0.004)
    k.tube([(x, y - 0.18, z), (x - r * 0.34, y - 0.18, z + r * 0.36)], 0.05 * r, "#26282a", "paint", 6)
    k.tube([(x, y - 0.19, z), (x + r * 0.28, y - 0.19, z + r * 0.68)], 0.035 * r, "#26282a", "paint", 6)


def civic_school():
    """A primary school of the 1930s: two floors of red brick in an L round the playground, tall windows in white frames, a clock turret
    over the porch, a covered walk; hopscotch, a basketball hoop, a climbing frame, a fence, trees."""
    k = Quarter(401)
    W, D, Z, S = 44.0, 38.0, 0.0, 3.9
    BR, TR = "#a2553f", "#e3dccb"
    k.yard(-W / 2, W / 2, -D / 2, D / 2, "#77716a")

    def face(bays, front=False):
        def f(length, side):
            n = max(1, round(length / 3.3))

            def win(q, i, j):
                k.window(*q, y=0.22, cols=3, bars=[0.72], frame="#ece8dc", floor=q[2] - 0.9, high=S)
                k.block(q[0] - 0.1, q[1] + 0.1, -0.08, 0.2, q[2] - 0.12, q[2], TR, "stone")
                k.block(q[0] - 0.1, q[1] + 0.1, -0.05, 0.0, q[3], q[3] + 0.3, TR, "stone")

            k.rows(length, 0, 2, S, n, 2.2, 2.1, BR, "brick", 1.0, 0.22, win)
            k.block(-0.05, length + 0.05, -0.08, 0, 0, 0.6, "#8d877c", "stone")
            k.band(length, S - 0.1, 0.25, 0.07, TR)
            k.cornice(length, 2 * S - 0.1, 0.45, 0.45, TR, "stone", 0)
        return f

    # the long wing at the back, the short wing on the left
    x0, x1, y0, y1 = -W / 2 + 1, W / 2 - 2, 7.5, 17.5
    k.around(x0, x1, y0, y1, face(0))
    k.slopes(x0, x1, y0, y1, 2 * S + 0.35, 2 * S + 4.2, 0.5, 0.4, "#7d4434")
    for x, e in ((x0, -1), (x1, 1)):
        k.gable_end(x, y0, y1, 2 * S, 2 * S + 4.0, BR, face=e)
    a0, a1, b0, b1 = -W / 2 + 1, -W / 2 + 10.5, -12.0, 7.4
    k.around(a0, a1, b0, b1, face(0), "frl")
    k.flat_roof(a0, a1, b0, b1 + 0.1, 2 * S + 0.3, 0.5, BR, "brick", coping=TR, units=2)
    # porch and turret
    k.block(2.2, 9.8, y0 - 1.4, y0 + 1, 0, 2 * S + 1.6, BR, "brick", "z")
    k.block(1.9, 10.1, y0 - 1.7, y0 + 1, 2 * S + 1.6, 2 * S + 2.0, TR, "stone")
    k.on(2.2, y0 - 1.41, 0, lambda: (
        k.block(1.6, 6.0, -0.12, 0, 0, 4.2, TR, "stone"),
        k.block(2.0, 5.6, -0.14, -0.1, 0.05, 3.8, "#1d1f21", "paint"),
        k.on(0, -0.42, 0, lambda: (k.door(2.0, 3.8, 0.05, 2.9, "#2f5a7a", y=0.28, glazed=0.6), k.door(3.8, 5.6, 0.05, 2.9, "#2f5a7a", y=0.28, glazed=0.6), k.window(2.0, 5.6, 2.9, 3.8, y=0.28, cols=4))),
        k.text("SCHOOL", 3.8, -0.02, 5.0, 0.75, TR, "stone", 0.08),
        _clock(k, 3.8, -0.02, 7.4, 0.85, TR),
    ))
    k.block(4.6, 7.4, y0 - 0.2, y0 + 2.6, 2 * S + 2.0, 2 * S + 5.4, "#ece8dc", "batten", "z")
    k.lathe([(2 * S + 5.4, 2.3), (2 * S + 5.7, 2.2), (2 * S + 6.3, 1.2), (2 * S + 8.0, 0.35), (2 * S + 8.9, 0.0)], (6.0, y0 + 1.2, 0), "#5d7d74", "steel", "Z", 8)
    k.bar((6.0, y0 + 1.2, 2 * S + 8.7), (6.0, y0 + 1.2, 2 * S + 10.2), 0.03, "#c9a23a", "steel", 6)
    # the playground
    for i in range(7):  # hopscotch
        x, y = -6.0, -13.5 + i * 0.75
        for s in ((-0.4, 0.4) if i in (2, 5) else (0,)):
            k.quads([[(x + s - 0.35, y, 0.06), (x + s + 0.35, y, 0.06), (x + s + 0.35, y + 0.66, 0.06), (x + s - 0.35, y + 0.66, 0.06)]], ("#e3c33f", "#c8452f", "#3f7fb0", "#e8e4d6")[i % 4], "paint")
    for r in (3.2, 1.2):  # ball court
        a = np.linspace(0, TAU, 33)
        k.quads([[(12 + (r - 0.05) * math.cos(p), -8 + (r - 0.05) * math.sin(p), 0.06), (12 + r * math.cos(p), -8 + r * math.sin(p), 0.06), (12 + r * math.cos(q), -8 + r * math.sin(q), 0.06), (12 + (r - 0.05) * math.cos(q), -8 + (r - 0.05) * math.sin(q), 0.06)] for p, q in zip(a, a[1:])], LINE, "paint")
    for y, s in ((-16.6, 1), (0.8, -1)):
        k.bar((12, y, 0.05), (12, y, 3.0), 0.07, "#4a4d50", "steel", 8)
        k.box((12, y + s * 0.5, 3.1), (1.8, 0.06, 1.1), "#e8e4d6", "paint", 0.02)
        k.tube([(12 + 0.23 * math.cos(t), y + s * 0.8 + 0.23 * math.sin(t), 2.85) for t in np.linspace(0, TAU, 13)], 0.015, "#d2622b", "steel", 5)
    for i in range(5):  # climbing arch
        a = np.linspace(0, math.pi, 11)
        k.tube([(2.0 + 1.9 * math.cos(t), -13 + i * 0.7, 0.05 + 1.9 * math.sin(t)) for t in a], 0.03, ("#c8452f", "#3f7fb0", "#e3a52b")[i % 3], "paint", 6)
    for t in np.linspace(0.2, math.pi - 0.2, 9):
        k.bar((2.0 + 1.9 * math.cos(t), -13, 0.05 + 1.9 * math.sin(t)), (2.0 + 1.9 * math.cos(t), -10.2, 0.05 + 1.9 * math.sin(t)), 0.022, "#c9c7c0", "steel", 5)
    for x in (-9.5, -3, 18.5):
        k.box((x, 4.4, 0.45), (1.9, 0.45, 0.07), "#a8784e", "wood", 0.01)
        for s in (-0.75, 0.75):
            k.box((x + s, 4.4, 0.23), (0.08, 0.4, 0.42), "#4a4d50", "steel", 0.01)
    for x, y in ((-4, -2), (19.5, -14), (19.3, 1.0), (4.5, -3.5), (-9.0, -16.2)):
        k.tree(x, y, 0.05, 7.4, 2.4, leaves=620)
    n = 56  # railings to the street
    for i in range(n + 1):
        x = -W / 2 + 0.2 + (W - 0.4) * i / n
        if not 4.0 < x < 8.0:
            k.bar((x, -D / 2 + 0.2, 0.3), (x, -D / 2 + 0.2, 1.75), 0.016, "#2f5a7a", "paint", 4)
    for a, b in ((-W / 2, 4.0), (8.0, W / 2)):
        k.block(a, b, -D / 2 + 0.05, -D / 2 + 0.35, 0, 0.35, BR, "brick", "z")
        for z in (0.5, 1.6):
            k.block(a, b, -D / 2 + 0.17, -D / 2 + 0.23, z, z + 0.05, "#2f5a7a", "paint")
    for x in (3.8, 8.2):
        k.block(x - 0.3, x + 0.3, -D / 2 - 0.05, -D / 2 + 0.5, 0, 2.3, BR, "brick", "z")
        k.block(x - 0.38, x + 0.38, -D / 2 - 0.12, -D / 2 + 0.58, 2.3, 2.45, TR, "stone")
    k.flag(0.8, 5.0, 7.5, ("#2f6fb0", "#f1efe6", "#e3a52b"))
    return k.end("civic_school")


def civic_hospital():
    """A general hospital: a slab of eight floors with ribbon windows and a terracotta screen, a glazed hall with its porch, a low wing for
    emergencies with ambulances, a helipad on the roof."""
    k = Quarter(409)
    W, D = 56.0, 46.0
    k.yard(-W / 2, W / 2, -D / 2, D / 2)
    WH, TERRA, GL = "#e6e7e4", "#c47a55", "#2c3a42"
    S, N = 3.8, 8
    x0, x1, y0, y1 = -21.0, 19.0, 2.0, 18.0

    def ward(length, side):
        k.wall(length, 0, 4.4, [], "#b9bab5", "stone", 0.2)
        for j in range(N):
            z = 4.4 + j * S
            k.block(-0.12, length + 0.12, -0.12, 0.1, z, z + 1.05, WH, "paint")
            n = round(length / 1.6)
            k.pane_flat([(0.0, 0.06, z + 1.05), (length, 0.06, z + 1.05), (length, 0.06, z + S), (0.0, 0.06, z + S)], GL, max(2, round(length / 4)), 0.02, 0.98, 0.02, n)
            for i in range(n + 1):
                x = min(max(length * i / n, 0.05), length - 0.05)
                k.block(x - 0.04, x + 0.04, -0.02, 0.08, z + 1.05, z + S, "#c9cccb", "paint", "zZ")
            if side in "fb":  # sliding screens in terracotta, no two floors alike
                for i in range(n):
                    if (i * 5 + j * 3) % 7 < 2:
                        a = length * i / n
                        k.block(a + 0.1, a + length / n - 0.1, -0.2, -0.12, z + 1.0, z + S + 0.02, TERRA, "batten")
        k.block(-0.15, length + 0.15, -0.15, 0.1, 4.4 + N * S, 4.4 + N * S + 1.0, WH, "paint")

    k.around(x0, x1, y0, y1, ward)
    top = 4.4 + N * S
    k.roof(x0, x1, y0, y1, top, 0.9, 0.3, WH, "#8d8f8b", "paint", 4)
    k.block(-20, -9, 5, 15, top, top + 3.4, "#b9bab5", "batten", "z")  # lifts and plant
    _cross(k, -14.5, 4.99, top + 1.8, 1.1, "#d5342b")
    # helipad
    k.lathe([(top + 1.0, 0.0), (top + 1.0, 7.0), (top + 1.45, 7.6), (top + 1.6, 7.6), (top + 1.6, 0.0)], (9.5, 10, 0), "#5d6165", "stone", "Z", 32)
    for a in np.arange(8) * TAU / 8:
        k.bar((9.5 + 6 * math.cos(a), 10 + 6 * math.sin(a), top), (9.5 + 6 * math.cos(a), 10 + 6 * math.sin(a), top + 1.1), 0.12, "#8d9294", "steel", 8)
        k.dome((9.5 + 7.3 * math.cos(a + 0.2), 10 + 7.3 * math.sin(a + 0.2), top + 1.6), (0.1, 0.1, 0.12), "#8fe08a", "lamp", 8, 4)
    a = np.linspace(0, TAU, 41)
    k.quads([[(9.5 + 5.2 * math.cos(p), 10 + 5.2 * math.sin(p), top + 1.62), (9.5 + 5.6 * math.cos(p), 10 + 5.6 * math.sin(p), top + 1.62), (9.5 + 5.6 * math.cos(q), 10 + 5.6 * math.sin(q), top + 1.62), (9.5 + 5.2 * math.cos(q), 10 + 5.2 * math.sin(q), top + 1.62)] for p, q in zip(a, a[1:])], "#f0efe8", "paint")
    for r in ((8.1, 8.6, 7.6, 12.4), (10.4, 10.9, 7.6, 12.4), (8.6, 10.4, 9.75, 10.25)):
        k.block(*r, top + 1.6, top + 1.63, "#f0efe8", "paint", "z")
    # the hall
    k.around(-8, 12, -7, 2.0, lambda length, side: (k.glazed(length, 0.05, 6.6, 1.9, "#c9cccb", rooms=3, mid=(3.0,)), k.block(-0.3, length + 0.3, -0.3, 0.2, 6.6, 7.4, WH, "paint")), "frl")
    k.block(-8, 12, -7, 2.0, 6.6, 6.9, "#a9aaa6", "stone", "z")
    k.text("GENERAL HOSPITAL", 2.0, -7.31, 7.0, 0.62, "#2f5a7a", "lamp", 0.08)
    k.on(-8, -7, 0, lambda: k.slide_door(8.4, 11.6, 2.8, 0.02))
    k.block(-3.5, 7.5, -13.5, -7.0, 4.3, 4.65, WH, "paint")
    for x in (-2.8, 6.8):
        for y in (-12.8, -9.0):
            k.lathe([(0.05, 0.2), (4.3, 0.14)], (x, y, 0), WH, "paint", "Z", 14)
    for x in (-1, 2, 5):
        k.block(x - 0.6, x + 0.6, -10.6, -10.3, 4.27, 4.31, "#fff6e4", "lamp", "Z")
    # emergencies
    k.around(-27, -10.0, -12, 1.9, lambda length, side: (k.wall(length, 0, 4.6, [(2 + i * 4.8, 5.4 + i * 4.8, 0.05, 3.4) for i in range(3)] if side == "f" else [(1.5 + i * 3.2, 3.5 + i * 3.2, 1.2, 2.9) for i in range(int(length / 3.2) - 0)][: max(1, int((length - 1) / 3.2))], "#dcdcd6", "stone", 0.2), [k.garage(2 + i * 4.8, 5.4 + i * 4.8, 0.05, 3.4, "#c9cccb", y=0.2, boards=8) for i in range(3)] if side == "f" else [k.window(1.5 + i * 3.2, 3.5 + i * 3.2, 1.2, 2.9, y=0.2, cols=2) for i in range(max(1, int((length - 1) / 3.2)))], k.block(-0.05, length + 0.05, -0.06, 0, 3.7, 4.4, "#d5342b", "paint")), "frl")
    k.roof(-27, -10, -12, 1.9, 4.6, 0.4, 0.25, "#dcdcd6", "#8d8f8b", "stone", 2)
    k.text("EMERGENCY", -18.5, -12.07, 4.05, 0.46, "#fff4ec", "lamp", 0.05)
    _cross(k, -25.6, -12.07, 4.05, 0.28, "#fff4ec")
    for i, x in enumerate((-23.3, -18.6)):  # ambulances

        def van():
            k.box((-0.6, 0, 1.45), (3.7, 2.0, 2.1), "#eceae2", "paint", 0.12)
            k.box((1.75, 0, 1.05), (1.4, 1.9, 1.3), "#eceae2", "paint", 0.25)
            k.box((1.55, 0, 1.75), (0.9, 1.7, 0.75), "#15191c", "glass", 0.2)
            for s in (-1, 1):
                k.box((-0.6, s * 1.0, 1.25), (3.72, 0.03, 0.3), "#d5342b", "paint", 0.004)
                k.box((-0.6, s * 1.0, 0.95), (3.72, 0.03, 0.14), "#e3c33f", "paint", 0.004)
                for a in (-1.6, 1.5):
                    k.lathe([(-0.1, 0.0), (-0.1, 0.36), (0.1, 0.36), (0.1, 0)], (a, s * 0.92, 0.38), "#17181a", "rubber", "Y", 16)
                    k.lathe([(-0.11, 0.0), (-0.11, 0.2), (0.11, 0.2), (0.11, 0)], (a, s * 0.92, 0.38), "#b4b8bb", "steel", "Y", 12)
                k.box((1.0, s * 0.55, 2.55), (0.3, 0.5, 0.14), "#4f8ff0", "lamp", 0.04)
                k.box((2.42, s * 0.65, 0.95), (0.08, 0.3, 0.18), "#fff1d6", "lamp", 0.03)

        k.on(x, -15.6, -90, van, 0.055)
    k.bays(12.6, -16.4, 6, 90, cars=0.8, seed=1)
    k.bays(12.6, -5.2, 6, -90, cars=0.6, seed=7)
    for x, y in ((-8.5, -16), (9.8, -16), (24.5, 5), (24.5, 12), (24.5, 19), (-24.5, 7), (-24.5, 14)):
        k.tree(x, y, 0.05, 7.5, 2.3, leaves=520)
    k.lawn(21.5, 27.6, 1, 22.5), k.lawn(-27.6, -22.2, 3.0, 22.5)

    def face():
        k.block(0.06, 2.34, -0.02, 0, 0.06, 3.9, "#2f5a7a", "paint", "Y")
        _cross(k, 1.2, -0.03, 2.9, 0.62, "#fff4ec")
        k.text("HOSPITAL", 1.2, -0.03, 1.6, 0.3, "#fff4ec", "lamp", 0.03)
        k.text("EMERGENCY", 1.2, -0.03, 0.9, 0.26, "#ff9a8a", "lamp", 0.03)

    k.mast_sign(8.6, -21.4, 0.4, 2.4, 4.0, face, "#c9c7c0", 2, 0.1)
    return k.end("civic_hospital")


def civic_fire():
    """A fire station: three tall red doors with panes, one open on an engine, brick and white stone, the hose and drill tower, a mast."""
    k = Quarter(419)
    W, D = 27.0, 24.0
    k.yard(-W / 2, W / 2, -9.0, D - 9.0)
    BR, TR, RED = "#9c4a38", "#ddd3bf", "#b8261d"
    X0, X1, D1, Z = -12.5, 7.0, 13.5, 5.6

    def f(length, side):
        if side == "f":
            holes = [(0.9 + i * 6.2, 5.9 + i * 6.2, 0.05, 4.4) for i in range(3)]
            k.wall(length, 0, Z, holes, BR, "brick", 0.35)
            for i, h in enumerate(holes):
                k.block(h[0] - 0.3, h[0], -0.08, 0.3, 0, 4.4, TR, "stone")
                k.block(h[1], h[1] + 0.3, -0.08, 0.3, 0, 4.4, TR, "stone")
                k.block(h[0] - 0.3, h[1] + 0.3, -0.08, 0.3, 4.4, 4.85, TR, "stone")
                k.text(str(i + 1), (h[0] + h[1]) / 2, -0.09, 4.62, 0.32, "#4a4030", "paint", 0.02)
                if i == 1:
                    k.block(h[0], h[1], 0.35, 5.5, 3.9, 4.4, "#c9c5bb", "paint")  # rolled up
                    k.quads([[(h[0], 0.35, 0.05), (h[0], 8, 0.05), (h[0], 8, 4), (h[0], 0.35, 4)], [(h[1], 8, 0.05), (h[1], 0.35, 0.05), (h[1], 0.35, 4), (h[1], 8, 4)], [(h[0], 8, 0.05), (h[1], 8, 0.05), (h[1], 8, 4), (h[0], 8, 4)]], "#d9d4c6", "paint")
                    continue
                for u in range(4):
                    a, b = h[0] + (h[1] - h[0]) * u / 4, h[0] + (h[1] - h[0]) * (u + 1) / 4
                    k.block(a + 0.02, b - 0.02, 0.28, 0.35, 0.05, 4.4, RED, "paint", "Y")
                    for z0, z1 in ((1.7, 2.7), (2.95, 3.95)):
                        k.pane_flat([(a + 0.18, 0.27, z0), (b - 0.18, 0.27, z0), (b - 0.18, 0.27, z1), (a + 0.18, 0.27, z1)], "#1c2226", 1, 0.02, 0.98, 0.02, 1)
                    k.block(a + 0.16, b - 0.16, 0.24, 0.28, 0.3, 1.4, RED, "paint", "Y")
            k.rows(length, Z, 1, 3.6, 6, 1.5, 1.9, BR, "brick", 0.8, 0.22, lambda q, i, j: k.sash(q, y=0.22, cols=2, frame="#ece8dc", lintel=TR, sill=TR, floor=Z, high=3.6))
        else:
            k.rows(length, 0, 1, Z, max(2, int(length / 4)), 1.3, 1.7, BR, "brick", 1.6, 0.22)
            k.rows(length, Z, 1, 3.6, max(2, int(length / 4)), 1.3, 1.9, BR, "brick", 0.8, 0.22)
        k.band(length, Z - 0.1, 0.3, 0.1, TR)
        k.cornice(length, Z + 3.5, 0.5, 0.6, TR, "stone", 0)

    k.around(X0, X1, 0, D1, f)
    k.flat_roof(X0, X1, 0, D1, Z + 3.7, 0.9, BR, "brick", coping=TR, units=2)
    k.block(-8.0, 2.5, -0.1, 0.35, Z + 4.4, Z + 6.2, BR, "brick", "z")
    k.block(-8.2, 2.7, -0.2, 0.45, Z + 6.2, Z + 6.45, TR, "stone")
    k.text("FIRE STATION", -2.75, -0.11, Z + 5.3, 0.95, TR, "stone", 0.08)
    # drill tower
    T = 17.5

    def tower(length, side):
        k.rows(length, 0, 4, 4.2, 1, 1.5, 2.2, BR, "brick", 1.1, 0.25, lambda q, i, j: k.window(*q, y=0.25, cols=2, rows=2, frame="#ece8dc"))
        for x in (0.25, length - 0.25):
            k.block(x - 0.3, x + 0.3, -0.12, 0, 0, T - 0.7, BR, "brick", "z")
        k.wall(length, 16.8, T, [], BR, "brick", 0.2)
        k.cornice(length, T - 0.6, 0.55, 0.7, TR, "stone", 0.6)

    k.around(7.6, 12.6, 1.0, 6.0, tower)
    for s in range(4):  # a pyramid of slates
        c = [(7.2, 0.6), (13.0, 0.6), (13.0, 6.4), (7.2, 6.4)]
        a, b = c[s], c[(s + 1) % 4]
        k.quads([[(*a, T + 0.1), (*b, T + 0.1), (10.1, 3.5, T + 3.2), (10.1, 3.5, T + 3.2)]], "#5b6268", "tile")
    k.around(7.0, 12.6, 6.0, D1, lambda length, side: k.rows(length, 0, 1, 3.6, max(1, int(length / 3)), 1.2, 1.4, BR, "brick", 1.1, 0.2), "rb")
    k.block(6.9, 12.7, 6.0, D1 + 0.1, 3.6, 3.95, TR, "stone")

    def engine():
        k.box((-0.8, 0, 1.75), (5.4, 2.35, 2.3), RED, "paint", 0.08)
        k.box((2.8, 0, 1.55), (1.9, 2.35, 2.3), RED, "paint", 0.16)
        k.box((2.95, 0, 2.05), (1.66, 2.38, 0.85), "#15191c", "glass", 0.08)
        k.box((0.4, 0, 0.62), (7.2, 2.4, 0.3), "#e8e4d6", "paint", 0.03)
        for s in (-1, 1):
            for i in range(4):
                k.box((-2.9 + i * 1.3, s * 1.18, 1.8), (1.14, 0.04, 1.5), "#b9bdbf", "steel", 0.01)
            k.box((-0.8, s * 1.19, 0.92), (5.4, 0.03, 0.16), "#e3c33f", "paint", 0.004)
            for a in (-2.4, 2.4):
                k.lathe([(-0.15, 0), (-0.15, 0.5), (0.15, 0.5), (0.15, 0)], (a, s * 1.05, 0.52), "#17181a", "rubber", "Y", 18)
                k.lathe([(-0.16, 0), (-0.16, 0.28), (0.16, 0.28), (0.16, 0)], (a, s * 1.05, 0.52), "#c9cccb", "steel", "Y", 14)
            k.box((2.9, s * 0.7, 2.82), (0.4, 0.7, 0.18), "#4f8ff0", "lamp", 0.05)
            k.box((3.76, s * 0.85, 0.95), (0.06, 0.36, 0.24), "#fff1d6", "lamp", 0.03)
            k.bar((-3.4, s * 0.35, 3.15), (2.2, s * 0.35, 3.25), 0.05, "#c9cccb", "steel", 6)
        for i in range(15):
            k.bar((-3.2 + i * 0.37, -0.35, 3.16), (-3.2 + i * 0.37, 0.35, 3.16), 0.025, "#c9cccb", "steel", 5)

    k.on(-2.9, -1.4, -90, engine, 0.055)
    for x in (-9.1, -2.9, 3.3):  # yellow hatching before the doors
        for i in range(6):
            k.quads([[(x - 2.4 + i * 0.8, -8.4, 0.06), (x - 2.1 + i * 0.8, -8.4, 0.06), (x - 1.6 + i * 0.8, -7.0, 0.06), (x - 1.9 + i * 0.8, -7.0, 0.06)]], "#e3c33f", "paint")
    k.flag(11.0, -5.5, 9.0, (RED, "#f1efe6", RED))
    k.on(9.3, -3.4, 90, lambda: k.car("#b8261d"), 0.055)
    return k.end("civic_fire")


def civic_police():
    """A police station: pale stone and dark glass, three floors with deep piers, a raised porch with blue lamps, patrol cars, aerials."""
    k = Quarter(421)
    W, D, S = 24.0, 15.0, 3.7
    k.yard(-W / 2 - 1, W / 2 + 1, -9.5, D + 0.8)
    ST, DK, BL = "#cbc6ba", "#2b3238", "#23467a"

    def f(length, side):
        n = round(length / 3.4)
        k.wall(length, 0, S, [(length / 2 - 2.0, length / 2 + 2.0, 0.9, 3.4)] if side == "f" else [], "#8f8b82", "stone", 0.35)
        if side == "f":
            for i in range(n):
                a = length * i / n + 0.8
                if abs(a + 0.9 - length / 2) > 3.2:
                    k.block(a, a + 1.8, -0.02, 0.0, 1.5, 2.9, DK, "glass", "Y")
                    for u in range(6):
                        k.bar((a + 0.15 + u * 0.3, -0.08, 1.45), (a + 0.15 + u * 0.3, -0.08, 2.95), 0.018, "#4a4d50", "steel", 5)
            k.window(length / 2 - 2.0, length / 2 + 2.0, 0.9, 3.4, y=0.35, cols=4, floor=0.9, high=2.6)
        k.piers(length, [S, 2 * S, 3 * S], length / n, 0.7, 0.4, ST, "#6f747a", lights=2, head=0.66)
        k.cornice(length, 3 * S, 0.4, 0.55, ST, "stone", 0)
        k.band(length, S - 0.12, 0.3, 0.12, ST)

    k.around(-W / 2, W / 2, 0, D, f)
    k.flat_roof(-W / 2, W / 2, 0, D, 3 * S + 0.1, 0.9, ST, "stone", units=3)
    k.block(-3.4, 3.4, -2.6, 0, 0.0, 0.9, "#a29d92", "stone", "z")
    for i in range(6):
        k.block(-3.4, 3.4, -2.6 - 0.34 * (6 - i), -2.6, 0, 0.15 * i + 0.13, "#a29d92", "stone", "z")
    k.block(-3.7, 3.7, -2.8, 0.1, 4.0, 4.5, ST, "stone")
    for x in (-3.1, 3.1):
        k.block(x - 0.25, x + 0.25, -2.5, -2.0, 0.9, 4.0, ST, "stone", "zZ")
        k.lathe([(0.9, 0.09), (2.4, 0.07), (2.5, 0.16), (2.55, 0.0)], (x * 1.25, -2.9, 0), "#26282a", "paint", "Z", 12)
        k.dome((x * 1.25, -2.9, 2.75), (0.22, 0.22, 0.24), "#4f8ff0", "lamp", 14, 8)
    k.block(-3.71, 3.71, -2.84, -2.8, 4.06, 4.44, BL, "paint")
    k.text("POLICE", 0, -2.85, 4.25, 0.3, "#f0efe8", "lamp", 0.04)
    k.disc(0, -0.1, 3 * S - 1.7, 1.25, BL, "paint", 0.12)
    a = np.arange(16) * TAU / 16 + math.pi / 2
    r = [1.0 if i % 2 == 0 else 0.62 for i in range(16)]
    k.quads([[(0, -0.24, 3 * S - 1.7), (r[i] * math.cos(a[i]), -0.24, 3 * S - 1.7 + r[i] * math.sin(a[i])), (r[(i + 1) % 16] * math.cos(a[(i + 1) % 16]), -0.24, 3 * S - 1.7 + r[(i + 1) % 16] * math.sin(a[(i + 1) % 16])), (0, -0.24, 3 * S - 1.7)] for i in range(16)], "#e0c06a", "steel")

    def patrol():
        k.car("#eceae2")
        for s in (-1, 1):
            k.box((-0.35, s * 0.9, 0.6), (2.5, 0.025, 0.34), BL, "paint", 0.004)
        k.box((-0.45, 0, 1.52), (0.3, 1.0, 0.13), "#4f8ff0", "lamp", 0.04)
        k.box((-0.45, 0.32, 1.53), (0.31, 0.36, 0.13), "#ff5a4a", "lamp", 0.04)

    for i, x in enumerate((-10.6, -8.0, 6.2, 8.8)):
        k.on(x, -6.2, 90 if i % 3 else -90, patrol, 0.055)
    k.bays(-11.85, -6.2, 3, cars=0), k.bays(4.95, -6.2, 3, cars=0)
    for x in (-8, -5):
        k.mast(x, 11, 3 * S + 0.1, 7.5, 0.18, "#b9bec2", x == -8)
    k.flag(4.6, -4.4, 8.5, ("#23467a", "#f1efe6", "#b8261d"))
    k.tree(12.0, -8.3, 0.05, 5.5, 1.6, leaves=420)
    return k.end("civic_police")


def _column(k, x, y, z0, z1, r, color, flutes=20) -> None:
    """A fluted Ionic column: base, shaft with its swelling, capital with two scrolls."""
    H = z1 - z0
    k.block(x - r * 1.35, x + r * 1.35, y - r * 1.35, y + r * 1.35, z0, z0 + 0.22, color, "stone", "z")
    k.lathe([(0.22, r * 1.3), (0.32, r * 1.34), (0.4, r * 1.12), (0.48, r * 1.2), (0.55, r)], (x, y, z0), color, "stone", "Z", 24)
    n = flutes * 2
    zs = np.linspace(0.55, H - 0.75, 6)
    ring = []
    for z in zs:
        t = (z - 0.55) / (H - 1.3)
        q = r * (1 - 0.15 * t ** 1.6)
        ring.append([(x + (q if i % 2 else q * 0.92) * math.cos(TAU * i / n), y + (q if i % 2 else q * 0.92) * math.sin(TAU * i / n), z0 + z) for i in range(n)])
    for a, b in zip(ring, ring[1:]):
        k.quads([[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]] for i in range(n)], color, "stone")
    k.lathe([(H - 0.75, r * 0.86), (H - 0.68, r * 0.95), (H - 0.5, r * 1.15), (H - 0.4, r * 1.15)], (x, y, z0), color, "stone", "Z", 20)
    for s in (-1, 1):
        k.lathe([(-r * 1.15, 0.0), (-r * 1.15, r * 0.42), (r * 1.15, r * 0.42), (r * 1.15, 0.0)], (x + s * r * 1.05, y, z1 - 0.48), color, "stone", "Y", 14)
    k.block(x - r * 1.4, x + r * 1.4, y - r * 1.3, y + r * 1.3, z1 - 0.2, z1, color, "stone")


def civic_museum():
    """A museum of the 1820s: eight fluted columns under a pediment with its reliefs, broad steps, blind side wings with niches, a glass
    dome over the rotunda, banners between the columns."""
    k = Quarter(431)
    ST = "#d3c9b3"
    W, D, B, H = 46.0, 30.0, 2.4, 13.5
    k.paving(-W / 2, W / 2, -10.5, D, 0.03, "#b3aa98", 1.6)
    for a in ((-W / 2 + 1, W / 2 - 1, 0, D - 1),):
        k.block(*a, 0, B, ST, "ashlar", "zZ")
        k.block(a[0] - 0.15, a[1] + 0.15, a[2] - 0.15, a[3] + 0.15, B - 0.3, B, ST, "stone")
    x0, x1, y0, y1 = -W / 2 + 1, W / 2 - 1, 0.0, D - 1.0

    def f(length, side):
        n = max(3, round(length / 4.4))
        c = length / n
        holes = []
        for i in range(n):
            m = (i + 0.5) * c
            if side == "f" and abs(m - length / 2) < 10.5:
                continue
            holes.append((m - 0.85, m + 0.85, B + 2.0, B + 6.4))
        k.wall(length, B, H - 0.4, holes, ST, "ashlar", 0.4)
        for h in holes:
            k.window(*h, y=0.4, cols=2, rows=4, frame="#6d6456", floor=B, high=7)
            k.block(h[0] - 0.35, h[0], -0.12, 0, h[2], h[3], ST, "stone"), k.block(h[1], h[1] + 0.35, -0.12, 0, h[2], h[3], ST, "stone")
            k.block(h[0] - 0.55, h[1] + 0.55, -0.3, 0, h[3] + 0.3, h[3] + 0.55, ST, "stone")
            k.block(h[0] - 0.4, h[1] + 0.4, -0.14, 0, h[3], h[3] + 0.3, ST, "stone")
            q = [(h[0] - 0.55, -0.3, h[3] + 0.55), (h[1] + 0.55, -0.3, h[3] + 0.55), ((h[0] + h[1]) / 2, -0.3, h[3] + 1.2), ((h[0] + h[1]) / 2, -0.3, h[3] + 1.2)]
            k.quads([q], ST, "stone")
            for u, v in ((q[0], q[2]), (q[2], q[1])):
                k.quads([[u, v, (v[0], 0, v[2]), (u[0], 0, u[2])][::-1]], ST, "stone")
            k.block(h[0] - 0.5, h[1] + 0.5, -0.22, 0, h[2] - 0.35, h[2], ST, "stone")
        k.band(length, H - 2.1, 0.35, 0.18, ST)
        k.cornice(length, H - 0.9, 0.85, 1.0, ST, "stone", 0.8, dentils=True)

    k.around(x0, x1, y0, y1, f)
    k.flat_roof(x0, x1, y0, y1, H + 0.1, 1.0, ST, "stone", coping=ST, top="#8d8a80", units=0)
    # the portico
    P, Y = 11.2, -5.0
    k.block(-P, P, Y, 0, 0, B, ST, "ashlar", "zZ")
    k.block(-P - 0.1, P + 0.1, Y - 0.1, 0, B - 0.02, B + 0.02, "#b3aa98", "stone")
    n = 14
    for i in range(n):
        k.block(-P + 1.2, P - 1.2, Y - 0.36 * (n - i), Y, 0, B * (i + 1) / n - 0.01, "#c6bca6", "stone", "z")
    for s in (-1, 1):
        k.block(s * (P - 0.6) - 0.6, s * (P - 0.6) + 0.6, Y - 5.0, Y, 0, B * 0.62, ST, "ashlar", "z")
        k.lathe([(0, 0.55), (0.2, 0.55), (0.3, 0.32), (0.9, 0.25), (1.0, 0.45), (1.5, 0.72), (1.65, 0.75), (1.68, 0.6), (1.5, 0.0)], (s * (P - 0.6), Y - 4.2, B * 0.62), ST, "stone", "Z", 20)
        k.clump((s * (P - 0.6), Y - 4.2, B * 0.62 + 1.9), (0.6, 0.6, 0.45), 90, 0.22, ("#4d6b2f", "#3f5c2a", "#5f7c38"), "small", -0.6)
    top = H - 0.6
    for i in range(8):
        _column(k, -P + 1.0 + i * (2 * P - 2.0) / 7, Y + 1.0, B, top, 0.62, ST)
    for i, x in enumerate((-6.6, 0.0, 6.6)):  # bronze doors behind the columns
        h = 6.6 if i == 1 else 5.2
        k.block(x - 1.6, x + 1.6, -0.35, 0.05, B, B + h + 0.5, ST, "stone", "z")
        k.block(x - 1.25, x + 1.25, -0.42, -0.34, B, B + h, "#4a3a2a", "cast", "z")
        for u in (-0.62, 0.62):
            for j in range(4):
                k.box((x + u, -0.44, B + 0.6 + j * (h - 0.6) / 4 + 0.35), (0.95, 0.05, (h - 0.6) / 4 - 0.25), "#5d4a34", "cast", 0.02)
    k.block(-P - 0.2, P + 0.2, Y - 0.1, 0.1, top, top + 0.75, ST, "stone")
    k.block(-P - 0.3, P + 0.3, Y - 0.2, 0.1, top + 0.75, top + 1.55, ST, "stone")
    k.text("MUSEUM OF ALL THINGS", 0, Y - 0.21, top + 1.14, 0.55, "#6d6248", "stone", 0.05)
    k.on(-P - 0.3, Y - 0.2, 0, lambda: k.cornice(2 * P + 0.6, top + 1.5, 0.7, 0.75, ST, "stone", 0.7, dentils=True))
    e, pk = top + 2.2, top + 6.0
    g = [(-P - 0.2, Y + 0.05, e), (P + 0.2, Y + 0.05, e), (0, Y + 0.05, pk - 0.2), (0, Y + 0.05, pk - 0.2)]
    k.quads([g], ST, "stone")
    for s in (-1, 1):
        a, b = (s * (P + 1.0), e - 0.05), (0, pk + 0.15)
        q = [(a[0], Y - 0.8, a[1]), (b[0], Y - 0.8, b[1]), (b[0], 6.0, b[1]), (a[0], 6.0, a[1])]
        k.quads([q if s < 0 else q[::-1]], "#7d8a86", "steel")
        q = [(a[0], Y - 0.8, a[1] - 0.45), (b[0], Y - 0.8, b[1] - 0.45), (b[0], Y - 0.8, b[1]), (a[0], Y - 0.8, a[1])]
        k.quads([q if s < 0 else q[::-1]], ST, "stone")
        q = [(a[0], Y - 0.8, a[1] - 0.45), (a[0], Y + 0.1, a[1] - 0.45), (b[0], Y + 0.1, b[1] - 0.45), (b[0], Y - 0.8, b[1] - 0.45)]
        k.quads([q if s < 0 else q[::-1]], ST, "stone")
        k.lathe([(0, 0.5), (0.25, 0.5), (0.3, 0.25), (0.7, 0.45), (1.3, 0.3), (1.6, 0.0)], (s * (P + 0.4), Y - 0.2, e), ST, "stone", "Z", 12)
        k.quads([[(s * (P + 1.0), 0, e - 0.5), (s * (P + 1.0), 6, e - 0.5), (s * (P + 1.0), 6, e), (s * (P + 1.0), 0, e)][:: s]], ST, "stone")
    rng = np.random.default_rng(3)
    for i in range(13):  # reliefs: figures that stand, sit and lie towards the corners
        x = -8.4 + i * 1.4
        h = max(0.55, (1 - abs(x) / (P + 0.4)) * 3.2)
        k.dome((x, Y + 0.05, e + h * 0.42), (0.38, 0.22, h * 0.42), ST, "stone", 10, 8, (0, -1, 0.2))
        k.dome((x + rng.uniform(-0.12, 0.12), Y - 0.02, e + h * 0.88), (0.2, 0.2, 0.23), ST, "stone", 10, 7, (0, -1, 0.2))
        k.tube([(x - 0.25, Y, e + h * 0.62), (x + 0.45, Y - 0.12, e + h * (0.45 + 0.3 * rng.random()))], 0.1, ST, "stone", 7)
    for i, c in ((1, "#8a2a24"), (5, "#23467a")):  # banners
        x = -P + 1.0 + (i + 0.5) * (2 * P - 2.0) / 7
        k.block(x - 0.95, x + 0.95, Y + 1.0, Y + 1.04, B + 2.6, top - 1.2, c, "cloth")
        k.text("GOLD" if i == 1 else "STARS", x, Y + 0.99, B + 4.2, 0.4, "#ecd9a0", "paint", 0.02)
    # rotunda and dome
    k.lathe([(H, 8.6), (H + 2.8, 8.6), (H + 2.9, 9.0), (H + 3.3, 9.0), (H + 3.3, 8.2)], (0, 15, 0), ST, "stone", "Z", 48)
    a = np.linspace(0, TAU, 33)
    lat = np.linspace(0, math.pi / 2 * 0.93, 8)
    P2 = lambda u, v: (8.1 * math.cos(v) * math.cos(u), 15 + 8.1 * math.cos(v) * math.sin(u), H + 3.3 + 5.4 * math.sin(v))
    k.quads([[P2(p, u), P2(q, u), P2(q, w), P2(p, w)] for p, q in zip(a, a[1:]) for u, w in zip(lat, lat[1:])], "#6f8a96", "glass")
    for p in a[:-1:2]:
        k.tube([P2(p, v) for v in lat], 0.07, "#8d9a94", "steel", 5)
    for v in lat[1:-1:2]:
        k.tube([P2(p, v) for p in a], 0.05, "#8d9a94", "steel", 5)
    k.lathe([(H + 8.5, 1.0), (H + 9.6, 1.0), (H + 9.7, 1.25), (H + 10.5, 0.3), (H + 11.4, 0.0)], (0, 15, 0), "#7d8a86", "steel", "Z", 16)
    return k.end("civic_museum")


def civic_station():
    """A terminus: a stone front with three great arched windows and a clock, wings with mansard roofs, behind it the glazed vault over
    three platforms; TAXI rank before the doors."""
    k = Quarter(433)
    ST, IR = "#d8cbae", "#3d5a52"
    W, D, H = 40.0, 58.0, 14.0
    k.paving(-W / 2, W / 2, -9.0, 0, 0.03, "#a9a294", 1.4)
    M = 12.0  # half width of the middle block

    def front(length, side):
        holes = [(1.2 + i * 7.6, 7.2 + i * 7.6, 3.9, 11.0) for i in range(3)]
        doors = [(2.2 + i * 7.6, 6.2 + i * 7.6, 0.05, 3.1) for i in range(3)]
        k.wall(length, 0, 3.6, doors, ST, "ashlar", 0.5)
        k.wall(length, 3.6, H, holes, ST, "stone", 0.6)
        for d in doors:
            k.door(d[0], (d[0] + d[1]) / 2, 0.05, 2.6, "#5a4030", y=0.45, glazed=0.75), k.door((d[0] + d[1]) / 2, d[1], 0.05, 2.6, "#5a4030", y=0.45, glazed=0.75)
            k.window(d[0], d[1], 2.6, 3.1, y=0.45, cols=4)
        for h in holes:
            c, r = (h[0] + h[1]) / 2, 3.0
            k.arch(h[0], h[1], 8.0, ST, "stone", "#e6dcc4", 0.6, n=18, wide=0.5, out=0.12)
            m = 8
            for u in range(m):
                p, q = h[0] + 6 * u / m, h[0] + 6 * (u + 1) / m
                t = [8.0 + math.sqrt(max(0.0, r * r - (v - c) ** 2)) for v in (p, q)]
                k.pane_flat([(p, 0.5, 3.9), (q, 0.5, 3.9), (q, 0.5, t[1]), (p, 0.5, t[0])], "#33474a", 1, 0.02, 0.98, 0.02, 1)
                if u:
                    k.block(p - 0.05, p + 0.05, 0.36, 0.52, 3.9, t[0], IR, "paint", "z")
            for z in (3.95, 5.9, 8.0):
                k.block(h[0], h[1], 0.34, 0.52, z - 0.07, z + 0.07, IR, "paint")
        for x in (0.5, 7.4 + 0.1, 15.1, 23.5):
            k.block(x - 0.45, x + 0.45, -0.35, 0, 3.6, H - 1.0, ST, "stone", "Yz")
            k.block(x - 0.6, x + 0.6, -0.5, 0, H - 1.9, H - 1.2, "#e6dcc4", "stone")
        k.band(length, 3.4, 0.45, 0.3, "#e6dcc4")
        k.cornice(length, H - 1.0, 0.9, 1.1, "#e6dcc4", "stone", 0.8, dentils=True)

    k.on(-M, 0, 0, lambda: front(2 * M, "f"))
    k.block(-M, M, 0.6, 9.0, H - 0.2, H + 0.1, "#8d8a80", "stone", "z")
    for s in (-1, 1):  # its sides above the wings
        x = s * M
        q = [(x, 0, 0), (x, 9, 0), (x, 9, H), (x, 0, H)]
        k.quads([q if s > 0 else q[::-1]], ST, "stone")
        for y in (0, 9):
            k.lathe([(H, 0.7), (H + 0.4, 0.7), (H + 0.5, 0.35), (H + 1.3, 0.6), (H + 2.0, 0.25), (H + 2.6, 0.0)], (s * (M - 0.7), 0.6, 0), "#e6dcc4", "stone", "Z", 14) if y == 0 else None
    k.block(-4.2, 4.2, 0.1, 1.6, H + 0.1, H + 4.4, ST, "stone", "z")  # the clock's gable
    k.block(-4.6, 4.6, -0.2, 1.9, H + 4.4, H + 4.9, "#e6dcc4", "stone")
    a = np.linspace(0, math.pi, 13)
    for p, q in zip(a, a[1:]):
        k.quads([[(4.2 * math.cos(q), 0.1, H + 4.9), (4.2 * math.cos(p), 0.1, H + 4.9), (4.2 * math.cos(p), 0.1, H + 4.9 + 1.7 * math.sin(p)), (4.2 * math.cos(q), 0.1, H + 4.9 + 1.7 * math.sin(q))], [(4.2 * math.cos(p), 0.1, H + 4.9 + 1.7 * math.sin(p)), (4.2 * math.cos(p), 1.6, H + 4.9 + 1.7 * math.sin(p)), (4.2 * math.cos(q), 1.6, H + 4.9 + 1.7 * math.sin(q)), (4.2 * math.cos(q), 0.1, H + 4.9 + 1.7 * math.sin(q))]], ST, "stone")
    _clock(k, 0, 0.08, H + 2.4, 1.55, "#e6dcc4")
    k.block(-5.6, 5.6, -0.42, 0, H - 2.05, H - 1.02, "#e6dcc4", "stone")
    k.text("CENTRAL STATION", 0, -0.43, H - 1.53, 0.66, "#5a4a30", "stone", 0.08)
    for s in (-1, 1):  # wings
        x0, x1 = (-W / 2, -M) if s < 0 else (M, W / 2)

        def wing(length, side):
            n = max(2, round(length / 2.7))
            k.rows(length, 0, 1, 4.2, n, 1.4, 2.6, ST, "ashlar", 0.8, 0.3, lambda q, i, j: k.window(*q, y=0.3, cols=2, rows=2, frame="#5a4030", floor=0, high=4))
            k.rows(length, 4.2, 1, 4.0, n, 1.2, 2.3, ST, "stone", 0.8, 0.3, lambda q, i, j: k.sash(q, y=0.3, cols=2, lintel="#e6dcc4", sill="#e6dcc4", hood=True, floor=4.3, high=3.8))
            k.band(length, 4.0, 0.35, 0.16, "#e6dcc4"), k.cornice(length, 8.1, 0.5, 0.7, "#e6dcc4", "stone", 0.6)

        k.around(x0, x1, 0.8, D - 1, wing, "fbl" if s < 0 else "frb")
        k.mansard(x0, x1, 0.8, 9.0, 8.8, 2.8, 1.4, "#5d666c", "steel", 2, 1, "#e6dcc4")
        k.block(x0, x1, 9.0, D - 1, 8.5, 8.8, "#8d8a80", "stone", "z")
        k.block(x0 if s < 0 else x1 - 0.3, x0 + 0.3 if s < 0 else x1, 9.0, D - 1, 8.8, 9.3, ST, "stone", "z")
    # the vault
    R, y0, y1, base = M - 0.2, 9.0, D, 5.2
    t = np.linspace(0, math.pi, 25)
    ys = np.linspace(y0, y1, 13)
    P = lambda v, y, o=0.0: ((R + o) * math.cos(v), y, base + (R * 0.86 + o) * math.sin(v))
    for i, (p, q) in enumerate(zip(t, t[1:])):
        solid = i < 5 or i > 18
        for a0, a1 in zip(ys, ys[1:]):
            k.quads([[P(p, a0), P(p, a1), P(q, a1), P(q, a0)]], "#8d979a" if solid else "#7f9aa3", "steel" if solid else "glass")
            k.quads([[P(p, a1, -0.08), P(p, a0, -0.08), P(q, a0, -0.08), P(q, a1, -0.08)]], "#c9cabf" if solid else "#7f9aa3", "paint" if solid else "glass")
    for y in ys:
        k.tube([P(v, y, 0.05) for v in t], 0.14, IR, "paint", 6)
        for s in (-1, 1):
            k.lathe([(0.9, 0.22), (1.2, 0.16), (base, 0.14), (base + 0.3, 0.26)], (s * (R - 0.4), y, 0), IR, "paint", "Z", 10)
    for v in t[5:20]:
        k.tube([P(v, y0, 0.03), P(v, y1, 0.03)], 0.05, IR, "paint", 5)
    for u in range(-9, 10):  # the glazed end above the tracks
        x = u * R / 10
        h = base + R * 0.86 * math.sqrt(max(0, 1 - (x / R) ** 2))
        x2 = (u + 1) * R / 10
        h2 = base + R * 0.86 * math.sqrt(max(0, 1 - (x2 / R) ** 2))
        k.bar((x, y1, base + 2.2), (x, y1, max(h, base + 2.2)), 0.06, IR, "paint", 5)
        if u < 9:
            k.pane_flat([(x2, y1, base + 2.2), (x, y1, base + 2.2), (x, y1, max(h, base + 2.2)), (x2, y1, max(h2, base + 2.2))], "#7f9aa3", 1, 0, 1, 0.02, 1)
    k.block(-R, R, y1 - 0.1, y1 + 0.1, base + 2.0, base + 2.4, IR, "paint")
    for x in (-8.6, 0.0, 8.6):  # platforms, tracks between
        k.block(x - 1.9, x + 1.9, 10, D, 0, 0.95, "#a9a49a", "stone", "z")
        for e in (-1.85, 1.75):
            k.block(x + e, x + e + 0.12, 10, D, 0.95, 0.965, "#e3c33f", "paint", "z")
    k.block(-R, R, 9, D, -0.02, 0.03, "#5d564d", "rubble", "z")
    for c in (-5.3, -3.4, 3.4, 5.3):
        for g in (-0.72, 0.72):
            k.block(c + g - 0.04, c + g + 0.04, 11, D, 0.12, 0.28, "#7d6f63", "steel", "z")
        for i in range(60):
            k.block(c - 1.2, c + 1.2, 11.2 + i * 0.77, 11.45 + i * 0.77, 0.03, 0.14, "#6a5a48", "wood", "z")
    for i, (x, c) in enumerate(((-9.2, "#e3a92b"), (-4.2, "#e3a92b"), (6.0, "#e3a92b"))):

        def cab():
            k.car(c)
            k.box((-0.45, 0, 1.53), (0.3, 0.62, 0.17), "#fff1c8", "lamp", 0.04)

        k.on(x, -6.6, 0, cab, 0.03)
    for x in (-16.5, 16.5):
        k.tree(x, -5.0, 0.03, 7.0, 2.1, leaves=560)
    return k.end("civic_station", reach=2.4)


def civic_stadium():
    """A football ground: an oval bowl of blue and white seats round a striped pitch, a floating roof of ribs and sheets, ramps and glass
    round the outside, two screens, a ring of lights."""
    k = Quarter(439)
    A, B = 41.0, 33.0
    n = 72
    a = np.linspace(0, TAU, n + 1)
    e = lambda t, o, z: (np.sign(math.cos(t)) * abs(math.cos(t)) ** 0.82 * (A + o), np.sign(math.sin(t)) * abs(math.sin(t)) ** 0.82 * (B + o), z)
    # pitch
    px, py = 21.5, 14.0
    for i in range(12):
        x0, x1 = -px + i * 2 * px / 12, -px + (i + 1) * 2 * px / 12
        k.quads([[(x0, -py, 0.09), (x1, -py, 0.09), (x1, py, 0.09), (x0, py, 0.09)]], ("#4f8a38", "#5f9a42")[i % 2], "leaf")
    k.quads([[(-px - 3, -py - 3, 0.05), (px + 3, -py - 3, 0.05), (px + 3, py + 3, 0.05), (-px - 3, py + 3, 0.05)]], "#4a7a35", "leaf")
    L = "#f4f4ee"
    lx, ly = px - 1, py - 1
    for r in ((-lx, lx, -ly, -ly + 0.12), (-lx, lx, ly - 0.12, ly), (-lx, -lx + 0.12, -ly, ly), (lx - 0.12, lx, -ly, ly), (-0.06, 0.06, -ly, ly)):
        k.block(*r, 0.09, 0.1, L, "paint", "z")
    for s in (-1, 1):
        for w, d in ((7.4, 6.2), (3.4, 2.2)):
            x = s * lx
            k.block(min(x, x - s * d), max(x, x - s * d), -w - 0.06, -w + 0.06, 0.09, 0.1, L, "paint", "z"), k.block(min(x, x - s * d), max(x, x - s * d), w - 0.06, w + 0.06, 0.09, 0.1, L, "paint", "z")
            k.block(x - s * d - 0.06, x - s * d + 0.06, -w, w, 0.09, 0.1, L, "paint", "z")
        g = [(s * lx, -1.8, 0.1), (s * lx, -1.8, 1.75), (s * lx, 1.8, 1.75), (s * lx, 1.8, 0.1)]
        k.tube(g, 0.06, "#f4f4ee", "paint", 6)
    c = np.linspace(0, TAU, 33)
    k.quads([[(3.5 * math.cos(p), 3.5 * math.sin(p), 0.1), (3.62 * math.cos(p), 3.62 * math.sin(p), 0.1), (3.62 * math.cos(q), 3.62 * math.sin(q), 0.1), (3.5 * math.cos(q), 3.5 * math.sin(q), 0.1)] for p, q in zip(c, c[1:])], L, "paint")
    # the bowl: rows of seats in two tiers
    BL, WH = "#2a5a9c", "#e6e7e4"
    tiers = [(-13.5 + i * 0.75, 1.2 + i * 0.42) for i in range(10)] + [(-5.4 + i * 0.75, 6.6 + i * 0.58) for i in range(10)]
    for j, (o, z) in enumerate(tiers):
        for i in range(n):
            p, q = a[i], a[i + 1]
            aisle = i % 6 == 0
            col = "#b9b6ae" if aisle else (WH if (j in (4, 14)) or (i % 18 in (8, 9, 10) and j > 11) else BL)
            k.quads([[e(p, o, z), e(q, o, z), e(q, o + 0.42, z), e(p, o + 0.42, z)], [e(p, o + 0.42, z), e(q, o + 0.42, z), e(q, o + 0.5, z + 0.42), e(p, o + 0.5, z + 0.42)]], col, "stone" if aisle else "paint")
            k.quads([[e(p, o + 0.5, z), e(q, o + 0.5, z), e(q, o + 0.75, z), e(p, o + 0.75, z)]], "#9d9a92", "stone")
            up = tiers[j + 1][1] if j + 1 < len(tiers) and j != 9 else z + 0.5
            k.quads([[e(p, o + 0.75, z), e(q, o + 0.75, z), e(q, o + 0.75, up), e(p, o + 0.75, up)]], "#8d8a82", "stone")
    for i in range(n):
        p, q = a[i], a[i + 1]
        k.quads([[e(p, -13.5, 0.05), e(q, -13.5, 0.05), e(q, -13.5, 1.2), e(p, -13.5, 1.2)]], ("#e3a92b", "#c8352b", "#2f6fb0", "#e6e7e4")[(i // 3) % 4], "paint")
        k.quads([[e(p, -6.0, 5.4), e(q, -6.0, 5.4), e(q, -5.4, 6.6), e(p, -5.4, 6.6)]], "#d9dbd8", "paint")
        k.pane_flat([e(p, -6.0, 5.4), e(q, -6.0, 5.4), e(q, -6.0, 6.0), e(p, -6.0, 6.0)], "#2c3a42", 1, 0, 1, 0.01, 1)
    # outside: glass below, fins above, the roof
    top = 12.8
    for i in range(n):
        p, q = a[i], a[i + 1]
        k.pane_flat([e(p, 2.4, 0.0), e(q, 2.4, 0.0), e(q, 2.4, 4.2), e(p, 2.4, 4.2)], "#2c3a42", 1, 0.02, 0.98, 0.02, 2)
        k.quads([[e(p, 2.6, 4.2), e(q, 2.6, 4.2), e(q, 2.6, 5.0), e(p, 2.6, 5.0)], [e(p, 2.4, 4.2), e(p, 2.6, 4.2), e(q, 2.6, 4.2), e(q, 2.4, 4.2)][::-1]], WH, "paint")
        w = 0.5 + 0.5 * math.sin(i * TAU / 9)
        k.quads([[e(p, 2.6, 5.0), e(q, 2.6, 5.0), e(q, 3.4 + 0.5 * w, top), e(p, 3.4 + 0.5 * w, top)]], ("#dfe3e4", "#b9c6d2", "#8fb0cc")[i % 3], "steel")
        if i % 2 == 0:
            k.tube([e(p, 2.8, 0.0), e(p, 3.3, 6.0), e(p, 3.9, top + 0.3), e(p, 1.5, top + 2.4), e(p, -10.5, top + 1.2)], [0.22, 0.2, 0.2, 0.2, 0.09], "#eceeec", "paint", 6)
        z0, z1 = top + 2.1, top + 1.1
        k.quads([[e(p, 2.0, z0), e(q, 2.0, z0), e(q, -7.0, z1 + 0.25), e(p, -7.0, z1 + 0.25)]], "#e6e8e6", "cloth")
        k.quads([[e(q, 2.0, z0 - 0.08), e(p, 2.0, z0 - 0.08), e(p, -7.0, z1 + 0.17), e(q, -7.0, z1 + 0.17)]], "#cfd2d0", "cloth")
        k.quads([[e(p, 3.8, top), e(q, 3.8, top), e(q, 2.0, z0), e(p, 2.0, z0)]], "#e6e8e6", "cloth")
        k.quads([[e(p, -7.0, z1 + 0.25), e(q, -7.0, z1 + 0.25), e(q, -10.4, z1), e(p, -10.4, z1)], [e(q, -7.0, z1 + 0.2), e(p, -7.0, z1 + 0.2), e(p, -10.4, z1 - 0.05), e(q, -10.4, z1 - 0.05)]], "#a9c0c8", "glass")
        if i % 3 == 1:
            m = e((p + q) / 2, -10.3, z1 - 0.15)
            k.box(m, (0.7, 0.7, 0.16), "#fff6e4", "lamp", 0.02)
    for s in (-1, 1):  # screens
        k.box((s * (A - 9.6), 0, top - 0.4), (0.4, 8.0, 3.0), "#1b1d1f", "paint", 0.05)
        q = [(s * (A - 9.82), -3.8, top - 1.7), (s * (A - 9.82), 3.8, top - 1.7), (s * (A - 9.82), 3.8, top + 0.9), (s * (A - 9.82), -3.8, top + 0.9)]
        k.quads([q[::-1] if s > 0 else q], "#2f6fb0", "screen")
    k.text("ARENA", 0, -(B + 4.4), 8.4, 2.2, "#23467a", "paint", 0.2)
    k.lathe([(-0.02, 0.0), (-0.02, 1.0), (0.03, 1.0), (0.03, 0.0)], (0, 0, 0), "#77756f", "stone", "Z", 8)
    o = 5.6
    k.quads([[e(a[i], 2.4, 0.02), e(a[i], o, 0.02), e(a[i + 1], o, 0.02), e(a[i + 1], 2.4, 0.02)] for i in range(n)], "#a9a294", "stone")
    return k.end("civic_stadium", reach=3.0, hollow=0.45)


def civic_townhall():
    """A town hall of the north: stepped gables of brick and white stone, tall cross windows, a balcony with flags, a belfry with four clocks
    and a green spire."""
    k = Quarter(443)
    BR, ST, GR = "#8f4b39", "#dccfb2", "#5d8274"
    W, D, S = 30.0, 16.0, 4.6
    k.paving(-W / 2 - 1, W / 2 + 1, -7.0, D + 1, 0.03, "#a89f90", 0.9)
    top = 0.8 + 2 * S

    def f(length, side):
        n = max(3, round(length / 3.3))
        mid = n // 2 if side == "f" else -1
        k.block(-0.12, length + 0.12, -0.12, 0, 0, 0.8, "#a59c8a", "stone")

        def win(q, i, j):
            if i == mid and j == 0:
                k.door(q[0], q[1], 0.85, q[3], "#3f3024", y=0.35, glazed=0.4)
                return
            k.window(*q, y=0.35, cols=2, rows=2, frame=ST, floor=q[2] - 0.9, high=S, wide=0.1)
            k.block(q[0] - 0.14, q[1] + 0.14, -0.1, 0.1, q[2] - 0.2, q[2], ST, "stone")
            for z in np.arange(q[2], q[3], 0.55):  # toothed white stone round the window
                for s in (-1, 1):
                    w = 0.28 if int(round((z - q[2]) / 0.55)) % 2 else 0.16
                    a = q[0] - w if s < 0 else q[1]
                    k.block(a, a + w, -0.035, 0, z, min(z + 0.55, q[3]), ST, "stone")
            k.block(q[0] - 0.3, q[1] + 0.3, -0.06, 0, q[3], q[3] + 0.4, ST, "stone")

        k.rows(length, 0.8, 2, S, n, 1.55, 3.0, BR, "brick", 0.9, 0.35, win)
        for z in (0.8 + S - 0.15, top - 0.3):
            k.band(length, z, 0.3, 0.12, ST)
        k.quoins(length, 0.8, top, ST, 0.5, 0.05)

    k.around(-W / 2, W / 2, 0, D, f)
    pal = ("#565d63", "#4d545a", "#62696e")
    k.slopes(-W / 2 + 0.2, W / 2 - 0.2, 0, D, top + 0.1, top + 8.0, 0.4, 0.0, pal[0])
    steps = 6
    for x, s in ((-W / 2, -1), (W / 2, 1)):  # stepped gables at both ends
        for i in range(steps + 1):
            h = D / 2 * (1 - i / (steps + 0.6))
            z0 = top + i * 8.0 / steps
            k.block(x - 0.3, x + 0.3, D / 2 - h, D / 2 + h, z0, z0 + 8.0 / steps + 0.05, BR, "brick")
            for e in (-1, 1):
                k.block(x - 0.4, x + 0.4, D / 2 + e * h - (0.9 if e > 0 else 0.05), D / 2 + e * h + (0.05 if e > 0 else 0.9), z0 + 8.0 / steps, z0 + 8.0 / steps + 0.2, ST, "stone")
        for z in (top + 1.2, top + 4.2):
            k.on(x + s * 0.31, D / 2 - s * 0.8, 90 * s, lambda z=z: k.window(0, 1.6, z, z + 2.0, y=-0.04, cols=2, rows=2, frame=ST))
    for x in (-10.0, -6.2, 6.2, 10.0):  # stepped dormers

        def dormer():
            k.wall(2.6, top + 0.2, top + 3.0, [(0.55, 2.05, top + 0.7, top + 2.5)], BR, "brick", 0.25)
            k.window(0.55, 2.05, top + 0.7, top + 2.5, y=0.25, cols=2, rows=2, frame=ST)
            for i in range(4):
                h = 1.3 * (1 - i / 4.4)
                k.block(1.3 - h, 1.3 + h, -0.02, 0.35, top + 3.0 + i * 0.45, top + 3.5 + i * 0.45, BR, "brick")
                k.block(1.3 - h - 0.05, 1.3 + h + 0.05, -0.08, 0.4, top + 3.45 + i * 0.45, top + 3.55 + i * 0.45, ST, "stone")
            for a, s in ((0.0, -1), (2.6, 1)):
                q = [(a, 0, top + 0.2), (a, 3.0, top + 3.0), (a, 0, top + 3.0)]
                k.quads([[*q, q[2]][:: s]], BR, "brick")
            for s in (-1, 1):
                q = [(1.3 + s * 1.45, 0.1, top + 2.95), (1.3 + s * 1.45, 3.3, top + 2.95), (1.3, 4.4, top + 4.3), (1.3, 0.1, top + 4.3)]
                k.quads([q if s > 0 else q[::-1]], pal[0], "tile")

        k.on(x - 1.3, 0.12, 0, dormer)
    # belfry in the middle of the front
    T, w = 27.0, 3.1

    def tower(length, side):
        k.wall(length, top - 2, T, [(length / 2 - 0.55, length / 2 + 0.55, top + 1.0, top + 3.4), (0.9, 2.6, T - 5.0, T - 1.2), (length - 2.6, length - 0.9, T - 5.0, T - 1.2)], BR, "brick", 0.4)
        k.window(length / 2 - 0.55, length / 2 + 0.55, top + 1.0, top + 3.4, y=0.4, cols=2, rows=3, frame=ST)
        for a in (0.9, length - 2.6):
            for i in range(14):
                z = T - 4.95 + i * 0.27
                k.quads([[(a, 0.12, z), (a + 1.7, 0.12, z), (a + 1.7, 0.3, z + 0.2), (a, 0.3, z + 0.2)]], "#6d6456", "wood")
            k.block(a, a + 1.7, 0.38, 0.4, T - 5.0, T - 1.2, "#2a2620", "wood")
        _clock(k, length / 2, -0.02, T - 7.6, 1.35, ST)
        k.quoins(length, top + 0.5, T - 0.4, ST, 0.5, 0.06)
        k.cornice(length, T - 0.6, 0.7, 0.9, ST, "stone", 0.6)

    k.around(-w, w, -0.6, 2 * w - 0.6, tower)
    cy = w - 0.6
    k.lathe([(T + 0.3, 4.6), (T + 0.6, 4.6), (T + 1.4, 3.6), (T + 3.2, 3.0), (T + 4.2, 2.0), (T + 4.6, 1.9)], (0, cy, 0), GR, "steel", "Z", 8)
    for i in range(8):
        t = (i + 0.5) * TAU / 8
        k.bar((1.6 * math.cos(t), cy + 1.6 * math.sin(t), T + 4.6), (1.6 * math.cos(t), cy + 1.6 * math.sin(t), T + 7.2), 0.2, ST, "stone", 8)
    k.lathe([(0.0, 0.75), (0.1, 0.78), (0.7, 0.55), (1.0, 0.25), (1.05, 0.0)], (0, cy, T + 5.4), "#8a6a34", "cast", "Z", 16)
    k.lathe([(T + 7.2, 2.3), (T + 7.5, 2.3), (T + 8.4, 1.5), (T + 9.6, 1.35), (T + 10.6, 0.6), (T + 15.5, 0.06), (T + 15.6, 0.0)], (0, cy, 0), GR, "steel", "Z", 8)
    k.dome((0, cy, T + 15.7), (0.3, 0.3, 0.3), "#d9b04a", "steel", 12, 8)
    k.bar((0, cy, T + 15.8), (0, cy, T + 17.4), 0.05, "#d9b04a", "steel", 6)
    k.box((0.35, cy, T + 17.1), (0.9, 0.04, 0.4), "#d9b04a", "steel", 0.02)
    # stairs, balcony, flags
    for i in range(5):
        k.block(-2.6 - 0.36 * (4 - i), 2.6 + 0.36 * (4 - i), -1.0 - 0.36 * (5 - i), 0, 0, 0.8 * (i + 1) / 5, "#b3aa98", "stone", "z")
    k.block(-3.6, 3.6, -1.5, -0.1, 0.8 + S - 0.2, 0.8 + S + 0.1, ST, "stone")
    k.on(-3.6, -1.5, 0, lambda: [k.lathe([(0, 0.13), (0.1, 0.13), (0.3, 0.05), (0.55, 0.12), (0.8, 0.05), (0.9, 0.12)], (0.2 + i * 0.4, 0.1, 0.8 + S + 0.1), ST, "stone", "Z", 10) for i in range(18)])
    k.block(-3.65, 3.65, -1.56, -1.2, 0.8 + S + 1.0, 0.8 + S + 1.18, ST, "stone")
    for i, c in enumerate((("#23467a", "#f1efe6", "#b8261d"), ("#3f7a4d", "#e3c33f"), ("#b8261d", "#f1efe6"))):
        x = -2.2 + i * 2.2
        k.bar((x, -1.4, 0.8 + S + 0.6), (x, -3.6, 0.8 + S + 3.2), 0.035, "#e6e6e2", "paint", 6)
        for u, col in enumerate(c):
            s0, s1 = u / len(c), (u + 1) / len(c)
            q = [(x + 0.02 * math.sin(t * 5), -1.9 - 1.6 * v, 0.8 + S + 1.2 + 1.95 * v - 1.6 * t) for t, v in ((s0, 0.05), (s0, 1), (s1, 1), (s1, 0.05))]
            k.quads([q, q[::-1]], col, "cloth")
    for x in (-10.5, 10.5):
        k.tree(x, -4.4, 0.03, 6.0, 1.8, leaves=480)
    return k.end("civic_townhall")


MODELS = {n: f for n, f in globals().items() if n.startswith("civic_") and callable(f)}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
