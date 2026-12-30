"""Sculpted shells and bodies (headless Blender): a shape written as a signed distance, meshed, then really cut.

`Kit.skin` lays a sheet on one surface; a car, an aeroplane or an animal has no single surface. Here:
- `Sculpt.solid(field, lo, hi, step)` meshes a field `P (n, 3) -> distance (n,)` (negative inside), puts every vertex exactly on it and
  removes the triangles the flat places do not need. The light still follows the field: a face of twenty centimetres shades as a curve.
- `outline(points)` turns a drawing seen from the side, the front or above into a field; `smax` crosses three of them (that is how a car
  body is drawn: side view, plan, section), `smin` joins volumes with a fillet (that is how an animal is made).
- `Sculpt.front/back/side/top(solid)` are surfaces for `Kit.skin`, `Kit.window`, `Kit.rim`: the drawing is thrown on the solid.
- `slab(surface, loop, up, down)` is a cutter that follows the surface: windows, lamp pockets, 5 mm gaps between panels.
- `Solid.cut(cutters)` / `Solid.piece(cutter)` are booleans; `Sculpt.put` paints the outside one matter, what the knife opened another.

Metres, Z up, nose toward +X, like the other kits.
"""

from __future__ import annotations

import math

import bpy  # noqa: I001  (bpy before mathutils)
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from real_kit import MATTER, Kit, grown, smooth_path
from town_kit import Town


