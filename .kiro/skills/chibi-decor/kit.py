"""Pieces a stage set is made of: ground, stones, plants, houses, lamps, sky. Headless Blender (bpy), nothing downloaded: photographs are looked at (`photos/`), never pasted.

One unit is the height of the figure. z goes up, the figure stands in the middle and looks at -y; `at(azimuth, radius)`: 0 degrees is right behind it, the plus side is on the right of the picture.
A shape is (points, faces); `Set.put` gives it a matter and a place. What is `near` becomes real 3D in the file (light baked in its colours), everything else is painted once, as a panorama seen from the middle."""
import math

import bpy
import numpy as np

TAU = math.tau


# ---- numbers
def rng(seed):
    return np.random.default_rng(seed)


def at(azimuth, radius, z=0.0):
    a = math.radians(azimuth)
    return np.array([math.sin(a) * radius, math.cos(a) * radius, z])


def noise(p, scale=1.0, seed=0, octaves=4):
    """Smooth noise around 0, about -1 to 1, of points (n, 3)."""
    p = np.asarray(p, float) * scale + seed * 17.31
    total, power, size = np.zeros(len(p)), 1.0, 0.0
    for _ in range(octaves):
        i = np.floor(p).astype(np.int64)
        f = p - i
        f = f * f * (3 - 2 * f)
        s = np.zeros(len(p))
        for c in range(8):
            o = np.array([c & 1, c >> 1 & 1, c >> 2])
            q = i + o
            h = (q[:, 0] * 374761393 + q[:, 1] * 668265263 + q[:, 2] * 1440662683) & 0xFFFFFFFF
            h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
            s += ((h ^ (h >> 16)) & 0xFFFF) / 32767.5 * np.prod(np.where(o, f, 1 - f), 1)
        total += (s - 1) * power
        size += power
        p, power = p * 2.03 + 5.1, power * 0.5
    return total / size * 1.6


def turned(v, z=0.0, x=0.0, y=0.0):
    """Degrees: leans (x forward and back, y left and right), then turns about the vertical."""
    a, b, c = (math.radians(k) for k in (z, x, y))
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    ry = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    return np.asarray(v, float) @ (rz @ ry @ rx).T


def move(s, place=(0, 0, 0), size=1.0, z=0.0, x=0.0, y=0.0):
    return turned(np.asarray(s[0], float) * size, z, x, y) + np.asarray(place, float), s[1]


def join(*shapes):
    vs, fs, n = [], [], 0
    for v, f in shapes:
        vs.append(np.asarray(v, float))
        fs += [tuple(i + n for i in q) for q in f]
        n += len(v)
    return np.concatenate(vs), fs


# ---- shapes
def rows(p, closed=True, caps=False):
    """A grid of points (rows, columns, 3) as a surface."""
    r, c = p.shape[:2]
    f = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i in range(r - 1) for j in range(c if closed else c - 1)]
    if caps:
        f += [tuple(range(c))[::-1], tuple((r - 1) * c + j for j in range(c))]
    return p.reshape(-1, 3), f


def lathe(profile, n=24, caps=True):
    """Radii and heights turned about the vertical."""
    a = np.arange(n) / n * TAU
    return rows(np.array([[(r * math.cos(t), r * math.sin(t), z) for t in a] for r, z in profile]), caps=caps)


def box(x, y, z, cut=0.0):
    """Sizes; it stands on z = 0. `cut`: bevelled upright edges."""
    a, b = x / 2, y / 2
    c = min(cut, a * 0.9, b * 0.9)
    q = [(-a, -b), (a, -b), (a, b), (-a, b)] if not c else [(-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)]
    return rows(np.array([[(*k, h) for k in q] for h in (0, z)], float), caps=True)


def tube(points, radii, n=8, caps=True):
    p = np.asarray(points, float)
    r = np.broadcast_to(np.asarray(radii, float), len(p))
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    side = np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < 0.9 else (1, 0, 0))
    out = []
    for i in range(len(p)):
        side = side - t[i] * (side @ t[i])
        side /= np.linalg.norm(side) + 1e-9
        up = np.cross(t[i], side)
        out.append([p[i] + r[i] * (math.cos(a) * side + math.sin(a) * up) for a in np.arange(n) / n * TAU])
    return rows(np.array(out), caps=caps)


