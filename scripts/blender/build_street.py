"""Street and garden furniture at real size (bpy 5): lamps, signals, signs, adverts, benches, fences, a stall, a fountain.

    ~/.venvs/bpy/bin/python scripts/blender/build_street.py --out <scratch> [--only park_bench,...]

Metres, Z up, front toward -Y, length along X. Kits: `sculpt_kit.py` (and through it `town_kit`, `arch_kit`, `real_kit`).
Own designs from the proportions of the real things; invented names on every sign, no brand.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402
from real_kit import rrect, smooth_path  # noqa: E402
from sculpt_kit import Sculpt, chain, ell, slab_box, smax, smin  # noqa: E402
from town_kit import _letters  # noqa: E402

IRON, GALV, GREEN, BLACK, WHITE = "#1d1f22", "#9aa0a4", "#1f3a2e", "#0e0f11", "#eceae4"
TAU = math.tau


def upright(p, n=(0, -1, 0)):
    """The matrix of a plate drawn in (u across, v up), standing at `p`, facing `n`."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    v = np.array([0, 0, 1.0])
    u = np.cross(v, n)
    return Matrix(((u[0], v[0], n[0], p[0]), (u[1], v[1], n[1], p[1]), (u[2], v[2], n[2], p[2]), (0, 0, 0, 1)))


def ring(r, n=40, at=(0, 0)):
    a = np.linspace(0, TAU, n, endpoint=False)
    return np.column_stack([at[0] + r * np.cos(a), at[1] + r * np.sin(a)])


def flat(k, outline, color, at, matter="paint", holes=()):
    """A thin print on a plate."""
    k.plate(outline, 0.0012, color, matter, at @ Matrix.Translation((0, 0, 0.0032)), holes)


def words(k, text, high, color, at, y=0.0, x=0.0, matter="paint"):
    """Flat letters on the plate `at`, centred on (x, y)."""
    v, f = _letters(text, 8)
    if not len(f):
        return
    s = high / _letters("H")[0][:, 1].max()
    p = v * s
    p = p - [(p[:, 0].min() + p[:, 0].max()) / 2, high / 2] + [x, y]
    M = np.array(at)
    q = np.column_stack([p, np.full(len(p), 0.0050)]) @ M[:3, :3].T + M[:3, 3]
    k.add(q, f, color, matter)


def bolts(k, spots, r=0.009, color=GALV, normal=(0, 0, 1)):
    for p in spots:
        k.dome(p, (r, r, r * 0.7), color, "steel", 8, 3, normal)


# -- lamps and signals ---------------------------------------------------------------------------------------------------
def street_lamp():
    """Boulevard lantern, 4.7 m: moulded cast-iron base, fluted shaft, ladder bar, four-sided lantern with bevelled panes."""
    k = Sculpt(3)
    k.lathe([(0, 0.21), (0.05, 0.21), (0.07, 0.185), (0.16, 0.18), (0.20, 0.155), (0.44, 0.135), (0.50, 0.15), (0.54, 0.15), (0.58, 0.115), (0.86, 0.095), (0.90, 0.108), (0.94, 0.108), (0.97, 0.078)], (0, 0, 0), IRON, "cast", "Z", 40)
    n = 80  # the flutes of the shaft
    a = np.linspace(0, TAU, n, endpoint=False)
    zs = np.concatenate([np.linspace(0.96, 3.40, 12)])
    v = []
    for z in zs:
        r = 0.072 - 0.024 * (z - 0.96) / 2.44
        rr = r - 0.0065 * np.abs(np.cos(a * 8)) ** 0.7
        v.append(np.column_stack([rr * np.cos(a), rr * np.sin(a), np.full(n, z)]))
    k.add(np.vstack(v), [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(zs) - 1) for i in range(n)], IRON, "cast")
    k.lathe([(3.38, 0.05), (3.40, 0.075), (3.45, 0.075), (3.47, 0.052), (3.62, 0.040), (3.70, 0.062), (3.74, 0.062), (3.76, 0.04), (3.84, 0.034)], (0, 0, 0), IRON, "cast", "Z", 32)
    k.bar((-0.34, 0, 3.56), (0.34, 0, 3.56), 0.014, IRON, "cast", 10)
    for s in (-1, 1):
        k.dome((s * 0.35, 0, 3.56), (0.026,) * 3, IRON, "cast", 12, 6)
        k.dome((s * 0.35, 0, 3.56), (0.026,) * 3, IRON, "cast", 12, 6, (0, 0, -1))
    # the lantern: a pyramid upside down, a frame, a hipped roof, a chimney
    b, t, z0, z1 = 0.125, 0.225, 3.90, 4.36
    for i in range(4):
        s = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        (x0, y0), (x1, y1) = s[i], s[(i + 1) % 4]
        k.tube(smooth_path([(x0 * 0.02, y0 * 0.02, 3.80), (x0 * 0.09, y0 * 0.09, 3.80), (x0 * b, y0 * b, z0)], 5), 0.010, IRON, "cast", 8)
        k.bar((x0 * b, y0 * b, z0), (x0 * t, y0 * t, z1), 0.011, IRON, "cast", 6)
        for q, z in ((b, z0), (t, z1)):
            k.bar((x0 * q, y0 * q, z), (x1 * q, y1 * q, z), 0.013, IRON, "cast", 6)
        g = 0.93
        k.quads([[(x0 * b * g, y0 * b * g, z0 + 0.012), (x1 * b * g, y1 * b * g, z0 + 0.012), (x1 * t * 0.96, y1 * t * 0.96, z1 - 0.012), (x0 * t * 0.96, y0 * t * 0.96, z1 - 0.012)]], "#cfd6d2", "glass")
        k.quads([[(x0 * 0.262, y0 * 0.262, z1 + 0.01), (x1 * 0.262, y1 * 0.262, z1 + 0.01), (x1 * 0.085, y1 * 0.085, z1 + 0.20), (x0 * 0.085, y0 * 0.085, z1 + 0.20)],
                 [(x0 * 0.262, y0 * 0.262, z1 + 0.01), (x0 * 0.225, y0 * 0.225, z1 - 0.012), (x1 * 0.225, y1 * 0.225, z1 - 0.012), (x1 * 0.262, y1 * 0.262, z1 + 0.01)]], IRON, "cast")
        k.quads([[(x1 * 0.25, y1 * 0.25, z1 + 0.004), (x0 * 0.25, y0 * 0.25, z1 + 0.004), (x0 * 0.08, y0 * 0.08, z1 + 0.18), (x1 * 0.08, y1 * 0.08, z1 + 0.18)]], WHITE, "paint")
        k.dome((x0 * 0.255, y0 * 0.255, z1 + 0.012), (0.018, 0.018, 0.045), IRON, "cast", 8, 4)
    k.box((0, 0, z0 - 0.004), (b * 2, b * 2, 0.012), IRON, "cast", 0.003)
    k.lathe([(z1 + 0.19, 0.115), (z1 + 0.21, 0.10), (z1 + 0.27, 0.085), (z1 + 0.28, 0.10), (z1 + 0.31, 0.06), (z1 + 0.33, 0.022), (z1 + 0.37, 0.028), (z1 + 0.41, 0.0)], (0, 0, 0), IRON, "cast", "Z", 24)
    k.lathe([(z0 + 0.01, 0.045), (z0 + 0.10, 0.045), (z0 + 0.11, 0.030)], (0, 0, 0), "#7c6a3a", "steel", "Z", 16)
    k.lathe([(z0 + 0.11, 0.030), (z0 + 0.15, 0.062), (z0 + 0.24, 0.066), (z0 + 0.31, 0.040), (z0 + 0.33, 0.0)], (0, 0, 0), "#ffdca0", "lamp", "Z", 20)
    k.plate(rrect(0, 0, 0.13, 0.30, 0.02), 0.004, IRON, "cast", upright((0, -0.128, 0.33)))
    return k.finish("street_lamp", 0.6, 0.35, 24, ground=True)


