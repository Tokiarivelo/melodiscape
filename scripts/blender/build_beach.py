"""What stands on a beach and along the sea, at real size (bpy 5), after free photographs of each kind; own designs and own names.

    ~/.venvs/bpy/bin/python scripts/blender/build_beach.py --out <scratch> [--only palm_coconut,palm_royal,palm_young,beach_set,beach_huts,beach_tower,beach_bar,beach_boards,beach_towels,beach_net,sea_rock,sea_boulder]

- `palm_coconut` coconut palm, 11 m, its leaning grey trunk ringed by the scars of the old leaves, 24 fronds of cut leaflets, nuts
- `palm_royal`   straight palm of an avenue, 12 m, smooth pale trunk, green shaft; `palm_young` a clump without a trunk, 3 m
- `beach_set`    parasol of eight cloths, two wooden loungers with their mattresses, a low table; `_blue`, `_sun`: other cloths
- `beach_huts`   four bathing huts in weatherboard under gables; `beach_tower` the lifeguard's hut on stilts, ramp, flag, float
- `beach_bar`    MARISOL: a thatched bar, its counter, stools, shelves of bottles, lamps on a string
- `beach_boards` a rack of surf boards; `beach_towels` two towels, a ball, a bag, a sand castle; `beach_net` a volleyball court
- `sea_rock`     a stack of layered rock, 6 m, weed and wet at its foot; `sea_boulder` three worn boulders, 1.6 m
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402
from craft_kit import Craft  # noqa: E402
from real_kit import smooth_path, srgb  # noqa: E402

UP = np.array([0.0, 0.0, 1.0])
slope = lambda a, b: math.degrees(math.atan2(b, a))
unit = lambda p: np.asarray(p, float) / max(1e-9, float(np.linalg.norm(p)))


def both_sides(k, quads, color, matter="leaf", normal=None, rank=None, vary=0.0):
    """Thin things seen from both sides: every quad twice; `normal` (one for each quad) bends the light like a full crown."""
    q = np.asarray(quads, float)
    n = len(q)
    v = q.reshape(-1, 3)
    f = np.arange(n * 4).reshape(n, 4)
    own = None if normal is None else np.repeat(np.asarray(normal, float), 4, 0)
    k.add(v, f.tolist(), color, matter, own, vary, rank=rank)
    k.add(v, f[:, ::-1].tolist(), color, matter, own, vary, rank=rank)


# -- palms -------------------------------------------------------------------------------------------------------------
def frond(k, root, a, rise, long, droop, color, rnd, leaflets=46, wide=0.78, dead=False):
    """One leaf of a palm: a rib that rises, bends under its weight and hangs; leaflets folded along it, longest in the first third, their tips falling."""
    out = np.array([math.cos(a), math.sin(a), 0.0])
    n = 13
    t = np.linspace(0, 1, n)
    angle = rise - droop * t**1.35  # slope along the rib
    d = long / (n - 1)
    rib = np.vstack([[0, 0, 0], np.cumsum((np.cos(angle[:-1])[:, None] * out + np.sin(angle[:-1])[:, None] * UP) * d, 0)]) + root
    twist = rnd.uniform(-0.35, 0.35)
    side0 = np.cross(UP, out)
    r = 0.036 * (1 - 0.86 * t)
    tube_v, tube_f = [], []
    for j in range(n):
        s, u = side0 * r[j] * 1.5, UP * r[j]
        tube_v += [rib[j] - s, rib[j] + u, rib[j] + s, rib[j] - u]
    for j in range(n - 1):
        for i in range(4):
            tube_f.append((j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i))
    k.add(np.array(tube_v), [f[::-1] for f in tube_f], "#8a6d3c" if dead else "#9aa04a", "leaf", rank=1)
    quads, normals, far = [], [], []
    at = lambda q: np.array([np.interp(q, t, rib[:, i]) for i in range(3)])
    for i in range(leaflets):
        q = 0.13 + 0.87 * (i + 0.5) / leaflets
        p, along = at(q), unit(at(min(1, q + 0.03)) - at(max(0, q - 0.03)))
        up = unit(np.cross(along, side0 * -1))
        up = up if up[2] > 0 else -up
        w = wide * math.sin(math.pi * min(1, (q * 0.86 + 0.13)) ** 0.8) ** 0.7 * rnd.uniform(0.86, 1.08)
        for s in (-1, 1):
            side = unit(side0 * s + up * (0.34 + twist * s * q) + along * 0.62)
            fall = w * (0.30 + 0.36 * q) * rnd.uniform(0.7, 1.35)
            a0, a1 = p, p + side * w * 0.55 - UP * fall * 0.18
            a2 = p + side * w * 0.98 - UP * fall
            b = along * 0.030
            quads += [[a0 - b, a0 + b, a1 + b * 1.05, a1 - b * 1.05], [a1 - b * 1.05, a1 + b * 1.05, a2 + b * 0.15, a2 - b * 0.15]]
            m = unit(up * 0.8 + out * 0.25 + side * 0.3)
            normals += [m, m]
    order = np.arange(len(quads)) // 2
    near = order % 3 != 0
    q_, n_ = np.array(quads), np.array(normals)
    both_sides(k, q_[~near], color, normal=n_[~near], rank=1, vary=0.10)
    both_sides(k, q_[near], color, normal=n_[near], rank=2, vary=0.10)
    # from afar: two folded strips cut in teeth
    for s in (-1, 1):
        for j in range(1, n - 1):
            w = wide * math.sin(math.pi * min(1, (t[j] * 0.86 + 0.13)) ** 0.8) ** 0.7 * 0.62
            side = unit(side0 * s + UP * 0.2)
            far.append([rib[j], rib[j + 1], rib[j] + (rib[j + 1] - rib[j]) * 1.15 + side * w - UP * w * 0.42, rib[j] + (rib[j + 1] - rib[j]) * 0.45 + side * w - UP * w * 0.42])
    both_sides(k, far, color, normal=[unit(UP + out * 0.4)] * len(far), rank=3)
    return rib


def trunk(k, path, radius, color, rings=0.16, depth=0.012, foot=1.5, seg=16, matter="bark"):
    p = smooth_path(path, 14)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    high = s[-1]
    zs = np.arange(0, high, rings / 3)
    rows, cols = [], []
    for z in zs:
        c = np.array([np.interp(z, s, p[:, i]) for i in range(3)])
        step = (z / rings) % 1
        r = radius(z / high) * (1 + (foot - 1) * math.exp(-z / 0.45)) + depth * (1 - step) - depth * 0.5
        rows.append([(c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2]) for a in np.linspace(0, math.tau, seg, endpoint=False)])
    k.rows(rows, color, matter, rank=1)
    far = [rows[0], *rows[4:-1:max(1, len(rows) // 7)], rows[-1]]
    k.rows([r[::3] for r in far], color, matter, rank=3)
    return p[-1], unit(p[-1] - p[-4])


GREENS = ("#5f8a34", "#6d9a3c", "#557f31", "#7ba044", "#4e7730")


def crown(k, top, fronds, long, seed, wide=0.78, greens=GREENS, leaflets=46, low=-0.75, dead=2):
    rnd = np.random.default_rng(seed)
    for i in range(fronds):
        u = i / (fronds - 1)  # 0 = the youngest, upright in the middle
        a = i * 2.39996 + rnd.uniform(-0.16, 0.16)
        rise = 1.38 - (1.38 - low) * u**0.9 + rnd.uniform(-0.08, 0.08)
        size = long * (0.70 + 0.30 * min(1, u * 3)) * rnd.uniform(0.92, 1.06)
        gone = dead > 0 and i >= fronds - dead
        color = "#a88a4c" if gone else greens[rnd.integers(0, len(greens))]
        frond(k, top + np.array([math.cos(a), math.sin(a), 0]) * 0.09, a, rise, size, 1.25 + 0.75 * (1 - u) * (u > 0.12) + rnd.uniform(-0.1, 0.25), color, rnd, leaflets, wide, gone)


def palm_coconut():
    k = Craft()
    top, _ = trunk(k, [(0, 0, -0.35), (0.25, 0, 0.9), (0.95, 0.1, 3.2), (1.75, 0.16, 5.8), (2.25, 0.1, 8.6)], lambda u: 0.165 - 0.05 * u, "#9a8d7a", foot=1.9)
    for i in range(9):  # the fibre round the heart, the nuts under it
        a = i * 0.7
        k.bar(top + (math.cos(a) * 0.12, math.sin(a) * 0.12, -0.25), top + (math.cos(a) * 0.2, math.sin(a) * 0.2, 0.35), 0.05, "#8c6c42", "bark", 6)
    for i in range(11):
        a = i * 2.4
        r = 0.26 + 0.05 * (i % 3)
        k.dome(top + (math.cos(a) * r, math.sin(a) * r, -0.20 - 0.10 * (i % 3)), (0.115, 0.115, 0.15), ("#7d8f3a", "#a2842f", "#6f7f36")[i % 3], "plain", 12, 6)
        k.dome(top + (math.cos(a) * r, math.sin(a) * r, -0.20 - 0.10 * (i % 3)), (0.115, 0.115, 0.13), ("#7d8f3a", "#a2842f", "#6f7f36")[i % 3], "plain", 12, 5, (0, 0, -1))
    crown(k, top, 25, 4.1, 3)
    return k.done("palm_coconut", hollow=0.55, reach=1.6)


def palm_royal():
    k = Craft()
    belly = lambda u: 0.21 + 0.035 * math.sin(math.pi * min(1, u * 1.15)) - 0.05 * u
    top, _ = trunk(k, [(0, 0, -0.3), (0.02, 0, 3), (0.05, 0.02, 6), (0.03, 0, 8.6)], belly, "#b5aca0", rings=0.30, depth=0.006, foot=1.45, seg=20)
    k.lathe([(8.55, 0.17), (8.9, 0.185), (9.6, 0.15), (10.1, 0.10)], (0.03, 0, 0), "#7f9c48", "leaf", "Z", 18)
    crown(k, np.array([0.03, 0, 10.0]), 19, 3.7, 8, wide=0.72, low=-0.42, dead=0, leaflets=44)
    return k.done("palm_royal", hollow=0.55, reach=1.6)


def palm_young():
    k = Craft()
    for j, (x, y, s) in enumerate(((0, 0, 1.0), (0.7, 0.35, 0.7), (-0.45, 0.6, 0.62))):
        rnd = np.random.default_rng(20 + j)
        for i in range(11):
            a = i * 2.39996 + j
            frond(k, np.array([x, y, -0.05]), a, 1.42 - 0.75 * (i / 10), 2.7 * s * rnd.uniform(0.85, 1.05), 1.35, GREENS[rnd.integers(0, 5)], rnd, 30, 0.52 * s)
    return k.done("palm_young", hollow=0.5, reach=1.0)


# -- on the sand -------------------------------------------------------------------------------------------------------
def parasol(k, x, y, cloths, r=1.35, high=2.35, lean=0.10):
    def build():
        k.ranked(0, lambda: k.bar((0, 0, -0.3), (0, 0, high + 0.12), 0.024, "#c69b62", "wood", 8))
        k.dome((0, 0, high + 0.10), (0.04, 0.04, 0.07), "#c69b62", "wood", 10, 5)
        n, m = 8, 9
        for i in range(n):  # a panel is slack between its ribs
            a0, a1 = i * math.tau / n, (i + 1) * math.tau / n
            rows = []
            for s in np.linspace(0.02, 1, m):
                rows.append([(math.cos(a) * r * s * (1 - 0.055 * math.sin(math.pi * u) * s), math.sin(a) * r * s * (1 - 0.055 * math.sin(math.pi * u) * s), high + 0.02 - 0.42 * s**1.45 - 0.035 * math.sin(math.pi * u) * s)
                             for u, a in ((u, a0 + (a1 - a0) * u) for u in np.linspace(0, 1, 7))])
            v = np.array(rows).reshape(-1, 3)
            f = [(j * 7 + q, j * 7 + 7 + q, j * 7 + 8 + q, j * 7 + 1 + q) for j in range(m - 1) for q in range(6)]
            color = cloths[i % len(cloths)]
            k.add(v, f, color, "cloth", rank=0)
            k.add(v - (0, 0, 0.012), [t[::-1] for t in f], color, "cloth", rank=0)
            edge = np.array(rows[-1])
            hem = [edge, edge - (0, 0, 0.17) + np.column_stack([np.zeros(7), np.zeros(7), 0.05 * np.abs(np.sin(np.linspace(0, math.tau, 7)))])]
            h = np.vstack(hem)
            g = [(q, q + 1, q + 8, q + 7) for q in range(6)]
            k.add(h, g, color, "cloth")
            k.add(h, [t[::-1] for t in g], color, "cloth")
            tip = np.array(rows[-1][0])
            k.bar((0, 0, high - 0.02), tip, 0.007, "#d8d4c8", "steel", 5)
            k.bar((0, 0, high - 0.62), np.array(rows[4][0]) - (0, 0, 0.02), 0.006, "#d8d4c8", "steel", 5)
        k.lathe([(high - 0.68, 0.045), (high - 0.56, 0.045)], (0, 0, 0), "#c69b62", "wood", "Z", 12)
    k.place(build, (x, y, 0))


def lounger(k, x, y, cloth, turn=0.0, back=0.62, towel=None):
    wood = "#b98a55"
    def build():
        for s in (-1, 1):
            k.ranked(0, lambda: k.box((0.1, s * 0.31, 0.30), (1.95, 0.05, 0.07), wood, "wood", 0))
            for q in (-0.72, 0.92):
                k.ranked(0, lambda: k.box((q, s * 0.31, 0.14), (0.06, 0.05, 0.30), wood, "wood", 0))
        for i in range(14):
            k.box((-0.15 + i * 0.09, 0, 0.345), (0.065, 0.60, 0.018), wood, "wood", 0.004, vary=0.06)
        c, s_ = math.cos(back), math.sin(back)
        for i in range(8):
            d = 0.06 + i * 0.09
            k.box((-0.20 - c * d, 0, 0.345 + s_ * d), (0.065, 0.60, 0.018), wood, "wood", 0.004, vary=0.06)
        k.bar((-0.55, 0.26, 0.56), (-0.80, 0.26, 0.30), 0.014, wood, "wood", 6)
        k.bar((-0.55, -0.26, 0.56), (-0.80, -0.26, 0.30), 0.014, wood, "wood", 6)
        # the mattress in cushions, quilted
        prof = [(-0.20 - c * 0.72, 0.355 + s_ * 0.72), (-0.20 - c * 0.36, 0.355 + s_ * 0.36), (-0.19, 0.36), (0.33, 0.36), (0.72, 0.36), (1.10, 0.36)]
        for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
            d = unit((x1 - x0, 0, z1 - z0))
            nrm = np.array([-d[2], 0, d[0]])
            long = math.hypot(x1 - x0, z1 - z0)
            n, m = 9, 9
            v = []
            for a in np.linspace(0, 1, n):
                for b in np.linspace(-1, 1, m):
                    puff = 0.075 * (max(0, 1 - (2 * a - 1) ** 4) ** 0.5) * (max(0, 1 - b**6) ** 0.5) + 0.012
                    v.append(np.array([x0, 0, z0]) + d * (long * (0.02 + 0.96 * a)) + nrm * puff + np.array([0, b * 0.29, 0]))
            f = [(p * m + q, (p + 1) * m + q, (p + 1) * m + q + 1, p * m + q + 1) for p in range(n - 1) for q in range(m - 1)]
            k.add(np.array(v), f, cloth, "cloth", rank=0)
        if towel:
            v = [(a, b, 0.455 + 0.01 * math.sin(a * 9) if abs(b) < 0.31 else 0.20) for a in np.linspace(0.45, 1.0, 9) for b in (-0.335, -0.325, -0.30, 0.0, 0.30, 0.325, 0.335)]
            f = [(p * 7 + q, (p + 1) * 7 + q, (p + 1) * 7 + q + 1, p * 7 + q + 1) for p in range(8) for q in range(6)]
            k.add(np.array(v), f, towel, "cloth", rank=0)
            k.add(np.array(v), [t[::-1] for t in f], towel, "cloth", rank=0)
    k.place(build, (x, y, 0), turn)


def sets(cloths, cushion, towel):
    k = Craft()
    parasol(k, -0.35, 0, cloths)
    lounger(k, 0, 0.92, cushion, 3, 0.62, towel)
    lounger(k, 0.05, -0.92, cushion, -4, 0.35)
    k.lathe([(0.0, 0.10), (0.03, 0.10), (0.05, 0.03), (0.40, 0.03), (0.41, 0.26), (0.435, 0.26), (0.436, 0.0)], (0.10, 0, 0), "#b98a55", "wood", "Z", 20)
    k.lathe([(0.436, 0.03), (0.56, 0.036), (0.561, 0.0)], (0.18, 0.08, 0), "#e8a33a", "glass", "Z", 12)
    k.bar((0.18, 0.08, 0.5), (0.20, 0.10, 0.66), 0.004, "#d5432f", "plain", 5)
    k.box((0.02, -0.08, 0.448), (0.20, 0.14, 0.024), "#2f6f8f", "paint", 0.004)
    return k


def beach_set():
    return sets(("#c9382c", "#f3efe4"), "#f1ece0", "#c9382c").done("beach_set", reach=0.7)


def beach_set_blue():
    return sets(("#1f6fa8", "#f3efe4"), "#e9eef0", "#1f8f98").done("beach_set_blue", reach=0.7)


def beach_set_sun():
    return sets(("#f0b429", "#f0b429", "#f6e7bd", "#f6e7bd"), "#f4e3b4", "#e07a3a").done("beach_set_sun", reach=0.7)


def beach_huts():
    k = Craft()
    colours = (("#2f7fb0", "#f2efe6"), ("#e0b23c", "#f2efe6"), ("#c9463a", "#f2efe6"), ("#4f9c84", "#f2efe6"))
    w, d, h = 2.1, 2.7, 2.25
    for i, (body, trim) in enumerate(colours):
        def build():
            for sx in (-1, 1):
                for sy in (-1, 0, 1):
                    k.box((sy * (d / 2 - 0.15), sx * (w / 2 - 0.12), 0.12), (0.16, 0.16, 0.5), "#7a6a55", "wood", 0.01)
            k.box((0, 0, 0.38), (d + 0.1, w, 0.10), "#8d7a60", "wood", 0.01)
            for z in np.arange(0.43, 0.43 + h - 0.08, 0.145):  # weatherboards, each over the one below
                k.box((-0.02, w / 2 - 0.03, z + 0.075), (d - 0.06, 0.022, 0.165), body, "paint", 0.004, turn=("X", 9), vary=0.05)
                k.box((-0.02, -w / 2 + 0.03, z + 0.075), (d - 0.06, 0.022, 0.165), body, "paint", 0.004, turn=("X", -9), vary=0.05)
                k.box((-d / 2 + 0.03, 0, z + 0.075), (0.022, w - 0.06, 0.165), body, "paint", 0.004, turn=("Y", 9), vary=0.05)
                if z < 0.43 + 1.95:
                    for s in (-1, 1):
                        k.box((d / 2 - 0.05, s * (w / 2 - 0.325), z + 0.075), (0.022, 0.62, 0.165), body, "paint", 0.004, turn=("Y", -9), vary=0.05)
                else:
                    k.box((d / 2 - 0.05, 0, z + 0.075), (0.035, w - 0.08, 0.155), body, "paint", 0.004)
            top = 0.43 + h
            for x in (d / 2 - 0.05, -d / 2 + 0.03):  # gables
                k.plate([(-w / 2 + 0.03, top), (w / 2 - 0.03, top), (0, top + 0.86)], 0.035, body, "batten", at=Matrix(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
            for s in (-1, 1):
                a, b = np.array([0, s * (w / 2 + 0.16), top - 0.13]), np.array([0, 0, top + 0.93])
                m, n = (a + b) / 2, np.linalg.norm(b - a)
                k.box(m, (d + 0.35, n, 0.05), "#d9d6cc" if i % 2 else "#8a4b3a", "batten", 0.006, turn=("X", slope(b[1] - a[1], b[2] - a[2])))
                for x in (d / 2 + 0.17, -d / 2 - 0.17):
                    k.box(m + (x, 0, -0.05), (0.035, n, 0.16), trim, "paint", 0.004, turn=("X", slope(b[1] - a[1], b[2] - a[2])))
                k.box((d / 2 - 0.02, s * (w / 2 - 0.04), 0.43 + h / 2), (0.07, 0.09, h), trim, "paint", 0.006)
                k.box((d / 2 - 0.03, s * 0.40, 1.42), (0.06, 0.07, 2.0), trim, "paint", 0.005)
                k.box((d / 2 - 0.045, s * 0.183, 1.41), (0.035, 0.36, 1.92), trim if i % 2 else body, "batten", 0.005)
                for z in (0.75, 2.05):
                    k.box((d / 2 - 0.02, s * 0.20, z), (0.02, 0.30, 0.045), "#4b4a47", "steel", 0.003)
            k.box((d / 2 - 0.03, 0, 2.41), (0.06, 0.87, 0.07), trim, "paint", 0.005)
            k.lathe([(d / 2 - 0.05, 0.0), (d / 2 - 0.045, 0.17), (d / 2 - 0.01, 0.17), (d / 2 - 0.005, 0.13)], (0, 0, top + 0.34), trim, "paint", "X", 20)
            for q in range(3):
                k.box((d / 2 + 0.22 + q * 0.25, 0, 0.30 - q * 0.12), (0.26, 0.9, 0.04), "#9a8568", "wood", 0.006)
            k.box((d / 2 + 0.45, 0.44, 0.13), (0.8, 0.04, 0.10), "#9a8568", "wood", 0.006, turn=("Y", slope(0.75, 0.36)))
            k.box((d / 2 + 0.45, -0.44, 0.13), (0.8, 0.04, 0.10), "#9a8568", "wood", 0.006, turn=("Y", slope(0.75, 0.36)))
        k.place(build, (0, (i - 1.5) * 2.75, 0), (0.6, -0.8, 0.4, -0.3)[i])
    return k.done("beach_huts", reach=0.8)


def beach_tower():
    """Red and white, on four crossed legs, the ramp behind, a veranda toward the sea (+X)."""
    k = Craft()
    H, wood = 2.3, "#a98a63"
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.ranked(0, lambda: k.box((sx * 1.55, sy * 1.35, H / 2 - 0.2), (0.17, 0.17, H + 0.4), wood, "wood", 0.012))
        k.bar((sx * 1.55, -1.35, 0.25), (sx * 1.55, 1.35, H - 0.15), 0.055, wood, "wood", 8)
        k.bar((sx * 1.55, 1.35, 0.25), (sx * 1.55, -1.35, H - 0.15), 0.055, wood, "wood", 8)
    for sy in (-1, 1):
        k.bar((-1.55, sy * 1.42, 0.25), (1.55, sy * 1.42, H - 0.15), 0.055, wood, "wood", 8)
        k.box((0.2, sy * 1.35, H - 0.09), (4.6, 0.12, 0.2), wood, "wood", 0.01)
    for i in range(33):
        k.box((-2.02 + i * 0.139, 0, H + 0.03), (0.125, 3.5, 0.045), "#b79a72", "wood", 0.005, vary=0.07)
    z0, h = H + 0.05, 2.25
    red, white = "#c8372b", "#f1eee6"
    x0, x1, y0 = -1.9, 0.75, 1.45
    boards = np.arange(z0, z0 + h - 0.05, 0.15)
    for j, z in enumerate(boards):
        c = red if z < z0 + 0.9 else white
        window = z0 + 0.95 < z + 0.05 < z0 + 1.80
        for s in (-1, 1):
            if window:
                for a, b in ((x0, x0 + 0.45), (x1 - 0.35, x1)):
                    k.box(((a + b) / 2, s * y0, z + 0.075), (b - a, 0.05, 0.16), c, "paint", 0.004)
            else:
                k.box(((x0 + x1) / 2, s * y0, z + 0.075), (x1 - x0, 0.05, 0.16), c, "paint", 0.004)
        k.box((x0, 0, z + 0.075) if z > z0 + 2.0 else (x0, 0.55, z + 0.075), (0.05, 2.9 if z > z0 + 2.0 else 1.75, 0.16), c, "paint", 0.004)
        if window:
            for s in (-1, 1):
                k.box((x1, s * 1.3, z + 0.075), (0.05, 0.3, 0.16), c, "paint", 0.004)
        else:
            k.box((x1, 0, z + 0.075), (0.05, 2.9, 0.16), c, "paint", 0.004)
    for s in (-1, 1):
        k.box(((x0 + x1) / 2 + 0.05, s * y0, z0 + 1.38), (1.86, 0.02, 0.88), "#2a3a42", "glass", 0.002)
        for x in (x0 + 0.45, x1 - 0.35, (x0 + x1) / 2 + 0.05):
            k.box((x, s * y0, z0 + 1.38), (0.06, 0.08, 0.92), white, "paint", 0.004)
        for z in (z0 + 0.93, z0 + 1.83):
            k.box(((x0 + x1) / 2 + 0.05, s * y0, z), (1.95, 0.09, 0.07), white, "paint", 0.004)
        for x in (x0, x1):
            k.box((x, s * y0, z0 + h / 2), (0.10, 0.10, h), white, "paint", 0.006)
    k.box((x1, 0, z0 + 1.38), (0.02, 2.3, 0.88), "#2a3a42", "glass", 0.002)
    for y in (-1.15, -0.38, 0.38, 1.15):
        k.box((x1, y, z0 + 1.38), (0.08, 0.06, 0.92), white, "paint", 0.004)
    k.box((x0 - 0.02, -0.86, z0 + 1.0), (0.05, 0.85, 1.98), "#2f7fb0", "batten", 0.006)
    top = z0 + h
    for a, b in (((-2.35, top - 0.05), (-0.45, top + 0.62)), ((-0.45, top + 0.62), (2.25, top - 0.22))):  # roof of two slopes, over the veranda
        c, long = ((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2), math.hypot(b[0] - a[0], b[1] - a[1])
        k.box(c, (long + 0.04, 3.7, 0.06), "#d8d4c8", "batten", 0.008, turn=("Y", -slope(b[0] - a[0], b[1] - a[1])))
        k.box((c[0], 1.86, c[2] - 0.05), (long + 0.04, 0.05, 0.18), red, "paint", 0.006, turn=("Y", -slope(b[0] - a[0], b[1] - a[1])))
        k.box((c[0], -1.86, c[2] - 0.05), (long + 0.04, 0.05, 0.18), red, "paint", 0.006, turn=("Y", -slope(b[0] - a[0], b[1] - a[1])))
    for s in (-1, 1):
        k.plate([(x0, top - 0.02), (x1, top - 0.02), (x1, top + 0.28), (-0.45, top + 0.58), (x0, top + 0.10)], 0.05, white, "batten", at=Matrix(((1, 0, 0, 0), (0, 0, -1, s * (y0 - 0.025)), (0, 1, 0, 0), (0, 0, 0, 1))))
        k.box((2.1, s * 1.6, z0 + 1.03), (0.10, 0.10, 2.15), white, "paint", 0.008)
    rail = [(0.78, 1.66), (2.42, 1.66), (2.42, -1.66), (0.78, -1.66)]
    k.rails([(x, y, z0) for x, y in rail], 0.95, white, 3, 0.82, 0.024, "paint")
    for i in range(16):  # ramp with battens
        t = i / 15
        k.box((-2.05 - 4.2 * t, -0.86, z0 - 0.03 - (z0 - 0.02) * t), (0.30, 1.1, 0.045), "#b79a72", "wood", 0.005, turn=("Y", -slope(4.2, z0)), vary=0.06)
    for y in (-0.33, -1.39):
        k.bar((-2.05, y, z0 + 0.92), (-6.2, y, 0.92), 0.03, white, "paint", 8)
        for t in (0, 0.33, 0.66, 1):
            k.bar((-2.05 - 4.15 * t, y, z0 * (1 - t) - 0.05), (-2.05 - 4.15 * t, y, z0 * (1 - t) + 0.92), 0.028, white, "paint", 8)
    k.ring_buoy((1.6, 1.72, z0 + 0.55), "Y", 0.34)
    k.box((1.55, -1.74, z0 + 0.55), (1.0, 0.09, 0.20), "#d9412f", "rubber", 0.045)
    k.bar((-0.45, 0, top + 0.5), (-0.45, 0, top + 2.6), 0.025, "#e8e6df", "paint", 8)
    k.flag((-0.45, 0, top + 2.5), ("#c8372b", "#e9b52f"), 0.95, 0.6)
    k.box((1.5, 0.5, z0 + 0.45), (0.5, 0.5, 0.05), "#2f7fb0", "wood", 0.02)
    k.box((1.27, 0.5, z0 + 0.75), (0.05, 0.5, 0.55), "#2f7fb0", "wood", 0.02)
    for a in (-0.2, 0.2):
        for b in (-0.2, 0.2):
            k.bar((1.5 + a, 0.5 + b, z0), (1.5 + a, 0.5 + b, z0 + 0.45), 0.02, "#d8d4c8", "wood", 6)
    k.place(lambda: k.text("RESCUE", 0, 0, z0 + 0.46, 0.40, white), (x1 + 0.03, 0, 0), 90)
    return k.done("beach_tower", reach=1.0)


def thatch(k, r0, z0, r1, z1, seed=4, color="#b79a5c", rows=13, lumps=84):
    """Bundles of dry palm leaves in rings, each over the one below, their ends uneven."""
    rnd = np.random.default_rng(seed)
    for j in range(rows):
        t0, t1 = j / rows, (j + 1.75) / rows
        rl, zl = r0 + (r1 - r0) * t0, z0 + (z1 - z0) * t0
        rh, zh = r0 + (r1 - r0) * min(1, t1), z0 + (z1 - z0) * min(1, t1)
        n = max(14, int(lumps * (1 - 0.7 * t0)))
        for i in range(n):
            a = (i + 0.5 * (j % 2) + rnd.uniform(-0.2, 0.2)) * math.tau / n
            w = math.pi / n * 1.35
            low, fat = rnd.uniform(-0.22, 0.04), rnd.uniform(0.03, 0.09)
            v = []
            for q, (r, z) in enumerate(((rl + 0.10, zl + low - 0.05), (rl + fat, zl + 0.10), ((rl + rh) / 2 + fat * 0.7, (zl + zh) / 2 + 0.05), (rh, zh + 0.02))):
                ww = w * (0.75, 1.0, 1.05, 1.0)[q]
                v += [(math.cos(a - ww) * r * 0.985, math.sin(a - ww) * r * 0.985, z - 0.04), (math.cos(a) * r, math.sin(a) * r, z + 0.03), (math.cos(a + ww) * r * 0.985, math.sin(a + ww) * r * 0.985, z - 0.04)]
            f = [(q * 3 + s, q * 3 + s + 1, q * 3 + s + 4, q * 3 + s + 3) for q in range(3) for s in (0, 1)]
            k.add(np.array(v), f, color, "bark", vary=0.22, rank=0 if j == 0 or i % 2 == 0 else 1)
            for _ in range(3 if j else 6):  # loose straws at the hem
                b, long = a + rnd.uniform(-w, w), rnd.uniform(0.08, 0.26)
                p = np.array([math.cos(b) * (rl + 0.10), math.sin(b) * (rl + 0.10), zl + low - 0.03])
                q = p + np.array([math.cos(b) * 0.05 + rnd.uniform(-0.03, 0.03), math.sin(b) * 0.05 + rnd.uniform(-0.03, 0.03), -long])
                c = np.array([-math.sin(b), math.cos(b), 0]) * 0.008
                both_sides(k, [[p - c, p + c, q + c * 0.4, q - c * 0.4]], "#cbb074", "cloth", rank=2, vary=0.2)
    k.lathe([(z0 - 0.02, r0 + 0.02), (z1, r1)], (0, 0, 0), "#8a713f", "cloth", "Z", 40)
    k.lathe([(z0 - 0.06, r0 * 0.99), (z1 - 0.08, r1)], (0, 0, 0), "#6f5a34", "cloth", "Z", 40, inside=True)


def beach_bar():
    k = Craft()
    for i in range(8):
        a = (i + 0.5) * math.tau / 8
        k.ranked(0, lambda: k.bar((math.cos(a) * 2.55, math.sin(a) * 2.55, -0.2), (math.cos(a) * 2.5, math.sin(a) * 2.5, 2.75), 0.085, "#8d7049", "bark", 12))
    k.lathe([(0.0, 3.1), (0.12, 3.1), (0.13, 0.0)], (0, 0, 0), "#b79a72", "wood", "Z", 48)
    thatch(k, 3.75, 2.45, 0.25, 4.75)
    k.lathe([(4.6, 0.34), (4.95, 0.22), (5.15, 0.05), (5.16, 0)], (0, 0, 0), "#a98a4c", "cloth", "Z", 20)
    gap = 0.42  # the counter goes round, but for the door at the back
    a = np.linspace(-math.pi + gap, math.pi - gap, 61)
    for i in range(60):  # bamboo front
        for q in (0.25, 0.75):
            b = a[i] + (a[i + 1] - a[i]) * q
            k.bar((math.cos(b) * 2.05, math.sin(b) * 2.05, 0.13), (math.cos(b) * 2.05, math.sin(b) * 2.05, 1.05), 0.052, "#cdae6b", "wood", 7)
    for z, r0, r1, t in ((1.09, 1.80, 2.36, 0.06), (0.42, 2.08, 2.14, 0.05), (0.85, 2.08, 2.14, 0.05)):
        ring = [[(math.cos(b) * r, math.sin(b) * r, zz) for r, zz in ((r0, z - t / 2), (r1, z - t / 2), (r1 + 0.01, z), (r1, z + t / 2), (r0, z + t / 2))] for b in a]
        k.rows(ring, "#8a5a34", "wood", closed=True)
    for i in range(9):  # stools
        b = -2.2 + i * 0.55
        x, y = math.cos(b) * 2.85, math.sin(b) * 2.85
        k.lathe([(0.74, 0.0), (0.741, 0.17), (0.79, 0.19), (0.82, 0.17), (0.83, 0.0)], (x, y, 0), ("#c8452f", "#2f8f98", "#e6b03a")[i % 3], "cloth", "Z", 18)
        for q in range(4):
            c = b + q * math.pi / 2 + 0.78
            k.bar((x + math.cos(c) * 0.21, y + math.sin(c) * 0.21, 0.10), (x + math.cos(c) * 0.11, y + math.sin(c) * 0.11, 0.76), 0.018, "#8a5a34", "wood", 6)
        k.lathe([(0.32, 0.175), (0.34, 0.185), (0.36, 0.175)], (x, y, 0), "#8a5a34", "wood", "Z", 16)
    for z in (0.95, 1.45, 1.95):  # the shelves round the middle post, bottles
        k.lathe([(z - 0.02, 0.0), (z - 0.019, 0.55), (z + 0.02, 0.55), (z + 0.021, 0.0)], (0, 0, 0), "#a0703f", "wood", "Z", 28)
        for i in range(18):
            b = i * math.tau / 18
            x, y = math.cos(b) * 0.44, math.sin(b) * 0.44
            c = ("#3f7a3a", "#a8541f", "#e2e6da", "#d9a52e", "#7a2432", "#2f7fa0")[(i * 5 + int(z * 7)) % 6]
            k.lathe([(z + 0.02, 0.036), (z + 0.19, 0.036), (z + 0.24, 0.013), (z + 0.32, 0.013), (z + 0.321, 0)], (x, y, 0), c, "plain", "Z", 9)
    k.bar((0, 0, 0.1), (0, 0, 4.4), 0.10, "#8d7049", "bark", 12)
    for i in range(5):  # what is served
        b = -1.9 + i * 0.82
        x, y = math.cos(b) * 2.12, math.sin(b) * 2.12
        k.lathe([(1.12, 0.03), (1.13, 0.012), (1.20, 0.012), (1.24, 0.05), (1.33, 0.055), (1.33, 0.0)], (x, y, 0), ("#f08a2a", "#e84a5a", "#f3cf3a")[i % 3], "plain", "Z", 12)
        k.dome((x + 0.3 * math.sin(b), y - 0.3 * math.cos(b), 1.20), (0.10, 0.10, 0.10), "#8a5a34", "bark", 12, 6)
    for i in range(32):  # lamps along the eaves
        b = i * math.tau / 32
        z = 2.36 - 0.10 * math.sin(math.pi * (i % 4) / 4)
        k.dome((math.cos(b) * 3.62, math.sin(b) * 3.62, z), (0.045, 0.045, 0.06), "#ffd890", "lamp", 8, 4)
    b = np.linspace(0, math.tau, 129)
    k.tube(np.column_stack([np.cos(b) * 3.62, np.sin(b) * 3.62, 2.43 - 0.10 * np.abs(np.sin(b * 4))]), 0.008, "#26241f", "rubber", 4)
    for s in (-1, 1):  # the name, over the counter
        k.bar((3.42, s * 0.7, 2.40), (3.42, s * 0.7, 1.95), 0.008, "#26241f", "steel", 5)
    k.box((3.44, 0, 1.76), (0.05, 2.1, 0.42), "#24576b", "wood", 0.02)
    k.place(lambda: k.text("MARISOL", 0, 0, 1.76, 0.25, "#f3e6c4"), (3.47, 0, 0), 90)
    return k.done("beach_bar", reach=1.0)


def board(k, at, long, color, stripe, turn, lean=0.12):
    def build():
        n, m = 26, 12
        rows = []
        for t in np.linspace(0.001, 0.999, n):
            w = 0.27 * (math.sin(math.pi * t**0.86) ** 0.62) * (1 - 0.18 * (1 - t))
            th = 0.034 * (math.sin(math.pi * t) ** 0.5) + 0.004
            rows.append([(math.cos(a) * th + 0.10 * (t - 0.5) ** 2 - lean * (t * long), math.sin(a) * w, t * long - 0.35) for a in np.linspace(0, math.tau, m, endpoint=False)])
        k.rows(rows, color, "paint", rank=0)
        for s in (-0.10, 0.10):
            line = [(0.046 * (math.sin(math.pi * t) ** 0.5) + 0.002 + 0.10 * (t - 0.5) ** 2 - lean * t * long, s * math.sin(math.pi * t) ** 0.5, t * long - 0.35) for t in np.linspace(0.06, 0.94, 22)]
            v = np.array([p + np.array([0, d, 0]) for p in np.array(line) for d in (-0.022, 0.022)])
            k.add(v, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(21)], stripe, "paint")
    k.place(build, at, turn)


def beach_boards():
    k = Craft()
    for s in (-1, 1):
        k.box((-0.35, s * 1.55, 0.75), (0.10, 0.10, 2.2), "#a98a63", "wood", 0.01)
    for z in (0.55, 1.55):
        k.box((-0.33, 0, z), (0.07, 3.3, 0.09), "#a98a63", "wood", 0.01)
        for i in range(6):
            k.bar((-0.33, -1.42 + i * 0.57, z), (0.05, -1.42 + i * 0.57, z + 0.04), 0.018, "#a98a63", "wood", 6)
    for i, (long, c, st) in enumerate(((2.35, "#f2efe6", "#c8372b"), (2.7, "#e8b339", "#f6f1e2"), (2.15, "#2f8f98", "#f6f1e2"), (2.6, "#f2efe6", "#1f5f98"), (2.3, "#e0734a", "#3a2c26"))):
        board(k, (0.02, -1.14 + i * 0.57, 0), long, c, st, (i * 37 % 7) - 3, 0.10)
    return k.done("beach_boards", reach=0.6)


def beach_towels():
    k = Craft()
    for j, (x, y, turn, cols) in enumerate(((0, 0.75, 6, ("#2f8f98", "#f3efe4")), (0.15, -0.65, -9, ("#e0734a", "#f6d9a8")))):
        def build():
            n, m = 20, 9
            v = np.array([(u, w, 0.022 + 0.012 * math.sin(u * 7 + w * 5) + 0.010 * math.sin(w * 13 + j)) for u in np.linspace(-0.95, 0.95, n) for w in np.linspace(-0.48, 0.48, m)])
            for q in range(n - 1):
                k.add(v[q * m:(q + 2) * m], [(i, m + i, m + i + 1, i + 1) for i in range(m - 1)], cols[(q // 2) % 2], "cloth", rank=0)
        k.place(build, (x, y, 0), turn)
    n, m = 18, 12  # ball in six colours
    for i in range(6):
        v = [(0.17 * math.sin(p) * math.cos(a), 0.17 * math.sin(p) * math.sin(a), 0.17 - 0.17 * math.cos(p)) for p in np.linspace(0, math.pi, m) for a in np.linspace(i, i + 1, 4) * math.tau / 6]
        k.add(np.array(v) + (1.35, 0.25, 0.0), [(q * 4 + s, q * 4 + s + 1, q * 4 + s + 5, q * 4 + s + 4) for q in range(m - 1) for s in range(3)], ("#d5432f", "#f3efe4", "#2f7fb0", "#f3efe4", "#e8b339", "#f3efe4")[i], "paint", rank=0)
    k.box((-1.2, 0.2, 0.17), (0.24, 0.46, 0.34), "#c9a66a", "cloth", 0.06)
    for x in (-1.26, -1.14):
        t = np.linspace(0, math.pi, 14)
        k.tube(np.column_stack([np.full(14, x), 0.2 + np.cos(t) * 0.12, 0.32 + np.sin(t) * 0.20]), 0.010, "#8a5a34", "cloth", 6)
    sand = "#dcc28c"  # the castle: four towers, walls, a keep
    for x, y, r, h in ((-0.32, -0.32, 0.12, 0.30), (0.32, -0.32, 0.12, 0.30), (-0.32, 0.32, 0.12, 0.30), (0.32, 0.32, 0.12, 0.30), (0, 0, 0.16, 0.46)):
        k.lathe([(-0.02, r * 1.2), (h, r), (h + 0.001, 0.0)], (x + 1.75, y - 1.25, 0), sand, "stone", "Z", 18)
        for i in range(6):
            a = i * math.tau / 6
            k.box((x + 1.75 + math.cos(a) * r * 0.8, y - 1.25 + math.sin(a) * r * 0.8, h + 0.02), (0.05, 0.05, 0.06), sand, "stone", 0.008)
    for a, b, c, d in ((0, -0.32, 0.5, 0.09), (0, 0.32, 0.5, 0.09), (-0.32, 0, 0.09, 0.5), (0.32, 0, 0.09, 0.5)):
        k.box((a + 1.75, b - 1.25, 0.08), (c, d, 0.2), sand, "stone", 0.01)
    k.lathe([(0.0, 0.09), (0.20, 0.12), (0.19, 0.11), (0.02, 0.08)], (1.05, -1.15, 0), "#d5432f", "paint", "Z", 18)
    return k.done("beach_towels", reach=0.4)


def beach_net():
    k = Craft()
    for s in (-1, 1):
        k.bar((0, s * 4.6, -0.3), (0, s * 4.6, 2.5), 0.055, "#e8b339", "paint", 12)
        k.lathe([(0.05, 0.11), (1.8, 0.11)], (0, s * 4.6, 0), "#2f7fb0", "cloth", "Z", 14)
        k.line((0, s * 4.6, 2.45), (0, s * 6.3, 0.0), 0.0, 0.008)
    for z in (2.42, 1.44):
        k.box((0, 0, z), (0.012, 9.1, 0.07), "#f3efe4", "cloth", 0)
    for y in np.arange(-4.5, 4.51, 0.15):
        k.bar((0, y, 1.45), (0, y, 2.42), 0.004, "#33363a", "cloth", 3)
    for z in np.arange(1.55, 2.4, 0.15):
        k.bar((0, -4.55, z), (0, 4.55, z), 0.004, "#33363a", "cloth", 3)
    for a, b in (((-8, -4), (8, -4)), ((8, -4), (8, 4)), ((8, 4), (-8, 4)), ((-8, 4), (-8, -4))):
        c, d = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.022), (abs(a[0] - b[0]) + 0.05, abs(a[1] - b[1]) + 0.05, 0.006)
        k.box(c, d, "#2f7fb0", "cloth", 0, vary=0)
    return k.done("beach_net", reach=0.5)


# -- rocks -------------------------------------------------------------------------------------------------------------
def stone(k, at, size, seed, color, beds=0.35, foot=None, na=96, nr=52, rank=None, crack=1.0):
    """A rock as the sea leaves it: worn beds that jut and recede, cracks, a tilted head. `foot`: (height, colour) of what stays wet."""
    sx, sy, sz = size
    v = np.zeros((nr, na, 3))
    dip = np.array([0.22 * math.cos(seed), 0.22 * math.sin(seed)])
    for j in range(nr):
        p = 0.5 * math.pi * (j / (nr - 1)) ** 0.9
        for i in range(na):
            a = i * math.tau / na
            d = Vector((math.cos(a) * math.cos(p), math.sin(a) * math.cos(p), math.sin(p)))
            q = Vector((d.x * sx, d.y * sy, d.z * sz))
            big = noise.noise(d * 1.25 + Vector((seed, 0, 0)))
            blocks = noise.cell(Vector((q.x * 0.8 + seed, q.y * 0.8, (q.z + dip[0] * q.x + dip[1] * q.y) / beds * 0.5)))
            lay = (q.z + dip[0] * q.x + dip[1] * q.y) / beds + noise.noise(q * 0.8) * 0.8
            shelf = (lay % 1.0)
            bed = noise.cell(Vector((math.floor(lay) * 1.7, seed, 0)))
            ridge = 1 - abs(noise.noise(q * 0.9 + Vector((0, seed, 3)))) * 2
            edge = min(1.0, shelf * 5) * min(1.0, (1 - shelf) * 9)  # each bed is rounded at its lips
            metres = 0.20 * (bed - 0.5) * edge + 0.07 * edge - 0.09 * blocks * crack - 0.35 * max(0, ridge - 0.86) * 7 * 0.3 * crack
            r = 1 + 0.34 * big + (metres * min(1.0, sx / 2) + 0.07 * noise.noise(q * 2.1) + 0.025 * noise.noise(q * 6.0)) / max(sx, sy)
            v[j, i] = (q.x * r, q.y * r, q.z * r * (0.92 + 0.16 * noise.noise(Vector((q.x, q.y, 7)) * 0.6)))
    v[:, :, 2] -= 0.12 * sz
    f = [(j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i) for j in range(nr - 1) for i in range(na)]
    p = v.reshape(-1, 3) + np.asarray(at, float)
    k.add(p, f, color, "stone", rank=rank)
    tone = np.array([1 + 0.16 * noise.noise(Vector(q * 0.7)) + 0.10 * noise.noise(Vector(q * 3.0)) for q in p])
    k.c[-1] = k.c[-1] * tone[:, None]
    if foot:
        z, wet = foot
        w = np.clip((z + 0.25 * np.array([noise.noise(Vector(q * 1.3)) for q in p]) - p[:, 2]) / 0.22, 0, 1)[:, None]
        k.c[-1] = k.c[-1] * (1 - w) + srgb(wet) * tone[:, None] * w


def sea_rock():
    k = Craft()
    foot = (0.75, "#3b3d2c")
    for at, size, seed in (((0, 0, 0), (3.1, 2.4, 5.6), 2.3), ((3.0, 1.0, 0), (1.9, 1.6, 2.6), 7.1), ((-2.7, 1.5, 0), (1.7, 1.4, 1.9), 11.7), ((1.2, -2.6, 0), (1.3, 1.2, 1.1), 4.9)):
        k.ranked(2, lambda: stone(k, at, size, seed, "#8d8272", 0.42, foot, 110, 62))
        k.ranked(3, lambda: stone(k, at, size, seed, "#8d8272", 0.42, foot, 26, 13))
    return k.done("sea_rock", reach=1.6, ground=False)


def sea_boulder():
    k = Craft()
    foot = (0.16, "#4a4a38")
    for at, size, seed, c in (((0, 0, 0), (0.95, 0.78, 0.92), 3.2, "#9a9082"), ((1.15, 0.35, 0), (0.55, 0.48, 0.50), 8.8, "#8a857b"), ((-0.75, 0.75, 0), (0.42, 0.36, 0.33), 14.2, "#a29a8a")):
        k.ranked(2, lambda: stone(k, at, size, seed, c, 0.6, foot, 60, 32, crack=0.4))
        k.ranked(3, lambda: stone(k, at, size, seed, c, 0.6, foot, 18, 9, crack=0.4))
    return k.done("sea_boulder", reach=0.7)


NAMES = ("palm_coconut", "palm_royal", "palm_young", "beach_set", "beach_set_blue", "beach_set_sun", "beach_huts", "beach_tower", "beach_bar", "beach_boards", "beach_towels", "beach_net", "sea_rock", "sea_boulder")
MODELS = {n: globals()[n] for n in NAMES}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