def ball(n=16, m=10):
    a = np.linspace(-math.pi / 2, math.pi / 2, m)
    return lathe([(max(1e-3, math.cos(k)), math.sin(k)) for k in a], n)


def rock(size=(1, 1, 1), seed=0, rough=0.28, fine=24, flat=0.35):
    """A stone: a ball pushed by noise, with a few flat faces cut in it; it is sunk a little in the ground."""
    v, f = ball(fine, fine * 2 // 3)
    v = v * (1 + rough * noise(v, 1.1, seed, 4)[:, None])
    r = rng(seed)
    for _ in range(9):
        d = r.normal(size=3)
        d /= np.linalg.norm(d)
        over = v @ d - r.uniform(0.62, 0.92)
        v -= np.where(over > 0, over, 0)[:, None] * d * (1 - flat * 0.3)
    v = v + 0.035 * noise(v, 5, seed + 3, 3)[:, None] * v
    return v * np.asarray(size, float) / 2 + (0, 0, np.asarray(size, float)[2] * 0.26), f


def monolith(high=2.0, wide=0.7, thick=0.4, seed=0, n=22, m=30):
    """A standing stone: worn edges, a head that is not level."""
    t = np.linspace(0, 1, m)
    a = np.arange(n) / n * TAU
    sx, sy = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.45, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.45
    p = np.array([[(x * wide / 2 * k, y * thick / 2 * k, h * high) for x, y in zip(sx, sy)] for h in t for k in [(1 - 0.22 * h) * (1 - max(0, (h - 0.9) / 0.1) ** 2.5 * 0.55)]])
    q = p.reshape(-1, 3)
    d = noise(q, 2.2, seed, 5)[:, None] * 0.11 + noise(q, 7, seed + 2, 3)[:, None] * 0.03
    out = q * (1, 1, 0) / (np.linalg.norm(q[:, :2], axis=1)[:, None] + 1e-6)
    q = q + out * d * wide * 1.4
    q[:, 2] += 0.10 * high * q[:, 2] / high * noise(q * (1, 1, 0), 1.6, seed + 9, 2)
    return rows(q.reshape(m, n, 3), caps=True)


def land(inner, outer, height, turns=240, rings=60, power=1.6):
    """Ground between two radii, finer near the middle; `height(x, y)` gives z."""
    r = inner + (outer - inner) * np.linspace(0, 1, rings) ** power
    a = np.arange(turns) / turns * TAU
    x, y = np.outer(r, np.cos(a)), np.outer(r, np.sin(a))
    p = np.stack([x, y, height(x.ravel(), y.ravel()).reshape(x.shape)], -1)
    return rows(p)


def ridge(radius, high, seed=0, start=-180, end=180, n=300, deep=14, sharp=1.0, base=-0.5, wave=1.0):
    """Mountains around the horizon at a radius: a wall whose crest is noise."""
    a = np.linspace(start, end, n)
    crest = np.array([noise(np.array([[math.sin(math.radians(k)) * wave * 3, math.cos(math.radians(k)) * wave * 3, 0.3]]), 1, seed, 6)[0] for k in a])
    crest = high * (0.35 + 0.65 * (np.abs(crest) ** sharp * np.sign(crest) * 0.5 + 0.5))
    p = []
    for j in range(deep):
        k = j / (deep - 1)
        ring = np.array([at(b, radius * (1 - 0.16 * (1 - k)), base + (c - base) * k ** 1.5) for b, c in zip(a, crest)])
        d = noise(ring, 6 / radius, seed + 4, 5)
        ring[:, :2] *= (1 + 0.05 * d * (1 - k * 0.5))[:, None]
        p.append(ring)
    return rows(np.array(p), closed=False)


def leaves(centres, spread, count, size, seed=0, up=0.3, long=1.6):
    """Leaves as small folded blades, thrown in blobs around centres (n, 3)."""
    r = rng(seed)
    c = np.asarray(centres, float).reshape(-1, 3)
    pick = r.integers(0, len(c), count)
    d = r.normal(size=(count, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    q = c[pick] + d * np.asarray(spread) * r.uniform(0.45, 1, count)[:, None] ** 0.6
    t = d + r.normal(size=(count, 3)) * 0.6 + (0, 0, up)
    t /= np.linalg.norm(t, axis=1)[:, None]
    s = np.cross(t, r.normal(size=(count, 3)))
    s /= np.linalg.norm(s, axis=1)[:, None] + 1e-9
    k = (size * r.uniform(0.6, 1.3, count))[:, None]
    v = np.stack([q, q + (t * long * 0.5 + s * 0.42) * k, q + t * long * k, q + (t * long * 0.5 - s * 0.42) * k], 1).reshape(-1, 3)
    return v, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(count)]


def grass(places, high=0.25, wide=0.012, seed=0, bend=0.5, segments=3, wind=(0.0, 0.0)):
    """Blades from points of the ground (n, 3)."""
    r = rng(seed)
    p = np.asarray(places, float)
    n = len(p)
    a = r.uniform(0, TAU, n)
    d = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1)
    s = np.stack([-np.sin(a), np.cos(a), np.zeros(n)], 1) * wide
    h = high * r.uniform(0.55, 1.2, n)
    lean = d * (bend * h * r.uniform(0.3, 1, n))[:, None] + np.array([*wind, 0]) * h[:, None]
    v = []
    for j in range(segments + 1):
        k = j / segments
        m = p + lean * k * k + np.array([0, 0, 1]) * (h * (k - 0.12 * k * k))[:, None]
        w = s * (1 - k) ** 0.7
        v += [m - w, m + w] if j < segments else [m]
    v = np.stack(v, 1)
    f, c = [], v.shape[1]
    for i in range(n):
        o = i * c
        f += [(o + 2 * j, o + 2 * j + 1, o + 2 * j + 3, o + 2 * j + 2) for j in range(segments - 1)] + [(o + 2 * segments - 2, o + 2 * segments - 1, o + 2 * segments)]
    return v.reshape(-1, 3), f


def branches(seed=0, high=1.0, thick=0.06, levels=4, spread=0.7, split=(2, 3), shrink=0.68, up=0.35, start=0.45, n=7):
    """A tree's wood; answers (shape, places of the twigs)."""
    r = rng(seed)
    parts, tips = [], []

    def grow(p, d, long, thickness, level):
        pts = [p]
        for k in range(4):
            d = d + r.normal(size=3) * 0.13 + (0, 0, up * 0.08)
            d /= np.linalg.norm(d)
            pts.append(pts[-1] + d * long / 4)
        end = thickness * (0.62 if level < levels else 0.25)
        parts.append(tube(pts, np.linspace(thickness, end, 5), max(4, n - level)))
        if level >= levels:
            tips.append(pts[-1])
            return
        turn = r.uniform(0, TAU)
        many = r.integers(split[0], split[1] + 1)
        for j in range(many):
            a = turn + TAU * j / many + r.normal() * 0.3
            e = d + spread * (math.cos(a) * np.array([1, 0, 0]) + math.sin(a) * np.array([0, 1, 0])) + (0, 0, up * 0.3)
            grow(pts[-1], e / np.linalg.norm(e), long * shrink * r.uniform(0.8, 1.15), end * 0.95, level + 1)

    grow(np.zeros(3), np.array([0, 0, 1.0]), high * start, thick, 0)
    return join(*parts), np.array(tips)


def baobab(seed=0, high=3.0):
    """Barrel trunk, short crown (photos/baobab_day.jpg, baobab_sunset.jpg); answers (wood, tips)."""
    t = np.linspace(0, 1, 26)
    a = np.arange(26) / 26 * TAU
    p = []
    for k in t:
        r = 0.150 * (1 + 0.55 * math.exp(-k * 9) + 0.10 * math.sin(k * 3.1) - 0.52 * max(0, k - 0.72) / 0.28)
        p.append([((r * (1 + 0.07 * math.sin(5 * b + seed) * (1 - k * 0.6) + 0.04 * math.sin(11 * b))) * math.cos(b), (r * (1 + 0.07 * math.sin(5 * b + seed) * (1 - k * 0.6))) * math.sin(b), k * 0.66) for b in a])
    trunk = rows(np.array(p), caps=True)
    r = rng(seed)
    parts, tips = [trunk], []
    for j in range(7):
        s, q = branches(seed * 10 + j, 0.42, 0.036, 3, 0.95, (2, 3), 0.72, 0.15, 0.42)
        b = TAU * j / 7 + r.normal() * 0.2
        lean = r.uniform(42, 74) if j else 8
        o = np.array([math.cos(b) * 0.055, math.sin(b) * 0.055, 0.60 + r.uniform(-0.03, 0.05)])
        m = lambda v, b=b, lean=lean, o=o: turned(v, math.degrees(b), 0, lean) + o
        parts.append((m(s[0]), s[1]))
        tips.append(m(q))
    v, f = join(*parts)
    return (v * high, f), np.concatenate(tips) * high


def fan_palm(high=1.6, leaves_=17, seed=0):
    """The traveller's palm: one flat fan of long leaves; answers (stalks, blades)."""
    r = rng(seed)
    stalks, blades = [tube([(0, 0, 0), (0.02, 0, high * 0.18), (0, 0, high * 0.32)], [0.07 * high, 0.055 * high, 0.05 * high], 9)], []
    for j in range(leaves_):
        a = math.radians(-82 + 164 * j / (leaves_ - 1) + r.normal() * 1.5)
        d = np.array([math.sin(a), r.normal() * 0.05, math.cos(a)])
        o = np.array([math.sin(a) * 0.05 * high, 0, high * 0.30])
        long = high * 0.68 * r.uniform(0.9, 1.08)
        pts = [o + d * long * k - np.array([0, 0, 1]) * (abs(math.sin(a)) * 0.35 * long * k ** 3) for k in np.linspace(0, 1, 13)]
        stalks.append(tube(pts[:7], np.linspace(0.016, 0.008, 7) * high, 5))
        side = np.cross(d, (0, 1, 0))
        g = []
        for i, k in enumerate(np.linspace(0, 1, 8)):
            w = 0.085 * high * math.sin(math.pi * min(1, 0.12 + 0.88 * k)) ** 0.6 * (1 if i < 7 else 0.05)
            m = pts[5 + i]
            g.append([m - side * w + (0, 0.02 * high, 0), m, m + side * w + (0, 0.02 * high, 0)])
        blades.append(rows(np.array(g), closed=False))
    return join(*stalks), join(*blades)


def roof(x, y, high, lift=0.16, over=0.25, ribs=26, thick=0.05):
    """A hipped roof with corners that rise (photos/pavilion.jpg), with rows of round tiles; it stands on z = 0. Answers (tiles, ridges)."""
    a, b = x / 2 + over, y / 2 + over
    top = max(0.0, (x - y) / 2)

    def point(u, k, side):
        """u along the eave -1 to 1, k from the eave (0) to the ridge (1)."""
        run = [(u * a, -b), (a, u * b), (-u * a, b), (-a, -u * b)][side]
        ex, ey = run
        q = k ** 0.85
        rx = max(-top, min(top, ex))
        z = high * k ** 1.55 + lift * abs(u) ** 3.2 * (1 - k) ** 2
        return np.array([ex + (rx - ex) * q, ey * (1 - q), z])

    tiles, ridges = [], []
    for side in range(4):
        n = ribs if side % 2 == 0 else max(6, int(ribs * b / a))
        u = np.linspace(-1, 1, n * 4 + 1)
        g = []
        for k in np.linspace(0, 1, 9):
            row = [point(c, k, side) for c in u]
            bump = np.abs(np.sin(np.linspace(0, n * math.pi, len(u)))) * thick * 0.8 * (1 - 0.5 * k)
            g.append([p + (0, 0, h) for p, h in zip(row, bump)])
        tiles.append(rows(np.array(g), closed=False))
        g = [[point(c, 0, side) + (0, 0, h) for c in u] for h in (-thick, 0.0)]
        ridges.append(rows(np.array(g), closed=False))
        ridges.append(tube([point(1, k, side) + (0, 0, thick * 0.6) for k in np.linspace(0, 1, 10)], thick * 0.75, 7))
    ridges.append(tube([(-top - 0.02, 0, high + thick * 0.4), (top + 0.02, 0, high + thick * 0.4)], thick * 1.2, 8))
    return join(*tiles), join(*ridges)


def lantern(high=0.42, wide=0.3, ribs=9):
    """A paper lantern hung from its top at z = 0; answers (paper, wood)."""
    k = np.linspace(-1, 1, ribs * 3 + 1)
    p = [(wide / 2 * (1 - abs(c) ** 2.6 * 0.42) * (1 + 0.018 * math.cos(i / 3 * TAU)), -high / 2 - high * 0.12 + c * high * 0.40) for i, c in enumerate(k)]
    paper = lathe(p, 18, caps=False)
    wood = join(*[move(lathe([(wide * 0.29, 0), (wide * 0.31, high * 0.03), (wide * 0.29, high * 0.07)], 16), (0, 0, z)) for z in (-high * 1.06, -high * 0.24)],
                tube([(0, 0, -high * 0.2), (0, 0, 0)], 0.006, 5), tube([(0, 0, -high * 1.05), (0, 0, -high * 1.4)], [0.012, 0.022], 6))
    return paper, wood


def flower(seed=0, high=1.0, wide=0.5, petals=6):
    """A lily with petals rolled back; answers (stalk and leaves, petals, hearts)."""
    r = rng(seed)
    bend = r.normal(size=2) * 0.12
    top = np.array([*bend * high, high])
    pts = [np.array([*(bend * high * k * k), high * k]) for k in np.linspace(0, 1, 8)]
    green = [tube(pts, np.linspace(0.024, 0.014, 8) * high, 6)]
    for j in range(7):
        k = 0.12 + 0.1 * j
        a = j * 2.4 + seed
        d = np.array([math.cos(a), math.sin(a), 0.55])
        o = pts[0] + (top - pts[0]) * k
        long = high * 0.34 * (1 - 0.4 * k)
        side = np.array([-math.sin(a), math.cos(a), 0])
        green.append(rows(np.array([[o + d * long * t - (0, 0, 0.5 * long * t * t) + side * w * s for s in (-1, 0, 1)] for t in np.linspace(0, 1, 6) for w in [0.05 * high * math.sin(math.pi * (0.08 + 0.92 * t))]]), closed=False))
    red = []
    for j in range(petals):
        a = TAU * j / petals + seed
        out, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        g = []
        for t in np.linspace(0, 1, 10):
            u = t * 2.6
            m = top + out * wide * 0.5 * (0.10 + 1.0 * t ** 1.1 - 0.18 * t ** 5) + np.array([0, 0, wide * (0.55 * math.sin(u) - 0.10 * t ** 3)])
            w = wide * 0.17 * math.sin(math.pi * (0.1 + 0.9 * t)) ** 0.8
            g.append([m - side * w + (0, 0, w * 0.35), m, m + side * w + (0, 0, w * 0.35)])
        red.append(rows(np.array(g), closed=False))
    hearts = [tube([top, top + np.array([math.cos(b) * 0.12, math.sin(b) * 0.12, 0.62]) * wide], [0.008, 0.02], 5) for b in np.arange(6) / 6 * TAU + 0.5]
    return join(*green), join(*red), join(*hearts)


def scatter(n, r0, r1, seed=0, keep=None, sector=None):
    """Places on the ground between two radii, (n, 3) with z = 0; `sector` (from, to) in degrees; `keep(x, y)` says yes."""
    r = rng(seed)
    rad = np.sqrt(r.uniform(r0 * r0, r1 * r1, n))
    a = np.radians(r.uniform(*(sector or (-180, 180)), n))
    p = np.stack([np.sin(a) * rad, np.cos(a) * rad, np.zeros(n)], 1)
    return p[keep(p[:, 0], p[:, 1])] if keep else p


# ---- matters
def lin(h):
    """#rrggbb to linear light."""
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1.0)


