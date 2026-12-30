"""The ground, when it answers: boulders, basalt columns, needles of red rock, crystals, broken plates, thrown stones, and a mountain that gets up. Any character can use them.

Everything solid is cut in flat facets (a convex hull a stone, no two points shared), drawn in two tones with a black line round it (`cel`, `inked` of `dragon`): the look of stone in a Japanese animated film.
Looked at first: the columns of the Giant's Causeway, the needles of Bryce Canyon, amethyst, quartz and pink tourmaline, dried red earth (`chibi-figure/references/gen16-tany/src/photos`).
Never a soft light in the same mesh as stone: the viewer then draws it see-through, and the black line covers the stone. A glow is an effect of its own.
Same marks as `fx`: a thing stands on the origin, y is up, sizes about 1. `draw` cuts it hard along its height; a stone that comes out of the ground is better raised (its place), so that its foot stays hidden.

    raise_(c, mesh, t, at, size, until)      out of the ground in a tenth of a second, a bounce, and back into it
"""
import numpy as np
from scipy.spatial import ConvexHull

from . import fx
from . import powers as pw
from .dragon import INK, cel
from .fx import WHITE, join, lin, mix, once, part
from .turns import about, spin, unit

LATERITE, RUST, PALE, BASALT, MOSS, TOP = lin(176, 74, 42), lin(214, 112, 58), lin(240, 190, 140), lin(92, 82, 84), lin(122, 134, 74), lin(158, 144, 136)
ROSE, QUARTZ, GOLD, DUST = lin(238, 92, 150), lin(255, 226, 238), lin(255, 196, 84), lin(196, 142, 104)


def cut(points, colour, rim=0.25, ink=0.02, along=None, light=0.0):
    """One stone: the hull of its points, flat facets, each a shade of its own, and its black line. colour: one, or f(middle of a facet, its normal) -> colour. along: what `draw` follows (default its height)."""
    p = np.asarray(points, float)
    h = ConvexHull(p)
    f, n = h.simplices.copy(), h.equations[:, :3]
    a, b, c = (p[f[:, k]] for k in range(3))
    back = (np.cross(b - a, c - a) * n).sum(1) < 0
    f[back] = f[back][:, ::-1]
    key = np.unique(np.round(n, 2), axis=0, return_inverse=True)[1].ravel()              # two triangles of one face have one shade
    tone = 1 + 0.20 * (np.modf(np.abs(np.sin(key * 12.9898 + len(p))) * 43758.5)[0] - 0.5)
    mid = p[f].mean(1)
    face = np.array([colour(m, q) if callable(colour) else colour for m, q in zip(mid, n)])
    face = np.c_[np.clip(face[:, :3] * tone[:, None], 0, 1), np.ones(len(f))]
    way = (lambda v: v[:, 1]) if along is None else (lambda v: np.full(len(v), float(along)))
    v = p[f].reshape(-1, 3)
    flow = np.zeros((len(v), 4))
    flow[:, 0], flow[:, 1], flow[:, 2] = np.clip(way(v), 0.0, 1), 0.5, light              # light 1: no shadow falls on it (a crystal's heart, an eye)
    flow[:, 3] = -0.5                                                                      # rooted: the viewer leaves out what is still under the floor
    body = part(v, np.arange(len(v)).reshape(-1, 3), np.repeat(face, 3, 0), cel(rim), flow, np.repeat(n, 3, 0))
    if not ink:
        return [body]
    used = np.unique(f)
    new = np.full(len(p), -1)
    new[used] = np.arange(len(used))
    q = p[used]
    m = np.zeros_like(p)
    for k in range(3):
        np.add.at(m, f[:, k], n)
    m = unit(m[used])
    flow = np.zeros((len(q), 4))
    flow[:, 0], flow[:, 1], flow[:, 3] = np.clip(way(q), 0.0, 1), 0.5, -0.5
    return [body, part(q + m * ink, new[f][:, ::-1], INK, cel(0), flow, m)]


def lumps(r, n=16, flat=0.85, size=1.0, at=(0, 0, 0), rough=0.16):
    """Points of a boulder."""
    d = unit(r.normal(size=(n, 3)))
    return d * r.uniform(1 - rough, 1 + rough, (n, 1)) * np.array([1, flat, 1]) * size + at


def crusted(base, top, much=0.55):
    """What looks at the sky is another colour: earth, moss, sun."""
    return lambda m, n: mix(base, top, much * np.clip((n[1] - 0.35) / 0.4, 0, 1))


