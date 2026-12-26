"""Things that effects show and that have a name: notes, a treble clef, a staff, an equalizer, a record, a clock, a neon sign, stars, fire, flowers, feathers, lanterns, smoke, a harp, a whirlwind. Same meshes and marks as `fx`."""
import numpy as np

from .fx import BODY, FLAT, GLOW, SMOKE, THREAD, WHITE, ball, fade, grid, join, lathe, mix, moved, once, tube
from .turns import about, unit


def spline(points, n):
    """A smooth way through the points, evenly walked."""
    from scipy.interpolate import CubicSpline
    p = np.asarray(points, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** 0.6)]
    q = CubicSpline(s, p)(np.linspace(0, s[-1], 12 * n))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, d[-1], n), d, q[:, k]) for k in range(p.shape[1])], 1)


def solid(p, r, c, halo=0.5, n=10, along=None):
    """A tube one can touch, with a glow round it. r: radius or radii."""
    p = np.asarray(p, float)
    r = np.broadcast_to(np.asarray(r, float), len(p))
    out = [tube(p, r, [fade(mix(c, WHITE, 0.12), 1)] * len(p), n, BODY)]
    ends = [moved(ball(fade(mix(c, WHITE, 0.12), 1), BODY, n, 7), r[k], p[k]) for k in (0, -1)]
    ends[0].flow[:, 0], ends[1].flow[:, 0] = 0, 1
    out += ends
    if halo:
        out.append(tube(p, 2.6 * r, [fade(c, halo)] * len(p), 10, (0.24, 0, 0, 0)))
    return [moved(q, along=along) for q in out] if along else out


def note_head(c, at, s=1.0, halo=0.5):
    q = moved(ball(fade(mix(c, WHITE, 0.12), 1), BODY, 18, 11), s * np.array([0.150, 0.105, 0.085]), at, about((0, 0, 1), 24))
    g = moved(ball(fade(c, halo), (0.24, 0, 0, 0), 14, 9), s * np.array([0.27, 0.22, 0.2]), at, about((0, 0, 1), 24))
    return [q, g] if halo else [q]


@once
def note(c, kind="quaver", halo=0.5):
    """A note standing on the origin, 1 high, in the x-y plane. kind: crotchet, quaver, pair (two quavers and their beam)."""
    if kind == "pair":
        out = note_head(c, (-0.24, 0.12, 0), 1, halo) + note_head(c, (0.30, 0.20, 0), 1, halo)
        out += solid([(-0.105, 0.15, 0), (-0.105, 0.84, 0)], 0.026, c, 0) + solid([(0.435, 0.23, 0), (0.435, 0.93, 0)], 0.026, c, 0)
        beam = [solid([(-0.105, 0.84 - d, 0), (0.435, 0.93 - d, 0)], 0.036, c, halo if d == 0 else 0) for d in (0, 0.05, 0.10)]
        return join(out + [q for b in beam for q in b])
    out = note_head(c, (-0.10, 0.12, 0), 1, halo) + solid([(0.035, 0.15, 0), (0.035, 0.95, 0)], 0.026, c, 0.7 * halo)
    if kind == "quaver":
        p = spline([(0.035, 0.95, 0), (0.09, 0.80, 0), (0.24, 0.66, 0), (0.29, 0.50, 0), (0.22, 0.34, 0)], 16)
        out += solid(p, 0.055 * (1 - np.linspace(0, 1, 16)) ** 0.7 + 0.008, c, 0.7 * halo)
    return join(out)


