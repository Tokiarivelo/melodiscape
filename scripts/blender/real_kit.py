"""Realistic modelling kit (headless Blender): shells with real openings, round edges, traced occlusion, one matter per surface.

What makes a model look real, and where each thing is done here:
- **Openings, not decals**: `Kit.skin` cuts rounded windows and doors out of a curved shell and gives them a reveal; `Kit.window`
  puts a rubber joint and a pane of glass *set back* in the hole, so the frame throws its own shadow and the inside shows.
- **Edges that catch the light**: `Kit.box` carries the normals of its faces, so its chamfer shades like a rounded edge for 44
  triangles; every other part is smooth below `SHARP` degrees and crisp above.
- **Hollows that are dark because they are hollow**: `finish` casts rays from every corner (no guess from the height).
- **Matter**: every vertex says what it is made of (`MATTER`), stored in the attribute `_matter`; the app's shader
  (`matter-shading.ts`) gives steel, paint, rubber, glass, cloth, wood or concrete their own reflection and grain.

Metres, Z up, nose toward +X. Colours are the hex you want to see. Parts are islands: nothing is welded, nothing decimated.
"""

from __future__ import annotations

import math
import os

import bpy  # noqa: I001  (bpy before mathutils)
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

# Keep in step with `MATTER` in apps/web/src/xr/shapes/matter-shading.ts (a test compares them).
MATTER = {"plain": 0, "paint": 1, "glass": 2, "steel": 3, "chrome": 4, "rubber": 5, "lamp": 6, "cast": 7, "cloth": 8, "wood": 9, "stone": 10, "leaf": 11, "screen": 12, "livery": 13, "room": 14, "sprig": 15, "bark": 16, "brick": 17, "batten": 18, "rubble": 19, "water": 20, "tile": 21, "board": 22,
          "advert": 23, "holo": 24, "skin": 25, "fur": 26, "scale": 27, "glow": 28, "ashlar": 29, "leather": 30, "crystal": 31}
SHARP = 34.0


