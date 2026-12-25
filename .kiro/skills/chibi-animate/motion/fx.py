"""Effects as small meshes with their colours on the vertices (alpha included), drawn unlit. They appear, move and go by their scale: a GLB cannot fade a material."""
import numpy as np

from .glb import Part


def lin(r, g, b, a=1.0):
    """An sRGB colour (0-255) as the file wants it."""
    c = np.array([r, g, b], float) / 255
    return np.r_[np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), a]


WHITE = lin(255, 252, 240)


def fade(c, a):
    return np.r_[c[:3], a]


def part(name, v, f, c):
    v, f = np.asarray(v, float), np.asarray(f, np.int64)
    c = np.broadcast_to(np.asarray(c, float), (len(v), 4)).copy()
    n = np.zeros_like(v)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return Part(name, v, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12), c, f)


def join(name, parts):
    n = np.cumsum([0] + [len(p.v) for p in parts])
    return Part(name, np.concatenate([p.v for p in parts]), np.concatenate([p.n for p in parts]), np.concatenate([p.c for p in parts]), np.concatenate([p.f + k for p, k in zip(parts, n)]))


def moved(p, scale=1.0, at=(0, 0, 0), turn=None):
    from .turns import spin
    v, n = p.v * scale, p.n
    if turn is not None:
        v, n = spin(turn, v), spin(turn, n)
    return Part(p.name, v + at, n, p.c.copy(), p.f)


def grid(rows, colours, closed=True):
    """A surface from rows (R, K, 3) with a colour per row (R, 4) or per point."""
    rows = np.asarray(rows, float)
    R, K = rows.shape[:2]
    c = np.asarray(colours, float)
    c = np.repeat(c[:, None], K, 1) if c.ndim == 2 else c
    i, k = np.meshgrid(np.arange(R - 1), np.arange(K if closed else K - 1), indexing="ij")
    i, k = i.ravel(), k.ravel()
    m = (k + 1) % K
    f = np.concatenate([np.c_[i * K + k, i * K + m, (i + 1) * K + m], np.c_[i * K + k, (i + 1) * K + m, (i + 1) * K + k]])
    return part("", rows.reshape(-1, 3), f, c.reshape(-1, 4))


def lathe(profile, colours, n=48):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    p = np.asarray(profile, float)
    return grid(np.stack([p[:, :1] * np.sin(a), np.repeat(p[:, 1:], n, 1), p[:, :1] * np.cos(a)], -1), colours)


def ring(c, inner=0.72, n=64):
    """A shock wave on the ground, radius 1: a bright edge, a tail towards the middle."""
    return lathe([(inner, 0), (0.93, 0.012), (0.975, 0.016), (1, 0)], [fade(c, 0), fade(c, 0.75), WHITE, fade(c, 0)], n)


def dome(c, a=0.42):
    """A shell of light, radius 1: thin in front, thick at its outline."""
    t = np.linspace(0, np.pi / 2, 12)
    return lathe(np.c_[np.cos(t), np.sin(t)], [fade(c, a * (0.25 + 0.75 * np.cos(x) ** 2)) for x in t])


def beam(c, r=1.0, core=True):
    """A pillar of light, radius r, height 1: a white core inside a coloured veil; no core when somebody stands in it."""
    middle = lathe([(0.35 * r, 0), (0.35 * r, 0.8), (0.3 * r, 1)], [WHITE, fade(WHITE, 0.8), fade(WHITE, 0)], 20)
    veil = lathe([(r, 0), (0.92 * r, 0.7), (0.9 * r, 1)], [fade(c, 0.65 if core else 0.4), fade(c, 0.4 if core else 0.25), fade(c, 0)], 32)
    return join("", [middle, veil] if core else [veil])


def cone(c, r=0.35, length=1.0):
    """A lamp's beam along +z: narrow and white at the lamp, wide and clear far away."""
    t = np.linspace(0, 1, 6)
    p = lathe(np.c_[0.03 + r * t, length * t], [fade(c * (1 - x) + WHITE * x, 0.75 * (1 - x) ** 1.3) for x in t][::1], 32)
    v = p.v[:, [0, 2, 1]]
    return part("", v, p.f[:, ::-1], p.c)


