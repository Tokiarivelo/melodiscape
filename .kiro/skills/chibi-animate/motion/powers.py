"""What a power is made of, light included: a bolt that strikes, a blow, a shock, a trail behind a blade, split ground, dust, a freeze. Each one adds its meshes, its fades and its
lamp to a clip. Lamps rise at once and die slowly; never more than three strong flashes in a second (`check`), for people whom flashes make ill."""
import numpy as np

from . import fx
from .fx import WHITE, lin, mix

STEEL = lin(214, 236, 255)


def impact(c, t, at, colour, size=0.4, light=1.0, sparks=26, seed=1, follow=None, stay=0.30):
    """A blow lands: white heart and needles, sparks that fall, a lamp."""
    x, y, z = at
    c.fx(fx.star(colour, 9, seed), (t, at, 0.35 * size), (t + 0.05, at, size), (t + stay, at, 0.8 * size, (0, 0, 25)), follow=follow, fade=[(t, 1), (t + 0.07, 1), (t + 0.16, 0.45), (t + stay, 0)])
    if sparks:
        low = (x, y - 0.35 * size, z)
        c.fx(fx.sparks(colour, sparks, seed), (t, at, 0.15 * size), (t + 0.20, at, 1.5 * size), (t + 0.60, low, 1.9 * size, (0, 8, 0), "lin"), follow=follow, fade=[(t, 1), (t + 0.22, 1), (t + 0.60, 0)])
    if light:
        c.light(mix(colour, WHITE, 0.3), (t - 0.01, (x, y + 0.08, z + 0.12), 0), (t + 0.02, (x, y + 0.08, z + 0.12), light), (t + 0.12, (x, y + 0.08, z + 0.12), 0.55 * light), (t + 0.45, (x, y + 0.08, z + 0.12), 0), follow=follow)


def shock(c, t, at, colour, size=1.2, long=0.65, turn=(0, 0, 0)):
    """The wave runs out over the ground (or in the plane of `turn`), thinner and thinner."""
    c.fx(fx.ring(colour), (t, at, 0.06 * size, turn), (t + long, at, (size, 1.1, size), turn), fade=[(t, 1), (t + 0.45 * long, 0.75), (t + long, 0)])


def split(c, t, at, colour, size=0.9, until=1.2, seed=0, n=10, light=0.6):
    """The ground splits from the blow outwards, glows, cools."""
    x, y, z = at
    c.fx(fx.cracks(colour, n, seed), (t, at, size), (until, at, size), draw=[(t, -1, 0), (t + 0.14, -1, 1.1)], fade=[(t, 1), (t + 0.25, 1), (t + 0.5 * (until - t), 0.55), (until, 0)])
    c.fx(fx.pool(colour), (t, at, 0.5 * size), (t + 0.15, at, 1.25 * size), (until, at, 1.25 * size), fade=[(t, 0.9), (t + 0.15, 0.8), (until, 0)])
    if light:
        c.light(colour, (t, (x, 0.22, z), 0), (t + 0.05, (x, 0.22, z), light), (until, (x, 0.22, z), 0))


def dust(c, t, at, colour, size=0.8, long=1.0, seed=3, n=11, a=0.42):
    x, y, z = at
    c.fx(fx.cloud(colour, n, seed, a), (t, at, 0.15 * size), (t + 0.45 * long, (x, y, z), (size, 0.55 * size, size)), (t + long, (x, y + 0.08, z), (1.25 * size, 0.75 * size, 1.25 * size), (0, 12, 0), "lin"), fade=[(t, 1), (t + 0.3 * long, 0.85), (t + long, 0)])


def trail(c, t0, t1, at, radius, a, b, colour, plane=None, wide=0.34, follow=None, late=0.20, tilt=0.0):
    """The way of a blade, from angle a to angle b. plane None: level, angles from the front towards its left; plane = azimuth: upright, angles from the sky down to that side."""
    m = fx.slash(colour, abs(b - a), wide)
    mid, s = (a + b) / 2, 1 if b > a else -1
    turn = (90 + tilt, mid, 0) if plane is None else (0, plane - 90, mid)
    size = (s * radius, radius, radius)
    c.fx(m, (t0, at, size, turn), (t1 + late, at, tuple(1.05 * np.array(size)), turn), follow=follow, draw=[(t0, -0.1, 0), (t0 + 0.35 * (t1 - t0), -0.1, 0.42), (t1, 0.25, 1.1), (t1 + late, 1.1, 1.1)], fade=[(t0, 1), (t1 + 0.3 * late, 1), (t1 + late, 0.2)])


