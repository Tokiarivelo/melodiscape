"""What boats and aircraft share (bpy 5): skins through rows of points, hulls with their bands of paint, deckhouses with real windows, rails,
masts and rigging, wings, engines, letters on any curve. On top of `sculpt_kit.py`; used by `build_boats.py` and `build_aircraft.py`.

Metres, Z up, bow or nose toward +X, port (left) at +Y. A boat floats at z = 0: what is under is under water, at most `UNDER` metres of it
(the app sinks the model by that much).
"""

from __future__ import annotations

import json
import math

import numpy as np
from build_motor import both
from real_kit import grown
from sculpt_kit import Sculpt, resample
from town_kit import _letters

UNDER = 0.6
ROPE, TEAK, OAR = "#cfc4a8", "#a9804f", "#b98d58"


def rect(a, b, c, d):
    return [(a, c), (b, c), (b, d), (a, d)]


def split_long(v, f, limit: float):
    """The same flat drawing with no edge longer than `limit`: long edges are halved, on both sides alike."""
    v, f = [tuple(p) for p in np.asarray(v, float)], [tuple(map(int, t)) for t in f]
    for _ in range(9):
        middle, out = {}, []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in middle:
                p, q = np.array(v[a]), np.array(v[b])
                middle[key] = None
                if np.linalg.norm(p - q) > limit:
                    v.append(tuple((p + q) / 2))
                    middle[key] = len(v) - 1
            return middle[key]

        for a, b, c in f:
            x, y, z = mid(a, b), mid(b, c), mid(c, a)
            n = (x is not None) + (y is not None) + (z is not None)
            if n == 0:
                out.append((a, b, c))
            elif n == 3:
                out += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
            else:
                while x is None or (n == 2 and y is None):
                    a, b, c, x, y, z = b, c, a, y, z, x
                out += [(a, x, c), (x, b, c)] if n == 1 else [(x, b, y), (a, x, y), (a, y, c)]
        if len(out) == len(f):
            break
        f = out
    return np.array(v), np.array(f)