@once
def notes(c, d, n=14, seed=0):
    """Notes of two colours in the air: a cylinder of radius 1 and height 1; let it fall, rise or turn."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a, far, s = 2.39996 * k + r.uniform(0, 0.5), np.sqrt(r.uniform(0.12, 1)), r.uniform(0.09, 0.16)
        m = note(c if k % 2 else d, ("quaver", "pair", "crotchet")[k % 3], 0.35)
        out.append(moved(m, s, (far * np.sin(a), (k + r.uniform(0, 0.8)) / n, far * np.cos(a)), about((0, 1, 0), r.uniform(-40, 40))))
    return join(out)


CLEF = [(0.015, 0.315), (0.095, 0.345), (0.125, 0.255), (0.045, 0.175), (-0.085, 0.185), (-0.175, 0.285), (-0.150, 0.425), (-0.040, 0.560), (0.075, 0.690), (0.115, 0.845), (0.065, 0.975),
        (-0.010, 0.945), (-0.045, 0.800), (-0.015, 0.560), (0.045, 0.250), (0.065, 0.060), (0.010, -0.045), (-0.080, -0.030)]


@once
def clef(c):
    """The treble clef, about 1 high, drawn as the hand draws it: from its curl outwards."""
    p = spline([(x, y + 0.05, 0.035 * np.sin(9 * y)) for x, y in CLEF], 110)
    t = np.linspace(0, 1, 110)
    out = solid(p, 0.013 + 0.017 * np.sin(np.pi * np.clip(1.25 * t, 0, 1)) ** 1.5, c, 0.55, 12)
    drop = moved(ball(fade(mix(c, WHITE, 0.12), 1), BODY, 14, 9), 0.045, p[-1] + [0, 0.012, 0])
    drop.flow[:, 0] = 1
    return join(out + [drop])


@once
def staff(c, d, waves=1.2, seed=0, bars=9):
    """Five lines that run along +z from the origin, 1 long, 0.24 high, waving, with their notes: drawn from its start."""
    r = np.random.default_rng(seed)
    t = np.linspace(0, 1, 60)
    wave = lambda x: np.stack([0.05 * np.sin(2 * np.pi * waves * 0.7 * x + 1) * x, 0.085 * np.sin(2 * np.pi * waves * x) * np.sqrt(x), x], -1)
    out = []
    for h in np.linspace(-0.12, 0.12, 5):
        p = wave(t) + [0, h, 0]
        out += [tube(p, np.full(60, 0.0055), [mix(c, WHITE, 0.55)] * 60, 6, THREAD), tube(p, np.full(60, 0.022), [fade(c, 0.42)] * 60, 6, (0.24, 0, 0, 0))]
    sheet = np.stack([wave(t) + [0, h, 0] for h in (-0.14, -0.05, 0.05, 0.14)])
    out.append(grid(sheet, np.array([[fade(c, a)] * 60 for a in (0, 0.22, 0.22, 0)]), FLAT, closed=False, noise=(0.6, 0.6), along="cols"))
    for k in range(bars):
        x = (k + 0.7) / (bars + 0.4)
        m = moved(note(d if k % 2 else mix(c, WHITE, 0.3), ("quaver", "crotchet", "pair")[k % 3], 0.4), 0.21, wave(np.array(x)) + [0, r.integers(-2, 3) * 0.04 - 0.05, 0], about((0, 1, 0), 90))
        m.flow[:, 0] = x
        out.append(m)
    return join(out)


def box(c, half, at=(0, 0, 0), edge=0.25):
    """A block with a soft edge."""
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    s, z = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.35, np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.35
    h = np.array([-1, -1, -1 + edge, 1 - edge, 1, 1])
    w = np.array([0.001, 1 - edge, 1, 1, 1 - edge, 0.001])
    rows = np.stack([np.stack([k * s, np.full(20, y), k * z], -1) for k, y in zip(w, h)]) * half + at
    return grid(rows, [fade(c, 1)] * 6, BODY)


@once
def bar(low, high, steps=9):
    """A column of an equalizer: blocks on top of each other, 1 high, 0.15 wide, from one colour to the other. `draw` it up and down with the bass."""
    out = []
    for k in range(steps):
        x = (k + 0.5) / steps
        q = box(mix(low, high, x), (0.075, 0.36 / steps, 0.05), (0, x, 0))
        g = moved(ball(fade(mix(low, high, x), 0.35), (0.24, 0, 0, 0), 10, 7), (0.16, 0.75 / steps, 0.12), (0, x, 0))
        q.flow[:, 0] = g.flow[:, 0] = x
        out += [q, g]
    return join(out)


@once
def record(c, label, light):
    """A record lying on the ground, radius 1: grooves that catch the light, a label, a hole."""
    r = np.r_[np.linspace(1.0, 0.36, 34), 0.345, 0.335, 0.05, 0.045]
    col = [fade(mix(c, light, 0.32 if k % 3 == 1 else 0.05), 1) for k in range(34)] + [fade(light, 1), fade(label, 1), fade(label, 1), fade(light, 1)]
    top = lathe(np.c_[r, 0 * r + 0.012], col, (0, 0, 0.25, 1), 72)
    rim = lathe(np.c_[[1.0, 1.012, 1.0], [0.012, 0.006, 0.0]], [fade(light, 1)] * 3, BODY, 72)
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    shine = np.clip(np.cos(2 * a), 0, 1) ** 6                                            # the two beams of light that lie on every record
    x = np.linspace(0.38, 0.98, 6)
    rows = np.stack([np.stack([k * np.sin(a), 0 * a + 0.016, k * np.cos(a)], -1) for k in x])
    return join([top, rim, grid(rows, np.array([[fade(light, 0.55 * s * np.sin(np.pi * (k - 0.36) / 0.64)) for s in shine] for k in x]), FLAT)])


@once
def dial(c, d):
    """A clock's face, radius 1, facing +z: two rings of light, twelve hours, minutes. No hands: `needle`."""
    a = np.linspace(0, 2 * np.pi, 97)
    out = []
    for r, w in ((1.0, 0.016), (0.90, 0.007), (0.30, 0.006)):
        p = np.c_[r * np.sin(a), r * np.cos(a), 0 * a]
        out += [tube(p, np.full(97, w), [mix(c, WHITE, 0.4)] * 97, 8, THREAD), tube(p, np.full(97, 3.2 * w), [fade(c, 0.4)] * 97, 8, (0.24, 0, 0, 0))]
    rr = np.linspace(0.05, 0.98, 6)
    rows = np.stack([np.c_[k * np.sin(a), k * np.cos(a), 0 * a - 0.01] for k in rr])
    out.append(grid(rows, [fade(c, 0.05 + 0.20 * k ** 3) for k in rr], FLAT, closed=False, noise=(0.5, 0.2)))
    for k in range(60):
        b = 2 * np.pi * k / 60
        e = np.array([np.sin(b), np.cos(b), 0])
        big = k % 5 == 0
        out += solid([e * (0.72 if big and k % 15 == 0 else 0.77 if big else 0.84), e * 0.87], 0.020 if big else 0.005, d if big else c, 0.3 if big else 0, 6)
    return join(out)


