"""What stands in a haunted town, at real size (bpy 5): the pumpkin stall of the thirty-first, a corner of an old graveyard, a cauldron over
its fire, an altar of candles, the gate of the cemetery, a ghost, a stone gargoyle.

    ~/.venvs/bpy/bin/python scripts/blender/build_haunted.py --out <scratch> [--only iron_gate,...]

Metres, Z up, front toward -Y. Read in photographs (credits: MEMORY.md of the skill `realistic-objects`): the ribs and the pale cut flesh of carved
pumpkins, slabs that lean in rows, ivy on crosses, spears and rings of an iron gate, the seated beast with its bat's wings.
A small thing (a pumpkin, a candle) is shown as the group one meets in the street: the size stays true and it can still be seen.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_street import shade, slat, stone, upright, words  # noqa: E402
from hamlet_kit import IRON, OAK, noise  # noqa: E402
from legend_kit import Legend  # noqa: E402
from mathutils import Matrix  # noqa: E402
from real_kit import rrect, srgb  # noqa: E402
from sculpt_kit import chain, cone, ease, ell, prism, slab_box, smax, smin  # noqa: E402

TAU = math.tau
MOSS = ("#5b6b34", "#6d7a3c", "#4a5a2c")
DRY = ("#8d8a4e", "#7c7a46", "#a39a5c", "#6f7a40")
AUTUMN = ("#a8481f", "#c27a2a", "#8c3a1c", "#b5952f", "#6e4a26", "#94602a")


# -- shared pieces -------------------------------------------------------------------------------------------------------
def within(k, at, build):
    """`build()` in the frame `at` of the present one."""
    keep = k.at.copy()
    k.at = keep @ at
    out = build()
    k.at = keep
    return out


def spot(x, y, z=0.0, turn=0.0, s=1.0, lean=0.0, axis="X"):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(lean), 4, axis) @ Matrix.Scale(s, 4)


def turf(k, rx, ry, high=0.10, grass="#5f6b38", earth="#5a4a38", bare=0.35, tufts=60, tall=0.3, leaves=0, seed=1.0):
    """The patch of ground a thing stands on: level inside, gone into the lawn at its rim; bare earth where people stand."""
    na, nr = 72, 16
    a = np.arange(na) * TAU / na
    t = np.linspace(0, 1, nr)
    A, T = np.meshgrid(a, t)
    R = T * (1 + 0.05 * np.sin(3 * A + seed) + 0.03 * np.sin(7 * A + seed * 2))
    x, y = R * rx * np.cos(A), R * ry * np.sin(A)
    lump = 0.018 * (noise(x * 2.1 + y, seed) + noise(y * 2.7 - x * 0.6, seed + 3))
    z = high * (1 - ease((T - 0.72) / 0.28)) + lump * (1 - T**4) - 0.02 * T**8
    q = np.arange(A.size).reshape(A.shape)
    f = np.stack([q[:-1], np.roll(q[:-1], -1, 1), np.roll(q[1:], -1, 1), q[1:]], -1).reshape(-1, 4)[:, ::-1]
    k.add(np.stack([x, y, z], -1).reshape(-1, 3), f, grass, "leaf")
    mix = np.clip(0.5 + 1.3 * (bare - T) + 0.35 * noise(x * 3.3 + 1.7 * y, seed + 5) + 0.25 * noise(y * 5.1 - x, seed), 0, 1).reshape(-1, 1)
    tone = (0.86 + 0.16 * noise(x * 6 + y * 4, seed)).reshape(-1, 1)
    k.c[-1] = np.clip((srgb(grass)[None] * (1 - mix) + srgb(earth)[None] * mix) * tone, 0, 1)
    for _ in range(tufts):
        b, r = TAU * k.rnd.random(), math.sqrt(k.rnd.uniform(max(bare, 0.15) ** 2, 0.92))
        k.grass(r * rx * math.cos(b), r * ry * math.sin(b), high * 0.7, tall * k.rnd.uniform(0.6, 1.2), DRY, 4)
    fallen(k, leaves, lambda: (lambda b, r: (r * rx * math.cos(b), r * ry * math.sin(b), high + 0.02))(TAU * k.rnd.random(), math.sqrt(k.rnd.uniform(0.02, 0.85))))


def fallen(k, n, where, size=0.09):
    """Dead leaves on the ground, curled."""
    for _ in range(n):
        x, y, z = where()
        s, t = size * k.rnd.uniform(0.6, 1.3), TAU * k.rnd.random()
        c, d = math.cos(t), math.sin(t)
        p = [(u * c - v * d + x, u * d + v * c + y, z + w * s) for u, v, w in ((-s, 0, 0.25), (-0.2 * s, -0.55 * s, 0.05), (s, 0, 0.35), (-0.2 * s, 0.55 * s, 0.12))]
        k.quads([p, p[::-1]], AUTUMN[k.rnd.integers(0, len(AUTUMN))], "leaf")


def flame(k, x, y, z, h=0.05, lean=0.0):
    """A flame `h` high: a blue-orange foot, a bright body."""
    w = h * 0.26
    p = [(0, 0.15), (0.12, 0.72), (0.28, 1.0), (0.48, 0.82), (0.72, 0.40), (0.90, 0.12), (1.0, 0.0)]
    n = len(k.v)
    k.lathe([(a * h, b * w) for a, b in p[:3]], (x, y, z), "#f0641a", "glow", "Z", 10)
    k.lathe([(a * h, b * w) for a, b in p[2:]], (x, y, z), "#ff9f38" if h > 0.12 else "#ffc566", "glow", "Z", 10)
    if lean:
        k.bend(n, lambda v: v + np.column_stack([np.maximum(v[:, 2] - z, 0) ** 2 / h * lean, np.zeros(len(v)), np.zeros(len(v))]))


WAX = ("#ebe1c8", "#e2d3b0", "#f0e8d6", "#d9c49a")


def candle(k, x, y, z, h=0.25, r=0.03, color=None, lit=True, drips=5):
    """A candle burnt for hours: a soft uneven rim, a lit pool, wax run down its side and set at the foot."""
    c = color or WAX[k.rnd.integers(0, len(WAX))]
    k.lathe([(0, r * 1.35), (r * 0.25, r * 1.12), (r * 0.8, r), (h - r * 0.5, r * 0.98), (h, r * 0.90)], (x, y, z), c, "skin", "Z", 14)
    k.lathe([(h, r * 0.90), (h - r * 0.35, r * 0.66), (h - r * 0.45, 0)], (x, y, z), "#f7d596" if lit else c, "glow" if lit else "skin", "Z", 14)
    for i in range(drips):
        a = TAU * (i + k.rnd.random()) / max(drips, 1)
        low = h * k.rnd.uniform(0.05, 0.7)
        t = np.linspace(0, 1, 5)
        q = np.column_stack([x + (r * (0.86 + 0.14 * np.minimum(t * 4, 1))) * math.cos(a), y + (r * (0.86 + 0.14 * np.minimum(t * 4, 1))) * math.sin(a), z + h - (h - low) * t])
        k.tube(q, r * np.array([0.10, 0.17, 0.15, 0.17, 0.24]), c, "skin", 6)
    k.tube([(x, y, z + h - r * 0.5), (x + r * 0.1, y, z + h + r * 0.35), (x + r * 0.22, y, z + h + r * 0.6)], r * 0.07, "#231c18", "cloth", 5)
    if lit:
        flame(k, x + r * 0.1, y, z + h + r * 0.35, max(0.045, r * 1.9), k.rnd.uniform(-0.3, 0.3))


def lamp(k, x, y, z, s=1.0, hang=0.0):
    """A square iron lantern standing at z (or hung `hang` under a hook), a candle behind its four panes."""
    w = 0.11 * s
    if hang:
        k.tube([(x, y, z + 0.52 * s), (x, y, z + 0.52 * s + hang)], 0.006 * s, IRON, "cast", 6)
    k.box((x, y, z + 0.02 * s), (2.5 * w, 2.5 * w, 0.04 * s), IRON, "cast", 0.006 * s)
    for i in (-1, 1):
        for j in (-1, 1):
            k.box((x + i * w, y + j * w, z + 0.18 * s), (0.016 * s, 0.016 * s, 0.30 * s), IRON, "cast", 0.0)
    for a in range(4):
        d = Matrix.Rotation(a * math.pi / 2, 3, "Z")
        q = [np.array(d @ __import__("mathutils").Vector(p)) + (x, y, z) for p in ((-w, -w, 0.04 * s), (w, -w, 0.04 * s), (w, -w, 0.32 * s), (-w, -w, 0.32 * s))]
        k.quads([q], "#c9a35a", "glass")
        k.quads([[np.array(d @ __import__("mathutils").Vector(p)) + (x, y, z) for p in ((-1.45 * w, -1.45 * w, 0.33 * s), (1.45 * w, -1.45 * w, 0.33 * s), (0.35 * w, -0.35 * w, 0.46 * s), (-0.35 * w, -0.35 * w, 0.46 * s))]], IRON, "cast")
        k.quads([[np.array(d @ __import__("mathutils").Vector(p)) + (x, y, z) for p in ((-1.45 * w, -1.45 * w, 0.33 * s), (-0.35 * w, -0.35 * w, 0.40 * s), (0.35 * w, -0.35 * w, 0.40 * s), (1.45 * w, -1.45 * w, 0.33 * s))]], IRON, "cast")
    k.lathe([(0.44 * s, 0.045 * s), (0.48 * s, 0.045 * s), (0.50 * s, 0.02 * s), (0.52 * s, 0.0)], (x, y, z), IRON, "cast", "Z", 12)
    t = np.linspace(0, TAU, 17)
    k.tube(np.column_stack([x + 0.03 * s * np.cos(t), np.full(17, y), z + 0.545 * s + 0.03 * s * np.sin(t)]), 0.005 * s, IRON, "cast", 6)
    k.lathe([(0.04 * s, 0.028 * s), (0.17 * s, 0.026 * s)], (x, y, z), "#e8dcc0", "skin", "Z", 12)
    k.lathe([(0.17 * s, 0.006 * s), (0.20 * s, 0.018 * s), (0.27 * s, 0.0)], (x, y, z), "#ffcf73", "lamp", "Z", 10)


def raven(k, at, look=0.0):
    """A raven, 0.62 m from beak to tail, wings folded."""
    def body(P):
        x, y, z = P.T
        Q = np.column_stack([x, np.abs(y), z])
        d = ell(Q, (0, 0, 0.23), (0.17, 0.085, 0.095))
        d = smin(d, cone(P, (0.10, 0, 0.27), (0.17, 0, 0.36), 0.075, 0.058), 0.05)
        d = smin(d, ell(P, (0.185, 0, 0.385), (0.062, 0.048, 0.048)), 0.03)
        d = smin(d, smax(cone(Q, (-0.02, 0.055, 0.27), (-0.32, 0.03, 0.155), 0.055, 0.012), np.abs(Q[:, 1] - 0.065) - 0.03, 0.02), 0.012)
        d = smin(d, smax(cone(P, (-0.10, 0, 0.20), (-0.40, 0, 0.12), 0.05, 0.045), np.abs(z - 0.215 - 0.25 * x) - 0.014, 0.02), 0.015)
        d = d + 0.004 * np.sin(38 * x + 60 * np.abs(y)) * ease((0.10 - x) / 0.1)
        hip = np.minimum(cone(Q, (0.0, 0.045, 0.17), (0.02, 0.05, 0.11), 0.034, 0.014), 1)
        return smin(d, hip, 0.02)

    def bird():
        def tint(P, N):
            return np.clip(srgb("#15161b")[None] * (1 + 0.5 * noise(P[:, 0] * 30, 1))[:, None] + srgb("#26304a")[None] * np.clip(N[:, 2:3], 0, 1) * 0.35, 0, 1)
        k.put(k.solid(body, (-0.44, -0.16, 0.06), (0.28, 0.16, 0.47), 0.011, 0.35), "#15161b", "fur", tint=tint, tol=0.02)
        k.put(k.solid(lambda P: smax(smin(cone(P, (0.225, 0, 0.385), (0.325, 0, 0.362), 0.024, 0.005), cone(P, (0.225, 0, 0.375), (0.30, 0, 0.362), 0.018, 0.004), 0.01), np.abs(P[:, 1]) - 0.016, 0.008), (0.19, -0.05, 0.32), (0.34, 0.05, 0.43), 0.006, 0.5), "#1f1e20", "rubber", tol=0.02)
        for s in (-1, 1):
            k.dome((0.212, s * 0.042, 0.395), (0.008, 0.008, 0.005), "#0a0a0a", "chrome", 8, 3, (0.25, s, 0.1))
            k.tube([(0.02, s * 0.05, 0.12), (0.03, s * 0.052, 0.02), (0.075, s * 0.055, 0.006)], 0.007, "#242326", "rubber", 6)
            for a in (-0.5, 0.5):
                k.tube([(0.03, s * 0.052, 0.012), (0.08, s * 0.052 + 0.03 * a, 0.004)], 0.005, "#242326", "rubber", 5)
            k.tube([(0.03, s * 0.052, 0.012), (-0.02, s * 0.05, 0.004)], 0.005, "#242326", "rubber", 5)
    within(k, at @ Matrix.Rotation(math.radians(look), 4, "Z"), bird)


# -- the pumpkins --------------------------------------------------------------------------------------------------------
FACES = {
    "sly": ([[(-0.62, 0.16), (-0.16, 0.10), (-0.30, 0.46), (-0.48, 0.38)], [(0.62, 0.16), (0.16, 0.10), (0.30, 0.46), (0.48, 0.38)], [(-0.09, -0.08), (0.09, -0.08), (0.0, 0.10)],
             [(-0.66, -0.16), (-0.44, -0.24), (-0.38, -0.12), (-0.24, -0.28), (-0.10, -0.29), (-0.04, -0.18), (0.10, -0.30), (0.26, -0.27), (0.36, -0.12), (0.44, -0.24), (0.66, -0.16), (0.52, -0.44), (0.32, -0.55), (0.24, -0.42), (0.10, -0.58), (-0.08, -0.58), (-0.18, -0.44), (-0.32, -0.56), (-0.52, -0.44)]]),
    "howl": ([[(0.30 * math.cos(a) * 0.62 + sx * 0.36, 0.26 * math.sin(a) + 0.24) for a in np.linspace(0, TAU, 14, endpoint=False)] for sx in (-1, 1)] + [[(-0.10, -0.06), (0.10, -0.06), (0.05, 0.05), (-0.05, 0.05)], [(0.24 * math.cos(a), 0.20 * math.sin(a) - 0.36) for a in np.linspace(0, TAU, 16, endpoint=False)]]),
    "grin": ([[(-0.58, 0.08), (-0.18, 0.08), (-0.38, 0.46)], [(0.58, 0.08), (0.18, 0.08), (0.38, 0.46)], [(-0.10, -0.12), (0.10, -0.12), (0.0, 0.06)],
              [(-0.64, -0.10), (-0.42, -0.26), (-0.32, -0.28), (-0.30, -0.18), (-0.16, -0.18), (-0.14, -0.33), (0.14, -0.33), (0.16, -0.18), (0.30, -0.18), (0.32, -0.28), (0.42, -0.26), (0.64, -0.10), (0.50, -0.40), (0.26, -0.54), (0.24, -0.44), (0.08, -0.46), (0.06, -0.58), (-0.26, -0.54), (-0.50, -0.40)]]),
}


def pumpkin(k, x, y, z, r, turn=0.0, face=None, color="#c45408", flat=0.80, ribs=11, step=None, lid=True):
    """A pumpkin `r` in radius, ribbed, sunken round its stalk; `face`: carved, hollow, a candle inside."""
    seed = k.rnd.uniform(0, 9)
    H = r * flat

    def skin(P, g=0.0):
        a = np.arctan2(P[:, 1], P[:, 0])
        rib = np.sqrt(np.sin(a * ribs / 2 + seed + 0.18 * np.sin(2 * a + seed)) ** 2 + 0.012)
        w = np.hypot(P[:, 0], P[:, 1]) / r
        fall = np.clip(w * 1.6, 0, 1)
        d = ell(P, (0, 0, 0), (r * (1 + 0.03 * math.sin(seed)), r, H))
        d = d + 0.10 * r * (1 - rib) * fall - 0.02 * r * np.sin(a * 2 + seed)
        return d + 0.26 * r * np.exp(-((w / 0.30) ** 2)) * np.sign(P[:, 2]) * (P[:, 2] > 0) + 0.12 * r * np.exp(-((w / 0.30) ** 2)) * (P[:, 2] < 0) + g
    thick = 0.13 * r
    field = (lambda P: np.maximum(skin(P), -(ell(P, (0, 0, 0), (r - thick, r - thick, H - thick)) + 0.02 * r))) if face else skin
    s = k.solid(field, (-1.12 * r, -1.12 * r, -1.05 * H), (1.12 * r, 1.12 * r, 1.05 * H), step or r / (24 if face else 17), 0.42 if face else 0.30)
    flesh = "#dfa653"
    if face:
        s = s.cut(*[prism([(u * r, v * H) for u, v in loop], "y", -1.3 * r, -0.25 * r) for loop in FACES[face]])

    def tint(P, N):
        a = np.arctan2(P[:, 1], P[:, 0])
        rib = np.abs(np.sin(a * ribs / 2 + seed + 0.18 * np.sin(2 * a + seed))) ** 0.55
        c = srgb(color)[None] * (0.66 + 0.38 * rib + 0.10 * noise(P[:, 2] / r * 6 + a * 3, seed))[:, None]
        pale = np.clip(0.5 * noise(a * 5 + P[:, 2] / r * 2, seed + 4) - 0.25, 0, 0.35)[:, None]
        c = c * (1 - pale) + srgb("#d99a4e")[None] * pale
        top = np.clip(1 - np.hypot(P[:, 0], P[:, 1]) / (0.34 * r), 0, 1)[:, None] * (P[:, 2:3] > 0)
        c = c * (1 - 0.6 * top) + srgb("#7b6a2c")[None] * 0.6 * top
        inner = (np.einsum("ij,ij->i", P, N) < 0)[:, None]
        return np.where(inner, srgb(flesh)[None], c)

    def build():
        k.put(s, color, "scale" if face is None else "skin", (flesh, "skin") if face else (shade(color, 0.7), "skin"), tol=0.03 * r, tint=tint)
        if face:  # the light inside, on the wall of the hollow
            m = 9
            t = np.linspace(-1.35, 1.35, m)
            k.lathe([((H - thick) * 0.95 * math.sin(q), (r - thick) * 0.95 * math.cos(q)) for q in t], (0, 0, 0), "#f0a23a", "glow", "Z", 28, True)
            flame(k, 0, 0, -0.45 * H, 0.30 * r)
        zt = 0.72 * H
        st = [(0, 0, zt, 0.20 * r), (0.01 * r, 0, zt + 0.10 * r, 0.105 * r), (0.05 * r, 0.02 * r, zt + 0.26 * r, 0.075 * r), (0.15 * r, 0.03 * r, zt + 0.42 * r, 0.075 * r), (0.21 * r, 0.03 * r, zt + 0.46 * r, 0.085 * r)]

        def stalk(P):
            a = np.arctan2(P[:, 1], P[:, 0] - 0.05 * r)
            return chain(P, st, 4) + 0.018 * r * np.sin(5 * a)
        k.put(k.solid(stalk, (-0.28 * r, -0.28 * r, zt - 0.25 * r), (0.36 * r, 0.28 * r, zt + 0.62 * r), 0.030 * r, 0.6), "#7d7545", "bark", tol=0.05 * r)
    within(k, spot(x, y, z + 0.97 * H, turn), build)


def bale(k, x, y, z, turn=0.0, size=(1.0, 0.48, 0.42)):
    """A straw bale with its two strings, bristling."""
    w, d, h = size

    def build():
        f = lambda P: slab_box(P, (-w / 2, -d / 2, 0), (w / 2, d / 2, h), 0.05) + 0.010 * noise(P[:, 2] * 60 + P[:, 0] * 3, 1) + 0.010 * noise(P[:, 0] * 14 + P[:, 1] * 9, 4) + 0.018 * np.exp(-(((np.abs(P[:, 0]) - w * 0.24) / 0.018) ** 2))

        def tint(P, N):
            return srgb("#b0925a")[None] * (0.86 + 0.20 * noise(P[:, 2] * 90 + P[:, 0] * 7, 2) + 0.12 * noise(P[:, 0] * 23, 5))[:, None]
        k.put(k.solid(f, (-w / 2 - 0.05, -d / 2 - 0.05, -0.04), (w / 2 + 0.05, d / 2 + 0.05, h + 0.05), 0.022, 0.5), "#b0925a", "fur", ("#a08450", "fur"), tint=tint, tol=0.03)
        for s in (-1, 1):
            q = rrect(0, h / 2, d + 0.005, h + 0.005, 0.05, 4)
            q = np.vstack([q, q[:1]])
            k.tube(np.column_stack([np.full(len(q), s * w * 0.24), q]), 0.005, "#a24a2e", "cloth", 5, False)
        for _ in range(90):
            p = np.array([k.rnd.uniform(-w / 2, w / 2), k.rnd.uniform(-d / 2, d / 2), k.rnd.uniform(0, h)])
            ax = k.rnd.integers(0, 3)
            n = np.zeros(3)
            n[ax] = 1 if ax == 2 or k.rnd.random() < 0.5 else -1
            p[ax] = {0: w / 2, 1: d / 2, 2: h}[ax] if n[ax] > 0 else -{0: w / 2, 1: d / 2, 2: h}[ax]
            e = p + n * 0.04 * k.rnd.random() + k.rnd.normal(0, 0.05, 3)
            k.tube([p - n * 0.01, e], 0.0022, ("#c9ac6c", "#a98a50", "#d8c086")[k.rnd.integers(0, 3)], "cloth", 3, False)
    within(k, spot(x, y, z, turn), build)


def corn(k, x, y, z, high=2.2, n=9):
    """A sheaf of dry maize stalks tied at the waist."""
    for i in range(n):
        a = TAU * i / n + k.rnd.normal(0, 0.2)
        h = high * k.rnd.uniform(0.86, 1.08)
        p = np.array([(0.24 * math.cos(a), 0.24 * math.sin(a), 0), (0.05 * math.cos(a), 0.05 * math.sin(a), h * 0.48), (0.20 * math.cos(a + 0.3), 0.20 * math.sin(a + 0.3), h * 0.8), (0.34 * math.cos(a + 0.4), 0.34 * math.sin(a + 0.4), h)]) + (x, y, z)
        k.tube(p, [0.014, 0.012, 0.010, 0.005], "#a38f55", "bark", 6)
        for j in range(6):
            t = 0.18 + 0.13 * j
            m = p[0] + (p[-1] - p[0]) * t + (0, 0, 0)
            m[:2] = np.array([np.interp(t, (0, 0.48, 0.8, 1), p[:, c]) for c in (0, 1)])
            m[2] = z + h * t
            b = a + j * 2.4 + k.rnd.normal(0, 0.4)
            L = k.rnd.uniform(0.35, 0.6)
            c = np.array([math.cos(b), math.sin(b), 0])
            path = np.array([m, m + c * 0.35 * L + (0, 0, 0.30 * L), m + c * 0.75 * L + (0, 0, 0.12 * L), m + c * 0.95 * L + (0, 0, -0.35 * L)])
            side = np.array([-c[1], c[0], 0])
            wide = np.array([0.012, 0.030, 0.022, 0.002])
            L0, R0 = path - side * wide[:, None], path + side * wide[:, None]
            col = ("#b8a468", "#a8925a", "#c7b680", "#8f8a50")[k.rnd.integers(0, 4)]
            q = [[L0[i], R0[i], R0[i + 1], L0[i + 1]] for i in range(3)]
            k.quads(q + [e[::-1] for e in q], col, "leaf")
    t = np.linspace(0, TAU * 3, 50)
    k.tube(np.column_stack([x + 0.115 * np.cos(t), y + 0.115 * np.sin(t), z + high * 0.47 + 0.02 * t / TAU]), 0.008, "#9c7a48", "cloth", 5)


def jack_o_lantern():
    """The pumpkins of the thirty-first on straw bales, 3.7 m wide, 2.5 m high: a prize giant of 1.2 m carved and lit, eight smaller ones orange,
    white and green, three of them carved, two sheaves of maize, a lantern, dead leaves."""
    k = Legend(31)
    turf(k, 1.95, 1.45, 0.07, bare=0.55, tufts=50, tall=0.22, leaves=130, seed=2)
    g = 0.06
    bale(k, -0.62, 0.32, g, 4, (1.05, 0.52, 0.44))
    bale(k, 0.48, 0.38, g, -5, (1.05, 0.52, 0.44))
    bale(k, 1.28, -0.10, g, 74, (0.95, 0.48, 0.40))
    corn(k, -1.25, 0.72, g, 2.3)
    corn(k, 1.18, 0.86, g, 2.15)
    pumpkin(k, -0.12, 0.24, g + 0.42, 0.60, 0, "sly", "#c24e06", 0.80, 13, 0.021)
    pumpkin(k, -1.12, -0.30, g, 0.30, -14, "grin", "#c95e0c", 0.86)
    pumpkin(k, 0.52, -0.72, g, 0.24, 10, "howl", "#b84808", 0.98)
    pumpkin(k, 1.30, -0.12, g + 0.39, 0.21, 24, "sly", "#cc6c14", 0.86)
    pumpkin(k, 0.92, -0.62, g, 0.17, 80, None, "#d9d2bd", 0.66, 10)
    pumpkin(k, -0.62, -0.62, g, 0.19, 0, None, "#c45408", 0.70, 9)
    pumpkin(k, -0.32, -0.86, g, 0.12, 0, None, "#5f6f45", 0.74, 10)
    pumpkin(k, 0.10, -0.78, g, 0.14, 0, None, "#c78a34", 0.80, 9)
    pumpkin(k, 0.72, 0.30, g + 0.43, 0.17, 0, None, "#dcd6c4", 0.70, 10)
    lamp(k, -0.92, 0.22, g + 0.43, 0.85)
    candle(k, 0.28, -1.02, g, 0.16, 0.028)
    candle(k, 0.36, -0.98, g, 0.10, 0.030)
    raven(k, spot(1.02, 0.42, g + 0.44, -100))
    return k.done("jack_o_lantern", 0.7)


# -- the graveyard -------------------------------------------------------------------------------------------------------
def slab_shape(w, h, head="lancet"):
    """The outline of a headstone, standing on v = 0."""
    if head == "lancet":
        t = np.linspace(0, 1, 9)
        r = w * 1.05
        a1 = math.acos((r - w / 2) / r)
        arc = np.column_stack([r * np.cos(t * a1) - (r - w / 2), r * np.sin(t * a1)])
        top = np.vstack([arc, np.column_stack([-arc[::-1, 0], arc[::-1, 1]])[1:]])
        s = h - top[:, 1].max()
    elif head == "round":  # shoulders and a round head
        t = np.linspace(0, math.pi, 13)
        r = w * 0.33
        top = np.vstack([[(w / 2, 0), (w / 2, 0.05), (w * 0.40, 0.08), (r, 0.08)], np.column_stack([r * np.cos(t), 0.10 + r * np.sin(t)]), [(-r, 0.08), (-w * 0.40, 0.08), (-w / 2, 0.05), (-w / 2, 0)]])
        s = h - top[:, 1].max()
    else:
        top = np.array([(w / 2, 0), (w * 0.44, 0.06), (0.10, 0.10), (-0.18, 0.02), (-w / 2, -0.10)])
        s = h - 0.10
    return np.vstack([[(-w / 2, 0), (w / 2, 0)], top + (0, s)])


def headstone(k, x, y, z, w, h, t, head, color, lean=0.0, tip=0.0, turn=0.0, text=(), moss=8, foot=True):
    def build():
        o = slab_shape(w, h, head)
        M = upright((0, 0, 0))
        k.plate(o, t, color, "stone", M, (), 0.018)
        if head != "broken":  # a sunk panel with its raised rim
            c = o.mean(0)
            rim, hole = c + (o - c) * 0.90, c + (o - c) * 0.80
            k.plate(rim, 0.030, shade(color, 1.08), "stone", M @ Matrix.Translation((0, 0, t / 2 + 0.004)), (hole,), 0.006)
        for i, (line, high) in enumerate(text):
            words(k, line, high, shade(color, 0.36), M @ Matrix.Translation((0, 0, t / 2 - 0.001)), y=h * 0.60 - i * 0.105)
        if foot:
            k.box((0, 0, 0.04), (w * 1.22, t * 2.1, 0.16), shade(color, 0.86), "stone", 0.025)
        for _ in range(moss):
            u = k.rnd.uniform(-w / 2, w / 2)
            k.clump((u, -t / 2 - 0.01, 0.10 + 0.05 * k.rnd.random()), (0.09, 0.03, 0.04), 7, 0.07, MOSS, "broad", -0.4)
    within(k, spot(x, y, z, turn, 1, lean, "X") @ Matrix.Rotation(math.radians(tip), 4, "Y"), build)


def ivy(k, path, spread, n, y=-0.06, greens=("#3e5a2c", "#4d6b34", "#33492a", "#5f7a3e")):
    k.climber(path, spread, greens, None, n, y)


def gothic_tombstone():
    """A corner of an old graveyard, 4.6 x 3.4 m: a Celtic cross of 2.5 m under ivy on its three steps, a lancet stone, a round-headed one, a
    broken one, all leaning their own way, a ledger slab cracked across, a low railing half down, a raven, candles, dead leaves."""
    k = Legend(1791)
    turf(k, 2.45, 1.85, 0.12, "#59653a", "#55483a", 0.12, 150, 0.30, 150, 3)
    g = 0.10
    C = "#8b8a80"
    # the cross
    for i, (w, d) in enumerate(((1.30, 0.92), (1.02, 0.70), (0.76, 0.50))):
        k.box((-0.25, 0.55, g + 0.09 + 0.17 * i), (w, d, 0.18), shade(C, 0.92 + 0.05 * i), "stone", 0.022)
    base = g + 0.52

    def cross():
        cz = 1.52
        shaft = np.array([(-0.17, 0), (0.17, 0), (0.125, cz - 0.16), (0.36, cz - 0.13), (0.36, cz + 0.13), (0.115, cz + 0.12), (0.13, cz + 0.42), (-0.13, cz + 0.42), (-0.115, cz + 0.12), (-0.36, cz + 0.13), (-0.36, cz - 0.13), (-0.125, cz - 0.16)])
        M = upright((0, 0, 0))
        k.plate(shaft, 0.20, C, "stone", M, (), 0.024)
        t = np.linspace(0, TAU, 40, endpoint=False)
        ring = lambda r: np.column_stack([r * np.cos(t), cz + r * np.sin(t)])
        k.plate(ring(0.345), 0.13, shade(C, 0.94), "stone", M, (ring(0.245),), 0.014)
        for i in range(9):  # knots up the shaft
            z = 0.14 + i * 0.13
            for s in (-1, 1):
                q = np.linspace(0, TAU, 13)
                k.tube(np.column_stack([s * 0.038 + 0.045 * np.cos(q), np.full(13, -0.105), z + 0.052 * np.sin(q)]), 0.011, shade(C, 1.08), "stone", 6)
        k.dome((0, -0.10, cz), (0.075, 0.075, 0.045), shade(C, 1.1), "stone", 16, 6, (0, -1, 0))
        q = np.linspace(0, TAU, 25)
        k.tube(np.column_stack([0.105 * np.cos(q), np.full(25, -0.105), cz + 0.105 * np.sin(q)]), 0.014, shade(C, 1.05), "stone", 6)
        ivy(k, [(-0.24, -0.45), (-0.14, 0.1), (0.04, 0.6), (-0.06, 1.1), (0.16, 1.5), (0.3, 1.62)], 0.10, 110, -0.11)
        ivy(k, [(0.1, 1.45), (-0.1, 1.7), (-0.3, 1.6)], 0.07, 26, -0.11)
    within(k, spot(-0.25, 0.55, base, 0, 1, -1.5, "Y"), cross)
    raven(k, spot(-0.42, 0.55, base + 1.63, -120))
    headstone(k, -1.45, -0.05, g, 0.66, 1.25, 0.13, "lancet", "#77776f", 5, -4, 8, (("ELIAS THORNE", 0.044), ("1791 - 1843", 0.050), ("AT REST", 0.045)))
    headstone(k, 0.98, 0.18, g, 0.72, 1.05, 0.12, "round", "#8f897b", -7, 5, -10, (("ADA GRIMM", 0.055), ("1802 - 1867", 0.050)))
    headstone(k, 1.68, 0.72, g, 0.55, 0.62, 0.11, "broken", "#6f706c", 9, -8, -18, (), 6)
    headstone(k, -1.75, 0.95, g, 0.50, 0.80, 0.10, "lancet", "#87877c", -9, 7, 14, (), 6)
    # the ledger, cracked, one half sunk
    for s, tip, dz in ((-1, 3.5, 0.0), (1, -2.0, 0.03)):
        crack = [(0.0, -0.36), (0.05, -0.18), (-0.03, -0.02), (0.06, 0.14), (0.0, 0.36)]
        o = [(s * 0.86, -0.36), (s * 0.86, 0.36)] if s > 0 else [(s * 0.86, 0.36), (s * 0.86, -0.36)]
        q = np.array(o + ([(x + 0.02, y) for x, y in crack[::-1]] if s > 0 else [(x - 0.02, y) for x, y in crack]))
        k.plate(q, 0.12, "#7e7d74", "stone", spot(0.35, -0.86, g + 0.13 + dz, -3) @ Matrix.Rotation(math.radians(tip), 4, "Y"), (), 0.018)
    k.box((0.35, -0.86, g + 0.02), (1.66, 0.66, 0.14), "#5e594e", "stone", 0.02, ("Z", -3))
    # the railing
    for i in range(17):
        x = -2.15 + i * 0.145
        if i in (6, 7, 12):
            continue
        q = k.rnd.normal(0, 0.012)
        k.tube([(x, -1.36 + 0.05 * math.sin(i), g - 0.05), (x + q, -1.36 + 0.05 * math.sin(i), g + 0.62)], 0.009, "#2a2522", "cast", 6)
        k.lathe([(0.60, 0.010), (0.63, 0.021), (0.66, 0.019), (0.76, 0.0)], (x + q, -1.36 + 0.05 * math.sin(i), g), "#2a2522", "cast", "Z", 6)
    for z in (0.14, 0.52):
        k.tube([(-2.2 + 0.3 * j, -1.36 + 0.05 * math.sin((0.3 * j) / 0.145), g + z - (0.05 if j > 6 else 0)) for j in range(9)], 0.011, "#2a2522", "cast", 6)
    for x, y, h, r in ((-0.62, 0.02, 0.17, 0.030), (-0.52, -0.05, 0.10, 0.034), (0.03, 0.02, 0.13, 0.028), (0.92, -0.10, 0.12, 0.026), (-1.40, -0.36, 0.14, 0.028), (-1.28, -0.38, 0.08, 0.032)):
        candle(k, x, y, g, h, r)
    lamp(k, 1.32, -0.12, g, 0.8)
    for i in range(26):  # a wreath gone brown
        a = TAU * i / 26
        k.clump((0.10 + 0.20 * math.cos(a), -0.86 + 0.20 * math.sin(a), g + 0.24), (0.045, 0.045, 0.03), 6, 0.08, ("#5a4a2c", "#6d5a34", "#4a5030"), "broad", -0.6)
    for x, y, r in ((2.05, -0.3, 0.16), (-2.1, 0.3, 0.13), (1.8, -0.75, 0.10)):
        k.rock(x, y, g, r, "#7a776c")
    return k.done("gothic_tombstone", 0.7)


# -- the cauldron --------------------------------------------------------------------------------------------------------
def bottle(k, x, y, z, h, r, color, brew=None):
    k.lathe([(0, r * 0.9), (h * 0.06, r), (h * 0.42, r), (h * 0.60, r * 0.42), (h * 0.80, r * 0.34), (h * 0.86, r * 0.44), (h * 0.90, r * 0.42)], (x, y, z), color, "chrome" if brew is None else "glow", "Z", 14)
    k.lathe([(h * 0.88, r * 0.30), (h * 1.0, r * 0.34), (h * 1.0, 0)], (x, y, z), "#a9895c", "wood", "Z", 10)


def witch_cauldron():
    """A witch's kitchen in the open, 3.0 m wide, 2.9 m high: a cast-iron cauldron of 1.05 m on its three feet, hung by a chain from three poles over a
    fire of logs in a ring of stones, its brew green and bubbling; a stool with the open book, bottles, a ladle, a broom, a pumpkin."""
    k = Legend(666)
    turf(k, 1.65, 1.45, 0.07, "#59633a", "#4a3d30", 0.62, 60, 0.24, 90, 5)
    g = 0.06
    for i in range(17):
        a = TAU * i / 17 + k.rnd.normal(0, 0.04)
        within(k, spot(0, 0, 0, math.degrees(a)), lambda: stone(k, 0.82, 0, g + 0.08, 0.24, 0.27, 0.20, shade("#7c776d", k.rnd.uniform(0.75, 1.1))))
    k.lathe([(0.03, 0.74), (0.07, 0.4), (0.08, 0.0)], (0, 0, g), "#2b2622", "stone", "Z", 24)
    for i in range(11):  # logs and embers
        a = TAU * i / 11 + k.rnd.normal(0, 0.12)
        c, s = math.cos(a), math.sin(a)
        k.tube([(0.66 * c, 0.66 * s, g + 0.10), (0.36 * c, 0.36 * s, g + 0.17), (0.08 * c, 0.08 * s, g + 0.27)], [0.050, 0.047, 0.036], "#3a2c22", "bark", 8)
        k.tube([(0.22 * c, 0.22 * s, g + 0.215), (0.06 * c, 0.06 * s, g + 0.29)], [0.046, 0.034], "#d9531e", "glow", 8)
    for i in range(46):
        a, r = TAU * k.rnd.random(), 0.52 * math.sqrt(k.rnd.random())
        k.rock(r * math.cos(a), r * math.sin(a), g + 0.09, 0.03 * k.rnd.uniform(0.6, 1.3), "#1f1b19")
        k.dome((r * math.cos(a + 1), r * math.sin(a + 1), g + 0.085), (0.020, 0.020, 0.014), ("#ff7a2a", "#e2481a", "#ffb04a")[i % 3], "glow", 6, 2)
    for i in range(15):
        a, r = TAU * i / 15 + k.rnd.normal(0, 0.2), k.rnd.uniform(0.16, 0.42)
        flame(k, r * math.cos(a), r * math.sin(a), g + 0.16, k.rnd.uniform(0.24, 0.46), k.rnd.uniform(-0.6, 0.6))
    z = g + 0.50
    I = "#2d2b2b"
    k.lathe([(-0.02, 0.0), (0.0, 0.18), (0.05, 0.33), (0.16, 0.465), (0.32, 0.525), (0.47, 0.505), (0.60, 0.44), (0.66, 0.415), (0.68, 0.46), (0.72, 0.485), (0.755, 0.475), (0.765, 0.445)], (0, 0, z), I, "cast", "Z", 48)
    k.lathe([(0.765, 0.445), (0.70, 0.405), (0.60, 0.41)], (0, 0, z), "#242322", "cast", "Z", 48)
    for zz, rr in ((0.33, 0.532), (0.50, 0.500)):
        t = np.linspace(0, TAU, 49)
        k.tube(np.column_stack([rr * np.cos(t), rr * np.sin(t), np.full(49, z + zz)]), 0.012, I, "cast", 6, False)
    n = 26  # the brew
    R, A = np.meshgrid(np.linspace(0, 0.418, 9), np.linspace(0, TAU, 41))
    x, y = R * np.cos(A), R * np.sin(A)
    h = 0.012 * np.sin(18 * R - 2 * A) * (1 - R / 0.45) + 0.006 * noise(x * 20 + y * 13, 3)
    q = np.arange(R.size).reshape(R.shape)
    k.add(np.stack([x, y, z + 0.655 + h], -1).reshape(-1, 3), np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4), "#5fae2e", "glow")
    k.c[-1] = np.clip(srgb("#4f9a28")[None] * (1.0 + 0.55 * np.sin(18 * R - 2 * A).ravel() * (1 - R.ravel() / 0.5))[:, None], 0, 1)
    for i in range(n):
        a, r = TAU * k.rnd.random(), 0.36 * math.sqrt(k.rnd.random())
        s = k.rnd.uniform(0.012, 0.055)
        k.dome((r * math.cos(a), r * math.sin(a), z + 0.655), (s, s, s * 0.8), ("#8fd24a", "#a8e060", "#74bd3a")[i % 3], "glow", 12, 5)
    for i in range(3):  # feet and brew run over the rim
        a = TAU * i / 3 + 0.5
        k.tube([(0.36 * math.cos(a), 0.36 * math.sin(a), z + 0.10), (0.44 * math.cos(a), 0.44 * math.sin(a), z - 0.10), (0.48 * math.cos(a), 0.48 * math.sin(a), z - 0.42)], [0.055, 0.040, 0.032], I, "cast", 10)
    for a, low in ((-1.9, 0.30), (-1.2, 0.44), (-0.4, 0.36), (2.2, 0.40), (3.4, 0.25)):
        zz = np.array([0.755, 0.74, 0.70, 0.62, 0.50, low])
        rr = np.interp(zz, [0.16, 0.32, 0.47, 0.60, 0.66, 0.68, 0.72, 0.755], [0.465, 0.525, 0.505, 0.44, 0.415, 0.46, 0.485, 0.475]) + 0.006
        k.tube(np.column_stack([rr * math.cos(a), rr * math.sin(a), z + zz]), [0.024, 0.026, 0.020, 0.017, 0.017, 0.024], "#6fbf36", "glow", 7)
    # handle, chain, poles
    t = np.linspace(0, math.pi, 25)
    k.tube(np.column_stack([0.50 * np.cos(t), np.zeros(25), z + 0.66 + 0.60 * np.sin(t)]), 0.017, "#38332f", "cast", 8)
    for s in (-1, 1):
        q = np.linspace(0, TAU, 13)
        k.tube(np.column_stack([np.full(13, s * 0.50), 0.05 * np.cos(q), z + 0.64 + 0.05 * np.sin(q)]), 0.013, "#38332f", "cast", 7)
    top = 2.72
    zz, i = z + 1.27, 0
    while zz < top - 0.10:
        q = np.linspace(0, TAU, 13)
        u, v = 0.024 * np.cos(q), 0.042 * np.sin(q)
        k.tube(np.column_stack([u, np.zeros(13), zz + 0.03 + v] if i % 2 else [np.zeros(13), u, zz + 0.03 + v]), 0.0075, "#38332f", "cast", 6, False)
        zz += 0.062
        i += 1
    for i in range(3):
        a = TAU * i / 3 + 1.55
        c, s = math.cos(a), math.sin(a)
        k.limb((1.26 * c, 1.26 * s, g - 0.04), (-0.12 * c, -0.12 * s, top + 0.18), 0.046, 0.034, "#5b4936", 0.02, 9, 9)
    t = np.linspace(0, TAU * 6, 110)
    k.tube(np.column_stack([0.082 * np.cos(t), 0.082 * np.sin(t), top - 0.05 + 0.024 * t / TAU]), 0.013, "#9c8255", "cloth", 6)
    # the ladle
    k.tube([(0.10, -0.12, z + 0.62), (0.30, -0.36, z + 0.92), (0.46, -0.56, z + 1.14)], [0.014, 0.012, 0.012], "#7a5c3c", "wood", 8)
    # the stool, the book, the bottles
    sx, sy = -1.08, -0.62
    k.lathe([(0.40, 0.235), (0.405, 0.25), (0.445, 0.25), (0.45, 0.235), (0.45, 0)], (sx, sy, g), "#6d5238", "wood", "Z", 28)
    for i in range(3):
        a = TAU * i / 3 + 0.4
        k.tube([(sx + 0.13 * math.cos(a), sy + 0.13 * math.sin(a), g + 0.41), (sx + 0.22 * math.cos(a), sy + 0.22 * math.sin(a), g)], [0.024, 0.019], "#6d5238", "wood", 8)

    def book():
        k.box((0, 0, 0.008), (0.42, 0.29, 0.014), "#4a1f1c", "cloth", 0.004)
        for s in (-1, 1):
            u = np.linspace(0, 1, 9)
            zc = 0.018 + 0.034 * np.sin(np.pi * np.minimum(u * 1.15 + 0.10, 1)) ** 0.7
            q = [[(s * (0.004 + 0.19 * u[i]), -0.13, zc[i]), (s * (0.004 + 0.19 * u[i + 1]), -0.13, zc[i + 1]), (s * (0.004 + 0.19 * u[i + 1]), 0.13, zc[i + 1]), (s * (0.004 + 0.19 * u[i]), 0.13, zc[i])] for i in range(8)]
            k.quads([p if s > 0 else p[::-1] for p in q], "#d9c99e", "cloth")
            for yy in (-0.13, 0.13):
                p = [[(s * (0.004 + 0.19 * u[i]), yy, 0.014), (s * (0.004 + 0.19 * u[i + 1]), yy, 0.014), (s * (0.004 + 0.19 * u[i + 1]), yy, zc[i + 1]), (s * (0.004 + 0.19 * u[i]), yy, zc[i])] for i in range(8)]
                k.quads([e if s * yy < 0 else e[::-1] for e in p], "#c4b184", "cloth")
            for j in range(9):
                for w in range(4):
                    if k.rnd.random() < 0.85:
                        k.box((s * (0.045 + 0.034 * w), 0.10 - 0.024 * j, 0.0535 - 0.004 * abs(w - 1)), (k.rnd.uniform(0.016, 0.028), 0.005, 0.001), "#4a3a2a", "cloth", 0.0)
    within(k, spot(sx, sy, g + 0.45, 18), book)
    candle(k, sx + 0.17, sy + 0.14, g + 0.45, 0.12, 0.024)
    for x, y, h, r, c in ((1.02, -0.78, 0.30, 0.075, "#3aa6a0"), (1.20, -0.66, 0.22, 0.085, "#a04ac0"), (0.92, -0.98, 0.20, 0.065, "#d07a28"), (1.28, -0.90, 0.36, 0.060, "#7fbf3f")):
        bottle(k, x, y, g, h, r, shade(c, 0.8), True)
    pumpkin(k, 1.16, 0.38, g, 0.26, -24, "grin", "#c95e0c", 0.84)
    # the broom against a pole
    k.tube([(-1.02, 0.38, g + 0.50), (-0.37, -0.12, g + 1.92)], 0.017, "#7a6042", "bark", 9)
    d = np.array([-1.02 + 0.37, 0.38 + 0.12, 0.50 - 1.92])
    d /= np.linalg.norm(d)
    o = np.array([-1.0, 0.365, g + 0.54])
    for i in range(150):
        a, r = TAU * k.rnd.random(), math.sqrt(k.rnd.random())
        u = np.cross(d, (0, 0, 1.0))
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        e = (u * math.cos(a) + w * math.sin(a)) * r
        L = k.rnd.uniform(0.42, 0.52)
        k.tube([o + e * 0.030, o + d * 0.14 + e * 0.045, o + d * 0.30 + e * 0.085, o + d * L + e * 0.09], 0.0028, ("#a08250", "#8a6d40", "#b5985f")[i % 3], "cloth", 3, False)
    for s in (0.05, 0.13):
        t = np.linspace(0, TAU * 2, 30)
        u = np.cross(d, (0, 0, 1.0))
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        k.tube([o + d * (s + 0.006 * q) + (u * math.cos(q) + w * math.sin(q)) * (0.036 + 0.05 * s) for q in t], 0.005, "#6e2f22", "cloth", 5)
    return k.done("witch_cauldron", 0.7)


# -- the candles ---------------------------------------------------------------------------------------------------------
def candle_cluster():
    """An altar of the dead, 2.5 m wide, 2.4 m high: three steps of old stone under fifty candles burnt to every height, wax hanging from the
    edges, an iron candelabrum of seven lights, dried roses."""
    k = Legend(77)
    C = "#8b867a"
    turf(k, 1.55, 1.05, 0.05, "#59633a", "#4d4234", 0.5, 40, 0.2, 50, 7)
    g = 0.04
    steps = [(2.50, 1.30, 0.0, 0.26), (2.00, 0.92, 0.24, 0.27), (1.50, 0.52, 0.47, 0.30)]  # wide, deep, back edge from the front, high
    z = g
    tops = []
    for w, d, front, h in steps:
        y0 = -0.65 + front
        n = max(2, round(w / 0.55))
        for i in range(n):
            a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
            k.box(((a + b) / 2, y0 + d / 2, z + (h - 0.06) / 2), (b - a - 0.012, d, h - 0.06), shade(C, k.rnd.uniform(0.80, 1.05)), "stone", 0.018)
        k.box((0, y0 + d / 2 - 0.02, z + h - 0.03), (w + 0.08, d + 0.06, 0.075), shade(C, 1.10), "stone", 0.020)
        z += h
        tops.append((w, y0, z + 0.007))
    for level, (w, y0, zt) in enumerate(tops):
        deep = 0.22 if level < 2 else 0.42
        placed = []
        for _ in range(400):
            if len(placed) >= (17, 14, 11)[level]:
                break
            r = k.rnd.uniform(0.022, 0.050)
            x, y = k.rnd.uniform(-w / 2 + 0.06, w / 2 - 0.06), y0 + k.rnd.uniform(0.04, deep)
            if level == 2 and abs(x) < 0.24:
                continue
            if all(math.hypot(x - a, y - b) > r + c + 0.012 for a, b, c in placed):
                placed.append((x, y, r))
                h = k.rnd.uniform(0.05, 0.30) * (1.0 + 0.25 * level)
                candle(k, x, y, zt, h, r, None, k.rnd.random() < 0.9, 4)
        for i in range(16):  # wax over the edge
            x = k.rnd.uniform(-w / 2 + 0.05, w / 2 - 0.05)
            L = k.rnd.uniform(0.04, 0.17)
            y = y0 - 0.052
            c = WAX[k.rnd.integers(0, 4)]
            k.tube([(x, y0 + 0.05, zt + 0.004), (x, y + 0.004, zt + 0.002), (x, y - 0.004, zt - 0.03), (x, y - 0.002, zt - 0.03 - L * 0.6), (x, y, zt - 0.03 - L)], [0.028, 0.026, 0.016, 0.010, 0.015], c, "skin", 7)
    # the candelabrum
    zt = tops[-1][2]
    y = 0.08
    k.lathe([(0, 0.15), (0.02, 0.155), (0.05, 0.10), (0.08, 0.04), (0.14, 0.024), (0.30, 0.020), (0.33, 0.045), (0.36, 0.045), (0.39, 0.020), (0.72, 0.018), (0.75, 0.040), (0.78, 0.040), (0.81, 0.016), (1.04, 0.015)], (0, y, zt), "#2a2624", "cast", "Z", 20)
    for i, (x, h) in enumerate(((-0.54, 0.80), (-0.37, 0.90), (-0.19, 0.99), (0.0, 1.06), (0.19, 0.99), (0.37, 0.90), (0.54, 0.80))):
        if x:
            t = np.linspace(0, 1, 13)
            k.tube(np.column_stack([x * np.sin(t * math.pi / 2), np.full(13, y), zt + 0.72 - 0.16 * np.sin(t * math.pi) + (h - 0.72) * t**1.6]), 0.011, "#2a2624", "cast", 8)
            s = np.sign(x)
            q = np.linspace(0, 1.6 * TAU, 26)
            k.tube(np.column_stack([x * 0.55 - s * (0.055 * (1 - q / 12)) * np.cos(q), np.full(26, y), zt + 0.64 + (0.055 * (1 - q / 12)) * np.sin(q)]), 0.006, "#2a2624", "cast", 6)
        k.lathe([(0, 0.016), (0.012, 0.050), (0.02, 0.056), (0.022, 0.050), (0.014, 0.022)], (x, y, zt + h), "#2a2624", "cast", "Z", 18)
        candle(k, x, y, zt + h + 0.014, 0.12 + 0.10 * k.rnd.random(), 0.018, "#ece3cd", True, 4)
        for j in range(3):
            a = k.rnd.uniform(-2.6, -0.5)
            k.tube([(x + 0.048 * math.cos(a), y + 0.048 * math.sin(a), zt + h + 0.02), (x + 0.052 * math.cos(a), y + 0.052 * math.sin(a), zt + h - 0.05 * (1 + j))], [0.006, 0.008], "#e6d9b8", "skin", 6)
    for i in range(16):  # dried roses
        x, yy = k.rnd.uniform(-1.1, 1.1), -0.65 - k.rnd.uniform(0.0, 0.12)
        zz = g + 0.02
        a = k.rnd.uniform(-0.6, 0.6)
        e = (x + 0.30 * math.cos(a), yy - 0.06 + 0.1 * math.sin(a), zz + 0.035)
        k.tube([(x, yy, zz), e], 0.004, "#5a5632", "bark", 5)
        k.lathe([(-0.022, 0.0), (-0.012, 0.022), (0.012, 0.030), (0.030, 0.024), (0.022, 0.008), (0.020, 0.0)], e, ("#5c1a1e", "#7a262a", "#4a1418")[i % 3], "cloth", "Z", 9)
    k.rock(-1.36, -0.35, g, 0.14, "#77736a")
    k.rock(1.38, -0.25, g, 0.12, "#7f7b70")
    return k.done("candle_cluster", 0.6)


# -- the gate ------------------------------------------------------------------------------------------------------------
def scroll(k, c, r, turns=1.4, side=1, start=0.0, w=0.011, n=26, color="#25211f"):
    """A C-scroll of flat iron, in the plane x, z."""
    t = np.linspace(0, 1, n)
    q = start + side * turns * TAU * t
    rr = r * (1 - 0.82 * t)
    k.tube(np.column_stack([c[0] + rr * np.cos(q), np.full(n, c[1]), c[2] + rr * np.sin(q)]), w * (1 - 0.35 * t), color, "cast", 6)


def leaf_gate(k, L, H, rise):
    """One leaf of the gate from its hinge at x = 0 to x = L; its head climbs by `rise` to the middle."""
    I = "#25211f"
    top = lambda x: H + rise * math.sin(math.pi / 2 * x / L) ** 1.5
    for x in (0.03, L - 0.03):
        k.box((x, 0, top(x) / 2 + 0.03), (0.05, 0.05, top(x) + 0.02), I, "cast", 0.006)
    k.lathe([(0, 0.03), (0.03, 0.045), (0.07, 0.045), (0.10, 0.02), (0.14, 0.032), (0.18, 0.0)], (0.03, 0, top(0.03) + 0.04), I, "cast", "Z", 12)
    for z in (0.12, 0.92, 1.12):
        k.box((L / 2, 0, z), (L - 0.05, 0.022, 0.045), I, "cast", 0.005)
    xs = np.linspace(0.05, L - 0.05, 18)
    k.tube([(x, 0, top(x) - 0.12) for x in xs], 0.017, I, "cast", 7)
    k.tube([(x, 0, top(x) - 0.36) for x in xs], 0.015, I, "cast", 7)
    n = 11
    for i in range(1, n):
        x = 0.03 + (L - 0.06) * i / n
        h = top(x) + (0.10 if i % 2 else 0.22)
        k.tube([(x, 0, 0.10), (x, 0, h)], 0.0115, I, "cast", 7)
        k.lathe([(0, 0.012), (0.015, 0.024), (0.03, 0.013), (0.05, 0.032), (0.075, 0.028), (0.20, 0.0)], (x, 0, h), I, "cast", "Z", 6)
        q = np.linspace(0, TAU, 17)
        if i < n - 1:
            xm = x + (L - 0.06) / n / 2
            zc = (top(xm) - 0.24)
            k.tube(np.column_stack([xm + 0.062 * np.cos(q), np.zeros(17), zc + 0.10 * np.sin(q)]), 0.007, I, "cast", 6, False)
        if i % 2:
            k.lathe([(0, 0.012), (0.02, 0.026), (0.05, 0.026), (0.07, 0.012)], (x, 0, 1.62), I, "cast", "Z", 8)
    for i in range(5):  # scrolls in the lower panel's belt and foot
        x = 0.14 + (L - 0.28) * i / 4
        q = np.linspace(0, TAU, 17)
        k.tube(np.column_stack([x + 0.074 * np.cos(q), np.full(17, -0.012), 1.02 + 0.074 * np.sin(q)]), 0.009, I, "cast", 6, False)
    for i in range(4):
        x = 0.20 + (L - 0.40) * i / 3
        for s in (-1, 1):
            scroll(k, (x + s * 0.075, -0.014, 0.60), 0.085, 1.3, s, math.pi / 2, 0.010)
            scroll(k, (x + s * 0.075, -0.014, 0.36), 0.085, 1.3, -s, -math.pi / 2, 0.010)
    m = L * 0.52
    k.box((m, -0.02, 1.92), (0.01, 0.01, 0.01), I, "cast", 0.0)


def gate_pier(k, x, wing):
    """A pier of dressed stone 0.95 m wide and 3.5 high with its plinth, cope and urn; `wing`: side of the low wall."""
    W, T = "#8e887a", "#a39c8b"
    n = len(k.v)
    k.around(x - 0.47, x + 0.47, -0.47, 0.47, lambda L, s: k.wall(L, 0.42, 3.10, [], W, "stone"))
    k.dress(n, W)
    k.box((x, 0, 0.21), (1.16, 1.16, 0.44), shade(T, 0.86), "stone", 0.03)
    k.box((x, 0, 0.46), (1.04, 1.04, 0.10), T, "stone", 0.03)
    for zz, w, h in ((3.13, 1.04, 0.08), (3.23, 1.20, 0.13), (3.34, 1.08, 0.10)):
        k.box((x, 0, zz), (w, w, h), T, "stone", 0.025)
    k.lathe([(3.38, 0.40), (3.46, 0.36), (3.54, 0.22), (3.60, 0.13), (3.66, 0.12), (3.72, 0.17), (3.80, 0.30), (3.92, 0.36), (4.02, 0.33), (4.06, 0.37), (4.10, 0.36), (4.16, 0.24), (4.24, 0.12), (4.30, 0.10), (4.36, 0.06), (4.42, 0.0)], (x, 0, 0), T, "stone", "Z", 32)
    # the wall beside it, stones with a cope and railings
    x0, x1 = (x + wing * 0.47, x + wing * 2.15)
    n = len(k.v)
    a, b = min(x0, x1), max(x0, x1)
    k.wall and k.on(a, -0.21, 0, lambda: k.wall(b - a, 0.0, 0.95, [], W, "stone"))
    k.on(b, 0.21, 180, lambda: k.wall(b - a, 0.0, 0.95, [], W, "stone"))
    k.dress(n, W)
    e = x + wing * 2.15
    k.box((e, 0, 0.62), (0.52, 0.56, 1.26), T, "stone", 0.03)
    k.box((e, 0, 1.30), (0.64, 0.68, 0.12), T, "stone", 0.03)
    k.dome((e, 0, 1.36), (0.24, 0.24, 0.20), T, "stone", 18, 7)
    k.box(((a + b) / 2, 0, 1.00), (b - a, 0.56, 0.12), T, "stone", 0.03)
    for i in range(10):
        xx = a + 0.12 + (b - a - 0.40) * i / 9 + (0.28 if wing < 0 else 0.0)
        k.tube([(xx, 0, 1.04), (xx, 0, 1.92)], 0.011, "#25211f", "cast", 7)
        k.lathe([(0, 0.012), (0.02, 0.030), (0.05, 0.026), (0.17, 0.0)], (xx, 0, 1.90), "#25211f", "cast", "Z", 6)
    for zz in (1.20, 1.78):
        k.box(((a + b) / 2, 0, zz), (b - a - 0.1, 0.02, 0.04), "#25211f", "cast", 0.004)


def iron_gate():
    """The gate of the old cemetery, 7.6 m wide, 5.0 m high: two piers of dressed stone with their urns, low walls and railings, two leaves of wrought iron 2.4 to 2.9 m high
    with rings, scrolls and spears, one ajar, an arch of iron over them with the name and a lantern, ivy, ravens."""
    k = Legend(1799)
    turf(k, 4.0, 1.7, 0.06, "#59633a", "#57493a", 0.30, 120, 0.34, 130, 9)
    P = 2.07
    for s in (-1, 1):
        gate_pier(k, s * P, s)
    L = P - 0.52
    within(k, spot(-L - 0.02, -0.05, 0.10, 0), lambda: leaf_gate(k, L - 0.02, 2.30, 0.42))
    within(k, spot(L + 0.02, -0.05, 0.10, 180 + 33), lambda: leaf_gate(k, L - 0.02, 2.30, 0.42))
    for s in (-1, 1):
        for z in (0.45, 2.1):
            k.box((s * (P - 0.50), -0.05, z), (0.10, 0.09, 0.07), "#25211f", "cast", 0.008)
    # the overthrow
    I = "#25211f"
    t = np.linspace(0, math.pi, 41)
    A, B = P - 0.30, 0.92
    z0 = 3.42
    for d, r in ((0.0, 0.024), (0.30, 0.020)):
        k.tube(np.column_stack([(A - d * 0.6) * np.cos(t), np.zeros(41), z0 + 0.10 + (B - d) * np.sin(t)]), r, I, "cast", 8)
    for i in range(1, 20):
        a = math.pi * i / 20
        if abs(a - math.pi / 2) > 0.62:
            scroll(k, ((A - 0.09) * math.cos(a), 0, z0 + 0.10 + (B - 0.15) * math.sin(a)), 0.085, 1.2, 1 if a < math.pi / 2 else -1, a, 0.009)
    name = "HOLLOW HILL"
    k.on(0, -0.012, 0, lambda: k.text(name, 0.0, 0.0, z0 + 0.795, 0.155, "#a58a4e", "steel", 0.02))
    k.lathe([(0, 0.03), (0.05, 0.05), (0.10, 0.02), (0.16, 0.035), (0.30, 0.0)], (0, 0, z0 + 0.10 + B), I, "cast", "Z", 10)
    lamp(k, 0, 0, z0 - 0.32, 1.5, 0.12)
    k.tube([(0, 0, z0 + 0.45), (0, 0, z0 + 0.60)], 0.010, I, "cast", 6)
    # ivy, ravens, the path
    k.on(-P - 0.47, -0.48, 0, lambda: ivy(k, [(0.15, 0), (0.30, 0.8), (0.18, 1.7), (0.45, 2.5), (0.75, 3.1)], 0.30, 420, 0.0))
    k.on(P + 0.5, -0.22, 0, lambda: ivy(k, [(1.35, 0), (1.0, 0.5), (0.5, 0.8), (0.1, 1.2)], 0.28, 260, 0.0))
    raven(k, spot(P, 0, 4.40, -140))
    raven(k, spot(-P - 2.15, 0, 1.55, -60))
    for i in range(34):
        y = -1.45 + 0.33 * (i // 4) + k.rnd.normal(0, 0.02)
        x = -0.90 + 0.60 * (i % 4) + 0.25 * ((i // 4) % 2) + k.rnd.normal(0, 0.03)
        stone(k, x, y, 0.07, 0.55, 0.31, 0.10, shade("#837c70", k.rnd.uniform(0.80, 1.10)), 0.12)
    pumpkin(k, -P + 0.05, -0.92, 0.06, 0.25, 12, "sly", "#c95e0c", 0.86)
    pumpkin(k, P - 0.25, -0.90, 0.06, 0.19, -14, "howl", "#c24e06", 0.98)
    for x, y, h in ((-P - 0.35, -0.80, 0.16), (-P - 0.25, -0.86, 0.10), (P + 0.20, -0.82, 0.14)):
        candle(k, x, y, 0.06, h, 0.030)
    return k.done("iron_gate", 1.2)


# -- the ghost -----------------------------------------------------------------------------------------------------------
def halloween_ghost():
    """A ghost 2.9 m high, in the air: an old linen sheet over a head and two raised arms, blown back, its folds deeper towards the hem, torn at
    the edge, dark wells for eyes with a cold spark in each, a long mouth."""
    k = Legend(13)

    def sway(P):  # the body leans into its flight, the hem trails
        t = np.clip(1 - P[:, 2] / 2.7, 0, 1.2)
        return np.column_stack([P[:, 0] - 0.10 * np.sin(2.4 * t) * t, P[:, 1] - 0.75 * t**2, P[:, 2]])

    def cloth(P, off=0.0):
        Q = sway(P)
        x, y, z = Q.T
        a = np.arctan2(y, x)
        low = ease((2.05 - z) / 1.9)
        R = np.interp(z, [-0.4, 0.0, 0.5, 1.0, 1.5, 1.85, 2.02], [0.78, 0.70, 0.55, 0.44, 0.38, 0.34, 0.24])
        fold = 0.13 * low * np.sin(7 * a + 0.9 * np.sin(1.6 * z) + 0.5 * np.sin(2 * a)) + 0.05 * low * np.sin(15 * a - 1.4 * z + 1) + 0.012 * np.sin(23 * a + 5 * z)
        d = smax(np.hypot(x, y / 0.86) - R - fold, z - 2.06, 0.22) * 0.80
        d = smin(d, ell(Q, (0, -0.02, 2.33), (0.255, 0.275, 0.34)), 0.16)
        for s in (-1, 1):
            arm = [(s * 0.20, -0.02, 1.86, 0.17), (s * 0.55, -0.20, 1.93, 0.145), (s * 0.88, -0.46, 2.10, 0.12), (s * 1.10, -0.66, 2.32, 0.095), (s * 1.17, -0.72, 2.44, 0.06)]
            d = smin(d, chain(Q, arm, 4), 0.14)
            # what hangs from the arm: a curtain with folds, longer at the elbow
            u = np.clip((x * s - 0.20) / 0.95, 0, 1)
            yy, zz = np.interp(u, [0, 0.37, 0.71, 0.95, 1], [-0.02, -0.20, -0.46, -0.66, -0.72]), np.interp(u, [0, 0.37, 0.71, 0.95, 1], [1.86, 1.93, 2.10, 2.32, 2.44])
            drop = 0.25 + 0.95 * np.sin(np.pi * np.clip(u * 0.92 + 0.12, 0, 1)) ** 1.2 + 0.09 * np.sin(26 * u + s) + 0.05 * np.sin(61 * u)
            wave = 0.055 * np.sin(24 * u + 1.2 * z * s) * np.clip((zz - z) * 2, 0, 1)
            web = np.maximum(np.abs(y - yy - wave - 0.16 * np.clip(zz - z, 0, 2)) - 0.030, np.maximum(zz - drop - z, z - zz)) * 0.75
            web = np.maximum(web, np.maximum(0.15 - x * s, x * s - 1.16))
            d = smin(d, web, 0.10)
        # eyes and mouth
        E = np.column_stack([np.abs(x), y, z])
        d = smax(d, -ell(E, (0.098, -0.30, 2.40), (0.062, 0.13, 0.090)), 0.035)
        d = smax(d, -ell(Q, (0, -0.29, 2.165), (0.055, 0.12, 0.105)), 0.035)
        return d + off

    def field(P):
        Q = sway(P)
        a = np.arctan2(Q[:, 1], Q[:, 0])
        hem = 0.10 + 0.13 * np.sin(5 * a + 1) + 0.09 * np.sin(11 * a) + 0.10 * np.abs(np.sin(17 * a + 0.7)) ** 3
        d = cloth(P)
        thick = 0.085 + 1.2 * ease((Q[:, 2] - 1.35) / 0.5)  # an open skirt below, whole above the chest
        return np.maximum(np.maximum(d, -(d + thick)), hem - Q[:, 2])

    def tint(P, N):
        Q = sway(P)
        c = srgb("#cfd0c8")[None] * (0.95 + 0.06 * noise(P[:, 2] * 5 + P[:, 0] * 7, 1))[:, None]
        old = np.clip(0.75 - Q[:, 2] * 0.55 + 0.25 * noise(P[:, 0] * 9 + P[:, 2] * 4, 3), 0, 0.75)[:, None]
        c = c * (1 - old) + srgb("#7d858a")[None] * old
        E = np.column_stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]])
        well = np.minimum(ell(E, (0.098, -0.30, 2.40), (0.062, 0.13, 0.090)), ell(Q, (0, -0.29, 2.165), (0.055, 0.12, 0.105)))
        dark = np.clip(1 - np.maximum(well - 0.004, 0) / 0.022, 0, 1)[:, None]
        return c * (1 - dark) + srgb("#08090c")[None] * dark
    lo, hi = (-1.35, -1.15, -0.15), (1.35, 1.75, 2.72)
    for step, keep, rank in ((0.022, 0.42, 2), (0.05, 0.30, 3)):  # the sheet with every fold, and the plain one seen from afar
        k.put(k.solid(field, lo, hi, step, keep), "#cfd0c8", "cloth", ("#9fb0b4", "cloth"), rank=rank, tint=tint, tol=0.08)
    for s in (-1, 1):
        k.dome((s * 0.097, -0.205, 2.40), (0.013, 0.013, 0.008), "#bfe9ff", "glow", 10, 4, (0, -1, 0))
    return k.finish("halloween_ghost", 0.75, 0.5, 24)


# -- the gargoyle --------------------------------------------------------------------------------------------------------
def halloween_monster():
    """A gargoyle come down from its cathedral, 5.4 m with its pedestal: a beast crouched with its fists between its feet, a bull-dog's open jaws, ribbed
    horns, bat's wings half raised, a barbed tail round the plinth; pale limestone streaked by the rain, lichen above, moss below."""
    k = Legend(1345)
    W, T = "#8f897c", "#a19a8a"
    turf(k, 1.75, 1.65, 0.08, "#59633a", "#55493a", 0.2, 70, 0.3, 60, 11)
    for i, (w, h) in enumerate(((1.95, 0.24), (1.72, 0.20))):
        k.box((0, 0, 0.05 + 0.24 * i + h / 2), (w, w, h), shade(T, 0.85 + 0.05 * i), "stone", 0.03)
    n = len(k.v)
    k.around(-0.68, 0.68, -0.68, 0.68, lambda L, s: k.wall(L, 0.48, 1.66, [], W, "stone"))
    k.dress(n, W)
    for a in range(4):  # a pointed panel on each face
        def panel():
            t = np.linspace(0, 1, 9)
            for r in (0.0, 0.07):
                q = np.vstack([[(-0.42 + r, 0.62)], np.column_stack([-0.42 + r + (0.42 - r) * (1 - np.cos(t * math.pi / 2)), 1.12 + (0.40 - r) * np.sin(t * math.pi / 2)])])
                q = np.vstack([q, np.column_stack([-q[::-1, 0], q[::-1, 1]])])
                k.tube(np.column_stack([q[:, 0], np.full(len(q), -0.69), q[:, 1]]), 0.024, T, "stone", 6)
            for x, z in ((0, 1.08), (-0.10, 0.98), (0.10, 0.98), (0, 0.88)):
                c = np.linspace(0, TAU, 17)
                k.tube(np.column_stack([x + 0.075 * np.cos(c), np.full(17, -0.69), z + 0.075 * np.sin(c)]), 0.017, T, "stone", 6)
        within(k, Matrix.Rotation(a * math.pi / 2, 4, "Z"), panel)
    for z, w, h in ((1.70, 1.52, 0.09), (1.79, 1.72, 0.10), (1.89, 1.92, 0.12)):
        k.box((0, 0, z), (w, w, h), T, "stone", 0.03)
    Z = 1.95

    def beast(P):
        x, y, z = P.T
        ax = np.abs(x)
        Q = np.column_stack([ax, y, z])
        d = ell(Q, (0, 0.38, 0.42), (0.50, 0.46, 0.42))
        d = smin(d, ell(Q, (0, 0.16, 0.92), (0.40, 0.36, 0.50)), 0.25)
        d = smin(d, ell(Q, (0, -0.02, 1.42), (0.56, 0.42, 0.46)), 0.22)
        d = smin(d, ell(Q, (0.22, -0.33, 1.46), (0.25, 0.15, 0.19)), 0.07)  # chest
        for i in range(3):  # ribs of the belly
            d = smin(d, ell(Q, (0.11, -0.185 + 0.03 * i, 1.16 - 0.17 * i), (0.13, 0.07, 0.075)), 0.035)
        d = smin(d, cone(Q, (0, 0.05, 1.70), (0, -0.28, 2.06), 0.34, 0.25), 0.18)
        # back: spine
        s = np.clip((z - 0.3) / 1.7, 0, 1)
        d = d - 0.035 * np.exp(-((ax / 0.06) ** 2)) * (0.5 + 0.5 * np.sin(z * 22)) * (y > 0.1) * (s > 0) * (s < 1)
        # arms
        arm = chain(Q, [(0.54, -0.02, 1.62, 0.235), (0.70, 0.02, 1.22, 0.185), (0.70, -0.08, 0.86, 0.150), (0.48, -0.38, 0.42, 0.125), (0.36, -0.58, 0.14, 0.105)], 4)
        arm = smin(arm, ell(Q, (0.60, -0.14, 1.38), (0.12, 0.12, 0.22)), 0.08)
        d = smin(d, arm, 0.12)
        for i in range(4):
            u = 0.24 + 0.085 * i
            d = smin(d, chain(Q, [(0.30 + 0.045 * i, -0.60, 0.13, 0.062), (u, -0.74, 0.11, 0.055), (u - 0.005, -0.84, 0.045, 0.042)], 3), 0.03)
        # legs
        leg = chain(Q, [(0.30, 0.42, 0.42, 0.30), (0.62, 0.02, 0.72, 0.265), (0.78, -0.24, 0.90, 0.175)], 4)
        leg = smin(leg, chain(Q, [(0.78, -0.24, 0.88, 0.165), (0.80, -0.02, 0.50, 0.140), (0.76, 0.10, 0.18, 0.100), (0.76, -0.16, 0.09, 0.100)], 4), 0.06)
        d = smin(d, leg, 0.10)
        for i in range(3):
            d = smin(d, chain(Q, [(0.70 + 0.06 * i, -0.16, 0.10, 0.075), (0.64 + 0.12 * i, -0.34, 0.095, 0.062), (0.63 + 0.125 * i, -0.46, 0.04, 0.046)], 3), 0.03)
        # head
        h = ell(Q, (0, -0.44, 2.27), (0.285, 0.32, 0.27))
        h = smin(h, ell(Q, (0, -0.72, 2.235), (0.215, 0.24, 0.135)), 0.10)  # upper jaw
        h = smin(h, ell(Q, (0.10, -0.86, 2.225), (0.115, 0.115, 0.100)), 0.05)  # the lips hang
        jaw = ell(Q, (0, -0.62, 1.965), (0.185, 0.27, 0.080))
        h = smin(h, jaw, 0.09)
        h = smin(h, ell(Q, (0.21, -0.42, 2.08), (0.10, 0.17, 0.16)), 0.07)
        h = smax(h, -ell(Q, (0, -0.86, 2.075), (0.150, 0.30, 0.070)), 0.035)  # the mouth
        h = smin(h, ell(Q, (0, -0.93, 2.335), (0.085, 0.060, 0.050)), 0.04)
        h = smax(h, -ell(Q, (0.040, -0.985, 2.325), (0.020, 0.035, 0.018)), 0.015)
        h = smin(h, cone(Q, (0.045, -0.80, 2.395), (0.235, -0.64, 2.475), 0.045, 0.060), 0.05)  # brow
        h = smax(h, -ell(Q, (0.130, -0.735, 2.375), (0.062, 0.070, 0.040)), 0.025)
        for i in range(3):  # wrinkles of the nose
            h = h + 0.010 * np.exp(-(((z - 2.36 - 0.045 * i - 0.10 * ax) / 0.012) ** 2)) * (y < -0.68) * (ax < 0.10)
        ear = smax(cone(Q, (0.24, -0.36, 2.36), (0.52, -0.28, 2.52), 0.105, 0.012), np.abs((y + 0.34) + 0.25 * (ax - 0.24)) - 0.026, 0.03)
        ear = smax(ear, -cone(Q, (0.27, -0.42, 2.37), (0.45, -0.37, 2.48), 0.060, 0.010), 0.02)
        h = smin(h, ear, 0.04)
        horn = chain(Q, [(0.135, -0.36, 2.48, 0.080), (0.20, -0.30, 2.66, 0.066), (0.22, -0.36, 2.84, 0.044), (0.17, -0.47, 2.97, 0.012)], 5)
        horn = horn + 0.008 * np.sin(z * 75) * (z > 2.5)
        d = smin(d, smin(h, horn, 0.03), 0.10)
        # the tail, round the edge to the front
        tail = chain(P, [(0.0, 0.70, 0.25, 0.17), (-0.50, 0.86, 0.12, 0.115), (-0.92, 0.55, 0.08, 0.085), (-1.00, 0.0, 0.07, 0.068), (-0.98, -0.55, 0.05, 0.055), (-0.95, -0.95, -0.16, 0.042), (-0.82, -1.03, -0.42, 0.030)], 5)
        d = smin(d, tail, 0.08)
        barb = smax(cone(P, (-0.80, -1.03, -0.42), (-0.74, -1.03, -0.70), 0.105, 0.004), np.abs(y + 1.03) - 0.028, 0.02)
        return smin(d, barb, 0.03) + 0.0035 * (noise(x * 15 + z * 9, 1) + noise(y * 17 - z * 12, 4))

    def tint(P, N):
        x, y, z = P.T
        c = srgb("#948d7f")[None] * (0.94 + 0.08 * noise(x * 6 + z * 5 + y * 3, 2))[:, None]
        run = np.clip(0.45 * noise(np.arctan2(y, x) * 14 + 0.4 * z, 5) + 0.30 * noise(x * 9, 1) - 0.35 * N[:, 2] + 0.05, 0, 0.62)[:, None]
        c = c * (1 - run) + srgb("#4b4842")[None] * run
        lich = np.clip((N[:, 2] - 0.55) * 1.5 + 0.55 * noise(x * 11 + y * 13, 7) - 0.25, 0, 0.6)[:, None]
        c = c * (1 - lich) + srgb("#a9a88a")[None] * lich
        moss = np.clip(0.55 - z * 0.9 + 0.5 * noise(x * 8 - y * 9, 9), 0, 0.65)[:, None]
        return c * (1 - moss) + srgb("#646b42")[None] * moss
    keep = k.at.copy()
    k.at = Matrix.Translation((0, 0.02, Z))
    k.put(k.solid(beast, (-1.25, -1.15, -0.75), (1.25, 1.15, 3.05), 0.028, 0.45), "#948d7f", "stone", ("#6a655b", "stone"), tint=tint, tol=0.05)
    for s in (-1, 1):
        k.dome((s * 0.130, -0.715, 2.373), (0.036, 0.036, 0.022), "#ffa21e", "glow", 12, 5, (s * 0.25, -1, 0.05))
        for x, y, z0, z1, r in ((0.135, -0.90, 2.17, 2.035, 0.026), (0.060, -0.945, 2.155, 2.09, 0.018), (0.165, -0.78, 2.16, 2.09, 0.018)):
            k.lathe([(z1, 0.0), (z1 + (z0 - z1) * 0.5, r * 0.6), (z0, r)], (s * x, y, 0), "#b9b19c", "stone", "Z", 9)
        for x, y, z0, z1, r in ((0.110, -0.83, 2.015, 2.125, 0.024), (0.045, -0.865, 2.01, 2.065, 0.016), (0.145, -0.70, 2.02, 2.075, 0.016)):
            k.lathe([(z0, r), (z0 + (z1 - z0) * 0.5, r * 0.6), (z1, 0.0)], (s * x, y, 0), "#b9b19c", "stone", "Z", 9)
        for i in range(4):  # claws
            u = 0.235 + 0.085 * i
            k.tube([(s * u, -0.85, 0.05), (s * u, -0.905, 0.045), (s * u, -0.945, 0.0)], [0.026, 0.020, 0.003], "#5d584e", "stone", 8)
        for i in range(3):
            u = 0.63 + 0.125 * i
            k.tube([(s * u, -0.47, 0.045), (s * u, -0.53, 0.04), (s * u, -0.57, 0.0)], [0.028, 0.021, 0.003], "#5d584e", "stone", 8)
        # the wing: an arm, a wrist with its thumb, four fingers, the skin between them hung in curves
        S, E, H = np.array([0.30, 0.34, 1.58]), np.array([0.78, 0.72, 2.02]), np.array([0.98, 0.62, 3.02])
        tips = [np.array(p) for p in ((1.98, 0.95, 2.62), (1.96, 1.05, 1.86), (1.55, 1.05, 1.30), (0.95, 0.90, 1.02))]
        m = np.array([s, 1, 1])
        k.tube(np.array([S, S * 0.4 + E * 0.6 + (0, 0.05, -0.05), E]) * m, [0.115, 0.085, 0.080], "#8d8678", "stone", 12)
        k.tube(np.array([E, (E + H) / 2 + (0.07, 0.08, 0), H]) * m, [0.082, 0.062, 0.066], "#8d8678", "stone", 12)
        k.tube(np.array([H, H + (0.02, -0.08, 0.14), H + (-0.03, -0.20, 0.22)]) * m, [0.045, 0.035, 0.003], "#6d675b", "stone", 9)
        lines = []
        for t in tips:
            c = (H + t) / 2 + (0.16, 0.10, 0.22)
            u = np.linspace(0, 1, 11)[:, None]
            q = (1 - u) ** 2 * H + 2 * u * (1 - u) * c + u**2 * t
            lines.append(q)
            k.tube(q * m, np.linspace(0.050, 0.012, 11), "#8d8678", "stone", 9)
        u = np.linspace(0, 1, 11)[:, None]
        lines.append(H * (1 - u) ** 2 + 2 * u * (1 - u) * (E + (0.05, 0.12, 0)) + u**2 * (S + (0.05, 0.10, -0.35)))
        for a, b in zip(lines[:-1], lines[1:]):
            w = np.linspace(0, 1, 9)
            G = np.zeros((11, 9, 3))
            for j, v in enumerate(w):
                cut = 1 - 0.20 * math.sin(math.pi * v)  # the free edge is scalloped
                r = np.linspace(0, 1, 11) * cut * 10
                i0 = np.minimum(r.astype(int), 9)
                f = (r - i0)[:, None]
                pa, pb = a[i0] * (1 - f) + a[i0 + 1] * f, b[i0] * (1 - f) + b[i0 + 1] * f
                G[:, j] = pa * (1 - v) + pb * v + np.array([0.0, 0.16, 0.0]) * math.sin(math.pi * v) * (r / 10)[:, None]
            q = np.arange(99).reshape(11, 9)
            f = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4)
            for side in (0.0, 0.022):
                V = (G + (0, side, 0)).reshape(-1, 3) * m
                k.add(V, f if (side > 0) == (s > 0) else f[:, ::-1], "#7f796c", "stone")
                k.c[-1] = np.clip(tint(V, np.tile([0, 0, 0.1], (99, 1))) * 0.90, 0, 1)
            e = np.vstack([G[-1], G[-1][::-1] + (0, 0.022, 0)]) * m
            k.quads([[e[i], e[i + 1], e[16 - i], e[17 - i]] for i in range(8)] + [[e[i], e[17 - i], e[16 - i], e[i + 1]] for i in range(8)], "#7f796c", "stone")
    k.at = keep
    k.on(0.68, -0.70, 0, lambda: ivy(k, [(0.0, 0.1), (-0.15, 0.7), (-0.05, 1.3), (-0.4, 1.7)], 0.17, 120, 0.0))
    for x, y, h in ((-0.75, -0.88, 0.14), (-0.62, -0.94, 0.08), (0.45, -0.92, 0.11)):
        candle(k, x, y, 0.29, h, 0.030)
    return k.done("halloween_monster", 0.9)


MODELS = {n: globals()[n] for n in ("jack_o_lantern", "gothic_tombstone", "witch_cauldron", "candle_cluster", "iron_gate", "halloween_ghost", "halloween_monster")}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
