"""Doors in the air: a rim of sparks that turns, a night behind it, and somebody who goes through. Any character can use them. Forms stand in the plane x-y, radius 1, looking to the front."""
import numpy as np

from . import fx
from . import powers as pw
from .fx import FLAT, WHITE, fade, grid, join, mix, once, tube


@once
def rim(c, n=44, seed=0, long=0.55):
    """The edge of a door: a thread of light, and sparks that a wheel throws off it, all to the same side (turn it: roll grows)."""
    r = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, 73)
    out = [tube(np.c_[np.cos(a), np.sin(a), 0 * a], 0.030 + 0 * a, [fade(mix(c, WHITE, 0.45), 0.95)] * 73, 7, (0.24, 0.9, 0, 0), (0.45, 0.8)),
           tube(np.c_[np.cos(a), np.sin(a), 0 * a], 0.085 + 0 * a, [fade(c, 0.45)] * 73, 7, (0.22, 0, 0, 0), (0.7, 0.7))]
    for _ in range(n):
        b, L = r.uniform(0, 2 * np.pi), long * r.uniform(0.25, 1) ** 1.5
        d = np.array([np.sin(b), -np.cos(b), 0])
        o = np.array([np.cos(b), np.sin(b), 0])
        t = np.linspace(0, 1, 5)[:, None]
        p = o * (r.uniform(0.94, 1.05) + 0.42 * L * t * t) + d * L * t + np.array([0, 0, r.uniform(-0.12, 0.12)]) * t
        w = r.uniform(0.006, 0.014)
        out.append(tube(p, w * np.array([0.9, 1, 0.8, 0.5, 0.15]), [fade(mix(WHITE, c, x), 0.95 * (1 - 0.7 * x)) for x in t[:, 0]], 4, (0.12, 1, 0, 0)))
    return join(out)


@once
def night(c, deep, seed=0, n=26):
    """What is seen through a door: a dark that hides what stands behind, arms of light that go down into it, stars."""
    r = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    x = np.linspace(0.001, 1, 8)
    out = [grid([np.c_[k * np.cos(a), k * np.sin(a), 0 * a - 0.16 * (1 - k * k)] for k in x], [fade(mix(deep, c, 0.45 * k ** 4), 0.96 if k < 0.99 else 0.7) for k in x], (0, 0, 0, 1))]
    t = np.linspace(0, 1, 30)
    for k in range(3):
        b = 2 * np.pi * (k / 3 + 0.85 * t)
        w = 0.10 * np.sin(np.pi * t) ** 0.7
        rows = [np.c_[(0.08 + 0.88 * t + s * w) * np.cos(b), (0.08 + 0.88 * t + s * w) * np.sin(b), 0 * t - 0.12 * (1 - t)] for s in (-1, -0.3, 0.4, 1)]
        out.append(grid(rows, [fade(c, v) for v in (0, 0.55, 0.3, 0)], FLAT, closed=False, noise=(0.7, 0.8), along="cols"))
    for _ in range(n):
        b, d = r.uniform(0, 2 * np.pi), np.sqrt(r.uniform(0.02, 0.8))
        out.append(fx.moved(fx.ball(fade(mix(c, WHITE, 0.7), 0.95), fx.THREAD, 6, 5), r.uniform(0.006, 0.016), (d * np.cos(b), d * np.sin(b), -0.03)))
    return join(out)


@once
def hoop(c, thick=0.085):
    """A great ring of metal made of light: lies in the plane x-z, radius 1."""
    a = np.linspace(0, 2 * np.pi, 65)
    p = np.c_[np.cos(a), 0 * a, np.sin(a)]
    return join([tube(p, thick + 0 * a, [fade(mix(c, WHITE, 0.10 + 0.25 * (np.sin(3 * x) > 0.6)), 1) for x in a], 10, (0, 0, 0.55, 1)), tube(p, 1.9 * thick + 0 * a, [fade(c, 0.5)] * 65, 8, (0.22, 0, 0, 0))])


def door(c, t0, t1, at, radius, colour, deep, turn=(0, 0, 0), spin=420, quick=0.16, seed=0, dark=True, light=0.5, edge=None):
    """Opens at t0, closes at t1. turn: where it looks (pitch, yaw); it spins on its own."""
    p, w = turn[0], turn[1]
    r = radius if np.ndim(radius) else (radius, radius, radius)
    small, end, seed = tuple(0.04 * np.array(r)), t1 - quick, seed % 3
    k = 1 if r[0] == r[1] else 0                                                         # a tall door does not turn: it would lean
    keys = lambda s, z: ((t0, z, small, (p, w, 0)), (t0 + quick, z, tuple(s * np.array(r)), (p, w, 60 * k), "over"), (end, z, tuple(s * np.array(r)), (p, w, k * (60 + spin * (end - t0))), "lin"), (t1, z, small, (p, w, k * (90 + spin * (t1 - t0))), "in"))
    seen = [(t0, 0), (t0 + 0.06, 1), (t1 - 0.05, 1), (t1, 0)]
    if dark:
        c.fx(night(colour, deep, seed), *keys(0.985, at), fade=seen)
    c.fx(rim(colour, 44, seed), *keys(1.0, at), fade=seen)
    if edge is not None:                                                                # a second thread, slower, of the other colour
        c.fx(rim(edge, 30, 1, 0.3), *((t, z, tuple(1.05 * np.array(s)), (q[0], q[1], -0.4 * q[2]), *e) for t, z, s, q, *e in keys(1.0, at)), fade=seen)
    if light:
        lamp = (at[0], at[1], at[2] + 0.35)
        c.light(colour, (t0, lamp, 0), (t0 + quick, lamp, light), (end, lamp, 0.8 * light), (t1, lamp, 0))


def blink(c, t, a, b, colour, deep, high=0.60, floor=0.052, gap=0.10, turn=(0, 0), seed=0, light=0.0, pose=None, early=0.16, late=0.20, arrive=True):
    """Gone from a (x, z) at t, there at b `gap` later: a tall door for each place (`arrive` False: the second one is drawn by the caller). The figure's own keys must let it stand still at t. pose: what it does as it comes out."""
    tall = (0.52 * high, 0.98 * high, 0.52 * high)
    for (x, z), t0, t1, w, s in ((a, t - early, t + 0.14, turn[0], 0), (b, t + gap - 0.10, t + gap + late, turn[1], 1))[:1 + arrive]:
        door(c, t0, t1, (x, floor + high, z), tall, colour, deep, (0, w, 0), 0, 0.10, seed + s, light=light)
        pw.shock(c, t + s * gap, (x, floor, z), colour, 0.9, 0.45)
    c.key(t, "lin").key(t + 0.06, "in", grow=-1)
    c.key(t + gap, "hold", slide=b, **(pose or {}))
    return c.key(t + gap + 0.07, "out", grow=0)