# -- fields ------------------------------------------------------------------------------------------------------------
def smin(a, b, k):
    """Union with a fillet `k` wide."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def ell(P, c, r):
    q = (P - np.asarray(c, float)) / np.asarray(r, float)
    k0 = np.sqrt((q * q).sum(1)) + 1e-9
    k1 = np.sqrt(((q / np.asarray(r, float)) ** 2).sum(1)) + 1e-9
    return k0 * (k0 - 1) / k1


def cone(P, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab + 1e-12), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def chain(P, pts, n: int = 5):
    """A limb through (x, y, z, r) points, smoothed: no beads."""
    q = smooth_path(pts, n)
    d = np.full(len(P), 1e9)
    for a, b in zip(q[:-1], q[1:]):
        d = np.minimum(d, cone(P, a[:3], b[:3], max(a[3], 1e-4), max(b[3], 1e-4)))
    return d


def slab_box(P, lo, hi, r=0.0):
    lo, hi = np.asarray(lo, float) + r, np.asarray(hi, float) - r
    q = np.maximum(lo - P, P - hi)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def outline(points, smooth: int = 0, cell: float = 0.012, margin: float = 0.6):
    """The field of a closed drawing (n, 2): negative inside. `smooth` > 0: a spline through the points."""
    from scipy.ndimage import map_coordinates, spline_filter
    p = np.asarray(points, float)
    if smooth:
        p = smooth_path(np.vstack([p[-2:], p, p[:2]]), smooth)[2 * smooth : (len(p) + 2) * smooth]
    lo, hi = p.min(0) - margin, p.max(0) + margin
    nx, ny = (np.ceil((hi - lo) / cell).astype(int) + 1).tolist()
    gx, gy = np.meshgrid(lo[0] + np.arange(nx) * cell, lo[1] + np.arange(ny) * cell, indexing="ij")
    q = np.column_stack([gx.ravel(), gy.ravel()])
    a, b = p, np.roll(p, -1, 0)
    e = b - a
    ee = np.maximum((e * e).sum(1), 1e-12)
    best, side = np.full(len(q), 1e9), np.zeros(len(q), bool)
    for i in range(len(a)):
        w = q - a[i]
        t = np.clip((w @ e[i]) / ee[i], 0, 1)
        best = np.minimum(best, ((w - t[:, None] * e[i]) ** 2).sum(1))
        up = (a[i][1] > q[:, 1]) != (b[i][1] > q[:, 1])
        if e[i][1]:
            side ^= up & (q[:, 0] < e[i][0] * (q[:, 1] - a[i][1]) / e[i][1] + a[i][0])
    d = spline_filter(np.where(side, -1, 1) * np.sqrt(best).astype(np.float64), order=3).reshape(nx, ny)

    def field(u, v):
        c = np.vstack([(np.asarray(u) - lo[0]) / cell, (np.asarray(v) - lo[1]) / cell])
        inside_c = np.vstack([np.clip(c[0], 0, nx - 1), np.clip(c[1], 0, ny - 1)])
        return map_coordinates(d, inside_c, order=3, prefilter=False) + np.linalg.norm(c - inside_c, axis=0) * cell

    return field


def evaluate(field, P, n: int = 400000):
    return np.concatenate([field(P[i : i + n]) for i in range(0, len(P), n)]) if len(P) else np.zeros(0)


def gradient(field, P, h: float = 0.002):
    g = np.stack([evaluate(field, P + e) - evaluate(field, P - e) for e in np.eye(3) * h], 1)
    return g / np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]


# -- meshes ------------------------------------------------------------------------------------------------------------
def _object(v, f, name="m"):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(v).tolist(), [], [list(map(int, t)) for t in f])
    mesh.validate()
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def _read(o):
    """Vertices and triangles of the evaluated object."""
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    m.calc_loop_triangles()
    v, t = np.zeros(len(m.vertices) * 3), np.zeros(len(m.loop_triangles) * 3, int)
    m.vertices.foreach_get("co", v)
    m.loop_triangles.foreach_get("vertices", t)
    e.to_mesh_clear()
    return v.reshape(-1, 3), t.reshape(-1, 3)


def _drop(*objects):
    for o in objects:
        m = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(m)


def _boolean(a, cutters, how):
    A, tools = _object(*a), [_object(*c) for c in cutters]
    for B in tools:
        mod = A.modifiers.new("b", "BOOLEAN")
        mod.operation, mod.object, mod.solver = how, B, "MANIFOLD"
    out = _read(A)
    if not len(out[1]):  # (the quick solver refuses a mesh that is not closed)
        for mod in A.modifiers:
            mod.solver = "EXACT"
        out = _read(A)
    _drop(A, *tools)
    return out


class Solid:
    def __init__(self, v, f, field) -> None:
        self.v, self.f, self.field = v, f, field

    def cut(self, *cutters):
        return Solid(*_boolean((self.v, self.f), cutters, "DIFFERENCE"), self.field)

    def piece(self, cutter):
        return Solid(*_boolean((self.v, self.f), [cutter], "INTERSECT"), self.field)

    def split(self, cutter):
        """(what the cutter holds, the rest)"""
        return self.piece(cutter), self.cut(cutter)


def prism(loop, axis: str, a: float, b: float):
    """A closed drawing pushed along an axis: "y" (drawn in x, z), "x" (drawn in y, z), "z" (drawn in x, y)."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    loop = np.asarray(loop, float)
    n = len(loop)
    if (loop[:, 0] * np.roll(loop[:, 1], -1) - np.roll(loop[:, 0], -1) * loop[:, 1]).sum() < 0:
        loop = loop[::-1]
    tri = delaunay_2d_cdt([Vector(p) for p in loop], [], [list(range(n))], 1, 1e-9)[2]
    put = {"y": lambda q, w: np.column_stack([q[:, 0], np.full(n, w), q[:, 1]]), "x": lambda q, w: np.column_stack([np.full(n, w), q]), "z": lambda q, w: np.column_stack([q, np.full(n, w)])}[axis]
    lo, hi = min(a, b), max(a, b)
    v = np.vstack([put(loop, lo), put(loop, hi)])
    f = [t[::-1] for t in map(list, tri)] + [[i + n for i in t] for t in tri] + [t for i in range(n) for t in ([i, (i + 1) % n, (i + 1) % n + n], [i, (i + 1) % n + n, i + n])]
    return v, [t[::-1] for t in f] if axis == "y" else f


def drum(centre, r: float, half: float, axis: str = "y", seg: int = 72):
    """A cylinder cutter: a wheel arch, a port hole."""
    a = np.arange(seg) * math.tau / seg
    c = np.asarray(centre, float)
    i, j, k = {"y": (0, 2, 1), "x": (1, 2, 0), "z": (0, 1, 2)}[axis]
    return prism(np.column_stack([c[i] + np.cos(a) * r, c[j] + np.sin(a) * r]), axis, c[k] - half, c[k] + half)


def ribbon_loop(path, w: float):
    """The closed drawing of a line `w` wide."""
    p = np.asarray(path, float)
    t = np.gradient(p, axis=0)
    n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    return np.vstack([p - n * w / 2, (p + n * w / 2)[::-1]])


def resample(loop, step: float, closed: bool = True):
    p = np.asarray(loop, float)
    q = np.vstack([p, p[:1]]) if closed else p
    out = []
    for a, b in zip(q[:-1], q[1:]):
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out.extend(a + (b - a) * t for t in np.arange(k) / k)
    return np.array(out if closed else [*out, q[-1]])


