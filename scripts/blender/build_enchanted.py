"""The living things of the enchanted realm, at real size (bpy 5): drawn after real mushrooms, amethysts, foxgloves, old blossom trees and reptiles. Own designs.

    ~/.venvs/bpy/bin/python scripts/blender/build_enchanted.py --out <scratch> [--only dragon,magic_tree]

- `giant_mushroom`: plum-brown boletes 5 m high with golden flakes of veil, tubes in a glow under the cap, young ones round the foot, dead leaves
- `giant_mushroom_parasol`: cream parasols whose brown skin has burst into scales, ring on the stem, gills
- `crystal_cluster`: amethyst on its rock: six-sided points, milky at the foot, violet at the tip, a clear skin over a cloudy heart
- `magic_tree`: an old tree of five stems wound together, in lilac blossom, petals on the ground; `magic_tree_rose`: the same family in cherry blossom
- `glow_flower`: foxgloves taller than a man, spotted throats that glow, leaves with their veins, bluebells at the foot
- `dragon`: 14 m from nose to tail, in flight: laid scales, belly plates, horns, teeth, wings of skin on their fingers. Nose toward +X
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_trees import Tree, _ellipsoid, _thin  # noqa: E402
from hamlet_kit import noise  # noqa: E402
from legend_kit import Legend  # noqa: E402
from real_kit import srgb  # noqa: E402
from sculpt_kit import chain, cone, ease, ell, evaluate, gradient, smax, smin, smooth_path  # noqa: E402

TAU, UP = math.tau, np.array((0.0, 0.0, 1.0))


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def mixed(a, b, t):
    """Linear colours between two hex colours; `t` any shape."""
    t = np.clip(np.asarray(t, float), 0, 1)[..., None]
    return srgb(a) * (1 - t) + srgb(b) * t


def round_noise(A, k, seed=0.0, along=0.0):
    """Uneven round a circle, without a seam where the angle starts again."""
    return 0.7 * (noise(np.cos(A) * k * 0.6 + along, seed) + noise(np.sin(A) * k * 0.6 + along * 0.7, seed + 9))


class Fay(Tree, Legend):
    coarse = False  # while the light twin of a plant is drawn

    def add(self, v, faces, color, matter, normals=None, vary=0.0, room=None, rank=None) -> None:
        super().add(v, faces, color, matter, normals, vary, room, rank if self.force is None else self.force)

    def twins(self, build) -> None:
        """`build()` twice from the same dice: in full for the visitor beside it, plain (`self.coarse`) for the middle distance and beyond."""
        dice = self.rnd.bit_generator.state
        self.ranked(2, build)
        self.rnd.bit_generator.state, self.coarse = dice, True
        self.ranked(3, build)
        self.coarse = False

    def grid(self, V, color, matter="skin", closed=True, both=0.0, rank=None, crisp=False) -> None:
        """A skin through `V` (rows, points, 3); `color` a hex or (rows, points, 3) linear; `both`: a second skin that far behind. Faces look along rows x points."""
        V = np.asarray(V, float)
        nr, na, _ = V.shape
        q = np.arange(nr * na).reshape(nr, na)
        r = np.roll(q, -1, 1) if closed else q[:, 1:]
        p = q if closed else q[:, :-1]
        f = np.stack([p[:-1], p[1:], r[1:], r[:-1]], -1).reshape(-1, 4)
        c = None if isinstance(color, str) else np.clip(np.asarray(color).reshape(-1, 3), 0, 1)
        self.add(V.reshape(-1, 3), f, "#ffffff" if c is not None else color, matter, rank=rank)
        if c is not None:
            self.c[-1] = c
        if both:
            du = np.gradient(V, axis=0)
            dv = (np.roll(V, -1, 1) - np.roll(V, 1, 1)) if closed else np.gradient(V, axis=1)
            n = unit(np.cross(du, dv))
            self.add((V - n * both).reshape(-1, 3), f[:, ::-1], "#ffffff" if c is not None else color, matter, rank=rank)
            if c is not None:
                self.c[-1] = c

    def floor(self, r, high=0.16, green="#4f6a2c", soil="#4a3a28", blades=260, leaves=60, petals=(), seed=1.0) -> None:
        """Moss and earth that end under the ground, blades of grass, dead leaves, stones."""
        a, t = np.linspace(0, TAU, 72, endpoint=False), np.linspace(0.001, 1, 18)
        A, T = np.meshgrid(a, t)
        edge = r * (1 + 0.10 * np.sin(3 * A + seed) + 0.06 * np.sin(7 * A + 2 * seed))
        x, y = edge * T * np.cos(A), edge * T * np.sin(A)
        bump = noise(x * 1.7 + 3 * y, seed) * 0.05 + noise(x * 5 - 4 * y, seed + 2) * 0.02
        z = high * (1 - T**3) - 0.05 * T**6 + bump * (1 - T**4)
        self.ground = lambda px, py: float(np.interp(math.hypot(px, py) / r, t, (high * (1 - t**3) - 0.05 * t**6)))
        w = np.clip(0.5 + 0.6 * noise(x * 2.3 + 1.1 * y, seed + 5) + 0.35 * noise(x * 9 + y * 7, seed), 0, 1)
        self.grid(np.stack([x, y, z], -1), mixed(green, soil, w * 0.8) * (0.85 + 0.25 * noise(x * 11 + y * 13, 4))[..., None], "leaf")
        for i in range(blades):
            g, d = self.rnd.random() * TAU, r * math.sqrt(self.rnd.uniform(0.06, 0.95))
            p = np.array((math.cos(g) * d, math.sin(g) * d, self.ground(math.cos(g) * d, math.sin(g) * d) - 0.03))
            self.twig(p, self.rnd.normal(0, 1, 3) * (1, 1, 0.1), UP + self.rnd.normal(0, 0.16, 3), self.rnd.uniform(0.22, 0.46), ("#64803a", "#54702f", "#7a9146")[i % 3], "blade", UP, i % 3)
        browns = ("#7a4f2a", "#93622f", "#5f3f26", "#a5793e")
        for i in range(leaves + 40 * len(petals)):
            pet = i >= leaves
            g, d = self.rnd.random() * TAU, r * math.sqrt(self.rnd.random()) * 0.96
            s = self.rnd.uniform(0.05, 0.09) if pet else self.rnd.uniform(0.09, 0.19)
            u = np.linspace(-1, 1, 5)
            h, turn = self.rnd.uniform(0.1, 0.5), self.rnd.random() * TAU
            rows = np.array([[(s * p, s * 0.55 * e * math.sqrt(max(0, 1 - p * p)) + 0.0, s * (h * p * p + 0.35 * abs(e) * h)) for e in (-1, 0, 1)] for p in u])
            c, n = math.cos(turn), math.sin(turn)
            rows = np.stack([rows[..., 0] * c - rows[..., 1] * n, rows[..., 0] * n + rows[..., 1] * c, rows[..., 2]], -1)
            rows += (math.cos(g) * d, math.sin(g) * d, self.ground(math.cos(g) * d, math.sin(g) * d) + 0.03)
            self.grid(rows, petals[i % len(petals)] if pet else browns[i % 4], "leaf", False, 0.003)

    def pebble(self, p, r, color="#7d776c") -> None:
        n = self.rnd.random(3) * 6
        t, a = np.linspace(0.02, math.pi - 0.02, 9), np.linspace(0, TAU, 14, endpoint=False)
        T, A = np.meshgrid(t, a, indexing="ij")
        d = np.stack([np.sin(T) * np.cos(A), np.sin(T) * np.sin(A), np.cos(T)], -1)
        k = 1 + 0.13 * np.sin(d @ n * 1.3) + 0.09 * np.sin(d @ n[::-1] * 2.1)
        self.grid(np.asarray(p) + d * k[..., None] * np.asarray(r), color, "stone")

    # -- mushrooms -------------------------------------------------------------------------------------------------------
    def mushroom(self, at, high, wide, kind="bolete", lean=(0.0, 0.0), seed=1.0, fine=True) -> None:
        """One mushroom `high` metres to the top of a cap `wide` across. bolete: a cushion, sponge below; parasol: a flat shade, gills and a ring."""
        at, R = np.asarray(at, float), wide / 2
        par = kind == "parasol"
        plain, fine = self.coarse, fine and not self.coarse
        na, nr = (192, 40) if fine else (36, 9) if plain else (72, 16)
        thick = wide * (0.20 if par else 0.34)
        top = np.array((lean[0] * high, lean[1] * high, high - thick))
        tilt = np.array((lean[0], lean[1])) * 0.9
        # stem
        t = np.linspace(0, 1, 40 if fine else 7 if plain else 14)
        r = wide * ((0.052 + 0.045 * np.exp(-t * 7) - 0.010 * t + 0.02 * np.clip((t - 0.9) / 0.1, 0, 1) ** 2) if par else (0.115 + 0.075 * np.exp(-((t - 0.18) / 0.22) ** 2) - 0.015 * t))
        a = np.linspace(0, TAU, 60 if fine else 12 if plain else 24, endpoint=False)
        A, Tt = np.meshgrid(a, t)
        fibre = 1 + 0.035 * round_noise(A, 9, seed, 0.8 * Tt) + 0.018 * round_noise(A, 25, seed + 3, 2 * Tt)
        way = top[None] * t[:, None] + np.outer(np.sin(t * math.pi), (0.05 * high * math.sin(seed), 0.05 * high * math.cos(seed), 0))
        way[:, 2] = top[2] * 1.02 * t - 0.12
        rr = r[:, None] * fibre
        foot, head = ("#8a6f4d", "#efe6d2") if par else ("#5d2a2a", "#d9a35a")
        c = mixed(foot, head, ease(Tt * 1.15 - 0.02) + 0.14 * round_noise(A, 12, seed, Tt * 2.0)) * (0.95 + 0.10 * round_noise(A, 30, 2, Tt * 3))[..., None]
        self.grid(at + way[:, None] + np.stack([rr * np.cos(A), rr * np.sin(A), np.zeros_like(A)], -1), c[:], "skin", rank=0)
        # cap
        a = np.linspace(0, TAU, na, endpoint=False)
        A, S = np.meshgrid(a, np.linspace(0.001, 1, nr))
        wob = 1 + (0.05 * np.sin(2 * A + seed) + 0.03 * np.sin(5 * A + 2 * seed) + 0.012 * round_noise(A, 14, seed)) * S**2
        rad = R * np.sin(S * math.pi / 2) ** (0.95 if par else 0.86) * wob
        if par:
            dome = thick * (np.cos(S * math.pi / 2) ** 0.9 * 0.62 + 0.38 * np.exp(-((S / 0.16) ** 2)))
        else:
            dome = thick * np.cos(S * math.pi / 2) ** 0.72
        dome = dome + R * 0.05 * np.sin(2 * A + seed * 3) * S**2 + 0.006 * wide * noise(rad / R * 5 * np.cos(A) + 3, seed) * noise(rad / R * 5 * np.sin(A), seed + 1)
        lift = lambda x, y: tilt[0] * -x + tilt[1] * -y
        X, Y = rad * np.cos(A), rad * np.sin(A)
        C = at + top
        V = C + np.stack([X, Y, dome + lift(X, Y)], -1)
        mott = noise(X / R * 4 + Y / R * 3, seed) * 0.5 + noise(X / R * 13 - Y / R * 9, seed + 1) * 0.3
        if par:
            col = mixed("#f1e8d4", "#cbb48c", 0.25 + 0.6 * mott + 0.3 * (1 - S))
            col = np.where((S < 0.2)[..., None], mixed("#6d4a2e", "#a98458", S / 0.2), col)
        else:
            col = mixed("#6b2f4a", "#a85a3e", 0.30 + 0.45 * S + 0.8 * mott)
            col = col * (1 - S**14)[..., None] + mixed("#d79a5a", "#d79a5a", S) * (S**14)[..., None]
        self.grid(V, col, "skin", rank=0)
        # under it
        low = 0.05 * wide
        inner = float(r[-1]) * 0.9
        n2 = 14 if fine else 5
        B, U = np.meshgrid(a, np.linspace(0, 1, n2))
        edge = R * wob[-1][None] * np.ones_like(U)
        q = edge * (1 - U) + inner * U
        belly = -(0.10 if par else 0.17) * wide * np.sin(np.clip(U * 1.0, 0, 1) * math.pi) ** 0.6 * (0.45 if par else 0.6)
        base = (dome[-1])[None] * (1 - U)
        x, y = q * np.cos(B), q * np.sin(B)
        z = base + belly + lift(x, y)
        if par and fine:  # gills: the skin folded once for every fourth point round the rim
            z = z + 0.042 * wide * np.array((0, 1, 0, -1.0))[np.arange(na) % 4][None] * np.sin(np.clip(U * 1.1, 0, 1) * math.pi) ** 0.5
        tone = np.array((0.96, 0.78, 0.62, 0.78))[np.arange(na) % 4][None] if par else 0.80 + 0.35 * round_noise(B, 40, seed, U * 60)
        under = mixed("#f2dfb8", "#c79a63", U * 0.7) if par else mixed("#ffd98a", "#d98f3a", U * 0.8)
        self.grid((C + np.stack([x, y, z], -1))[::-1][:, ::-1], (under * np.broadcast_to(tone, z.shape)[..., None])[::-1][:, ::-1], "skin" if par else "glow", rank=0)
        self.grid(np.stack([V[-1], C + np.stack([x[0], y[0], z[0]], -1)]), "#d9b98a" if par else "#b06a3c", "skin", rank=0)
        # what is left of the veil on the cap
        n = (520 if par else 96) if fine else (0 if plain else 60 if par else 12)
        for i in range(n):
            s = math.sqrt((i + 0.7) / n) * 0.97
            g = i * 2.399963 + self.rnd.normal(0, 0.10)
            if par and s < 0.15:
                continue
            j, l = min(int(round(s * (nr - 1))), nr - 2), int(g / TAU * na) % na
            j = min(range(nr), key=lambda m: abs(math.hypot(X[m, l], Y[m, l]) - s * R)) if fine else j
            j = min(max(j, 1), nr - 2)
            e1, e2 = unit(V[j + 1, l] - V[j - 1, l]), unit(V[j, (l + 1) % na] - V[j, l - 1])
            nn = unit(np.cross(e1, e2))
            nn = nn if nn[2] > 0 else -nn
            size = wide * ((0.0135 - 0.004 * s) if par else 0.007 + 0.034 * self.rnd.random() ** 2) * self.rnd.uniform(0.7, 1.3)
            b = np.linspace(0, TAU, 12, endpoint=False)
            out = 1 + 0.22 * np.sin(b * 2 + i) + 0.14 * np.sin(b * 3 + 2.3 * i) + 0.07 * np.sin(b * 5 + i * 1.7)
            ring = lambda k, h, tail=0.0: V[j, l] + size * ((e1 * np.cos(b)[:, None] * (1.0 if par else 0.9) + e2 * np.sin(b)[:, None] * (1.3 if par else 1.0)) * (out * k)[:, None] + nn * (h + tail * np.maximum(np.cos(b), 0))[:, None])
            h = 0.10 if par else 0.20
            rows = np.stack([ring(0.02, h * 1.5), ring(0.45, h * 1.4), ring(0.78, h * 1.05, h * 0.3), ring(0.97, h * 0.35, h * 0.5), ring(1.03, -0.12)])
            pick = ("#8a6440", "#a27c52", "#74502f") if par else ("#e8cf62", "#efe0a0", "#d9b545")
            self.grid(rows if np.dot(np.cross(rows[1, 1] - rows[1, 0], rows[2, 0] - rows[1, 0]), nn) < 0 else rows[:, ::-1], pick[i % 3], "skin", rank=1 if par or i % 3 else 0)
        if par and fine:  # the ring on the stem
            w = np.linspace(0, TAU, 72, endpoint=False)
            k = int(0.72 * 39)
            rows = [way[k] + at + np.stack([(r[k] * e + 0.012 * wide * d * np.sin(w * 11 + seed)) * np.cos(w), (r[k] * e + 0.012 * wide * d * np.sin(w * 11 + seed)) * np.sin(w), np.full(72, h * wide) + 0.006 * wide * d * np.sin(w * 7)], -1)
                    for e, h, d in ((1.0, 0.02, 0), (1.6, 0.012, 0.6), (2.2, -0.018, 1.0), (2.35, -0.05, 1.2))]
            self.grid(np.stack(rows)[:, ::-1], "#e9dcc0", "skin", both=0.006 * wide, rank=1)


def giant_mushroom():
    k = Fay(31)
    k.floor(2.9, 0.20, "#4a662c", "#4d3826", 420, 120)

    def grow():
        k.mushroom((0, 0, 0.1), 5.0, 4.6, "bolete", (0.05, 0.02), 1.3)
        k.mushroom((1.75, -1.25, 0.05), 2.5, 2.3, "bolete", (0.10, -0.12), 2.9)
        k.mushroom((-1.7, 0.9, 0.05), 1.6, 1.25, "bolete", (-0.12, 0.10), 4.1)
        for x, y, h, w in ((1.2, 1.5, 0.85, 0.62), (1.55, 1.75, 0.5, 0.40), (-1.1, -1.6, 0.95, 0.70), (-1.45, -1.45, 0.5, 0.42), (-0.8, -2.0, 0.42, 0.34), (2.2, 0.3, 0.55, 0.42)):
            k.mushroom((x, y, 0.02), h, w, "bolete", tuple(k.rnd.normal(0, 0.08, 2)), x * 3 + y, False)
    k.twins(grow)
    for x, y, r in ((0.9, -2.2, 0.17), (-2.2, -0.4, 0.22), (2.3, 1.0, 0.13)):
        k.pebble((x, y, 0.06), (r, r * 0.8, r * 0.6))
    return k.finish("giant_mushroom", hollow=0.55, reach=0.9, rays=16, ground=True)


def giant_mushroom_parasol():
    k = Fay(37)
    k.floor(2.7, 0.18, "#526f30", "#503d2a", 420, 90)

    def grow():
        k.mushroom((-0.2, 0, 0.08), 5.3, 4.2, "parasol", (-0.04, 0.03), 2.2)
        k.mushroom((1.5, -1.0, 0.05), 3.5, 2.9, "parasol", (0.12, -0.06), 5.1)
        k.mushroom((0.9, 1.6, 0.04), 1.9, 0.8, "parasol", (0.05, 0.08), 3.3, False)
        for x, y, h, w in ((-1.6, -1.2, 1.1, 0.7), (-1.9, -0.9, 0.7, 0.42), (-1.2, 1.7, 0.6, 0.4)):
            k.mushroom((x, y, 0.02), h, w, "parasol", tuple(k.rnd.normal(0, 0.08, 2)), x * 3 + y, False)
    k.twins(grow)
    for x, y, r in ((0.4, -2.1, 0.19), (2.2, 0.7, 0.15)):
        k.pebble((x, y, 0.06), (r, r * 0.8, r * 0.6), "#86807a")
    return k.finish("giant_mushroom_parasol", hollow=0.55, reach=0.9, rays=16, ground=True)


# -- crystals ------------------------------------------------------------------------------------------------------------
def point(k: Fay, at, way, long, r, tone=0.0, rank=None) -> None:
    """A quartz point: a prism of six unequal sides, faintly stepped across its length, three large faces and three small ones at its tip."""
    z = unit(way)
    e1 = unit(np.cross(z, (0.3, 0.9, 0.1) if abs(z[0]) > 0.8 else (1, 0, 0)))
    e2 = np.cross(z, e1)
    turn = k.rnd.random() * TAU
    far = 1 + k.rnd.uniform(-0.16, 0.16, 6)  # distance of each side
    ang = turn + np.arange(6) * TAU / 6
    corner = []
    for i in range(6):  # where two neighbouring sides meet
        M = np.array([(math.cos(ang[i]), math.sin(ang[i])), (math.cos(ang[(i + 1) % 6]), math.sin(ang[(i + 1) % 6]))])
        corner.append(np.linalg.solve(M, r * 0.9 * np.array((far[i], far[(i + 1) % 6]))))
    corner = np.array(corner)
    tip = np.array((k.rnd.uniform(-0.2, 0.2) * r, k.rnd.uniform(-0.2, 0.2) * r))
    n = 9
    share = np.r_[np.linspace(0, 1, n)]
    body = long - r * 1.75
    shoulder = body + r * 0.30 * np.sin(np.arange(6) * TAU / 2 + 0.4) + k.rnd.uniform(-0.10, 0.10, 6) * r
    ground, violet, dark = srgb("#f1dcee"), srgb("#a94fd6"), srgb("#5a1c96")
    P = lambda xy, h: np.asarray(at) + e1 * xy[0] + e2 * xy[1] + z * h
    for grow, matter in ((1.0, "crystal"),):
        for i in range(6):
            a, b = corner[i - 1] * grow, corner[i] * grow
            ha, hb = shoulder[i - 1] - (1 - grow) * r, shoulder[i] - (1 - grow) * r
            v, c = [], []
            facet = k.rnd.uniform(0.75, 1.18)
            for j, s in enumerate(share):
                w = 1 - 0.05 * s
                v += [P(a * w, s * ha), P(b * w, s * hb)]
                cloud = 0.10 * math.sin(7 * s + i + tone * 5) + 0.06 * math.sin(17 * s + 2 * i)
                m = float(np.clip((s * long / max(long, 1.2) - 0.18) * 1.35 + cloud + tone, 0, 1))
                col = ground * (1 - m) + violet * m if m < 0.75 else violet * (1 - (m - 0.75) * 2.4) + dark * (m - 0.75) * 2.4
                c += [col * facet] * 2
            f = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n - 1)]
            k.add(np.array(v), f, "#ffffff", matter, rank=rank)
            k.c[-1] = np.clip(np.array(c), 0, 1)
            top = P(tip * grow, long - (1 - grow) * r * 1.6)
            k.add(np.array([v[-2], v[-1], top]), [(0, 1, 2)], "#ffffff", matter, rank=rank)
            k.c[-1] = np.clip(np.stack([c[-1], c[-1], (violet * 0.4 + dark * 0.6) * facet]), 0, 1)


def crystal_cluster():
    k = Fay(41)
    k.floor(2.35, 0.10, "#566b34", "#54483c", 180, 20)
    rough = lambda P: smax(ell(P, (0, 0, -0.1), (1.95, 1.65, 0.95)), -(P[:, 2] + 0.25), 0.1) - 0.10 * noise(P[:, 0] * 2.2 + P[:, 2] * 1.9, 3) - 0.09 * noise(P[:, 1] * 2.7 - P[:, 2] * 2.3, 5) - 0.035 * noise(P[:, 0] * 9 + P[:, 1] * 8, 2) * noise(P[:, 2] * 11 + P[:, 1] * 3, 7)
    s = k.solid(rough, (-2.4, -2.1, -0.3), (2.4, 2.1, 1.2), 0.05, 0.14)
    k.put(s, "#6d5a45", "stone", ("#6d5a45", "stone"), tint=lambda P, N: mixed("#4d4034", "#a8823f", np.clip(0.35 + 0.5 * noise(P[:, 0] * 5 + P[:, 1] * 6, 3) - 0.7 * N[:, 2], 0, 1)) * (0.8 + 0.3 * noise(P[:, 2] * 21 + P[:, 0] * 13, 1))[:, None], rank=0)
    main = [((0.05, 0, 0.5), (0.05, 0.03, 1), 4.3, 0.52), ((0.75, -0.25, 0.4), (0.42, -0.16, 1), 3.1, 0.38), ((-0.7, 0.25, 0.4), (-0.38, 0.15, 1), 3.4, 0.36), ((-0.25, -0.75, 0.35), (-0.14, -0.46, 1), 2.5, 0.34),
            ((0.35, 0.75, 0.35), (0.16, 0.5, 1), 2.7, 0.32), ((1.15, 0.35, 0.2), (0.75, 0.24, 1), 2.0, 0.26), ((-1.15, -0.35, 0.2), (-0.8, -0.25, 1), 1.9, 0.27), ((0.55, -0.95, 0.2), (0.42, -0.8, 1), 1.6, 0.22)]
    for i, (p, w, h, r) in enumerate(main):
        point(k, p, w, h, r, 0.10 * math.sin(i * 2.1), 0)
    for i in range(150):  # the druse between them
        g, d = i * 2.399963, math.sqrt((i + 0.5) / 150)
        x, y = 1.8 * d * math.cos(g), 1.5 * d * math.sin(g)
        zz = np.linspace(1.4, -0.2, 65)
        hit = evaluate(rough, np.column_stack([np.full(65, x), np.full(65, y), zz]))
        j = int(np.argmax(hit < 0))
        r = k.rnd.uniform(0.05, 0.135) * (1.25 - 0.5 * d)
        point(k, (x, y, zz[j] - r), (x * 0.45 + k.rnd.normal(0, 0.22), y * 0.5 + k.rnd.normal(0, 0.22), 1), r * k.rnd.uniform(3.4, 6.5), r, k.rnd.uniform(-0.05, 0.4), 1 if i % 2 else 2)
    return k.finish("crystal_cluster", hollow=0.6, reach=0.8, rays=16, ground=True)


# -- blossom trees -------------------------------------------------------------------------------------------------------
def blossom(name, seed, tones, petals, bark, greens, crown=(0.2, 0, 6.6), radii=(4.6, 4.3, 3.1), wind=1.35):
    """An old tree of five stems wound round each other, roots that crawl, limbs that spread, a crown of blossom, petals on the ground."""
    k = Fay(seed)
    k.floor(4.0, 0.22, "#566f33", "#4e3d2b", 420, 30, petals)
    n, high = 5, 3.1
    stems = []
    for i in range(n):
        g, rad = i * TAU / n + k.rnd.normal(0, 0.15), k.rnd.uniform(0.17, 0.24)
        t = np.linspace(0, 1, 14)
        w = g + wind * np.minimum(t * 1.5, 1) * 2.0 + 0.25 * np.clip(t - 0.66, 0, 1)
        away = np.clip((t - 0.55) / 0.45, 0, 1) ** 1.35
        far = 0.43 - 0.13 * np.sin(np.minimum(t * 1.5, 1) * math.pi) + 0.03 * np.sin(5 * t + i) + away * k.rnd.uniform(1.5, 2.1)
        stems.append(np.column_stack([far * np.cos(w) + 0.2 * t**2, far * np.sin(w), t * (high + 1.9) - 0.25 * away, rad * (1.25 - 0.50 * np.minimum(t * 1.5, 1)) * (1 - 0.72 * away)]))
        q = stems[-1][0]
        long = k.rnd.uniform(1.6, 2.7)
        s = np.linspace(0, 1, 7)
        bend = g + 0.5 * np.sin(s * 3 + i) * s
        stems.append(np.column_stack([q[0] + long * s * np.cos(bend), q[1] + long * s * np.sin(bend), 0.42 * (1 - s) ** 2.4 + 0.16 * np.sin(s * 5 + i) * (1 - s) * s - 0.10 * s, q[3] * (1.15 - 0.95 * s)]))

    def wood(P):
        d = cone(P, (0, 0, -0.1), (0.05, 0, high * 0.92), 0.24, 0.12)
        for q in stems:
            d = smin(d, chain(P, q, 3), 0.07)
        return d - 0.020 * noise(P[:, 2] * 1.6 + P[:, 0] * 9, 3) - 0.012 * noise(P[:, 2] * 4 + P[:, 1] * 17, 6)
    s = k.solid(wood, (-3.3, -3.3, -0.12), (3.3, 3.3, high + 2.1), 0.045, 0.22)
    k.put(s, bark, "bark", (bark, "bark"), tint=lambda P, N: mixed(bark, "#5f6b3c", np.clip(0.9 * noise(P[:, 0] * 3 + P[:, 2] * 2, 4) * np.clip(1.2 - P[:, 2] / 2.4, 0, 1) + 0.35 * np.clip(N[:, 2], 0, 1), 0, 0.8)) * (0.86 + 0.2 * noise(P[:, 2] * 9 + P[:, 1] * 12, 2))[:, None], rank=0)
    c, r = np.asarray(crown, float), np.asarray(radii, float)
    light = _ellipsoid(k, 900, c, r, -0.55, 0.25, 0.22)
    foot = np.array((0.08, 0, high - 0.45))
    k.skeleton = k.grow([foot, foot + (0.02, 0, 0.3), foot + (0.05, 0, 0.6)], light, 0.33, 4.0, 0.8, 0.0, 0.22)
    rr = k.wood(*k.skeleton, 0.34, 0.011, color=bark, flare=1.0, thin="#4f4238")
    sites, dirs = _thin(k, rr, 0.03)
    k.foliage(sites, dirs, c, r, 4300, 0.50, tones, "small", 0.34, 0.15, sun=0.10, deep=0.34)
    k.foliage(sites, dirs, c, r, 380, 0.46, greens, "small", 0.30, 0.1)
    # clusters that hang, each a string of small flowers
    low = [i for i in range(len(sites)) if sites[i][2] < c[2] - 0.2]
    for i in k.rnd.permutation(low)[:46]:
        p, m = sites[i], int(k.rnd.integers(4, 8))
        for j in range(m):
            k.twig(p - UP * (0.17 * j) + k.rnd.normal(0, 0.03, 3), k.rnd.normal(0, 1, 3) * (1, 1, 0.2), -UP + k.rnd.normal(0, 0.25, 3), 0.34 * (1 - 0.09 * j), tones[(i + j) % len(tones)], "small", (0, 0, 1), min(j % 3, 2))
    return k.finish(name, hollow=0.42, reach=1.2, rays=10, ground=True)


def magic_tree():
    return blossom("magic_tree", 61, ("#8f74c9", "#a68be0", "#7c62ba", "#c3b0ec", "#9a80d6"), ("#b7a0e6", "#9c83d2", "#d5c8f2"), "#5b4c42", ("#6f8f45", "#5d7d3a"))


def magic_tree_rose():
    return blossom("magic_tree_rose", 67, ("#e79bb8", "#f2b9cc", "#d9809f", "#f8d8e2", "#eba9c0"), ("#f4c6d5", "#eaa3bd", "#fbe6ec"), "#4d3b36", ("#87a04f", "#8a6a3c"), (-0.1, 0.1, 6.2), (5.0, 4.6, 2.7), -1.2)


# -- flowers -------------------------------------------------------------------------------------------------------------
def bell(k: Fay, at, way, size, out, inside, spots="#5a1440", rank=None, lobes=5, long=1.0, flare=0.36, glow=True) -> None:
    """A flower like a thimble: a tube that swells, a lip of lobes thrown back, spots down its throat. `way`: from the stalk to the mouth."""
    z = unit(way)
    e2 = unit(UP - z * np.dot(UP, z)) if abs(z[2]) < 0.97 else np.array((1.0, 0, 0))
    e1 = np.cross(e2, z)
    na = 6 if k.coarse else 20
    a = np.linspace(0, TAU, na, endpoint=False)
    prof = [(0.0, 0.05), (0.07, 0.14), (0.20, 0.20), (0.42, 0.235), (0.68, 0.27), (0.86, 0.31), (0.97, flare), (1.0, flare * 1.22)]
    keep = [0, 3, 7] if k.coarse else range(8)
    lobe = 0.5 + 0.5 * np.cos(lobes * (a + math.pi / 2))
    rows, inner = [], []
    for i in keep:
        h, r = prof[i]
        e = max(0, i - 4) / 3
        rad = r * (1 + 0.20 * e * lobe - 0.10 * e)
        hh = h * long + 0.10 * e * lobe * (1 + 0.5 * -np.sin(a)) - (0.10 * e**3)
        rows.append(np.asarray(at) + size * (e1 * (np.cos(a) * rad)[:, None] + e2 * (np.sin(a) * rad)[:, None] + z * np.broadcast_to(hh, a.shape)[:, None]))
        rad2 = rad * (0.93 if i < 7 else 0.995)
        inner.append(np.asarray(at) + size * (e1 * (np.cos(a) * rad2)[:, None] + e2 * (np.sin(a) * rad2)[:, None] + z * (np.broadcast_to(hh, a.shape) + 0.012)[:, None]))
    t = np.linspace(0, 1, 8)[list(keep)][:, None] * np.ones(na)
    k.grid(np.stack(rows)[:, ::-1] if np.dot(np.cross(e1, e2), z) > 0 else np.stack(rows), mixed(shade_(out, 1.12), out, t) * (1 + 0.06 * np.cos(a * 10))[None, :, None], "leaf", rank=rank)
    mouth = mixed(inside, out, t**3)
    if spots and not k.coarse:  # dark drops on the floor of the throat, each in its pale ring
        rng = np.random.default_rng(int(abs(at[0] * 971 + at[2] * 377)) % 99991)
        drops = []
        for _ in range(16):
            h, g = rng.uniform(0.35, 0.93), -math.pi / 2 + rng.normal(0, 0.62)
            rad = np.interp(h, [q[0] for q in prof], [q[1] for q in prof]) * 0.90
            c = np.asarray(at) + size * (e1 * math.cos(g) * rad + e2 * math.sin(g) * rad + z * h * long)
            n, t1 = -(e1 * math.cos(g) + e2 * math.sin(g)), -e1 * math.sin(g) + e2 * math.cos(g)
            w = np.linspace(0, TAU, 7, endpoint=False)
            for big, col, up in ((0.026, inside, 0.004), (0.017, spots, 0.007)):
                drops.append((c + size * (n * up + big * (t1 * np.cos(w)[:, None] + z * 1.4 * np.sin(w)[:, None])), col, n))
        for v, col, n in drops:
            f = tuple(range(7))
            k.add(v, [f if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), n) > 0 else f[::-1]], col, "leaf", rank=2)
    if k.coarse:  # the mouth is one plate
        ring = np.stack([rows[-1] - z * size * 0.02, np.repeat(rows[-1].mean(0)[None] - z * size * 0.35, na, 0)])
        n = np.cross(ring[0, 1] - ring[0, 0], ring[1, 0] - ring[0, 0])
        k.grid(ring if np.dot(n, z) < 0 else ring[:, ::-1], inside, "glow" if glow else "leaf")
        return
    k.grid(np.stack(inner) if np.dot(np.cross(e1, e2), z) > 0 else np.stack(inner)[:, ::-1], mouth, "glow" if glow else "leaf", rank=rank)


def shade_(color, f):
    c = np.clip(srgb(color) * f, 0, 1)
    return "#" + "".join(f"{int(round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))):02x}" for x in c)


def leaf(k: Fay, at, way, long, wide, color="#4f7034", droop=0.5, rank=None) -> None:
    """A large soft leaf: a blade with its midrib sunk and its side veins puckered."""
    d = unit((way[0], way[1], 0))
    s = np.cross(UP, d)
    u, w = np.linspace(0, 1, 6 if k.coarse else 16), np.linspace(-1, 1, 5 if k.coarse else 13)
    half = wide / 2 * np.sin(np.clip(u * 0.97 + 0.03, 0, 1) ** 0.75 * math.pi) ** 0.85 + 0.012
    rise = way[2] * u - droop * u**2.2
    U, W = np.meshgrid(u, w, indexing="ij")
    vein = np.abs(np.sin((U * 9 - np.abs(W) * 2.2) * math.pi)) ** 0.5
    lift = 0.22 * wide * np.abs(W) ** 1.3 * (1 - 0.4 * U) + 0.030 * wide * vein * np.abs(W) ** 0.4
    V = np.asarray(at) + d * (long * U * (1 - 0.15 * U))[..., None] + s * (W * half[:, None])[..., None] + UP * (long * rise[:, None] + lift)[..., None]
    c = mixed(shade_(color, 1.7), color, np.clip(vein * 1.2 * np.minimum(1, np.abs(W) * 9), 0, 1)) * (0.9 + 0.2 * noise(U * 9 + W * 5, long))[..., None]
    k.grid(V[:, ::-1], c[:, ::-1], "leaf", False, 0.004, rank)


def glow_flower():
    k = Fay(71)
    k.floor(1.75, 0.12, "#54702f", "#4b3b2a", 260, 26, ("#c77ad0",))
    spikes = [((0.05, 0.05), 3.5, (0.05, 0.02), "#c65bc4", "#ffe9f6"), ((0.75, -0.45), 2.7, (0.13, -0.08), "#e7dcc8", "#fff6d8"), ((-0.65, -0.35), 2.9, (-0.10, -0.05), "#a75bc9", "#fbe4ff"), ((0.15, 0.85), 2.3, (0.05, 0.12), "#d978b0", "#ffeaf0")]

    def grow():
        for q, ((x, y), high, lean, out, inside) in enumerate(spikes):
            t = np.linspace(0, 1, 26)
            way = np.column_stack([x + lean[0] * high * t**1.6, y + lean[1] * high * t**1.6 + 0.02 * np.sin(5 * t + q), 0.05 + high * t])
            k.tube(way, np.interp(t, (0, 0.3, 1), (0.055, 0.045, 0.010)), "#6b8a45", "leaf", 9)
            n = int(26 * high / 2)
            at = lambda s: np.array([np.interp(s, t, way[:, i]) for i in range(3)])
            for i in range(n):  # open at the foot of the spike, still buds at its head
                s = 0.30 + 0.68 * (i / n) ** 0.92
                g = i * 2.399963 + q
                ripe = 1 - ease((s - 0.78) / 0.2)
                size = 0.10 + 0.27 * ripe * (1.05 - 0.45 * s)
                d = np.array((math.cos(g), math.sin(g), 0))
                p = at(s)
                foot = p + d * (0.035 + 0.05 * ripe) + UP * 0.03
                k.tube([p, foot] if k.coarse else [p, (p + foot) / 2 + UP * 0.012, foot], 0.007, "#7f9a55", "leaf", 3 if k.coarse else 5, False)
                for m in range(0 if k.coarse else 4):  # sepals
                    h = m * TAU / 4 + g
                    v = np.array((math.cos(h), math.sin(h), 0.0)) * 0.9 + d * 0.25 + UP * 0.3
                    q0, w0, long = foot - d * 0.012, unit(np.cross(v, d)), 0.055 + 0.055 * ripe
                    k.add([q0, q0 + v * long * 0.45 + w0 * long * 0.32 + d * 0.012, q0 + v * long + d * 0.03, q0 + v * long * 0.45 - w0 * long * 0.32 + d * 0.012], [(0, 1, 2, 3), (3, 2, 1, 0)], "#6d8c46", "leaf", rank=2)
                if ripe > 0.25:
                    bell(k, foot, d + UP * (-0.42 * ripe + 0.15), size, out, inside, rank=1 if i % 2 else 0)
                else:
                    k.dome(foot, (size * 0.24, size * 0.24, size * 0.7), shade_(out, 0.9) if ripe > 0.05 else "#a9b56a", "leaf", 8, 5, d + UP * 0.3)
            for i in range(9):
                g = i * 2.399963 + q * 1.3
                leaf(k, way[1] + (0, 0, 0.04 + 0.05 * i), (math.cos(g), math.sin(g), 0.75), 0.95 - 0.055 * i, 0.30 - 0.015 * i, ("#4f7034", "#5b7d3b", "#466530")[i % 3], 0.95, 0 if i < 5 else 1)
        for i in range(11):  # bluebells, each stalk bowed by its row of flowers
            g, d = i * 2.399963 + 0.7, 0.75 + 0.75 * ((i * 0.618) % 1)
            x, y, h = d * math.cos(g), d * math.sin(g), k.rnd.uniform(0.75, 1.15)
            w = np.array((math.cos(g + 1), math.sin(g + 1)))
            t = np.linspace(0, 1, 14)
            bow = 0.42 * np.clip((t - 0.55) / 0.45, 0, 1) ** 2
            way = np.column_stack([x + w[0] * bow * h, y + w[1] * bow * h, 0.03 + h * (np.minimum(t, 0.8) + 0.2 * np.sin(np.clip((t - 0.8) / 0.2, 0, 1) * math.pi / 2) * 0.3)])
            k.tube(way, np.linspace(0.016, 0.005, 14), "#6f7a56", "leaf", 6)
            for j in range(7):
                s = 0.62 + 0.38 * j / 6
                p = np.array([np.interp(s, t, way[:, m]) for m in range(3)])
                bell(k, p + (0.02 * math.sin(j * 9), 0.02 * math.cos(j * 5), -0.02), (0.35 * w[0] + 0.2 * math.sin(j * 7), 0.35 * w[1] + 0.2 * math.cos(j * 4), -1), 0.13, "#6f74d8", "#b9bdf6", None, 2 if j % 2 else 1, 6, 1.15, 0.30, False)
            for j in range(4):
                q = np.array((x, y, 0.02))
                k.twig(q, k.rnd.normal(0, 1, 3) * (1, 1, 0), UP + k.rnd.normal(0, 0.3, 3), 0.5, "#4c7a35", "blade", UP, j % 3)
    k.twins(grow)
    return k.finish("glow_flower", hollow=0.5, reach=0.5, rays=14, ground=True)


# -- the dragon ----------------------------------------------------------------------------------------------------------
SPINE = np.array([(-8.2, 0.10, 0.75, 0.035), (-7.2, 0.62, 0.42, 0.10), (-6.0, 0.60, 0.12, 0.17), (-4.7, 0.10, 0.10, 0.27), (-3.4, -0.28, 0.28, 0.42), (-2.2, -0.16, 0.50, 0.66), (-1.0, 0, 0.60, 0.92), (0.4, 0, 0.66, 1.04), (1.5, 0, 0.90, 0.90),
                  (2.3, 0, 1.32, 0.60), (3.0, 0, 1.85, 0.44), (3.7, 0, 2.28, 0.36), (4.4, 0, 2.46, 0.33), (4.95, 0, 2.44, 0.31)])
BACK, FLANK, BELLY = "#1f4a3d", "#3f7a55", "#d2b873"


def dragon():
    k = Fay(83)
    path = smooth_path(SPINE, 12)
    legs = []
    for side in (-1, 1):  # drawn up under the body, as in flight
        legs.append(np.array([(-1.2, 0.50 * side, 0.35, 0.56), (-0.7, 0.98 * side, -0.35, 0.40), (-1.75, 1.08 * side, -0.75, 0.22), (-2.75, 0.98 * side, -0.62, 0.15), (-3.15, 0.98 * side, -0.72, 0.16)]))
        legs.append(np.array([(1.35, 0.55 * side, 0.55, 0.42), (0.75, 0.98 * side, -0.05, 0.28), (1.15, 1.05 * side, -0.72, 0.17), (1.02, 1.03 * side, -1.05, 0.14)]))

    def trunk(P):
        d = np.full(len(P), 1e9)
        q = P * np.array((1, 1, 1.0))
        for a, b in zip(path[:-1], path[1:]):
            d = np.minimum(d, cone(q, a[:3], b[:3], a[3], b[3]))
        return d

    def body(P):
        d = trunk(P)
        d = smin(d, ell(P, (1.45, 0, 0.28), (0.85, 0.55, 0.62)), 0.35)  # the keel of the chest
        for side in (-1, 1):
            d = smin(d, ell(P, (1.15, 0.62 * side, 1.18), (0.95, 0.45, 0.48)), 0.30)  # the muscles that beat the wings
        for q in legs:
            d = smin(d, chain(P, q, 4), 0.22)
        return d
    s = k.solid(body, (-8.6, -1.7, -1.5), (5.2, 1.7, 3.2), 0.055, 0.55)

    def tone(P, N):
        up = 0.5 + 0.5 * N[:, 2]
        c = mixed(FLANK, BACK, np.clip((up - 0.45) * 2.2, 0, 1))
        c = np.where((up < 0.42)[:, None], mixed(BELLY, FLANK, up / 0.42), c)
        return c * (0.86 + 0.22 * noise(P[:, 0] * 6 + P[:, 1] * 9, 3) + 0.10 * noise(P[:, 2] * 17 + P[:, 0] * 21, 5))[:, None]
    k.put(s, FLANK, "scale", (FLANK, "scale"), tint=tone, rank=0)
    # scales: a point of the skin for a place along the spine and an angle round it
    leng = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path[:, :3], axis=0), axis=1))]
    at = lambda u: np.stack([np.interp(u, leng, path[:, i]) for i in range(4)], -1)

    def skin(u, a):
        u, a = np.broadcast_arrays(np.asarray(u, float), np.asarray(a, float))
        q = at(u)
        t = unit(at(u + 0.05)[..., :3] - at(u - 0.05)[..., :3])
        side = unit(np.cross(UP, t))
        up = np.cross(t, side)
        d = side * np.cos(a)[..., None] + up * np.sin(a)[..., None]
        lo, hi = q[..., 3] * 0.5, q[..., 3] * 2.1 + 0.1
        for _ in range(16):
            mid = (lo + hi) / 2
            out = evaluate(body, q[..., :3] + d * mid[..., None]) > 0
            hi, lo = np.where(out, mid, hi), np.where(out, lo, mid)
        return q[..., :3] + d * ((lo + hi) / 2)[..., None]
    u, row, total = 0.35, 0, 0
    while u < leng[-1] - 0.25:
        r = float(at(np.array([u]))[0, 3])
        size = 0.060 + 0.105 * min(r, 1.0)
        n = max(8, int(TAU * r * 0.74 / (size * 0.92)))
        a = np.linspace(-0.62, math.pi + 0.62, n) + (row % 2) * 0.5 * (math.pi + 1.24) / n
        p = skin(np.full(n, u), a)
        tail, left = unit(skin(np.full(n, u - 0.06), a) - p), unit(skin(np.full(n, u), a + 0.05) - p)
        nn = unit(np.cross(left, tail))
        nn = np.where((np.einsum("ij,ij->i", nn, p - at(np.full(n, u))[:, :3]) < 0)[:, None], -nn, nn)
        big = size * (1.0 + 0.35 * np.clip(np.sin(a), 0, 1))[:, None]
        root, tip = p - tail * big * 0.55 - nn * 0.012, p + tail * big * 0.95 + nn * big * 0.13
        l, rr = p + left * big * 0.60 + nn * big * 0.02, p - left * big * 0.60 + nn * big * 0.02
        ridge = p + nn * big * 0.17 + tail * big * 0.1
        v = np.stack([root, l, tip, rr, ridge], 1).reshape(-1, 3)
        o = np.arange(n)[:, None] * 5
        f = np.concatenate([o + np.array(t) for t in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4))])
        w = np.cross(v[1] - v[0], v[4] - v[0])
        f = f if np.dot(w, nn[0]) > 0 else f[:, ::-1]
        k.add(v, f, "#ffffff", "scale", rank=1)
        up = np.clip(np.sin(a), 0, 1)
        c = mixed("#4d8a5e", "#1d4a40", up**0.8) * (0.78 + 0.42 * k.rnd.random(n))[:, None]
        band = 0.5 + 0.5 * np.sin(u * 3.4 + 1.2 * np.abs(np.cos(a)))  # broad darker bands across the back
        c = c * (1 - 0.35 * band * up)[:, None]
        edge = np.array((0.75, 1.0, 1.35, 1.0, 1.1))[None, :, None]
        k.c[-1] = np.clip((c[:, None] * edge).reshape(-1, 3), 0, 1)
        total += n
        u, row = u + size * 0.74, row + 1
    # belly plates
    u = 1.2
    while u < leng[-1] - 0.2:
        r = float(at(np.array([u]))[0, 3])
        step = 0.10 + 0.17 * min(r, 1.0)
        a = np.linspace(-math.pi / 2 - 0.98, -math.pi / 2 + 0.98, 13)
        rows = []
        for e, h in ((0.62, -0.02), (0.45, 0.018), (-0.35, 0.035), (-0.62, 0.045), (-0.60, -0.01)):
            p = skin(np.full(13, u + step * e), a)
            rows.append(p + unit(p - at(np.full(13, u + step * e))[:, :3]) * (h * (0.5 + 0.6 * r) * np.cos((a + math.pi / 2) * 1.45))[:, None])
        rows = np.stack(rows)
        c = mixed("#e2cd8e", "#a98c50", np.abs(np.linspace(-1, 1, 13)) ** 2)[None] * np.array((0.6, 0.95, 1.05, 0.8, 0.45))[:, None, None] * k.rnd.uniform(0.9, 1.06)
        flip = np.dot(np.cross(rows[2, 6] - rows[1, 6], rows[1, 7] - rows[1, 6]), (0, 0, -1)) < 0
        k.grid(rows[:, ::-1] if flip else rows, c[:, ::-1] if flip else c, "scale", False, rank=1)
        u += step
    # spines down the back
    u = 0.4
    while u < leng[-1] - 0.05:
        r = float(at(np.array([u]))[0, 3])
        p, h = skin(np.array([u]), np.array([math.pi / 2]))[0], (0.10 + 0.34 * r**0.7) * (1 + 0.25 * math.sin(u * 5))
        t = unit(at(np.array([u + 0.05]))[0, :3] - at(np.array([u - 0.05]))[0, :3])
        q = np.linspace(0, 1, 6)[:, None]
        k.tube(p - UP * 0.04 + UP * h * q - t * h * 0.95 * q**1.7, 0.30 * h * (1 - np.linspace(0, 1, 6) ** 1.3) ** 0.9 + 0.004, "#cdbb8a" if r > 0.5 else "#a89a6c", "scale", 7, False)
        u += h * 0.86
    for q in legs:  # toes and claws
        end, back = q[-1, :3], unit(q[-1, :3] - q[-2, :3])
        for j in range(4):
            g = (j - 1.2) * 0.42
            d = unit(back + np.array((-0.2, math.sin(g) * 1.1, -0.35)) if j < 3 else -back * 0.4 + np.array((0.5, 0, -0.6)))
            toe = np.array([end, end + d * 0.20 + UP * 0.05, end + d * 0.40 - UP * 0.04])
            k.tube(smooth_path(np.column_stack([toe, (0.10, 0.085, 0.06)]), 4)[:, :3], np.linspace(0.10, 0.055, 9)[: len(smooth_path(np.column_stack([toe, (0.1, 0.1, 0.1)]), 4))], "#2f5f49", "scale", 9)
            q0 = toe[-1]
            w = np.linspace(0, 1, 6)[:, None]
            k.tube(q0 - d * 0.03 + d * 0.24 * w - UP * 0.16 * w**2, 0.050 * (1 - np.linspace(0, 1, 6)) ** 0.7 + 0.003, "#2a2620", "leather", 8)
    for side in (-1, 1):
        wing(k, side)
    head(k, np.array((4.86, 0, 2.44)))
    return k.finish("dragon", hollow=0.6, reach=0.7, rays=14)


def wing(k: Fay, side: int) -> None:
    S = np.array((1, side, 1.0))
    shoulder, elbow, wrist = np.array((1.35, 0.72, 1.45)), np.array((0.35, 2.35, 2.35)), np.array((1.75, 4.35, 2.85))
    tips = [np.array(p) for p in ((0.7, 8.6, 2.55), (-1.9, 7.7, 1.95), (-3.5, 5.7, 1.45), (-3.5, 3.3, 1.05), (-2.7, 0.62, 0.72))]
    roots = [wrist, wrist, wrist, elbow, shoulder]
    t = np.linspace(0, 1, 22)

    def finger(j):
        a, b = roots[j], tips[j]
        arch = 0.55 if j < 3 else 0.42 if j == 3 else 0.0
        side_ = (0.35, 0.15, -0.05, 0.0, 0.0)[j]
        return a[None] * (1 - t)[:, None] + b[None] * t[:, None] + np.outer(np.sin(t * math.pi) * (1 - 0.25 * t), (side_, 0, arch))
    lines = [finger(j) for j in range(5)]
    skin_, warm, vein = srgb("#7a3b33"), srgb("#c9824e"), srgb("#4b2028")
    for j in range(4):  # the skin between two fingers, slack in the middle, its edge scalloped and worn
        A, B = lines[j], lines[j + 1]
        u = np.linspace(0, 1, 25)
        rows = []
        for q, s in enumerate(u):
            e = 1 - (0.20 if j < 3 else 0.13) * math.sin(math.pi * s) ** 0.8 - 0.012 * math.sin(s * 40 + j) * math.sin(math.pi * s)
            w = t * e
            pa, pb = np.stack([np.interp(w, t, A[:, i]) for i in range(3)], -1), np.stack([np.interp(w, t, B[:, i]) for i in range(3)], -1)
            p = pa * (1 - s) + pb * s
            belly = np.sin(math.pi * s) * np.sin(np.clip(w, 0, 1) * math.pi * 0.62)
            p[:, 2] += (0.34 if j < 3 else 0.26) * belly + 0.030 * np.sin(s * 19 + 3 * w) * np.sin(math.pi * s) * w
            rows.append(p)
        V = np.stack(rows) * S
        U, T = np.meshgrid(u, t, indexing="ij")
        near = np.minimum(U, 1 - U) * 2
        branch = np.abs(np.sin((T * 5 + near * 2.4 + 0.25 * noise(U * 7 + T * 5, j)) * math.pi))
        lines_ = np.clip(1 - branch * 3.2, 0, 1) * np.clip(near * 2.5, 0, 1) * 0.6 + np.clip(1 - near * 5, 0, 1) * 0.7
        m = np.clip(0.18 + 0.55 * T * near + 0.25 * noise(U * 9 + T * 11, 2 + j), 0, 1)
        c = skin_ * (1 - m)[..., None] + warm * m[..., None]
        c = c * (1 - lines_)[..., None] + vein * lines_[..., None]
        c = c * (1 - 0.45 * np.clip((T - 0.95) / 0.05, 0, 1))[..., None]
        k.grid(V if side < 0 else V[::-1], c if side < 0 else c[::-1], "leather", False, 0.012, 0)
    # the small sail before the elbow
    q = np.linspace(0, 1, 12)
    lead = shoulder[None] * (1 - q)[:, None] + wrist[None] * q[:, None] + np.outer(np.sin(q * math.pi), (0.12, 0, 0.0))
    arm = np.array([np.interp(q, (0, 0.5, 1), (a, b, c_)) for a, b, c_ in zip(shoulder, elbow, wrist)]).T
    V = np.stack([lead * (1 - s) + arm * s + np.outer(np.sin(q * math.pi), (0, 0, 0.10 * math.sin(math.pi * s))) for s in np.linspace(0, 1, 7)]) * S
    k.grid(V if side < 0 else V[::-1], "#8a4638", "leather", False, 0.012, 0)
    # bones: a fleshy arm, thin fingers with their joints, a claw at the wrist
    bones = [np.array([(*(shoulder + (0, -0.35, -0.2)), 0.40), (*shoulder, 0.34), (*((shoulder + elbow) / 2 + (0, 0, 0.05)), 0.23), (*elbow, 0.17), (*((elbow + wrist) / 2 + (-0.02, 0, 0.03)), 0.17), (*wrist, 0.12)])]

    def field(P):
        return chain(P, bones[0] * np.array((1, side, 1, 1)), 6) - 0.012 * noise(P[:, 0] * 9 + P[:, 1] * 8, 2)
    lo, hi = np.min(bones[0][:, :3] * S, 0) - 0.5, np.max(bones[0][:, :3] * S, 0) + 0.5
    s = k.solid(field, lo, hi, 0.04, 0.5)
    k.put(s, "#2f6149", "scale", ("#2f6149", "scale"), tint=lambda P, N: mixed("#4f8a60", "#1f4a3d", 0.5 + 0.5 * N[:, 2]) * (0.8 + 0.3 * noise(P[:, 0] * 15 + P[:, 1] * 19, 2))[:, None], rank=0)
    for j in range(4):
        r = np.interp(t, (0, 0.02, 0.45, 0.48, 0.51, 1), (0.10, 0.085, 0.050, 0.064, 0.048, 0.012)) * (1 if j < 3 else 0.9)
        k.tube(lines[j] * S, r, "#355f47" if j else "#2c5642", "scale", 9)
        d = unit(lines[j][-1] - lines[j][-3])
        w = np.linspace(0, 1, 5)[:, None]
        k.tube((lines[j][-1] - d * 0.02 + d * 0.22 * w - UP * 0.05 * w**2) * S, 0.018 * (1 - np.linspace(0, 1, 5)) + 0.003, "#2a2620", "leather", 7)
    w = np.linspace(0, 1, 7)[:, None]
    k.tube((wrist + np.array((0.55, 0.10, 0.12)) * w + np.array((0, 0, -0.30)) * w**2) * S, 0.075 * (1 - np.linspace(0, 1, 7)) ** 0.75 + 0.004, "#2a2620", "leather", 9)


def head(k: Fay, at) -> None:
    """1.75 m from the nape to the nose, jaws parted; its own frame: x to the nose, the hinge of the jaw at the origin."""
    c, s_ = math.cos(math.radians(-9)), math.sin(math.radians(-9))
    M = np.array(((c, 0, -s_), (0, 1, 0), (s_, 0, c)))  # nose a little down
    out = lambda v: np.asarray(v) @ M.T + at
    y = lambda P: np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]])

    def upper(P):
        q = y(P)
        d = chain(P * (1, 0.92, 1.0), [(-0.45, 0, 0.02, 0.30), (0.0, 0, 0.13, 0.30), (0.42, 0, 0.17, 0.235), (0.85, 0, 0.13, 0.165), (1.22, 0, 0.10, 0.145), (1.36, 0, 0.075, 0.115)], 5)
        d = smin(d, ell(q, (0.30, 0.19, 0.335), (0.26, 0.085, 0.075)), 0.07)  # brow
        d = smin(d, ell(q, (0.02, 0.27, 0.03), (0.27, 0.10, 0.18)), 0.10)  # cheek
        d = smin(d, ell(q, (1.27, 0.085, 0.195), (0.115, 0.055, 0.055)), 0.05)  # nostril
        d = smin(d, ell(P, (0.78, 0, 0.27), (0.42, 0.035, 0.05)), 0.07)  # keel of the nose
        d = smin(d, chain(q, [(0.2, 0.235, 0.03, 0.035), (0.6, 0.175, 0.0, 0.035), (1.0, 0.13, -0.015, 0.035), (1.32, 0.07, 0.0, 0.035)], 5), 0.04)  # lip
        d = smax(d, -ell(q, (0.345, 0.235, 0.225), (0.115, 0.075, 0.075)), 0.03)  # eye socket
        d = smax(d, -ell(q, (1.335, 0.115, 0.205), (0.050, 0.035, 0.024)), 0.02)
        d = smax(d, -ell(q, (0.62, 0.27, 0.17), (0.24, 0.05, 0.045)), 0.08)  # hollow before the eye
        roof = -0.02 - 0.0 * P[:, 0]
        return smax(d, np.where(P[:, 0] > -0.02, roof - P[:, 2], -1.0), 0.02)

    ang = math.radians(17)
    J = np.array(((math.cos(ang), 0, math.sin(ang)), (0, 1, 0), (-math.sin(ang), 0, math.cos(ang))))  # the lower jaw, open

    def lower(P):
        q = P @ J
        r = y(q)
        d = chain(r, [(-0.12, 0.20, -0.09, 0.115), (0.35, 0.165, -0.13, 0.085), (0.85, 0.095, -0.125, 0.065), (1.22, 0.02, -0.105, 0.06)], 5)
        d = smin(d, ell(q, (0.45, 0, -0.14), (0.75, 0.13, 0.045)), 0.08)
        return smin(d, ell(q, (1.14, 0, -0.17), (0.10, 0.055, 0.06)), 0.05)
    grain = lambda f: (lambda P: f(P) - 0.006 * noise(P[:, 0] * 21 + P[:, 2] * 17, 2) - 0.005 * noise(P[:, 1] * 27 - P[:, 0] * 23, 4))

    def tone(P, N):
        q = P
        c = mixed("#4c8a5c", "#1c463a", np.clip(0.35 + 0.8 * N[:, 2] + 0.3 * noise(q[:, 0] * 8 + q[:, 1] * 11, 3), 0, 1))
        pale = np.clip((0.02 - q[:, 2]) / 0.10, 0, 1) * np.clip(-N[:, 2] + 0.45, 0, 1)
        c = c * (1 - pale)[:, None] + srgb("#d8c483") * pale[:, None]
        cells = np.clip(3.0 * np.abs(noise(q[:, 0] * 30 + 3 * noise(q[:, 2] * 24, 1), 3) * noise(q[:, 1] * 32 + q[:, 2] * 27, 5)), 0, 1)
        return c * (0.70 + 0.42 * cells)[:, None]
    start = len(k.v)
    for f, lo, hi in ((grain(upper), (-0.85, -0.5, -0.4), (1.6, 0.5, 0.55)), (grain(lower), (-0.4, -0.5, -0.75), (1.5, 0.5, 0.15))):
        k.put(k.solid(f, lo, hi, 0.018, 0.6), "#3f7a55", "scale", ("#3f7a55", "scale"), tint=tone, rank=0)
    # gums, tongue, teeth
    k.put(k.solid(lambda P: ell(P @ J, (0.55, 0, -0.055), (0.62, 0.085, 0.030)) - 0.0, (-0.2, -0.2, -0.6), (1.4, 0.2, 0.1), 0.02, 0.6), "#b0443f", "leather", ("#b0443f", "leather"))
    for side in (-1, 1):
        for i in range(13):
            x = 0.36 + 0.93 * i / 12
            yy = np.interp(x, (0.2, 0.6, 1.0, 1.32), (0.225, 0.170, 0.125, 0.065))
            h = (0.055 + 0.05 * (i in (9, 10)) + 0.03 * (i % 3 == 0)) * 1.25
            q = np.linspace(0, 1, 6)[:, None]
            k.tube(np.array((x, yy * side, 0.012)) + np.array((-0.25 * h, 0.05 * side * h, -h)) * q + np.array((-0.18 * h, 0, 0)) * q**2, 0.24 * h * (1 - np.linspace(0, 1, 6)) ** 0.8 + 0.002, "#efe6cc", "paint", 8, False)
            if i < 12:
                y2 = np.interp(x + 0.03, (-0.1, 0.35, 0.85, 1.25), (0.20, 0.165, 0.095, 0.02))
                b = J @ np.array((x + 0.03, y2 * side, -0.065))
                k.tube(b + (J @ np.array((-0.1 * h, 0, h * 0.95))) * q, 0.22 * h * (1 - np.linspace(0, 1, 6)) ** 0.8 + 0.002, "#efe6cc", "paint", 8, False)
        # eye: a ball of amber with a slit, a wet skin over it
        o = np.array((0.345, 0.205 * side, 0.225))
        way = unit((0.30, 0.95 * side, 0.12))
        e1 = unit(np.cross(UP, way))
        e2 = np.cross(way, e1)
        T, A = np.meshgrid(np.linspace(0.001, 1.5, 22), np.linspace(0, TAU, 32, endpoint=False), indexing="ij")
        d = way * np.cos(T)[..., None] + e1 * (np.sin(T) * np.cos(A))[..., None] + e2 * (np.sin(T) * np.sin(A))[..., None]
        px, py = np.sin(T) * np.cos(A), np.sin(T) * np.sin(A)
        slit = np.abs(px) < 0.13 * np.clip(1 - (py / 0.62) ** 2, 0, 1)
        iris = mixed("#ffd24a", "#c2561a", np.clip(np.sin(T) / 0.72, 0, 1) ** 1.6 + 0.12 * np.sin(A * 23))
        col = np.where(slit[..., None], srgb("#0b0806"), np.where((np.sin(T) > 0.74)[..., None], srgb("#2a1a10"), iris))
        V = o + d * 0.080
        k.grid(V if np.dot(np.cross(V[4, 0] - V[3, 0], V[3, 1] - V[3, 0]), way) > 0 else V[:, ::-1], col if np.dot(np.cross(V[4, 0] - V[3, 0], V[3, 1] - V[3, 0]), way) > 0 else col[:, ::-1], "paint", rank=0)
        for z0, r in ((0.075, 0.024), (-0.062, 0.018)):  # lids
            w = np.linspace(-1, 1, 11)
            k.tube(o + np.outer(w, (0.105, -0.035 * side, 0)) + np.outer(1 - w**2, (0.0, 0.052 * side, z0)) + np.outer(np.ones(11), (0, 0.010 * side, 0)), r * (1 - 0.6 * np.abs(w)), "#24523f", "scale", 8)
        # horns
        for p0, d1, d2, long, r in (((-0.22, 0.19, 0.27), (-0.95, 0.28, 0.42), (-0.10, 0.10, 0.42), 1.25, 0.095), ((-0.36, 0.27, 0.10), (-1.0, 0.45, 0.10), (0, 0.05, 0.22), 0.62, 0.060), ((-0.20, 0.31, -0.10), (-0.95, 0.5, -0.18), (0, 0, 0.12), 0.42, 0.045), ((0.05, 0.17, 0.37), (-0.7, 0.2, 0.7), (-0.2, 0, 0), 0.24, 0.040)):
            t = np.linspace(0, 1, 26)
            q = np.asarray(p0) * (1, side, 1) + np.outer(t * long, np.asarray(d1) * (1, side, 1)) + np.outer(t**2 * long, np.asarray(d2) * (1, side, 1))
            rings = r * (1 - t) ** 0.72 * (1 + 0.07 * np.sin(t * long * 62)) + 0.004
            k.tube(q, rings, "#c9b88f", "leather", 12, False)
            k.c[-1] = mixed("#6a5a44", "#e6dab6", np.repeat(t, 12) * 1.25) * (0.94 + 0.10 * np.sin(np.repeat(t, 12) * long * 62))[:, None]
        for i in range(5):  # thorns along the jaw
            b = J @ np.array((0.02 + 0.17 * i, (0.265 - 0.028 * i) * side, -0.16))
            q = np.linspace(0, 1, 5)[:, None]
            k.tube(b + np.array((-0.13, 0.055 * side, -0.07)) * (1.15 - 0.13 * i) * q, 0.026 * (1 - np.linspace(0, 1, 5)) + 0.002, "#cdbb8a", "leather", 7, False)
    k.bend(start, out)


MODELS = {f.__name__: f for f in (giant_mushroom, giant_mushroom_parasol, crystal_cluster, magic_tree, magic_tree_rose, glow_flower, dragon)}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