@once
def needle(c, wide=0.05):
    """A clock's hand, 1 long, up from the origin, in the x-y plane."""
    w = np.array([[0, -0.16], [0.6, -0.10], [1, 0.0], [0.75, 0.55], [0, 1.0], [-0.75, 0.55], [-1, 0.0], [-0.6, -0.10]]) * [wide, 1]
    rows = np.stack([np.c_[k * w[:, 0], k * (w[:, 1] - 0.3) + 0.3, 0 * w[:, 0] + z] for k, z in ((0.01, 0.022), (0.55, 0.022), (1, 0), (0.55, -0.022), (0.01, -0.022))])
    body = grid(rows, [fade(mix(c, WHITE, 0.25), 1)] * 5, BODY)
    return join([body, tube([(0, y, 0) for y in np.linspace(-0.1, 0.95, 6)], np.full(6, 0.09), [fade(c, 0.45)] * 6, 8, (0.24, 0, 0, 0)), moved(ball(fade(c, 1), BODY, 14, 9), 1.5 * wide)])


# strokes of the letters, in a box 0.62 wide and 1 high
_O = lambda x, y, rx, ry, a, b, n=14: [(x + rx * np.cos(t), y + ry * np.sin(t)) for t in np.radians(np.linspace(a, b, n))]
LETTERS = dict(
    D=[[(0, 0), (0, 1), (0.22, 1), *_O(0.22, 0.5, 0.36, 0.5, 90, -90), (0, 0)]],
    R=[[(0, 0), (0, 1), (0.30, 1), *_O(0.30, 0.75, 0.24, 0.25, 90, -90, 10), (0, 0.5)], [(0.26, 0.5), (0.56, 0)]],
    E=[[(0.52, 1), (0, 1), (0, 0), (0.52, 0)], [(0, 0.52), (0.44, 0.52)]],
    A=[[(-0.02, 0), (0.29, 1), (0.60, 0)], [(0.09, 0.34), (0.49, 0.34)]],
    M=[[(0, 0), (0, 1), (0.33, 0.42), (0.66, 1), (0.66, 0)]],
    B=[[(0, 0), (0, 1), (0.28, 1), *_O(0.28, 0.76, 0.22, 0.24, 90, -90, 10), (0, 0.52)], [(0.28, 0.52), *_O(0.28, 0.26, 0.28, 0.26, 90, -90, 10), (0, 0)]],
    I=[[(0, 0), (0, 1)]],
    G=[[*_O(0.32, 0.5, 0.32, 0.5, 48, 312, 22), (0.55, 0.13), (0.55, 0.46), (0.32, 0.46)]],
)
WIDE = dict(D=0.58, R=0.56, E=0.52, A=0.58, M=0.66, B=0.56, I=0.0, G=0.60)


