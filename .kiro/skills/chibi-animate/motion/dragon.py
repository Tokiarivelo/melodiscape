"""Dragons painted with a brush, and the strokes they come out of. A dragon is a body laid once along its whole way, of which only a moving length is seen (`draw`), and a head, two arms and a tail that are carried
along that way at the same pace: it swims, coils and dives without a single joint. Four paints: water, fire, ink, petal. Drawn after the common long eastern dragon (antlers, whiskers, mane), after nobody's picture.

    P = dragon.way([(x, y, z), ...])            the points it goes through (or `coil(...)`, `chain(...)` to put several one after the other)
    dragon.fly(c, "water", P, t0, t1, size)     from t0 its head leaves the start, at t1 it is at the end; `long` = how much of it is seen, in lengths of its head
"""
import numpy as np

from .cats import FUR
from .fx import BODY, GLOW, WHITE, ball, fade, grid, join, lin, mix, moved, once, tube
from .shapes import solid, spline
from .turns import about, spin, unit

INKY = lin(26, 22, 34)
PAINT = dict(                                                                           # body, belly and edge, mane, eye
    water=(lin(28, 96, 206), lin(206, 236, 255), lin(110, 196, 255), lin(255, 190, 40)),
    fire=(lin(226, 58, 18), lin(255, 206, 96), lin(255, 128, 26), lin(255, 196, 40)),
    ink=(lin(34, 28, 48), lin(236, 226, 214), lin(120, 104, 150), lin(255, 60, 90)),
    petal=(lin(226, 92, 142), lin(255, 226, 234), lin(255, 160, 196), lin(255, 246, 214)))
NIGHT = np.array([0.004, 0.003, 0.010, 1.0])


def way(points, n=170):
    return spline(np.array(points, float), n)


def coil(at, r0, r1, y0, y1, turns, a0=0.0, n=170):
    """Round an upright axis at (x, z): radius and height from the first to the second value; a0 in degrees from the front."""
    t = np.linspace(0, 1, n)
    a = np.radians(a0) + 2 * np.pi * turns * t
    r = r0 + (r1 - r0) * t
    return np.c_[at[0] + r * np.sin(a), y0 + (y1 - y0) * t, at[1] + r * np.cos(a)]


