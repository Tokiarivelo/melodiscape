"""Effects as small meshes. A colour (alpha included) and two marks sit on every point; the web viewer (`apps/web/src/xr/chibi-effects.ts`) reads them:

look  (soft, hot, rim, cover)       soft: how fast the light dies towards the outline of a round form (0 a flat sheet, 1 a thin thread of light); hot: a white heart;
                                    rim: light on the outline instead (a shell); cover: 0 adds its light to the picture, 0.5 an open sheet that hides, 1 a closed body that hides
flow  (along, across, amount, speed) where the point lies on its form, 0-1 both ways: `draw` tracks uncover a form along `along`, noise runs over it (amount 0-1)

Another viewer ignores the marks and shows plain unlit shapes. Builders keep what they made: the same call gives the same mesh, written once in the file.
"""
import functools

import numpy as np

from .glb import Part
from .turns import about, between, spin, unit

FLAT, THREAD, GLOW, VEIL, SHELL = (0, 0, 0, 0), (0.30, 1, 0, 0), (0.22, 0.55, 0, 0), (0.14, 0, 0, 0), (0, 0, 1, 0)
SMOKE, SHEET, BODY = (0.11, 0, 0, 1), (0, 0, 0.35, 0.5), (0, 0, 0.55, 1)


def lin(r, g, b, a=1.0):
    """An sRGB colour (0-255) as the file wants it."""
    c = np.array([r, g, b], float) / 255
    return np.r_[np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), a]


WHITE = lin(255, 252, 240)


def fade(c, a):
    return np.r_[c[:3], a]


def mix(a, b, t):
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def once(build):
    """The same call, the same mesh (colours are arrays: turned into tuples to be remembered)."""
    kept = {}

    @functools.wraps(build)
    def made(*a, **k):
        def plain(x):
            return tuple(np.round(np.ravel(x), 6)) if isinstance(x, (np.ndarray, list, tuple)) else x
        key = (tuple(map(plain, a)), tuple(sorted((n, plain(x)) for n, x in k.items())))
        if key not in kept:
            kept[key] = build(*a, **k)
        return kept[key]
    return made


def part(v, f, c, look=FLAT, flow=None, n=None):
    v, f = np.asarray(v, float), np.asarray(f, np.int64)
    N = len(v)
    if n is None:
        n = np.zeros_like(v)
        fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        for k in range(3):
            np.add.at(n, f[:, k], fn)
        n = unit(n)
    flow = np.tile([0.5, 0.5, 0, 0], (N, 1)) if flow is None else flow
    return Part("", v, n, np.broadcast_to(np.asarray(c, float), (N, 4)).copy(), f, look=np.broadcast_to(np.asarray(look, float), (N, 4)).copy(), flow=np.asarray(flow, float))


def join(parts):
    n = np.cumsum([0] + [len(p.v) for p in parts])
    one = [np.concatenate([getattr(p, k) for p in parts]) for k in ("v", "n", "c", "look", "flow")]
    return Part("", one[0], one[1], one[2], np.concatenate([p.f + k for p, k in zip(parts, n)]), look=one[3], flow=one[4])


def moved(p, scale=1.0, at=(0, 0, 0), turn=None, along=None):
    """A copy elsewhere; along=(a, b): its 0-1 becomes a-b, so a branch is drawn after its trunk."""
    v, n, flow = p.v * scale, unit(p.n / np.broadcast_to(scale, 3)), p.flow.copy()
    if turn is not None:
        v, n = spin(turn, v), spin(turn, n)
    if along is not None:
        flow[:, 0] = along[0] + (along[1] - along[0]) * flow[:, 0]
    return Part("", v + at, n, p.c.copy(), p.f, look=p.look.copy(), flow=flow)