@once
def rock(c, top, seed=0, ink=0.035):
    """A boulder, radius 1, its middle on the origin."""
    return join(cut(lumps(np.random.default_rng(seed), 18), crusted(c, top), ink=ink))


def drum(r, y0, y1, r0, r1, sides=6, at=(0, 0), rough=0.05, tilt=0.0, turn=0.0):
    """Points of a slice of a column."""
    a = 2 * np.pi * (np.arange(sides) + turn) / sides
    k = 1 + r.uniform(-rough, rough, sides)
    ring = lambda y, q, lean: np.c_[at[0] + q * k * np.sin(a), y + lean * np.sin(a + 1.0) * q, at[1] + q * k * np.cos(a)]
    return np.r_[ring(y0, r0, 0), ring(y1, r1, tilt)]


def pipe(r, high, wide, c, top, at=(0, 0), ink=0.012):
    """One basalt column: drums on each other, a joint seen between two."""
    out, n = [], max(2, int(round(high / (2.6 * wide))))
    y = np.linspace(0, high, n + 1)
    y[1:-1] += r.uniform(-0.12, 0.12, n - 1) * high / n
    for i in range(n):
        last = i == n - 1
        w = wide * r.uniform(0.94, 1.0)
        out += cut(drum(r, y[i], y[i + 1], w, w * (0.93 if last else 0.99), 6, at, 0.04, 0.25 if last else 0.0), crusted(mix(c, top, 0.12 * i / n), top, 0.9), 0.2, ink)
    return out


@once
def column(c, top, seed=0, wide=0.16):
    """A basalt column, 1 high: something to stand on."""
    return join(pipe(np.random.default_rng(seed), 1.0, wide, c, top))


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
            x, z = wide * 1.76 * (q + s / 2), wide * 1.53 * s
            h = 1.0 if k == 0 else max(0.12, (1 - peak * k / rings) * r.uniform(0.62, 1.0))
            out += pipe(r, h, wide, c, top, (x, z))
    return join(out)


@once
def organ(c, top, seed=0, n=11, spread=130, wide=0.135, low=0.55):
    """A wall of columns on an arc of radius 1 round the origin, its middle towards +z: 1 high there, lower at its two ends, like the pipes of an organ. Two rows."""
    r = np.random.default_rng(seed)
    out = []
    for row, (rad, m, k0) in enumerate(((1.0, n, 1.0), (1.0 + 1.45 * wide, n + 1, 0.80))):
        for a in np.radians(np.linspace(-spread / 2, spread / 2, m)):
            h = k0 * (low + (1 - low) * np.cos(a / np.radians(spread) * np.pi) ** 0.8) * r.uniform(0.86, 1.04)
            out += pipe(r, h, wide, c, top, (rad * np.sin(a), rad * np.cos(a)))
    return join(out)


STRATA = (LATERITE, RUST, lin(196, 88, 50), PALE, RUST)


def spire(r, high, wide, lean=(0, 0), at=(0, 0), ink=0.014, colours=STRATA):
    """A needle of layered rock: slices of several reds, eaten between two, a point."""
    n = 5
    y = high * np.r_[0, 0.26, 0.50, 0.70, 0.86, 1.0]
    w = wide * np.array([1.0, 0.86, 0.66, 0.47, 0.27, 0.03])
    out, turn = [], r.uniform(0, 1)
    for i in range(n):
        x = lambda h: (at[0] + lean[0] * (h / high) ** 1.4 * high, at[1] + lean[1] * (h / high) ** 1.4 * high)
        a, b = drum(r, y[i], y[i] + 1e-4, w[i] * 1.04, w[i] * 1.04, 7, x(y[i]), 0.13, turn=turn)[:7], drum(r, y[i + 1], y[i + 1] + 1e-4, w[i + 1] * 0.90, w[i + 1] * 0.90, 7, x(y[i + 1]), 0.13, turn=turn)[:7]
        out += cut(np.r_[a, b], colours[(i + int(r.integers(0, 2))) % len(colours)], 0.22, ink)
    return out


@once
def needle(seed=0, wide=0.17):
    """One needle, 1 high."""
    return join(spire(np.random.default_rng(seed), 1.0, wide))


