"""Architecture kit on top of `real_kit.py`: walls with real openings, windows with frames and rooms behind them, balconies, curtain
walls, lofted towers, roofs with their machines, and planting. Metres, Z up, the street front looks at -Y.

A façade is drawn flat: `on(x, y, turn)` places a sheet whose wall runs along +X from 0 to its length, seen from -Y, the inside
of the house behind it (+Y). Every window gets its own room (`_room`: which room, how high in the storey); the app draws the
inside of it, its curtains and its lamps in the shader (`matter-glsl.ts`), so a hundred flats cost no triangles.
"""

from __future__ import annotations

import math

import numpy as np
from real_kit import Kit, srgb  # noqa: F401

BLACK, WHITE = "#25272a", "#e4e1da"
HOME, TOWER, BRONZE = "#15181a", "#4a6d86", "#6b5138"  # what the glass mirrors: a home, a blue tower, bronze glass
SPRIG = {"broad": (0.0, 0.0), "small": (0.5, 0.0), "needle": (0.0, 0.5), "blade": (0.5, 0.5)}  # sprig-texture.ts


class Arch(Kit):
    def __init__(self, seed: int = 1) -> None:
        super().__init__()
        self.rnd = np.random.default_rng(seed)
        self.rooms = 1

    def on(self, x: float, y: float, turn: float, build, z: float = 0.0) -> None:
        self.place(build, (x, y, z), turn)

    # -- flat work -----------------------------------------------------------------------------------------------------
    def quads(self, corners, color, matter="paint", room=None, normals=None) -> None:
        """Quads of four corners each, counter-clockwise seen from outside."""
        c = np.asarray(corners, float).reshape(-1, 4, 3)
        i = np.arange(len(c)) * 4
        self.add(c.reshape(-1, 3), np.column_stack([i, i + 1, i + 2, i + 3]), color, matter, normals, room=room)

    def block(self, x0, x1, y0, y1, z0, z1, color, matter="paint", skip: str = "") -> None:
        """A plain block with crisp edges. `skip`: faces nobody sees, among x X y Y z Z (small letter = the low side)."""
        q = {
            "x": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
            "X": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "Y": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
            "z": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)],
            "Z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        }
        self.quads([v for k, v in q.items() if k not in skip], color, matter)

    def wall(self, length, z0, z1, holes, color, matter="stone", deep=0.28, reveal=None, x0=0.0, y=0.0, step=2.4) -> None:
        """A sheet of wall with rectangular openings `(x0, x1, z0, z1)` and their reveals, `deep` metres to the frame."""

        def cuts(a, b, inner):
            c = sorted({round(v, 4) for v in [a, b, *inner] if a - 1e-6 <= v <= b + 1e-6})
            out = [c[0]]
            for v in c[1:]:
                n = max(1, math.ceil((v - out[-1]) / step))
                out += list(np.linspace(out[-1], v, n + 1)[1:])
            return out

        xs, zs = cuts(x0, x0 + length, [v for h in holes for v in h[:2]]), cuts(z0, z1, [v for h in holes for v in h[2:4]])
        q = []
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(zs, zs[1:]):
                m, n = (a + b) / 2, (c + d) / 2
                if not any(h[0] < m < h[1] and h[2] < n < h[3] for h in holes):
                    q.append([(a, y, c), (b, y, c), (b, y, d), (a, y, d)])
        if q:
            self.quads(q, color, matter)
        col, mat = reveal or (color, "stone" if matter in ("brick", "batten", "rubble") else matter)
        for a, b, c, d, *_ in holes:
            e = y + deep
            r = [[(a, y, d), (b, y, d), (b, e, d), (a, e, d)], [(a, y, c), (a, y, d), (a, e, d), (a, e, c)], [(b, y, d), (b, y, c), (b, e, c), (b, e, d)]]
            if c > z0 + 0.02:
                r.append([(b, y, c), (a, y, c), (a, e, c), (b, e, c)])
            self.quads(r, col, mat)

    def window(self, a, b, c, d, y=0.28, cols=1, rows=1, frame=BLACK, glass=HOME, rooms=1, floor=None, high=3.0, wide=0.055, sill=None, bars=None) -> None:
        """A window filling the opening (a, b, c, d) of the sheet: frame, bars and panes. `rooms`: rooms behind it; `floor`: the
        level of their floor; `high`: the height of a storey; `bars`: shares of the height of the cross bars instead of `rows`."""
        w, back = wide, y + 0.07
        floor = c - 0.05 if floor is None else floor
        self.block(a, b, y, back, c, c + w, frame, "paint", "zY")
        self.block(a, b, y, back, d - w, d, frame, "paint", "ZY")
        self.block(a, a + w, y, back, c + w, d - w, frame, "paint", "xYzZ")
        self.block(b - w, b, y, back, c + w, d - w, frame, "paint", "XYzZ")
        for i in range(1, cols):
            x = a + (b - a) * i / cols
            self.block(x - w * 0.6, x + w * 0.6, y + 0.005, back, c + w, d - w, frame, "paint", "YzZ")
        for t in bars if bars is not None else [i / rows for i in range(1, rows)]:
            z = c + (d - c) * t
            self.block(a + w, b - w, y + 0.01, back, z - w * 0.5, z + w * 0.5, frame, "paint", "YxX")
        self.pane_flat([(a, y + 0.05, c), (b, y + 0.05, c), (b, y + 0.05, d), (a, y + 0.05, d)], glass, rooms, (c - floor) / high, (d - floor) / high, 0.04, cols)
        if sill:
            self.block(a - 0.05, b + 0.05, y - 0.28 - 0.05, y + 0.01, c - 0.05, c, sill, "stone", "Y")

    def pane_flat(self, corners, glass, rooms=1, v0=0.0, v1=1.0, margin=0.03, split=1) -> None:
        """One sheet of glass; every one of its `split` panes leans a hair differently, so its reflections break as in the street."""
        p = np.asarray(corners, float)
        base, storey = self.rooms * 3, int(self.rnd.integers(0, 40)) * 2
        self.rooms += rooms
        for i in range(split):
            s, t = i / split, (i + 1) / split
            q = np.array([p[0] + (p[1] - p[0]) * s, p[0] + (p[1] - p[0]) * t, p[3] + (p[2] - p[3]) * t, p[3] + (p[2] - p[3]) * s])
            n = np.cross(q[1] - q[0], q[3] - q[0])
            n = n / max(np.linalg.norm(n), 1e-9) + self.rnd.normal(0, 0.007, 3)
            u = [base + margin + (rooms - 2 * margin) * k for k in (s, t)]
            self.add(q, [(0, 1, 2, 3)], glass, "room", np.tile(n / np.linalg.norm(n), (4, 1)), room=[(u[0], storey + v0), (u[1], storey + v0), (u[1], storey + v1), (u[0], storey + v1)])

    def row(self, spots, z, w, h, **kw):
        """Openings of one size at the given x (their left edges)."""
        return [(x, x + w, z, z + h) for x in spots]

    # -- pieces --------------------------------------------------------------------------------------------------------
    def balcony(self, a, b, z, out, rail="glass", slab="#8d8c88", metal=BLACK, y=0.0, high=1.05, thick=0.22, sides=True, soffit=None) -> None:
        self.block(a, b, y - out, y, z - thick, z, slab, "stone", "Yz")
        self.quads([[(a, y, z - thick), (b, y, z - thick), (b, y - out, z - thick), (a, y - out, z - thick)]], soffit or slab, "wood" if soffit else "stone")
        self.rail([(a, y), (a, y - out), (b, y - out), (b, y)] if sides else [(a, y - out), (b, y - out)], z, rail, metal, high)

    def rail(self, path, z, kind="glass", metal=BLACK, high=1.05) -> None:
        """A guard along a path (x, y): sheets of glass, upright bars, a wire mesh or a solid parapet."""
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            long = math.hypot(x1 - x0, y1 - y0)
            if long < 0.05:
                continue

            def build(long=long):
                e = 0.03
                if kind == "solid":
                    self.block(0, long, 0, 0.10, z, z + high, metal, "paint")
                    return
                self.block(0, long, e, e + 0.05, z + high - 0.05, z + high, metal, "paint")
                if kind == "glass":
                    n = max(1, round(long / 1.4))
                    for i in range(n):
                        a, b = long * i / n + 0.02, long * (i + 1) / n - 0.02
                        q = [(a, e + 0.02, z + 0.05), (b, e + 0.02, z + 0.05), (b, e + 0.02, z + high - 0.05), (a, e + 0.02, z + high - 0.05)]
                        self.quads([q, q[::-1]], "#9fb4b4", "glass")
                        self.block(a - 0.045, a - 0.005, e, e + 0.04, z, z + high - 0.05, metal, "paint", "zZ")
                elif kind == "bars":
                    self.block(0, long, e + 0.005, e + 0.045, z + 0.08, z + 0.12, metal, "paint")
                    n = max(2, round(long / 0.12))
                    for i in range(n + 1):
                        x = long * i / n
                        self.block(x - 0.008, x + 0.008, e + 0.017, e + 0.033, z + 0.12, z + high - 0.05, metal, "paint", "zZ")
                else:  # a wire mesh in a frame
                    self.block(0, long, e, e + 0.04, z + 0.02, z + 0.06, metal, "paint")
                    for s in (1, -1):
                        t = np.arange(-high, long + 0.001, 0.14)
                        for x in t:
                            p = [x, x + high] if s > 0 else [x + high, x]
                            q0, q1 = max(0, min(p)), min(long, max(p))
                            if q1 - q0 < 0.02:
                                continue
                            zz = [z + (q - x) if s > 0 else z + high - (q - x) for q in (q0, q1)]
                            self.quads([[(q0, e + 0.02, zz[0] - 0.012), (q1, e + 0.02, zz[1] - 0.012), (q1, e + 0.02, zz[1] + 0.012), (q0, e + 0.02, zz[0] + 0.012)], [(q1, e + 0.02, zz[1] - 0.012), (q0, e + 0.02, zz[0] - 0.012), (q0, e + 0.02, zz[0] + 0.012), (q1, e + 0.02, zz[1] + 0.012)]], metal, "paint")
                    for x in np.linspace(0, long, max(2, round(long / 1.5) + 1)):
                        self.block(x - 0.02, x + 0.02, e, e + 0.04, z, z + high - 0.05, metal, "paint", "zZ")

            self.on(x0, y0, math.degrees(math.atan2(y1 - y0, x1 - x0)), build)

    def garage(self, a, b, c, d, color, y=0.28, boards=9) -> None:
        for i in range(boards):
            z0, z1 = c + (d - c) * i / boards, c + (d - c) * (i + 1) / boards
            self.block(a, b, y, y + 0.05, z0 + 0.012, z1 - 0.004, color, "wood", "Y")
        self.quads([[(a, y + 0.04, c), (b, y + 0.04, c), (b, y + 0.04, d), (a, y + 0.04, d)]], "#17130f", "plain")

    def door(self, a, b, c, d, color, y=0.28, glazed=0.0) -> None:
        self.block(a, a + 0.07, y - 0.02, y + 0.06, c, d, BLACK, "paint")
        self.block(b - 0.07, b, y - 0.02, y + 0.06, c, d, BLACK, "paint")
        self.block(a, b, y - 0.02, y + 0.06, d - 0.07, d, BLACK, "paint")
        g = a + 0.07 + (b - a - 0.14) * (1 - glazed)
        self.block(a + 0.07, g, y + 0.02, y + 0.07, c + 0.01, d - 0.07, color, "wood", "Y")
        if glazed:
            self.window(g, b - 0.07, c, d - 0.07, y=y, wide=0.04)
        self.bar((g - 0.14, y - 0.035, c + 0.85), (g - 0.14, y - 0.035, c + 1.45), 0.014, "#c9ccce", "steel", 8)

    def roof(self, x0, x1, y0, y1, z, rim=0.45, thick=0.28, wall="#8b8c8c", top="#77756f", matter="stone", units=2, sun=0) -> None:
        """A flat roof behind its parapet, with its machines, a stair hood and solar panels."""
        x0, x1, y0, y1 = x0 - 0.015, x1 + 0.015, y0 - 0.015, y1 + 0.015  # never in the plane of the wall below
        for a in ((x0, x1, y0, y0 + thick), (x0, x1, y1 - thick, y1), (x0, x0 + thick, y0 + thick, y1 - thick), (x1 - thick, x1, y0 + thick, y1 - thick)):
            self.block(*a, z, z + rim, wall, matter, "z")
            self.block(a[0] - 0.03, a[1] + 0.03, a[2] - 0.03, a[3] + 0.03, z + rim, z + rim + 0.04, "#5a5e62", "steel", "z")
        n, k = max(1, int((x1 - x0) / 3)), max(1, int((y1 - y0) / 3))
        gx, gy = np.linspace(x0 + thick, x1 - thick, n + 1), np.linspace(y0 + thick, y1 - thick, k + 1)
        self.quads([[(a, c, z + 0.05), (b, c, z + 0.05), (b, d, z + 0.05), (a, d, z + 0.05)] for a, b in zip(gx, gx[1:]) for c, d in zip(gy, gy[1:])], top, "stone")
        for i in range(units):
            x, y = x0 + (x1 - x0) * (0.28 + 0.44 * ((i * 0.618) % 1)), y0 + (y1 - y0) * (0.62 + 0.2 * (i % 2))
            self.unit(x, y, z + 0.05, 1.3 + 0.4 * (i % 2))
        for i in range(sun):
            self.panel(x0 + 1.4 + (i % 6) * 1.25, y0 + 1.6 + (i // 6) * 1.5, z + 0.05)

    def unit(self, x, y, z, s=1.4) -> None:
        """A cooling machine on its feet: louvres on the sides, a fan in its ring."""
        for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            self.block(x + a * s * 0.4 - 0.05, x + a * s * 0.4 + 0.05, y + b * s * 0.32 - 0.05, y + b * s * 0.32 + 0.05, z, z + 0.18, "#4a4d50", "steel", "zZ")
        self.box((x, y, z + 0.18 + s * 0.3), (s, s * 0.8, s * 0.6), "#a9aeb1", "paint", 0.02)
        for i in range(6):
            for f in (-1, 1):
                self.block(x - s * 0.42, x + s * 0.42, y + f * s * 0.41 - 0.012, y + f * s * 0.41 + 0.012, z + 0.26 + i * s * 0.085, z + 0.29 + i * s * 0.085, "#7e8386", "steel")
        self.lathe([(0, 0.0), (0, s * 0.30), (0.10, s * 0.32), (0.10, s * 0.27), (0.03, s * 0.26), (0.03, 0.0)], (x, y, z + 0.18 + s * 0.6), "#33373a", "cast", "Z", 20)

    def panel(self, x, y, z, w=1.05, h=1.7) -> None:
        a = math.radians(18)
        c, s = math.cos(a) * h / 2, math.sin(a) * h
        q = [(x - w / 2, y - c, z + 0.15), (x + w / 2, y - c, z + 0.15), (x + w / 2, y + c, z + 0.15 + s), (x - w / 2, y + c, z + 0.15 + s)]
        self.quads([q], "#141d2c", "paint")
        self.quads([q[::-1]], "#9a9fa3", "steel")
        self.block(x - w / 2, x + w / 2, y + c - 0.03, y + c, z, z + 0.13 + s, "#8c9195", "steel")

    def pipe_down(self, x, y, z0, z1, color="#3a3d40") -> None:
        self.tube([(x, y, z0), (x, y, z1)], 0.045, color, "paint", 8, False)
        for z in np.arange(z0 + 0.6, z1, 2.4):
            self.lathe([(-0.03, 0.058), (0.03, 0.058)], (x, y, z), color, "paint", "Z", 8)

    # -- towers --------------------------------------------------------------------------------------------------------
    def loft(self, sections, color, matter="paint", room=None, inward=False, close=True) -> None:
        """A skin through closed loops of equal length, one above the other (each (n, 3), counter-clockwise from above)."""
        s = np.asarray(sections, float)
        k, n = s.shape[:2]
        f = []
        for j in range(k - 1):
            for i in range(n if close else n - 1):
                a, b = j * n + i, j * n + (i + 1) % n
                f.append((a, b, b + n, a + n) if not inward else (b, a, a + n, b + n))
        self.add(s.reshape(-1, 3), f, color, matter, room=room)

    def cap(self, loop, color, matter="stone", down=False) -> None:
        p = np.asarray(loop, float)
        v = np.vstack([p, p.mean(0)])
        n = len(p)
        self.add(v, [((i + 1) % n, i, n) if down else (i, (i + 1) % n, n) for i in range(n)], color, matter)

    def storeys(self, loop_at, levels, glass=TOWER, slab="#c9ccce", band=0.9, fins=None, out=0.12, per_room=2, every=1, slab_matter="paint", only=None, frame="#30353a") -> None:
        """Floors of a tower between `levels`, glazed all round. `loop_at(z, out)` gives the outline (n, 3) at a height, moved out by
        `out` metres. `band`: height of the edge of the floor slab; `fins`: depth of the upright fins; `only(i, j)`: which panes are glass."""
        for j, (z0, z1) in enumerate(zip(levels, levels[1:])):
            lo, hi = loop_at(z0 + band, 0.0), loop_at(z1, 0.0)
            n = len(lo)
            e0, e1 = loop_at(z0, out), loop_at(z0 + band, out)
            sel = [i for i in range(n) if only is None or only(i, j)]
            storey = int(self.rnd.integers(0, 40)) * 2
            for i in sel:
                k = (i + 1) % n
                self.quads([[e0[i], e0[k], e1[k], e1[i]], [e1[i], e1[k], lo[k], lo[i]], [e0[k], e0[i], loop_at(z0, 0.0)[i], loop_at(z0, 0.0)[k]]], slab, slab_matter)
                q = np.array([lo[i], lo[k], hi[k], hi[i]])
                nn = np.cross(q[1] - q[0], q[3] - q[0])
                nn = nn / max(np.linalg.norm(nn), 1e-9) + self.rnd.normal(0, 0.006, 3)
                r = i // per_room * 3 + j * 131
                u0, u1 = r + (i % per_room) / per_room * 0.94 + 0.03, r + (i % per_room + 1) / per_room * 0.94 + 0.03
                self.add(q, [(0, 1, 2, 3)], glass, "room", np.tile(nn / np.linalg.norm(nn), (4, 1)), room=[(u0, storey + 0.22), (u1, storey + 0.22), (u1, storey + 0.98), (u0, storey + 0.98)])
                if i % every == 0:
                    d = fins or 0.06
                    c = (q[1] - q[0]) / max(np.linalg.norm(q[1] - q[0]), 1e-9) * 0.035
                    o0, o1 = loop_at(z0 + band, d)[i], loop_at(z1, d)[i]
                    self.quads([[o0 - c, o0 + c, o1 + c, o1 - c], [lo[i] - c, o0 - c, o1 - c, hi[i] - c], [o0 + c, lo[i] + c, hi[i] + c, o1 + c]], frame if not fins else slab, "paint")

    def ribbon(self, path, across, w, thick, color, matter="paint", normal=None) -> None:
        """A flat band swept along a path: `across` one direction a point (the width), `normal` one a point (where its face looks)."""
        p, a = np.asarray(path, float), np.asarray(across, float)
        a = a / np.linalg.norm(a, axis=1)[:, None]
        t = np.gradient(p, axis=0)
        n = np.cross(a, t) if normal is None else np.asarray(normal, float)
        n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        w = np.broadcast_to(np.asarray(w, float), (len(p),))[:, None] / 2
        c = [p - a * w - n * thick / 2, p + a * w - n * thick / 2, p + a * w + n * thick / 2, p - a * w + n * thick / 2]
        for i in range(4):
            q, r = c[i], c[(i + 1) % 4]
            v = np.vstack([q, r])
            m = len(p)
            f = [(k, m + k, m + k + 1, k + 1) for k in range(m - 1)]
            mid = v[list(f[len(f) // 2])]
            o = np.cross(mid[1] - mid[0], mid[2] - mid[0])
            if np.dot(o, mid.mean(0) - p[len(f) // 2]) < 0:
                f = [g[::-1] for g in f]
            self.add(v, f, color, matter)

    # -- planting ------------------------------------------------------------------------------------------------------
    @staticmethod
    def green(greens, p):
        """The colour of the leaves at a place: it drifts slowly through the crown from one of the greens to the next."""
        t = (0.5 + 0.5 * math.sin(p[0] * 1.9 + 1.3 * p[2]) * math.cos(p[1] * 1.7 - 0.8 * p[2])) * (len(greens) - 1)
        i = min(int(t), len(greens) - 2) if len(greens) > 1 else 0
        return srgb(greens[i]) * (1 - (t - i)) + srgb(greens[min(i + 1, len(greens) - 1)]) * (t - i)

    def twig(self, at, out, up, size, color, kind="broad", crown=None, rank=None, wide=1.0) -> None:
        """A card with the drawing of a twig: its foot at `at`, growing along `up`, facing `out`. `crown`: the direction its light comes from."""
        at, out, up = (np.asarray(v, float) for v in (at, out, up))
        up = up / np.linalg.norm(up)
        side = np.cross(up, out)
        side /= max(np.linalg.norm(side), 1e-9)
        n = np.asarray(crown if crown is not None else out, float)
        n = n / max(np.linalg.norm(n), 1e-9)
        h = size / 2 * wide
        v = [at - side * h, at + side * h, at + side * h + up * size, at - side * h + up * size]
        u, w = SPRIG[kind]
        self.add(v, [(0, 1, 2, 3)], color, "sprig", np.tile(n, (4, 1)), room=[(u, w), (u + 0.5, w), (u + 0.5, w + 0.5), (u, w + 0.5)], rank=rank)

    def clump(self, centre, radii, n, size, greens, kind="broad", low=-0.2) -> None:
        """A mass of leaves: cards spread in an ellipsoid, thicker at the skin, darker inside and below."""
        c, r = np.asarray(centre, float), np.broadcast_to(np.asarray(radii, float), (3,))
        for i in range(n):
            z = low + (1 - low) * self.rnd.random()
            a, k = self.rnd.random() * math.tau, self.rnd.random() ** 0.35
            d = np.array([math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z])
            up = d + self.rnd.normal(0, 0.45, 3) + (0, 0, 0.35)
            face = np.cross(up, self.rnd.normal(0, 1, 3))
            shade = (0.45 + 0.55 * k) * (0.72 + 0.28 * max(0, z)) * (0.94 + 0.12 * self.rnd.random())
            g = self.green(greens, c + d * r) * shade
            hexa = "#" + "".join(f"{int(round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))):02x}" for x in np.clip(g, 0, 1))
            s = size * (0.75 + 0.5 * self.rnd.random())
            u = up / np.linalg.norm(up)
            self.twig(c + d * r * k - u * s * 0.5, face, up, s, hexa, kind, d + (0, 0, 0.55))

    def shrub(self, x, y, z, r=0.5, h=0.7, greens=("#4d6b2f", "#3f5c2a", "#5f7c38"), kind="broad", n=None) -> None:
        self.clump((x, y, z + h * 0.42), (r, r, h * 0.62), n or int(60 + 130 * r), 0.20 + 0.14 * r, greens, kind, -0.5)

    def grass(self, x, y, z, h=0.7, colors=("#8d8a4e", "#7c8446", "#a39a5c"), n=5) -> None:
        for i in range(n):
            a = math.pi * i / n + self.rnd.random() * 0.4
            self.twig((x, y, z), (math.cos(a), math.sin(a), 0), (self.rnd.normal(0, 0.12), self.rnd.normal(0, 0.12), 1), h * (0.85 + 0.3 * self.rnd.random()), colors[i % len(colors)], "blade", (0, 0, 1))

    def bed(self, x0, x1, y0, y1, z=0.0, n=None, edge=True, tall=0.55) -> None:
        """A planted bed: earth, shrubs, grasses and a few stones."""
        if edge:
            self.quads([[(x0, y0, z + 0.05), (x1, y0, z + 0.05), (x1, y1, z + 0.05), (x0, y1, z + 0.05)]], "#3a2f25", "stone")
        area = (x1 - x0) * (y1 - y0)
        for i in range(n or int(area * 1.5)):
            x, y = x0 + (x1 - x0) * self.rnd.random(), y0 + (y1 - y0) * self.rnd.random()
            u = self.rnd.random()
            if u < 0.5:
                self.shrub(x, y, z, 0.28 + 0.25 * self.rnd.random(), tall * (0.7 + 0.6 * self.rnd.random()))
            elif u < 0.88:
                self.grass(x, y, z, tall * (0.9 + 0.6 * self.rnd.random()))
            else:
                self.rock(x, y, z, 0.22 + 0.25 * self.rnd.random())

    def rock(self, x, y, z, r, color="#8d8b85") -> None:
        """A boulder: a ball cut by a few planes, its edges worn, a little rough."""
        n, m = 18, 11
        a = np.arange(n) * math.tau / n
        cuts = self.rnd.normal(0, 1, (9, 3)) + (0, 0, 0.35)
        cuts /= np.linalg.norm(cuts, axis=1)[:, None]
        far = 0.62 + 0.30 * self.rnd.random(9)
        v = []
        for b in np.linspace(-0.45, math.pi / 2, m):
            d = np.column_stack([np.cos(a) * math.cos(b), np.sin(a) * math.cos(b), np.full(n, math.sin(b))])
            k = np.min(np.where(d @ cuts.T > 0.05, far / np.maximum(d @ cuts.T, 0.05), 1.0), axis=1)
            k = np.minimum(k, 1.0) * (1 + 0.03 * np.sin(d[:, 0] * 9 + x) * np.sin(d[:, 1] * 8 + y))
            v.append(d * k[:, None] * r * (1.25, 1.0, 0.78) + (x, y, z))
        f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)]
        self.add(np.vstack(v), f, color, "stone")

    def limb(self, a, b, r0, r1, color, bend=0.12, n=5, seg=7):
        """A branch that is never quite straight; returns its points."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        long = np.linalg.norm(b - a)
        off = self.rnd.normal(0, bend * long, (n, 3))
        t = np.linspace(0, 1, n)
        p = a + (b - a) * t[:, None] + off * np.sin(np.pi * t)[:, None] * 0.6
        self.tube(p, r0 + (r1 - r0) * t, color, "bark", seg, False)
        return p

    def tree(self, x, y, z, high=6.5, spread=1.9, greens=("#55752f", "#476628", "#6b8a3a"), bark="#6d6256", leaves=1300, kind="small", size=0.40, bare=0.34) -> None:
        """A young street tree: a trunk, limbs that fork twice, and cards of leaves along the thin twigs."""
        base = np.array([x, y, z], float)
        top = base + (self.rnd.normal(0, 0.2), self.rnd.normal(0, 0.2), high * 0.82)
        trunk = self.limb(base, top, high * 0.018, high * 0.005, bark, 0.02, 9, 9)
        ends = []
        for i in range(13):
            t = bare + (0.97 - bare) * i / 12
            p = trunk[0] + (trunk[-1] - trunk[0]) * t
            a = i * 2.39996 + self.rnd.normal(0, 0.3)
            reach = spread * (1.05 - 0.75 * abs((t - bare) / (1 - bare) - 0.28) ** 1.2) * (0.85 + 0.3 * self.rnd.random())
            q = p + (math.cos(a) * reach, math.sin(a) * reach, reach * (0.55 + 0.5 * t))
            arm = self.limb(p, q, high * 0.0065 * (1.2 - t), 0.012, bark, 0.08, 6, 6)
            for k in range(4):
                s = arm[2 + k % 4]
                e = s + (q - p) * 0.35 + self.rnd.normal(0, 0.28 * reach, 3) + (0, 0, 0.1 * reach)
                self.limb(s, e, 0.013, 0.005, bark, 0.1, 3, 3)
                ends.append((s, e))
        mid = base + (0, 0, high * 0.66)
        for i in range(leaves):
            s, e = ends[i % len(ends)]
            p = s + (e - s) * (0.25 + 0.85 * self.rnd.random()) + self.rnd.normal(0, 0.10 + 0.05 * spread, 3)
            d = p - mid
            up = d / max(np.linalg.norm(d), 1e-6) + self.rnd.normal(0, 0.5, 3)
            k = min(1.0, np.linalg.norm(d[:2]) / spread)
            col = np.clip(self.green(greens, p) * (0.55 + 0.45 * k) * (0.94 + 0.12 * self.rnd.random()), 0, 1)
            hexa = "#" + "".join(f"{int(round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))):02x}" for v in col)
            s = size * (0.75 + 0.5 * self.rnd.random())
            self.twig(p - up / np.linalg.norm(up) * s * 0.4, np.cross(up, self.rnd.normal(0, 1, 3)), up, s, hexa, kind, d + (0, 0, 0.6 * spread))

    def paving(self, x0, x1, y0, y1, z=0.0, color="#a5a29b", step=1.2, thick=0.10) -> None:
        self.block(x0, x1, y0, y1, z - thick, z, "#6f6d68", "stone", "zZ")
        n, k = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
        gx, gy = np.linspace(x0, x1, n + 1), np.linspace(y0, y1, k + 1)
        for a, b in zip(gx, gx[1:]):
            for c, d in zip(gy, gy[1:]):
                self.quads([[(a + 0.008, c + 0.008, z), (b - 0.008, c + 0.008, z), (b - 0.008, d - 0.008, z), (a + 0.008, d - 0.008, z)]], _tone(color, 0.94 + 0.12 * self.rnd.random()), "stone")
        self.quads([[(x0, y0, z - 0.012), (x1, y0, z - 0.012), (x1, y1, z - 0.012), (x0, y1, z - 0.012)]], "#55524c", "stone")


def _tone(color: str, k: float) -> str:
    return "#" + "".join(f"{max(0, min(255, round(int(color[i : i + 2], 16) * k))):02x}" for i in (1, 3, 5))
