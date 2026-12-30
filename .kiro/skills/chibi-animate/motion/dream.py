"""Illusions: a world lent through a headset. Light drawn with a ruler (frames, grids, cubes, a lens), copies of the figure made of light, glass that breaks, butterflies.
What makes it an illusion and not a laser show: every blow is something that was never there (a copy, a room, a pane), it lets itself be believed first, then it opens and shows it was light.
Forms stand in the plane x-y and look to the front (+z), radius 1, unless said otherwise. No known technique, sign or eye of a film or a comic is used: her "eye" is a lens with blades, as in a camera."""
import os

import numpy as np

from . import fx
from . import powers as pw
from .fx import BODY, FLAT, SHELL, SHEET, WHITE, fade, grid, join, lin, mix, moved, once, part, tube
from .turns import about, unit

CYAN, VIOLET, ROSE, ICE, DEEP = lin(70, 200, 255), lin(140, 92, 255), lin(255, 96, 206), lin(206, 240, 255), lin(16, 10, 44)
WIRE = (0.24, 0.9, 0, 0)
STORE = os.path.join(os.path.dirname(__file__), "cast")


def wire(p, c, w=0.012, glow=3.2, heart=0.45):
    """A thread of light along p: a bright line in a soft one."""
    p = np.asarray(p, float)
    n = len(p)
    return [tube(p, np.full(n, w), [fade(mix(c, WHITE, heart), 1)] * n, 6, WIRE), tube(p, np.full(n, glow * w), [fade(c, 0.42)] * n, 6, (0.24, 0, 0, 0))]


def loop(corners, round_=0.25, n=8):
    """A closed way through corners, each one rounded."""
    q = np.asarray(corners, float)
    out = []
    for a, b, c in zip(np.roll(q, 1, 0), q, np.roll(q, -1, 0)):
        u, v = b + (a - b) * round_, b + (c - b) * round_
        t = np.linspace(0, 1, n)[:, None]
        out.append((1 - t) ** 2 * u + 2 * t * (1 - t) * b + t * t * v)
    p = np.concatenate(out)
    return np.r_[p, p[:1]]


@once
def frame(c, sides=4, w=0.020, wide=1.0, ticks=True):
    """A frame to look through: 4 sides (a door, `wide` against its height) or 6 (a cell)."""
    a = 2 * np.pi * (np.arange(sides) + 0.5) / sides
    q = np.c_[np.sin(a), np.cos(a), 0 * a]
    if sides == 4:
        q = np.sign(q) * [wide, 1, 0]
    out = wire(loop(q, 0.12 if sides == 4 else 0.10), c, w)
    if ticks:                                                                           # small marks in its corners, as in a viewfinder
        for x in q:
            i = x * 0.86
            out += wire([i, i * [0.80, 1, 1]], c, 0.6 * w, 2.2) + wire([i, i * [1, 0.80, 1]], c, 0.6 * w, 2.2)
    return join(out)


@once
def floor(c, n=9, w=0.0045):
    """A grid laid on the ground, radius 1: lines that die far from the middle. Drawn from the middle outwards."""
    out = []
    for k in range(-n, n + 1):
        d = k / n
        L = np.sqrt(max(0, 1 - d * d))
        if L < 0.12:
            continue
        t = np.linspace(-L, L, 25)
        r = np.hypot(t, d)
        for turn in (0, 1):
            cols = np.array([[fade(mix(c, WHITE, m), a * (1 - x) ** 0.8) for x in r] for m, a in ((0, 0), (0, 0.45), (0.5, 0.95), (0, 0.45), (0, 0))])
            rows = [np.c_[t, 0 * t, 0 * t + d + s * w] if turn else np.c_[0 * t + d + s * w, 0 * t, -t] for s in (-3.2, -1, 0, 1, 3.2)]
            p = grid(rows, cols, FLAT, closed=False, along="cols")
            p.flow[:, 0] = np.hypot(p.v[:, 0], p.v[:, 2])
            out.append(p)
    return join(out)


