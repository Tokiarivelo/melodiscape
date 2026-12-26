"""The houses of a haunted town, at real size (bpy 5): a worker's house of boards, a carpenter-gothic villa, a narrow town house and a terrace of
three, a coaching inn, a chapel in ruins, a broken glasshouse, a watchtower. They stand round `haunted_manor` (`build_legends.py`), now a rare sight.

    ~/.venvs/bpy/bin/python scripts/blender/build_hollow.py --out <scratch> [--only haunted_inn,...]

Metres, Z up, front toward -Y. Read in photographs (credits: MEMORY.md of the skill `realistic-objects`, card 2.88): paint that leaves the boards in
sheets, a porch roof that sinks between its posts, windows boarded from the outside, the jagged top of a wall whose stones left one by one, moss on
every ledge that holds water, panes gone from a glasshouse in patches while its ribs stand.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_haunted import AUTUMN, MOSS, candle, fallen, headstone, pumpkin, raven, spot, within  # noqa: E402
from build_street import shade, slat, upright, words  # noqa: E402
from hamlet_kit import IRON, SHAKE, SLATE  # noqa: E402
from legend_kit import Legend, off_plumb  # noqa: E402
from mathutils import Matrix  # noqa: E402

TAU = math.tau
BLACK = "#0c0b0d"
OLD = "#6f6558"  # wood that lost its paint
DEAD = ("#4b4038", "#544840", "#3f3630")
CREEPER = ("#4a4a2c", "#5b4c39", "#3e4a2a")
RUST = "#5b3a28"
DRY = ("#6f6b45", "#625f3e", "#7c7450", "#575c36")  # grass of November
POT = "#6b4a3c"


class Hollow(Legend):
    def stack(self, *a, **q) -> None:
        super().stack(*a, **{"clay": POT, **q})

    # -- openings ------------------------------------------------------------------------------------------------------
    def opening(self, h, state, frame="#b5ad9c", trim=None, y=0.13, lead=(1, 2), leaves=2, floor=None, high=3.1, head=0.16) -> None:
        """What fills a hole `h` of a wall drawn on y = 0. `lit`: a whole window with a room; `broken`: its frame, shards, a torn curtain, the
        dark behind; `boards`: the same nailed over; `shut`: louvred shutters closed on it."""
        a, b, c, d = h
        if trim:
            for x in (a - 0.07, b + 0.07):
                self.block(x - 0.07, x + 0.07, -0.055, 0, c, d, trim, "wood", "Y")
            self.block(a - 0.20, b + 0.20, -0.085, 0, d, d + head, trim, "wood", "Y")
            self.block(a - 0.26, b + 0.26, -0.15, 0, d + head, d + head + 0.05, shade(trim, 0.9), "wood", "Y")
            self.block(a - 0.20, b + 0.20, -0.13, y, c - 0.09, c, trim, "wood", "Y")
        if state == "lit":
            self.casement(h, y, frame, lead, leaves, floor=c - 0.85 if floor is None else floor, high=high)
            return
        self.hollow(h, y)
        w = 0.055
        for q in ((a, b, c, c + w), (a, b, d - w, d), (a, a + w, c, d), (b - w, b, c, d), (a, b, (c + d) / 2 - 0.03, (c + d) / 2 + 0.03)):
            self.block(q[0], q[1], y, y + 0.06, q[2], q[3], frame, "wood", "Y")
        for i in range(1, leaves):
            x = a + (b - a) * i / leaves
            self.block(x - 0.03, x + 0.03, y, y + 0.06, c, d if state != "broken" or i % 2 else (c + d) / 2, frame, "wood", "Y")
        r = self.rnd
        if state == "shut":
            m = (a + b) / 2
            for p, q in ((a, m - 0.01), (m + 0.01, b)):
                for x in (p + 0.03, q - 0.03):
                    self.box((x, 0.03, (c + d) / 2), (0.06, 0.045, d - c), "#33363a", "wood", 0.006)
                for z in np.arange(c + 0.05, d - 0.03, 0.075):
                    if r.random() < 0.93:
                        self.box(((p + q) / 2, 0.03, z), (q - p - 0.12, 0.012, 0.075), shade("#33363a", r.uniform(0.8, 1.3)), "wood", 0.0, ("X", 32))
            return
        for i in range(6):  # what is left of the panes, along the frame
            x, z = r.uniform(a + w, b - w), (c + w, d - w)[i % 2]
            s = 1 if i % 2 == 0 else -1
            u, t = r.uniform(0.12, 0.30) * (b - a), r.uniform(0.12, 0.42) * (d - c) / 2
            p = [(max(a + w, x - u), y + 0.03, z), (min(b - w, x + u), y + 0.03, z), (min(b - w, max(a + w, x + u * r.uniform(-0.9, 0.9))), y + 0.03, z + s * t)]
            self.quads([[*(p if s > 0 else p[::-1]), p[2] if s > 0 else p[0]]], "#5d6a6c", "paint")
        if state == "broken" and r.random() < 0.7:  # a curtain that nobody drew
            n, x0 = 7, a + w if r.random() < 0.5 else (a + b) / 2
            wide, low = (b - a) * 0.42, c + (d - c) * r.uniform(0.08, 0.5)
            u = np.linspace(0, 1, n)
            X, Y = x0 + u * wide, y + 0.12 + 0.03 * np.sin(u * 17)
            z = low + (d - low) * 0.35 * np.abs(np.sin(u * 5 + r.random() * 6)) * u
            v = np.vstack([np.column_stack([X, Y, np.full(n, d)]), np.column_stack([x0 + u * wide * 0.8, Y, z])])
            f = [(n + i, n + i + 1, i + 1, i) for i in range(n - 1)]
            self.add(v, f, shade("#8f8877", r.uniform(0.7, 1.05)), "cloth")
        if state == "boards":
            for z in np.linspace(c + 0.22, d - 0.18, max(2, round((d - c) / 0.48))):
                if r.random() < 0.88:
                    off_plumb(self, (a - 0.14, -0.075 if trim else -0.05, z), (b + 0.14, -0.075 if trim else -0.05, z), r.uniform(0.15, 0.22), 0.028, (0, -1, 0), "#7d6f5d", amount=0.055)

    def hollow(self, h, y=0.13) -> None:
        """The dark behind an opening."""
        a, b, c, d = h
        e = max(c - 0.4, 0.03)
        self.quads([[(a - 0.4, y + 0.3, e), (b + 0.4, y + 0.3, e), (b + 0.4, y + 0.3, d + 0.4), (a - 0.4, y + 0.3, d + 0.4)]], BLACK, "plain")

    def pointed(self, a, b, spring, color, matter, trim, y=0.0, deep=0.14, wide=0.13, out=0.05, tall=1.0) -> float:
        """Turns the head of a rectangular hole into a pointed arch above `spring`; returns the top the hole must have."""
        o, i = lancet(a, b, spring, 0.0, tall), lancet(a, b, spring, wide, tall)
        top = o[:, 1].max()
        self.quads([[(min(p[0], q[0]), y, p[1] if p[0] < q[0] else q[1]), (max(p[0], q[0]), y, q[1] if p[0] < q[0] else p[1]), (max(p[0], q[0]), y, top), (min(p[0], q[0]), y, top)] for p, q in zip(o, o[1:])], color, matter)
        for p, q, P, Q in zip(o, o[1:], i, i[1:]):  # from the right foot over the point to the left one
            self.quads([[(p[0], y - out, p[1]), (P[0], y - out, P[1]), (Q[0], y - out, Q[1]), (q[0], y - out, q[1])], [(P[0], y - out, P[1]), (P[0], y, P[1]), (Q[0], y, Q[1]), (Q[0], y - out, Q[1])], [(p[0], y + deep, p[1]), (p[0], y - out, p[1]), (q[0], y - out, q[1]), (q[0], y + deep, q[1])]], trim, "wood" if matter in ("board", "wood") else "stone")
        return top

    # -- roofs ---------------------------------------------------------------------------------------------------------
    def old_roof(self, L, W, eave, ridge, over=0.40, verge=0.32, pal=SLATE, gauge=0.19, w=0.22, thick=0.014, sag=0.10, moss=0.09, holes=(), cap="#565a5f", barge="#a49c8c", lace=0.0, gutter=True, ends=(-1, 1)) -> None:
        """Two slopes, ridge along X, middle at the origin, that nobody mended: `sag` metres sunk in the middle, `holes` = (side 1 front or -1 back,
        metres along, metres up, half width, half height) where slates and boards are gone and rafters show; `lace`: the drop of a cut barge board."""
        half = W / 2
        k = (ridge - eave) / half
        ze = eave - over * k
        S, U = math.hypot(half + over, ridge - ze), L + 2 * verge
        rnd = self.rnd
        back = np.linalg.inv(np.array(self.at))
        for s in (1, -1):
            o, a = np.array([-s * U / 2, -s * (half + over), ze]), np.array([s, 0, 0.0])
            up = np.array([0, s * (half + over), ridge - ze]) / S
            n = np.cross(a, up)
            mine = [h[1:] for h in holes if h[0] == s]
            gone = lambda u, v, e=0.0: np.any([((u - c) / (p + e)) ** 2 + ((v - d) / (q + e)) ** 2 + 0.22 * np.sin(u * 9 + v * 4) < 1 for c, d, p, q in mine], axis=0) if mine else np.zeros(np.shape(u), bool)
            sink = lambda u, v: sag * 4 * (u / U) * (1 - u / U) * np.clip(v / S, 0, 1) ** 1.5
            at = lambda u, v, h=0.0: o + a * u + up * v + n * h - (0, 0, sink(u, v))
            first = len(self.v)
            self.tiles(o + n * 0.045, a, up, U, S, pal, gauge, w, thick, moss, sag)
            if mine:
                for i in range(first, len(self.v)):
                    v = self.v[i].reshape(-1, 6, 3)
                    c = (v.mean(1) @ back[:3, :3].T + back[:3, 3]) - o
                    lost = gone(c @ a, c @ up, 0.12)
                    v[lost] = v[lost][:, :1]
                    self.v[i] = v.reshape(-1, 3)
            nu, nv = (max(4, math.ceil(U / 0.42)), max(3, math.ceil(S / 0.42))) if mine else (8, 1)
            us, vs = np.linspace(0, U, nu + 1), np.linspace(0, S, nv + 1)
            top, low = [], []
            for p, q in zip(us, us[1:]):
                for c, d in zip(vs, vs[1:]):
                    if not gone(np.array((p + q) / 2), np.array((c + d) / 2)):
                        top.append([at(p, c, 0.03), at(q, c, 0.03), at(q, d, 0.03), at(p, d, 0.03)])
                        low.append([at(q, c, -0.03), at(p, c, -0.03), at(p, d, -0.03), at(q, d, -0.03)])
            self.quads(top, shade(pal[0], 0.95), "tile")
            self.quads(low, "#4a3a2c", "wood")
            self.quads([[at(0, 0, -0.10), at(U, 0, -0.10), at(U, 0, 0.05), at(0, 0, 0.05)]], "#55493c", "wood")
            if mine:
                for u in np.arange(0.3, U, 0.55):
                    if gone(np.full(12, u), np.linspace(0, S, 12), 0.3).any() and rnd.random() < 0.9:
                        slat(self, at(u, 0.1, -0.10), at(u, S * (1 if rnd.random() < 0.75 else 0.55), -0.10), 0.07, 0.14, n, "#5b4b3b", "wood")
                for c, d, p, q in mine:
                    for v in np.arange(max(0.2, d - q), min(S - 0.1, d + q), 0.34):
                        m = c + rnd.uniform(-0.4, 0.4) * p
                        slat(self, at(max(0.1, c - p - 0.3), v, 0.0), at(m if rnd.random() < 0.6 else min(U - 0.1, c + p + 0.3), v + rnd.normal(0, 0.06), 0.0), 0.06, 0.03, n, "#6a5946", "wood")
            else:
                for u in np.arange(0.28, U, 0.62):  # feet of the rafters
                    slat(self, at(u, 0.04, -0.09), at(u, over * 1.3, -0.09), 0.07, 0.11, n, "#55493c", "wood")
            if gutter:
                e = rnd.uniform(0.55, 0.85) * U
                self.tube([at(u, -0.06, -0.02) - (0, 0, 0.10 * (u / e) ** 3) for u in np.linspace(0.05, e, 7)], 0.055, "#34373a", "cast", 7)
        for x, f in ((f * U / 2, f) for f in ends):
            for e in (-1, 1):
                p, q = np.array([x, e * (half + over), ze - 0.08]), np.array([x, 0, ridge - 0.10])
                slat(self, p, q, 0.24, 0.04, (f, 0, 0), barge, "wood")
                if lace:
                    N = max(3, round(np.linalg.norm(q - p) / (lace * 1.15)))
                    for i in range(N):
                        c = p + (q - p) * (i + 0.5) / N - (0, 0, lace * 0.62)
                        if rnd.random() < 0.9:
                            t = np.linspace(0, TAU, 11)
                            r = lace * 0.44
                            self.tube(np.column_stack([np.full(11, x), c[1] + r * np.cos(t), c[2] + r * np.sin(t)]), 0.022, barge, "wood", 5, False)
                            self.lathe([(-0.16, 0.0), (-0.09, 0.032), (0.0, 0.02)], (x, c[1], c[2] - r), barge, "wood", "Z", 6)
            if lace:
                self.bar((x, 0, ridge - 0.9), (x, 0, ridge + 0.75), 0.045, barge, "wood", 8)
                self.lathe([(0.75, 0.05), (0.80, 0.09), (0.90, 0.05), (1.15, 0.0)], (x, 0, ridge), barge, "wood", "Z", 8)
        self.ridge((-U / 2, 0, ridge + 0.03), (U / 2, 0, ridge + 0.03), 0.11, cap, sag=sag)

    # -- round the house -----------------------------------------------------------------------------------------------
    def dead_tree(self, x, y, high=6.0, lean=(0.3, 0.0), color="#4a413a", z=0.0) -> None:
        """A tree that lost its leaves for good: a twisted trunk, limbs that fork three times."""
        r = self.rnd
        base = np.array([x, y, z - 0.1])
        t = np.linspace(0, 1, 9)
        top = base + (lean[0] * high * 0.4, lean[1] * high * 0.4, high * 0.72)
        p = base + (top - base) * t[:, None] + np.column_stack([np.sin(t * 6 + r.random() * 6), np.cos(t * 5), 0 * t]) * high * 0.022
        R = high * 0.030
        self.tube(p, R * (1.15 - 0.85 * t) * np.where(t == 0, 1.7, 1), color, "bark", 9, False)
        for i in range(4):  # roots
            a = TAU * i / 4 + r.random()
            self.limb(base + (0, 0, 0.35), base + (math.cos(a) * R * 5, math.sin(a) * R * 5, 0.06), R * 0.7, R * 0.2, color, 0.05, 4, 6)

        def grow(s, way, long, thick, deep):
            e = s + way * long
            arm = self.limb(s, e, thick, thick * 0.45, color, 0.16, 5 if deep < 2 else 4, 6 if deep < 1 else 4)
            if deep >= 3:
                return
            for q in ((2, 4) if deep else (2, 3, 4)):
                for _ in range(1 if q < 4 else 2):
                    w = way + r.normal(0, 0.55, 3) + (0, 0, 0.18)
                    grow(arm[min(q, len(arm) - 1)], w / np.linalg.norm(w), long * r.uniform(0.5, 0.72), thick * 0.5, deep + 1)
        for i in range(6):
            s = p[4 + i % 5]
            a = i * 2.4 + r.random()
            w = np.array([math.cos(a), math.sin(a), 0.55 + 0.4 * r.random()])
            grow(s, w / np.linalg.norm(w), high * r.uniform(0.20, 0.30), R * 0.5, 1)

    def pickets(self, path, color="#8d8677", high=1.0, gone=0.16) -> None:
        """A fence of pales along `path` (x, y): some missing, some hanging, the posts out of plumb."""
        r = self.rnd
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            d = np.array([(x1 - x0) / L, (y1 - y0) / L, 0])
            n = np.array([d[1], -d[0], 0])
            for i in range(m := max(2, round(L / 1.9) + 1)):
                p = np.array([x0, y0, 0]) + d * L * i / (m - 1)
                slat(self, p, p + (*r.normal(0, 0.05, 2), high * 1.05), 0.09, 0.09, n, OLD, "wood")
            for z in (0.28, high * 0.76):
                off_plumb(self, np.array([x0, y0, z]), np.array([x1, y1, z]), 0.075, 0.035, n, shade(color, 0.9), amount=0.02)
            for u in np.arange(0.10, L, 0.145):
                if r.random() > gone:
                    p = np.array([x0, y0, 0]) + d * u + n * 0.04
                    t = r.normal(0, 0.03) if r.random() < 0.9 else r.normal(0, 0.25)
                    h = high * r.uniform(0.94, 1.04)
                    q = p + d * t + (0, 0, h)
                    c = shade(color if r.random() > 0.35 else OLD, r.uniform(0.8, 1.1))
                    e, g = d * 0.036, n * 0.010
                    v = [p - e + g, p + e + g, q + e + g, q + (0, 0, 0.07) + g, q - e + g, p - e - g, p + e - g, q + e - g, q + (0, 0, 0.07) - g, q - e - g]
                    self.add(v, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (5, 0, 4, 9)], c, "wood")

    def railings(self, path, high=1.25, gone=0.08, color="#26231f", z=0.0) -> None:
        """Iron railings with spears, rusted, on a low kerb."""
        r = self.rnd
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            d = np.array([(x1 - x0) / L, (y1 - y0) / L, 0])
            at = lambda u, h: np.array([x0, y0, z]) + d * u + (0, 0, h)
            M = Matrix.Rotation(math.atan2(d[1], d[0]), 3, "Z")
            self.box(at(L / 2, 0.06), (L, 0.24, 0.16), "#77736a", "stone", 0.02, M)
            for h in (0.24, high * 0.84):
                self.bar(at(0, h), at(L, h), 0.016, color, "cast", 6)
            for u in np.arange(0.07, L, 0.14):
                if r.random() > gone:
                    t = r.normal(0, 0.006) if r.random() < 0.94 else r.normal(0, 0.09)
                    self.bar(at(u, 0.1), at(u + t, high), 0.0095, shade(color, r.uniform(0.8, 1.5)), "cast", 5)
                    self.lathe([(-0.02, 0.009), (0.03, 0.022), (0.13, 0.0)], at(u + t, high), color, "cast", "Z", 6)
            for u in (0.0, L):
                self.bar(at(u, 0.0), at(u, high + 0.12), 0.03, color, "cast", 8)
                self.lathe([(0.0, 0.03), (0.03, 0.055), (0.09, 0.05), (0.13, 0.0)], at(u, high + 0.12), color, "cast", "Z", 8)

    def weeds(self, n, boxes, high=(0.35, 0.9), leaves=0) -> None:
        """Dry grass, and `leaves` dead leaves, in the rectangles `boxes` (x0, x1, y0, y1)."""
        area = np.array([(b[1] - b[0]) * (b[3] - b[2]) for b in boxes])
        r = self.rnd

        def pick():
            x0, x1, y0, y1 = boxes[r.choice(len(boxes), p=area / area.sum())]
            return r.uniform(x0, x1), r.uniform(y0, y1)
        for _ in range(n):
            self.grass(*pick(), 0, r.uniform(*high), DRY if r.random() < 0.75 else ("#5d6434", "#6d6844", "#565636"), 4)
        fallen(self, leaves, lambda: (*pick(), 0.03), 0.10)

    def wood_steps(self, x, y, z, w=1.6, n=4, color="#6b6156", lost=None) -> None:
        for i in range(n):
            if i != lost:
                h = z * (n - i) / (n + 1)
                for j in range(2):
                    off_plumb(self, (x - w / 2, y - 0.14 - 0.28 * i - 0.13 * j, h), (x + w / 2, y - 0.14 - 0.28 * i - 0.13 * j, h), 0.125, 0.04, (0, 0, 1), color, amount=0.01)
        for s in (-1, 1):
            slat(self, (x + s * w / 2, y, z - 0.08), (x + s * w / 2, y - 0.28 * n - 0.1, 0.03), 0.24, 0.05, (s, 0, 0), color, "wood")

    def rubble_heap(self, x, y, rx, ry, n, color, high=0.7, block=0.45) -> None:
        """What fell from a wall: dressed blocks on a bank of small stones."""
        r = self.rnd
        for i in range(n):
            a, q = TAU * r.random(), math.sqrt(r.random())
            h = high * (1 - q) ** 1.1
            s = block * r.uniform(0.45, 1.1)
            M = Matrix.Rotation(r.uniform(0, 6), 3, "Z") @ Matrix.Rotation(r.normal(0, 0.35), 3, "X") @ Matrix.Rotation(r.normal(0, 0.35), 3, "Y")
            self.box((x + rx * q * math.cos(a), y + ry * q * math.sin(a), h * r.uniform(0.5, 1) + s * 0.2), (s * 1.35, s, s * 0.72), shade(color if r.random() > 0.2 else "#6b7049", r.uniform(0.7, 1.12)), "stone", 0.035, M)

    def boarded(self, width, z0, z1, holes, color, bare, gone=0.03, trim=None, verge=0.0) -> None:
        """The gable of a boarded house, on y = 0."""
        k = (z1 - z0) / (width / 2)
        self.plate([(0, z0), (width, z0), (width / 2, z1)], 0.12, shade(color, 0.8), "wood", upright((0, 0.06, 0)), [[(a, c), (b, c), (b, d), (a, d)][::-1] for a, b, c, d in holes])
        self.clapboards(width, z0, z1 - 0.2, holes, color, bare=bare, gone=gone, side=lambda z: ((z - z0) / k, width - (z - z0) / k))


def lancet(a, b, spring, e=0.0, tall=1.0, n=9):
    """A pointed arch over (a, b), `e` outside it, from its right foot over the point to the left."""
    m, r = (a + b) / 2, (b - a) / 2
    t = np.linspace(0, math.acos(0.5), n)
    R = 2 * r
    x = m - r + (R + e) * np.cos(t)
    z = (R + e) * np.sin(t) * tall
    ok = x >= m
    x, z = np.where(ok, x, m), z
    right = np.column_stack([x, spring + z])
    return np.vstack([right, np.column_stack([2 * m - right[::-1, 0], right[::-1, 1]])[1:]])


# -- the house of boards ---------------------------------------------------------------------------------------------------
def haunted_cottage():
    """A worker's house of weatherboards, 8.6 x 6.2 m, eaves at 3.5 m, ridge at 6.7 m, on stone piers: chalky paint gone in sheets, a front gable,
    a porch whose roof sinks and has lost a post, two windows boarded, one lit, a hole in the shingles, a brick chimney that leans, a lean-to
    behind, a fence of pales half down, a dead tree, dry grass as high as the sills."""
    k = Hollow(881)
    BD, TR, FR = "#a5a196", "#8b8779", "#7d796c"
    X, Y, P, E, R = 8.6, 6.2, 0.55, 3.55, 6.7
    x0, y0 = -X / 2, -Y / 2
    k.around(x0, -x0, y0, -y0, lambda L, s: [k.block(x - 0.28, x + 0.28, 0.02, 0.5, 0, P, shade("#77726a", k.rnd.uniform(0.85, 1.1)), "rubble") for x in np.linspace(0.3, L - 0.3, 4)])
    k.quads([[(x0 + 0.3, y0 + 0.4, P), (x0 + 0.3, -y0 - 0.4, P), (-x0 - 0.3, -y0 - 0.4, P), (-x0 - 0.3, y0 + 0.4, P)]], BLACK, "plain")
    k.block(x0 + 0.5, -x0 - 0.5, y0 + 0.6, -y0 - 0.6, 0, P, BLACK, "plain")

    def face(L, s):
        n = {"f": [(1.0, 1.95, 1.45, 3.0), (3.55, 4.50, P, 2.72), (6.35, 7.3, 1.45, 3.0)], "b": [(1.4, 2.3, 1.45, 2.8)], "l": [(1.1, 2.0, 1.45, 3.0), (4.1, 5.0, 1.45, 3.0)], "r": [(2.6, 3.5, 1.45, 3.0)]}[s]
        k.wall(L, P, E, n, shade(BD, 0.75), "wood", 0.14, (TR, "wood"))
        k.clapboards(L, P + 0.12, E, n, BD, bare=0.42, gone=0.035)
        for i, q in enumerate(n):
            if s == "f" and i == 1:
                k.hollow(q)
                k.planks(q[0] + 0.02, q[1] - 0.02, P + 0.04, q[3] - 0.02, "#5a4d45", y=0.09, light=False)
                for x in (q[0] - 0.07, q[1] + 0.07):
                    k.block(x - 0.07, x + 0.07, -0.055, 0, P, q[3], TR, "wood", "Y")
                k.block(q[0] - 0.2, q[1] + 0.2, -0.085, 0, q[3], q[3] + 0.17, TR, "wood", "Y")
            else:
                k.opening(q, {"f0": "lit", "f2": "boards", "b0": "broken", "l0": "broken", "l1": "boards", "r0": "broken"}[f"{s}{i}"], FR, TR, leaves=1 if s != "f" else 2, floor=P)
        for x in (0.0, L - 0.15):
            k.block(x, x + 0.15, -0.05, 0, P, E, TR, "wood", "Y")
        k.block(-0.05, L + 0.05, -0.07, 0, P - 0.12, P + 0.14, TR, "wood", "Y")
        if s in "lr":
            h = [(L / 2 - 0.4, L / 2 + 0.4, 4.1, 5.15)]
            k.boarded(L, E, R - 0.05, h, BD, 0.45)
            k.opening(h[0], "broken" if s == "l" else "boards", FR, TR, leaves=1)
    k.around(x0, -x0, y0, -y0, face)
    k.old_roof(X, Y, E, R, 0.42, 0.34, SHAKE, 0.20, 0.17, 0.015, 0.20, 0.13, [(1, 2.0, 2.4, 0.95, 0.85), (-1, 5.9, 2.0, 1.2, 0.9)], "#5a5046", TR)

    def gablet():  # the gable over the door
        w = 3.0
        k.on(-w / 2, -2.0, 0, lambda: (k.boarded(w, E + 0.35, E + 2.25, [(w / 2 - 0.3, w / 2 + 0.3, E + 0.62, E + 1.32)], BD, 0.4), k.opening((w / 2 - 0.3, w / 2 + 0.3, E + 0.62, E + 1.32), "broken", FR, TR, leaves=1, head=0.1)))
        within(k, spot(0, -0.98, 0, 90), lambda: k.old_roof(2.1, w, E + 0.35, E + 2.25, 0.25, 0.28, SHAKE, 0.20, 0.17, 0.015, 0.03, 0.12, (), "#5a5046", TR, 0.26, False, (-1,)))
    within(k, spot(0, y0 + 1.95, 0), gablet)
    # the porch
    a, b, yp, deck, top = -3.1, 3.1, y0 - 1.95, P - 0.05, 2.95
    for x in np.arange(a, b, 0.15):
        if k.rnd.random() < 0.90:
            slat(k, (x, yp, deck + k.rnd.normal(0, 0.008)), (x, y0, deck + k.rnd.normal(0, 0.006)), 0.142, 0.035, (0, 0, 1), shade(OLD, k.rnd.uniform(0.7, 1.15)), "wood")
    for y in (yp + 0.06, y0 - 0.7):
        k.block(a, b, y, y + 0.08, 0.18, deck - 0.03, "#443c34", "wood")
    k.quads([[(a, yp + 0.4, 0.1), (b, yp + 0.4, 0.1), (b, yp + 0.4, deck - 0.03), (a, yp + 0.4, deck - 0.03)]], BLACK, "plain")
    sag = lambda x: -0.22 * math.exp(-(((x - 2.0) / 1.4) ** 2))
    for i, x in enumerate((a + 0.1, -1.05, 1.05, b - 0.1)):
        if i == 2:  # this one gave way and leans on the floor
            slat(k, (x - 0.1, yp + 0.10, deck + 0.02), (x + 1.35, yp + 0.55, deck + 0.42), 0.12, 0.12, (0, 0, 1), TR, "wood")
            slat(k, (x + 0.35, yp + 0.12, deck), (x + 0.25, yp + 0.10, top + sag(x) - 0.04), 0.09, 0.07, (0, -1, 0), OLD, "wood")  # a prop in its place
            continue
        slat(k, (x, yp + 0.10, deck), (x + (0.10 if i == 3 else 0), yp + 0.10, top + sag(x) - 0.05), 0.12, 0.12, (0, -1, 0), TR, "wood")
        for s in (-1, 1):
            if a < x + s * 0.45 < b:
                slat(k, (x, yp + 0.10, top + sag(x) - 0.62), (x + s * 0.45, yp + 0.10, top + sag(x) - 0.14), 0.07, 0.06, (0, -1, 0), TR, "wood")
    us = np.linspace(a - 0.2, b + 0.2, 13)
    for p, q in zip(us, us[1:]):
        slat(k, (p, yp + 0.10, top + sag(p)), (q, yp + 0.10, top + sag(q)), 0.18, 0.10, (0, -1, 0), TR, "wood")
        u = np.array([0, y0 - yp + 0.25, 0.62])
        S = np.linalg.norm(u)
        t = (sag(p) + sag(q)) / 2
        k.tiles((p, yp - 0.25, top + 0.14 + t), (1, 0, 0), u / S, q - p, S, SHAKE, 0.20, 0.17, 0.015, 0.14)
        k.quads([[(p, yp - 0.25, top + 0.12 + sag(p)), (q, yp - 0.25, top + 0.12 + sag(q)), (q, y0, top + 0.74), (p, y0, top + 0.74)]], SHAKE[1], "tile")
        k.quads([[(q, yp - 0.25, top + 0.07 + sag(q)), (p, yp - 0.25, top + 0.07 + sag(p)), (p, y0, top + 0.69), (q, y0, top + 0.69)]], "#4f4438", "wood")
    k.wood_steps(-0.28, yp, deck, 1.5, 3, lost=1)
    k.on(-0.28, y0, 0, lambda: k.lantern(0.85, 0, 2.55))
    pumpkin(k, 0.85, yp + 0.42, deck, 0.19, 10, step=0.012)
    pumpkin(k, -1.75, yp + 0.45, deck, 0.14, -20, step=0.011)
    # a rocking chair nobody left there
    for s in (-0.24, 0.24):
        t = np.linspace(-0.5, 0.5, 9)
        k.tube(np.column_stack([np.full(9, -2.35 + s), y0 - 0.85 + t, deck + 0.03 + 0.28 * t * t]), 0.022, "#3f3832", "wood", 5)
        k.bar((-2.35 + s, y0 - 1.1, deck + 0.05), (-2.35 + s, y0 - 1.08, deck + 0.66), 0.02, "#3f3832", "wood", 5)
        k.bar((-2.35 + s, y0 - 0.62, deck + 0.05), (-2.35 + s, y0 - 0.42, deck + 1.15), 0.02, "#3f3832", "wood", 5)
        k.bar((-2.35 + s, y0 - 1.12, deck + 0.66), (-2.35 + s, y0 - 0.55, deck + 0.68), 0.022, "#3f3832", "wood", 5)
    for i in range(5):
        slat(k, (-2.58, y0 - 1.06 + i * 0.1, deck + 0.42), (-2.12, y0 - 1.06 + i * 0.1, deck + 0.42), 0.09, 0.02, (0, 0, 1), "#4a4038", "wood")
        k.bar((-2.55 + i * 0.1, y0 - 0.6, deck + 0.45), (-2.55 + i * 0.1, y0 - 0.42, deck + 1.1), 0.010, "#3f3832", "wood", 5)
    # the chimney leans, its head has lost bricks
    f = len(k.v)
    k.stack(2.7, 0.9, 3.2, 8.3, 0.80, 0.62, "#55463f", pots=1)
    k.bend(f, lambda v: v + np.column_stack([(v[:, 2] - 3.5) * 0.055, (v[:, 2] - 3.5) * -0.02, 0 * v[:, 2]]))
    # the lean-to
    lx0, lx1, ly = 0.3, 3.9, -y0 + 2.3

    def shed(L, s):
        if s == "f":
            return
        q = [(1.2, 2.1, 0.1, 2.0)] if s == "b" else []
        k.wall(L, 0.05, 2.25, q, "#6e6558", "board", 0.08)
        if q:
            k.hollow(q[0], 0.08)
            within(k, Matrix.Translation((1.2, 0, 0)) @ Matrix.Rotation(math.radians(-28), 4, "Z"), lambda: k.planks(0, 0.88, 0.1, 1.95, "#5d5144", y=0, light=False))
    k.around(lx0, lx1, -y0, ly, shed)
    u = np.array([0, -2.6, 0.95])
    S = np.linalg.norm(u)
    k.quads([[(lx1 + 0.2, ly + 0.3, 2.2), (lx0 - 0.2, ly + 0.3, 2.2), (lx0 - 0.2, -y0, 3.15), (lx1 + 0.2, -y0, 3.15)], [(lx0 - 0.2, ly + 0.3, 2.14), (lx1 + 0.2, ly + 0.3, 2.14), (lx1 + 0.2, -y0, 3.09), (lx0 - 0.2, -y0, 3.09)]], RUST, "cast")
    for x in np.arange(lx0 - 0.15, lx1 + 0.2, 0.19):  # corrugated iron, gone to rust
        k.tube([(x, ly + 0.32, 2.21), (x, -y0 - 0.02, 3.16)], 0.030, shade("#6b4430", k.rnd.uniform(0.7, 1.3)), "cast", 5, False)
    for x, e in ((lx0, -1), (lx1, 1)):
        q = [(x, -y0, 2.25), (x, ly, 2.25), (x, -y0, 3.12)]
        k.quads([[*q, q[2]][:: 1 if e > 0 else -1]], "#6e6558", "board")
    # the yard
    Z = y0 - 4.6
    k.pickets([(-7.0, Z), (-0.95, Z)], "#a09b8e")
    k.pickets([(0.55, Z), (6.6, Z)], "#a09b8e", gone=0.34)
    k.pickets([(-7.0, 3.6), (-7.0, Z)], "#a09b8e", gone=0.25)
    within(k, spot(-0.95, Z, 0, -52), lambda: k.pickets([(0, 0), (1.35, 0)], "#a09b8e", gone=0.1))
    for i in range(5):
        k.box((-0.2 + k.rnd.normal(0, 0.07), yp - 1.15 - i * 0.48, 0.02), (k.rnd.uniform(0.7, 0.95), 0.40, 0.07), shade("#77736b", k.rnd.uniform(0.8, 1.1)), "stone", 0.02, ("Z", k.rnd.normal(0, 8)))
    k.dead_tree(5.6, 0.6, 7.6, (0.28, -0.12))
    for i in range(7):  # boards that came down
        a_ = k.rnd.uniform(-0.6, 0.6)
        x, y = 5.2 + k.rnd.normal(0, 0.4), -2.6 + k.rnd.normal(0, 0.3)
        slat(k, (x - math.cos(a_), y - math.sin(a_), 0.05 + 0.04 * i), (x + math.cos(a_), y + math.sin(a_), 0.08 + 0.04 * i), 0.15, 0.03, (0, 0, 1), k.rnd.choice(("#7d7263", "#8d887c", "#62574b")), "wood")
    k.barrel(-x0 + 0.55, y0 + 0.4, 0, 0.8, 0.28)
    k.on(x0, -y0, -90, lambda: k.climber([(0.7, 0.4), (0.9, 1.8), (0.4, 3.1), (1.2, 4.3)], 0.5, CREEPER, None, 34, -0.10))
    k.weeds(150, [(x0 - 0.7, a - 0.2, yp + 0.3, y0 - 0.05), (b + 0.2, -x0 + 0.8, yp + 0.3, y0 - 0.05), (x0 - 0.8, x0 - 0.1, y0, -y0), (-x0 + 0.1, -x0 + 0.8, y0, -y0), (x0, 0.2, -y0 + 0.1, -y0 + 0.9), (a, b, yp - 0.5, yp - 0.05)], (0.35, 0.95))
    k.weeds(120, [(-6.9, 6.5, Z - 0.1, Z + 0.35), (-6.9, -1.4, Z, yp), (1.2, 6.4, Z, yp)], (0.25, 0.7), 170)
    return k.done("haunted_cottage", 1.4)


# -- the carpenter's gothic ------------------------------------------------------------------------------------------------
def haunted_gothic():
    """A carpenter-gothic villa, 11 x 8.6 m, its front gable at 11.6 m: upright boards and battens the colour of old mustard, gables of sixty degrees
    hung with cut lace, pointed windows under hood moulds, a porch on thin posts, twin chimneys of brick, a round window like an eye."""
    k = Hollow(882)
    BD, TR, FR, PAL = "#7f785c", "#b9b09a", "#4b4438", ("#3b3a40", "#444349", "#33333a", "#4d4a4c", "#3f4248")
    X, Y, P, E, R = 10.6, 7.0, 0.6, 5.6, 9.9
    x0, y0 = -X / 2, -Y / 2

    def boards(L, z0, z1, holes, ends=None):
        for x in np.arange(0.2, L - 0.1, 0.40):  # battens over the joints
            hi = z1 if ends is None else ends(x)
            for a, b in k._runs(z0, hi, x, 1, holes, 0.12):
                k.block(x - 0.03, x + 0.03, -0.028, 0, a, b, shade(BD, k.rnd.uniform(0.82, 1.08)), "wood", "Y")

    def lancets(L, qs, z0, z1):  # pointed holes: their rectangle, then the head
        return [(a, b, c, lancet(a, b, d)[:, 1].max()) for a, b, c, d in qs]

    def glaze(q, state, floor):
        a, b, c, d = q
        k.opening((a, b, c, d - 0.0), state, FR, None, leaves=2, lead=(1, 3), floor=floor)
        k.pointed(a, b, d - (b - a) * math.sin(math.acos(0.5)) , BD, "board", TR, wide=0.12, out=0.07)
        s = d - (b - a) * math.sin(math.acos(0.5))
        for x in (a - 0.06, b + 0.06):
            k.block(x - 0.06, x + 0.06, -0.07, 0, c - 0.05, s, TR, "wood", "Y")
        for x in (a - 0.16, b + 0.16):  # where the hood stops
            k.box((x, -0.07, s), (0.16, 0.14, 0.12), TR, "wood", 0.02)
        k.block(a - 0.18, b + 0.18, -0.14, 0.12, c - 0.13, c - 0.03, TR, "wood", "Y")

    W, bay = 4.6, -5.0  # the front wing: width, its face
    HE = 6.4

    def face(L, s):
        lo = {"f": [(0.75, 1.75, 1.5, 2.9), (8.55, 9.55, 1.5, 2.9)], "b": [(1.2, 2.2, 1.5, 2.9), (4.8, 5.8, 1.5, 2.9), (8.2, 9.2, 1.5, 2.9)], "l": [(1.3, 2.3, 1.5, 2.9), (4.7, 5.7, 1.5, 2.9)], "r": [(1.3, 2.3, 1.5, 2.9), (4.7, 5.7, 1.5, 2.9)]}[s]
        up = [(3.0, 4.0, 4.5, 6.0)] if s in "lr" else []
        q = lancets(L, lo, P, E)
        k.wall(L, P, E, [h for h in q], BD, "board", 0.14, (TR, "wood"))
        boards(L, P + 0.2, E, q)
        for i, h in enumerate(q):
            glaze(h, {"f0": "lit", "f1": "broken", "b0": "boards", "b1": "broken", "b2": "lit", "l0": "lit", "l1": "boards", "r0": "broken", "r1": "lit"}[f"{s}{i}"], P)
        for x in (0.0, L - 0.16):
            k.block(x, x + 0.16, -0.05, 0, P, E, TR, "wood", "Y")
        k.block(-0.08, L + 0.08, -0.09, 0, 0, P, "#6b675f", "rubble", "Y")
        k.block(-0.10, L + 0.10, -0.12, 0, P, P + 0.14, TR, "wood", "Y")
        if s in "lr":
            h = lancets(L, up, 0, 0)
            m = (R - E) / (L / 2)
            h = [(L / 2 - 0.5, L / 2 + 0.5, 6.1, lancet(0, 1.0, 7.3)[:, 1].max())]
            k.plate([(0, E), (L, E), (L / 2, R)], 0.12, BD, "board", upright((0, 0.06, 0)), [[(a, c), (b, c), (b, d), (a, d)][::-1] for a, b, c, d in h])
            boards(L, E, R, h, lambda x: E + min(x, L - x) * m - 0.1)
            glaze(h[0], "broken" if s == "l" else "lit", 5.2)
    k.around(x0, -x0, y0, -y0, face)
    k.old_roof(X, Y, E, R, 0.5, 0.55, PAL, 0.19, 0.21, 0.014, 0.10, 0.10, [(-1, 7.6, 3.2, 0.9, 1.0)], "#4b4b50", TR, 0.42)

    def wing():
        w2 = W / 2
        door = (w2 - 0.62, w2 + 0.62, P, lancet(0, 1.24, 2.7)[:, 1].max())
        up = [(w2 - 1.32, w2 - 0.32, 5.0, lancet(0, 1.0, 6.5)[:, 1].max()), (w2 + 0.32, w2 + 1.32, 5.0, lancet(0, 1.0, 6.5)[:, 1].max())]
        top = 11.6
        m = (top - HE) / w2
        zc = 9.05
        ring = np.array([(w2 + 0.42 * math.cos(t), zc + 0.42 * math.sin(t)) for t in np.linspace(0, TAU, 20, endpoint=False)])
        low = [h for h in up]
        k.wall(W, P, HE, [door, *[(a, b, c, min(d, HE)) for a, b, c, d in low]], BD, "board", 0.14, (TR, "wood"))
        k.plate([(0, HE), (W, HE), (w2, top)], 0.12, BD, "board", upright((0, 0.06, 0)), [ring[::-1], *[[(a, HE + 0.004), (b, HE + 0.004), (b, d), (a, d)][::-1] for a, b, c, d in low]])
        boards(W, P + 0.2, HE, [door, *low])
        boards(W, HE, top, [(w2 - 0.6, w2 + 0.6, zc - 0.6, zc + 0.6), *low], lambda x: HE + min(x, W - x) * m - 0.1)
        for h, st in zip(up, ("lit", "lit")):
            glaze(h, st, 4.2)
        a, b, c, d = door
        k.hollow(door)
        k.planks(a, (a + b) / 2 - 0.01, c, d, "#3d2f33", y=0.10, light=False)
        k.planks((a + b) / 2 + 0.01, b, c, d, "#3d2f33", y=0.10, light=False)
        k.pointed(a, b, 2.7, BD, "board", TR, wide=0.16, out=0.09)
        for x in (a - 0.08, b + 0.08):
            k.block(x - 0.08, x + 0.08, -0.09, 0, c, 2.7, TR, "wood", "Y")
        # the eye: a room behind, a cross of bars, a ring
        k.pane_flat([(w2 - 0.44, 0.10, zc - 0.44), (w2 + 0.44, 0.10, zc - 0.44), (w2 + 0.44, 0.10, zc + 0.44), (w2 - 0.44, 0.10, zc + 0.44)], "#15181a", 1, 0.3, 0.75, 0.1)
        for t in range(4):
            q = t * math.pi / 4
            k.bar((w2 - 0.42 * math.cos(q), 0.06, zc - 0.42 * math.sin(q)), (w2 + 0.42 * math.cos(q), 0.06, zc + 0.42 * math.sin(q)), 0.018, TR, "wood", 5)
        k.tube([(w2 + 0.47 * math.cos(t), -0.02, zc + 0.47 * math.sin(t)) for t in np.linspace(0, TAU, 25)], 0.07, TR, "wood", 7, False)
        for x in (0.0, W - 0.16):
            k.block(x, x + 0.16, -0.05, 0, P, HE, TR, "wood", "Y")
        k.block(-0.08, W + 0.08, -0.09, 0, 0, P, "#6b675f", "rubble", "Y")
    k.on(-W / 2, bay, 0, wing)
    for s in (-1, 1):  # cheeks of the wing
        k.on(*((-W / 2, y0, -90) if s < 0 else (W / 2, bay, 90)), lambda: (k.wall(y0 - bay, P, HE, [], BD, "board"), boards(y0 - bay, P, HE, []), k.block(-0.08, y0 - bay, -0.09, 0, 0, P, "#6b675f", "rubble", "Y")))
    k.quads([[(W / 2, y0, E), (W / 2, y0 + 1.5, E + 1.6), (W / 2, y0 + 1.5, HE + 0.2), (W / 2, y0, HE + 0.2)], [(-W / 2, y0 + 1.5, E + 1.6), (-W / 2, y0, E), (-W / 2, y0, HE + 0.2), (-W / 2, y0 + 1.5, HE + 0.2)]], BD, "board")
    L = 5.6
    within(k, spot(0, bay + L / 2, 0, 90), lambda: k.old_roof(L, W, HE, 11.6, 0.42, 0.5, PAL, 0.19, 0.21, 0.014, 0.05, 0.05, (), "#4b4b50", TR, 0.42, False))
    k.on(W / 2, bay + L - 0.1, 180, lambda: k.plate([(0, HE + 1.2), (W, HE + 1.2), (W, HE), (W / 2, 11.55), (0, HE)], 0.1, BD, "board", upright((0, 0.05, 0))))
    # the porch: thin posts, pierced spandrels, a flat roof with a rail of trefoils
    yp, deck, top = bay - 2.1, P - 0.04, 3.55
    for x in np.arange(-2.9, 2.95, 0.15):
        if k.rnd.random() < 0.95:
            slat(k, (x, yp, deck), (x, bay, deck + k.rnd.normal(0, 0.006)), 0.142, 0.035, (0, 0, 1), shade(OLD, k.rnd.uniform(0.75, 1.1)), "wood")
    k.block(-2.95, 2.95, yp + 0.05, yp + 0.12, 0.0, deck - 0.03, "#5b554b", "board")
    k.block(-2.95, -2.88, yp + 0.05, bay, 0.0, deck - 0.03, "#5b554b", "board")
    k.block(2.88, 2.95, yp + 0.05, bay, 0.0, deck - 0.03, "#5b554b", "board")
    posts = (-2.8, -1.0, 1.0, 2.8)
    for x in posts:
        k.box((x, yp + 0.12, (deck + top) / 2), (0.11, 0.11, top - deck), TR, "wood", 0.012)
        k.box((x, yp + 0.12, deck + 0.12), (0.19, 0.19, 0.24), TR, "wood", 0.02)
        k.box((x, yp + 0.12, top - 0.75), (0.18, 0.18, 0.08), TR, "wood", 0.015)
    for i, (a, b) in enumerate(zip(posts, posts[1:])):
        o = lancet(a + 0.06, b - 0.06, top - 0.72, 0.0, 0.42)
        k.tube([(p[0], yp + 0.12, p[1]) for p in o], 0.032, TR, "wood", 5)
        for p in o[2:-2:2]:
            k.bar((p[0], yp + 0.12, p[1]), (p[0], yp + 0.12, top - 0.05), 0.016, TR, "wood", 5)
        if i != 1:
            for z in (deck + 0.12, deck + 0.80):
                k.box(((a + b) / 2, yp + 0.12, z), (b - a, 0.06, 0.07), TR, "wood", 0.008)
            for x in np.arange(a + 0.2, b - 0.1, 0.17):
                if k.rnd.random() < 0.85:
                    k.box((x, yp + 0.12, deck + 0.46), (0.03, 0.03, 0.64), TR, "wood", 0.0)
    k.block(-3.1, 3.1, yp - 0.18, bay, top - 0.02, top + 0.22, TR, "wood")
    k.quads([[(-3.05, yp - 0.12, top + 0.23), (3.05, yp - 0.12, top + 0.23), (3.05, bay, top + 0.30), (-3.05, bay, top + 0.30)]], "#54585b", "steel")
    k.cresting(-3.0, 3.0, yp - 0.05, bay - 0.05, top + 0.22, 0.55, miss=0.22)
    k.wood_steps(0, yp, deck, 1.7, 3)
    k.on(0, bay, 0, lambda: k.lantern(-0.95, 0, 2.75, 1.1))
    # twin chimneys on one base, set cornerwise
    for sx, x in ((1, 3.6),):
        k.block(x - 0.85, x + 0.85, -0.42, 0.42, 7.2, 10.2, "#4f423c", "brick")
        k.block(x - 0.95, x + 0.95, -0.52, 0.52, 10.2, 10.34, "#8b8274", "stone")
        for d in (-0.45, 0.45):
            within(k, spot(x + d, 0, 10.3, 45), lambda: (k.block(-0.27, 0.27, -0.27, 0.27, 0, 2.0, "#4f423c", "brick"), k.block(-0.36, 0.36, -0.36, 0.36, 2.0, 2.16, "#4f423c", "brick"), k.lathe([(0, 0.15), (0.40, 0.12), (0.46, 0.15)], (0, 0, 2.16), "#8d5a44", "stone", "Z", 12)))
    # garden
    Z = yp - 3.0
    k.railings([(-7.0, Z), (-1.0, Z)])
    k.railings([(1.0, Z), (7.0, Z)], gone=0.14)
    k.railings([(-7.0, 1.0), (-7.0, Z)], gone=0.1)
    for x in (-1.0, 1.0):
        k.box((x, Z, 0.85), (0.42, 0.42, 1.7), "#7c776c", "stone", 0.03)
        k.box((x, Z, 1.76), (0.56, 0.56, 0.13), "#8b8679", "stone", 0.03)
        k.dome((x, Z, 1.82), (0.2, 0.2, 0.24), "#8b8679", "stone", 16, 7)
    raven(k, spot(1.0, Z, 2.03, 200))
    for i in range(6):
        k.box((k.rnd.normal(0, 0.06), yp - 1.2 - i * 0.40, 0.015), (k.rnd.uniform(1.0, 1.25), 0.36, 0.06), shade("#77736b", k.rnd.uniform(0.8, 1.1)), "stone", 0.02, ("Z", k.rnd.normal(0, 5)))
    k.dead_tree(-5.4, yp + 0.4, 7.8, (-0.18, -0.1))
    k.on(W / 2, bay, 90, lambda: k.climber([(1.3, 0.2), (1.1, 2.0), (1.35, 3.8), (0.9, 5.4), (0.5, 6.4)], 0.5, CREEPER, None, 46, -0.09))
    for x, y in ((3.6, yp + 0.6), (4.8, yp + 1.2), (-3.9, yp + 1.3)):  # box bushes gone wild
        k.clump((x, y, 0.55), (0.75, 0.65, 0.55), 150, 0.24, ("#4a4d2c", "#5c5a34", "#3d4527"), "small", -0.3)
    k.weeds(210, [(x0 - 0.6, -x0 + 0.6, -y0 + 0.1, -y0 + 0.9), (x0, -W / 2 - 0.3, bay, y0 - 0.1), (W / 2 + 0.3, -x0, bay, y0 - 0.1), (-6.9, -1.3, Z, yp), (1.3, 6.9, Z, yp), (-6.9, 6.9, Z - 0.1, Z + 0.3)], (0.3, 0.85), 180)
    return k.done("haunted_gothic", 1.5)


# -- town houses -----------------------------------------------------------------------------------------------------------
def narrow(k, x0, w, d, storeys, wall, trim, frame, states, base=0.95, matter="brick", top="gable", door="#2e3a35", bay=None, ridge=4.0, pal=SLATE, sides="lr", holes=(), hood=True, number=None):
    """One narrow house of a street, its front on y = 0 from `x0`, `w` metres wide and `d` deep. `storeys`: heights; `states`: what fills the front
    windows from the ground up; `bay`: (first, last) storeys of an oriel; `top`: `gable` on the street with stepped copings, `mansard`, `parapet`."""
    E = base + sum(storeys)
    x1 = x0 + w
    it = iter(states)
    levels = np.cumsum([base, *storeys])
    c = w * 0.66

    def front():
        q, room = [(0.55, 1.65, base, base + 2.95)], []
        for i, (z, h) in enumerate(zip(levels, storeys)):
            if bay and bay[0] <= i <= bay[1]:
                if i:
                    q.append((0.62, 1.52, z + 0.85, z + h - 0.55))
                    room.append((q[-1], z, h))
                continue
            for a in ((c - 0.62,) if i == 0 else (0.62, c - 0.45)):
                g = (a, a + (1.25 if i == 0 else 0.92), z + 0.85, z + h - 0.55)
                q.append(g)
                room.append((g, z, h))
        k.wall(w, 0, E, q, wall, matter, 0.20, (trim, "stone"))
        for g, z, h in room:
            st = next(it)
            k.opening(g, st, frame, None, 0.18, (1, 1), 2, floor=z, high=h)
            a, b, lo, hi = g
            k.block(a - 0.10, b + 0.10, -0.11, 0.18, lo - 0.12, lo, trim, "stone", "Y")
            k.block(a - 0.14, b + 0.14, -0.05, 0, hi, hi + 0.27, trim, "stone", "Y")
            if hood:
                k.block(a - 0.24, b + 0.24, -0.17, 0, hi + 0.27, hi + 0.37, trim, "stone", "Y")
                for x in (a - 0.17, b + 0.17):
                    k.box((x, -0.08, hi + 0.14), (0.12, 0.16, 0.24), trim, "stone", 0.025)
        # the door: a pointed fan light over two leaves, a surround of stone
        a, b, lo, hi = q[0]
        s = lo + 2.1
        k.hollow(q[0], 0.2)
        k.pointed(a, b, s, wall, matter, trim, deep=0.20, wide=0.20, out=0.09, tall=0.90)
        k.block(a, b, 0.16, 0.24, s - 0.05, s + 0.06, trim, "wood", "Y")
        k.pane_flat([(a, 0.22, s), (b, 0.22, s), (b, 0.22, hi), (a, 0.22, hi)], "#15181a", 1, 0.6, 0.9)
        for x in (a - 0.10, b + 0.10):
            k.block(x - 0.10, x + 0.10, -0.09, 0, 0, s, trim, "stone", "Y")
        k.block(a, b, 0.17, 0.23, lo, s - 0.05, door, "paint", "Y")
        for x in (a + 0.29, b - 0.29):
            for z0_, z1_ in ((lo + 0.15, lo + 0.80), (lo + 0.95, s - 0.18)):
                k.box((x, 0.165, (z0_ + z1_) / 2), (0.40, 0.03, z1_ - z0_), shade(door, 1.15), "paint", 0.012)
        k.dome(((a + b) / 2 + 0.08, 0.16, lo + 1.02), (0.03, 0.03, 0.03), "#8f7a3c", "steel", 10, 4, (0, -1, 0))
        k.lathe([(-0.03, 0.10), (-0.05, 0.075), (-0.03, 0.05)], ((a + b) / 2, 0.15, lo + 1.45), "#3b3a36", "cast", "Y", 16)
        if number:
            words(k, number, 0.13, "#c9b986", upright(((a + b) / 2, 0.165, s - 0.17)))
        # an area grating, courses, the damp foot
        k.block(-0.03, w + 0.03, -0.07, 0, 0, base - 0.12, shade(trim, 0.62), "stone", "Y")
        for z in (base - 0.12, *(levels[1:-1] - 0.10)):
            k.block(-0.02, w + 0.02, -0.08 if z < 1 else -0.05, 0, z, z + 0.14, trim, "stone", "Y") if z > 1 else [k.block(p, r, -0.10, 0, z, z + 0.12, trim, "stone", "Y") for p, r in ((-0.02, 0.35), (1.85, w + 0.02))]
        g = (c - 0.5, c + 0.5, 0.18, 0.62)
        k.block(g[0], g[1], -0.08, -0.071, g[2], g[3], BLACK, "plain")
        for x in np.arange(g[0] + 0.06, g[1], 0.12):
            k.bar((x, -0.10, g[2]), (x, -0.10, g[3]), 0.011, IRON, "cast", 5)
    k.on(x0, 0, 0, front)
    if bay:  # an oriel of painted wood, on brackets
        a, b = c - 1.02, c + 1.02 if c + 1.02 < w - 0.2 else w - 0.25
        z0, z1 = levels[bay[0]], levels[bay[1] + 1]
        out, col = 0.80, door
        s = 0.62
        pts = [(a, 0.0), (a + s, -out), (b - s, -out), (b, 0.0)]
        for n in range(bay[0], bay[1] + 1):
            lo, hi = levels[n], levels[n + 1]
            st = next(it)
            for j, (p, r) in enumerate(zip(pts, pts[1:])):
                L = math.hypot(r[0] - p[0], r[1] - p[1])
                h = [(0.13, L - 0.13, lo + 0.85, hi - 0.45)]

                def pane(L=L, h=h, j=j, st=st, lo=lo, hi=hi):
                    k.wall(L, lo + 0.05, hi, h, col, "paint", 0.10)
                    k.opening(h[0], st if j != 2 or st != "lit" else "broken", shade(col, 1.25), None, 0.09, (1, 1), 1, floor=lo, high=hi - lo)
                    k.box((L / 2, -0.012, lo + 0.45), (L - 0.30, 0.03, 0.52), shade(col, 1.18), "paint", 0.012)
                    for z, t in ((lo + 0.78, 0.09), (hi - 0.36, 0.08), (hi - 0.09, 0.14)):
                        k.block(-0.02, L + 0.02, -0.06, 0, z, z + t, shade(col, 1.3), "paint", "Y")
                    for x in (0.05, L - 0.05):
                        k.block(x - 0.05, x + 0.05, -0.03, 0, lo, hi, shade(col, 1.3), "paint", "Y")
                k.on(x0 + p[0], p[1], math.degrees(math.atan2(r[1] - p[1], r[0] - p[0])), pane)
        P = [(x0 + x, y) for x, y in pts]
        k.quads([[(*q, z0 + 0.05) for q in P[::-1]]], shade(col, 0.6), "paint")
        m = (x0 + (a + b) / 2, 0.0)
        for i in range(3):  # its lead roof
            p, r = P[i], P[i + 1]
            k.quads([[(p[0], p[1] - (0.08 if p[1] else 0), z1), (r[0], r[1] - (0.08 if r[1] else 0), z1), (m[0], -0.02, z1 + 0.62), (m[0], -0.02, z1 + 0.62)]], "#4d5357", "steel")
        for x in (a + 0.35, b - 0.35):
            t = np.linspace(0, math.pi / 2, 8)
            k.tube(np.column_stack([np.full(8, x0 + x), -out * 0.75 * np.sin(t) - 0.02, z0 - 0.75 + 0.78 * (1 - np.cos(t))]), 0.055, shade(col, 1.2), "wood", 6)
    # the back and the sides
    def back():
        q = [(a, a + 0.85, z + 0.9, z + h - 0.6) for z, h in zip(levels, storeys) for a in (0.7, w - 1.6)]
        k.wall(w, 0, E + (0.22 if top == "parapet" else 0), q, shade(wall, 0.92), matter, 0.18, (trim, "stone"))
        for i, g in enumerate(q):
            k.opening(g, ("broken", "boards", "lit", "broken", "boards", "broken", "lit", "broken")[(i + int(x0 * 3)) % 8], frame, None, 0.16, (1, 1), 1)
            k.block(g[0] - 0.08, g[1] + 0.08, -0.08, 0.16, g[2] - 0.1, g[2], trim, "stone", "Y")
        k.tube([(0.25, -0.08, E - 0.2), (0.25, -0.08, 0.2)], 0.05, "#35383a", "cast", 7)
    k.on(x1, d, 180, back)
    for s in "lr":
        if s in sides:
            k.on(*((x0, d, -90) if s == "l" else (x1, 0, 90)), lambda: k.wall(d, 0, E, [], shade(wall, 0.95), matter))
    # the head
    if top == "gable":
        R = E + ridge
        n = 5
        o = [(w + 0.0, E)]
        for i in range(n):  # crow steps
            u = w / 2 * (i / n)
            o += [(w - u, E + ridge * (i + 0.72) / n + 0.35), (w - u - w / 2 / n, E + ridge * (i + 0.72) / n + 0.35)]
        left = [(w - x, z) for x, z in o[::-1]]
        o = np.array(o + left[1:])
        z = E + ridge * 0.30
        g = (w / 2 - 0.42, w / 2 + 0.42, z, z + 1.35)
        for f, y in ((0, 0.0), (1, d)):
            def head():
                k.plate(o, 0.34, wall, matter, upright((0, 0.17, 0)), ([(g[0], g[2]), (g[1], g[2]), (g[1], g[3]), (g[0], g[3])][::-1],))
                k.opening(g, "lit" if f == 0 and states[-1] == "attic" else "broken", frame, None, 0.20, (1, 1), 2 if f == 0 else 1)
                k.pointed(g[0], g[1], g[3] - 0.70, wall, matter, trim, deep=0.2, wide=0.14, out=0.06, tall=0.96)
                k.block(g[0] - 0.12, g[1] + 0.12, -0.10, 0.18, g[2] - 0.12, g[2], trim, "stone", "Y")
                for p, r in zip(o, o[1:]):
                    if abs(p[1] - r[1]) < 1e-6:  # copings
                        if k.rnd.random() < 0.93:
                            k.box(((p[0] + r[0]) / 2, 0.17, p[1] + 0.05), (abs(p[0] - r[0]) + 0.12, 0.50, 0.12), shade(trim, k.rnd.uniform(0.85, 1.1)), "stone", 0.02)
            k.on(*((x0, 0, 0) if f == 0 else (x1, d, 180)), head)
        k.on(x0, 0, 0, lambda: k.block(-0.02, w + 0.02, -0.09, 0, E - 0.12, E + 0.06, trim, "stone", "Y"))
        within(k, spot((x0 + x1) / 2, d / 2, 0, 90), lambda: k.old_roof(d - 0.7, w, E, R, 0.12, 0.0, pal, 0.19, 0.22, 0.014, 0.10, 0.06, holes, "#50555a", "#5a5046", 0, False))
    elif top == "mansard":
        k.on(x0, 0, 0, lambda: k.cornice(w, E + 0.05, 0.42, 0.55, trim, "stone", 0.62))
        k.hip_roof(x0, x1, 0, d, [(-0.15, E + 0.06), (0.10, E + 0.35), (0.62, E + 2.5), (1.2, E + 2.9)], pal, 0.19, 0.22, 0.014, 0.08, "#50555a")
        from build_hamlet import gabled_dormer
        for x in (x0 + w * 0.29, x0 + w * 0.71):
            gabled_dormer(k, x, 0.10, E + 0.42, 1.15, 1.45, 1.4, frame, pal, "#6a665d", trim, "#50555a", (1, 2), trim)
        k.cresting(x0 + 1.25, x1 - 1.25, 1.25, d - 1.25, E + 2.92, 0.5, miss=0.2)
    else:
        k.on(x0, 0, 0, lambda: (k.cornice(w, E + 0.15, 0.48, 0.62, trim, "stone", 0.55), k.block(0, w, 0.0, 0.28, E - 0.01, E + 0.95, wall, matter), k.block(-0.04, w + 0.04, -0.10, 0.36, E + 0.95, E + 1.07, trim, "stone")))
        for s, x in ((0, x0), (1, x1 - 0.28)):
            k.block(x, x + 0.28, 0.28, d, E, E + 0.75, wall, matter)
            k.block(x - 0.05, x + 0.33, 0.28, d, E + 0.75, E + 0.85, trim, "stone")
        k.quads([[(x0, 0.2, E + 0.55), (x1, 0.2, E + 0.55), (x1, d, E + 0.1), (x0, d, E + 0.1)]], "#4b4d4f", "steel")
    return E


def blind(k, L, E, wall, matter="brick", sign=()) -> None:
    """What the years leave on a wall without windows, drawn on y = 0: mended patches, soot under the eave, damp at the foot, the iron crosses
    that hold the floors, and `sign`: lines (text, height of the letters, z) of an advert painted long ago, half gone."""
    r = k.rnd

    def patch(x, z, a, b, color, y):
        t = np.linspace(0, TAU, 25, endpoint=False)
        o = np.column_stack([a * np.cos(t), b * np.sin(t)]) * (1 + 0.22 * np.sin(2 * t + x) + 0.13 * np.sin(5 * t + z) + r.normal(0, 0.05, 25))[:, None]
        o = np.column_stack([np.clip(o[:, 0] + x, 0.05, L - 0.05), np.clip(o[:, 1] + z, 0.02, E - 0.02)])
        k.plate(o, 0.006, color, matter, upright((0, y, 0)))
    for i in range(9):
        patch(r.uniform(0.8, L - 0.8), r.uniform(1.6, E - 1.2), r.uniform(0.5, 1.5), r.uniform(0.35, 1.0), shade(wall, (0.80, 1.16, 0.88, 1.08)[i % 4]), -0.004 - 0.002 * (i % 3))
    for x in np.arange(0.7, L, 1.5):
        patch(x, E - 0.1, r.uniform(0.7, 1.0), r.uniform(0.35, 0.9), shade(wall, r.uniform(0.62, 0.78)), -0.011)
        patch(x, 0.1, r.uniform(0.8, 1.0), r.uniform(0.4, 0.95), mixed(wall, "#4d5238", 0.45), -0.012)
    for text, h, z in sign:
        k.quads([[(0.9, -0.0145, z - h * 0.75), (L - 0.9, -0.0145, z - h * 0.75), (L - 0.9, -0.0145, z + h * 0.75), (0.9, -0.0145, z + h * 0.75)]], mixed(wall, "#2f3436", 0.55), matter)
        words(k, text, h, mixed(wall, "#c9bd9c", 0.62), upright((L / 2, -0.017, z)))
    for z in (3.9, 7.1):
        if z < E - 1:
            for x in np.linspace(1.2, L - 1.2, 4):
                for t in (45, -45):
                    c, q = math.cos(math.radians(t)) * 0.24, math.sin(math.radians(t)) * 0.24
                    slat(k, (x - c, -0.035, z - q), (x + c, -0.035, z + q), 0.07, 0.03, (0, -1, 0), "#2f2a27", "cast")


def mixed(a, b, t):
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (1, 3, 5))


def haunted_townhouse():
    """A narrow town house left standing alone, 6.2 m wide, 10.8 m deep, 15.8 m to its crow-stepped gable: brick black with soot, an oriel of dark
    green wood over two floors, a pointed door up six steps between iron rails, and on its flank the ghost of the house next door: a lower gable
    of old plaster, two fireplaces hanging in the air, the stumps of its walls."""
    k = Hollow(883)
    WALL, TRIM = "#55463f", "#8d8576"
    w, d = 6.2, 10.8

    def house():
        E = narrow(k, -w / 2, w, d, (3.6, 3.3, 3.0), WALL, TRIM, "#8e897a", ("lit", "boards", "boards", "broken", "lit", "broken", "attic"), bay=(1, 2), ridge=3.6, number="13", holes=[(1, 3.0, 2.2, 0.9, 1.0)])
        # the flank, once hidden by a neighbour
        def flank():
            t, x0, x1 = 0.012, 1.4, 8.6
            for a, b, c, e, col, m in ((x0, x1, 0.0, 3.4, "#8b8472", "stone"), (x0, x1, 3.62, 6.4, "#7d7a80", "stone")):
                k.plate([(a, c), (b, c), (b, e), (a, e)] if k.rnd.random() < 0 else [(a, c), (b, c), (b, c + (e - c) * 0.45), (b - 0.5, c + (e - c) * 0.62), (b - 0.35, e), (a + 2.7, e), (a + 2.3, e - 0.6), (a + 1.5, e - 0.35), (a, e)], 0.02, col, m, upright((0, -t, 0)))
            k.plate([(x0, 6.55), (x1, 6.55), ((x0 + x1) / 2, 9.2)], 0.02, "#76705f", "stone", upright((0, -t, 0)))
            for s in (-1, 1):  # the scar of its roof
                a, b = np.array([(x0 + x1) / 2 + s * 3.75, -0.05, 6.45]), np.array([(x0 + x1) / 2, -0.05, 9.32])
                slat(k, a, b, 0.16, 0.08, (0, -1, 0), "#59544a", "stone")
            for x in np.arange(x0 + 0.3, x1, 0.55):  # pockets of its joists
                k.block(x, x + 0.16, -0.03, -0.02, 3.42, 3.60, BLACK, "plain")
                if k.rnd.random() < 0.35:
                    k.box((x + 0.08, -0.20 * k.rnd.uniform(0.6, 1.8), 3.51), (0.15, 0.6, 0.17), "#544638", "wood", 0.01)
            for z in (0.0, 3.65):  # two fireplaces, one above the other
                k.block(4.3, 5.7, -0.16, 0, z, z + 1.35, "#746c5e", "stone", "Y")
                k.block(4.6, 5.4, -0.165, -0.16, z + 0.02, z + 0.95, BLACK, "plain", "Y")
                k.block(4.15, 5.85, -0.28, 0, z + 1.35, z + 1.46, "#8b8274", "stone", "Y")
            k.block(4.35, 5.65, -0.10, 0, 5.1, 8.9, "#4c3a36", "brick", "Y")
        k.on(w / 2, 0, 90, flank)
        for y0, y1, h in ((1.0, 1.35, 1.9), (8.35, 8.75, 1.2)):  # stumps of its walls
            for i in range(9):
                x = w / 2 + i * 0.30
                t = h * (1 - i / 9) ** 0.8 * k.rnd.uniform(0.75, 1.1) + 0.12
                k.block(x, x + 0.31, y0, y1, 0, t, shade("#5e4c44", k.rnd.uniform(0.85, 1.1)), "brick", "z")
        k.on(-w / 2, 0, 0, lambda: (k.stoop(0.55, 1.65, 0.95, 2.0, "#77736a", "#24221f"), k.lantern(2.15, 0, 3.6, 1.25)))
        for y, h in ((2.6, 2.9), (8.6, 2.4)):
            k.stack(-w / 2 + 0.5, y, E - 0.4, E + 1.6 + h, 0.8, 1.15, "#4f423c", pots=2)
        k.stack(w / 2 - 0.45, 6.0, E - 0.4, E + 3.6, 0.75, 1.3, "#4f423c", pots=2)
        k.railings([(-w / 2 + 2.05, -1.55), (w / 2, -1.55), (w / 2, -0.1)], 1.15, 0.05)
        k.on(-w / 2, d, -90, lambda: blind(k, d, E, WALL, sign=(("MORTLOCK & SONS", 0.62, 8.6), ("COFFINS", 1.05, 6.0), ("MADE TO MEASURE", 0.46, 4.75))))
        k.on(-w / 2, d, -90, lambda: k.climber([(1.0, 0.1), (1.3, 1.8), (0.8, 3.4), (1.7, 5.0)], 0.85, CREEPER, None, 60, -0.09))
        k.pickets([(w / 2 + 3.2, 0.9), (w / 2 + 3.2, d)], "#6b6257", 1.5, 0.3)
        k.rubble_heap(w / 2 + 1.6, 4.6, 1.5, 3.2, 70, "#5e4c44", 0.75, 0.34)
        k.weeds(130, [(w / 2 + 0.2, w / 2 + 3.1, 1.2, d), (-w / 2 - 0.5, -w / 2 - 0.05, 0, d), (-w / 2, w / 2, d + 0.1, d + 0.8)], (0.35, 0.95), 60)
        k.weeds(26, [(-w / 2 + 2.1, w / 2, -1.45, -0.1)], (0.25, 0.6), 40)
    k.place(house, (-1.5, -d / 2, 0))
    return k.done("haunted_townhouse", 1.6)


def haunted_stockhouse():
    """A narrow house of yellow stock brick black with smoke, 6.6 x 10.2 m, 13.9 m to the iron lace of its mansard, chimneys above: an oxblood door
    up five steps, a one-storey oriel, blind flanks with their patches and iron crosses, a yard of pales with a bare tree behind."""
    k = Hollow(889)
    WALL, TRIM, w, d = "#625c49", "#96907f", 6.6, 10.2

    def house():
        E = narrow(k, -w / 2, w, d, (3.5, 3.2, 2.9), WALL, TRIM, "#3b3934", ("broken", "lit", "broken", "boards", "lit", "boards"), 0.85, "brick", "mansard", "#4b2a28", bay=(1, 1), pal=("#454039", "#3b3732", "#504a42", "#48433f"), number="4")
        k.on(-w / 2, 0, 0, lambda: (k.stoop(0.55, 1.65, 0.85, 1.8, "#77736a", "#24221f"), k.lantern(2.15, 0, 3.5, 1.2)))
        k.on(-w / 2, d, -90, lambda: (blind(k, d, E, WALL), k.climber([(7.6, 0.1), (7.1, 2.6), (7.9, 5.2), (6.6, 7.8), (7.0, 9.6)], 0.95, CREEPER, None, 90, -0.09)))
        k.on(w / 2, 0, 90, lambda: blind(k, d, E, WALL))
        for x, y in ((-w / 2 + 0.45, 6.4), (w / 2 - 0.45, 3.2)):
            k.stack(x, y, E - 0.4, E + 4.6, 0.75, 1.25, "#544f42", pots=2)
        k.railings([(-w / 2 + 2.05, -1.4), (w / 2, -1.4), (w / 2, -0.1)], 1.1, 0.12)
        k.pickets([(w / 2, d), (w / 2, d + 3.0), (-w / 2, d + 3.0), (-w / 2, d)], "#645b50", 1.6, 0.14)
        k.dead_tree(1.2, d + 1.6, 6.0, (-0.1, 0.1))
        k.weeds(90, [(-w / 2, w / 2, d + 0.1, d + 2.9), (-w / 2 - 0.5, -w / 2 - 0.05, 0, d), (w / 2 + 0.05, w / 2 + 0.5, 0, d)], (0.35, 0.95), 60)
        k.weeds(24, [(-w / 2 + 2.1, w / 2, -1.3, -0.1)], (0.25, 0.6), 30)
    k.place(house, (0, -d / 2 - 0.6, 0))
    return k.done("haunted_stockhouse", 1.6)


def haunted_terrace():
    """Three narrow houses of one street, none like the next, 17.4 m of front, 9.6 m deep: ochre render under a mansard with its iron lace, tall
    brown brick with a crow-stepped gable (14.9 m), slate-grey render behind a parapet, sunk by a hand on its side."""
    k = Hollow(884)

    def row():
        a = narrow(k, -8.7, 5.9, 9.6, (3.5, 3.2), "#857a5f", "#a39a86", "#59544a", ("lit", "broken", "lit"), 0.75, "stone", "mansard", "#4a2c2a", pal=("#3c3b42", "#45434a", "#35353c", "#4e4a4c"), sides="l", number="7")
        b = narrow(k, -2.8, 5.4, 9.6, (3.5, 3.1, 2.8), "#4c413c", "#8a7f6e", "#a29a88", ("boards", "boards", "lit", "broken", "attic"), 0.9, "brick", "gable", "#27303a", (1, 1), 3.4, number="9", holes=[(1, 6.6, 2.0, 0.8, 0.8)])
        f = len(k.v)
        c = narrow(k, 2.6, 6.1, 9.6, (3.4, 3.1, 2.7), "#7a766b", "#a7a294", "#3a3d3c", ("broken", "lit", "boards", "broken", "lit"), 0.7, "stone", "parapet", "#3d4a3c", sides="r", hood=False, number="11")
        k.bend(f, lambda v: v + np.column_stack([v[:, 2] * 0.014, v[:, 2] * -0.004, 0 * v[:, 2]]))  # it leans away from the others
        for x, z in ((-8.7, 0.75), (-2.8, 0.9), (2.6, 0.7)):
            k.on(x, 0, 0, lambda: k.stoop(0.55, 1.65, z, 1.6, "#7b776d", "#24221f"))
        k.on(-2.8, 0, 0, lambda: k.lantern(2.1, 0, 3.6, 1.2))
        k.stack(-3.1, 4.6, a - 0.5, a + 5.2, 0.8, 1.5, "#4d423d", pots=3)
        k.stack(2.75, 6.2, c - 0.5, c + 3.6, 0.75, 1.4, "#4d423d", pots=2)
        k.stack(8.15, 3.2, c - 0.4, c + 2.9, 0.7, 1.2, "#5a5652", "stone", pots=2)
        for p, q in ((-6.75, -2.85), (-0.85, 2.55), (4.55, 8.7)):
            k.railings([(p, -1.2), (q, -1.2)], 1.05, 0.1)
        # plaster that fell: the brick shows
        for x, z, r in ((-6.55, 5.0, 0.70), (-3.25, 2.2, 0.38), (5.15, 5.3, 0.62), (8.05, 1.75, 0.50), (7.95, 8.4, 0.42)):
            t = np.linspace(0, TAU, 27, endpoint=False)
            o = np.column_stack([r * np.cos(t), 0.72 * r * np.sin(t)]) * (k.rnd.uniform(0.80, 1.12, 27) * (1 + 0.28 * np.sin(2 * t + x) + 0.16 * np.sin(5 * t + z)))[:, None]
            k.plate(o, 0.02, "#6d574b", "brick", upright((x + z * 0.014 * (x > 2.6), -0.008 - z * 0.004 * (x > 2.6), z)))
        k.on(8.7, 0, 90, lambda: k.climber([(6.5, 0.1), (6.1, 2.2), (7.0, 4.6), (5.6, 6.9)], 0.8, CREEPER, None, 60, -0.16))
        k.on(-8.7, 9.6, -90, lambda: k.climber([(2.2, 0.1), (2.6, 2.6), (1.8, 5.0)], 0.7, CREEPER, None, 50, -0.09))
        k.on(-8.7, 9.6, -90, lambda: blind(k, 9.6, a, "#857a5f", "stone"))
        k.on(8.7 + 0.004, 0, 90, lambda: blind(k, 9.6, c - 0.5, "#7a766b", "stone"))
        # the yards behind
        k.pickets([(8.7, 9.7), (8.7, 13.4), (-8.7, 13.4), (-8.7, 9.7)], "#645b50", 1.6, 0.12)
        for x in (-2.8, 2.6):
            k.pickets([(x, 9.7), (x, 13.4)], "#645b50", 1.5, 0.1)
        k.dead_tree(-5.8, 11.6, 5.2, (0.1, 0.2))
        k.weeds(150, [(-8.6, 8.6, 9.8, 13.3)], (0.35, 0.95), 90)
        k.weeds(40, [(-6.7, -2.9, -1.1, -0.1), (-0.8, 2.5, -1.1, -0.1), (4.6, 8.6, -1.1, -0.1)], (0.25, 0.6), 50)
    k.place(row, (0, -5.9, 0))
    return k.done("haunted_terrace", 1.6)


# -- the inn ---------------------------------------------------------------------------------------------------------------
def haunted_inn():
    """The Crooked Crow, a coaching inn, 14.5 x 8.8 m, 12.6 m to its ridge: a ground floor of field stones with a carriage arch, a jettied floor of
    black oak and dirty plaster, a cross gable that leans over the street, a roof as wavy as a blanket, lit leaded windows, the sign on its iron."""
    k = Hollow(885)
    ST, OAKS, PL, FR, PAL = "#7b7468", "#3a3029", "#a89d86", "#4a3d31", ("#5b4a40", "#4f4038", "#67544a", "#453a35", "#6e5d50", "#575049")
    X, Y, G, E, R, J = 14.0, 8.2, 3.15, 6.1, 11.6, 0.42
    x0, y0 = -X / 2, -Y / 2
    arch = (9.6, 12.4, 0.02, 2.95)

    def ground(L, s):
        q = {"f": [(1.0, 2.7, 1.05, 2.25), (3.55, 4.65, 0.15, 2.45), (5.6, 7.3, 1.05, 2.25), arch], "b": [(2.0, 3.2, 1.05, 2.2), (6.2, 7.2, 0.1, 2.3), (9.6, 10.8, 1.05, 2.2)], "l": [(3.2, 4.8, 1.05, 2.25)], "r": []}[s]
        k.wall(L, 0, G, q, ST, "rubble", 0.32, (shade(ST, 0.9), "stone"))
        k.quoin(L, 0, G, "#8d8472")
        for i, h in enumerate(q):
            if h[1] - h[0] > 2.5:
                continue
            if h[2] < 0.5:
                k.hollow(h, 0.3)
                k.planks(h[0] + 0.03, h[1] - 0.03, h[2], h[3], "#4d3a2c", y=0.24)
                k.beam((h[0] - 0.25, h[3] + 0.10), (h[1] + 0.25, h[3] + 0.10), 0.24, 0.09, OAKS)
            else:
                k.casement(h, 0.24, FR, (3, 4), 2, floor=0.2, high=2.9, sill="#8d8472")
                k.beam((h[0] - 0.22, h[3] + 0.10), (h[1] + 0.22, h[3] + 0.10), 0.22, 0.06, OAKS)
        if s == "f":  # the carriage arch: one leaf ajar on the dark yard
            a, b, c, d = arch
            k.arch(a, b, 1.95, ST, "rubble", "#8d8472", 0.32, 1.0, 14, 0.30)
            k.quads([[(a - 0.02, 3.4, 0.03), (b + 0.02, 3.4, 0.03), (b + 0.02, 3.4, d), (a - 0.02, 3.4, d)], [(a, 0.3, 0.03), (a, 3.4, 0.03), (a, 3.4, d), (a, 0.3, d)], [(b, 3.4, 0.03), (b, 0.3, 0.03), (b, 0.3, d), (b, 3.4, d)], [(a, 3.4, d), (b, 3.4, d), (b, 0.3, d), (a, 0.3, d)]], "#1b1815", "wood")
            within(k, Matrix.Translation((a + 0.05, 0.36, 0)) @ Matrix.Rotation(math.radians(62), 4, "Z"), lambda: k.planks(0, 1.32, 0.06, 2.75, "#4a3a2e", y=0, arch=0.7, light=False))
            k.planks((a + b) / 2, b - 0.03, 0.06, 2.55, "#4a3a2e", y=0.36, light=False)
    k.around(x0, -x0, y0, -y0, ground)
    first = len(k.v)
    ux0, ux1, uy0, uy1 = x0 - J, -x0 + J, y0 - J, -y0

    def upper(L, s):
        q = {"f": [(6.35, 7.75, 4.15, 5.35), (9.6, 11.0, 4.15, 5.35), (12.4, 13.5, 4.15, 5.35)], "b": [(1.6, 2.8, 4.15, 5.3), (6.0, 7.2, 4.15, 5.3), (11.2, 12.4, 4.15, 5.3)], "l": [(1.6, 2.7, 4.15, 5.3), (5.6, 6.7, 4.15, 5.3)], "r": [(1.6, 2.7, 4.15, 5.3), (5.6, 6.7, 4.15, 5.3)]}[s]
        n = max(4, round(L / 1.25))
        xs = [L * i / n for i in range(1, n)]
        ps = [0.12, *[x for x in xs if all(not (h[0] - 0.2 < x < h[1] + 0.2) for h in q)], *[e for h in q for e in (h[0] - 0.12, h[1] + 0.12)], L - 0.12]
        br = [((0.25, G + 0.35), (1.35, 4.0)), ((L - 0.25, G + 0.35), (L - 1.35, 4.0)), ((0.25, E - 0.25), (1.3, 4.25)), ((L - 0.25, E - 0.25), (L - 1.3, 4.25))]
        k.frame_wall(L, G, E, ps, (4.05,), br, q, shade(PL, k.rnd.uniform(0.92, 1.05)), 0.21, 0.16, OAKS)
        for i, h in enumerate(q):
            st = {"f": ("lit", "boards", "lit"), "b": ("broken", "lit", "boards"), "l": ("lit", "broken"), "r": ("boards", "lit")}[s][i]
            k.casement(h, 0.09, FR, (2, 3), 2, floor=3.3, high=2.7) if st == "lit" else k.opening(h, st, FR, None, 0.09)
        for x in np.arange(0.35, L, 0.62):  # the joists of the jetty
            if s == "f":
                k.box((x, J / 2 - 0.10, G - 0.02), (0.17, J + 0.42, 0.21), OAKS, "wood", 0.02)
        if s in "lr":
            g = (L / 2 - 0.55, L / 2 + 0.55, 7.7, 8.75)
            k.gable(L, E, R - 0.12, [g], shade(PL, 0.95), oak=OAKS, struts=6)
            k.opening(g, "broken" if s == "l" else "lit", FR, None, 0.08)
    k.around(ux0, ux1, uy0, uy1, upper)
    k.quads([[(ux0, uy1, G - 0.01), (ux1, uy1, G - 0.01), (ux1, uy0, G - 0.01), (ux0, uy0, G - 0.01)]], "#2c2521", "wood")
    within(k, spot(0, (uy0 + uy1) / 2), lambda: k.old_roof(ux1 - ux0, uy1 - uy0, E, R, 0.45, 0.35, PAL, 0.17, 0.20, 0.016, 0.42, 0.10, [(-1, 4.2, 3.6, 1.1, 0.9)], "#574439", "#42372f"))
    # the cross gable on the street
    gx0, gw, gy, GE, GR = -6.6, 5.2, uy0 - 0.85, 7.4, 12.5

    def cross():
        w = gw
        k.frame_wall(w, G + 0.05, GE, (0.12, 1.1, w / 2 - 1.05, w / 2 + 1.05, w - 1.1, w - 0.12), (4.1, 6.2), (((0.2, 4.2), (1.05, 6.0)), ((w - 0.2, 4.2), (w - 1.05, 6.0))), [(w / 2 - 0.92, w / 2 + 0.92, 4.35, 5.85)], PL, 0.22, 0.16, OAKS)
        k.casement((w / 2 - 0.92, w / 2 + 0.92, 4.35, 5.85), 0.09, FR, (2, 4), 3, floor=3.3, high=2.8)
        g = (w / 2 - 0.62, w / 2 + 0.62, 7.75, 8.95)
        k.gable(w, GE, GR - 0.12, [g], PL, oak=OAKS, struts=5)
        k.casement(g, 0.08, FR, (2, 3), 2, floor=6.9, high=2.8)
        for x in np.arange(0.3, w, 0.62):
            k.box((x, 0.45, G + 0.02), (0.17, 1.25, 0.2), OAKS, "wood", 0.02)
        for x in (0.15, w - 0.15):  # brackets under the corners
            slat(k, (x, 1.27, 2.15), (x, 0.06, G - 0.05), 0.17, 0.17, (0, -1, 1), OAKS, "wood")
    k.on(gx0, gy, 0, cross)
    for t, x, y in ((-90, gx0, uy0 + 0.1), (90, gx0 + gw, gy)):
        k.on(x, y, t, lambda: k.wall(0.95, G + 0.05, GE, [], PL, "stone"))
        k.on(x, y + (0 if t > 0 else 2.0), t, lambda: k.wall(2.6, E, GE, [], PL, "stone"))
    k.quads([[(gx0, uy0, G + 0.04), (gx0 + gw, uy0, G + 0.04), (gx0 + gw, gy, G + 0.04), (gx0, gy, G + 0.04)]], "#2c2521", "wood")
    within(k, spot(gx0 + gw / 2, gy + 3.0, 0, 90), lambda: k.old_roof(6.0, gw, GE, GR, 0.38, 0.38, PAL, 0.17, 0.20, 0.016, 0.10, 0.10, (), "#574439", "#42372f", 0, False))
    k.on(gx0 + gw, gy + 6.0, 180, lambda: k.gable(gw, GE, GR - 0.12, (), PL, "stone"))
    from build_hamlet import bench, gabled_dormer
    gabled_dormer(k, 4.6, uy0 + 0.55, E + 0.55, 1.6, 1.3, 2.0, FR, PAL, PL, OAKS, "#574439", (2, 3), "#42372f")
    k.stack(6.3, 1.2, G, 13.6, 1.15, 0.85, "#574840", pots=3)
    k.stack(-2.2, 2.4, 8.0, 12.9, 0.85, 0.75, "#574840", pots=2)
    k.bend(first, lambda v: v + np.column_stack([0.030 * np.maximum(v[:, 2] - G, 0) + 0.05 * np.sin(v[:, 2] * 0.7), -0.018 * np.maximum(v[:, 2] - G, 0), 0.05 * np.sin(v[:, 0] * 0.45)]))  # two centuries of settling
    # the sign, the lamps, what stands before the door
    sx = -0.85

    def sign():
        k.bar((sx, uy0 + 0.1, 5.15), (sx, uy0 - 1.75, 5.15), 0.030, IRON, "cast", 8)
        t = np.linspace(0, 1.6 * math.pi, 22)
        k.tube(np.column_stack([np.full(22, sx), uy0 - 0.62 - 0.36 * (1 - t / 7) * np.cos(t), 4.72 + 0.36 * (1 - t / 7) * np.sin(t)]), 0.016, IRON, "cast", 5)
        k.tube([(sx, uy0 - 0.05, 4.2), (sx, uy0 - 0.65, 4.6), (sx, uy0 - 1.5, 5.12)], 0.02, IRON, "cast", 6)
        for y in (-0.55, -1.55):
            k.bar((sx, uy0 + y, 5.13), (sx, uy0 + y, 4.88), 0.010, IRON, "cast", 5)
        within(k, Matrix.Translation((sx, uy0 - 1.05, 4.88)) @ Matrix.Rotation(math.radians(7), 4, "Y"), lambda: (
            k.box((0, 0, -0.62), (0.055, 1.22, 1.24), "#2a2f2a", "wood", 0.012),
            [k.box((0, y, z), (0.09, a, b), "#6d5a34", "wood", 0.01) for y, z, a, b in ((0, -0.03, 1.26, 0.07), (0, -1.21, 1.26, 0.07), (-0.6, -0.62, 0.07, 1.24), (0.6, -0.62, 0.07, 1.24))],
            [words(k, q, h, "#c8b27a", upright((s * 0.030, 0, -0.62), (s, 0, 0)), y=y) for s in (-1, 1) for q, h, y in (("THE", 0.10, 0.40), ("CROOKED", 0.155, 0.17), ("CROW", 0.20, -0.12), ("BEDS  ALES", 0.075, -0.42))]))
    sign()
    raven(k, spot(sx, uy0 - 1.3, 5.17, -70))
    k.on(x0, y0, 0, lambda: (k.lantern(3.2, 0, 2.55, 1.3), k.lantern(9.2, 0, 2.7, 1.3)))
    for x, y, h in ((-6.4, y0 - 0.45, 0.85), (-5.75, y0 - 0.4, 0.85), (-6.1, y0 - 0.95, 0.8)):
        k.barrel(x, y, 0, h, 0.30)
    k.barrel(1.6, y0 - 0.75, 0, 0.85, 0.30, lying=12)
    bench(k, 0.4, y0 - 0.4, 0, 1.7, "#5d5144")
    k.block(-3.6, -2.2, y0 - 0.55, y0, 0, 0.13, "#77736a", "stone")

    def wheel():
        t = np.linspace(0, TAU, 25)
        k.tube(np.column_stack([0.62 * np.cos(t), 0 * t, 0.62 * np.sin(t)]), 0.045, "#54483c", "wood", 6, False)
        for i in range(10):
            a = TAU * i / 10
            if i != 3:
                k.bar((0.1 * math.cos(a), 0, 0.1 * math.sin(a)), (0.6 * math.cos(a), 0, 0.6 * math.sin(a)), 0.022, "#54483c", "wood", 5)
        k.lathe([(-0.1, 0.0), (-0.1, 0.07), (0.1, 0.07), (0.1, 0.0)], (0, 0, 0), "#3f362d", "wood", "Y", 10)
    within(k, spot(2.15, y0 - 0.22, 0.63, 0, 1, -13), wheel)
    pumpkin(k, -1.75, y0 - 0.45, 0, 0.20, 12, step=0.012)
    pumpkin(k, -1.3, y0 - 0.35, 0, 0.13, -15, step=0.010)
    k.on(-x0, y0, 90, lambda: k.climber([(6.8, 0.1), (6.5, 1.6), (7.1, 3.0)], 0.7, CREEPER, None, 60, -0.12))
    k.weeds(150, [(x0 - 0.7, x0 - 0.1, y0, -y0), (-x0 + 0.1, -x0 + 0.7, y0, -y0), (x0, -x0, -y0 + 0.1, -y0 + 0.9), (x0, -3.8, y0 - 0.25, y0 - 0.05)], (0.3, 0.8))
    fallen(k, 130, lambda: (k.rnd.uniform(x0, -x0), y0 - 0.1 - abs(k.rnd.normal(0, 1.0)), 0.03), 0.10)
    return k.done("haunted_inn", 1.7)


# -- the chapel in ruins ---------------------------------------------------------------------------------------------------
def haunted_chapel():
    """A chapel without its roof, 9.6 x 16 m: the west front still stands to 11 m, one shoulder fallen, a pointed door in three orders, the great
    window empty but for two mullions; a stair turret with half its cap; side walls that go down like broken teeth, buttresses, two trusses left
    with a rag of slates, a floor of ledger stones under grass, an altar where somebody lights candles, graves before the door."""
    k = Hollow(886)
    ST, DR = "#78766b", "#958e7c"
    T = 0.85  # how thick the walls are
    XW, YF, YB = 4.4, -6.2, 7.4

    def teeth(p, step=0.42):
        """The broken top of a wall: its corners given from right to left, stones left standing between them."""
        out = [p[0]]
        for a, b in zip(p, p[1:]):
            n = max(1, round(abs(b[0] - a[0]) / step))
            for i in range(1, n + 1):
                t = (i + (k.rnd.uniform(-0.34, 0.34) if i < n else 0)) / n
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t + (k.rnd.normal(0, 0.2) if i < n else 0)
                out += [(x, out[-1][1]), (x, z)]
        keep = [out[0]]
        for q in out[1:]:
            if math.hypot(q[0] - keep[-1][0], q[1] - keep[-1][1]) > 0.02:
                keep.append(q)
        return keep

    def hole(a, b, c, spring, tall=1.0):
        return np.vstack([[(a, c), (b, c)], lancet(a, b, spring, 0, tall)])

    def dressing(a, b, c, spring, wide=0.24, out=0.07, tall=1.0, sill=True, y=0.0, color=DR):
        """The cut stones round an opening, on both faces of the wall."""
        o, i = hole(a, b, c, spring, tall), lancet(a, b, spring, wide, tall)
        ring = np.vstack([[(a - wide, c), (a, c)], lancet(a, b, spring, 0, tall)[::-1], [(b, c), (b + wide, c)], i])
        for f, yy in ((1, y - out / 2 + 0.01), (0, T + out / 2 - 0.01)):
            k.plate(ring, out, color, "stone", upright((0, yy, 0)))
        if sill:
            k.box(((a + b) / 2, T / 2, c - 0.09), (b - a + 0.5, T + 0.22, 0.18), shade(color, 0.92), "stone", 0.03)

    def ruin(L, top, holes, moss=True):
        """A wall drawn on y = 0, `T` thick, its head broken along `top`."""
        o = np.array([(0, 0), (L, 0), *top])
        k.plate(o, T, ST, "rubble", upright((0, T / 2, 0)), [h[::-1] for h in holes])
        for a, b in zip(top, top[1:]):
            if abs(a[1] - b[1]) < 0.02 and abs(a[0] - b[0]) > 0.15:  # loose stones, moss, grass on every step
                w = abs(a[0] - b[0])
                x = (a[0] + b[0]) / 2
                if k.rnd.random() < 0.75:
                    h = k.rnd.uniform(0.14, 0.30)
                    k.box((x, T / 2 + k.rnd.normal(0, 0.05), a[1] + h / 2 - 0.02), (w * 0.92, T * k.rnd.uniform(0.55, 0.95), h), shade(ST, k.rnd.uniform(0.75, 1.12)), "stone", 0.04, ("Z", k.rnd.normal(0, 4)))
                elif k.rnd.random() < 0.8:
                    k.clump((x, T / 2, a[1] + 0.05), (w * 0.5, T * 0.42, 0.08), 26, 0.14, MOSS, "small", -0.1)
                if k.rnd.random() < 0.22:
                    k.grass(x, T / 2, a[1], 0.42, DRY, 4)
        gate = [h for h in holes if h[0][1] < 0.5]
        for p, q in ((-0.06, gate[0][0][0] - 0.75), (gate[0][1][0] + 0.75, L + 0.06)) if gate else ((-0.06, L + 0.06),):
            k.block(p, q, -0.12, 0, 0, 0.55, shade(ST, 0.88), "rubble", "Y")

    # the west front, seen from the street
    W = 2 * XW + 0.4
    m = W / 2

    def front():
        right = [(W, 4.1), (W - 0.7, 5.0), (W - 1.4, 5.5), (W - 1.9, 7.0), (m + 1.9, 7.9), (m + 1.0, 9.6), (m + 0.1, 10.9)]
        left = [(m - 0.35, 10.7), (m - 1.5, 9.2), (0.9, 6.9), (0.0, 5.9)]
        top = teeth(right, 0.40) + teeth(left, 0.55)
        gate, light = (m - 0.95, m + 0.95, 0.10, 2.05), (m - 1.35, m + 1.35, 4.15, 6.0)
        ruin(W, top, [hole(*gate), hole(*light)])
        for i, (e, y) in enumerate(((0.0, 0.0), (0.24, -0.10), (0.46, -0.20))):  # three orders round the door
            a, b, c, s = gate
            ring = np.vstack([[(a - e - 0.24, 0.0), (a - e, 0.0)], lancet(a, b, s, e)[::-1], [(b + e, 0.0), (b + e + 0.24, 0.0)], lancet(a, b, s, e + 0.24)])
            k.plate(ring, 0.12, shade(DR, 0.96 + 0.05 * i), "stone", upright((0, y - 0.02, 0)))
            if i:
                for x in (a - e + 0.02, b + e - 0.02):  # thin shafts
                    k.lathe([(0.0, 0.10), (0.12, 0.11), (0.18, 0.065), (1.80, 0.062), (1.84, 0.085), (2.02, 0.12), (2.08, 0.12)], (x, y - 0.10, 0), shade(DR, 0.9), "stone", "Z", 10)
        k.block(m - 1.6, m + 1.6, -0.7, 0.0, 0.0, 0.10, "#6f6c62", "stone")
        dressing(*light, 0.30, 0.10)
        a, b, c, s = light
        for x, z in ((a + 0.9, 7.05), (b - 0.9, 5.6)):  # what is left of the tracery
            k.box((x, T / 2, (c + z) / 2), (0.15, 0.30, z - c), DR, "stone", 0.03)
        t = np.linspace(0, 1.05, 9)
        k.tube(np.column_stack([a + 1.8 - 1.8 * np.cos(t), np.full(9, T / 2), s + 1.8 * np.sin(t) * 0.80]), 0.085, DR, "stone", 6)
        k.tube(np.column_stack([a + 0.9 - 0.9 * (1 - np.cos(t * 1.1)) , np.full(9, T / 2), 6.1 + 0.95 * np.sin(t * 1.1)]), 0.075, DR, "stone", 6)
        for z0, z1 in ((3.55, 3.78),):  # a string course, broken on the right
            k.block(0.0, W - 1.3, -0.14, 0, z0, z1, DR, "stone", "Y")
        for i in range(9):  # empty corbels, a small niche
            k.box((0.5 + i * 1.0, -0.12, 3.42), (0.20, 0.26, 0.24), shade(DR, 0.9), "stone", 0.05)
        for x, h in ((0.35, 5.0), (W - 0.35, 3.3)):  # corner buttresses
            for w, d, z0, z1 in ((0.85, 1.05, 0, h * 0.55), (0.75, 0.65, h * 0.55, h)):
                k.block(x - w / 2, x + w / 2, -d, 0, z0, z1, ST, "rubble", "Yz")
                k.quads([[(x - w / 2 - 0.04, -d - 0.05, z1), (x + w / 2 + 0.04, -d - 0.05, z1), (x + w / 2 + 0.04, -d + 0.42, z1 + 0.38), (x - w / 2 - 0.04, -d + 0.42, z1 + 0.38)], [(x - w / 2 - 0.04, 0, z1), (x - w / 2 - 0.04, -d - 0.05, z1), (x - w / 2 - 0.04, -d + 0.42, z1 + 0.38), (x - w / 2 - 0.04, 0, z1 + 0.38)], [(x + w / 2 + 0.04, -d - 0.05, z1), (x + w / 2 + 0.04, 0, z1), (x + w / 2 + 0.04, 0, z1 + 0.38), (x + w / 2 + 0.04, -d + 0.42, z1 + 0.38)], [(x - w / 2 - 0.04, -d + 0.42, z1 + 0.38), (x + w / 2 + 0.04, -d + 0.42, z1 + 0.38), (x + w / 2 + 0.04, 0, z1 + 0.40), (x - w / 2 - 0.04, 0, z1 + 0.40)]], DR, "stone")
        k.climber([(7.6, 0.1), (7.3, 1.6), (7.9, 3.0), (7.4, 4.4), (7.0, 5.6)], 0.9, CREEPER, None, 90, -0.10)
        k.climber([(6.8, 5.3), (6.2, 6.8), (5.6, 8.4)], 0.5, CREEPER, None, 60, -0.10)
    k.on(-W / 2, YF, 0, front)
    # the long walls
    L = YB - YF - T
    low = lambda xs: [hole(x - 0.42, x + 0.42, 1.5, 3.1) for x in xs]

    def flank(side):
        xs = (2.0, 5.2, 8.4, 11.2)
        if side == "l":  # drawn from the back to the front: whole near the front
            top = teeth([(L, 5.3), (L - 1.6, 5.3), (L - 3.0, 4.9), (L - 4.6, 5.2), (7.0, 4.9), (6.3, 2.6), (4.4, 2.3), (3.7, 4.4), (1.2, 4.9), (0.0, 5.1)])
            q = [x for x in xs if x != 5.2]
        else:
            top = teeth([(L, 5.2), (L - 2.6, 5.0), (L - 3.4, 4.6), (L - 4.4, 2.2), (6.2, 1.1), (3.9, 1.3), (3.2, 3.0), (2.0, 4.2), (0.0, 4.6)])
            q = [11.2]
        ruin(L, top, low(q))
        for x in q:
            dressing(x - 0.42, x + 0.42, 1.5, 3.1, 0.17, 0.05)
        for x, h in ((0.5, 4.0), (3.6, 3.4 if side == "l" else 2.4), (6.8, 3.8 if side == "l" else 1.0), (9.8, 3.8), (12.2, 3.9)):
            if h > 1.2:
                k.block(x - 0.32, x + 0.32, -0.85, 0, 0, h * 0.6, ST, "rubble", "Yz")
                k.quads([[(x - 0.36, -0.9, h * 0.6), (x + 0.36, -0.9, h * 0.6), (x + 0.36, 0.0, h), (x - 0.36, 0.0, h)]], DR, "stone")
                for e in (-1, 1):
                    q3 = [(x + e * 0.32, -0.87, h * 0.6), (x + e * 0.32, 0, h * 0.6), (x + e * 0.32, 0, h - 0.02)]
                    k.quads([[*q3, q3[2]][:: e]], ST, "rubble")
    k.on(-XW - 0.2, YB, -90, lambda: flank("l"))
    k.on(XW + 0.2, YF + T, 90, lambda: flank("r"))
    # the east wall: three lancets under half a gable

    def east():
        top = teeth([(W, 4.7), (W - 1.2, 5.6), (W - 2.6, 7.5), (m + 0.4, 9.3), (m - 0.5, 8.6), (m - 1.0, 6.9), (2.0, 6.2), (0.9, 5.5), (0, 5.1)])
        qs = ((m - 1.65, m - 0.75, 1.9, 3.9), (m - 0.5, m + 0.5, 1.9, 4.6), (m + 0.75, m + 1.65, 1.9, 3.9))
        ruin(W, top, [hole(*q) for q in qs])
        for q in qs:
            dressing(*q, 0.16, 0.06)
    k.on(W / 2, YB, 180, east)
    # the stair turret and its broken cap
    tx, ty, tr = -XW - 0.55, YF + 0.9, 1.05
    k.drum([(0, tr + 0.18), (0.6, tr + 0.18), (0.75, tr), (8.6, tr)], (tx, ty, 0), ST, 28)
    for z in (3.6, 6.2, 8.5):
        k.lathe([(z, tr), (z + 0.03, tr + 0.10), (z + 0.18, tr + 0.12), (z + 0.24, tr)], (tx, ty, 0), DR, "stone", "Z", 28)
    for i in range(8):  # an open lantern of eight piers, two of them gone
        a = TAU * (i + 0.5) / 8
        if i not in (5, 6):
            k.box((tx + (tr - 0.13) * math.cos(a), ty + (tr - 0.13) * math.sin(a), 9.5), (0.26, 0.30, 1.6), ST, "stone", 0.03, Matrix.Rotation(a, 3, "Z"))
    p = np.linspace(0, 1, 9)
    a0, a1 = 0.55 * math.pi - 2.45, 0.55 * math.pi + 2.45  # the cap lacks a slice
    A = np.linspace(a0, a1, 21)
    prof = np.column_stack([(tr + 0.22) * (1 - p) + 0.05, 10.3 + 3.0 * p])
    for e, f in ((0.0, 1), (-0.12, -1)):
        v = np.array([[tx + (r + e) * math.cos(q) , ty + (r + e) * math.sin(q), z] for r, z in prof for q in A])
        n = len(A)
        fs = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(8) for j in range(n - 1)]
        k.add(v, fs if f > 0 else [q[::-1] for q in fs], "#5e6468", "tile")
    k.lathe([(10.22, tr + 0.05), (10.26, tr + 0.26), (10.36, tr + 0.24)], (tx, ty, 0), DR, "stone", "Z", 28)
    k.box((tx, ty, 13.75), (0.09, 0.09, 1.1), DR, "stone", 0.01, ("X", 9))
    k.box((tx, ty - 0.05, 13.95), (0.5, 0.09, 0.10), DR, "stone", 0.01, ("X", 9))
    for deg, z in ((-120, 2.4), (-120, 5.2), (-75, 7.4)):
        k.facing(tx, ty, tr, deg, lambda: (k.block(-0.2, 0.2, -0.04, 0.3, z - 0.55, z + 0.55, DR, "stone"), k.block(-0.06, 0.06, -0.05, 0.1, z - 0.42, z + 0.42, BLACK, "plain")))
    # two trusses, purlins, a rag of slates near the back
    for y, whole in ((3.6, False), (6.0, True)):
        for s in (-1, 1):
            if whole or s < 0:
                slat(k, (s * XW, y, 4.75), (0, y, 9.0), 0.20, 0.16, (0, -1, 0), "#443a31", "wood")
        slat(k, (-XW, y, 4.75), (XW if whole else 0.6, y, 4.75 if whole else 4.45), 0.24, 0.18, (0, -1, 0), "#443a31", "wood")
        slat(k, (0, y, 4.8 if whole else 6.6), (0, y, 9.0), 0.16, 0.16, (0, -1, 0), "#443a31", "wood")
        for s in (-1, 1) if whole else (-1,):
            slat(k, (0, y, 5.6), (s * 2.1, y, 6.9), 0.13, 0.12, (0, -1, 0), "#443a31", "wood")
    up = np.array([XW, 0, 4.25]) / math.hypot(XW, 4.25)
    S = math.hypot(XW, 4.25)
    for v in np.linspace(0.3, S, 6):
        q = np.array([-XW, 0, 4.85]) + up * v
        slat(k, q + (0, 7.0, 0), q + (0, 2.9 + k.rnd.uniform(-0.5, 0.4), 0), 0.10, 0.10, np.cross((0, -1, 0), up), "#4e4338", "wood")
    n0 = np.array([-XW - 0.25, 7.0, 4.85 - 0.24])
    edge = lambda v: (0.0, 2.1 + 0.9 * math.sin(v * 1.7) + 0.35 * math.sin(v * 5.1))
    k.tiles(n0 + (0, 0, 0.10), (0, -1, 0), up, 4.0, S + 0.3, SLATE, 0.19, 0.22, 0.014, 0.12, side=edge)
    vs = np.linspace(0, S + 0.3, 14)
    for a, b in zip(vs, vs[1:]):
        e = edge((a + b) / 2)[1] - 0.05
        A_, B_ = n0 + up * a, n0 + up * b
        q = [A_, A_ - (0, e, 0), B_ - (0, e, 0), B_]
        k.quads([[z + np.array([0, 0, 0.09]) for z in q]], SLATE[1], "tile")
        k.quads([[z + np.array([0, 0, 0.04]) for z in q[::-1]]], "#4a3f34", "wood")
    # the floor: ledgers, grass between them, what fell
    for i in range(9):
        for j in range(5):
            if k.rnd.random() < 0.72:
                k.box((-3.0 + j * 1.5 + k.rnd.normal(0, 0.05), YF + 1.8 + i * 1.35, 0.03), (1.36, 1.22, 0.10), shade("#6e6b61", k.rnd.uniform(0.78, 1.12)), "stone", 0.02, (("X", "Y")[i % 2], k.rnd.normal(0, 1.6)))
    k.rubble_heap(2.9, 0.6, 2.0, 2.8, 95, ST, 1.15, 0.50)
    k.rubble_heap(XW + 1.0, YF - 0.9, 1.3, 0.9, 42, ST, 0.75, 0.46)
    k.rubble_heap(XW + 1.35, 0.2, 0.9, 2.6, 46, ST, 0.7, 0.44)
    k.rubble_heap(-3.4, 4.4, 0.9, 1.5, 24, ST, 0.5, 0.42)
    for x, y, t in ((-1.7, -2.6, 4), (-1.6, -1.2, -7), (-1.8, 0.4, 16)):  # pews
        within(k, spot(x, y, 0.08, t), lambda: (k.box((0, 0, 0.44), (2.5, 0.36, 0.05), "#54483b", "wood", 0.01), k.box((0, 0.22, 0.72), (2.5, 0.05, 0.50), "#54483b", "wood", 0.01, ("X", -8)), [k.box((s * 1.2, 0.05, 0.45), (0.07, 0.52, 0.90), "#493e33", "wood", 0.015) for s in (-1, 1)]))
    k.box((0, 5.3, 0.14), (3.4, 1.9, 0.24), "#77736a", "stone", 0.03)
    k.box((0, 5.5, 0.70), (1.9, 0.75, 0.90), "#8b8576", "stone", 0.03)
    k.box((0, 5.5, 1.20), (2.2, 0.95, 0.13), "#958f80", "stone", 0.03)
    for i in range(13):
        candle(k, -0.95 + i * 0.158, 5.38 + 0.14 * math.sin(i * 2.4), 1.265, k.rnd.uniform(0.08, 0.30), 0.032)
    # the graveyard before the door
    for x, z, w, h, head, a, b, c in ((-3.9, -2.2, 0.68, 1.20, "lancet", 6, -5, 6), (-2.75, -3.0, 0.70, 0.95, "round", -8, 4, -5), (-4.6, -3.7, 0.60, 0.85, "round", 5, 9, 12), (2.7, -2.7, 0.66, 1.25, "lancet", -5, -7, -8), (4.2, -3.6, 0.72, 0.98, "round", 9, 3, 4), (3.4, -4.4, 0.5, 0.55, "broken", 4, -6, 10)):
        headstone(k, x, YF + z, 0, w, h, 0.13, head, shade("#7c7b70", k.rnd.uniform(0.85, 1.08)), a, b, c, (), 7)
    for i in range(8):
        k.box((k.rnd.normal(0, 0.10), YF - 1.05 - i * 0.52, 0.015), (k.rnd.uniform(1.0, 1.35), 0.46, 0.06), shade("#6f6c62", k.rnd.uniform(0.8, 1.1)), "stone", 0.02, ("Z", k.rnd.normal(0, 7)))
    raven(k, spot(2.7, YF - 2.7, 1.23, 40))
    k.dead_tree(-6.2, YF - 2.2, 7.4, (0.10, 0.05))
    k.weeds(200, [(-3.6, 3.6, YF + 1.2, YB - 1.4), (-5.6, -1.1, YF - 5.0, YF - 0.8), (1.1, 5.6, YF - 5.0, YF - 0.8), (-6.0, -5.0, YF + 2.2, YB), (5.0, 6.2, YF, YB), (-5, 5, YB + 0.1, YB + 0.9)], (0.3, 0.8), 190)
    return k.done("haunted_chapel", 1.8)


# -- the glasshouse --------------------------------------------------------------------------------------------------------
def haunted_greenhouse():
    """A winter garden nobody heats, 14.4 x 7 m, 7.4 m to the lace of its lantern: a brick plinth, curved ribs of white iron eaten by rust, a porch
    with a fan, a third of the panes gone and another third cracked or green with algae; a dead palm, a bare tree through the roof, brambles."""
    k = Hollow(887)
    FR, BR = "#a9aba0", "#584740"
    X, D, B = 13.2, 6.4, 0.85
    x0 = -X / 2
    prof = np.array([(3.2, B), (3.2, 3.05), (3.06, 3.62), (2.62, 4.32), (1.95, 4.95), (1.10, 5.45)])
    NX = 16
    xs = np.linspace(x0, -x0, NX + 1)
    r = k.rnd
    iron = lambda: shade(FR, r.uniform(0.86, 1.05)) if r.random() > 0.22 else shade("#7a5238", r.uniform(0.8, 1.15))
    # where a branch or a storm took the panes
    lost = lambda x, z, s: 0.24 + 0.75 * math.exp(-((x - 2.6) ** 2 + (z - 4.6) ** 2) / 2.2) * (s > 0) + 0.7 * math.exp(-((x + 4.2) ** 2 + (z - 2.4) ** 2) / 1.6) + 0.55 * math.exp(-((x + 1.0) ** 2 + (z - 4.8) ** 2) / 1.4) * (s < 0)

    def pane(q, chance):
        """A sheet of glass: whole, green, cracked with its shards, or gone."""
        q = np.array(q, float)
        u = r.random()
        if u < chance:
            if r.random() < 0.45:  # shards in the putty
                for i in range(4):
                    if r.random() < 0.55:
                        a, b, c = q[i], q[i] + (q[(i + 1) % 4] - q[i]) * r.uniform(0.2, 0.7), q[i] + (q[(i + 3) % 4] - q[i]) * r.uniform(0.15, 0.6)
                        k.quads([[a, b, c, c]], "#8fa3a0", "glass")
            return
        if u < chance + 0.17:  # algae, whitewash: one no longer sees through
            c = shade(("#757f6c", "#858b7b", "#68735f")[int(r.random() * 3)], r.uniform(0.85, 1.1))
            k.quads([q, q[::-1]], c, "stone")
        else:
            k.quads([q], ("#8fa3a0", "#839a93", "#9aa89c")[int(r.random() * 3)], "glass")

    k.around(x0, -x0, -D / 2, D / 2, lambda L, s: (k.wall(L, 0, B - 0.1, [], BR, "brick"), k.block(-0.06, L + 0.06, -0.08, 0.22, B - 0.1, B, "#8d8779", "stone")))
    k.quads([[(x0, -D / 2, 0.06), (-x0, -D / 2, 0.06), (-x0, D / 2, 0.06), (x0, D / 2, 0.06)]], "#4b4334", "stone")
    dx0, dx1 = -1.25, 1.25  # the porch
    for s in (1, -1):
        for a, b in zip(xs, xs[1:]):
            for i, ((w0, z0), (w1, z1)) in enumerate(zip(prof, prof[1:])):
                if s > 0 and i == 0 and dx0 < (a + b) / 2 < dx1:
                    continue
                cut = 3 if i == 0 else 1
                for j in range(cut):
                    c, d = z0 + (z1 - z0) * j / cut, z0 + (z1 - z0) * (j + 1) / cut
                    q = [(a, -s * w0, c), (b, -s * w0, c), (b, -s * w1, d), (a, -s * w1, d)]
                    pane(q if s > 0 else [q[1], q[0], q[3], q[2]], min(0.95, lost((a + b) / 2, (c + d) / 2, s)))
        for i, x in enumerate(xs):
            p = np.array([(x, -s * w, z) for w, z in prof])
            k.tube(p, 0.045 if i % 4 == 0 else 0.026, iron(), "paint", 6)
        for i, (w, z) in enumerate(prof[1:], 1):
            k.bar((x0, -s * w, z), (-x0, -s * w, z), 0.045 if i in (1, 5) else 0.028, iron(), "paint", 6)
        for z in (B + 0.73, B + 1.47):
            for a, b in ((x0, dx0), (dx1, -x0)) if s > 0 else ((x0, -x0),):
                k.bar((a, -s * 3.2, z), (b, -s * 3.2, z), 0.018, iron(), "paint", 5)
        k.tube([(x, -s * 3.32, 3.05 - 0.12 * max(0, (x - 3) / 3.6) ** 2) for x in np.linspace(x0, -x0, 9)], 0.07, "#6e5a49", "cast", 7)
    # the lantern along the top
    LX = 5.2
    for s in (1, -1):
        for a, b in zip(np.linspace(-LX, LX, 14), np.linspace(-LX, LX, 14)[1:]):
            q = [(a, -s * 1.10, 5.45), (b, -s * 1.10, 5.45), (b, -s * 1.10, 6.05), (a, -s * 1.10, 6.05)]
            pane(q if s > 0 else [q[1], q[0], q[3], q[2]], 0.4)
            q = [(a, -s * 1.28, 6.02), (b, -s * 1.28, 6.02), (b, 0, 6.65), (a, 0, 6.65)]
            pane(q if s > 0 else [q[1], q[0], q[3], q[2]], 0.35)
            k.tube([(a, -s * 1.10, 5.45), (a, -s * 1.10, 6.05), (a, 0, 6.65)], 0.020, iron(), "paint", 5)
        for w, z in ((1.10, 5.45), (1.28, 6.02)):
            k.bar((-LX, -s * w, z), (LX, -s * w, z), 0.035, iron(), "paint", 6)
        for a, b in ((x0, -LX), (LX, -x0)):  # the flat ends beside it
            q = [(a, -s * 1.10, 5.45), (b, -s * 1.10, 5.45), (b, 0, 5.62), (a, 0, 5.62)]
            pane(q if s > 0 else [q[1], q[0], q[3], q[2]], 0.3)
    k.bar((-LX, 0, 6.66), (LX, 0, 6.66), 0.045, iron(), "paint", 6)
    k.on(-LX, 0, 0, lambda: [(k.bar((x, 0, 6.66), (x, 0, 7.05), 0.012, FR, "paint", 5), k.tube([(x + 0.13 + 0.12 * math.cos(t), 0, 6.86 + 0.12 * math.sin(t)) for t in np.linspace(0, TAU, 11)], 0.010, FR, "paint", 4, False)) for x in np.arange(0, 2 * LX, 0.27) if r.random() < 0.84])
    for s in (-1, 1):
        k.finial(s * LX, 0, 6.70, 0.42, "#6e5a49")
        q = [(s * LX, -1.10, 5.45), (s * LX, 1.10, 5.45), (s * LX, 1.10, 6.05), (s * LX, 0, 6.62), (s * LX, -1.10, 6.05)]
        pane([q[0], q[1], q[2], q[4]][:: s], 0.3)
    # the ends: a fan of bars over upright panes
    for s in (-1, 1):
        x = s * -x0
        ys = np.linspace(-3.2, 3.2, 9)
        height = lambda y: float(np.interp(abs(y), prof[::-1, 0], prof[::-1, 1])) if abs(y) > 1.1 else 5.45 + 0.17 * (1 - abs(y) / 1.1)
        for a, b in zip(ys, ys[1:]):
            for c, d in ((B, 1.95), (1.95, 3.05)):
                pane([(x, a, c), (x, b, c), (x, b, d), (x, a, d)][:: s], 0.36)
            ha, hb = max(height(a), 3.05), max(height(b), 3.05)
            mid = height((a + b) / 2)
            pane([(x, a, 3.05), (x, b, 3.05), (x, b, max(3.06, min(hb, mid + 0.3))), (x, a, max(3.06, min(ha, mid + 0.3)))][:: s], 0.42)
        for y in ys[1:-1]:
            k.bar((x, y, B), (x, y, height(y)), 0.028, iron(), "paint", 5)
        for z in (1.95, 3.05):
            k.bar((x, -3.2, z), (x, 3.2, z), 0.032, iron(), "paint", 6)
        k.tube([(x, y, height(y)) for y in np.linspace(-3.2, 3.2, 25)], 0.055, iron(), "paint", 6)
    # the porch: a small gable of iron, one leaf of the door hanging
    py = -D / 2 - 1.5
    for x in (dx0, dx1):
        k.block(x - 0.1, x + 0.1, py, -D / 2, 0, B - 0.1, BR, "brick")
        for y in (py, -D / 2):
            k.bar((x, y, 0), (x, y, 2.75), 0.05, iron(), "paint", 7)
        k.bar((x, py, 2.75), (x, -D / 2, 2.75), 0.04, iron(), "paint", 6)
        s = 1 if x > 0 else -1
        for c, d in ((B - 0.1, 1.8), (1.8, 2.75)):
            pane([(x, py, c), (x, -D / 2, c), (x, -D / 2, d), (x, py, d)][:: s], 0.4)
        pane([(x, py - 0.1, 2.72), (x, -D / 2, 2.72), (0, -D / 2, 3.65), (0, py - 0.1, 3.65)][:: s], 0.3)
        k.bar((x, py, 2.75), (0, py, 3.68), 0.04, iron(), "paint", 6)
    k.bar((0, py - 0.1, 3.68), (0, -D / 2, 3.68), 0.045, iron(), "paint", 6)
    k.bar((dx0, py, 2.35), (dx1, py, 2.35), 0.04, iron(), "paint", 6)
    for i in range(1, 6):
        a = math.pi * i / 6
        k.bar((0, py, 2.36), (1.0 * math.cos(a), py, 2.36 + 0.95 * math.sin(a) * (1 - 0.35 * abs(math.cos(a)))), 0.014, iron(), "paint", 5)

    def leaf():
        for p, q in (((0, 0, 0.1), (0, 0, 2.3)), ((1.1, 0, 0.1), (1.1, 0, 2.3)), ((0, 0, 0.1), (1.1, 0, 0.1)), ((0, 0, 2.3), (1.1, 0, 2.3)), ((0, 0, 0.9), (1.1, 0, 0.9)), ((0.55, 0, 0.9), (0.55, 0, 2.3)), ((0, 0, 1.6), (1.1, 0, 1.6))):
            k.bar(p, q, 0.026, iron(), "paint", 5)
        k.block(0, 1.1, -0.012, 0.012, 0.1, 0.9, "#8f9186", "paint")
        for c, d in ((0.9, 1.6), (1.6, 2.3)):
            pane([(0.0, 0, c), (0.55, 0, c), (0.55, 0, d), (0, 0, d)], 0.4)
    within(k, spot(dx0 + 0.06, py, 0, -58), leaf)
    within(k, spot(dx1 - 0.06, py, 0, 180) @ Matrix.Rotation(math.radians(5), 4, "Y"), leaf)
    k.box((0, py - 0.35, 0.06), (2.6, 0.9, 0.12), "#77736a", "stone", 0.03)
    # inside: benches, pots, a palm that died, brambles, a tree that went through the roof
    for s in (-1, 1):
        for a, b in ((x0 + 0.5, -1.6), (1.6, -x0 - 0.5)):
            for j in range(4):
                off_plumb(k, (a, s * 2.35 + (j - 1.5) * 0.2, 0.86), (b, s * 2.35 + (j - 1.5) * 0.2, 0.86), 0.17, 0.035, (0, 0, 1), OLD, amount=0.02)
            for x in np.arange(a + 0.2, b, 1.5):
                for y in (1.95, 2.75):
                    k.box((x, s * y, 0.43), (0.07, 0.07, 0.86), OLD, "wood", 0.0)
            for i in range(9):
                x, h = r.uniform(a, b), r.uniform(0.16, 0.30)
                k.lathe([(0, h * 0.34), (h * 0.85, h * 0.50), (h * 0.86, h * 0.56), (h, h * 0.56), (h, h * 0.44)], (x, s * r.uniform(2.0, 2.7), 0.88), shade("#8a5a42", r.uniform(0.7, 1.1)), "stone", "Z", 12)
                if r.random() < 0.6:
                    k.clump((x, s * 2.35, 0.95 + h), (0.24, 0.20, 0.22), 14, 0.22, CREEPER, "small", -0.2)
    for x, y, h, n in ((-3.6, 0.2, 3.3, 15), (-0.9, 1.3, 2.4, 12)):  # palms: fronds that hang
        k.tube([(x, y, 0.05), (x + 0.08, y, h * 0.5), (x + 0.02, y + 0.06, h)], [0.16, 0.12, 0.13], "#574a3a", "bark", 9)
        for i in range(n):
            a = i * 2.39996
            L = r.uniform(1.0, 1.5)
            t = np.linspace(0, 1, 6)
            c = np.column_stack([x + L * 0.8 * t * math.cos(a), y + L * 0.8 * t * math.sin(a), h + 0.35 * t - 1.35 * t * t])
            k.tube(c, 0.012, "#6b5a3a", "wood", 4, False)
            for u in range(1, 6):
                for e in (-1, 1):
                    k.twig(c[u], (math.cos(a), math.sin(a), 0.4), (e * -math.sin(a) + 0.4 * math.cos(a), e * math.cos(a) + 0.4 * math.sin(a), -0.7), 0.42, shade("#7a6a3e", r.uniform(0.7, 1.15)), "blade")
    k.dead_tree(2.6, -0.8, 9.4, (0.03, -0.05), "#463d35")
    for x, y, a, b in ((-5.6, -1.0, 0.8, 0.7), (-4.9, 1.4, 1.0, 0.8), (4.6, 0.9, 1.2, 1.0), (5.6, -1.2, 0.7, 1.1), (0.6, 1.0, 0.8, 0.6)):
        k.clump((x, y, b * 0.7), (a, a * 0.8, b * 0.8), int(130 * a), 0.30, ("#4a5230", "#5c5a34", "#39452a"), "broad", -0.3)
    k.on(x0, -D / 2, 0, lambda: (k.climber([(1.0, 0.1), (1.5, 1.4), (1.1, 2.6), (2.2, 3.3)], 0.7, CREEPER, None, 70, -0.08), k.climber([(11.9, 0.1), (11.4, 1.5), (12.2, 2.9)], 0.6, CREEPER, None, 60, -0.08)))
    k.on(-x0, -D / 2, 90, lambda: k.climber([(4.6, 0.1), (4.2, 1.8), (4.9, 3.4), (4.0, 4.6)], 0.7, CREEPER, None, 60, -0.08))
    # glass in the grass, a watering can, urns by the door
    for i in range(46):
        x, y = r.uniform(x0, -x0), -D / 2 - r.uniform(0.15, 0.9)
        s, a = r.uniform(0.06, 0.18), r.uniform(0, 6)
        p = [(x + s * math.cos(a + q), y + s * math.sin(a + q), 0.03 + 0.03 * r.random()) for q in (0, 2.0, 4.1)]
        k.quads([[*p, p[2]]], "#9fb3ae", "steel")
    for x in (-1.9, 1.9):
        k.lathe([(0, 0.24), (0.10, 0.24), (0.14, 0.12), (0.30, 0.09), (0.42, 0.22), (0.72, 0.30), (0.80, 0.36), (0.84, 0.36), (0.84, 0.28)], (x, py - 0.1, 0), "#7f7b6f", "stone", "Z", 20)
        k.clump((x, py - 0.1, 0.95), (0.28, 0.28, 0.2), 26, 0.24, ("#6d6034", "#5b4c39", "#7a6a3e"), "small", -0.2)
    for i in range(5):
        k.box((r.normal(0, 0.07), py - 1.2 - i * 0.5, 0.015), (r.uniform(0.9, 1.2), 0.44, 0.06), shade("#77736b", r.uniform(0.8, 1.1)), "stone", 0.02, ("Z", r.normal(0, 6)))
    k.weeds(210, [(x0 - 0.8, -x0 + 0.8, -D / 2 - 0.8, -D / 2 - 0.1), (x0 - 0.8, -x0 + 0.8, D / 2 + 0.1, D / 2 + 0.9), (x0 - 0.8, x0 - 0.1, -D / 2, D / 2), (-x0 + 0.1, -x0 + 0.8, -D / 2, D / 2), (x0 + 0.4, -x0 - 0.4, -1.4, 1.4)], (0.35, 1.0), 110)
    return k.done("haunted_greenhouse", 1.2, 0.6)


# -- the watchtower --------------------------------------------------------------------------------------------------------
def haunted_watchtower():
    """An old watchtower, 8 m wide at the foot, 19.4 m to the raven on its roof: a tapering drum of dark stones cracked from top to bottom, a door
    up a wooden stair, slits, a hoarding of boards that stands out on struts and has lost a side, a hat of shakes with a hole, a fire basket."""
    k = Hollow(888)
    ST, DR, WD = "#686257", "#8b8470", "#5a4e42"
    r = k.rnd
    H = 11.6
    prof = [(3.75, 0.0), (3.35, 1.6), (3.05, 5.5), (2.85, H)]
    k.laid_stones(prof, (0, 0, 0), ST, 0.40, 0.66, 0.05, 44)
    k.lathe([(0.0, 4.05), (0.35, 4.0), (0.50, 3.70)], (0, 0, 0), shade(ST, 0.85), "stone", "Z", 40)
    rad = lambda z: float(np.interp(z, [p[1] for p in prof], [p[0] for p in prof]))
    for z in (5.6, H - 0.15):
        k.lathe([(z, rad(z)), (z + 0.03, rad(z) + 0.16), (z + 0.24, rad(z) + 0.18), (z + 0.30, rad(z))], (0, 0, 0), DR, "stone", "Z", 44)
    for deg, z, lit in ((-62, 3.6, 0), (-100, 7.6, 1), (-20, 8.6, 0), (75, 4.5, 0), (120, 8.3, 1), (200, 6.3, 0)):
        def slit():
            k.block(-0.36, 0.36, -0.14, 0.4, z - 0.80, z + 0.80, DR, "stone")
            k.block(-0.12, 0.12, -0.15, 0.1, z - 0.58, z + 0.58, "#e0953f" if lit else BLACK, "lamp" if lit else "plain")
            k.block(-0.46, 0.46, -0.20, 0.3, z + 0.80, z + 0.98, DR, "stone")
            if lit:
                for x in (-0.05, 0.05):
                    k.bar((x, -0.165, z - 0.58), (x, -0.165, z + 0.58), 0.012, IRON, "cast", 5)
        k.facing(0, 0, rad(z), deg, slit)
    # a crack from the hoarding down, with grass in it
    a = -0.72
    pts = [(z, a + 0.10 * math.sin(z * 1.9) + 0.05 * math.sin(z * 5.3)) for z in np.linspace(H - 0.3, 5.9, 16)]
    for i, ((z0, a0), (z1, a1)) in enumerate(zip(pts, pts[1:])):
        w = 0.035 * (1 - i / 17)
        R0, R1 = rad(z0) + 0.075, rad(z1) + 0.075
        k.quads([[(R1 * math.cos(a1 - w), R1 * math.sin(a1 - w), z1), (R1 * math.cos(a1 + w), R1 * math.sin(a1 + w), z1), (R0 * math.cos(a0 + w), R0 * math.sin(a0 + w), z0), (R0 * math.cos(a0 - w), R0 * math.sin(a0 - w), z0)]], BLACK, "plain")
    # the door and its stair
    dz = 2.6

    def door():
        q = (-0.6, 0.6, dz, dz + 2.0)
        ring = np.vstack([[(-0.88, dz), (-0.6, dz)], lancet(-0.6, 0.6, dz + 1.35, 0, 0.8)[::-1], [(0.6, dz), (0.88, dz)], lancet(-0.6, 0.6, dz + 1.35, 0.28, 0.8)])
        k.plate(ring, 0.55, DR, "stone", upright((0, 0.10, 0)))
        k.plate(np.vstack([[(-0.6, dz), (0.6, dz)], lancet(-0.6, 0.6, dz + 1.35, 0, 0.8)]), 0.02, BLACK, "plain", upright((0, -0.09, 0)))
        k.planks(-0.58, 0.58, dz + 0.02, dz + 2.15, "#4a382b", y=-0.10, arch=0.75, light=False)
        # the landing and the flight, along the wall to the right
        for i in range(9):
            if i != 6:
                off_plumb(k, (-0.95 + i * 0.22, -1.75, dz - 0.06), (-0.95 + i * 0.22, 0.05, dz - 0.06), 0.20, 0.045, (0, 0, 1), WD, amount=0.012)
        for x in (-0.95, 0.85):
            for y in (-1.68, -0.35):
                k.box((x, y, (dz - 0.1) / 2), (0.15, 0.15, dz - 0.1), WD, "wood", 0.015)
            slat(k, (x, -1.68, 0.3), (x, -0.35, dz - 0.35), 0.11, 0.05, (1, 0, 0), WD, "wood")
        slat(k, (-0.95, -1.70, 0.35), (0.85, -1.70, dz - 0.3), 0.11, 0.05, (0, -1, 0), WD, "wood")
        n = 12
        for i in range(n):
            if i not in (4, 9):
                x, z = 0.95 + i * 0.27, (dz - 0.06) * (1 - (i + 1) / (n + 1))
                off_plumb(k, (x + 0.1, -1.72, z), (x + 0.1, -0.72, z), 0.25, 0.045, (0, 0, 1), WD, amount=0.012)
        for y in (-1.70, -0.74):
            slat(k, (0.85, y, dz - 0.20), (0.95 + n * 0.27 + 0.1, y, 0.02), 0.24, 0.06, (0, -1, 0), WD, "wood")
        for p, q in (((-0.95, -1.72), (0.85, -1.72)),):
            for z in (dz + 0.45, dz + 0.92):
                slat(k, (*p, z), (*q, z), 0.09, 0.05, (0, -1, 0), WD, "wood")
            for x in (-0.95, 0.85):
                k.box((x, -1.68, dz + 0.45), (0.10, 0.10, 1.0), WD, "wood", 0.01)
        slat(k, (0.85, -1.74, dz + 0.92), (3.4, -1.74, 1.35), 0.09, 0.05, (0, -1, 0), WD, "wood")
        for x, z in ((2.1, 1.35), (3.35, 0.15)):
            k.box((x, -1.70, z + 0.62), (0.09, 0.09, 1.25), WD, "wood", 0.01)
        k.lantern(1.12, -0.05, dz + 1.75, 1.25)
    k.facing(0, 0, rad(dz + 1) + 0.02, -100, door)
    # the hoarding: twelve sides on struts
    N, z0, z1, R0 = 12, H + 0.15, H + 3.0, 4.0
    ang = [TAU * (i + 0.5) / N - math.pi / 2 for i in range(N + 1)]
    ap = R0 * math.cos(math.pi / N)
    side = 2 * R0 * math.sin(math.pi / N)
    k.lathe([(z0 - 0.02, 2.7), (z0, R0 - 0.05)], (0, 0, 0), "#4d4238", "wood", "Z", N * 2)
    k.lathe([(z0 + 0.02, R0 - 0.05), (z0 + 0.04, 2.0)], (0, 0, 0), "#5e5244", "wood", "Z", N * 2)
    k.lathe([(z0 + 0.03, 2.4), (z1, 2.4)], (0, 0, 0), "#2b2622", "wood", "Z", 24)
    for i in range(N):
        deg = math.degrees(TAU * i / N - math.pi / 2 + TAU / N)
        c, s = math.cos(ang[i]), math.sin(ang[i])
        slat(k, (2.80 * c, 2.80 * s, H - 1.55), ((R0 - 0.15) * c, (R0 - 0.15) * s, z0 - 0.08), 0.17, 0.17, (-s, c, 0), WD, "wood")
        k.box((R0 * 0.80 * c, R0 * 0.80 * s, z0 - 0.10), (R0 * 0.44, 0.17, 0.19), WD, "wood", 0.012, Matrix.Rotation(ang[i], 3, "Z"))
        k.box((R0 * c, R0 * s, (z0 + z1) / 2), (0.17, 0.17, z1 - z0), WD, "wood", 0.012, Matrix.Rotation(ang[i], 3, "Z"))

        def panel(i=i):
            w = side
            open_ = i in (2, 3)  # the side that fell
            for x in np.arange(0.12, w - 0.05, 0.205):
                if open_ and r.random() < 0.72 or r.random() < 0.06:
                    continue
                lo, hi = z0 - r.uniform(0.0, 0.18), z1
                gap = i % 3 != 1 and w * 0.28 < x < w * 0.72
                for a_, b_ in (((lo, z0 + 1.25), (z0 + 1.95, hi)) if gap else ((lo, hi if not open_ else z0 + r.uniform(0.6, 1.6)),)):
                    slat(k, (x, 0, a_), (x + r.normal(0, 0.012), 0, b_), 0.195, 0.032, (0, -1, 0), shade(WD, r.uniform(0.78, 1.25)), "wood")
            for z in (z0 + 0.25, z0 + 1.20, z1 - 0.15):
                slat(k, (0, 0.05, z), (w, 0.05, z), 0.13, 0.08, (0, -1, 0), shade(WD, 0.85), "wood")
        k.facing(0, 0, ap, deg - 180 / N * 0, lambda: within(k, Matrix.Translation((-side / 2, 0, 0)), panel))
    # the hat, its hole on the street side
    A0, zr = R0 + 0.55, z1 - 0.12
    Rr = 4.4
    f = len(k.v)
    hat = [(A0, zr), (A0 * 0.80, zr + Rr * 0.17), (0.10, zr + Rr)]
    k.spun_tiles(hat, (0, 0, 0), SHAKE, 0.24, 0.20, 0.02, 0.10, 1.3, False)
    torn = lambda p: ((np.arctan2(p[..., 1], p[..., 0]) + 2.05) / 0.40) ** 2 + ((p[..., 2] - zr - 1.55) / 0.85) ** 2 + 0.25 * np.sin(p[..., 2] * 9) < 1
    for i in range(f, len(k.v)):
        v = k.v[i].reshape(-1, 6, 3)
        v[torn(v.mean(1))] = v[torn(v.mean(1))][:, :1]
        k.v[i] = v.reshape(-1, 3)
    P = np.array(hat)
    zs = np.linspace(zr, zr + Rr, 13)
    rr = np.interp(zs, P[:, 1], P[:, 0])
    A = np.linspace(0, TAU, 49)
    for e, c in ((0.0, SHAKE[1]), (-0.07, "#463b31")):
        fs = []
        g = lambda i, j: np.array([(rr[i] + e) * math.cos(A[j]), (rr[i] + e) * math.sin(A[j]), zs[i] + 0.6 * e])
        for i in range(12):
            for j in range(48):
                q = [g(i, j), g(i, j + 1), g(i + 1, j + 1), g(i + 1, j)]
                if not torn(np.mean(q, 0)):
                    fs.append(q if e == 0 else q[::-1])
        k.quads(fs, c, "tile" if e == 0 else "wood")
    for i in range(N * 2):
        t = TAU * i / (N * 2)
        d = np.array([math.cos(t), math.sin(t), 0])
        slat(k, d * (A0 - 0.12) + (0, 0, zr - 0.10), d * 0.12 + (0, 0, zr + Rr - 0.22), 0.08, 0.12, d * 0.6 + (0, 0, 0.8), WD, "wood")
    k.finial(0, 0, zr + Rr - 0.05, 0.55, "#4d4a45")
    k.box((0, 0, zr + Rr + 0.95), (0.95, 0.03, 0.04), IRON, "cast", 0.004, ("Z", 20))
    raven(k, spot(0, 0, zr + Rr + 1.12, -110))
    # the fire basket, on an iron arm
    def basket():
        k.tube([(0, 0.05, z0 + 0.6), (0, -0.9, z0 + 0.75), (0, -1.25, z0 + 0.55)], 0.035, IRON, "cast", 7)
        c = (0, -1.25, z0 - 0.05)
        for i in range(8):
            t = TAU * i / 8
            k.tube([(0.10 * math.cos(t), c[1] + 0.10 * math.sin(t), c[2] - 0.1), (0.24 * math.cos(t), c[1] + 0.24 * math.sin(t), c[2] + 0.15), (0.29 * math.cos(t), c[1] + 0.29 * math.sin(t), c[2] + 0.52)], 0.014, IRON, "cast", 5)
        for z, q in ((0.15, 0.24), (0.42, 0.28)):
            k.tube([(q * math.cos(t), c[1] + q * math.sin(t), c[2] + z) for t in np.linspace(0, TAU, 17)], 0.015, IRON, "cast", 5, False)
        for j in range(3):
            t = TAU * j / 3
            k.bar((0.28 * math.cos(t), c[1] + 0.28 * math.sin(t), c[2] + 0.42), (0, c[1], c[2] + 0.62), 0.010, IRON, "cast", 4)
        for j, (q, h, col) in enumerate(((0.17, 0.62, "#e0661c"), (0.11, 0.80, "#ef8a2a"), (0.06, 0.62, "#ffbf5a"))):
            for i in range(3 if j < 2 else 2):
                t = i * 2.1 + j
                k.lathe([(0.0, q * 0.7), (0.12, q), (h * 0.5, q * 0.55), (h * 0.85, q * 0.15), (h, 0.0)], (0.07 * math.cos(t), c[1] + 0.07 * math.sin(t), c[2] + 0.02), col, "lamp", "Z", 8)
    k.facing(0, 0, ap, -45, basket)
    # the foot
    k.rubble_heap(2.9, -3.4, 1.6, 1.0, 46, ST, 0.7, 0.44)
    k.rubble_heap(-3.6, 1.9, 0.9, 1.5, 26, ST, 0.5, 0.42)
    k.facing(0, 0, 3.55, 150, lambda: k.climber([(0.3, 0.1), (0.0, 2.0), (0.6, 4.2), (-0.1, 6.4), (0.5, 8.2)], 0.9, CREEPER, None, 90, -0.12))
    for i in range(190):
        t = TAU * r.random()
        q = 3.95 + abs(r.normal(0, 0.55))
        k.grass(q * math.cos(t), q * math.sin(t), 0, r.uniform(0.35, 0.9), DRY, 4)
    fallen(k, 110, lambda: (lambda t, q: (q * math.cos(t), q * math.sin(t), 0.03))(TAU * r.random(), 4 + abs(r.normal(0, 0.9))), 0.10)
    k.dead_tree(-5.0, -2.6, 6.2, (-0.25, -0.1))
    return k.done("haunted_watchtower", 1.7)



MODELS = {n: f for n, f in globals().items() if n.startswith("haunted_") and callable(f)}
if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
