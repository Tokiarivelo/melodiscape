"""The ground, when it answers: boulders, basalt columns, needles of red rock, crystals, broken plates, thrown stones, and a mountain that gets up. Any character can use them.

Real matter, not drawing (owner, 2026-12-30: "the powers look like a cartoon, not like 3D"): the viewer lights it with the stage's own lamps, shadows and reflections and lays grain, cracks and moss on it
(`apps/web/src/xr/chibi-stone.ts`). Here is what that needs: worn edges and hollows in the mesh, a colour that changes over the stone, and marks a point.
Looked at first: the columns of the Giant's Causeway, the needles of Bryce Canyon, amethyst, quartz and pink tourmaline, dried red earth (`chibi-figure/references/gen16-tany/src/photos`).
Marks: look = (matter: ROCK, GEM or GLOW; 1; gloss; 1), flow = (hollow 0-1, moss 0-1, beds 0-1: how much the rock is laid in thin layers, -0.5: rooted, what is still under the floor is not drawn). Never a soft light in the same mesh: a glow is an effect of its own.
Same marks as `fx` otherwise: a thing stands on the origin, y is up, sizes about 1.

    raise_(c, mesh, t, at, size, until)      out of the ground in a tenth of a second, a bounce, and back into it
"""
import numpy as np
from scipy.spatial import ConvexHull

from . import fx
from . import powers as pw
from .fx import WHITE, join, lin, mix, once, part
from .turns import about, spin, unit

LATERITE, RUST, PALE, BASALT, MOSS, TOP = lin(152, 80, 54), lin(182, 106, 70), lin(212, 172, 136), lin(84, 80, 82), lin(104, 112, 66), lin(146, 138, 130)
ROSE, QUARTZ, GOLD, DUST = lin(230, 104, 152), lin(255, 214, 230), lin(255, 196, 84), lin(186, 142, 110)
DARK = lin(22, 18, 20)
ROCK, GEM, GLOW = 0.0, 0.5, 1.0


# ---- matter


def _grid_noise():
    return np.random.default_rng(99).random((32, 32, 32))


_N = _grid_noise()


def rough(p, scale=1.0, octaves=3, shift=0.0):
    """Soft noise in space, about -1 to 1."""
    out, much, total = 0.0, 1.0, 0.0
    for k in range(octaves):
        q = np.asarray(p, float) * scale * 2 ** k + 7.3 * k + shift + 100
        i = np.floor(q).astype(int)
        f = q - i
        f = f * f * (3 - 2 * f)
        s = 0.0
        for d in np.ndindex(2, 2, 2):
            w = np.prod(np.where(np.array(d), f, 1 - f), axis=-1)
            s = s + w * _N[tuple(((i + np.array(d)) % 32).T)]
        out, total, much = out + much * (2 * s - 1), total + much, 0.5 * much
    return out / total * 1.6


@once
def sphere(sub):
    """Directions evenly laid, and their triangles: 42, 162, 642 points for 1, 2, 3."""
    g = (1 + 5 ** 0.5) / 2
    v = unit(np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float))
    f = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    for _ in range(sub):
        e = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1)
        u, back = np.unique(e, axis=0, return_inverse=True)
        m = len(v) + back.reshape(3, -1).T
        v = np.r_[v, unit(v[u].mean(1))]
        f = np.r_[np.c_[f[:, 0], m[:, 0], m[:, 2]], np.c_[f[:, 1], m[:, 1], m[:, 0]], np.c_[f[:, 2], m[:, 2], m[:, 1]], m]
    return part(v, f, WHITE)


def bent(p):
    """How far each point stands out of its neighbours (over 0: an edge the weather has worn; under 0: a hollow), in shares of the length of its edges."""
    e = np.r_[p.f[:, [0, 1]], p.f[:, [1, 2]], p.f[:, [2, 0]]]
    s, n, d = np.zeros_like(p.v), np.zeros(len(p.v)), np.zeros(len(p.v))
    long = np.linalg.norm(p.v[e[:, 0]] - p.v[e[:, 1]], axis=1)
    for a, b in ((0, 1), (1, 0)):
        np.add.at(s, e[:, a], p.v[e[:, b]])
        np.add.at(n, e[:, a], 1)
        np.add.at(d, e[:, a], long)
    n = np.maximum(n, 1)
    return ((p.v - s / n[:, None]) * p.n).sum(1) / np.maximum(d / n, 1e-9)


