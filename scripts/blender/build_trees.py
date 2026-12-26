"""Build the trees headlessly with Blender (bpy 5): real species, grown, not modelled.

    ~/.venvs/bpy/bin/python scripts/blender/build_trees.py [--out apps/web/public/models] [--only tree_oak]

A crown is grown by space colonisation: points of light are scattered in the outline of the species, the branches grow toward
the ones they see and use them up, and every branch is as thick as the twigs it carries (Leonardo's rule). The leaves are cards
with the drawing of a twig (`sprig-texture.ts`), large ones deep in the crown, small ones on its skin: the far picture keeps
the large ones, so a tree never goes bald with distance (`_lod`). Real metres, Z up. Species, height and habit in each docstring.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from arch_kit import Arch  # noqa: E402
from build_architecture import run  # noqa: E402

UP = np.array((0.0, 0.0, 1.0))


def _hex(c) -> str:
    c = np.clip(c, 0, 1)
    return "#" + "".join(f"{int(round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))):02x}" for x in c)


def _unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


class Tree(Arch):
    def grow(self, trunk, light, step=0.32, see=2.6, reach=0.75, pull=0.0, wander=0.12, limit=2600):
        """Skeleton: nodes and the parent of each. `trunk`: the stem given by hand (points); `light`: the places to grow to."""
        nodes, parent = [np.asarray(trunk[0], float)], [-1]
        for p in trunk[1:]:
            parent.append(len(nodes) - 1)
            nodes.append(np.asarray(p, float))
        light = np.asarray(light, float)
        near, who = np.full(len(light), np.inf), np.zeros(len(light), int)
        fresh = list(range(len(nodes)))
        for _ in range(220):
            for i in fresh:
                d = np.linalg.norm(light - nodes[i], axis=1)
                better = d < near
                near[better], who[better] = d[better], i
            keep = near > reach
            light, near, who = light[keep], near[keep], who[keep]
            if len(light) == 0 or len(nodes) > limit:
                break
            seen = near < see
            if not seen.any():  # nothing in sight: the nearest light calls
                seen = near <= near.min() + 1e-9
            fresh = []
            for i in np.unique(who[seen]):
                d = light[seen & (who == i)] - nodes[i]
                d = (d / np.linalg.norm(d, axis=1)[:, None]).sum(0)
                back = nodes[i] - nodes[parent[i]] if parent[i] >= 0 else UP
                d = _unit(_unit(d) + 0.45 * _unit(back) + self.rnd.normal(0, wander, 3) + UP * pull)
                q = nodes[i] + d * step
                if np.min(np.linalg.norm(np.asarray(nodes[-400:]) - q, axis=1)) < step * 0.25:
                    continue
                parent.append(int(i))
                fresh.append(len(nodes))
                nodes.append(q)
            if not fresh:
                break
        return np.array(nodes), np.array(parent)

    def wood(self, nodes, parent, base, tip=0.012, power=2.35, color="#6d6256", flare=1.5, thin="#5a4c3c") -> np.ndarray:
        """Bark over the skeleton. Every branch carries on along its thickest child, so it is one smooth tube. Returns the radii."""
        n = len(nodes)
        load = np.zeros(n)
        kids = [[] for _ in range(n)]
        for i in range(1, n):
            kids[parent[i]].append(i)
        for i in range(n - 1, -1, -1):
            load[i] = max(load[i], 1.0) if not kids[i] else load[i]
            if parent[i] >= 0:
                load[parent[i]] += load[i]
        r = tip * load ** (1 / power)
        r *= np.minimum(1.0, base / r[0]) if r[0] > base else 1.0
        r = tip + (r - tip) * (base - tip) / max(r[0] - tip, 1e-6)
        starts = [0]
        while starts:
            i = starts.pop()
            path = [] if parent[i] < 0 else [parent[i]]
            while True:
                path.append(i)
                if not kids[i]:
                    break
                order = sorted(kids[i], key=lambda k: -load[k])
                starts += order[1:]
                i = order[0]
            if len(path) < 2:
                continue
            p, q = nodes[path].copy(), r[path].copy()
            if parent[path[0]] >= 0:
                q[0] = min(q[0], q[1] * 1.6)  # a limb leaves the trunk with a collar, not with the trunk's own girth
            if len(p) > 4:  # rounder
                p[1:-1] = p[1:-1] * 0.5 + (p[:-2] + p[2:]) * 0.25
            if path[0] == 0:
                h = p[:, 2] - p[0, 2]
                q = q * (1 + (flare - 1) * np.exp(-h / max(base * 1.6, 1e-6)))
            fat = q.max()
            if len(p) > 6 and fat < 0.05:
                keep = np.r_[0, np.arange(1, len(p) - 1, 2), len(p) - 1]
                p, q = p[keep], q[keep]
            self.tube(p, np.maximum(q, 0.004), color if fat > 0.035 else thin, "bark", 12 if fat > 0.14 else 7 if fat > 0.05 else 4 if fat > 0.02 else 3, False)
        self.kids, self.load = kids, load
        return r

    def roots(self, base, n=6, color="#6d6256") -> None:
        for i in range(n):
            a = i * math.tau / n + self.rnd.normal(0, 0.2)
            d = np.array((math.cos(a), math.sin(a), 0))
            k = base * (0.9 + 0.5 * self.rnd.random())
            self.tube([d * base * 0.5 + UP * base * 1.9, d * base * 1.05 + UP * base * 0.7, d * base * 1.7 + UP * base * 0.16, d * (base * 1.9 + k) - UP * base * 0.25], np.array([0.34, 0.44, 0.32, 0.10]) * base, color, "bark", 8, False)

    def foliage(self, sites, dirs, centre, radii, count, size, greens, kind="broad", spread=0.35, droop=0.0, sun=0.30, deep=0.42, flat=0.0) -> None:
        """Cards round the thin twigs. Colour: darker inside and below, warmer on the sunlit skin."""
        c, r = np.asarray(centre, float), np.asarray(radii, float)
        order = self.rnd.permutation(len(sites))
        ph = self.rnd.random(3) * math.tau
        f = 5.2 / r.mean() ** 0.6  # the crown is made of cushions: light on top of each, a dark seam under it
        count = int(count * 1.7)
        for i in range(count):
            s = order[i % len(order)]
            p = sites[s] + np.clip(self.rnd.normal(0, spread, 3), -1.1 * spread, 1.1 * spread)
            out = (p - c) / r
            k = float(np.linalg.norm(out))
            u = i / count
            rank, big = (0, 1.7) if u < 0.24 else (1, 1.2) if u < 0.55 else (2, 0.9)
            if rank == 0:
                p = p - (p - c) * 0.06
            up = _unit(_unit(p - c) * 0.8 + _unit(dirs[s]) * 0.6 + self.rnd.normal(0, 0.45, 3) + UP * (0.25 - droop))
            face = np.cross(up, self.rnd.normal(0, 1, 3) * (1 - flat) + UP * flat * 1.0 + self.rnd.normal(0, 0.2, 3))
            if flat:
                face = np.cross(np.cross(up, UP), up) + self.rnd.normal(0, 0.35, 3)
            high = 0.5 + 0.5 * np.clip(out[2], -1, 1)
            q = math.sin(p[0] * f + ph[0]) * math.cos(p[1] * f + ph[1]) + math.sin(p[2] * f * 1.3 + ph[2])
            shade = 0.86 * (0.80 + 0.20 * q) * (1 - deep * (1 - min(1, k) ** 2)) * (0.56 + 0.44 * high) * (0.90 + 0.20 * self.rnd.random())
            g = self.green(greens, p) * shade
            g = g * (1 + sun * max(0, k - 0.6) * high * np.array((1.25, 1.0, 0.35)))
            s1 = size * big * (0.8 + 0.4 * self.rnd.random())
            self.twig(p - up * s1 * 0.4, face, up, s1, _hex(g), kind, _unit(p - c) + (0, 0, 0.45), rank)


def _ellipsoid(k, n, centre, radii, low=-1.0, hollow=0.25, lumps=0.14):
    """Places of light in a lumpy egg, thicker toward the skin."""
    out = []
    ph = k.rnd.random(6) * math.tau
    while len(out) < n:
        d = _unit(k.rnd.normal(0, 1, 3))
        t = (hollow + (1 - hollow) * k.rnd.random()) ** (1 / 2.4)
        a = math.atan2(d[1], d[0])
        m = 1 + lumps * (math.sin(3 * a + ph[0]) * math.cos(2.2 * d[2] + ph[1]) + 0.6 * math.sin(5 * a + ph[2] + 3 * d[2]))
        p = d * t * m
        if p[2] > low:
            out.append(np.asarray(centre) + p * radii)
    return np.array(out)


def _stem(k, high, lean=0.25, n=9, wobble=0.06):
    z = np.linspace(0, high, n)
    a = k.rnd.random() * math.tau
    x = np.sin(z / max(high, 1e-6) * 2.2 + a) * wobble * high * 0.35 + lean * (z / high) ** 1.5 * math.cos(a)
    y = np.cos(z / max(high, 1e-6) * 2.9 + a) * wobble * high * 0.35 + lean * (z / high) ** 1.5 * math.sin(a)
    return np.column_stack([x - x[0], y - y[0], z])


def _thin(k, r, most):
    """The twigs thin enough to carry leaves, and the way each grows."""
    nodes, parent = k.skeleton
    pick = [i for i in range(1, len(nodes)) if r[i] < most]
    return nodes[pick], nodes[pick] - nodes[parent[pick]]


def _broadleaf(name, seed, stem, crown, radii, low, base, greens, bark, leaves, size, kind="broad", lights=900, step=0.36, see=3.0, reach=0.85, pull=0.05, tip=0.011, spread=0.34, lean=0.25, flare=1.5, hollow=0.2, thin="#5a4c3c", lumps=0.14, roots=6, wander=0.12, deep=0.42, sun=0.30):
    k = Tree(seed)
    trunk = _stem(k, stem, lean)
    c = np.asarray(crown, float)
    light = _ellipsoid(k, lights, c, radii, low, hollow, lumps)
    k.skeleton = k.grow(trunk, light, step, see, reach, pull, wander)
    r = k.wood(*k.skeleton, base, tip, color=bark, flare=flare, thin=thin)
    if roots:
        k.roots(base, roots, bark)
    sites, dirs = _thin(k, r, tip * 2.6)
    k.foliage(sites, dirs, c, radii, leaves, size, greens, kind, spread, deep=deep, sun=sun)
    return k


def done(k, name):
    return k.finish(name, hollow=0.45, reach=1.2, rays=10, ground=True)


def tree():
    """London plane, 13 m: a clear trunk with flaking grey-olive bark, big limbs that rise and arch, a broad domed crown of large leaves."""
    k = _broadleaf("tree", 5, 3.4, (0, 0, 8.4), (5.2, 5.0, 4.9), -0.72, 0.27, ("#5f7d33", "#4e6d2b", "#74903f", "#567530"), "#8b8672", 4600, 0.62, lights=1000, see=3.2)
    return done(k, "tree")


def tree_oak():
    """English oak, 14 m high and broader than high: a short thick trunk, heavy crooked limbs near the ground, a lumpy crown in cushions."""
    k = _broadleaf("tree_oak", 11, 2.6, (0, 0, 7.9), (7.6, 7.2, 5.6), -0.62, 0.46, ("#4b642a", "#3e5724", "#5c7432", "#6c7f38"), "#5d5347", 6400, 0.66, "small", lights=1300, step=0.42, see=3.6, reach=1.0, pull=0.0, wander=0.26, flare=1.8, lumps=0.22, spread=0.38, roots=7)
    return done(k, "tree_oak")


def tree_linden():
    """Small-leaved lime, 15 m: a dense, regular egg of a crown on a straight grey trunk, fresh green, the lowest boughs sweeping down."""
    k = _broadleaf("tree_linden", 17, 4.6, (0, 0, 9.0), (4.5, 4.5, 6.1), -0.86, 0.27, ("#6b8f34", "#587c2c", "#7fa044", "#648831"), "#6f675c", 5200, 0.56, lights=1100, pull=0.10, lumps=0.07, hollow=0.3)
    return done(k, "tree_linden")


def tree_birch():
    """Silver birch, 14 m: a slim white trunk with black scars, thin whippy branches that rise and hang at their ends, light airy leaves."""
    k = _broadleaf("tree_birch", 23, 9.0, (0.1, 0, 8.7), (3.0, 3.0, 5.4), -0.86, 0.15, ("#7c9a42", "#6a8a38", "#93a94c", "#86a046"), "#dcd8cd", 3000, 0.44, "small", lights=640, pull=0.14, tip=0.008, lean=0.5, flare=1.3, hollow=0.15, thin="#4a3a33", lumps=0.2, roots=0, deep=0.25)
    nodes, _ = k.skeleton
    for i in range(46):  # the black scars across the bark, and the rough foot
        t = k.rnd.random() ** 1.2
        z = 0.15 + t * 8.2
        j = int(np.argmin(np.abs(nodes[:9, 2] - z)))
        lo = min(j, 7)
        f = np.clip((z - nodes[lo, 2]) / max(nodes[lo + 1, 2] - nodes[lo, 2], 1e-6), 0, 1)
        c = nodes[lo] + (nodes[lo + 1] - nodes[lo]) * f
        rr = 0.155 * (1 - 0.55 * z / 9) * (1 + 0.3 * math.exp(-z / 0.24)) + 0.004
        a, w = k.rnd.random() * math.tau, 0.35 + 0.8 * k.rnd.random()
        h = 0.012 + 0.03 * k.rnd.random() * (2 if z < 1 else 1)
        q = np.linspace(a - w / 2, a + w / 2, 6)
        k.quads([[(c[0] + math.cos(u) * rr, c[1] + math.sin(u) * rr, z - h * s0), (c[0] + math.cos(v) * rr, c[1] + math.sin(v) * rr, z - h * s1), (c[0] + math.cos(v) * rr, c[1] + math.sin(v) * rr, z + h * s1), (c[0] + math.cos(u) * rr, c[1] + math.sin(u) * rr, z + h * s0)] for u, v, s0, s1 in zip(q, q[1:], (0, 0.8, 1, 1, 0.8), (0.8, 1, 1, 0.8, 0))], "#2f2a27", "bark")
    return done(k, "tree_birch")


def tree_poplar():
    """Lombardy poplar, 20 m: a flame, every branch climbing close to the trunk, leafy nearly to the ground."""
    k = _broadleaf("tree_poplar", 31, 15.0, (0, 0, 10.6), (1.75, 1.75, 9.6), -0.90, 0.30, ("#5c7a30", "#4c6a28", "#6e8a3a", "#567430"), "#6a6156", 4600, 0.52, "small", lights=1100, see=2.2, reach=0.6, pull=0.75, step=0.34, lumps=0.10, hollow=0.1, lean=0.1, spread=0.24)
    return done(k, "tree_poplar")


def tree_willow():
    """Weeping willow, 11 m high and 13 across: a stout leaning trunk, limbs that arch over, and curtains of thin yellow shoots that hang
    nearly to the ground."""
    k = Tree(37)
    trunk = _stem(k, 2.8, 0.5)
    c, radii = np.array((0.2, 0, 6.9)), np.array((5.6, 5.6, 3.6))
    light = _ellipsoid(k, 620, c, radii, -0.15, 0.35, 0.16)
    k.skeleton = k.grow(trunk, light, 0.40, 3.4, 1.0, 0.12, 0.16)
    r = k.wood(*k.skeleton, 0.40, 0.014, color="#5f5546", flare=1.6, thin="#8a7c42")
    k.roots(0.40, 6, "#5f5546")
    sites, dirs = _thin(k, r, 0.034)
    greens = ("#8a9f45", "#768e3a", "#9cae52", "#6d8536")
    k.foliage(sites, dirs, c, radii, 1300, 0.52, greens, "small", 0.3)
    tips = [i for i in range(len(k.skeleton[0])) if not k.kids[i]]
    pick = k.rnd.permutation(np.r_[tips, tips, tips])[:430]
    for n, i in enumerate(pick):  # the curtains
        p = k.skeleton[0][i] + k.rnd.normal(0, 0.45, 3) * (1, 1, 0.3)
        far = np.hypot(*(p[:2] - c[:2])) / 5.6
        long = min(p[2] - 0.5 - 1.6 * k.rnd.random(), 1.4 + (2.0 + 3.6 * far) * (0.6 + 0.5 * k.rnd.random()))
        if long < 0.8:
            continue
        o = _unit(np.array((p[0] - c[0], p[1] - c[1], 0.0)) + k.rnd.normal(0, 0.3, 3) * (1, 1, 0))
        m = max(4, int(long / 0.42))
        t = np.linspace(0, 1, m)
        path = p + o * (0.55 * np.sin(t * 1.6))[:, None] + np.outer(t**1.25 * long, -UP) + UP * (0.18 * np.sin(np.minimum(1, t * 5) * math.pi))[:, None]
        k.tube(path, 0.009 - 0.006 * t, "#8f8a45", "bark", 3, False)
        tone = 0.72 + 0.4 * min(1, far) * (0.8 + 0.4 * k.rnd.random())
        for j in range(m - 1):
            rank = 0 if n % 3 == 0 else 1 if n % 3 == 1 else 2
            g = k.green(greens, path[j]) * tone * (0.82 + 0.18 * path[j][2] / 9)
            down = _unit(path[j + 1] - path[j])
            a = k.rnd.random() * math.tau
            k.twig(path[j] - down * 0.05, np.cross(down, (math.cos(a), math.sin(a), 0.1)), down, 0.62 * (1.45 if rank == 0 else 1), _hex(g), "small", o + (0, 0, 0.35), rank, 0.62)
    return done(k, "tree_willow")


def conifer():
    """Norway spruce, 17 m: a straight trunk, whorls of boughs that bow under their weight and lift at the tips, needle sprays lying flat on
    them and hanging below, a slender leader."""
    k = Tree(41)
    H, R = 17.0, 3.3
    k.tube(np.column_stack([0.05 * np.sin(np.linspace(0, 4, 14)), 0.05 * np.cos(np.linspace(0, 3, 14)) - 0.05, np.linspace(-0.1, H, 14)]), 0.24 * (1 - np.linspace(0, 1, 14)) ** 0.9 + 0.012, "#5b4638", "bark", 10, False)
    k.roots(0.24, 5, "#5b4638")
    greens = ("#2f4a2c", "#3a5732", "#284028", "#456238")
    z, n = 1.1, 0
    while z < H - 0.35:
        t = z / H
        reach = R * (1 - t) ** 0.92 * (0.94 + 0.12 * math.sin(n * 2.3)) + 0.16
        m = max(5, round(9 - 3.5 * t))
        for i in range(m):
            a = i * math.tau / m + n * 0.77 + k.rnd.normal(0, 0.12)
            d = np.array((math.cos(a), math.sin(a), 0.0))
            side = np.array((-d[1], d[0], 0.0))
            L = reach * (0.82 + 0.3 * k.rnd.random())
            u = np.linspace(0, 1, 7)
            sag = 0.34 * L * (1 - t * 0.9)
            path = np.outer(u * L, d) + UP * (z - sag * np.sin(u * 2.2) * 0.9 + 0.30 * L * u**3 * (0.4 + t))[:, None]
            k.tube(path, np.maximum(0.035 * (1 - t * 0.6) * (1 - u) + 0.006, 0.005), "#5b4638", "bark", 4, False)
            cards = max(3, round(L / 0.21))
            for j in range(cards):
                s = 0.10 + 0.92 * (j + k.rnd.random() * 0.5) / cards
                p = np.array([np.interp(min(s, 1), u, path[:, q]) for q in range(3)])
                g = 1 if j % 2 else -1
                rank = 0 if j % 4 == 0 else 1 if j % 4 == 2 else 2
                w = _unit(d * (0.75 + 0.5 * s) + side * g * (0.95 - 0.6 * s) - UP * (0.12 - 0.25 * s) + k.rnd.normal(0, 0.10, 3))
                size = (0.52 + 0.40 * L / R * (1 - 0.4 * s)) * (1.6 if rank == 0 else 1.15 if rank == 1 else 1.0)
                tone = (0.50 + 0.72 * s**1.3) * (0.85 + 0.25 * t) * (0.88 + 0.24 * k.rnd.random())
                col = k.green(greens, p) * tone
                k.twig(p - w * size * 0.12, UP + k.rnd.normal(0, 0.28, 3), w, size, _hex(col), "needle", d * 0.8 + UP * 0.9, rank, 0.9)
                if j % 3 == 0:  # the sprays that hang under the bough
                    k.twig(p, np.cross(w, -UP) + k.rnd.normal(0, 0.3, 3), _unit(-UP + w * 0.7), size * 0.72, _hex(col * 0.62), "needle", d - UP * 0.1, rank, 0.8)
        z += 0.46 * (1 - 0.45 * t)
        n += 1
    for i in range(9):
        a = i * 2.4
        k.twig((0, 0, H - 0.55 + i * 0.05), (math.cos(a), math.sin(a), 0.2), _unit(np.array((math.cos(a + 1.5) * 0.35, math.sin(a + 1.5) * 0.35, 1.0))), 0.42, "#4f6d3e", "needle", (0, 0, 1), 0)
    return done(k, "conifer")


def conifer_pine():
    """Scots pine, 15 m: a long bare trunk that turns fox-red above, a few crooked boughs, blue-green clouds of needles at different heights."""
    k = Tree(43)
    trunk = _stem(k, 9.5, 0.9, 12, 0.10)
    clouds = ((0.4, 0.2, 13.0, 2.5, 1.35), (-2.3, 0.9, 11.6, 1.9, 0.95), (2.6, -0.8, 11.2, 2.0, 1.0), (0.6, 2.5, 10.7, 1.7, 0.85), (-0.7, -2.5, 10.2, 1.9, 0.9), (-3.0, -1.0, 9.2, 1.4, 0.7), (2.9, 1.7, 9.4, 1.3, 0.65), (1.3, -2.0, 12.3, 1.6, 0.8))
    light = np.vstack([_ellipsoid(k, int(60 * q[3]), q[:3], (q[3], q[3], q[4]), -0.7, 0.2, 0.15) for q in clouds])
    k.skeleton = k.grow(trunk, light, 0.40, 4.2, 0.75, 0.0, 0.20)
    r = k.wood(*k.skeleton, 0.27, 0.013, color="#8d5b3c", flare=1.4, thin="#7a5038")
    k.roots(0.27, 5, "#5b4a3e")
    k.tube(k.skeleton[0][:5] * (1, 1, 1), np.array([0.40, 0.292, 0.272, 0.255, 0.236]), "#5b4a3e", "bark", 14, False)
    greens = ("#4a6a48", "#3e5c42", "#587650", "#476848")
    nodes, _ = k.skeleton
    thin = [i for i in range(1, len(nodes)) if r[i] < 0.032]
    for q in clouds:
        c, rad = np.array(q[:3]), np.array((q[3], q[3], q[4]))
        near = [i for i in thin if np.linalg.norm((nodes[i] - c) / rad) < 1.35]
        if near:
            k.foliage(nodes[near], np.tile(UP, (len(near), 1)), c - UP * q[4] * 0.5, rad * (1, 1, 1.4), int(330 * q[3]), 0.46, greens, "needle", 0.24, deep=0.5)
    return done(k, "conifer_pine")


def bush():
    """A garden shrub (viburnum), 1.7 m: many stems from the ground, dense small leaves to the soil."""
    k = Tree(47)
    c, radii = np.array((0, 0, 0.82)), np.array((1.15, 1.1, 0.95))
    sites, dirs = [], []
    for i in range(26):
        a = i * 2.399963
        d = np.array((math.cos(a), math.sin(a), 0)) * (0.25 + 0.75 * (i / 26) ** 0.6)
        e = c + d * radii * 0.82 + UP * (0.6 * (1 - np.linalg.norm(d)) + 0.1 * k.rnd.normal())
        p = k.limb((d[0] * 0.16, d[1] * 0.16, 0), e, 0.018, 0.006, "#5d5042", 0.07, 6, 4)
        for q in range(2, 6):
            for _ in range(5):
                s = p[q] + np.clip(k.rnd.normal(0, 0.2, 3), -0.26, 0.26)
                if s[2] > 0.08:
                    sites.append(s)
                    dirs.append(s - (0, 0, 0.3))
    k.foliage(np.array(sites), np.array(dirs), c, radii, 1500, 0.26, ("#4f6f30", "#41602a", "#638239", "#57772f"), "small", 0.12)
    return k.finish("bush", hollow=0.4, reach=0.6, rays=10, ground=True)


def spooky_tree():
    """A dead oak, 8 m: a twisted trunk with a hollow, clawed bare branches, a few last leaves."""
    k = Tree(53)
    z = np.linspace(0, 3.0, 9)
    trunk = np.column_stack([0.34 * np.sin(z * 1.35), 0.26 * np.cos(z * 1.7) - 0.26, z])
    light = _ellipsoid(k, 300, (0.5, 0, 5.4), (3.6, 3.0, 2.8), -0.6, 0.5, 0.35)
    k.skeleton = k.grow(trunk, light, 0.30, 3.6, 0.62, -0.05, 0.42)
    k.wood(*k.skeleton, 0.42, 0.012, 2.2, "#463b33", 1.9, "#3a312b")
    k.roots(0.46, 8, "#463b33")
    k.lathe([(-0.10, 0.0), (-0.03, 0.10), (0.02, 0.17), (0.06, 0.20), (0.02, 0.24), (-0.10, 0.27)][::-1], (0.36, -0.42, 1.75), "#1b1512", "bark", "Y", 14)
    tips = [i for i in range(len(k.skeleton[0])) if not k.kids[i]]
    for i in k.rnd.permutation(tips)[:46]:
        p = k.skeleton[0][i]
        k.twig(p, k.rnd.normal(0, 1, 3), -UP + k.rnd.normal(0, 0.4, 3), 0.26, ("#8a5a2c", "#6e4526", "#9c6a30")[i % 3], "small", (0, 0, 1), i % 3)
    return done(k, "spooky_tree")


MODELS = {f.__name__: f for f in (tree, tree_oak, tree_linden, tree_birch, tree_poplar, tree_willow, conifer, conifer_pine, bush, spooky_tree)}

if __name__ == "__main__":
    raise SystemExit(run(MODELS))