class Craft(Sculpt):
    def rows(self, rows, color, matter="paint", closed=True, inward=False, rank=None) -> None:
        """A skin through rows of points of equal length, its face away from the middle of the rows (whichever way they were drawn)."""
        r = np.asarray(rows, float)
        n, m = r.shape[:2]
        f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(n - 1) for i in range(m if closed else m - 1)]
        v = r.reshape(-1, 3)
        q = v[np.array(f)]
        out = (np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]) * (q.mean(1) - v.mean(0))).sum()
        self.add(v, [t[::-1] for t in f] if (out < 0) != inward else f, color, matter, rank=rank)

    def lid(self, loop, color, matter="paint", towards=(0, 0, 1), rank=None) -> None:
        """A flat (or nearly flat) closed outline filled, its face `towards` a direction."""
        p = np.asarray(loop, float)
        c = p.mean(0)
        n = np.cross(p - c, np.roll(p, -1, 0) - c).sum(0)
        i = np.arange(len(p))
        f = np.stack([i, (i + 1) % len(p), np.full(len(p), len(p))], 1)
        self.add(np.vstack([p, c]), f if n @ np.asarray(towards, float) > 0 else f[:, ::-1], color, matter, rank=rank)

    # -- hulls ---------------------------------------------------------------------------------------------------------
    def hull(self, c: dict) -> dict:
        """The outside of a boat, both sides. `c`: L length, B beam, `beam(t)` share of the half beam at the deck (t: 0 stern, 1 bow), `sheer(t)` height
        of the deck edge, `keel(t)` lowest point (cut at -UNDER), `full(t)` 0.2 a barge .. 1 a V, `rake` metres the bow leans out, `bands` =
        [(top, colour, matter)...] upward: a height, or a string "-0.3" = under the sheer; the last one None = the sheer."""
        L, h, n = c["L"], c["B"] / 2, c.get("n", 48)
        T = 1 - (1 - np.linspace(0, 1, n)) ** 1.6 if c.get("dense_bow", True) else np.linspace(0, 1, n)
        self.form = c
        top = np.array([c["sheer"](t) for t in T])
        low = np.array([c["keel"](t) for t in T])

        def edge(t, z):
            """(x, half breadth) of the side at the share `t` of the length and the height z."""
            z0, z1 = c["keel"](t), c["sheer"](t)
            s = np.clip((z - z0) / max(z1 - z0, 1e-6), 0, 1)
            x = -L / 2 + L * t + c.get("rake", 0) * (s - 1) * max(0, (t - 0.55) / 0.45) ** 1.5 - c.get("back", 0) * (s - 1) * max(0, 0.25 - t) * 4
            return x, h * c["beam"](t) * s ** c["full"](t)

        self.edge = edge
        level = lambda b, i: top[i] if b is None else top[i] + float(b) if isinstance(b, str) else min(b, top[i])
        lo = np.maximum(low, -UNDER)
        for color, matter, up, k in [(q[1], q[2] if len(q) > 2 else "paint", q[0], j) for j, q in enumerate(c["bands"])]:
            hi = np.array([max(level(up, i), lo[i]) for i in range(n)])
            m = c.get("m", 7) if k else 5
            rows = np.array([[(lambda e, z: (e[0], -e[1], z))(edge(t, z), z) for z in lo[i] + (hi[i] - lo[i]) * np.linspace(0, 1, m)] for i, t in enumerate(T)])
            both(self, lambda: self._side(rows, color, matter))
            first, last = rows[0], rows[-1]
            for end, way in ((first, -1), (last, 1)):  # the transom, or the stem when it is not sharp
                if np.abs(end[:, 1]).max() > 0.02:
                    self.lid(np.vstack([end, (end * (1, -1, 1))[::-1]]), color, matter, (way, 0, 0))
            lo = hi
        self.top = top
        return c

    def _side(self, rows, color, matter):
        n, m = rows.shape[:2]
        f = [(j * m + i, (j + 1) * m + i, (j + 1) * m + i + 1, j * m + i + 1) for j in range(n - 1) for i in range(m - 1)]
        self.add(rows.reshape(-1, 3), f, color, matter)

    def flank(self, p):
        """The surface of the starboard side for letters and ports: p = (x, z) with x counted along the boat."""
        p = np.atleast_2d(np.asarray(p, float))
        out = []
        for x, z in p:
            a, b = 0.0, 1.0
            for _ in range(24):
                m = (a + b) / 2
                a, b = (m, b) if self.edge(m, z)[0] < x else (a, m)
            out.append((x, -self.edge((a + b) / 2, z)[1], z))
        return np.array(out)

    def deck_line(self, drop=0.0, inset=0.0, t0=0.0, t1=1.0, n=40):
        """The deck edge of the starboard side from stern to bow, `drop` under the sheer and `inset` inside it."""
        out = []
        for t in np.linspace(t0, t1, n):
            z = self.form["sheer"](t) - drop
            x, y = self.edge(t, z)
            out.append((x - (inset * 0.8 if t > 0.98 else 0), -max(y - inset, 0.0), z))
        return np.array(out)

    def deck(self, drop, color, matter="wood", inside="#eceae2", inset=0.06, rail=("#8a5f36", "wood", 0.045)) -> None:
        """A deck `drop` under the sheer, the bulwark's inner face, and the capping rail."""
        a, b = self.deck_line(drop, inset), self.deck_line(0.0, inset)
        n = len(a)
        self.rows([a, a * (1, -1, 1)], color, matter, closed=False)
        if self.n[-1] is None and self._up(self.v[-1], self.f[-1] - (self.count - len(self.v[-1]))) < 0:
            self.f[-1] = self.f[-1][:, ::-1]
        if drop > 0.02:
            def wall():
                v = np.vstack([a, b])
                self.add(v, [(i + 1, i, i + n, i + 1 + n) for i in range(n - 1)], inside, "paint")
            both(self, wall)
        if rail:
            path = self.deck_line(0.0, inset * 0.5)
            both(self, lambda: self.tube(path, rail[2], rail[0], rail[1], 8))

    @staticmethod
    def _up(v, f):
        p = v[f]
        return np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 2].sum()

    # -- deckhouses ------------------------------------------------------------------------------------------------------
    def house(self, plan, z0, z1, color, holes=(), lean=0.0, roof=None, over=0.12, matter="paint", glass="#18222a", top_matter="paint", joint=0.045, thick=0.08) -> None:
        """Walls round `plan` (x, y corners counter-clockwise, rounded beforehand) from z0 to z1, leaning in by `lean`, with real windows.
        `holes`: (side, a, b, low, high): on the wall between two corners of the plan ("f" the front at +X, "s" both sides, "b" the back), a..b metres
        along it from its middle (+ = toward the bow, or to port), low..high above z0."""
        p = np.asarray(plan, float)
        q = np.vstack([p, p[:1]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        mid = p.mean(0)
        half = (p.max(0) - p.min(0)) / 2

        def surface(w):
            w = np.atleast_2d(np.asarray(w, float))
            u = np.mod(w[:, 0], s[-1])
            x, y = np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])
            k = 1 - lean * (w[:, 1] - z0) / np.maximum(half.min(), 1e-6)
            return np.column_stack([mid[0] + (x - mid[0]) * k, mid[1] + (y - mid[1]) * k, w[:, 1]])

        # the shares of the outline that face front, port, back, starboard
        t = np.linspace(0, s[-1], 2000, endpoint=False)
        xy = surface(np.column_stack([t, np.full(2000, z0)]))[:, :2]
        def at(way, v):
            """Outline length where the wall looks along `way` and its cross coordinate is v."""
            if way == "f":
                pick = xy[:, 0] > mid[0]
                return t[pick][np.abs(xy[pick, 1] - mid[1] - v).argmin()]
            if way == "b":
                pick = xy[:, 0] < mid[0]
                return t[pick][np.abs(xy[pick, 1] - mid[1] - v).argmin()]
            pick = xy[:, 1] > mid[1] if way == "p" else xy[:, 1] < mid[1]
            return t[pick][np.abs(xy[pick, 0] - mid[0] - v).argmin()]

        loops = []
        for way, a, b, lo, hi in holes:
            for w in ("p", "q") if way == "s" else (way,):
                u0, u1 = sorted((at(w, a), at(w, b)))
                if u1 - u0 > s[-1] / 2:
                    u0, u1 = u1, u0 + s[-1]
                loops.append(resample(self.round_loop(rect(u0, u1, z0 + lo, z0 + hi), min(0.12, (hi - lo) * 0.22)), 0.4))
        cut = 0.0
        while any(l[:, 0].min() - 0.02 < cut < l[:, 0].max() + 0.02 or l[:, 0].max() > cut + s[-1] for l in loops) and cut < s[-1]:
            cut += 0.05
        loops = [l + (s[-1], 0) if l[:, 0].min() < cut else l for l in loops]
        self.skin(surface, rect(cut, cut + s[-1], z0, z1), loops, color, matter, 0.6, depth=thick)
        for l in loops:
            self.glaze(surface, l, joint, 0.02, glass, "#15171a")
        if roof:
            flat = surface(np.column_stack([np.linspace(0, s[-1], 60, endpoint=False), np.full(60, z1)]))
            wide = grown(flat[:, :2], over)
            z = np.full(60, z1)
            rows = [np.column_stack([flat[:, :2], z]), np.column_stack([wide, z + 0.01]), np.column_stack([wide, z + 0.09]), np.column_stack([grown(wide, -0.05), z + 0.13])]
            self.rows(rows, roof, top_matter)
            self.lid(rows[-1], roof, top_matter)

    @staticmethod
    def round_loop(loop, r, n=4):
        p, out = np.asarray(loop, float), []
        for i in range(len(p)):
            a, b, q = p[i - 1], p[i], p[(i + 1) % len(p)]
            s0, s1 = (b + (e - b) * min(r / np.linalg.norm(e - b), 0.45) for e in (a, q))
            out += [s0 * (1 - t) ** 2 + 2 * b * t * (1 - t) + s1 * t * t for t in np.linspace(0, 1, n)]
        p = np.array(out)
        return p if (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() > 0 else p[::-1]

    def plan(self, x0, x1, w, bow=0.6, r=0.25):
        """The outline of a deckhouse, x0 its back, x1 its front, `w` wide, its front rounded by `bow`."""
        front = [(x1 - bow * abs(q) ** 2.2, w / 2 * q) for q in np.linspace(-1, 1, 13)]
        return self.round_loop([*front, (x0, w / 2), (x0, -w / 2)], r, 4)

    # -- what stands on a deck -------------------------------------------------------------------------------------------
    def rails(self, path, high=1.0, color="#e8eaea", bars=3, step=1.4, r=0.018, matter="paint") -> None:
        """Stanchions and rails along a path on a deck."""
        p = resample(np.asarray(path, float), step, False)
        for q in p:
            self.bar(q, q + (0, 0, high), r * 1.15, color, matter, 6)
        for i in range(bars):
            self.tube(np.asarray(path, float) + (0, 0, high * (i + 1) / bars), r, color, matter, 6)

    def line(self, a, b, sag=0.0, r=0.012, color=ROPE, matter="cloth", n=10) -> None:
        """A rope or a wire that hangs by `sag`."""
        t = np.linspace(0, 1, n)[:, None]
        p = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
        p[:, 2] -= sag * 4 * (t * (1 - t))[:, 0]
        self.tube(p, r, color, matter, 5)

    def fender(self, p, r=0.13, high=0.55, color="#f2f2ee") -> None:
        self.lathe([(0, 0.0), (0.03, r * 0.6), (0.10, r), (high - 0.1, r), (high - 0.03, r * 0.6), (high, 0.0)], np.asarray(p, float) - (0, 0, high), color, "rubber", "Z", 14)
        self.line(p, np.asarray(p, float) + (0, 0.05, 0.4))

    def ring_buoy(self, p, way="Y", r=0.36) -> None:
        a = np.linspace(0, math.tau, 25)
        for i in range(8):
            seg = a[i * 3 : i * 3 + 4]
            c, s = np.cos(seg) * r, np.sin(seg) * r
            q = {"Y": np.column_stack([c, 0 * c, s]), "X": np.column_stack([0 * c, c, s])}[way]
            self.tube(q + np.asarray(p, float), 0.055, "#e2491f" if i % 2 else "#f4f2ec", "rubber", 8, caps=False)

    def flag(self, p, colours, w=0.9, h=0.6, way=-1) -> None:
        """Three stripes in the wind, trailing toward -X (`way`)."""
        u = np.linspace(0, 1, 9)
        for j, col in enumerate(colours):
            z0, z1 = -h * j / len(colours), -h * (j + 1) / len(colours)
            row = lambda z: np.column_stack([p[0] + way * u * w, p[1] + 0.10 * w * u * np.sin(u * 7), p[2] + z - 0.12 * w * u**2])
            v = np.vstack([row(z0), row(z1)])
            f = [(i, i + 1, i + 10, i + 9) for i in range(8)]
            self.add(v, f, col, "cloth")
            self.add(v, [q[::-1] for q in f], col, "cloth")

    # -- letters, wings, engines -------------------------------------------------------------------------------------------
    def decal(self, surf, words, u, z, high, color, matter="paint", off=0.006, flip=False, step=0.0) -> None:
        """Letters laid on a surface; `flip`: on the other side of the vehicle (y mirrored), still readable. Their triangles are split down to
        `step` metres (default a fifth of a letter): a long one would dive into a round body."""
        v, f = _letters(words)
        v, f = split_long(v, f, (step or high / 5) * _letters("H")[0][:, 1].max() / high)
        k = high / _letters("H")[0][:, 1].max()
        p = v * k
        p = p - [(p[:, 0].min() + p[:, 0].max()) / 2, high / 2]
        if flip:
            q = surf(np.column_stack([u - p[:, 0], z + p[:, 1]])) + (0, -off, 0)
            self.add(q * (1, -1, 1), f, color, matter)
        else:
            self.add(surf(np.column_stack([u + p[:, 0], z + p[:, 1]])) + (0, -off, 0), f, color, matter)

    @staticmethod
    def airfoil(chord, thick, n=14, camber=0.02):
        """The section of a wing: (behind the leading edge, up), nose first, over the top and back below."""
        x = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
        t = 5 * thick * (0.2969 * np.sqrt(x) - 0.126 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1015 * x**4)
        c = camber * 4 * x * (1 - x)
        return np.vstack([np.column_stack([x, c + t]), np.column_stack([x, c - t])[::-1][1:-1]]) * chord

    def wing(self, sections, color, matter="paint", tip=None, upright=False, inside=False) -> None:
        """A skin through `sections` = [(x of the leading edge, y, z, chord, thickness)...]; `upright`: a fin (its thickness lies along Y)."""
        rows = []
        for x, y, z, chord, thick in sections:
            a = self.airfoil(chord, thick, camber=0 if upright else 0.02)
            rows.append(np.column_stack([x - a[:, 0], y + a[:, 1], np.full(len(a), z)]) if upright else np.column_stack([x - a[:, 0], np.full(len(a), y), z + a[:, 1]]))
        self.rows(rows, color, matter)
        for end, other in ((rows[-1], rows[-2]), (rows[0], rows[1])):
            self.lid(end, tip or color, matter, end.mean(0) - other.mean(0))

    def done(self, name, far=None, hollow=0.7, reach=1.2, rays=28, ground=False):
        """`far()`: what is drawn from afar in place of everything; without it the parts go by their size."""
        if far:
            self.k = [2 if r in (None, 0, 1) else r for r in self.k]
            self.ranked(3, far)
        obj = self.finish(name, hollow, reach, rays, ground=ground)
        life = getattr(self, "_life", None)
        if life and any(life.values()):
            obj["life"] = json.dumps(life)
        return obj
