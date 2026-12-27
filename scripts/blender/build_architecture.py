"""Build contemporary buildings and houses headlessly with Blender (bpy 5), in the manner of architects' pictures.

    ~/.venvs/bpy/bin/python scripts/blender/build_architecture.py [--out apps/web/public/models] [--only arch_rowhouse]

The owner's reference pictures (architectural visualisations, not in the repository) were read for what makes such a picture
true: volumes that slide over one another and throw deep shade, two or three honest materials side by side (raw concrete,
wood battens, black metal, brick), large panes set back in thin black frames with a lived-in room behind them, balconies with
their glass, planting at the foot. Every building here is an original composition with those means; none is a copy of one of them.
Real metres, front to -Y. Panes carry their rooms (`arch_kit.py`), the app draws the inside.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import build_models as bm  # noqa: E402
import numpy as np  # noqa: E402
from arch_kit import BLACK, BRONZE, HOME, TOWER, WHITE, Arch  # noqa: E402

CONCRETE, WOOD, DARKWOOD, STONE = "#b9b5ad", "#a8784e", "#5c4634", "#a3937c"


def done(k: Arch, name: str, reach: float = 2.2, hollow: float = 0.62):
    return k.finish(name, hollow=hollow, reach=reach, rays=24, ground=True)


def arch_rowhouse():
    """Four town houses under one line: concrete boxes that slide over a ground floor of wooden battens, garages, tall panes."""
    k = Arch(3)
    L, D, H1, H2 = 24.0, 12.0, 3.1, 6.6

    def house(x, flip):
        def front():
            # the ground floor: battens, a hall with its glass, a garage
            hall, garage = (0.55, 2.45, 0.12, 2.9), (3.0, 5.55, 0.02, 2.45)
            k.wall(6, 0, H1, [hall, garage], WOOD, "batten", 0.32, (DARKWOOD, "wood"))
            k.window(*hall, y=0.32, cols=2, floor=0.05, high=3.0)
            k.garage(*garage, "#9a6c45", y=0.32)
            k.block(0.0, 6, -0.02, 0.02, -0.1, 0.12, "#4c4a47", "stone", "Y")

        def box():  # the concrete box above, pushed forward
            w = 3.9
            hole = (0.55, w - 0.35, H1 + 0.55, H2 - 0.45)
            k.wall(w, H1, H2 + 0.75, [hole], CONCRETE, "stone", 0.45)
            k.window(*hole, y=0.45, cols=2, floor=H1 + 0.15, high=3.2, bars=[0.0], sill="#8f8c86")
            for z in (H1 + 1.9, H2 + 0.1):  # casting joints and the holes of the ties
                k.block(0, w, -0.004, 0.0, z, z + 0.012, "#7e7b75", "stone", "Y")
            for px in (0.28, w - 0.18):
                for z in (H1 + 0.9, H1 + 2.5, H2 + 0.4):
                    k.lathe([(-0.006, 0.0), (-0.006, 0.022), (0.004, 0.022)], (px, 0, z), "#6d6a65", "stone", "Y", 10)

        def slot():  # between two boxes: battens and a narrow window
            hole = (0.25, 0.95, H1 + 0.35, H2 - 0.35)
            k.wall(2.1, H1, H2 + 0.1, [hole], WOOD, "batten", 0.2, (DARKWOOD, "wood"))
            k.window(*hole, y=0.2, floor=H1 + 0.15, high=3.2, bars=[0.3])

        k.on(x, 0.9, 0, front)
        k.on(x + 0.15, -0.55, 0, box)
        k.on(x + 4.05 - 0.0, 0.55, 0, slot)
        # the box's flanks, belly and top
        z1 = H2 + 0.75
        k.quads([[(x + 0.15, 0.9, H1), (x + 0.15, -0.55, H1), (x + 0.15, -0.55, z1), (x + 0.15, 0.9, z1)], [(x + 4.05, -0.55, H1), (x + 4.05, 0.9, H1), (x + 4.05, 0.9, z1), (x + 4.05, -0.55, z1)]], CONCRETE, "stone")
        k.quads([[(x + 0.15, 0.95, H1), (x + 4.05, 0.95, H1), (x + 4.05, -0.55, H1), (x + 0.15, -0.55, H1)]], "#8c8983", "stone")
        k.quads([[(x + 4.05, 0.95, H1), (x + 6.15, 0.95, H1), (x + 6.15, 0.55, H1), (x + 4.05, 0.55, H1)]], DARKWOOD, "wood")
        k.roof(x + 0.15, x + 4.05, -0.55, 6.0, H2 + 0.45, 0.32, 0.22, CONCRETE, units=1)
        for s in (0.9, 5.7):  # lamps by the door
            k.box((x + s * 0.5 + 0.02, 0.86, 2.2), (0.08, 0.10, 0.26), "#ffd9a0", "lamp", 0.01)
        k.paving(x + 2.75, x + 5.75, -3.6, 0.9, 0.03, "#b0ada6", 1.5)
        k.paving(x + 0.7, x + 2.3, -3.6, 0.9, 0.05, "#97948d", 0.8)
        k.bed(x + 0.05, x + 0.65, -3.4, 0.8, 0.0, 6)
        k.bed(x + 2.3, x + 2.72, -3.4, 0.8, 0.0, 5)
        k.bed(x + 5.78, x + 6.0, -3.4, 0.8, 0.0, 3)

    for i in range(4):
        house(i * 6.0 - L / 2, i % 2)
    k.tree(-L / 2 + 0.45, -2.6, 0, 6.2, 1.7)
    k.tree(5.95, -2.8, 0, 5.8, 1.6)
    # the back and the sides
    def rear():
        holes = [h for i in range(4) for h in ((i * 6 + 0.7, i * 6 + 4.2, 0.1, 2.75), (i * 6 + 0.9, i * 6 + 2.6, H1 + 0.9, H2 - 0.5), (i * 6 + 3.5, i * 6 + 5.2, H1 + 0.9, H2 - 0.5))]
        k.wall(L, 0, H2 + 0.45, holes, CONCRETE, "stone", 0.25)
        for h in holes:
            k.window(*h, y=0.25, cols=3 if h[1] - h[0] > 3 else 1, floor=0 if h[2] < 1 else H1 + 0.1)

    k.on(L / 2, D, 180, rear)
    for x, t, y in ((-L / 2, -90, D), (L / 2, 90, 0.9)):
        def flank(t=t):
            w = D - 0.9
            hole = (4.0, 5.2, H1 + 0.6, H2 - 0.5)
            k.wall(w, 0, H2 + 0.45, [hole], CONCRETE, "stone", 0.25)
            k.window(*hole, floor=H1 + 0.1)
            k.pipe_down(0.4, -0.06, 0, H2)
        k.on(x, y, t, flank)
    k.roof(-L / 2, L / 2, 0.9, D, H2 + 0.1, 0.35, 0.22, CONCRETE, units=4, sun=10)
    return done(k, "arch_rowhouse")


def arch_timber_block():
    """A block of offices and flats: a black ribbed ground floor with shops, two storeys of wood in a deep grid, and stepped volumes
    of wood and black metal above, balconies of wire mesh cut in the corner."""
    k = Arch(7)
    W2, D2, S = 10.0, 9.0, 3.3
    z1, z2, z3 = 4.2, 4.2 + 2 * 3.5, 4.2 + 2 * 3.5 + 3 * S
    PINE, RIB = "#c08a55", "#2e3032"

    def shops(length, door):
        def f():
            n = round(length / 4)
            b = length / n
            holes = [(i * b + 0.45, (i + 1) * b - 0.45, 0.15 if i != door else 0.02, z1 - 0.75) for i in range(n)]
            k.wall(length, 0, z1, holes, RIB, "batten", 0.55, (RIB, "paint"))
            for i, h in enumerate(holes):
                k.window(*h, y=0.55, cols=3, floor=0, high=4.0, rooms=1, bars=[0.76], glass="#1c2124")
                if i == door:
                    k.block(h[0] - 0.1, h[1] + 0.1, -1.1, 0.1, z1 - 0.85, z1 - 0.72, RIB, "paint")
                    k.block(h[0] + 0.6, h[1] - 0.6, 0.5, 0.56, z1 - 1.3, z1 - 1.0, "#fff0d4", "lamp")
        return f

    def grid(length):
        def f():
            n = round(length / 4)
            b = length / n
            for s in range(2):
                z = z1 + s * 3.5
                holes = [(i * b + 0.42, (i + 1) * b - 0.42, z + 0.95, z + 3.2) for i in range(n)]
                k.wall(length, z, z + 3.5, holes, PINE, "board", 0.18, (RIB, "paint"))
                for i in range(n):
                    a, e = holes[i][0], holes[i][1]
                    m = (a + e) / 2
                    k.wall(e - a, z + 0.95, z + 3.2, [(a + 0.12, m - 0.14, z + 1.0, z + 3.1), (m + 0.14, e - 0.12, z + 1.0, z + 3.1)], RIB, "batten", 0.22, (RIB, "paint"), x0=a, y=0.18)
                    for h in ((a + 0.12, m - 0.14), (m + 0.14, e - 0.12)):
                        k.window(h[0], h[1], z + 1.0, z + 3.1, y=0.4, floor=z + 0.1, high=3.4, bars=[], glass="#20272b")
            for i in range(n + 1):  # the posts of the grid, proud of the bands
                x = min(max(i * b, 0.16), length - 0.16)
                k.block(x - 0.16, x + 0.16, -0.16, 0.0, z1 + 0.02, z2, "#b57f4b", "wood", "Y")
            k.block(0, length, -0.08, 0.0, z1 + 3.42, z1 + 3.5, "#8a5f38", "wood", "Y")
        return f

    for x, y, t, length, door in ((-W2, -D2, 0, 2 * W2, 2), (W2, -D2, 90, 2 * D2, 1), (W2, D2, 180, 2 * W2, 3), (-W2, D2, -90, 2 * D2, 2)):
        k.on(x, y, t, shops(length, door))
        k.on(x, y, t, grid(length))
    k.block(-W2 - 0.02, W2 + 0.02, -D2 - 0.02, D2 + 0.02, z1 - 0.06, z1 + 0.04, "#7a5533", "wood")
    k.roof(-W2, W2, -D2, D2, z2, 0.4, 0.3, PINE, matter="board", units=0)

    def flats(length, floors, color, matter, frame=RIB, skip=()):
        def f():
            n = round(length / 3)
            b = length / n
            holes = [(i * b + 0.75 + 0.35 * ((i + s) % 2), i * b + 1.95 + 0.35 * ((i + s) % 2), z2 + s * S + 0.55, z2 + s * S + 2.75) for s in range(floors) for i in range(n) if (i, s) not in skip]
            k.wall(length, z2, z2 + floors * S + 0.3, holes, color, matter, 0.24, (RIB, "paint"))
            for h in holes:
                s = int((h[2] - z2) // S)
                k.window(*h, y=0.24, floor=z2 + s * S + 0.1, bars=[0.24], frame=frame)
            for s in range(1, floors + 1):
                k.block(0, length, -0.02, 0, z2 + s * S - 0.03, z2 + s * S + 0.02, "#6f4a2a" if matter == "board" else "#1f2123", "paint", "Y")
        return f

    # the wooden corner tower, with a notch of balconies on the corner of the street
    for x, y, t, length in ((-4.0, -D2, 0, 10.6), (W2, -D2 + 3.2, 90, 7.8), (W2, 2.0, 180, 14.0), (-4.0, 2.0, -90, 11.0)):
        k.on(x, y, t, flats(length, 3, PINE, "board"))
    for s in range(3):  # the notch: a deep balcony on two sides
        z = z2 + s * S
        k.block(6.6, W2 + 0.35, -D2 - 0.35, -D2 + 3.2, z - 0.24 if s else z, z, "#6c6d6d", "stone")
        k.rail([(6.6, -D2 - 0.35), (W2 + 0.35, -D2 - 0.35), (W2 + 0.35, -D2 + 3.2)], z, "mesh", RIB, 1.1)

        def inner(z=z):
            k.wall(3.4, z, z + S, [(0.3, 2.9, z + 0.05, z + 2.6)], RIB, "batten", 0.15)
            k.window(0.3, 2.9, z + 0.05, z + 2.6, y=0.15, cols=2, floor=z)
        k.on(6.6, -D2 + 3.2, 0, inner)
        k.on(6.6, -D2, 90, lambda z=z: k.wall(3.2, z, z + S, [], RIB, "batten"))
    k.bar((W2 + 0.25, -D2 - 0.25, z2), (W2 + 0.25, -D2 - 0.25, z3 + 0.6), 0.03, RIB, "steel")
    k.block(6.4, W2 + 0.5, -D2 - 0.5, -D2 - 0.2, z3 + 0.35, z3 + 0.6, RIB, "paint")
    k.block(6.6, W2, -D2, -D2 + 3.2, z3, z3 + 0.3, RIB, "paint")
    k.roof(-4.0, W2, -D2, 2.0, z3 + 0.0, 0.5, 0.25, "#3a3c3e", matter="paint", units=2)
    # the black volume behind, one storey higher, and a low one
    for x, y, t, length in ((-W2 + 1.5, 2.0, 0, 9.0), (-0.5, 2.0, 90, 6.4), (-0.5, 8.4, 180, 9.0), (-W2 + 1.5, 8.4, -90, 6.4)):
        k.on(x, y, t, flats(length, 4, "#3c3e40", "batten"))
    k.roof(-W2 + 1.5, -0.5, 2.0, 8.4, z2 + 4 * S, 0.5, 0.25, "#3a3c3e", matter="paint", units=2)
    # the terrace of the second roof, planted
    k.rail([(-W2 + 0.5, -D2 + 0.6), (-4.4, -D2 + 0.6)], z2 + 0.4, "glass", RIB)
    for i in range(7):
        k.shrub(-W2 + 1.0 + i * 0.75, -D2 + 1.5, z2 + 0.1, 0.45, 0.9)
    k.tree(-W2 + 2.2, -D2 + 3.0, z2, 3.6, 1.2, leaves=500)
    # the street: benches and paving
    k.paving(-W2 - 1.0, W2 + 1.0, -D2 - 2.4, -D2, 0.04, "#aaa69e", 1.0)
    for x in (-6.0, -1.0, 4.0):
        for j in range(5):
            k.box((x, -D2 - 1.75 + j * 0.10, 0.48), (1.8, 0.085, 0.045), "#a8784e", "wood", 0.01)
        for sx in (-0.7, 0.7):
            k.box((x + sx, -D2 - 1.55, 0.25), (0.06, 0.45, 0.42), RIB, "cast", 0.01)
    return done(k, "arch_timber_block")


def arch_brick_lofts():
    """Lofts of yellow brick and grey boards on a street corner: brick piers between deep balconies, and a set-back attic of
    boards whose five square panes look over the town."""
    k = Arch(11)
    BRICK, BOARD, B, S = "#a98c5e", "#8f7f68", 4.6, 3.2
    n = 4
    W2, D = n * B / 2, 11.0

    def front():
        for i in range(n):
            x = i * B
            for s in range(3):
                z = s * S
                hole = (x + 0.45, x + B - 0.45, z + 0.12, z + 2.7)
                k.wall(B, z, z + S, [hole], BOARD if s else "#6f6250", "batten", 0.25, x0=x, y=2.0)
                k.window(*hole, y=2.25, cols=3, floor=z + 0.05)
                if s:
                    k.balcony(x + 0.17, x + B - 0.17, z + 0.05, 1.9, "glass" if (i + s) % 3 else "bars", "#8b8984", BLACK, y=2.0, sides=False, soffit="#7c5f42")
                if (i + s) % 2 and s:
                    k.shrub(x + 0.8, 0.6, z + 0.05, 0.3, 1.1)
                    k.box((x + 0.8, 0.6, z + 0.25), (0.5, 0.5, 0.42), "#55514b", "stone", 0.02)
        for i in range(n + 1):  # the piers of brick
            x = i * B
            k.block(x - 0.17, x + 0.17, -0.05, 2.02, 0, 3 * S + (0.9 if i % 2 else 0.4), BRICK, "brick", "z")
            for s in range(1, 4):
                k.block(x - 0.05, x + 0.05, -0.11, -0.05, 0, 3 * S, BLACK, "steel", "Yz")
        for s in range(1, 4):  # the steel beam that carries the balconies
            k.block(0, n * B, -0.07, 0.03, s * S - 0.22, s * S - 0.04, BLACK, "paint")

    k.on(-W2, -D / 2, 0, front)
    # the head of the building, all brick, on the corner
    def head():
        holes = [(0.7, 2.1, z + 0.5, z + 2.5) for z in (0, S, 2 * S)] + [(3.3, 5.6, z + 0.5, z + 2.5) for z in (0, S, 2 * S)] + [(7.6, 8.4, z + 0.5, z + 2.5) for z in (0, S, 2 * S)]
        k.wall(D, 0, 3 * S + 0.4, holes, BRICK, "brick", 0.3, ("#6b6356", "stone"))
        for h in holes:
            k.window(*h, y=0.3, cols=2 if h[1] - h[0] > 2 else 1, floor=(h[2] // S) * S + 0.05, sill="#8f8a80")
            if h[1] - h[0] > 2:  # louvred shutters, half drawn
                for z in np.arange(h[2] + 0.05, h[3] - 0.05, 0.13):
                    k.box((h[0] + 0.62, -0.04, z), (1.15, 0.05, 0.075), BLACK, "paint", 0.004, ("X", 35))
        k.pipe_down(6.6, -0.07, 0, 3 * S)

    k.on(W2, -D / 2, 90, head)
    k.on(-W2, D / 2, -90, lambda: k.wall(D, 0, 3 * S + 0.4, [], BRICK, "brick"))

    def back():
        holes = [(i * B + a, i * B + a + 1.3, z + 0.8, z + 2.5) for i in range(n) for a in (0.7, 2.7) for z in (0, S, 2 * S)]
        k.wall(n * B, 0, 3 * S + 0.4, holes, BRICK, "brick", 0.25)
        for h in holes:
            k.window(*h, y=0.25, floor=(h[2] // S) * S + 0.05, sill="#8f8a80")

    k.on(W2, D / 2, 180, back)
    z = 3 * S
    k.paving(-W2, W2, -D / 2 + 2.0, D / 2, z + 0.02, "#938f86", 1.2)
    k.quads([[(-W2, -D / 2, z - 0.02), (W2, -D / 2, z - 0.02), (W2, -D / 2 + 2, z - 0.02), (-W2, -D / 2 + 2, z - 0.02)]], "#938f86", "stone")
    k.rail([(-W2 + 0.2, -D / 2 + 0.1), (W2 - 0.1, -D / 2 + 0.1), (W2 - 0.1, -D / 2 + 3.2)], z, "glass", BLACK)
    # the attic
    a0, a1, y0, y1, H = -W2 + 0.4, W2 - 1.4, -D / 2 + 3.0, D / 2 - 0.4, 4.6

    def attic():
        L = a1 - a0
        b = L / 5
        holes = [(i * b + 0.35, (i + 1) * b - 0.35, z + 0.7, z + 3.7) for i in range(5)]
        k.wall(L, z, z + H, holes, BOARD, "batten", 0.4, ("#4a4a48", "paint"))
        for h in holes:
            k.window(*h, y=0.4, floor=z + 0.1, high=4.2, frame="#d9d7d2", wide=0.07)

    def attic_end():
        L = y1 - y0
        holes = [(L - 2.6, L - 0.5, z + 0.5, z + 3.9)]
        k.wall(L, z, z + H, holes, BOARD, "batten", 0.3)
        k.window(*holes[0], y=0.3, cols=2, bars=[0.45], floor=z)

    k.on(a0, y0, 0, attic)
    k.on(a1, y0, 90, attic_end)
    k.on(a1, y1, 180, lambda: k.wall(a1 - a0, z, z + H, [], BOARD, "batten"))
    k.on(a0, y1, -90, attic_end)
    k.roof(a0, a1, y0, y1, z + H - 0.35, 0.36, 0.2, "#6d665b", "#6b6a66", "paint", units=2, sun=12)
    for i in range(3):
        k.shrub(a1 + 0.7, y0 + 1 + i * 2.2, z, 0.4, 1.2)
    k.bed(-W2, W2 + 0.9, -D / 2 - 1.2, -D / 2 - 0.15, 0, 34)
    k.bed(W2 + 0.1, W2 + 1.1, -D / 2, D / 2, 0, 18)
    for x, y in ((-6.5, -D / 2 - 1.0), (-1.4, -D / 2 - 1.0), (3.6, -D / 2 - 1.0), (W2 + 0.9, -2.0), (W2 + 0.9, 3.4)):
        k.tree(x, y, 0, 5.2, 1.15, leaves=900, bare=0.22)
    return done(k, "arch_brick_lofts")


def arch_copper_block():
    """Offices in a coat of rust-red metal: tall narrow panes that shift from storey to storey between folded, pierced sheets, over a
    glazed hall two storeys high."""
    k = Arch(13)
    L, D, S, Z0, N = 20.0, 16.0, 3.6, 7.2, 5
    RED, DEEP = "#8f4634", "#5d2c22"

    def face(length, seed):
        def f():
            rnd = np.random.default_rng(seed)
            b = 1.0
            n = int(length / b)
            for s in range(N):
                z, i, holes = Z0 + s * S, 0, []
                while i < n:
                    w = int(rnd.integers(1, 3))
                    if i + w <= n and rnd.random() < 0.56:
                        t = 0.0 if rnd.random() < 0.5 else 0.7
                        holes.append((i * b + 0.12, (i + w) * b - 0.12, z + 0.35 + t * 0.4, z + S - 0.25 - (0.7 - t) * 0.4))
                        i += w
                    else:
                        i += w
                k.wall(length, z, z + S, holes, DEEP, "paint", 0.34, (DEEP, "paint"))
                for h in holes:
                    k.window(*h, y=0.34, floor=z + 0.1, high=S - 0.2, frame=DEEP, glass="#33454f", bars=[] if h[1] - h[0] < 1.2 else [0.28])
                taken = [(h[0] - 0.12, h[1] + 0.12, h[2], h[3]) for h in holes]
                x = 0.0
                while x < length - 0.01:  # the folded sheets: blades of three depths, stopped at the panes
                    m, dp = x + 0.1, (0.05, 0.13, 0.22)[int(rnd.integers(3))]
                    near = [t for t in taken if t[0] < m < t[1]]
                    spans = [(z, z + S)] if not near else [(z, near[0][2] - 0.02), (near[0][3] + 0.02, z + S)]
                    for lo, hi in spans:
                        if hi - lo > 0.05:
                            k.block(x + 0.015, x + 0.13, -dp, 0, lo + 0.015, hi - 0.015, RED, "paint", "Y")
                    x += 0.2
        return f

    def hall(length):
        def f():
            n = round(length / 2.5)
            b = length / n
            for i in range(n):
                k.window(i * b, (i + 1) * b, 0.1, Z0 - 0.5, y=0.6, cols=2, bars=[0.22, 0.5, 0.76], floor=0, high=6.8, glass=BRONZE, frame=DEEP, rooms=1)
            for i in range(0, n + 1, 2):
                k.block(max(0, i * b - 0.2), min(length, i * b + 0.2), 0.0, 0.5, 0, Z0, "#5c5a57", "stone", "z")
            k.block(0, length, -0.1, 0.62, Z0 - 0.55, Z0, DEEP, "paint")
        return f

    for j, (x, y, t, length) in enumerate(((-L / 2, -D / 2, 0, L), (L / 2, -D / 2, 90, D), (L / 2, D / 2, 180, L), (-L / 2, D / 2, -90, D))):
        k.on(x, y, t, hall(length))
        k.on(x, y, t, face(length, 20 + j))
    k.quads([[(-L / 2, D / 2, Z0 - 0.56), (L / 2, D / 2, Z0 - 0.56), (L / 2, -D / 2, Z0 - 0.56), (-L / 2, -D / 2, Z0 - 0.56)]], "#b9b2a6", "paint")
    k.roof(-L / 2, L / 2, -D / 2, D / 2, Z0 + N * S, 0.9, 0.3, RED, matter="paint", units=4)
    k.paving(-L / 2 - 1, L / 2 + 1, -D / 2 - 2.6, -D / 2 + 0.6, 0.05, "#a7a39b", 1.0)
    for i in range(16):  # tall grasses along the pavement
        k.grass(-L / 2 + i * 1.3, -D / 2 - 2.3, 0.05, 1.0, n=7)
    for x in (-5.5, 0.5, 6.5):  # stalls of a market
        k.box((x, -D / 2 - 0.9, 0.78), (1.9, 0.75, 0.06), "#a8784e", "wood", 0.01)
        for sx in (-0.8, 0.8):
            k.box((x + sx, -D / 2 - 0.9, 0.4), (0.06, 0.6, 0.72), "#7a5a3c", "wood", 0.006)
        for i in range(4):
            k.box((x - 0.68 + i * 0.45, -D / 2 - 0.9, 0.90), (0.40, 0.55, 0.18), "#8a6a45", "wood", 0.01)
            for j in range(7):
                k.dome((x - 0.80 + i * 0.45 + 0.12 * (j % 3), -D / 2 - 1.08 + 0.13 * (j // 3) + 0.05, 0.96), (0.055, 0.055, 0.06), ("#c2422a", "#d9912b", "#5f8a35", "#c9b23c")[i], "plain", 8, 4)
    return done(k, "arch_copper_block")


def _corner(k, W2, D2, r=0.0):
    """The four streets of a block: (x, y, turn, length)."""
    return ((-W2, -D2, 0, 2 * W2), (W2, -D2, 90, 2 * D2), (W2, D2, 180, 2 * W2), (-W2, D2, -90, 2 * D2))


def arch_glass_corner():
    """A glass box of six storeys standing on a glazed hall, held between two shoulders of orange brick; a thin black canopy goes round."""
    k = Arch(17)
    W2, D2, S, Z0, N = 11.0, 9.0, 3.8, 5.6, 6
    BRICK = "#b5764a"

    def curtain(length, z0, n_st, st, glass, bay=1.5, dark=False):
        def f():
            n = round(length / bay)
            b = length / n
            for s in range(n_st):
                z = z0 + s * st
                k.block(0, length, 0.02, 0.10, z, z + 0.42, "#8fa1ad" if not dark else BLACK, "paint", "Yz")
                k.pane_flat([(0, 0.06, z + 0.42), (length, 0.06, z + 0.42), (length, 0.06, z + st), (0, 0.06, z + st)], glass, max(1, round(length / 5)), 0.12, 1.0, 0.0, n)
                k.block(0, length, -0.03, 0.05, z + 0.42, z + 0.47, "#5b6a74", "steel", "Y")
                k.block(0, length, -0.03, 0.05, z - 0.02, z + 0.03, "#5b6a74", "steel", "Y")
                k.block(0, length, -0.02, 0.05, z + st * 0.72, z + st * 0.72 + 0.035, "#5b6a74", "steel", "Y")
            for i in range(n + 1):
                x = min(max(i * b, 0.03), length - 0.03)
                k.block(x - 0.03, x + 0.03, -0.09, 0.05, z0, z0 + n_st * st, "#66757f", "steel", "Yz")
        return f

    for x, y, t, length in _corner(k, W2, D2):
        k.on(x, y, t, curtain(length, Z0, N, S, "#5f8bab"))
        k.on(x, y, t, lambda length=length: k.on(0.8, 1.2, 0, curtain(length - 1.6, 0.1, 1, Z0 - 0.6, BRONZE, 2.0, True)))
    k.block(-W2 - 1.6, W2 + 1.6, -D2 - 1.6, D2 + 0.2, Z0 - 0.5, Z0, "#2a2c2f", "paint")
    k.quads([[(-W2, D2, Z0 - 0.505), (W2, D2, Z0 - 0.505), (W2, -D2, Z0 - 0.505), (-W2, -D2, Z0 - 0.505)]], "#a87c50", "wood")
    for x in np.linspace(-W2 + 0.4, W2 - 0.4, 6):
        for y in (-D2 + 0.4, D2 - 0.4):
            k.lathe([(0, 0.24), (Z0 - 0.5, 0.24)], (x, y, 0), "#8d8b86", "stone", "Z", 18)

    def brick(length, floors):
        def f():
            n = round(length / 2.6)
            b = length / n
            holes = [(i * b + 0.75, i * b + 1.85, 0.9 + s * S * 0.92, 2.9 + s * S * 0.92) for s in range(floors) for i in range(n)]
            k.wall(length, 0, floors * S * 0.92 + 0.6, holes, BRICK, "brick", 0.28, ("#8b7a69", "stone"))
            for h in holes:
                k.window(*h, y=0.28, bars=[0.7], floor=h[2] - 0.75, sill="#b8ae9d")
            for s in range(1, floors):
                k.block(0, length, -0.05, 0, s * S * 0.92 + 0.35, s * S * 0.92 + 0.5, "#b8ae9d", "stone", "Y")
        return f

    # two shoulders of brick: right front corner and the back left
    for x0, x1, y0, y1, fl in ((W2 - 4.6, W2 + 0.7, -D2 + 5.0, D2 + 0.7, 5), (-W2 - 0.7, -W2 + 6.0, D2 - 6.0, D2 + 0.7, 5)):
        h = fl * S * 0.92 + 0.6
        for x, y, t, length in ((x0, y0, 0, x1 - x0), (x1, y0, 90, y1 - y0), (x1, y1, 180, x1 - x0), (x0, y1, -90, y1 - y0)):
            k.on(x, y, t, brick(length, fl))
        k.roof(x0, x1, y0, y1, h - 0.3, 0.5, 0.3, "#b8ae9d", units=1)
    top = Z0 + N * S
    k.roof(-W2 + 0.02, W2 - 0.02, -D2 + 0.02, D2 - 0.02, top - 0.05, 0.6, 0.15, "#7c93a1", "#7b7a75", "paint", units=5)
    k.block(-W2 + 3, -W2 + 9, 0.5, D2 - 1.5, top, top + 2.6, "#4a4e52", "batten", "z")
    k.paving(-W2 - 2.4, W2 + 2.4, -D2 - 2.8, -D2 + 1.3, 0.05, "#b3afa6", 1.2)
    for x in (-9, -3, 3, 9):
        k.tree(x, -D2 - 2.2, 0.05, 6.0, 1.7)
    return done(k, "arch_glass_corner")


def arch_atrium():
    """A school of arts at dusk: a brick wing and a glass hall whose stairs and floors are seen through the wall, under a floating
    upper box screened with thin red-brown blades."""
    k = Arch(19)
    BRICK, S = "#8d4b36", 3.8

    def wing(length):
        def f():
            n = round(length / 3)
            b = length / n
            holes = [(i * b + 0.8, i * b + 2.2, z + 0.9, z + 3.1) for i in range(n) for z in (0, S, 2 * S)]
            k.wall(length, 0, 3 * S + 0.8, holes, BRICK, "brick", 0.3, ("#cfc6b6", "stone"))
            for h in holes:
                k.window(*h, y=0.3, cols=2, bars=[0.65], floor=h[2] - 0.8, frame="#dad5ca", sill="#cfc6b6")
            k.block(0, length, -0.12, 0, 3 * S + 0.45, 3 * S + 0.8, "#cfc6b6", "stone", "Y")
        return f

    for x, y, t, length in ((-14, -4, 0, 9.5), (-4.5, -4, 90, 11), (-4.5, 7, 180, 9.5), (-14, 7, -90, 11)):
        k.on(x, y, t, wing(length))
    k.roof(-14, -4.5, -4, 7, 3 * S + 0.8, 0.2, 0.3, "#cfc6b6", units=2)

    # the hall
    def glass_wall(length, z0, z1, bay=1.6, levels=()):
        def f():
            n = round(length / bay)
            b = length / n
            cut = [z0, *levels, z1]
            for c, d in zip(cut, cut[1:]):
                k.pane_flat([(0, 0.05, c), (length, 0.05, c), (length, 0.05, d), (0, 0.05, d)], BRONZE, max(1, round(length / 6)), 0.02, 0.98, 0.0, n)
            for z in cut:
                k.block(0, length, -0.04, 0.06, z - 0.06, z + 0.06, "#b9bdc0", "steel", "Y")
            for i in range(n + 1):
                x = min(max(i * b, 0.03), length - 0.03)
                k.block(x - 0.03, x + 0.03, -0.14, 0.05, z0, z1, "#c3c7ca", "steel", "Yz")
        return f

    k.on(-4.5, -1.5, 0, glass_wall(9.0, 0.1, 2 * S + 0.6, levels=(S,)))
    k.block(-4.5, 4.5, -1.7, 7, 2 * S + 0.6, 2 * S + 0.95, "#d5d3cd", "paint")
    k.on(4.5, 7, 180, glass_wall(9.0, 0.1, 2 * S + 0.6, levels=(S,)))
    # the box that floats
    x0, x1, y0, y1, z0, st = 2.5, 14.0, -7.0, 7.0, 4.2, 3.7
    for x, y, t, length in ((x0, y0, 0, x1 - x0), (x1, y0, 90, y1 - y0), (x1, y1, 180, x1 - x0), (x0, y1, -90, y1 - y0)):
        k.on(x, y, t, glass_wall(length, z0 + 0.5, z0 + 3 * st + 0.4, levels=(z0 + st, z0 + 2 * st)))

        def blades(length=length):
            for z in np.arange(z0 + 0.6, z0 + 3 * st + 0.4, 0.42):
                k.block(-0.32, length + 0.32, -0.42, -0.22, z, z + 0.035, "#a4583c", "paint")
            for px in np.arange(0.0, length + 0.1, 3.2):
                k.block(px - 0.03, px + 0.03, -0.36, 0.0, z0 + 0.3, z0 + 3 * st + 0.5, "#7a7e81", "steel")
        k.on(x, y, t, blades)
    k.block(x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, z0, z0 + 0.5, "#c9c6bf", "paint")
    k.quads([[(x0, y1, z0 - 0.005), (x1, y1, z0 - 0.005), (x1, y0, z0 - 0.005), (x0, y0, z0 - 0.005)]], "#b1824f", "wood")
    for i in range(12):
        k.lathe([(-0.02, 0.12), (0, 0.12)], (x0 + 1.4 + (i % 4) * 2.9, y0 + 1.6 + (i // 4) * 4.4, z0 - 0.01), "#ffe3b0", "lamp", "Z", 14)
    k.roof(x0, x1, y0, y1, z0 + 3 * st + 0.4, 0.5, 0.25, "#c9c6bf", units=3)
    k.block(x0 + 2, x1 - 3, y0 + 3, y1 - 3, z0 + 3 * st + 0.4, z0 + 3 * st + 3.0, "#8d9499", "batten", "z")
    k.on(5.5, -4.0, 0, glass_wall(7.0, 0.1, z0, 1.75))
    k.on(12.5, -4.0, 90, glass_wall(9.0, 0.1, z0, 1.75))
    k.on(12.5, 5.0, 180, glass_wall(7.0, 0.1, z0, 1.75))
    k.on(5.5, 5.0, -90, glass_wall(9.0, 0.1, z0, 1.75))
    for x, y in ((3.2, -6.3), (13.3, -6.3), (13.3, 6.3)):
        k.lathe([(0, 0.2), (z0, 0.2)], (x, y, 0), "#d2cfc8", "stone", "Z", 18)
    # terraces of stone in the lawn before the hall
    for i in range(4):
        k.block(-9 + i * 0.9, 2.0 - i * 0.5, -6.4 + i * 1.1, -1.6, i * 0.28, (i + 1) * 0.28, "#a59c8d", "rubble", "z")
        k.block(-9 + i * 0.9 - 0.05, 2.05 - i * 0.5, -6.45 + i * 1.1, -6.0 + i * 1.1, (i + 1) * 0.28 - 0.07, (i + 1) * 0.28, "#b9b1a3", "stone")
    k.bed(-13.5, -9.2, -7.0, -4.4, 0, 26)
    k.tree(-11.5, -6.0, 0, 7.5, 2.4, leaves=1900)
    k.tree(1.8, -7.4, 0, 6.0, 1.8)
    return done(k, "arch_atrium")


# -- towers ------------------------------------------------------------------------------------------------------------

def _podium(k, r, h=5.0, glass=BRONZE, color="#d6d4cf", n=48, power=2.6):
    """A low round-cornered base with tall panes and a planted roof."""
    a = np.arange(n) * math.tau / n
    c, s = np.cos(a), np.sin(a)
    loop = lambda z, out=0.0, m=1.0: np.column_stack([np.sign(c) * np.abs(c) ** (2 / power) * (r + out) * m, np.sign(s) * np.abs(s) ** (2 / power) * (r + out) * m, np.full(n, z)])
    k.storeys(lambda z, o: loop(z, o), [0.0, h], glass, color, 0.35, 0.22, 0.25, 2)
    k.loft([loop(h, 0.5), loop(h + 0.5, 0.7), loop(h + 0.55, 0.6), loop(h + 0.55, 0.1), loop(h + 0.1, 0.1)], color, "paint")
    k.cap(loop(h, 0.5), color, "paint", True)
    k.cap(loop(h + 0.12, 0.1), "#4c5a34", "leaf")
    return loop


def arch_twist():
    """A tower of steel ropes: four broad bands climb round it like the strands of a cable, dark glass in the furrows between them,
    and open out at the top like a lily."""
    k = Arch(23)
    H, N, F = 132.0, 48, 34
    levels = np.linspace(5.0, H, F + 1)

    def loop(z, out=0.0):
        t = np.clip((z - 5) / (H - 5), 0, 1)
        r = 11.5 - 2.6 * math.sin(math.pi * min(1, t * 1.15)) + 1.2 * t**3
        a = np.arange(N) * math.tau / N
        tw = t * math.radians(230)
        rr = r * (1 + 0.075 * np.cos(4 * (a - tw))) + out
        return np.column_stack([np.cos(a) * rr, np.sin(a) * rr, np.full(N, z)])

    k.storeys(loop, levels, "#4c5f70", "#5f6a73", 0.7, None, 0.06, 4)
    for s in range(4):  # the strands: a band of brushed steel with two raised lips
        for part in range(5):
            t = np.linspace(0.0, 1.03, 110)
            z = 5 + t * (H - 5)
            tw = np.clip(t, 0, 1) * math.radians(230)
            a = tw + s * math.tau / 4 + (part - 2) * 0.105
            r = 11.5 - 2.6 * np.sin(math.pi * np.minimum(1, t * 1.15)) + 1.2 * t**3 + 0.85 + (0.75 if part in (0, 4) else 0.35 if part in (1, 3) else 0.2)
            p = np.column_stack([np.cos(a) * r, np.sin(a) * r, z])
            across = np.column_stack([-np.sin(a), np.cos(a), np.full(len(a), 0.0)])
            w = 1.06 * (1 - 0.55 * np.clip((t - 0.9) / 0.13, 0, 1))
            k.ribbon(p, across, w, 0.34 if part in (0, 4) else 0.2, "#c9ced2" if part in (0, 4) else "#aab1b7", "steel", np.column_stack([np.cos(a), np.sin(a), np.zeros(len(a))]))
    k.cap(loop(H), "#4f565c", "paint")
    k.loft([loop(H), loop(H + 4.5, 0.6)], "#6f7a83", "paint")
    k.loft([loop(H, -0.15), loop(H + 4.5, 0.45)], "#8f979d", "paint", inward=True)
    _podium(k, 14.0, 5.0)
    for i in range(10):
        a = i * math.tau / 10
        k.shrub(math.cos(a) * 13.2, math.sin(a) * 13.2, 5.1, 0.8, 1.2)
    return done(k, "arch_twist", 4.0, 0.5)


def arch_garden_tower():
    """A tower of terraces: every floor turns a little on the one below and leaves a garden on its edge; white ribs climb across them and
    meet in two horns over the roof."""
    k = Arch(29)
    H, N, F = 126.0, 40, 32
    levels = np.linspace(6.0, H, F + 1)

    def shape(z, out=0.0, extra=0.0):
        t = np.clip((z - 6) / (H - 6), 0, 1)
        r = 12.0 * (1 - 0.10 * t - 0.42 * t**4)
        a = np.arange(N) * math.tau / N
        c, s = np.cos(a), np.sin(a)
        p = 2 / 3.2
        x, y = np.sign(c) * np.abs(c) ** p * (r + out), np.sign(s) * np.abs(s) ** p * (r * 0.86 + out)
        tw = t * math.radians(75) + extra
        return np.column_stack([x * math.cos(tw) - y * math.sin(tw), x * math.sin(tw) + y * math.cos(tw), np.full(N, z)])

    k.storeys(lambda z, o: shape(z, o), levels, "#5a7480", "#d9dad6", 0.55, None, 0.0, 3)
    rnd = np.random.default_rng(5)
    for j, z in enumerate(levels[:-1]):  # the white lips of the terraces and what grows there
        t = j / F
        depth = 1.5 * (0.6 + 0.4 * math.sin(j * 0.9))
        o0, o1 = shape(z, 0.0), shape(z, depth)
        k.loft([shape(z - 0.25, 0.0), shape(z - 0.25, depth), shape(z + 0.35, depth + 0.08), shape(z + 0.35, depth - 0.12), shape(z + 0.05, depth - 0.12), shape(z + 0.05, 0.0)], "#e2e2de", "paint")
        for i in range(N):
            a = (i / N + j * 0.13) % 1
            if a < 0.62:  # the planted side turns round the tower
                q = o0[i] + (o1[i] - o0[i]) * 0.62
                k.clump((q[0], q[1], z + 0.35), (0.95, 0.95, 0.75), 16, 0.95, ("#4c6e2c", "#3d5d28", "#6a8a3a", "#557a34"), "broad", -0.6)
                if rnd.random() < 0.3:
                    k.clump((o1[i][0], o1[i][1], z - 0.5), (0.45, 0.45, 0.9), 9, 0.9, ("#4c6e2c", "#5e8036"), "small", -0.9)
    for s in range(7):  # the ribs
        t = np.linspace(0, 1.0, 90)
        lift = 14.0 if s in (0, 3) else 5.0 if s in (1, 4) else 0.0
        z = 6 + t * (H - 6 + lift)
        a = s * math.tau / 7 + (1.6 if s % 2 else -1.1) * t + 0.15 * np.sin(t * 7)
        tt = np.clip((z - 6) / (H - 6), 0, 1)
        r = 12.0 * (1 - 0.10 * tt - 0.42 * tt**4) * 0.99 + 1.9
        over = np.clip((z - H) / 14, 0, 1)
        r = r * (1 - 0.75 * over)
        p = np.column_stack([np.cos(a) * r, np.sin(a) * r, z])
        ac = np.column_stack([-np.sin(a), np.cos(a), np.zeros(len(a))])
        k.ribbon(p, ac, 1.25 * (1 - 0.85 * over), 0.45, "#e9eaea", "paint", np.column_stack([np.cos(a), np.sin(a), np.zeros(len(a))]))
    k.cap(shape(H), "#4c5a34", "leaf")
    for i in range(14):
        a = i * 2.4
        k.clump((math.cos(a) * 3.6 * (i / 14) ** 0.5, math.sin(a) * 3.6 * (i / 14) ** 0.5, H + 0.7), (1.5, 1.5, 1.3), 26, 1.2, ("#4c6e2c", "#3d5d28", "#6a8a3a"))
    _podium(k, 16.0, 6.0)
    for i in range(34):
        a = i * math.tau / 34
        k.clump((math.cos(a) * 14.6, math.sin(a) * 14.6, 6.7), (1.3, 1.3, 1.0), 22, 1.1, ("#4c6e2c", "#3d5d28", "#6a8a3a"))
    return done(k, "arch_garden_tower", 4.0, 0.5)


def arch_sail():
    """A tower wrapped in a white shell: broad at the foot like a skirt, it turns as it narrows, and two long windows of dark glass climb in the
    slits of the shell; arches open on a bright hall at the bottom."""
    k = Arch(31)
    H, F = 140.0, 36
    levels = np.linspace(8.0, H, F + 1)
    TW = math.radians(150)

    def radius(t):
        return 8.6 + 8.4 * (1 - t) ** 3.2 + 1.0 * math.sin(math.pi * t)

    def point(z, a, out=0.0):
        t = np.clip(z / H, 0, 1)
        r = np.array([radius(v) for v in np.atleast_1d(t)])
        e = 1 - 0.16 * np.cos(2 * a)
        return np.column_stack([np.cos(a + TW * t) * (r * e + out), np.sin(a + TW * t) * (r * e + out), np.broadcast_to(z, np.shape(a)).astype(float) * 1.0])

    slits = ((-1.15, -0.35), (2.0, 2.85))
    N = 96
    ang = np.linspace(-math.pi, math.pi, N, endpoint=False)
    glassy = lambda a, t: any(lo + 0.10 * math.sin(3 * t) < a < hi - 0.25 * (1 - t) for lo, hi in slits)
    k.storeys(lambda z, o: point(z, ang, o - 0.55), levels, "#3f5668", "#5d6468", 0.6, None, 0.05, 6, only=lambda i, j: glassy(ang[i] + 0.01, j / F) or glassy(ang[(i + 6) % N], j / F) or glassy(ang[(i - 6) % N], j / F))
    zs = np.concatenate([np.linspace(8.0, H, 71)])
    for lo_i, (a0, a1) in enumerate(((-0.35, 2.0), (2.85, math.tau - 1.15))):  # the two leaves of the shell, their panels and thick edges
        n = 27
        rows = []
        for z in zs:
            t = z / H
            b0 = a0 - 0.25 * (1 - t) if lo_i == 0 else a0 - 0.25 * (1 - t)
            b1 = a1 + 0.10 * math.sin(3 * t)
            rows.append((z, np.linspace(b0, b1, n)))
        outer = [point(z, a, 0.0) for z, a in rows]
        inner = [point(z, a, -0.8) for z, a in rows]
        q, seam = [], []
        for j in range(len(zs) - 1):
            for i in range(n - 1):
                c = np.array([outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i]])
                m = c.mean(0)
                q.append(m + (c - m) * 0.99)
        k.quads(np.array(q), "#e9e8e5", "paint")
        k.loft([p * (0.985, 0.985, 1) for p in outer], "#b9bab9", "paint", close=False)
        k.loft(inner, "#b9bbbb", "paint", inward=True, close=False)
        for e, flip in ((0, False), (-1, True)):
            v = [[outer[j][e], inner[j][e], inner[j + 1][e], outer[j + 1][e]] for j in range(len(zs) - 1)]
            k.quads([c[::-1] if not flip else c for c in v] if e == 0 else v[:], "#dcdcd9", "paint")
            k.quads([c if not flip else c[::-1] for c in v] if e == 0 else [c[::-1] for c in v], "#dcdcd9", "paint")
        top = point(H + 6 * (1 if lo_i == 0 else 0.4), rows[-1][1] , -0.1)
        k.loft([outer[-1], top], "#e9e8e5", "paint", close=False)
        k.loft([inner[-1], top - (0, 0, 0.01)], "#b9bbbb", "paint", inward=True, close=False)
    k.cap(point(H - 0.5, ang, -0.8), "#565c60", "paint")
    # the foot: arches between legs of the shell, the hall behind
    n = 96
    a = np.linspace(-math.pi, math.pi, n, endpoint=False)
    arch = lambda v: 1.0 + 6.0 * np.abs(np.sin(v * 2.5)) ** 0.55
    lo, hi = [], []
    foot = point(8.0, a, 0.0)
    for i in range(n):
        z = arch(a[i])
        p = point(max(z, 0), np.array([a[i]]), 0.4 * (1 - z / 8))[0]
        lo.append(p)
        hi.append(foot[i])
    mid = [(np.array(l) + np.array(h)) / 2 for l, h in zip(lo, hi)]
    k.loft([lo, mid, hi], "#e9e8e5", "paint")
    low_in = [np.array(p) * (0.94, 0.94, 1) for p in lo]
    k.loft([low_in, lo], "#cfcfcc", "paint")
    k.loft([lo, low_in][::-1], "#cfcfcc", "paint", inward=True)
    for i in range(0, n):  # legs down to the ground where the arches meet
        if arch(a[i]) < 2.2 and arch(a[(i + 1) % n]) < 2.6:
            j = (i + 1) % n
            g0, g1 = np.array(lo[i]) * (1.02, 1.02, 0), np.array(lo[j]) * (1.02, 1.02, 0)
            k.quads([[g0, g1, lo[j], lo[i]]], "#e9e8e5", "paint")
    hall = lambda z, o: np.column_stack([np.cos(a) * (13.2 + o), np.sin(a) * (13.2 + o), np.full(n, z)])
    k.storeys(hall, [0.0, 7.6], BRONZE, "#8a8c8c", 0.15, 0.2, 0.05, 3, every=3)
    k.cap(hall(7.6, 0), "#d9d4c8", "paint")
    k.cap(hall(7.55, 0.5), "#ffe8c4", "lamp", True)
    return done(k, "arch_sail", 4.0, 0.5)


def arch_blades():
    """Two tall leaves of glass that lean on each other: one leaf wears close white fins that swell and close like a pulse, a dark
    crevice with sky gardens runs between them, and one leaf rises above the other."""
    k = Arch(37)
    F = 40

    def leaf(z, H, y0, y1, flip, out=0.0):
        t = np.clip(z / H, 0, 1)
        w = 9.5 * (0.80 + 0.32 * math.sin(math.pi * (0.12 + 0.80 * t)) - 0.12 * t)
        n = 14
        s = np.linspace(-1, 1, n)
        bulge = (1 - s**2) * (1.9 + 1.2 * math.sin(math.pi * t))
        yf = (y0 if not flip else y1)
        front = np.column_stack([s * (w + out), np.full(n, yf) + (-1 if not flip else 1) * (bulge + out), np.full(n, z)])
        back = np.column_stack([s * (w + out), np.full(n, y1 if not flip else y0) + (0.0), np.full(n, z)])
        return np.vstack([front, back[::-1]]) if not flip else np.vstack([front[::-1], back])

    for H, y0, y1, flip, fins in ((150.0, -6.2, -0.9, False, True), (166.0, 0.9, 6.2, True, False)):
        lv = np.linspace(5.0, H, F + 1)
        k.storeys(lambda z, o, H=H, y0=y0, y1=y1, flip=flip: leaf(z, H, y0, y1, flip, o), lv, "#5b7f9a" if not fins else "#6f8ea3", "#cfd3d6", 0.8, None, 0.10, 4)
        zs = np.linspace(4.0, H + (2 if fins else 6), 90)
        if fins:
            for i in range(27):
                s = -1 + 2 * i / 26
                pts = []
                for z in zs:
                    t = np.clip(z / H, 0, 1)
                    w = 9.5 * (0.80 + 0.32 * math.sin(math.pi * (0.12 + 0.80 * t)) - 0.12 * t)
                    d = 0.35 + 0.95 * max(0, math.sin(math.pi * (t * 1.6 - 0.1) + s * 1.2)) ** 2
                    pts.append((s * w, -6.2 - (1 - s * s) * (1.9 + 1.2 * math.sin(math.pi * t)) - d / 2, z))
                k.ribbon(pts, np.tile((0.0, 1.0, 0.0), (len(zs), 1)), [0.5 + 0.95 * max(0, math.sin(math.pi * (np.clip(z / H, 0, 1) * 1.6 - 0.1) + s * 1.2)) ** 2 for z in zs], 0.12, "#e6e7e6", "paint", np.tile((1.0, 0.0, 0.0), (len(zs), 1)))
        # the roof cut on the slant
        top = leaf(H, H, y0, y1, flip, 0.12)
        rise = (3.0 if fins else 9.0) * (top[:, 0] - top[:, 0].min()) / np.ptp(top[:, 0])
        crown = top + np.column_stack([np.zeros(len(top)), np.zeros(len(top)), 1.5 + rise])
        k.loft([top, crown], "#7f98a8" if not fins else "#dfe1e1", "paint")
        k.loft([top * (0.99, 1, 1), crown * (0.99, 1, 1)], "#8b9094", "paint", inward=True)
        k.cap(top - (0, 0, 0.2), "#5a5f63", "paint")
    # the crevice and its gardens
    for x in (-6.2, 6.2):
        k.block(min(x, x * 0.9), max(x, x * 0.9), -1.0, 1.0, 0, 148, "#22262a", "paint", "z")
    for z in np.arange(20, 146, 15.7):
        for x in (-7.4, 7.4):
            k.block(x - 1.1, x + 1.1, -1.4, 1.4, z - 0.3, z, "#d9dbda", "paint")
            k.clump((x, 0, z + 0.6), (1.1, 1.2, 0.9), 34, 1.0, ("#4c6e2c", "#3d5d28", "#6a8a3a"))
    # terraces at the foot
    n = 48
    a = np.arange(n) * math.tau / n
    for i, (r, z, h) in enumerate(((17.0, 0.0, 1.6), (15.0, 1.6, 1.6), (13.0, 3.2, 1.8))):
        o = lambda q, z: np.column_stack([np.cos(a) * q, np.sin(a) * q * 0.82, np.full(n, z)])
        k.loft([o(r - 0.4, z), o(r - 0.4, z + h - 0.5)], BRONZE, "paint")
        k.loft([o(r - 0.4, z + h - 0.5), o(r + 0.2, z + h - 0.45), o(r + 0.3, z + h), o(r - 0.6, z + h)], "#e2e1dc", "paint")
        k.cap(o(r - 0.6, z + h - 0.02), "#a9a69d", "stone")
        for j in range(22):
            b = j * math.tau / 22 + i * 0.2
            k.clump((math.cos(b) * (r - 1.0), math.sin(b) * (r - 1.0) * 0.82, z + h + 0.3), (0.8, 0.8, 0.6), 16, 0.8, ("#4c6e2c", "#3d5d28", "#6a8a3a"))
    return done(k, "arch_blades", 4.0, 0.5)


def arch_petal():
    """A tall seed of dark glass closed by two pointed shells; a lattice of orange cells, wide at the foot and finer above, glows on its face."""
    k = Arch(41)
    H, N, F = 150.0, 56, 38
    ORANGE = "#d2691f"
    levels = np.linspace(2.0, H - 6, F + 1)

    def outline(t):
        return 11.0 * (0.62 + 0.55 * math.sin(math.pi * (0.10 + 0.72 * t))) * (1 - 0.62 * max(0, t - 0.72) ** 1.4 / 0.28**0.4)

    def loop(z, out=0.0):
        t = np.clip(z / H, 0, 1)
        r = outline(t)
        a = np.arange(N) * math.tau / N
        c, s = np.cos(a), np.sin(a)
        lens = 1 / (np.abs(c) ** 1.7 + np.abs(s / 0.8) ** 1.7) ** (1 / 1.7)
        tw = 0.55 * t
        x, y = c * (r * lens + out), s * (r * lens + out)
        return np.column_stack([x * math.cos(tw) - y * math.sin(tw), x * math.sin(tw) + y * math.cos(tw), np.full(N, z)])

    k.storeys(loop, levels, "#6a4c38", "#3c3a3a", 0.5, None, 0.05, 4, frame="#26282b")
    for s in (0, 2):  # the two shells of the edges
        t = np.linspace(0, 1.02, 100)
        for off in np.linspace(-0.26, 0.26, 7):
            p, nn, ac = [], [], []
            for v in t:
                z = v * H
                r = outline(min(v, 1.0)) * (1 - 0.5 * max(0, v - 0.97) / 0.05)
                a = s * math.pi / 2 + off * (1 - 0.55 * v)
                c, q = math.cos(a), math.sin(a)
                lens = 1 / (abs(c) ** 1.7 + abs(q / 0.8) ** 1.7) ** (1 / 1.7)
                b = a + 0.55 * v
                p.append((math.cos(b) * (r * lens + 0.5), math.sin(b) * (r * lens + 0.5), z))
                nn.append((math.cos(b), math.sin(b), 0))
                ac.append((-math.sin(b), math.cos(b), 0))
            k.ribbon(p, ac, 1.02 * (1 - 0.6 * t), 0.35, "#aeb6bb", "steel", nn)
    # the cells: strands that cross, thick where they meet
    for side in (-1, 1):
        for sgn in (1, -1):
            for i in range(4):
                t = np.linspace(0.01, 0.66 - 0.06 * i, 80)
                phase = i * 0.5
                u = sgn * np.sin((t * 7.5) ** 0.92 * 1.7 + phase * 2) * (0.95 - 0.25 * i * 0.3)
                a = side * math.pi / 2 + u * 0.85
                p, nn, ac = [], [], []
                for v, b0 in zip(t, a):
                    c, q = math.cos(b0), math.sin(b0)
                    r = outline(v)
                    lens = 1 / (abs(c) ** 1.7 + abs(q / 0.8) ** 1.7) ** (1 / 1.7)
                    b = b0 + 0.55 * v
                    p.append((math.cos(b) * (r * lens + 0.35), math.sin(b) * (r * lens + 0.35), v * H))
                    nn.append((math.cos(b), math.sin(b), 0))
                    ac.append((-math.sin(b), math.cos(b), 0))
                k.ribbon(p, ac, (4.6 - 3.7 * t / 0.66) * (1 - 0.14 * i), 0.4, ORANGE, "paint", nn)
    k.cap(loop(H - 6), "#3a3d40", "paint")
    n = 48
    a = np.arange(n) * math.tau / n
    k.loft([np.column_stack([np.cos(a) * 17, np.sin(a) * 15, np.full(n, z)]) for z in (0.0, 0.45)], "#c9c5bc", "stone")
    k.cap(np.column_stack([np.cos(a) * 17, np.sin(a) * 15, np.full(n, 0.45)]), "#b9b5ac", "stone")
    for i in range(26):
        b = i * math.tau / 26
        k.clump((math.cos(b) * 15.6, math.sin(b) * 13.6, 0.9), (1.1, 1.1, 0.8), 20, 0.9, ("#4c6e2c", "#3d5d28", "#6a8a3a"))
    return done(k, "arch_petal", 4.0, 0.5)


def arch_helix():
    """A round tower of white and blue rings that comes out of a great grey scarf: three folded bands climb round the foot and leave between them
    leaning halls of glass."""
    k = Arch(43)
    H, N, F = 62.0, 64, 17
    levels = np.linspace(3.0, H, F + 1)

    def body(z, out=0.0):
        t = np.clip(z / H, 0, 1)
        r = 11.0 * (0.86 + 0.20 * math.sin(math.pi * (0.1 + 0.75 * t)))
        a = np.arange(N) * math.tau / N
        lean = 2.2 * math.sin(math.pi * t * 0.8)
        return np.column_stack([np.cos(a) * (r + out) + lean, np.sin(a) * (r + out) * 0.92, np.full(N, z)])

    k.storeys(body, levels, "#53788f", "#e3e4e2", 0.95, None, 0.14, 4)
    for s, (a0, z0, z1, w0) in enumerate(((-2.6, 0.0, H * 0.98, 7.0), (-0.4, -1.0, H * 0.62, 6.0), (1.9, -1.0, H * 0.45, 5.0))):
        t = np.linspace(0, 1, 120)
        z = z0 + (z1 - z0) * t**1.15
        turn = 3.6 + 0.5 * s
        a = a0 + turn * t
        lean = 2.2 * np.sin(math.pi * np.clip(z / H, 0, 1) * 0.8)
        r = 11.0 * (0.86 + 0.20 * np.sin(math.pi * (0.1 + 0.75 * np.clip(z / H, 0, 1)))) + 0.7 + 2.6 * (1 - t) ** 1.5 * (1 + 0.25 * s)
        w = w0 * (0.35 + 0.65 * np.sin(math.pi * np.clip(0.12 + 0.86 * t, 0, 1)) ** 0.8)
        for q, (off, dep, col) in enumerate(((-0.36, 0.5, "#8c9094"), (-0.12, 0.15, "#6f7478"), (0.12, 0.15, "#7a7f83"), (0.36, 0.55, "#a3a7aa"))):
            zz = z + off * w
            rr = r + dep
            p = np.column_stack([np.cos(a) * rr + lean, np.sin(a) * rr * 0.92, np.maximum(zz, 0.05)])
            up = np.tile((0.0, 0.0, 1.0), (len(t), 1))
            nn = np.column_stack([np.cos(a), np.sin(a), np.full(len(a), 0.25 if q == 3 else -0.1)])
            k.ribbon(p, up, w * 0.27, 0.5, col, "paint", nn)
            if q in (0, 3):
                k.tube(p + np.column_stack([np.cos(a) * 0.3, np.sin(a) * 0.3, np.full(len(a), 0.13 * (1 if q == 3 else -1))]) * 1.0, 0.16, "#d5d8da", "steel", 8)
    k.loft([body(H), body(H + 1.6, 0.3)], "#e3e4e2", "paint")
    k.loft([body(H, -0.3), body(H + 1.6, 0.0)], "#c3c5c4", "paint", inward=True)
    k.cap(body(H + 0.1), "#6a6e71", "stone")
    n = 48
    a = np.arange(n) * math.tau / n
    foot = lambda z, o=0.0: np.column_stack([np.cos(a) * (13.4 + o - z * 0.45), np.sin(a) * (12.4 + o - z * 0.45), np.full(n, z)])
    k.storeys(lambda z, o: foot(z, o), [0.0, 4.0, 8.0], BRONZE, "#8c9094", 0.25, None, 0.08, 3)
    for i in range(16):
        b = 0.8 + i * 0.22
        k.clump((math.cos(b) * 15.2, math.sin(b) * 14.2, 0.5), (1.0, 1.0, 0.9), 26, 0.8, ("#4c6e2c", "#8a4a2c", "#6a8a3a"))
    return done(k, "arch_helix", 3.5, 0.55)


# -- houses ------------------------------------------------------------------------------------------------------------

def _slab(k, x0, x1, y0, y1, z, thick, color, soffit=None, matter="stone"):
    k.block(x0, x1, y0, y1, z, z + thick, color, matter, "z")
    k.quads([[(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)]], soffit or color, "wood" if soffit else matter)


def _glazing(k, x, y, t, length, z0, z1, bay=1.6, frame=BLACK, glass=HOME, rooms=2):
    """A wall all of glass between floor and ceiling, its posts slim."""

    def f():
        n = max(1, round(length / bay))
        b = length / n
        k.pane_flat([(0, 0.05, z0), (length, 0.05, z0), (length, 0.05, z1), (0, 0.05, z1)], glass, max(1, round(length / 5.2)), 0.02, 0.98, 0.02, n)
        for i in range(n + 1):
            px = min(max(i * b, 0.035), length - 0.035)
            k.block(px - 0.035, px + 0.035, 0.0, 0.11, z0, z1, frame, "paint", "zZ")
        k.block(0, length, 0.0, 0.11, z0, z0 + 0.07, frame, "paint")
        k.block(0, length, 0.0, 0.11, z1 - 0.07, z1, frame, "paint")

    k.on(x, y, t, f)


def _pool(k, x0, x1, y0, y1, z, rim=0.35, edge="#8f8c86"):
    for a in ((x0 - rim, x1 + rim, y0 - rim, y0), (x0 - rim, x1 + rim, y1, y1 + rim), (x0 - rim, x0, y0, y1), (x1, x1 + rim, y0, y1)):
        k.block(*a, 0, z, edge, "stone", "z")
    n, m = max(2, int((x1 - x0) / 0.8)), max(2, int((y1 - y0) / 0.8))
    gx, gy = np.linspace(x0, x1, n + 1), np.linspace(y0, y1, m + 1)
    k.quads([[(a, c, z - 0.12), (b, c, z - 0.12), (b, d, z - 0.12), (a, d, z - 0.12)] for a, b in zip(gx, gx[1:]) for c, d in zip(gy, gy[1:])], "#3f8f9a", "water")


def _lounger(k, x, y, z, turn=0.0):
    def f():
        k.box((0, 0, 0.28), (1.35, 0.62, 0.07), "#e9e6df", "cloth", 0.03)
        k.box((0.92, 0, 0.48), (0.68, 0.62, 0.07), "#e9e6df", "cloth", 0.03, ("Y", -38))
        for a in (-0.55, 0.55):
            for b in (-0.25, 0.25):
                k.box((a, b, 0.12), (0.05, 0.05, 0.25), "#8a6a45", "wood", 0.005)
        k.box((0, 0, 0.22), (1.35, 0.6, 0.04), "#8a6a45", "wood", 0.01)
    k.place(f, (x, y, z), turn)


def _sofa(k, x, y, z, turn=0.0, color="#cfc8ba"):
    def f():
        k.box((0, 0, 0.24), (2.1, 0.85, 0.30), color, "cloth", 0.05)
        k.box((0, 0.34, 0.55), (2.1, 0.20, 0.45), color, "cloth", 0.06)
        for a in (-0.98, 0.98):
            k.box((a, 0, 0.42), (0.18, 0.85, 0.32), color, "cloth", 0.05)
        for a in (-0.45, 0.45):
            k.box((a, -0.05, 0.44), (0.86, 0.68, 0.14), color, "cloth", 0.05, vary=0.05)
    k.place(f, (x, y, z), turn)


def villa_terraces():
    """A house on a slope: black metal volumes that reach out over one another, warm walls and wooden soffits inside them, a planted
    roof, and a long pool on a wall of rubble."""
    k = Arch(47)
    BAND, WALL = "#2b2d2f", "#d9ccb4"
    # the lower floor behind the pool
    _glazing(k, -5.0, -1.0, 0, 8.0, 0.65, 3.35)
    k.on(3.0, -1.0, 0, lambda: k.wall(4.0, 0.6, 3.4, [(2.6, 3.5, 0.65, 2.9)], WALL, "stone", 0.3))
    k.on(3.0, -1.0, 0, lambda: k.door(2.6, 3.5, 0.65, 2.9, "#7a5434", 0.3))
    k.on(7.0, -1.0, 90, lambda: k.wall(7.0, 0.6, 3.4, [], "#8f8878", "rubble"))
    k.on(7.0, 6.0, 180, lambda: k.wall(16.0, 0.6, 6.9, [(i * 3.2 + 0.8, i * 3.2 + 2.4, z, z + 1.7) for i in range(5) for z in (1.5, 4.7)], WALL, "stone", 0.25))
    k.on(7.0, 6.0, 180, lambda: [k.window(i * 3.2 + 0.8, i * 3.2 + 2.4, z, z + 1.7, y=0.25, floor=z - 0.8) for i in range(5) for z in (1.5, 4.7)])
    k.on(-9.0, 6.0, -90, lambda: k.wall(7.0, 0.6, 3.4, [], WALL, "stone"))
    # the first floor, a long black tray reaching out to the right
    _slab(k, -5.6, 9.2, -3.6, 6.2, 3.4, 0.55, BAND, "#a06f43", "paint")
    k.rail([(-5.4, -3.45), (9.05, -3.45), (9.05, 1.5)], 3.95, "glass", BLACK, 1.0)
    _glazing(k, -4.6, -0.8, 0, 11.2, 4.0, 6.75, 1.4)
    _glazing(k, 6.6, -0.8, 90, 3.4, 4.0, 6.75, 1.7)
    k.on(6.6, 2.6, 90, lambda: k.wall(3.6, 3.9, 6.8, [], WALL, "stone"))
    k.on(0.6, -0.86, 0, lambda: k.wall(1.4, 3.95, 6.8, [], WALL, "stone"))
    # the roof: a thick black visor, folded down on the right end
    _slab(k, -5.0, 9.6, -3.9, 6.4, 6.8, 0.9, BAND, "#a06f43", "paint")
    k.block(9.2, 9.6, -3.9, 6.4, 3.4, 6.8, BAND, "paint", "zZ")
    k.quads([[(-4.8, -3.7, 7.72), (9.4, -3.7, 7.72), (9.4, 6.2, 7.72), (-4.8, 6.2, 7.72)]], "#6b6a66", "stone")
    for x in np.arange(-2.4, 9.2, 2.4):
        k.block(x, x + 0.012, -3.905, -3.9, 6.8, 7.7, "#17181a", "paint", "Y")
    # the tall wing of wood on the left, with its window
    k.on(-9.0, -1.8, 0, lambda: k.wall(4.0, 0.6, 9.4, [(0.9, 2.9, 4.2, 8.6)], "#b98a56", "board", 0.35))
    k.on(-9.0, -1.8, 0, lambda: k.window(0.9, 2.9, 4.2, 8.6, y=0.35, cols=2, bars=[0.5], floor=4.0, high=4.8))
    k.on(-5.0, -1.8, 90, lambda: k.wall(7.8, 3.95, 9.4, [], "#b98a56", "board"))
    k.on(-9.0, 6.0, -90, lambda: k.wall(7.8, 0.6, 9.4, [(2, 4.4, 4.6, 6.6)], "#b98a56", "board", 0.3))
    k.on(-9.0, 6.0, -90, lambda: k.window(2, 4.4, 4.6, 6.6, y=0.3, cols=2, floor=4))
    k.on(-5.0, 6.0, 180, lambda: k.wall(4.0, 0.6, 9.4, [], "#b98a56", "board"))
    _slab(k, -9.7, -4.2, -2.6, 6.6, 9.4, 0.35, BAND, "#a06f43", "paint")
    # the carport on the far left
    _slab(k, -14.0, -8.8, -3.4, 3.0, 3.2, 0.5, BAND, "#a06f43", "paint")
    for x, y in ((-13.7, -3.1), (-13.7, 2.7), (-9.4, -3.1)):
        k.box((x, y, 1.6), (0.18, 0.18, 3.2), BAND, "paint", 0.01)
    # the roof garden and the plants that hang
    for i in range(12):
        k.shrub(-3.6 + i * 1.05, 0.4 + 1.2 * (i % 3), 7.7, 0.6, 0.9)
    for x in (-3.0, -1.6, 4.5, 5.6, 7.6):
        k.clump((x, -3.75, 4.6), (0.7, 0.35, 0.6), 36, 0.5, ("#4c6e2c", "#5e8036", "#3d5d28"), "small", -1)
        k.clump((x + 0.2, -3.95, 3.7), (0.5, 0.2, 0.8), 30, 0.5, ("#4c6e2c", "#5e8036"), "small", -1)
    # the terrace, the pool on its wall of stone
    k.block(-14.0, 9.8, -9.0, 6.6, 0.0, 0.5, "#8a8375", "rubble", "zZ")
    k.paving(-14.0, 9.8, -4.2, 6.6, 0.6, "#a8a196", 1.0)
    k.paving(5.2, 9.8, -9.0, -4.2, 0.6, "#a8a196", 1.0)
    k.bed(-14.0, -7.4, -9.0, -4.3, 0.5, 34, True, 0.9)
    _pool(k, -7.0, 4.8, -8.6, -4.6, 0.62)
    for x in (-3.4, -1.9, -0.4):
        _lounger(k, x, -3.6, 0.6, 90)
    _sofa(k, 7.6, -5.6, 0.6, 90)
    k.box((6.2, -5.6, 0.85), (0.7, 1.1, 0.06), "#8a6a45", "wood", 0.01)
    k.box((6.2, -5.6, 0.72), (0.5, 0.9, 0.22), "#5a4632", "wood", 0.01)
    for i in range(9):
        k.rock(-13 + i * 2.7, -9.6 - 0.4 * (i % 2), 0, 0.7 + 0.3 * (i % 3))
        k.shrub(-12 + i * 2.6, -9.8, 0, 0.6, 0.9)
    k.tree(-12.4, -6.6, 0.5, 9.0, 3.0, leaves=2600, size=0.5)
    k.tree(9.2, -8.2, 0.5, 7.0, 2.2, leaves=1700)
    return done(k, "villa_terraces")


def villa_sunset():
    """Three trays of pale concrete that reach far over the garden, wood under them, glass between them, a tall pier of stone that
    holds them; a still pond with boulders before the terrace."""
    k = Arch(53)
    PALE, SOFFIT = "#b3aa9b", "#a9743f"
    z = 0.4
    for j, (x0, x1, y0, y1, zz) in enumerate(((-9.0, 7.0, -4.4, 6.4, 3.5), (-9.4, 9.6, -5.8, 6.6, 7.2))):
        _slab(k, x0, x1, y0, y1, zz, 0.55, PALE, SOFFIT)
        for i in range(9):  # lamps in the soffit
            k.lathe([(-0.015, 0.07), (0, 0.07)], (x0 + 2 + i * (x1 - x0 - 3) / 9, y0 + 1.1, zz - 0.004), "#ffdca4", "lamp", "Z", 12)
        k.rail([(x0 + 0.3, y0 + 0.15), (x1 - 0.15, y0 + 0.15), (x1 - 0.15, y1 - 1)], zz + 0.55, "glass", "#6d6a64", 1.0)
        for i in range(12):
            if i % 3:
                k.shrub(x0 + 1.0 + i * (x1 - x0 - 2) / 12, y0 + 0.75, zz + 0.55, 0.42, 0.55)
    _slab(k, -8.6, 11.2, -7.0, 7.4, 11.0, 0.5, "#a49a89", SOFFIT)
    k.block(-8.8, 11.4, -7.2, 7.6, 11.5, 11.62, "#4a4641", "paint", "z")
    for lv, (x0, x1, y0) in enumerate(((-6.0, 4.4, -1.4), (-6.4, 6.2, -2.6), (-6.0, 7.6, -3.4))):
        f0 = (z, 4.05, 7.75)[lv]
        f1 = (3.5, 7.2, 11.0)[lv]
        _glazing(k, x0, y0, 0, x1 - x0, f0, f1, 1.75, "#3a332c")
        _glazing(k, x1, y0, 90, 6.2 - y0 - 1.0, f0, f1, 1.9, "#3a332c")
        k.on(x1, 5.2, 180, lambda x0=x0, x1=x1, f0=f0, f1=f1: k.wall(x1 - x0 + 2.6, f0, f1, [(1.5, 3.0, f0 + 0.9, f0 + 2.4), (6, 8.4, f0 + 0.9, f0 + 2.4)], "#a89c88", "stone", 0.25))
        k.on(x1, 5.2, 180, lambda f0=f0: [k.window(*h, y=0.25, floor=f0) for h in ((1.5, 3.0, f0 + 0.9, f0 + 2.4), (6, 8.4, f0 + 0.9, f0 + 2.4))])
    # the pier of stone, from the ground to the roof
    k.block(-8.2, -6.0, -4.9, 5.4, 0.3, 11.0, "#a3947b", "rubble", "zZ")
    k.block(-10.8, -8.2, 0.0, 5.4, 0.3, 8.4, "#8f8a80", "stone", "z")
    k.block(-11.2, -7.8, -0.4, 5.8, 8.4, 8.8, PALE, "stone")
    # the terrace and its steps
    k.paving(-11, 8.6, -7.6, 5.4, z, "#b1a898", 1.25)
    for i in range(3):
        k.block(-2.0, 8.8, -7.6 - 0.36 * (i + 1), -7.6 - 0.36 * i, 0, z - 0.13 * (i + 1), "#a89f90", "stone", "z")
    _sofa(k, 1.0, -4.6, z, 180)
    _sofa(k, 3.8, -5.4, z, 90)
    k.box((1.4, -5.9, z + 0.3), (1.2, 0.7, 0.08), "#5a4632", "wood", 0.02)
    k.box((1.4, -5.9, z + 0.14), (0.9, 0.5, 0.26), "#6d5a45", "wood", 0.01)
    # the pond
    a = np.linspace(0, math.tau, 40, endpoint=False)
    shore = np.column_stack([1.5 + np.cos(a) * 7.8 * (1 + 0.10 * np.sin(3 * a)), -11.6 + np.sin(a) * 2.7 * (1 + 0.14 * np.cos(2 * a + 1)), np.full(40, 0.06)])
    k.cap(shore, "#3c6670", "water")
    for i in range(40):
        if i % 5 != 2:
            p = shore[i]
            k.rock(p[0] * 1.02, p[1] + 0.2 * math.sin(a[i]), 0, 0.42 + 0.3 * k.rnd.random())
        if i % 3 == 0:
            k.grass(shore[i][0] + math.cos(a[i]) * 0.8, shore[i][1] + math.sin(a[i]) * 0.7, 0, 0.9)
    k.bed(-11.0, -6.6, -13.6, -8.0, 0, 30, True, 0.7)
    k.bed(9.0, 11.4, -9.0, 5.0, 0, 26, True, 0.7)
    k.tree(-9.4, -10.8, 0, 6.4, 2.2, ("#6f7a35", "#7d7a34", "#59702f"), leaves=1500)
    k.tree(10.4, -4.0, 0, 5.4, 1.7, leaves=1100)
    return done(k, "villa_sunset")


def villa_concrete():
    """One room of raw concrete before the sea: a roof as thick as a wall reaching over tall panes, the marks of the boards in the walls,
    a hearth inside, a pool cut in the terrace, rocks and heath below."""
    k = Arch(59)
    RAW = "#a39c91"

    def boarded(length, z0, z1, holes=()):  # the print of the casting boards
        def f():
            k.wall(length, z0, z1, list(holes), RAW, "stone", 0.35)
            for i, x in enumerate(np.arange(0.0, length, 0.24)):
                if any(h[0] - 0.02 < x < h[1] + 0.02 for h in holes):
                    continue
                k.block(x, x + 0.018, -0.008, 0.0, z0, z1, "#8d867b", "stone", "Y")
        return f

    F, C = 1.2, 4.5
    _slab(k, -9.4, 9.4, -5.6, 6.0, C, 0.62, RAW)
    for y in (-5.6,):
        for zz in (C + 0.2, C + 0.41):
            k.block(-9.4, 9.4, y - 0.006, y, zz, zz + 0.012, "#847d73", "stone", "Y")
    k.block(-2.0, 0.6, 1.0, 2.2, C + 0.62, C + 1.3, RAW, "stone", "z")
    _slab(k, -9.4, 9.4, -5.6, 6.0, F - 0.35, 0.35, "#958e83")
    k.paving(-9.4, 9.4, -5.6, 6.0, F + 0.01, "#a59e92", 1.6)
    _glazing(k, -6.6, -3.4, 0, 9.4, F, C, 2.35, "#2f2a26")
    _glazing(k, -6.6, 4.6, -90, 8.0, F, C, 2.0, "#2f2a26")
    k.on(2.8, -3.4, 0, boarded(4.2, F, C))
    k.on(7.0, -3.4, 90, boarded(8.0, F, C, [(2.4, 4.2, F, C - 0.4)]))
    k.on(7.0, -3.4, 90, lambda: k.door(2.4, 4.2, F, C - 0.4, "#4a3a2e", 0.35))
    k.on(7.0, 4.6, 180, boarded(13.6, F, C, [(3.0, 7.0, F + 1.4, F + 2.1)]))
    k.on(7.0, 4.6, 180, lambda: k.window(3.0, 7.0, F + 1.4, F + 2.1, y=0.35, cols=3, floor=F))
    # pool and terrace
    k.block(0.0, 9.4, -11.2, -5.6, 0, F - 0.1, "#b09a86", "stone", "zZ")
    k.on(0.0, -11.2, 0, boarded(9.4, 0, F - 0.1))
    k.paving(6.6, 9.4, -11.2, -5.6, F - 0.09, "#a59e92", 1.4)
    n = 9
    gx, gy = np.linspace(0.35, 6.3, n + 1), np.linspace(-10.85, -5.95, n + 1)
    k.quads([[(a, c, F - 0.22), (b, c, F - 0.22), (b, d, F - 0.22), (a, d, F - 0.22)] for a, b in zip(gx, gx[1:]) for c, d in zip(gy, gy[1:])], "#3a7f8c", "water")
    for a in ((0.0, 6.6, -11.2, -10.85), (0.0, 6.6, -5.95, -5.6), (0.0, 0.35, -10.85, -5.95), (6.3, 6.6, -10.85, -5.95)):
        k.block(*a, F - 0.3, F - 0.08, "#b3aca0", "stone", "z")
    _lounger(k, 7.8, -7.0, F - 0.08, 90)
    _lounger(k, 8.7, -7.0, F - 0.08, 90)
    # the rock it stands on
    for i in range(46):
        x, y = -10.5 + 10.5 * k.rnd.random(), -11.5 + 6.2 * k.rnd.random()
        k.rock(x, y, 0.0, 0.7 + 1.0 * k.rnd.random(), ("#8b847a", "#9a9185", "#7d776f")[i % 3])
        if i % 2:
            k.shrub(x + 0.6, y - 0.5, 0.1, 0.45, 0.8, ("#5a4a35", "#6a5636", "#54582f"), "small")
    for i in range(16):
        k.shrub(-9.0 + 18 * k.rnd.random(), -11.9 - 0.4 * k.rnd.random(), 0, 0.4, 0.7, ("#5a4a35", "#6a5636", "#54582f"), "small")
    return done(k, "villa_concrete")


def villa_stone():
    """A small house in dry hills: two boxes one on the other, turned glass below on a wooden deck, plaster and a wall of rubble, a bent black visor
    that frames the bedroom above."""
    k = Arch(61)
    PLASTER = "#a9a7a2"
    _slab(k, -9.0, 2.6, -5.0, 4.6, 0.5, 0.35, "#8f8b84")
    k.paving(-9.0, 2.6, -5.0, 4.6, 0.86, "#a98a64", 0.9)
    _glazing(k, -7.0, -2.8, 0, 7.2, 0.88, 3.7, 1.8)
    _glazing(k, -7.0, 3.6, -90, 6.4, 0.88, 3.7, 1.6)
    _slab(k, -9.2, 4.2, -5.4, 4.8, 3.7, 0.42, "#c9c3b8", "#a06f43")
    k.block(-9.25, 4.25, -5.45, 4.85, 4.12, 4.2, "#3a3835", "paint", "z")
    k.rail([(-8.9, 3.5), (-8.9, -4.9), (0.0, -4.9)], 0.86, "glass", "#6d6a64", 1.0)
    k.block(0.2, 1.7, -3.6, 4.4, 0, 5.2, "#94897a", "rubble", "z")
    k.on(1.7, -2.6, 0, lambda: k.wall(7.0, 0, 3.7, [(4.4, 6.4, 0.5, 3.0)], PLASTER, "stone", 0.35))
    k.on(1.7, -2.6, 0, lambda: k.window(4.4, 6.4, 0.5, 3.0, y=0.35, cols=2, floor=0.4))
    k.on(8.7, -2.6, 90, lambda: k.wall(7.0, 0, 3.7, [], PLASTER, "stone"))
    k.on(8.7, 4.4, 180, lambda: k.wall(9.0, 0, 3.7, [(2, 3.4, 1.4, 2.8), (5.5, 7, 1.4, 2.8)], PLASTER, "stone", 0.25))
    k.on(8.7, 4.4, 180, lambda: [k.window(*h, y=0.25, floor=0.5) for h in ((2, 3.4, 1.4, 2.8), (5.5, 7, 1.4, 2.8))])
    # above
    x0, x1, y0, y1, z0, z1 = -0.6, 11.0, -3.4, 4.6, 3.7, 7.0
    k.block(x0, x1, y0, y1, z0, z0 + 0.3, "#8f8b84", "stone")
    _glazing(k, 0.0, -2.4, 0, 6.2, z0 + 0.3, z1, 1.55)
    _glazing(k, 0.0, 4.0, -90, 6.4, z0 + 0.3, z1, 1.6)
    k.block(6.2, 6.45, y0 - 0.5, 0.0, z0 + 0.3, z1, "#2b2d2f", "paint")
    k.on(6.45, -2.4, 0, lambda: k.wall(4.55, z0 + 0.3, z1 + 0.1, [(1.5, 3.0, z0 + 0.6, z1 - 0.3)], PLASTER, "stone", 0.3))
    k.on(6.45, -2.4, 0, lambda: k.window(1.5, 3.0, z0 + 0.6, z1 - 0.3, y=0.3, floor=z0 + 0.3))
    k.on(x1, -2.4, 90, lambda: k.wall(7.0, z0 + 0.3, z1 + 0.1, [], PLASTER, "stone"))
    k.on(x1, y1, 180, lambda: k.wall(11.0, z0 + 0.3, z1 + 0.1, [(2, 4, z0 + 1.2, z1 - 0.5)], PLASTER, "stone", 0.25))
    k.on(x1, y1, 180, lambda: k.window(2, 4, z0 + 1.2, z1 - 0.5, y=0.25, cols=2, floor=z0 + 0.3))
    _slab(k, -1.6, 6.5, -4.2, 4.8, z1, 0.36, "#c9c3b8", "#a06f43")
    k.block(-1.65, 6.55, -4.25, 4.85, z1 + 0.36, z1 + 0.43, "#3a3835", "paint", "z")
    k.roof(6.5, x1, -2.4, y1, z1 + 0.0, 0.25, 0.2, PLASTER, units=1)
    # dry garden
    for i in range(70):
        x, y = -10 + 22 * k.rnd.random(), -8.6 + 3.0 * k.rnd.random()
        (k.grass(x, y, 0, 0.7 + 0.5 * k.rnd.random(), n=4) if i % 3 else k.shrub(x, y, 0, 0.35, 0.6, ("#6f7444", "#7f7a48", "#58653a"), "small"))
    for i in range(12):
        k.rock(-10 + 22 * k.rnd.random(), -8.4 + 2.6 * k.rnd.random(), 0, 0.3 + 0.5 * k.rnd.random(), "#9a9386")
    k.tree(10.4, -5.6, 0, 7.0, 2.0, ("#7b7f3a", "#6a7434", "#8b8640"), leaves=1500)
    k.tree(-10.0, 2.0, 0, 7.6, 2.2, ("#7b7f3a", "#6a7434", "#8b8640"), leaves=1700)
    return done(k, "villa_stone")


def villa_pavilion():
    """A single floor under one wide thin roof: curtains behind glass all along, a wall of rubble, a drum of boarded concrete that brings
    light from above, a chimney, a hedge all round."""
    k = Arch(67)
    F, C = 0.7, 3.7
    k.block(-9.6, 9.6, -5.2, 5.6, 0.0, F - 0.2, "#c2ab85", "rubble", "zZ")
    _slab(k, -10.0, 10.0, -5.6, 6.0, F - 0.2, 0.2, "#aaa69f")
    _glazing(k, -1.0, -4.6, 0, 10.0, F, C, 1.65, "#4d3d30")
    _glazing(k, 9.0, -4.6, 90, 9.4, F, C, 1.55, "#4d3d30")
    k.on(-9.0, -4.6, 0, lambda: k.wall(8.0, F, C, [(1.2, 2.3, F + 0.05, C - 0.1), (6.0, 7.9, F + 0.05, C - 0.1)], "#e9e7e2", "stone", 0.25))
    k.on(-9.0, -4.6, 0, lambda: [k.window(*h, y=0.25, bars=[0.66], frame="#4d3d30", floor=F) for h in ((1.2, 2.3, F + 0.05, C - 0.1), (6.0, 7.9, F + 0.05, C - 0.1))])
    k.block(-9.8, -8.0, -6.4, -4.4, 0.0, C + 0.05, "#c2ab85", "rubble", "zZ")
    k.on(9.0, 4.8, 180, lambda: k.wall(18.0, F, C, [(i * 3 + 0.8, i * 3 + 2.2, F + 1.0, C - 0.5) for i in range(6)], "#e9e7e2", "stone", 0.25))
    k.on(9.0, 4.8, 180, lambda: [k.window(i * 3 + 0.8, i * 3 + 2.2, F + 1.0, C - 0.5, y=0.25, frame="#4d3d30", floor=F) for i in range(6)])
    k.on(-9.0, 4.8, -90, lambda: k.wall(9.4, F, C, [], "#e9e7e2", "stone"))
    _slab(k, -10.4, 10.4, -6.2, 6.2, C, 0.42, "#a5a19a")
    k.block(-10.45, 10.45, -6.25, 6.25, C + 0.42, C + 0.5, "#716d67", "stone", "z")
    # the drum: rings of boards, never quite in line
    for i in range(9):
        z = C + 0.5 + i * 0.24
        r = 2.5 + 0.02 * ((i * 7) % 3)
        k.lathe([(0, r), (0.232, r), (0.24, r - 0.03)], (1.2, 0.6, z), ("#b3aea5", "#a59f96", "#bbb6ac")[i % 3], "stone", "Z", 56)
    k.cap(np.column_stack([1.2 + np.cos(np.arange(40) * math.tau / 40) * 2.48, 0.6 + np.sin(np.arange(40) * math.tau / 40) * 2.48, np.full(40, C + 2.64)]), "#8f8b84", "stone")
    k.lathe([(0, 0.24), (1.5, 0.24), (1.5, 0.33), (1.95, 0.33), (1.95, 0.0)], (-3.6, 0.0, C + 0.5), "#8f9498", "steel", "Z", 24)
    for i in range(4):  # rain marks under the edge of the roof
        k.block(-6 + i * 4.2, -5.92 + i * 4.2, -6.206, -6.2, C + 0.05, C + 0.42, "#7d7973", "stone", "Y")
    k.on(-9.8, -6.4, 180, lambda: k.wall(3.2, 0, 2.4, [], "#d9d6cf", "stone"))
    k.block(-13.0, -9.8, -6.4, -6.15, 0, 2.4, "#d9d6cf", "stone")
    k.quads([[(-12.8, -8.4, 0.03), (10.4, -8.4, 0.03), (10.4, -5.0, 0.03), (-12.8, -5.0, 0.03)]], "#5c7038", "leaf")
    for i in range(46):
        k.shrub(-12.4 + i * 0.5, -8.6 - 0.3 * k.rnd.random(), 0, 0.42, 0.9 + 0.5 * k.rnd.random(), ("#3f5c2a", "#33502a", "#567a37"), "small", 60)
    for x in (-5.0, 2.0, 6.6):
        k.shrub(x, -6.4, 0.0, 0.45, 0.7)
        k.grass(x + 1.0, -6.3, 0.0, 0.8, ("#5d7a3c", "#6d8a45", "#4d6a34"), 6)
    k.tree(-11.8, -2.5, 0, 7.6, 2.4, leaves=2000)
    k.tree(11.2, 1.0, 0, 6.8, 2.0, leaves=1600)
    return done(k, "villa_pavilion")


MODELS = {n: f for n, f in globals().items() if n.startswith(("arch_", "villa_")) and callable(f)}


def write_life(obj, out: str) -> None:
    """`NAME.life.json` beside the model: its dials, horizons and seats, and where the app's copies have their origin (`tools/life.py` gathers them)."""
    if "life" not in obj:
        return
    lo, hi = ([f(v[i] for v in obj.bound_box) for i in range(3)] for f in (min, max))
    life = {**json.loads(obj["life"]), "mid": [round((lo[0] + hi[0]) / 2, 4), round(lo[2], 4), round(-(lo[1] + hi[1]) / 2, 4)]}
    with open(os.path.join(out, obj.name + ".life.json"), "w", encoding="utf-8") as f:
        json.dump(life, f)


def run(models) -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="apps/web/public/models")
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in [n for n in args.only.split(",") if n] or list(models):
        obj = models[name]()
        obj.name = name
        tris, size = bm.export(obj, args.out)
        box = [max(v[i] for v in obj.bound_box) - min(v[i] for v in obj.bound_box) for i in range(3)]
        write_life(obj, args.out)
        print(f"{name:18s} {tris:6d} triangles  {size / 1024:7.1f} KB  {box[0]:.2f} x {box[1]:.2f} x {box[2]:.2f} m", flush=True)
        bpy.data.objects.remove(obj)
    return 0


if __name__ == "__main__":
    raise SystemExit(run(MODELS))
