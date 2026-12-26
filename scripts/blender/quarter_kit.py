"""What the buildings of a real town share (bpy 5): façades of punched windows, car parks, signs on masts, shop shelves behind panes,
sheds, saw-tooth and mansard roofs, air conditioners, bicycles' racks, flags. Used by `build_shops.py`, `build_civic.py`, `build_homes.py`.

Metres, Z up, the front looks at -Y. Inside `on` / `around` / `rows`, x runs along the wall, y goes into the building, z up.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from hamlet_kit import Hamlet  # noqa: E402
from town_kit import IRON  # noqa: E402

TARMAC, KERB, LINE = "#55565a", "#a8a59d", "#dcdad2"
CARS = ("#b8bcc0", "#26292c", "#8a2a24", "#2f4a66", "#e4e2dc", "#55595c", "#c9a23a", "#3f6b5a")
GREENS = ("#55752f", "#476628", "#6b8a3a")


class Quarter(Hamlet):
    def rows(self, length, z0, floors, s, bays, w, h, color, matter="stone", sill=0.9, deep=0.2, win=None, top=0.0, skip=None, edge=0.0):
        """A wall with `floors` x `bays` windows; `win(q, i, j)` draws each (default: a sash); `skip(i, j)`: no window there."""
        c = (length - 2 * edge) / bays
        spots = [(i, j, (edge + i * c + (c - w) / 2, edge + i * c + (c + w) / 2, z0 + j * s + sill, z0 + j * s + sill + h)) for j in range(floors) for i in range(bays) if not (skip and skip(i, j))]
        self.wall(length, z0, z0 + floors * s + top, [q for _, _, q in spots], color, matter, deep)
        for i, j, q in spots:
            if win:
                win(q, i, j)
            else:
                self.sash(q, y=deep, frame="#e6e2d6", lintel=None, floor=q[2] - sill, high=s)
        return [q for _, _, q in spots]

    def lap(self, length, z0, z1, holes, color, gauge=0.17, gable=0.0) -> None:
        """Painted weatherboards, each lapping the one below, round the openings of the wall y = 0; `gable`: the top is a triangle that high."""
        n = max(1, round((z1 + gable - z0) / gauge))
        g = (z1 + gable - z0) / n
        for i in range(n):
            z = z0 + i * g
            cut = 0.0 if z + g <= z1 or not gable else (z + g - z1) / gable * length / 2
            runs = [(cut, length - cut)]
            for a, b, c, d in holes:
                if c < z + g - 0.02 and d > z + 0.02:
                    runs = [r for p, q in runs for r in ((p, min(q, a)), (max(p, b), q)) if r[1] - r[0] > 0.02]
            q = []
            for a, b in runs:
                q += [[(a, -0.032, z), (b, -0.032, z), (b, -0.008, z + g), (a, -0.008, z + g)], [(a, 0, z), (b, 0, z), (b, -0.032, z), (a, -0.032, z)]]
            self.quads(q, color, "paint") if q else None

    def window_box(self, a, b, z, y=0.0, colors=("#c9283a", "#e0566a", "#f3ece4", "#d98fb4", "#8d5bb5")) -> None:
        """A box of geraniums with a fifth of the leaves of `Hamlet.window_box`: a street has a hundred of them."""
        self.block(a, b, -0.34, -0.10, z - 0.22, z - 0.03, "#6b4f38", "wood")
        m = b - a
        self.clump(((a + b) / 2, -0.24, z + 0.05), (m / 2, 0.16, 0.16), int(18 * m), 0.2, ("#4a6a30", "#5b7e3a", "#3f5c2b"), "broad", -0.4)
        self.clump(((a + b) / 2, -0.28, z + 0.10), (m / 2, 0.16, 0.16), int(16 * m), 0.12, colors, "small", -0.6)

    def yard(self, x0, x1, y0, y1, color=TARMAC, kerb=True) -> None:
        """A tarmac yard with its kerb, a hand above the ground."""
        nx, ny = max(1, int((x1 - x0) / 3)), max(1, int((y1 - y0) / 3))
        gx, gy = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
        self.quads([[(a, c, 0.05), (b, c, 0.05), (b, d, 0.05), (a, d, 0.05)] for a, b in zip(gx, gx[1:]) for c, d in zip(gy, gy[1:])], color, "stone")
        self.block(x0, x1, y0, y1, -0.05, 0.05, color, "stone", "zZ")
        if kerb:
            for a in ((x0 - 0.15, x0, y0, y1), (x1, x1 + 0.15, y0, y1), (x0 - 0.15, x1 + 0.15, y1, y1 + 0.15)):
                self.block(*a, -0.05, 0.14, KERB, "stone", "z")

    def bays(self, x0, y, n, turn=90, wide=2.5, long=4.9, cars=0.6, seed=0, line=LINE) -> None:
        """`n` parking bays side by side along +X from `x0`, their middle at `y`; `cars`: share of them taken."""
        for i in range(n + 1):
            x = x0 + i * wide
            self.quads([[(x - 0.05, y - long / 2, 0.058), (x + 0.05, y - long / 2, 0.058), (x + 0.05, y + long / 2, 0.058), (x - 0.05, y + long / 2, 0.058)]], line, "paint")
        rng = np.random.default_rng(seed + 5)
        for i in range(n):
            if rng.random() < cars:
                self.on(x0 + (i + 0.5) * wide, y + rng.uniform(-0.15, 0.15), turn if rng.random() < 0.7 else turn + 180, lambda i=i: self.car(CARS[(i * 3 + seed) % len(CARS)]), 0.055)

    def car(self, color, glass="#15191c") -> None:
        """A parked car, nose to +X, 4.3 m long: rounded body, cabin of glass, wheels in their arches, lamps and plates."""

        def ring(x, lo, hi, w, tuck):
            return [(x, -w * 0.96, lo), (x, -w, lo + 0.28 * (hi - lo)), (x, -w * 0.985, hi - 0.10), (x, -w + tuck, hi), (x, w - tuck, hi), (x, w * 0.985, hi - 0.10), (x, w, lo + 0.28 * (hi - lo)), (x, w * 0.96, lo)]

        body = [ring(*q) for q in ((-2.14, 0.40, 0.70, 0.64, 0.06), (-2.08, 0.26, 0.86, 0.78, 0.08), (-1.75, 0.20, 0.95, 0.86, 0.10), (-0.9, 0.19, 0.95, 0.89, 0.10), (0.4, 0.19, 0.94, 0.89, 0.10), (1.05, 0.19, 0.92, 0.88, 0.12), (1.7, 0.22, 0.80, 0.85, 0.14), (2.06, 0.27, 0.68, 0.76, 0.12), (2.15, 0.38, 0.58, 0.62, 0.06))]
        for a, b in zip(body, body[1:]):
            self.quads([[a[i], b[i], b[(i + 1) % 8], a[(i + 1) % 8]] for i in range(8)], color, "paint")
        for r, s in ((body[0], 1), (body[-1], -1)):
            self.quads([[r[0], r[1], r[6], r[7]][:: s], [r[1], r[2], r[5], r[6]][:: s], [r[2], r[3], r[4], r[5]][:: s]], color, "paint")
        cab = [(-1.92, 0.92, 0.74, 0.93, 0.72), (-1.28, 0.92, 0.80, 1.36, 0.60), (-0.55, 0.92, 0.80, 1.45, 0.62), (0.15, 0.92, 0.80, 1.42, 0.61), (1.08, 0.90, 0.74, 0.93, 0.70)]
        for (x0, b0, w0, t0, v0), (x1, b1, w1, t1, v1) in zip(cab, cab[1:]):
            for y in (-1, 1):
                q = [(x0, y * w0, b0), (x1, y * w1, b1), (x1, y * v1, t1), (x0, y * v0, t0)]
                self.quads([q if y < 0 else q[::-1]], glass, "glass")
            slope = abs(t1 - t0) > 0.2
            self.quads([[(x0, -v0, t0 + 0.005), (x1, -v1, t1 + 0.005), (x1, v1, t1 + 0.005), (x0, v0, t0 + 0.005)]], glass if slope else color, "glass" if slope else "paint")
        for x, h, w in ((-1.28, 1.36, 0.60), (-0.45, 1.45, 0.62), (0.15, 1.42, 0.61)):  # posts
            for y in (-1, 1):
                self.bar((x + (0.28 if x > 0 else -0.05), y * 0.80, 0.93), (x, y * w, h), 0.035, color, "paint", 5)
        for x in (-1.32, 1.34):
            for y in (-1, 1):
                self.lathe([(-0.02, 0.0), (-0.02, 0.36), (0.02, 0.36), (0.02, 0.0)], (x, y * 0.885, 0.33), "#101113", "rubber", "Y", 16)
                self.lathe([(-0.09, 0.31), (0.09, 0.31)][:: 1], (x, y * 0.84, 0.31), "#1a1b1d", "rubber", "Y", 16)
                self.lathe([(-0.005, 0.0), (-0.005, 0.21), (0.005, 0.21), (0.005, 0.0)], (x, y * 0.912, 0.31), "#b4b8bb", "steel", "Y", 12)
        for y in (-1, 1):
            self.box((2.03, y * 0.60, 0.62), (0.14, 0.26, 0.11), "#fff1d6", "lamp", 0.03)
            self.box((-2.07, y * 0.62, 0.74), (0.10, 0.24, 0.13), "#c3241c", "lamp", 0.03)
            self.box((0.72, y * 0.95, 0.98), (0.14, 0.16, 0.11), color, "paint", 0.03)
        self.box((2.13, 0, 0.42), (0.05, 0.9, 0.10), "#17181a", "rubber", 0.01)
        self.box((-2.14, 0, 0.55), (0.04, 0.5, 0.11), "#e8e4d2", "paint", 0.005)

    def mast_sign(self, x, y, high, w, h, build, post="#d9d8d4", posts=1, r=0.13) -> None:
        """A sign seen from both sides on a mast: `build()` draws one face, local x 0..w, z 0..h, on the plane y = 0."""
        for i in range(posts):
            p = x + (0 if posts == 1 else (-w / 2 + 0.25 + i * (w - 0.5) / (posts - 1)))
            self.lathe([(0.0, r * 1.9), (0.12, r * 1.9), (0.2, r), (high, r), (high, 0)], (p, y, 0), post, "paint", "Z", 14)
        self.block(x - w / 2, x + w / 2, y - 0.14, y + 0.14, high - 0.05, high + h, "#2b2c2e", "paint")
        self.on(x - w / 2, y - 0.145, 0, build, high)
        self.on(x + w / 2, y + 0.145, 180, build, high)

    def disc(self, x, y, z, r, color, matter="paint", thick=0.04, seg=28) -> None:
        """A flat disc looking at -Y."""
        a = np.linspace(0, math.tau, seg, endpoint=False)
        ring = [(x + r * math.cos(t), z + r * math.sin(t)) for t in a]
        self.quads([[(x, y - thick, z), (*[ring[i][0]], y - thick, ring[i][1]), (ring[(i + 1) % seg][0], y - thick, ring[(i + 1) % seg][1]), (x, y - thick, z)] for i in range(seg)], color, matter)
        self.quads([[(ring[i][0], y - thick, ring[i][1]), (ring[i][0], y, ring[i][1]), (ring[(i + 1) % seg][0], y, ring[(i + 1) % seg][1]), (ring[(i + 1) % seg][0], y - thick, ring[(i + 1) % seg][1])] for i in range(seg)], color, matter)

    def shelves(self, x0, x1, y, z=0.05, high=1.7, n=4, colors=("#c8452f", "#d99a2b", "#6f9a35", "#3f7fb0", "#e8e2d2", "#8a3f7a", "#e07a30")) -> None:
        """Shop shelves full of goods, looking at -Y: what a pane shows by day."""
        self.block(x0, x1, y, y + 0.35, z, z + high, "#d9d6cd", "paint", "z")
        rng = np.random.default_rng(int(abs(x0 * 31 + y * 7)) + 3)
        for j in range(n):
            zz = z + 0.12 + j * (high - 0.15) / n
            x = x0 + 0.05
            while x < x1 - 0.3:
                w = rng.uniform(0.18, 0.42)
                self.block(x, min(x + w, x1), y - 0.10, y, zz, zz + (high / n) * rng.uniform(0.55, 0.8), colors[int(rng.integers(len(colors)))], "paint", "Yz")
                x += w + 0.03

    def glazed(self, length, z0, z1, bay=1.7, frame="#33373a", glass="#1a1f21", y=0.12, rooms=2, x0=0.0, mid=None) -> None:
        """A wall all of glass in slim posts, `mid`: heights of cross bars."""
        n = max(1, round(length / bay))
        b = length / n
        self.pane_flat([(x0, y + 0.05, z0), (x0 + length, y + 0.05, z0), (x0 + length, y + 0.05, z1), (x0, y + 0.05, z1)], glass, max(1, rooms), 0.02, 0.98, 0.02, n)
        for i in range(n + 1):
            p = min(max(x0 + i * b, x0 + 0.04), x0 + length - 0.04)
            self.block(p - 0.04, p + 0.04, y - 0.04, y + 0.1, z0, z1, frame, "paint", "zZ")
        for z in (z0, z1 - 0.09, *(mid or ())):
            self.block(x0, x0 + length, y - 0.03, y + 0.1, z, z + 0.09, frame, "paint")

    def slide_door(self, a, b, z=2.4, y=0.08, frame="#3a3f43") -> None:
        """Two sliding leaves of glass with their track box."""
        m = (a + b) / 2
        for p, q in ((a, m), (m, b)):
            for e in ((p, p + 0.05), (q - 0.05, q)):
                self.block(*e, y - 0.03, y + 0.05, 0.05, z, frame, "paint", "zZ")
            self.block(p, q, y - 0.03, y + 0.05, 0.05, 0.16, frame, "paint")
        self.block(a - 0.1, b + 0.1, y - 0.1, y + 0.08, z, z + 0.24, frame, "paint")

    def mansard(self, x0, x1, y0, y1, z, high=3.0, back=1.25, color="#5d666c", matter="steel", dormers=4, side=2, stone="#d8ccb2", frame="#e8e4da", deck="#6d7276") -> None:
        """The zinc attic of a Paris building: a steep slope all round with dormers in stone, a flat zinc top with its ridge and chimneys."""

        def f(length, side_):
            self.quads([[(0, 0, z), (length, 0, z), (length - back, back, z + high), (back, back, z + high)]], color, matter)
            n = int(length / 0.65)
            for i in range(1, n):  # standing seams
                x = length * i / n
                t = min(1.0, max(0.0, x / back), max(0.0, (length - x) / back))
                self.bar((x, -0.015, z + 0.02), (x, back * t - 0.015, z + high * t), 0.018, color, matter, 5)
            m = dormers if side_ in "fb" else side
            for i in range(m):
                c = back + (length - 2 * back) * (i + 0.5) / m
                a, b = c - 0.6, c + 0.6
                self.on(c - 0.75, 0.14, 0, lambda: (self.wall(1.5, z + 0.1, z + 2.3, [(0.27, 1.23, z + 0.45, z + 2.0)], stone, "stone", 0.12), self.sash((0.27, 1.23, z + 0.45, z + 2.0), y=0.12, frame=frame, lintel=None, sill=stone, floor=z, high=2.6)))
                for s in (a - 0.15, b + 0.15):
                    q = [(s, 0.14, z + 0.1), (s, 0.14 + 0.8, z + 2.3), (s, 0.14, z + 2.3)]
                    self.quads([[*q, q[2]], [*q[::-1], q[0]]], color, matter)
                t = np.linspace(0, math.pi, 9)
                arc = [(c + 0.88 * math.cos(v), z + 2.28 + 0.42 * math.sin(v)) for v in t[::-1]]
                for p, q in zip(arc, arc[1:]):
                    self.quads([[(p[0], 0.0, p[1]), (q[0], 0.0, q[1]), (q[0], 1.4, q[1]), (p[0], 1.4, p[1])]], color, matter)
                    self.quads([[(p[0], 0.0, z + 2.24), (q[0], 0.0, z + 2.24), (q[0], 0.0, q[1]), (p[0], 0.0, p[1])]], stone, "stone")
            self.block(-0.05, length + 0.05, -0.12, 0.1, z - 0.06, z + 0.1, color, matter, "z")

        self.around(x0, x1, y0, y1, f)
        a, b, c, d = x0 + back, x1 - back, y0 + back, y1 - back
        r = (c + d) / 2
        t = z + high
        self.quads([[(a, c, t), (b, c, t), (b - 0.6, r, t + 0.7), (a + 0.6, r, t + 0.7)], [(b, d, t), (a, d, t), (a + 0.6, r, t + 0.7), (b - 0.6, r, t + 0.7)], [(a, d, t), (a, c, t), (a + 0.6, r, t + 0.7), (a + 0.6, r, t + 0.7)], [(b, c, t), (b, d, t), (b - 0.6, r, t + 0.7), (b - 0.6, r, t + 0.7)]], deck, matter)

    def slopes(self, x0, x1, y0, y1, eave, ridge, over=0.45, verge=0.3, color="#7d4434", matter="tile", cap=None, board="#4a3a2c", gutter="#4d5052", hip=0.0) -> None:
        """A two-sided roof, ridge along X, its tiles drawn by the matter (`Hamlet.gable_roof` lays every tile: a hundred thousand triangles, for
        a cottage seen from its garden only). `hip`: metres the ends lean in."""
        ym, half = (y0 + y1) / 2, (y1 - y0) / 2
        k = (ridge - eave) / half
        ze = eave - over * k
        a, b = x0 - verge, x1 + verge
        n = max(1, int((b - a) / 4))
        for s in (-1, 1):
            y = ym + s * (half + over)
            for i in range(n):
                p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                f = lambda x: min(max(x, a + hip), b - hip)
                r = [(p, y, ze), (q, y, ze), (f(q), ym, ridge), (f(p), ym, ridge)]
                self.quads([r if s < 0 else r[::-1]], color, matter)
                u = [(v[0], v[1], v[2] - 0.12) for v in r]
                self.quads([u[::-1] if s < 0 else u], board, "board")
            self.quads([[(a, y, ze - 0.14), (b, y, ze - 0.14), (b, y, ze), (a, y, ze)][:: -s]], board, "wood")
            self.tube([(a, y + s * 0.07, ze - 0.03), (b, y + s * 0.07, ze - 0.03)], 0.07, gutter, "steel", 8)
        for x, s in ((a, -1), (b, 1)):
            if hip:
                r = [(x, ym + s * (half + over) * -1, ze), (x, ym + s * (half + over), ze), (x - s * hip, ym, ridge), (x - s * hip, ym, ridge)]
                self.quads([r], color, matter)
                continue
            for e in (-1, 1):
                r = [(x, ym + e * (half + over), ze - 0.2), (x, ym + e * (half + over), ze + 0.02), (x, ym, ridge + 0.02), (x, ym, ridge - 0.2)]
                self.quads([r[:: 1 if s * e < 0 else -1], [(v[0] - s * 0.05, v[1], v[2]) for v in r[:: -1 if s * e < 0 else 1]]], board, "wood")
        self.tube([(a + hip, ym, ridge + 0.02), (b - hip, ym, ridge + 0.02)], 0.12, cap or color, "stone", 8)

    def gable_end(self, x, y0, y1, z, ridge, color, matter="brick", face=1) -> None:
        """The triangle of wall under a ridge along X; `face` 1 looks to +X, -1 to -X."""
        q = [(x, y0, z), (x, y1, z), (x, (y0 + y1) / 2, ridge)]
        self.quads([[*q, q[2]][:: face]], color, matter)

    def sawtooth(self, x0, x1, y0, y1, z, teeth=4, high=2.4, roof="#7d6f64", wall="#8d5a46", frame="#4a5358") -> None:
        """A north-light factory roof: `teeth` along X, the glazed faces look at -X."""
        w = (x1 - x0) / teeth
        for i in range(teeth):
            a, b = x0 + i * w, x0 + (i + 1) * w
            self.quads([[(a, y0, z + high), (b, y0, z), (b, y1, z), (a, y1, z + high)]], roof, "tile")
            n = max(2, int((y1 - y0) / 1.2))
            self.pane_flat([(a, y1, z + 0.35), (a, y0, z + 0.35), (a, y0, z + high - 0.1), (a, y1, z + high - 0.1)], "#4a5f68", 2, 0.02, 0.98, 0.02, n)
            self.block(a - 0.03, a + 0.12, y0, y1, z - 0.02, z + 0.36, wall, "brick")
            self.block(a - 0.12, a + 0.12, y0 - 0.05, y1 + 0.05, z + high - 0.12, z + high + 0.06, frame, "paint")
            for k in range(n + 1):
                y = y0 + (y1 - y0) * k / n
                self.block(a - 0.07, a, y - 0.03, y + 0.03, z + 0.35, z + high - 0.1, frame, "paint", "zZ")
            for y, s in ((y0, 1), (y1, -1)):
                q = [(a, y, z), (b, y, z), (a, y, z + high)]
                self.quads([[*q, q[2]][:: s]], wall, "brick")

    def flag(self, x, y, high, colors, w=1.8, h=1.2) -> None:
        """A flag of upright bands on a white pole, in a light wind."""
        self.lathe([(0, 0.09), (0.1, 0.09), (0.15, 0.05), (high, 0.03), (high + 0.05, 0.06), (high + 0.12, 0.0)], (x, y, 0), "#e6e6e2", "paint", "Z", 10)
        n = 12
        for i in range(n):
            a, b = i / n, (i + 1) / n
            f = lambda t: (x + 0.05 + t * w, y + 0.16 * math.sin(t * 6.0) * t, high - 0.12 * t)
            p, q = f(a), f(b)
            s = [(p[0], p[1], p[2] - h), (q[0], q[1], q[2] - h), q, p]
            self.quads([s, s[::-1]], colors[int(a * len(colors))], "cloth")

    def bin(self, x, y, z=0.05, color="#3f6b4f", s=1.0) -> None:
        self.box((x, y, z + 0.55 * s), (0.58 * s, 0.7 * s, 0.95 * s), color, "paint", 0.05)
        self.box((x, y - 0.02, z + 1.06 * s), (0.62 * s, 0.76 * s, 0.07), color, "paint", 0.02)

    def ac(self, x, y, z, turn=0) -> None:
        """The outdoor half of an air conditioner."""

        def f():
            self.box((0, 0, 0.3), (0.8, 0.3, 0.58), "#dcdad3", "paint", 0.02)
            self.disc(-0.12, -0.15, 0.3, 0.23, "#4a4d50", "steel", 0.01, 18)
            self.box((0, 0, 0.0), (0.7, 0.26, 0.04), "#7f8386", "steel", 0.005)

        self.on(x, y, turn, f, z)

    def hedge(self, x0, x1, y0, y1, high=1.0, n=None) -> None:
        self.block(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, 0.0, high - 0.12, "#33451f", "leaf", "z")
        self.clump(((x0 + x1) / 2, (y0 + y1) / 2, high * 0.5), ((x1 - x0) / 2, (y1 - y0) / 2, high * 0.52), n or int(60 + 55 * (x1 - x0 + y1 - y0)), 0.2, GREENS, "small", -0.9)

    def lawn(self, x0, x1, y0, y1, color="#5b7434") -> None:
        nx, ny = max(1, int((x1 - x0) / 2)), max(1, int((y1 - y0) / 2))
        gx, gy = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
        self.quads([[(a, c, 0.06), (b, c, 0.06), (b, d, 0.06), (a, d, 0.06)] for a, b in zip(gx, gx[1:]) for c, d in zip(gy, gy[1:])], color, "leaf")

    def end(self, name, reach=1.6, hollow=0.6):
        return self.finish(name, hollow=hollow, reach=reach, rays=20, ground=True)


def louvres(k, a, b, c, d, y=0.05, color="#8f9498", n=None) -> None:
    """A louvred panel in the opening (a, b, c, d)."""
    n = n or max(3, int((d - c) / 0.14))
    k.block(a, b, y + 0.08, y + 0.1, c, d, "#2a2c2e", "paint")
    for i in range(n):
        z = c + (d - c) * (i + 0.5) / n
        k.quads([[(a, y, z - 0.05), (b, y, z - 0.05), (b, y + 0.07, z + 0.05), (a, y + 0.07, z + 0.05)]], color, "steel")


__all__ = ["CARS", "GREENS", "IRON", "KERB", "LINE", "Quarter", "TARMAC", "louvres"]