class Graph:
    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()

    def __call__(self, kind, inputs=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n

    def ramp(self, fac, stops):
        n = self("ShaderNodeValToRGB", {"Fac": fac})
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for x, (p, c) in zip(e, stops):
            x.position, x.color = p, lin(c) if isinstance(c, str) else c
        return n.outputs["Color"]

    def math(self, op, a, b=0.0, clamp=False):
        return self("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]


# ---- a set
class Set:
    def __init__(self, name, haze="#8899aa", mist=(9.0, 60.0, 0.85), ground="#555555", lamps=None):
        """`haze`: the colour of the air far away; `mist`: from where to where it grows, and how much at the end. `ground`: the light of the floor under the figure; `lamps`: colours the figure's own lamps take."""
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.name, self.haze, self.mist, self.ground = name, haze, mist, ground
        self.lamps = lamps or {}
        self.parts, self.matters, self.near, self.extras, self.shine, self.drift = {}, {}, {}, {}, {}, None
        self.scene = bpy.context.scene

    def matter(self, name, dark, light=None, scale=3.0, rough=0.85, bump=0.35, metal=0.0, glow=0.0, moss=None, lines=None, thin=0.0, haze=True, stretch=(1, 1, 1)):
        """Two colours mixed by noise, with relief. `glow`: it gives light. `moss` (colour, amount): what grows on what looks up. `lines` (colour, scale, width, glow): cracks or veins. `thin`: light goes through (leaves, paper)."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        g = Graph(m.node_tree)
        place = g("ShaderNodeNewGeometry")
        p = g("ShaderNodeVectorMath", {0: place.outputs["Position"], 1: stretch}, operation="MULTIPLY").outputs[0]
        big = g("ShaderNodeTexNoise", {"Vector": p, "Scale": scale, "Detail": 9.0, "Roughness": 0.62}).outputs[0]
        colour = g.ramp(big, [(0.30, dark), (0.70, light or dark)])
        if moss:
            up = g("ShaderNodeSeparateXYZ", {0: place.outputs["Normal"]}).outputs[2]
            grow = g.math("MULTIPLY", g("ShaderNodeMapRange", {0: g.math("ADD", up, g.math("MULTIPLY", big, 0.9)), 1: 0.85, 2: 1.25}).outputs[0], moss[1])
            colour = self.mixed(g, grow, colour, lin(moss[0]))
        hill = big
        light_up = None
        if lines:
            c, s, w, lit = lines
            bent = g("ShaderNodeVectorMath", {0: p, 1: g("ShaderNodeTexNoise", {"Vector": p, "Scale": s * 1.3}).outputs[1]}, operation="ADD").outputs[0]
            edge = g("ShaderNodeTexVoronoi", {"Vector": bent, "Scale": s}, feature="DISTANCE_TO_EDGE").outputs[0]
            cut = g("ShaderNodeMapRange", {0: edge, 1: w, 2: 0.0}).outputs[0]
            colour = self.mixed(g, cut, colour, lin(c))
            hill = g.math("SUBTRACT", big, g.math("MULTIPLY", cut, 0.5))
            light_up = g.math("MULTIPLY", g.math("POWER", cut, 1.5), lit) if lit else None
        small = g("ShaderNodeTexNoise", {"Vector": p, "Scale": scale * 7, "Detail": 6.0}).outputs[0]
        relief = g("ShaderNodeBump", {"Height": g.math("ADD", hill, g.math("MULTIPLY", small, 0.25)), "Strength": bump, "Distance": 0.12}).outputs[0]
        body = g("ShaderNodeBsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Metallic": metal, "Normal": relief})
        if glow:
            body.inputs["Emission Strength"].default_value = glow
            m.node_tree.links.new(colour, body.inputs["Emission Color"])
        elif light_up:
            body.inputs["Emission Color"].default_value = lin(lines[0])
            m.node_tree.links.new(light_up, body.inputs["Emission Strength"])
        out = body.outputs[0]
        if thin:
            out = g("ShaderNodeMixShader", {0: thin, 1: out, 2: g("ShaderNodeBsdfTranslucent", {"Color": colour}).outputs[0]}).outputs[0]
        if haze:
            far = g("ShaderNodeVectorMath", {0: place.outputs["Position"]}, operation="LENGTH").outputs["Value"]
            veil = g("ShaderNodeMapRange", {0: far, 1: self.mist[0], 2: self.mist[1], 3: 0.0, 4: self.mist[2]}, interpolation_type="SMOOTHSTEP").outputs[0]
            # Air is thicker near the ground.
            z = g("ShaderNodeSeparateXYZ", {0: place.outputs["Position"]}).outputs[2]
            veil = g.math("MULTIPLY", veil, g("ShaderNodeMapRange", {0: z, 1: 0.0, 2: 16.0, 3: 1.0, 4: 0.55}).outputs[0])
            out = g("ShaderNodeMixShader", {0: veil, 1: out, 2: g("ShaderNodeEmission", {"Color": lin(self.haze)}).outputs[0]}).outputs[0]
        g("ShaderNodeOutputMaterial", {"Surface": out})
        self.matters[name] = m
        return name

    @staticmethod
    def mixed(g, k, a, b):
        n = g.t.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        colours = [s for s in n.inputs if s.type == "RGBA"]
        for s, v in ((n.inputs[0], k), (colours[0], a), (colours[1], b)):
            if isinstance(v, bpy.types.NodeSocket):
                g.t.links.new(v, s)
            else:
                s.default_value = v
        return next(s for s in n.outputs if s.type == "RGBA")

    def light(self, name, colour, power=1.0):
        """Something that only shines: moon, window, flame."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        g = Graph(m.node_tree)
        g("ShaderNodeOutputMaterial", {"Surface": g("ShaderNodeEmission", {"Color": lin(colour), "Strength": power}).outputs[0]})
        self.matters[name] = m
        self.shine[name] = lin(colour)[:3]
        return name

    def put(self, node, shape, matter, place=(0, 0, 0), size=1.0, z=0.0, x=0.0, y=0.0, smooth=False):
        """Adds a shape to a piece; pieces are cut in objects by `node`. Names in `near` go in the file, the others in the panorama."""
        self.parts.setdefault(node, []).append((move(shape, place, size, z, x, y), matter, smooth))

    def real(self, node, float_=None, spin=None, about=(0, 0, 0), beam=False):
        """This piece is real 3D. `float_` (height, seconds): it goes up and down; `spin` (turns a second, axis x y z): it turns about `about`; `beam`: it adds its light, nothing hides it."""
        self.near[node] = {k: v for k, v in dict(float=float_, spin=spin, beam=beam or None).items() if v is not None} | {"about": [float(k) for k in about]}

    def sun(self, colour, power, azimuth, height, soft=3.0):
        lamp = bpy.data.lights.new("sun", "SUN")
        lamp.color, lamp.energy, lamp.angle = lin(colour)[:3], power, math.radians(soft)
        o = bpy.data.objects.new("sun", lamp)
        o.rotation_euler = (math.radians(90 - height), 0, math.radians(180 - azimuth))
        self.scene.collection.objects.link(o)

    def lamp(self, colour, power, place, size=0.15):
        lamp = bpy.data.lights.new("lamp", "POINT")
        lamp.color, lamp.energy, lamp.shadow_soft_size = lin(colour)[:3], power, size
        o = bpy.data.objects.new("lamp", lamp)
        o.location = place
        self.scene.collection.objects.link(o)

    def sky(self, stops, strength=1.0, clouds=None, stars=0.0, sun=None):
        """`stops`: (height from -0.2 at the bottom to 1 above, colour). `clouds` (light colour, amount 0-1, scale, dark colour). `sun` (azimuth, height, colour, size, glow): the light around a disc."""
        w = bpy.data.worlds.new("sky")
        w.use_nodes = True
        self.scene.world = w
        g = Graph(w.node_tree)
        d = g("ShaderNodeTexCoord").outputs["Generated"]
        z = g("ShaderNodeSeparateXYZ", {0: d}).outputs[2]
        colour = g.ramp(g("ShaderNodeMapRange", {0: z, 1: -0.2, 2: 1.0}).outputs[0], [((h + 0.2) / 1.2, c) for h, c in stops])
        if stars:
            s = g("ShaderNodeTexVoronoi", {"Vector": d, "Scale": 75.0})
            bright = g.math("POWER", g("ShaderNodeSeparateColor", {0: s.outputs["Color"]}).outputs[0], 5.0)
            dot = g("ShaderNodeMapRange", {0: s.outputs["Distance"], 1: 0.10, 2: 0.02}).outputs[0]
            many = g.math("MULTIPLY", g.math("MULTIPLY", dot, bright), g("ShaderNodeMapRange", {0: z, 1: 0.02, 2: 0.35}).outputs[0])
            colour = self.added(g, colour, g.math("MULTIPLY", many, stars * 3), (1, 1, 1, 1))
        if sun:
            way = at(sun[0], math.cos(math.radians(sun[1])), math.sin(math.radians(sun[1])))
            near = g.math("MAXIMUM", g("ShaderNodeVectorMath", {0: d, 1: tuple(way)}, operation="DOT_PRODUCT").outputs["Value"], 0.0)
            colour = self.added(g, colour, g.math("MULTIPLY", g.math("POWER", near, 60.0), 0.55 * sun[4]), lin(sun[2]))
            colour = self.added(g, colour, g.math("MULTIPLY", g.math("POWER", near, 7.0), 0.30 * sun[4]), lin(sun[2]))
        if clouds:
            # Seen on a ceiling: flat towards the horizon.
            up = g.math("ADD", g.math("ABSOLUTE", z), 0.16)
            flat = g("ShaderNodeCombineXYZ", {0: g.math("DIVIDE", g("ShaderNodeSeparateXYZ", {0: d}).outputs[0], up), 1: g.math("DIVIDE", g("ShaderNodeSeparateXYZ", {0: d}).outputs[1], up), 2: 0.0}).outputs[0]
            n = g("ShaderNodeTexNoise", {"Vector": flat, "Scale": clouds[2], "Detail": 10.0, "Roughness": 0.58, "Distortion": 0.5}).outputs[0]
            low = 0.66 - 0.36 * clouds[1]
            cover = g("ShaderNodeMapRange", {0: n, 1: low, 2: low + 0.20}, interpolation_type="SMOOTHSTEP").outputs[0]
            cover = g.math("MULTIPLY", cover, g("ShaderNodeMapRange", {0: z, 1: -0.01, 2: 0.10}).outputs[0])
            shade = g("ShaderNodeMapRange", {0: n, 1: low, 2: low + 0.40}).outputs[0]
            colour = self.mixed(g, cover, colour, g.ramp(shade, [(0.0, clouds[0]), (1.0, clouds[3])]))
        g("ShaderNodeOutputWorld", {"Surface": g("ShaderNodeBackground", {"Color": colour, "Strength": strength}).outputs[0]})

    @staticmethod
    def added(g, colour, k, tint):
        scaled = g("ShaderNodeVectorMath", {0: tint[:3], "Scale": k}, operation="SCALE").outputs[0]
        return g("ShaderNodeVectorMath", {0: colour, 1: scaled}, operation="ADD").outputs[0]

    def particles(self, kind, colour, count=70, speed=0.12, size=0.02, sway=0.15, light=1.0):
        """What hangs in the air: `rise`, `fall`, `hang` or `blow`; the viewer makes and moves them."""
        self.drift = dict(kind=kind, colour=list(lin(colour)[:3]), count=count, speed=speed, size=size, sway=sway, light=light)

    def build(self):
        """The objects of the scene; answers those of the file, by name."""
        found = {}
        for node, parts in self.parts.items():
            used = list(dict.fromkeys(m for _, m, _ in parts))
            v, f = join(*[s for s, _, _ in parts])
            o = np.array(self.near.get(node, {}).get("about", (0, 0, 0)))
            mesh = bpy.data.meshes.new(node)
            mesh.from_pydata((v - o).tolist(), [], f)
            for m in used:
                mesh.materials.append(self.matters[m])
            mesh.polygons.foreach_set("material_index", np.concatenate([np.full(len(s[1]), used.index(m)) for s, m, _ in parts]).astype(np.int32))
            mesh.polygons.foreach_set("use_smooth", np.concatenate([np.full(len(s[1]), sm) for s, _, sm in parts]))
            mesh.update()
            ob = bpy.data.objects.new(node, mesh)
            ob.location = o
            self.scene.collection.objects.link(ob)
            if node in self.near:
                found[node] = ob
                ob.hide_render = "beam" in self.near[node]
        return found