@once
def needles(seed=0, n=7, inward=False):
    """A crown of needles round the origin, radius about 0.55, the tallest 1 high, leaning out (or closing on the middle), little ones at their feet."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a = 2 * np.pi * (k + r.uniform(-0.2, 0.2)) / n
        d = np.array([np.sin(a), np.cos(a)])
        out += spire(r, r.uniform(0.62, 1.0), r.uniform(0.11, 0.16), d * (-0.34 if inward else 0.30), 0.50 * d)
        b = a + np.pi / n
        d = np.array([np.sin(b), np.cos(b)])
        out += spire(r, r.uniform(0.25, 0.42), r.uniform(0.07, 0.10), d * 0.35, r.uniform(0.62, 0.78) * d)
    return join(out)


def gem(r, high, wide, c, light, at=(0, 0, 0), turn=None, ink=0.012):
    """Six sides and a point, its axis on +y; the point off the middle, as they grow."""
    off = r.uniform(-0.3, 0.3, 2) * wide
    p = np.r_[drum(r, 0, 0.72 * high, 0.86 * wide, wide, 6, rough=0.10, tilt=0.35), [[off[0], high, off[1]]]]
    p = p if turn is None else spin(turn, p)
    return cut(p + at, lambda m, n: mix(c, light, 0.75 * np.clip(0.5 * n[1] + 0.5 * n[0] + 0.25, 0, 1)), 0.9, ink, light=1.0)     # light goes through it: no side of it is in the shade


@once
def crystal(c, light, seed=0, wide=0.17):
    """One crystal standing on the origin, 1 high."""
    return join(gem(np.random.default_rng(seed), 1.0, wide, c, light))


@once
def druse(c, light, seed=0, n=9):
    """Crystals that grow together out of one place, radius about 0.7, the tallest 1 high."""
    r = np.random.default_rng(seed)
    out = gem(r, 1.0, 0.16, c, light)
    for k in range(n):
        a = 2 * np.pi * (k + r.uniform(-0.25, 0.25)) / n
        e = r.uniform(24, 62)
        out += gem(r, r.uniform(0.40, 0.82), r.uniform(0.08, 0.13), c, light, (0.10 * np.sin(a), 0, 0.10 * np.cos(a)), about((np.cos(a), 0, -np.sin(a)), e))
    return join(out)


@once
def shell(c, inside, light, seed=0, n=26):
    """Half a geode, radius 1, its flat side towards +z and its middle on the origin: rough outside, crystals inside."""
    r = np.random.default_rng(seed)
    out = []
    R = 9
    for i in range(5):                                                                  # stones of the crust, on the half ball z < 0
        for k in range(R):
            t, a = np.radians(8 + 19 * i), 2 * np.pi * (k + 0.5 * (i % 2)) / R
            if i == 0 and k:
                continue
            d = np.array([np.sin(t) * np.sin(a), np.sin(t) * np.cos(a), -np.cos(t)])
            s = 0.30 if i else 0.34
            out += cut(lumps(r, 12, 0.9, s, 0.86 * d), crusted(c, PALE, 0.35), 0.15, 0.022, along=0.5)
    for k in range(n):
        t, a = np.radians(90 - 78 * np.sqrt((k + 0.5) / n)), 2.39996 * k
        d = np.array([np.sin(t) * np.sin(a), np.sin(t) * np.cos(a), -np.cos(t)])
        out += gem(r, r.uniform(0.24, 0.40), r.uniform(0.07, 0.10), inside, light, 0.72 * d, fx.aim(unit(-d + r.normal(size=3) * 0.25)), 0.010)
    return join(out)


@once
def plates(c, top, seed=0, n=9, wide=0.5):
    """The ground broken round a blow: plates that stand up on their outer edge, radius 1, a hole in the middle."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a0, a1 = (2 * np.pi * (k + x) / n for x in (r.uniform(0.02, 0.10), r.uniform(0.86, 0.98)))
        i, o, h = r.uniform(0.36, 0.52), r.uniform(0.80, 1.05), r.uniform(0.16, 0.38)
        q = []
        for rad, y in ((i, -0.06), (0.5 * (i + o), 0.45 * h), (o, h)):
            for a in (a0, (a0 + a1) / 2, a1):
                q += [(rad * np.sin(a), y + r.uniform(-0.02, 0.02), rad * np.cos(a)), (0.96 * rad * np.sin(a), y - 0.12, 0.96 * rad * np.cos(a))]
        out += cut(np.array(q), crusted(c, top, 0.9), 0.15, 0.014)
    return join(out)