@once
def wall(c, nx=6, ny=8, w=0.006):
    """An upright grid, half width 1, from y 0 to 2, its top dying. Drawn from the ground up."""
    out = []
    for x in np.linspace(-1, 1, nx + 1):
        t = np.linspace(0, 2, 13)
        cols = np.array([[fade(mix(c, WHITE, m), a * (1 - 0.5 * y) ** 0.7) for y in t] for m, a in ((0, 0), (0, 0.45), (0.5, 0.9), (0, 0.45), (0, 0))])
        p = grid([np.c_[0 * t + x + s * w, t, 0 * t] for s in (-3, -1, 0, 1, 3)], cols, FLAT, closed=False, along="cols")
        out.append(p)
    for y in np.linspace(0, 2, ny + 1)[:-1]:
        t = np.linspace(-1, 1, 3)
        k = (1 - 0.5 * y) ** 0.7
        p = grid([np.c_[t, 0 * t + y + s * w, 0 * t] for s in (-3, -1, 0, 1, 3)], [fade(mix(c, WHITE, m), a * k) for m, a in ((0, 0), (0, 0.45), (0.5, 0.9), (0, 0.45), (0, 0))], FLAT, closed=False)
        p.flow[:, 0] = y / 2
        out.append(p)
    return join(out)


def _cube(c, look, a=1.0, half=1.0):
    v, f = [], []
    for k in range(3):
        for s in (-1, 1):
            q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
            p = np.insert(q, k, s, 1) * half
            f += [(len(v), len(v) + 1, len(v) + 2), (len(v), len(v) + 2, len(v) + 3)] if (s > 0) == (k != 1) else [(len(v), len(v) + 2, len(v) + 1), (len(v), len(v) + 3, len(v) + 2)]
            v += list(p)
    p = part(v, f, fade(c, a), look)
    return p


@once
def voxels(n=60, seed=0, big=0.035, colours=(CYAN, VIOLET, ICE)):
    """Small cubes in a cylinder of radius 1, 1 high: what she is made of while she loads."""
    r = np.random.default_rng(seed)
    out = []
    for i in range(n):
        a, d = r.uniform(0, 2 * np.pi), np.sqrt(r.uniform(0.02, 1))
        q = moved(_cube(mix(colours[i % len(colours)], WHITE, r.uniform(0, 0.5)), (0.10, 0.2, 0.4, 0), 0.9), big * r.uniform(0.25, 1) ** 1.5, (d * np.sin(a), r.uniform(0, 1), d * np.cos(a)), about(unit(r.normal(size=3)), r.uniform(0, 90)))
        q.flow[:, 0] = q.v[:, 1]
        out.append(q)
    return join(out)


@once
def box(c, w=0.014, inner=0.0):
    """A cube of threads, half side 1; `inner`: a smaller one inside it, joined by its corners (it cannot be built: that is the point)."""
    q = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    e = [(i, j) for i in range(8) for j in range(i) if np.abs(q[i] - q[j]).sum() == 2]
    out = [s for i, j in e for s in wire([q[i], q[j]], c, w, 3)]
    if inner:
        out += [s for i, j in e for s in wire([inner * q[i], inner * q[j]], mix(c, ROSE, 0.6), 0.8 * w, 3)] + [s for p in q for s in wire([p, inner * p], c, 0.5 * w, 3)]
    return join(out)


@once
def visor(c, white, glass):
    """Her headset, made of light and matter, for somebody else's head: open to the back (-z), half width 1, looking to +z."""
    a = np.radians(np.linspace(-118, 118, 41))
    out = []
    high = 0.34 - 0.10 * smooth(np.abs(np.degrees(a)), 25, 75)
    drop = -0.16 * smooth(np.abs(np.degrees(a)), 45, 110)
    way = lambda r, y: np.c_[r * np.sin(a), drop + y * high, r * np.cos(a)]
    rows = [way(1.00, -1), way(1.10, -0.96), way(1.15, -0.6), way(1.16, 0), way(1.15, 0.6), way(1.10, 0.96), way(1.00, 1)]
    out.append(grid(rows, [fade(white, 1)] * 7, BODY, closed=False))
    g = np.abs(np.degrees(a)) < 62
    rows = [way(1.13, -0.62)[g], way(1.185, -0.40)[g], way(1.20, 0)[g], way(1.185, 0.40)[g], way(1.13, 0.62)[g]]
    out.append(grid(rows, [fade(mix(glass, c, k), 1) for k in (0.05, 0.12, 0.30, 0.55, 0.30)], BODY, closed=False))
    for y in (-1, 1):
        out += wire(way(1.10, 1.0 * y), c, 0.030, 2.4)
    for s in (-1, 1):
        t = np.linspace(0, 2 * np.pi, 25)
        p = np.c_[0 * t + s * 1.12, drop[0] + 0.30 * np.cos(t), -0.10 + 0.30 * np.sin(t)]
        out += wire(p, c, 0.028, 2.4)
        out.append(moved(fx.ball(fade(white, 1), BODY, 16, 9), np.array([0.10, 0.27, 0.27]), (s * 1.06, drop[0], -0.10)))
    p = join(out)
    p.look[:, 3] = np.where(p.look[:, 3] > 0.9, 1, 0)
    return p