@once
def sign(text, c, thick=0.065):
    """A word in tubes of light, 1 high, its middle on the origin, facing +z. Written from the left."""
    gap, x = 0.24, 0.0
    total = sum(WIDE[q] for q in text) + gap * (len(text) - 1)
    out = []
    for q in text:
        for s in LETTERS[q]:
            p = np.array(s, float)
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            n = max(6, int(d[-1] / 0.07))
            u = np.unique(np.r_[np.linspace(0, d[-1], n), d[1:-1] - 0.02, d[1:-1] + 0.02])
            p = np.c_[np.interp(u, d, p[:, 0]) + x - total / 2, np.interp(u, d, p[:, 1]) - 0.5, 0 * u]
            a = (x + 0.0) / total
            for m in solid(p, thick, c, 0.42, 12) + [tube(p + [0, 0, 0.55 * thick], np.full(len(p), 0.62 * thick), [fade(mix(c, WHITE, 0.75), 1)] * len(p), 8, BODY)]:
                m.flow[:, 0] = np.clip((m.v[:, 0] + total / 2) / total, 0, 1)
                out.append(m)
        x += WIDE[q] + gap
    return join(out)


@once
def star5(c, fat=0.28):
    """A star with five points one could hold, radius 1, facing +z."""
    a = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    r = np.where(np.arange(10) % 2 == 0, 1.0, 0.50)
    e = np.c_[r * np.sin(a), r * np.cos(a)]
    rows = np.stack([np.c_[k * e, np.full(10, z)] for k, z in ((0.01, fat), (0.5, 0.72 * fat), (1.0, 0), (0.5, -0.72 * fat), (0.01, -fat))])
    p = grid(rows, [fade(mix(c, WHITE, m), 1) for m in (0.55, 0.3, 0.0, 0.2, 0.3)], BODY)
    return join([p, moved(ball(fade(c, 0.5), (0.24, 0, 0, 0), 14, 9), (1.25, 1.25, 0.7))])