def grid(rows, colours, look=FLAT, closed=True, noise=(0, 0), along="rows"):
    """A surface from rows (R, K, 3) with a colour per row (R, 4) or per point; along: which way it is drawn."""
    rows = np.asarray(rows, float)
    R, K = rows.shape[:2]
    c = np.asarray(colours, float)
    c = np.repeat(c[:, None], K, 1) if c.ndim == 2 else c
    i, k = np.meshgrid(np.arange(R - 1), np.arange(K if closed else K - 1), indexing="ij")
    i, k = i.ravel(), k.ravel()
    m = (k + 1) % K
    f = np.stack([np.c_[i * K + k, i * K + m, (i + 1) * K + m], np.c_[i * K + k, (i + 1) * K + m, (i + 1) * K + k]], 1).reshape(-1, 3)          # both halves of a square together: nothing sorts them later
    r, q = np.meshgrid(np.linspace(0, 1, R), np.abs(np.linspace(-1, 1, K, endpoint=not closed)) if closed else np.linspace(0, 1, K), indexing="ij")
    a, b = (r, q) if along == "rows" else (q, r)
    flow = np.stack([a, b, np.full_like(a, noise[0]), np.full_like(a, noise[1])], -1)
    return part(rows.reshape(-1, 3), f, c.reshape(-1, 4), look, flow.reshape(-1, 4))


def lathe(profile, colours, look=FLAT, n=48, noise=(0, 0)):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    p = np.asarray(profile, float)
    return grid(np.stack([p[:, :1] * np.sin(a), np.repeat(p[:, 1:], n, 1), p[:, :1] * np.cos(a)], -1), colours, look, noise=noise)


def ball(c, look, n=14, rows=9, noise=(0, 0)):
    t = np.linspace(-np.pi / 2, np.pi / 2, rows)
    p = lathe(np.c_[np.cos(t), np.sin(t)], [c] * rows, look, n, noise)
    p.n = unit(p.v)
    return p


def tube(points, radii, colours, n=8, look=FLAT, noise=(0, 0)):
    p, r = np.asarray(points, float), np.asarray(radii, float)
    d = unit(np.gradient(p, axis=0))
    s = np.cross(d, [0.0, 0.05, 1.0])
    s = np.where(np.linalg.norm(s, axis=1, keepdims=True) < 0.2, np.cross(d, [1.0, 0, 0]), s)
    s = unit(s)
    u = np.cross(d, s)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    out = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None]
    q = grid(p[:, None] + r[:, None, None] * out, colours, look, noise=noise)
    q.n = out.reshape(-1, 3)
    return q


# --- light --------------------------------------------------------------------------------------------------------------------------------------------------------------


@once
def orb(c, heart=True):
    """A ball of light that has no edge, radius 1."""
    return join([ball(fade(c, 0.70), (0.30, 0, 0, 0), 20, 13)] + ([moved(ball(fade(mix(c, WHITE, 0.6), 1), THREAD, 16, 11), 0.5)] if heart else []))


@once
def pool(c):
    """Light lying on the ground, radius 1, strongest in the middle."""
    r = np.linspace(0.001, 1, 9)
    return lathe(np.c_[r, 0 * r], [fade(c, 0.75 * (1 - x * x) ** 2) for x in r], FLAT, 40)


@once
def beam(c, r=1.0, up=1.0, heart=True):
    """A pillar of light, radius r, height 1: no edge, threads that run through it; no heart when somebody stands in it. Drawn from the sky down."""
    h = np.linspace(1, 0, 9)
    a = [fade(c, 0.62 * min(1, 2.4 * (1 - x))) for x in h]
    inner = [fade(mix(c, WHITE, 0.6), 0.75 * min(1, 2.2 * (1 - x))) for x in h]
    foot = [fade(c, 0.5 * (1 - x) ** 3) for x in h]
    return join([lathe(np.c_[0 * h + r, h], a, VEIL, 40, (0.75, 0.55 * up)), lathe(np.c_[r * (1 + 0.8 * (1 - h) ** 6), h], foot, VEIL, 40)] + ([lathe(np.c_[0 * h + 0.45 * r, h], inner, (0.20, 0, 0, 0), 24, (0.5, 0.9 * up))] if heart else []))