def street_mast():
    """City light, 7.2 m: galvanised octagonal mast, curved arm over the road (toward -Y), flat LED head with cooling fins."""
    k = Sculpt(4)
    k.lathe([(0, 0.17), (0.022, 0.17), (0.022, 0.09)], (0, 0, 0), GALV, "steel", "Z", 4)
    bolts(k, [(s * 0.09, t * 0.09, 0.022) for s in (-1, 1) for t in (-1, 1)], 0.014)
    k.lathe([(0.02, 0.085), (1.35, 0.080), (1.36, 0.066), (6.2, 0.043)], (0, 0, 0), "#4a4e52", "paint", "Z", 8)
    p = smooth_path([(0, 0, 6.15), (0, 0, 6.55), (0, -0.22, 6.95), (0, -0.80, 7.12), (0, -1.35, 7.15)], 6)
    k.tube(p, np.linspace(0.042, 0.028, len(p)), "#4a4e52", "paint", 12)
    head = lambda P: smax(ell(P, (0, -1.72, 7.14), (0.17, 0.46, 0.075)), 7.115 - P[:, 2], 0.012)
    k.put(k.solid(head, (-0.2, -2.25, 7.05), (0.2, -1.2, 7.25), 0.012, 0.4), "#4a4e52", "paint")
    k.plate(rrect(0, 0, 0.22, 0.56, 0.05), 0.004, "#fff3dc", "lamp", Matrix(((1, 0, 0, 0), (0, -1, 0, -1.78), (0, 0, -1, 7.114), (0, 0, 0, 1))))
    for i in range(7):
        k.box((-0.09 + 0.03 * i, -1.55, 7.205), (0.006, 0.34, 0.03), "#3c4044", "paint", 0.0015)
    k.plate(rrect(0, 0, 0.10, 0.34, 0.012), 0.004, "#565b5f", "paint", upright((0, -0.078, 0.72)))
    k.box((0, 0, 3.0), (0.10, 0.10, 0.02), GALV, "steel", 0.003)
    return k.finish("street_mast", 0.55, 0.35, 24, ground=True)


SIGNAL_LENS = (3.62, 3.32, 3.02)  # red, amber, green: heights of their centres (`city-view.ts` lights them)


def traffic_signal():
    """Signal pole, 3.9 m: a black three-lens head with visors and a white-edged backplate, facing -Y; a small walker's
    head on the side, a call button, a base with an inspection door. The lenses are drawn by the app: here their dark bowls."""
    k = Sculpt(5)
    k.lathe([(0, 0.16), (0.03, 0.16), (0.05, 0.11), (0.42, 0.10), (0.46, 0.062)], (0, 0, 0), "#2b2e31", "paint", "Z", 28)
    k.ranked(0, lambda: k.lathe([(0.46, 0.055), (3.86, 0.055), (3.90, 0.045), (3.91, 0.0)], (0, 0, 0), "#2b2e31", "paint", "Z", 24))  # seen from afar too: no head hangs in the air
    y = -0.20
    for z in (2.98, 3.66):
        k.bar((0, 0, z), (0, y + 0.06, z), 0.020, "#2b2e31", "paint", 10)
        k.lathe([(z - 0.03, 0.062), (z + 0.03, 0.062)], (0, 0, 0), "#202225", "paint", "Z", 24)
    plate = rrect(0, 0, 0.52, 1.16, 0.12, 8)
    k.plate(plate, 0.004, WHITE, "paint", upright((0, y - 0.004, 3.32)))
    k.plate(rrect(0, 0, 0.47, 1.11, 0.10, 8), 0.004, "#0d0e10", "paint", upright((0, y - 0.0075, 3.32)))
    k.plate(rrect(0, 0, 0.50, 1.14, 0.11, 8), 0.004, "#5a5e62", "paint", upright((0, y + 0.004, 3.32), (0, 1, 0)))
    for z in SIGNAL_LENS:
        k.box((0, y - 0.05, z), (0.285, 0.16, 0.285), "#121315", "plain", 0.022)
        k.lathe([(-0.128, 0.122), (-0.150, 0.122), (-0.150, 0.108), (-0.132, 0.102)], (0, y, z), "#08090a", "plain", "Y", 32)
        k.lathe([(-0.1325, 0.0), (-0.1325, 0.104)], (0, y, z), "#1c1512", "paint", "Y", 32)
        a = np.linspace(math.radians(-28), math.radians(208), 26)  # the visor: a cut tube
        L = 0.24
        v = []
        for r in (0.126, 0.120):
            for i in range(2):
                deep = np.where(i == 0, np.zeros(26), 0.09 + (L - 0.09) * np.clip(np.sin(a) * 0.75 + 0.35, 0, 1))
                v.append(np.column_stack([r * np.cos(a), y - 0.13 - deep, z + r * np.sin(a)]))
        n = 26
        f = [(i + 1, i, n + i, n + i + 1) for i in range(n - 1)] + [(2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)] + [(n + i + 1, n + i, 3 * n + i, 3 * n + i + 1) for i in range(n - 1)]
        k.add(np.vstack(v), f, "#0d0e10", "plain")
    # the walker's head, turned to the side street
    k.box((0.17, 0.0, 2.45), (0.13, 0.22, 0.44), "#121315", "plain", 0.02)
    k.bar((0.04, 0, 2.45), (0.13, 0, 2.45), 0.018, "#202225", "paint", 8)
    for z, c in ((2.55, "#5a1410"), (2.35, "#0f3a20")):
        k.lathe([(0.236, 0.080), (0.236, 0.0)], (0, 0, z), c, "paint", "X", 24)
        k.lathe([(0.225, 0.090), (0.245, 0.090), (0.245, 0.082), (0.234, 0.080)], (0, 0, z), "#0b0c0d", "plain", "X", 24)
    k.box((0, -0.075, 1.12), (0.09, 0.07, 0.20), "#e0b11c", "paint", 0.012)
    k.lathe([(-0.110, 0.030), (-0.122, 0.030), (-0.126, 0.024), (-0.126, 0.0)], (0, 0, 1.08), "#c9cdd2", "steel", "Y", 20)
    k.plate(rrect(0, 0, 0.09, 0.24, 0.012), 0.004, "#34383b", "paint", upright((0, -0.103, 0.24)))
    return k.finish("traffic_signal", 0.6, 0.35, 28, ground=True)


# -- benches, planters, fences ------------------------------------------------------------------------------------------
def slat(k, a, b, w, t, up, color, matter="batten"):
    """A plank from a to b, `w` wide, `t` thick, its face toward `up`, its edges eased."""
    a, b, up = (np.asarray(q, float) for q in (a, b, up))
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(up, d)
    s /= np.linalg.norm(s)
    n = np.cross(d, s)
    sec = rrect(0, 0, w, t, min(w, t) * 0.28, 3)
    m = len(sec)
    e = np.array([[p[0] * s + p[1] * n for p in sec]])[0]
    v = np.vstack([a + e, b + e])
    c = k.rnd.uniform(0.82, 1.14)
    col = shade(color, c)
    k.add(v, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [tuple(range(m))[::-1], tuple(range(m, 2 * m))], col, matter)


def shade(color, c):
    r = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{min(255, max(0, round(x * c))):02x}" for x in r)


def park_bench():
    """Park bench, 1.9 m: three cast-iron ends with scrolls, eleven hardwood slats that follow the curve of a back."""
    k = Sculpt(11)
    path = smooth_path([(0, -0.30, 0.420), (0, -0.22, 0.452), (0, -0.05, 0.440), (0, 0.10, 0.432), (0, 0.175, 0.470), (0, 0.215, 0.60), (0, 0.27, 0.80), (0, 0.32, 0.90)], 8)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    at = lambda q: np.array([np.interp(q, s, path[:, i]) for i in range(3)])
    n = 11
    for i in range(n):
        q = 0.03 + (s[-1] - 0.06) * i / (n - 1)
        p, d = at(q), at(q + 0.01) - at(q - 0.01)
        up = np.array([0, -d[2], d[1]])
        up /= np.linalg.norm(up)
        c = p + up * 0.022
        slat(k, c + (-0.95, 0, 0), c + (0.95, 0, 0), 0.068, 0.030, up, "#7d5234", "wood")
        for x in (-0.80, 0.0, 0.80):
            k.dome(c + up * 0.0145 + (x, 0, 0), (0.008, 0.008, 0.003), "#8f8a80", "steel", 8, 2, up)
    for x in (-0.80, 0.0, 0.80):
        o = np.array([x, 0, 0])
        k.tube(path + o, 0.017, IRON, "cast", 8)
        k.tube(smooth_path([(x, -0.27, 0.425), (x, -0.235, 0.30), (x, -0.30, 0.12), (x, -0.36, 0.015)], 6), np.linspace(0.022, 0.016, 19), IRON, "cast", 10)
        k.tube(smooth_path([(x, 0.15, 0.44), (x, 0.16, 0.30), (x, 0.27, 0.12), (x, 0.36, 0.015)], 6), np.linspace(0.022, 0.016, 19), IRON, "cast", 10)
        k.tube(smooth_path([(x, -0.26, 0.24), (x, -0.10, 0.31), (x, 0.03, 0.31), (x, 0.19, 0.22)], 6), 0.012, IRON, "cast", 8)
        t = np.linspace(0, 3.4 * math.pi, 40)
        r = 0.062 * np.exp(-t / 7.5)
        k.tube(np.column_stack([np.full(40, x), -0.035 + r * np.cos(t), 0.375 + r * np.sin(t) * 0.8]), np.linspace(0.011, 0.007, 40), IRON, "cast", 7)
        for y in (-0.36, 0.36):
            k.box((x, y, 0.008), (0.075, 0.11, 0.016), IRON, "cast", 0.004)
            bolts(k, [(x, y - math.copysign(0.03, y), 0.016)], 0.010, IRON)
        if x:  # arm rests
            k.tube(smooth_path([(x, 0.235, 0.66), (x, 0.05, 0.685), (x, -0.20, 0.675), (x, -0.295, 0.655), (x, -0.315, 0.61), (x, -0.285, 0.585), (x, -0.262, 0.605)], 6), 0.017, IRON, "cast", 10)
            k.tube(smooth_path([(x, -0.21, 0.67), (x, -0.235, 0.56), (x, -0.27, 0.44)], 5), 0.013, IRON, "cast", 8)
    return k.finish("park_bench", 0.75, 0.30, 32, ground=True)