@once
def stars(c, d, n=16, seed=0, hollow=0.3):
    """Stars of all sizes in a cylinder of radius 1 and height 1; none nearer to its axis than `hollow`."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a, far = 2.39996 * k + r.uniform(0, 0.6), np.sqrt(r.uniform(hollow ** 2, 1))
        out.append(moved(star5(c if k % 3 else d), r.uniform(0.025, 0.065), (far * np.sin(a), (k + r.uniform(0, 0.8)) / n, far * np.cos(a)), about(unit(r.normal(size=3)), r.uniform(-50, 50))))
    return join(out)




# ---- fire, flowers, feathers, lanterns, smoke
@once
def flame(c, core, seed=0, tongues=6):
    """Fire standing on the origin, 1 high and about 0.7 wide: tongues that lean together, hot inside, torn at their tips. Drawn from the ground up."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(tongues):
        a = 2 * np.pi * k / tongues + r.uniform(-0.3, 0.3)
        far, high = (0.0, 1.0) if k == 0 else (r.uniform(0.10, 0.22), r.uniform(0.45, 0.85))
        t = np.linspace(0, 1, 18)
        bend = 0.09 * np.sin(4.5 * t + 6 * k) * t
        p = np.c_[far * np.cos(a) * (1 - 0.7 * t) + bend, high * t, far * np.sin(a) * (1 - 0.7 * t) + 0.6 * bend]
        w = (0.17 if k == 0 else 0.13) * (np.sin(np.pi * np.clip(0.10 + 0.90 * t, 0, 1)) ** 0.8 + 0.12 * (1 - t))
        out.append(tube(p, 1.5 * w, [fade(c, 0.50 * (1 - x) ** 0.6) for x in t], 14, (0.20, 0, 0, 0), (0.9, 0.7)))
        out.append(tube(p, 0.70 * w, [fade(mix(core, c, min(1, 0.25 + 1.2 * x)), 0.55 * (1 - 0.6 * x)) for x in t], 12, (0.18, 0.12, 0, 0), (0.85, 0.85)))
    return join(out)


@once
def petal(c, edge, wide=0.36, cup=0.35):
    """A petal one could hold, standing on the origin, 1 high, cupped to +z."""
    t = np.linspace(0, 1, 12)
    s = np.linspace(-1, 1, 9)
    w = wide * np.sin(np.pi * np.clip(0.06 + 0.90 * t ** 0.8, 0, 1)) ** 0.7
    rows = [np.c_[x * w, t - 0.05 * x * x * t, cup * (1.1 * t ** 1.7 - 0.2 * t) + 0.55 * w * x * x] for x in s]
    cols = np.array([[fade(mix(mix(c, edge, h ** 2), WHITE, 0.25 * (abs(x) < 0.2) * (1 - h)), 1) for h in t] for x in s])
    return grid(rows, cols, BODY, closed=False, noise=(0.25, 0.1), along="cols")


@once
def blossom(c, edge, heart, n=6):
    """A flower open to the sky, radius about 1, 0.9 high: two rows of petals, a heart that shines. Scale it thin and tall for a bud."""
    out = [moved(ball(fade(heart, 0.9), (0.24, 0.6, 0, 0), 16, 10), (0.42, 0.34, 0.42), (0, 0.30, 0))]
    for row, (lean, size, turn) in enumerate(((50, 1.0, 0.0), (24, 0.86, 0.5))):
        for k in range(n):
            a = 360 * (k + turn) / n
            p = moved(petal(c, edge), size, (0, 0, 0), about((1, 0, 0), lean))
            out.append(moved(p, 1, (0, 0.02, 0), about((0, 1, 0), a)))
    return join(out)


