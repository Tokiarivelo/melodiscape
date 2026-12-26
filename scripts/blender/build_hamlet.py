"""The village at real size (bpy 5): three cottages, the inn, the church, the windmill, the well.

    ~/.venvs/bpy/bin/python scripts/blender/build_hamlet.py --out <scratch> [--only village_inn,...]

Metres, Z up, the front looks at -Y, the garden included. Subjects: an oak-framed house of Sussex under clay tiles, a cob cottage of
Devon under thatch, a limestone house of the Cotswolds under stone slates, a jettied Tudor inn, a small Norman church with a broach
spire, a Dutch tower mill on its brick base, a rubble well under a shake roof.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_street import park_bench, shade, slat, stone, upright, words  # noqa: E402, F401
from hamlet_kit import CLAY, IRON, OAK, PLASTER, SHAKE, SLATE, STONESLATE, Hamlet  # noqa: E402
from mathutils import Matrix  # noqa: E402

TAU = math.tau
LIME, RUBBLE = "#e8dfcc", "#8d8676"


def gabled_dormer(k, x, y, z, w, high, back, frame="#e6e0d0", pal=CLAY, plaster=PLASTER, oak=OAK, cap="#7d4430", lead=(2, 3), barge="#4d3d2e") -> None:
    """A window standing out of a slope toward -Y: its face at `y`, its foot at `z`, `back` metres of roof behind it."""
    top = z + high
    peak = top + w * 0.52
    k.on(x - w / 2, y, 0, lambda: (k.wall(w, z, top, [(0.16, w - 0.16, z + 0.12, top - 0.10)], plaster, "stone", 0.10, (oak, "wood")), k.casement((0.16, w - 0.16, z + 0.12, top - 0.10), 0.08, frame, lead, floor=z - 0.6), k.gable(w, top, peak, (), plaster), k.beam((0.07, z), (0.07, top), 0.14, 0.04, oak), k.beam((w - 0.07, z), (w - 0.07, top), 0.14, 0.04, oak), k.beam((0, top), (w, top), 0.14, 0.05, oak)))
    for s in (-1, 1):
        q = [(x + s * w / 2, y, z), (x + s * w / 2, y + back, z), (x + s * w / 2, y + back, top), (x + s * w / 2, y, top)]
        k.quads([q if s > 0 else q[::-1]], plaster, "stone")
    o = 0.16
    r = (peak - top) / (w / 2)
    L = math.hypot(w / 2 + o, (w / 2 + o) * r)
    for s in (-1, 1):
        ex, ez = x + s * (w / 2 + o), top - o * r
        up = np.array([-s * (w / 2 + o), 0, (w / 2 + o) * r]) / L
        a0 = (ex, y - o if s < 0 else y + back, ez + 0.03)
        # along must make cross(along, up) point outward
        if s > 0:
            k.tiles((ex, y - o, ez + 0.03), (0, 1, 0), up, back + o, L, pal)
        else:
            k.tiles((ex, y + back, ez + 0.03), (0, -1, 0), up, back + o, L, pal)
        q = [(ex, y - o, ez), (ex, y + back, ez), (x, y + back, peak), (x, y - o, peak)]
        k.deck(q if s > 0 else q[::-1], pal)
        slat(k, (ex, y - o, ez - 0.03), (x, y - o, peak - 0.03), 0.13, 0.03, (0, -1, 0), barge, "wood")
    k.ridge((x, y - o, peak + 0.03), (x, y + back, peak + 0.03), 0.095, cap)


def porch(k, x, w, out, high, pal, cap, posts=OAK) -> None:
    """Two oak posts on stones and a little gable over a door, before the wall y = 0."""
    for s in (-1, 1):
        px = x + s * (w / 2 - 0.08)
        k.box((px, -out + 0.08, 0.14), (0.30, 0.30, 0.28), "#918a7b", "stone", 0.03)
        k.box((px, -out + 0.08, 0.28 + (high - 0.28) / 2), (0.15, 0.15, high - 0.28), posts, "wood", 0.015)
        k.box((px, -out / 2, high - 0.07), (0.14, out, 0.14), posts, "wood", 0.012)
        slat(k, (px, -out + 0.10, high - 0.75), (px, -out + 0.60, high - 0.10), 0.11, 0.09, (s, 0, 0), posts, "wood")
        slat(k, (px, -out + 0.08, high - 0.70), (px - s * 0.45, -out + 0.08, high - 0.06), 0.11, 0.09, (0, -1, 0), posts, "wood")
    k.box((x, -out + 0.08, high - 0.06), (w + 0.1, 0.15, 0.16), posts, "wood", 0.012)
    r, o = 0.95, 0.22
    peak = high + w / 2 * r
    L = math.hypot(w / 2 + o, (w / 2 + o) * r)
    k.on(x - w / 2, -out + 0.02, 0, lambda: k.gable(w, high, peak, (), PLASTER, oak=posts, struts=1))
    for s in (-1, 1):
        ex, ez = x + s * (w / 2 + o), high - o * r
        up = np.array([-s * (w / 2 + o), 0, (w / 2 + o) * r]) / L
        k.tiles((ex, -out - o if s > 0 else 0, ez + 0.03), (0, s, 0), up, out + o, L, pal)
        q = [(ex, -out - o, ez), (ex, 0, ez), (x, 0, peak), (x, -out - o, peak)]
        k.deck(q if s > 0 else q[::-1], pal)
        slat(k, (ex, -out - o, ez - 0.03), (x, -out - o, peak - 0.03), 0.14, 0.03, (0, -1, 0), "#4d3d2e", "wood")
    k.ridge((x, -out - o, peak + 0.03), (x, 0.3, peak + 0.03), 0.095, cap)


def bench(k, x, y, turn=0.0, w=1.5, color="#7b6a55") -> None:
    k.at, keep = k.at @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z"), k.at.copy()
    for j in range(3):
        slat(k, (-w / 2, -0.32 + j * 0.13, 0.44), (w / 2, -0.32 + j * 0.13, 0.44), 0.12, 0.04, (0, 0, 1), color, "wood")
        slat(k, (-w / 2, 0.02, 0.58 + j * 0.13), (w / 2, 0.02, 0.58 + j * 0.13), 0.10, 0.03, (0, -1, 0), color, "wood")
    for s in (-1, 1):
        for py, h in ((-0.32, 0.42), (0.05, 0.92)):
            k.box((s * (w / 2 - 0.10), py, h / 2), (0.07, 0.07, h), color, "wood", 0.008)
    k.at = keep


# -- the houses ----------------------------------------------------------------------------------------------------------
def village_cottage_oak():
    """Oak-framed house, 10.4 x 6.4 m, ridge at 8.6 m: rubble plinth, plaster between crooked oaks, two dormers, a porch, a brick breast on
    the right gable, clay tiles grown over with moss, roses, a cottage border and a flagged path."""
    k = Hamlet(5)
    X, Y, P, E, R = 10.4, 6.4, 0.55, 3.35, 8.3
    x0, y0 = -X / 2, -Y / 2
    k.around(x0 - 0.06, -x0 + 0.06, y0 - 0.06, -y0 + 0.06, lambda L, s: k.wall(L, 0, P, [(4.62, 5.78, 0.0, P)] if s == "f" else [], RUBBLE, "rubble", 0.2))
    k.box((0, 0, P - 0.03), (X + 0.24, Y + 0.24, 0.07), "#9d9584", "stone", 0.02)

    def face(L, s):
        if s == "f":
            h = [(1.35, 2.75, 1.45, 2.65), (4.70, 5.70, P, 2.65), (7.45, 8.95, 1.45, 2.65)]
            k.frame_wall(L, P, E, (0.1, 1.05, 3.05, 4.45, 5.95, 7.15, 9.25, L - 0.1), (1.35,), (((0.2, P + 0.2), (0.98, 1.30)), ((3.12, 1.42), (4.38, 3.1)), ((7.08, 1.42), (6.02, 3.1)), ((L - 0.2, P + 0.2), (9.32, 1.30))), h)
            k.casement(h[0], 0.09, lead=(2, 4), shutters="#3f5d4a", flowers=True, floor=P)
            k.casement(h[2], 0.09, lead=(2, 4), shutters="#3f5d4a", flowers=True, floor=P)
            k.planks(4.76, 5.64, P, 2.60, "#5a4632")
        elif s == "b":
            h = [(1.8, 3.0, 1.45, 2.6), (7.2, 8.4, 1.45, 2.6), (5.0, 5.9, P, 2.6)]
            k.frame_wall(L, P, E, (0.1, 1.5, 3.3, 4.8, 6.1, 6.9, 8.7, L - 0.1), (1.35,), (((0.2, 3.1), (1.4, 1.4)), ((L - 0.2, 3.1), (8.8, 1.4))), h)
            k.casement(h[0], 0.09, floor=P)
            k.casement(h[1], 0.09, floor=P)
            k.planks(*h[2], "#4d5d52")
        else:
            h = [(2.5, 3.9, 1.45, 2.65)] if s == "l" else []
            k.frame_wall(L, P, E, (0.1, 1.25, 2.35, 4.05, 5.15, L - 0.1), (1.95,), (((0.2, 1.9), (1.2, P + 0.2)), ((L - 0.2, 1.9), (5.2, P + 0.2)), ((0.2, 2.0), (1.2, 3.1)), ((L - 0.2, 2.0), (5.2, 3.1))), h)
            g = [(L / 2 - 0.55, L / 2 + 0.55, 4.35, 5.45)] if s == "l" else []
            k.gable(L, E, R - 0.10, g, PLASTER, oak=OAK)
            for q in h + g:
                k.casement(q, 0.07, lead=(2, 4 if q in h else 3), floor=q[2] - 0.9, flowers=q in h)
    k.around(x0, -x0, y0, -y0, face)
    k.gable_roof(x0, -x0, y0, -y0, E, R, 0.45, 0.32, sag=0.10, moss=0.09)
    for x in (-2.75, 2.75):
        gabled_dormer(k, x, y0 + 0.55, 3.85, 1.7, 1.25, 2.2)
    k.stack(-x0 + 0.42, 0.6, 0, 10.0, 1.05, 0.80, foot=(2.1, 3.1), pots=3)
    k.on(0, y0, 0, lambda: porch(k, 0.0, 1.9, 1.35, 2.45, CLAY, "#7d4430"))
    k.box((0, y0 - 0.55, 0.13), (1.7, 1.1, 0.26), "#99927f", "stone", 0.04)
    k.box((0, y0 - 0.32, 0.38), (1.4, 0.62, 0.26), "#a09987", "stone", 0.04)
    k.on(0, y0, 0, lambda: k.lantern(0.80, 0, 2.35))
    k.on(x0, y0, 0, lambda: k.climber([(4.0, 0.0), (3.85, 1.3), (3.75, 2.55), (3.1, 2.95), (1.4, 2.98)], 0.26, blooms=("#d9748f", "#f0c9cf", "#c84a66"), n=60, y=-0.12))
    for a, b in ((x0 + 0.2, -1.15), (1.15, -x0 - 0.2)):
        k.border(a, b, y0 - 0.95, y0 - 0.12)
    k.flags([(0, y0 - 1.15), (0.15, y0 - 2.6)])
    bench(k, 3.0, y0 - 1.35, 0)
    k.barrel(x0 - 0.45, y0 + 0.6)
    k.on(x0, y0, 0, lambda: k.pipe_down(-0.05, -0.14, 0.9, 2.9))
    return k.done("village_cottage_oak")


def village_cottage_thatch():
    """Cob cottage, 9.6 x 5.6 m: thick lime-washed walls with round corners, small deep windows under the lifted brows of a combed thatch, a
    round-headed blue door, an outside bread-oven breast, roses, a border."""
    k = Hamlet(9)
    X, Y, E, R = 9.6, 5.6, 2.75, 6.5
    x0, y0 = -X / 2, -Y / 2
    k.around(x0 - 0.05, -x0 + 0.05, y0 - 0.05, -y0 + 0.05, lambda L, s: k.wall(L, 0, 0.42, [(4.36, 5.34, 0, 0.42)] if s == "f" else [], "#6f6a5e", "rubble", 0.2))

    def face(L, s):
        lo = [(1.3, 2.4, 1.0, 1.95), (4.30, 5.30, 0.0, 2.12), (7.0, 8.1, 1.0, 1.95)] if s == "f" else [(2.0, 3.0, 1.0, 1.9), (6.4, 7.4, 1.0, 1.9)] if s == "b" else [(2.3, 3.2, 1.0, 1.9)] if s == "l" else []
        up = [(1.45, 2.35, 3.0, 3.75), (7.1, 8.0, 3.0, 3.75)] if s == "f" else []
        k.wall(L, 0, 2.90, lo, LIME, "stone", 0.34)
        for h in up:  # the wall goes up to the lifted brow
            for x in ((h[0] + h[1]) / 2 - 1.75, (h[0] + h[1]) / 2 + 1.15):
                k.wall(0.60, 2.90, 3.30, [], LIME, "stone", x0=x)
            k.wall(2.3, 2.90, 3.86, [h], LIME, "stone", 0.34, x0=(h[0] + h[1]) / 2 - 1.15)
        for h in lo + up:
            if s == "f" and h[0] == 4.30:
                k.planks(*h, "#4a6f86", y=0.26)
                k.beam((h[0] - 0.12, h[3] + 0.09), (h[1] + 0.12, h[3] + 0.09), 0.18, 0.03, OAK, 3, False)
            else:
                k.casement(h, 0.24, lead=(2, 3), floor=h[2] - 0.9, sill="#6f6a60", flowers=h in lo and s == "f")
    k.around(x0, -x0, y0, -y0, face)
    for sx in (-1, 1):  # round corners of cob
        for sy in (-1, 1):
            k.lathe([(0, 0.17), (2.95, 0.16)], (sx * (X / 2 - 0.12), sy * (Y / 2 - 0.12), 0), LIME, "stone", "Z", 24)
    k.thatch(x0, -x0, y0, -y0, E + 0.15, R, 0.55, 1.2, brows=((x0 + 1.9, -1, 1.5, 1.25), (x0 + 7.55, -1, 1.5, 1.25)))
    k.stack(-x0 + 0.30, 0.2, 0, 8.0, 0.90, 0.75, "#d9d0bd", "stone", 1, foot=(1.9, 2.3))
    k.stack(x0 + 2.2, 0.0, 5.6, 7.75, 0.80, 0.60, "#84472f", pots=2)
    k.on(x0, y0, 0, lambda: (k.climber([(3.7, 0), (3.6, 1.2), (3.9, 2.35), (4.8, 2.55), (5.7, 2.4)], 0.32, blooms=("#f1d8d2", "#e39aa6", "#f6efe2"), n=95, y=-0.06), k.lantern(5.62, 0, 1.95)))
    k.box((0, y0 - 0.40, 0.06), (1.5, 0.8, 0.13), "#99927f", "stone", 0.03)
    for a, b in ((x0 + 0.1, -0.95), (0.95, -x0 - 0.1)):
        k.border(a, b, y0 - 0.95, y0 - 0.06)
    k.flags([(0, y0 - 1.0), (-0.2, y0 - 2.5)])
    bench(k, -2.9, y0 - 1.35, 0, color="#6f7f6a")
    k.barrel(-x0 + 0.1, y0 - 0.35, h=0.75, r=0.28)
    return k.done("village_cottage_thatch")


def village_cottage_stone():
    """Limestone house of the Cotswolds, 9.8 x 6.6 m: honey rubble with dressed corners, mullioned windows under drip stones, two steep front
    gables with finials, stone slates that shrink toward the ridge, an ashlar chimney, lavender."""
    k = Hamlet(15)
    HONEY, ASH = "#a8956c", "#c2b18a"
    X, Y, E, R = 9.8, 6.6, 4.3, 8.6
    x0, y0 = -X / 2, -Y / 2

    def stones(h, floor, lights=2):
        a, b, c, d = h
        for q in ((a - 0.16, a, c - 0.14, d + 0.14), (b, b + 0.16, c - 0.14, d + 0.14)):
            k.box(((q[0] + q[1]) / 2, 0.02, (q[2] + q[3]) / 2), (0.16, 0.12, q[3] - q[2]), ASH, "stone", 0.02)
        k.box(((a + b) / 2, 0.02, d + 0.08), (b - a + 0.02, 0.12, 0.16), ASH, "stone", 0.02)
        k.box(((a + b) / 2, -0.02, c - 0.07), (b - a + 0.36, 0.20, 0.13), ASH, "stone", 0.03)
        k.box(((a + b) / 2, -0.09, d + 0.23), (b - a + 0.66, 0.16, 0.09), ASH, "stone", 0.03)
        for s in (a - 0.28, b + 0.28):
            k.box((s, -0.09, d + 0.10), (0.10, 0.14, 0.32), ASH, "stone", 0.03)
        for i in range(1, lights):
            x = a + (b - a) * i / lights
            k.box((x, 0.06, (c + d) / 2), (0.11, 0.16, d - c), ASH, "stone", 0.035)
        for i in range(lights):
            p, q = a + (b - a) * i / lights + (0.055 if i else 0), a + (b - a) * (i + 1) / lights - (0.055 if i < lights - 1 else 0)
            k.casement((p, q, c, d), 0.12, "#4d5350", (2, 4), 1, floor=floor)

    def face(L, s):
        if s in "fb":
            h = [(0.95, 2.75, 1.0, 2.15), (L - 2.75, L - 0.95, 1.0, 2.15), (1.1, 2.6, 3.25, 4.2), (L - 2.6, L - 1.1, 3.25, 4.2)]
            d = (L / 2 - 0.5, L / 2 + 0.5, 0.15, 2.25)
            k.wall(L, 0, E, [*h, d], HONEY, "rubble", 0.24, (ASH, "stone"))
            for q in h:
                stones(q, q[2] - 0.9)
            k.planks(*d, "#5d6f5a" if s == "f" else "#6a5a44", y=0.16)
            a, b, c, t = d
            for x in (a - 0.10, b + 0.10):
                k.box((x, 0.0, (c + t) / 2), (0.20, 0.14, t - c), ASH, "stone", 0.03)
            k.box((L / 2, 0.0, t + 0.12), (b - a + 0.40, 0.14, 0.24), ASH, "stone", 0.03)
        else:
            h = [(L / 2 - 0.6, L / 2 + 0.6, 1.0, 2.1)] if s == "l" else []
            k.wall(L, 0, E, h, HONEY, "rubble", 0.24, (ASH, "stone"))
            k.gable(L, E, R, [(L / 2 - 0.5, L / 2 + 0.5, 4.9, 5.9)], HONEY, "rubble")
            for q in h + [(L / 2 - 0.5, L / 2 + 0.5, 4.9, 5.9)]:
                stones(q, q[2] - 0.9)
        k.quoin(L, 0, E, ASH)
    k.around(x0, -x0, y0, -y0, face)
    k.gable_roof(x0, -x0, y0, -y0, E, R, 0.22, 0.10, STONESLATE, "#a3977a", 0.05, 0.10, gauge=0.17, w=0.24, thick=0.022, wobble=1.8, barge=False)
    for s in (-1, 1):  # copings of the end gables
        for e in (-1, 1):
            k.box((s * (X / 2 + 0.03), e * Y / 4, (E + R) / 2 + 0.12), (0.30, math.hypot(Y / 2, R - E) + 0.10, 0.12), ASH, "stone", 0.03, Matrix.Rotation(-e * math.atan2(R - E, Y / 2), 3, "X"))
        k.box((s * (X / 2 + 0.03), y0 - 0.10, E - 0.02), (0.32, 0.40, 0.26), ASH, "stone", 0.04)
    for gx in (x0 + 1.85, -x0 - 1.85):  # the two front gables
        w, pk = 2.9, 7.2
        k.on(gx - w / 2, y0 - 0.02, 0, lambda: (k.gable(w, E, pk, (), HONEY, "rubble"), k.box((w / 2, -0.02, 5.35), (0.30, 0.14, 0.52), ASH, "stone", 0.03), k.block(w / 2 - 0.09, w / 2 + 0.09, -0.095, -0.085, 5.18, 5.52, "#1d1a16", "plain")))
        r = (pk - E) / (w / 2)
        o = 0.02
        L = math.hypot(w / 2 + o, (w / 2 + o) * r)
        deep = Y / 2 * (pk - E) / (R - E) + 0.3
        for s in (-1, 1):
            ex, ez = gx + s * (w / 2 + o), E - o * r
            up = np.array([-s * (w / 2 + o), 0, (w / 2 + o) * r]) / L
            k.tiles((ex, y0 + 0.1 if s > 0 else y0 + deep, ez + 0.03), (0, s, 0), up, deep - 0.1, L, STONESLATE, gauge=0.17, w=0.24, thick=0.022, wobble=1.8, moss=0.10)
            q = [(ex, y0, ez), (ex, y0 + deep, ez), (gx, y0 + deep, pk), (gx, y0, pk)]
            k.quads([q] if s > 0 else [q[::-1]], STONESLATE[0], "tile")
            k.box((gx + s * w / 4, y0 + 0.04, (E + pk) / 2 + 0.10), (math.hypot(w / 2, pk - E) + 0.10, 0.28, 0.11), ASH, "stone", 0.03, Matrix.Rotation(s * math.atan2(pk - E, w / 2), 3, "Y"))
        k.ridge((gx, y0 + 0.1, pk + 0.03), (gx, y0 + deep, pk + 0.03), 0.10, "#a3977a")
        k.lathe([(0, 0.13), (0.10, 0.13), (0.13, 0.07), (0.22, 0.06), (0.28, 0.11), (0.38, 0.12), (0.46, 0.07), (0.62, 0.0)], (gx, y0 + 0.02, pk + 0.08), ASH, "stone", "Z", 20)
    for x in (x0 + 0.55, -x0 - 0.55):
        k.stack(x, 0, R - 0.7, R + 1.6, 0.95, 0.70, ASH, "stone", 2)
    k.on(0, y0, 0, lambda: (k.box((0, -0.32, 2.72), (1.7, 0.66, 0.10), ASH, "stone", 0.03), [k.box((s * 0.68, -0.22, 2.50), (0.12, 0.42, 0.30), ASH, "stone", 0.05) for s in (-1, 1)], k.lantern(0.95, 0, 2.2)))
    k.box((0, y0 - 0.45, 0.075), (1.7, 0.9, 0.15), "#a3987e", "stone", 0.03)
    k.on(x0, y0, 0, lambda: k.climber([(3.2, 0), (3.15, 1.5), (3.3, 2.7), (4.2, 3.05), (5.6, 3.0), (6.6, 3.1)], 0.42, ("#5b6b9a", "#5f7f3f", "#4d6c33"), ("#a493cf", "#8d7fc4", "#c3b6e2"), n=75, y=-0.10))
    for a, b in ((x0 + 0.1, -1.1), (1.1, -x0 - 0.1)):
        k.border(a, b, y0 - 0.90, y0 - 0.10, colors=("#7a62b8", "#8d77c8", "#6a55a8", "#f3efe4", "#d8a0b8"))
    k.flags([(0, y0 - 1.0), (0.1, y0 - 2.4)])
    return k.done("village_cottage_stone")


def village_tavern():
    """The inn, 13.6 x 7.6 m, ridge at 11.4 m: a ground floor of stone, two floors of close-studded oak each jettied over the one below, a big
    front gable, leaded bays, slates, two stacks, a painted sign on its iron, benches and casks."""
    k = Hamlet(21)
    X, Y = 13.6, 7.6
    x0, y0 = -X / 2, -Y / 2
    G, F, E, R = 3.1, 3.3, 6.0, 10.6  # stone, first floor, eaves, ridge
    J = 0.45  # the jetty
    STONE = "#8f8672"

    def ground(L, s):
        if s == "f":
            h = [(1.0, 3.2, 1.0, 2.4), (6.2, 7.4, 0.12, 2.45), (8.9, 9.9, 1.0, 2.4), (10.7, 12.6, 1.0, 2.4)]
            k.wall(L, 0, G, h, STONE, "rubble", 0.22, (OAK, "wood"))
            for q, n in ((h[0], 4), (h[2], 2), (h[3], 4)):
                k.casement(q, 0.12, "#4a3b2e", (2, 5), n, floor=0, sill="#8a8374", flowers=True)
                k.beam((q[0] - 0.2, q[3] + 0.10), (q[1] + 0.2, q[3] + 0.10), 0.20, 0.06, OAK)
            k.planks(*h[1], "#5a3b28", y=0.14)
            for x in (h[1][0] - 0.10, h[1][1] + 0.10):
                k.beam((x, 0.1), (x, 2.6), 0.22, 0.10, OAK)
            k.beam((h[1][0] - 0.25, 2.60), (h[1][1] + 0.25, 2.60), 0.28, 0.12, OAK)
        else:
            h = [(1.2, 2.5, 1.0, 2.2), (L - 2.5, L - 1.2, 1.0, 2.2)]
            k.wall(L, 0, G, h, STONE, "rubble", 0.22, (OAK, "wood"))
            for q in h:
                k.casement(q, 0.12, "#4a3b2e", (2, 4), 2, floor=0, sill="#8a8374")
        k.quoin(L, 0, G, "#a59b85")
    k.around(x0, -x0, y0, -y0, ground)
    # floor of the jetty: joist ends and their brackets
    k.block(x0 - 0.02, -x0 + 0.02, y0 - J, -y0, G - 0.04, F, "#3a2e25", "wood")
    for x in np.arange(x0 + 0.25, -x0, 0.46):
        k.box((x, y0 - J / 2 - 0.04, G + 0.02), (0.17, J + 0.10, 0.20), OAK, "wood", 0.02)
    for x in (x0 + 0.12, x0 + 4.1, -0.95, 1.05, 4.0, -x0 - 0.12):
        slat(k, (x, y0 + 0.02, G - 0.85), (x, y0 - J + 0.06, G - 0.05), 0.18, 0.16, (1, 0, 0), OAK, "wood")

    def upper(L, s):
        if s == "f":
            h = [(1.2, 3.0, 4.2, 5.4), (6.0, 7.6, 4.2, 5.4), (10.0, 12.2, 4.2, 5.4)]
            posts = [x for x in np.arange(0.12, L, 0.505)]
            k.frame_wall(L, F, E, posts, (4.0,), (), h, "#e6dcc4", w=0.19)
            for q in h:
                k.casement(q, 0.09, "#4a3b2e", (2, 4), 3, floor=F, flowers=True)
        else:
            h = [(L / 2 - 0.8, L / 2 + 0.8, 4.2, 5.4)]
            k.frame_wall(L, F, E, [0.12, *np.arange(0.95, L - 0.4, 0.95), L - 0.12], (4.0,), (((0.25, F + 0.2), (0.9, 3.9)), ((L - 0.25, F + 0.2), (L - 0.9, 3.9))), h, "#e6dcc4")
            for q in h:
                k.casement(q, 0.09, "#4a3b2e", (2, 4), 2, floor=F)
            if s in "lr":
                g = [(L / 2 - 0.55, L / 2 + 0.55, 7.0, 8.0)]
                k.gable(L, E, R - 0.12, g, "#e6dcc4", oak=OAK, struts=7)
                k.casement(g[0], 0.07, "#4a3b2e", (2, 3), 2, floor=6.1)
    k.around(x0, -x0, y0 - J, -y0, upper)
    k.gable_roof(x0, -x0, y0 - J, -y0, E, R, 0.42, 0.35, SLATE, "#565a60", 0.09, 0.05, gauge=0.14, w=0.22, thick=0.012)
    # the great gable over the door
    w, gx, pk, out = 4.4, -0.1, 9.75, 0.55
    ym = y0 - J - out
    k.block(gx - w / 2, gx + w / 2, ym, y0 - J, E - 0.02, E + 0.16, "#3a2e25", "wood")
    for x in np.linspace(gx - w / 2 + 0.15, gx + w / 2 - 0.15, 9):
        k.box((x, ym + out / 2 - 0.05, E + 0.06), (0.16, out + 0.12, 0.18), OAK, "wood", 0.02)
    for s in (-1, 1):
        slat(k, (gx + s * (w / 2 - 0.1), y0 - J, E - 0.75), (gx + s * (w / 2 - 0.1), ym + 0.05, E - 0.02), 0.18, 0.15, (1, 0, 0), OAK, "wood")
    g = [(w / 2 - 0.8, w / 2 + 0.8, 6.75, 7.75)]
    k.on(gx - w / 2, ym, 0, lambda: (k.wall(w, E + 0.16, E + 0.4, [], "#e6dcc4", "stone"), k.gable(w, E + 0.4, pk, g, "#e6dcc4", oak=OAK, struts=8), k.casement(g[0], 0.07, "#4a3b2e", (2, 3), 3, floor=6.1), k.beam((0, E + 0.42), (w, E + 0.42), 0.22, 0.07, OAK)))
    r = (pk - E - 0.4) / (w / 2)
    o, deep = 0.30, 4.4
    L = math.hypot(w / 2 + o, (w / 2 + o) * r)
    for s in (-1, 1):
        ex, ez = gx + s * (w / 2 + o), E + 0.4 - o * r
        up = np.array([-s * (w / 2 + o), 0, (w / 2 + o) * r]) / L
        k.tiles((ex, ym - 0.32 if s > 0 else ym + deep, ez + 0.05), (0, s, 0), up, deep + 0.32, L, SLATE, gauge=0.14, w=0.22, thick=0.012)
        q = [(ex, ym - 0.32, ez), (ex, ym + deep, ez), (gx, ym + deep, pk + 0.02), (gx, ym - 0.32, pk + 0.02)]
        k.deck(q if s > 0 else q[::-1], SLATE)
        slat(k, (ex, ym - 0.32, ez - 0.05), (gx, ym - 0.32, pk - 0.06), 0.22, 0.04, (0, -1, 0), "#43352a", "wood")
    k.ridge((gx, ym - 0.32, pk + 0.05), (gx, ym + deep, pk + 0.05), 0.11, "#565a60")
    k.stack(x0 + 2.6, 0.3, R - 1.2, 12.4, 1.5, 0.75, pots=4)
    k.stack(-x0 - 2.2, 0.3, R - 1.2, 12.2, 1.1, 0.75, pots=2)
    # the sign on its iron
    sx, sy = x0 + 4.2, y0 - J
    k.tube([(sx, sy, 5.2), (sx, sy - 1.35, 5.2)], 0.022, IRON, "cast", 8)
    t = np.linspace(0, TAU * 1.4, 40)
    k.tube(np.column_stack([np.full(40, sx), sy - 0.35 - (0.30 - 0.05 * t / 3) * np.sin(t) * 0.8, 5.52 + (0.26 - 0.03 * t) * np.cos(t)]), 0.012, IRON, "cast", 6)
    k.bar((sx, sy, 5.9), (sx, sy - 1.3, 5.22), 0.012, IRON, "cast", 6)
    for y in (sy - 0.42, sy - 1.18):
        k.bar((sx, y, 5.2), (sx, y, 5.02), 0.008, IRON, "cast", 5)
    for s in (-1, 1):
        at = upright((sx + s * 0.028, sy - 0.80, 4.52), (s, 0, 0))
        k.plate(np.array([(-0.46, -0.48), (0.46, -0.48), (0.46, 0.36), (0.30, 0.46), (0, 0.50), (-0.30, 0.46), (-0.46, 0.36)]), 0.030, "#27413a", "paint", at)
        k.lathe([(0.018, 0.25), (0.026, 0.23), (0.026, 0.0)] if s > 0 else [(-0.026, 0.0), (-0.026, 0.23), (-0.018, 0.25)], (sx + s * 0.028, sy - 0.80, 4.62), "#c9a13f", "steel", "X", 28)
        words(k, "LA LYRE", 0.115, "#e8cf86", at @ Matrix.Translation((0, 0, 0.014)), -0.33)
        words(k, "1587", 0.10, "#27413a", at @ Matrix.Translation((0, 0, 0.024)), 0.10)
    k.on(0, y0, 0, lambda: (k.lantern(-1.05, -0.02, 2.55, 1.2), k.lantern(0.95, -0.02, 2.55, 1.2)))
    k.box((0, y0 - 0.45, 0.06), (1.9, 0.9, 0.12), "#99927f", "stone", 0.03)
    bench(k, -4.6, y0 - 0.55, 0, 2.0)
    bench(k, 4.95, y0 - 0.55, 0, 1.9)
    k.barrel(-2.0, y0 - 0.45)
    k.barrel(-2.65, y0 - 0.45, h=0.80, r=0.28)
    k.barrel(2.2, y0 - 0.55, 0, 0.85, 0.30, 90)
    k.on(x0, y0, 0, lambda: k.climber([(13.3, 0), (13.35, 1.6), (13.2, 2.75), (11.6, 2.9), (9.3, 2.85)], 0.20, n=130, y=-0.05))
    return k.done("village_tavern")


def lancet(k, x, z, w, h, y=0.22, color="#c4b795", glass="#26303c", lights=1) -> None:
    """A pointed window drawn on a wall: a stepped surround, a mullion, leaded glass; the wall behind stays whole."""
    def arch(e, n=12):
        r = w * 0.5 + e
        s = z + h - w * 0.87
        c = (w + e) * 1.0
        t = np.linspace(0, math.acos(1 - r / c), n)
        right = np.column_stack([x + r - c + c * np.cos(t), s + c * np.sin(t)])
        left = np.column_stack([2 * x - right[::-1, 0], right[::-1, 1]])
        return np.vstack([[(x - r, z - e * 0.6), (x + r, z - e * 0.6)], right, left[1:]])
    a, b, c = arch(0.24), arch(0.10), arch(0.0)
    k.plate(a, 0.10, color, "stone", upright((0, -0.03, 0)), (b[::-1],))
    k.plate(b, 0.06, shade(color, 0.92), "stone", upright((0, -0.01, 0)), (c[::-1],))
    k.plate(c, 0.01, glass, "glass", upright((0, -0.012, 0)))
    k.plate(c, 0.01, "#1b2026", "plain", upright((0, -0.004, 0)))
    top = c[:, 1].max()
    for i in range(1, 2 * lights):
        X = x - w / 2 + w * i / (2 * lights)
        m = i % 2 == 0
        zz = top - abs(X - x) * 1.2 - 0.02
        k.block(X - (0.045 if m else 0.008), X + (0.045 if m else 0.008), -0.05 if m else -0.022, 0, z, zz, color if m else "#3a3d40", "stone" if m else "paint")
    for q in np.arange(z + 0.18, top - 0.15, 0.20):
        half = w / 2 if q < z + h - w * 0.87 else w / 2 * max(0, 1 - ((q - z - h + w * 0.87) / (w * 0.87)) ** 1.6)
        k.block(x - half, x + half, -0.022, 0, q - 0.007, q + 0.007, "#3a3d40", "paint")


def village_chapel():
    """The church, 21 x 9.5 m, its spire at 23 m: a nave of rubble with buttresses and pointed windows, a lower chancel, a square tower at
    the west end with belfry louvres, a parapet and an octagonal spire of shingles, a timber porch, a clock."""
    k = Hamlet(25)
    ST, DR = "#9a9079", "#c4b795"
    # nave x -3 .. 7, chancel 7 .. 11.5, tower -8 .. -3 ; the tower door faces -Y too (the street)
    def side(L, s, z1, xs, w=0.95, h=2.9, z=1.5):
        k.wall(L, 0, z1, [], ST, "rubble")
        k.block(-0.08, L + 0.08, -0.10, 0, 0, 0.55, shade(ST, 0.92), "rubble", "Y")
        k.block(-0.08, L + 0.08, -0.13, 0, 0.55, 0.68, DR, "stone", "Y")
        for x in xs:
            lancet(k, x, z, w, h, color=DR, lights=1 if w < 1.2 else 3)

    def buttress(x, z1, y=0.0, w=0.62):
        k.block(x - w / 2, x + w / 2, y - 0.95, y, 0, z1 * 0.50, ST, "rubble", "Y")
        k.quads([[(x - w / 2, y - 0.95, z1 * 0.50), (x + w / 2, y - 0.95, z1 * 0.50), (x + w / 2, y - 0.55, z1 * 0.62), (x - w / 2, y - 0.55, z1 * 0.62)]], DR, "stone")
        for s in (-1, 1):
            q = [(x + s * w / 2, y - 0.95, z1 * 0.5), (x + s * w / 2, y - 0.55, z1 * 0.5), (x + s * w / 2, y - 0.55, z1 * 0.62), (x + s * w / 2, y - 0.95, z1 * 0.5)]
            k.quads([q if s > 0 else q[::-1]], ST, "stone")
        k.block(x - w / 2, x + w / 2, y - 0.55, y, z1 * 0.5, z1 * 0.86, ST, "rubble", "Y")
        k.quads([[(x - w / 2 - 0.04, y - 0.60, z1 * 0.85), (x + w / 2 + 0.04, y - 0.60, z1 * 0.85), (x + w / 2 + 0.04, y, z1 * 0.97), (x - w / 2 - 0.04, y, z1 * 0.97)]], DR, "stone")
        for s in (-1, 1):
            q = [(x + s * (w / 2 + 0.04), y - 0.60, z1 * 0.85), (x + s * (w / 2 + 0.04), y, z1 * 0.85), (x + s * (w / 2 + 0.04), y, z1 * 0.97), (x + s * (w / 2 + 0.04), y - 0.60, z1 * 0.85)]
            k.quads([q if s > 0 else q[::-1]], DR, "stone")
        k.box((x, y - 0.95, 0.62), (w + 0.10, 0.12, 0.12), DR, "stone", 0.03)

    NY, NE, NR = 3.9, 5.2, 10.2
    k.on(-3, -NY, 0, lambda: (side(10, "f", NE, (1.6 + 3.35, 5.0 + 3.35), 1.0, 3.2), [buttress(x, NE) for x in (3.35, 6.65, 9.7)]))
    k.on(7, NY, 180, lambda: (side(10, "b", NE, (1.65, 4.95, 8.3), 1.0, 3.2), [buttress(x, NE) for x in (0.3, 3.3, 6.6)]))
    k.on(7, -NY, 90, lambda: (k.wall(2 * NY, 0, NE, [], ST, "rubble"), k.gable(2 * NY, NE, NR, (), ST, "rubble")))
    k.gable_roof(-3.2, 7, -NY, NY, NE, NR, 0.35, 0.10, SLATE, "#6a675f", 0.03, 0.05, gauge=0.15, w=0.23, thick=0.012, barge=False)
    CY, CE, CR = 2.9, 4.1, 7.9
    k.on(7, -CY, 0, lambda: (side(4.5, "f", CE, (2.2,), 0.85, 2.3, 1.4), buttress(4.2, CE)))
    k.on(11.5, CY, 180, lambda: (side(4.5, "b", CE, (2.2,), 0.85, 2.3, 1.4), buttress(0.3, CE)))
    k.on(11.5, -CY, 90, lambda: (side(2 * CY, "r", CE, (CY,), 2.0, 4.0, 1.4), k.gable(2 * CY, CE, CR, (), ST, "rubble")))
    k.gable_roof(6.9, 11.5, -CY, CY, CE, CR, 0.30, 0.10, SLATE, "#6a675f", 0.02, 0.06, gauge=0.15, w=0.23, thick=0.012, barge=False)
    for x, y, e, r in ((7.05, NY, NE, NR), (11.55, CY, CE, CR)):  # copings and crosses
        for s in (-1, 1):
            k.box((x, s * y / 2, (e + r) / 2 + 0.14), (0.36, math.hypot(y, r - e) + 0.2, 0.13), DR, "stone", 0.03, Matrix.Rotation(-s * math.atan2(r - e, y), 3, "X"))
        k.box((x, 0, r + 0.55), (0.13, 0.14, 0.95), DR, "stone", 0.02)
        k.box((x, 0, r + 0.68), (0.12, 0.60, 0.14), DR, "stone", 0.02)
    # tower
    T, TX, H = 5.0, -8.0, 13.0
    def tower(L, s):
        door = [(1.7, 3.3, 0.0, 2.9)] if s == "f" else []
        k.wall(L, 0, H, door, ST, "rubble", 0.55, (DR, "stone"))
        k.quoin(L, 0, H, DR, 0.70, 0.42, 0.36, 0.035)
        for z in (0.55, 4.9, 9.2, H - 0.15):
            k.block(-0.10, L + 0.10, -0.12, 0, z, z + 0.16, DR, "stone", "Y") if not (door and z < 1) else [k.block(a, b, -0.12, 0, z, z + 0.16, DR, "stone", "Y") for a, b in ((-0.10, 1.7), (3.3, L + 0.10))]
        for x in (1.55, 3.45):  # belfry
            lancet(k, x, 9.8, 0.95, 2.6, color=DR)
            for i in range(9):
                k.quads([[(x - 0.44, -0.08, 9.88 + i * 0.22), (x + 0.44, -0.08, 9.88 + i * 0.22), (x + 0.44, 0.0, 10.04 + i * 0.22), (x - 0.44, 0.0, 10.04 + i * 0.22)]], "#6b6456", "wood")
        if s != "r":
            lancet(k, 2.5, 5.7 if s == "f" else 6.2, 0.7 if s == "f" else 0.9, 1.4 if s == "f" else 2.2, color=DR)
        if s == "f":
            for a, b, e in ((1.38, 1.7, 0.10), (3.3, 3.62, 0.10)):
                k.block(a, b, -e, 0, 0, 2.05, DR, "stone", "Y")
            # pointed head over the door
            c = 1.6
            t = np.linspace(0, math.acos(1 - 0.8 / 1.6), 12)
            right = np.column_stack([2.5 + 0.8 - 1.6 + 1.6 * np.cos(t), 1.52 + 1.6 * np.sin(t) * 0.99])
            left = np.column_stack([5.0 - right[::-1, 0], right[::-1, 1]])
            inn = np.vstack([right, left[1:]])
            out = np.vstack([[(3.62, 1.52)], np.column_stack([2.5 + (right[:, 0] - 2.5) * 1.40, 1.52 + (right[:, 1] - 1.52) * 1.24])[1:], np.column_stack([2.5 + (left[1:, 0] - 2.5) * 1.40, 1.52 + (left[1:, 1] - 1.52) * 1.24])[:-1], [(1.38, 1.52)]])
            k.plate(np.vstack([out, inn[::-1]]), 0.14, DR, "stone", upright((0, -0.05, 0)))
            k.planks(1.7, 2.5, 0.05, 2.9, "#5a4030", y=0.40, light=False)
            k.planks(2.5, 3.3, 0.05, 2.9, "#5a4030", y=0.40, light=False)
            # the clock
            k.lathe([(-0.10, 0.0), (-0.10, 0.68), (-0.06, 0.74), (0.0, 0.76)], (2.5, 0, 8.05), "#20303f", "paint", "Y", 40)
            k.lathe([(-0.112, 0.60), (-0.112, 0.67)][::-1], (2.5, 0, 8.05), "#c9a13f", "steel", "Y", 40)
            for i in range(12):
                a = TAU * i / 12
                k.box((2.5 + 0.53 * math.sin(a), -0.112, 8.05 + 0.53 * math.cos(a)), (0.035, 0.02, 0.13), "#c9a13f", "steel", 0.003, ("Y", math.degrees(a)))
            for a, n in ((62, 0.44), (-58, 0.30)):
                q = math.radians(a)
                k.box((2.5 + math.sin(q) * n / 2, -0.13, 8.05 + math.cos(q) * n / 2), (0.04, 0.015, n), "#d8b45a", "steel", 0.003, ("Y", a))
    k.around(TX, TX + T, -T / 2, T / 2, tower)
    for a in ((TX - 0.12, TX + T + 0.12, -T / 2 - 0.12, -T / 2 + 0.25), (TX - 0.12, TX + T + 0.12, T / 2 - 0.25, T / 2 + 0.12), (TX - 0.12, TX + 0.25, -T / 2, T / 2), (TX + T - 0.25, TX + T + 0.12, -T / 2, T / 2)):
        k.block(*a, H, H + 0.55, ST, "rubble", "z")
    n = 6
    for i in range(n):  # merlons
        t = (i + 0.5) / n
        for x, y, w, d in ((TX + T * t, -T / 2 + 0.06, 0.48, 0.40), (TX + T * t, T / 2 - 0.06, 0.48, 0.40), (TX + 0.06, -T / 2 + T * t, 0.40, 0.48), (TX + T - 0.06, -T / 2 + T * t, 0.40, 0.48)):
            k.box((x, y, H + 0.80), (w, d, 0.55), ST, "stone", 0.03)
            k.box((x, y, H + 1.11), (w + 0.10, d + 0.10, 0.10), DR, "stone", 0.03)
    k.quads([[(TX, -T / 2, H + 0.25), (TX + T, -T / 2, H + 0.25), (TX + T, T / 2, H + 0.25), (TX, T / 2, H + 0.25)]], "#5c5f60", "steel")
    # spire: eight slopes of shakes
    cx, S0, S1, r0 = TX + T / 2, H + 0.3, 22.0, 2.15
    ang = [TAU * (i + 0.5) / 8 for i in range(9)]
    for i in range(8):
        a, b = [np.array([cx + r0 * math.cos(q), r0 * math.sin(q), S0]) for q in ang[i : i + 2]]
        w = np.linalg.norm(b - a)
        mid = (a + b) / 2
        up = np.array([cx, 0, S1]) - mid
        L = np.linalg.norm(up)
        k.tiles(a, (b - a) / w, up / L, w, L, SHAKE, gauge=0.19, w=0.17, thick=0.012, moss=0.03, side=lambda v, w=w, L=L: (w / 2 * v / L, w - w / 2 * v / L))
        k.quads([[a, b, (cx, 0, S1), (cx, 0, S1)]], SHAKE[1], "tile")
        k.tube([a + (0, 0, 0.02), (cx, 0, S1)], 0.035, "#5b5f62", "steel", 6)
    k.lathe([(0, 0.10), (0.25, 0.07), (0.30, 0.16), (0.42, 0.18), (0.54, 0.12), (0.58, 0.03), (1.6, 0.02), (1.62, 0.0)], (cx, 0, S1 - 0.15), "#c9a13f", "steel", "Z", 20)
    k.box((cx, 0, S1 + 1.05), (0.55, 0.035, 0.05), "#c9a13f", "steel", 0.005)
    # porch before the nave
    k.on(-3 + 1.55, -NY, 0, lambda: porch(k, 0, 2.6, 2.1, 2.7, SLATE, "#6a675f"))
    k.on(-3 + 1.55, -NY, 0, lambda: (k.planks(-0.6, 0.6, 0.12, 2.45, "#5a4030", y=-0.05, light=False), k.beam((-0.72, 0.1), (-0.72, 2.6), 0.18, 0.12), k.beam((0.72, 0.1), (0.72, 2.6), 0.18, 0.12), k.beam((-0.85, 2.58), (0.85, 2.58), 0.22, 0.14)))
    k.box((-1.45, -NY - 1.05, 0.06), (2.6, 2.1, 0.12), "#99927f", "stone", 0.03)
    k.box((cx, -T / 2 - 0.35, 0.05), (2.4, 0.9, 0.10), "#99927f", "stone", 0.03)
    k.flags([(-1.45, -NY - 2.2), (-1.45, -NY - 4.2)])
    for x, y, a in ((2.2, -6.4, 6), (4.0, -6.0, -5), (5.7, -6.7, 3), (8.2, -5.6, -7), (9.8, -6.2, 4)):  # old gravestones
        t = np.linspace(0, math.pi, 12)
        o = np.vstack([[(-0.30, 0), (0.30, 0)], np.column_stack([0.30 * np.cos(t), 0.72 + 0.26 * np.sin(t)])])
        k.plate(o, 0.12, shade("#8b8a7e", k.rnd.uniform(0.85, 1.1)), "stone", Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(a), 4, "Y") @ upright((0, 0, 0)), bevel=0.02)
        for i in range(6):
            k.grass(x + k.rnd.normal(0, 0.3), y - 0.12 + k.rnd.normal(0, 0.1), 0, 0.30, ("#6f8a3e", "#7f9446", "#8d8f4c"), 3)
    return k.done("village_chapel", 1.8)


MILL_HUB = 14.0  # height of the axle (m); `SWIM_MODES` turns what stands ahead of `MILL_SAIL`
MILL_SAIL = 5.35


def village_windmill():
    """Dutch tower mill, cap at 16.5 m, sails 21 m across: a tapered brick base with doors, a stage on brackets with its rail, eight tarred
    sides of weatherboard, a thatched boat-shaped cap, a windshaft, four lattice sails with their cloths, a tail pole and winch. The sails
    turn: everything ahead of y = -MILL_SAIL belongs to them and nothing else does."""
    k = Hamlet(33)
    B, A = 6.0, 13.0
    n = 8
    ang = [TAU * (i + 0.5) / n for i in range(n + 1)]
    ring = lambda r, z: np.array([(r * math.cos(a), r * math.sin(a), z) for a in ang[:-1]])
    def flank(i, r0, z0, r1, z1, color, matter):
        a, b = ring(r0, z0)[i], ring(r0, z0)[(i + 1) % n]
        c, d = ring(r1, z1)[(i + 1) % n], ring(r1, z1)[i]
        m = 3
        for j in range(m):
            t0, t1 = j / m, (j + 1) / m
            k.quads([[a + (d - a) * t0, b + (c - b) * t0, b + (c - b) * t1, a + (d - a) * t1]], color, matter)
    for i in range(n):
        flank(i, 4.35, 0, 3.80, B, "#7d4a38", "brick")
        k.tube([ring(4.36, 0)[i], ring(3.81, B)[i]], 0.03, "#6f4032", "brick", 6)
    # weatherboards above, each lapping the one under
    m = 34
    for j in range(m):
        t0, t1 = j / m, (j + 1.12) / m
        r0, r1 = 3.55 + (2.35 - 3.55) * t0 + 0.035, 3.55 + (2.35 - 3.55) * t1
        z0, z1 = B + 0.25 + (A - B - 0.25) * t0, B + 0.25 + (A - B - 0.25) * min(1, t1)
        lo, hi, un = ring(r0, z0), ring(r1, z1), ring(r0 - 0.03, z0)
        for i in range(n):
            q = (i + 1) % n
            c = shade("#39322b", k.rnd.uniform(0.78, 1.28))
            k.quads([[lo[i], lo[q], hi[q], hi[i]], [un[i], un[q], lo[q], lo[i]]], c, "wood")
    for i in range(n):
        k.tube([ring(3.60, B + 0.2)[i], ring(2.40, A)[i]], 0.075, "#e0d9c8", "paint", 6)
    face = lambda i, build, r0, z: k.on(*( (ring(r0, 0)[i - 1] )[:2]), math.degrees(ang[i - 1] + math.pi / 2 + math.pi / n), build)
    front = 6  # the side that looks at -Y
    # doors and windows of the base, on a plane just ahead of the leaning wall
    def door():
        w = 2 * 4.35 * math.sin(math.pi / n)
        c = w / 2
        k.block(c - 0.95, c + 0.95, -0.06, 0.45, 0, 2.95, "#6f4032", "brick")
        k.block(c - 1.05, c + 1.05, -0.12, 0.4, 2.95, 3.10, "#b8ad95", "stone")
        k.planks(c - 0.78, c, 0.05, 2.80, "#2f5a48", y=-0.10, light=False)
        k.planks(c, c + 0.78, 0.05, 2.80, "#2f5a48", y=-0.10, light=False)
        k.box((c, -0.45, 0.05), (2.2, 0.9, 0.10), "#99927f", "stone", 0.03)
        k.lantern(c + 1.3, 0.12, 2.6, 1.2)
    k.on(*ring(4.35, 0)[5][:2], 0, door)
    for i, zc in ((5, 4.2), (3, 2.2), (7, 2.2), (1, 2.2), (3, 4.3), (7, 4.3)):
        r = 4.35 + (3.80 - 4.35) * zc / B
        p, q = ring(r, 0)[i], ring(r, 0)[(i + 1) % n]
        w = np.linalg.norm(q - p)
        k.on(p[0], p[1], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), lambda: (k.block(w / 2 - 0.62, w / 2 + 0.62, -0.05, 0.05, zc - 0.72, zc - 0.62, "#b8ad95", "stone"), k.block(w / 2 - 0.55, w / 2 + 0.55, -0.02, 0.1, zc - 0.62, zc + 0.62, "#efe9da", "paint"), k.casement((w / 2 - 0.50, w / 2 + 0.50, zc - 0.58, zc + 0.58), -0.075, "#efe9da", (2, 4), 2, floor=zc - 1.5)))
    for zc in (8.2, 10.8):
        t = (zc - B) / (A - B)
        r = 3.55 + (2.35 - 3.55) * t + 0.06
        for i in (3, 5, 7, 1):
            p, q = ring(r, 0)[i], ring(r, 0)[(i + 1) % n]
            w = np.linalg.norm(q - p)
            k.on(p[0], p[1], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), lambda: (k.block(w / 2 - 0.42, w / 2 + 0.42, -0.06, 0.25, zc - 0.55, zc + 0.55, "#efe9da", "paint"), k.casement((w / 2 - 0.36, w / 2 + 0.36, zc - 0.50, zc + 0.50), -0.115, "#efe9da", (2, 3), 1, floor=zc - 1.4)))
    # the stage
    R0, R1 = 3.7, 5.15
    for i in range(n):
        a0, a1 = ang[i], ang[i + 1]
        p, q = ring(R0, B)[i], ring(R0, B)[(i + 1) % n]
        P, Q = ring(R1, B)[i], ring(R1, B)[(i + 1) % n]
        d = 12
        for j in range(d):
            t, u = j / d + 0.006, (j + 1) / d - 0.006
            v = [P + (Q - P) * t, P + (Q - P) * u, p + (q - p) * u, p + (q - p) * t]
            k.quads([v, [x - (0, 0, 0.05) for x in v[::-1]]], shade("#8a7b68", k.rnd.uniform(0.8, 1.15)), "wood")
        slat(k, P - (0, 0, 0.12), Q - (0, 0, 0.12), 0.20, 0.10, (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0), "#6d5e4d", "wood")
        for z in (0.55, 1.05):
            k.bar(P + (0, 0, z), Q + (0, 0, z), 0.035, "#e0d9c8", "paint", 6)
        for t in (0, 0.33, 0.67):
            e = P + (Q - P) * t
            f = p + (q - p) * t
            k.box(e + (0, 0, 0.52), (0.08, 0.08, 1.10), "#e0d9c8", "paint", 0.01)
            dr = np.array([math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0])
            slat(k, e - (0, 0, 0.10), f - dr * -0.02 - (0, 0, 1.55), 0.12, 0.12, dr + (0, 0, -1), "#6d5e4d", "wood")
            slat(k, e - (0, 0, 0.14), f - (0, 0, 0.14), 0.14, 0.12, (0, 0, 1), "#6d5e4d", "wood")
    # the cap: a boat of thatch along Y
    nx, ny = 64, 80
    U, V = np.meshgrid(np.linspace(0, math.pi, nx), np.linspace(-1, 1, ny), indexing="ij")
    taper = np.sqrt(np.clip(1 - (np.abs(V) ** 2.6) * 0.62, 0, 1))
    rr = 2.65 * taper
    x = np.cos(U) * rr
    y = V * 3.0
    zt = A - 0.10 + np.sin(U) ** 0.85 * (2.9 * taper ** 1.4 + 0.25) + 0.012 * np.sin(V * 160)
    P = np.stack([x, y, zt], -1).reshape(-1, 3)
    i2 = np.arange(nx * ny).reshape(nx, ny)
    k.add(P, np.stack([i2[:-1, :-1], i2[:-1, 1:], i2[1:, 1:], i2[1:, :-1]], -1).reshape(-1, 4)[:, ::-1], "#ffffff", "cloth")
    from real_kit import srgb
    c = srgb("#7d6a47") * np.clip(0.86 + 0.18 * np.sin(V * 91) + 0.12 * np.sin(V * 223 + 1) + k.rnd.normal(0, 0.06, V.shape), 0.4, 1.3)[..., None]
    k.c[-1] = c.reshape(-1, 3)
    for e, s in ((0, -1), (-1, 1)):  # its boarded ends
        loop = np.stack([x, y, zt], -1)[:, e]
        k.add(np.vstack([loop, [(0, 3.0 * s, A - 0.1)]]), [(i, i + 1, nx) if s > 0 else (i + 1, i, nx) for i in range(nx - 1)], "#2f4a3d", "board")
    k.lathe([(-0.25, 2.62), (0.10, 2.72), (0.14, 2.60)], (0, 0, A), "#e0d9c8", "paint", "Z", 48)
    slat(k, (0, -3.15, A + 1.95), (0, -3.15, A + 0.15), 1.5, 0.06, (0, -1, 0), "#efe9da", "paint")
    words(k, "ANNO 1743", 0.20, "#27413a", upright((0, -3.182, A + 1.62)))
    # windshaft and tail
    k.lathe([(-5.3, 0.30), (-3.0, 0.34)], (0, 0, MILL_HUB), "#4a4038", "wood", "Y", 20)
    for s in (-1, 1):
        k.bar((s * 1.9, 2.6, A + 0.4), (s * 0.12, 5.6, B + 1.0), 0.09, "#6d5e4d", "wood", 8)
        k.bar((s * 2.35, 0.6, A + 0.2), (s * 0.12, 5.55, B + 1.3), 0.07, "#6d5e4d", "wood", 8)
    k.bar((0, 3.0, A + 0.3), (0, 5.75, B + 0.8), 0.14, "#6d5e4d", "wood", 8)
    k.lathe([(-0.06, 0.62), (0.06, 0.62)], (0, 5.45, B + 1.35), "#6d5e4d", "wood", "X", 24)
    for i in range(8):
        a = TAU * i / 8
        k.bar((0, 5.45, B + 1.35), (0, 5.45 + 0.75 * math.cos(a), B + 1.35 + 0.75 * math.sin(a)), 0.025, "#8a7b68", "wood", 5)
    # the sails, all ahead of y = -MILL_SAIL
    Y0 = -MILL_SAIL - 0.35
    k.box((0, Y0, MILL_HUB), (0.62, 0.50, 0.62), "#3a3d40", "cast", 0.05)
    k.dome((0, Y0 - 0.25, MILL_HUB), (0.16, 0.16, 0.12), "#b08a3c", "steel", 16, 5, (0, -1, 0))
    RS = 10.5
    for q in range(4):
        a = math.radians(18 + 90 * q)
        keep = k.at.copy()
        k.at = keep @ Matrix.Translation((0, Y0 + (0.14 if q % 2 else -0.14), MILL_HUB)) @ Matrix.Rotation(a, 4, "Y")
        k.tube([(0, 0, 0), (0, 0, RS * 0.5), (0, 0, RS)], [0.17, 0.13, 0.07], "#8e2f28", "paint", 8)
        x0s, x1s = -0.45, 1.95
        zs = np.arange(1.9, RS - 0.05, 0.42)
        for z in zs:  # sail bars, twisted a little more toward the hub
            t = math.radians(20 - 15 * z / RS)
            k.bar((x0s * math.cos(t), x0s * math.sin(t) * 1.0, z), (x1s * math.cos(t), x1s * math.sin(t) * -1.0, z), 0.022, "#c8bda4", "wood", 5)
        for x in (x0s, 0.62, 1.28, x1s):
            p = [(x * math.cos(math.radians(20 - 15 * z / RS)), (x if x < 0 else -x) * math.sin(math.radians(20 - 15 * z / RS)), z) for z in (zs[0], zs[len(zs) // 2], zs[-1])]
            k.tube(p, 0.024, "#c8bda4", "wood", 5)
        g = 22  # the cloth, bellied by the wind, reefed on two of them
        top = zs[-1] - 0.05 if q % 2 == 0 else zs[-1] * 0.72
        S, W = np.meshgrid(np.linspace(0, 1, g), np.linspace(0, 1, 8), indexing="ij")
        z = zs[0] + 0.05 + (top - zs[0]) * S
        t = np.radians(20 - 15 * z / RS)
        xx = 0.10 + (x1s - 0.12) * W
        belly = -0.045 - 0.05 * np.sin(math.pi * W) * np.abs(np.sin(S * (g - 1) * 0.5 * math.pi)) - 0.05 * np.sin(math.pi * W)
        P = np.stack([xx * np.cos(t), -xx * np.sin(t) + belly, z], -1).reshape(-1, 3)
        i2 = np.arange(g * 8).reshape(g, 8)
        f = np.stack([i2[:-1, :-1], i2[:-1, 1:], i2[1:, 1:], i2[1:, :-1]], -1).reshape(-1, 4)
        k.add(P, f, "#d8cdb4", "cloth")
        k.add(P + (0, 0.012, 0), f[:, ::-1], "#cabfa6", "cloth")
        k.at = keep
    # at the foot: sacks, a millstone, grass
    k.lathe([(-0.14, 0.12), (-0.14, 0.62), (0.14, 0.62), (0.14, 0.12)], (-2.6, -4.75, 0.62), "#8f8a80", "stone", "Y", 32)
    for x, y, z in ((2.3, -4.9, 0.0), (2.95, -4.75, 0.0), (2.6, -4.8, 0.42)):
        k.put(k.solid(lambda P, c=np.array([x, y, z + 0.24]): np.linalg.norm((P - c) / (0.36, 0.24, 0.25), axis=1) * 0.25 - 0.25 + 0.012 * np.sin(P[:, 0] * 19) * np.sin(P[:, 2] * 15), (x - 0.5, y - 0.4, z - 0.1), (x + 0.5, y + 0.4, z + 0.6), 0.035), "#b7a47c", "cloth")
    for i in range(70):
        a = TAU * k.rnd.random()
        k.grass(4.45 * math.cos(a), 4.45 * math.sin(a), 0, 0.42, ("#6f8a3e", "#7f9446", "#8d8f4c"), 3)
    return k.done("village_windmill", 1.8)


def village_well():
    """Village well, 2.3 m across, 3.2 m high: a ring of real stones under dressed copes, oak posts and braces, a windlass with its rope and
    crank, a staved bucket on the kerb, a roof of split shakes, ferns and flags around."""
    k = Hamlet(41)
    z = 0.0
    j = 0
    while z < 0.80:
        h = 0.18 + k.rnd.uniform(-0.02, 0.02)
        n = 17
        for i in range(n):
            a = TAU * (i + 0.5 * (j % 2) + k.rnd.uniform(-0.08, 0.08)) / n
            keep = k.at.copy()
            k.at = keep @ Matrix.Rotation(a, 4, "Z")
            stone(k, 0, 0.86, z + h / 2, TAU * 0.90 / n * k.rnd.uniform(0.94, 1.04), 0.30, h * 1.02, shade("#938c7d" if k.rnd.random() < 0.8 else "#7b8062", k.rnd.uniform(0.78, 1.14)))
            k.at = keep
        z += h
        j += 1
    for i in range(12):
        a0, a1 = TAU * i / 12 + 0.012, TAU * (i + 1) / 12 - 0.012
        t = np.linspace(a0, a1, 5)
        o = np.vstack([np.column_stack([1.10 * np.cos(t), 1.10 * np.sin(t)]), np.column_stack([0.66 * np.cos(t), 0.66 * np.sin(t)])[::-1]])
        k.plate(o, 0.13, shade("#a69e8c", k.rnd.uniform(0.86, 1.1)), "stone", Matrix.Translation((0, 0, z + 0.065 + k.rnd.normal(0, 0.004))), bevel=0.022)
    top = z + 0.13
    k.lathe([(top - 0.1, 0.68), (0.25, 0.68)], (0, 0, 0), "#4a463c", "rubble", "Z", 40, True)
    k.lathe([(0.25, 0.68), (0.25, 0.0)], (0, 0, 0), "#1d2b2b", "water", "Z", 40)
    for s in (-1, 1):
        k.box((s * 0.90, 0, top + 0.80), (0.15, 0.15, 1.60), "#5a4a3a", "wood", 0.015)
        for e in (-1, 1):
            slat(k, (s * 0.90, e * 0.05, top + 0.85), (s * 0.90, e * 0.62, top + 1.52), 0.10, 0.08, (s, 0, 0), "#5a4a3a", "wood")
            slat(k, (s * 0.90, e * 0.95, top + 1.36), (s * 0.90, 0, top + 2.10), 0.13, 0.09, (s, 0, 0), "#5a4a3a", "wood")
        k.box((s * 0.90, 0, top + 1.52), (0.12, 1.50, 0.13), "#5a4a3a", "wood", 0.012)
        slat(k, (s * 0.88, 0, top + 1.35), (s * 0.35, 0, top + 2.02), 0.10, 0.08, (0, -1, 0), "#5a4a3a", "wood")
    k.box((0, 0, top + 2.05), (2.3, 0.10, 0.14), "#5a4a3a", "wood", 0.012)
    L = math.hypot(1.02, 0.80)
    for s in (1, -1):
        up = np.array([0, s * 1.02, 0.80]) / L
        k.tiles((-1.18 * s, -s * 1.02, top + 1.34), (s, 0, 0), up, 2.36, L, SHAKE, gauge=0.15, w=0.13, thick=0.016, moss=0.16, sag=0.03, wobble=2.2)
        q = [(-1.18 * s, -s * 1.02, top + 1.33), (1.18 * s, -s * 1.02, top + 1.33), (1.18 * s, 0, top + 2.12), (-1.18 * s, 0, top + 2.12)]
        k.quads([q, [(a, b, c - 0.03) for a, b, c in q[::-1]]], "#5a4c3c", "board")
        slat(k, (-1.2, -s * 0.06, top + 2.165), (1.2, -s * 0.06, top + 2.165), 0.17, 0.025, (0, -s * 0.6, 1), "#6d6152", "wood")
    # the windlass
    zc = top + 0.78
    k.lathe([(-0.80, 0.11), (0.80, 0.11)], (0, 0, zc), "#75614a", "wood", "X", 16)
    t = np.linspace(0, TAU * 11, 240)
    k.tube(np.column_stack([-0.28 + 0.045 * t / TAU, 0.128 * np.cos(t), zc + 0.128 * np.sin(t)]), 0.018, "#b09a6c", "cloth", 6)
    k.tube([(0.22, 0.128, zc), (0.22, 0.14, zc - 0.4), (0.24, 0.10, zc - 0.62)], 0.018, "#b09a6c", "cloth", 6)
    k.tube([(0.80, 0, zc), (1.12, 0, zc), (1.13, 0, zc - 0.30), (1.13, 0, zc - 0.32), (1.38, 0, zc - 0.32)], 0.018, IRON, "cast", 8)
    k.lathe([(0, 0.030), (0.18, 0.026)], (1.20, 0, zc - 0.32), "#8a7355", "wood", "X", 10)

    def bucket(x, y, z, r=0.15, h=0.27):
        for i in range(14):
            a0, a1 = TAU * i / 14 + 0.015, TAU * (i + 1) / 14 - 0.015
            v = [(x + q * math.cos(a), y + q * math.sin(a), zz) for q, zz in ((r * 0.84, z), (r, z + h)) for a in (a0, a1)]
            k.add(v, [(0, 1, 3, 2), (2, 3, 1, 0)], shade("#7d6146", k.rnd.uniform(0.8, 1.15)), "wood")
        for q, f in ((0.05, 0.875), (0.21, 0.975)):
            k.lathe([(z + q - 0.012, r * f + 0.004), (z + q + 0.012, r * f + 0.008)], (x, y, 0), "#4a4d50", "cast", "Z", 24)
        k.lathe([(z + h * 0.7, r * 0.93), (z + h * 0.7, 0)], (x, y, 0), "#24393b", "water", "Z", 18)
        t = np.linspace(0, math.pi, 15)
        k.tube(np.column_stack([x + r * np.cos(t), np.full(15, y), z + h - 0.02 + r * 1.15 * np.sin(t)]), 0.007, IRON, "cast", 6)
    bucket(0.24, 0.10, zc - 1.06)
    bucket(-0.42, -0.88, top)
    for i in range(16):
        a = TAU * i / 16 + k.rnd.normal(0, 0.05)
        for r in (1.42, 1.92):
            if k.rnd.random() < 0.88:
                stone(k, r * math.cos(a + r), r * math.sin(a + r), 0.01, 0.50, 0.48, 0.07, shade("#968f80", k.rnd.uniform(0.84, 1.1)), 0.12)
    for i in range(14):
        a = TAU * k.rnd.random()
        k.clump((1.12 * math.cos(a), 1.12 * math.sin(a), 0.12), (0.16, 0.16, 0.16), 16, 0.18, ("#4d6b2f", "#5f7c38", "#6d8a48"), "broad", -0.3)
    for i in range(40):
        a = TAU * k.rnd.random()
        k.grass(1.15 * math.cos(a), 1.15 * math.sin(a), 0, 0.30, ("#6f8a3e", "#7f9446", "#8d8f4c"), 3)
    k.on(-0.8, -0.98, 0, lambda: k.climber([(-0.05, 0), (0.0, 0.5), (0.18, 0.95), (0.55, 1.0)], 0.16, n=120, y=0.0))
    return k.done("village_well", 0.6)


MODELS = {n: f for n, f in globals().items() if n.startswith("village_") and callable(f)}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
