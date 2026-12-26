"""Old country building on top of `sculpt_kit.py`: roofs laid tile by tile, thatch, hand-hewn timber frames, leaded casements, plank
doors, dressed corner stones, climbing roses, cottage gardens. Metres, Z up, the front looks at -Y; walls are drawn flat with `on`.

What makes an old house look real, and where it is done: every tile lies a little differently and is of another firing (`tiles`), the
ridge sags (`sag`), a beam is never straight (`beam`), stones at the corners break joint (`quoin`), and green grows at the foot.
"""

from __future__ import annotations

import math

import numpy as np
from build_street import flower, shade, slat, stone, upright
from sculpt_kit import Sculpt, smax, smin

TAU = math.tau
OAK, PLASTER, IRON = "#3b2f26", "#e2d9c4", "#1f2123"
CLAY = ("#855040", "#74463a", "#946048", "#663f35", "#8a5a48", "#7a4c3f", "#5a4039", "#95694f")
SLATE = ("#4a5058", "#3f454d", "#565b62", "#454a50", "#5d5f62", "#3b4149", "#505a5e")
STONESLATE = ("#8d8267", "#7d7460", "#9a8f74", "#6f6a5a", "#a3977a", "#857a64", "#74705c")
SHAKE = ("#75685a", "#665a4d", "#83776a", "#5a5046", "#8d8172", "#6e6358")
MOSS = "#5d6a35"


def noise(x, seed=0.0):
    """Smooth, cheap, in -1..1 (one number a point)."""
    return (np.sin(x * 1.7 + seed) + np.sin(x * 3.1 + seed * 2.3) * 0.6 + np.sin(x * 7.3 + seed * 1.7) * 0.35) / 1.95


