"""The funfair at real size (headless Blender): `python build_rides.py --out DIR [--only fair_carousel]`.

Gate 17 m wide, ferris wheel of 46 m, a galloper carousel of 14 m, a steel coaster of 62 x 36 m whose train rolls on the drawn line, a drop tower of 45 m, a big top of
36 x 28 m. After free photographs (credits in `realistic-objects/MEMORY.md`); names and paintings are our own. Metres, Z up, fronts at -Y. Lamps are the matter `lamp`:
they glow after dusk. Files keep their middle at the middle of the box: `ZooView` puts the turning parts together (`engine/funfair.ts` holds the same numbers)."""

from __future__ import annotations

import math
import os
import re

import build_architecture
import numpy as np
from beast_kit import TAU, UP, Beast, barrel, fbm, folded, limb_at, paint, within
from build_enchanted import mixed, unit
from real_kit import srgb
from sculpt_kit import chain, ease, ell, smax, smin, smooth_path

RED, CREAM, GOLD, NAVY, WHITE, TEAL = "#b3261e", "#efe3c8", "#c9982f", "#1f3b6e", "#e9e6de", "#1d7a78"
STEEL, IRON = "#dfe3e6", "#33383c"
WHEEL_R, AXLE = 23.0, 26.5


class Ride(Beast):
    def sheet_(self, V, color, matter, look, closed=False, both=0.0, rank=None):
        """`grid` whose faces look toward `look` (a point they turn their back to, or a direction when given as `("to", v)`)."""
        V = np.asarray(V, float)
        i, j = V.shape[0] // 2, V.shape[1] // 2
        i, j = min(i, V.shape[0] - 2), min(j, V.shape[1] - 2)
        n = np.cross(V[i + 1, j] - V[i, j], V[i, j + 1] - V[i, j])
        way = np.asarray(look[1], float) if isinstance(look, tuple) and look[0] == "to" else V[i, j] - np.asarray(look, float)
        c = np.broadcast_to(srgb(color), V.shape) if isinstance(color, str) else np.asarray(color)
        if np.dot(n, way) < 0:
            V, c = V[:, ::-1], c[:, ::-1]
        self.grid(V, c, matter, closed, both, rank)

    def bulbs(self, pts, r=0.045, color="#ffd48a", way=None, every=1):
        """Lamps in a row; from afar one thin glowing line stands for them."""
        pts = np.asarray(pts, float)
        for i, p in enumerate(pts[::every]):
            if not self.coarse:
                self.lathe([(-r, 0.001), (-r * 0.55, r * 0.8), (r * 0.2, r), (r * 0.8, r * 0.6), (r, 0.001)], p, color, "lamp", "Z", 6)
        if self.coarse and len(pts) > 1:
            self.tube(pts[:: max(1, len(pts) // 24)], r * 0.55, color, "lamp", 4, False)

    def truss(self, a, b, w, n, color, r=0.05, web=0.028, matter="paint", up=UP, w2=None, sides=4):
        """A lattice girder from a to b, `w` wide (`w2` at its end), `n` bays."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = unit(b - a)
        u = unit(np.cross(up if abs(np.dot(d, unit(np.asarray(up, float)))) < 0.95 else np.array((1.0, 0, 0)), d))
        v = np.cross(d, u)
        w2 = w if w2 is None else w2
        off = [(-1, -1), (1, -1), (1, 1), (-1, 1)] if sides == 4 else [(-1, -0.6), (1, -0.6), (0, 1)]
        node = lambda t, o: a + (b - a) * t + (u * o[0] + v * o[1]) * (w + (w2 - w) * t) / 2
        for o in off:
            self.tube(np.array([node(0, o), node(1, o)]), r, color, matter, 5 if self.coarse else 8, False)
        if self.coarse:
            for i in range(0, n, 2):
                for o, q in zip(off, off[1:] + off[:1]):
                    self.tube(np.array([node(i / n, o), node(min(1, (i + 2) / n), q)]), web * 1.3, color, matter, 3, False)
            return
        for i in range(n):
            for j, (o, q) in enumerate(zip(off, off[1:] + off[:1])):
                s, e = (o, q) if (i + j) % 2 else (q, o)
                self.tube(np.array([node(i / n, s), node((i + 1) / n, e)]), web, color, matter, 5, False)
                self.tube(np.array([node((i + 1) / n, o), node((i + 1) / n, q)]), web, color, matter, 5, False)

    def cone_roof(self, centre, r, z0, z1, n, colors, sag=0.12, drop=0.0, matter="cloth", scallops=0, lip=0.0):
        """A striped tent on a round or oval (`r` = (rx, ry)) plan; `sag`: how hollow its slope is; a valance of scallops hangs `drop` low."""
        rx, ry = (r, r) if np.isscalar(r) else r
        per = 2 if self.coarse else 6
        a = np.linspace(0, TAU, n * per + 1)
        t = np.linspace(0, 1, 5 if self.coarse else 13)[:, None]
        rad = 1 - t * (1 - lip)
        z = z0 + (z1 - z0) * (t + sag * (-np.sin(np.pi * t)) * 1.0)
        ribs = 1 - 0.018 * np.abs(np.sin(a * n / 2)) ** 0.7 * (1 - t) if not self.coarse else 1.0
        V = np.stack([centre[0] + rx * rad * np.cos(a) * ribs, centre[1] + ry * rad * np.sin(a) * ribs, np.broadcast_to(z, (len(t), len(a)))], -1)
        pal = np.array([srgb(c) for c in colors])
        for i in range(n):
            q = slice(i * per, (i + 1) * per + 1)
            c = np.broadcast_to(pal[i % len(pal)], V[:, q].shape) * (0.90 + 0.12 * t)[..., None]
            self.sheet_(V[:, q], c, matter, (centre[0], centre[1], z0 - (z1 - z0)), both=0.0 if self.coarse else 0.03)
            if drop:
                b = a[q]
                m = np.linspace(0, 1, len(b))
                low = drop * (0.55 + 0.45 * np.sin(m * math.pi)) if scallops else np.full(len(b), drop)
                hang = np.stack([np.stack([centre[0] + rx * 1.004 * np.cos(b), centre[1] + ry * 1.004 * np.sin(b), z0 - low * h], -1) for h in (0, 0.5, 1)])
                self.sheet_(hang, np.broadcast_to(pal[(i + 1) % len(pal)], hang.shape), matter, (centre[0], centre[1], z0), both=0.0 if self.coarse else 0.012)

    def flag(self, at, high=1.6, long=1.1, color=RED, pole=0.025):
        at = np.asarray(at, float)
        self.tube(np.array([at, at + UP * high]), pole, STEEL, "steel", 6)
        self.lathe([(0, 0.05), (0.05, 0.06), (0.11, 0.001)], at + UP * high, GOLD, "cast", "Z", 8)
        u, t = np.meshgrid(np.linspace(0, 1, 12), np.linspace(0, 1, 5))
        V = np.stack([at[0] + u * long, at[1] + 0.10 * long * np.sin(u * 7) * u, at[2] + high - 0.04 - 0.5 * long * (0.5 + (t - 0.5) * (1 - 0.85 * u)) - 0.08 * u], -1)
        self.sheet_(V, color, "cloth", ("to", (0, -1, 0)), both=0.004)

    def fence(self, path, high=1.05, color=STEEL, gap=0.14, r=0.012):
        """Barrier round a ride: rails, posts, bars."""
        p = np.asarray(path, float)
        for z in (0.12, high):
            self.tube(p + (0, 0, z), 0.022, color, "steel", 4 if self.coarse else 7, False)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        if self.coarse:
            return
        for d in np.arange(0, s[-1], gap):
            q = np.array([np.interp(d, s, p[:, i]) for i in range(3)])
            self.bar(q + UP * 0.12, q + UP * high, r, color, "steel", 4)

    def booth(self, x, y, w=2.2, d=1.9, turn=0.0, body=RED, roof=(RED, CREAM), sign="TICKETS"):
        def build():
            self.block(-w / 2, w / 2, -d / 2, d / 2, 0, 1.05, body, "paint")
            self.block(-w / 2 + 0.05, w / 2 - 0.05, -d / 2 + 0.05, d / 2 - 0.05, 1.05, 2.15, "#20282c", "glass")
            for sx in (-1, 1):
                for sy in (-1, 1):
                    self.box((sx * (w / 2 - 0.05), sy * (d / 2 - 0.05), 1.62), (0.10, 0.10, 1.15), CREAM, "paint", 0.012)
            self.box((0, 0, 2.28), (w + 0.10, d + 0.10, 0.34), body, "paint", 0.02)
            self.box((0, -d / 2 - 0.12, 1.06), (w * 0.8, 0.36, 0.05), GOLD, "paint", 0.01)
            if not self.coarse:
                self.text(sign, 0, -d / 2 - 0.055, 2.20, 0.20, CREAM, "paint", 0.02)
            for z in (0.18, 0.92):
                self.box((0, -d / 2 - 0.012, z), (w * 0.86, 0.03, 0.04), GOLD, "paint", 0.006)
            self.cone_roof((0, 0), max(w, d) * 0.78, 2.45, 3.45, 10, roof, 0.10, 0.22, scallops=1)
            self.lathe([(0, 0.05), (0.10, 0.11), (0.22, 0.08), (0.34, 0.001)], (0, 0, 3.40), GOLD, "cast", "Z", 10)
        self.place(build, (x, y, 0), turn)


def gilt(k, centre, r, turns=1.6, way=1, tube=0.05, lean=0.0):
    """A gilded scroll in the plane of the front."""
    if k.coarse:
        return
    t = np.linspace(0, 1, 30)
    a = lean + way * t * turns * TAU
    q = np.stack([centre[0] + r * (1 - 0.86 * t) * np.cos(a), np.full(30, centre[1]), centre[2] + r * (1 - 0.86 * t) * np.sin(a)], -1)
    k.tube(q, tube * (1 - 0.45 * t), GOLD, "cast", 7)


# -- gate ----------------------------------------------------------------------------------------------------------------
def fair_gate():
    """Showman's front, 17 m wide and 10 m high: two octagonal ticket towers under striped tents, a painted arch between them with raised letters, gilded scrolls and
    hundreds of bulbs, turnstiles below."""
    k = Ride(111)

    def build():
        for s in (-1, 1):
            c = np.array((6.1 * s, 0.0))
            a = np.linspace(0, TAU, 9)[:-1] + TAU / 16
            ring = lambda r, z: np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(8, z)])
            for r0, r1, z0, z1, col in ((2.05, 2.05, 0, 0.45, "#8c8478"), (1.82, 1.82, 0.45, 6.0, NAVY), (2.02, 2.02, 6.0, 6.35, GOLD), (2.02, 2.25, 6.35, 6.6, CREAM)):
                for i in range(8):
                    j = (i + 1) % 8
                    lo, hi = ring(r0, z0), ring(r1, z1)
                    k.quads([lo[i], lo[j], hi[j], hi[i]], col, "stone" if z0 == 0 else "paint")
            for r, z in ((2.05, 0.45), (2.25, 6.6)):
                k.cap(ring(r, z), CREAM, "paint")
            for i in range(8):
                p, q = ring(1.86, 0)[i], ring(1.86, 0)[(i + 1) % 8]
                k.box((p[0], p[1], 3.2), (0.16, 0.16, 5.6), CREAM, "paint", 0.02, ("Z", math.degrees(a[i])))
                mid, way = (p + q) / 2, unit(np.array((*(((p + q) / 2)[:2] - c), 0)))
                deg = math.degrees(math.atan2(way[1], way[0])) + 90
                def face(deg=deg):
                    k.box((0, 0, 1.55), (1.02, 0.05, 1.75), RED, "paint", 0.02)
                    k.box((0, -0.03, 1.55), (0.82, 0.04, 1.50), "#d8b55a", "paint", 0.02)
                    k.box((0, -0.05, 1.55), (0.72, 0.03, 1.40), RED, "paint", 0.015)
                    k.box((0, -0.02, 4.25), (1.0, 0.04, 2.5), "#27508f", "paint", 0.02)
                    if not k.coarse:
                        for sx in (-1, 1):
                            gilt(k, (0.24 * sx, -0.05, 3.55), 0.21, 1.4, sx, 0.028)
                            gilt(k, (0.24 * sx, -0.05, 4.95), 0.21, 1.4, -sx, 0.028, math.pi)
                        k.lathe([(-0.06, 0.001), (-0.05, 0.16), (-0.03, 0.24), (0.0, 0.26)], (0, -0.02, 4.25), GOLD, "cast", "Y", 20)
                        k.bulbs([(0.42 * math.cos(b), -0.06, 4.25 + 0.42 * math.sin(b)) for b in np.linspace(0, TAU, 15)[:-1]], 0.035)
                k.place(face, tuple(mid), deg)
            k.cone_roof(c, 2.5, 6.55, 9.0, 16, (RED, CREAM), 0.16, 0.42, scallops=1)
            k.lathe([(0, 0.10), (0.16, 0.20), (0.34, 0.14), (0.5, 0.05), (0.62, 0.001)], (*c, 8.95), GOLD, "cast", "Z", 14)
            k.flag((*c, 9.4), 1.3, 1.0, GOLD if s < 0 else TEAL)
            k.bulbs([(c[0] + 2.32 * math.cos(b), c[1] + 2.32 * math.sin(b), 6.48) for b in np.linspace(0, TAU, 41)], 0.05)
        # the arch
        top = lambda x: 7.55 + 1.35 * math.cos(x / 4.4 * math.pi / 2) ** 0.8 if abs(x) < 4.4 else 7.55
        x = np.linspace(-4.45, 4.45, 13 if k.coarse else 45)
        up_, lo_ = np.array([top(v) for v in x]), 4.55 + 0.75 * np.cos(x / 4.45 * math.pi / 2)
        for y, way in ((-0.42, -1), (0.42, 1)):
            for a0, a1, col in ((0.0, 1.0, RED), ):
                V = np.stack([np.stack([x, np.full(len(x), y), lo_ + (up_ - lo_) * t], -1) for t in np.linspace(a0, a1, 5)])
                k.sheet_(V, col, "paint", ("to", (0, way, 0)))
        for z, w in ((up_, 0.13), (lo_, 0.11)):
            k.sheet_(np.stack([np.stack([x, np.full(len(x), y), z], -1) for y in (-0.42, 0.42)]), CREAM, "paint", ("to", (0, 0, 1 if w > 0.12 else -1)))
            for y in (-0.44, 0.44):
                k.tube(np.stack([x, np.full(len(x), y), z], -1), w * 0.6, GOLD, "cast", 5 if k.coarse else 10)
        k.text("LUNA CANTABILE", 0, -0.43, 6.10, 0.62, CREAM, "paint", 0.09)
        if not k.coarse:
            for sx in (-1, 1):
                gilt(k, (3.55 * sx, -0.47, 7.05), 0.42, 1.7, -sx, 0.06, 0.4)
                gilt(k, (1.15 * sx, -0.47, 7.78), 0.36, 1.6, sx, 0.05, math.pi / 2)
        k.lathe([(-0.14, 0.001), (-0.10, 0.30), (-0.03, 0.52), (0.06, 0.60)], (0, -0.44, 7.85), "#e8b93c", "cast", "Y", 26)
        for i in range(16):
            b = TAU * i / 16
            k.plate(np.array([(-0.07, 0.60), (0.07, 0.60), (0.0, 0.95 if i % 2 else 0.82)]) @ np.array(((math.cos(b), math.sin(b)), (-math.sin(b), math.cos(b)))), 0.04, GOLD, "cast", front(0, -0.47, 7.85))
        s = np.linspace(0, 1, 60)
        for z in (np.interp(s, np.linspace(0, 1, len(x)), up_) - 0.16, np.interp(s, np.linspace(0, 1, len(x)), lo_) + 0.17):
            k.bulbs(np.column_stack([-4.35 + 8.7 * s, np.full(60, -0.47), z]), 0.05)
        # turnstiles and rails under the arch
        for xx in (-2.7, -0.9, 0.9, 2.7):
            k.box((xx, 0.3, 0.55), (0.34, 1.1, 1.1), STEEL, "steel", 0.03)
            k.box((xx, 0.3, 1.12), (0.38, 1.14, 0.06), IRON, "steel", 0.02)
            for i in range(3):
                b = TAU * i / 3 + 0.5
                k.tube(np.array([(xx + 0.2, 0.1, 0.92), (xx + 0.75, 0.1 + 0.28 * math.cos(b), 0.92 + 0.28 * math.sin(b))]), 0.02, STEEL, "chrome", 8)
        k.box((0, 0, 0.02), (17.0, 5.0, 0.04), "#8f897e", "stone", 0)
    k.twins(build)
    return k.done("fair_gate", 1.6)


def front(x, y, z):
    from mathutils import Matrix
    return Matrix(((1, 0, 0, x), (0, 0, -1, y), (0, 1, 0, z), (0, 0, 0, 1)))


# -- ferris wheel -----------------------------------------------------------------------------------------------------------
def fair_ferris_frame():
    """What stands of the great wheel: two pairs of white box legs to an axle 26.5 m up, cross ties, a platform with steps, rails, a control cabin and a queue."""
    k = Ride(113)

    def build():
        for y in (-3.3, 3.3):
            for s in (-1, 1):
                a, b = np.array((9.6 * s, y * 1.42, 0.9)), np.array((0.55 * s, y * 0.80, AXLE))
                k.truss(a, b, 1.10, 22, WHITE, 0.085, 0.045, w2=0.62)
                k.box((9.6 * s, y * 1.42, 0.55), (2.3, 2.0, 1.1), "#7f7d78", "stone", 0.04)
                k.box((9.6 * s, y * 1.42, 1.16), (1.6, 1.4, 0.12), IRON, "steel", 0.02)
            for z in (8.0, 15.5):
                f = (z - 0.9) / (AXLE - 0.9)
                w, yy = 9.6 + (0.55 - 9.6) * f, y * (1.42 + (0.80 - 1.42) * f)
                k.truss((-w, yy, z), (w, yy, z), 0.55, max(4, int(w)), WHITE, 0.055, 0.03)
            k.lathe([(-0.35, 1.0), (-0.30, 1.12), (0.30, 1.12), (0.35, 1.0), (0.36, 0.001)] if y > 0 else [(-0.36, 0.001), (-0.35, 1.0), (-0.30, 1.12), (0.30, 1.12), (0.35, 1.0)], (0, y * 0.82, AXLE), RED, "paint", "Y", 32)
            k.bulbs([(0.95 * math.cos(b), y * 0.82 + math.copysign(0.42, y), AXLE + 0.95 * math.sin(b)) for b in np.linspace(0, TAU, 25)], 0.05)
        k.lathe([(-2.7, 0.34), (2.7, 0.34)], (0, 0, AXLE), IRON, "steel", "Y", 20)
        k.box((0, 0, 0.02), (24.0, 11.4, 0.04), "#8b867c", "stone", 0)  # the pad gives the file its middle
        # the platform
        k.box((0, 0, 0.62), (9.0, 5.6, 0.16), "#6e5a44", "wood", 0.02)
        for x in np.arange(-4.2, 4.3, 1.4):
            for y in (-2.5, 0, 2.5):
                k.bar((x, y, 0), (x, y, 0.56), 0.05, IRON, "steel", 6)
        k.block(-4.5, 4.5, -2.83, -2.80, 0.1, 0.56, RED, "paint")
        k.block(-4.5, 4.5, 2.80, 2.83, 0.1, 0.56, RED, "paint")
        for i in range(4):
            k.box((-3.0, -3.0 - 0.30 * i, 0.60 - 0.15 * i), (2.2, 0.30, 0.06), "#7b6750", "wood", 0.008)
            k.box((3.0, -3.0 - 0.30 * i, 0.60 - 0.15 * i), (2.2, 0.30, 0.06), "#7b6750", "wood", 0.008)
        k.place(lambda: (k.fence([(-1.8, -2.75, 0), (1.8, -2.75, 0)]), k.fence([(-4.45, -2.75, 0), (-4.45, 2.75, 0), (4.45, 2.75, 0), (4.45, -2.75, 0)])), (0, 0, 0.70))
        k.place(lambda: k.booth(0, 0, 1.6, 1.4, 0, NAVY, (NAVY, CREAM), "PILOT"), (3.6, 1.7, 0.70))
        k.place(lambda: k.booth(0, 0, 2.2, 1.8, 0, RED, (RED, CREAM)), (-7.0, -4.2, 0))
        k.fence([(-11.8, -5.5, 0), (-8.4, -5.5, 0)])
        k.fence([(-5.4, -5.5, 0), (11.8, -5.5, 0), (11.8, 5.5, 0), (-11.8, 5.5, 0), (-11.8, -5.5, 0)])
        k.box((0, -2.86, 0.40), (4.4, 0.05, 0.30), CREAM, "paint", 0.01)
        k.text("GRAND ARPEGGIO", 0, -2.89, 0.29, 0.21, RED, "paint", 0.015)
    k.twins(build)
    return k.done("fair_ferris_frame", 1.2)


def fair_ferris_wheel():
    """The wheel that turns, 46 m across: twin rims of tube braced to each other, 24 lattice spokes a side to the hub drums, tension cables, a star of coloured lamps."""
    k = Ride(115)
    n = 24

    def build():
        ring = lambda r, y, m=145: np.stack([r * np.cos(np.linspace(0, TAU, m)), np.full(m, y), r * np.sin(np.linspace(0, TAU, m))], -1)
        m = 49 if k.coarse else 145
        for y in (-1.55, 1.55):
            k.tube(ring(WHEEL_R - 0.09, y, m), 0.15, WHITE, "paint", 5 if k.coarse else 9, False)
            k.tube(ring(WHEEL_R - 1.5, y, m), 0.11, WHITE, "paint", 5 if k.coarse else 8, False)
            k.lathe([(-0.22, 1.35), (-0.18, 1.45), (0.18, 1.45), (0.22, 1.35), (0.23, 0.5)] if y > 0 else [(-0.23, 0.5), (-0.22, 1.35), (-0.18, 1.45), (0.18, 1.45), (0.22, 1.35)], (0, y, 0), STEEL, "paint", "Y", 36)
            for i in range(n):
                a = TAU * i / n
                d, e = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
                p, q = d * 1.4 + (0, y * 0.95, 0), d * (WHEEL_R - 1.5) + (0, y, 0)
                if i % 2 == 0:  # lattice arm in the plane of the wheel
                    for s in (-1, 1):
                        k.tube(np.array([p + e * 0.22 * s, q + e * 0.42 * s]), 0.085, WHITE, "paint", 5 if k.coarse else 7, False)
                    for j in range(0 if k.coarse else 15):
                        u, v = j / 15, (j + 1) / 15
                        s = 1 if j % 2 else -1
                        k.tube(np.array([p + (q - p) * u + e * (0.22 + 0.20 * u) * s, p + (q - p) * v - e * (0.22 + 0.20 * v) * s]), 0.045, WHITE, "paint", 4, False)
                else:
                    k.tube(np.array([p, q]), 0.050, STEEL, "steel", 4 if k.coarse else 6, False)
                b = a + TAU / n / 2  # web between the two rims
                for t0, t1 in ((a, b), (b, a + TAU / n)):
                    r0, r1 = (WHEEL_R - 0.09, WHEEL_R - 1.5) if t0 == a else (WHEEL_R - 1.5, WHEEL_R - 0.09)
                    k.tube(np.array([(r0 * math.cos(t0), y, r0 * math.sin(t0)), (r1 * math.cos(t1), y, r1 * math.sin(t1))]), 0.055, WHITE, "paint", 4 if k.coarse else 6, False)
        for i in range(n):  # one bar a gondola hangs from, the ties half way between: a gondola hangs free of them all the way round
            for a, r, w in ((TAU * i / n, WHEEL_R - 0.09, 0.075), (TAU * (i + 0.5) / n, WHEEL_R - 0.09, 0.055), (TAU * (i + 0.5) / n, WHEEL_R - 1.5, 0.055)):
                k.bar((r * math.cos(a), -1.55, r * math.sin(a)), (r * math.cos(a), 1.55, r * math.sin(a)), w, STEEL, "steel", 5 if k.coarse else 8)
        k.lathe([(-1.6, 0.62), (1.6, 0.62)], (0, 0, 0), WHITE, "paint", "Y", 24)
        # light: the arms by turns gold, rose and blue, a star between them, a ring at the rim
        for side in (-1, 1):
            y = side * 1.66
            for i in range(0, n, 2):
                a = TAU * i / n
                d = np.array((math.cos(a), 0, math.sin(a)))
                col = ("#ffcf6a", "#ff7c93", "#7cc7ff")[(i // 2) % 3]
                k.bulbs([d * r + (0, y, 0) for r in np.linspace(2.0, WHEEL_R - 1.7, 34)], 0.075, col)
                b = a + TAU / n
                tip, foot = np.array((13.5 * math.cos(b), y, 13.5 * math.sin(b))), d * 7.5 + (0, y, 0)
                nxt = np.array((7.5 * math.cos(a + 2 * TAU / n), y, 7.5 * math.sin(a + 2 * TAU / n)))
                k.bulbs(np.linspace(foot, tip, 12), 0.065, "#fff0cf")
                k.bulbs(np.linspace(tip, nxt, 12), 0.065, "#fff0cf")
            a = np.linspace(0, TAU, 193)
            k.bulbs(np.column_stack([(WHEEL_R - 0.35) * np.cos(a), np.full(193, y), (WHEEL_R - 0.35) * np.sin(a)]), 0.07, "#ffe2a0")
    k.twins(build)
    return k.done("fair_ferris_wheel", 0.6)


def fair_ferris_gondola():
    """Cabin of the great wheel, 2.4 m across and 2.9 m to its hanger: a fluted tub with a painted band, round bench, table wheel, rail, eight posts, a striped tin roof."""
    k = Ride(117)

    def build():
        s = 14 if k.coarse else 44
        k.lathe([(0.0, 0.001), (0.0, 0.62), (0.10, 0.86), (0.34, 1.05), (0.62, 1.13), (0.98, 1.16)], (0, 0, 0), WHITE, "paint", "Z", s)
        k.lathe([(0.98, 1.10), (0.62, 1.07), (0.34, 1.0), (0.16, 0.84), (0.14, 0.001)][::-1], (0, 0, 0), "#d8d2c2", "paint", "Z", s, True)
        k.lathe([(0.96, 1.10), (0.95, 1.19), (1.01, 1.20), (1.03, 1.14), (1.0, 1.09)], (0, 0, 0), GOLD, "cast", "Z", s)
        for i in range(12):  # red darts round the tub
            a = TAU * i / 12
            z = np.linspace(0.92, 0.36, 8)
            rad = np.interp(z, (0.34, 0.62, 0.98), (1.05, 1.13, 1.16)) + 0.012
            half = 0.21 * (z - 0.34) / 0.58
            V = np.stack([np.column_stack([rad * np.cos(a + half * u), rad * np.sin(a + half * u), z]) for u in np.linspace(-1, 1, 6)])
            k.sheet_(V, (RED, NAVY)[i % 2], "paint", (0, 0, 0.6))
        k.lathe([(0.42, 0.96), (0.46, 1.0), (0.52, 0.99), (0.53, 0.62), (0.49, 0.60)], (0, 0, 0), "#8d2b26", "leather", "Z", s)
        k.lathe([(0.12, 0.05), (0.80, 0.05)], (0, 0, 0), STEEL, "chrome", "Z", 10)
        k.lathe([(0.80, 0.30), (0.83, 0.33), (0.86, 0.30), (0.83, 0.27), (0.80, 0.30)], (0, 0, 0), STEEL, "chrome", "Z", 22)
        for i in range(8):
            a = TAU * i / 8 + 0.2
            k.bar((1.13 * math.cos(a), 1.13 * math.sin(a), 0.98), (1.10 * math.cos(a), 1.10 * math.sin(a), 2.12), 0.022, STEEL, "steel", 7)
        k.lathe([(1.36, 1.13), (1.38, 1.155), (1.40, 1.13), (1.38, 1.105), (1.36, 1.13)], (0, 0, 0), STEEL, "steel", "Z", s)
        k.cone_roof((0, 0), 1.32, 2.10, 2.62, 16, (RED, CREAM), 0.05, 0.16, "paint", scallops=1)
        k.lathe([(2.55, 0.14), (2.66, 0.12), (2.72, 0.06), (2.90, 0.05), (2.92, 0.001)], (0, 0, 0), GOLD, "cast", "Z", 12)
        k.bulbs([(1.30 * math.cos(b), 1.30 * math.sin(b), 2.13) for b in np.linspace(0, TAU, 17)], 0.035)
        k.bar((0, -1.5, 2.82), (0, 1.5, 2.82), 0.05, STEEL, "steel", 10)
    k.twins(build)
    return k.done("fair_ferris_gondola", 0.6)


# -- carousel ---------------------------------------------------------------------------------------------------------------
def horse(k):
    """A carved galloper, 1.55 m nose to tail, on its field: returns (v, f, normals, linear colours) of the wooden body for the near and for the far version."""
    legs = [[(0.40, 0.10, 0.05, 0.115), (0.62, 0.12, -0.08, 0.065), (0.72, 0.11, -0.30, 0.040), (0.60, 0.11, -0.47, 0.034), (0.55, 0.11, -0.53, 0.042)],
            [(0.38, -0.10, 0.05, 0.115), (0.58, -0.12, -0.16, 0.065), (0.52, -0.11, -0.38, 0.040), (0.36, -0.11, -0.44, 0.034), (0.29, -0.11, -0.42, 0.042)],
            [(-0.40, 0.11, 0.08, 0.150), (-0.52, 0.13, -0.14, 0.080), (-0.74, 0.12, -0.28, 0.044), (-0.90, 0.12, -0.44, 0.034), (-0.96, 0.12, -0.50, 0.042)],
            [(-0.40, -0.11, 0.08, 0.150), (-0.44, -0.13, -0.18, 0.080), (-0.62, -0.12, -0.38, 0.044), (-0.72, -0.12, -0.56, 0.034), (-0.77, -0.12, -0.62, 0.042)]]

    def field(P):
        F = folded(P)
        d = barrel(P, [(-0.62, 0.22, 0.05, 0.08), (-0.50, 0.29, -0.06, 0.175), (-0.2, 0.24, -0.13, 0.185), (0.15, 0.24, -0.14, 0.18), (0.42, 0.30, -0.08, 0.15), (0.56, 0.24, 0.05, 0.08)], 2.2)
        for q in legs:
            d = smin(d, limb_at(P, q), 0.07)
            hoof = np.array(q[-1][:3])
            d = smin(d, ell(P, hoof + (0.01, 0, -0.03), (0.055, 0.045, 0.045)), 0.02)
        d = smin(d, chain(P, [(0.38, 0, 0.16, 0.17), (0.56, 0, 0.42, 0.115), (0.62, 0, 0.62, 0.085)]), 0.10)
        d = smin(d, chain(P, [(0.62, 0, 0.66, 0.085), (0.76, 0, 0.60, 0.066), (0.90, 0, 0.50, 0.046), (0.94, 0, 0.465, 0.044)]), 0.04)
        d = smin(d, ell(F, (0.70, 0.032, 0.575), (0.09, 0.040, 0.075)), 0.03)
        mane = ell(P, (0.46, 0.0, 0.55), (0.16, 0.055, 0.30)) + 0.014 * np.sin(P[:, 2] * 38 + P[:, 0] * 22)
        d = smin(d, mane, 0.03)
        d = smin(d, chain(P, [(-0.60, 0, 0.20, 0.05), (-0.76, 0, 0.22, 0.075), (-0.92, 0, 0.05, 0.085), (-0.98, 0, -0.18, 0.05), (-1.04, 0, -0.30, 0.012)]) + 0.010 * np.sin(P[:, 2] * 45 + P[:, 0] * 30), 0.04)
        d = smin(d, ell(F, (0.60, 0.045, 0.755), (0.022, 0.014, 0.055)), 0.015)
        saddle = np.maximum(ell(P, (-0.02, 0, 0.16), (0.24, 0.215, 0.20)), -(P[:, 2] - 0.02))
        return smin(d, saddle, 0.012)
    return field


def fair_carousel():
    """Gallopers, 14 m across and 9.4 m high: 30 carved horses in three rows on twisted brass poles, two swan-necked benches, a mirrored drum, painted rounding boards with
    mirrors and bulbs, a striped top with a gilded crown. All of it turns."""
    k = Ride(119)
    R = 7.0
    field = horse(k)
    lo, hi = (-1.12, -0.28, -0.72), (1.04, 0.28, 0.86)
    models = [k.solid(field, lo, hi, 0.027, 0.55), k.solid(field, lo, hi, 0.075, 0.5)]
    from sculpt_kit import gradient
    coats = ("#e9e2d2", "#d9c9a8", "#6b4326", "#b9b4ac", "#2f2724", "#c08a4c")
    cloths = (RED, NAVY, TEAL, "#7c2a6b", "#1f6b3a", "#c46a1c")

    def tone(P, N, coat, cloth, seed):
        x, y, z = P.T
        saddle = (np.abs(x + 0.02) < 0.27) & (z > 0.015) & (z < 0.42)
        blanket = (np.abs(x + 0.02) < 0.20 + 0.0 * z) & (z > -0.02) & (np.abs(y) > 0.10)
        mane = ((x < 0.60 - 0.25 * (z - 0.6)) & (x > 0.28) & (z > 0.36) & (np.abs(y) < 0.06)) | (x < -0.66) & (z > -0.34)
        hoof = z < -0.42
        c = paint(coat, (GOLD, mane * 1.0), (cloth, blanket * 1.0), ("#7a2a20", saddle * (np.abs(x + 0.02) < 0.17) * (z > 0.10)))
        trim = np.exp(-(((np.abs(x + 0.02) - 0.20) / 0.018) ** 2)) * (z > -0.02) * (z < 0.32) * (np.abs(y) > 0.05)
        belt = np.exp(-(((x - 0.44 - 0.25 * (z - 0.1)) / 0.020) ** 2)) * (z < 0.36) * (z > -0.12)
        rein = np.exp(-(((x - 0.78 - 0.5 * (z - 0.6)) / 0.010) ** 2)) * (z > 0.45)
        eye = np.exp(-((np.hypot(x - 0.715, z - 0.625) / 0.016) ** 2)) * (np.abs(y) > 0.03)
        nose = ease((x - 0.90) / 0.03)
        c = paint(c, (GOLD, np.clip(trim + belt, 0, 1)), (RED, rein), ("#2a1d18", np.maximum(eye, 0.45 * nose)), ("#3a2c22", hoof * 1.0))
        return c * (0.92 + 0.12 * fbm(P, 9, seed))[:, None]

    def herd():
        s = models[1 if k.coarse else 0]
        g = gradient(field, s.v)
        i = 0
        for row, (r, n) in enumerate(((5.95, 12), (4.75, 10), (3.60, 8))):
            for j in range(n):
                a = TAU * (j + 0.5 * (row % 2)) / n
                if row == 0 and j in (0, 6):
                    continue
                rise = 0.18 * math.sin(i * 2.4)
                def one(i=i):
                    k.add(s.v * (1.05 - 0.08 * row), s.f, "#ffffff", "paint", g)
                    k.c[-1] = np.clip(tone(s.v, g, coats[(i * 5 + row) % 6], cloths[(i * 7 + row * 2) % 6], i), 0, 1)
                k.place(one, (r * math.cos(a), r * math.sin(a), 1.32 + rise), math.degrees(a) + 90)
                x, y = r * math.cos(a), r * math.sin(a)
                k.bar((x, y, 0.36), (x, y, 5.1), 0.024, "#c99a3a", "chrome", 5 if k.coarse else 9)
                if not k.coarse:  # the twist of the brass
                    t = np.linspace(0, 1, 60)
                    k.tube(np.column_stack([x + 0.026 * np.cos(t * 90), y + 0.026 * np.sin(t * 90), 1.9 + rise + t * 2.7]), 0.008, "#e3bb5c", "chrome", 4, False)
                i += 1

    def build():
        s = 24 if k.coarse else 96
        k.lathe([(0.05, 6.70), (0.34, 6.70), (0.36, 7.0), (0.42, 7.0), (0.42, 0.001)], (0, 0, 0), RED, "paint", "Z", s)
        k.lathe([(0.425, 7.0), (0.43, 0.001)], (0, 0, 0), "#8a6a48", "wood", "Z", s)
        k.lathe([(0.12, 6.72), (0.16, 6.76), (0.20, 6.72)], (0, 0, 0), GOLD, "cast", "Z", s)
        herd()
        # two benches with carved swans
        for a in (0.0, math.pi):
            def bench():
                for y in (-0.62, 0.62):
                    q = smooth_path(np.array([(-0.95, 0.05), (-0.98, 0.7), (-0.55, 0.98), (-0.1, 0.62), (0.45, 0.60), (0.80, 0.95), (0.95, 1.45), (1.12, 1.42), (1.08, 1.18), (1.02, 0.7), (0.85, 0.05)]), 3 if k.coarse else 7)
                    k.plate(q[::-1] if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) < 0 else q, 0.06, CREAM, "paint", front(0, y, 0.44))
                k.box((-0.35, 0, 0.86), (0.55, 1.2, 0.10), RED, "leather", 0.03)
                k.box((-0.62, 0, 1.22), (0.10, 1.2, 0.62), RED, "leather", 0.03)
                k.box((0, 0, 0.52), (1.8, 1.2, 0.08), GOLD, "paint", 0.01)
            k.place(bench, (5.9 * math.cos(a), 5.9 * math.sin(a), 0), math.degrees(a) + 90)
        # the drum: mirrors in gold frames under a cornice
        n = 12
        for i in range(n):
            a = TAU * (i + 0.5) / n
            def panel():
                w = 2 * 2.0 * math.tan(math.pi / n)
                k.box((0, 0, 2.70), (w, 0.08, 4.55), (CREAM, "#dfcfa8")[i % 2], "paint", 0.0)
                k.box((0, -0.05, 2.75), (w * 0.72, 0.04, 2.6), GOLD, "cast", 0.01)
                k.box((0, -0.075, 2.75), (w * 0.60, 0.02, 2.45), "#aebfc6", "chrome", 0.004)
                k.box((0, -0.05, 0.95), (w * 0.78, 0.05, 0.75), (RED, NAVY, TEAL)[i % 3], "paint", 0.02)
                if not k.coarse:
                    gilt(k, (0, -0.09, 4.42), 0.24, 1.5, 1 if i % 2 else -1, 0.03)
                    k.bulbs([(sx * w * 0.42, -0.08, z) for sx in (-1, 1) for z in np.linspace(1.5, 4.0, 9)], 0.032)
            k.place(panel, (2.0 * math.cos(a), 2.0 * math.sin(a), 0), math.degrees(a) + 90)
        # ceiling, sweeps, rounding boards
        k.sheet_(np.stack([np.stack([r * np.cos(np.linspace(0, TAU, s + 1)), r * np.sin(np.linspace(0, TAU, s + 1)), np.full(s + 1, z)], -1) for r, z in ((2.0, 5.45), (4.4, 5.25), (6.75, 5.0))]), "#d9b98a", "cloth", ("to", (0, 0, -1)))
        for i in range(24):
            a = TAU * i / 24
            k.bar((1.9 * math.cos(a), 1.9 * math.sin(a), 5.28), (6.8 * math.cos(a), 6.8 * math.sin(a), 4.95), 0.05, "#8a3a24", "paint", 4 if k.coarse else 6)
            if i % 3 == 0:
                k.bulbs([((2.2 + 4.4 * t) * math.cos(a), (2.2 + 4.4 * t) * math.sin(a), 5.20 - 0.30 * t) for t in np.linspace(0, 1, 9)], 0.04)
        n = 16
        for i in range(n):
            a = TAU * (i + 0.5) / n
            def board():
                w = 2 * 7.0 * math.tan(math.pi / n)
                x = np.linspace(-w / 2, w / 2, 5 if k.coarse else 21)
                u = x / (w / 2)
                hi_ = 6.25 + 0.42 * np.cos(u * math.pi / 2) ** 0.6 + 0.10 * np.cos(u * math.pi * 1.5)
                lo_ = 4.92 - 0.12 * np.abs(np.cos(u * math.pi * 1.5))
                lean = lambda t: -0.22 * t
                for y0, w_ in ((0.0, -1), (0.07, 1)):
                    V = np.stack([np.stack([x, np.full(len(x), y0) + lean(t), lo_ + (hi_ - lo_) * t], -1) for t in np.linspace(0, 1, 4)])
                    k.sheet_(V, (RED, "#e7d6ae")[i % 2] if w_ < 0 else "#6d5a42", "paint", ("to", (0, w_, 0)))
                k.tube(np.stack([x, np.full(len(x), lean(1.0) + 0.03), hi_], -1), 0.055, GOLD, "cast", 4 if k.coarse else 8)
                k.tube(np.stack([x, np.full(len(x), 0.03), lo_], -1), 0.045, GOLD, "cast", 4 if k.coarse else 8)
                k.lathe([(-0.06, 0.001), (-0.055, 0.40), (0.0, 0.43)], (0, -0.12, 5.62), "#b9c8cf" if i % 2 else (TEAL, NAVY)[i // 2 % 2], "chrome" if i % 2 else "paint", "Y", 10 if k.coarse else 28)
                k.lathe([(-0.09, 0.42), (-0.10, 0.47), (-0.05, 0.50), (0.02, 0.46)], (0, -0.12, 5.62), GOLD, "cast", "Y", 10 if k.coarse else 28)
                if not k.coarse:
                    for sx in (-1, 1):
                        gilt(k, (0.92 * sx, -0.13, 5.62), 0.30, 1.5, sx, 0.04)
                k.box((w / 2, -0.08, 5.6), (0.14, 0.14, 1.6), GOLD, "cast", 0.02)
            k.place(board, (7.0 * math.cos(a), 7.0 * math.sin(a), 0), math.degrees(a) + 90)
        for z, r, m in ((4.86, 7.08, 128), (6.42, 7.24, 112)):
            a = np.linspace(0, TAU, m + 1)
            k.bulbs(np.column_stack([r * np.cos(a), r * np.sin(a), np.full(m + 1, z)]), 0.05)
        k.cone_roof((0, 0), 7.05, 6.30, 8.55, 24, (RED, CREAM), 0.10, lip=0.09)
        k.lathe([(8.42, 0.72), (8.50, 0.80), (8.75, 0.62), (8.90, 0.30), (9.10, 0.24), (9.25, 0.12), (9.40, 0.001)], (0, 0, 0), GOLD, "cast", "Z", 24)
    k.twins(build)
    return k.done("fair_carousel", 1.2)


# -- roller coaster ---------------------------------------------------------------------------------------------------------
def coaster_line(step=0.75):
    """The rails' middle, its tangent, its left and its up, every `step` metres: the points of `engine/coaster-track.ts`, the same spline, the same lean."""
    text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../apps/web/src/engine/coaster-track.ts"), encoding="utf-8").read()
    body = text[text.index("COASTER_TRACK"):]
    body = body[body.index("= [") : body.index("];")]
    p = np.array([[float(v) for v in m] for m in re.findall(r"\[(-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]", body)])
    bank = float(re.search(r"COASTER_BANK = ([\d.]+)", text).group(1))
    a, b, c, d = np.roll(p, 1, 0), p, np.roll(p, -1, 0), np.roll(p, -2, 0)
    t = (np.arange(24) / 24)[None, :, None]
    q = (0.5 * (2 * b[:, None] + (c - a)[:, None] * t + (2 * a - 5 * b + 4 * c - d)[:, None] * t**2 + (3 * b - a - 3 * c + d)[:, None] * t**3)).reshape(-1, 3)
    q = np.vstack([q, q[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = int(s[-1] / step)
    at = lambda u: np.stack([np.interp(np.mod(u, s[-1]), s, q[:, i]) for i in range(3)], -1)
    u = np.arange(n + 1) * s[-1] / n
    lo, mid, hi = at(u - 1.2), at(u), at(u + 1.2)
    tan = unit(hi - lo)
    h0, h1 = np.arctan2(*(mid - lo)[:, 1::-1].T), np.arctan2(*(hi - mid)[:, 1::-1].T)
    roll = np.arctan(bank * np.arctan2(np.sin(h1 - h0), np.cos(h1 - h0)) / 1.2)[:, None]
    left = unit(np.cross(UP, tan))
    up = np.cross(tan, left)
    return mid, tan, left * np.cos(roll) - up * np.sin(roll), up * np.cos(roll) + left * np.sin(roll)


def fair_coaster():
    """Steel family coaster on a pad of 62 x 36 m: a chain lift to 19 m, a drop, a hill, two bends; tube rails on a spine, ties, columns with braces, a station with a
    striped roof, steps, a fence, a workshop door."""
    k = Ride(121)
    P, T, L, U = coaster_line()

    def build():
        k.box((0, 0, 0.03), (62.0, 36.0, 0.06), "#857f73", "stone", 0)
        e = 3 if k.coarse else 1
        q, l, u = P[::e], L[::e], U[::e]
        if not np.allclose(q[-1], P[-1]):
            q, l, u = np.vstack([q, P[-1:]]), np.vstack([l, L[-1:]]), np.vstack([u, U[-1:]])
        for s in (-1, 1):
            k.tube(q + l * 0.50 * s, 0.055, "#e2b128", "paint", 5 if k.coarse else 9, False)
        k.tube(q - u * 0.42, 0.13, "#b3261e", "paint", 5 if k.coarse else 12, False)
        for i in range(0, len(P) - 1, 4 if k.coarse else 1):  # ties
            a, b, c = P[i] + L[i] * 0.50, P[i] - L[i] * 0.50, P[i] - U[i] * 0.42
            for x, y in ((a, c), (b, c)) + (() if k.coarse else ((a, b),)):
                k.tube(np.array([x, y]), 0.030, "#b3261e", "paint", 4 if k.coarse else 6, False)
        # the chain and its catwalk up the lift
        lift = (P[:, 1] > 9.5) & (P[:, 2] > 4.6) & (P[:, 2] < 19.3) & (P[:, 0] > -15)
        w = np.where(lift)[0]
        k.tube(P[w] - U[w] * 0.06, 0.025, "#3a3c3e", "steel", 4, False)
        if not k.coarse:
            for i in w[::1]:
                k.box(P[i] + L[i] * -0.95 - (0, 0, 0.10), (0.72, 0.52, 0.035), "#8f979c", "steel", 0, ("Z", math.degrees(math.atan2(T[i][1], T[i][0]))))
            k.tube(P[w] - L[w] * 1.22 + UP * 0.95, 0.02, STEEL, "steel", 6, False)
            for i in w[::3]:
                k.bar(P[i] - L[i] * 1.22 - UP * 0.1, P[i] - L[i] * 1.22 + UP * 0.95, 0.016, STEEL, "steel", 5)
        # columns: one each 6.5 m, not through another piece of the line
        done = []
        for i in range(4, len(P) - 1, 9):
            foot = P[i] - U[i] * 0.55
            way = P[:, :2] - foot[:2]
            near = np.hypot(*way.T) < 1.5
            if (P[near, 2] < foot[2] - 1.2).any() or foot[2] < 0.7 or (P[i][1] < -12.5 and 0 < P[i][0] < 18):
                continue
            done.append(foot)
            r = 0.10 + 0.007 * foot[2]
            k.lathe([(0.06, r), (foot[2], r)], (foot[0], foot[1], 0), WHITE, "paint", "Z", 7 if k.coarse else 14)
            k.box((foot[0], foot[1], 0.16), (0.9, 0.9, 0.22), "#77756f", "stone", 0.02)
            if foot[2] > 6.5:  # a leaning leg on the outside of the tall ones
                out = L[i][:2] * (1 if P[i] @ np.append(L[i][:2], 0) > 0 else -1)
                b = np.array((*(foot[:2] + out / max(np.hypot(*out), 1e-6) * foot[2] * 0.20), 0.06))
                b[:2] = np.clip(b[:2], (-30.2, -17.2), (30.2, 17.2))
                k.tube(np.array([foot - UP * 0.5, b]), r * 0.8, WHITE, "paint", 6 if k.coarse else 11, False)
                for z in np.arange(3.0, foot[2] - 1.5, 3.2):
                    f = 1 - z / foot[2]
                    k.bar((foot[0], foot[1], z), foot * (1 - f) + b * f + UP * (z - (foot[2] * (1 - f) + 0.06 * f)), 0.05, WHITE, "paint", 5 if k.coarse else 8)
        tall = [d for d in done if d[2] > 6.5]
        for a, b in zip(tall[:-1], tall[1:]):  # wind ties between neighbours
            if np.hypot(*(a - b)[:2]) < 9:
                k.bar((*a[:2], 1.0), (*b[:2], b[2] * 0.55), 0.035, WHITE, "paint", 4 if k.coarse else 7)
                k.bar((*b[:2], 1.0), (*a[:2], a[2] * 0.55), 0.035, WHITE, "paint", 4 if k.coarse else 7)
        # the station
        k.box((9.0, -12.15, 1.10), (13.0, 2.2, 0.16), "#75604a", "wood", 0.01)
        k.box((9.0, -15.85, 1.10), (13.0, 2.2, 0.16), "#75604a", "wood", 0.01)
        for y in (-13.22, -14.78, -11.08, -16.92):
            k.block(2.5, 15.5, y - 0.03, y + 0.03, 0.06, 1.03, NAVY, "paint")
        for x in np.arange(3.0, 15.4, 3.0):
            for y in (-11.4, -16.6):
                k.box((x, y, 2.9), (0.16, 0.16, 3.5), CREAM, "paint", 0.02)
        x = np.linspace(2.0, 16.0, 29)
        a = np.linspace(0, math.pi, 5 if k.coarse else 13)
        for i in range(28):
            V = np.stack([np.stack([np.full(len(a), v), -14.0 - 3.3 * np.cos(a), 4.65 + 1.15 * np.sin(a) ** 0.8], -1) for v in x[i : i + 2]])
            k.sheet_(V, (RED, CREAM)[i // 2 % 2], "cloth", ("to", (0, 0, 1)), both=0.0 if k.coarse else 0.03)
        k.box((9.0, -17.32, 5.0), (8.4, 0.12, 1.05), NAVY, "paint", 0.02)
        k.text("CRESCENDO", 9.0, -17.385, 4.68, 0.66, "#f0c34a", "paint", 0.06)
        k.bulbs([(9.0 + dx, -17.40, 5.0 + dz) for dz in (-0.45, 0.45) for dx in np.linspace(-4.05, 4.05, 33)], 0.045)
        for y, w_ in ((-11.12, 1), (-16.88, -1)):
            k.place(lambda y=y: k.fence([(4.6, y, 0), (15.4, y, 0)]), (0, 0, 1.18))
        for i in range(6):
            k.box((2.35 - 0.28 * i, -15.85, 1.02 - 0.17 * i), (0.30, 2.0, 0.05), "#8a7358", "wood", 0.005)
            k.box((15.65 + 0.28 * i, -12.15, 1.02 - 0.17 * i), (0.30, 2.0, 0.05), "#8a7358", "wood", 0.005)
        k.booth(-3.4, -15.6, 2.2, 1.9, 0, NAVY, (NAVY, CREAM))
        k.fence([(-1.8, -17.6, 0), (-1.0, -17.6, 0)])
        k.fence([(-5.0, -17.6, 0), (-30.6, -17.6, 0), (-30.6, 17.6, 0), (30.6, 17.6, 0), (30.6, -17.6, 0), (17.6, -17.6, 0)], gap=0.18)
        for x, y, r in ((-24, -13.5, 0.9), (-19, -14.5, 0.7), (26, -14, 0.9), (-12, 10, 0.8), (3, 1, 0.7), (-20, 4, 0.8), (12, 2, 0.8), (24, 15.5, 0.8), (-27, 14, 0.9), (9, 11, 0.8)):
            if k.coarse:
                k.lathe([(0, r * 0.8), (r * 0.6, r), (r * 1.2, r * 0.5), (r * 1.4, 0.001)], (x, y, 0), "#46602c", "leaf", "Z", 7)
            else:
                k.shrub(x, y, 0.05, r, r * 1.5)
    k.twins(build)
    return k.done("fair_coaster", 1.0)


def fair_coaster_car():
    """One car of the coaster, 2.3 x 1.35 m, its middle over the rails at 0: a moulded tub with a wing, two benches of two, headrests, lap bars, wheels round the rails."""
    k = Ride(123)

    def outer(P):
        F = folded(P)
        d = barrel(P, [(-1.12, 0.62, 0.22, 0.42), (-1.02, 1.02, 0.12, 0.60), (-0.45, 0.80, 0.08, 0.66), (0.15, 0.74, 0.08, 0.67), (0.75, 0.86, 0.10, 0.60), (1.05, 0.66, 0.18, 0.44), (1.16, 0.48, 0.28, 0.22)], 3.2)
        return smin(d, ell(F, (-0.75, 0.62, 0.62), (0.42, 0.10, 0.20)), 0.10)

    def tub(P):
        hole = barrel(P, [(-0.98, 1.6, 0.30, 0.40), (-0.88, 1.6, 0.24, 0.53), (0.55, 1.6, 0.22, 0.53), (0.68, 1.6, 0.30, 0.42)], 4.0)
        return smax(outer(P), -hole, 0.03)

    def tone(P, N):
        x, z = P[:, 0], P[:, 2]
        side = np.abs(N[:, 1]) > 0.3
        flash = ease((0.085 - np.abs(z - 0.42 - 0.16 * np.sin(x * 2.6 + 0.4))) / 0.02) * side
        c = paint("#1c4f9c", ("#f0c34a", flash), ("#b3261e", (z < 0.26 + 0.05 * np.sin(x * 2.6)) * side * 1.0), ("#23262a", ((np.abs(P[:, 1]) < 0.52) & (x > -0.97) & (x < 0.66) & (z < 0.70) & (N[:, 2] > -0.5) & (outer(P) < -0.02)) * 1.0))
        return c
    for step, rank in ((0.019, 2), (0.09, 3)):
        k.put(k.solid(tub, (-1.25, -0.8, 0.0), (1.25, 0.8, 1.15), step, 0.5 if rank == 2 else 0.6), "#1c4f9c", "paint", ("#1c4f9c", "paint"), rank=rank, tint=tone, tol=9)

    def rest():
        for x in (-0.72, 0.05):
            for y in (-0.26, 0.26):
                k.box((x + 0.18, y, 0.40), (0.44, 0.46, 0.14), "#8d2b26", "leather", 0.05)
                k.box((x - 0.08, y, 0.72), (0.12, 0.44, 0.62), "#8d2b26", "leather", 0.05, ("Y", -10))
                k.box((x - 0.15, y, 1.10), (0.10, 0.28, 0.20), "#23262a", "leather", 0.04, ("Y", -10))
            k.tube(smooth_path(np.array([(x + 0.52, -0.56, 0.50), (x + 0.46, -0.50, 0.74), (x + 0.36, 0, 0.78), (x + 0.46, 0.50, 0.74), (x + 0.52, 0.56, 0.50)]), 5), 0.028, "#e6b833", "paint", 9)
        for x in (-0.78, 0.78):
            k.box((x, 0, 0.02), (0.18, 1.16, 0.10), IRON, "steel", 0.02)
            for s in (-1, 1):
                k.lathe([(-0.035, 0.085), (-0.03, 0.10), (0.03, 0.10), (0.035, 0.085), (0.036, 0.001)] if s > 0 else [(-0.036, 0.001), (-0.035, 0.085), (-0.03, 0.10), (0.03, 0.10), (0.035, 0.085)], (x, 0.50 * s, 0.155), "#22262a", "rubber", "Y", 16)
                k.lathe([(-0.03, 0.06), (0.03, 0.06), (0.031, 0.001)], (x, 0.60 * s, 0.0), "#22262a", "rubber", "Z", 12)
                k.lathe([(-0.03, 0.055), (0.03, 0.055), (0.031, 0.001)], (x, 0.50 * s, -0.11), "#22262a", "rubber", "Y", 12)
        k.bar((-1.32, 0, 0.18), (1.24, 0, 0.18), 0.03, IRON, "steel", 8)
        for s in (-1, 1):
            k.dome((1.09, 0.24 * s, 0.50), (0.05, 0.07, 0.07), "#ffe7b0", "lamp", 12, 5, (1, 0, 0.15))
    k.twins(rest)
    return k.done("fair_coaster_car", 0.4)


# -- drop tower -------------------------------------------------------------------------------------------------------------
def fair_drop_tower():
    """Free-fall tower, 46 m: a square mast of lattice 1.9 m wide in white and red bands, guide rails, a round platform with steps, a crown of lamps with its cable wheels, letters
    down the front."""
    k = Ride(125)
    top = 42.0

    def build():
        n = 21
        for i in range(n):
            z0, z1 = 1.0 + (top - 1.0) * i / n, 1.0 + (top - 1.0) * (i + 1) / n
            k.truss((0, 0, z0), (0, 0, z1), 1.62, 2, (WHITE, RED)[i // 3 % 2], 0.095, 0.045, up=(0, 1, 0))
        for a in range(4):
            b = math.radians(90 * a)
            c, s = math.cos(b), math.sin(b)
            k.box((0.98 * c, 0.98 * s, (top + 1) / 2), (0.14, 0.14, top - 1), "#8d9499", "steel", 0.0, ("Z", 90 * a))
        k.lathe([(0.0, 4.25), (0.55, 4.25), (0.60, 4.32), (0.68, 4.32), (0.70, 0.001)], (0, 0, 0), NAVY, "paint", "Z", 20 if k.coarse else 64)
        k.lathe([(0.69, 4.30), (0.705, 2.0)], (0, 0, 0), "#6e5a44", "wood", "Z", 20 if k.coarse else 64)
        k.lathe([(0.70, 1.9), (1.25, 1.75), (1.28, 0.001)], (0, 0, 0), RED, "paint", "Z", 12 if k.coarse else 32)
        for i in range(24):
            a = TAU * i / 24
            k.box((4.27 * math.cos(a), 4.27 * math.sin(a), 0.28), (0.04, 0.34, 0.34), GOLD if i % 2 else CREAM, "paint", 0.01, ("Z", math.degrees(a)))
        a = np.linspace(-TAU * 0.25 + 0.36, TAU * 0.75 - 0.36, 13 if k.coarse else 49)
        k.place(lambda: k.fence(np.column_stack([4.2 * np.cos(a), 4.2 * np.sin(a), np.zeros(len(a))])), (0, 0, 0.70))
        for i in range(4):
            k.box((0, -4.38 - 0.28 * i, 0.60 - 0.15 * i), (2.5, 0.30, 0.06), "#7b6750", "wood", 0.006)
        # the crown
        s = 16 if k.coarse else 48
        k.lathe([(top, 1.45), (top + 0.12, 1.75), (top + 1.5, 2.35), (top + 1.62, 2.40), (top + 1.74, 2.30), (top + 1.78, 0.001)], (0, 0, 0), NAVY, "paint", "Z", s)
        k.lathe([(top - 0.02, 0.001), (top, 1.45)], (0, 0, 0), "#2a2f33", "paint", "Z", s)
        for r, z, m in ((1.80, top + 0.18, 30), (2.10, top + 0.86, 36), (2.44, top + 1.62, 42)):
            b = np.linspace(0, TAU, m + 1)
            k.bulbs(np.column_stack([r * np.cos(b), r * np.sin(b), np.full(m + 1, z)]), 0.075, ("#ffd48a", "#ff7c93", "#7cc7ff")[int(m / 6) % 3])
        for sx in (-1, 1):
            k.lathe([(-0.08, 0.62), (-0.05, 0.56), (0.05, 0.56), (0.08, 0.62), (0.08, 0.001)] if sx > 0 else [(-0.08, 0.001), (-0.08, 0.62), (-0.05, 0.56), (0.05, 0.56), (0.08, 0.62)], (0, 0.55 * sx, top + 2.3), "#8d9499", "steel", "Y", 24)
            k.box((0, 0.55 * sx + 0.2 * sx, top + 2.0), (0.3, 0.06, 1.0), IRON, "steel", 0.01)
        k.flag((0, 0, top + 1.8), 2.6, 1.8, RED, 0.035)
        for sx in (-1, 1):  # cables
            k.bar((0.62 * sx, 0.2, 1.3), (0.62 * sx, 0.2, top), 0.018, "#3a3c3e", "steel", 4)
        for q, ch in enumerate("GLISSANDO"):  # one under another down the front
            z = 37.2 - q * 2.15
            k.box((0, -1.02, z + 0.62), (1.5, 0.08, 1.9), NAVY, "paint", 0.02)
            k.text(ch, 0, -1.07, z, 1.25, "#f0c34a", "paint", 0.07)
            k.bulbs([(0.68 * sx, -1.08, z + d) for sx in (-1, 1) for d in (-0.15, 0.35, 0.85, 1.35)], 0.05)
        k.booth(4.3, -4.0, 2.0, 1.7, 0, RED, (RED, CREAM))
        k.box((0, 0, 0.02), (12.0, 12.0, 0.04), "#8b867c", "stone", 0)
    k.twins(build)
    return k.done("fair_drop_tower", 1.0)


def fair_drop_seats():
    """The carriage that climbs and falls, 5.6 m across: a square steel frame on rollers round the mast, sixteen seats back to it with shoulder bars, foot room below."""
    k = Ride(127)

    def build():
        for z in (0.85, 2.05):
            q = np.array([(-1.42, -1.42, z), (1.42, -1.42, z), (1.42, 1.42, z), (-1.42, 1.42, z), (-1.42, -1.42, z)])
            for a, b in zip(q[:-1], q[1:]):
                k.box((a + b) / 2, (abs(b - a)[0] + 0.22, abs(b - a)[1] + 0.22, 0.24), NAVY, "paint", 0.02)
        for sx in (-1, 1):
            for sy in (-1, 1):
                k.box((1.42 * sx, 1.42 * sy, 1.45), (0.24, 0.24, 1.4), NAVY, "paint", 0.02)
                for z in (0.95, 1.95):
                    k.lathe([(-0.05, 0.13), (0.05, 0.13), (0.051, 0.001)], (1.12 * sx, 1.12 * sy, z), "#22262a", "rubber", "Z", 12)
        for side in range(4):
            def row():
                k.box((0, -1.62, 1.55), (3.25, 0.10, 1.35), RED, "paint", 0.03)
                k.box((0, -1.685, 2.12), (3.25, 0.05, 0.14), GOLD, "paint", 0.01)
                k.bulbs([(x, -1.73, 2.12) for x in np.linspace(-1.5, 1.5, 13)], 0.04)
                for x in (-1.14, -0.38, 0.38, 1.14):
                    k.box((x, -1.98, 0.72), (0.50, 0.50, 0.14), "#23262a", "leather", 0.05, ("X", 6))
                    k.box((x, -1.76, 1.18), (0.48, 0.14, 0.95), "#23262a", "leather", 0.05, ("X", 5))
                    k.box((x, -1.76, 1.78), (0.28, 0.13, 0.26), "#23262a", "leather", 0.05)
                    for s in (-1, 1):
                        k.tube(smooth_path(np.array([(x + 0.15 * s, -1.74, 1.98), (x + 0.16 * s, -2.02, 1.86), (x + 0.15 * s, -2.12, 1.45), (x + 0.12 * s, -2.10, 1.02)]), 5), 0.055, "#e6b833", "leather", 5 if k.coarse else 10)
                    k.bar((x - 0.13, -2.12, 1.12), (x + 0.13, -2.12, 1.12), 0.035, "#e6b833", "leather", 6)
                    k.box((x, -2.22, 0.42), (0.42, 0.05, 0.5), "#4a4f54", "paint", 0.015)
            k.place(row, (0, 0, 0), 90 * side)
        k.lathe([(0, 0.001), (0.0, 0.03)], (0, 0, 0.0), IRON, "steel", "Z", 3)
    k.twins(build)
    return k.done("fair_drop_seats", 0.5)


# -- big top ----------------------------------------------------------------------------------------------------------------
def fair_big_top():
    """Circus tent, 36 x 28 m, 14.5 m to the flags: striped canvas slung between two king poles and a ring of side poles, scalloped valance, walls that belly between their
    poles, guy ropes on stakes, a lit entrance under its own awning."""
    k = Ride(129)
    RX, RY, KING, HIGH, EAVE = 15.2, 11.2, 4.6, 11.6, 4.3

    def build():
        n, per = 40, 2 if k.coarse else 5
        a = np.linspace(0, TAU, n * per + 1) + TAU / n / 2
        t = np.linspace(0, 1, 7 if k.coarse else 21)[:, None]
        # each line runs from the eaves to the nearest point of the ridge between the king poles
        ex, ey = RX * np.cos(a), RY * np.sin(a)
        rx = np.clip(ex, -KING, KING)
        ridge = HIGH - 1.7 * (1 - (rx / KING) ** 2)  # the canvas hangs between the poles
        slack = 0.055 * np.abs(np.sin((a - TAU / n / 2) * n / 2)) ** 0.8
        hang = np.sin(math.pi * t) * 0.115 * (1 - 0.3 * t)
        V = np.stack([ex + (rx - ex) * t, ey * (1 - t) + 0.0 * t, EAVE + (ridge - EAVE) * (t - hang) - slack * (1 - t) * 6 * 0.35], -1)
        for i in range(n):
            q = slice(i * per, (i + 1) * per + 1)
            c = np.broadcast_to(srgb((RED, CREAM)[i % 2]), V[:, q].shape) * (0.86 + 0.16 * t)[..., None]
            k.sheet_(V[:, q], c, "cloth", ("to", (0, 0, 1)), both=0.0 if k.coarse else 0.03)
            b = a[q]
            m = np.linspace(0, 1, len(b))
            low = 0.75 * (0.6 + 0.4 * np.sin(m * math.pi))
            top = V[0, q]
            k.sheet_(np.stack([top * (1.003, 1.003, 1) - UP * (low * h)[:, None] for h in (0, 0.5, 1)]), (CREAM, RED)[i % 2], "cloth", (0, 0, EAVE), both=0.0 if k.coarse else 0.012)
            mid = (b[0] + b[-1]) / 2
            if abs(math.sin(mid) + 1) < 0.045:  # the way in
                continue
            belly = 1 + 0.012 * np.sin(m * math.pi)
            wall = np.stack([np.stack([(RX - 0.55) * np.cos(b) * (belly + 0.012 * h), (RY - 0.55) * np.sin(b) * (belly + 0.012 * h), EAVE * 0.98 * (1 - h) - 0.0 * m], -1) for h in (0, 0.25, 0.5, 0.75, 1)])
            k.sheet_(wall, ("#a8251e", "#e6d8ba")[i % 2], "cloth", (0, 0, 2), both=0.0 if k.coarse else 0.012)
            p = np.array((RX * math.cos(b[0]), RY * math.sin(b[0]), 0))
            k.bar(p * (0.985, 0.985, 1), p * (0.985, 0.985, 1) + UP * (EAVE + 0.5), 0.045, "#c9b48a", "wood", 4 if k.coarse else 8)
            stake = p * (1.165, 1.21, 1)
            k.bar(p + UP * (EAVE + 0.02), stake + UP * 0.25, 0.014, "#d8ccb0", "cloth", 3 if k.coarse else 5)
            k.bar(stake - UP * 0.0, stake * (1.012, 1.012, 1) + UP * 0.42, 0.030, IRON, "steel", 4 if k.coarse else 6)
        for s in (-1, 1):
            k.tube(np.array([(KING * s, 0, 0), (KING * s, 0, 7), (KING * s, 0, HIGH + 1.0)]), 0.16, "#c9b48a", "wood", 6 if k.coarse else 14)
            k.lathe([(HIGH - 0.45, 0.95), (HIGH - 0.05, 0.42), (HIGH + 0.25, 0.22), (HIGH + 0.3, 0.17)], (KING * s, 0, 0), GOLD, "cloth", "Z", 10 if k.coarse else 26)
            k.flag((KING * s, 0, HIGH + 0.9), 2.0, 1.7, (GOLD, TEAL)[s > 0], 0.04)
        for s0 in (-1, 1):  # bunting and lamps down the slopes
            for b in np.linspace(0, TAU, 9)[:-1] + 0.3:
                end = np.array((RX * math.cos(b), RY * math.sin(b), EAVE + 0.3))
                if end[0] * s0 < -2:
                    continue
                start = np.array((KING * s0, 0, HIGH + 0.75))
                u = np.linspace(0, 1, 26)[:, None]
                k.bulbs(start + (end - start) * u - UP * 0.35 * np.sin(math.pi * u), 0.06)
        # the entrance: a porch of two striped posts, a painted board, steps of light
        for s in (-1, 1):
            for z in range(9):
                k.lathe([(z * 0.42, 0.13), ((z + 1) * 0.42, 0.13)], (2.35 * s, -13.6, 0), (RED, CREAM)[z % 2], "paint", "Z", 7 if k.coarse else 16)
            k.lathe([(3.78, 0.13), (3.86, 0.20), (4.02, 0.22), (4.18, 0.14), (4.24, 0.001)], (2.35 * s, -13.6, 0), GOLD, "cast", "Z", 12)
        x = np.linspace(-2.45, 2.45, 15)
        for i in range(14):
            V = np.stack([np.stack([x[i : i + 2], np.full(2, y), np.full(2, 3.55 + 0.75 * h - 0.18 * math.sin(math.pi * h))], -1) for y, h in ((-13.75, 0), (-12.6, 0.4), (-11.2, 0.8), (-10.6, 1))])
            k.sheet_(V, (RED, CREAM)[i % 2], "cloth", ("to", (0, 0, 1)), both=0.0 if k.coarse else 0.02)
        w = np.linspace(-2.9, 2.9, 9 if k.coarse else 31)
        hi_ = 5.0 + 0.75 * np.cos(w / 2.9 * math.pi / 2)
        for y, d in ((-13.86, -1), (-13.72, 1)):
            k.sheet_(np.stack([np.stack([w, np.full(len(w), y), 3.65 + (hi_ - 3.65) * h], -1) for h in (0, 0.5, 1)]), NAVY, "paint", ("to", (0, d, 0)))
        k.tube(np.stack([w, np.full(len(w), -13.79), hi_], -1), 0.08, GOLD, "cast", 5 if k.coarse else 9)
        k.tube(np.stack([w, np.full(len(w), -13.79), np.full(len(w), 3.65)], -1), 0.08, GOLD, "cast", 5 if k.coarse else 9)
        k.text("CIRCO SONORO", 0, -13.87, 4.16, 0.50, "#f0c34a", "paint", 0.06)
        k.bulbs(np.stack([w, np.full(len(w), -13.92), hi_ - 0.16], -1), 0.05)
        k.bulbs(np.stack([w, np.full(len(w), -13.92), np.full(len(w), 3.80)], -1), 0.05)
        if not k.coarse:  # benches and the ring seen through the door
            k.lathe([(0, 5.6), (0.42, 5.6), (0.42, 5.2), (0, 5.2)], (0, 0, 0), RED, "paint", "Z", 48)
        k.box((0, 0, 0.015), (36.0, 28.0, 0.03), "#9b8a68", "stone", 0)
        k.box((0, -12.2, 0.04), (3.4, 3.4, 0.03), "#a5261f", "cloth", 0)
    k.twins(build)
    return k.done("fair_big_top", 2.0)


def fair_paving():
    """The alleys of the funfair in one piece, 212 x 96 m: pale rolled gravel between brick edges, worn where people walk, 14 cm over the lawn. Middle = (0, 48.3) of `funfairLayout`."""
    k = Ride(131)
    lanes = [((0, 0.3), (0, 96.3), 5.0), ((-106, 17), (106, 17), 3.6), ((-92, 17), (-92, 27), 3.2), ((-60, 55), (58, 55), 3.4), ((88, 17), (88, 43), 3.2), ((24, 55), (24, 69), 3.0), ((-34, 55), (-34, 61), 4.5), ((24, 17), (24, 28), 2.6)]
    discs = [((0, 24), 13.5), ((24, 34), 10.5), ((24, 74), 9.5), ((0, 55), 9.0), ((-92, 24), 7.0)]

    def field(P):
        d = np.full(len(P), 99.0)
        for a, b, w in lanes:
            a, b = np.array(a, float), np.array(b, float)
            e = unit(b - a)
            q = P - (a + b) / 2
            u, v = np.abs(q @ e) - np.linalg.norm(b - a) / 2, np.abs(q @ np.array((-e[1], e[0]))) - w
            d = smin(d, np.where((u > 0) & (v > 0), np.hypot(u, v), np.maximum(u, v)), 1.6)
        for c, r in discs:
            d = smin(d, np.hypot(*(P - c).T) - r, 1.6)
        return np.maximum(d, np.maximum(np.abs(P[:, 0]) - 106, np.abs(P[:, 1] - 48.3) - 48.0))

    def build():
        step = 4.0 if k.coarse else 1.0
        x, y = np.arange(-108, 108.1, step), np.arange(-1.7, 98.4, step)
        X, Y = np.meshgrid(x, y, indexing="ij")
        P = np.column_stack([X.ravel(), Y.ravel()])
        d = field(P)
        for _ in range(3):  # the edge of the cells goes to the edge of the alley
            near = np.abs(d) < step * 0.75
            g = np.column_stack([field(P[near] + (0.05, 0)) - field(P[near] - (0.05, 0)), field(P[near] + (0, 0.05)) - field(P[near] - (0, 0.05))]) / 0.1
            P[near] -= g / np.maximum(np.linalg.norm(g, axis=1), 0.3)[:, None] * d[near][:, None]
            d[near] = field(P[near])
        n = len(y)
        i, j = np.meshgrid(np.arange(len(x) - 1), np.arange(n - 1), indexing="ij")
        f = np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1], -1).reshape(-1, 4)
        f = f[d[f].max(1) < 0.12]
        used, back = np.unique(f, return_inverse=True)
        f, V = back.reshape(-1, 4), np.column_stack([P[used, 0], P[used, 1] - 48.3, np.full(len(used), 0.14)])
        k.add(V, f, "#a89a80", "stone", np.tile((0.0, 0.0, 1.0), (len(V), 1)), rank=3 if k.coarse else 2)
        tone = 0.86 + 0.26 * fbm(V, 0.35, 3) + 0.10 * np.clip(-d[used] / 4, 0, 1)
        k.c[-1] = k.c[-1] * tone[:, None]
        count = {}
        for q in f:
            for a, b in zip(q, np.roll(q, -1)):
                count[a, b] = 1
        rim = np.array([e for e in count if (e[1], e[0]) not in count])
        A, B = V[rim[:, 0]], V[rim[:, 1]]
        out = np.cross(B - A, UP)
        out = out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None] * 0.24
        up = np.array((0, 0, 0.03))
        k.quads(np.stack([A + up, A + out + up, B + out + up, B + up], 1), "#8c5b45", "stone")
        k.quads(np.stack([A + out + up, A + out - (0, 0, 0.17), B + out - (0, 0, 0.17), B + out + up], 1), "#6f4736", "stone")
    k.twins(build)
    return k.done("fair_paving", 0.2)


MODELS = {"fair_paving": fair_paving, "fair_gate": fair_gate, "fair_ferris_frame": fair_ferris_frame, "fair_ferris_wheel": fair_ferris_wheel, "fair_ferris_gondola": fair_ferris_gondola, "fair_carousel": fair_carousel,
          "fair_coaster": fair_coaster, "fair_coaster_car": fair_coaster_car, "fair_drop_tower": fair_drop_tower, "fair_drop_seats": fair_drop_seats, "fair_big_top": fair_big_top}
if __name__ == "__main__":
    raise SystemExit(build_architecture.run(MODELS))
