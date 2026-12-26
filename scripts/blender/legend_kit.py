"""Towers, spires and mounds on top of `hamlet_kit.py`, for castles, manors and everything out of a tale. Metres, Z up, front at -Y.

- `spun_tiles`: tiles laid in rings on any turned roof (cone, bell, witch's hat); `hip_roof`: a roof of four slopes through any levels
  (pyramid, mansard, bell-cast), tile by tile; `cresting`: the iron lace on a flat roof.
- `round_tower`: battered base, string courses, corbelled gallery with battlements, windows, roof, finial, flag.
- `mound`: a hill whose steep parts are bare rock. `bend`: leans or curls what stands above a height (the crooked tower of a wizard).
"""

from __future__ import annotations

import math

import numpy as np
from build_street import shade, slat
from hamlet_kit import SLATE, Hamlet, noise
from mathutils import Matrix
from real_kit import srgb

TAU = math.tau


class Legend(Hamlet):
    coarse = False  # while the light twin of an object is drawn (`twins`)

    def twins(self, build) -> None:
        """`build()` twice from the same dice: in full for the visitor beside it, plain (`self.coarse`) for the middle distance and beyond."""
        dice = self.rnd.bit_generator.state
        self.ranked(2, build)
        self.rnd.bit_generator.state, self.coarse = dice, True
        self.ranked(3, build)
        self.coarse = False

    # -- roofs ---------------------------------------------------------------------------------------------------------
    def spun_tiles(self, profile, centre=(0, 0, 0), pal=SLATE, gauge=0.20, w=0.24, thick=0.018, moss=0.05, wobble=1.0, base=True, seg=40) -> None:
        """Tiles in rings on the surface turned from `profile` ((radius, height) from the eave up)."""
        p = np.asarray(profile, float)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        rnd, c = self.rnd, np.asarray(centre, float)
        rows = int(s[-1] / gauge)
        rad = lambda q: np.interp(q, s, p[:, 0])
        hgt = lambda q: np.interp(q, s, p[:, 1])
        j, a0, a1 = [], [], []
        for r in range(rows):
            n = max(6, int(math.ceil(TAU * rad(r * gauge) / w)))
            a = TAU * (np.arange(n) + 0.5 * (r % 2) + rnd.normal(0, 0.03 * wobble, n)) / n
            j.append(np.full(n, r))
            a0.append(a)
            a1.append(a + TAU / n * (0.975 - 0.02 * rnd.random(n)))
        j, a0, a1 = np.concatenate(j), np.concatenate(a0), np.concatenate(a1)
        m = len(j)
        s0 = np.maximum(j * gauge + rnd.normal(0, 0.03 * wobble, m) * gauge, 0)
        s1 = np.minimum(s0 + gauge * 1.8, s[-1])
        lift = thick * 1.9 + np.abs(rnd.normal(0, 0.10 * wobble, m)) * thick

        def at(a, q, h):
            e = 0.02
            dr, dz = rad(q + e) - rad(q - e), hgt(q + e) - hgt(q - e)
            k = np.maximum(np.hypot(dr, dz), 1e-9)
            r = rad(q) + h * dz / k
            return np.column_stack([r * np.cos(a), r * np.sin(a), hgt(q) - h * dr / k]) + c
        zero = np.full(m, thick * 0.5)
        v = np.stack([at(a0, s0, lift), at(a1, s0, lift), at(a1, s1, zero), at(a0, s1, zero), at(a0, s0, lift - thick), at(a1, s0, lift - thick)], 1)
        k = np.arange(m)[:, None] * 6
        f = np.vstack([k + (0, 1, 2, 3), k + (4, 5, 1, 0)])
        self.add(v.reshape(-1, 3), f, "#ffffff", "stone", rank=2)
        cols = np.array([srgb(q) for q in pal])[rnd.integers(0, len(pal), m)] * rnd.uniform(0.80, 1.16, m)[:, None]
        green = rnd.random(m) < moss
        cols[green] = cols[green] * 0.45 + srgb("#5d6a35") * 0.55
        self.c[-1] = np.repeat(np.clip(cols, 0, 1), 6, 0)
        if base:
            self.lathe([(z, r) for r, z in p], c, pal[0], "tile", "Z", seg)

    def laid_stones(self, profile, centre=(0, 0, 0), color="#8c8375", gauge=0.42, w=0.62, out=0.05, seg=48) -> None:
        """Walling of real stones on a turned wall (`profile`: (radius, height)): each a cushion of its own size, the mortar set back."""
        p, c, rnd = np.asarray(profile, float), np.asarray(centre, float), self.rnd
        rad = lambda z: np.interp(z, p[:, 1], p[:, 0])
        z, rows = p[0, 1], []
        while z < p[-1, 1] - 0.05:
            h = min(gauge * rnd.uniform(0.72, 1.25), p[-1, 1] - z)
            n = max(8, int(TAU * rad(z) / w))
            cut = np.sort((np.arange(n) + rnd.uniform(-0.28, 0.28, n)) / n) * TAU + rnd.random() * 6
            rows.append(np.column_stack([cut, np.append(cut[1:], cut[0] + TAU), np.full(n, z), np.full(n, z + h)]))
            z += h
        a0, a1, z0, z1 = np.vstack(rows).T
        m, g = len(a0), 0.014
        r = rad((z0 + z1) / 2)
        a0, a1, z0, z1 = a0 + g / r, a1 - g / r, z0 + g, z1 - g
        lift = out * rnd.uniform(0.55, 1.35, m)
        e = 0.055
        corner = lambda s, t, d, k: np.stack([(rad(np.where(t, z1, z0)) + d) * np.cos(np.where(s, a1 - k / r, a0 + k / r)), (rad(np.where(t, z1, z0)) + d) * np.sin(np.where(s, a1 - k / r, a0 + k / r)), np.where(t, z1 - k, z0 + k)], 1)
        v = np.stack([corner(s, t, d, k) for d, k in ((np.full(m, -0.05), 0), (lift, e)) for s, t in ((0, 0), (1, 0), (1, 1), (0, 1))], 1) + c
        k = np.arange(m)[:, None] * 8
        f = np.vstack([k + (4, 5, 6, 7), k + (0, 1, 5, 4), k + (1, 2, 6, 5), k + (2, 3, 7, 6), k + (3, 0, 4, 7)])
        self.add(v.reshape(-1, 3), f, "#ffffff", "stone", rank=1)
        col = srgb(color) * rnd.uniform(0.72, 1.22, m)[:, None] * (1 + rnd.normal(0, 0.035, (m, 3)))
        old = rnd.random(m) < 0.10
        col[old] = col[old] * 0.6 + srgb("#66703f") * 0.4
        self.c[-1] = np.repeat(np.clip(col, 0, 1), 8, 0)
        self.lathe([(q, r_) for r_, q in p], c, shade(color, 0.62), "stone", "Z", seg)

    def hip_roof(self, x0, x1, y0, y1, levels, pal=SLATE, gauge=0.20, w=0.24, thick=0.016, moss=0.05, hip="#5a5e63", flat=True, sag=0.0) -> None:
        """Four slopes through `levels` ((inset, height) from the eaves up): one step is a pyramid or a hipped roof, two a bell-cast or a mansard."""
        for (i0, z0), (i1, z1) in zip(levels[:-1], levels[1:]):
            d, h = i1 - i0, z1 - z0
            L = math.hypot(d, h)
            up = np.array([0, d, h]) / L

            def side(wide, s):
                run = wide - 2 * i0
                if run > 0.05:
                    self.tiles((i0, i0, z0), (1, 0, 0), up, run, L, pal, gauge, w, thick, moss, sag, lambda v: (v * d / L, run - v * d / L))
                    self.deck([(i0, i0, z0), (wide - i0, i0, z0), (wide - i1, i1, z1), (i1, i1, z1)], pal)
            self.around(x0, x1, y0, y1, side)
            for sx, sy in ((0, 0), (1, 0), (1, 1), (0, 1)):
                a, b = [np.array([x1 - i if sx else x0 + i, y1 - i if sy else y0 + i, z + 0.02]) for i, z in ((i0, z0), (i1, z1))]
                self.tube([a, (a + b) / 2, b], 0.055, hip, "steel", 7)
        i, z = levels[-1]
        if flat and x1 - x0 - 2 * i > 0.2 and y1 - y0 - 2 * i > 0.2:
            self.quads([[(x0 + i, y0 + i, z), (x1 - i, y0 + i, z), (x1 - i, y1 - i, z), (x0 + i, y1 - i, z)]], hip, "steel")
        elif x1 - x0 - 2 * i > 0.2:
            self.ridge((x0 + i, (y0 + y1) / 2, z + 0.03), (x1 - i, (y0 + y1) / 2, z + 0.03), 0.11, hip)

    def cresting(self, x0, x1, y0, y1, z, high=0.8, color="#1c1e20", step=0.34, miss=0.0) -> None:
        """Iron lace round a flat roof: rails, spears, rings; `miss`: share of the pieces that time took away."""
        def side(L, s):
            for h in (0.06, high * 0.58):
                self.bar((0, 0, z + h), (L, 0, z + h), 0.016, color, "cast", 6)
            n = max(2, round(L / step))
            for i in range(n + 1):
                x = L * i / n
                if self.rnd.random() < miss:
                    continue
                tall = high * (1.25 if i % 4 == 0 else 0.92)
                self.bar((x, 0, z), (x, 0, z + tall), 0.012, color, "cast", 6)
                self.lathe([(z + tall - 0.04, 0.012), (z + tall, 0.032), (z + tall + 0.12, 0.0)], (x, 0, 0), color, "cast", "Z", 6)
                if i < n and self.rnd.random() > miss:
                    t = np.linspace(0, TAU, 15)
                    r = L / n * 0.36
                    self.tube(np.column_stack([x + L / n / 2 + r * np.cos(t), np.zeros(15), z + high * 0.32 + r * np.sin(t)]), 0.009, color, "cast", 5, False)
        self.around(x0, x1, y0, y1, side)

    def finial(self, x, y, z, s=1.0, color="#b8923c", flag=None, bend=0.0) -> None:
        self.lathe([(-0.25 * s, 0.20 * s), (0, 0.11 * s), (0.10 * s, 0.20 * s), (0.24 * s, 0.22 * s), (0.38 * s, 0.12 * s), (0.44 * s, 0.04 * s), (2.2 * s, 0.025 * s), (2.3 * s, 0.0)], (x, y, z), color, "steel", "Z", 16)
        if flag:
            n = 26
            u, h = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, 7), indexing="ij")
            w, t = 2.3 * s, 1.05 * s
            swallow = np.where(u > 0.72, np.abs(h - 0.5) * 2 >= (u - 0.72) / 0.28 * 0.9, True)
            wave = 0.16 * s * np.sin(u * 7.5 + h * 0.8) * u
            p = np.stack([x + u * w, y + wave, z + 1.05 * s + h * t * (1 - 0.25 * u) + 0.12 * u * t - 0.10 * s * u * u], -1)
            q = np.arange(n * 7).reshape(n, 7)
            f = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
            f = f[swallow.ravel()[f].all(1)]
            self.add(p.reshape(-1, 3), np.vstack([f, f[:, ::-1]]), flag, "cloth")
            band = srgb("#d9b84e")
            self.c[-1][(np.abs(h - 0.5) < 0.12).ravel()] = band

    def clapboards(self, L, z0, z1, holes, color, gauge=0.13, bare=0.10, gone=0.0, side=None) -> None:
        """Weatherboards nailed on the wall y = 0 round its openings, each lapping the one below; `bare`: share that lost its paint, `gone`: share
        that fell off (tarred felt behind). `side(z)`: the (left, right) ends of a row, for a gable. From afar one flat sheet stands for them."""
        self.ranked(2, lambda: self._clapboards(L, z0, z1, holes, color, gauge, bare, gone, side))
        ends = side or (lambda z: (0.0, L))
        far = shade(color, 0.92)
        if side is None:
            self.ranked(3, lambda: self.wall(L, z0, z1, holes, far, "wood", 0.0, None, 0.0, -0.03))
        else:
            (a, b), (c, d) = ends(z0), ends(z1)
            m = (z1 - z0) / 12
            for i in range(12):  # in strips, round the openings
                (a, b), (c, d), z = ends(z0 + m * i), ends(z0 + m * (i + 1)), z0 + m * i
                for p, q in self._runs(a, b, z + m / 2, 0, holes, m):
                    t = lambda x, e=(a, b, c, d): max(e[2], min(e[3], x))
                    self.add([(p, -0.03, z), (q, -0.03, z), (t(q), -0.03, z + m), (t(p), -0.03, z + m)], [(0, 1, 2, 3)], far, "wood", rank=3)

    def _clapboards(self, L, z0, z1, holes, color, gauge, bare, gone, side) -> None:
        n = int((z1 - z0) / gauge)
        g = (z1 - z0) / n
        mix = [round(int(color[i:i + 2], 16) * 0.5 + int("7c7468"[i - 1:i + 1], 16) * 0.5) for i in (1, 3, 5)]
        worn = "#" + "".join(f"{v:02x}" for v in mix)  # bare wood keeps a little of the old paint
        for i in range(n):
            z = z0 + i * g
            for a, b in self._runs(*(side(z + g / 2) if side else (0, L)), z + g / 2, 0, holes, g * 0.8):
                x = a
                while x < b - 0.02:
                    e = min(b, x + self.rnd.uniform(2.2, 4.4))
                    if b - e < 0.5:
                        e = b
                    o = -0.034 + self.rnd.normal(0, 0.002)
                    if gone and self.rnd.random() < gone:
                        self.quads([[(x, -0.004, z), (e, -0.004, z), (e, -0.004, z + g), (x, -0.004, z + g)]], "#4a433b", "wood")
                        x = e
                        continue
                    c = shade(color, self.rnd.uniform(0.88, 1.08)) if self.rnd.random() > bare else shade(worn, self.rnd.uniform(0.88, 1.08))
                    self.quads([[(x + 0.002, o, z), (e - 0.002, o, z), (e - 0.002, -0.008, z + g * 1.1), (x + 0.002, -0.008, z + g * 1.1)], [(x, 0, z), (e, 0, z), (e, o, z), (x, o, z)]], c, "wood")
                    x = e

    def dress(self, start: int, color, stone_=("stone",)) -> None:
        """The flat walls of `color` added since the part number `start` become blocks in courses (matter `ashlar`, its place in metres)."""
        from real_kit import MATTER
        want, kinds = srgb(color), [MATTER[q] for q in stone_]
        first = np.concatenate([[0], np.cumsum([len(v) for v in self.v])])
        shift = 0
        for i in range(len(self.v)):
            f = self.f[i] - first[i]
            if i < start or self.t[i] is not None or self.n[i] is not None or self.m[i][0] not in kinds or np.abs(self.c[i][0] - want).max() > 0.004:
                self.f[i] = f + first[i] + shift
                continue
            v = self.v[i][f]
            n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            h = np.hypot(n[:, 0], n[:, 1])
            t = np.where(h[:, None] > 0.2, np.column_stack([-n[:, 1], n[:, 0]]) / np.maximum(h, 1e-9)[:, None], [1.0, 0.0])
            u = np.einsum("ijk,ik->ij", v[..., :2], t)
            z = np.where(h[:, None] > 0.2, v[..., 2], v[..., 1])
            m = len(f) * 3
            self.v[i], self.f[i] = v.reshape(-1, 3), np.arange(m).reshape(-1, 3) + first[i] + shift
            self.c[i], self.m[i] = self.c[i][f].reshape(-1, 3), np.full(m, float(MATTER["ashlar"]))
            self.n[i], self.t[i] = np.repeat(n, 3, 0), np.column_stack([u.ravel(), z.ravel()])
            shift += m - (first[i + 1] - first[i])
        self.count += shift

    def drum(self, profile, centre, color, seg=48) -> None:
        """A turned wall ((height, radius) upward) of dressed stone whose blocks run round it."""
        p = np.asarray(profile, float)
        a = np.linspace(0, TAU, seg + 1)
        around = max(2, round(TAU * p[:, 1].max() / 0.90 / 2) * 2) * 0.90  # a whole, even number of blocks
        d = np.gradient(p, axis=0) if len(p) > 1 else p
        A, I = np.meshgrid(a, np.arange(len(p)))
        r, z = p[I, 1], p[I, 0]
        n = np.stack([np.cos(A) * d[I, 0], np.sin(A) * d[I, 0], -d[I, 1]], -1)
        n /= np.maximum(np.linalg.norm(n, axis=-1), 1e-9)[..., None]
        v = np.stack([r * np.cos(A), r * np.sin(A), z], -1) + np.asarray(centre, float)
        q = np.arange(A.size).reshape(A.shape)
        f = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4)
        self.add(v.reshape(-1, 3), f, color, "ashlar", n.reshape(-1, 3), room=np.column_stack([(A / TAU * around).ravel(), z.ravel()]))

    # -- towers --------------------------------------------------------------------------------------------------------
    def facing(self, cx, cy, r, deg, build) -> None:
        """`build` drawn on a wall that is `r` from an axis and looks along `deg` (degrees, -90 = the front)."""
        a = math.radians(deg)
        self.on(cx + r * math.cos(a), cy + r * math.sin(a), deg + 90, build)

    def round_tower(self, cx, cy, r, z0, z1, roof, wall="#cfc6b2", trim="#ddd5c2", pal=SLATE, gallery=0.55, batter=0.35, windows=(), courses=(), flag=None, matter="stone", gauge=0.62, w=0.60, slit=None, merlons=True, gold="#b8923c", corbel=None) -> None:
        """A tower from `z0` to `z1` and its cone `roof` metres high; `gallery`: how far its head stands out on corbels (0: none);
        `corbel`: (height) of the drop under a turret that hangs on a wall."""
        seg = 48 if r > 2 else 32
        g = gallery
        H = z1 - (1.9 if g else 0)
        foot = [(z0, r + batter), (z0 + min(3.0, (z1 - z0) * 0.25), r)] if corbel is None else [(z0 - corbel, 0.05), (z0 - corbel * 0.8, r * 0.35), (z0 - corbel * 0.45, r * 0.55), (z0 - corbel * 0.43, r * 0.72), (z0 - corbel * 0.1, r * 0.92), (z0, r + 0.10), (z0 + 0.25, r + 0.10), (z0 + 0.27, r)]
        if corbel is None:
            self.drum([*foot, (H, r)], (cx, cy, 0), wall, seg)
        else:
            self.lathe(foot, (cx, cy, 0), wall, matter, "Z", seg)
            self.drum([foot[-1], (H, r)], (cx, cy, 0), wall, seg)
        for z in courses:
            self.lathe([(z, r), (z + 0.03, r + 0.12), (z + 0.20, r + 0.14), (z + 0.28, r)], (cx, cy, 0), trim, "stone", "Z", seg)
        top = r
        if g:
            top = r + g
            n = max(10, round(TAU * r / 0.86))
            for i in range(n):
                a = TAU * i / n
                for e, (dz, out) in enumerate(((0, 0.36), (0.26, 0.70), (0.52, 1.0))):
                    q = Matrix.Rotation(a, 3, "Z")
                    self.box((cx + (r + g * out / 2) * math.cos(a), cy + (r + g * out / 2) * math.sin(a), H - 0.66 + dz), (g * out, 0.30, 0.27), trim, "stone", 0.05 if e == 2 else 0.0, q)
            self.lathe([(H - 0.02, r), (H, top), (H + 0.95, top), (H + 1.0, top + 0.06), (H + 1.12, top + 0.06), (H + 1.12, top - 0.35)], (cx, cy, 0), wall, matter, "Z", seg)
            self.lathe([(H + 0.12, top + 0.02), (H + 0.15, top + 0.07), (H + 0.27, top + 0.07), (H + 0.30, top + 0.02)], (cx, cy, 0), trim, "stone", "Z", seg)
            if merlons:
                m = max(8, round(TAU * top / 1.25))
                for i in range(m):
                    a = TAU * (i + 0.5) / m
                    q = Matrix.Rotation(a, 3, "Z")
                    self.box((cx + (top - 0.17) * math.cos(a), cy + (top - 0.17) * math.sin(a), H + 1.50), (0.34, TAU * top / m * 0.56, 0.80), wall, matter, 0.03, q)
                    self.box((cx + (top - 0.17) * math.cos(a), cy + (top - 0.17) * math.sin(a), H + 1.93), (0.46, TAU * top / m * 0.62, 0.12), trim, "stone", 0.03, q)
        if roof:
            rr = (r - 0.12 if g and merlons else top) + 0.0
            z = z1 - (0.55 if g and merlons else 0)
            if g and merlons:  # a drum behind the walk carries the roof
                self.drum([(H + 1.0, rr - 0.15), (z + 0.9, rr - 0.15)], (cx, cy, 0), wall, seg)
                self.lathe([(H + 1.10, 0), (H + 1.10, top - 0.3)][::-1], (cx, cy, 0), "#8b8577", "stone", "Z", seg)
                z += 0.9
            e = 0.55 if r > 2 else 0.30
            self.lathe([(z - 0.02, rr - 0.2), (z - 0.05, rr + e), (z + 0.05, rr + e)], (cx, cy, 0), "#5a4a3a", "wood", "Z", seg)
            c = roof * 0.10
            self.spun_tiles([(rr + e + 0.05, z), (rr + e - (rr + e) * 0.20, z + c * 1.2), (0.12, z + roof)], (cx, cy, 0), pal, gauge, w, 0.028, seg=seg)
            self.lathe([(z + roof - 1.0, 0.30 + 0.02 * r), (z + roof + 0.05, 0.13)], (cx, cy, 0), "#5a5e63", "steel", "Z", 16)
            self.finial(cx, cy, z + roof, 1.0 if r > 2 else 0.6, gold, flag)
        for deg, zc, ww, hh in windows:
            self.facing(cx, cy, r, deg, lambda: self.light(0, zc, ww, hh, trim))
        for deg, zc in slit or ():
            self.facing(cx, cy, r, deg, lambda: (self.block(-0.28, 0.28, -0.05, 0.4, zc - 0.85, zc + 0.85, trim, "stone"), self.block(-0.07, 0.07, -0.06, 0.1, zc - 0.65, zc + 0.65, "#15171a", "plain"), self.block(-0.20, 0.20, -0.06, 0.1, zc - 0.07, zc + 0.07, "#15171a", "plain")))

    def light(self, x, z, w, h, trim="#ddd5c2", frame="#4a3b2e", lit=True, y=-0.02) -> None:
        """A round-headed window set on a wall that stays whole: a stone surround standing out, a room behind its panes."""
        r, s = w / 2, z + h - w / 2
        t = np.linspace(0, math.pi, 13)

        def loop(e):
            return np.vstack([[(x - r - e, z - e * 0.4), (x + r + e, z - e * 0.4)], np.column_stack([x + (r + e) * np.cos(t), s + (r + e) * np.sin(t)])])
        from build_street import upright
        o, i = loop(0.20), loop(0.0)
        self.plate(o, 0.24, trim, "stone", upright((0, y - 0.06, 0)), (i[::-1],))
        self.block(x - r - 0.30, x + r + 0.30, y - 0.28, y, z - 0.24, z - 0.08, trim, "stone")
        self.pane_flat([(x - r, y - 0.07, z), (x + r, y - 0.07, z), (x + r, y - 0.07, z + h), (x - r, y - 0.07, z + h)], "#15181a", 1, 0.35, 0.8, 0.2)
        # the corners of the pane above the arch are hidden by the surround
        for sx in (-1, 1):
            c = [(x + sx * r * math.cos(q), s + r * math.sin(q)) for q in np.linspace(0, math.pi / 2, 7)]
            self.quads([[(a[0], y - 0.075, a[1]), (x + sx * r, y - 0.075, a[1]), (x + sx * r, y - 0.075, b[1]), (b[0], y - 0.075, b[1])][:: sx] for a, b in zip(c[:-1], c[1:])], trim, "stone")
        self.block(x - 0.035, x + 0.035, y - 0.11, y - 0.07, z, z + h - 0.02, frame, "wood")
        for q in np.arange(z + 0.42, s + 0.05, 0.42):
            self.block(x - r, x + r, y - 0.10, y - 0.07, q - 0.02, q + 0.02, frame, "wood")

    def battlement(self, L, z, wall="#cfc6b2", trim="#ddd5c2", deep=0.45, corbels=True, matter="stone", step=1.5) -> None:
        """The head of a curtain wall drawn on y = 0: corbels, a parapet standing out, merlons with their copes and slits."""
        if corbels:
            n = max(2, round(L / 0.95))
            for i in range(n):
                self.box((L * (i + 0.5) / n, -0.14, z - 0.22), (0.26, 0.30, 0.44), trim, "stone", 0.05)
        self.block(0, L, -0.30, deep - 0.30, z, z + 0.95, wall, matter, "")
        self.block(0, L, -0.36, -0.28, z + 0.10, z + 0.24, trim, "stone")
        n = max(2, round(L / step))
        for i in range(n):
            x = L * (i + 0.5) / n
            self.box((x, deep / 2 - 0.30, z + 1.37), (L / n * 0.58, deep, 0.84), wall, matter, 0.03)
            self.box((x, deep / 2 - 0.30, z + 1.83), (L / n * 0.64, deep + 0.12, 0.13), trim, "stone", 0.03)

    # -- ground --------------------------------------------------------------------------------------------------------
    def mound(self, r, high, flat, seed=1.0, rough=1.0, grass="#6b7a3f", rock="#8a8478", na=200, nr=56, shape=None) -> None:
        """A hill `r` wide at its foot, level inside `flat` (metres, or a function of the angle) at `high`: grass where it is gentle, rock where it is steep."""
        a = np.linspace(0, TAU, na, endpoint=False)
        f = np.array([flat(q) for q in a]) if callable(flat) else np.full(na, float(flat))
        edge = r + 1.4 * rough * noise(a * 3 / 1.7, seed) * (0.5 + 0.5 * np.cos(a * 2 + seed) ** 2)
        t = np.concatenate([np.linspace(0, 1, 10)[:-1], np.linspace(1, 2, nr)])
        A, T = np.meshgrid(a, t)
        F, E = np.broadcast_to(f, A.shape), np.broadcast_to(edge, A.shape)
        R = np.where(T <= 1, T * F, F + (E - F) * (T - 1))
        s = np.clip(T - 1, 0, 1)
        z = high * (1 - (0.35 * s + 0.65 * (s * s * (3 - 2 * s))))
        k = np.sin(math.pi * np.clip(s, 0, 1))
        x, y = R * np.cos(A), R * np.sin(A)
        crag = np.abs(noise(x * 0.33 + y * 0.21, seed) + noise(y * 0.39 - x * 0.17, seed * 2.1)) + 0.45 * np.abs(noise(x * 0.9 - y * 0.7, seed * 3)) + 0.2 * np.abs(noise(x * 2.3 + y * 1.9, seed))
        z = z + (crag - 0.75) * high * 0.26 * rough * k
        push = (noise(A * 11, seed) + noise(z * 2.6 + A * 7, seed * 1.3)) * 0.35 * rough * k
        x, y = (R + push) * np.cos(A), (R + push) * np.sin(A)
        z = np.maximum(z, 0) * (T < 1.999) - 0.05 * (T >= 1.999)
        v = np.stack([x, y, z], -1)
        q = np.arange(v.shape[0] * na).reshape(-1, na)
        n = np.roll(q, -1, 1)
        face = np.stack([q[:-1], q[1:], n[1:], n[:-1]], -1).reshape(-1, 4)
        p = v.reshape(-1, 3)
        e = np.cross(p[face[:, 1]] - p[face[:, 0]], p[face[:, 3]] - p[face[:, 0]]) + np.cross(p[face[:, 3]] - p[face[:, 2]], p[face[:, 1]] - p[face[:, 2]])
        vn = np.zeros_like(p)
        for c in range(4):
            np.add.at(vn, face[:, c], e)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
        self.add(p, face, "#ffffff", "plain", vn, rank=0)
        steep = np.clip((0.86 - vn[:, 2]) / 0.16, 0, 1)[:, None]
        g = srgb(grass) * (1 + 0.16 * noise(p[:, 0] * 1.9 + p[:, 1], 2) + 0.12 * noise(p[:, 1] * 3.7, 5) + self.rnd.normal(0, 0.05, len(p)))[:, None]
        c = srgb(rock) * (0.92 + 0.20 * noise(p[:, 2] * 3.1 + p[:, 0] * 0.3, 1) + self.rnd.normal(0, 0.05, len(p)))[:, None] * (0.62 + 0.5 * np.clip(crag, 0, 1).reshape(-1))[:, None]
        self.c[-1] = np.clip(g * (1 - steep) + c * steep, 0, 1)

    def tufts(self, n, spot, h=0.5) -> None:
        """Grass where `spot()` says (x, y, z)."""
        for _ in range(n):
            x, y, z = spot()
            self.grass(x, y, z, h, ("#6f8a3e", "#7f9446", "#8d8f4c"), 3)

    # -- crooked -------------------------------------------------------------------------------------------------------
    def bend(self, start: int, move) -> None:
        """Moves everything added since the part number `start`: `move(v) -> v`. (Normals given by hand are kept.)"""
        for i in range(start, len(self.v)):
            self.v[i] = move(self.v[i])

    def star(self, at, r, color="#d9b84e", thick=0.02, points=5, turn=0.0, matter="steel") -> None:
        t = np.arange(points * 2) * math.pi / points + math.pi / 2 + turn
        q = np.where(np.arange(points * 2) % 2 == 0, r, r * 0.42)
        self.plate(np.column_stack([q * np.cos(t), q * np.sin(t)]), thick, color, matter, at)


def off_plumb(k, a, b, w, t, up, color, matter="wood", amount=0.03) -> None:
    """A board nailed by someone in a hurry."""
    r = k.rnd
    slat(k, np.add(a, r.normal(0, amount, 3)), np.add(b, r.normal(0, amount, 3)), w, t, up, shade(color, r.uniform(0.75, 1.2)), matter)