@once
def cone(c, r=0.35, length=1.0):
    """A lamp's beam along +z: white at the lamp, wide and clear far away, dust in it."""
    t = np.linspace(0, 1, 12)
    out = []
    for w, a, look, noise in ((1.0, 0.80, (0.10, 0, 0, 0), (0.45, 0.10)), (0.5, 0.75, (0.16, 0, 0, 0), (0.2, 0.15))):
        p = lathe(np.c_[0.02 + r * w * t, length * t], [fade(mix(WHITE, c, min(1, 2.2 * x)), a * (1 - x) ** 1.15) for x in t], look, 36, noise)
        p.v, p.n = p.v[:, [0, 2, 1]], p.n[:, [0, 2, 1]]
        out.append(p)
    return join(out)


@once
def dome(c, a=0.8):
    """A shell of light, radius 1: clear in front, bright on its outline, veins that run over it."""
    t = np.linspace(0, np.pi / 2, 16)
    p = lathe(np.c_[np.cos(t), np.sin(t)], [fade(c, a)] * 16, SHELL, 56, (0.6, 0.35))
    p.n = unit(p.v)
    return p


@once
def ring(c, wide=0.34, n=72):
    """A shock wave on the ground, radius 1: a white edge, a tail towards the middle, a low skirt that stands up behind the edge."""
    x = np.array([1 - wide, 1 - 0.6 * wide, 1 - 0.28 * wide, 0.965, 0.985, 1.0])
    a = [0, 0.16, 0.48, 0.95, 0.75, 0]
    flat = lathe(np.c_[x, 0 * x], [fade(mix(c, WHITE, 0.8 if k == 3 else 0.0), a[k]) for k in range(6)], FLAT, n, (0.45, 0.2))
    h = np.linspace(0, 1, 5)
    skirt = lathe(np.c_[0.97 + 0.03 * h, 0.12 * h], [fade(c, 0.55 * (1 - x) ** 2) for x in h], FLAT, n, (0.8, 0.5))
    return join([flat, skirt])


@once
def star(c, points=9, seed=1):
    """A flash of impact, radius 1: needles of light all round a white heart; the same from every side."""
    r = np.random.default_rng(seed)
    out = [moved(ball(fade(c, 0.9), (0.24, 0, 0, 0), 18, 11), 0.55), moved(ball(WHITE, THREAD, 14, 9), 0.36)]
    for k in range(2 * points):
        z, a = 1 - 2 * (k + 0.5) / (2 * points), 2.39996 * k + r.uniform(0, 0.4)
        d = np.array([np.sqrt(1 - z * z) * np.cos(a), z, np.sqrt(1 - z * z) * np.sin(a)])
        L = r.uniform(0.55, 1.0)
        t = np.linspace(0, 1, 6)
        out.append(tube(d * t[:, None] * L, 0.055 * (1 - t) ** 0.8 + 0.002, [fade(mix(WHITE, c, x), 0.95 * (1 - x) ** 0.7) for x in t], 6, (0.12, 0.8, 0, 0)))
    return join(out)


@once
def sparks(c, n=26, seed=0, flat=0.55):
    """Sparks thrown out of a blow, radius 1 (grow it fast, let it fall, fade it)."""
    r = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        a, h, L = r.uniform(0, 2 * np.pi), r.uniform(0.05, 1) ** (1 / max(flat, 0.1) * 0.6), r.uniform(0.35, 1)
        d = unit(np.array([np.sin(a), 1.5 * h, np.cos(a)]))
        t = np.linspace(0, 1, 4)[:, None]
        p = d * L * (0.86 + 0.14 * t) - np.array([0, 0.12, 0]) * L * L
        out.append(tube(p, np.array([0.002, 0.008, 0.011, 0.003]), [fade(c, 0), fade(c, 0.8), fade(WHITE, 1), fade(WHITE, 0.6)], 5, (0.08, 1, 0, 0)))
    return join(out)