def flower(k, p, r, color, eye="#e2b93b", petals=6, up=(0, 0, 1)):
    """A flower head: cupped petals round a dome."""
    up = np.asarray(up, float) / np.linalg.norm(up)
    u = np.cross(up, (1, 0, 0) if abs(up[0]) < 0.8 else (0, 1, 0))
    u /= np.linalg.norm(u)
    w = np.cross(up, u)
    v, f = [], []
    turn = k.rnd.random() * TAU
    for i in range(petals):
        a = turn + TAU * i / petals
        d, s = u * math.cos(a) + w * math.sin(a), -u * math.sin(a) + w * math.cos(a)
        h = r * math.pi / petals * 1.15
        b = len(v)
        v += [p + d * r * 0.12, p + d * r * 0.55 - s * h + up * r * 0.20, p + d * r + up * r * 0.12, p + d * r * 0.55 + s * h + up * r * 0.20]
        f += [(b, b + 1, b + 2, b + 3), (b + 3, b + 2, b + 1, b)]
    k.add(np.array(v), f, shade(color, k.rnd.uniform(0.85, 1.1)), "leaf")
    k.dome(p + up * r * 0.05, (r * 0.24, r * 0.24, r * 0.2), eye, "leaf", 6, 2, up)


def flower_planter():
    """Timber planter, 1.5 m: boards between steel corner posts, on feet, full of geraniums and trailing ivy."""
    k = Sculpt(13)
    L, D, H = 1.5, 0.52, 0.52
    for j in range(4):
        z = 0.10 + j * 0.108
        for y in (-1, 1):
            slat(k, (-L / 2 + 0.03, y * (D / 2 - 0.02), z), (L / 2 - 0.03, y * (D / 2 - 0.02), z), 0.102, 0.030, (0, y, 0), "#8a6a4c", "wood")
        for x in (-1, 1):
            slat(k, (x * (L / 2 - 0.02), -D / 2 + 0.03, z), (x * (L / 2 - 0.02), D / 2 - 0.03, z), 0.102, 0.030, (x, 0, 0), "#84664a", "wood")
    for x in (-1, 0, 1):
        for y in (-1, 1):
            if x or y:
                k.box((x * (L / 2 - 0.02), y * (D / 2 - 0.004), 0.262), (0.05, 0.014 if not x else 0.05, 0.50), "#2a2d2f", "paint", 0.004)
                bolts(k, [(x * (L / 2 - 0.02), y * (D / 2 + 0.022 if x else D / 2 + 0.004), z) for z in (0.10, 0.316, 0.424)], 0.008, GALV, (0, y, 0))
    k.box((0, 0, 0.500), (L + 0.02, D + 0.02, 0.012), "#2a2d2f", "paint", 0.003)
    k.box((0, 0, 0.504), (L - 0.07, D - 0.07, 0.012), "#33271d", "stone", 0.003)
    k.clump((0, 0, 0.56), (0.74, 0.27, 0.20), 300, 0.17, ("#46672c", "#557a35", "#3c5a28"), "broad", -0.15)
    k.clump((0, -0.27, 0.42), (0.72, 0.07, 0.17), 110, 0.13, ("#3b5a2c", "#4a6b34"), "small", -0.9)
    for i in range(190):
        a, q = k.rnd.random() * TAU, math.sqrt(k.rnd.random())
        x, y = 0.74 * q * math.cos(a), 0.27 * q * math.sin(a)
        z = 0.56 + 0.20 * math.sqrt(max(0, 1 - q * q)) + k.rnd.uniform(0.02, 0.09)
        c = ("#c21f2c", "#d8434f", "#f2ece6", "#e27fa0", "#8b4fae", "#f0c040")[int((x + 0.75) * 3.2 + k.rnd.random() * 1.6) % 6]
        up = (x * 1.2, y * 2.5, 1)
        for _ in range(3 if c in ("#c21f2c", "#d8434f") else 1):  # a geranium is a ball of small flowers
            flower(k, np.array([x, y, z]) + k.rnd.normal(0, 0.016, 3), 0.026 if c[1] in "cd" else 0.034, c, "#e8c24a", 5, up + k.rnd.normal(0, 0.35, 3))
        k.bar((x, y, z), (x * 0.95, y * 0.9, z - 0.16), 0.0025, "#4f7032", "leaf", 4)
    return k.finish("flower_planter", 0.7, 0.30, 24, ground=True)


FENCE = 4.75


def post(k, x, high, w=0.11, color="#cfcabd", cap=True, y=0.0):
    k.box((x, y, high / 2), (w, w, high), color, "wood", 0.006, vary=0.08)
    if cap:
        k.box((x, y, high + 0.012), (w + 0.04, w + 0.04, 0.024), color, "wood", 0.006)
        k.lathe([(high + 0.024, 0.030), (high + 0.040, 0.022), (high + 0.055, 0.042), (high + 0.085, 0.048), (high + 0.115, 0.030), (high + 0.125, 0.0)], (x, y, 0), color, "wood", "Z", 16)


def pickets(k, x0, x1, color="#d9d5c8", high=0.98, y=0.0, wave=0.0, step=0.115):
    n = max(1, round((x1 - x0) / step))
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        h = high + wave * math.sin(math.pi * (x - x0) / (x1 - x0)) + k.rnd.normal(0, 0.004)
        w, lean = 0.038, k.rnd.normal(0, 0.006)
        a = np.linspace(0, math.pi, 7)
        o = np.vstack([[(-w, 0.06), (w, 0.06), (w, h - 0.09), (w * 0.62, h - 0.075)], np.column_stack([w * 0.85 * np.cos(a * 0.9 + 0.12), h - 0.055 + 0.05 * np.sin(a * 0.9 + 0.12)]), [(-w * 0.62, h - 0.075), (-w, h - 0.09)]])
        k.plate(o, 0.018, shade(color, k.rnd.uniform(0.84, 1.05)), "wood", upright((x + lean, y - 0.032, 0)) @ Matrix.Rotation(lean, 4, "Z"), (), 0.003)
        for z in (0.30, 0.74):
            k.dome((x + lean, y - 0.0415, z), (0.004, 0.004, 0.002), "#7d7a72", "steel", 6, 2, (0, -1, 0))


def picket_fence():
    """Painted picket fence, one run of 4.75 m x 1.05 m: turned post caps, two rails, pointed pickets a little uneven, worn paint."""
    k = Sculpt(17)
    for x in (-FENCE / 2, 0):
        post(k, x + (0.055 if x else 0), 1.02)
    for z in (0.30, 0.74):
        slat(k, (-FENCE / 2, 0, z), (FENCE / 2, 0, z), 0.075, 0.042, (0, -1, 0), "#cfcabd", "wood")
    pickets(k, -FENCE / 2 + 0.13, -0.08)
    pickets(k, 0.08, FENCE / 2 - 0.03)
    for i in range(16):
        k.grass(-FENCE / 2 + FENCE * k.rnd.random(), k.rnd.normal(0, 0.05), 0, 0.22, ("#6f8a3e", "#7f9446", "#8d8f4c"), 3)
    return k.finish("picket_fence", 0.65, 0.30, 20, ground=True)


