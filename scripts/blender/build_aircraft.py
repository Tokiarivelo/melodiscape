"""What flies, at real size (bpy 5), after free photographs of each kind; own designs, own airlines.

    ~/.venvs/bpy/bin/python scripts/blender/build_aircraft.py --out <scratch> [--only plane_airliner,plane_light,plane_sea,heli_city,balloon_hot,airship]

- `plane_airliner` twin jet, 38 x 35 m, fan blades, winglets, wheels up; `plane_light` high-wing single, 8.3 x 11 m, two seats behind real panes
- `plane_sea` twin turboprop on floats, 15.8 x 19.8 m; `heli_city` 11.6 m, rotor 10.7 m
- `plane_propliner` propliner of the 1930s, 19.7 x 29 m, bare polished metal, two radial engines, standing on its tail wheel, 21 seats and a cockpit behind real panes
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
from cabin_kit import Cabin  # noqa: E402
from craft_kit import Craft, rect  # noqa: E402
from sculpt_kit import chain, ell, prism, resample, slab_box, smax, smin  # noqa: E402

WHITE, INK = "#f2f2ee", "#15171a"


class Profile:
    """A body of ellipses through (x, half width, half height, centre z), smooth between its stations: a nose without the lumps of a chain of cones."""

    def __init__(self, stations, power=2.0):
        from scipy.interpolate import PchipInterpolator
        st = np.array(sorted(stations), float)
        self.lo, self.hi, self.power = st[0, 0], st[-1, 0], power
        self.f = [PchipInterpolator(st[:, 0], st[:, i]) for i in (1, 2, 3)]
        self.d = [f.derivative() for f in self.f[:2]]

    def at(self, x):
        x = np.clip(x, self.lo, self.hi)
        return [f(x) for f in self.f]

    def field(self, P):
        w, h, z = self.at(P[:, 0])
        u, v = np.abs(P[:, 1] / w), np.abs((P[:, 2] - z) / h)
        q = (u**self.power + v**self.power) ** (1 / self.power)
        x = np.clip(P[:, 0], self.lo, self.hi)
        lean = np.sqrt(1 + np.maximum(np.abs(self.d[0](x)), np.abs(self.d[1](x))) ** 2)
        side = (q - 1) * np.where(q > 1e-6, np.hypot(u, v) / np.maximum(np.hypot(u / w, v / h), 1e-9), np.minimum(w, h)) / lean
        return np.maximum(side, np.maximum(self.lo - P[:, 0], P[:, 0] - self.hi))

    def stations(self, n=80, ends=0.12):
        """Rows for `fuselage`, closer to each other at the two ends."""
        t = np.linspace(0, 1, n)
        t = (1 - ends) * t + ends * (1 - np.cos(np.pi * t)) / 2 if ends < 0.5 else (1 - np.cos(np.pi * t)) / 2
        x = self.lo + (self.hi - self.lo) * t
        return np.column_stack([x, *self.at(x)])

    def point(self, x, angle, off=0.0):
        """On the surface at x, `angle` in degrees round it: 0 = +Y, 90 = up."""
        w, h, z = self.at(x)
        a = np.radians(angle)
        e = lambda q: np.sign(q) * np.abs(q) ** (2 / self.power)
        return np.column_stack(np.broadcast_arrays(x, e(np.cos(a)) * (w + off), z + e(np.sin(a)) * (h + off)))


def fuselage(k, stations, bands, seg=48, power=2.0, slant=None, matter="paint"):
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
        k.add(v[used], back.reshape(-1, 4), color, matter, n.reshape(-1, 3)[used], rank=0)

    def flank(p):
        """(x, z) on the starboard side."""
        p = np.atleast_2d(np.asarray(p, float))
        w, h, c = (np.interp(p[:, 0], st[:, 0], st[:, i]) for i in (1, 2, 3))
        s = np.clip(np.abs((p[:, 1] - c) / np.maximum(h, 1e-6)), 0, 0.999)
        return np.column_stack([p[:, 0], -w * (1 - s**power) ** (1 / power), p[:, 1]])
    return flank


def cap(k, loop, color, way, matter="paint"):
    k.lid(loop, color, matter, way)


def turbofan(k, cx, cy, cz, s=1.0, color=WHITE):
    """A jet engine in its cowl, its lip at cx + 1.46 s: fan of 24 blades, core and its cone behind."""
    k.lathe([(-2.2 * s, 0.70 * s), (-1.3 * s, 0.92 * s), (0.0 * s, 1.07 * s), (0.9 * s, 1.05 * s), (1.30 * s, 0.99 * s), (1.42 * s, 0.92 * s)], (cx, cy, cz), color, "paint", "X", 40)
    k.lathe([(1.30 * s, 0.995 * s), (1.44 * s, 0.94 * s), (1.46 * s, 0.90 * s), (1.40 * s, 0.84 * s), (1.2 * s, 0.80 * s)], (cx, cy, cz), "#cfd4d7", "chrome", "X", 40)
    k.lathe([(0.6 * s, 0.79 * s), (1.2 * s, 0.80 * s)], (cx, cy, cz), "#5d6469", "steel", "X", 40, inside=True)
    k.lathe([(0.55 * s, 0.80 * s), (0.56 * s, 0.0 * s)], (cx, cy, cz), "#101214", "plain", "X", 32)
    k.lathe([(0.62 * s, 0.27 * s), (0.85 * s, 0.20 * s), (1.05 * s, 0.05 * s), (1.07 * s, 0.0 * s)], (cx, cy, cz), "#2a2d30", "paint", "X", 20)
    for i in range(24):
        t = i * math.tau / 24
        u, w = np.array([0, math.cos(t), math.sin(t)]), np.array([0, -math.sin(t), math.cos(t)])
        c = np.array([cx, cy, cz])
        p = [c + s * (q - c) for q in (c + u * 0.24 + w * 0.02 + (0.78, 0, 0), c + u * 0.24 - w * 0.03 + (0.64, 0, 0), c + u * 0.78 - w * 0.13 + (0.62, 0, 0), c + u * 0.78 + w * 0.05 + (0.80, 0, 0))]
        k.add(p, [(0, 1, 2, 3)], "#7c848a", "steel")
        k.add(p, [(3, 2, 1, 0)], "#7c848a", "steel")
    k.lathe([(-2.2 * s, 0.70 * s), (-2.0 * s, 0.62 * s)], (cx, cy, cz), "#3a3f43", "steel", "X", 32, inside=True)
    k.lathe([(-3.2 * s, 0.30 * s), (-2.6 * s, 0.45 * s), (-2.0 * s, 0.52 * s)], (cx, cy, cz), "#6b6259", "steel", "X", 28)
    k.lathe([(-3.9 * s, 0.0 * s), (-3.2 * s, 0.24 * s)], (cx, cy, cz), "#4c4640", "steel", "X", 24)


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
    def engine():
        turbofan(k, 4.3, -5.05, z - 1.72)
        k.wing([(4.9, -5.05, z - 0.77, 5.0, 0.07), (4.0, -5.05, z - 0.27, 5.2, 0.07)], WHITE, upright=True)
    both(k, engine)
    for s in (False, True):
        k.decal(flank, "OCTAVE AIR", 8.2, z + 1.08, 0.62, teal, flip=s, off=0.012)
        k.decal(flank, "ML-A27", -10.2, z + 0.95, 0.30, WHITE, flip=s, off=0.012)
    for x, zz in ((2, z + 2.03), (-6, z + 2.03), (9.5, z + 2.03)):
        k.box((x, 0, zz), (0.55, 0.03, 0.30), "#d6dadc", "paint", 0.01)
    k.dome((0.0, 0, z + 1.99), (0.12, 0.12, 0.10), "#ff3b2a", "lamp", 12, 5)
    return k.done("plane_airliner", reach=1.6)


def propeller(k, at, r, blades=3, color="#1d1f22", tip="#e7a72e", spinner="#c3282d", turn=20.0):
    """`at`: the foot of the spinner, 2 cm at least before the engine: the app turns all that lies in this disc (`engine/propellers.ts`)."""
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


GUESTS = {"W": "guest_window", "R": "guest_reader", "E": "guest_elder", "D": "guest_dreamer", "C": "guest_child"}


def row(k, x, y, z, i, plan) -> None:
    """Who sits in seat `i`: a letter of `GUESTS` in `plan`, "." an empty seat. Those by a window look out."""
    who = plan[i % len(plan)]
    if who != ".":
        k.sitter(GUESTS[who], x, y, z, look={"W": 58, "D": 30, "C": 48, "E": 12}.get(who, 0) * (1 if y > 0 else -1))


def cabin_shell(k, field, lo, hi, room, panes, screens, color, step=0.03, bands=(), roof=(), matter="paint", inside=("#1d1f22", "rubber"), thick=0.04, keep=0.45, through=None):
    """A hollow body with real windows: `panes` drawn from the side, `screens` [(surface name, loop)]. `thick`: of its wall, at least one and a half
    times `step` or it comes out in holes. `keep=1` for flat walls: long thin triangles smear the shade of the hollows in black streaks.
    `through`: the x from which the windscreen is cleared straight ahead, just before the board: on a slanting nose the wall is far thicker for the pilot than it is across."""
    shell = lambda P: np.maximum(field(P), -smax(field(P) + thick, room(P), 0.04))
    s = k.solid(shell, lo, hi, step, keep, lambda P: np.where(np.abs(field(P)) > 0.005, 1.0, 0.05))
    s.field = field
    side, front = k.thrown(field, "side", lo[1], -0.05), k.thrown(field, "front", hi[0], (lo[0] + hi[0]) / 2)
    panes = [resample(k.round_loop(p, 0.07, 4), 0.12) for p in panes]
    screens = [resample(k.round_loop(p, 0.07, 4), 0.12) for p in screens]
    cut = [prism(p, "y", lo[1] - 0.2, -0.12) for p in panes] + [prism(p, "y", hi[1] + 0.2, 0.12) for p in panes] + [k.slab(front, p, 0.10, 0.14, 0.10) if through is None else prism(p, "x", through, hi[0] + 0.2) for p in screens]
    s = s.cut(*cut)
    for shape, col in bands:
        piece, s = s.split(prism(shape, "y", lo[1] - 0.3, hi[1] + 0.3))
        k.put(piece, col, "paint", inside, 0.003)
    k.put(s, color, matter, inside, 0.003)
    for p in panes:
        both(k, lambda: k.glaze(side, p, 0.035, 0.010, "#1e2b33", INK))
    for p in screens:
        k.glaze(front, p, 0.035, 0.010, "#1e2b33", INK)
    return side, front


def light_plane():
    k = Cabin()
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
    propeller(k, (3.045, 0, 1.24), 0.98, 2, spinner=red, turn=64)
    both(k, lambda: (k.box((2.98, -0.21, 1.30), (0.08, 0.16, 0.11), INK, "plain", 0.02), k.tube([(2.2, -0.22, 0.86), (2.1, -0.25, 0.70)], 0.03, "#6b6259", "steel", 8)))
    for x in (0.55, -0.40):
        for y in (-0.25, 0.25):
            seat(k, x, y, 1.12, 0.40, "#5a4636")
            k.sitter({(1, 1): "crew_light", (1, -1): "crew_light", (0, 1): "guest_reader", (0, -1): "guest_window"}[int(x > 0), 1 if y > 0 else -1], x, y, 1.16, look=0 if x > 0 or y > 0 else -55)
    k.box((1.18, 0, 1.45), (0.18, 0.85, 0.28), "#212327", "rubber", 0.05)
    for s in (False, True):
        k.decal(side, "ML-SOL", -1.95, 1.40, 0.20, red, flip=s, off=0.008)
    return k.done("plane_light", reach=0.6)


def propliner():
    """A twin of the thirties: low wing with a straight centre part, engines of fourteen cylinders in round cowls, three-bladed propellers, big single
    wheels on open legs, a tail wheel. It is drawn level, then laid back on its three wheels."""
    from deck_kit import Deck
    k = Deck()
    metal, dull, navy, gold = "#c2c7cb", "#a9afb4", "#1d3557", "#d9a441"
    wheel, tail = (2.05, -2.55, 0.57), (-10.9, -0.50, 0.27)  # x, z of the axles, radius
    pitch = math.atan2((tail[1] - tail[2]) - (wheel[1] - wheel[2]), wheel[0] - tail[0])
    c, s = math.cos(pitch), math.sin(pitch)
    with k.on((0, 0, wheel[2] - wheel[0] * s - wheel[1] * c), (-s, 0, c), (0, 1, 0)):
        _propliner(k, metal, dull, navy, gold, wheel, tail)
    return k.done("plane_propliner", hollow=0.6, reach=1.0)


def _propliner(k, metal, dull, navy, gold, wheel, tail):
    spine = [(-12.45, 0, 0.64, 0.02), (-12.3, 0, 0.62, 0.07), (-11.4, 0, 0.56, 0.24), (-9.8, 0, 0.42, 0.52), (-8.0, 0, 0.26, 0.80), (-6.0, 0, 0.11, 1.05), (-4.0, 0, 0.02, 1.19), (-2.0, 0, 0, 1.24), (1.0, 0, 0, 1.24), (3.0, 0, 0, 1.23), (4.4, 0, -0.07, 1.12), (5.6, 0, -0.20, 0.86), (6.5, 0, -0.32, 0.58), (6.95, 0, -0.37, 0.38), (7.2, 0, -0.39, 0.20), (7.29, 0, -0.40, 0.02)]
    hull = Profile([(x, q, q, up) for x, _, up, q in spine])
    def field(P):
        return smin(hull.field(P), ell(P, (4.15, 0, 0.42), (1.65, 0.86, 0.86)), 0.30)  # the body, and the brow over the pilots
    room = lambda P: slab_box(P, (-6.4, -1.3, -0.62), (5.35, 1.3, 1.4), 0.05)
    windows = [rect(x - 0.23, x + 0.23, 0.16, 0.58) for x in np.arange(-4.15, 2.6, 1.08)]
    side, front = cabin_shell(k, field, (-12.6, -1.5, -1.5), (7.5, 1.5, 1.6), room, [*windows, [(4.02, 0.52), (4.86, 0.50), (4.66, 0.88), (4.02, 0.98)]],
                              [[(-0.60, 0.54), (-0.045, 0.54), (-0.045, 0.98), (-0.44, 0.92)], [(0.045, 0.54), (0.60, 0.54), (0.44, 0.92), (0.045, 0.98)]], metal, 0.045,
                              [([(-13, 0.62), (-9.0, 0.26), (-5.5, 0.05), (6.1, 0.05), (8, -0.22), (8, -0.10), (6.1, 0.69), (-5.5, 0.69), (-9.0, 0.60), (-13, 0.70)], navy)], matter="steel", inside=("#d8cfb8", "cloth"), thick=0.085, keep=0.12, through=5.0)
    def section(x, d=0.0, n=73):  # the outline of the body at x
        t = np.linspace(0, math.tau, n)
        lo, hi, z = np.zeros(n), np.full(n, 2.2), np.interp(x, [q[0] for q in spine], [q[2] for q in spine])
        for _ in range(16):
            m = (lo + hi) / 2
            out = field(np.column_stack([np.full(n, x), np.cos(t) * m, z + np.sin(t) * m])) > 0
            lo, hi = np.where(out, lo, m), np.where(out, m, hi)
        return np.column_stack([np.full(n, x), np.cos(t) * (lo + d), z + np.sin(t) * (lo + d)])
    for x in (-10.4, -9.3, -8.2, -7.1, -5.9, -4.69, -3.61, -2.53, -1.45, -0.37, 0.71, 1.79, 2.95):  # laps of the sheets
        k.tube(section(x, 0.001), 0.007, "#8b9196", "steel", 3, False)
    k.tube(section(6.62, 0.002), 0.012, "#5d6469", "steel", 6, False)
    # stripe of gold under the band, name over the windows, doors
    def flanks():
        k.pane(side, resample([(-5.4, -0.035), (6.0, -0.035), (6.0, 0.0), (-5.4, 0.0)], 0.25), 0.006, gold, "paint", 0.3)
        from real_kit import grown
        for x0, x1, lo, hi in ((-5.98, -5.02, -0.62, 0.92), (3.12, 3.72, -0.55, 0.72)):
            loop = resample(k.round_loop(rect(x0, x1, lo, hi), 0.14, 4), 0.2)
            k.rim(side, loop, grown(loop, -0.028), 0.006, "#3f464c", "rubber")
            k.box((x0 + 0.10, float(side([(x0 + 0.1, 0.0)])[0][1]) - 0.02, 0.0), (0.14, 0.05, 0.03), "#e2e5e7", "steel", 0.008)
    both(k, flanks)
    for fl in (False, True):
        k.decal(side, "OCTAVE AIR LINES", -0.75, 0.75, 0.23, navy, flip=fl, off=0.010)
        k.decal(side, "ML-1935", -8.5, 0.30, 0.24, "#f2f2ee", flip=fl, off=0.012)
    # inside: the aisle, seven rows of one and two, curtains, the wall of the cockpit and its two seats
    k.box((-0.6, 0, -0.60), (9.2, 1.90, 0.04), "#4a3a30", "cloth", 0.0)
    k.box((-0.9, -0.30, -0.575), (8.4, 0.40, 0.012), "#7a2f28", "cloth", 0.0)
    for x in np.arange(-4.15, 2.6, 1.08) - 0.28:
        for y in (-0.80, 0.28, 0.78):
            seat(k, x, y, -0.18, 0.44, "#7d5a3c", keep=0.13)
            row(k, x, y, -0.13, int(round((x + 4.43) / 1.08)) * 3 + (0 if y < 0 else 1 if y < 0.5 else 2), "WR.E.WCD.WRE.DWR.C.WDE.")
        for y in (-1, 1):
            for u in (0.02, 0.54):
                k.box((x + u, y * 1.03, 0.36), (0.09, 0.03, 0.44), "#a5482f", "cloth", 0.012)
    for x, gap in ((3.0, 0.34), (-4.85, 0.40)):
        wall = lambda P: np.maximum(np.maximum(slab_box(P, (x - 0.025, -1.3, -0.60), (x + 0.025, 1.3, 1.3), 0.0), field(P) + 0.05), gap - np.abs(P[:, 1]))
        k.put(k.solid(wall, (x - 0.1, -1.3, -0.7), (x + 0.1, 1.3, 1.3), 0.03, 0.4), "#6d4a2f", "wood")
    k.box((4.35, 0, -0.60), (1.9, 1.5, 0.04), "#3a332c", "cloth", 0.004)
    k.flight_deck(3.95, 0.02, -0.58, 0.42, 0.72, field, False, 2, "#3b2a20", "#a58a62", "#23262a", "ML-1935", shelf=1.43)
    # wings: straight centre, tapered outer panels, boots of rubber on the leading edge, ailerons
    def wing():
        secs = [(2.45, -0.85, -0.98, 4.35, 0.155), (2.45, -3.65, -0.98, 4.30, 0.15), (-0.30, -13.6, 0.02, 1.62, 0.11), (-0.55, -14.2, 0.07, 1.15, 0.10), (-0.85, -14.48, 0.09, 0.62, 0.08)]
        k.wing(secs, metal, "steel")
        k.wing([(2.45, -3.95, -0.95, 0.33, 0.95), (-0.22, -13.3, -0.01, 0.13, 1.0)], "#17191b", "rubber")
        k.rows([np.array([(2.47 - 4.45 * q, -3.65 - 0.0 * q, 0) + np.array([0, 0, z]) for q, z in zip(np.linspace(0, 1, 14), np.interp(np.linspace(0, 1, 14), [0, 0.06, 0.3, 0.7, 1], [-0.98, -0.72, -0.60, -0.80, -0.99]))]) + (0, d, 0.012) for d in (0.05, -0.05)], dull, "steel", closed=False)
        for a, b in (((-1.35, -8.9, -0.28), (-1.62, -13.4, 0.075)), ((-1.35, -8.9, -0.28), (-1.98, -8.9, -0.415))):  # the slot of the aileron
            k.tube([a, b], 0.014, "#4c5358", "steel", 5)
        k.box((-0.62, -14.42, 0.10), (0.16, 0.06, 0.06), "#ff3b2a", "lamp", 0.02)
        k.wing([(-9.0, -0.25, 0.66, 2.7, 0.10), (-9.75, -2.9, 0.70, 1.75, 0.09), (-10.25, -3.9, 0.72, 1.0, 0.08), (-10.55, -4.12, 0.72, 0.5, 0.07)], metal, "steel")
        k.tube([(-10.35, -0.5, 0.79), (-10.70, -3.85, 0.765)], 0.013, "#4c5358", "steel", 5)
        _radial(k, metal, dull, gold, navy)
        _legs(k, wheel)
    both(k, wing)
    # fin and rudder, tail wheel, small things on the back and under the nose
    k.wing([(-7.6, 0, 0.72, 4.4, 0.05), (-8.9, 0, 1.18, 3.35, 0.09), (-9.75, 0, 1.95, 2.55, 0.10), (-10.35, 0, 2.70, 1.90, 0.10), (-10.80, 0, 3.12, 1.25, 0.09), (-11.25, 0, 3.32, 0.55, 0.08)], navy, upright=True)
    for sg in (1, -1):
        for i in range(3):
            k.box((-10.35 - i * 0.12, sg * 0.125, 1.55 + i * 0.30), (1.45 - i * 0.22, 0.035, 0.13), gold, "paint", 0.01)
        k.tube([(-11.15, sg * 0.10, 1.10), (-11.45, sg * 0.075, 3.0)], 0.011, "#0f1a2b", "paint", 5)
    k.tube([(-10.55, 0, 0.15), (-10.75, 0, -0.18), (tail[0], 0, tail[1] + 0.34)], 0.055, "#8f969b", "steel", 12)
    for y in (-0.12, 0.12):
        k.bar((tail[0], y, tail[1] + 0.36), (tail[0], y, tail[1]), 0.026, "#8f969b", "steel", 10)
    k.bar((tail[0], -0.13, tail[1] + 0.34), (tail[0], 0.13, tail[1] + 0.34), 0.035, "#8f969b", "steel", 10)
    k.lathe([(-0.075, 0.12), (-0.085, 0.22), (0, 0.27), (0.085, 0.22), (0.075, 0.12)], (tail[0], 0, tail[1]), INK, "rubber", "Y", 28)
    k.lathe([(-0.08, 0.02), (-0.07, 0.13), (0.07, 0.13), (0.08, 0.02)], (tail[0], 0, tail[1]), "#b9bec2", "steel", "Y", 24)
    k.bar((3.1, 0, 1.2), (3.0, 0, 1.92), 0.022, "#d6dadc", "steel", 8)
    k.line((3.0, 0, 1.90), (-11.05, 0, 3.26), 0.10, 0.008, "#30353a", "steel", 14)
    k.lathe([(-0.42, 0.0), (-0.30, 0.10), (0.05, 0.15), (0.25, 0.09), (0.32, 0.0)], (1.2, 0, 1.42), dull, "steel", "X", 18)
    k.box((1.2, 0, 1.27), (0.10, 0.05, 0.16), dull, "steel", 0.01)
    both(k, lambda: (k.tube([(5.4, -0.30, -1.02), (5.42, -0.30, -1.34), (5.75, -0.30, -1.38)], 0.018, "#d6dadc", "steel", 8), k.dome((6.93, -0.16, -0.40), (0.085, 0.085, 0.06), "#fff0cc", "lamp", 16, 5, (1, 0, 0))))
    k.dome((-2.4, 0, 1.235), (0.08, 0.08, 0.08), "#ff3b2a", "lamp", 12, 5)


def radial(k, at):
    """Seven cylinders with their fins round a crankcase, 1.14 m across; the propeller goes 0.48 m before `at`."""
    k.lathe([(-0.26, 0.30), (0, 0.29), (0.18, 0.22), (0.33, 0.14), (0.48, 0.11), (0.50, 0.0)], at, "#6f777d", "cast", "X", 28)
    for i in range(7):
        t = math.pi / 2 + i * math.tau / 7
        u = np.array([0, math.cos(t), math.sin(t)])
        base = np.array(at, float)
        with k.on(base, u, (1, 0, 0)):
            fins = [(0.26 + j * 0.026 + e, (0.118 if j < 8 else 0.128) if q else 0.098) for j in range(11) for e, q in ((0, 0), (0.004, 1), (0.013, 0))]
            k.lathe([(0.22, 0.095), *fins, (0.565, 0.07), (0.57, 0)], (0, 0, 0), "#4d5357" if i % 2 else "#565c61", "cast", "Z", 16)
            for y in (-0.05, 0.05):
                k.bar((y, 0.125, 0.24), (y, 0.115, 0.52), 0.012, "#c9ced2", "chrome", 6)
        k.tube([base + u * 0.42 + (0.13, 0.05, 0), base + u * 0.36 + (0.24, 0.03, 0), base + u * 0.24 + (0.22, 0, 0)], 0.007, "#1a1b1d", "rubber", 5)


def _radial(k, metal, dull, gold, navy):
    """Nacelle, round cowl with its gills, the seven front cylinders with their fins, propeller, exhaust, oil cooler."""
    cy, cz = -2.85, -0.72
    body = lambda P: np.maximum(chain(P, [(-2.5, cy, -0.92, 0.06), (-1.3, cy, -0.90, 0.33), (0.4, cy, -0.84, 0.58), (1.8, cy, -0.76, 0.66), (3.3, cy, cz, 0.62)], 4), P[:, 0] - 2.95)
    k.put(k.solid(body, (-2.8, cy - 0.9, -1.7), (3.2, cy + 0.9, 0.1), 0.055, 0.45), metal, "steel")
    k.lathe([(2.98, 0.655), (3.02, 0.705), (3.35, 0.735), (3.85, 0.735), (4.12, 0.70), (4.27, 0.62), (4.30, 0.565), (4.25, 0.53)], (0, cy, cz), metal, "steel", "X", 56)
    k.lathe([(3.30, 0.60), (3.95, 0.60), (4.25, 0.53)], (0, cy, cz), "#5d6469", "steel", "X", 48, inside=True)
    k.lathe([(4.06, 0.713), (4.10, 0.708)], (0, cy, cz), navy, "paint", "X", 48)
    k.lathe([(3.34, 0.60), (3.36, 0.0)], (0, cy, cz), "#141618", "plain", "X", 40)
    for i in range(18):  # gills at the back of the cowl
        t = (i + 0.5) * math.tau / 18
        if abs(math.sin(t)) < 0.985:
            k.box((2.93, cy + math.cos(t) * 0.725, cz + math.sin(t) * 0.725), (0.17, 0.225, 0.012), dull, "steel", 0.003, ("X", math.degrees(t) - 90))
    radial(k, (3.62, cy, cz))
    k.lathe([(3.85, 0.17), (4.05, 0.13), (4.34, 0.11)], (0, cy, cz), "#8f979c", "steel", "X", 20)  # the shaft, out of the lip of the cowl
    propeller(k, (4.33, cy, cz), 1.76, 3, color="#2b2e31", tip=gold, spinner="#cfd4d7", turn=90)
    k.tube([(2.75, cy - 0.52, cz - 0.42), (2.35, cy - 0.66, cz - 0.52), (1.75, cy - 0.68, cz - 0.56)], 0.095, "#6b6259", "steel", 14)
    k.lathe([(1.76, 0.085), (2.1, 0.08)], (0, cy - 0.68, cz - 0.56), "#1a1714", "plain", "X", 14, inside=True)
    k.lathe([(2.05, 0.0), (2.3, 0.16), (2.95, 0.20), (3.05, 0.185)], (0, cy, cz - 0.72), metal, "steel", "X", 24)
    k.lid(np.array([(3.045, cy + math.cos(a) * 0.18, cz - 0.72 + math.sin(a) * 0.18) for a in np.linspace(0, math.tau, 24, endpoint=False)]), "#202326", "plain", (1, 0, 0))


def _legs(k, wheel):
    """The main wheel between two oil legs, its fork of braces, the open well behind the engine."""
    x, z, r = wheel
    y = -2.85
    k.box((1.35, y, -1.40), (1.9, 0.62, 0.05), "#24272a", "plain", 0.0)
    for s in (-1, 1):
        k.bar((1.95, y + s * 0.27, -1.10), (2.02, y + s * 0.27, -1.95), 0.062, "#9aa1a6", "steel", 14)
        k.bar((2.02, y + s * 0.27, -1.90), (x, y + s * 0.27, z), 0.040, "#dfe3e5", "chrome", 14)
        k.bar((0.45, y + s * 0.24, -1.32), (1.98, y + s * 0.27, -2.08), 0.032, "#9aa1a6", "steel", 10)
        k.box((x, y + s * 0.27, z), (0.15, 0.075, 0.15), "#7f878c", "cast", 0.02)
        k.tube([(2.07, y + s * 0.20, -1.5), (2.13, y + s * 0.20, -2.0), (2.06, y + s * 0.19, z + 0.05)], 0.010, "#17181a", "rubber", 6)
    k.bar((1.98, y - 0.27, -1.62), (1.98, y + 0.27, -1.62), 0.035, "#9aa1a6", "steel", 10)
    k.bar((x, y - 0.30, z), (x, y + 0.30, z), 0.045, "#c9ced2", "steel", 12)
    k.lathe([(-0.135, r * 0.52), (-0.165, r * 0.72), (-0.150, r * 0.90), (-0.085, r * 0.985), (-0.03, r), (0.03, r), (0.085, r * 0.985), (0.150, r * 0.90), (0.165, r * 0.72), (0.135, r * 0.52)], (x, y, z), INK, "rubber", "Y", 48)
    for a in (-0.055, 0.0, 0.055):
        k.lathe([(a - 0.004, r * 1.002), (a + 0.004, r * 1.002)], (x, y, z), "#050506", "plain", "Y", 48)
    k.lathe([(-0.14, 0.05), (-0.12, r * 0.30), (-0.142, r * 0.50), (-0.13, r * 0.54), (0.13, r * 0.54), (0.142, r * 0.50), (0.12, r * 0.30), (0.14, 0.05)], (x, y, z), "#b9bec2", "steel", "Y", 32)


def seaplane():
    from deck_kit import Deck
    k = Deck()
    red, dark = "#c8321f", "#1f2b3a"
    z = 2.75
    hull = Profile([(-7.55, 0.05, 0.08, z + 0.76), (-6.6, 0.20, 0.24, z + 0.63), (-5.0, 0.44, 0.48, z + 0.38), (-3.4, 0.72, 0.74, z + 0.12), (-2.2, 0.85, 0.87, z), (-0.5, 0.88, 0.90, z), (4.6, 0.88, 0.90, z), (5.4, 0.82, 0.83, z - 0.05), (6.1, 0.68, 0.64, z - 0.17), (6.8, 0.49, 0.44, z - 0.29), (7.4, 0.28, 0.25, z - 0.37), (7.72, 0.12, 0.11, z - 0.40), (7.80, 0.01, 0.01, z - 0.40)], 2.9)
    field = hull.field
    room = lambda P: slab_box(P, (-3.0, -0.9, z - 0.62), (5.75, 0.9, z + 0.9), 0.05)
    side, front = cabin_shell(k, field, (-7.7, -1.1, z - 1.1), (8.0, 1.1, z + 1.2), room, [*[rect(x - 0.20, x + 0.20, z + 0.02, z + 0.42) for x in np.arange(-2.2, 3.8, 0.92)], [(4.25, z + 0.10), (5.42, z + 0.10), (5.16, z + 0.56), (4.25, z + 0.60)]], [[(-0.60, z + 0.16), (-0.03, z + 0.16), (-0.03, z + 0.62), (-0.48, z + 0.58)], [(0.03, z + 0.16), (0.60, z + 0.16), (0.48, z + 0.58), (0.03, z + 0.62)]], red, 0.04,
                              [([(-9, z - 2), (9, z - 2), (9, z - 0.42), (3.0, z - 0.36), (-3.5, z + 0.0), (-9, z + 0.62)], WHITE)], thick=0.062, inside=("#b9b4a6", "cloth"), through=5.6)
    def wing():
        k.wing([(1.75, 0.0, z + 1.05, 1.98, 0.15), (1.75, -9.6, z + 1.30, 1.98, 0.15), (1.60, -9.9, z + 1.32, 1.70, 0.11)], dark, tip=red)
        k.tube([(0.9, -0.80, z - 0.55), (0.9, -4.6, z + 1.05)], [0.09, 0.07], red, "paint", 10)
        cy, cz = -2.75, z + 1.02  # the turboprop under the leading edge
        k.rows([np.column_stack([np.full(18, x), cy + np.cos(np.linspace(0, math.tau, 18, endpoint=False)) * w, cz + np.sin(np.linspace(0, math.tau, 18, endpoint=False)) * h]) for x, w, h in ((-0.4, 0.06, 0.06), (0.4, 0.32, 0.36), (1.4, 0.42, 0.48), (2.6, 0.40, 0.44), (3.2, 0.27, 0.30))], red)
        k.lid(np.column_stack([np.full(18, 3.2), cy + np.cos(np.linspace(0, math.tau, 18, endpoint=False)) * 0.27, cz + np.sin(np.linspace(0, math.tau, 18, endpoint=False)) * 0.30]), "#22262a", "paint", (1, 0, 0))
        k.box((3.02, cy, cz - 0.30), (0.35, 0.32, 0.14), INK, "plain", 0.05)
        k.tube([(2.5, cy - 0.38, cz - 0.05), (2.35, cy - 0.56, cz - 0.05), (2.1, cy - 0.62, cz - 0.08)], 0.10, "#6b6259", "steel", 10)
        propeller(k, (3.225, cy, cz), 1.28, 3, spinner=red, turn=12)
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
    k.box((1.4, 0, z - 0.60), (8.2, 1.30, 0.03), "#3a332c", "cloth", 0.004)
    k.flight_deck(4.72, z - 0.32, z - 0.59, 0.40, 0.70, field, False, 2, "#39424a", "#8f979c", "#2b2e31", "ML-DO", shelf=1.10)
    for x in (3.0, 2.0, 1.1, 0.2, -0.7, -1.6):
        for y in (-0.42, 0.42):
            seat(k, x, y, z - 0.30, 0.42, "#39424a")
            row(k, x, y, z - 0.25, int(round((3.0 - x) / 0.92)) * 2 + int(y > 0), "WDR.CE.WD.R.")
    for s in (False, True):
        k.decal(side, "ISLAND ARIA", 0.6, z - 0.22 + 0.86, 0.24, WHITE, flip=s, off=0.01)
        k.decal(side, "ML-DO", -3.9, z + 0.40, 0.26, WHITE, flip=s, off=0.01)
    return k.done("plane_sea", reach=0.9)


def helicopter():
    k = Cabin()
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
            k.sitter({(1, 1): "crew_stick", (1, -1): "crew_stick", (0, 1): "guest_dreamer", (0, -1): "guest_window"}[int(x > 1), 1 if y > 0 else -1], x, y, 1.16, look=0 if x > 1 else 55 * (1 if y > 0 else -1))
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
    from build_flyers import bulwark, car, lining
    from deck_kit import Deck
    k = Deck()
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
    f, lo = 1.20, 1.86
    _, body = car(k, -3.6, 5.6, 1.15, 0.95, 3.7, "#e4e6e3", [(a - 0.50, a + 0.50) for a in (-2.2, -1.0, 0.2, 1.4, 2.6)] + [(3.22, 4.42)], [(0.035, 0.86), (-0.86, -0.035)], (lo, 2.66), f, 2.92, 0.070, navy, 1.0)
    k.bridge(3.72, 1.66, f, 0.44, 0.50, body, "#22406e", "#e9d8b6")
    lining(k, body, [-2.8, -1.6, -0.4, 0.8, 2.0, 3.0, 4.6], f, lo, ceil=2.92)
    bulwark(k, body, 3.0, (3.72, 0.44, 1.66), f, lo, 2.66, 2.92, post=3.16, cloth="#22406e", chart=(40, 0.17, 0.26), side=(3.22, 4.42), fronts=((0.035, 0.86),))
    for x in (2.2, 1.0, -0.2, -1.4, -2.5):
        for y in (-0.60, 0.60):
            k.armchair(x, y, 1.64, 0.46, "#d8c7a4", navy, 14, head=True, belt=True, high=0.52, step=0.022, keep=0.14)
            row(k, x, y, 1.64, int(round((2.2 - x) / 1.18)) * 2 + int(y > 0), "RWCDE.WRD.")
            k.box((x, y, 1.36), (0.32, 0.30, 0.30), "#4a2a17", "wood", 0.02)
    for y in (-0.72, 0.72):
        k.box((0.0, y, 2.888), (4.6, 0.07, 0.03), "#ffeec8", "lamp", 0.008)
    def engine():
        k.tube([(-1.4, -1.1, 2.3), (-1.4, -2.9, 2.7)], 0.12, "#c9ced2", "paint", 10)
        k.lathe([(-1.3, 0.12), (-0.9, 0.40), (0.2, 0.48), (0.75, 0.40), (0.95, 0.22)], (-1.4, -3.2, 2.75), navy, "paint", "X", 22)
        propeller(k, (-0.425, -3.2, 2.75), 1.05, 3, spinner=gold)
    both(k, engine)
    k.tube([(1.2, 0, 1.0), (1.2, 0, 0.40)], 0.07, "#c9ced2", "steel", 8)
    k.lathe([(-0.12, 0.16), (-0.13, 0.33), (0, 0.38), (0.13, 0.33), (0.12, 0.16)], (1.2, 0, 0.38), INK, "rubber", "Y", 20)
    for s in (False, True):
        k.decal(side, "MELODISCAPE", 2.0, z + 0.8, 4.2, navy, flip=s, off=0.05)
    return k.done("airship", reach=2.0)


MODELS = {"plane_airliner": airliner, "plane_light": light_plane, "plane_sea": seaplane, "plane_propliner": propliner, "heli_city": helicopter, "heli_rotor": rotor, "balloon_hot": balloon, "airship": airship}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