@once
def motes(c, n=22, seed=0, wide=1.0):
    """Points of light in a cylinder of radius 1 and height 1 (raise it slowly)."""
    r = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        a, d = r.uniform(0, 2 * np.pi), wide * np.sqrt(r.uniform(0.05, 1))
        out.append(moved(ball(fade(c, 0.95), THREAD, 8, 6), r.uniform(0.005, 0.014), (d * np.sin(a), r.uniform(0, 1), d * np.cos(a))))
    return join(out)


@once
def slash(c, sweep=150, wide=0.34):
    """The trail of a blow: a crescent of radius 1 in the upright plane x-y. White edge outside, streaks that die inwards; its head is the end of the sweep (`draw` it)."""
    n = 44
    u = np.linspace(0, 1, n)
    a = np.radians(sweep * (u - 0.5))
    k = np.sin(np.pi * np.clip(0.04 + 0.90 * u, 0, 1)) ** 0.6
    t = np.array([0, 0.05, 0.14, 0.34, 0.65, 1.0])
    rows = [np.c_[(1 - wide * k * x) * np.sin(a), (1 - wide * k * x) * np.cos(a), 0.05 * x * k] for x in t]
    head = 0.25 + 0.75 * u ** 1.3
    cols = np.array([[fade(mix(WHITE, c, m), w * h) for h in head] for m, w in ((0.6, 0.0), (0.0, 1.0), (0.35, 0.85), (0.9, 0.55), (1, 0.25), (1, 0.0))])
    p = grid(rows, cols, FLAT, closed=False, noise=(0.7, 0.6), along="cols")
    edge = tube(np.c_[0.985 * np.sin(a), 0.985 * np.cos(a), 0 * a], 0.05 * k + 0.002, [fade(c, 0.7 * h) for h in head], 8, (0.24, 0.8, 0, 0))
    return join([p, edge])


def ribbon(a, b, colour, power=1.0):
    """The surface between two ways a and b (N, 3): a white thread on b, streaks that die towards a. Its `along` is the time."""
    x = np.array([0, 0.30, 0.62, 0.86, 0.96, 1.0])
    rows = [a + (b - a) * q for q in x]
    cols = np.array([[fade(mix(colour, WHITE, m), w * power)] * len(a) for m, w in ((0, 0), (0, 0.16), (0.05, 0.40), (0.35, 0.72), (0.9, 1.0), (1, 0.0))])
    edge = tube(a + (b - a) * 0.95, np.full(len(a), 0.035), [fade(colour, 0.55 * power)] * len(a), 8, (0.24, 0.5, 0, 0))
    return join([grid(rows, cols, FLAT, closed=False, noise=(0.75, 0), along="cols"), edge])


# --- lightning ---------------------------------------------------------------------------------------------------------------------------------------------------------


def broken(a, b, r, rough=0.13, levels=6, flat=False):
    """A broken line from a to b: each half is thrown aside, by half as much every time."""
    p = np.array([a, b], float)
    size = np.linalg.norm(p[1] - p[0])
    for i in range(levels):
        m = (p[1:] + p[:-1]) / 2 + r.normal(0, rough * size * 0.56 ** i, (len(p) - 1, 3)) * [1, 0 if flat else 0.35, 1 if flat else 0.75]
        q = np.empty((2 * len(p) - 1, 3))
        q[::2], q[1::2] = p, m
        p = q
    return p