def matter(p, colour, top=None, moss=0.0, kind=ROCK, gloss=0.12, hollow=0.0, much=0.6, worn=0.9, beds=0.0):
    """Colours and marks of a mesh of rock: `top` on what looks at the sky, worn edges paler, hollows darker."""
    c = colour(p.v, p.n) if callable(colour) else np.broadcast_to(colour, (len(p.v), 4)).copy()
    up = np.clip((p.n[:, 1] - 0.25 + 0.25 * rough(p.v, 5.0, 2)) / 0.5, 0, 1)
    if top is not None:
        c = c + (np.asarray(top) - c) * (much * up)[:, None]
    k = bent(p)
    c[:, :3] = np.clip(c[:, :3] * (1 + worn * np.clip(k - 0.12, -0.35, 0.45) + 0.16 * rough(p.v, 2.3, 2, 3.0))[:, None], 0.004, 1)
    c[:, 3] = 1
    flow = np.c_[np.clip(np.broadcast_to(hollow, len(p.v)) + np.clip(-k - 0.02, 0, 0.4), 0, 1), moss * up, np.full(len(p.v), float(beds)), np.full(len(p.v), -0.5)]
    p.c, p.look, p.flow = c, np.tile([kind, 1.0, gloss, 1.0], (len(p.v), 1)), flow
    return p


def block(points, colour, top=None, sub=2, sharp=16, chip=0.05, seed=0, flakes=3, **how):
    """One stone: the solid round these points, its edges worn round (`sharp`: how little), its faces uneven (`chip`)."""
    p = np.asarray(points, float)
    lo, hi = p.min(0), p.max(0)
    mid, half = (lo + hi) / 2, np.maximum((hi - lo) / 2, 1e-6)
    q = (p - mid) / half
    h = ConvexHull(q)
    face = np.unique(np.round(h.equations, 5), axis=0)
    s = sphere(sub)
    out = np.maximum((s.v @ face[:, :3].T) / np.maximum(-face[:, 3], 1e-3), 0)
    r = (out ** sharp).sum(1) ** (-1 / sharp)
    v = s.v * r[:, None]
    v = v * (1 + chip * rough(v, 2.1, 3, seed * 1.7))[:, None]
    # a few flakes broken off
    g = np.random.default_rng(seed + 500)
    for _ in range(flakes):
        d = unit(g.normal(size=3))
        cut_ = g.uniform(0.70, 0.90)
        x = v @ d - cut_
        v = v - np.maximum(x, 0)[:, None] * d * 0.92
    return matter(part(v * half + mid, s.f, WHITE), colour, top, **how)


def lumps(r, n=16, flat=0.85, size=1.0, at=(0, 0, 0), rough=0.16):
    """Points of a boulder."""
    d = unit(r.normal(size=(n, 3)))
    return d * r.uniform(1 - rough, 1 + rough, (n, 1)) * np.array([1, flat, 1]) * size + at


def ball(r, size=1.0, at=(0, 0, 0), flat=1.0, rough=0.03):
    """Points of a round thing."""
    d = sphere(1).v
    return d * r.uniform(1 - rough, 1 + rough, (len(d), 1)) * np.array([1, flat, 1]) * size + at


def tidy(parts):
    """All of them in one mesh, its numbers on a grid too fine to be seen: half the weight once the file is packed."""
    p = join(parts)
    p.v = np.round(p.v * 2048) / 2048
    p.c = np.round(p.c * 127) / 127
    p.flow[:, :2] = np.round(p.flow[:, :2] * 32) / 32
    return p


def loft(rows, closed_top=True):
    """Rings (n, 3) one above the other, from the bottom up, turning left seen from above; the last one shut."""
    n, R = len(rows[0]), len(rows)
    v = np.concatenate(rows)
    f = []
    k = np.arange(n)
    for i in range(R - 1):
        a, b = i * n + k, i * n + (k + 1) % n
        f += [np.c_[a, b, b + n], np.c_[a, b + n, a + n]]
    if closed_top:
        v = np.r_[v, rows[-1].mean(0)[None]]
        a = (R - 1) * n + k
        f.append(np.c_[a, (R - 1) * n + (k + 1) % n, np.full(n, len(v) - 1)])
    return part(v, np.concatenate(f), WHITE)


@once
def rock(c, top, seed=0):
    """A boulder, radius 1, its middle on the origin."""
    return tidy([block(lumps(np.random.default_rng(seed), 18), c, top, 3, 24, 0.05, seed)])