def village_gate():
    """Garden gate, 3.2 m with its wings: two thick posts, a pair of leaves with a braced frame and arched pickets, strap hinges, a latch."""
    k = Sculpt(19)
    for x in (-1.06, 1.06):
        post(k, x, 1.42, 0.16)
    for x in (-1.54, 1.54):
        post(k, x, 1.02)
    for s in (-1, 1):
        a, b = sorted((s * 1.14, s * 1.49))
        for z in (0.30, 0.74):
            slat(k, (a, 0, z), (b, 0, z), 0.075, 0.042, (0, -1, 0), "#cfcabd", "wood")
        pickets(k, a + 0.01, b - 0.01)
        a, b = sorted((s * 0.965, s * 0.012))
        for z in (0.22, 0.82):
            slat(k, (a, 0, z), (b, 0, z), 0.085, 0.040, (0, -1, 0), "#cfcabd", "wood")
        slat(k, (s * 0.94, 0.004, 0.25), (s * 0.05, 0.004, 0.79), 0.075, 0.030, (0, -1, 0), "#c8c3b5", "wood")
        pickets(k, a, b, high=1.0, wave=0.0, step=0.106)
        for z in (0.24, 0.84):
            k.plate(np.array([(0, -0.016), (0.34, -0.010), (0.38, 0.0), (0.34, 0.010), (0, 0.016)]) * (-s, 1), 0.005, IRON, "cast", upright((s * 0.985, -0.054, z)))
            k.bar((s * 0.985, -0.045, z - 0.05), (s * 0.985, -0.045, z + 0.05), 0.013, IRON, "cast", 10)
            bolts(k, [(s * (0.985 - d), -0.0565, z) for d in (0.08, 0.19, 0.30)], 0.007, IRON, (0, -1, 0))
    k.box((0.02, -0.056, 0.80), (0.16, 0.010, 0.028), IRON, "cast", 0.003)
    k.tube(smooth_path([(-0.05, -0.055, 0.80), (-0.075, -0.085, 0.815), (-0.10, -0.085, 0.80)], 4), 0.006, IRON, "cast", 6)
    return k.finish("village_gate", 0.65, 0.30, 24, ground=True)