def smooth(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@once
def lens(c, c2, blades=8, open_=0.34, seed=0):
    """The great lens: blades that close on a hole (`open_`), rings with marks round it. Three of them turned against each other make it alive."""
    out = []
    for k in range(blades):
        a = 2 * np.pi * k / blades
        t = np.linspace(0, 1, 14)
        inner = np.c_[(open_ + (0.80 - open_) * t) * np.sin(a + 0.95 * t), (open_ + (0.80 - open_) * t) * np.cos(a + 0.95 * t), 0 * t]
        b = a + 2 * np.pi / blades
        outer = np.c_[(open_ + (0.80 - open_) * t) * np.sin(b + 0.95 * t), (open_ + (0.80 - open_) * t) * np.cos(b + 0.95 * t), 0 * t]
        rows = [inner + (outer - inner) * x for x in (0, 0.10, 0.45, 1)]
        out.append(grid(rows, [fade(mix(c, WHITE, 0.5), 0.75), fade(c, 0.42), fade(mix(c, c2, 0.7), 0.16), fade(c2, 0.03)], FLAT, closed=False, noise=(0.4, 0.3), along="cols"))
        out += wire(inner, c, 0.007, 3)
    t = np.linspace(0, 2 * np.pi, 73)
    for r, w in ((0.82, 0.012), (0.97, 0.016)):
        out += wire(np.c_[r * np.sin(t), r * np.cos(t), 0 * t], c if r > 0.9 else c2, w, 3)
    for k in range(48):
        a = 2 * np.pi * k / 48
        d = np.array([np.sin(a), np.cos(a), 0])
        out += [tube(np.array([d * 0.85, d * (0.94 if k % 4 == 0 else 0.89)]), np.full(2, 0.006), [fade(mix(c, WHITE, 0.4), 0.9)] * 2, 4, WIRE)]
    return join(out)


@once
def ringed(c, n=3, seed=0):
    """Arcs of a gauge, radius 1: pieces of circles of different lengths. Turned one way while the lens turns the other."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a, L = 2 * np.pi * (k + r.uniform(0, 0.4)) / n, r.uniform(0.9, 1.6)
        t = np.linspace(a, a + L, 22)
        out += wire(np.c_[np.sin(t), np.cos(t), 0 * t], c, 0.018, 2.6)
        out += wire(np.c_[1.07 * np.sin(t[4:-4]), 1.07 * np.cos(t[4:-4]), 0 * t[4:-4]], c, 0.007, 2.6)
    return join(out)


def _cells(n, seed):
    """Triangles that tile a disc: from the middle, uneven, as glass breaks."""
    from scipy.spatial import Delaunay
    r = np.random.default_rng(seed)
    q = [(0.05 * r.normal(), 0.05 * r.normal())]
    for k, (d, m) in enumerate(((0.22, 5), (0.5, 8), (0.78, 11), (1.0, 14))):
        a = 2 * np.pi * (np.arange(m) + 0.5 * (k % 2) + r.uniform(-0.25, 0.25, m)) / m
        q += list(np.c_[d * np.sin(a), d * np.cos(a)] * (1 + r.uniform(-0.06, 0.06, (m, 1)) * (d < 1)))
    q = np.array(q)
    return q, Delaunay(q).simplices


@once
def pane(c, c2, burst=0.0, seed=0, a=0.55):
    """A pane of glass that holds a picture of another world; burst > 0: the same one in pieces, thrown to +z and outwards. Show the whole one, then the broken one at the same place."""
    r = np.random.default_rng(seed + 7)
    q, tri = _cells(0, seed)
    out = []
    for t in tri:
        p = np.c_[q[t], np.zeros(3)]
        m = p.mean(0)
        col = mix(mix(c, c2, 0.5 + 0.5 * np.sin(3 * m[0] + 2.4 * m[1] + seed)), WHITE, r.uniform(0.05, 0.45))
        k = 1.0
        if burst:
            p = _turned((p - m) * 0.92, r)
            d = np.linalg.norm(m)
            m = m * (1 + burst * r.uniform(0.35, 0.9)) + [0, burst * r.uniform(-0.25, 0.25), burst * r.uniform(0.1, 0.9) * (1.2 - 0.6 * d)]
            p = p + m
            k = 1.25
        f = [(0, 1, 2)]
        out.append(part(p, f, fade(col, min(1, k * a)), (0, 0.15, 0, 0)))
        e = np.r_[p, p[:1]]
        for i in range(3):
            out.append(tube(e[i:i + 2], np.full(2, 0.0055), [fade(mix(col, WHITE, 0.6), 0.85)] * 2, 4, WIRE))
    s = join(out)
    s.flow[:, 0] = np.clip(np.hypot(s.v[:, 0], s.v[:, 1]), 0, 1) if not burst else 0.5
    return s


def _turned(p, r):
    from .turns import spin
    return spin(about(unit(r.normal(size=3)), r.uniform(20, 150)), p)


@once
def butterfly(c, edge):
    """Wings open flat in the plane x-z (its back up, its head to +z), half span 1. Beaten by its scale along x."""
    out = []
    for s in (-1, 1):
        for shape in ([(0.02, 0.10), (0.30, 0.62), (0.72, 0.92), (1.0, 0.80), (0.94, 0.42), (0.62, 0.10), (0.05, 0.0)], [(0.04, 0.02), (0.55, 0.04), (0.78, -0.22), (0.66, -0.62), (0.40, -0.72), (0.16, -0.40), (0.02, -0.12)]):
            q = np.array(shape)
            from scipy.interpolate import splev, splprep
            k, _ = splprep(np.r_[q, q[:1]].T, s=0, per=True)
            p = np.stack(splev(np.linspace(0, 1, 33), k), 1)
            root = np.array([0.03, 0.06 if q[1, 1] > 0.1 else -0.06])
            rows = [np.c_[s * (root[0] + (p[:, 0] - root[0]) * x), 0.10 * (x * p[:, 0]) ** 2, root[1] + (p[:, 1] - root[1]) * x] for x in (0.02, 0.35, 0.68, 0.86, 0.93, 1.0)]
            v = 0.75 + 0.25 * np.cos(np.linspace(0, 14 * np.pi, 33))                       # veins
            cols = np.array([[fade(col, a * y) for y in v] for col, a in ((mix(c, WHITE, 0.7), 1), (mix(c, WHITE, 0.2), 1), (mix(c, edge, 0.35), 1), (edge, 0.95), (mix(edge, WHITE, 0.8), 1.0), (edge, 0.0))])
            out.append(grid(rows, cols, FLAT, closed=False, along="cols"))
    out.append(tube([(0, 0.01, -0.30), (0, 0.03, 0.02), (0, 0.02, 0.22)], [0.012, 0.035, 0.018], [fade(WHITE, 1)] * 3, 6, WIRE))
    return join(out)


@once
def swarm(c, edge, n=14, seed=0, size=0.13):
    """Butterflies in a ball of radius 1, each with its own turn and its wings half closed."""
    r = np.random.default_rng(seed)
    m = butterfly(c, edge)
    out = []
    for _ in range(n):
        u = unit(r.normal(size=3)) * r.uniform(0.35, 1) ** 0.6
        q = moved(m, np.array([r.uniform(0.45, 1), 1, 1]) * size * r.uniform(0.6, 1.2), (0, 0, 0), about((1, 0, 0), r.uniform(20, 80)))
        out.append(moved(q, 1.0, u, about((0, 1, 0), r.uniform(0, 360))))
    return join(out)


@once
def bars(c, n=9, seed=0):
    """A picture that slips: flat strips of light, half width 1, 1 high, each pushed aside."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        y, h, x = (k + r.uniform(0.1, 0.9)) / n, r.uniform(0.006, 0.030), r.uniform(-0.45, 0.45)
        L = r.uniform(0.25, 0.9)
        col = (c, ROSE, ICE)[k % 3]
        out.append(part([(x - L, y - h, 0), (x + L, y - h, 0), (x + L, y + h, 0), (x - L, y + h, 0)], [(0, 1, 2), (0, 2, 3)], fade(col, 0.7)))
    return join(out)


@once
def ghost(name, c, c2, power=1.0):
    """A copy of the figure made of light (`cast/NAME.npz`, written by `freeze`): bright on its outline, clear inside, lines of a screen across it. Drawn from the feet up."""
    d = np.load(os.path.join(STORE, name + ".npz"))
    v, f, col = d["v"].astype(float) / 8192, d["f"].astype(np.int64), d["c"].astype(float) / 255
    h = v[:, 1] / v[:, 1].max()
    tone = col @ [0.3, 0.6, 0.1]
    own = np.array([mix(mix(c, c2, x), WHITE, 0.25 * y) for x, y in zip(h, tone)])
    own[:, 3] = np.clip(0.26 + 0.34 * tone, 0, 1) * power                              # weak: her front and her back add up, and white is not a colour
    n = d["n"].astype(float) / 127
    return part(v, f, own, (0, 0, 0.9, 0), np.c_[h, 0 * h + 0.5, 0 * h + 0.35, 0 * h + 0.6], unit(n))


def freeze(who, src, name, extra=None, points=2600):
    """Writes `cast/NAME.npz`: the figure in one pose, made light enough to be shown six times. Needs bpy.
    python -c "from motion import dream; dream.freeze('nofy', 'light.glb', 'nofy_guard')"   (from .kiro/skills/chibi-animate/)"""
    import bpy

    from .still import frozen
    model, _ = frozen(who, src, extra)
    keep = [p for p in model.parts if not p.name.startswith(("plinth", "hair_in", "crease", "top_choker", "hair_t", "hair_w", *("hair_%s%d" % (s, i) for s in "rl" for i in range(4, 20)), "hat_disc", "hat_button"))]     # layers under layers burn white
    v, f, c = np.concatenate([p.v for p in keep]), [], np.concatenate([p.c[:, :3] for p in keep])
    k = 0
    for p in keep:
        f.append(p.f + k)
        k += len(p.v)
    m = bpy.data.meshes.new("g")
    m.from_pydata(v.tolist(), [], np.concatenate(f).tolist())
    m.color_attributes.new("c", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[c, np.ones(len(c))].astype("f4").ravel())
    o = bpy.data.objects.new("g", m)
    bpy.context.collection.objects.link(o)
    o.modifiers.new("w", "WELD").merge_threshold = 1e-5
    o.modifiers.new("d", "DECIMATE").ratio = min(1, 2 * points / sum(len(x) for x in f))
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles()
    V = np.array([x.co for x in e.vertices])
    N = np.array([x.normal for x in e.vertices])
    F = np.array([x.vertices for x in e.loop_triangles])
    C = np.empty(4 * len(V), "f4")
    e.color_attributes["c"].data.foreach_get("color", C)
    np.savez_compressed(os.path.join(STORE, name + ".npz"), v=np.round(V * 8192).astype("i2"), n=np.round(N * 127).astype("i1"), f=F.astype("u2"), c=np.round(np.clip(C.reshape(-1, 4)[:, :3], 0, 1) * 255).astype("u1"))
    bpy.data.objects.remove(o)
    return len(V)


# ---- whole blows


def flutter(c, t0, t1, way, colour, edge, size=0.10, beat=0.11, seed=0):
    """One butterfly along `way` (places), its wings beaten, its nose where it goes."""
    way = np.array(way, float)
    n = max(2, int((t1 - t0) / beat))
    u = np.linspace(0, 1, n + 1)
    p = np.stack([np.interp(u, np.linspace(0, 1, len(way)), way[:, k]) for k in range(3)], 1)
    p[:, 1] += 0.018 * np.sin(np.arange(n + 1) * np.pi)
    d = np.gradient(p, axis=0)
    yaw = np.degrees(np.unwrap(np.arctan2(d[:, 0], d[:, 2] + 1e-9)))
    keys = [(t0 + (t1 - t0) * x, tuple(p[i]), (size * (1.0 if i % 2 else 0.30), size, size), (-48, yaw[i], 0), "io") for i, x in enumerate(u)]
    c.fx(butterfly(colour, edge), *keys, fade=[(t0, 0), (t0 + 0.12 * (t1 - t0), 1), (t1 - 0.12 * (t1 - t0), 1), (t1, 0)])


def ground(c, t0, t1, at, size, colour=CYAN, strong=0.9, turn=0):
    """The grid runs out under everybody's feet, stays, and goes."""
    c.fx(floor(colour), (t0, at, size), (t1, at, size, (0, turn, 0), "lin"), draw=[(t0, -1, 0), (t0 + 0.5, -1, 1.05)], fade=[(t0, strong), (t1 - 0.5, strong), (t1, 0)])


def glitch(c, t, at, size=(0.5, 1.0, 1), colour=CYAN, seed=0, long=0.18, turn=(0, 0, 0)):
    """The picture slips for a moment."""
    x, y, z = at
    m = [bars(colour, 9, seed + k) for k in range(2)]
    c.fx(m[0], (t, at, size, turn), (t + 0.5 * long, (x + 0.05, y, z), size, turn, "lin"), fade=[(t, 0.9), (t + 0.5 * long, 0.7)])
    c.fx(m[1], (t + 0.5 * long, at, size, turn), (t + long, (x - 0.05, y, z), size, turn, "lin"), fade=[(t + 0.5 * long, 0.8), (t + long, 0)])


def copy(c, name, t0, t1, a, b=None, yaw=0, colours=(CYAN, VIOLET), ease="io", size=1.0, power=1.0, build=0.35, out=0.25):
    """She is there too: a copy that draws itself from the feet, goes from a to b (x, z), and goes out."""
    b = a if b is None else b
    m = ghost(name, *colours, power)
    y0, y1 = (yaw, yaw) if np.ndim(yaw) == 0 else yaw
    c.fx(m, (t0, (a[0], 0, a[1]), size, (0, y0, 0)), (t1, (b[0], 0, b[1]), size, (0, y1, 0), ease), draw=[(t0, -1, 0), (t0 + build, -1, 1.05)], fade=[(t0, 1), (t1 - out, 1), (t1, 0)])


def shatter(c, t0, t, at, size, colours=(CYAN, VIOLET), turn=(0, 0, 0), seed=0, grow=0.14, light=0.7, far=1.5, long=0.8):
    """A pane stands there from t0; at t it breaks, and its pieces fly out and fall."""
    x, y, z = at
    s = np.broadcast_to(np.array(size, float), 3)
    c.fx(pane(*colours, 0.0, seed), (t0, at, s, turn), (t, at, s, turn), draw=[(t0, -1, 0), (t0 + grow, -1, 1.05)], fade=[(t0, 0.9), (t, 1)])
    c.fx(pane(*colours, 0.5, seed), (t, at, 0.80 * s, turn), (t + 0.3 * long, at, 0.5 * far * s + 0.5 * s, turn), (t + long, (x, y - 0.35, z), far * s, (turn[0] + 14, turn[1], turn[2] + 8), "lin"), fade=[(t, 1), (t + 0.45 * long, 0.9), (t + long, 0)])
    if light:
        pw.impact(c, t, at, colours[0], 0.24 * float(s.max()) + 0.08, light, 22, seed % 3)


def tunnel(c, t0, t1, at, n=6, size=0.62, colours=(CYAN, VIOLET, ROSE), sides=4, high=2.3, spin_=90):
    """Frames that come down one after the other round somebody, each turned a little more: they fall, or so they believe."""
    x, y, z = at
    step = (t1 - t0) / (n + 2)
    for k in range(n):
        a = t0 + k * step
        c.fx(frame(colours[k % len(colours)], sides, 0.026, 1.0, False), (a, (x, y + high, z), 0.25 * size, (90, 0, 20 * k)), (a + 0.6 * step, (x, y + 0.75 * high, z), size, (90, 0, 20 * k + 0.2 * spin_), "out"), (a + 3 * step, (x, y + 0.02, z), 1.15 * size, (90, 0, 20 * k + spin_), "in"),
             fade=[(a, 0), (a + 0.5 * step, 1), (a + 2.7 * step, 1), (a + 3 * step, 0)])