def spark_line(p, c, w, ends, thin=0.45):
    """A thread of lightning: a wide glow, a coloured body, a white wire."""
    t = np.linspace(0, 1, len(p))
    taper = 1 - (1 - thin) * t
    few = p[::2] if len(p) > 9 else p
    tf = taper[::2] if len(p) > 9 else taper
    out = [tube(few, 0.062 * w * tf, [fade(c * np.array([0.55, 0.75, 1, 1]), 0.30)] * len(few), 8, (0.24, 0, 0, 0)), tube(p, 0.0150 * w * taper, [fade(c, 0.85)] * len(p), 6, (0.14, 0.35, 0, 0)), tube(p, 0.0042 * w * taper, [mix(WHITE, c, 0.45)] * len(p), 4, (0.02, 1, 0, 0))]
    return [moved(q, along=ends) for q in out]


@once
def bolt(c, seed=0, forks=5):
    """Lightning from (0, 1, 0) down to the origin, broken at every size, with branches that branch again. Drawn from the sky down."""
    r = np.random.default_rng(1000 + seed)
    main = broken((r.uniform(-0.10, 0.10), 1.0, r.uniform(-0.05, 0.05)), (0, 0, 0), r, 0.085)
    out = spark_line(main, c, 1.0, (0, 1), 0.8)
    for k in range(forks):
        i = int(len(main) * r.uniform(0.12, 0.72))
        side = r.choice([-1, 1]) if k else 1
        way = np.array([side * r.uniform(0.5, 1.0), -r.uniform(0.6, 1.1), r.uniform(-0.5, 0.5)])
        L = r.uniform(0.18, 0.36) * (1 - 0.4 * i / len(main))
        s = i / len(main)
        b = broken(main[i], main[i] + unit(way) * L, r, 0.12, 5)
        out += spark_line(b, c, 0.5, (s, s + 0.9 * L), 0.1)
        j = len(b) // 2
        out += spark_line(broken(b[j], b[j] + unit(way * [r.uniform(-0.6, 0.4), 1, 1] + [0, 0, 0.3]) * 0.5 * L, r, 0.14, 4), c, 0.3, (s + 0.45 * L, s + 0.9 * L), 0.1)
    return join(out)


@once
def crawl(c, seed=0, arms=7):
    """Lightning that runs over the ground from the middle, radius 1."""
    r = np.random.default_rng(2000 + seed)
    out = []
    for k in range(arms):
        a = 2 * np.pi * (k + r.uniform(-0.3, 0.3)) / arms
        e = r.uniform(0.6, 1.0) * np.array([np.sin(a), 0, np.cos(a)])
        p = broken((0, 0, 0), e, r, 0.13, 5, True)
        out += spark_line(p, c, 0.55, (0, 1), 0.1)
        i = int(len(p) * r.uniform(0.3, 0.6))
        b = a + r.choice([-1, 1]) * r.uniform(0.5, 0.9)
        out += spark_line(broken(p[i], p[i] + 0.35 * np.array([np.sin(b), 0, np.cos(b)]), r, 0.15, 4, True), c, 0.3, (i / len(p), 1), 0.1)
    q = join(out)
    q.v[:, 1] = 0.25 * q.v[:, 1] + 0.012
    return q


@once
def arcs(c, seed=0, n=4):
    """Small lightning that clings to a thing: arcs over a ball of radius 1."""
    r = np.random.default_rng(3000 + seed)
    out = []
    for _ in range(n):
        a = unit(r.normal(size=3))
        b = unit(a + 0.9 * unit(r.normal(size=3)))
        p = broken(a, b, r, 0.12, 4)
        out += spark_line(unit(p) * (1 + 0.25 * np.sin(np.linspace(0, np.pi, len(p))))[:, None], c, 1.5, (0, 1), 0.4)
    return join(out)


# --- matter ------------------------------------------------------------------------------------------------------------------------------------------------------------