class Sculpt(Town):
    glaze = Kit.window  # a pane in its rubber joint, set back in the hole of any surface

    # -- solids ----------------------------------------------------------------------------------------------------------
    @staticmethod
    def solid(field, lo, hi, step: float = 0.02, keep: float = 1.0, loose=None) -> Solid:
        """The field as a closed mesh; `keep`: share of the triangles left by the clean-up of the flat places;
        `loose(P)`: how freely each vertex may go, 0..1 (the hidden side of a shell first)."""
        from skimage.measure import marching_cubes
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        coarse = step * 6  # only the cells next to the surface are read finely
        n = np.ceil((hi - lo) / coarse).astype(int)
        fine = n * 6 + 1
        cen = np.stack(np.meshgrid(*[lo[i] + coarse * (np.arange(n[i]) + 0.5) for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
        dc = evaluate(field, cen)
        vol = np.repeat(np.repeat(np.repeat(dc.reshape(n), 6, 0), 6, 1), 6, 2).astype(np.float32)
        vol = np.pad(vol, ((0, 1),) * 3, mode="edge")
        near = np.argwhere(np.abs(dc.reshape(n)) < coarse * 1.7)
        loc = np.stack(np.meshgrid(*[np.arange(7)] * 3, indexing="ij"), -1).reshape(-1, 3)
        for part in np.array_split(near, max(1, len(near) // 1000)):
            idx = part[:, None] * 6 + loc[None]
            vol[idx[..., 0], idx[..., 1], idx[..., 2]] = evaluate(field, (lo + idx * step).reshape(-1, 3)).reshape(len(part), -1)
        vol[[0, -1]] = np.maximum(vol[[0, -1]], 1e-3)
        vol[:, [0, -1]] = np.maximum(vol[:, [0, -1]], 1e-3)
        vol[:, :, [0, -1]] = np.maximum(vol[:, :, [0, -1]], 1e-3)
        v, f, *_ = marching_cubes(vol, 0.0)
        v = v * step + lo
        f = f[:, ::-1]
        for _ in range(3):
            v = v - gradient(field, v) * np.clip(evaluate(field, v), -step, step)[:, None] * 0.9
        p = v[f]
        if (np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2]))).sum() < 0:
            f = f[:, ::-1]
        if keep < 1:
            o = _object(v, f)
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = keep
            if loose is not None:
                g = o.vertex_groups.new(name="loose")
                for i, w in enumerate(np.clip(loose(v), 0, 1)):
                    g.add([i], float(w), "REPLACE")
                m.vertex_group = "loose"
            v, f = _read(o)
            _drop(o)
            v = v - gradient(field, v) * np.clip(evaluate(field, v), -step, step)[:, None]
        return Solid(v, f, field)

    def put(self, s: Solid, color, matter="paint", cut=("#141517", "rubber"), tol: float = 0.0015, rank=None, tint=None, vary: float = 0.0) -> None:
        """The solid in the model: its own surface in `color`, what the knife opened in `cut`. `tint(P, N) -> (n, 3)` linear colours."""
        p = s.v[s.f]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        mid = p.mean(1)
        own = np.abs(evaluate(s.field, s.v))[s.f].max(1) < tol
        own &= np.einsum("ij,ij->i", n, gradient(s.field, mid)) > 0.4
        if tol >= 1:  # nothing was cut: a steep fold is skin like the rest
            own[:] = True
        for pick, col, mat, skin in ((own, color, matter, True), (~own, *cut, False)):
            if not pick.any():
                continue
            used, back = np.unique(s.f[pick], return_inverse=True)
            v = s.v[used]
            g = gradient(s.field, v) if skin else None
            self.add(v, back.reshape(-1, 3), col, mat, g, vary if skin else 0.0, rank=rank)
            if skin and tint is not None:
                self.c[-1] = np.clip(tint(v, g), 0, 1)

    def stand_in(self, field, lo, hi, step: float = 0.06, keep: float = 0.4, reach: float = 0.12) -> None:
        """What is drawn from afar in place of all that is in the model so far: the plain closed volume of `field`, each of its faces in the
        colour and the matter of the part next to it (panes turn to dark paint). Call it last, before `finish`."""
        s = self.solid(field, lo, hi, step, keep)
        v0, f0 = np.vstack(self.v), np.vstack(self.f)
        c0, m0 = np.vstack(self.c), np.concatenate(self.m)
        self.k = [2 if k is None or k == 0 or k == 1 else k for k in self.k]
        tree = BVHTree.FromPolygons(v0.tolist(), f0.tolist())
        mid = s.v[s.f].mean(1)
        n = gradient(field, mid)
        col, mat = np.zeros((len(mid), 3)), np.zeros(len(mid))
        for i, (p, d) in enumerate(zip(mid, n)):
            hit = tree.ray_cast(Vector(p + d * reach), Vector(-d), reach * 2.2)
            j = hit[2] if hit[2] is not None else tree.find_nearest(Vector(p))[2]
            col[i], mat[i] = c0[f0[j]].mean(0), m0[f0[j][0]]
        mat[mat == MATTER["glass"]] = MATTER["paint"]
        smooth = gradient(field, s.v)
        shade = 0.80 + 0.20 * np.clip((mid[:, 2] - lo[2]) / max(hi[2] - lo[2], 1e-6) * 2.5, 0, 1)
        flat = s.f.ravel()
        self.add(s.v[flat], np.arange(len(flat)).reshape(-1, 3), "#ffffff", "paint", smooth[flat], rank=3)
        self.c[-1] = np.repeat(np.clip(col * shade[:, None], 0, 1), 3, 0)
        self.m[-1] = np.repeat(mat, 3)

    # -- drawings thrown on a solid ------------------------------------------------------------------------------------
    @staticmethod
    def thrown(field, way, start: float, end: float, steps: int = 72):
        """Surface for the kit: "side" (x, z) on the -Y side, "front" (y, z) at +X, "back" (-y, z) at -X, "top" (x, y), "belly" (x, -y).
        `way` can also be a function (points (n, 2), distances) -> places, for a sheet that leans. The first place met from `start` towards `end`:
        a search that ends too soon leaves its points hanging in the air."""
        make = way if callable(way) else {"side": lambda p, w: np.column_stack([p[:, 0], w, p[:, 1]]), "front": lambda p, w: np.column_stack([w, p[:, 0], p[:, 1]]), "back": lambda p, w: np.column_stack([w, -p[:, 0], p[:, 1]]), "top": lambda p, w: np.column_stack([p[:, 0], p[:, 1], w]), "belly": lambda p, w: np.column_stack([p[:, 0], -p[:, 1], w])}[way]
        ws = np.linspace(start, end, steps)

        def surface(p):
            p = np.atleast_2d(np.asarray(p, float))
            d = evaluate(field, np.vstack([make(p, np.full(len(p), w)) for w in ws])).reshape(steps, -1).T
            hit = d < 0
            k = np.where(hit.any(1), hit.argmax(1), np.abs(d).argmin(1))
            a, b = ws[np.maximum(k - 1, 0)], ws[k]
            for _ in range(22):
                m = (a + b) / 2
                inn = evaluate(field, make(p, m)) < 0
                a, b = np.where(inn, a, m), np.where(inn, m, b)
            return make(p, (a + b) / 2)

        surface.field = field
        return surface

    @staticmethod
    def normal_of(surface, p):
        """Of a solid: from its field; of any other surface: from its two directions."""
        return gradient(surface.field, surface(p)) if hasattr(surface, "field") else Kit.normal_of(surface, p)

    def slab(self, surface, loop, up: float = 0.03, down: float = 0.05, step: float = 0.06, holes=()):
        """A cutter that follows the surface: from `up` above it to `down` under it."""
        loop = resample(loop, step)
        if (loop[:, 0] * np.roll(loop[:, 1], -1) - np.roll(loop[:, 0], -1) * loop[:, 1]).sum() < 0:
            loop = loop[::-1]
        holes = [resample(h, step) for h in holes]
        q, tri = self._cdt(loop, holes, step)
        n = self.normal_of(surface, q)
        s = surface(q)
        k = len(q)
        e = {}
        for t in tri:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                e[(int(a), int(b))] = 1
        rim = [(a, b) for a, b in e if (b, a) not in e]
        f = [list(t) for t in tri] + [[t[2] + k, t[1] + k, t[0] + k] for t in tri]
        for a, b in rim:
            f += [[a, a + k, b + k], [a, b + k, b]]
        return np.vstack([s + n * up, s - n * down]), f

    def gap(self, surface, path, w: float = 0.006, down: float = 0.014, step: float = 0.05, closed: bool = False):
        """The cutter of a gap between two panels, along a line drawn on the surface."""
        p = resample(path, step, closed)
        if closed:
            return self.slab(surface, grown(p, w / 2), 0.02, down, step, [grown(p, -w / 2)])
        return self.slab(surface, ribbon_loop(p, w), 0.02, down, step)

    def on_surface(self, surface, path, off: float = 0.0, step: float = 0.05):
        q = resample(path, step, False)
        return surface(q) + self.normal_of(surface, q) * off