class Hamlet(Sculpt):
    # -- roofs ---------------------------------------------------------------------------------------------------------
    def tiles(self, eave, along, up, wide, high, pal=CLAY, gauge=0.115, w=0.17, thick=0.014, moss=0.06, sag=0.0, side=None, wobble=1.0) -> None:
        """Rows of tiles on a slope: `eave` its lower left corner, `along` and `up` unit vectors, `wide` x `high` metres. `side(v)`: the
        (left, right) ends of a row `v` metres up, for hips and valleys. `sag`: how deep the ridge has sunk in the middle."""
        o, a, u = (np.asarray(q, float) for q in (eave, along, up))
        n = np.cross(a, u)
        rows, cols = max(1, int(math.ceil(high / gauge - 1e-6))), int(math.ceil(wide / w)) + 2
        j, i = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
        j, i = j.ravel(), i.ravel()
        rnd = self.rnd
        x0 = (i - 1 + 0.5 * (j % 2)) * w + rnd.normal(0, 0.004 * wobble, len(i))
        x1 = x0 + w - 0.005 - rnd.random(len(i)) * 0.004
        s0 = j * gauge + rnd.normal(0, 0.005 * wobble, len(i))
        s1 = np.minimum(s0 + gauge * 1.9, high)
        lo, hi = (np.zeros(len(i)), np.full(len(i), wide)) if side is None else (np.array(q, float) for q in zip(*[side(min(high, (t + 0.5) * gauge)) for t in j]))
        x0, x1 = np.maximum(x0, lo), np.minimum(x1, hi)
        ok = (x1 - x0 > 0.02) & (s1 - s0 > 0.02)
        x0, x1, s0, s1 = x0[ok], x1[ok], s0[ok], s1[ok]
        m = len(x0)
        lift = thick * 1.9 + np.abs(rnd.normal(0, 0.003 * wobble, m))
        tilt = rnd.normal(0, 0.0035 * wobble, m)

        def at(x, s, h):
            drop = sag * 4 * (x / wide) * (1 - x / wide) * np.clip(s / high, 0, 1) ** 1.5
            return o + a * x[:, None] + u * s[:, None] + n * h[:, None] - np.array([0, 0, 1.0]) * drop[:, None]

        low = np.zeros(m)
        v = np.stack([at(x0, s0, lift - tilt), at(x1, s0, lift + tilt), at(x1, s1, low + thick * 0.6), at(x0, s1, low + thick * 0.6), at(x0, s0, lift - tilt - thick), at(x1, s0, lift + tilt - thick)], 1)
        k = np.arange(m)[:, None] * 6
        f = np.vstack([k + (0, 1, 2, 3), k + (4, 5, 1, 0), k + (4, 0, 3, 3), k + (1, 5, 2, 2)])
        self.add(v.reshape(-1, 3), f, "#ffffff", "stone", rank=2)
        from real_kit import srgb
        p = np.array([srgb(c) for c in pal])
        c = p[rnd.integers(0, len(p), m)] * rnd.uniform(0.80, 1.16, m)[:, None]
        damp = 0.5 + 0.5 * noise((x0 + s0 * 0.7) * 0.9, float(o[0]) + 1.3)
        green = (rnd.random(m) < moss * 2.2 * damp + moss * 0.6 * (1 - s0 / high))[:, None]
        c = np.where(green, c * 0.35 + srgb(MOSS) * 0.75, c * (0.88 + 0.16 * damp)[:, None])
        self.c[-1] = np.repeat(c, 6, 0)

    def deck(self, q, pal=CLAY, thick=0.05) -> None:
        """The boards under a slope `q` (four corners, counter-clockwise from above); from afar they stand for its tiles."""
        self.quads([q], pal[0], "tile")
        self.quads([[(a, b, c - thick) for a, b, c in q[::-1]]], "#4a3a2c", "wood")

    def ridge(self, a, b, r=0.11, color="#7d4430", step=0.42, sag=0.0) -> None:
        """Half-round tiles astride a ridge or a hip, each lapping the next, bedded in mortar."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        n = max(1, round(L / step))
        d = (b - a) / L
        s = np.cross(d, (0, 0, 1))
        s /= np.linalg.norm(s)
        w = np.cross(s, d)
        t = np.linspace(-0.25, math.pi + 0.25, 11)
        at = lambda q: a + (b - a) * q - np.array([0, 0, sag * 4 * q * (1 - q)])
        for i in range(n):
            p, q = at(i / n - 0.01), at((i + 1) / n + 0.02)
            k0, k1 = r * self.rnd.uniform(0.98, 1.05), r * 0.93
            rings = [p + (np.cos(t)[:, None] * s + np.sin(t)[:, None] * w) * k for k in (k0 - 0.016, k0)] + [q + (np.cos(t)[:, None] * s + np.sin(t)[:, None] * w) * k1]
            m = len(t)
            self.add(np.vstack(rings), [(g * m + j, g * m + j + 1, (g + 1) * m + j + 1, (g + 1) * m + j) for g in range(2) for j in range(m - 1)][:: 1], shade(color, self.rnd.uniform(0.82, 1.14)), "stone")

    def gable_roof(self, x0, x1, y0, y1, eave, ridge, over=0.42, verge=0.30, pal=CLAY, cap="#7d4430", sag=0.05, moss=0.06, board="#4a3a2c", gutter=True, barge=True, **kw) -> None:
        """Two slopes over the plan (ridge along X): laid tiles, boarded underside, rafter feet, barge boards, ridge tiles, gutters."""
        ym = (y0 + y1) / 2
        half = (y1 - y0) / 2
        k = (ridge - eave) / half
        ze = eave - over * k
        L, W = math.hypot(half + over, ridge - ze), x1 - x0 + 2 * verge
        for s, x in ((1, x0 - verge), (-1, x1 + verge)):
            y = ym - s * (half + over)
            up = np.array([0, s * (half + over), ridge - ze]) / L
            self.tiles((x, y, ze + 0.05), (s, 0, 0), up, W, L, pal, sag=sag, moss=moss, **kw)
            t = np.linspace(0, W, 12)
            top = lambda q: ridge + 0.02 - sag * 4 * (q / W) * (1 - q / W)
            self.quads([[(x + s * p, y, ze + 0.045), (x + s * q, y, ze + 0.045), (x + s * q, ym, top(q)), (x + s * p, ym, top(p))] for p, q in zip(t, t[1:])], pal[0], "tile")
            self.quads([[(x + s * q, y, ze - 0.01), (x + s * p, y, ze - 0.01), (x + s * p, ym, top(p) - 0.06), (x + s * q, ym, top(q) - 0.06)] for p, q in zip(t, t[1:])], board, "board")
            self.quads([[(x, y, ze - 0.03), (x + s * W, y, ze - 0.03), (x + s * W, y, ze + 0.06), (x, y, ze + 0.06)]], board, "wood")
            for q in np.arange(0.25, W, 0.55):  # rafter feet
                e = 0.045
                X = x + s * q
                yy = y + s * 0.03
                p = [(yy, ze - 0.02), (yy, ze - 0.13), (yy + s * over * 1.15, ze - 0.13 + over * 1.15 * k), (yy + s * over * 1.15, ze - 0.02 + over * 1.15 * k)]
                for g in (-e, e):
                    self.quads([[(X + g, *c) for c in (p if g * s > 0 else p[::-1])]], board, "wood")
                self.quads([[(X - s * e, *p[1]), (X - s * e, *p[2]), (X + s * e, *p[2]), (X + s * e, *p[1])], [(X - s * e, *p[1]), (X + s * e, *p[1]), (X + s * e, *p[0]), (X - s * e, *p[0])]], board, "wood")
            if gutter:
                a = np.linspace(math.pi, TAU, 8)
                c = np.column_stack([np.zeros(8), y - s * 0.06 + 0.06 * np.cos(a), ze + 0.045 + 0.06 * np.sin(a)])
                pts = np.vstack([c + (x, 0, 0), c + (x + s * W, 0, 0)])
                f = [(i, i + 1, 9 + i, 8 + i) for i in range(7)]
                self.add(pts, f + [q[::-1] for q in f], "#4d5052", "steel")
        if barge:
            for x, s in ((x0 - verge, -1), (x1 + verge, 1)):
                for e in (-1, 1):
                    a, b = np.array([x, ym + e * (half + over), ze - 0.06]), np.array([x, ym, ridge - 0.10])
                    slat(self, a, b, 0.20, 0.035, (s, 0, 0), "#4d3d2e", "wood")
        self.ridge((x0 - verge, ym, ridge + 0.035), (x1 + verge, ym, ridge + 0.035), 0.115, cap, sag=sag)

    def thatch(self, x0, x1, y0, y1, eave, ridge, over=0.55, hip=1.1, thick=0.34, color="#8b744a", brows=(), n=(260, 150)) -> None:
        """A combed thatch: one soft skin over the whole house, hipped at the ends, lifted over the windows (`brows`: x, side, half width,
        height), cut square at the eaves, a scalloped ridge held by hazel rods."""
        self.ranked(2, lambda: self._thatch(x0, x1, y0, y1, eave, ridge, over, hip, thick, color, brows, n))
        self.ranked(3, lambda: self._thatch(x0, x1, y0, y1, eave, ridge, over, hip, thick, color, brows, (44, 26), False))

    def _thatch(self, x0, x1, y0, y1, eave, ridge, over, hip, thick, color, brows, n, fine=True) -> None:
        a, b, c, d = x0 - over, x1 + over, y0 - over, y1 + over
        ym = (y0 + y1) / 2
        half = (d - c) / 2
        k = (ridge - eave) / (half - over)
        nx, ny = n
        # a plan with round corners: concentric so that the rim is one loop
        u, v = np.linspace(-1, 1, nx), np.linspace(-1, 1, ny)
        U, V = np.meshgrid(u, v, indexing="ij")
        hx, hy, r = (b - a) / 2, half, 0.9
        X, Y = U * hx, V * hy
        qx, qy = np.maximum(np.abs(X) - (hx - r), 0), np.maximum(np.abs(Y) - (hy - r), 0)
        far = np.maximum(np.hypot(qx, qy), 1e-9)
        big = np.maximum(qx, qy)
        g = np.where(big > 0, big / far, 1.0)  # square corner -> round corner
        X, Y = np.sign(X) * (np.minimum(np.abs(X), hx - r) + qx * g), np.sign(Y) * (np.minimum(np.abs(Y), hy - r) + qy * g)
        z = eave + (half - over) * k - np.abs(Y) * k
        ends = eave + (hx - np.abs(X)) * k * 1.12 + hip - over * k * 1.12
        z = smin(z, ends, 0.5)
        z = smin(z, np.full_like(z, ridge - 0.05), 0.35)
        for bx, side, bw, bh in brows:
            bump = eave + bh - 0.55 * np.maximum(np.abs(X + (a + b) / 2 - bx) - bw * 0.35, 0) ** 1.4 / max(bw, 0.1) - 0.10 * np.maximum(side * Y, 0) * -1 * 0
            bump = np.where(side * Y > 0, bump + (half - np.abs(Y)) * 0.42 - over * 0.42, -9)
            z = np.maximum(z, smax(z, bump, 0.45))
        gx, gy = np.gradient(z, axis=0), np.gradient(z, axis=1)
        steep = np.abs(gx) * nx / hx > np.abs(gy) * ny / hy  # the comb runs down the slope
        lane = np.where(steep, Y, X)
        if fine:
            z = z + 0.020 * noise(lane * 21, 2.0) + 0.012 * noise(lane * 57, 5.0) + 0.02 * noise(X * 1.3 + Y * 2.1, 1.0)
        z += thick * 0.75
        P = np.stack([X + (a + b) / 2, Y + ym, z], -1)
        idx = np.arange(nx * ny).reshape(nx, ny)
        f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        self.add(P.reshape(-1, 3), f, "#ffffff", "cloth")
        from real_kit import srgb
        s = srgb(color)
        t = 0.74 + 0.20 * noise(lane * 44, 3.0) + 0.16 * noise(lane * 113, 7.0) + 0.10 * noise(z * 3.1, 2.0) + self.rnd.normal(0, 0.05, z.shape)
        col = s * np.clip(t, 0.3, 1.3)[..., None]
        damp = np.clip((eave + 1.4 - z) / 2.2, 0, 1)[..., None] * 0.35
        col = col * (1 - damp) + srgb("#4c4a30") * damp
        self.c[-1] = col.reshape(-1, 3)
        rim = np.concatenate([idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]])
        top = P.reshape(-1, 3)[rim]
        inn = top - [(a + b) / 2, ym, 0]
        low = np.column_stack([inn[:, 0] * (1 - 0.12 / hx) + (a + b) / 2, inn[:, 1] * (1 - 0.12 / hy) + ym, top[:, 2] - thick])
        m = len(rim)
        bands = 6 if fine else 1
        for e in range(bands):  # the cut ends of the reeds, in bands
            p, q = top + (low - top) * e / bands, top + (low - top) * (e + 1) / bands
            self.add(np.vstack([p, q]), [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)], shade("#6f5c3a", 0.82 + 0.3 * self.rnd.random()), "cloth")
        # the underside, up to the walls
        wall = np.column_stack([np.clip(low[:, 0], x0 + 0.05, x1 - 0.05), np.clip(low[:, 1], y0 + 0.05, y1 - 0.05), low[:, 2] + 0.12])
        self.add(np.vstack([low, wall]), [(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)], "#54452c", "cloth")
        if not fine:
            return
        # the ridge: a second coat with a scalloped edge
        xa, xb = (a + b) / 2 - hx + (ridge - eave - hip) / (k * 1.12) + over + 0.25, (a + b) / 2 + hx - (ridge - eave - hip) / (k * 1.12) - over - 0.25
        q = np.linspace(xa, xb, 180)
        prof = np.linspace(-1, 1, 25)
        wave = 0.62 + 0.13 * np.abs(np.sin((q - xa) * math.pi / 0.62))
        yy = prof[None, :] * wave[:, None]
        zz = np.minimum(eave + (half - over) * k - np.abs(yy) * k, 1e9)
        zz = smin(zz, np.full_like(zz, ridge - 0.05), 0.35) + thick * 0.75 + 0.085 + 0.012 * noise(q * 57, 4.0)[:, None]
        R = np.stack([np.repeat(q[:, None], 25, 1), yy + ym, zz], -1)
        i2 = np.arange(180 * 25).reshape(180, 25)
        self.add(R.reshape(-1, 3), np.stack([i2[:-1, :-1], i2[1:, :-1], i2[1:, 1:], i2[:-1, 1:]], -1).reshape(-1, 4), "#ffffff", "cloth")
        self.c[-1] = (srgb(shade(color, 1.05)) * np.clip(0.78 + 0.22 * noise(q * 90, 1.0)[:, None] + self.rnd.normal(0, 0.06, zz.shape), 0.3, 1.3)[..., None]).reshape(-1, 3)
        for e in (0, -1):
            g = R[:, e]
            h = g - (0, 0, 0.09)
            fc = [(i, 180 + i, 181 + i, i + 1) for i in range(179)]
            self.add(np.vstack([g, h]), fc if e == 0 else [t[::-1] for t in fc], "#5e4d30", "cloth")
        for e in (6, 18):  # hazel rods and their crossed spars
            self.tube(R[::3, e] + (0, 0, 0.012), 0.010, "#5b4327", "wood", 5)
        for i in range(4, 176, 9):
            for s, (g, h) in ((1, (2, 6)), (-1, (22, 18))):
                self.bar(R[i, g] + (0, 0, 0.012), R[min(i + 6, 179), h] + (0, 0, 0.012), 0.008, "#6a4f30", "wood", 4)
                self.bar(R[min(i + 6, 179), g] + (0, 0, 0.012), R[i, h] + (0, 0, 0.012), 0.008, "#6a4f30", "wood", 4)

    # -- walls ---------------------------------------------------------------------------------------------------------
    def beam(self, p, q, w=0.20, out=0.045, color=OAK, n=7, peg=True) -> None:
        """A hewn oak in the plane of the wall, from p to q (x, z), standing `out` proud, never quite straight."""
        p, q = np.asarray(p, float), np.asarray(q, float)
        L = np.linalg.norm(q - p)
        n = max(2, min(n, int(L / 0.35) + 2))
        d = (q - p) / L
        s = np.array([-d[1], d[0]])
        t = np.linspace(0, 1, n)
        soft = np.sin(math.pi * t)
        mid = p + (q - p) * t[:, None] + s * (soft * self.rnd.normal(0, 0.010) + self.rnd.normal(0, 0.003, n) * soft)[:, None]
        h = w / 2 * (1 + self.rnd.normal(0, 0.035, (2, n)))
        e = 0.012
        o = out * self.rnd.uniform(0.85, 1.15)
        rows = [(-h[0], 0.0), (-h[0], -o + e), (-h[0] + e, -o), (h[1] - e, -o), (h[1], -o + e), (h[1], 0.0)]
        v = np.vstack([np.column_stack([mid[:, 0] + s[0] * k, np.full(n, y), mid[:, 1] + s[1] * k]) for k, y in rows])
        f = [(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i) for r in range(5) for i in range(n - 1)]
        f += [tuple(r * n for r in range(6)), tuple(r * n + n - 1 for r in range(5, -1, -1))]
        self.add(v, f, shade(color, self.rnd.uniform(0.80, 1.18)), "wood")
        if peg and L > 0.6:
            for z in (0.10, L - 0.10):
                c = p + d * z
                self.dome((c[0], -o, c[1]), (0.013, 0.013, 0.008), shade(color, 1.4), "wood", 6, 2, (0, -1, 0))

    def frame_wall(self, length, z0, z1, posts, rails=(), braces=(), holes=(), plaster=PLASTER, w=0.20, deep=0.16, oak=OAK) -> None:
        """Plaster between oaks. `posts`: x of the uprights, `rails`: heights, `braces`: ((x, z), (x, z)); nothing crosses a hole."""
        self.wall(length, z0, z1, list(holes), plaster, "stone", deep, (oak, "wood"))
        clear = lambda lo, hi, at, axis: self._runs(lo, hi, at, axis, holes, w)
        self.beam((0, z0 + w / 2), (length, z0 + w / 2), w * 1.15, 0.055, oak, 9)
        self.beam((0, z1 - w / 2), (length, z1 - w / 2), w * 1.15, 0.055, oak, 9)
        for z in rails:
            for a, b in clear(0, length, z, 0):
                self.beam((a, z), (b, z), w * 0.85, 0.040, oak)
        for x in posts:
            for a, b in clear(z0 + w, z1 - w, x, 1):
                self.beam((x, a), (x, b), w, 0.048, oak)
        for p, q in braces:
            self.beam(p, q, w * 0.80, 0.036, oak)
        for a, b, c, d in holes:
            self.beam((a - 0.05, c - 0.05), (b + 0.05, c - 0.05), 0.12, 0.085, oak, peg=False)
            self.beam((a - 0.05, d + 0.05), (b + 0.05, d + 0.05), 0.12, 0.060, oak, peg=False)

    @staticmethod
    def _runs(lo, hi, at, axis, holes, w):
        """The pieces of a beam at `at` left between the openings it meets."""
        cut = sorted((h[0], h[1]) if axis == 0 else (h[2], h[3]) for h in holes if (h[2] - 0.08 < at < h[3] + 0.08 if axis == 0 else h[0] - w * 0.4 < at < h[1] + w * 0.4))
        out, a = [], lo
        for c, d in cut:
            if c - a > 0.15:
                out.append((a, c))
            a = max(a, d)
        if hi - a > 0.15:
            out.append((a, hi))
        return out

    def gable(self, width, z0, z1, holes=(), color=PLASTER, matter="stone", oak=None, deep=0.16, struts=4) -> None:
        """The triangle of wall under a roof, `width` at `z0` and its peak at `z1`, with its frame when `oak` is a colour."""
        self.plate([(0, z0), (width, z0), (width / 2, z1)], 0.12, color, matter, upright((0, 0.06, 0)), [[(a, c), (b, c), (b, d), (a, d)][::-1] for a, b, c, d in holes])
        if oak:
            k = (z1 - z0) / (width / 2)
            for s in (0, 1):
                a, b = (0.18 if s == 0 else width - 0.18, z0 + 0.10), (width / 2, z1 - 0.18)
                self.beam(a, b, 0.20, 0.05, oak, 8)
            zc = z0 + (z1 - z0) * 0.46
            hw = (z1 - zc) / k
            for a, b in self._runs(width / 2 - hw, width / 2 + hw, zc, 0, holes, 0.2):
                self.beam((a, zc), (b, zc), 0.17, 0.042, oak)
            for i in range(1, struts + 1):
                x = width * i / (struts + 1)
                top = z0 + min(x, width - x) * k - 0.12
                for a, b in self._runs(z0 + 0.1, top, x, 1, holes, 0.18):
                    self.beam((x, a), (x, b), 0.15, 0.040, oak)

    def quoin(self, length, z0, z1, color="#b3a888", big=0.52, small=0.30, high=0.28, out=0.03) -> None:
        """Dressed stones at both ends of a wall, long and short in turn."""
        n = max(1, round((z1 - z0) / high))
        h = (z1 - z0) / n
        for i in range(n):
            w = big if i % 2 else small
            for a, b in ((-out, w), (length - w, length + out)):
                self.box(((a + b) / 2, -out / 2 + 0.03, z0 + h * (i + 0.5)), (b - a, out + 0.06, h - 0.012), shade(color, self.rnd.uniform(0.86, 1.10)), "stone", 0.018)

    # -- windows and doors ---------------------------------------------------------------------------------------------
    def casement(self, h, y=0.10, frame="#e6e0d0", lead=(2, 3), leaves=2, glass="#15181a", floor=None, high=2.6, sill=None, shutters=None, flowers=False) -> None:
        """A small-paned window of `leaves` casements, `lead` panes across and up in each; shutters and a box of flowers if wanted."""
        a, b, c, d = h
        self.window(a, b, c, d, y=y, cols=leaves, frame=frame, glass=glass, floor=c - 0.8 if floor is None else floor, high=high, wide=0.060)
        lw = (b - a) / leaves
        for i in range(leaves):
            p, q = a + lw * i + 0.055, a + lw * (i + 1) - 0.055
            for j in range(1, lead[0]):
                x = p + (q - p) * j / lead[0]
                self.block(x - 0.011, x + 0.011, y + 0.018, y + 0.05, c + 0.06, d - 0.06, frame, "paint", "YzZ")
            for j in range(1, lead[1]):
                z = c + 0.06 + (d - c - 0.12) * j / lead[1]
                self.block(p, q, y + 0.018, y + 0.05, z - 0.011, z + 0.011, frame, "paint", "YxX")
        if sill:
            self.box(((a + b) / 2, y / 2 - 0.05, c - 0.045), (b - a + 0.24, y + 0.16, 0.09), sill, "stone", 0.015)
        if shutters:
            w = (b - a) / 2
            for x0, s in ((a - w - 0.04, 1), (b + 0.04, -1)):
                for j in range(4):
                    slat(self, (x0 + w * (j + 0.5) / 4, -0.060, c - 0.02), (x0 + w * (j + 0.5) / 4, -0.060, d + 0.02), w / 4 - 0.004, 0.026, (0, -1, 0), shutters, "paint")
                for z in (c + 0.16, d - 0.16):
                    self.box((x0 + w / 2, -0.080, z), (w - 0.04, 0.022, 0.09), shade(shutters, 0.92), "paint", 0.005)
                    self.box((x0 + (0.10 if s < 0 else w - 0.10), -0.095, z), (0.20, 0.008, 0.026), IRON, "cast", 0.002)
                m = np.array([x0 + w / 2, c + 0.16]), np.array([x0 + w / 2, d - 0.16])
                self.beam((x0 + 0.05, c + 0.22), (x0 + w - 0.05, d - 0.22), 0.08, 0.090, shutters, 2, False)
        if flowers:
            self.window_box(a, b, c - 0.10, y)

    def window_box(self, a, b, z, y=0.0, colors=("#c9283a", "#e0566a", "#f3ece4", "#d98fb4", "#8d5bb5")) -> None:
        o = -0.24
        for j in range(2):
            slat(self, (a, o - 0.10, z - 0.05 - j * 0.105), (b, o - 0.10, z - 0.05 - j * 0.105), 0.10, 0.022, (0, -1, 0), "#6b4f38", "wood")
        self.block(a, b, o - 0.09, o + 0.14, z - 0.20, z - 0.05, "#5a432f", "wood")
        for x in (a + 0.15, b - 0.15):
            self.bar((x, -0.02, z - 0.42), (x, o - 0.06, z - 0.22), 0.012, IRON, "cast", 5)
        m = b - a
        self.clump(((a + b) / 2, o, z + 0.04), (m / 2, 0.15, 0.14), int(70 * m), 0.14, ("#4a6a30", "#5b7e3a", "#3f5c2b"), "broad", -0.2)
        self.clump(((a + b) / 2, o - 0.12, z - 0.10), (m / 2, 0.05, 0.16), int(34 * m), 0.12, ("#44642e", "#557638"), "small", -0.9)
        for i in range(int(46 * m)):
            x = a + m * self.rnd.random()
            q = np.array([x, o - 0.02 + self.rnd.normal(0, 0.075), z + 0.13 + self.rnd.normal(0, 0.05)])
            c = colors[int((x - a) / m * 7 + self.rnd.random() * 1.5) % len(colors)]
            for _ in range(2):
                flower(self, q + self.rnd.normal(0, 0.016, 3), 0.026, c, "#e8c24a", 5, (self.rnd.normal(0, 0.4), -0.7, 0.8))

    def planks(self, a, b, c, d, color="#5d4632", y=0.12, arch=0.0, frame=OAK, light=True) -> None:
        """A plank door with long iron hinges, studs, a ring and a small leaded light."""
        n = max(4, round((b - a) / 0.16))
        w = (b - a) / n
        for i in range(n):
            m = a + w * (i + 0.5)
            t = d - (arch * (abs(m - (a + b) / 2) / ((b - a) / 2)) ** 2 if arch else 0)
            slat(self, (m, y, c), (m, y, t), w - 0.005, 0.045, (0, -1, 0), color, "wood")
        self.block(a, b, y + 0.02, y + 0.05, c, d, shade(color, 0.4), "wood")
        for z in (c + 0.32, d - 0.38 - arch):
            self.box((a + (b - a) * 0.40, y - 0.030, z), ((b - a) * 0.80, 0.010, 0.050), IRON, "cast", 0.003)
            for i in range(5):
                self.dome((a + 0.10 + i * (b - a) * 0.17, y - 0.035, z), (0.014, 0.014, 0.010), IRON, "cast", 7, 2, (0, -1, 0))
        t = np.linspace(0, TAU, 17)
        g = (b - 0.16, y - 0.040, c + 1.02)
        self.tube([(g[0] + 0.050 * math.sin(q), g[1], g[2] - 0.05 - 0.050 * math.cos(q)) for q in t], 0.008, IRON, "cast", 6, False)
        self.dome(g, (0.026, 0.026, 0.016), IRON, "cast", 10, 3, (0, -1, 0))
        if light:
            q = ((a + b) / 2 - 0.13, (a + b) / 2 + 0.13, c + 1.42, c + 1.74)
            self.block(q[0] - 0.03, q[1] + 0.03, y - 0.032, y, q[2] - 0.03, q[3] + 0.03, shade(color, 0.8), "wood")
            self.pane_flat([(q[0], y - 0.034, q[2]), (q[1], y - 0.034, q[2]), (q[1], y - 0.034, q[3]), (q[0], y - 0.034, q[3])], "#15181a", 1, 0.55, 0.70, 0.3)

    def lantern(self, x, y, z, s=1.0) -> None:
        """A wall lantern on its bracket, seen from -Y."""
        self.tube([(x, y, z), (x, y - 0.16 * s, z + 0.04 * s), (x, y - 0.22 * s, z - 0.02 * s)], 0.010 * s, IRON, "cast", 6)
        p = (x, y - 0.22 * s, z - 0.32 * s)
        self.lathe([(0, 0.045 * s), (0.015 * s, 0.06 * s), (0.02 * s, 0.05 * s)], p, IRON, "cast", "Z", 6)
        self.lathe([(0.02 * s, 0.045 * s), (0.18 * s, 0.065 * s)], p, "#ffd9a0", "lamp", "Z", 6)
        self.lathe([(0.18 * s, 0.085 * s), (0.25 * s, 0.03 * s), (0.29 * s, 0.0)], p, IRON, "cast", "Z", 6)

    # -- green ---------------------------------------------------------------------------------------------------------
    def climber(self, path, spread=0.45, greens=("#4c6c30", "#5d7f3b", "#3f5b2a"), blooms=None, n=130, y=-0.10) -> None:
        """A rose or ivy on a wall: a woody stem along `path` (x, z) and a coat of leaves, flowers if `blooms` names colours."""
        p = np.array([(x, y + 0.04, z) for x, z in path], float)
        self.tube(p, np.linspace(0.028, 0.010, len(p)), "#5a4836", "bark", 6)
        L = np.linalg.norm(np.diff(p, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(L)])
        for i in range(int(n * s[-1])):
            t = s[-1] * self.rnd.random() ** 0.8
            q = np.array([np.interp(t, s, p[:, j]) for j in range(3)])
            r = spread * (0.35 + 0.65 * math.sin(math.pi * min(1, 0.15 + t / s[-1])))
            q = q + (self.rnd.normal(0, r * 0.55), -abs(self.rnd.normal(0, 0.05)), self.rnd.normal(0, r * 0.55))
            up = (self.rnd.normal(0, 0.8), -0.35, self.rnd.normal(0.4, 0.7))
            self.twig(q, (self.rnd.normal(0, 0.35), -1, 0.35), up, 0.17 * self.rnd.uniform(0.7, 1.3), shade(greens[int(self.rnd.random() * 3)], self.rnd.uniform(0.75, 1.2)), "broad", (0, -1, 0.7))
            if blooms and self.rnd.random() < 0.22:
                flower(self, q + (0, -0.06, 0), 0.045, blooms[int(self.rnd.random() * len(blooms))], "#e6cf80", 7, (self.rnd.normal(0, 0.3), -1, 0.5))

    def border(self, x0, x1, y0, y1, n=None, colors=("#b9456b", "#e8d9ee", "#7b5bb0", "#f0c34a", "#d8434f", "#f4efe6")) -> None:
        """A cottage border: low leaves, grasses, tall spires of hollyhock and lupin at the back."""
        w = x1 - x0
        m = n or int(w * 5)
        self.quads([[(x0, y0, 0.03), (x1, y0, 0.03), (x1, y1, 0.03), (x0, y1, 0.03)]], "#3a2f25", "stone")
        for i in range(m):
            x, y = x0 + w * self.rnd.random(), y0 + (y1 - y0) * self.rnd.random()
            back = (y - y0) / max(y1 - y0, 1e-6)
            u = self.rnd.random()
            if u < 0.45 or back < 0.45:
                h = 0.22 + 0.22 * self.rnd.random()
                self.clump((x, y, h * 0.45), (0.20, 0.16, h * 0.5), 26, 0.17, ("#4d6b2f", "#5f7c38", "#6d8a48"), "broad", -0.4)
                c = colors[int(self.rnd.random() * len(colors))]
                for _ in range(9):
                    flower(self, np.array([x + self.rnd.normal(0, 0.11), y + self.rnd.normal(0, 0.09), h + 0.05 * self.rnd.random()]), 0.032, c, "#e8c24a", 6, (self.rnd.normal(0, 0.4), -0.3, 1))
            else:
                H = 0.8 + 0.9 * self.rnd.random()
                self.bar((x, y, 0), (x + self.rnd.normal(0, 0.04), y, H), 0.008, "#5d7a3a", "leaf", 5)
                self.clump((x, y, 0.18), (0.16, 0.14, 0.18), 16, 0.18, ("#4d6b2f", "#5f7c38"), "broad", -0.4)
                c = colors[int(self.rnd.random() * len(colors))]
                for j in range(16):
                    t = 0.45 + 0.55 * j / 15
                    a = j * 2.4
                    flower(self, np.array([x + 0.035 * math.cos(a), y + 0.035 * math.sin(a), H * t]), 0.042 * (1.3 - 0.8 * t), c, "#efe2a0", 5, (math.cos(a), math.sin(a), 0.3))

    def barrel(self, x, y, z=0.0, h=0.85, r=0.30, lying=None) -> None:
        """An oak cask with iron hoops, on end or lying along an angle."""
        at = self.at.copy()
        from mathutils import Matrix
        M = Matrix.Translation((x, y, z)) if lying is None else Matrix.Translation((x, y, z + r)) @ Matrix.Rotation(math.radians(lying), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation((0, 0, -h / 2))
        self.at = at @ M
        s = np.linspace(0, 1, 9)
        rr = r * (0.80 + 0.20 * np.sin(math.pi * (0.12 + 0.76 * s)) ** 0.8)
        n = 18
        for i in range(n):
            a0, a1 = TAU * i / n + 0.01, TAU * (i + 1) / n - 0.01
            v = np.vstack([[(q * math.cos(a), q * math.sin(a), h * t) for a in (a0, a1)] for q, t in zip(rr, s)])
            self.add(v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(8)], shade("#7a5a3a", self.rnd.uniform(0.78, 1.15)), "wood")
        for t in (0.06, 0.24, 0.76, 0.94):
            q = float(np.interp(t, s, rr))
            self.lathe([(h * t - 0.022, q + 0.006), (h * t + 0.022, q + 0.006)], (0, 0, 0), "#3a3d40", "cast", "Z", 24)
        for t, f in ((0.03, 1), (0.97, 0)):
            self.lathe([(h * t, 0.0), (h * t, r * 0.82)][:: 1 if f else -1], (0, 0, 0), "#6d5135", "wood", "Z", 18)
            self.lathe([(h * t, r * 0.82), (h * t, 0.0)][:: 1 if f else -1], (0, 0, 0), "#6d5135", "wood", "Z", 18)
        self.at = at

    def flags(self, path, w=1.1, seed=0) -> None:
        """Stepping stones along a path (x, y)."""
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            n = max(1, round(L / 0.62))
            for i in range(n):
                t = (i + 0.5) / n
                for s in (-0.27, 0.27):
                    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
                    stone(self, x0 + (x1 - x0) * t + nx * w * s + self.rnd.normal(0, 0.03), y0 + (y1 - y0) * t + ny * w * s + self.rnd.normal(0, 0.03), 0.015, 0.56 + self.rnd.normal(0, 0.05), 0.54, 0.07, shade("#9a9384", self.rnd.uniform(0.85, 1.1)), 0.10)

    def stack(self, x, y, z0, z1, w=0.95, d=0.62, color="#84472f", matter="brick", pots=2, foot=None, clay="#a65f42") -> None:
        """A chimney stack with a corbelled head and clay pots; `foot`: (width, top of the slopes) of a wider breast below."""
        if foot:
            fw, ft = foot
            self.block(x - fw / 2, x + fw / 2, y - d / 2, y + d / 2, z0, ft, color, matter, "zZ")
            u = ft + (fw - w) * 0.9
            for s in (-1, 1):
                self.quads([[(x + s * fw / 2, y - s * d / 2, ft), (x + s * fw / 2, y + s * d / 2, ft), (x + s * w / 2, y + s * d / 2, u), (x + s * w / 2, y - s * d / 2, u)]], shade(color, 0.92), "stone")
                q = [(x - fw / 2, y + s * d / 2, ft), (x + fw / 2, y + s * d / 2, ft), (x + w / 2, y + s * d / 2, u), (x - w / 2, y + s * d / 2, u)]
                self.quads([q if s < 0 else q[::-1]], color, matter)
            z0 = ft
        self.block(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1 - 0.30, color, matter, "z")
        for i, e in enumerate((0.03, 0.06, 0.09)):
            self.block(x - w / 2 - e, x + w / 2 + e, y - d / 2 - e, y + d / 2 + e, z1 - 0.30 + i * 0.075, z1 - 0.225 + i * 0.075, color, matter)
        self.box((x, y, z1 - 0.04), (w + 0.10, d + 0.10, 0.08), "#8f887a", "stone", 0.03)
        for i in range(pots):
            px = x + (i - (pots - 1) / 2) * w / pots
            self.lathe([(0, 0.13), (0.10, 0.12), (0.42, 0.095), (0.44, 0.125), (0.50, 0.125), (0.50, 0.085), (0.2, 0.08)], (px, y, z1), shade(clay, self.rnd.uniform(0.85, 1.1)), "stone", "Z", 16)

    def done(self, name, reach=1.3, hollow=0.66):
        return self.finish(name, hollow, reach, 24, ground=True)