def log(k, a, b, r, color="#8d8272", seg=9):
    """A split rail: a weathered log with one flat, pale face and tapered ends."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, (0, 0, 1))
    u /= np.linalg.norm(u)
    w = np.cross(u, d)
    n = 14
    t = np.linspace(0, 1, n)
    ang = np.linspace(0, TAU, seg, endpoint=False) + k.rnd.random() * TAU
    cut = k.rnd.random() * TAU
    v = []
    for i, s in enumerate(t):
        rr = r * (1 + 0.10 * math.sin(s * 9 + cut) + 0.05 * math.sin(s * 23 + cut)) * min(1, 0.55 + 6 * min(s, 1 - s))
        q = np.minimum(1, 0.52 / np.maximum(np.cos(ang - cut), 0.05)) * (1 + 0.07 * np.sin(ang * 3 + s * 4))
        o = a + (b - a) * s + (0, 0, -0.02 * math.sin(math.pi * s)) + u * k.rnd.normal(0, 0.003)
        v.append(o + (u * np.cos(ang)[:, None] + w * np.sin(ang)[:, None]) * (rr * q)[:, None])
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(n - 1) for i in range(seg)]
    f += [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))]
    vol = np.cross(v[0][1] - v[0][0], v[0][2] - v[0][0]) @ d
    k.add(np.vstack(v), f if vol > 0 else [q[::-1] for q in f], shade(color, k.rnd.uniform(0.78, 1.12)), "bark")


def rail_fence():
    """Split-rail fence, one run of 4.75 m x 1.15 m: hewn posts, three rails let into them, weathered grey, grass at the foot."""
    k = Sculpt(23)
    for x in (-FENCE / 2 + 0.08, 0.08):
        k.box((x, 0, 0.60), (0.14, 0.12, 1.20), shade("#83796a", k.rnd.uniform(0.9, 1.1)), "bark", 0.022, ("Z", k.rnd.uniform(-6, 6)))
        k.box((x, 0, 1.205), (0.105, 0.085, 0.02), "#9a907f", "wood", 0.008)
    for j, z in enumerate((0.32, 0.68, 1.02)):
        for i, (a, b) in enumerate(((-FENCE / 2, 0.14), (0.02, FENCE / 2 + 0.02))):
            y = 0.012 * (1 if (i + j) % 2 else -1)
            log(k, (a, y, z + k.rnd.normal(0, 0.012)), (b, -y, z + k.rnd.normal(0, 0.012)), 0.058)
    for i in range(34):
        k.grass(-FENCE / 2 + FENCE * k.rnd.random(), k.rnd.normal(0, 0.10), 0, 0.38, ("#6f8a3e", "#7f9446", "#8d8f4c"), 3)
    return k.finish("rail_fence", 0.65, 0.35, 24, ground=True)


def stone(k, x, y, z, w, d, h, color, rough=0.26):
    """A field stone laid in a wall: a box worn round, its faces a little hollow or swollen."""
    n = 5
    g = np.linspace(-1, 1, n)
    v, f = [], []
    seed = k.rnd.random(6) * 9
    for ax in range(3):
        for s in (-1, 1):
            b = len(v)
            for i in g:
                for j in g:
                    p = np.zeros(3)
                    p[ax], p[(ax + 1) % 3], p[(ax + 2) % 3] = s, i, j
                    v.append(p)
            for i in range(n - 1):
                for j in range(n - 1):
                    q = (b + i * n + j, b + (i + 1) * n + j, b + (i + 1) * n + j + 1, b + i * n + j + 1)
                    f.append(q if s > 0 else q[::-1])
    p = np.array(v)
    r = np.linalg.norm(p, axis=1)[:, None]
    m = np.max(np.abs(p), axis=1)[:, None]
    p = p * (1 - 0.20 * (r / m - 1) / 0.732)  # the corners worn away
    p *= 1 + rough * 0.5 * (np.sin(p @ (2.1, 1.3, 0.7) + seed[0]) * np.sin(p @ (-1.1, 2.3, 1.7) + seed[1]))[:, None]
    q = np.unique(np.round(p, 5), axis=0, return_inverse=True)
    f = [tuple(q[1].ravel()[list(t)]) for t in f]
    a = seed[2] * 0.02 - 0.09
    P = q[0] * (w / 2, d / 2, h / 2)
    P = np.column_stack([P[:, 0], P[:, 1], P[:, 2] + P[:, 0] * a * 0.4]) + (x, y, z)
    k.add(P, f, color, "stone")


STONES = ("#8f8a80", "#9d9689", "#7f7c76", "#a89c86", "#8a8273", "#97928b")


def stone_wall():
    """Dry-stone wall, one run of 4.75 m x 1.15 m: battered courses that break joint, both faces, a rubble core, upright copes, moss."""
    k = Sculpt(29)
    z, course = 0.0, 0
    while z < 0.92:
        h = 0.17 - 0.06 * z + k.rnd.uniform(-0.01, 0.015)
        half = 0.27 - 0.09 * z
        for s in (-1, 1):
            x = -FENCE / 2 - k.rnd.random() * 0.12
            while x < FENCE / 2:
                w = h * k.rnd.uniform(1.2, 2.5)
                x0, x1 = max(x, -FENCE / 2), min(x + w, FENCE / 2)
                if x1 - x0 > 0.05:
                    c = shade(STONES[int(k.rnd.random() * 6)], k.rnd.uniform(0.85, 1.12))
                    if k.rnd.random() < 0.16:
                        c = "#7c8261"
                    stone(k, (x0 + x1) / 2, s * (half - 0.10) + k.rnd.normal(0, 0.008), z + h / 2, x1 - x0 + 0.004, 0.22, h * k.rnd.uniform(0.95, 1.04) + 0.006, c)
                x += w
        z += h
        course += 1
    k.box((0, 0, z / 2 - 0.02), (FENCE - 0.05, 0.22, z), "#4a463e", "rubble", 0.01)
    x = -FENCE / 2
    while x < FENCE / 2 - 0.03:  # copes on edge
        w = k.rnd.uniform(0.07, 0.14)
        h = k.rnd.uniform(0.18, 0.27)
        stone(k, x + w / 2, k.rnd.normal(0, 0.012), z + h / 2 - 0.02, w, 0.36, h, shade(STONES[int(k.rnd.random() * 6)], k.rnd.uniform(0.85, 1.12)))
        x += w
    for i in range(46):
        a = -FENCE / 2 + FENCE * k.rnd.random()
        s = -1 if k.rnd.random() < 0.5 else 1
        zz = k.rnd.random() ** 2 * 1.0
        k.dome((a, s * (0.275 - 0.09 * zz), zz), (0.05 + 0.05 * k.rnd.random(), 0.05, 0.02), shade("#5f6f34", k.rnd.uniform(0.8, 1.2)), "leaf", 9, 3, (0, s, 0.3))
    for i in range(30):
        k.grass(-FENCE / 2 + FENCE * k.rnd.random(), (-1 if i % 2 else 1) * 0.33, 0, 0.32, ("#6f8a3e", "#7f9446", "#8d8f4c"), 3)
    return k.finish("stone_wall", 0.8, 0.30, 24, ground=True)


def boxwood_hedge():
    """Clipped box hedge, one run of 4.75 m x 1.15 m: a dense skin of small leaves, sharp-cut top, stems and dark inside showing at the foot."""
    k = Sculpt(31)
    L, D, H = FENCE, 0.68, 1.12
    k.box((0, 0, H / 2 + 0.05), (L - 0.10, D - 0.16, H - 0.18), "#1c2714", "leaf", 0.05)
    n = 8200
    for i in range(n):
        u = k.rnd.random()
        if u < 0.30:
            p, o = np.array([k.rnd.uniform(-L / 2, L / 2), k.rnd.uniform(-D / 2, D / 2), H]), np.array([0, 0, 1.0])
        elif u < 0.94:
            s = 1 if k.rnd.random() < 0.5 else -1
            p, o = np.array([k.rnd.uniform(-L / 2, L / 2), s * D / 2, 0.10 + (H - 0.10) * k.rnd.random()]), np.array([0, s, 0.0])
        else:
            s = 1 if k.rnd.random() < 0.5 else -1
            p, o = np.array([s * L / 2, k.rnd.uniform(-D / 2, D / 2), 0.10 + (H - 0.10) * k.rnd.random()]), np.array([s, 0, 0.0])
        wob = 0.018 * math.sin(p[0] * 3.1) + 0.012 * math.sin(p[0] * 7.7 + p[2] * 4)
        up = o + k.rnd.normal(0, 0.55, 3) + (0, 0, 0.35)
        size = k.rnd.uniform(0.075, 0.12)
        q = p + o * wob - up / np.linalg.norm(up) * size * 0.75
        tone = 0.62 + 0.38 * min(1, p[2] / 0.6)
        k.twig(q, np.cross(up, k.rnd.normal(0, 1, 3)), up, size, shade(("#4c6e2e", "#567b34", "#426128", "#6a8d3e")[int(k.rnd.random() * 4)], tone * k.rnd.uniform(0.88, 1.12)), "small", o + (0, 0, 0.45))
    for i in range(40):
        x, y = k.rnd.uniform(-L / 2 + 0.1, L / 2 - 0.1), k.rnd.uniform(-0.2, 0.2)
        k.limb((x, y, 0), (x + k.rnd.normal(0, 0.1), y * 1.3, 0.35), 0.014, 0.008, "#5c5040", 0.08, 4, 5)
    k.box((0, 0, 0.012), (L, D + 0.10, 0.024), "#3b2e22", "stone", 0.006)
    return k.finish("boxwood_hedge", 0.6, 0.30, 12, ground=True)


# -- square: a stall, a fountain -----------------------------------------------------------------------------------------
def crate(k, x, y, z, w, d, h, tilt=0.0, color="#b08a5c"):
    """A slatted fruit crate, tilted toward the customer."""
    def build():
        for i in range(3):
            zz = 0.03 + i * (h - 0.05) / 2
            for s in (-1, 1):
                slat(k, (-w / 2, s * d / 2, zz), (w / 2, s * d / 2, zz), 0.045, 0.010, (0, s, 0), color, "wood")
                slat(k, (s * w / 2, -d / 2, zz), (s * w / 2, d / 2, zz), 0.045, 0.010, (s, 0, 0), color, "wood")
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box((sx * (w / 2 - 0.012), sy * (d / 2 - 0.012), h / 2), (0.022, 0.022, h), color, "wood", 0.002)
        k.box((0, 0, 0.008), (w - 0.01, d - 0.01, 0.012), "#8d6c46", "wood", 0.002)
    keep = k.at.copy()
    k.at = k.at @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(tilt, 4, "X")
    build()
    inner = k.at.copy()
    k.at = keep
    return inner


def fill(k, at, w, d, h, r, colors, stem=None, flat_=1.0, n=None):
    """A crate heaped with fruit."""
    keep = k.at.copy()
    k.at = at
    nx, ny = max(1, int(w * 0.94 / (2 * r))), max(1, int(d * 0.94 / (2 * r)))
    for layer in range(2):
        for i in range(nx - layer):
            for j in range(ny - layer):
                x = -w / 2 * 0.94 + (i + 0.5 + layer * 0.5) * w * 0.94 / nx
                y = -d / 2 * 0.94 + (j + 0.5 + layer * 0.5) * d * 0.94 / ny
                if layer and k.rnd.random() < 0.18:
                    continue
                p = np.array([x, y, h - r * 0.55 + layer * r * 1.25]) + k.rnd.normal(0, r * 0.12, 3)
                c = shade(colors[int(k.rnd.random() * len(colors))], k.rnd.uniform(0.88, 1.1))
                up = np.array([k.rnd.normal(0, 0.4), k.rnd.normal(0, 0.4), 1])
                k.dome(p, (r, r, r * 0.92 * flat_), c, "paint", 12, 5, up)
                k.dome(p, (r, r, r * 0.9 * flat_), c, "paint", 12, 4, -up)
                if stem:
                    u = up / np.linalg.norm(up)
                    k.bar(p + u * r * 0.85 * flat_, p + u * r * 1.2 * flat_, r * 0.07, stem, "wood", 5)
    k.at = keep


def market_stall():
    """Market stall, 3 m: timber frame, sagging striped awning with a scalloped valance, tilted crates of fruit and greens, scales, slates."""
    k = Sculpt(37)
    W, D = 3.0, 1.9
    wood = "#8b6a49"
    for x in (-1, 1):
        for y, h in ((-1, 2.25), (1, 2.62)):
            k.box((x * (W / 2 - 0.10), y * (D / 2 - 0.12), h / 2), (0.075, 0.075, h), wood, "wood", 0.006, vary=0.1)
        k.bar((x * (W / 2 - 0.10), -D / 2 + 0.12, 1.75), (x * (W / 2 - 0.10), -0.35, 2.34), 0.022, wood, "wood", 6)
        slat(k, (x * (W / 2 - 0.10), -D / 2 + 0.02, 2.24), (x * (W / 2 - 0.10), D / 2 - 0.02, 2.62), 0.07, 0.05, (0, 0, 1), wood, "wood")
        slat(k, (x * (W / 2 - 0.10), -D / 2 + 0.12, 0.62), (x * (W / 2 - 0.10), D / 2 - 0.12, 0.62), 0.09, 0.03, (x, 0, 0), wood, "wood")
    for y, z in ((-D / 2 + 0.12, 2.22), (D / 2 - 0.12, 2.60), (0, 2.42)):
        slat(k, (-W / 2 - 0.12, y, z), (W / 2 + 0.12, y, z), 0.07, 0.05, (0, -1, 0), wood, "wood")
    # awning: sagging between the bars, red and cream
    nx, ny = 60, 14
    X = np.linspace(-W / 2 - 0.22, W / 2 + 0.22, nx + 1)
    T = np.linspace(0, 1, ny + 1)
    y0, y1 = D / 2 + 0.08, -D / 2 - 0.42
    def cloth(x, t):
        y = y0 + (y1 - y0) * t
        z = 2.79 - 0.50 * t - 0.040 * np.abs(np.sin(t * math.pi * 1.6)) - 0.012 * np.sin((x + W / 2) * math.pi / W) ** 2
        return np.stack([x, y, z], -1)
    G = cloth(*np.meshgrid(X, T, indexing="ij"))
    for i in range(nx):
        c = "#a8322c" if (i // 4) % 2 else "#ebe3d0"
        for j in range(ny):
            q = [G[i, j], G[i, j + 1], G[i + 1, j + 1], G[i + 1, j]]
            k.quads([q, [p - (0, 0, 0.006) for p in q[::-1]]], c, "cloth")
        if i % 4 == 0:
            a = np.linspace(0, math.pi, 9)
            xs = X[i] + (X[min(i + 4, nx)] - X[i]) * (1 - np.cos(a)) / 2
            top = G[i, ny][2]
            lo = [(x, y1 - 0.004, top - 0.13 - 0.07 * math.sin(b)) for x, b in zip(xs, a)]
            hi = [(x, y1 - 0.004, G[min(i + 4, nx), ny][2] * (x - xs[0]) / (xs[-1] - xs[0]) + top * (1 - (x - xs[0]) / (xs[-1] - xs[0])) + 0.002) for x in xs]
            for p, q, r, s in zip(lo, lo[1:], hi[1:], hi):
                k.quads([[p, q, r, s], [tuple(np.array(t) + (0, 0.006, 0)) for t in (s, r, q, p)]], c, "cloth")
    # the table and its boards
    for i in range(9):
        slat(k, (-W / 2 + 0.02, -D / 2 + 0.16 + i * 0.128, 0.80), (W / 2 - 0.02, -D / 2 + 0.16 + i * 0.128, 0.80), 0.122, 0.028, (0, 0, 1), "#a07d55", "wood")
    for i in range(16):  # skirt boards
        slat(k, (-W / 2 + 0.17 + i * 0.178, -D / 2 + 0.115, 0.10), (-W / 2 + 0.17 + i * 0.178, -D / 2 + 0.115, 0.76), 0.165, 0.018, (0, -1, 0), "#5f7a63", "wood")
    goods = [(0.052, ("#c8202a", "#b01c22", "#d6503a"), "#5a4126"), (0.056, ("#e8881c", "#f0982a"), None), (0.050, ("#7fae3a", "#94bd48"), "#5a4126"), (0.034, ("#7a2444", "#5c1c3c"), None), (0.055, ("#e3c12f", "#eacb45"), None), (0.048, ("#cf3a22", "#e04a2a"), "#3f6a2a")]
    for i, (r, c, st) in enumerate(goods):
        at = crate(k, -1.24 + i * 0.496, -0.50, 0.90, 0.46, 0.50, 0.17, 0.30)
        fill(k, at, 0.43, 0.47, 0.17, r, c, st)
    for i in range(5):  # greens behind
        at = crate(k, -1.18 + i * 0.52, 0.04, 1.04, 0.48, 0.40, 0.17, 0.30, "#a37e52")
        if i in (1, 3):
            keep, k.at = k.at.copy(), at
            for a in range(6):
                k.clump((-0.16 + 0.16 * (a % 3), -0.09 + 0.18 * (a // 3), 0.20), (0.085, 0.085, 0.075), 34, 0.10, ("#6f9a3c", "#86ad4c") if i == 1 else ("#3f6b34", "#4d7a3c"), "broad", -0.2)
            k.at = keep
        else:
            fill(k, at, 0.45, 0.37, 0.17, (0.042, 0.03, 0.045)[i // 2], (("#d9772a", "#e08a3c"), ("#c79a5e", "#b98a4e"), ("#5b3a7a", "#4a2e66"))[i // 2], None, (1, 1, 1.3)[i // 2])
    for i in range(6):  # slates with prices
        at = Matrix.Translation((-1.24 + i * 0.496, -0.79, 0.955)) @ Matrix.Rotation(math.radians(72), 4, "X")
        k.plate(rrect(0, 0, 0.17, 0.11, 0.008), 0.006, "#22262a", "stone", at)
        k.plate(rrect(0, 0, 0.19, 0.13, 0.010), 0.004, "#a8875a", "wood", at @ Matrix.Translation((0, 0, -0.004)))
        words(k, ("2.50", "3.20", "1.90", "4.80", "2.10", "3.60")[i], 0.048, "#f1efe6", at @ Matrix.Translation((0, 0, 0.004)))
    # scales, a stack of paper bags, a hanging lamp
    k.box((1.12, 0.02, 1.19), (0.26, 0.22, 0.12), "#d7d9da", "paint", 0.02)
    k.lathe([(1.25, 0.02), (1.29, 0.02), (1.30, 0.12), (1.335, 0.165), (1.340, 0.165), (1.305, 0.11), (1.30, 0.0)], (1.12, 0.02, 0), "#c5cacd", "steel", "Z", 28)
    k.plate(rrect(0, 0, 0.16, 0.05, 0.006), 0.003, "#0c2a1c", "screen", upright((1.12, -0.092, 1.19)))
    for i in range(5):
        k.box((0.72 + 0.01 * i, 0.06, 1.13 + 0.016 * i), (0.22, 0.30, 0.014), "#c4a273", "cloth", 0.003, ("Z", 3 * i))
    for x in (-0.8, 0.8):
        k.bar((x, -0.35, 2.40), (x, -0.35, 2.12), 0.004, BLACK, "rubber", 5)
        k.lathe([(2.12, 0.02), (2.10, 0.05), (2.02, 0.13), (2.015, 0.13), (2.09, 0.045)], (x, -0.35, 0), "#2c4a3c", "paint", "Z", 24)
        k.dome((x, -0.35, 2.05), (0.032, 0.032, 0.045), "#ffe2ae", "lamp", 12, 5, (0, 0, -1))
    for x in (-1.25, 1.22):
        at = crate(k, x, 0.62, 0.0, 0.50, 0.40, 0.28, 0.0)
        fill(k, at, 0.47, 0.37, 0.28, 0.05, ("#b8894f", "#a87a44"))
    return k.finish("market_stall", 0.7, 0.45, 24, ground=True)


def stone_fountain():
    """Square fountain, 6 m across: moulded limestone basin on two steps, a carved stem, two tazzas with lobed rims, falling water."""
    k = Sculpt(41)
    S = "#b9b1a1"
    k.lathe([(0, 3.0), (0.13, 3.0), (0.145, 2.98), (0.145, 2.72), (0.29, 2.72), (0.305, 2.70), (0.305, 2.46)], (0, 0, 0), "#a39c8f", "stone", "Z", 72)
    k.lathe([(0.30, 2.46), (0.40, 2.46), (0.44, 2.40), (0.48, 2.33), (0.74, 2.31), (0.78, 2.36), (0.82, 2.45), (0.90, 2.48), (0.94, 2.47), (0.955, 2.43), (0.955, 2.14), (0.94, 2.10), (0.88, 2.08), (0.36, 2.06)], (0, 0, 0), S, "stone", "Z", 96)
    for i in range(16):  # raised panels round the basin
        a = TAU * (i + 0.5) / 16
        n = np.array([math.cos(a), math.sin(a), 0])
        k.box(n * 2.322 + (0, 0, 0.61), (0.03, 0.62, 0.16), S, "stone", 0.012, ("Z", math.degrees(a)))
        b = TAU * i / 16
        n = np.array([math.cos(b), math.sin(b), 0])
        k.box(n * 2.335 + (0, 0, 0.61), (0.07, 0.12, 0.27), "#c4bcab", "stone", 0.012, ("Z", math.degrees(b)))
    disc = lambda r, z, n=64, rings=14: (np.vstack([[(0, 0, z)]] + [np.column_stack([q * np.cos(np.linspace(0, TAU, n, endpoint=False)), q * np.sin(np.linspace(0, TAU, n, endpoint=False)), np.full(n, z)]) for q in np.linspace(r / rings, r, rings)]), [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in range(rings - 1) for i in range(n)])
    def pool(r, z, a=0.012, x=0.0):
        v, f = disc(r, z)
        d = np.hypot(v[:, 0], v[:, 1])
        v[:, 2] += a * np.sin(d * 17) * np.exp(-((d - r * 0.55) / (r * 0.5)) ** 2)
        k.add(v, f, "#2c4d50", "water")
    pool(2.07, 0.82)
    k.lathe([(0.36, 2.07), (0.36, 0.0)], (0, 0, 0), "#5d7672", "stone", "Z", 48)
    # stem, tazzas
    k.lathe([(0.36, 0.62), (0.90, 0.62), (0.94, 0.58), (1.00, 0.50), (1.06, 0.34), (1.12, 0.27), (1.22, 0.30), (1.34, 0.36), (1.46, 0.33), (1.60, 0.21), (1.68, 0.19), (1.72, 0.27), (1.78, 0.30)], (0, 0, 0), S, "stone", "Z", 48)
    def tazza(z, r, h, lobes):
        n = lobes * 8
        a = np.linspace(0, TAU, n, endpoint=False)
        prof = [(0, 0.22), (0.10, 0.45), (0.32, 0.72), (0.62, 0.92), (0.86, 1.0), (1.0, 1.0), (1.03, 0.965), (0.98, 0.93), (0.80, 0.88), (0.45, 0.62), (0.34, 0.0)]
        v = []
        for i, (u, q) in enumerate(prof):
            w = 0.055 * math.sin(math.pi * min(1, u * 0.9)) if 0 < i < 5 else 0.02
            rr = r * q * (1 + w * (np.abs(np.sin(a * lobes / 2)) - 0.6))
            v.append(np.column_stack([rr * np.cos(a), rr * np.sin(a), np.full(n, z + u * h)]))
        k.add(np.vstack(v), [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)], S, "stone")
        pool(r * 0.925, z + h * 0.93, 0.006)
        return n
    tazza(1.76, 1.18, 0.34, 20)
    k.lathe([(2.05, 0.30), (2.12, 0.28), (2.16, 0.18), (2.30, 0.15), (2.44, 0.21), (2.56, 0.18), (2.66, 0.12), (2.70, 0.16), (2.74, 0.18)], (0, 0, 0), S, "stone", "Z", 40)
    tazza(2.72, 0.62, 0.22, 14)
    k.lathe([(2.90, 0.14), (2.96, 0.10), (3.06, 0.08), (3.14, 0.12), (3.24, 0.13), (3.34, 0.08), (3.40, 0.05), (3.46, 0.065), (3.52, 0.0)], (0, 0, 0), S, "stone", "Z", 28)
    # water: thin sheets that break in threads, and jets
    def thread(p, q, out, w=0.010, c="#cfe2e6"):
        t = np.linspace(0, 1, 9)
        r = np.outer(1 - t, p) + np.outer(t, q)
        r[:, 2] = p[2] - (p[2] - q[2]) * t ** 2
        r[:, :2] = np.outer(np.ones(9), p[:2]) + np.outer(t, np.asarray(q[:2]) - p[:2])
        k.tube(r, w * (1 + 0.5 * np.sin(t * 9 + p[0] * 20)), c, "water", 5, False)
    for r, z, z1, n, o in ((1.185, 2.07, 0.83, 60, 0.12), (0.62, 2.93, 2.08, 34, 0.09)):
        for i in range(n):
            a = TAU * (i + k.rnd.uniform(-0.3, 0.3)) / n
            e = np.array([math.cos(a), math.sin(a), 0])
            thread(e * r + (0, 0, z), e * (r + o) + (0, 0, z1), o, k.rnd.uniform(0.004, 0.012))
            if i % 2:
                k.dome(e * (r + o) + (0, 0, z1), (0.05, 0.05, 0.022), "#dfeaec", "water", 8, 2)
    for i in range(12):
        a = TAU * i / 12
        t = np.linspace(0, 1, 15)
        rr, zz = 1.95 - 1.10 * t, 0.86 + 1.10 * 4 * t * (1 - t) * 0.62
        k.tube(np.column_stack([rr * math.cos(a), rr * math.sin(a), zz]), 0.008 + 0.010 * t, "#d6e6ea", "water", 6, False)
        k.lathe([(0.80, 0.022), (0.88, 0.018)], (1.96 * math.cos(a), 1.96 * math.sin(a), 0), "#7d6a3c", "cast", "Z", 10)
    k.tube([(0, 0, 3.5), (0, 0, 3.72), (0, 0, 3.86)], [0.012, 0.020, 0.004], "#d6e6ea", "water", 6)
    return k.finish("stone_fountain", 0.7, 0.60, 28, ground=True)


# -- signs ---------------------------------------------------------------------------------------------------------------
def pole(k, high, r=0.030, color=GALV):
    k.lathe([(0, 0.11), (0.012, 0.11), (0.05, r + 0.012), (0.06, r)], (0, 0, 0), color, "steel", "Z", 20)
    k.lathe([(0.05, r), (high, r), (high + 0.012, r * 0.8), (high + 0.016, 0)], (0, 0, 0), color, "steel", "Z", 20)


def clamps(k, zs, r=0.030, w=0.20):
    for z in zs:
        k.lathe([(z - 0.018, r + 0.004), (z + 0.018, r + 0.004)], (0, 0, 0), "#83898d", "steel", "Z", 16)
        k.box((0, -r - 0.012, z), (w, 0.018, 0.036), "#83898d", "steel", 0.002)
        for s in (-1, 1):
            k.box((s * (r + 0.018), 0, z), (0.026, 0.012, 0.030), "#83898d", "steel", 0.002)
            bolts(k, [(s * (r + 0.02), 0.006, z)], 0.007, GALV, (0, 1, 0))


def disc_sign(k, z, r, face, edge="#8d9296"):
    at = upright((0, -0.054, z))
    k.plate(ring(r, 64), 0.003, face, "paint", at)
    k.plate(ring(r, 64), 0.014, edge, "steel", upright((0, -0.045, z), (0, 1, 0)), (ring(r - 0.012, 64)[::-1],))
    k.plate(ring(r, 64), 0.002, edge, "steel", upright((0, -0.051, z), (0, 1, 0)))
    return at


def road_sign():
    """Speed limit sign, 60 cm disc at 2.3 m on a galvanised pole, clamps and folded rim behind."""
    k = Sculpt(43)
    pole(k, 2.62)
    clamps(k, (2.14, 2.46))
    at = disc_sign(k, 2.30, 0.30, "#f4f3ef")
    flat(k, ring(0.292, 64), "#b8141c", at, "paint", (ring(0.222, 64)[::-1],))
    words(k, "50", 0.215, "#121214", at)
    return k.finish("road_sign", 0.6, 0.25, 24, ground=True)


def road_sign_no_entry():
    """No entry sign: red disc, white bar, on the same pole, a small plate under it."""
    k = Sculpt(44)
    pole(k, 2.62)
    clamps(k, (2.14, 2.46, 1.86))
    at = disc_sign(k, 2.30, 0.30, "#f4f3ef")
    flat(k, ring(0.292, 64), "#b8141c", at)
    flat(k, rrect(0, 0, 0.44, 0.092, 0.006), "#f6f5f1", at @ Matrix.Translation((0, 0, 0.0012)))
    p = upright((0, -0.054, 1.86))
    k.plate(rrect(0, 0, 0.44, 0.16, 0.02), 0.003, "#f4f3ef", "paint", p)
    words(k, "SAUF VELOS", 0.052, "#121214", p)
    return k.finish("road_sign_no_entry", 0.6, 0.25, 24, ground=True)


def road_sign_parking():
    """Parking sign: a blue square with a white P and a plate with the hours."""
    k = Sculpt(45)
    pole(k, 2.62)
    clamps(k, (2.16, 2.46, 1.84))
    at = upright((0, -0.054, 2.31))
    k.plate(rrect(0, 0, 0.50, 0.50, 0.035), 0.003, "#f4f3ef", "paint", at)
    flat(k, rrect(0, 0, 0.478, 0.478, 0.028), "#123f8f", at)
    words(k, "P", 0.33, "#f6f5f1", at @ Matrix.Translation((0, 0, 0.0012)))
    k.plate(rrect(0, 0, 0.50, 0.50, 0.035), 0.002, "#8d9296", "steel", upright((0, -0.051, 2.31), (0, 1, 0)))
    p = upright((0, -0.054, 1.84))
    k.plate(rrect(0, 0, 0.50, 0.26, 0.02), 0.003, "#f4f3ef", "paint", p)
    words(k, "8 - 19 H", 0.065, "#121214", p, 0.05)
    words(k, "2 H MAX", 0.050, "#121214", p, -0.06)
    return k.finish("road_sign_parking", 0.6, 0.25, 24, ground=True)


def street_sign():
    """Corner name plates, 3.2 m: two green blades crossed in a cast finial on a fluted black pole, and a one-way arrow."""
    k = Sculpt(46)
    k.lathe([(0, 0.14), (0.05, 0.14), (0.07, 0.115), (0.28, 0.10), (0.32, 0.075), (0.36, 0.085), (0.40, 0.055)], (0, 0, 0), BLACK, "cast", "Z", 28)
    k.lathe([(0.38, 0.040), (3.08, 0.036)], (0, 0, 0), BLACK, "cast", "Z", 8)
    k.lathe([(3.06, 0.055), (3.10, 0.055), (3.12, 0.03), (3.42, 0.03), (3.44, 0.05), (3.48, 0.055), (3.53, 0.05), (3.57, 0.018), (3.62, 0.0)], (0, 0, 0), BLACK, "cast", "Z", 24)
    for z, name, turn in ((3.18, "ORCHESTRA AV", 0), (3.35, "BLUE NOTE ST", 90)):
        def blade():
            for s in (-1, 1):
                at = upright((0, s * 0.040, z), (0, s, 0))
                k.plate(rrect(0, 0, 0.98, 0.16, 0.012), 0.003, "#f1f0ea", "paint", at)
                flat(k, rrect(0, 0, 0.962, 0.142, 0.009), "#0f5a38", at)
                words(k, name, 0.080, "#f6f5f0", at @ Matrix.Translation((0, 0, 0.0012)))
            k.box((0, 0, z), (0.965, 0.078, 0.150), "#a5aaad", "steel", 0.004)
        k.place(blade, (0, 0, 0), turn)
    at = upright((0, -0.046, 2.62))
    k.plate(rrect(0, 0, 0.76, 0.25, 0.015), 0.003, "#121214", "paint", at)
    flat(k, np.array([(-0.35, -0.045), (0.18, -0.045), (0.18, -0.10), (0.35, 0.0), (0.18, 0.10), (0.18, 0.045), (-0.35, 0.045)]), "#f4f3ef", at)
    words(k, "ONE WAY", 0.056, "#121214", at @ Matrix.Translation((0, 0, 0.0012)), 0, -0.07)
    k.plate(rrect(0, 0, 0.76, 0.25, 0.015), 0.002, "#8d9296", "steel", upright((0, -0.042, 2.62), (0, 1, 0)))
    return k.finish("street_sign", 0.6, 0.25, 24, ground=True)


def street_sign_bus():
    """Bus stop, 2.9 m: a flag with the lines, a glazed timetable case, a litter bin on the pole."""
    k = Sculpt(47)
    pole(k, 2.86, 0.038, "#3a3f44")
    for s in (-1, 1):
        at = upright((0.30, s * 0.022, 2.58), (0, s, 0))
        k.plate(rrect(0, 0, 0.50, 0.50, 0.04), 0.003, "#f2f1ec", "paint", at)
        flat(k, rrect(0, 0.085, 0.47, 0.30, 0.03), "#0b4d8c", at)
        flat(k, np.vstack([rrect(0, 0.09, 0.24, 0.17, 0.03)]), "#f6f5f0", at @ Matrix.Translation((0, 0, 0.0012)))
        for x in (-0.07, 0.0, 0.07):
            flat(k, rrect(x, 0.115, 0.055, 0.055, 0.006), "#0b4d8c", at @ Matrix.Translation((0, 0, 0.0024)))
        for x in (-0.07, 0.07):
            flat(k, ring(0.021, 20, (x, 0.005)), "#f6f5f0", at @ Matrix.Translation((0, 0, 0.0012)))
        for i, (t, c) in enumerate((("12", "#c9372c"), ("38", "#2b8a4b"), ("N4", "#25272b"))):
            flat(k, rrect(-0.155 + 0.155 * i, -0.155, 0.135, 0.105, 0.012), c, at)
            words(k, t, 0.062, "#ffffff", at @ Matrix.Translation((0, 0, 0.0012)), -0.155, -0.155 + 0.155 * i)
    k.box((0.30, 0, 2.58), (0.49, 0.040, 0.49), "#8d9296", "steel", 0.004)
    for z in (2.40, 2.76):
        k.box((0.03, 0, z), (0.09, 0.05, 0.03), "#3a3f44", "paint", 0.003)
    k.box((0, -0.075, 1.45), (0.42, 0.055, 0.62), "#3a3f44", "paint", 0.008)
    at = upright((0, -0.1035, 1.45))
    flat(k, rrect(0, 0, 0.37, 0.57, 0.006), "#efeee8", at)
    words(k, "LIGNE 12", 0.030, "#c9372c", at @ Matrix.Translation((0, 0, 0.0012)), 0.245)
    for i in range(15):
        for j in range(5):
            if (i * 7 + j * 3) % 11:
                flat(k, rrect(-0.142 + j * 0.071, 0.195 - i * 0.030, 0.050, 0.011, 0.001), "#4a4d52", at @ Matrix.Translation((0, 0, 0.0006)))
    k.plate(rrect(0, 0, 0.38, 0.58, 0.006), 0.003, "#dfe6e8", "glass", upright((0, -0.112, 1.45)))
    k.lathe([(0.42, 0.13), (0.43, 0.15), (0.86, 0.165), (0.87, 0.175), (0.89, 0.175), (0.89, 0.160), (0.80, 0.155)], (0, 0.21, 0), "#4b5156", "steel", "Z", 32)
    k.lathe([(0.60, 0.15), (0.60, 0.0)], (0, 0.21, 0), "#141516", "rubber", "Z", 24)
    k.box((0, 0.05, 0.70), (0.05, 0.05, 0.16), "#3a3f44", "paint", 0.004)
    return k.finish("street_sign_bus", 0.6, 0.30, 24, ground=True)


def street_sign_crossing():
    """Crossing sign, 2.7 m: blue square, white triangle, a walker on the stripes; black and white pole, amber beacon."""
    k = Sculpt(48)
    pole(k, 2.70)
    for i in range(6):
        k.lathe([(0.10 + i * 0.36, 0.0315), (0.28 + i * 0.36, 0.0315)], (0, 0, 0), "#141416" if i % 2 == 0 else "#efeee9", "paint", "Z", 20)
        k.lathe([(0.28 + i * 0.36, 0.0315), (0.46 + i * 0.36, 0.0315)], (0, 0, 0), "#efeee9" if i % 2 == 0 else "#141416", "paint", "Z", 20)
    clamps(k, (2.30, 2.56))
    at = upright((0, -0.054, 2.43))
    k.plate(rrect(0, 0, 0.50, 0.50, 0.035), 0.003, "#f4f3ef", "paint", at)
    flat(k, rrect(0, 0, 0.478, 0.478, 0.028), "#123f8f", at)
    up = lambda q: at @ Matrix.Translation((0, 0, q))
    flat(k, np.array([(-0.20, -0.165), (0.20, -0.165), (0.0, 0.195)]), "#f6f5f1", up(0.0012))
    ink = "#101114"
    flat(k, ring(0.022, 20, (0.012, 0.105)), ink, up(0.0024))
    for q in ([(-0.012, 0.075), (0.030, 0.070), (0.028, -0.015), (-0.010, -0.015)], [(-0.010, -0.010), (0.012, -0.012), (-0.030, -0.075), (-0.052, -0.110), (-0.070, -0.100), (-0.050, -0.065)], [(0.006, -0.012), (0.028, -0.010), (0.045, -0.060), (0.062, -0.112), (0.040, -0.114), (0.026, -0.064)], [(0.024, 0.070), (0.062, 0.025), (0.052, 0.014), (0.020, 0.048)], [(-0.010, 0.072), (-0.048, 0.022), (-0.038, 0.012), (-0.006, 0.045)]):
        q = np.array(q)
        if (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() < 0:
            q = q[::-1]
        flat(k, q, ink, up(0.0024))
    for i in range(5):
        flat(k, rrect(-0.128 + i * 0.064, -0.140, 0.036, 0.026, 0.001), ink, up(0.0024))
    k.plate(rrect(0, 0, 0.50, 0.50, 0.035), 0.002, "#8d9296", "steel", upright((0, -0.051, 2.43), (0, 1, 0)))
    k.lathe([(2.70, 0.036), (2.74, 0.050), (2.76, 0.050)], (0, 0, 0), "#2a2d30", "paint", "Z", 24)
    k.lathe([(2.76, 0.050), (2.80, 0.066), (2.87, 0.068), (2.93, 0.045), (2.945, 0.0)], (0, 0, 0), "#f0971e", "lamp", "Z", 24)
    return k.finish("street_sign_crossing", 0.6, 0.25, 24, ground=True)


MODELS = {f.__name__: f for f in (street_lamp, street_mast, traffic_signal, park_bench, flower_planter, picket_fence, village_gate, rail_fence, stone_wall, boxwood_hedge, market_stall, stone_fountain, road_sign, road_sign_no_entry, road_sign_parking, street_sign, street_sign_bus, street_sign_crossing)}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