@once
def stones(c, top, n=16, seed=0, hollow=0.3, big=0.11):
    """Stones in the air: a cylinder of radius 1 and height 1; raise it, let it fall, turn it."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a, d, s = 2.39996 * k, np.sqrt(r.uniform(hollow ** 2, 1)), big * r.uniform(0.35, 1.0)
        out += cut(lumps(r, 10, 0.8, s, (d * np.sin(a), r.uniform(0.05, 1), d * np.cos(a))), crusted(c, top), 0.2, 0.011)
    return join(out)


# ---- the mountain that gets up: a body and two arms, each its own mesh, so that it can strike


def muffs(r, out, at, s):
    """What it wears on its ears, to please her: two round stones and a band."""
    for k in (-1, 1):
        out += cut(lumps(r, 22, 1.0, 0.115 * s, np.add(at, (k * 0.235 * s, 0, 0)), 0.05), ROSE, 0.5, 0.012, along=0.95)
        out += cut(lumps(r, 22, 1.0, 0.125 * s, np.add(at, (k * 0.190 * s, 0, 0)), 0.04) * [1, 1, 1], QUARTZ, 0.3, 0.012, along=0.95)
    for a in np.radians(np.linspace(-72, 72, 9)):
        out += cut(lumps(r, 10, 0.9, 0.040 * s, np.add(at, (0.235 * s * np.sin(a), (0.05 + 0.265 * np.cos(a)) * s, 0)), 0.1), ROSE, 0.4, 0.010, along=0.95)


@once
def giant(c, top, seed=4):
    """Its body from the waist up, 1 high, looking to +z: slabs of basalt for a back, red rock for a chest, moss on the shoulders, two eyes of gold, crystals."""
    r = np.random.default_rng(seed)
    out = []
    for x, y, z, s, f in ((0, 0.12, -0.04, 0.30, 0.75), (0, 0.32, 0, 0.32, 0.72), (-0.20, 0.46, -0.03, 0.21, 0.85), (0.20, 0.46, -0.03, 0.21, 0.85), (-0.13, 0.42, 0.13, 0.17, 0.85), (0.13, 0.42, 0.13, 0.17, 0.85), (0, 0.52, -0.10, 0.24, 0.8)):
        out += cut(lumps(r, 20, f, s, (x, y, z), 0.10), crusted(mix(c, LATERITE, 0.55 if z > 0.1 else 0.12), top, 0.75), 0.2, 0.013)
    for k in (-1, 1):
        for i in range(3):                                                              # columns stand on its shoulders
            h = r.uniform(0.14, 0.26)
            q = drum(r, 0, h, 0.046, 0.042, 6, (0, 0), 0.05, 0.3)
            out += cut(spin(about((0, 0, 1), -k * (14 + 16 * i)), q) + [k * (0.16 + 0.085 * i), 0.58 - 0.045 * i, -0.09], crusted(BASALT, TOP, 0.9), 0.2, 0.010)
        out += gem(r, 0.17, 0.034, ROSE, QUARTZ, (k * 0.26, 0.57, 0.06), about((0, 0, 1), -k * 30), 0.008)
    head = np.array([0, 0.755, 0.05])
    s = np.array([[x * w, y, z * d] for y, w, d in ((-0.155, 0.115, 0.10), (-0.02, 0.165, 0.15), (0.12, 0.150, 0.14), (0.165, 0.10, 0.10)) for x, z in ((-1, 0.6), (-0.6, 1), (0.6, 1), (1, 0.6), (1, -0.8), (-1, -0.8))])
    out += cut(s + head, crusted(mix(c, PALE, 0.18), top, 0.75), 0.2, 0.013)
    out += cut(np.array([[x, y, z] for x in (-0.150, 0.150) for y, z in ((0.035, 0.12), (0.075, 0.13), (0.045, 0.195), (0.070, 0.185))]) + head, mix(c, INK, 0.35), 0.2, 0.010)      # the brow: one hard bar
    out += cut(np.array([[x * w, y, z] for w, y, z in ((0.09, -0.165, 0.10), (0.10, -0.095, 0.17), (0.075, -0.150, 0.175), (0.11, -0.10, 0.08)) for x in (-1, 1)]) + head, mix(c, PALE, 0.30), 0.2, 0.010)      # a jaw
    for k in (-1, 1):
        out += cut(np.array([[x, y, z] for x, y in ((-0.036, 0.010), (0.036, 0.016), (0.026, -0.022), (-0.026, -0.022)) for z in (0.120, 0.163)]) * [k, 1, 1] + head + [k * 0.066, 0.010, 0], GOLD, 0.0, 0.0, light=1.0)
    muffs(r, out, head + [0, 0.02, 0], 0.82)
    return join(out)


@once
def giant_arm(c, top, seed=7, side=1):
    """An arm of the mountain, its shoulder on the origin, hanging along -y, 0.9 long, bent a little forward, a fist of blocks at its end. Raise it with the pitch."""
    r = np.random.default_rng(seed)
    out = []
    for y, z, s, f in ((-0.02, 0, 0.155, 0.95), (-0.17, 0.01, 0.125, 1.15), (-0.33, 0.03, 0.115, 0.95), (-0.47, 0.07, 0.140, 1.10), (-0.60, 0.11, 0.150, 0.85)):
        out += cut(lumps(r, 18, f, s, (0, y, z), 0.09), crusted(mix(c, LATERITE, 0.15 + 0.5 * (-y)), top, 0.6), 0.2, 0.013, along=0.5)
    m = np.array([0, -0.77, 0.15])
    out += cut(np.array([[x, y, z] for x in (-0.13, 0.13) for y in (-0.10, 0.10) for z in (-0.10, 0.09)]) * r.uniform(0.92, 1.06, (8, 1)) + m, crusted(mix(c, LATERITE, 0.5), top, 0.4), 0.2, 0.013, along=0.5)
    for i in range(4):                                                                  # four fingers shut, a thumb over them
        q = np.array([[x, y, z] for x in (-0.031, 0.031) for y, z in ((-0.125, 0.02), (-0.105, 0.155), (-0.02, 0.175), (0.05, 0.12), (0.03, 0.04))]) * r.uniform(0.94, 1.05, (10, 1))
        out += cut(q + m + [(-0.099 + 0.066 * i), 0, 0], mix(RUST, PALE, 0.15 * (i % 2)), 0.2, 0.011, along=0.5)
    q = np.array([[x, y, z] for x in (-0.09, 0.05) for y, z in ((-0.03, 0.165), (0.03, 0.150), (-0.02, 0.215), (0.02, 0.205))])
    out += cut(q * [side, 1, 1] + m + [side * -0.02, 0.055, 0], mix(RUST, PALE, 0.2), 0.2, 0.011, along=0.5)
    out += gem(r, 0.15, 0.032, ROSE, QUARTZ, (side * 0.11, -0.44, 0.06), about((0, 0, 1), -side * 62), 0.008)
    return join(out)


@once
def pebble(c, top, seed=3):
    """A small one, 1 high: a round stone that has eyes, two feet, two stumps of arms, and the same thing on its ears as she has."""
    r = np.random.default_rng(seed)
    out = cut(lumps(r, 30, 0.98, 0.40, (0, 0.50, 0), 0.05), crusted(mix(c, PALE, 0.25), MOSS, 0.8), 0.25, 0.022, along=0.5)
    for k in (-1, 1):
        out += cut(lumps(r, 14, 0.7, 0.13, (k * 0.17, 0.09, 0.05), 0.08), c, 0.2, 0.020, along=0.5)
        out += cut(lumps(r, 14, 1.2, 0.10, (k * 0.43, 0.42, 0.06), 0.08), c, 0.2, 0.020, along=0.5)
        for s, z, col in ((0.082, 0.350, INK), (0.030, 0.415, WHITE)):
            q = lumps(r, 26, 1.25, s, (k * 0.145 + (0.024 if s < 0.05 else 0), 0.56 + (0.036 if s < 0.05 else 0), z), 0.0)
            out += cut(q, col, 0.0, 0.0, along=0.5, light=1.0)
    w = []
    muffs(r, w, (0, 0.60, 0), 1.75)
    return join(out + w)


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
    m = stones(*colours, n, seed, 0.25, big)
    c.fx(m, (t, (x, y - 0.10, z), (0.15 * size, 0.05, 0.15 * size)), (t + 0.36 * long, (x, y, z), (0.8 * size, high, 0.8 * size), (0, 0.5 * turn, 0), "out"), (t + 0.85 * long, (x, y - 0.02, z), (1.25 * size, 0.03, 1.25 * size), (0, turn, 0), "in"), (t + long, (x, y - 0.16, z), (1.25 * size, 0.02, 1.25 * size), (0, turn, 0), "lin"))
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