def strike(c, t, x, z, colour, high=2.4, seed=0, light=1.0, stay=0.30, floor=0.012, ground=True, wide=0.75):
    """One bolt. A thin leader looks for the ground, the stroke follows it back up in full light, two more run in the same air and die; the ground glows, arcs crawl away."""
    at, turn = (x, floor, z), (0, (seed * 67) % 360, 0)
    size = (wide * high, high, wide * high)
    first, second = fx.bolt(colour, seed % 6), fx.bolt(colour, (seed + 1) % 6)
    c.fx(first, (t - 0.09, at, size, turn), (t, at, size, turn), draw=[(t - 0.09, -1, 0), (t, -1, 1.05)], fade=[(t - 0.09, 0.30), (t, 0.30)])
    c.fx(first, (t, at, size, turn), (t + stay, at, size, turn), fade=[(t, 1), (t + 0.06, 1), (t + 0.075, 0.25), (t + 0.12, 0.7), (t + stay, 0)])
    c.fx(second, (t + 0.07, at, size, turn), (t + stay + 0.05, at, size, turn), fade=[(t + 0.07, 0), (t + 0.075, 0.9), (t + 0.11, 0.8), (t + 0.125, 0.15), (t + stay + 0.05, 0)])
    if ground:
        up = (x, floor + 0.05, z)
        c.fx(fx.orb(colour), (t, up, 0.08), (t + 0.05, up, 0.20), (t + 0.32, up, 0.12), fade=[(t, 1), (t + 0.08, 0.9), (t + 0.32, 0)])
        c.fx(fx.sparks(colour, 22, seed % 3), (t, up, 0.05), (t + 0.22, up, 0.42), (t + 0.55, (x, floor - 0.08, z), 0.52, None, "lin"), fade=[(t, 1), (t + 0.2, 1), (t + 0.55, 0)])
        c.fx(fx.crawl(colour, seed % 3), (t, at, 0.52, turn), (t + 0.42, at, 0.56, turn), draw=[(t, -0.1, 0), (t + 0.12, -0.1, 1.1), (t + 0.2, 0, 1.1), (t + 0.42, 1.1, 1.1)])
        c.fx(fx.pool(colour), (t, at, 0.5), (t + 0.7, at, 0.62), fade=[(t, 1), (t + 0.1, 0.7), (t + 0.7, 0)])
    if light:
        p = (x, 0.45, z + 0.10)
        c.light(mix(colour, WHITE, 0.25), (t - 0.01, p, 0), (t + 0.01, p, light), (t + 0.10, p, 0.75 * light), (t + 0.22, p, 0.35 * light), (t + 0.55, p, 0))


def cling(c, t0, t1, follow, colour, size=0.09, light=0.35):
    """Small lightning that runs over a thing (`follow`), one shape after the other."""
    n = max(1, int(round((t1 - t0) / 0.07)))
    edge = np.linspace(t0, t1, n + 1)
    for k in range(3):
        rows = [(t0, 0)]
        for i, (a, b) in enumerate(zip(edge[:-1], edge[1:])):
            v = (1.0, 0.65)[i % 2] if i % 3 == k else 0
            rows += [(a + 0.004, v), (b - 0.004, 0.6 * v)]
        c.fx(fx.arcs(colour, k), (t0, (0, 0, 0), size, (40 * k, 0, 0)), (t1, (0, 0, 0), size, (40 * k + 60, 180, 0), "lin"), follow=follow, fade=rows + [(t1, 0)])
    c.fx(fx.orb(colour, False), (t0, (0, 0, 0), 0.5 * size), (t0 + 0.1, (0, 0, 0), 1.9 * size), (t1, (0, 0, 0), 1.7 * size), follow=follow, fade=[(t0, 0), (t0 + 0.1, 0.55), (t1 - 0.1, 0.55), (t1, 0)])
    if light:
        c.light(colour, (t0, (-0.06, 0.10, 0.28), 0), (t0 + 0.12, (-0.06, 0.10, 0.28), light), (t1 - 0.12, (-0.06, 0.10, 0.28), light), (t1, (-0.06, 0.10, 0.28), 0), follow=follow)


def pillar(c, t0, t1, at, colour, radius=0.34, high=2.8, light=0.7, seen=0.8, up=1.0, heart=False):
    """Light from the sky round somebody; it comes down, stands, and goes out."""
    x, y, z = at
    c.fx(fx.beam(colour, 1.0, up, heart), (t0, at, (radius, high, radius)), (t1, at, (radius, high, radius)), draw=[(t0, -1, 0), (t0 + 0.12, -1, 1.1)], fade=[(t0, seen), (t1 - 0.35 * (t1 - t0), seen), (t1, 0)])
    c.fx(fx.pool(colour), (t0 + 0.08, at, 1.2 * radius), (t0 + 0.2, at, 2.6 * radius), (t1, at, 2.6 * radius), fade=[(t0 + 0.08, 0), (t0 + 0.2, 1.1 * seen), (t1 - 0.3 * (t1 - t0), seen), (t1, 0)])
    if light:
        c.light(colour, (t0, (x, 1.40, z + 0.75), 0), (t0 + 0.15, (x, 1.40, z + 0.75), light), (t1 - 0.3 * (t1 - t0), (x, 1.40, z + 0.75), light), (t1, (x, 1.40, z + 0.75), 0))


def rise(c, t0, t1, at, colour, wide=0.5, high=1.0, seed=0, n=22):
    """Points of light that go up."""
    x, y, z = at
    c.fx(fx.motes(colour, n, seed), (t0, at, (wide, 0.5 * high, wide)), (t1, (x, y + 0.45 * high, z), (1.1 * wide, high, 1.1 * wide), (0, 40, 0), "lin"), fade=[(t0, 0), (t0 + 0.2 * (t1 - t0), 1), (t0 + 0.6 * (t1 - t0), 0.9), (t1, 0)])


def freeze(c, t, at, colour, light=0.9):
    """The breath before the strongest move: a star of light behind the head, never on the face; everything else goes dark."""
    c.fx(fx.star(colour, 13, 3), (t, at, 0.12), (t + 0.08, at, 0.78), (t + 0.42, at, (1.45, 0.10, 0.4)), fade=[(t, 1), (t + 0.12, 0.9), (t + 0.3, 0.5), (t + 0.42, 0)])
    c.light(mix(colour, WHITE, 0.4), (t, (0, 1.35, 0.95), 0), (t + 0.06, (0, 1.35, 0.95), light), (t + 0.45, (0, 1.35, 0.95), 0.25 * light), (t + 0.7, (0, 1.35, 0.95), 0))