def chain(*parts, n=170):
    """Several ways one after the other, their joins made round."""
    return spline(np.concatenate([np.asarray(p, float)[:: max(1, len(p) // 12)] for p in parts]), n)


def frames(P):
    """Along, up and side at every point, carried without twisting; up leans back to the sky wherever the way is level."""
    d = unit(np.gradient(P, axis=0))
    up = np.zeros_like(P)
    u = np.array([0.0, 1.0, 0.0])
    for i, w in enumerate(d):
        u = u + 0.12 * np.array([0, 1.0, 0]) * (1 - abs(w[1]))
        u = u - (u @ w) * w
        u /= np.linalg.norm(u) + 1e-9
        up[i] = u
    return d, up, np.cross(up, d)


CEL = 1.0                                                                               # `_look.y` of a closed body: drawn in two tones, see `chibi-effects.ts`
INK = np.array([0.010, 0.008, 0.022, 1.0])


def cel(rim=0.35, reach=0.0):
    return (reach, CEL, rim, 1)


def loft(rows, colours, rim=0.35):
    """A closed skin over sections (R, K, 3), both ends shut on their middle; normals from its faces."""
    rows = np.asarray(rows, float)
    rows = np.concatenate([rows[:1].mean(1, keepdims=True).repeat(rows.shape[1], 1), rows, rows[-1:].mean(1, keepdims=True).repeat(rows.shape[1], 1)])
    c = np.asarray(colours, float)
    c = np.repeat(c[:, None], rows.shape[1], 1) if c.ndim == 2 else c
    q = grid(rows, np.concatenate([c[:1], c, c[-1:]]), cel(rim))
    q.flow[:, 2:] = 0
    return shut(q)


def shut(q):
    """Faces turned outwards, normals shared by points that lie on each other."""
    a, b, d = (q.v[q.f[:, k]] for k in range(3))
    if (a * np.cross(b, d)).sum() < 0:
        q.f = q.f[:, ::-1]
        a, b, d = (q.v[q.f[:, k]] for k in range(3))
    w = np.cross(b - a, d - a)
    key = np.unique(np.round(q.v, 5), axis=0, return_inverse=True)[1].ravel()
    n = np.zeros((key.max() + 1, 3))
    for k in range(3):
        np.add.at(n, key[q.f[:, k]], w)
    q.n = unit(n[key] + 1e-12)
    return q


def inked(parts, w):
    """Every closed piece with its black line: the same skin a little larger, seen from inside."""
    out = []
    for q in parts:
        out.append(q)
        if q.look[0, 3] > 0.75:
            line = moved(q, 1.0)
            line.v = q.v + q.n * w
            line.f = q.f[:, ::-1].copy()
            line.c = np.tile(INK, (len(q.v), 1))
            line.look, line.flow = q.look.copy(), q.flow.copy()
            line.look[:, 2] = 0
            line.look[:, 0] = np.where(q.look[:, 0] > 0, q.look[:, 0] + 4 * w, 0)
            line.flow[:, 3] = 0
            out.append(line)
    return out


def blade(points, wide, a, b, flat=0.45, up=(0, 1, 0), root=0.55, n=9, rim=0.2):
    """A lock of mane as it is inked: a leaf with a ridge, fattest at a third, sharp at its end. a: its root's colour, b: its point's."""
    p = spline(np.array(points, float), n)
    t = np.linspace(0, 1, n)
    d = unit(np.gradient(p, axis=0))
    s = unit(np.cross(d, np.array(up, float)) + 1e-9)
    u = np.cross(s, d)
    k = np.interp(t, [0, 0.30, 0.62, 1], [root, 1, 0.72, 0.02])[:, None]
    ring = [p + wide * k * (x * s + flat * y * u) for x, y in ((1, 0), (0.45, 0.8), (-0.45, 0.8), (-1, 0), (0, -0.7))]
    c = np.array([fade(mix(a, b, float(np.clip((x - 0.45) / 0.12, 0, 1))), 1) for x in t])           # two flat tones, no gradient
    return loft(np.stack(ring, 1), c, rim)


def egg(c, size, at, turn=None, n=12, rows=8, rim=0.3):
    return moved(moved(ball(fade(c, 1), cel(rim), n, rows), size), 1.0, at, turn)


def body(paint, P, r, seed=0):
    """The body along P: a skin whose scales, belly plates and taper are drawn by the shader, blades of mane down its back, and its black line."""
    c, pale, edge, _ = PAINT[paint]
    d, up, side = frames(P)
    N, K = len(P), 14
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    a = np.linspace(0, 2 * np.pi, K, endpoint=False)
    u = np.linspace(0, 1, N)
    out_ = np.cos(a)[None, :, None] * up[:, None] + np.sin(a)[None, :, None] * side[:, None]
    ends = np.clip(np.minimum(u, 1 - u) / 0.03, 0.02, 1) ** 0.6                          # both ends of the way closed: a body half born is not a cut pipe
    R = r * ends
    rows = P[:, None] + R[:, None, None] * out_
    round_ = np.abs(np.linspace(-1, 1, K, endpoint=False))                               # 1 on the back, 0 under the belly
    tone = [fade(pale if q < 0.30 else mix(c, edge, float(np.clip((0.62 - q) / 0.3, 0, 1)) * 0.6), 1) for q in round_]
    skin = grid(rows, np.tile(np.array(tone), (N, 1, 1)), cel(0.25))
    a0, b0, d0 = (skin.v[skin.f[:, k]] for k in range(3))
    if (np.cross(b0 - a0, d0 - a0) * out_.reshape(-1, 3)[skin.f[:, 0]]).sum() < 0:
        skin.f = skin.f[:, ::-1]
    skin.n = out_.reshape(-1, 3)
    skin.look[:, 0] = 4 * np.repeat(R, K)
    skin.flow[:, 2], skin.flow[:, 3] = 0, min(L / (0.62 * r) / 1000, 0.99)
    out = [skin]
    step = 1.0 * r
    at = np.interp(np.arange(0.02 * L, 0.98 * L, step), np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))], np.arange(N))
    for i, x in enumerate(at):                                                           # down its back, large and small by turns
        m = int(x)
        high, lean = ((1.25, 1.9), (0.75, 1.3), (1.0, 1.6))[i % 3]
        root = P[m] + 0.80 * r * up[m]
        b = blade([root, root + 0.62 * high * r * up[m] - 0.45 * lean * r * d[m], root + high * r * up[m] - 1.25 * lean * r * d[m]], 0.52 * r, edge, pale, 0.8, side[m], 0.9, 4)
        out.append(centred(b, P[m], u[m]))
    return join(inked(out, 0.085 * r))


def spray(paint, P, r, seed=0):
    """What the paint does round the body: two streams wound round it, and what it throws off (foam, sparks, blots). Light and sheets, so apart from the inked skin, which hides what is behind it."""
    c, pale, edge, _ = PAINT[paint]
    P = spline(P, 3 * len(P))
    d, up, side = frames(P)
    N, L = len(P), np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    u, g, out = np.linspace(0, 1, N), np.random.default_rng(seed + 50), []
    wind = np.linspace(0, 1, N)
    for k in range(2):                                                                   # two streams of the paint wound round it
        w = 2 * np.pi * (L / (14 * r)) * wind + np.pi * k
        o = np.cos(w)[:, None] * up + np.sin(w)[:, None] * side
        swell = (1.75 + 0.25 * np.sin(5 * w + k))[:, None] * r
        rib = [P + swell * o + q * r * d for q in (-0.42, -0.10, 0.10, 0.34)]
        solid_ = 0.5 if paint == "ink" else 0.0
        out.append(grid(rib, np.array([[fade(q, x)] * N for q, x in ((c, 0), (edge, 0.75), (pale, 0.95), (WHITE if paint != "ink" else edge, 0))]), (0, 0, 0, solid_), closed=False, noise=(0.75, 0.35), along="cols"))
    for _ in range(40):                                                                  # thrown off
        m = int(g.integers(3, N - 3))
        q, far = g.uniform(0, 2 * np.pi), g.uniform(1.5, 2.8) * r
        o = np.cos(q) * up[m] + np.sin(q) * side[m]
        p = moved(ball(fade(pale if g.uniform() < 0.6 else edge, 0.95), BODY if paint != "fire" else GLOW, 7, 5), r * g.uniform(0.07, 0.22), P[m] + far * o - d[m] * g.uniform(0, 2) * r)
        p.flow[:, 0], p.flow[:, 2] = u[m], 0
        out.append(p)
    return join(out)


def centred(q, middle, along):
    """A piece that grows on the body: it shrinks towards the same middle line as the skin under it."""
    o = q.v - middle
    far = np.linalg.norm(o, axis=1)
    q.look[:, 0] = np.clip(4 * far, 0, 1)
    q.n = o / far[:, None]
    q.flow[:, 0], q.flow[:, 2:] = along, 0
    return q


UPPER = np.array([(-0.18, 0.115, 0.150), (-0.05, 0.150, 0.200), (0.08, 0.185, 0.240), (0.20, 0.190, 0.248), (0.30, 0.165, 0.215), (0.38, 0.128, 0.172), (0.50, 0.104, 0.140), (0.64, 0.092, 0.122), (0.76, 0.098, 0.136), (0.86, 0.098, 0.150), (0.935, 0.074, 0.122), (0.975, 0.036, 0.070)])      # z, half width, height above the lip
LOWER = np.array([(0.02, 0.150, 0.100), (0.12, 0.150, 0.105), (0.26, 0.122, 0.090), (0.42, 0.090, 0.066), (0.58, 0.074, 0.054), (0.70, 0.066, 0.056), (0.78, 0.044, 0.046), (0.815, 0.018, 0.022)])


def lip(z):
    """The mouth's line from the side: it rises towards the cheek in a snarl and hooks down at the nose."""
    return np.interp(z, [-0.2, 0.05, 0.20, 0.36, 0.55, 0.70, 0.84, 0.98], [0.02, 0.02, 0.045, 0.030, 0.0, 0.012, -0.018, -0.045])


@once
def head(paint, open_=0.5):
    """The head of a dragon as Japanese animation draws them: long jaws in a snarl, narrow eye under a black lid and a hard brow, antlers laid back, long whiskers, a mane of inked blades. Looks to +z, about 1 long from its nape to its nose."""
    c, pale, edge, eye = PAINT[paint]
    face, deep = mix(c, edge, 0.25), fade(c * [0.55, 0.55, 0.65, 1], 1)
    gum, bone = lin(120, 14, 30), lin(250, 244, 226)
    horn = dict(water=lin(236, 214, 150), fire=lin(74, 30, 26), ink=lin(236, 226, 214), petal=lin(236, 214, 150))[paint]
    tip_ = mix(horn, WHITE, 0.35) if paint != "fire" else lin(255, 150, 60)
    out = []
    a = np.linspace(0, np.pi, 13)
    top, tones = [], []
    for z, w, h in UPPER:
        y0 = lip(z)
        x = np.r_[w * np.cos(a), -0.72 * w, 0, 0.72 * w]
        y = np.r_[y0 + h * np.sin(a) ** 0.82, y0 - 0.004, y0 + 0.030, y0 - 0.004]
        top.append(np.c_[x, y, np.full(16, z)])
        tones.append([fade(q, 1) for q in ([pale] * 2 + [face] * 2 + [c] * 5 + [face] * 2 + [pale] * 2 + [gum] * 3)])
    out.append(loft(top, np.array(tones)))
    jaw, tones = [], []
    for z, w, h in LOWER:
        y0 = 0.85 * lip(z) - 0.006
        x = np.r_[w * np.cos(-a), -0.70 * w, 0, 0.70 * w]
        y = np.r_[y0 - h * np.sin(a) ** 0.85, y0, y0 - 0.026, y0]
        jaw.append(np.c_[x, y, np.full(16, z)])
        tones.append([fade(q, 1) for q in ([face] * 3 + [pale] * 7 + [face] * 3 + [gum] * 3)])
    chin = [loft(jaw, np.array(tones))]
    fang = lambda x, y, z, h, w=0.017, lean=0.0: blade([(x, y, z), (x * 1.04, y + 0.55 * h, z + 0.3 * lean), (x * 0.98, y + h, z + lean)], w, bone, bone, 0.9, (1, 0, 0), 1.0, 5, 0.0)
    chin.append(moved(blade([(0, 0.015, 0.14), (0, 0.045, 0.42), (0, 0.020, 0.62), (0, 0.075, 0.74)], 0.050, lin(214, 52, 74), lin(240, 92, 104), 0.3, (0, 1, 0), 0.9, 9), 1))
    for s in (-1, 1):
        out += [fang(0.080 * s, lip(0.84) + 0.01, 0.85, -0.135, 0.024, -0.03), fang(0.082 * s, lip(0.70) + 0.01, 0.71, -0.075), fang(0.044 * s, lip(0.93) + 0.01, 0.93, -0.060)]
        out += [fang(np.interp(z, UPPER[:, 0], UPPER[:, 1]) * 0.88 * s, lip(z) + 0.01, z, -h, 0.015) for z, h in ((0.61, 0.050), (0.52, 0.065), (0.43, 0.050), (0.35, 0.045))]
        chin += [fang(0.056 * s, 0.0, 0.735, 0.120, 0.021, -0.02), fang(0.066 * s, 0.0, 0.62, 0.060, 0.015), fang(0.076 * s, 0.0, 0.50, 0.070, 0.016), fang(0.090 * s, 0.01, 0.39, 0.050, 0.015), fang(0.104 * s, 0.02, 0.30, 0.045, 0.015)]
        # the eye: a white almond with an amber iris and a slit, a thick black lid, and over it the brow
        at, way = np.array([0.150 * s, 0.178, 0.318]), about((0, 1, 0), 62 * s)
        out.append(moved(moved(ball(lin(255, 250, 236), cel(0.0), 14, 9), (0.084, 0.042, 0.020)), 1, at, way))
        n = spin(way[None], np.array([[0, 0, 1.0]]))[0]
        out.append(moved(moved(ball(eye, cel(0.0), 12, 8), (0.033, 0.039, 0.014)), 1, at + 0.013 * n + [0, 0.002, 0.008], way))
        out.append(moved(moved(ball(NIGHT, cel(0.0), 8, 6), (0.008, 0.034, 0.009)), 1, at + 0.021 * n + [0, 0.002, 0.010], way))
        out.append(blade([(0.108 * s, 0.150, 0.432), (0.160 * s, 0.206, 0.352), (0.196 * s, 0.232, 0.250), (0.222 * s, 0.250, 0.130)], 0.026, INK, INK, 0.6, (s, 0.3, 0), 0.4, 9, 0.0))
        out.append(blade([(0.112 * s, 0.136, 0.400), (0.168 * s, 0.146, 0.318), (0.190 * s, 0.168, 0.240)], 0.010, INK, INK, 0.6, (s, 0, 0), 0.5, 7, 0.0))
        out.append(blade([(0.050 * s, 0.165, 0.540), (0.112 * s, 0.232, 0.400), (0.190 * s, 0.290, 0.240), (0.250 * s, 0.380, 0.020), (0.250 * s, 0.440, -0.140)], 0.062, edge, pale, 0.7, (0.2 * s, 1, 0), 0.45, 11))
        out.append(blade([(0.020 * s, 0.150, 0.640), (0.052 * s, 0.200, 0.520), (0.080 * s, 0.248, 0.380)], 0.028, face, edge, 0.7, (0, 1, 0), 0.6, 7))                     # wrinkle of the snout
        out.append(egg(face, (0.040, 0.026, 0.066), (0.052 * s, 0.108, 0.872), about((0, 1, 0), 24 * s)))                                                      # nostril
        out.append(moved(moved(ball(INK, cel(0.0), 8, 6), (0.009, 0.012, 0.020)), 1, (0.080 * s, 0.098, 0.908)))
        beam = [(0.090 * s, 0.232, 0.130), (0.120 * s, 0.360, 0.000), (0.150 * s, 0.440, -0.220), (0.190 * s, 0.560, -0.420), (0.215 * s, 0.700, -0.560), (0.205 * s, 0.800, -0.760)]     # antlers laid back
        out.append(blade(beam, 0.042, horn, tip_, 0.9, (1, 0, 0), 0.95, 15))
        out.append(blade([(0.132 * s, 0.400, -0.100), (0.200 * s, 0.520, -0.060), (0.235 * s, 0.640, -0.120)], 0.026, horn, tip_, 0.9, (1, 0, 0), 0.95, 7))
        out.append(blade([(0.180 * s, 0.530, -0.370), (0.270 * s, 0.600, -0.400), (0.330 * s, 0.720, -0.500)], 0.022, horn, tip_, 0.9, (1, 0, 0), 0.95, 7))
        out.append(blade([(0.175 * s, 0.180, 0.080), (0.320 * s, 0.250, 0.000), (0.440 * s, 0.300, -0.170)], 0.058, face, edge, 0.35, (0, 1, 0.3), 0.6, 7))                    # ear
        out.append(blade([(0.170 * s, 0.140, 0.130), (0.240 * s, 0.120, 0.000), (0.330 * s, 0.160, -0.180)], 0.050, edge, pale, 0.4, (1, 0.4, 0), 0.8, 7))
        for k, (y, z, far) in enumerate(((0.050, 0.140, 0.34), (-0.010, 0.120, 0.40), (-0.070, 0.100, 0.36))):                                                                    # spikes of the cheek
            chin.append(blade([(0.140 * s, y, z), ((0.215 + 0.01 * k) * s, y - 0.030 * k, z - 0.45 * far), ((0.260 + 0.02 * k) * s, y - 0.045 * k + 0.02, z - far)], 0.050, edge if k % 2 else face, pale, 0.45, (1, 0.3, 0), 0.8, 7))
        for w in ([(0.092 * s, 0.045, 0.880), (0.240 * s, 0.020, 1.000), (0.420 * s, 0.120, 0.900), (0.520 * s, 0.300, 0.560), (0.640 * s, 0.240, 0.160), (0.840 * s, 0.340, -0.200), (0.980 * s, 0.300, -0.560)],):         # whiskers
            q = tube(spline(w, 30), np.linspace(0.017, 0.003, 30), [fade(horn if paint != "fire" else edge, 1)] * 30, 6, cel(0.0))
            out.append(q)
    for k in range(7):                                                                   # beard
        x = 0.026 * (k - 3)
        chin.append(blade([(x, -0.070, 0.66 - 0.09 * (k % 3)), (1.5 * x, -0.190 - 0.03 * (k % 2), 0.56 - 0.09 * (k % 3)), (2.1 * x, -0.290 - 0.05 * (k % 2), 0.36 - 0.09 * (k % 3))], 0.032, edge, pale, 0.5, (0, 0, 1), 0.8, 6))
    drop = 30 * open_
    out += [moved(q, 1, (0, 0.0, 0.03), about((1, 0, 0), drop)) for q in (moved(x, 1, (0, 0, -0.03)) for x in chin)]
    g = np.random.default_rng(4)
    for row, (z, r0, lift, far, wide, count) in enumerate(((0.10, 0.150, 0.34, 0.62, 0.082, 11), (-0.02, 0.150, 0.30, 0.86, 0.090, 12), (-0.14, 0.130, 0.20, 1.05, 0.085, 11))):       # mane: three rows of blades with a wave in them
        for k in range(count):
            t = np.radians(-138 + 276 * (k + 0.5 * (row % 2)) / (count - 0.5))
            o = np.array([np.sin(t), np.cos(t), 0])
            m = far * g.uniform(0.82, 1.12)
            root = r0 * o + [0, 0.07, z]
            lock = [root, root + 0.55 * lift * o + [0, 0.02, -0.30 * m], root + 0.62 * lift * o + [0, 0.01, -0.62 * m], root + (0.95 + 0.25 * (k % 2)) * lift * o + [0, 0.05, -m]]
            out.append(blade(lock, wide, (edge, c, deep)[(k + row) % 3], (pale, edge, edge)[(k + row) % 3], 0.42, o, 0.7, 9))
    nape = np.array([np.c_[w * np.sin(q := np.linspace(0, 2 * np.pi, 12, endpoint=False)), 0.06 * (1 - k / 2) + w * np.cos(q), np.full(12, z)] for k, (z, w) in enumerate(((0.06, 0.140), (-0.14, 0.140), (-0.34, 0.130)))])
    out.append(loft(nape, [fade(c, 1)] * 3))
    return join(inked(out, 0.0085))


@once
def arms(paint):
    """Two arms swept back, thick at the shoulder, a flame of mane at each elbow, four hooked claws spread open. At the middle of the shoulders, looking to +z; the body's radius is about 0.2."""
    c, pale, edge, _ = PAINT[paint]
    bone = lin(250, 244, 226)
    face = mix(c, edge, 0.25)
    out = []
    for s in (-1, 1):
        p = spline([(0.08 * s, -0.02, 0.02), (0.30 * s, -0.16, -0.10), (0.42 * s, -0.24, -0.20), (0.46 * s, -0.38, -0.02), (0.47 * s, -0.46, 0.14)], 13)
        r = np.interp(np.linspace(0, 1, 13), [0, 0.22, 0.46, 0.62, 0.88, 1], [0.10, 0.125, 0.072, 0.088, 0.052, 0.060])
        q = tube(p, r, [fade(mix(c, face, x), 1) for x in np.linspace(0, 1, 13)], 10, cel(0.25))
        out.append(shut(q))
        hand = p[-1]
        out.append(egg(face, (0.075, 0.050, 0.075), hand + [0, 0, 0.02]))
        for x, up, z in ((-0.12, 0.02, 0.15), (-0.03, 0.04, 0.19), (0.08, 0.02, 0.16), (0.10, -0.02, -0.12)):
            k = hand + [x * 0.45, up, z * 0.5]
            tip = hand + [x * 1.15, 0.0, z * 0.95]
            out.append(shut(tube(spline([hand, k, tip], 6), np.linspace(0.036, 0.026, 6), [fade(face, 1)] * 6, 7, cel(0.2))))
            out.append(blade([tip - 0.1 * (tip - k), tip + [0.15 * x, 0.005, 0.35 * z], tip + [0.15 * x, -0.085, 0.50 * z]], 0.026, bone, bone, 0.9, (1, 0, 0), 1.0, 6, 0.1))
        for k in range(4):
            e = p[5 + k % 2]
            out.append(blade([e + [0.03 * s, 0.02 * k - 0.02, 0], e + [(0.07 + 0.03 * k) * s, 0.09 * k - 0.05, -0.20], e + [(0.06 + 0.05 * k) * s, 0.15 * k - 0.03, -0.42 - 0.05 * (k % 2)]], 0.050, edge if k % 2 else c, pale, 0.42, (1, 0.2, 0), 0.8, 7))
    return join(inked(out, 0.0085))


@once
def tail(paint):
    """The brush at its end, from the origin towards -z, about 1.3 long: a flame of blades. The body is only a tenth as thick there."""
    c, pale, edge, _ = PAINT[paint]
    out = []
    for k in range(9):
        a = 2 * np.pi * k / 9
        o = np.array([np.sin(a), np.cos(a), 0])
        m = 0.80 + 0.30 * (k % 3)
        out.append(blade([0.01 * o + [0, 0, 0.12], 0.13 * o - [0, 0, 0.22 * m], 0.10 * o - [0, 0, 0.60 * m], 0.24 * o - [0, 0, m]], 0.070, (c, edge, c)[k % 3], (edge, pale, pale)[k % 3], 0.45, o, 0.3, 9))
    return join(inked(out, 0.0085))


def tuft(at, to, wide, a, b, bend=(0, 0, 0), n=9):
    """A lock of mane: thick at its root, its point thrown to `to`."""
    at, to = np.array(at, float), np.array(to, float)
    p = spline([at, (at + to) / 2 + np.array(bend, float), to], n)
    t = np.linspace(0, 1, n)
    return tube(p, wide * (1 - t) ** 0.8 * (0.75 + 0.9 * t) + 0.002, [fade(mix(a, b, x), 1) for x in t], 7, FUR, (0.25, 0.5))


def heading(d):
    """(pitch, yaw, roll) that turns +z onto the directions d (T, 3), without a jump."""
    yaw = np.degrees(np.unwrap(np.arctan2(d[:, 0], d[:, 2])))
    return np.stack([-np.degrees(np.arcsin(np.clip(d[:, 1], -1, 1))), yaw, 0 * yaw], 1)


def fly(c, paint, P, t0, t1, size=0.34, long=6.0, out_=0.35, seed=0, opened=0.8, light=0.6, ease=None, stay=None, swim=0.13):
    """The dragon goes along P. Its head starts at t0 and is at the end at t1; the rest follows and is swallowed there (or, with `stay`, it stops and holds until then, and goes out where it is).
    size: length of the head, its body in proportion. ease: how the way is walked, share of the time -> share of the way."""
    P = np.asarray(P, float)
    if swim:                                                                            # it swims: the whole way sways from side to side, so that body, head and arms do together
        D, _, side = frames(P)
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        P = P + (swim * size * np.sin(2 * np.pi * far / (2.6 * size)) * np.clip(np.minimum(far, far[-1] - far) / size, 0, 1))[:, None] * side
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    u = L / L[-1]
    r = 0.17 * size
    seen = min(long * size / L[-1], 0.98)
    walk = ease or (lambda x: x)
    pace = (t1 - t0)
    end = stay if stay else t1 + pace * seen / max(1 - 0.0, 1e-6)
    times = np.unique(np.r_[np.arange(t0, t1, 1 / 15), t1])
    s = np.array([walk((t - t0) / pace) for t in times])
    at = lambda q: np.stack([np.interp(np.clip(q, 0, 1), u, P[:, k]) for k in range(3)], -1)
    d = unit(np.gradient(P, axis=0))
    along = lambda q: unit(np.stack([np.interp(np.clip(q, 0, 1), u, d[:, k]) for k in range(3)], -1))
    rows = [[float(t), float(max(q - seen, -0.05)), float(q)] for t, q in zip(times, s)]
    if stay:
        rows.append([stay, *rows[-1][1:]])
        shine = [(t0, 1), (stay - out_, 1), (stay, 0)]
    else:
        after = np.linspace(0, 1, 7)[1:]
        rows += [[float(t1 + (end - t1) * x), float(1 - seen + (seen + 0.04) * x), 1.05] for x in after]
        shine = [(t0, 1), (end - 0.05, 1), (end, 0)]
    for mesh in (body(paint, P, r, seed), spray(paint, P, r, seed)):
        c.fx(mesh, (t0, (0, 0, 0), 1), (rows[-1][0], (0, 0, 0), 1), draw=rows, fade=shine)

    def rides(mesh, behind, scale, until):
        """A piece that keeps `behind` (share of the way) after the head."""
        T = np.array([q[0] for q in rows]) if behind else times
        q = np.array([w[2] for w in rows]) if behind else s
        if behind and not stay:
            q = np.r_[s, 1 + seen * np.linspace(0, 1, 7)[1:]]
        elif behind:
            q = np.r_[s, s[-1]]
        x = q - behind
        ok = (x > -0.01) & (x <= 1.0)
        if ok.sum() < 2:
            return
        a, h = at(x[ok]), heading(along(x[ok]))
        k = [(float(t), tuple(map(float, p)), scale, tuple(map(float, w)), "lin") for t, p, w in zip(T[ok], a, h)]
        stop = k[-1][0]
        if stay and stop < stay:
            k.append((stay, *k[-1][1:]))
            stop = stay
        c.fx(mesh, *k, fade=[(k[0][0], 0), (k[0][0] + 0.06, 1), (stop - (out_ if stay else 0.06), 1), (stop, 0)])
    rides(head(paint, opened), 0.0, size, None)
    rides(arms(paint), min(1.15 * size / L[-1], 0.9 * seen), size, None)
    rides(arms(paint), 0.72 * seen, 0.9 * size, None)
    rides(tail(paint), seen, size, None)
    if light:
        k = range(0, len(times), 4)
        col = mix(PAINT[paint][2], WHITE, 0.15)
        lamp = [(float(times[i]), tuple(at(s[i:i + 1])[0] + [0, 0.10, 0.20]), light) for i in k if times[i] > t0 + 0.1]
        c.light(col, (t0, tuple(P[0]), 0), *lamp, (t1 + 0.35, tuple(P[-1]), 0))
    return end


# --- strokes ------------------------------------------------------------------------------------------------------------------------------------------------------------


@once
def stroke(paint, sweep=170, wide=0.34, seed=0):
    """One stroke of a wide brush: an arc of radius 1 in the upright plane x-y, wet at its start, dry and torn into hairs at its end; the paint's own edge outside (foam, tongues of fire, blots)."""
    c, pale, edge, _ = PAINT[paint]
    if paint == "ink":                                                                  # black ink on a dark stage is nothing: its wash is lighter than its dragon
        c, edge = lin(92, 78, 132), lin(188, 172, 214)
    r = np.random.default_rng(seed)
    n, K = 64, 26
    u = np.linspace(0, 1, n)
    a = np.radians(sweep * (u - 0.5))
    k = np.sin(np.pi * np.clip(0.10 + 0.84 * u, 0, 1)) ** 0.55
    hair = r.uniform(0, 1, K)
    dry = np.clip(1.35 - 1.1 * u[:, None] - 0.9 * hair[None] * u[:, None], 0, 1)
    x = np.linspace(0, 1, K)
    rag = 1 + 0.05 * np.sin(9 * a) + (0.055 * np.abs(np.sin(17 * a)) if paint in ("water", "fire") else 0)
    rows = [np.c_[(rag * (q < 0.2) + (q >= 0.2) - wide * k * q) * np.sin(a), (rag * (q < 0.2) + (q >= 0.2) - wide * k * q) * np.cos(a), 0.10 * q * k + 0.01 * np.sin(5 * a + 9 * q)] for q in x]
    dark = fade(c * [0.45, 0.45, 0.55, 1], 1)
    cols = []
    for m, q in enumerate(x):
        base = mix(pale, edge, min(1, q / 0.08)) if q < 0.08 else mix(edge, mix(c, dark, 0.5 * (m % 3 == 0)), min(1, (q - 0.08) / 0.22))
        cols.append([fade(base, 0.96 * dry[i, m] * (1 if 0 < m < K - 1 else 0)) for i in range(n)])
    out = [grid(rows, np.array(cols), (0, 0, 0, 0.5), closed=False, noise=(0.45, 0.25), along="cols")]
    for i in range(3, n - 2, dict(fire=1, ink=4).get(paint, 2)):                               # its edge
        o = np.array([np.sin(a[i]), np.cos(a[i]), 0])
        e = np.array([np.cos(a[i]), -np.sin(a[i]), 0])
        s = 0.045 * k[i] * r.uniform(0.6, 1.3) * (1.15 - 0.6 * u[i])
        if paint == "water":                                                            # a curl of foam
            q = np.linspace(0, 4.2, 9)
            p = 1.0 * rag[i] * o + s * ((0.4 + np.cos(q) * (1 - q / 6))[:, None] * o + (np.sin(q) * (1 - q / 6))[:, None] * -e) + [0, 0, 0.02]
            m = tube(p, np.linspace(0.34, 0.10, 9) * s, [fade(pale, 1)] * 9, 5, FUR)
        elif paint == "fire":
            m = tuft(0.98 * o, (1.0 + 3.0 * s) * o - 3.4 * s * e, 0.95 * s, edge, pale, 0.5 * s * e, 6)
        else:
            m = moved(ball(fade(edge if paint == "petal" else c, 1), FUR, 8, 6), s * r.uniform(0.2, 0.6), (1.02 + 2.2 * s * r.uniform(0, 1)) * o)
        m.flow[:, 0], m.flow[:, 2] = u[i], 0
        out.append(m)
    return join(out)


def cut(c, paint, t0, t1, at, radius, a, b, plane=None, tilt=0.0, wide=0.34, late=0.45, seed=0, follow=None):
    """A blade's way painted: from angle a to angle b, as `powers.trail` (plane None: level, from the front towards its left; else the upright plane at that azimuth, from the sky down). It dries, then runs off its paper."""
    m = stroke(paint, abs(b - a), wide, seed)
    mid, s = (a + b) / 2, 1 if b > a else -1
    turn = (90 + tilt, mid, 0) if plane is None else (0, plane - 90, mid)
    size = np.array((s * radius, radius, radius), float)
    c.fx(m, (t0, at, tuple(size), turn), (t1, at, tuple(size), turn), (t1 + late, at, tuple(1.10 * size), turn), follow=follow, draw=[(t0, -0.1, 0), (t1, -0.1, 1.05), (t1 + 0.35 * late, -0.1, 1.05), (t1 + late, 0.9, 1.05)], fade=[(t0, 1), (t1 + 0.4 * late, 1), (t1 + late, 0)])


@once
def breath(c, n=5, seed=0):
    """What is breathed in or out: thin streams from +z to a mouth at the origin, 1 long; drawn from afar to the mouth."""
    r = np.random.default_rng(seed)
    out = []
    t = np.linspace(0, 1, 22)
    for k in range(n):
        a = 2 * np.pi * (k + r.uniform(0, 0.5)) / n
        far = 0.42 * (1 - t) ** 1.4
        w = a + 1.8 * (1 - t)
        p = np.c_[far * np.cos(w), 0.8 * far * np.sin(w), (1 - t) ** 0.8]
        out.append(tube(p, 0.012 + 0.030 * np.sin(np.pi * t), [fade(c, 0.55)] * 22, 6, (0.22, 0, 0, 0), (0.4, 0.8)))
    return join(out)


@once
def seal(c):
    """A round seal: a ring and a coiled sign of our own in the x-y plane, radius 1, as pressed in red under a painting."""
    out = [tube(np.c_[np.cos(q := np.linspace(0, 2 * np.pi, 49)), np.sin(q), 0 * q], [0.055] * 49, [fade(c, 1)] * 49, 6, FUR)]
    t = np.linspace(0, 1, 60)
    a = 2 * np.pi * 1.6 * t + 0.6
    out += solid(np.c_[(0.12 + 0.62 * t) * np.cos(a), (0.12 + 0.62 * t) * np.sin(a), 0 * a], 0.10 * np.sin(np.pi * np.clip(0.15 + 0.8 * t, 0, 1)) + 0.012, c, 0.0, 7)
    out.append(moved(ball(fade(c, 1), FUR, 10, 7), 0.13, (0.0, 0.0, 0)))
    return join(out)


__all__ = ["PAINT", "arms", "body", "breath", "chain", "coil", "cut", "fly", "frames", "head", "seal", "stroke", "tail", "way"]
