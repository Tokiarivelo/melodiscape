"""What a cat of the moon throws: a crescent to sit on, a full moon, balls of wool and their thread, a great paw and the print it leaves, snow cats, a giant one that roars, snowflakes, ice, a cardboard box.
Same meshes and marks as `fx`; +z is where the thing looks, y is up, sizes about 1."""
import numpy as np

from .fx import BODY, GLOW, SHEET, WHITE, ball, cone, fade, grid, join, lathe, mix, moved, once, tube
from .shapes import solid, spline
from .turns import about, unit

FUR = (0, 0, 0.30, 1)                                                                    # a closed body with only a thin light on its outline
NIGHT = np.array([0.004, 0.012, 0.045, 1.0])


def lump(c, size, at, look=BODY, n=18, rows=11, turn=None):
    """A ball pulled to a size and put in its place."""
    return moved(moved(ball(c, look, n, rows), size), 1.0, at, turn)


@once
def crescent(c, light):
    """The moon as a boat: radius 1 in the x-y plane, its horns up, thick enough to sit on."""
    a = np.radians(np.linspace(148, 392, 56))
    out = np.c_[np.cos(a), np.sin(a)]
    k = np.linspace(-1, 1, 56)
    wide = 0.30 * (1 - np.abs(k) ** 2.2) ** 0.8 + 0.004
    mid = out * (1 - wide)[:, None]
    b = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    rows = np.stack([np.stack([mid[:, 0] + wide * np.cos(q) * out[:, 0], mid[:, 1] + wide * np.cos(q) * out[:, 1], 0.72 * wide * np.sin(q)], -1) for q in b], 1)
    cols = np.array([[fade(mix(c, light, np.clip(0.55 - 0.45 * np.cos(q) + 0.35 * np.sin(q) - 0.25 * k_ ** 2, 0, 1)), 1) for q in b] for k_ in k])
    halo = tube(np.c_[mid, 0 * a], 1.9 * wide + 0.03, [fade(c, 0.16)] * len(a), 12, (0.22, 0, 0, 0))
    return join([grid(rows, cols, BODY, noise=(0.18, 0.02)), halo])


@once
def full_moon(c, sea, seed=0):
    """A full moon, radius 1, its dark seas painted, a wide ring of light round it."""
    r = np.random.default_rng(seed)
    p = ball(fade(c, 1), (0, 0, 0.25, 1), 48, 33)
    for _ in range(11):
        d, s = unit(r.normal(size=3) + [0, 0, 1.2]), r.uniform(0.16, 0.42)
        k = np.clip(1.25 - np.linalg.norm(p.v - d, axis=1) / s, 0, 1)[:, None] * 0.6
        p.c[:, :3] = p.c[:, :3] * (1 - k) + sea[:3] * k
    r = np.linspace(0.96, 2.5, 12)                                                      # the light lies behind it as a flat ring: a ball of light in front of it would drown its seas
    halo = lathe(np.c_[r, 0 * r], [fade(sea, 0.62 * (1 - (x - 0.96) / 1.54) ** 2.2) for x in r], (0, 0, 0, 0), 48)
    return join([p, moved(halo, 1, (0, 0, -0.25), about((1, 0, 0), 90))])


@once
def yarn(c, light, seed=0, tail=True):
    """A ball of wool, radius 1: bundles of thread wound every way, an end that hangs."""
    r = np.random.default_rng(seed)
    out = [moved(ball(fade(c * [0.5, 0.5, 0.6, 1], 1), BODY, 20, 13), 0.93)]
    a = np.linspace(0, 2 * np.pi, 27)
    for k in range(5):
        R = about(unit(r.normal(size=3)), r.uniform(0, 360))
        for h in np.linspace(-0.42, 0.42, 6):
            w = np.sqrt(1 - h * h)
            p = np.c_[w * np.cos(a), 0 * a + h, w * np.sin(a)] * (0.99 + 0.012 * k)
            out.append(moved(tube(p, [0.062] * 27, [fade(mix(c, light, 0.25 + 0.3 * (abs(h) < 0.1)), 1)] * 27, 4, BODY), 1, (0, 0, 0), R))
    if tail:
        out += solid(spline([(0.2, -0.95, 0.2), (0.7, -1.02, 0.5), (1.2, -0.98, 0.2), (1.7, -1.0, 0.45)], 20), 0.055, c, 0.0, 5)
    return join(out)