def orb(c, core=0.55):
    t = np.linspace(-np.pi / 2, np.pi / 2, 13)
    veil = lathe(np.c_[np.cos(t), np.sin(t)], [fade(c, 0.38)] * 13, 24)
    return join("", [lathe(core * np.c_[np.cos(t), np.sin(t)], [WHITE] * 13, 24), veil])


def star(c, points=8, seed=1):
    """A flash of impact facing the viewer and round about: long and short spikes, radius 1."""
    r = np.random.default_rng(seed)
    out = []
    for turn in (0, np.pi / 2):
        a = np.linspace(0, 2 * np.pi, 2 * points, endpoint=False)
        rad = np.where(np.arange(2 * points) % 2, 0.24, 1.0 * (0.62 + 0.38 * r.random(2 * points)))
        x, y = rad * np.cos(a), rad * np.sin(a)
        for k, col in ((1.0, c), (0.62, WHITE)):
            v = np.c_[np.r_[0, k * x * np.cos(turn)], np.r_[0, k * y], np.r_[0, k * x * np.sin(turn)] + (0.02 if k < 1 else 0)]
            n = len(a)
            f = np.c_[np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n]
            out.append(part("", v, f, col))
    return join("", out)


def slash(c, sweep=150, wide=0.30):
    """The trail of a blow: a crescent of radius 1 in the upright plane x-y, sharp at both ends."""
    a = np.radians(np.linspace(-sweep / 2, sweep / 2, 36))
    k = np.cos(np.linspace(-np.pi / 2, np.pi / 2, 36)) ** 0.7
    rows = [np.c_[(1 - wide * k * t) * np.sin(a), (1 - wide * k * t) * np.cos(a), 0 * a] for t in (0, 0.25, 1)]
    return grid(rows, [WHITE, fade(c, 0.9), fade(c, 0.05)], closed=False)


def bolt(c, seed=0, forks=2):
    """Lightning from (0, 1, 0) down to the origin: crossed zigzag ribbons, a white core in a coloured one."""
    r = np.random.default_rng(seed)

    def ribbon(p, w, col, z):
        d = np.gradient(p, axis=0)
        out = []
        for side in (np.cross(d, [0, 0, 1.0]), np.cross(d, [1.0, 0, 0])):
            side = side / (np.linalg.norm(side, axis=1, keepdims=True) + 1e-9) * w[:, None]
            out.append(grid([p - side + z, p + side + z], [col, col], closed=False))
        return out
    out = []
    lines = [(np.array([0, 1.0, 0]), np.zeros(3), 11, 1.0)]
    for _ in range(forks):
        y = r.uniform(0.3, 0.75)
        lines.append((np.array([0, y, 0]), np.array([r.uniform(-0.3, 0.3), y - r.uniform(0.18, 0.3), r.uniform(-0.2, 0.2)]), 6, 0.55))
    main = None
    for a, b, n, w in lines:
        t = np.linspace(0, 1, n)[:, None]
        p = a + (b - a) * t
        jig = r.normal(0, 0.055 * w, (n, 3)) * [1, 0.25, 0.7]
        jig[[0, -1]] = 0
        if main is None:
            p = main = p + jig
        else:
            k = np.abs(main[:, 1] - a[1]).argmin()
            p = p + jig + (main[k] - a) * (1 - t)
        width = w * np.linspace(1.0, 0.5, n)
        out += ribbon(p, 0.034 * width, fade(c, 0.6), np.array([0, 0, -0.002])) + ribbon(p, 0.012 * width, WHITE, np.zeros(3))
    return join("", out)