@once
def cloud(c, n=9, seed=0, a=0.6):
    """Smoke or dust in a disc of radius 1: puffs with no outline, darker below."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        w = 2 * np.pi * (k + r.uniform(0, 0.6)) / n
        s, d = r.uniform(0.32, 0.56), r.uniform(0.35, 0.75)
        p = ball(fade(c, a), SMOKE, 14, 9, (0.55, 0.15))
        p.c[:, :3] *= (0.72 + 0.28 * p.v[:, 1:2])
        out.append(moved(p, s, (d * np.sin(w), 0.6 * s, d * np.cos(w))))
    return join(out)


@once
def wave(c, deep, seed=0):
    """A ring of water that curls outwards, radius 1, 0.5 high: deep at its foot, light through its lip, foam that runs up."""
    r = np.random.default_rng(seed)
    n = 160
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    lift = 1 + 0.12 * np.sin(5 * a + r.uniform(0, 6)) + 0.07 * np.sin(11 * a + 1) + 0.02 * np.sin(19 * a)
    prof = np.array([(0.42, 0.0), (0.60, 0.04), (0.74, 0.13), (0.85, 0.27), (0.92, 0.39), (1.0, 0.46), (1.08, 0.465), (1.14, 0.41), (1.13, 0.345), (1.08, 0.32)])
    rows = np.stack([np.stack([(x + 0.02 * y * np.sin(9 * a)) * np.sin(a), y * lift, (x + 0.02 * y * np.sin(9 * a)) * np.cos(a)], -1) for x, y in prof])
    foam, glass = lin(236, 250, 255), mix(c, WHITE, 0.25)
    cols = [fade(deep, 0.0), fade(deep, 0.30), fade(deep, 0.52), fade(mix(deep, c, 0.6), 0.55), fade(c, 0.55), fade(glass, 0.62), fade(foam, 0.85), fade(foam, 0.9), fade(foam, 0.7), fade(foam, 0.0)]
    return grid(rows, cols, SHEET, noise=(0.85, 0.5))


@once
def drops(c, n=60, seed=0):
    """Water in the air: a crown of drops of radius 1, 1 high, small ones far, a few large ones low."""
    r = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        w, h = r.uniform(0, 2 * np.pi), r.uniform(0.08, 1) ** 0.8
        d, s = (0.72 + 0.30 * h) * r.uniform(0.85, 1.12), r.uniform(0.006, 0.015) * (1.5 - h)
        out.append(moved(ball(fade(mix(c, WHITE, r.uniform(0, 0.6)), 0.9), BODY, 7, 5), s, (d * np.sin(w), h, d * np.cos(w))))
    return join(out)


@once
def swirl(c, turns=1.6, high=1.0, r0=0.42, r1=0.62, arms=3, water=False):
    """Ribbons that climb round the figure: wind (light) or water. Drawn from the ground up."""
    out = []
    t = np.linspace(0, 1, 72)
    for k in range(arms):
        a = 2 * np.pi * (turns * t + k / arms)
        rad = r0 + (r1 - r0) * t
        w = 0.17 * np.sin(np.pi * t) ** 0.6
        s = np.array([-0.5, -0.36, -0.1, 0.2, 0.42, 0.5])
        rows = np.array([np.c_[(rad + 0.10 * w * np.cos(np.pi * x)) * np.sin(a), high * t + x * w, (rad + 0.10 * w * np.cos(np.pi * x)) * np.cos(a)] for x in s])
        e = np.sin(np.pi * t) ** 0.8
        q = (0.0, 0.5, 0.7, 0.85, 0.95, 0.0) if water else (0.0, 0.16, 0.34, 0.60, 0.95, 0.0)
        m = (0, 0, 0.1, 0.35, 0.9, 1) if water else (0, 0, 0, 0.1, 0.55, 0.4)
        cols = np.array([[fade(mix(c, WHITE, mm), qq * x) for x in e] for qq, mm in zip(q, m)])
        out.append(grid(rows, cols, SHEET if water else FLAT, closed=False, noise=(0.75, 0.9), along="cols"))
    return join(out)


@once
def tentacle(c, deep, curl=1.0, seed=0):
    """An arm of water out of the ground, 1 high, its tip curled over to the front, suckers of light on its inside."""
    t = np.linspace(0, 1, 46)
    a = np.where(t < 0.45, 0.25 * t, 0.11 + curl * 5.2 * np.clip(t - 0.45, 0, 1) ** 1.5)
    d = np.c_[0.18 * np.sin(5 * t + seed), np.cos(a), np.sin(a)]
    p = np.cumsum(d, 0) / len(t) * 1.35
    p -= p[0]
    r = 0.108 * (1 - t) ** 0.72 + 0.005
    out = [tube(p, r, [fade(mix(deep, c, 0.15 + 0.85 * x ** 1.3), 0.96) for x in t], 18, BODY, (0.55, 0.12))]
    front = unit(np.cross(np.gradient(p, axis=0), [1.0, 0, 0]))
    side = np.array([1.0, 0, 0])
    light = lin(170, 245, 255)
    for k in range(5, 40, 3):
        for s in (-1, 1):
            at = p[k] - front[k] * r[k] * 0.88 + side * s * 0.42 * r[k]
            out.append(moved(ball(fade(mix(light, WHITE, 0.4), 1), BODY, 8, 5), 0.24 * r[k], at))
    return join(out)


@once
def leaf(c, edge, n=16, wide=0.16):
    """A long palm blade of light standing on the origin, 1 high, bent a little to the front: a bright rib, veins, an edge that dies. Drawn from its foot."""
    t = np.linspace(0, 1, n)
    w = wide * np.sin(np.pi * np.clip(t * 0.94 + 0.05, 0, 1)) ** 0.7
    mid = np.c_[0 * t, t, 0.10 * t ** 2]
    s = np.array([-1, -0.86, -0.45, -0.07, 0, 0.07, 0.45, 0.86, 1])
    rows = [mid + np.c_[x * w, 0 * t, -0.35 * abs(x) * w] for x in s]
    cols = [[fade(mix(mix(c, edge, min(1, abs(x) * 1.1)), WHITE, 0.85 if x == 0 else 0), (0 if abs(x) == 1 else 0.95 if x == 0 else 0.42 + 0.3 * abs(x)) * (0.55 + 0.45 * h)) for h in t] for x in s]
    return grid(rows, np.array(cols), FLAT, closed=False, noise=(0.35, 0.35), along="cols")


@once
def fan(c, edge, leaves=11, spread=164):
    """The ravinala: blades open like a fan in the x-y plane, longest in the middle, radius 1."""
    out = [moved(orb(c), 0.16, (0, 0.02, 0.02))]
    for a in np.linspace(-spread / 2, spread / 2, leaves):
        out.append(moved(leaf(c, edge, wide=0.115), 1 - 0.18 * (abs(a) / (spread / 2)) ** 2, (0, 0, 0.012 * np.cos(np.radians(3 * a))), about((0, 0, 1), -a)))
    return join(out)


@once
def baobab(bark, crown, seed=0):
    """A baobab, 1 high: a swollen trunk with folds, bare branches up at the top, flat crowns, light at its foot."""
    r = np.random.default_rng(seed)
    prof = np.array([(0.205, 0), (0.158, 0.03), (0.138, 0.08), (0.132, 0.2), (0.140, 0.36), (0.135, 0.48), (0.112, 0.58), (0.078, 0.66), (0.02, 0.71)])
    n = 40
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    fold = 1 + 0.055 * np.sin(7 * a + r.uniform(0, 6)) + 0.03 * np.sin(13 * a + 2)
    foot = 1 + 0.18 * np.sin(5 * a + r.uniform(0, 6))
    rows = np.stack([np.stack([x * fold * mix(1, foot, max(0, 1 - y / 0.10)) * np.sin(a), np.full(n, y), x * fold * mix(1, foot, max(0, 1 - y / 0.10)) * np.cos(a)], -1) for x, y in prof])
    gold = lin(255, 196, 96)
    out = [grid(rows, [fade(mix(bark, gold, 0.55 * max(0, 1 - y / 0.22)), 1) for _, y in prof], BODY, noise=(0.6, 0))]
    for b in np.linspace(0, 2 * np.pi, 8, endpoint=False) + r.uniform(0, 1):
        e = np.array([np.sin(b), 0, np.cos(b)]) * r.uniform(0.15, 0.33) + [0, r.uniform(0.82, 0.96), 0]
        s = np.array([0.055 * np.sin(b), 0.60, 0.055 * np.cos(b)])
        m = (s + e) / 2 + [0, -0.03, 0] + 0.05 * np.array([np.sin(b), 0, np.cos(b)])
        t = np.linspace(0, 1, 8)[:, None]
        out.append(tube((1 - t) ** 2 * s + 2 * t * (1 - t) * m + t * t * e, np.linspace(0.034, 0.008, 8), [fade(bark, 1)] * 8, 8, BODY))
        for _ in range(5):
            q = ball(fade(crown, 1), BODY, 10, 7, (0.5, 0))
            q.c[:, :3] *= 0.55 + 0.45 * q.v[:, 1:2]
            out.append(moved(q, r.uniform(0.045, 0.085) * np.array([1.25, 0.55, 1.25]), e + [r.uniform(-0.07, 0.07), r.uniform(-0.005, 0.035), r.uniform(-0.07, 0.07)]))
    return join(out)


@once
def cracks(c, n=9, seed=0):
    """Splits of light in the ground, radius 1: white inside, a glow over the ground. Drawn from the middle."""
    r = np.random.default_rng(seed)
    out = []

    def split(p, w, ends):
        d = unit(np.gradient(p, axis=0))
        s = np.c_[d[:, 2], 0 * d[:, 0], -d[:, 0]]
        t = np.linspace(0, 1, len(p))
        k = (1 - t ** 1.6)[:, None] * w
        rows = [p + s * k * x + [0, 0.004 - 0.002 * abs(x), 0] for x in (-3.4, -1.2, -0.55, 0, 0.55, 1.2, 3.4)]
        cols = np.array([[fade(col, q * (1 - 0.6 * x)) for x in t] for col, q in ((c, 0), (c, 0.32), (mix(c, WHITE, 0.4), 0.9), (WHITE, 1), (mix(c, WHITE, 0.4), 0.9), (c, 0.32), (c, 0))])
        out.append(moved(grid(rows, cols, FLAT, closed=False, along="cols"), along=ends))
    for k in range(n):
        a = 2 * np.pi * (k + r.uniform(-0.25, 0.25)) / n
        e = r.uniform(0.7, 1.0) * np.array([np.sin(a), 0, np.cos(a)])
        p = broken(0.06 * unit(e), e, r, 0.10, 4, True)
        split(p, 0.030, (0, 1))
        i = r.integers(5, 11)
        b = a + r.choice([-1, 1]) * r.uniform(0.5, 1.0)
        split(broken(p[i], p[i] + r.uniform(0.18, 0.32) * np.array([np.sin(b), 0, np.cos(b)]), r, 0.12, 3, True), 0.016, (i / 16, min(1, i / 16 + 0.35)))
    return join(out)


@once
def streak(c):
    """Air torn by speed, from x = -1 to 0."""
    t = np.linspace(0, 1, 8)
    return tube(np.c_[t - 1, 0 * t, 0 * t], 0.016 * np.sin(np.pi * np.clip(0.1 + 0.85 * t, 0, 1)), [fade(mix(c, WHITE, x), 0.9 * x) for x in t], 6, (0.12, 0.6, 0, 0))


def aim(d):
    """The turn that lays the +y axis on d."""
    return between(np.array([0.0, 1, 0]), np.asarray(d, float))