@once
def coil(c, turns=7, r0=1.0, seed=0):
    """A thread wound round somebody: radius 1, 1 high, drawn from the ground up, not a tidy spring."""
    t = np.linspace(0, 1, 40 * turns)
    a = 2 * np.pi * turns * t
    r = r0 * (1 + 0.07 * np.sin(3.3 * a + seed) + 0.05 * np.sin(1.7 * a))
    p = np.c_[r * np.sin(a), t + 0.05 * np.sin(1.3 * a + seed), r * np.cos(a)]
    return join([tube(p, [0.020] * len(t), [fade(mix(c, WHITE, 0.15), 1)] * len(t), 6, (0, 0, 0.2, 1)), tube(p, [0.05] * len(t), [fade(c, 0.16)] * len(t), 6, (0.24, 0, 0, 0))])


@once
def flake(c, seed=0):
    """A snowflake in the x-y plane, radius 1."""
    r = np.random.default_rng(seed)
    side = [(q, s) for q, s in zip((0.38, 0.62, 0.82), r.uniform(0.7, 1.2, 3) * (0.34, 0.27, 0.15))]
    out = []
    for k in range(6):
        d, n = (np.array([np.cos(a), np.sin(a), 0]) for a in (np.pi * k / 3, np.pi * k / 3 + np.pi / 2))
        line = lambda a, b, w: out.append(tube(np.linspace(a, b, 3), [w, w, 0.5 * w], [fade(mix(c, WHITE, 0.5), 1)] * 3, 3, GLOW))
        line(0 * d, d, 0.055)
        for q, s in side:
            for m in (-1, 1):
                line(q * d, (q + 0.6 * s) * d + m * s * n, 0.04)
    return join(out)