def leaf(c, edge, n=14, wide=0.16):
    """A long palm blade standing on the origin, 1 high, bent a little to the front, a light rib in its middle."""
    t = np.linspace(0, 1, n)
    w = wide * np.sin(np.pi * np.clip(t * 0.94 + 0.05, 0, 1)) ** 0.7
    mid = np.c_[0 * t, t, 0.10 * t ** 2]
    rows = [mid + np.c_[s * w, 0 * t, -0.35 * abs(s) * w] for s in (-1, -0.12, 0.12, 1)]
    cols = [np.array([fade(edge, 0.55 + 0.35 * x) for x in t]), np.array([fade(WHITE, 0.95)] * n), np.array([fade(WHITE, 0.95)] * n), np.array([fade(edge, 0.55 + 0.35 * x) for x in t])]
    p = grid(rows, np.array(cols), closed=False)
    return Part("", p.v, p.n, np.where(np.abs(p.v[:, :1]) < 0.4 * wide, 0.25 * p.c + 0.75 * np.r_[c[:3], 0.9], p.c), p.f)


def fan(c, edge, leaves=11, spread=164):
    """The ravinala: blades open like a fan in the x-y plane, longest in the middle, radius 1."""
    from .turns import about
    out = []
    for a in np.linspace(-spread / 2, spread / 2, leaves):
        out.append(moved(leaf(c, edge, wide=0.115), 1 - 0.18 * (abs(a) / (spread / 2)) ** 2, (0, 0, 0.012 * np.cos(np.radians(3 * a))), about((0, 0, 1), -a)))
    return join("", out)


def tube(points, radii, colours, n=10):
    p, r = np.asarray(points, float), np.asarray(radii, float)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    s = np.cross(d, [0.0, 0.05, 1.0])
    s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
    u = np.cross(d, s)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return grid(p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None]), colours)


def baobab(bark, crown, seed=0):
    """A baobab of light, 1 high: a swollen trunk, bare branches up at the top, flat clouds of leaves."""
    r = np.random.default_rng(seed)
    prof = [(0.17, 0), (0.125, 0.05), (0.125, 0.25), (0.135, 0.42), (0.11, 0.58), (0.07, 0.68), (0.02, 0.72)]
    out = [lathe(prof, [fade(bark, 0.55 + 0.45 * y) for _, y in prof], 20), *(lathe([(w, 0.02), (w, 0.55), (0.01, 0.68)], [fade(0.5 * bark + 0.5 * WHITE, a)] * 3, 16) for w, a in ((0.09, 0.12), (0.06, 0.14), (0.03, 0.18)))]
    for a in np.linspace(0, 2 * np.pi, 7, endpoint=False) + r.uniform(0, 1):
        e = np.array([np.sin(a), 0, np.cos(a)]) * r.uniform(0.17, 0.33) + [0, r.uniform(0.84, 0.95), 0]
        s = np.array([0.05 * np.sin(a), 0.62, 0.05 * np.cos(a)])
        m = (s + e) / 2 + [0, -0.03, 0] + 0.05 * np.array([np.sin(a), 0, np.cos(a)])
        t = np.linspace(0, 1, 7)[:, None]
        out.append(tube((1 - t) ** 2 * s + 2 * t * (1 - t) * m + t * t * e, np.linspace(0.03, 0.01, 7), [fade(bark, 0.95)] * 7, 7))
        out.append(moved(cloud(crown, 5, r.integers(99), 0.85), (0.12, 0.05, 0.12), e + [0, 0.02, 0]))
    return join("", out)


def cloud(c, n=9, seed=0, a=0.6):
    """Round puffs in a disc of radius 1 (dust, foam)."""
    r = np.random.default_rng(seed)
    t = np.linspace(-np.pi / 2, np.pi / 2, 7)
    out = []
    for k in range(n):
        w = 2 * np.pi * (k + r.uniform(0, 0.6)) / n
        s, d = r.uniform(0.26, 0.46), r.uniform(0.45, 0.75)
        out.append(moved(lathe(np.c_[np.cos(t), np.sin(t)], [fade(c * (0.75 + 0.25 * (x + 1.57) / 3.14), a) for x in t], 10), s, (d * np.sin(w), 0.6 * s, d * np.cos(w))))
    return join("", out)