def pipe(r, high, wide, c, top, at=(0, 0), fine=False):
    """One basalt column: six flat sides with worn corners, drums on each other, a joint eaten between two, a top a little hollow."""
    corner = (np.arange(6) + r.uniform(-0.13, 0.13, 6)) * np.pi / 3
    far = r.uniform(0.92, 1.06, 6)
    q = far[:, None] * np.c_[np.sin(corner), np.cos(corner)]
    e = 0.085
    ring2 = np.concatenate([[q[i] + e * (q[i - 1] - q[i]), q[i] + e * (q[(i + 1) % 6] - q[i])] for i in range(6)])
    if fine:                                                                            # a point in the middle of each side: it is not quite flat
        ring2 = np.concatenate([[ring2[2 * i], ring2[2 * i + 1], (ring2[2 * i + 1] + ring2[(2 * i + 2) % 12]) / 2 * r.uniform(0.96, 1.02)] for i in range(6)])
    sides = len(ring2)
    a = np.arctan2(ring2[:, 0], ring2[:, 1])
    ring = lambda y, k, lean=0.0: np.c_[at[0] + wide * k * ring2[:, 0], y + lean * wide * np.sin(a + 1.0), at[1] + wide * k * ring2[:, 1]]
    n = max(2, int(round(high / (2.6 * wide))))
    ys = np.linspace(0, high, n + 1)
    ys[1:-1] += r.uniform(-0.2, 0.2, n - 1) * high / n
    rows, dark = [ring(0, 1.0)], [0.4]
    gap = min(0.10 * wide, 0.10 * high / n)
    for i in range(n - 1):
        k, m, lean = r.uniform(0.95, 1.0), r.uniform(0.95, 1.0), r.uniform(-0.05, 0.05)
        rows += [ring(ys[i + 1] - gap, k, lean), ring(ys[i + 1], 0.90, lean), ring(ys[i + 1] + gap, m, lean)]
        dark += [0.0, 0.9, 0.0]
    tilt = r.uniform(-0.10, 0.10)
    rows += [ring(high - 0.9 * gap, 0.99, tilt), ring(high - 0.2 * gap, 0.93, tilt), ring(high - 0.35 * gap, 0.55, tilt)]
    dark += [0.0, 0.0, 0.10]
    p = loft(rows)
    p.v += 0.030 * wide * p.n * rough(p.v / wide, 1.4, 3)[:, None]
    tone = 1 + r.uniform(-0.20, 0.20)
    c = np.r_[np.asarray(c)[:3] * tone, 1]
    low = np.clip(1 - p.v[:, 1] / (1.4 * wide), 0, 1)                                    # its foot, between the others
    return matter(p, c, top, moss=0.42, gloss=0.18, hollow=np.r_[np.repeat(dark, sides), 0.12] + 0.35 * low, much=0.75)


@once
def column(c, top, seed=0, wide=0.16):
    """A basalt column, 1 high: something to stand on."""
    return tidy([pipe(np.random.default_rng(seed), 1.0, wide, c, top, fine=True)])


@once
def causeway(c, top, seed=0, rings=2, wide=0.15, peak=0.55):
    """Columns packed like a honeycomb round the middle one, which is 1 high; the others lower and lower."""
    r = np.random.default_rng(seed)
    out = []
    for q in range(-rings, rings + 1):
        for s in range(-rings, rings + 1):
            k = max(abs(q), abs(s), abs(q + s))
            if k > rings:
                continue
            x, z = wide * 1.70 * (q + s / 2), wide * 1.47 * s
            h = 1.0 if k == 0 else max(0.12, (1 - peak * k / rings) * r.uniform(0.62, 1.0))
            out.append(pipe(r, h, wide, c, top, (x, z)))
    return tidy(out)


@once
def organ(c, top, seed=0, n=11, spread=130, wide=0.135, low=0.55):
    """A wall of columns on an arc of radius 1 round the origin, its middle towards +z: 1 high there, lower at its two ends, like the pipes of an organ. Two rows."""
    r = np.random.default_rng(seed)
    out = []
    for rad, m, k0 in ((1.0, n, 1.0), (1.0 + 1.45 * wide, n + 1, 0.80)):
        for a in np.radians(np.linspace(-spread / 2, spread / 2, m)):
            h = k0 * (low + (1 - low) * np.cos(a / np.radians(spread) * np.pi) ** 0.8) * r.uniform(0.86, 1.04)
            out.append(pipe(r, h, wide, c, top, (rad * np.sin(a), rad * np.cos(a))))
    return tidy(out)


STRATA = (LATERITE, RUST, lin(168, 88, 56), PALE, lin(140, 70, 48), RUST, lin(196, 134, 98))


def spire(r, high, wide, lean=(0, 0), at=(0, 0), sides=14, rows=22):
    """A needle of layered rock: hard beds stand out like a pile of hats, soft ones the rain has eaten, flutes down its sides, a blunt broken head."""
    a = 2 * np.pi * np.arange(sides) / sides
    shift = r.uniform(0, 50)
    flute = 0.10 * np.sin(3 * a + r.uniform(0, 6)) + 0.08 * np.sin(5 * a + r.uniform(0, 6))
    n = rows // 2                                                                       # one bed: its hard edge, then the neck under the next one
    ys = np.r_[0, np.cumsum(r.uniform(0.5, 1.5, n))]
    ys = (ys / ys[-1]) ** 0.92
    hard = r.uniform(0.35, 1.0, n)
    out, bed, tint = [], [], []
    for i in range(n):
        for part_, dy in ((0, 0.18), (1, 0.72)):
            h = ys[i] + dy * (ys[i + 1] - ys[i])
            w = wide * (1.12 * (1 - h) ** 0.78 + 0.07) * (1 + (0.14 * hard[i] if part_ else -0.13 * hard[i]) * min(1, 0.4 + 2 * h))
            x = np.array(lean) * h ** 1.4 * high
            rag = rough(np.c_[np.sin(a) * 1.3, np.full(sides, h * high / wide * 0.6), np.cos(a) * 1.3], 1.0, 3, shift + 9)
            k = w * (1 + flute * (1 - 0.4 * h) + 0.15 * rag)
            out.append(np.c_[at[0] + x[0] + k * np.sin(a), h * high + 0.05 * wide * rag, at[1] + x[1] + k * np.cos(a)])
            bed.append(0.0 if part_ else 0.40 * hard[i])
            tint.append(i)
    p = loft(out)
    s = np.array(STRATA)
    order = (np.arange(n) + r.integers(0, len(s))) % len(s)
    c = np.r_[s[order][np.repeat(tint, sides)], s[order[-1]][None]]
    dark = np.r_[np.repeat(bed, sides), 0]
    return matter(p, lambda v, m: c, PALE, hollow=dark + 0.3 * np.clip(1 - p.v[:, 1] / wide, 0, 1), much=0.35, gloss=0.08, beds=1.0)