@once
def petals(c, d, n=22, seed=0, thing="petal"):
    """Petals, leaves or feathers in the air: a cylinder of radius 1 and height 1; let them fall or turn."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a, far, s = 2.39996 * k + r.uniform(0, 0.6), np.sqrt(r.uniform(0.10, 1)), r.uniform(0.06, 0.12)
        m = petal(c if k % 2 else d, d if k % 2 else c, 0.36 if thing == "petal" else 0.17 if thing == "leaf" else 0.12, 0.35 if thing != "feather" else 0.18)
        out.append(moved(m, s * (1 if thing == "petal" else 1.5), (far * np.sin(a), (k + r.uniform(0, 0.8)) / n, far * np.cos(a)), about(unit(r.normal(size=3)), r.uniform(0, 180))))
    return join(out)


@once
def paper_lantern(c, light):
    """A small lantern that floats: a ribbed belly, 1 high, a flame seen through it."""
    y = np.linspace(0, 1, 15)
    r = 0.40 * np.sin(np.pi * np.clip(0.12 + 0.76 * y, 0, 1)) ** 0.6 * (1 + 0.05 * np.cos(y * 14 * np.pi))
    out = [lathe(np.c_[r, y], [fade(mix(light, c, min(1, 0.15 + 1.7 * abs(q - 0.42))), 0.95) for q in y], (0, 0, 0.25, 0.5), 20, (0.25, 0.1))]
    out.append(moved(ball(fade(light, 0.8), GLOW, 12, 9), (0.22, 0.30, 0.22), (0, 0.42, 0)))
    out.append(moved(ball(fade(mix(c, light, 0.4), 0.34), (0.26, 0, 0, 0), 16, 11), (0.95, 0.95, 0.95), (0, 0.48, 0)))
    for h in (0.0, 1.0):
        out.append(lathe([(0.13, h - 0.04), (0.17, h - 0.04), (0.17, h + 0.04), (0.13, h + 0.04)], [fade(c * [0.25, 0.25, 0.25, 1], 1)] * 4, BODY, 14))
    return join(out)


@once
def plume(c, seed=0, n=16, a=0.55, waves=1.6):
    """Smoke that climbs in a curl, 1 high, thin at its foot, wide and thin-aired at its top. Drawn from the ground up."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        t = k / (n - 1)
        s = 0.035 + 0.13 * t
        p = ball(fade(c, a * (1 - 0.75 * t)), SMOKE, 12, 8, (0.6, 0.35))
        p.c[:, :3] *= 0.80 + 0.20 * p.v[:, 1:2]
        x = 0.16 * t ** 0.7 * np.sin(2 * np.pi * waves * t + seed)
        out.append(moved(p, (s, 1.35 * s, s), (x + r.uniform(-0.02, 0.02), 0.03 + 0.92 * t, 0.10 * t * np.cos(2 * np.pi * waves * t + seed)), along=(max(0, t - 0.04), t)))
    return join(out)


@once
def great_harp(horn, string, n=9):
    """A harp as tall as a house: a crescent of horn standing on the origin in the x-y plane, 1 high, open to +x, its strings of light. Drawn from its foot."""
    a = np.radians(np.linspace(-105, 105, 40))
    p = np.c_[0.16 - 0.50 * np.cos(a), 0.5 + 0.50 * np.sin(a), 0 * a]
    out = [tube(p, 0.012 + 0.036 * np.cos(a * 0.80) ** 1.2, [fade(horn, 1)] * 40, 12, BODY)]
    out.append(tube(p, 0.05 + 0.06 * np.cos(a * 0.80), [fade(string, 0.35)] * 40, 10, (0.22, 0, 0, 0)))
    for x in np.linspace(-0.27, 0.22, n):
        h = 0.5 * np.sqrt(max(0.0, 1 - ((0.16 - x) / 0.5) ** 2))
        q = np.c_[np.full(6, x), np.linspace(0.5 - h, 0.5 + h, 6), np.zeros(6)]
        out.append(tube(q, [0.004] * 6, [fade(mix(string, WHITE, 0.4), 0.7)] * 6, 6, THREAD))
        out.append(tube(q, [0.013] * 6, [fade(string, 0.35)] * 6, 8, (0.22, 0, 0, 0)))
    return join(out)


@once
def twister(c, d, turns=3.2, arms=5):
    """A whirlwind standing on the origin, 1 high, narrow at its foot, radius about 0.5 at its top: ribbons of wind, dust in them."""
    out = []
    t = np.linspace(0, 1, 90)
    for k in range(arms):
        a = 2 * np.pi * (turns * (t ** 0.8) + k / arms)
        rad = 0.05 + 0.42 * t ** 1.3
        s = np.array([-0.5, -0.2, 0.15, 0.40, 0.5])
        w = 0.05 + 0.13 * t
        rows = np.array([np.c_[(rad + 0.03 * np.cos(np.pi * x)) * np.sin(a), t + x * w, (rad + 0.03 * np.cos(np.pi * x)) * np.cos(a)] for x in s])
        e = np.sin(np.pi * np.clip(0.06 + 0.88 * t, 0, 1)) ** 0.6
        cols = np.array([[fade(mix(c if k % 2 else d, WHITE, m), q * h) for h in e] for q, m in ((0, 0), (0.10, 0), (0.24, 0.1), (0.52, 0.5), (0, 0.3))])
        out.append(grid(rows, cols, FLAT, closed=False, noise=(0.8, 1.0), along="cols"))
    return join(out)