@once
def flakes(c, n=20, seed=0):
    """Snowflakes in the air: a cylinder of radius 1 and height 1."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a, far = 2.39996 * k + r.uniform(0, 0.6), np.sqrt(r.uniform(0.06, 1))
        out.append(moved(flake(c, k % 3), r.uniform(0.035, 0.075), (far * np.sin(a), (k + r.uniform(0, 0.8)) / n, far * np.cos(a)), about(unit(r.normal(size=3)), r.uniform(0, 70))))
    return join(out)


@once
def paw_print(c, light=True):
    """The print of a paw on the ground, about 1 across: one great pad, four toes; it points to +z. light: False for one that is only printed."""
    out = []
    pads = [((0, 0, -0.16), (0.30, 0.05, 0.22)), ((-0.15, 0, -0.27), (0.17, 0.05, 0.15)), ((0.15, 0, -0.27), (0.17, 0.05, 0.15))]
    pads += [((x, 0, z), (0.105, 0.045, 0.145)) for x, z in ((-0.38, 0.12), (-0.14, 0.32), (0.14, 0.32), (0.38, 0.12))]
    for at, s in pads:
        out.append(lump(fade(mix(c, WHITE, 0.45), 0.95) if light else c, s, at, GLOW if light else (0, 0, 0, 1), 18, 9))
        if light:
            out.append(lump(fade(c, 0.5), 1.45 * np.array(s), at, (0.24, 0, 0, 0), 16, 9))
    return join(out)


@once
def great_paw(c, light, pad):
    """The paw of a very large cat, pads down on y = 0, about 1.2 wide; its foreleg goes up and is lost in the air."""
    out = []
    y = np.linspace(0, 1, 16)
    leg = np.c_[0 * y, 0.30 + 2.3 * y, -0.10 - 0.75 * y ** 1.4]
    r = 0.27 + 0.12 * y + 0.06 * np.exp(-((y - 0.02) / 0.10) ** 2)
    a = np.clip(1.25 - 2.1 * y, 0, 1)
    out.append(tube(leg, r, [fade(mix(light, c, min(1, 0.15 + 0.75 * q + 0.16 * np.sin(26 * q))), 0.96 * h) for q, h in zip(y, a)], 26, FUR, (0.25, 0.1)))
    out.append(tube(leg, 1.5 * r, [fade(c, 0.10 * h) for h in a], 18, (0.22, 0, 0, 0)))
    out.append(lump(fade(mix(light, c, 0.3), 1), (0.52, 0.30, 0.52), (0, 0.32, 0.06), FUR, 28, 17))
    for x, z in ((-0.40, 0.34), (-0.145, 0.50), (0.145, 0.50), (0.40, 0.34)):
        out.append(lump(fade(light, 1), (0.18, 0.24, 0.25), (x, 0.27, z), FUR, 18, 13))
        out.append(lump(fade(pad, 1), (0.10, 0.06, 0.12), (x, 0.05, z + 0.02), BODY, 14, 9))
        claw = np.array([(x, 0.22, z + 0.19), (x, 0.17, z + 0.29), (x, 0.07, z + 0.33)])
        out.append(tube(spline(claw, 7), np.linspace(0.045, 0.004, 7), [fade(WHITE, 1)] * 7, 8, BODY))
    out.append(lump(fade(pad, 1), (0.27, 0.08, 0.20), (0, 0.05, 0.02), BODY, 20, 11))
    return join(out)


LEAP = dict(spine=[(0, 0.56, -0.52), (0, 0.70, -0.18), (0, 0.74, 0.14), (0, 0.76, 0.40)], head=(0, 0.96, 0.62), nod=-6,
            legs=[[(0.11, 0.66, 0.30), (0.13, 0.52, 0.62), (0.13, 0.50, 0.92)], [(0.12, 0.54, -0.46), (0.15, 0.34, -0.60), (0.14, 0.30, -0.98)]], tail=[(0, 0.60, -0.58), (0, 0.74, -0.90), (0.06, 1.02, -1.08), (0.10, 1.26, -0.98)])
SIT = dict(spine=[(0, 0.20, -0.30), (0, 0.34, -0.26), (0, 0.56, -0.12), (0, 0.76, 0.02)], head=(0, 1.06, 0.12), nod=0,
           legs=[[(0.13, 0.52, 0.06), (0.14, 0.26, 0.16), (0.14, 0.06, 0.24)], [(0.24, 0.24, -0.20), (0.30, 0.14, 0.04), (0.28, 0.06, 0.16)]], tail=[(0, 0.12, -0.46), (0.40, 0.10, -0.48), (0.62, 0.20, -0.16), (0.60, 0.40, 0.02)])


@once
def cat(c, light, pose="leap", mouth=0.0, ghost=False):
    """A cat with a chibi's large head, about 1.2 high. pose: leap, sit. mouth: how far it is open. ghost: one sees through it (the giant one)."""
    w = LEAP if pose == "leap" else SIT
    look, a = (SHEET, 0.66) if ghost else (FUR, 1.0)
    tint = lambda t: fade(mix(c, light, t), a)
    n = 26 if ghost else 16
    out = []
    p = spline(w["spine"], 14)
    r = (np.array([0.13, 0.20, 0.22, 0.17]) if pose == "leap" else np.array([0.26, 0.31, 0.25, 0.17]))
    r = np.interp(np.linspace(0, 3, 14), range(4), r)
    r[[0, -1]] *= 0.5
    out.append(tube(p, r, [tint(0.35 + 0.4 * k / 13) for k in range(14)], n, look, (0.25, 0.1)))
    for leg in w["legs"]:
        for s in (-1, 1):
            q = spline(np.array(leg) * [s, 1, 1] + [0, 0, 0.05 * s * (pose == "leap")], 9)
            out.append(tube(q, np.linspace(0.10, 0.062, 9), [tint(0.5 + 0.5 * k / 8) for k in range(9)], 12, look))
            out.append(lump(tint(1.0), (0.082, 0.07, 0.105), q[-1] + [0, 0, 0.02], look, 14, 9))
    q = spline(w["tail"], 22)
    out.append(tube(q, 0.045 + 0.035 * np.sin(np.pi * np.linspace(0.1, 0.92, 22)), [tint(0.2 + 0.8 * k / 21) for k in range(22)], 12, look))
    turn = about((1, 0, 0), w["nod"])
    head = []
    R = np.array([0.33, 0.285, 0.29])
    head.append(lump(tint(0.75), R, (0, 0, 0), look, n + 8, 17))
    head.append(lump(tint(1.0), (0.125, 0.085, 0.09), (0, -0.07, 0.235), look, 16, 11))
    for s in (-1, 1):
        ear = lathe([(0.115, 0), (0.092, 0.09), (0.052, 0.18), (0.004, 0.25)], [tint(0.6), tint(0.7), tint(0.9), tint(1.0)], look, 14)
        head.append(moved(moved(ear, (1, 1, 0.55)), 1, (0.19 * s, 0.17, 0.02), about((0, 0, 1), -22 * s)))
        eye = fade(light, 1) if ghost else NIGHT
        head.append(lump(eye, (0.052, 0.066 if not mouth else 0.040, 0.03), (0.135 * s, 0.03, 0.258), (0, 0, 0, 1) if ghost else BODY, 14, 9, about((0, 1, 0), 24 * s)))
        if ghost:
            head.append(lump(NIGHT, (0.014, 0.05 if not mouth else 0.03, 0.01), (0.135 * s, 0.03, 0.288), BODY, 10, 7))
            head.append(lump(fade(light, 0.16), (0.12, 0.12, 0.08), (0.135 * s, 0.03, 0.27), (0.26, 0, 0, 0), 14, 9))
        else:
            head.append(lump(fade(WHITE, 1), (0.016, 0.018, 0.01), (0.135 * s + 0.016, 0.055, 0.284), GLOW, 8, 5))
        for k in range(3):
            b = np.array([(0.10 * s, -0.065 - 0.02 * k, 0.26), (0.30 * s, -0.03 - 0.05 * k, 0.27), (0.44 * s, -0.02 - 0.075 * k, 0.22)])
            head.append(tube(spline(b, 6), np.linspace(0.008, 0.002, 6), [fade(WHITE, 0.9)] * 6, 4, GLOW))
    head.append(lump(fade(mix(c, NIGHT, 0.5), 1), (0.03, 0.02, 0.02), (0, -0.03, 0.322), BODY, 10, 7))
    if mouth:
        head.append(lump(NIGHT, (0.11, 0.13 * mouth, 0.05), (0, -0.13 - 0.06 * mouth, 0.265), BODY, 18, 11))
        for s in (-1, 1):
            head.append(moved(lathe([(0.02, 0), (0.012, -0.05), (0.001, -0.085)], [fade(WHITE, 1)] * 3, BODY, 8), 1, (0.055 * s, -0.115, 0.315)))
            head.append(moved(lathe([(0.001, 0.06), (0.010, 0.03), (0.016, 0)], [fade(WHITE, 1)] * 3, BODY, 8), 1, (0.045 * s, -0.13 - 0.17 * mouth, 0.305)))
    out.append(moved(join(head), 1.0, w["head"], turn))
    if not ghost:
        out.append(lump(fade(c, 0.12), (0.5, 0.55, 0.85) if pose == "leap" else (0.6, 0.85, 0.6), (0, 0.68, 0), (0.26, 0, 0, 0), 18, 11))
    return join(out)