@once
def needle(seed=0, wide=0.15):
    """One needle, 1 high."""
    return tidy([spire(np.random.default_rng(seed), 1.0, wide, sides=16, rows=26)])


@once
def needles(seed=0, n=7, inward=False):
    """A crown of needles round the origin, radius about 0.55, the tallest 1 high, leaning out (or closing on the middle), little ones at their feet."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a = 2 * np.pi * (k + r.uniform(-0.2, 0.2)) / n
        d = np.array([np.sin(a), np.cos(a)])
        out.append(spire(r, r.uniform(0.62, 1.0), r.uniform(0.11, 0.16), d * (-0.34 if inward else 0.30), 0.50 * d))
        for j in range(2):
            b = a + np.pi / n * (0.6 + 0.8 * j)
            d = np.array([np.sin(b), np.cos(b)])
            out.append(spire(r, r.uniform(0.18, 0.42), r.uniform(0.06, 0.10), d * 0.35, r.uniform(0.56, 0.80) * d, 10, 12))
    return tidy(out)


def facets(points, colour, gloss=0.90, hollow=None):
    """A crystal keeps its flat faces: no two of them share a point."""
    p = np.asarray(points, float)
    h = ConvexHull(p)
    f, n = h.simplices.copy(), h.equations[:, :3]
    a, b, c = (p[f[:, k]] for k in range(3))
    back = (np.cross(b - a, c - a) * n).sum(1) < 0
    f[back] = f[back][:, ::-1]
    v, n = p[f].reshape(-1, 3), np.repeat(n, 3, 0)
    face = colour(v, n) if callable(colour) else np.tile(colour, (len(v), 1))
    dark = np.zeros(len(v)) if hollow is None else hollow(v)
    return part(v, np.arange(len(v)).reshape(-1, 3), face, (GEM, 1.0, gloss, 1.0), np.c_[dark, np.zeros((len(v), 2)), np.full(len(v), -0.5)], n)


def gem(r, high, wide, c, light, at=(0, 0, 0), turn=None):
    """Six sides and a point, its axis on +y; no two sides as wide, the point off the middle, as they grow. Deep at its foot, clear at its tip."""
    a = 2 * np.pi * (np.arange(6) + r.uniform(-0.16, 0.16, 6)) / 6
    k = wide * r.uniform(0.86, 1.08, 6)
    top = high * (0.72 + r.uniform(-0.09, 0.09, 6))
    off = r.uniform(-0.30, 0.30, 2) * wide
    ring = lambda y, s: np.c_[s * k * np.sin(a), y, s * k * np.cos(a)]
    p = np.r_[ring(np.zeros(6), 0.84), ring(top, 1.0), [[off[0] - 0.05 * wide, high, off[1]], [off[0] + 0.12 * wide, 0.985 * high, off[1] + 0.05 * wide]]]

    q = facets(p, lambda v, n: np.c_[(c + (light - c) * (0.75 * (v[:, 1:2] / high) ** 1.6))[:, :3] * 0.9, np.ones(len(v))], hollow=lambda v: 0.55 * np.clip(1 - 2.5 * v[:, 1] / high, 0, 1))
    if turn is not None:
        q.v, q.n = spin(turn, q.v), spin(turn, q.n)
    q.v = q.v + at
    return q


@once
def crystal(c, light, seed=0, wide=0.17):
    """One crystal standing on the origin, 1 high."""
    r = np.random.default_rng(seed)
    side = [gem(r, r.uniform(0.32, 0.55), 0.55 * wide, c, light, (0.7 * wide * np.sin(a), 0, 0.7 * wide * np.cos(a)), about((np.cos(a), 0, -np.sin(a)), 22)) for a in (0.6, 2.9)]
    return tidy([gem(r, 1.0, wide, c, light)] + side)


@once
def druse(c, light, seed=0, n=9):
    """Crystals that grow together out of one place, radius about 0.7, the tallest 1 high."""
    r = np.random.default_rng(seed)
    out = [gem(r, 1.0, 0.16, c, light)]
    for k in range(2 * n):
        a = 2.39996 * k + r.uniform(-0.25, 0.25)
        e = r.uniform(14, 34) if k < n - 3 else r.uniform(38, 68)
        s = r.uniform(0.55, 0.88) if k < n - 3 else r.uniform(0.30, 0.62)
        out.append(gem(r, s, r.uniform(0.07, 0.13), c, light, (0.13 * np.sin(a), -0.02, 0.13 * np.cos(a)), about((np.cos(a), 0, -np.sin(a)), e)))
    return tidy(out)


AGATE = (lin(120, 104, 98), lin(214, 196, 188), lin(236, 224, 220), lin(196, 120, 140), lin(244, 220, 228), lin(170, 70, 106))


@once
def shell(c, inside, light, seed=0, n=44):
    """Half a geode, radius 1, its flat side towards +z and its middle on the origin: rough outside, bands of agate on the cut, crystals inside."""
    r = np.random.default_rng(seed)
    S = 48
    a = -2 * np.pi * np.arange(S) / S
    rows, kind = [], []
    turn = [(t, 1.0, 0) for t in np.linspace(3, 88, 13)] + [(90, x, 1) for x in np.linspace(0.985, 0.80, 9)] + [(t, 0.79, 2) for t in np.linspace(88, 3, 9)]
    for t, k, w in turn:
        t = np.radians(t)
        d = np.c_[np.sin(t) * np.sin(a), np.sin(t) * np.cos(a), np.full(S, -np.cos(t))]
        bump = 1 + (0.13 * rough(d, 1.9, 3, 5.0) if w < 2 else 0.05 * rough(d, 4, 2))
        p = d * (k * bump)[:, None]
        if w:
            p[:, 2] = np.minimum(p[:, 2], 0) + (0.006 * rough(d, 9, 1) if w == 1 else 0)
        rows.append(p)
        kind.append(w)
    p = loft(rows)
    kind = np.r_[np.repeat(kind, S), 2]
    far = np.linalg.norm(p.v[:, :2], axis=1)

    def colour(v, m):
        i = np.clip((1.0 - far / (1 + 0.13 * rough(unit(v), 1.9, 3, 5.0))) / 0.21 * len(AGATE), 0, len(AGATE) - 1).astype(int)
        band = np.array(AGATE)[i]
        return np.where((kind == 0)[:, None], c, np.where((kind == 1)[:, None], band, mix(inside, DARK, 0.45)))
    p = matter(p, colour, PALE, hollow=np.where(kind == 2, 0.35, 0.0), much=0.25)
    p.look[kind == 1, 2] = 0.72                                                         # a cut stone shines
    out = [p]
    for k in range(n):
        t, b = np.radians(90 - 80 * np.sqrt((k + 0.5) / n)), 2.39996 * k
        d = np.array([np.sin(t) * np.sin(b), np.sin(t) * np.cos(b), -np.cos(t)])
        out.append(gem(r, r.uniform(0.18, 0.40), r.uniform(0.045, 0.090), inside, light, 0.78 * d, fx.aim(unit(-d + r.normal(size=3) * 0.30))))
    return tidy(out)


@once
def plates(c, top, seed=0, n=9, wide=0.5):
    """The ground broken round a blow: thick plates that stand up on their outer edge, radius 1, a hole in the middle, crumbs between them."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a0, a1 = (2 * np.pi * (k + x) / n for x in (r.uniform(0.00, 0.08), r.uniform(0.90, 1.0)))
        i, o, h = r.uniform(0.34, 0.52), r.uniform(0.80, 1.05), r.uniform(0.14, 0.36)
        q = []
        for rad, y in ((i, -0.08), (0.5 * (i + o), 0.42 * h), (o, h)):
            for a in (a0, (a0 + a1) / 2, a1):
                q += [(rad * np.sin(a), y + r.uniform(-0.02, 0.02), rad * np.cos(a)), (0.95 * rad * np.sin(a), y - 0.17, 0.95 * rad * np.cos(a))]
        out.append(block(np.array(q), mix(c, DARK, r.uniform(0.15, 0.40)), mix(mix(c, top, 0.45), DUST, 0.25), 2, 22, 0.05, seed * 20 + k, much=0.8))
    for k in range(2 * n):
        a, d, s = r.uniform(0, 2 * np.pi), r.uniform(0.40, 1.15), r.uniform(0.03, 0.075)
        out.append(block(lumps(r, 10, 0.7, s, (d * np.sin(a), 0.02 + 0.5 * s, d * np.cos(a)), 0.25), mix(c, top, r.uniform(0, 1)), None, 1, 10, 0.05, k))
    return tidy(out)


