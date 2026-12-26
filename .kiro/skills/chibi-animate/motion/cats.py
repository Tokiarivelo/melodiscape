"""What a cat of the moon throws: a crescent to sit on, a full moon, balls of wool and their thread, the print of a paw, snowflakes, ice, a cardboard box.
The cats themselves have bones: `feline`. Same meshes and marks as `fx`; +z is where the thing looks, y is up, sizes about 1."""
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


__all__ = ["carton", "coil", "cone", "crescent", "flake", "flakes", "full_moon", "ice", "paw_print", "yarn"]
