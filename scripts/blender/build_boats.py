"""Boats at real size and what stands in the water (bpy 5), after free photographs of each kind; own designs and own names.

    ~/.venvs/bpy/bin/python scripts/blender/build_boats.py --out <scratch> [--only boat_sail,boat_fishing,boat_ferry,boat_tug,boat_cargo,boat_speed,sea_lighthouse,sea_buoy,sea_pontoon]

- `boat_sail`    cruising sloop, 11 x 3.5 m, mast 14.5 m, mainsail and jib drawing
- `boat_fishing` wooden double-ender of the southern seas, 8.4 x 2.9 m, painted in five colours, wheelhouse, nets, floats
- `boat_ferry`   harbour ferry, 28 x 8 m, two decks of seats, wheelhouse, funnel
- `boat_tug`     harbour tug, 24 x 9.4 m, black hull with tyres and a rubber bow
- `boat_cargo`   container feeder, 118 x 19 m, stacks of boxes, cranes, white castle aft
- `boat_speed`   open motor boat, 7.4 x 2.5 m
- `sea_lighthouse` on its rock, 27 m; `sea_buoy` 5 m; `sea_pontoon` 24 m of marina with piles, lamps and cleats
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_motor import both, seat  # noqa: E402
from craft_kit import ROPE, TEAK, UNDER, Craft  # noqa: E402

WHITE, RED = "#f1f0ea", "#b3221b"
ease = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))


def sail(k, tack, head, clew, belly, color="#f3f0e6", seams=9, roach=0.0, side=1):
    """A sail between three corners, hollowed by the wind toward `side`, its cloths sewn across."""
    A, H, C = (np.asarray(p, float) for p in (tack, head, clew))
    n, m = seams * 3 + 1, 13
    luff, leech = A + (H - A) * np.linspace(0, 1, n)[:, None], C + (H - C) * np.linspace(0, 1, n)[:, None]
    leech = leech + (C - A) / np.linalg.norm(C - A) * (roach * np.sin(np.linspace(0, math.pi, n)))[:, None]
    u = np.linspace(0, 1, m)
    grid = luff[:, None] * (1 - u)[None, :, None] + leech[:, None] * u[None, :, None]
    deep = belly * np.sin(math.pi * u**0.75)[None] * np.sin(math.pi * np.clip(np.linspace(0.12, 1, n), 0, 1)) [:, None]
    grid[..., 1] += side * deep
    f = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(n - 1) for i in range(m - 1)]
    v = grid.reshape(-1, 3)
    k.add(v + (0, 0.004, 0), f, color, "cloth", rank=0)
    k.add(v - (0, 0.004, 0), [q[::-1] for q in f], color, "cloth", rank=0)
    for j in range(3, n - 1, 3):
        k.tube(grid[j], 0.009, "#d6d0c0", "cloth", 4)
    k.tube(leech + np.column_stack([np.zeros(n), np.zeros(n), np.zeros(n)]), 0.014, "#d6d0c0", "cloth", 5)
    return grid


def sloop():
    k = Craft()
    c = k.hull(dict(L=11.0, B=3.5, n=56, sheer=lambda t: 1.02 + 0.42 * t**2 + 0.10 * (1 - t) ** 2, keel=lambda t: -0.75 * math.sin(math.pi * min(1, max(0, (t + 0.10) / 1.12))) ** 0.6 + (0.30 if t < 0.02 else 0) , rake=1.5, back=0.35,
                    beam=lambda t: (0.72 + 0.28 * float(ease(t / 0.42))) * (1 - max(0, (t - 0.42) / 0.58) ** 2.3), full=lambda t: 0.42 + 0.42 * t**2, m=9,
                    bands=[(0.0, "#8d2a22"), (0.10, "#1d3557"), ("-0.30", WHITE), ("-0.24", "#1d3557"), (None, WHITE)]))
    k.deck(0.06, TEAK, "wood", rail=("#b98d58", "wood", 0.028))
    # coach roof with long low windows, cockpit
    k.house(k.plan(-1.1, 3.1, 2.0, 1.3, 0.3), 1.0, 1.55, WHITE, [("s", -1.6, -0.5, 0.18, 0.40), ("s", -0.2, 0.9, 0.18, 0.40), ("s", 1.2, 1.7, 0.20, 0.38)], 0.16, None, thick=0.05, joint=0.03)
    roof = k.plan(-1.1, 3.1, 2.0, 1.3, 0.3)
    m = roof.mean(0)
    r = (roof - m) * (1 - 0.16 * 0.55) + m
    rows = [np.column_stack([(r - m) * s + m, np.full(len(r), 1.55 + 0.10 * (1 - s**2))]) for s in (1.0, 0.8, 0.5, 0.2)]
    k.rows(rows, WHITE)
    k.lid(rows[-1], WHITE)
    for x in (0.3, 1.7):
        k.box((x, 0, 1.68), (0.55, 0.55, 0.05), "#2b3338", "glass", 0.02)
        k.box((x, 0, 1.66), (0.62, 0.62, 0.04), "#c9ced1", "steel", 0.02)
    k.box((-0.95, 0, 1.52), (0.75, 0.75, 0.14), TEAK, "wood", 0.03)
    for y in (-1.02, 1.02):  # cockpit: benches, coaming
        k.box((-2.9, y, 1.10), (2.9, 0.50, 0.12), TEAK, "wood", 0.02)
        k.box((-2.9, y * 1.26, 1.24), (3.1, 0.07, 0.34), WHITE, "paint", 0.03)
        k.lathe([(1.40, 0.10), (1.46, 0.07), (1.52, 0.07), (1.56, 0.09), (1.57, 0.0)], (-1.9, y * 1.28, 0), "#cfd3d6", "chrome", "Z", 16)
    k.box((-2.9, 0, 0.98), (2.8, 1.5, 0.03), "#cbb48c", "wood", 0.0)
    t = np.linspace(0, math.tau, 33)
    k.tube(np.column_stack([np.full(33, -4.0) , np.cos(t) * 0.55, 1.55 + np.sin(t) * 0.55]), 0.017, "#d9dcde", "chrome", 6, caps=False)
    for a in np.linspace(0, math.tau, 6, endpoint=False):
        k.bar((-4.0, 0, 1.55), (-4.0, math.cos(a) * 0.55, 1.55 + math.sin(a) * 0.55), 0.008, "#d9dcde", "chrome", 5)
    k.box((-3.9, 0, 1.28), (0.16, 0.22, 0.7), WHITE, "paint", 0.05)
    # mast, boom, rig
    mast, top = 1.35, 15.4
    k.tube([(mast, 0, 1.6), (mast, 0, 9), (mast - 0.05, 0, top)], [0.085, 0.08, 0.055], "#dfe2e4", "steel", 12)
    k.tube([(mast - 0.05, 0, 2.75), (-3.0, 0, 2.62)], 0.065, "#dfe2e4", "steel", 10)
    for z, w in ((6.3, 0.95), (10.8, 0.72)):
        k.tube([(mast, -w, z + 0.10), (mast, 0, z), (mast, w, z + 0.10)], 0.028, "#dfe2e4", "steel", 8)
        both(k, lambda: k.tube([(mast, -1.62, 1.35), (mast, -w, z + 0.10), (mast, -0.02, z + 4.2)], 0.007, "#aeb3b7", "steel", 4))
    k.bar((5.25, 0, 1.45), (mast, 0, 14.9), 0.008, "#aeb3b7", "steel", 4)
    k.bar((-5.35, 0, 1.10), (mast, 0, top), 0.007, "#aeb3b7", "steel", 4)
    sail(k, (mast - 0.12, 0, 2.95), (mast - 0.10, 0, 15.1), (-2.95, 0.25, 2.80), 0.55, roach=0.45)
    sail(k, (5.10, 0, 1.75), (mast + 0.35, 0, 13.6), (0.55, 0.75, 2.05), 0.60)
    k.line((-2.6, 0.2, 2.6), (-3.2, 0, 1.2), 0.0, 0.012)
    k.line((0.55, 0.75, 2.05), (-1.9, 1.30, 1.45), 0.0, 0.012)
    both(k, lambda: k.rails(k.deck_line(0.0, 0.10, 0.03, 0.88, 14), 0.62, "#cfd3d6", 2, 1.7, 0.009, "chrome"))
    for x0, w in ((4.95, 0.42), (-5.2, 1.05)):  # pulpit and pushpit
        z = 1.42 if x0 > 0 else 1.10
        k.tube([(x0 - 0.75 * np.sign(x0), -w - 0.25, z), (x0 - 0.7 * np.sign(x0), -w - 0.2, z + 0.62), (x0, -w * 0.6, z + 0.64), (x0, w * 0.6, z + 0.64), (x0 - 0.7 * np.sign(x0), w + 0.2, z + 0.62), (x0 - 0.75 * np.sign(x0), w + 0.25, z)], 0.014, "#cfd3d6", "chrome", 6)
    k.flag((-5.35, 0, 2.35), ("#1d3557", WHITE, RED), 0.7, 0.45)
    k.bar((-5.33, 0, 1.1), (-5.35, 0, 2.4), 0.012, "#dfe2e4", "paint", 6)
    k.ring_buoy((-5.2, -0.75, 1.55), "X", 0.28)
    for s in (False, True):
        k.decal(k.flank, "Cantilena", -3.2, 0.72, 0.26, "#1d3557", flip=s)
    k.decal(lambda p: np.column_stack([p[:, 0], np.full(len(p), 0.55), p[:, 1]]), "M 27", -0.4, 8.6, 0.6, "#23527e")
    del c
    return k.done("boat_sail", reach=0.8)


def fishing():
    k = Craft()
    blue, sky, yellow = "#1f5e97", "#63b2c9", "#e7b637"
    k.hull(dict(L=8.4, B=2.9, n=56, sheer=lambda t: 0.92 + 1.05 * abs(2 * t - 0.92) ** 2.6 * (1.1 if t > 0.46 else 0.75), keel=lambda t: -0.55 + 0.9 * max(0, t - 0.93) / 0.07 * 0.6 + 0.5 * max(0, 0.06 - t) / 0.06, rake=0.55, back=0.35, m=8,
                beam=lambda t: math.sin(math.pi * min(1, max(0, 0.035 + t * 0.965))) ** 0.62, full=lambda t: 0.40 + 0.5 * abs(2 * t - 0.95) ** 3, bands=[(0.02, "#7c2620"), ("-0.42", blue), ("-0.36", yellow), ("-0.20", RED), ("-0.14", WHITE), (None, sky)]))
    k.deck(0.32, "#b79468", "wood", inside=sky, rail=(RED, "paint", 0.045))
    for t in np.arange(0.08, 0.94, 0.055):  # ribs under the rail
        p = k.deck_line(0.0, 0.08, t, t + 0.001, 2)[0]
        both(k, lambda: k.box(p - (0, 0, 0.17), (0.06, 0.06, 0.30), WHITE, "paint", 0.008))
    # stem posts, tall and painted
    for s, h in ((1, 0.75), (-1, 0.40)):
        z = 1.80 if s > 0 else 1.50
        at = lambda zz: k.edge(1.0 if s > 0 else 0.0, zz)[0] + 0.03 * s
        path = np.array([(at(z - 1.15), 0, z - 1.15), (at(z - 0.45), 0, z - 0.45), (at(z) + 0.02 * s, 0, z + h * 0.45), (at(z) - 0.10 * s, 0, z + h)])
        k.tube(path, [0.10, 0.10, 0.085, 0.05], RED, "paint", 10)
        k.dome(path[-1], (0.075, 0.075, 0.06), yellow, "paint", 12, 5)
    # the eye that watches the way
    for flip in (1, -1):
        p = k.flank([(3.25, 1.12)])[0]
        for r, col, o in ((0.13, WHITE, 0.0), (0.085, "#1c4f86", 0.008), (0.04, "#0c0d0f", 0.014)):
            k.dome(p * (1, flip, 1), (r, r * 0.75, 0.012 + o), col, "paint", 18, 4, (0.45, -flip * 1.0, -0.15))
    k.house(k.plan(-1.75, -0.25, 1.35, 0.12, 0.10), 0.62, 2.45, WHITE, [("f", -0.52, -0.06, 1.05, 1.55), ("f", 0.06, 0.52, 1.05, 1.55), ("s", -0.10, 0.50, 1.05, 1.55), ("b", -0.30, 0.30, 0.10, 1.55)], 0.03, sky, 0.16, thick=0.05)
    k.box((-1.0, -0.69, 1.05), (1.40, 0.02, 0.10), blue, "paint", 0.004)
    k.box((-1.0, 0.69, 1.05), (1.40, 0.02, 0.10), blue, "paint", 0.004)
    k.box((0.75, 0, 0.72), (1.30, 1.25, 0.24), sky, "paint", 0.03)
    k.box((0.75, 0, 0.86), (1.40, 1.35, 0.06), RED, "paint", 0.02)
    # mast, derrick, wires with pennants
    k.tube([(1.75, 0, 0.6), (1.75, 0, 4.7)], [0.07, 0.045], "#a4703d", "wood", 10)
    k.tube([(1.65, 0, 1.5), (-2.9, 0.35, 3.25)], [0.05, 0.035], "#a4703d", "wood", 8)
    for a, b in (((1.75, 0, 4.6), (4.15, 0, 2.2)), ((1.75, 0, 4.6), (-4.1, 0, 1.7)), ((1.75, 0, 4.6), (1.3, -1.4, 0.95)), ((1.75, 0, 4.6), (1.3, 1.4, 0.95)), ((1.75, 0, 4.5), (-2.9, 0.35, 3.25))):
        k.line(a, b, 0.05, 0.010)
    for i, x in enumerate(np.linspace(0.15, 0.85, 9)):
        p = np.array([1.75, 0, 4.6]) * (1 - x) + np.array([-4.1, 0, 1.7]) * x - (0, 0, 0.2 * x * (1 - x) + 0.01)
        col = (RED, yellow, blue, WHITE)[i % 4]
        v = [p + (-0.11, 0, 0.055), p + (0.11, 0, -0.055), p + (0.02, 0.05, -0.30)]
        k.add(v, [(0, 1, 2)], col, "cloth")
        k.add(v, [(2, 1, 0)], col, "cloth")
    # nets with floats, crates of fish, coils, lamps for the night
    rnd = np.random.default_rng(3)
    for i in range(16):
        a = rnd.uniform(0, math.tau, 6)
        c = np.array([-2.75 + rnd.normal(0, 0.24), rnd.normal(0, 0.25), 0.66 + 0.02 * i])
        k.tube(np.column_stack([c[0] + np.cos(np.sort(a)) * rnd.uniform(0.2, 0.5), c[1] + np.sin(np.sort(a)) * rnd.uniform(0.2, 0.45), c[2] + rnd.uniform(0, 0.08, 6)]), 0.035, ("#2f7d6b", "#3b8f76", "#276352")[i % 3], "cloth", 6)
    for i in range(11):
        k.dome((-2.75 + rnd.normal(0, 0.3), rnd.normal(0, 0.3), 0.95), (0.07, 0.07, 0.06), "#e9782a", "rubber", 10, 5)
    for i, (x, y) in enumerate(((2.55, 0.35), (2.55, -0.30), (2.62, 0.02), (0.45, 0.95))):
        z = 0.75 + (0.24 if i == 2 else 0)
        col = ("#2f6fb0", "#e8e4d8", "#d0692a", "#2f6fb0")[i]
        for sy in (-1, 1):
            k.box((x, y + sy * 0.16, z), (0.52, 0.025, 0.20), col, "rubber", 0.005)
            k.box((x + sy * 0.25, y, z), (0.025, 0.33, 0.20), col, "rubber", 0.005)
        k.box((x, y, z - 0.06), (0.5, 0.32, 0.05), "#9fb0b8", "steel", 0.02)
    for x in (-0.4, -1.6):
        k.lathe([(0, 0.10), (0.16, 0.12), (0.17, 0.0)], (x, 0, 2.62), "#fff1c4", "lamp", "Z", 12)
    both(k, lambda: (k.lathe([(-0.10, 0.16), (-0.13, 0.26), (0.0, 0.33), (0.13, 0.26), (0.10, 0.16), (-0.10, 0.16)], k.flank([(-0.6, 0.62)])[0] + (0, -0.14, 0), "#17181a", "rubber", "Y", 20), k.line(k.flank([(-0.6, 0.9)])[0] + (0, -0.12, 0), k.flank([(-0.6, 0.98)])[0], 0, 0.014)))
    for s in (False, True):
        k.decal(k.flank, "MARISOL", 2.0, 0.92, 0.15, WHITE, flip=s, off=0.01)
    k.flag((-4.2, 0, 2.55), (blue, WHITE, RED), 0.5, 0.35)
    k.bar((-4.18, 0, 1.6), (-4.2, 0, 2.6), 0.015, "#a4703d", "wood", 6)
    return k.done("boat_fishing", reach=0.7)


def ferry():
    k = Craft()
    navy, band = "#17325c", "#d8432f"
    k.hull(dict(L=28, B=8, n=56, sheer=lambda t: 2.1 + 0.9 * max(0, t - 0.6) ** 1.6 * 2.6, keel=lambda t: -1.4 + 1.2 * max(0, 0.12 - t) / 0.12, rake=1.6, m=9,
                beam=lambda t: (0.94 + 0.06 * float(ease(t / 0.25))) * (1 - max(0, (t - 0.55) / 0.45) ** 2.5), full=lambda t: 0.22 + 0.6 * max(0, t - 0.45) ** 1.3, bands=[(0.12, "#7c2620"), (1.15, navy), (1.42, band), (None, WHITE)]))
    k.deck(0.05, "#5f7a72", "paint", rail=("#e9eae6", "paint", 0.05), inset=0.08)
    bays = lambda a, b, n, w, lo, hi: [("s", x - w / 2, x + w / 2, lo, hi) for x in np.linspace(a, b, n)]
    k.house(k.plan(-12.6, 7.6, 6.9, 1.6, 0.35), 2.05, 4.55, WHITE, [*bays(-8.6, 6.0, 8, 1.45, 0.95, 1.85), *[("f", y - 0.7, y + 0.7, 0.95, 1.85) for y in (-1.9, 0, 1.9)], ("b", -0.9, 0.9, 0.15, 2.05)], 0.02, "#dfe1dc", 0.45)
    k.house(k.plan(-6.4, 6.3, 6.2, 1.3, 0.3), 4.65, 6.95, WHITE, [*bays(-4.6, 4.2, 6, 1.35, 0.85, 1.75), *[("f", y - 0.7, y + 0.7, 0.85, 1.75) for y in (-1.7, 0, 1.7)], ("b", -0.8, 0.8, 0.1, 2.0)], 0.03, "#dfe1dc", 0.35)
    k.house(k.plan(1.9, 5.6, 3.9, 0.7, 0.25), 7.05, 9.15, WHITE, [*[("f", y - 0.42, y + 0.42, 0.95, 1.75) for y in (-1.42, -0.47, 0.47, 1.42)], ("s", -1.2, -0.2, 0.95, 1.75), ("s", 0.1, 0.95, 0.95, 1.75)], -0.05, band, 0.3)
    # upper open deck aft: benches, awning on posts, people's rails
    aft = [(-6.5, -3.45, 4.70), (-12.4, -3.45, 4.70), (-12.7, -3.0, 4.70), (-12.7, 3.0, 4.70), (-12.4, 3.45, 4.70), (-6.5, 3.45, 4.70)]
    k.rails(aft, 1.05, WHITE, 4, 1.5, 0.022)
    for x in np.arange(-11.6, -7.0, 1.15):
        for y in (-2.0, 0.0, 2.0):
            k.box((x, y, 5.12), (0.42, 1.55, 0.05), TEAK, "wood", 0.01)
            k.box((x - 0.22, y, 5.42), (0.05, 1.55, 0.42), TEAK, "wood", 0.01, ("Y", -10))
            both(k, lambda: k.box((x - 0.05, -abs(y) - 0.6 if y else -0.6, 4.90), (0.4, 0.05, 0.42), "#c9cdcf", "steel", 0.01)) if y >= 0 else None
    k.box((-9.6, 0, 7.02), (5.6, 6.6, 0.07), "#e8e2d0", "cloth", 0.02)
    for x in (-12.2, -9.6, -7.0):
        for y in (-3.2, 3.2):
            k.bar((x, y, 4.7), (x, y, 7.0), 0.045, WHITE, "paint", 8)
    k.rails([(-6.2, -2.9, 7.08), (1.6, -2.9, 7.08)], 1.0, WHITE, 3, 1.5, 0.02)
    k.rails([(-6.2, 2.9, 7.08), (1.6, 2.9, 7.08)], 1.0, WHITE, 3, 1.5, 0.02)
    k.rails([(-6.2, -2.9, 7.08), (-6.2, 2.9, 7.08)], 1.0, WHITE, 3, 1.5, 0.02)
    # funnel, mast, boats of orange canvas, rings
    egg = lambda s, z, dx=0: np.column_stack([np.cos(np.linspace(0, math.tau, 32, endpoint=False)) * 1.25 * s - 2.4 + dx, np.sin(np.linspace(0, math.tau, 32, endpoint=False)) * 0.72 * s, np.full(32, z)])
    k.rows([egg(1.0, 7.05), egg(0.97, 8.55, -0.12)], navy)
    k.rows([egg(0.97, 8.55, -0.12), egg(0.94, 9.35, -0.2)], band)
    k.rows([egg(0.94, 9.35, -0.2), egg(0.92, 9.75, -0.24)], "#17191b")
    k.lid(egg(0.90, 9.70, -0.24), "#0d0e0f")
    for y in (-0.25, 0.25):
        k.lathe([(9.5, 0.14), (10.15, 0.14), (10.15, 0.10), (9.7, 0.10)], (-2.6, y, 0), "#2a2c2e", "cast", "Z", 14)
    k.tube([(2.6, 0, 9.2), (2.4, 0, 12.6)], [0.09, 0.05], WHITE, "paint", 10)
    for z, w in ((10.4, 1.1), (11.5, 0.7)):
        k.bar((2.5, -w, z), (2.5, w, z), 0.035, WHITE, "paint", 6)
    k.box((2.7, 0, 10.85), (0.16, 1.7, 0.14), "#e9eae6", "paint", 0.03, ("Z", 24))
    k.lathe([(9.3, 0.32), (9.8, 0.36), (10.05, 0.22), (10.12, 0)], (4.6, -1.1, 0), WHITE, "paint", "Z", 20)
    both(k, lambda: [k.lathe([(-0.65, 0.0), (-0.64, 0.24), (-0.5, 0.32), (0.5, 0.32), (0.64, 0.24), (0.65, 0.0)], (x, -2.45, 7.55), "#f4f2ec", "paint", "X", 18) for x in (-4.8, -3.0)])
    both(k, lambda: [k.ring_buoy((x, -3.52, 5.2 if x < -6 else 3.45), "Y", 0.34) for x in (-9.5, -11.4)])
    both(k, lambda: [k.fender(k.flank([(x, 1.7)])[0] + (0, -0.16, 0), 0.17, 0.9, "#1b1c1e") for x in (-9, -4.5, 0, 4.5)])
    k.rails([*k.deck_line(0, 0.15, 0.78, 1.0, 9)], 1.0, WHITE, 3, 1.3, 0.02)
    k.rails([*(k.deck_line(0, 0.15, 0.78, 1.0, 9) * (1, -1, 1))], 1.0, WHITE, 3, 1.3, 0.02)
    k.lathe([(3.0, 0.22), (3.35, 0.22), (3.4, 0.34), (3.5, 0.34), (3.5, 0)], (11.0, 0, -0.05), "#2b2d30", "cast", "Z", 16)
    for s in (False, True):
        k.decal(k.flank, "HARBOUR LINE", 0.0, 1.78, 0.42, navy, flip=s, off=0.012)
    k.flag((-13.9, 0, 4.9), (navy, WHITE, band), 1.3, 0.85)
    k.bar((-13.8, 0, 2.1), (-13.9, 0, 5.0), 0.03, WHITE, "paint", 6)
    return k.done("boat_ferry", reach=1.5)


def tug():
    k = Craft()
    k.hull(dict(L=24, B=9.4, n=52, sheer=lambda t: 1.75 + 1.75 * max(0, t - 0.35) ** 1.7 * 2.0 + 0.2 * (1 - t) ** 3, keel=lambda t: -2.0, rake=0.8, back=0.5, m=8,
                beam=lambda t: (1 - max(0, (t - 0.55) / 0.45) ** 3.2 * 0.93) * (0.80 + 0.20 * float(ease(t / 0.2))), full=lambda t: 0.22 + 0.25 * t**2, bands=[(0.05, "#8b2a20"), ("-0.95", "#15181b"), ("-0.88", WHITE), (None, "#15181b")]))
    k.deck(0.95, "#6d3a30", "paint", inside="#c8a24a", rail=("#15181b", "rubber", 0.16), inset=0.16)
    for i, t in enumerate(np.linspace(0.05, 0.92, 15)):  # tyres on chains
        p = k.deck_line(0.75, -0.18, t, t + 0.002, 2)
        d = p[1] - p[0]
        turn = math.degrees(math.atan2(d[1], d[0]))
        for s in (0, 1):
            def tyre():
                k.lathe([(-0.12, 0.24), (-0.16, 0.40), (0.0, 0.50), (0.16, 0.40), (0.12, 0.24), (-0.12, 0.24)], (0, 0, 0), "#1c1d1f", "rubber", "Y", 20)
                k.line((-0.2, 0.05, 0.45), (-0.25, 0.25, 1.05), 0, 0.02, "#55585b", "steel", 4)
            k.place(lambda: k.place(tyre, p[0], turn), flip_y=bool(s))
    k.house(k.plan(-3.2, 6.6, 5.6, 1.2, 0.4), 1.6, 4.55, WHITE, [*[("s", x - 0.35, x + 0.35, 1.25, 1.95) for x in (-3.0, -0.6, 1.0, 2.6)], *[("f", y - 0.4, y + 0.4, 1.35, 2.05) for y in (-1.5, 0, 1.5)], ("s", -2.2, -1.4, 0.15, 2.15), ("b", -0.45, 0.45, 0.15, 2.15)], 0.04, "#a33226", 0.35)
    k.house(k.plan(0.4, 5.2, 4.2, 0.9, 0.4), 4.68, 7.35, WHITE, [*[("f", y - 0.48, y + 0.48, 1.1, 2.15) for y in (-1.55, -0.52, 0.52, 1.55)], ("s", -1.9, -0.9, 1.1, 2.15), ("s", -0.6, 0.4, 1.1, 2.15), ("s", 0.65, 1.4, 1.1, 2.15), ("b", -1.3, 1.3, 1.1, 2.15)], -0.06, "#a33226", 0.35)
    k.rails([(0.2, -2.95, 4.68), (-3.3, -2.95, 4.68), (-3.3, 2.95, 4.68), (0.2, 2.95, 4.68)], 1.05, WHITE, 3, 1.2, 0.022)
    for y in (-1.75, 1.75):  # funnels
        k.lathe([(4.6, 0.46), (6.6, 0.44), (6.6, 0.40)], (-1.9, y, 0), "#c8a24a", "paint", "Z", 24)
        k.lathe([(6.6, 0.45), (7.3, 0.43), (7.3, 0.34), (7.0, 0.34)], (-1.9, y, 0), "#15181b", "paint", "Z", 24)
        k.tube([(-1.9, y, 7.0), (-1.95, y, 7.9), (-2.15, y, 8.1)], 0.13, "#2a2c2e", "cast", 10)
    k.tube([(1.2, 0, 7.45), (1.0, 0, 11.4)], [0.12, 0.06], "#c8a24a", "paint", 10)
    for z, w in ((8.6, 1.2), (9.8, 0.9), (10.7, 0.5)):
        k.bar((1.1, -w, z), (1.1, w, z), 0.045, "#c8a24a", "paint", 8)
        for y in (-w, w):
            k.lathe([(z, 0.07), (z + 0.2, 0.07), (z + 0.22, 0)], (1.1, y, 0), "#fff0c8", "lamp", "Z", 10)
    k.box((1.35, 0, 9.2), (0.15, 1.9, 0.14), "#e9eae6", "paint", 0.03, ("Z", -30))
    both(k, lambda: k.lathe([(-0.2, 0.14), (0.05, 0.2), (0.06, 0.0)], (4.3, -1.5, 7.75), "#fff0c8", "lamp", "X", 14))
    # winch, tow hook, ropes, bitts
    k.lathe([(-0.9, 0.62), (-0.82, 0.62), (-0.82, 0.30), (0.82, 0.30), (0.82, 0.62), (0.9, 0.62), (0.9, 0)], (-5.2, 0, 1.75), "#7d8286", "steel", "Y", 28)
    for i, r in enumerate((0.34, 0.41, 0.48)):
        k.lathe([(y, r + 0.035 * (j % 2)) for j, y in enumerate(np.linspace(-0.8 + i * 0.05, 0.8 - i * 0.05, 26))], (-5.2, 0, 1.75), ROPE, "cloth", "Y", 24)
    for y in (-1.05, 1.05):
        k.box((-5.2, y, 1.35), (1.1, 0.12, 1.3), "#c8a24a", "paint", 0.03)
    for x, z in ((-9.5, 0.9), (8.7, 2.25)):
        for y in (-0.8, 0.8):
            k.lathe([(z - 0.1, 0.20), (z + 0.6, 0.20), (z + 0.62, 0.26), (z + 0.72, 0.26), (z + 0.72, 0)], (x, y, 0), "#15181b", "cast", "Z", 18)
        k.bar((x, -1.2, z + 0.35), (x, 1.2, z + 0.35), 0.09, "#15181b", "cast", 10)
    a = np.linspace(0, 7 * math.tau, 90)
    k.tube(np.column_stack([-8.0 + np.cos(a) * (0.35 + a * 0.012), 1.9 + np.sin(a) * (0.35 + a * 0.012), 0.95 + a * 0.004]), 0.045, ROPE, "cloth", 6)
    both(k, lambda: k.ring_buoy((-1.0, -2.95, 3.5), "Y", 0.36))
    k.decal(lambda p: np.column_stack([p[:, 0], np.full(len(p), -2.86), p[:, 1]]), "BASSO", 3.4, 4.05, 0.36, "#15181b")
    k.decal(lambda p: np.column_stack([p[:, 0], np.full(len(p), -2.86), p[:, 1]]), "BASSO", 3.4, 4.05, 0.36, "#15181b", flip=True)
    k.flag((-11.5, 0, 4.0), (RED, WHITE, "#1d3557"), 1.0, 0.7)
    k.bar((-11.4, 0, 1.2), (-11.5, 0, 4.1), 0.03, WHITE, "paint", 6)
    return k.done("boat_tug", reach=1.3)


BOXES = ("#a8452b", "#c4672e", "#2f5f8f", "#7f8a8f", "#2e7a63", "#8c2f2a", "#d9d5c8", "#3f7fa6", "#c9962f", "#4b545a")


def container(k, x, y, z, color, long=12.19, ribs=True):
    """One steel box, 2.44 x 2.59 m, its flanks corrugated."""
    w, h = 2.44, 2.55
    k.box((x, y, z + h / 2), (long - 0.04, w - 0.04, h - 0.03), color, "paint", 0.0)
    if not ribs:
        return
    for s in (-1, 1):
        n = int(long / 0.62)
        xs = x - long / 2 + 0.3 + np.arange(n) * (long - 0.6) / (n - 1)
        q = np.array([[(u - 0.12, y + s * w / 2, z + 0.16), (u + 0.12, y + s * w / 2, z + 0.16), (u + 0.12, y + s * w / 2, z + h - 0.16), (u - 0.12, y + s * w / 2, z + h - 0.16)][:: s * -1] for u in xs])
        q[..., 1] += s * 0.03
        k.quads(q, color, "paint")


def cargo():
    k = Craft()
    hull = "#1f3b54"
    k.hull(dict(L=118, B=19, n=72, sheer=lambda t: 5.6 + (2.6 * float(ease((t - 0.88) / 0.05))), keel=lambda t: -4.0, rake=5.0, back=1.4, m=9,
                beam=lambda t: (0.86 + 0.14 * float(ease(t / 0.12))) * (1 - max(0, (t - 0.78) / 0.22) ** 2.2), full=lambda t: 0.06 + 0.75 * max(0, t - 0.74) ** 1.1 + 0.12 * max(0, 0.12 - t), bands=[(0.9, "#8b2a20"), (1.05, WHITE), (None, hull)]))
    k.deck(0.02, "#7a3b30", "paint", rail=None, inset=0.05)
    rnd = np.random.default_rng(11)
    bays = np.arange(-30.5, 46, 12.9)
    for j, x in enumerate(bays):
        rows = 7 if j < 5 else 5
        k.box((x, 0, 6.15), (12.3, rows * 2.5, 1.2), "#6f3a30", "paint", 0.0)  # the coaming and its hatch
        for r in range(rows):
            y = (r - (rows - 1) / 2) * 2.5
            high = int(rnd.integers(1, 5 if j < 4 else 4)) if j != 2 else 4
            for t in range(high):
                col = BOXES[int(rnd.integers(0, len(BOXES)))]
                edge = r in (0, rows - 1) or t == high - 1
                if rnd.random() < 0.25:
                    for s in (-1, 1):
                        container(k, x + s * 3.05, y, 6.8 + t * 2.6, BOXES[int(rnd.integers(0, len(BOXES)))], 6.06, edge)
                else:
                    container(k, x, y, 6.8 + t * 2.6, col, 12.19, edge)
        for y in (-rows * 1.25 - 0.2, rows * 1.25 + 0.2):  # lashing bridges
            k.box((x - 6.45, y, 9.2), (0.25, 0.25, 5.2), "#d9d5c8", "paint", 0)
        k.box((x - 6.45, 0, 11.7), (0.3, rows * 2.5 + 0.4, 0.25), "#d9d5c8", "paint", 0)
    # the castle: floors with their windows, bridge with wings
    for i in range(4):
        z = 5.6 + i * 2.75
        w, x1 = 14.5 - i * 0.6, -38.6 - i * 0.25
        k.house(k.plan(-51.0 + i * 0.7, x1, w, 0.15, 0.3), z, z + 2.7, WHITE, [*[("f", y - 0.35, y + 0.35, 1.05, 1.75) for y in np.linspace(-w / 2 + 1.2, w / 2 - 1.2, 7)], *[("s", q - 0.35, q + 0.35, 1.05, 1.75) for q in np.linspace(-4.4, 4.4, 5)]], 0.0, "#6f3a30" if i < 3 else WHITE, 0.55)
        z2 = z + 2.85
        w2 = w / 2 + 0.5
        k.rails([(-51.0 + i * 0.7, -w2, z2), (x1 + 0.3, -w2, z2), (x1 + 0.3, w2, z2), (-51.0 + i * 0.7, w2, z2)], 1.0, WHITE, 2, 3.0, 0.03)
    z = 16.7
    k.house(k.plan(-46.5, -39.0, 12.4, 0.5, 0.3), z, z + 2.9, WHITE, [*[("f", y - 0.72, y + 0.72, 1.0, 2.2) for y in np.linspace(-5.0, 5.0, 7)], *[("s", q - 0.7, q + 0.7, 1.0, 2.2) for q in (-1.8, 0.2, 2.2)]], -0.04, WHITE, 0.4)
    for s in (-1, 1):
        k.box((-40.6, s * 7.9, z + 0.05), (2.6, 3.4, 0.2), WHITE, "paint", 0.02)
        k.box((-39.35, s * 7.9, z + 0.65), (0.12, 3.4, 1.1), WHITE, "paint", 0.02)
        k.box((-40.6, s * 9.55, z + 0.65), (2.6, 0.12, 1.1), WHITE, "paint", 0.02)
        k.box((-48.3, s * 6.9, 10.6), (6.2, 2.1, 1.7), "#e2571f", "paint", 0.6)  # lifeboats
        k.box((-48.3, s * 6.9, 11.6), (3.8, 1.6, 0.8), "#e2571f", "paint", 0.35)
        for x in (-50.6, -46.0):
            k.tube([(x, s * 5.8, 9.4), (x, s * 6.0, 12.6), (x, s * 7.0, 13.0)], 0.14, WHITE, "paint", 8)
    k.box((-52.9, 0, 12.8), (3.4, 5.0, 14.0), "#1f3b54", "paint", 0.4)
    k.box((-52.9, 0, 17.2), (3.44, 5.04, 1.6), "#c9962f", "paint", 0.4)
    for y in (-1.2, 0, 1.2):
        k.lathe([(19.5, 0.35), (21.2, 0.35), (21.2, 0.27), (20, 0.27)], (-52.9, y, 0), "#2a2c2e", "cast", "Z", 14)
    k.tube([(-43.5, 0, 19.6), (-43.5, 0, 28.0)], [0.35, 0.16], WHITE, "paint", 10)
    for zz, w in ((22.5, 2.6), (25.0, 1.7)):
        k.bar((-43.5, -w, zz), (-43.5, w, zz), 0.10, WHITE, "paint", 8)
    k.box((-43.0, 0, 23.6), (0.3, 3.6, 0.3), "#e9eae6", "paint", 0.05, ("Z", 20))
    k.box((-43.0, 0, 26.0), (0.3, 2.4, 0.25), "#e9eae6", "paint", 0.05, ("Z", -35))
    # two deck cranes, the fore mast, windlass, anchor
    for x in (-11.15, 27.6):
        k.lathe([(5.6, 1.15), (17.5, 1.05), (17.5, 1.5), (18.2, 1.5), (18.2, 0)], (x, -8.0, 0), "#d9d5c8", "paint", "Z", 22)
        k.box((x, -8.0, 20.0), (2.6, 2.4, 3.6), "#d9d5c8", "paint", 0.1)
        k.box((x + 1.32, -7.2, 20.5), (0.05, 0.8, 1.2), "#1a242b", "glass", 0.02)
        for y in (-8.7, -7.3):
            k.box((x + 11.5, y, 20.2), (21.5, 0.35, 0.7), "#d9d5c8", "paint", 0.02, ("Y", -3))
        for i in range(12):
            k.bar((x + 2.0 + i * 1.7, -8.7 if i % 2 else -7.3, 19.8 + i * 0.09), (x + 3.7 + i * 1.7, -7.3 if i % 2 else -8.7, 19.9 + i * 0.09), 0.10, "#d9d5c8", "paint", 6)
        k.bar((x, -8.0, 22.2), (x + 21.8, -8.0, 21.3), 0.05, "#3a3d40", "steel", 5)
    k.tube([(53.0, 0, 8.2), (53.0, 0, 17.0)], [0.3, 0.12], WHITE, "paint", 10)
    k.rails([*k.deck_line(0, 0.3, 0.90, 1.0, 9)], 1.1, WHITE, 3, 2.0, 0.035)
    k.rails([*(k.deck_line(0, 0.3, 0.90, 1.0, 9) * (1, -1, 1))], 1.1, WHITE, 3, 2.0, 0.035)
    for y in (-2.2, 2.2):
        k.lathe([(-0.8, 0.7), (0.8, 0.7), (0.8, 0)], (50.5, y, 9.0), "#4b545a", "cast", "Y", 18)
    def anchor():
        p = k.flank([(51.5, 5.4)])[0]
        k.box(p + (0, -0.25, -0.6), (0.35, 0.3, 1.9), "#26282a", "cast", 0.05)
        k.tube([p + (-1.0, -0.3, -0.7), p + (-0.5, -0.35, -1.5), p + (0.5, -0.35, -1.5), p + (1.0, -0.3, -0.7)], 0.18, "#26282a", "cast", 8)
    both(k, anchor)
    for s in (False, True):
        k.decal(k.flank, "MELODY LINES", 4.0, 3.2, 2.5, WHITE, flip=s, off=0.03)
    return k.done("boat_cargo", reach=4.0, rays=24)


def speed():
    k = Craft()
    k.hull(dict(L=7.4, B=2.5, n=52, sheer=lambda t: 0.80 + 0.28 * t**2, keel=lambda t: -0.42 + 0.35 * max(0, t - 0.7) / 0.3, rake=1.3, m=8, beam=lambda t: (0.90 + 0.10 * float(ease(t / 0.3))) * (1 - max(0, (t - 0.45) / 0.55) ** 2.6), full=lambda t: 0.36 + 0.5 * t**2,
                bands=[(0.05, "#17191c"), ("-0.34", "#ffffff", "livery"), ("-0.27", "#c9ced2", "steel"), (None, WHITE)]))
    k.deck(0.03, WHITE, "paint", rail=("#c9ced2", "chrome", 0.022), inset=0.02)
    # the open cockpit: a tub cut in the deck reads as its dark lip and its floor above; here a coaming around lowered teak
    tub = k.plan(-2.9, 0.75, 1.85, 0.35, 0.25)
    k.rows([np.column_stack([tub, np.full(len(tub), z)]) for z in (0.80, 1.06)], WHITE)
    from real_kit import grown
    inner = grown(tub, -0.06)
    k.rows([np.column_stack([tub, np.full(len(tub), 1.06)]), np.column_stack([inner, np.full(len(tub), 1.06)])], "#c9ced2", "chrome")
    k.rows([np.column_stack([inner, np.full(len(tub), z)]) for z in (1.06, 0.84)], "#8a4a2c", "cloth", inward=True)
    k.lid(np.column_stack([inner, np.full(len(tub), 0.845)]), TEAK, "wood")
    for y in (-0.42, 0.42):
        seat(k, -0.45, y, 0.96, 0.50, "#e6dfd0")
    seat(k, -2.35, 0.0, 0.96, 1.6, "#e6dfd0", True)
    w = np.linspace(-1, 1, 15)
    low = np.column_stack([0.95 - 0.35 * np.abs(w) ** 2, w * 0.92, np.full(15, 1.02)])
    high = np.column_stack([0.40 - 0.35 * np.abs(w) ** 2, w * 0.80, np.full(15, 1.52)])
    k.add(np.vstack([low, high]), [(i, i + 1, i + 16, i + 15) for i in range(14)], "#22303a", "glass")
    k.add(np.vstack([low, high]), [(i + 15, i + 16, i + 1, i) for i in range(14)], "#22303a", "glass")
    k.tube(high, 0.014, "#d9dcde", "chrome", 6)
    k.tube(low, 0.014, "#d9dcde", "chrome", 6)
    k.box((0.45, 0, 1.05), (0.35, 1.55, 0.16), "#6d3c22", "wood", 0.05)
    t = np.linspace(0, math.tau, 25)
    k.tube(np.column_stack([0.12 + np.sin(t) * 0.08, 0.42 + np.cos(t) * 0.17, 1.22 + np.sin(t) * 0.15]), 0.014, "#1d1e21", "cloth", 6, caps=False)
    for y in (-0.36, 0.36):  # the fore deck in planks, its hatch; the engine at the stern
        for i in range(5):
            x1 = 3.1 - abs(y + (i - 2) * 0.15) * 1.0
            k.box(((1.2 + x1) / 2, y + (i - 2) * 0.13, 1.0 + (1.2 + x1) / 2 * 0.012), (x1 - 1.2, 0.12, 0.02), TEAK, "wood", 0.004)
    k.box((-3.35, 0, 1.12), (0.85, 1.5, 0.50), WHITE, "paint", 0.12)
    k.box((-3.95, 0, 0.95), (0.55, 0.42, 0.95), "#1b1c1f", "paint", 0.12)
    k.box((-3.95, 0, 0.25), (0.22, 0.12, 1.2), "#1b1c1f", "paint", 0.04)
    k.rails(k.deck_line(0, 0.10, 0.66, 0.97, 8), 0.32, "#d9dcde", 1, 0.8, 0.012, "chrome")
    k.rails(k.deck_line(0, 0.10, 0.66, 0.97, 8) * (1, -1, 1), 0.32, "#d9dcde", 1, 0.8, 0.012, "chrome")
    both(k, lambda: k.line(k.deck_line(0, 0.1, 0.1, 0.11, 2)[0], k.deck_line(0, 0.1, 0.1, 0.11, 2)[0] + (0, -0.12, -0.3), 0, 0.01))
    both(k, lambda: k.fender(k.flank([(-1.2, 0.62)])[0] + (0, -0.14, 0.12), 0.10, 0.45))
    return k.done("boat_speed", reach=0.6)


# -- what stands in the water ------------------------------------------------------------------------------------------
def rock(k, r, high, seed=2.0, color="#77736b"):
    from mathutils import Vector, noise
    na, nr = 90, 26
    v = []
    for j in range(nr):
        s = j / (nr - 1)
        for i in range(na):
            a = i * math.tau / na
            d = Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, seed))
            R = r * (1.0 + 0.28 * noise.noise(d) + 0.12 * noise.noise(d * 3.1))
            rr = R * (1 - s * 0.62)
            z = -UNDER * 2 + (high + UNDER * 2) * s**0.75
            p = Vector((rr * math.cos(a), rr * math.sin(a), z))
            q = noise.cell(p * 0.55 + Vector((seed, 0, 0))) * 0.45 + noise.noise(p * 1.1) * 0.55 + noise.noise(p * 3.3) * 0.18
            v.append((p.x + math.cos(a) * q, p.y + math.sin(a) * q, p.z + (q * 0.5 if s < 0.97 else 0)))
    v = np.array(v).reshape(nr, na, 3)
    k.rows(v, color, "stone")
    k.lid(v[-1], color, "stone")
    wet = np.vstack(k.v[-2:-1])[:, 2] < 0.35
    k.c[-2][wet] *= 0.42


def lighthouse():
    from hamlet_kit import Hamlet  # noqa: F401  (its houses set the size of the keeper's door)
    k = Craft()
    rock(k, 8.6, 3.0)
    k.lathe([(2.6, 5.4), (3.3, 5.4), (3.3, 5.2)], (0, 0, 0), "#b9b2a4", "stone", "Z", 48)
    k.lathe([(3.3, 5.2), (3.32, 0)], (0, 0, 0), "#a59f93", "stone", "Z", 48)
    wall = lambda z: 2.75 - 1.05 * ((z - 3.3) / 17.0) ** 0.72
    zs = [3.3, 6.7, 10.1, 13.5, 16.9, 20.3]
    for j, (a, b) in enumerate(zip(zs, zs[1:])):
        k.lathe([(z, wall(z)) for z in np.linspace(a, b, 9)], (0, 0, 0), RED if j % 2 else WHITE, "paint", "Z", 56)
    k.lathe([(3.3, 3.05), (3.75, 3.05), (3.95, 2.8), (3.95, 2.6)], (0, 0, 0), "#8f897d", "stone", "Z", 48)
    # door, windows up the stair
    def opening(a, z, w, h, door=False):
        r = wall(z + h / 2)
        def build():
            k.box((r - 0.02, 0, z + h / 2), (0.30, w + 0.26, h + 0.26), "#d8d2c4", "stone", 0.04)
            k.box((r + 0.12, 0, z + h / 2), (0.06, w, h), "#1f5a4c" if door else "#1c262c", "paint" if door else "glass", 0.01)
            if not door:
                k.box((r + 0.16, 0, z + h / 2), (0.03, 0.05, h), WHITE, "paint", 0)
                k.box((r + 0.16, 0, z + h / 2), (0.03, w, 0.05), WHITE, "paint", 0)
        k.place(build, turn=a)
    opening(0, 3.35, 1.0, 2.1, True)
    for i, z in enumerate((7.6, 11.0, 14.4, 17.6)):
        opening(i * 110 + 20, z, 0.6, 0.95)
    # gallery on brackets, lantern room, dome
    k.lathe([(20.0, 1.72), (20.35, 2.45), (20.62, 2.55), (20.62, 1.4)], (0, 0, 0), "#e9e4d8", "stone", "Z", 48)
    a = np.linspace(0, math.tau, 37)
    k.rails(np.column_stack([np.cos(a) * 2.42, np.sin(a) * 2.42, np.full(37, 20.62)]), 1.05, "#22262a", 4, 0.75, 0.02, "steel")
    k.lathe([(20.62, 1.45), (21.5, 1.45), (21.55, 1.55), (21.62, 1.55), (21.62, 1.3)], (0, 0, 0), RED, "paint", "Z", 40)
    k.lathe([(21.62, 1.32), (23.5, 1.32)], (0, 0, 0), "#24333a", "glass", "Z", 32)
    for i in range(12):
        t = i * math.tau / 12
        k.bar((math.cos(t) * 1.35, math.sin(t) * 1.35, 21.6), (math.cos(t + 0.26) * 1.35, math.sin(t + 0.26) * 1.35, 23.5), 0.028, "#22262a", "steel", 6)
        k.bar((math.cos(t) * 1.35, math.sin(t) * 1.35, 21.6), (math.cos(t - 0.26) * 1.35, math.sin(t - 0.26) * 1.35, 23.5), 0.028, "#22262a", "steel", 6)
    k.lathe([(21.7, 0.35), (21.9, 0.55), *[(21.9 + i * 0.11, 0.55 + 0.05 * (i % 2)) for i in range(12)], (23.3, 0.3), (23.3, 0)], (0, 0, 0), "#fff2c0", "lamp", "Z", 24)
    k.lathe([(23.45, 1.75), (23.55, 1.75), (23.9, 1.45), (24.4, 0.9), (24.75, 0.35), (24.85, 0.28), (25.1, 0.30), (25.3, 0.12), (26.6, 0.03), (26.6, 0)], (0, 0, 0), RED, "paint", "Z", 40)
    # stair in the rock, landing, a store
    for i in range(15):
        k.box((9.4 - i * 0.30, -1.2, 0.35 + i * 0.20), (0.36, 1.3, 0.26), "#b0a99b", "stone", 0.02)
    k.box((10.4, -1.2, 0.1), (1.9, 2.4, 0.5), "#a59f93", "stone", 0.05)
    k.rails([(10.8, -0.5, 0.4), (9.5, -0.5, 0.5), (5.1, -0.5, 3.4)], 0.95, "#22262a", 2, 1.1, 0.022, "steel")
    k.house(k.plan(-4.7, -2.2, 2.4, 0.05, 0.08), 3.3, 5.6, WHITE, [("s", -0.4, 0.4, 0.9, 1.7)], 0.0, RED, 0.18)
    return k.done("sea_lighthouse", reach=1.6)


def buoy():
    k = Craft()
    k.force = 0  # its frame is what tells it from afar
    g = "#1f7a4a"
    k.lathe([(-UNDER, 0.0), (-UNDER, 0.95), (0.35, 1.15), (0.55, 1.15), (0.62, 1.0), (0.62, 0.0)], (0, 0, 0), g, "paint", "Z", 36)
    a = np.linspace(0, math.tau, 33)
    k.tube(np.column_stack([np.cos(a) * 1.15, np.sin(a) * 1.15, np.full(33, 0.42)]), 0.07, "#17191b", "rubber", 8, caps=False)
    for i in range(4):
        t = i * math.tau / 4 + 0.4
        k.bar((math.cos(t) * 0.80, math.sin(t) * 0.80, 0.6), (math.cos(t) * 0.26, math.sin(t) * 0.26, 3.3), 0.035, g, "paint", 8)
    for z, r in ((1.4, 0.65), (2.3, 0.47), (3.3, 0.28)):
        k.tube(np.column_stack([np.cos(a) * r, np.sin(a) * r, np.full(33, z)]), 0.028, g, "paint", 6, caps=False)
    for t in (0.4, 0.4 + math.pi / 2):
        for s in (1, -1):
            k.box((math.cos(t) * 0.0, 0, 2.2), (0.72, 0.03, 0.9), g, "steel", 0.004, ("Z", math.degrees(t) * s)) if s > 0 else None
    k.lathe([(1.0, 0.25), (1.3, 0.24), (1.42, 0.12), (1.45, 0)], (0, 0, 0), "#b08a3a", "chrome", "Z", 18)
    k.lathe([(3.3, 0.30), (3.36, 0.30), (3.40, 0.13), (3.72, 0.13), (3.80, 0.05), (3.80, 0)], (0, 0, 0), "#17191b", "paint", "Z", 18)
    k.lathe([(3.42, 0.14), (3.70, 0.14)], (0, 0, 0), "#8dffb8", "lamp", "Z", 18)
    k.lathe([(4.0, 0.34), (4.55, 0.0)], (0, 0, 0), g, "paint", "Z", 20)
    k.lathe([(4.0, 0.0), (4.001, 0.34)], (0, 0, 0), g, "paint", "Z", 20)
    k.bar((0, 0, 3.8), (0, 0, 4.05), 0.02, g, "paint", 6)
    k.box((0.99, 0, 0.45), (0.02, 0.5, 0.3), WHITE, "paint", 0.0)
    k.force = None
    return k.done("sea_buoy", reach=0.7)


def pontoon():
    k = Craft()
    n, step = 160, 0.15
    rnd = np.random.default_rng(4)
    for i in range(n):  # planks across
        c = ("#a08a6c", "#978062", "#ab9678", "#8d785c")[int(rnd.integers(0, 4))]
        k.box((-12 + (i + 0.5) * step, 0, 0.52), (step - 0.012, 2.35, 0.045), c, "wood", 0.0, None, 0.05)
    for y in (-1.18, 1.18):
        k.box((0, y, 0.42), (24, 0.08, 0.24), "#7a6549", "wood", 0.01)
    for x in np.arange(-10.5, 11, 4.2):
        for y in (-0.72, 0.72):
            k.box((x, y, 0.05), (2.6, 0.75, 0.62), "#c9ccc8", "rubber", 0.10)
    for x in (-9.5, 0.0, 9.5):
        for y in (-1.45, 1.45):
            k.lathe([(-UNDER, 0.17), (2.7, 0.16), (2.7, 0.20), (2.95, 0.03), (2.95, 0)], (x, y, 0), "#8b8f90", "steel", "Z", 18)
            k.lathe([(0.38, 0.27), (0.50, 0.27), (0.50, 0.19)], (x, y, 0), "#23262a", "cast", "Z", 18)
    for x in np.arange(-11, 11.5, 2.75):
        for y in (-1.02, 1.02):
            k.box((x, y, 0.60), (0.09, 0.07, 0.10), "#3b3f43", "cast", 0.01)
            k.tube([(x - 0.17, y, 0.69), (x - 0.08, y, 0.665), (x + 0.08, y, 0.665), (x + 0.17, y, 0.69)], 0.022, "#3b3f43", "cast", 6)
    for x in np.arange(-8.2, 9, 5.5):  # posts of water, power and light
        k.box((x, 0.98, 1.05), (0.20, 0.17, 1.02), "#eceae2", "paint", 0.03)
        k.box((x, 0.98, 1.50), (0.21, 0.18, 0.12), "#fff0c8", "lamp", 0.02)
        k.box((x + 0.105, 0.98, 1.05), (0.01, 0.12, 0.34), "#2f6fb0", "paint", 0.0)
    a = np.linspace(0, 5 * math.tau, 70)
    for x, y in ((-6, -0.6), (3.6, 0.5)):
        k.tube(np.column_stack([x + np.cos(a) * (0.12 + a * 0.008), y + np.sin(a) * (0.12 + a * 0.008), 0.575 + a * 0.0005]), 0.016, ROPE, "cloth", 5)
    k.ring_buoy((11.6, 0.0, 1.35), "X", 0.36)
    k.box((11.66, 0, 1.2), (0.05, 0.10, 1.3), "#eceae2", "paint", 0.01)
    k.box((11.70, 0, 1.4), (0.03, 0.8, 0.85), RED, "paint", 0.02)
    def far():
        k.box((0, 0, 0.49), (24, 2.35, 0.10), "#9a8467", "wood", 0.0)
        for x in np.arange(-10.5, 11, 4.2):
            k.box((x, 0, 0.05), (2.6, 2.1, 0.62), "#c9ccc8", "rubber", 0.0)
        for x in (-9.5, 0.0, 9.5):
            for y in (-1.45, 1.45):
                k.lathe([(-UNDER, 0.17), (2.7, 0.17), (2.95, 0)], (x, y, 0), "#8b8f90", "steel", "Z", 8)
    return k.done("sea_pontoon", far, reach=0.8)


MODELS = {"boat_sail": sloop, "boat_fishing": fishing, "boat_ferry": ferry, "boat_tug": tug, "boat_cargo": cargo, "boat_speed": speed, "sea_lighthouse": lighthouse, "sea_buoy": buoy, "sea_pontoon": pontoon}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
