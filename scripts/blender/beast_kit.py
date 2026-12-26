"""Living bodies (headless Blender): what an elephant, a whale and a reef have in common, on top of `sculpt_kit` and of the `Fay` kit.

- `cells(P, k, seed)`: distances to the two nearest seeds of a Voronoi pattern and the number of the nearest one. Patches of a giraffe, scutes of a
  turtle, billows of a cloud, pores of a coral all come from it: they close all round a body, without a seam.
- `Beast.body(field, lo, hi, step, tone)`: a body meshed twice, fine beside the visitor (rank 2), plain for the distance (rank 3): the light
  version has the same field, so the same outline and the same swim.
- `Beast.eye` (a wet ball between two lids; `eye_on` sets it in the skin), `Beast.ear`, `Beast.locks` (hair in tapered strands), `Beast.fin` (a thin sheet with rays).

Metres, Z up, nose toward +X: the vertex shader bends swimmers along x (`SWIM_BODY` in polished-materials.ts).
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from build_enchanted import Fay, mixed, unit  # noqa: E402
from real_kit import srgb  # noqa: E402
from sculpt_kit import evaluate, smooth_path  # noqa: E402

TAU, UP = math.tau, np.array((0.0, 0.0, 1.0))


def cells(P, k: float, seed: float = 0.0, stretch=(1, 1, 1), loose: float = 0.9):
    """(nearest, second nearest) distance in cells one metre / `k` wide, and a number 0..1 that belongs to the nearest seed."""
    q = np.asarray(P, float) * k * np.asarray(stretch, float) + seed * 7.31
    base = np.floor(q)
    a = np.full(len(q), 9.0)
    b, who = a.copy(), np.zeros(len(q))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for l in (-1, 0, 1):
                c = base + (i, j, l)
                h = np.modf(np.abs(np.sin(c @ np.array([[127.1, 269.5, 113.5], [311.7, 183.3, 271.9], [74.7, 246.1, 124.6]]) + seed)) * 43758.5453)[0]
                d = np.linalg.norm(c + 0.5 + (h - 0.5) * loose - q, axis=1)
                near = d < a
                b = np.where(near, a, np.minimum(b, d))
                who = np.where(near, h[:, 0], who)
                a = np.where(near, d, a)
    return a, b, who


def fbm(P, k: float, seed: float = 0.0, octaves: int = 3):
    """Soft uneven noise in space, about -1..1, `k` waves a metre for the largest."""
    P = np.asarray(P, float)
    out, amp, total = np.zeros(len(P)), 1.0, 0.0
    for o in range(octaves):
        q = P * k * 2.03**o + seed * 3.7 + o * 11.3
        i = np.floor(q)
        f = q - i
        f = f * f * (3 - 2 * f)
        v = np.zeros(len(P))
        for x in (0, 1):
            for y in (0, 1):
                for z in (0, 1):
                    h = np.modf(np.abs(np.sin((i + (x, y, z)) @ np.array((12.9898, 78.233, 37.719)))) * 43758.5453)[0]
                    v += h * np.where(x, f[:, 0], 1 - f[:, 0]) * np.where(y, f[:, 1], 1 - f[:, 1]) * np.where(z, f[:, 2], 1 - f[:, 2])
        out += amp * (v * 2 - 1)
        total += amp
        amp *= 0.5
    return out / total


def barrel(P, stations, round_: float = 2.0):
    """A trunk along x through (x, back, belly, half width) sections: the height of its back, of its belly, how wide it is between."""
    q = np.asarray(stations, float)
    q = q[np.argsort(q[:, 0])]
    s = smooth_path(q, 8)
    x = np.clip(P[:, 0], s[0, 0], s[-1, 0])
    top, low, half = (np.interp(x, s[:, 0], s[:, i]) for i in (1, 2, 3))
    mid, high = (top + low) / 2, np.maximum((top - low) / 2, 1e-3)
    half = np.maximum(half, 1e-3)
    r = (np.abs((P[:, 2] - mid) / high) ** round_ + np.abs(P[:, 1] / half) ** round_ + 1e-12) ** (1 / round_)
    small = np.minimum(high, half)
    d = (r - 1) * np.where(r > 1, small, small * 0.9)
    over = np.abs(P[:, 0] - x)
    return np.where(over > 0, np.hypot(np.maximum(d, 0), over), d)


def within(P, lo, hi, field, margin: float = 0.3):
    """`field(points)` only where it matters: inside the box and `margin` round it. Farther points get their distance to the box, which is all a union needs."""
    P = np.asarray(P, float)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    away = np.linalg.norm(np.maximum(np.maximum(lo - P, P - hi), 0), axis=1)
    pick = away < margin
    out = away + 1e-3
    if pick.any():
        out[pick] = field(P[pick])
    return out


def limb_at(P, pts, n: int = 9, flat: float = 1.0, margin: float = 0.3):
    """The distance of `limb` alone, worked out near the limb only."""
    q = np.asarray(pts, float)
    r = q[:, 3].max() * 1.2
    return within(P, q[:, :3].min(0) - r, q[:, :3].max(0) + r, lambda p: limb(p, pts, n, flat)[0], margin)


def limb(P, pts, n: int = 9, flat: float = 1.0):
    """`chain` that also says how far along the limb each point is (metres from its root); `flat` < 1 thins it across y."""
    q = smooth_path(pts, n)
    P = np.asarray(P, float)
    d, s, run = np.full(len(P), 1e9), np.zeros(len(P)), 0.0
    for a, b in zip(q[:-1], q[1:]):
        ab = b[:3] - a[:3]
        long = np.linalg.norm(ab)
        t = ((P - a[:3]) @ ab) / (ab @ ab + 1e-12)
        g = P - a[:3] - t[:, None] * ab
        k = float(np.clip((a[3] - b[3]) / max(long, 1e-9), -0.9, 0.9))  # a limb that thins: the nearest ball stands back toward its thick end, else it shows rings
        t = np.clip(t - np.linalg.norm(g, axis=1) * k / math.sqrt(1 - k * k) / max(long, 1e-9), 0, 1)
        g = P - a[:3] - t[:, None] * ab
        g[:, 1] /= flat
        e = np.linalg.norm(g, axis=1) - (a[3] + (b[3] - a[3]) * t)
        near = e < d
        d, s = np.where(near, e, d), np.where(near, run + t * long, s)
        run += long
    return d * min(flat, 1.0), s


def folded(P):
    """The same point on the left side: a body drawn once for both."""
    return np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]])


def turned(P, at, x=0.0, y=0.0, z=0.0):
    """Points in the frame of a part that stands at `at`, turned by these degrees."""
    q = np.asarray(P, float) - np.asarray(at, float)
    for ax, deg in ((2, z), (1, y), (0, x)):
        if deg:
            c, s = math.cos(math.radians(-deg)), math.sin(math.radians(-deg))
            i, j = [(1, 2), (2, 0), (0, 1)][ax]
            q = q.copy()
            q[:, i], q[:, j] = q[:, i] * c - q[:, j] * s, q[:, i] * s + q[:, j] * c
    return q


def paint(*pairs):
    """`paint(base, (colour, share), ...)`: colours laid one on the other, each by its share 0..1 (n,)."""
    base, *rest = pairs
    out = None
    for color, share in rest:
        w = np.clip(np.asarray(share, float), 0, 1)[:, None]
        if out is None:
            out = np.tile(srgb(base), (len(w), 1)) if isinstance(base, str) else np.asarray(base)
        out = out * (1 - w) + (srgb(color) if isinstance(color, str) else np.asarray(color)) * w
    return out


class Beast(Fay):
    def body(self, field, lo, hi, step, tone, matter="skin", far: float = 4.0, keep: float = 1.0, plain=None, far_keep: float = 0.6, head=None) -> None:
        """`field` in full (rank 2), and `far` times coarser for the middle distance and beyond (rank 3); `plain`: a simpler field for the far one.
        `head`: (axis, place, step): beyond that place along the axis the mesh is finer (a face needs half the step of a flank)."""
        cut = ("#808080", matter)
        parts = [(lo, hi, step)]
        if head:
            axis, at, fine = head
            low, high = np.array(lo, float), np.array(hi, float)
            low[axis], high[axis] = at - fine, at
            parts = [(lo, high, step), (low, hi, fine)]
        for lo_, hi_, step_ in parts:
            self.put(self.solid(field, lo_, hi_, step_, keep), "#808080", matter, cut, rank=2, tint=tone, tol=9)
        self.put(self.solid(plain or field, lo, hi, step * far, far_keep), "#808080", matter, cut, rank=3, tint=tone, tol=9)

    def eye_on(self, field, inside, way, r: float, *args, sunk: float = 0.45, **more) -> None:
        """`eye` set in the skin of `field`, seen from a point inside the head."""
        inside, way = np.asarray(inside, float), unit(way)
        far = np.linspace(0, 0.5, 600)
        out = np.argmax(evaluate(field, inside + way * far[:, None]) > 0)
        self.eye(inside + way * (far[out] - r * sunk), way, r, *args, **more)

    def eye(self, at, way, r: float, iris=("#8a5a24", "#3a2210"), pupil=0.5, slit=1.0, white="#1a120c", lid="#4a4038", lids: float = 1.0, up=UP, sharp: float = 0.72, matter="paint") -> None:
        """A wet ball looking along `way`; `pupil`: its share of the iris, `slit` < 1 narrows it across, > 1 flattens it; `sharp`: where the iris ends."""
        way = unit(way)
        e1 = unit(np.cross(up, way))
        e2 = np.cross(way, e1)
        nt, na = (7, 12) if self.coarse else (22, 32)
        T, A = np.meshgrid(np.linspace(0.001, 1.75, nt), np.linspace(0, TAU, na, endpoint=False), indexing="ij")
        d = way * np.cos(T)[..., None] + e1 * (np.sin(T) * np.cos(A))[..., None] + e2 * (np.sin(T) * np.sin(A))[..., None]
        px, py = np.sin(T) * np.cos(A), np.sin(T) * np.sin(A)
        rr = np.hypot(px / max(slit, 1e-3), py) if slit <= 1 else np.hypot(px, py * slit)
        side = np.where(T > 1.4, 2.0, np.sin(T))
        c = mixed(iris[0], iris[1], np.clip(side / sharp, 0, 1) ** 1.6 + 0.12 * np.sin(A * 21))
        c = np.where((side > sharp)[..., None], srgb(white), c)
        c = np.where((rr < pupil * sharp)[..., None], srgb("#060504"), c)
        V = np.asarray(at, float) + d * r
        flip = np.dot(np.cross(V[4, 0] - V[3, 0], V[3, 1] - V[3, 0]), d[3, 0]) < 0
        self.grid(V[:, ::-1] if flip else V, c[:, ::-1] if flip else c, matter)
        if lids:  # two shells round the ball that leave an almond open
            nb, ne = (7, 3) if self.coarse else (21, 7)
            for s, open_, end in ((1, 0.60, 1.5), (-1, 0.42, 1.4)):
                e, b = np.meshgrid(np.linspace(0, 1, ne), np.linspace(-1.4, 1.4, nb), indexing="ij")
                start = open_ * lids * np.clip(np.cos(b * 1.22), 0, 1) ** 0.8
                e = start + (end - start) * e
                R = r * (1.05 + 0.10 * np.sin(np.clip((e - start) / 0.5, 0, 1) * math.pi))
                d = way * (np.cos(e) * np.cos(b))[..., None] + e1 * (np.cos(e) * np.sin(b))[..., None] + e2 * (s * np.sin(e))[..., None]
                V = np.asarray(at, float) + d * R[..., None]
                m = nb // 2
                flip = np.dot(np.cross(V[1, m] - V[0, m], V[0, m + 1] - V[0, m]), d[0, m]) < 0
                c = np.broadcast_to(srgb(lid), V.shape) * np.where(e - start < 0.10, 0.45, 1.0)[..., None]
                self.grid(V[:, ::-1] if flip else V, c[:, ::-1] if flip else c, "skin", False)

    def ear(self, at, way, out, long, wide, color, inside, cup: float = 0.35, tip: float = 0.5, thick: float = 0.012, edge=None, matter="fur", fold: float = 0.5) -> None:
        """A cupped ear: rises along `way`, its hollow looks along `out`; `tip` 0 pointed .. 1 round; `fold`: how much its foot is rolled."""
        way = unit(way)
        out = unit(np.asarray(out, float) - way * np.dot(out, way))
        side = np.cross(way, out)
        nt, nu = (6, 7) if self.coarse else (18, 19)
        t, u = np.meshgrid(np.linspace(0, 1, nt), np.linspace(-1, 1, nu), indexing="ij")
        w = wide / 2 * np.clip(np.sin(np.clip(0.18 + 0.82 * t, 0, 1) * math.pi) ** (0.5 + 0.5 * (1 - tip)), 0.03, 1) * (1 - fold * (1 - t) ** 2 * 0.6)
        deep = cup * w * (1 - u * u) + fold * wide * 0.10 * (1 - t) * (1 - u * u)
        mid = np.asarray(at, float) + way * (t * long)[..., None] + side * (u * w)[..., None]
        back, front = mid - out * deep[..., None], mid - out * (deep - thick * (1 - 0.7 * np.abs(u)))[..., None]
        rim = np.clip(np.maximum(np.abs(u), t) ** 6, 0, 1)
        a, b = mixed(color, edge or color, rim), mixed(inside, edge or color, rim)
        b = b * (0.55 + 0.45 * np.clip(t * 1.6, 0, 1))[..., None]
        for V, c in ((back, a), (front[:, ::-1], b[:, ::-1])):
            n = np.cross(V[1, nu // 2 + 1] - V[1, nu // 2], V[2, nu // 2] - V[1, nu // 2])
            want = -out if V is back else out
            flip = np.dot(n, want) < 0
            self.grid(V[:, ::-1] if flip else V, c[:, ::-1] if flip else c, matter, False)

    def locks(self, roots, ways, long, wide, colors, droop: float = 0.4, curl: float = 0.15, rows: int = 5, matter="fur", keep: float = 0.14, flat: float = 0.35, out=None) -> None:
        """Hair in tapered strands: one at each root, along its way, falling by its weight. `out`: normals of the skin (light falls on them as on it).
        A share `keep` of them, wider, is drawn from afar."""
        roots, ways = np.asarray(roots, float), unit(ways)
        n = len(roots)
        long, wide = np.broadcast_to(long, (n,)), np.broadcast_to(wide, (n,))
        rgb = np.array([srgb(c) for c in colors])
        out = ways if out is None else unit(out)
        t = np.linspace(0, 1, rows)
        for part, share, fat, rank in ((np.arange(n), 1.0, 1.0, 2), (np.arange(0, n, max(1, int(1 / keep))), keep, 2.4, 3)):
            m = len(part)
            r0, w0, L, W = roots[part], ways[part], long[part], wide[part] * fat
            dice = np.random.default_rng(3)
            bend = dice.normal(0, curl, (m, 3))
            spine = r0[:, None] + L[:, None, None] * (w0[:, None] * t[None, :, None] + bend[:, None] * (t**2)[None, :, None] - UP * droop * (t**2)[None, :, None])
            side = unit(np.cross(w0 + 1e-4, out[part] + bend))
            nrm = unit(np.cross(side, w0))
            nrm = np.where((np.einsum("ij,ij->i", nrm, out[part]) < 0)[:, None], -nrm, nrm)
            w = W[:, None] * (np.sin(np.clip(0.25 + 0.75 * t, 0, 1) * math.pi) ** 0.7 + 0.02)[None]
            left, right = spine - side[:, None] * w[..., None] / 2, spine + side[:, None] * w[..., None] / 2
            top = spine + nrm[:, None] * w[..., None] * flat
            V = np.stack([left, top, right], 2).reshape(m, rows * 3, 3)
            f = []
            for i in range(rows - 1):
                a = i * 3
                f += [(a, a + 1, a + 4), (a, a + 4, a + 3), (a + 1, a + 2, a + 5), (a + 1, a + 5, a + 4)]
            f = np.array(f)
            v0 = V[0]
            if np.dot(np.cross(v0[1] - v0[0], v0[4] - v0[0]), nrm[0]) < 0:
                f = f[:, ::-1]
            F = (f[None] + np.arange(m)[:, None, None] * rows * 3).reshape(-1, 3)
            N = unit(out[part][:, None] * 0.8 + nrm[:, None] * 0.3 + np.stack([-side * 0.45, side * 0, side * 0.45], 1).repeat(1, 0)[:, None].repeat(rows, 1).reshape(m, rows * 3, 3))
            c = rgb[dice.integers(0, len(rgb), m)] * dice.uniform(0.78, 1.18, (m, 1))
            shade = (0.62 + 0.45 * t)[None, :, None, None] * np.array((0.82, 1.08, 0.82))[None, None, :, None]
            self.add(V.reshape(-1, 3), F, "#ffffff", matter, N.reshape(-1, 3), rank=rank)
            self.c[-1] = np.clip(np.broadcast_to(c[:, None, None] * shade, (m, rows, 3, 3)).reshape(-1, 3), 0, 1)

    def sheet(self, V, color, thick, matter="skin", rank=None) -> None:
        """A thin leaf through `V` (rows, points, 3) with two faces and a rim; `thick`: a number or (rows, points)."""
        V = np.asarray(V, float)
        n = unit(np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1)))
        h = np.broadcast_to(np.asarray(thick, float), V.shape[:2])[..., None] / 2
        a, b = V + n * h, V - n * h
        c = np.broadcast_to(srgb(color), V.shape) if isinstance(color, str) else np.asarray(color)
        self.grid(a, c, matter, False, rank=rank)
        self.grid(b[:, ::-1], c[:, ::-1], matter, False, rank=rank)
        ring = lambda q: np.concatenate([q[0, :-1], q[:-1, -1], q[-1, :0:-1], q[:0:-1, 0]])
        self.grid(np.stack([ring(b), ring(a)]), np.stack([ring(c)] * 2) * 0.92, matter, True, rank=rank)

    def fin(self, root, tip, color, thick: float, rays: int = 0, wave: float = 0.0, rows: int = 14, cols: int = 24, bow=(0, 0, 0), matter="skin", edge=None, notch: float = 0.0, rank=None) -> None:
        """A fin between two lines of points: `root` on the body and `tip` its free edge, both drawn from front to back. `rays`: ribs in it."""
        rows, cols = (5, 7) if self.coarse else (rows, cols)
        def line(q, m):
            q = smooth_path(q, 8)
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
            return np.stack([np.interp(np.linspace(0, s[-1], m), s, q[:, i]) for i in range(3)], -1)
        a, b = line(root, cols), line(tip, cols)
        t, u = np.linspace(0, 1, rows)[:, None], np.linspace(0, 1, cols)[None]
        out = t * (1 - notch * np.abs(np.sin(u * math.pi * max(rays, 1))) * t**3)
        V = a[None] * (1 - out)[..., None] + b[None] * out[..., None] + np.asarray(bow, float) * (np.sin(t * math.pi * 0.8) * np.ones_like(u))[..., None]
        n = unit(np.cross(b.mean(0) - a.mean(0), a[-1] - a[0]))
        ray = 0.5 + 0.5 * np.cos(u * TAU * rays) if rays else np.ones_like(u)
        V = V + n * (wave * np.sin(u * TAU * 1.6 + t * 2.0) * t**1.5)[..., None]
        h = thick * (1 - 0.86 * t**0.8) * np.clip(np.sin(np.clip(u * 0.94 + 0.05, 0, 1) * math.pi) ** 0.5, 0.12, 1) * (0.7 + 0.5 * ray)
        c = mixed(color, edge or color, t**2 * np.ones_like(u)) * (0.80 + 0.26 * ray)[..., None]
        self.sheet(V, c, h, matter, rank)