@once
def stones(c, top, n=16, seed=0, hollow=0.3, big=0.11):
    """Stones in the air: a cylinder of radius 1 and height 1; raise it, let it fall, turn it. Large ones and many crumbs. Of crystal when `c` is ROSE."""
    r = np.random.default_rng(seed)
    out = []
    glass = np.allclose(c, ROSE)
    for k in range(int(2.2 * n)):
        a, d = 2.39996 * k, np.sqrt(r.uniform(hollow ** 2, 1))
        s = big * (r.uniform(0.55, 1.0) if k < 0.45 * n else r.uniform(0.10, 0.38))
        at = np.array((d * np.sin(a), r.uniform(0.05, 1), d * np.cos(a)))
        if glass:
            out.append(gem(r, 2.0 * s, 0.5 * s, c, top, at, about(unit(r.normal(size=3)), r.uniform(0, 180))))
        else:
            out.append(block(lumps(r, 11, r.uniform(0.55, 0.9), s, at, 0.28), mix(c, top, r.uniform(0, 0.5)), top, 2 if s > 0.5 * big else 1, 12, 0.08, k, much=0.4))
    return tidy(out)


# ---- the mountain that gets up: a body and two arms, each its own mesh, so that it can strike


def settle(parts, reach=0.05):
    """Stones that lie on each other: what stands close to another one gets no light."""
    from scipy.spatial import cKDTree
    trees = [cKDTree(p.v) for p in parts]
    for i, p in enumerate(parts):
        dark = np.zeros(len(p.v))
        for j, t in enumerate(trees):
            if j != i and np.linalg.norm(p.v.mean(0) - parts[j].v.mean(0)) < 1.2:
                d, k = t.query(p.v + 0.6 * reach * p.n, distance_upper_bound=2 * reach)
                near = np.isfinite(d)
                back = np.zeros(len(p.v))
                back[near] = np.clip(1 - d[near] / (1.6 * reach), 0, 1)
                dark = np.maximum(dark, back)
        p.flow[:, 0] = np.clip(np.maximum(p.flow[:, 0], 0.85 * dark), 0, 1)
    return parts


