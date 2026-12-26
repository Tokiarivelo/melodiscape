"""What flies, at real size (bpy 5), after free photographs of each kind; own designs, own airlines.

    ~/.venvs/bpy/bin/python scripts/blender/build_aircraft.py --out <scratch> [--only plane_airliner,plane_light,plane_sea,heli_city,balloon_hot,airship]

- `plane_airliner` twin jet, 38 x 35 m, fan blades, winglets, wheels up; `plane_light` high-wing single, 8.3 x 11 m, two seats behind real panes
- `plane_sea` twin turboprop on floats, 15.8 x 19.8 m; `heli_city` 11.6 m, rotor 10.7 m
- `balloon_hot` 25 m, its gores drawn like stained glass; `airship` 58 m
Nose toward +X. They rest on z = 0 (the app lifts them).
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_motor import both, seat  # noqa: E402
from craft_kit import Craft, rect  # noqa: E402
from sculpt_kit import chain, ell, prism, resample, slab_box, smax, smin  # noqa: E402

WHITE, INK = "#f2f2ee", "#15171a"


def fuselage(k, stations, bands, seg=48, power=2.0, slant=None):
    """A body through (x, half width, half height, centre z) from tail to nose; `bands(middle)` gives the colour of each strip, cut on its own rows;
    `slant(x)`: how far a row leans forward at its top, in metres a metre, so that a border of paint can lean too."""
    st = np.asarray(stations, float)
    a = np.linspace(0, math.tau, seg, endpoint=False) + math.pi / seg
    e = lambda q: np.sign(q) * np.abs(q) ** (2 / power)
    rows = []
    for x, w, h, z in st:
        xx = x + (slant(x) if slant else 0) * e(np.sin(a)) * h
        w, h, z = (np.interp(xx, st[:, 0], st[:, i]) for i in (1, 2, 3))
        rows.append(np.column_stack([xx, e(np.cos(a)) * w, z + e(np.sin(a)) * h]))
    rows = np.array(rows)
    from collections import defaultdict
    cells = defaultdict(list)
    for j in range(len(st) - 1):
        for i in range(seg):
            mid = rows[j : j + 2][:, [i, (i + 1) % seg]].reshape(-1, 3).mean(0)
            cells[bands(mid)].append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i))
    v = rows.reshape(-1, 3)
    n = np.zeros_like(rows)
    along = np.gradient(rows, axis=0)
    round_ = np.roll(rows, -1, 1) - np.roll(rows, 1, 1)
    n = np.cross(round_, along)
    n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
    if (n * (rows - rows.mean(1, keepdims=True))).sum() < 0:
        n = -n
    for color, faces in cells.items():
        q = np.array(faces)
        p = v[q]
        good = np.einsum("ij,ij->i", np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]), n.reshape(-1, 3)[q].mean(1)) > 0
        q[~good] = q[~good][:, ::-1]
        used, back = np.unique(q, return_inverse=True)
        k.add(v[used], back.reshape(-1, 4), color, "paint", n.reshape(-1, 3)[used], rank=0)

    def flank(p):
        """(x, z) on the starboard side."""
        p = np.atleast_2d(np.asarray(p, float))
        w, h, c = (np.interp(p[:, 0], st[:, 0], st[:, i]) for i in (1, 2, 3))
        s = np.clip(np.abs((p[:, 1] - c) / np.maximum(h, 1e-6)), 0, 0.999)
        return np.column_stack([p[:, 0], -w * (1 - s**power) ** (1 / power), p[:, 1]])
    return flank


def cap(k, loop, color, way, matter="paint"):
    k.lid(loop, color, matter, way)


def airliner():
    k = Craft()
    teal, gold = "#0f6f7c", "#e7a72e"
    z = 3.0
    st = [(-19.0, 0.10, 0.14, z + 1.02), (-18.2, 0.34, 0.42, z + 0.92), (-16.5, 0.80, 0.92, z + 0.66), (-14.0, 1.32, 1.45, z + 0.38), (-11.0, 1.74, 1.86, z + 0.10), (-8.5, 1.87, 1.98, z), *[(x, 1.88, 2.0, z) for x in np.arange(-7, 13.6, 1.5)],
          (14.4, 1.84, 1.97, z - 0.02), (15.6, 1.70, 1.84, z - 0.10), (16.7, 1.42, 1.56, z - 0.24), (17.6, 1.06, 1.18, z - 0.40), (18.3, 0.68, 0.76, z - 0.54), (18.75, 0.34, 0.38, z - 0.62), (18.95, 0.04, 0.05, z - 0.65)]
    q = np.array(st)
    xs = np.unique(np.concatenate([np.linspace(-19, 18.95, 90), q[:, 0], np.linspace(16, 18.95, 14)]))
    fine = np.column_stack([xs, *[np.interp(xs, q[:, 0], q[:, i]) for i in (1, 2, 3)]])
    for i in (1, 2, 3):  # no corner between the stations
        fine[2:-2, i] = np.convolve(fine[:, i], np.ones(5) / 5, "valid") * 0.6 + fine[2:-2, i] * 0.4
    flank = fuselage(k, fine, lambda m: teal if m[0] < -9.5 + (m[2] - z) * 1.3 else "#c9cfd2" if m[2] < z - 0.95 else WHITE, 56, slant=lambda x: 1.3 * max(0.0, 1 - abs(x + 9.5) / 6.5))
    # cabin panes, doors, cockpit
    def side():
        for x in np.arange(-11.6, 13.4, 0.53):
            if abs(x - 0.6) < 0.2:
                continue
            k.pane(flank, k.round_loop(rect(x - 0.115, x + 0.115, z + 0.36, z + 0.70), 0.09, 4), 0.006, "#1c2830", "glass", 0.3)
            k.rim(flank, k.round_loop(rect(x - 0.15, x + 0.15, z + 0.32, z + 0.74), 0.11, 4), k.round_loop(rect(x - 0.115, x + 0.115, z + 0.36, z + 0.70), 0.09, 4), 0.007, "#d6dadc", "paint")
        for x, w, lo, hi in ((14.0, 0.43, -0.75, 1.10), (-12.9, 0.38, -0.6, 1.10), (0.55, 0.26, 0.05, 1.02), (-0.45, 0.26, 0.05, 1.02)):
            loop = resample(k.round_loop(rect(x - w, x + w, z + lo, z + hi), 0.12, 4), 0.2)
            from real_kit import grown
            k.rim(flank, loop, grown(loop, -0.03), 0.005, "#7f878c", "paint")
        for a, b, lo, hi in ((16.05, 16.72, 0.42, 0.98), (16.78, 17.32, 0.36, 0.82)):
            k.pane(flank, resample([(a, z + lo), (b, z + lo - 0.06), (b - 0.16, z + hi - 0.16), (a + 0.02, z + hi)], 0.15), 0.008, "#141c22", "glass", 0.2)
        k.pane(flank, resample([(17.38, z + 0.32), (17.86, z + 0.16), (17.60, z + 0.42), (17.26, z + 0.62)], 0.12), 0.010, "#141c22", "glass", 0.2)
    both(k, side)
    # wings with flaps, slats, winglets, tracks
    def wing():
        secs = [(5.2, -1.3, z - 1.05, 7.6, 0.13), (1.75, -6.0, z - 0.62, 4.5, 0.115), (-3.6, -15.9, z + 0.42, 1.85, 0.10), (-4.2, -16.7, z + 0.62, 1.55, 0.09)]
        k.wing(secs, "#c3c9cc")
        k.wing([(-4.2, -16.7, z + 0.62, 1.55, 0.09), (-4.75, -17.05, z + 1.05, 1.30, 0.08), (-5.75, -17.45, z + 2.75, 0.55, 0.07)], teal)
        for t in (0.18, 0.42, 0.62, 0.8):  # fairings of the flap tracks
            y = -1.3 - 14.6 * t
            x = np.interp(-y, [1.3, 6, 15.9], [5.2 - 7.6, 1.75 - 4.5, -3.6 - 1.85])
            zz = np.interp(-y, [1.3, 6, 15.9], [z - 1.2, z - 0.78, z + 0.32])
            k.rows([np.column_stack([np.full(10, x + dx), y + np.cos(np.linspace(0, math.tau, 10, endpoint=False)) * r, zz - 0.06 + np.sin(np.linspace(0, math.tau, 10, endpoint=False)) * r * 1.3]) for dx, r in ((1.6, 0.01), (1.1, 0.11), (0.3, 0.15), (-0.5, 0.09), (-0.9, 0.01))], "#c3c9cc")
        k.rows([np.column_stack([np.linspace(2.0, -3.4, 12) - 4.0 * s, np.linspace(-5.7, -15.7, 12), np.linspace(z - 0.50, z + 0.45, 12) - 0.02 + s * 0.02]) for s in (0.0, 0.012)], "#7f878c", closed=False)
        k.wing([(-15.6, -0.5, z + 0.75, 3.2, 0.09), (-18.6, -6.2, z + 1.35, 1.25, 0.08)], "#c3c9cc")
        k.box((-4.6, -16.95, z + 0.9), (0.16, 0.10, 0.10), "#ff3b2a", "lamp", 0.03)
    both(k, wing)
    k.wing([(-11.9, 0, z + 1.25, 5.8, 0.10), (-13.6, 0, z + 2.9, 4.9, 0.10), (-17.4, 0, z + 7.7, 2.1, 0.09)], teal, upright=True)
    k.wing([(-8.6, 0, z + 1.7, 3.8, 0.03), (-12.4, 0, z + 2.55, 1.2, 0.05)], teal, upright=True)
    for s in (1, -1):  # the sign on the fin: three rising bars, like a stave
        for i in range(3):
            k.box((-15.7 - i * 0.55, s * 0.24, z + 4.2 + i * 0.55), (2.3 - i * 0.35, 0.05, 0.26), gold, "paint", 0.02, ("Y", -26))
    k.rows([np.column_stack([np.full(24, x), np.cos(np.linspace(0, math.tau, 24, endpoint=False)) * w, z - 1.55 + np.sin(np.linspace(0, math.tau, 24, endpoint=False)) * h]) for x, w, h in ((-5.2, 0.2, 0.2), (-3.6, 1.5, 0.62), (0, 1.95, 0.85), (3.6, 1.7, 0.72), (5.9, 0.3, 0.2))], "#c9cfd2")
    # engines: cowl, fan, core, pylon
    def engine():
        cx, cy, cz = 4.3, -5.05, z - 1.72
        k.lathe([(-2.2, 0.70), (-1.3, 0.92), (0.0, 1.07), (0.9, 1.05), (1.30, 0.99), (1.42, 0.92)], (cx, cy, cz), WHITE, "paint", "X", 40)
        k.lathe([(1.30, 0.995), (1.44, 0.94), (1.46, 0.90), (1.40, 0.84), (1.2, 0.80)], (cx, cy, cz), "#cfd4d7", "chrome", "X", 40)
        k.lathe([(0.6, 0.79), (1.2, 0.80)], (cx, cy, cz), "#5d6469", "steel", "X", 40, inside=True)
        k.lathe([(0.55, 0.80), (0.56, 0.0)], (cx, cy, cz), "#101214", "plain", "X", 32)
        k.lathe([(0.62, 0.27), (0.85, 0.20), (1.05, 0.05), (1.07, 0.0)], (cx, cy, cz), "#2a2d30", "paint", "X", 20)
        for i in range(24):
            t = i * math.tau / 24
            u, w = np.array([0, math.cos(t), math.sin(t)]), np.array([0, -math.sin(t), math.cos(t)])
            c = np.array([cx, cy, cz])
            p = [c + u * 0.24 + w * 0.02 + (0.78, 0, 0), c + u * 0.24 - w * 0.03 + (0.64, 0, 0), c + u * 0.78 - w * 0.13 + (0.62, 0, 0), c + u * 0.78 + w * 0.05 + (0.80, 0, 0)]
            k.add(p, [(0, 1, 2, 3)], "#7c848a", "steel")
            k.add(p, [(3, 2, 1, 0)], "#7c848a", "steel")
        k.lathe([(-2.2, 0.70), (-2.0, 0.62)], (cx, cy, cz), "#3a3f43", "steel", "X", 32, inside=True)
        k.lathe([(-3.2, 0.30), (-2.6, 0.45), (-2.0, 0.52)], (cx, cy, cz), "#6b6259", "steel", "X", 28)
        k.lathe([(-3.9, 0.0), (-3.2, 0.24)], (cx, cy, cz), "#4c4640", "steel", "X", 24)
        k.wing([(cx + 0.6, cy, cz + 0.95, 5.0, 0.07), (cx - 0.3, cy, cz + 1.45, 5.2, 0.07)], WHITE, upright=True)
    both(k, engine)
    for s in (False, True):
        k.decal(flank, "OCTAVE AIR", 8.2, z + 1.08, 0.62, teal, flip=s, off=0.012)
        k.decal(flank, "ML-A27", -10.2, z + 0.95, 0.30, WHITE, flip=s, off=0.012)
    for x, zz in ((2, z + 2.03), (-6, z + 2.03), (9.5, z + 2.03)):
        k.box((x, 0, zz), (0.55, 0.03, 0.30), "#d6dadc", "paint", 0.01)
    k.dome((0.0, 0, z + 1.99), (0.12, 0.12, 0.10), "#ff3b2a", "lamp", 12, 5)
    return k.done("plane_airliner", reach=1.6)


def propeller(k, at, r, blades=3, color="#1d1f22", tip="#e7a72e", spinner="#c3282d", turn=20.0):
    x, y, z = at
    k.lathe([(0.0, r * 0.13), (r * 0.12, r * 0.12), (r * 0.24, r * 0.06), (r * 0.28, 0.0)], at, spinner, "paint", "X", 20)
    for i in range(blades):
        t = math.radians(turn) + i * math.tau / blades
        u, w = np.array([0, math.cos(t), math.sin(t)]), np.array([0, -math.sin(t), math.cos(t)])
        for a, b, col in ((0.10, 0.86, color), (0.86, 1.0, tip)):
            rows = []
            for q in np.linspace(a, b, 7 if b < 1 else 3):
                c = 0.052 + 0.075 * math.sin(math.pi * min(1, q * 0.95)) ** 0.8
                g = math.radians(52 - 34 * q)
                m = np.array(at) + u * q * r + (r * 0.07, 0, 0)
                rows.append([m + (w * math.cos(g) * sx + np.array([math.sin(g), 0, 0]) * sx * -1) * c * r + np.array([1, 0, 0]) * sz * 0.012 * r for sx, sz in ((-0.5, 0), (0, 1), (0.5, 0), (0, -1))])
            k.rows(rows, col)


def cabin_shell(k, field, lo, hi, room, panes, screens, color, step=0.03, bands=(), roof=()):
    """A hollow body with real windows: `panes` drawn from the side, `screens` [(surface name, loop)]."""
    shell = lambda P: np.maximum(field(P), -smax(field(P) + 0.04, room(P), 0.04))
    s = k.solid(shell, lo, hi, step, 0.45, lambda P: np.where(np.abs(field(P)) > 0.005, 1.0, 0.05))
    s.field = field
    side, front = k.thrown(field, "side", lo[1], -0.05), k.thrown(field, "front", hi[0], (lo[0] + hi[0]) / 2)
    panes = [resample(k.round_loop(p, 0.07, 4), 0.12) for p in panes]
    screens = [resample(k.round_loop(p, 0.07, 4), 0.12) for p in screens]
    cut = [prism(p, "y", lo[1] - 0.2, -0.12) for p in panes] + [prism(p, "y", hi[1] + 0.2, 0.12) for p in panes] + [k.slab(front, p, 0.10, 0.14, 0.10) for p in screens]
    s = s.cut(*cut)
    for shape, col in bands:
        piece, s = s.split(prism(shape, "y", lo[1] - 0.3, hi[1] + 0.3))
        k.put(piece, col, "paint", ("#1d1f22", "rubber"), 0.003)
    k.put(s, color, "paint", ("#1d1f22", "rubber"), 0.003)
    for p in panes:
        both(k, lambda: k.glaze(side, p, 0.035, 0.010, "#1e2b33", INK))
    for p in screens:
        k.glaze(front, p, 0.035, 0.010, "#1e2b33", INK)
    return side, front


def light_plane():
    k = Craft()
    red = "#b3282a"
    def field(P):
        d = chain(P, [(-4.0, 0, 1.55, 0.13), (-2.4, 0, 1.42, 0.30), (-0.9, 0, 1.34, 0.50), (0.6, 0, 1.30, 0.56), (1.9, 0, 1.24, 0.46), (2.9, 0, 1.22, 0.36)], 5)
        d = smin(d, smax(slab_box(P, (0.05 - 1.2, -0.54, 1.2), (1.55, 0.54, 2.12), 0.16), (P[:, 0] * 0.62 + P[:, 2] * 0.78) - 2.34, 0.10), 0.22)
        return smax(d, P[:, 0] - 3.02, 0.06)
    room = lambda P: slab_box(P, (-1.0, -0.6, 1.02), (1.45, 0.6, 2.2), 0.05)
    side, front = cabin_shell(k, field, (-4.3, -0.8, 0.6), (3.2, 0.8, 2.3), room, [[(0.22, 1.52), (1.10, 1.50), (0.62, 2.0), (0.22, 2.02)], [(-0.75, 1.55), (0.10, 1.52), (0.10, 2.02), (-0.55, 1.98)]], [[(-0.46, 1.62), (0.46, 1.62), (0.40, 1.98), (-0.40, 1.98)]], WHITE, 0.028,
                              [([(-5, 1.16), (4, 1.12), (4, 1.20), (-5, 1.25)], red), ([(-5, 1.04), (4, 0.99), (4, 1.04), (-5, 1.10)], red)])
    def wing():
        k.wing([(1.05, -0.35, 2.10, 1.60, 0.14), (1.05, -3.0, 2.16, 1.60, 0.14), (0.85, -5.0, 2.22, 1.20, 0.13)], WHITE)
        k.wing([(0.85, -5.0, 2.22, 1.20, 0.13), (0.70, -5.45, 2.25, 0.85, 0.10)], red)
        k.tube([(0.55, -0.50, 0.95), (0.40, -2.75, 2.10)], [0.045, 0.045], WHITE, "paint", 8)
        k.wing([(-3.2, -0.08, 1.52, 1.05, 0.10), (-3.45, -1.75, 1.54, 0.70, 0.09)], WHITE)
        k.box((0.0, -5.47, 2.24), (0.10, 0.05, 0.06), "#ff3b2a", "lamp", 0.02)
        # the leg of spring steel, the wheel in its fairing
        k.tube([(0.10, -0.42, 0.88), (0.05, -0.95, 0.55), (0.05, -1.18, 0.24)], [0.05, 0.04, 0.035], WHITE, "paint", 8)
        k.put(k.solid(lambda P: ell(P, (0.0, -1.22, 0.26), (0.42, 0.12, 0.19)), (-0.5, -1.4, 0.0), (0.5, -1.0, 0.5), 0.03, 0.5), WHITE)
        k.lathe([(-0.07, 0.10), (-0.075, 0.17), (0, 0.20), (0.075, 0.17), (0.07, 0.10)], (0.0, -1.22, 0.20), INK, "rubber", "Y", 20)
    both(k, wing)
    k.wing([(-2.7, 0, 1.6, 1.35, 0.10), (-3.0, 0, 1.95, 1.25, 0.10), (-3.65, 0, 2.95, 0.80, 0.09)], WHITE, upright=True)
    k.wing([(-3.65, 0, 2.95, 0.80, 0.09), (-3.75, 0, 3.12, 0.62, 0.07)], red, upright=True)
    k.tube([(2.45, 0, 0.95), (2.55, 0, 0.50), (2.50, 0, 0.18)], 0.04, "#c9ced2", "steel", 8)
    k.put(k.solid(lambda P: ell(P, (2.48, 0, 0.25), (0.36, 0.11, 0.17)), (2.0, -0.2, 0.0), (3.0, 0.2, 0.5), 0.03, 0.5), WHITE)
    k.lathe([(-0.06, 0.10), (-0.065, 0.16), (0, 0.18), (0.065, 0.16), (0.06, 0.10)], (2.48, 0, 0.18), INK, "rubber", "Y", 20)
    propeller(k, (3.02, 0, 1.24), 0.98, 2, spinner=red, turn=64)
    both(k, lambda: (k.box((2.98, -0.21, 1.30), (0.08, 0.16, 0.11), INK, "plain", 0.02), k.tube([(2.2, -0.22, 0.86), (2.1, -0.25, 0.70)], 0.03, "#6b6259", "steel", 8)))
    for x in (0.55, -0.40):
        for y in (-0.25, 0.25):
            seat(k, x, y, 1.12, 0.40, "#5a4636")
    k.box((1.18, 0, 1.45), (0.18, 0.85, 0.28), "#212327", "rubber", 0.05)
    for s in (False, True):
        k.decal(side, "ML-SOL", -1.95, 1.40, 0.20, red, flip=s, off=0.008)
    return k.done("plane_light", reach=0.6)


def seaplane():
    k = Craft()
    red, dark = "#c8321f", "#1f2b3a"
    z = 2.75
    def field(P):
        d = chain(P, [(-7.4, 0, z + 0.75, 0.12), (-5.0, 0, z + 0.40, 0.42), (-2.6, 0, z + 0.05, 0.80), (0, 0, z, 0.86), (3.4, 0, z, 0.86), (5.2, 0, z - 0.02, 0.80), (6.4, 0, z - 0.14, 0.58), (7.6, 0, z - 0.32, 0.26)], 5)
        return smin(d, slab_box(P, (-2.4, -0.80, z - 0.80), (5.2, 0.80, z + 0.82), 0.22), 0.25)
    room = lambda P: slab_box(P, (-3.0, -0.9, z - 0.62), (5.75, 0.9, z + 0.9), 0.05)
    side, front = cabin_shell(k, field, (-7.7, -1.1, z - 1.1), (8.0, 1.1, z + 1.2), room, [*[rect(x - 0.20, x + 0.20, z + 0.02, z + 0.42) for x in np.arange(-2.2, 3.8, 0.92)], [(4.25, z + 0.06), (5.30, z + 0.02), (5.05, z + 0.50), (4.25, z + 0.56)]], [[(-0.52, z + 0.14), (-0.04, z + 0.14), (-0.04, z + 0.52), (-0.42, z + 0.50)], [(0.04, z + 0.14), (0.52, z + 0.14), (0.42, z + 0.50), (0.04, z + 0.52)]], red, 0.04,
                              [([(-9, z - 2), (9, z - 2), (9, z - 0.42), (3.0, z - 0.36), (-3.5, z + 0.0), (-9, z + 0.62)], WHITE)])
    def wing():
        k.wing([(1.75, 0.0, z + 1.05, 1.98, 0.15), (1.75, -9.6, z + 1.30, 1.98, 0.15), (1.60, -9.9, z + 1.32, 1.70, 0.11)], dark, tip=red)
        k.tube([(0.9, -0.80, z - 0.55), (0.9, -4.6, z + 1.05)], [0.09, 0.07], red, "paint", 10)
        cy, cz = -2.75, z + 1.02  # the turboprop under the leading edge
        k.rows([np.column_stack([np.full(18, x), cy + np.cos(np.linspace(0, math.tau, 18, endpoint=False)) * w, cz + np.sin(np.linspace(0, math.tau, 18, endpoint=False)) * h]) for x, w, h in ((-0.4, 0.06, 0.06), (0.4, 0.32, 0.36), (1.4, 0.42, 0.48), (2.6, 0.40, 0.44), (3.2, 0.27, 0.30))], red)
        k.lid(np.column_stack([np.full(18, 3.2), cy + np.cos(np.linspace(0, math.tau, 18, endpoint=False)) * 0.27, cz + np.sin(np.linspace(0, math.tau, 18, endpoint=False)) * 0.30]), "#22262a", "paint", (1, 0, 0))
        k.box((3.05, cy, cz - 0.30), (0.35, 0.32, 0.14), INK, "plain", 0.05)
        k.tube([(2.5, cy - 0.38, cz - 0.05), (2.35, cy - 0.56, cz - 0.05), (2.1, cy - 0.62, cz - 0.08)], 0.10, "#6b6259", "steel", 10)
        propeller(k, (3.2, cy, cz), 1.28, 3, spinner=red, turn=12)
        k.wing([(-5.7, -0.1, z + 1.55, 1.75, 0.10), (-5.85, -3.1, z + 1.55, 1.35, 0.09)], dark)
        # the float: a hull with a step, a flat deck, a rudder
        y0 = -1.75
        prof = [(-4.4, 0.10, 0.62, 0.78), (-3.4, 0.26, 0.46, 0.84), (-1.4, 0.36, 0.28, 0.90), (-0.6, 0.38, 0.22, 0.92), (-0.58, 0.40, 0.04, 0.92), (1.4, 0.42, 0.0, 0.96), (3.4, 0.38, 0.10, 1.02), (4.7, 0.24, 0.40, 1.06), (5.3, 0.05, 0.85, 1.05)]
        q = np.array(prof)
        for lo, hi, col in ((0.0, 0.62, WHITE), (0.62, 1.0, red)):
            rows = [[(x, y0 - w * (0 if s < 0.02 else min(1, s * 2.4) ** 0.8), a + (b - a) * s) for s in np.linspace(lo, hi, 5)] + [(x, y0 + w * (0 if s < 0.02 else min(1, s * 2.4) ** 0.8), a + (b - a) * s) for s in np.linspace(hi, lo, 5)] for x, w, a, b in q]
            k.rows(rows, col)
        k.box((-0.2, y0, 0.98), (3.4, 0.42, 0.02), "#3c4146", "rubber", 0.0)
        k.box((-4.55, y0, 0.45), (0.30, 0.03, 0.62), dark, "paint", 0.005)
        for a, b in (((2.6, -0.6, z - 0.7), (2.9, y0, 0.98)), ((2.6, -0.6, z - 0.7), (0.6, y0, 0.95)), ((-0.9, -0.6, z - 0.7), (0.4, y0, 0.95)), ((-0.9, -0.6, z - 0.7), (-1.6, y0, 0.90))):
            k.tube([a, b], 0.055, "#c9ced2", "paint", 8)
        for x in np.arange(3.0, 4.6, 0.7):
            k.box((x, y0, 1.08), (0.10, 0.05, 0.10), "#3b3f43", "cast", 0.01)
    both(k, wing)
    for x in (2.75, 0.5, -1.4):
        k.bar((x, -1.75, 0.8), (x, 1.75, 0.8), 0.05, "#c9ced2", "paint", 8)
    k.wing([(-4.6, 0, z + 0.6, 2.9, 0.10), (-5.6, 0, z + 1.6, 2.25, 0.10), (-6.6, 0, z + 3.5, 1.45, 0.09)], red, upright=True)
    for s in (1, -1):
        k.box((-7.15, s * 0.11, z + 2.6), (1.1, 0.04, 0.9), dark, "paint", 0.02, ("Y", -18))
    for x in (4.8, 3.0, 2.0, 1.1, 0.2, -0.7, -1.6):
        for y in (-0.42, 0.42):
            seat(k, x, y, z - 0.30, 0.42, "#39424a")
    k.box((5.55, 0, z - 0.05), (0.25, 1.1, 0.35), "#212327", "rubber", 0.06)
    for s in (False, True):
        k.decal(side, "ISLAND ARIA", 0.6, z - 0.22 + 0.86, 0.24, WHITE, flip=s, off=0.01)
        k.decal(side, "ML-DO", -3.9, z + 0.40, 0.26, WHITE, flip=s, off=0.01)
    return k.done("plane_sea", reach=0.9)


def helicopter():
    k = Craft()
    navy, gold = "#17335f", "#e0b03a"
    def field(P):
        d = ell(P, (1.35, 0, 1.55), (2.05, 0.80, 0.88))
        d = smin(d, chain(P, [(0.4, 0, 1.75, 0.72), (-1.0, 0, 1.92, 0.55), (-2.2, 0, 2.02, 0.26), (-6.6, 0, 2.22, 0.10)], 5), 0.25)
        d = smin(d, slab_box(P, (-1.5, -0.42, 2.0), (1.0, 0.42, 2.72), 0.20), 0.25)
        return smax(d, 0.72 - P[:, 2], 0.18)
    room = lambda P: slab_box(P, (-0.35, -0.9, 0.98), (3.1, 0.9, 2.25), 0.05)
    side, front = cabin_shell(k, field, (-6.8, -1.0, 0.5), (3.6, 1.0, 3.0), room, [[(1.30, 1.42), (2.35, 1.38), (1.95, 2.02), (1.30, 2.14)], [(0.20, 1.46), (1.18, 1.42), (1.18, 2.14), (0.30, 2.12)]],
                              [[(-0.54, 1.40), (-0.04, 1.34), (-0.04, 2.08), (-0.40, 2.04)], [(0.04, 1.34), (0.54, 1.40), (0.40, 2.04), (0.04, 2.08)]], navy, 0.03, [([(-7, 0.3), (4, 0.3), (4, 1.05), (1.0, 1.02), (-1.0, 1.55), (-7, 2.0)], WHITE), ([(4, 1.05), (4, 1.12), (1.0, 1.09), (-1.0, 1.62), (-7, 2.08), (-7, 2.0), (-1.0, 1.55), (1.0, 1.02)], gold)])
    # mast, hub, blades drooping under their own weight
    k.lathe([(2.68, 0.24), (2.80, 0.13), (3.25, 0.10), (3.30, 0.18), (3.40, 0.18), (3.44, 0.0)], (0.15, 0, 0), "#3a3f43", "steel", "Z", 20)
    k.wing([(-6.0, 0, 1.55, 0.62, 0.12), (-6.25, 0, 2.25, 0.75, 0.12), (-6.75, 0, 3.25, 0.45, 0.10)], navy, upright=True)
    k.wing([(-4.6, -0.95, 2.14, 0.50, 0.12), (-4.6, 0.95, 2.14, 0.50, 0.12)], WHITE)
    for s in (0, 1):
        t = 0.6 + s * math.pi
        rows = [[np.array([-6.35, 0.26, 2.28]) + np.array([math.cos(t), 0, math.sin(t)]) * q * 0.82 + np.array([-math.sin(t), 0, math.cos(t)]) * a * 0.13 + np.array([0, b, 0]) for a, b in ((0.5, 0), (0, 0.012), (-0.5, 0), (0, -0.012))] for q in np.linspace(0.08, 1, 5)]
        k.rows(rows, "#e4e6e6")
    k.bar((-6.35, 0.0, 2.28), (-6.35, 0.30, 2.28), 0.05, "#3a3f43", "steel", 10)
    def legs():
        y = -1.05
        k.tube([(-1.35, y, 0.09), (2.35, y, 0.06), (2.75, y, 0.12), (2.98, y, 0.30)], 0.05, "#2b2f33", "steel", 10)
        for x in (-0.55, 1.75):
            k.tube([(x, 0, 0.92), (x, -0.55, 0.82), (x, -0.92, 0.45), (x, y, 0.10)], 0.045, "#c9ced2", "steel", 8)
        k.box((0.6, y + 0.02, 0.34), (2.4, 0.18, 0.03), "#3a3f43", "rubber", 0.004)
        k.tube([(-0.4, y + 0.02, 0.33), (-0.4, y, 0.12)], 0.015, "#3a3f43", "steel", 6)
        k.lathe([(-0.32, 0.16), (0.0, 0.16), (0.0, 0.12), (-0.3, 0.12)], (-1.35, -0.18, 2.46), "#6b6259", "steel", "X", 16)
        k.box((0.95, -0.40, 2.52), (0.06, 0.18, 0.20), INK, "plain", 0.03)
        k.pane(side, resample(rect(1.215, 1.265, 1.0, 2.14), 0.15), 0.004, INK, "rubber", 0.2)
    both(k, legs)
    for x in (1.55, 0.45):
        for y in (-0.33, 0.33):
            seat(k, x, y, 1.12, 0.46, "#6b5a48")
    k.box((2.35, 0, 1.28), (0.30, 0.7, 0.42), "#1d2023", "rubber", 0.08)
    k.dome((2.9, 0, 0.98), (0.13, 0.13, 0.12), "#fff2d0", "lamp", 14, 5, (0.8, 0, -0.6))
    k.dome((-0.7, 0, 2.72), (0.08, 0.08, 0.10), "#ff3b2a", "lamp", 12, 5)
    for s in (False, True):
        k.decal(side, "SKYTONE", -3.35, 2.12 + 0.02, 0.20, gold, flip=s, off=0.008)
    return k.done("heli_city", reach=0.7)


def rotor():
    """The four blades of `heli_city`, apart from it so that the app can turn them: its hub stands at (0.15, 0, 3.36) of the helicopter."""
    k = Craft()
    k.lathe([(-0.12, 0.12), (0.03, 0.14), (0.07, 0.0)], (0, 0, 0), "#3a3f43", "steel", "Z", 16)
    k.force = 0  # thin as they are, the blades are drawn at every distance
    for i in range(4):
        t = 0.0 + i * math.tau / 4
        u, w = np.array([math.cos(t), math.sin(t), 0]), np.array([-math.sin(t), math.cos(t), 0])
        k.tube([np.array([0, 0, -0.02]) + u * 0.1, np.array([0, 0, 0.0]) + u * 0.75], 0.05, "#3a3f43", "steel", 8)
        rows = []
        for q in np.linspace(0.12, 1, 12):
            m = np.array([0, 0, -0.34 * q**2.2]) + u * q * 5.35
            rows.append([m + w * a * 0.31 + (0, 0, b) for a, b in ((0.5, 0.0), (0.2, 0.022), (-0.5, 0.0), (0.2, -0.012))])
        k.rows(rows[:-1], "#24282c")
        k.rows(rows[-2:], "#e8c13a")
        k.bar(np.array([0, 0, -0.41]) + w * 0.12, np.array([0, 0, -0.04]) + u * 0.4 + w * 0.12, 0.018, "#8b9196", "steel", 6)
    k.force = None
    return k.done("heli_rotor", reach=0.4)


def balloon():
    k = Craft()
    n = 24
    pal = ["#c8342b", "#e9862f", "#f2c23c", "#f4ead0", "#2f8f8a", "#24558f"]
    # the envelope: radius and height, from the mouth to the crown
    prof = [(1.15, 5.6), (1.9, 6.6), (3.2, 8.3), (4.7, 10.5), (6.0, 13.0), (6.9, 15.7), (7.15, 18.2), (6.75, 20.6), (5.7, 22.6), (4.1, 24.0), (2.2, 24.75), (0.0, 25.0)]
    from real_kit import smooth_path
    pr = smooth_path(prof, 4)
    m = 6
    for g in range(n):
        a = (g + np.linspace(0, 1, m)) * math.tau / n
        puff = 1 + 0.028 * np.sin(np.linspace(0, math.pi, m))  # each gore swells between its tapes
        grid = np.array([np.column_stack([np.cos(a) * r * puff, np.sin(a) * r * puff, np.full(m, z)]) for r, z in pr])
        cells = {}
        for j in range(len(pr) - 1):
            wave = (j + abs((g % 6) - 3) * 2) // 5
            col = pal[wave % len(pal)]
            cells.setdefault(col, []).extend((j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for i in range(m - 1))
        v = grid.reshape(-1, 3)
        for col, f in cells.items():
            k.add(v, f, col, "cloth", rank=0)
        k.tube(grid[:, 0] * (1.002, 1.002, 1), 0.018, "#efe8d6", "cloth", 4)
    inner = np.array([(r * 0.985, z) for r, z in pr[:26]])
    k.lathe(inner[:, ::-1], (0, 0, 0), "#7a4a30", "cloth", "Z", 48, inside=True)
    for i in range(24):  # the skirt
        a0, a1 = i * math.tau / 24, (i + 1) * math.tau / 24
        p = [(math.cos(a0) * 1.05, math.sin(a0) * 1.05, 4.55), (math.cos(a1) * 1.05, math.sin(a1) * 1.05, 4.55), (math.cos(a1) * 1.17, math.sin(a1) * 1.17, 5.62), (math.cos(a0) * 1.17, math.sin(a0) * 1.17, 5.62)]
        col = pal[0] if i % 2 else pal[3]
        k.add(p, [(0, 1, 2, 3)], col, "cloth")
        k.add(p, [(3, 2, 1, 0)], col, "cloth")
    # basket of wicker: rods woven round posts, a rail of leather
    hx, hy = 0.85, 0.62
    loop = k.round_loop([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], 0.16, 4)
    k.rows([np.column_stack([loop * 0.95, np.full(len(loop), z)]) for z in (0.05, 1.12)], "#7b5433", "wood")
    k.rows([np.column_stack([loop * 0.90, np.full(len(loop), z)]) for z in (0.08, 1.12)], "#6b482c", "wood", inward=True)
    k.lid(np.column_stack([loop * 0.95, np.full(len(loop), 0.08)]), "#5d4028", "wood")
    ring = resample(loop, 0.09)
    for i, z in enumerate(np.arange(0.06, 1.10, 0.05)):
        s = 0.985 + 0.022 * np.where((np.arange(len(ring)) + i) % 2, 1, -1)
        p = np.column_stack([ring * s[:, None], np.full(len(ring), z)])
        k.tube(np.vstack([p, p[:1]]), 0.024, ("#a87643", "#9a6a3a", "#b48350")[i % 3], "wood", 5, caps=False)
    top = np.column_stack([loop * 0.97, np.full(len(loop), 1.14)])
    k.tube(np.vstack([top, top[:1]]), 0.065, "#5a3420", "cloth", 8, caps=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.tube([(sx * hx * 0.9, sy * hy * 0.9, 1.1), (sx * 0.52, sy * 0.40, 2.55)], 0.035, "#5a3420", "cloth", 8)
            for t in (-0.2, 0.2):
                a = math.atan2(sy, sx) + t
                k.line((sx * 0.52, sy * 0.40, 2.55), (math.cos(a) * 1.05, math.sin(a) * 1.05, 4.56), 0.0, 0.010, "#8b9196", "steel", 3)
    for y in (-0.22, 0.22):
        k.lathe([(2.45, 0.16), (2.55, 0.18), (3.0, 0.20), (3.0, 0.17), (2.6, 0.15)], (0, y, 0), "#c9ced2", "chrome", "Z", 18)
        k.lathe([(2.9, 0.09), (3.5, 0.13), (4.3, 0.07), (4.9, 0.0)], (0, y, 0), "#ffb347", "lamp", "Z", 14)
    k.box((0, 0, 2.52), (1.1, 0.85, 0.04), "#8b9196", "steel", 0.01)
    for x in (-0.55, 0.55):
        k.lathe([(0.1, 0.17), (0.95, 0.17), (1.02, 0.08), (1.1, 0.06), (1.1, 0)], (x, 0.32, 0), "#b9bec2", "steel", "Z", 16)
    return k.done("balloon_hot", reach=1.0)


def airship():
    k = Craft()
    z, L, R = 9.6, 58.0, 7.2
    x = np.linspace(-1, 1, 70)
    r = R * np.sqrt(np.maximum(1 - np.abs(x) ** 2.3, 0)) * (1 - 0.14 * (1 - x)) * 1.05
    navy, gold = "#22406e", "#e0b03a"
    st = [(q * L / 2, max(w, 0.02), max(w, 0.02), z) for q, w in zip(x, r)]
    side = fuselage(k, st, lambda m: navy if m[0] > L * 0.44 or m[0] < -L * 0.43 else gold if L * 0.42 < m[0] or m[0] < -L * 0.41 else "#e4e6e3", 60)
    for i in range(16):  # the seams of its cloth
        t = i * math.tau / 16
        k.tube([(a, math.cos(t) * w * 1.001, z + math.sin(t) * w * 1.001) for a, w, _, _ in st[2:-2:3]], 0.03, "#cfd2cf", "cloth", 4)
    for t in (45, 135, 225, 315):  # fins in a cross
        u = np.array([0, math.cos(math.radians(t)), math.sin(math.radians(t))])
        rows = []
        for d, lead, chord in ((3.0, -14.5, 11.5), (6.4, -17.5, 9.0), (8.4, -19.5, 6.6)):
            a = k.airfoil(chord, 0.07, camber=0)
            w = np.cross(u, (1, 0, 0))
            rows.append([np.array([lead - p[0], 0, z]) + u * d + w * p[1] for p in a])
        k.rows(rows, navy)
        k.lid(rows[-1], navy, "paint", u)
    # gondola with its long panes, two engines on outriggers, the wheel
    k.house(k.plan(-3.6, 5.6, 2.3, 1.4, 0.35), 1.15, 3.35, "#e4e6e3", [*[("s", a - 0.5, a + 0.5, 0.95, 1.75) for a in (-3.0, -1.8, -0.6, 0.6, 1.8)], *[("f", y - 0.42, y + 0.42, 0.85, 1.75) for y in (-0.48, 0.48)]], -0.08, None, thick=0.06)
    k.lid(np.column_stack([k.plan(-3.6, 5.6, 2.3, 1.4, 0.35), np.full(len(k.plan(-3.6, 5.6, 2.3, 1.4, 0.35)), 1.15)]), navy, "paint", (0, 0, -1))
    def engine():
        k.tube([(-1.4, -1.1, 2.3), (-1.4, -2.9, 2.7)], 0.12, "#c9ced2", "paint", 10)
        k.lathe([(-1.3, 0.12), (-0.9, 0.40), (0.2, 0.48), (0.75, 0.40), (0.95, 0.22)], (-1.4, -3.2, 2.75), navy, "paint", "X", 22)
        propeller(k, (-0.45, -3.2, 2.75), 1.05, 3, spinner=gold)
    both(k, engine)
    k.tube([(1.2, 0, 1.15), (1.2, 0, 0.40)], 0.07, "#c9ced2", "steel", 8)
    k.lathe([(-0.12, 0.16), (-0.13, 0.33), (0, 0.38), (0.13, 0.33), (0.12, 0.16)], (1.2, 0, 0.38), INK, "rubber", "Y", 20)
    for s in (False, True):
        k.decal(side, "MELODISCAPE", 2.0, z + 0.8, 4.2, navy, flip=s, off=0.05)
    return k.done("airship", reach=2.0)


MODELS = {"plane_airliner": airliner, "plane_light": light_plane, "plane_sea": seaplane, "heli_city": helicopter, "heli_rotor": rotor, "balloon_hot": balloon, "airship": airship}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