def srgb(h: str) -> np.ndarray:
    c = np.array([int(h.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rrect(cx: float, cy: float, w: float, h: float, r: float = 0.08, n: int = 5) -> np.ndarray:
    """A rounded rectangle, counter-clockwise."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    out = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for a in np.radians(np.linspace(a0, a0 + 90, n + 1)):
            out.append((cx + sx * (w / 2 - r) + math.cos(a) * r, cy + sy * (h / 2 - r) + math.sin(a) * r))
    return np.array(out)


def grown(loop: np.ndarray, d: float) -> np.ndarray:
    """A closed counter-clockwise outline moved outward by `d` (inward when negative)."""
    e = np.roll(loop, -1, 0) - loop
    n = np.stack([e[:, 1], -e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
    m = n + np.roll(n, 1, 0)
    m /= np.maximum((m * m).sum(1), 0.4)[:, None] / 2
    return loop + m * d


def inside(p: np.ndarray, loop: np.ndarray) -> np.ndarray:
    a, b = loop, np.roll(loop, -1, 0)
    y = p[:, None, 1]
    cross = (a[None, :, 1] > y) != (b[None, :, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        x = (b[:, 0] - a[:, 0]) * (y - a[None, :, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return ((cross & (p[:, None, 0] < x)).sum(1) % 2) == 1


def smooth_path(points, n: int = 6) -> np.ndarray:
    """Catmull-Rom through the points."""
    p = np.asarray(points, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(len(p) - 1):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i : i + 4]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array([*out, p[-1]])


def _shared(work, items: np.ndarray, hands: int = 4) -> np.ndarray:
    """`work(items)` done by `hands` copies of this program at once (they read the same memory: nothing to send but the answer)."""
    import multiprocessing as mp
    if len(items) < 4000:
        return work(items)
    ways = mp.get_context("fork")
    parts, jobs = np.array_split(np.random.default_rng(1).permutation(len(items)), hands), []
    for part in parts:
        here, there = ways.Pipe(False)
        job = ways.Process(target=lambda c=there, q=part: (c.send_bytes(work(items[q]).tobytes()), os._exit(0)))
        job.start()
        there.close()
        jobs.append((part, here, job))
    out = np.zeros(len(items))
    for part, here, job in jobs:
        out[part] = np.frombuffer(here.recv_bytes())
        job.join()
    return out


class Kit:
    def __init__(self) -> None:
        self.v: list[np.ndarray] = []
        self.f: list[np.ndarray] = []  # triangles, by island
        self.c: list[np.ndarray] = []
        self.m: list[np.ndarray] = []
        self.n: list[np.ndarray | None] = []  # own normals (per vertex) or None: from the faces
        self.t: list[np.ndarray | None] = []  # `_room`: rooms and storeys on the panes, the place in the drawing on the sprigs
        self.k: list[int | None] = []  # `_lod` given by hand, or None: from the size of the part
        self.count = 0
        self.at = Matrix.Identity(4)
        self.mirror = False
        self.force: int | None = None  # `_lod` of everything added while `ranked` runs

    def ranked(self, rank: int | None, build) -> None:
        """Runs `build()`, all it adds drawn as `rank` says: 0 at any distance, 1 up to about 350 m, 2 near only, 3 everywhere but near (a stand-in)."""
        keep, self.force = self.force, rank
        build()
        self.force = keep

    # -- placing -------------------------------------------------------------------------------------------------------
    def place(self, build, move=(0, 0, 0), turn: float = 0.0, flip_y: bool = False) -> None:
        """Runs `build()` with everything it adds turned round Z (degrees), moved, or mirrored across y = 0."""
        keep = (self.at.copy(), self.mirror)
        self.at = self.at @ Matrix.Translation(move) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        if flip_y:
            self.at, self.mirror = self.at @ Matrix.Diagonal((1, -1, 1, 1)), not self.mirror
        build()
        self.at, self.mirror = keep

    def add(self, v, faces, color: str, matter: str, normals=None, vary: float = 0.0, room=None, rank: int | None = None) -> None:
        v = np.asarray(v, float)
        tri = np.asarray([t for f in faces for t in ((f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1))], int).reshape(-1, 3)
        M = np.array(self.at)
        v = v @ M[:3, :3].T + M[:3, 3]
        if self.mirror:
            tri = tri[:, ::-1]
        if normals is not None:
            normals = np.asarray(normals, float) @ M[:3, :3].T
        c = np.tile(srgb(color), (len(v), 1))
        if vary:  # no two repeated parts are quite the same
            c = c * (1 + vary * math.sin(len(self.v) * 12.9898 + 4.1))
        self.v.append(v)
        self.f.append(tri + self.count)
        self.c.append(c)
        self.m.append(np.full(len(v), float(MATTER[matter])))
        self.n.append(normals)
        self.t.append(None if room is None else np.asarray(room, float))
        self.k.append(self.force if rank is None else rank)
        self.count += len(v)

    # -- solids --------------------------------------------------------------------------------------------------------
    def box(self, centre, size, color, matter="paint", bevel: float = 0.012, turn=None, vary: float = 0.0) -> None:
        """A block whose chamfer shades as a round edge (44 triangles; `bevel=0`: crisp, 12). `turn`: a Matrix or (axis, degrees)."""
        h = np.asarray(size, float) / 2
        b = min(bevel, *(h * 0.95))
        v, n = [], []
        ids = {}
        for ax in range(3):
            for s in (-1, 1):
                for a in (-1, 1):
                    for e in (-1, 1):
                        p = np.zeros(3)
                        p[ax], p[(ax + 1) % 3], p[(ax + 2) % 3] = s * h[ax], a * (h[(ax + 1) % 3] - b), e * (h[(ax + 2) % 3] - b)
                        ids[ax, s, a, e] = len(v)
                        nn = np.zeros(3)
                        nn[ax] = s
                        v.append(p)
                        n.append(nn)
        f = []
        for ax in range(3):
            for s in (-1, 1):
                q = [ids[ax, s, a, e] for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                f.append(q if s > 0 else q[::-1])
            if b <= 0:  # crisp: twelve triangles
                continue
            bx = (ax + 1) % 3
            for s in (-1, 1):
                for a in (-1, 1):  # the edge between face (ax, s) and face (bx, a)
                    q = [ids[ax, s, a, -1], ids[ax, s, a, 1], ids[bx, a, 1, s], ids[bx, a, -1, s]]
                    f.append(q)
        for sx in (-1, 1) if b > 0 else ():
            for sy in (-1, 1):
                for sz in (-1, 1):
                    f.append([ids[0, sx, sy, sz], ids[1, sy, sz, sx], ids[2, sz, sx, sy]])
        v, n = np.array(v), np.array(n)
        good = []
        for q in f:  # outward
            p = v[q]
            good.append(q if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), p.mean(0)) > 0 else q[::-1])
        if turn is not None:
            R = np.array(turn if isinstance(turn, Matrix) else Matrix.Rotation(math.radians(turn[1]), 3, turn[0]))[:3, :3]
            v, n = v @ R.T, n @ R.T
        self.add(v + np.asarray(centre, float), good, color, matter, n, vary)

    def tube(self, path, r, color, matter="steel", seg: int = 10, caps: bool = True) -> None:
        """A round bar along a path; `r` a number or one radius a point."""
        p = np.asarray(path, float)
        r = np.broadcast_to(np.asarray(r, float), (len(p),))
        t = np.gradient(p, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
        u = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < 0.9 else (1, 0, 0))
        rings = []
        for k in range(len(p)):
            u = u - t[k] * np.dot(u, t[k])
            u /= np.linalg.norm(u)
            w = np.cross(t[k], u)
            a = np.arange(seg) * math.tau / seg
            rings.append(p[k] + r[k] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        v = np.vstack(rings)
        f = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(len(p) - 1) for i in range(seg)]
        if caps:
            f += [tuple(range(seg))[::-1], tuple((len(p) - 1) * seg + i for i in range(seg))]
        self.add(v, f, color, matter)

    def bar(self, a, b, r, color, matter="steel", seg: int = 10) -> None:
        self.tube([a, b], r, color, matter, seg)

    def lathe(self, profile, centre, color, matter="steel", axis: str = "Y", seg: int = 24, inside: bool = False) -> None:
        """A turned part: `profile` = (along the axis, radius), from one end to the other. `inside`: seen from the hollow (a bowl, a rim)."""
        pr = np.asarray(profile, float)
        a = np.arange(seg) * math.tau / seg
        ring = np.stack([np.cos(a), np.sin(a)], 1)
        order = {"X": (0, 1, 2), "Y": (1, 2, 0), "Z": (2, 0, 1)}[axis]
        v = np.zeros((len(pr) * seg, 3))
        for k, (h, r) in enumerate(pr):
            v[k * seg : (k + 1) * seg, order[0]] = h
            v[k * seg : (k + 1) * seg, order[1]] = ring[:, 0] * max(r, 1e-5)
            v[k * seg : (k + 1) * seg, order[2]] = ring[:, 1] * max(r, 1e-5)
        f = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(len(pr) - 1) for i in range(seg)]
        if (pr[-1][0] < pr[0][0]) != inside:  # the outside is on the same hand whichever end the drawing starts from
            f = [q[::-1] for q in f]
        self.add(v + np.asarray(centre, float), f, color, matter)

    def dome(self, centre, radii, color, matter="paint", seg: int = 14, rings: int = 7, normal=(0, 0, 1)) -> None:
        """Half an ellipsoid whose pole looks along `normal`: lamps, bolts, buttons."""
        q = Vector(normal).to_track_quat("Z", "Y").to_matrix()
        v = [(math.cos(a) * math.cos(b) * radii[0], math.sin(a) * math.cos(b) * radii[1], math.sin(b) * radii[2]) for b in np.linspace(0, math.pi / 2, rings) for a in np.arange(seg) * math.tau / seg]
        f = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(rings - 1) for i in range(seg)]
        self.add(np.array(v) @ np.array(q).T + np.asarray(centre, float), f, color, matter)

    def plate(self, outline, thick: float, color, matter="steel", at=None, holes=(), bevel: float = 0.0) -> None:
        """A flat cut plate, drawn in its own plane (u, v), `thick` along w. `at`: 4x4 Matrix placing (u, v, w)."""
        T = np.array(at) if at is not None else np.eye(4)
        lift = lambda q, w: (np.column_stack([q, np.full(len(q), w)])) @ T[:3, :3].T + T[:3, 3]
        o = np.asarray(outline, float)
        o2 = grown(o, -bevel) if bevel else o
        v, tri = self._cdt(o2, holes, 0)
        self.add(lift(v, thick / 2), tri, color, matter)
        self.add(lift(v, -thick / 2), [t[::-1] for t in tri], color, matter)
        for loop, inner, out in [(o, o2, 1), *((np.asarray(h, float), np.asarray(h, float), -1) for h in holes)]:
            n = len(loop)
            rings = [lift(inner, thick / 2), lift(loop, thick / 2 - bevel), lift(loop, -thick / 2 + bevel), lift(inner, -thick / 2)] if bevel and out > 0 else [lift(loop, thick / 2), lift(loop, -thick / 2)]
            f = [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for k in range(len(rings) - 1) for i in range(n)]
            self.add(np.vstack(rings), f if out > 0 else [q[::-1] for q in f], color, matter)

    # -- shells with openings ------------------------------------------------------------------------------------------
    @staticmethod
    def _cdt(outline, holes, step: float, lines=()):
        pts, edges = [], []

        def ring(loop):
            k = len(pts)
            pts.extend(map(tuple, loop))
            edges.extend((k + i, k + (i + 1) % len(loop)) for i in range(len(loop)))

        ring(outline)
        for h in holes:
            ring(h)
        for a, b in lines:
            k = len(pts)
            n = max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / step) + 1) if step else 2
            pts.extend((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in np.linspace(0, 1, n))
            edges.extend((k + i, k + i + 1) for i in range(n - 1))
        if step:
            lo, hi = np.min(outline, 0), np.max(outline, 0)
            g = np.array([(x, y) for x in np.arange(lo[0] + step / 2, hi[0], step) for y in np.arange(lo[1] + step / 2, hi[1], step)]).reshape(-1, 2)
            if len(g):
                keep = inside(g, np.asarray(outline))
                for h in holes:
                    keep &= ~inside(g, grown(np.asarray(h), step * 0.25))
                pts.extend(map(tuple, g[keep]))
        out, _, tri, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-6)
        v = np.array([tuple(p) for p in out])
        tri = np.array([t for t in tri if len(t) == 3], int)
        mid = v[tri].mean(1)
        keep = inside(mid, np.asarray(outline))
        for h in holes:
            keep &= ~inside(mid, np.asarray(h))
        tri = tri[keep]
        a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
        cw = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0] < 0
        tri[cw] = tri[cw][:, ::-1]
        used = np.unique(tri)
        back = np.full(len(v), -1)
        back[used] = np.arange(len(used))
        return v[used], back[tri]

    @staticmethod
    def normal_of(surface, p: np.ndarray) -> np.ndarray:
        e = 1e-3
        n = np.cross(surface(p + (e, 0)) - surface(p - (e, 0)), surface(p + (0, e)) - surface(p - (0, e)))
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]

    def skin(self, surface, outline, holes, color, matter="paint", step: float = 0.45, lines=(), depth: float = 0.0, inward: bool = False, reveal=None, push: float = 0.0) -> None:
        """A sheet laid on `surface(points (n, 2)) -> (n, 3)` with holes; each hole gets a reveal `depth` deep along the
        surface's own normal (in `reveal` = (colour, matter)). `push` moves the sheet along the normal, `inward` turns its face."""
        v, tri = self._cdt(np.asarray(outline, float), [np.asarray(h, float) for h in holes], step, lines)
        n = self.normal_of(surface, v)
        self.add(surface(v) + n * push, tri[:, ::-1] if inward else tri, color, matter)
        if depth:
            col, mat = reveal or (color, matter)
            for h in holes:
                self.sleeve(surface, np.asarray(h, float), push, push - depth, col, mat)

    def sleeve(self, surface, loop, d0: float, d1: float, color, matter, out: bool = False) -> None:
        """The wall of a hole (or, `out`, of a raised rim) between two depths along the normal."""
        p, n, k = surface(loop), self.normal_of(surface, loop), len(loop)
        f = [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
        self.add(np.vstack([p + n * d0, p + n * d1]), f if out else [q[::-1] for q in f], color, matter)

    def rim(self, surface, a, b, d: float, color, matter="rubber") -> None:
        """A flat band between two outlines of equal length (`a` outer), `d` above the surface."""
        a, b, k = np.asarray(a, float), np.asarray(b, float), len(a)
        v = np.vstack([surface(a) + self.normal_of(surface, a) * d, surface(b) + self.normal_of(surface, b) * d])
        self.add(v, [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)], color, matter)

    def pane(self, surface, loop, d: float, color, matter="glass", step: float = 0.35, both: bool = False) -> None:
        v, tri = self._cdt(np.asarray(loop, float), [], step)
        p = surface(v) + self.normal_of(surface, v) * d
        self.add(p, tri, color, matter)
        if both:
            self.add(p, tri[:, ::-1], color, matter)

    def window(self, surface, loop, joint: float = 0.035, back: float = 0.018, glass: str = "#1a2227", rubber: str = "#141517", matter: str = "glass") -> None:
        """The rubber joint standing 4 mm proud of the sheet round the hole, and the pane set `back` behind it."""
        lip, bore = grown(loop, joint * 0.45), grown(loop, -joint * 0.55)
        self.rim(surface, lip, bore, 0.004, rubber)
        self.sleeve(surface, lip, 0.004, -0.004, rubber, "rubber", out=True)
        self.sleeve(surface, bore, 0.004, -back - 0.004, rubber, "rubber")
        self.pane(surface, grown(loop, -joint * 0.4), -back, glass, matter)

    # -- the end -------------------------------------------------------------------------------------------------------
    def finish(self, name: str, hollow: float = 0.7, reach: float = 0.9, rays: int = 40, ground: bool = False, lift: float = 0.003):
        """The object: smooth or crisp by the angle, darkened where rays meet another part closer than `reach` metres. `lift`:
        how far off its surface a ray starts (more than the thickness of a rubber lip, or the sheet round a window looks dirty)."""
        v, f = np.vstack(self.v), np.vstack(self.f)
        area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
        f = f[area > 1e-10]
        c, m = np.vstack(self.c), np.concatenate(self.m)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(v.tolist(), [], f.tolist())
        mesh.set_sharp_from_angle(angle=math.radians(SHARP))
        mesh.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        mesh.update()
        cn = np.zeros(len(f) * 3 * 3)
        mesh.corner_normals.foreach_get("vector", cn)
        cn = cn.reshape(-1, 3)
        own = np.vstack([np.full((len(a), 3), np.nan) if n is None else n for a, n in zip(self.v, self.n)])[f.ravel()]
        has = ~np.isnan(own[:, 0])
        cn[has] = own[has]
        mesh.normals_split_custom_set(cn.tolist())
        # occlusion: one trace for each place and direction, glass lets the light through
        key = np.column_stack([np.round(v[f.ravel()], 4), np.round(cn, 1)])
        _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        rank = self.far_away()
        solid = f[~np.isin(m[f[:, 0]], (MATTER["glass"], MATTER["sprig"])) & (rank[f[:, 0]] < 3)]  # (light goes through glass and through leaves)
        tree = BVHTree.FromPolygons(v.tolist(), solid.tolist())
        rnd = np.random.default_rng(7)
        z = np.sqrt(1 - (np.arange(rays) + 0.5) / rays)
        a = np.arange(rays) * 2.399963
        cap = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1)
        floor = v[:, 2].min()
        dark = np.zeros(len(first))
        P, N = v[f.ravel()[first]], cn[first]
        fc = v[f].mean(1)[first // 3]
        P = P + (fc - P) * 0.02 + N * lift  # a hair inside the face: a corner that touches a wall is not black
        unlit = np.isin(m[f.ravel()[first]], [MATTER[k] for k in ("lamp", "screen", "glass", "room", "sprig")]) | (rank[f.ravel()[first]] == 3)
        spin = rnd.random(len(first)) * math.tau

        def trace(some):
            out = np.zeros(len(some))
            for j, i in enumerate(some):
                n = N[i]
                u = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0))
                u /= max(np.linalg.norm(u), 1e-9)
                w = np.cross(n, u)
                s, k = math.sin(spin[i]), math.cos(spin[i])
                d = cap @ np.array([u * k + w * s, w * k - u * s, n])
                p, got = Vector(P[i]), 0.0
                for q in d:
                    hit = tree.ray_cast(p, Vector(q), reach)[3]
                    if ground and q[2] < -1e-3 and (hit is None or hit > (floor - P[i][2]) / q[2]):
                        hit = (floor - P[i][2]) / q[2]
                    if hit is not None and hit < reach:
                        got += 1 - hit / reach
                out[j] = got / rays
            return out

        todo = np.flatnonzero(~unlit)
        dark[todo] = _shared(trace, todo)
        light = 1 - hollow * dark[back.ravel()]
        corner = f.ravel()
        light = np.where(np.isin(m[corner], (MATTER["lamp"], MATTER["screen"], MATTER["glass"], MATTER["room"], MATTER["sprig"])), 1.0, light)
        col = np.column_stack([np.clip(c[corner] * light[:, None], 0, 1), np.ones(len(corner))])
        layer = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        layer.data.foreach_set("color", col.ravel())
        mesh.color_attributes.active_color = layer
        mesh.attributes.new("_matter", "FLOAT", "POINT").data.foreach_set("value", m)
        if any(t is not None for t in self.t):
            uv = np.vstack([np.zeros((len(a), 2)) if t is None else t for a, t in zip(self.v, self.t)])
            mesh.attributes.new("_room", "FLOAT2", "POINT").data.foreach_set("vector", uv.ravel())
        mesh.attributes.new("_lod", "FLOAT", "POINT").data.foreach_set("value", rank)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    def far_away(self) -> np.ndarray:
        """`_lod` of each vertex: 0 = drawn at any distance, 1 = up to about 350 m, 2 = near only. A part goes by its width (its second
        longest side): a glazing bar five centimetres wide is less than a pixel at 80 m. Leaves are thinned at random."""
        rnd = np.random.default_rng(5)
        out = []
        for v, m, given in zip(self.v, self.m, self.k):
            if given is not None:
                rank = given
            elif m[0] == MATTER["sprig"]:
                r = rnd.random()
                rank = 0 if r < 0.16 else 1 if r < 0.45 else 2
            else:
                p = v - v.mean(0)
                _, axes = np.linalg.eigh(p.T @ p)
                wide = np.sort(np.ptp(p @ axes, axis=0))[1]
                far, mid = (0.14, 0.05) if m[0] == MATTER["bark"] else (0.45, 0.10)
                rank = 0 if wide >= far else 1 if wide >= mid else 2
            out.append(np.full(len(v), float(rank)))
        return np.concatenate(out)