BLUSH, WOOL = lin(232, 140, 158), lin(238, 228, 224)


def muffs(r, out, at, s, up=0.265):
    """What it wears on its ears, to please her: two cushions of rose quartz in white stone, and a band of rose stones that hold each other, `up` over its ears."""
    for k in (-1, 1):
        out.append(block(ball(r, 0.105 * s, np.add(at, (k * 0.245 * s, 0, 0))), BLUSH, None, 2, 10, 0.03, 3, 0, gloss=0.55))
        out.append(block(ball(r, 0.122 * s, np.add(at, (k * 0.195 * s, 0, 0))), WOOL, None, 2, 9, 0.14, 4, 0))
    for i, a in enumerate(np.radians(np.linspace(-80, 80, 19))):
        q = lumps(r, 10, 0.9, 0.031 * s, (0, 0, 0), 0.08) * [1.25, 1, 1.35]
        q = spin(about((0, 0, 1), -np.degrees(a) + 14 * (-1) ** i), q)
        out.append(block(q + np.add(at, (0.215 * s * np.sin(a), up * np.cos(a) * s, 0)), BLUSH, None, 1, 9, 0.06, 5, 0, gloss=0.5))


@once
def giant(c, top, seed=4):
    """Its body from the waist up, 1 high, looking to +z: slabs of basalt for a back, red rock for a chest, moss on the shoulders, two eyes of gold deep in their holes, crystals."""
    r = np.random.default_rng(seed)
    out = []
    red = mix(c, LATERITE, 0.55)
    for i, (x, y, z, s, f, n) in enumerate(((0, 0.12, -0.04, 0.30, 0.75, 3), (0, 0.32, 0, 0.32, 0.72, 3), (-0.21, 0.46, -0.03, 0.21, 0.85, 3), (0.21, 0.46, -0.03, 0.21, 0.85, 3), (-0.13, 0.41, 0.13, 0.17, 0.85, 3), (0.13, 0.41, 0.13, 0.17, 0.85, 3),
                                            (0, 0.54, -0.10, 0.24, 0.8, 3), (0, 0.24, 0.20, 0.13, 0.7, 2), (-0.17, 0.22, 0.13, 0.13, 0.8, 2), (0.17, 0.22, 0.13, 0.13, 0.8, 2), (0, 0.60, 0.06, 0.13, 0.7, 2))):
        out.append(block(lumps(r, 15, f, s, (x, y, z), 0.13), red if z > 0.1 else mix(c, LATERITE, 0.12), top, n, 26, 0.05, 30 + i, moss=0.95 if y > 0.4 and z < 0.1 else 0.45, much=0.35))
    for k in (-1, 1):
        for i in range(4):                                                              # columns stand on its shoulders
            h = r.uniform(0.15, 0.27)
            q = pipe(r, h, 0.044, BASALT, TOP)
            t = about((0, 0, 1), -k * (10 + 15 * i))
            q.v, q.n = spin(t, q.v) + [k * (0.13 + 0.075 * i), 0.57 - 0.045 * i, -0.09 - 0.03 * (i % 2)], spin(t, q.n)
            out.append(q)
        for h, w, x, t in ((0.17, 0.032, 0.26, 30), (0.11, 0.024, 0.30, 52), (0.10, 0.022, 0.23, 8)):
            out.append(gem(r, h, w, ROSE, QUARTZ, (k * x, 0.56, 0.06), about((0, 0, 1), -k * t)))
    head = np.array([0, 0.755, 0.05])
    s = np.array([[x * w, y, z * d] for y, w, d in ((-0.155, 0.115, 0.10), (-0.02, 0.165, 0.13), (0.12, 0.150, 0.12), (0.165, 0.10, 0.10)) for x, z in ((-1, 0.6), (-0.6, 1), (0.6, 1), (1, 0.6), (1, -0.8), (-1, -0.8))])
    out.append(block(s + head, mix(c, PALE, 0.14), top, 3, 18, 0.07, 50, moss=0.9, much=0.3))
    out.append(block(np.array([[x, y, z] for x in (-0.158, 0.158) for y, z in ((0.030, 0.09), (0.090, 0.08), (0.036, 0.190), (0.074, 0.180))]) + head, mix(c, DARK, 0.15), top, 2, 16, 0.10, 51, moss=0.5))      # the brow
    out.append(block(np.array([[x * w, y, z] for w, y, z in ((0.09, -0.175, 0.08), (0.115, -0.085, 0.165), (0.080, -0.160, 0.170), (0.12, -0.09, 0.05)) for x in (-1, 1)]) + head, mix(c, PALE, 0.25), None, 2, 14, 0.09, 52))      # a jaw
    out.append(block(np.array([[x, y, z] for x in (-0.026, 0.026) for y, z in ((0.03, 0.11), (-0.055, 0.12), (0.028, 0.165), (-0.050, 0.195))]) + head, mix(c, PALE, 0.1), None, 2, 12, 0.08, 53))      # a nose
    for k in (-1, 1):                                                                   # cheeks round the holes, and the light in them
        out.append(block(lumps(r, 14, 0.7, 0.060, head + [k * 0.095, -0.055, 0.118], 0.12), mix(c, PALE, 0.12), None, 2, 12, 0.08, 54 + k))
        out.append(block(ball(r, 0.036, head + [k * 0.070, 0.008, 0.118], 0.55), GOLD, None, 1, 8, 0.0, 1, 0, kind=GLOW, worn=0))
    muffs(r, out, head + [0, 0.015, 0.01], 0.86, 0.20)
    return tidy(settle(out))