def wave(c, deep, seed=0):
    """A ring of water that curls outwards, radius 1, 0.5 high, foam on its lip."""
    r = np.random.default_rng(seed)
    n = 72
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    lift = 1 + 0.16 * np.sin(5 * a + r.uniform(0, 6)) + 0.09 * np.sin(11 * a)
    prof = np.array([(0.55, 0.0), (0.74, 0.10), (0.86, 0.30), (0.95, 0.43), (1.06, 0.46), (1.12, 0.38), (1.08, 0.33)])
    rows = np.stack([np.stack([x * np.sin(a), y * lift, x * np.cos(a)], -1) for x, y in prof])
    foam = lin(240, 252, 255)
    p = grid(rows, [fade(deep, 0.15), fade(deep, 0.75), fade(c, 0.85), fade(c, 0.95), foam, foam, fade(foam, 0.7)])
    drops = [moved(orb(c, 0.8), r.uniform(0.012, 0.03), (1.1 * np.sin(w), r.uniform(0.45, 0.72), 1.1 * np.cos(w))) for w in r.uniform(0, 6.28, 14)]
    return join("", [p] + drops)


def swirl(c, turns=1.6, high=1.0, r0=0.42, r1=0.62, arms=3):
    """Ribbons that climb round the figure: water, wind."""
    out = []
    for k in range(arms):
        t = np.linspace(0, 1, 60)
        a = 2 * np.pi * (turns * t + k / arms)
        rad = r0 + (r1 - r0) * t
        w = 0.13 * np.sin(np.pi * t) ** 0.6
        rows = [np.c_[rad * np.sin(a), high * t + s * w, rad * np.cos(a)] for s in (-0.5, 0, 0.5)]
        cols = np.array([[fade(c, 0.1 + 0.5 * np.sin(np.pi * x)) for x in t], [fade(WHITE, 0.2 + 0.75 * np.sin(np.pi * x)) for x in t], [fade(c, 0.05 + 0.4 * np.sin(np.pi * x)) for x in t]])
        out.append(grid(rows, cols, closed=False))
    return join("", out)


def tentacle(c, deep, curl=1.0, seed=0):
    """An arm of water out of the ground, 1 high, its tip curled over to the front, suckers of light on its inside."""
    t = np.linspace(0, 1, 34)
    a = np.where(t < 0.45, 0.25 * t, 0.11 + curl * 5.2 * (t - 0.45) ** 1.5)
    d = np.c_[0.18 * np.sin(5 * t + seed), np.cos(a), np.sin(a)]
    p = np.cumsum(d, 0) / 34 * 1.35
    p -= p[0]
    r = 0.105 * (1 - t) ** 0.75 + 0.006
    out = [tube(p, r, [fade(deep * (1 - x) + c * x, 0.8) for x in t], 14), tube(p, 0.45 * r, [fade(WHITE, 0.55)] * 34, 8)]
    front = np.cross(np.gradient(p, axis=0), [1.0, 0, 0])
    front /= np.linalg.norm(front, axis=1, keepdims=True) + 1e-9
    for k in range(5, 30, 3):
        out.append(moved(orb(lin(215, 250, 255), 0.9), 0.32 * r[k], p[k] - front[k] * r[k] * 0.9))
    return join("", out)


def cracks(c, n=9, seed=0):
    """Splits of light in the ground, radius 1."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a = 2 * np.pi * (k + r.uniform(-0.25, 0.25)) / n
        m = r.uniform(0.7, 1.0)
        t = np.linspace(0.12, m, 7)
        w = a + np.cumsum(r.normal(0, 0.07, 7))
        p = np.c_[t * np.sin(w), 0 * t + 0.004, t * np.cos(w)]
        s = np.c_[np.cos(w), 0 * w, -np.sin(w)] * (0.045 * (1 - (t / m) ** 1.5) + 0.002)[:, None]
        out.append(grid([p - s, p, p + s], [fade(c, 0.9), WHITE, fade(c, 0.9)], closed=False))
    return join("", out)