@once
def ice(c, light, n=9, seed=0):
    """Crystals that burst from the ground round a middle: radius about 1, the tallest 1 high; drawn from the ground up."""
    r = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a = 2 * np.pi * (k + r.uniform(-0.25, 0.25)) / n
        h, w = r.uniform(0.35, 1.0), r.uniform(0.08, 0.14)
        p = lathe([(w, 0), (1.12 * w, 0.62 * h), (0.55 * w, 0.88 * h), (0.001, h)], [fade(mix(c, light, q), 0.86) for q in (0.1, 0.4, 0.8, 1.0)], (0, 0, 0.7, 0.5), 6)
        out.append(moved(p, 1, (0.55 * np.sin(a), 0, 0.55 * np.cos(a)), about((np.cos(a), 0, -np.sin(a)), r.uniform(6, 34))))
    return join(out)


@once
def carton(c, dark, open_=0.0):
    """A cardboard box without its lid, 1 wide, 0.8 high, its flaps folded out by `open_` (0 shut, 1 open)."""
    out = []
    h, t = 0.8, 0.025

    def wall(a, b, up, n, col):
        a, b, up, n = (np.array(q, float) for q in (a, b, up, n))
        rows = np.array([[a, b], [a + up, b + up]])
        shut = np.array([[rows[0, 0], rows[0, 1], rows[0, 1] + n * t, rows[0, 0] + n * t], [rows[1, 0], rows[1, 1], rows[1, 1] + n * t, rows[1, 0] + n * t]])
        out.append(grid(shut, [fade(col, 1)] * 2, BODY))
    for s in (-1, 1):
        for along in (0, 1):
            f = (lambda x, z: (x, z)) if along == 0 else (lambda x, z: (z, x))
            q = lambda x, y, z: (f(x, z)[0], y, f(x, z)[1])
            wall(q(-0.5, 0, 0.5 * s), q(0.5, 0, 0.5 * s), (0, h, 0), q(0, 0, -s), c if along == 0 else mix(c, dark, 0.25))
            lean = np.radians(-88 + 215 * open_)
            wall(q(-0.49, h, 0.5 * s), q(0.49, h, 0.5 * s), np.array(q(0, np.cos(lean), s * np.sin(lean))) * 0.42, q(0, 0, -s), mix(c, dark, 0.12))
    out.append(grid(np.array([[(-0.5, 0.01, -0.5), (0.5, 0.01, -0.5)], [(-0.5, 0.01, 0.5), (0.5, 0.01, 0.5)]]), [fade(dark, 1)] * 2, BODY, closed=False))
    out.append(moved(paw_print(dark, False), 0.42, (0, 0.40, 0.51), about((1, 0, 0), 90)))
    return join(out)


__all__ = ["carton", "cat", "coil", "cone", "crescent", "flake", "flakes", "full_moon", "great_paw", "ice", "paw_print", "yarn"]