@once
def giant_arm(c, top, seed=7, side=1):
    """An arm of the mountain, its shoulder on the origin, hanging along -y, 0.9 long, bent a little forward, a fist of blocks at its end. Raise it with the pitch."""
    r = np.random.default_rng(seed)
    out = []
    for i, (x, y, z, s, f) in enumerate(((0, -0.02, 0, 0.155, 0.95), (0, -0.17, 0.01, 0.125, 1.15), (0, -0.33, 0.03, 0.115, 0.95), (0, -0.47, 0.07, 0.140, 1.10), (0, -0.60, 0.11, 0.150, 0.85), (0.08, -0.26, 0.05, 0.07, 1.2), (-0.09, -0.52, 0.10, 0.08, 1.2))):
        out.append(block(lumps(r, 14, f, s, (x * side, y, z), 0.12), mix(c, LATERITE, 0.15 + 0.5 * (-y)), top, 3 if s > 0.12 else 2, 26, 0.05, 70 + i, moss=0.8 if i < 2 else 0.3, much=0.3))
    m = np.array([0, -0.77, 0.15])
    out.append(block(np.array([[x, y, z] for x in (-0.13, 0.13) for y in (-0.10, 0.10) for z in (-0.10, 0.09)]) * r.uniform(0.92, 1.06, (8, 1)) + m, mix(c, LATERITE, 0.5), top, 2, 14, 0.09, 80, much=0.2))
    for i in range(4):                                                                  # four fingers shut, a thumb over them
        q = np.array([[x, y, z] for x in (-0.031, 0.031) for y, z in ((-0.125, 0.02), (-0.105, 0.155), (-0.02, 0.175), (0.05, 0.12), (0.03, 0.04))]) * r.uniform(0.94, 1.05, (10, 1))
        out.append(block(q + m + [(-0.099 + 0.066 * i), 0, 0], mix(LATERITE, c, 0.35 + 0.15 * (i % 2)), None, 2, 12, 0.08, 81 + i))
    q = np.array([[x, y, z] for x in (-0.09, 0.05) for y, z in ((-0.03, 0.165), (0.03, 0.150), (-0.02, 0.215), (0.02, 0.205))])
    out.append(block(q * [side, 1, 1] + m + [side * -0.02, 0.055, 0], mix(LATERITE, c, 0.4), None, 2, 12, 0.08, 88))
    out.append(gem(r, 0.15, 0.030, ROSE, QUARTZ, (side * 0.11, -0.44, 0.06), about((0, 0, 1), -side * 62)))
    return tidy(settle(out))


