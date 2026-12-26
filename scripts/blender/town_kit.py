"""Masonry on top of `arch_kit.py`: what the streets of an old city are made of. Cornices on brackets, lintels, arches, sash windows,
stoops, shop fronts with their sign and awning, bay windows, fire escapes, water tanks, chimneys, lettering. Metres, Z up.

Everything is drawn on a flat façade like `Arch.wall` (along +X, seen from -Y); `around` puts one façade on each side of a plan.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from arch_kit import HOME, Arch

STONE, IRON = "#b9ae9a", "#26282a"


class Town(Arch):
    # -- plan ----------------------------------------------------------------------------------------------------------
    def around(self, x0, x1, y0, y1, build, sides="fbrl") -> None:
        """`build(length, side)` on each side of a rectangle: f(ront), r(ight), b(ack), l(eft)."""
        for s, x, y, t, w in (("f", x0, y0, 0, x1 - x0), ("r", x1, y0, 90, y1 - y0), ("b", x1, y1, 180, x1 - x0), ("l", x0, y1, -90, y1 - y0)):
            if s in sides:
                self.on(x, y, t, lambda s=s, w=w: build(w, s))

    # -- stone ---------------------------------------------------------------------------------------------------------
    def band(self, length, z, high=0.22, out=0.06, color=STONE, matter="stone", ends=True, x0=0.0) -> None:
        e = out if ends else 0.0
        self.block(x0 - e, x0 + length + e, -out, 0.0, z, z + high, color, matter, "Y")

    def cornice(self, length, z, out=0.5, high=0.7, color=STONE, matter="stone", brackets=0.7, ends=True, x0=0.0, dentils=False) -> None:
        """A crowning cornice: a frieze, brackets, a corona and its gutter mould."""
        for t0, t1, o in ((0.0, 0.10, 0.22), (0.10, 0.52, 0.10), (0.52, 0.62, 0.34), (0.62, 0.86, 0.92), (0.86, 1.0, 1.0)):
            self.band(length, z + high * t0, high * (t1 - t0), out * o, color, matter, ends, x0)
        if dentils:
            n = max(2, round(length / 0.26))
            for i in range(n):
                x = x0 + length * (i + 0.5) / n
                self.block(x - 0.06, x + 0.06, -out * 0.52, -out * 0.3, z + high * 0.52, z + high * 0.62, color, matter, "Y")
        if brackets:
            n = max(2, round(length / brackets))
            for i in range(n + 1):
                x = x0 + 0.09 + (length - 0.18) * i / n
                w, a, b = 0.07, z + high * 0.14, z + high * 0.62
                p = [(-out * 0.10, a), (-out * 0.24, a), (-out * 0.40, a + (b - a) * 0.4), (-out * 0.80, a + (b - a) * 0.72), (-out * 0.84, b), (-out * 0.10, b)]
                for s in (-w, w):
                    q = [(x + s, u, v) for u, v in p]
                    self.add(q, [tuple(range(6)) if s > 0 else tuple(range(5, -1, -1))], color, matter)
                for (u0, v0), (u1, v1) in zip(p[1:4], p[2:5]):
                    self.quads([[(x - w, u0, v0), (x + w, u0, v0), (x + w, u1, v1), (x - w, u1, v1)]], color, matter)

    def quoins(self, length, z0, z1, color=STONE, high=0.42, out=0.035) -> None:
        for i in range(int((z1 - z0) / high)):
            w = 0.62 if i % 2 else 0.38
            z = z0 + i * high
            for a, b in ((-out, w), (length - w, length + out)):
                self.block(a, b, -out, 0.0, z + 0.012, z + high - 0.012, color, "stone", "Y")

    def arch(self, a, b, spring, color, matter="brick", ring=STONE, deep=0.28, rise=None, n=12, wide=0.24, y=0.0, out=0.05) -> float:
        """Turns the head of a rectangular opening (a, b) into an arch above `spring`: the corners filled in the plane of the wall, the
        soffit and the ring of voussoirs. Returns the top of the opening the wall must have."""
        r = (b - a) / 2
        rise = r if rise is None else rise
        c, top = (a + b) / 2, spring + rise
        t = np.linspace(math.pi, 0, n + 1)
        x, z = c + r * np.cos(t), spring + rise * np.sin(t)
        fill = [[(x[i], y, z[i]), (x[i + 1], y, z[i + 1]), (x[i + 1], y, top), (x[i], y, top)] for i in range(n)]
        self.quads(fill, color, matter)
        self.quads([[(x[i], y + deep, z[i]), (x[i + 1], y + deep, z[i + 1]), (x[i + 1], y, z[i + 1]), (x[i], y, z[i])] for i in range(n)], color, "stone")
        if ring:
            k = (r + wide) / r
            h = (rise + wide) / max(rise, 1e-6)
            X, Z = c + (x - c) * k, spring + (z - spring) * h
            e = y - out
            self.quads([[(x[i], e, z[i]), (x[i + 1], e, z[i + 1]), (X[i + 1], e, Z[i + 1]), (X[i], e, Z[i])] for i in range(n)], ring, "stone")
            self.quads([[(X[i], e, Z[i]), (X[i + 1], e, Z[i + 1]), (X[i + 1], y, Z[i + 1]), (X[i], y, Z[i])] for i in range(n)], ring, "stone")
            self.quads([[(x[i], y, z[i]), (x[i + 1], y, z[i + 1]), (x[i + 1], e, z[i + 1]), (x[i], e, z[i])] for i in range(n)], ring, "stone")
            self.block(c - 0.10, c + 0.10, e - 0.04, e, top - 0.02, top + wide + 0.08, ring, "stone", "Y")
        return top

    # -- windows -------------------------------------------------------------------------------------------------------
    def sash(self, h, y=0.22, frame="#ded8ca", floor=None, high=3.2, lintel=STONE, sill=STONE, cols=1, glass=HOME, hood=False, ac=None) -> None:
        """A sash window in the opening `h`: the upper half stands ahead of the lower one; stone above and below."""
        a, b, c, d = h[:4]
        self.window(a, b, c, d, y=y, cols=cols, bars=[0.5], frame=frame, glass=glass, floor=c - 0.8 if floor is None else floor, high=high, wide=0.06)
        self.block(a + 0.03, b - 0.03, y - 0.05, y, (c + d) / 2, (c + d) / 2 + 0.05, frame, "paint", "Y")
        if sill:
            self.block(a - 0.10, b + 0.10, -0.10, y, c - 0.11, c, sill, "stone", "Y")
        if lintel:
            self.block(a - 0.14, b + 0.14, -0.045, 0.0, d, d + 0.26, lintel, "stone", "Y")
        if hood:
            self.block(a - 0.22, b + 0.22, -0.20, 0.0, d + 0.26, d + 0.36, lintel, "stone", "Y")
        if ac:  # a cooling box in the lower half, on its bracket
            m, w = (a + b) / 2, 0.31
            self.block(m - w, m + w, -0.30, y, c + 0.02, c + 0.40, "#b8b6ae", "paint", "Y")
            for i in range(7):
                self.block(m - w + 0.04, m + w - 0.04, -0.306, -0.30, c + 0.06 + i * 0.045, c + 0.08 + i * 0.045, "#6e6d68", "paint", "Y")

    def bay(self, x0, x1, z0, z1, out=0.75, color="#d9d3c6", matter="paint", glass=HOME, cap="#5a5e60", frame="#f0ece2") -> None:
        """A bay window with canted sides, one storey high; stack them for several."""
        s = out * 0.8
        for (ax, ay), (bx, by) in (((x0, 0.0), (x0 + s, -out)), ((x0 + s, -out), (x1 - s, -out)), ((x1 - s, -out), (x1, 0.0))):
            w = math.hypot(bx - ax, by - ay)

            def face(w=w):
                h = [(0.16, w - 0.16, z0 + 0.85, z1 - 0.42)]
                self.wall(w, z0, z1, h, color, matter, 0.10)
                self.window(*h[0], y=0.10, bars=[0.5], cols=2 if w > 1.6 else 1, frame=frame, glass=glass, floor=z0 + 0.1, high=z1 - z0)
                self.block(0.02, w - 0.02, -0.05, 0, z0 + 0.75, z0 + 0.85, cap, "paint", "Y")
                self.block(0.10, w - 0.10, -0.02, 0, z0 + 0.18, z0 + 0.65, color, matter, "Y")
            self.on(ax, ay, math.degrees(math.atan2(by - ay, bx - ax)), face)
        for z, h, e, c in ((z1 - 0.16, 0.16, 0.10, cap), (z0 - 0.12, 0.14, 0.05, cap)):
            p = [(x0 - e, 0), (x0 + s - e * 0.4, -out - e), (x1 - s + e * 0.4, -out - e), (x1 + e, 0)]
            for (ax, ay), (bx, by) in zip(p, p[1:]):
                self.quads([[(ax, ay, z), (bx, by, z), (bx, by, z + h), (ax, ay, z + h)]], c, "paint")
            self.quads([[(*p[0], z + h), (*p[1], z + h), (*p[2], z + h), (*p[3], z + h)], [(*p[3], z), (*p[2], z), (*p[1], z), (*p[0], z)]], c, "paint")

    # -- iron and wood -------------------------------------------------------------------------------------------------
    def fire_escape(self, a, b, levels, out=1.05, color=IRON) -> None:
        """Iron landings at the levels with a stair from each to the next and a ladder hung over the street."""
        for j, z in enumerate(levels):
            n = int((b - a) / 0.11)
            gap = (a + 0.35, a + 0.95) if j % 2 == 0 else (b - 0.95, b - 0.35)
            for i in range(n + 1):  # the grating
                x = a + (b - a) * i / n
                y1 = -0.02 if not (gap[0] < x < gap[1] and j > 0) else -out * 0.42
                self.block(x - 0.018, x + 0.018, -out, y1, z - 0.03, z, color, "paint")
            for y in (-out, -out * 0.5, -0.05):
                self.block(a, b, y - 0.02, y + 0.02, z - 0.07, z - 0.03, color, "paint")
            self.rail([(a, -0.02), (a, -out), (b, -out), (b, -0.02)], z, "bars", color, 0.95)
            for x in (a + 0.1, b - 0.1):
                self.bar((x, -0.02, z - 0.95), (x, -out + 0.05, z - 0.06), 0.02, color, "paint", 6)
            if j + 1 < len(levels):
                up = levels[j + 1]
                s = 1 if j % 2 else -1
                xa, xb = ((a + 1.0, b - 0.9) if s > 0 else (b - 1.0, a + 0.9))
                m = max(6, round((up - z) / 0.24))
                for y in (-0.62, -0.16):
                    d = np.array([xb - xa, up - z])
                    q = np.array([-d[1], d[0]]) / np.hypot(*d) * 0.07
                    self.quads([[(xa, y, z), (xb, y, up), (xb + q[0], y, up + q[1]), (xa + q[0], y, z + q[1])], [(xb, y, up), (xa, y, z), (xa + q[0], y, z + q[1]), (xb + q[0], y, up + q[1])]], color, "paint")
                    self.bar((xa, y, z + 0.8), (xb, y, up + 0.8), 0.014, color, "paint", 5)
                for i in range(1, m):
                    x, h = xa + (xb - xa) * i / m, z + (up - z) * i / m
                    self.block(x - 0.10, x + 0.10, -0.62, -0.16, h, h + 0.025, color, "paint")
        z = levels[0]
        for x in (a + 0.45, a + 0.85):
            self.bar((x, -out - 0.03, z - 2.4), (x, -out - 0.03, z + 0.9), 0.016, color, "paint", 6)
        for i in range(12):
            self.bar((a + 0.45, -out - 0.03, z - 2.3 + i * 0.27), (a + 0.85, -out - 0.03, z - 2.3 + i * 0.27), 0.010, color, "paint", 5)

    def tank(self, x, y, z, r=1.45, high=3.0, legs=2.6) -> None:
        """A cedar water tank on its steel trestle."""
        p = [(x + math.cos(a) * r * 0.82, y + math.sin(a) * r * 0.82) for a in (0.785, 2.356, 3.927, 5.498)]
        for i, (px, py) in enumerate(p):
            q = p[(i + 1) % 4]
            self.bar((px, py, z), (px, py, z + legs), 0.07, IRON, "paint", 6)
            self.bar((px, py, z + 0.3), (*q, z + legs - 0.3), 0.022, IRON, "paint", 5)
            self.bar((*q, z + 0.3), (px, py, z + legs - 0.3), 0.022, IRON, "paint", 5)
            self.bar((px, py, z + legs - 0.1), (*q, z + legs - 0.1), 0.06, IRON, "paint", 6)
        b = z + legs
        self.block(x - r, x + r, y - r, y + r, b - 0.04, b + 0.06, "#4b3a2a", "wood")
        n = 34
        for i in range(n):  # the staves, each its own grey brown
            a0, a1 = i * math.tau / n + 0.008, (i + 1) * math.tau / n - 0.008
            c = ("#7a6450", "#6c5846", "#857060", "#74604e")[(i * 7) % 4]
            self.quads([[(x + math.cos(a0) * r, y + math.sin(a0) * r, b + 0.06), (x + math.cos(a1) * r, y + math.sin(a1) * r, b + 0.06), (x + math.cos(a1) * r * 0.96, y + math.sin(a1) * r * 0.96, b + high), (x + math.cos(a0) * r * 0.96, y + math.sin(a0) * r * 0.96, b + high)]], c, "wood")
        self.lathe([(0.0, r - 0.05), (high, r * 0.96 - 0.05)], (x, y, b + 0.06), "#2c241d", "wood", "Z", 34)
        for i in range(6):
            h = b + 0.25 + (high - 0.5) * (i / 5) ** 1.25
            self.lathe([(-0.02, r + 0.012), (0.02, r + 0.012)], (x, y, h), IRON, "steel", "Z", 34)
        self.lathe([(0.0, r * 1.06), (0.05, r * 1.06), (0.95, 0.05), (1.02, 0.0)], (x, y, b + high), "#59493b", "wood", "Z", 24)
        self.bar((x, y, z), (x, y, b), 0.09, "#3b3632", "paint", 8)

    def chimney(self, x, y, z, high=1.8, w=0.9, d=0.6, color="#7d4433", pots=2) -> None:
        self.block(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + high, color, "brick", "z")
        self.block(x - w / 2 - 0.07, x + w / 2 + 0.07, y - d / 2 - 0.07, y + d / 2 + 0.07, z + high - 0.12, z + high, STONE, "stone")
        for i in range(pots):
            px = x + (i - (pots - 1) / 2) * w / pots
            self.lathe([(0, 0.11), (0.35, 0.09), (0.38, 0.12), (0.42, 0.12), (0.42, 0.07), (0.1, 0.07)], (px, y, z + high), "#a65f42", "stone", "Z", 12)

    def bulkhead(self, x, y, z, w=2.6, d=3.4, high=2.6, color="#8d5a45", matter="brick") -> None:
        """The head of the stairs on a roof, with its door."""
        self.around(x, x + w, y, y + d, lambda l, s: self.wall(l, z, z + high, [(0.5, 1.4, z + 0.12, z + 2.15)] if s == "f" else [], color, matter, 0.12))
        self.on(x, y, 0, lambda: self.door(0.5, 1.4, z + 0.12, z + 2.15, "#4b5156", y=0.12))
        self.block(x - 0.08, x + w + 0.08, y - 0.08, y + d + 0.08, z + high, z + high + 0.12, "#6d6f70", "stone")

    def vents(self, x0, x1, y0, y1, z, n=6) -> None:
        for i in range(n):
            x, y = x0 + (x1 - x0) * self.rnd.random(), y0 + (y1 - y0) * self.rnd.random()
            if i % 3 == 0:
                self.lathe([(0, 0.13), (0.55, 0.13), (0.55, 0.24), (0.72, 0.24), (0.86, 0.0)], (x, y, z), "#9aa0a3", "steel", "Z", 12)
            else:
                self.tube([(x, y, z), (x, y, z + 0.5 + 0.4 * self.rnd.random())], 0.05, "#55585a", "cast", 8)

    # -- the street ----------------------------------------------------------------------------------------------------
    def stoop(self, a, b, z, out=2.4, color="#8a6a56", iron=IRON) -> None:
        """Steps up to a door between two stone cheeks, with an iron handrail."""
        n = max(3, round(z / 0.175))
        for i in range(n):
            y = -out + (out - 0.9) * i / n
            self.block(a, b, y, 0.0, z * i / n, z * (i + 1) / n - 0.03, color, "stone", "Yz")
            self.block(a, b, y - 0.03, 0.0, z * (i + 1) / n - 0.03, z * (i + 1) / n, color, "stone", "Y")
        for x in (a - 0.16, b + 0.02):
            self.quads([[(x + s, y0, 0), (x + s, y1, 0), (x + s, y1, z1), (x + s, y0, z0)][:: 1 if s else -1] for s in (0.0, 0.14) for y0, y1, z0, z1 in ((-out - 0.05, -0.9, 0.32, z + 0.12), (-0.9, 0, z + 0.12, z + 0.12))], color, "stone")
            self.quads([[(x, -out - 0.05, 0), (x + 0.14, -out - 0.05, 0), (x + 0.14, -out - 0.05, 0.32), (x, -out - 0.05, 0.32)], [(x, -out - 0.05, 0.32), (x + 0.14, -out - 0.05, 0.32), (x + 0.14, -0.9, z + 0.12), (x, -0.9, z + 0.12)], [(x, -0.9, z + 0.12), (x + 0.14, -0.9, z + 0.12), (x + 0.14, 0, z + 0.12), (x, 0, z + 0.12)]], color, "stone")
            m = x + 0.07
            self.tube([(m, -out, 1.15), (m, -0.9, z + 0.95), (m, -0.05, z + 0.95)], 0.022, iron, "paint", 7)
            for i in range(14):
                t = i / 13
                y = -out + out * 0.98 * t
                k = min(1, (y + out) / (out - 0.9))
                self.bar((m, y, 0.30 + (z - 0.2) * k), (m, y, 1.15 + (z - 0.2) * k), 0.009, iron, "paint", 5)
            self.lathe([(0, 0.05), (1.2, 0.05), (1.24, 0.08), (1.34, 0.06), (1.38, 0.0)], (m, -out - 0.02, 0), iron, "paint", "Z", 10)

    def awning(self, a, b, z, out=1.1, drop=0.55, colors=("#7c2f2a", "#e9e2d2"), stripe=0.32, valance=0.22) -> None:
        n = max(1, round((b - a) / stripe))
        for i in range(n):
            x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            c = colors[i % len(colors)]
            q = [(x0, -0.02, z), (x0, -out, z - drop), (x1, -out, z - drop), (x1, -0.02, z)]
            self.quads([q, [(p[0], p[1], p[2] - 0.012) for p in q[::-1]]], c, "cloth")
            v = [(x0, -out, z - drop - valance), (x1, -out, z - drop - valance), (x1, -out, z - drop), (x0, -out, z - drop)]
            self.quads([v, [(p[0], p[1] + 0.01, p[2]) for p in v[::-1]]], c, "cloth")
        for x in (a + 0.03, b - 0.03):
            self.quads([[(x, -0.02, z), (x, -out, z - drop), (x, -0.02, z - drop)][:: s] + [(x, -0.02, z - drop)] for s in (1, -1)], colors[0], "cloth")
            self.bar((x, -0.02, z - drop - 0.35), (x, -out + 0.02, z - drop), 0.015, IRON, "paint", 6)

    def shop(self, a, b, z1, color="#27433a", sign=None, text="#efe6cf", door="r", y=0.35, glass="#1a1f21", riser=0.5, lamps=True, awn=None, high=3.8) -> None:
        """A shop front filling the opening (a, b, 0, z1): a panelled riser, a wide pane with transoms, a door set back, a sign board."""
        w = min(1.15, (b - a) * 0.36)
        da, db = (b - w, b) if door == "r" else (a, a + w) if door == "l" else ((a + b - w) / 2, (a + b + w) / 2)
        top = z1 - 0.62
        runs = [r for r in ((a, da), (db, b)) if r[1] - r[0] > 0.3]
        for p, q in runs:
            self.block(p, q, y - 0.04, y + 0.10, 0.0, riser, color, "paint", "Yz")
            n = max(1, round((q - p) / 1.1))
            for i in range(n):
                u, v = p + (q - p) * i / n + 0.12, p + (q - p) * (i + 1) / n - 0.12
                self.block(u, v, y - 0.065, y - 0.04, 0.12, riser - 0.09, color, "paint", "Y")
            self.window(p, q, riser, top, y=y, cols=n, bars=[0.80], frame=color, glass=glass, floor=0.0, high=high, wide=0.07)
        self.block(da, db, y - 0.02, y + 0.6, 0.0, 0.03, "#55524d", "stone")
        self.door(da, db, 0.03, 2.35, color, y=y + 0.35, glazed=0.78)
        self.window(da, db, 2.35, top, y=y + 0.35, frame=color, glass=glass, floor=0.0, high=high)
        for x, s in ((da, 1), (db, -1)):
            self.quads([[(x, y, 0.03), (x, y + 0.35, 0.03), (x, y + 0.35, top), (x, y, top)][:: s]], color, "paint")
        self.block(a, b, y - 0.10, y + 0.35, top, z1, color, "paint", "Y")
        self.block(a + 0.10, b - 0.10, y - 0.13, y - 0.10, top + 0.10, z1 - 0.10, color, "paint", "Y")
        self.block(a, b, y - 0.22, y - 0.10, z1 - 0.07, z1, color, "paint", "Y")
        if sign:
            self.text(sign, (a + b) / 2, y - 0.135, (top + z1) / 2, 0.30, text)
        if lamps:
            n = max(2, round((b - a) / 1.6))
            for i in range(n):
                x = a + (b - a) * (i + 0.5) / n
                self.tube([(x, y - 0.12, z1 - 0.03), (x, y - 0.36, z1 + 0.10), (x, y - 0.46, z1 + 0.02)], 0.012, IRON, "paint", 6)
                self.lathe([(0.0, 0.035), (-0.10, 0.10), (-0.11, 0.10)], (x, y - 0.46, z1 + 0.03), IRON, "paint", "Z", 12)
                self.dome((x, y - 0.46, z1 - 0.06), (0.05, 0.05, 0.05), "#ffd9a0", "lamp", 8, 5, (0, 0, -1))
        if awn:
            self.awning(a, b, z1 - 0.62 + 0.05, 1.15, 0.5, awn)

    def text(self, words, x, y, z, high, color, matter="paint", deep=0.03, down=False, gap=1.25) -> None:
        """Raised letters centred at (x, z) on the plane y (`down`: one under another)."""
        rows = list(words) if down else [words]
        for i, w in enumerate(rows):
            v, f = _letters(w)
            if len(f) == 0:
                continue
            k = high / _letters("H")[0][:, 1].max()
            p = v * k
            p = p - [(p[:, 0].min() + p[:, 0].max()) / 2, high / 2]
            zz = z + ((len(rows) - 1) / 2 - i) * high * gap
            q = np.column_stack([x + p[:, 0], np.full(len(p), y - deep), zz + p[:, 1]])
            self.add(q, f, color, matter)
            edge = {}
            for t in f:
                for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                    edge[a, b] = 1
            rim = [e for e in edge if (e[1], e[0]) not in edge]
            if rim:
                r = np.array(rim)
                A, B = q[r[:, 0]], q[r[:, 1]]
                self.quads(np.stack([B, A, A + (0, deep, 0), B + (0, deep, 0)], 1), color, matter)

    # -- a whole block -------------------------------------------------------------------------------------------------
    def flat_roof(self, x0, x1, y0, y1, z, rim=0.9, wall="#8a5340", matter="brick", coping=STONE, top="#6b6a67", units=1) -> None:
        self.roof(x0, x1, y0, y1, z, rim, 0.30, wall, top, matter, units)
        for a in ((x0 - 0.06, x1 + 0.06, y0 - 0.06, y0 + 0.36), (x0 - 0.06, x1 + 0.06, y1 - 0.36, y1 + 0.06), (x0 - 0.06, x0 + 0.36, y0 + 0.36, y1 - 0.36), (x1 - 0.36, x1 + 0.06, y0 + 0.36, y1 - 0.36)):
            self.block(*a, z + rim + 0.04, z + rim + 0.14, coping, "stone")

    def piers(self, length, levels, bay=3.0, pier=0.9, deep=0.35, wall=STONE, spandrel="#6d6a62", glass=HOME, lights=2, frame="#2f3234", head=0.62, matter="stone", between="stone", rib=0.0, mull=0.0, corner=None, x0=0.0) -> None:
        """A façade of upright piers with windows and dark spandrels set back between them, floor over floor: the skin of the towers of
        the twenties. `head`: share of a storey that is glass; `rib`: a thin rib proud of each pier; `corner`: width of the corner piers."""
        c = pier if corner is None else corner
        n = max(1, round((length - 2 * c + pier) / bay))
        w = (length - 2 * c - (n - 1) * pier) / n
        z0, z1 = levels[0], levels[-1]
        holes = [(x0 + c + i * (w + pier), x0 + c + i * (w + pier) + w) for i in range(n)]
        edges = [x0, *[v for h in holes for v in h], x0 + length]
        steps = list(levels[:: max(1, round(6 / max(levels[1] - levels[0], 0.1)))])
        if steps[-1] < z1 - 1e-6:
            steps.append(z1)
        self.quads([[(a, 0, u), (b, 0, u), (b, 0, v), (a, 0, v)] for a, b in zip(edges[::2], edges[1::2]) for u, v in zip(steps, steps[1:])], wall, matter)
        for a, b in holes:
            self.quads([[(a, 0, z0), (a, 0, z1), (a, deep, z1), (a, deep, z0)], [(b, 0, z1), (b, 0, z0), (b, deep, z0), (b, deep, z1)], [(a, 0, z1), (b, 0, z1), (b, deep, z1), (a, deep, z1)]], wall, "stone" if matter == "brick" else matter)
            for i in range(1, lights):
                x = a + (b - a) * i / lights
                self.block(x - 0.05, x + 0.05, deep - 0.05 - mull, deep + 0.03, z0, z1, frame if not mull else wall, "paint" if not mull else matter, "YzZ")
            for u, v in zip(levels, levels[1:]):
                s = v - (v - u) * (1 - head) * 0.35
                g = u + (v - u) * (1 - head) * 0.65
                self.quads([[(a, deep - 0.03, u), (b, deep - 0.03, u), (b, deep - 0.03, g), (a, deep - 0.03, g)], [(a, deep - 0.03, s), (b, deep - 0.03, s), (b, deep - 0.03, v), (a, deep - 0.03, v)]], spandrel, between)
                self.quads([[(a, deep - 0.03, g), (b, deep - 0.03, g), (b, deep + 0.03, g), (a, deep + 0.03, g)]], frame, "paint")
                self.block(a, b, deep - 0.01, deep + 0.04, (g + s) / 2 - 0.025, (g + s) / 2 + 0.025, frame, "paint", "YxX")
                self.pane_flat([(a, deep + 0.03, g), (b, deep + 0.03, g), (b, deep + 0.03, s), (a, deep + 0.03, s)], glass, 1, (g - u) / (v - u), (s - u) / (v - u), 0.04, lights)
        if rib:
            for a, b in zip(edges[::2], edges[1::2]):
                m = (a + b) / 2
                self.block(m - rib, m + rib, -rib, 0, z0, z1 + 0.6, wall, matter, "Yz")

    def car(self, color, glass="#15191c") -> None:
        """A parked car, nose to +X, 4.2 m long: only an extra seen through a car park (the cars of the streets are `build_cars.py`)."""
        p = [(-2.1, 0.32), (-2.1, 0.72), (-1.95, 0.88), (-1.05, 0.98), (-0.45, 1.38), (0.75, 1.42), (1.45, 1.02), (2.0, 0.92), (2.12, 0.65), (2.12, 0.32)]
        half = [0.86 if b < 1.0 else 0.70 for _, b in p]
        for s in (-1, 1):
            self.add([(a, s * w, b) for (a, b), w in zip(p, half)], [tuple(range(10)) if s < 0 else tuple(range(9, -1, -1))], color, "paint")
            self.quads([[(-0.95, s * 0.80, 1.02), (1.32, s * 0.80, 1.04), (0.72, s * 0.715, 1.36), (-0.42, s * 0.715, 1.33)][:: -s]], glass, "glass")
            for w in (-1.3, 1.3):
                self.lathe([(-0.1, 0.0), (-0.1, 0.22), (-0.09, 0.31), (0.09, 0.31), (0.1, 0.22), (0.1, 0.0)], (w, s * 0.80, 0.31), "#17181a", "rubber", "Y", 16)
                self.lathe([(-0.02, 0.0), (0.0, 0.19)], (w, s * 0.905, 0.31), "#b9bec2", "steel", "Y", 12)
        for i, ((a, b), (d, e)) in enumerate(zip(p, p[1:])):
            u, v = half[i], half[i + 1]
            g = i in (3, 5)
            self.quads([[(a, -u, b), (a, u, b), (d, v, e), (d, -v, e)][::-1]], glass if g else color, "glass" if g else "paint")

    def deck(self, x0, x1, y0, y1, z, color="#6f6d69") -> None:
        n, k = max(1, int((x1 - x0) / 4)), max(1, int((y1 - y0) / 4))
        gx, gy = np.linspace(x0, x1, n + 1), np.linspace(y0, y1, k + 1)
        self.quads([[(a, c, z), (b, c, z), (b, d, z), (a, d, z)] for a, b in zip(gx, gx[1:]) for c, d in zip(gy, gy[1:])], color, "stone")

    def mast(self, x, y, z, high, r=0.35, color="#b9bec2", light=True) -> None:
        self.lathe([(0, r), (high * 0.35, r * 0.8), (high * 0.36, r * 0.55), (high * 0.7, r * 0.4), (high * 0.71, r * 0.22), (high, r * 0.12)], (x, y, z), color, "steel", "Z", 12)
        if light:
            self.dome((x, y, z + high), (0.22, 0.22, 0.3), "#ff3b26", "lamp", 10, 6)


_cache: dict[str, tuple[np.ndarray, list]] = {}


def _letters(word: str, fine: int = 3):
    """Flat triangles of a word in Blender's own font, a letter about 0.7 high, normals toward -Y once stood up."""
    if (word, fine) not in _cache:
        c = bpy.data.curves.new("text", "FONT")
        c.body, c.resolution_u, c.fill_mode = word, fine, "FRONT"
        o = bpy.data.objects.new("text", c)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        me.calc_loop_triangles()
        v = np.array([w.co[:2] for w in me.vertices], float).reshape(-1, 2)
        f = []
        for t in me.loop_triangles:
            a, b, d = t.vertices
            s = (v[b] - v[a])[0] * (v[d] - v[a])[1] - (v[b] - v[a])[1] * (v[d] - v[a])[0]
            f.append((a, b, d) if s > 0 else (a, d, b))
        # one vertex a place, so the outline can be found
        if len(v):
            u, back = np.unique(np.round(v, 5), axis=0, return_inverse=True)
            v, f = u, [tuple(int(back.ravel()[i]) for i in t) for t in f]
            f = [t for t in f if len(set(t)) == 3]
        bpy.data.objects.remove(o)
        bpy.data.curves.remove(c)
        _cache[word, fine] = (v, f)
    return _cache[word, fine]