@once
def pebble(c, top, seed=3):
    """A small one, 1 high: a round stone that has eyes, two feet, two stumps of arms, moss for hair, and the same thing on its ears as she has."""
    r = np.random.default_rng(seed)
    pale = mix(c, PALE, 0.35)
    out = [block(ball(r, 0.40, (0, 0.50, 0), 0.98), pale, top, 3, 9, 0.06, 90, 1, moss=1.0, much=0.3)]
    for k in (-1, 1):
        out.append(block(ball(r, 0.155, (k * 0.17, 0.115, 0.05), 0.75, 0.06), c, None, 2, 10, 0.07, 91 + k, 0))
        out.append(block(ball(r, 0.095, (k * 0.43, 0.38, 0.06), 1.25, 0.06), c, None, 2, 10, 0.07, 95 + k, 0))
        for s, z, col in ((0.078, 0.358, DARK), (0.024, 0.420, WHITE)):
            up = 0.036 if s < 0.05 else 0
            out.append(block(ball(r, s, (k * 0.145 + 0.66 * up, 0.56 + up, z), 1.25, 0.0), col, None, 2 if up == 0 else 1, 7, 0.0, 1, 0, gloss=0.96, worn=0))
    w = []
    muffs(r, w, (0, 0.56, 0), 1.85, 0.20)
    return tidy(settle(out + w, 0.06))


# ---- blows


def raise_(c, mesh, t, at, size, until, turn=(0, 0, 0), deep=1.05, quick=0.10, back=0.35):
    """Out of the ground, a little too high, and it stands; then the ground takes it back. size: one number or three (its height in the middle)."""
    x, y, z = at
    s = np.broadcast_to(np.asarray(size, float), 3)
    h = s[1] * deep
    c.fx(mesh, (t, (x, y - h, z), tuple(s), turn), (t + quick, (x, y + 0.05 * s[1], z), tuple(s), turn, "out"), (t + 2 * quick, (x, y - 0.01, z), tuple(s), turn, "io"), (until - back, (x, y - 0.01, z), tuple(s), turn), (until, (x, y - h, z), tuple(s), turn, "in"))


def burst(c, t, at, size=0.7, high=0.8, long=1.0, seed=0, n=16, big=0.11, colours=(LATERITE, PALE), turn=70):
    """Stones thrown up that fall back, and the dust they leave."""
    x, y, z = at
    # Few meshes for many bursts (they are the heaviest thing in the file): the nearest of three sizes, turned another way each time.
    m = stones(*colours, 11 if n < 13 else 18, seed % 2 if n < 13 else seed % 3, 0.25, 0.07 if big < 0.08 else 0.10)
    yaw = 50 * seed
    c.fx(m, (t, (x, y - 0.10, z), (0.15 * size, 0.05, 0.15 * size), (0, yaw, 0)), (t + 0.36 * long, (x, y, z), (0.8 * size, high, 0.8 * size), (0, yaw + 0.5 * turn, 0), "out"), (t + 0.85 * long, (x, y - 0.02, z), (1.25 * size, 0.03, 1.25 * size), (0, yaw + turn, 0), "in"), (t + long, (x, y - 0.16, z), (1.25 * size, 0.02, 1.25 * size), (0, yaw + turn, 0), "lin"))
    pw.dust(c, t, at, DUST, 0.9 * size, 1.1 * long, seed, 9, 0.38)


def crater(c, t, at, size=0.8, until=1.5, seed=0, glow=GOLD, light=0.4):
    """A blow on the floor: plates stand up, light in the splits, stones, a ring."""
    x, y, z = at
    m = plates(LATERITE, RUST, seed % 3)
    c.fx(m, (t, (x, y - 0.12 * size, z), (0.4 * size, 0.1, 0.4 * size)), (t + 0.08, (x, y, z), (size, 0.75 * size, size), None, "out"), (t + 0.20, (x, y, z), (size, 0.55 * size, size)), (until - 0.4, (x, y, z), (size, 0.55 * size, size)), (until, (x, y - 0.20 * size, z), (size, 0.4 * size, size), None, "in"))
    pw.split(c, t, at, glow, 1.15 * size, until, seed, 9, light)
    pw.shock(c, t, at, PALE, 1.9 * size, 0.6)
    burst(c, t, at, size, 0.7 * size + 0.15, 1.0, seed, 14)


def listen(c, t, at, colour=GOLD, size=1.6, n=3, gap=0.16, long=0.9):
    """What she hears: thin rings that leave her foot and run over the ground."""
    for k in range(n):
        a = t + gap * k
        c.fx(fx.ring(colour, 0.10), (a, at, 0.05), (a + long, at, (size, 0.35, size), None, "lin"), fade=[(a, 0), (a + 0.08, 0.85), (a + 0.6 * long, 0.5), (a + long, 0)])


