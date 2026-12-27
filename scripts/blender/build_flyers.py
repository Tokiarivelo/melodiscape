"""More of what flies, at real size (bpy 5), after free photographs of each kind; own designs, own airlines and names.

    scripts/blender/tools/run.sh build_flyers plane_biplane plane_glider plane_jet plane_cargo airship_giant airship_blimp airship_cargo

- `plane_biplane`  open two-seater of the thirties, 8.5 x 9.9 m, cloth on ribs, struts and wires, seven bare cylinders, wooden propeller
- `plane_glider`   sailplane, 9.0 x 17.3 m, two seats under one long canopy, T tail
- `plane_jet`      business jet, 17.8 x 16.8 m, two engines at the tail, T tail, winglets, wheels up
- `plane_cargo`    freighter with four turboprops, 30.3 x 40.7 m, high wing, ramp under a raised tail, wheels up
- `airship_giant`  rigid airship of the thirties, 119 x 32 m over its fins: rings and girders under silver cloth, promenade, four engine cars
- `airship_blimp`  small striped airship with a lit sign on its flanks, 40 x 11 m
- `airship_cargo`  hybrid freighter of three lobes, 89 x 52 m over its propellers, on four air cushions, with a hold and four ducted propellers
Nose toward +X. They rest on z = 0 (the app lifts them).
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_aircraft import INK, WHITE, Profile, cabin_shell, fuselage, propeller, radial, row, turbofan  # noqa: E402
from build_motor import both, seat  # noqa: E402
from cabin_kit import Cabin  # noqa: E402
from craft_kit import Craft, rect  # noqa: E402
from deck_kit import Deck  # noqa: E402
from real_kit import grown, smooth_path  # noqa: E402
from sculpt_kit import ell, prism, resample, slab_box, smax, smin  # noqa: E402

TAU, GLASS, STEEL = math.tau, "#dfe8ec", "#c9ced2"


def strut(k, a, b, chord, thick, color, matter="paint"):
    """A streamlined strut: an oval along X, from `a` to `b`."""
    t = np.linspace(0, TAU, 12, endpoint=False)
    k.rows([np.asarray(p, float) + np.column_stack([np.cos(t) * chord / 2, np.sin(t) * thick / 2, 0 * t]) for p in (a, b)], color, matter)


def wheel(k, at, r, w, hub="#b9bec2"):
    k.lathe([(-w * 0.42, r * 0.55), (-w * 0.5, r * 0.74), (-w * 0.44, r * 0.91), (-w * 0.2, r), (w * 0.2, r), (w * 0.44, r * 0.91), (w * 0.5, r * 0.74), (w * 0.42, r * 0.55)], at, INK, "rubber", "Y", 36)
    k.lathe([(-w * 0.40, 0.02), (-w * 0.34, r * 0.32), (-w * 0.42, r * 0.56), (w * 0.42, r * 0.56), (w * 0.34, r * 0.32), (w * 0.40, 0.02)], at, hub, "steel", "Y", 28)


def ribs(k, secs, ys, color, r=0.005):
    """The tapes over the ribs of a cloth wing: its section drawn again at each y."""
    s = np.array(secs, float)
    s = s[np.argsort(s[:, 1])]
    for y in ys:
        x, z, chord, thick = (np.interp(y, s[:, 1], s[:, i]) for i in (0, 2, 3, 4))
        a = k.airfoil(chord, thick)
        k.tube(np.column_stack([x - a[:, 0], np.full(len(a), y), z + a[:, 1]]), r, color, "cloth", 5, False)


def slot(k, points, color="#5a6166", r=0.012):
    k.tube(np.asarray(points, float), r, color, "steel", 5)


def on_wing(k, secs, *places, off=0.002):
    """Points on the upper skin of a wing: (y, share of the chord) each."""
    s = np.array(secs, float)
    s = s[np.argsort(s[:, 1])]
    out = []
    for y, q in places:
        x, z, chord, thick = (np.interp(y, s[:, 1], s[:, i]) for i in (0, 2, 3, 4))
        a = k.airfoil(chord, thick)
        i = int(np.argmin(a[:, 0]))
        z += max(np.interp(q * chord, h[np.argsort(h[:, 0]), 0], h[np.argsort(h[:, 0]), 1]) for h in (a[: i + 1], a[i:]))
        out.append((x - q * chord, y, z + off))
    return out


def oval(x, z, w, h, n=18):
    t = np.linspace(0, TAU, n, endpoint=False)
    return np.column_stack([x + np.cos(t) * w, z + np.sin(t) * h])


def port(k, side, loop, frame="#d6dadc", wide=0.03):
    """A dark shining pane laid on the skin, in its frame: there is no room behind it."""
    k.pane(side, loop, 0.007, "#141d24", "paint", 0.09)
    k.rim(side, grown(loop, wide), loop, 0.008, frame, "paint")


# -- the biplane ---------------------------------------------------------------------------------------------------------------------
def biplane():
    k = Cabin()
    main, tail = (1.25, -1.36, 0.33), (-4.62, -0.42, 0.12)  # x, z of the axles, radius
    pitch = math.atan2((tail[1] - tail[2]) - (main[1] - main[2]), main[0] - tail[0])
    c, s = math.cos(pitch), math.sin(pitch)
    with k.on((0, 0, main[2] - main[0] * s - main[1] * c), (-s, 0, c), (0, 1, 0)):
        _biplane(k, main, tail)
    return k.done("plane_biplane", hollow=0.6, reach=0.7)


def _biplane(k, main, tail):
    green, cream, orange, tape = "#1d4a3c", "#e9dcb8", "#c8541f", "#d8c99f"
    P = Profile([(-4.95, 0.03, 0.10, 0.16), (-4.2, 0.12, 0.21, 0.11), (-3.0, 0.25, 0.35, 0.05), (-1.8, 0.37, 0.48, 0.01), (-0.6, 0.43, 0.55, 0), (0.6, 0.46, 0.56, 0), (1.6, 0.49, 0.53, 0), (2.15, 0.50, 0.50, 0)], 2.2)
    pits = ((-1.80, -0.92), (-0.12, 0.66))  # the pilot behind, the traveller before
    holes = lambda Q: np.minimum(*[slab_box(Q, (a, -0.31, -0.42), (b, 0.31, 1.6), 0.12) for a, b in pits])
    f = lambda Q: np.maximum(P.field(Q), -holes(Q))
    s = k.solid(f, (-5.05, -0.6, -0.7), (2.25, 0.6, 0.7), 0.030, 0.2)
    flash, s = s.split(prism([(2.3, 0.06), (0.6, 0.02), (-1.6, -0.10), (-5.1, 0.10), (-5.1, 0.18), (-1.6, 0.04), (0.6, 0.20), (2.3, 0.26)], "y", -1, 1))
    lining = lambda Q: (P.field(Q) < -0.02) & (np.abs(Q[:, 1]) < 0.34)
    for piece, col in ((flash, cream), (s, green)):
        k.put(piece, col, "paint", ("#2a2320", "leather"), 0.003, tint=_inner(lining, col, "#2a2320"))
    side = k.thrown(P.field, "side", -0.9, 0)
    top = lambda x, y: float(P.at(x)[2] + P.at(x)[1] * (1 - min(abs(y) / P.at(x)[0], 0.999) ** 2.2) ** (1 / 2.2))
    for a, b in pits:
        rim = resample(k.round_loop([(a, -0.31), (b, -0.31), (b, 0.31), (a, 0.31)], 0.12, 5), 0.06)
        k.tube(np.array([(x, y, top(x, y) + 0.006) for x, y in rim]), 0.026, "#5b3320", "leather", 9, False)
        for d, down in ((0.026, 0.030), (0.034, 0.070)):  # padding under the rim, over the raw edge of the skin
            k.tube(np.array([((a + b) / 2 + (x - (a + b) / 2) * (1 - 2 * d / (b - a)), y * (1 - d / 0.31), top(x, y) - down) for x, y in rim]), 0.030, "#4a2c1c", "leather", 8, False)
        m = (a + b) / 2
        k.pad((m - 0.24, -0.22, -0.34), (m + 0.18, 0.22, -0.20), "#6b3d24", r=0.04, step=0.03)
        k.sitter("crew_flyer", m - 0.02, 0, -0.10)
        k.pad((m - 0.34, -0.22, -0.26), (m - 0.24, 0.22, 0.46), "#6b3d24", r=0.04, step=0.03)
        for y in (-0.13, 0.13):
            k.webbing([(m - 0.235, y, 0.44), (m - 0.225, y, 0.10), (m - 0.10, y * 1.1, -0.175)], color="#cbbd92")
        k.tube([(m + 0.26, 0, -0.42), (m + 0.20, 0, 0.02)], 0.014, STEEL, "steel", 8)
        k.dome((m + 0.198, 0, 0.03), (0.024, 0.024, 0.045), INK, "rubber", 12, 5)
        with k.on((b - 0.035, 0, 0.16), (-1, 0, 0.10)):
            k.plate(k.round_loop([(-0.28, -0.17), (0.28, -0.17), (0.24, 0.16), (-0.24, 0.16)], 0.05, 4), 0.012, "#6a4326", "wood", bevel=0.003)
            for i, (x, y, r, name) in enumerate(((-0.17, 0.04, 0.052, "KM/H"), (-0.045, 0.06, 0.052, "ALT"), (0.08, 0.04, 0.052, "TR/MIN"), (0.19, 0.02, 0.040, "HUILE"), (-0.10, -0.09, 0.034, ""), (0.02, -0.08, 0.034, ""))):
                with k.on((x, y, 0.019), (0, 0, 1), (0, 1, 0)):
                    k.dial(0, 0, r, ("0", "2", "4", "6", "8") if i < 4 else (), name, ticks=24, hand=0.2 + 0.13 * i, lit=False)
        # the windscreen: three panes in a frame of brass
        x = b + 0.09
        base = [(x - 0.24, 0.33), (x, 0.17), (x, -0.17), (x - 0.24, -0.33)]
        low = np.array([(q, y, top(q, y) + 0.004) for q, y in base])
        high = low + np.array([(-0.05, -0.05, 0.17), (-0.07, -0.02, 0.27), (-0.07, 0.02, 0.27), (-0.05, 0.05, 0.17)])
        for i in range(3):
            k.add([low[i], low[i + 1], high[i + 1], high[i]], [(0, 1, 2, 3)], GLASS, "glass")
        k.tube(low, 0.010, "#b08a45", "steel", 7)
        k.tube(high, 0.009, "#b08a45", "steel", 7)
        for p, q in zip(low, high):
            k.tube([p, q], 0.008, "#b08a45", "steel", 7)
    # engine: ring of the firewall, cylinders, the exhaust that gathers behind them, propeller of wood
    k.lathe([(2.13, 0.505), (2.24, 0.515), (2.30, 0.49), (2.31, 0.0)], (0, 0, 0), "#aeb4b8", "steel", "X", 44)
    radial(k, (2.60, 0, 0))
    a = np.linspace(-80, 240, 40)
    k.tube(np.column_stack([np.full(40, 2.39), np.cos(np.radians(a)) * 0.45, np.sin(np.radians(a)) * 0.45]), 0.045, "#7a6353", "steel", 10)
    k.tube(smooth_path([(2.39, 0.10, -0.44), (2.32, 0.34, -0.58), (1.9, 0.42, -0.66), (1.45, 0.44, -0.70)], 5), 0.045, "#7a6353", "steel", 12)
    propeller(k, (3.08, 0, 0), 1.28, 2, color="#8a5428", tip="#c8a13a", spinner="#9aa1a6", turn=68)
    for x in (1.45, 1.80):
        k.tube(P.point(np.full(41, x), np.linspace(0, 360, 41), 0.001), 0.006, "#123127", "paint", 5, False)
    # the wings of cloth
    def side_of():
        up = [(1.62, 0.02, 1.42, 1.50, 0.115), (1.62, -3.9, 1.46, 1.50, 0.11), (1.55, -4.45, 1.466, 1.36, 0.10), (1.38, -4.78, 1.47, 1.02, 0.085), (1.10, -4.95, 1.47, 0.46, 0.07)]
        low = [(0.95, -0.38, -0.40, 1.42, 0.115), (0.95, -3.5, -0.28, 1.42, 0.11), (0.88, -4.05, -0.262, 1.28, 0.10), (0.72, -4.38, -0.25, 0.96, 0.085), (0.46, -4.54, -0.245, 0.44, 0.07)]
        for w, ys in ((up, np.arange(-4.7, -0.1, 0.33)), (low, np.arange(-4.2, -0.5, 0.33))):
            k.wing(w, cream)
            ribs(k, w, ys, tape)
            k.wing([(q[0] + 0.012, q[1], q[2] + 0.004, 0.20, q[4] * q[3] / 0.20 * 0.62) for q in w[:-1]], orange)  # the leading edge
        for w, y0, y1 in ((up, -1.6, -4.3), (low, -1.4, -3.9)):
            slot(k, on_wing(k, w, (y0, 0.985), (y0, 0.76), ((y0 + y1) / 2, 0.76), (y1, 0.76), (y1, 0.97)), "#8f8260", 0.008)
        y = -3.15
        f0, r0, f1, r1 = (0.68, y, -0.25), (-0.12, y, -0.27), (1.35, y, 1.42), (0.52, y, 1.42)
        for p, q in ((f0, f1), (r0, r1), (f0, r1)):
            strut(k, p, q, 0.095, 0.030, green)
        for p, q in (((1.20, -0.37, 0.36), (1.36, -0.62, 1.40)), ((0.30, -0.37, 0.40), (0.52, -0.62, 1.40)), ((1.20, -0.37, 0.36), (0.52, -0.62, 1.40))):
            strut(k, p, q, 0.080, 0.028, green)
        for p, q in (((0.70, -0.45, -0.36), (1.32, y + 0.05, 1.38)), ((0.60, -0.45, -0.36), (0.55, y + 0.05, 1.38)), ((1.33, -0.66, 1.38), (0.70, y + 0.05, -0.23)), ((0.52, -0.66, 1.38), (-0.10, y + 0.05, -0.24)), ((1.30, y, 1.36), (-0.10, y, -0.24))):
            k.line(p, q, 0, 0.0055, "#d9dee1", "steel", 2)
        # tail, its struts, the legs
        plane = [(-3.62, -0.10, 0.20, 1.18, 0.07), (-3.78, -1.15, 0.20, 1.02, 0.065), (-3.98, -1.52, 0.20, 0.68, 0.06), (-4.18, -1.66, 0.20, 0.30, 0.05)]
        k.wing(plane, cream)
        ribs(k, plane, np.arange(-1.45, -0.2, 0.30), tape, 0.004)
        slot(k, [(-4.28, -0.15, 0.225), (-4.28, -1.52, 0.222)], "#8f8260", 0.008)
        k.line((-4.0, -0.95, 0.20), (-4.15, -0.03, 1.02), 0, 0.005, "#d9dee1", "steel", 2)
        k.line((-4.0, -0.95, 0.20), (-4.05, -0.10, -0.10), 0, 0.005, "#d9dee1", "steel", 2)
        k.tube([(1.42, -0.38, -0.36), (1.32, -0.86, -1.06)], [0.105, 0.072], green, "paint", 14)
        k.bar((1.32, -0.86, -1.02), (main[0], -0.90, main[1]), 0.038, "#dfe3e5", "chrome", 12)
        k.bar((main[0], -0.86, main[1]), (main[0], -1.10, main[1]), 0.034, "#8f969b", "steel", 10)
        k.bar((1.38, -0.60, -0.70), (0.45, -0.30, -0.50), 0.022, green, "paint", 8)
        wheel(k, (main[0], -1.03, main[1]), main[2], 0.17, orange)
        k.dome((1.02, -4.90, 1.47), (0.05, 0.04, 0.04), "#ff3b2a", "lamp", 10, 4)
    both(k, side_of)
    k.bar((1.30, -0.80, -1.12), (1.30, 0.80, -1.12), 0.022, green, "paint", 8)
    k.rows([np.column_stack([np.full(12, x), y * np.ones(12) + np.cos(np.linspace(0, TAU, 12, endpoint=False)) * w, 1.515 + np.sin(np.linspace(0, TAU, 12, endpoint=False)) * h]) for y, x, w, h in ((0, 1.3, 0.2, 0.02), (0, 1.1, 0.34, 0.06), (0, 0.7, 0.34, 0.06), (0, 0.4, 0.2, 0.02))], green)  # the tank in the middle of the upper wing
    fin = [(-3.62, 0, 0.22, 1.22, 0.075), (-3.85, 0, 0.62, 1.15, 0.075), (-4.10, 0, 1.00, 0.95, 0.07), (-4.34, 0, 1.25, 0.60, 0.06), (-4.52, 0, 1.33, 0.26, 0.05)]
    k.wing(fin, orange, upright=True)
    for y in (-0.038, 0.038):
        slot(k, [(-4.28, y, 0.30), (-4.30, y * 0.8, 1.14)], "#7a3010", 0.008)
    k.tube([(-4.35, 0, -0.02), (-4.52, 0, -0.22), (tail[0], 0, tail[1] + 0.16)], 0.028, "#8f969b", "steel", 10)
    for y in (-0.05, 0.05):
        k.bar((tail[0], y, tail[1] + 0.17), (tail[0], y, tail[1]), 0.013, "#8f969b", "steel", 8)
    wheel(k, (tail[0], 0, tail[1]), tail[2], 0.07)
    for fl in (False, True):
        k.decal(side, "ALLEGRO", -3.05, 0.17, 0.15, cream, flip=fl, off=0.006)
        k.decal(side, "ML-34", 1.0, -0.20, 0.20, cream, flip=fl, off=0.006)


def _inner(inside, skin, lining):
    from real_kit import srgb
    a, b = np.array(srgb(skin)), np.array(srgb(lining))
    return lambda P, N: np.where(inside(P)[:, None], b, a)


# -- the glider ------------------------------------------------------------------------------------------------------------------------
def glider():
    k = Cabin()
    with k.on((0, 0, 0.72), (0, 0, 1), (0, 1, 0)):
        _glider(k)
    return k.done("plane_glider", hollow=0.6, reach=0.6)


def _glider(k):
    red, grey = "#c5281f", "#8f979c"
    P = Profile([(-5.1, 0.08, 0.13, 0.33), (-4.2, 0.10, 0.15, 0.30), (-2.6, 0.13, 0.17, 0.22), (-1.0, 0.21, 0.27, 0.12), (0.2, 0.33, 0.44, 0.03), (1.2, 0.37, 0.50, 0.0), (2.1, 0.35, 0.45, -0.04), (2.8, 0.265, 0.31, -0.10), (3.2, 0.145, 0.16, -0.14), (3.38, 0.06, 0.065, -0.155), (3.42, 0.01, 0.01, -0.16)])
    a, b = 0.22, 2.74
    sill = lambda x: np.interp(x, [a, 1.3, b], [0.14, 0.10, 0.03])
    room = lambda Q: slab_box(Q, (-0.15, -0.5, -0.40), (2.95, 0.5, 0.9), 0.05)
    F = lambda Q: np.maximum(P.field(Q), -smax(P.field(Q) + 0.05, room(Q), 0.03))
    s = k.solid(F, (-5.2, -0.45, -0.6), (3.5, 0.45, 0.6), 0.030, 0.4).cut(prism([(a, sill(a)), (1.3, sill(1.3)), (b, sill(b)), (b, 0.9), (a, 0.9)], "y", -1, 1))
    nose, s = s.split(prism([(3.02, -0.9), (4, -0.9), (4, 0.9), (2.86, 0.9)], "y", -1, 1))
    dark = lambda Q: P.field(Q) < -0.02
    k.put(nose, red, "paint", ("#cfd3d4", "paint"), 0.003, tint=_inner(dark, red, "#8c9092"))
    k.put(s, "#f0f0ec", "paint", ("#cfd3d4", "paint"), 0.003, tint=_inner(dark, "#f0f0ec", "#8c9092"))
    side = k.thrown(P.field, "side", -0.6, 0)
    # one long canopy: the skin of the body itself, in glass, over a frame
    def arc(x, n=27, off=0.0):
        w, h, c = P.at(x)
        t = math.degrees(math.asin(np.clip((sill(x) - c) / h, -1, 1)))
        return P.point(np.full(n, x), np.linspace(t, 180 - t, n), off)
    xs = np.linspace(a, b, 34)
    k.rows([arc(x, off=-0.004) for x in xs], "#cddbe0", "glass", closed=False)
    for x, r in ((a, 0.020), (1.42, 0.016), (b, 0.018)):
        k.tube(arc(x, off=-0.012), r, "#24282b", "paint", 8)
    for i in (0, -1):
        k.tube(np.array([arc(x, off=-0.012)[i] for x in xs]), 0.018, "#24282b", "paint", 8)
    k.box((0.24, 0, 0.12), (0.03, 0.56, 0.52), "#8c9092", "cloth", 0.0)
    for x in (0.62, 1.86):  # two seats that lie back, two boards, two sticks
        k.pad((x - 0.10, -0.21, -0.38), (x + 0.36, 0.21, -0.28), "#5c666c", "cloth", r=0.04, step=0.03)
        k.sitter("crew_soarer", x + 0.10, 0, -0.28)
        with k.on((x - 0.22, 0, -0.02), (0.90, 0, 0.44), (0, 1, 0)):
            k.pad((-0.36, -0.20, -0.05), (0.32, 0.20, 0.05), "#5c666c", "cloth", r=0.04, step=0.03)
        for y in (-0.12, 0.12):
            k.webbing([(x - 0.27, y, 0.26), (x - 0.10, y, -0.10), (x + 0.02, y * 0.9, -0.26)], color="#2b4a7a")
        k.tube([(x + 0.52, 0, -0.42), (x + 0.44, 0, -0.10)], 0.012, STEEL, "steel", 8)
        k.dome((x + 0.438, 0, -0.09), (0.02, 0.02, 0.045), INK, "rubber", 12, 5)
        top = 0.10 if x > 1 else 0.13
        with k.on((x + 0.74, 0, top - 0.10), (-1, 0, 0.30)):
            k.plate(k.round_loop([(-0.12, -0.20), (0.12, -0.20), (0.16, 0.13), (-0.16, 0.13)], 0.05, 4), 0.03, "#1f2225", "rubber", bevel=0.005)
            for i, (u, v, r) in enumerate(((-0.075, 0.06, 0.042), (0.075, 0.06, 0.042), (0, -0.04, 0.040), (0, -0.135, 0.028))):
                with k.on((u, v, 0.028), (0, 0, 1), (0, 1, 0)):
                    k.dial(0, 0, r, (), "", ticks=24, hand=0.25 + 0.16 * i, lit=False)
    def wing():
        secs = [(0.64, -0.22, 0.17, 0.96, 0.15), (0.56, -4.2, 0.33, 0.84, 0.145), (0.34, -7.2, 0.48, 0.57, 0.135), (0.14, -8.45, 0.56, 0.36, 0.12)]
        k.wing(secs, "#f0f0ec")
        k.wing([(0.14, -8.45, 0.56, 0.36, 0.12), (0.02, -8.58, 0.66, 0.30, 0.11), (-0.10, -8.64, 0.98, 0.17, 0.10)], red)
        slot(k, on_wing(k, secs, (-4.3, 0.98), (-4.3, 0.78), (-7.2, 0.78), (-8.1, 0.78), (-8.1, 0.96)), grey, 0.005)
        slot(k, on_wing(k, secs, (-2.6, 0.50), (-3.9, 0.50), (-3.9, 0.58), (-2.6, 0.58), (-2.6, 0.50)), grey, 0.005)
        k.wing([(-4.62, 0.01, 1.60, 0.62, 0.09), (-4.72, -1.1, 1.61, 0.46, 0.09), (-4.84, -1.52, 1.615, 0.26, 0.08)], "#f0f0ec")
        slot(k, [(-5.06, -0.05, 1.622), (-5.06, -1.42, 1.624)], grey, 0.005)
        k.box((0.35, -0.115, -0.47), (0.42, 0.012, 0.20), "#e3e3de", "paint", 0.004)
    both(k, wing)
    k.wing([(-4.05, 0, 0.36, 1.18, 0.12), (-4.32, 0, 1.0, 0.98, 0.12), (-4.60, 0, 1.60, 0.74, 0.11)], "#f0f0ec", upright=True)
    for y, sg in ((-0.062, 1), (0.062, -1)):
        slot(k, [(-4.92, y * 0.6, 0.42), (-5.10, y * 0.45, 1.52)], grey, 0.006)
        for i in range(3):
            k.box((-4.72 - i * 0.03, y * 0.93, 0.82 + i * 0.16), (0.56 - 0.05 * i, 0.012, 0.05), red, "paint", 0.0)
    k.dome((-4.78, 0, 1.64), (0.30, 0.05, 0.045), "#f0f0ec", "paint", 16, 6)
    wheel(k, (0.35, 0, -0.52), 0.20, 0.13)
    wheel(k, (2.45, 0, -0.43), 0.10, 0.07)
    wheel(k, (-4.85, 0, 0.13), 0.08, 0.05)
    k.tube([(3.38, 0, -0.155), (3.62, 0, -0.155)], 0.006, STEEL, "steel", 6)
    for fl in (False, True):
        k.decal(side, "ML-8", -2.6, 0.13, 0.17, red, flip=fl, off=0.005)
        k.decal(side, "LEGGIERO", 1.45, -0.20, 0.10, red, flip=fl, off=0.005)


# -- the business jet --------------------------------------------------------------------------------------------------------------------
def nose(k, Q, x0, floor, end, clear, panes, screens, color, strips, step, thick, keep=0.3, inside=("#8f8a80", "cloth")):
    """The fore part of a body, hollow, with its true windows: from x0 to the nose, the hole from `floor` up and on to `end`, the windscreen cleared from `clear`. `strips`: the colours
    under the angle that ends each of them, as `paint` gives them to the rest of the body."""
    field = lambda P: np.maximum(Q.field(P), x0 - P[:, 0])
    w, h, c = Q.at(x0)
    xs = np.linspace(x0 - 0.05, Q.hi + 0.05, 60)
    def height(t):  # where the angle t meets the body, seen from the side
        a = math.radians(t)
        r = (abs(math.cos(a)) ** Q.power + abs(math.sin(a)) ** Q.power) ** (-1 / Q.power)
        return [(x, float(Q.at(x)[2] + Q.at(x)[1] * math.sin(a) * r)) for x in xs]
    bands, under = [], [(xs[-1], float(c) - 9), (xs[0], float(c) - 9)]
    for col, t in strips:
        line = height(t)
        bands.append((line + under, col))
        under = line[::-1]
    room = lambda P: slab_box(P, (x0 + 0.06, -float(w), floor), (end, float(w), 99), 0.05)
    side, front = cabin_shell(k, field, (x0 - 0.1, -float(w) - 0.1, float(c - h) - 0.4), (Q.hi + 0.1, float(w) + 0.1, float(c + h) + 0.1), room, panes, screens, color, step, bands, inside=inside, thick=thick, keep=keep, through=clear)
    return field


def jet():
    k = Deck()
    navy, gold, pearl, z = "#1c2f4f", "#b9904a", "#efeeea", 1.75
    P = Profile([(-8.1, 0.05, 0.08, 0.60), (-7.4, 0.24, 0.28, 0.50), (-5.8, 0.60, 0.64, 0.27), (-3.8, 0.89, 0.91, 0.08), (-2.0, 0.96, 0.98, 0), (4.2, 0.96, 0.98, 0), (5.3, 0.91, 0.94, -0.04), (6.2, 0.77, 0.78, -0.16), (7.0, 0.60, 0.59, -0.29), (7.7, 0.41, 0.39, -0.41), (8.15, 0.24, 0.23, -0.48), (8.36, 0.11, 0.11, -0.51), (8.42, 0.01, 0.01, -0.52)])
    Q = Profile([(x, w, h, c + z) for x, w, h, c in zip(P.f[0].x, *[f(P.f[0].x) for f in P.f])])
    def paint(m):
        w, h, c = Q.at(m[0])
        t = math.degrees(math.atan2((m[2] - c) / h, abs(m[1]) / w))
        return navy if t < -26 else gold if t < -20 else pearl
    st = Q.stations(110, 0.3)
    side = fuselage(k, [*st[st[:, 0] < 4.55], [4.6, *Q.at(4.6)]], paint, 60)
    def flanks():
        for x in np.arange(-1.7, 3.0, 0.80):
            port(k, side, oval(x, z + 0.40, 0.165, 0.225), "#d6dadc", 0.035)
    both(k, flanks)
    # the cockpit, from the wall of the saloon to the foot of the windscreen: true panes, two seats, lit displays
    up = lambda loop: [(a, z + b) for a, b in loop]
    body = nose(k, Q, 4.6, z - 0.62, 6.75, 6.0, [up([(5.12, 0.36), (5.72, 0.32), (5.56, 0.74), (5.16, 0.79)]), up([(5.79, 0.31), (6.22, 0.27), (5.92, 0.57), (5.65, 0.69)])],
                [up([(-0.50, 0.40), (-0.035, 0.42), (-0.035, 0.77), (-0.36, 0.72)]), up([(0.035, 0.42), (0.50, 0.40), (0.36, 0.72), (0.035, 0.77)])], pearl, [(navy, -26), (gold, -20)], 0.030, 0.05)
    k.box((5.6, 0, z - 0.61), (2.0, 1.10, 0.03), "#4a4642", "cloth", 0.004)
    k.flight_deck(5.02, z - 0.20, z - 0.61, 0.36, 0.60, body, True, 2, "#8a6a48", "#efe4cc", "#33373c", "ML-717", z + 0.80, 1.76)
    side = k.thrown(Q.field, "side", -1.1, 0)
    door = resample(k.round_loop(rect(3.72, 4.42, z - 0.62, z + 0.80), 0.14, 5), 0.12)
    k.rim(side, door, grown(door, -0.018), 0.005, "#7f878c", "paint")
    k.box((3.86, -0.975, z + 0.02), (0.16, 0.03, 0.03), "#e2e5e7", "steel", 0.008)
    for x in (-3.2, 5.0, 6.75):
        k.tube(Q.point(np.full(49, x), np.linspace(0, 360, 49), 0.0), 0.005, "#a9adae", "paint", 5, False)
    def wing():
        secs = [(2.05, -0.55, z - 0.72, 3.5, 0.12), (0.55, -2.7, z - 0.56, 2.45, 0.115), (-2.35, -7.7, z - 0.17, 1.02, 0.10)]
        k.wing(secs, "#d9dcdc")
        k.wing([(a, b, c, 0.16 + 0.02 * d, e * d / (0.16 + 0.02 * d) * 0.42) for a, b, c, d, e in secs[1:]], "#eef1f2", "chrome")
        k.wing([(-2.35, -7.7, z - 0.17, 1.02, 0.10), (-2.75, -8.12, z + 0.06, 0.88, 0.09), (-3.55, -8.42, z + 1.18, 0.40, 0.08)], navy)
        slot(k, on_wing(k, secs, (-1.2, 0.98), (-1.2, 0.78), (-2.7, 0.76), (-4.6, 0.76), (-4.6, 0.97)), "#8f979c", 0.010)
        slot(k, on_wing(k, secs, (-4.7, 0.97), (-4.7, 0.76), (-7.4, 0.76), (-7.4, 0.95)), "#8f979c", 0.010)
        k.box((-2.66, -7.98, z - 0.02), (0.14, 0.07, 0.07), "#ff3b2a", "lamp", 0.02)
        turbofan(k, -4.15, -1.62, z + 0.50, 0.55, pearl)
        k.lathe([(-1.05, 0.527), (-0.92, 0.545)], (-4.15, -1.62, z + 0.50), gold, "paint", "X", 40)
        k.wing([(-3.75, -0.62, z + 0.44, 2.0, 0.10), (-3.80, -1.18, z + 0.50, 1.7, 0.09)], pearl)
        k.wing([(-7.35, 0.02, z + 3.06, 1.75, 0.09), (-8.35, -3.1, z + 3.10, 0.80, 0.08)], pearl)
        slot(k, [(-8.62, -0.15, z + 3.10), (-8.95, -2.95, z + 3.125)], "#8f979c", 0.008)
        k.dome((1.95, -1.05, z - 0.70), (0.07, 0.10, 0.06), "#fff0cc", "lamp", 12, 4, (1, 0, 0))
    both(k, wing)
    k.rows([np.column_stack([np.full(24, x), np.cos(np.linspace(0, TAU, 24, endpoint=False)) * w, z - 0.74 + np.sin(np.linspace(0, TAU, 24, endpoint=False)) * h]) for x, w, h in ((-3.4, 0.05, 0.05), (-2.2, 0.62, 0.26), (0, 0.86, 0.36), (1.9, 0.72, 0.30), (3.1, 0.05, 0.05))], navy)
    k.wing([(-4.9, 0, z + 0.72, 3.5, 0.09), (-6.55, 0, z + 2.0, 2.55, 0.10), (-7.55, 0, z + 3.12, 1.85, 0.10)], navy, upright=True)
    k.wing([(-3.3, 0, z + 0.86, 2.6, 0.03), (-5.4, 0, z + 1.30, 0.8, 0.05)], navy, upright=True)
    for sg in (-1, 1):
        for i in range(3):
            k.box((-7.55 - i * 0.24, sg * 0.125, z + 1.55 + i * 0.30), (1.25 - i * 0.16, 0.03, 0.12), gold, "paint", 0.008, ("Y", -24))
    k.dome((-7.6, 0, z + 3.16), (0.95, 0.11, 0.09), pearl, "paint", 24, 7)
    for x, q in ((1.4, 0.99), (-0.8, 0.99), (3.6, 0.99)):
        k.box((x, 0, z + q + 0.08), (0.28, 0.02, 0.20), "#d6dadc", "paint", 0.006)
    k.dome((0.3, 0, z + 0.97), (0.07, 0.07, 0.07), "#ff3b2a", "lamp", 12, 4)
    for fl in (False, True):
        k.decal(side, "ML-717", -5.6, z + 0.26, 0.24, navy, flip=fl, off=0.008)
        k.decal(side, "PRESTO", 0.65, z - 0.06, 0.20, navy, flip=fl, off=0.008)
    return k.done("plane_jet", reach=1.1)


# -- the freighter ------------------------------------------------------------------------------------------------------------------------
def cargo():
    k = Deck()
    white, belly, orange, black, z = "#e9e9e4", "#aab0b3", "#d9681d", "#1a1c1f", 2.75
    st = [(-15.2, 0.12, 0.18, 2.55), (-14.2, 0.42, 0.45, 2.36), (-12.5, 0.88, 0.90, 1.92), (-10, 1.42, 1.44, 1.12), (-7.5, 1.84, 1.84, 0.46), (-5, 2.04, 2.05, 0.08), (-3, 2.08, 2.10, 0), (9.0, 2.08, 2.10, 0), (10.6, 2.0, 2.03, -0.05), (11.9, 1.70, 1.70, -0.33), (12.9, 1.36, 1.32, -0.66), (13.7, 0.98, 0.94, -0.90), (14.3, 0.58, 0.55, -1.03), (14.6, 0.25, 0.24, -1.08), (14.68, 0.02, 0.02, -1.09)]
    Q = Profile([(x, w, h, c + z) for x, w, h, c in st], 2.25)
    def paint(m):
        if m[0] > 13.15:
            return black
        w, h, c = Q.at(m[0])
        t = math.degrees(math.atan2((m[2] - c) / h, abs(m[1]) / w))
        return belly if t < -18 else orange if t < -10 else white
    st_ = Q.stations(130, 0.2)
    side = fuselage(k, [*st_[st_[:, 0] < 8.95], [9.0, *Q.at(9.0)]], paint, 72, 2.25)
    frame = "#7f878c"
    # the flight deck high in the nose: a greenhouse of eight panes in front, three on each side
    up = lambda loop: [(a, z + b) for a, b in loop]
    half = [up([(-0.62, 0.62), (-0.05, 0.66), (-0.05, 1.18), (-0.56, 1.13)]), up([(-1.24, 0.56), (-0.70, 0.62), (-0.63, 1.11), (-1.02, 1.00)]), up([(-0.56, 1.21), (-0.05, 1.26), (-0.05, 1.56), (-0.48, 1.50)])]
    body = nose(k, Q, 9.0, z - 0.42, 12.55, 11.6, [up([(10.05, 0.62), (10.72, 0.58), (10.66, 1.18), (10.05, 1.26)]), up([(10.80, 0.58), (11.40, 0.52), (11.14, 0.98), (10.76, 1.16)]), up([(10.35, 0.02), (10.95, -0.02), (10.92, 0.40), (10.35, 0.46)])],
                half + [[(-a, b) for a, b in loop[::-1]] for loop in half], white, [(belly, -18), (orange, -10)], 0.055, 0.09)
    k.lid(Q.point(np.full(60, 9.005), np.linspace(0, 360, 60, endpoint=False), -0.02), "#6f7678", "paint", (1, 0, 0))
    k.box((10.6, 0, z - 0.41), (3.2, 3.0, 0.04), "#3a3f43", "rubber", 0.004)
    k.flight_deck(10.55, z + 0.17, z - 0.40, 0.56, 0.86, body, True, 4, "#4a5a52", "#8f9a86", "#4d5a55", "ML-C40", z + 1.50, 2.03)
    k.armchair(9.62, 0.95, z + 0.12, 0.46, "#4a5a52", "#8f9a86", 10, head=True, belt=True, high=0.5, step=0.02, keep=0.14)  # the engineer, the bunk of the crew
    k.sitter("crew_log", 9.62, 0.95, z + 0.12)
    k.box((9.62, 0.95, z - 0.20), (0.3, 0.3, 0.36), "#24272c", "paint", 0.01)
    k.pad((9.12, -1.55, z + 0.02), (9.62, -0.35, z + 0.16), "#6b705e", "cloth", 0.04, 0.03, 0.3)
    k.box((9.37, -0.95, z - 0.20), (0.46, 1.16, 0.42), "#5d6469", "paint", 0.01)
    side = k.thrown(Q.field, "side", -2.3, 0)
    def flanks():
        for x in (-2.4, 2.4, 5.2, 8.0):
            port(k, side, oval(x, z + 0.06, 0.17, 0.17), frame, 0.045)
        for x0, x1, lo, hi in ((7.95, 8.75, -1.25, 0.55), (-5.0, -4.1, -1.05, 0.85)):
            loop = resample(k.round_loop(rect(x0, x1, z + lo, z + hi), 0.14, 4), 0.2)
            k.rim(side, loop, grown(loop, -0.03), 0.006, frame, "paint")
    both(k, flanks)
    for x in (-8.6, -6.2, -3.4, -0.6, 1.4, 3.8, 6.6, 9.6, 12.1, 13.15):
        k.tube(Q.point(np.full(65, x), np.linspace(0, 360, 65), 0.0), 0.008, "#9ba1a4", "paint", 5, False)
    for y0 in (238, 302):  # the ramp under the tail
        xs = np.linspace(-12.2, -4.9, 30)
        k.tube(np.vstack([Q.point(np.array([x]), y0, 0.004) for x in xs]), 0.018, "#5d6469", "rubber", 6)
    for x in (-12.2, -9.2, -4.9):
        k.tube(Q.point(np.full(17, x), np.linspace(238, 302, 17), 0.004), 0.018, "#5d6469", "rubber", 6)
    ring = np.linspace(0, TAU, 28, endpoint=False)
    def body(rows, color, y=0.0, zc=0.0):
        p = Profile(rows)
        k.rows([np.column_stack([np.full(28, x), y + np.cos(ring) * w, zc + c + np.sin(ring) * h]) for x, w, h, c in p.stations(26, 0.4)], color)
    body([(-4.2, 0.02, 0.02, 0.1), (-3.0, 1.1, 0.28, 0), (-0.8, 1.7, 0.52, -0.02), (2.6, 1.7, 0.54, 0), (4.4, 1.2, 0.36, -0.05), (5.6, 0.02, 0.02, -0.2)], white, 0, z + 2.0)
    def wing():
        body([(-4.6, 0.02, 0.05, 0.1), (-3.6, 0.42, 0.52, 0.02), (-1.5, 0.62, 0.76, 0), (2.8, 0.62, 0.76, 0), (4.2, 0.42, 0.55, 0.02), (5.0, 0.02, 0.05, 0.1)], belly, -2.02, z - 1.30)  # the wheels are folded in there
        secs = [(3.70, -0.2, z + 2.12, 4.9, 0.165), (3.65, -6.0, z + 2.18, 4.4, 0.16), (1.95, -19.6, z + 2.62, 2.2, 0.12), (1.55, -20.15, z + 2.64, 1.45, 0.10), (1.05, -20.32, z + 2.645, 0.6, 0.08)]
        k.wing(secs, "#c6cacb")
        k.wing([(3.68, -2.2, z + 2.14, 0.34, 1.25), (3.66, -6.0, z + 2.18, 0.32, 1.22), (1.97, -19.5, z + 2.62, 0.18, 0.90)], "#2b2e31", "rubber")
        slot(k, on_wing(k, secs, (-2.3, 0.98), (-2.3, 0.76), (-6.0, 0.76), (-12.6, 0.76), (-12.6, 0.98)), frame, 0.018)
        slot(k, on_wing(k, secs, (-12.8, 0.98), (-12.8, 0.76), (-19.3, 0.76), (-19.3, 0.97)), frame, 0.018)
        for y, up, xo in ((-5.0, 1.62, 3.0), (-10.1, 1.86, 2.45)):  # xo: the cowls stand well before the wing
            body([(xo + a, b, c, d) for a, b, c, d in ((-3.4, 0.03, 0.05, 0.10), (-1.6, 0.36, 0.40, 0.02), (0.6, 0.54, 0.64, 0), (2.2, 0.55, 0.64, 0), (3.0, 0.47, 0.51, 0.04), (3.22, 0.41, 0.43, 0.06))], white, y, z + up)
            cz = z + up + 0.06
            nose = xo + 3.20
            k.lathe([(nose - 0.02, 0.41), (nose + 0.03, 0.40), (nose + 0.05, 0.30), (nose + 0.05, 0.0)], (0, y, cz), "#3a3f43", "steel", "X", 32)
            body([(nose - 1.6, 0.02, 0.02, -0.52), (nose - 1.0, 0.24, 0.17, -0.58), (nose - 0.2, 0.30, 0.19, -0.60), (nose + 0.04, 0.27, 0.16, -0.60)], white, y, cz)
            k.lid(np.column_stack([np.full(28, nose + 0.046), y + np.cos(ring) * 0.24, cz - 0.60 + np.sin(ring) * 0.135]), "#101214", "plain", (1, 0, 0))
            propeller(k, (nose + 0.06, y, cz), 2.05, 6, color="#4a4f54", tip="#e2b23a", spinner="#d3d7d9", turn=14 + 9 * (y < -6))
            k.tube([(xo + 0.6, y - 0.34, cz - 0.42), (xo - 0.6, y - 0.44, cz - 0.56)], 0.17, "#6b6259", "steel", 16)
            k.lathe([(-0.61, 0.15), (-0.2, 0.14)], (xo, y - 0.44, cz - 0.56), "#14110f", "plain", "X", 16, inside=True)
            slot(k, [(xo + 2.4, y - 0.55, cz - 0.05), (xo + 0.4, y - 0.535, cz - 0.05)], frame, 0.008)
        k.box((1.15, -20.30, z + 2.65), (0.22, 0.10, 0.10), "#ff3b2a", "lamp", 0.03)
        k.wing([(-11.0, -0.3, z + 2.62, 3.9, 0.11), (-12.35, -7.6, z + 2.78, 1.9, 0.10), (-12.75, -8.0, z + 2.79, 1.2, 0.08)], white)
        slot(k, [(-13.75, -0.7, z + 2.79), (-13.62, -7.5, z + 2.87)], frame, 0.014)
        k.dome((3.45, -3.2, z + 2.02), (0.10, 0.22, 0.12), "#fff0cc", "lamp", 14, 5, (1, 0, 0))
    both(k, wing)
    k.wing([(-7.4, 0, z + 1.92, 7.6, 0.05), (-9.7, 0, z + 3.3, 5.35, 0.10), (-12.9, 0, z + 8.6, 2.75, 0.10), (-13.4, 0, z + 9.0, 1.9, 0.09)], orange, upright=True)
    for sg in (-1, 1):
        slot(k, [(-13.75, sg * 0.13, z + 3.2), (-14.75, sg * 0.075, z + 8.5)], "#8a3d0d", 0.016)
        for i in range(3):
            k.box((-12.05 - i * 0.50, sg * 0.262, z + 4.7 + i * 0.78), (2.5 - i * 0.35, 0.05, 0.34), white, "paint", 0.02, ("Y", -22))
    k.box((-15.2, 0, z + 2.62), (0.14, 0.12, 0.12), "#fff0cc", "lamp", 0.03)
    for x in (7.5, 4.9, -5.6):
        k.box((x, 0, z + 2.26), (0.5, 0.03, 0.34), "#d6dadc", "paint", 0.01)
    k.dome((6.3, 0, z + 2.09), (0.13, 0.13, 0.12), "#ff3b2a", "lamp", 12, 5)
    for fl in (False, True):
        k.decal(side, "OCTAVE CARGO", 3.8, z + 0.82, 0.74, "#33383c", flip=fl, off=0.014)
        k.decal(side, "ML-C40", -8.6, z + 1.05, 0.42, "#33383c", flip=fl, off=0.014)
    return k.done("plane_cargo", reach=1.8)


def car(k, x0, x1, w, z0, z1, color, panes, screens, glass, floor, ceil, step=0.05, belly=None, keep=0.62, inside=("#d8d2c2", "paint"), hold=None, clear=0.75):
    """The cabin under an airship: rounded walls, windows cut through them, a hollow from `floor` to `ceil` (under the envelope, which would hang in it).
    `panes` [(from, to)...] along x, `screens` along y, `glass` = (low, high). `keep=1` if the shade runs down in streaks under the panes.
    `hold`: behind this x the car is a closed volume, drawn with a coarser mesh."""
    mx, hx, mz, hz = (x0 + x1) / 2, (x1 - x0) / 2, (z0 + z1) / 2, (z1 - z0) / 2
    round_ = min(0.35 * hz, 0.8)
    def field(P):
        u, v = np.abs((P[:, 0] - mx) / hx), np.abs(P[:, 1] / w)
        q = np.maximum((u**6 + v**3.2) ** 0.25, 0.05)
        slope = np.hypot(1.5 * u**5 / hx, 0.8 * v**2.2 / w) / q**3  # true metres at the nose too, or its wall would be a tunnel
        return smax((q - 1) / np.maximum(slope, 0.4 * min(1.5 / hx, 0.8 / w)), np.abs(P[:, 2] - mz) - hz, round_)
    room = lambda P: slab_box(P, (x0, -w, floor), (x1, w, ceil), 0.05)
    bands = [([(x0 - 1, z0 - 1), (x1 + 1, z0 - 1), (x1 + 1, z0 + (z1 - z0) * 0.16), (x0 - 1, z0 + (z1 - z0) * 0.16)], belly)] if belly else []
    lo, hi = glass
    r = lambda a, b: [(a, lo), (b, lo), (b, hi), (a, hi)]
    whole, back = field, x0
    if hold is not None:
        s = k.solid(lambda P: np.maximum(whole(P), P[:, 0] - hold), (x0 - 0.3, -w - 0.3, z0 - 0.3), (hold + 0.3, w + 0.3, z1 + 0.3), 0.24, 0.45)
        k.put(s, color, "paint", (color, "paint"), 0.003)
        field, back = (lambda P: np.maximum(whole(P), hold - P[:, 0])), hold
        room = lambda P: slab_box(P, (hold + 0.1, -w, floor), (x1, w, ceil), 0.05)
    side, _ = cabin_shell(k, field, (back - 0.3, -w - 0.3, z0 - 0.3), (x1 + 0.3, w + 0.3, z1 + 0.3), room, [r(a, b) for a, b in panes], [r(a, b) for a, b in screens], color, step, bands, inside=inside, thick=max(0.07, step * 1.7), keep=keep, through=x1 - clear)
    whole.thick = max(0.07, step * 1.7)
    return side, whole


def lining(k, field, xs, floor, lo, wood="#7a4a28", rail="#5b2f17", carpet="#3b2f2a", ceil=0.0, sky="#e6e0d0"):
    """What makes a car a room: carpet, panels of wood under the windows between the `xs`, a rail over them, a ceiling of panels under `ceil`."""
    ys = np.linspace(0.02, 5.0, 240)
    wide = lambda x, z, d: ys[max(int((field(np.column_stack([np.full(240, x), ys, np.full(240, z)])) < d).sum()) - 1, 0)]
    t = field.thick
    half = [(x, wide(x, floor + 0.05, 0.02 - t)) for x in np.linspace(xs[0], xs[-1], 24)]
    k.flat(np.array([(x, -y) for x, y in half] + [(x, y) for x, y in half[::-1]]), carpet, "cloth", floor + 0.008)
    def flank():
        for a, b in zip(xs, xs[1:-1] if ceil else xs[1:]):  # the last pair is the nose: only the ceiling goes there
            y = -min(wide(a + 0.02, floor + 0.3, 0.01 - t), wide(b - 0.02, floor + 0.3, 0.01 - t))
            h = lo - floor - 0.10
            k.box(((a + b) / 2, y, floor + 0.04 + h / 2), (b - a - 0.04, 0.03, h), wood, "wood", 0.006, vary=0.08)
            k.box(((a + b) / 2, y + 0.019, floor + 0.04 + h / 2), (b - a - 0.20, 0.012, h - 0.14), "#8f5a32" if wood == "#7a4a28" else "#c6cac9", "wood" if wood == "#7a4a28" else "paint", 0.005, vary=0.08)
            k.box(((a + b) / 2, y + 0.02, lo - 0.045), (b - a, 0.09, 0.03), rail, "wood", 0.008)
    both(k, flank)
    for a, b in zip(xs, xs[1:]) if ceil else ():
        y = min(wide(a + 0.02, ceil - 0.03, 0.02 - t), wide(b - 0.02, ceil - 0.03, 0.02 - t))
        for s in (-1, 1):
            k.box(((a + b) / 2, s * y / 2, ceil - 0.012), (b - a - 0.012, y - 0.012, 0.022), sky, "paint", 0.003, vary=0.03)


def bulwark(k, field, x0, seat_at, floor, lo, hi, ceil, post=None, wood="#6b3d20", panel="#8f5a32", trim="#4a2413", frieze="#d9cdb2", cloth="#7a2f28", metal=False, chart=None, side=None, fronts=(), carpet="#3b2f2a"):
    """The walls beside those who steer: from x0 round the nose of the car, panels under the glass with their battens, skirting and rail, a frieze over it with its
    cornice; at the elbow a desk of small instruments; clock, lamp, curtain, hand rail, speaking tube, binoculars, extinguisher.
    `seat_at`: (x, y, z) of a pilot's cushion; `post`: x of the post behind the side window; `chart`: (angle, wide, high) of a framed drawing between the last side window and the first ahead, for want of windows at that angle; `side`: (from, to) of the last side window along x,
    `fronts`: [(y0, y1)] of the windows ahead: they get their frames, and the speaking tube stands before the first."""
    t = field.thick
    mat = "paint" if metal else "wood"
    def wall(a, z, d):  # the inner face of the wall at the angle a (90: abeam, 0: ahead), d metres before it
        c, lo_, hi_ = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]), 0.0, 12.0
        for _ in range(26):
            m = (lo_ + hi_) / 2
            inside = field(np.array([[x0, 0, z]]) + c * m)[0] < -t - d
            lo_, hi_ = (m, hi_) if inside else (lo_, m)
        return np.array([x0, 0, z]) + c * lo_
    def abeam(x, z, d):  # the same at a given x
        ys = np.linspace(0.05, 6, 500)
        ok = field(np.column_stack([np.full(500, x), ys, np.full(500, z)])) < -t - d
        return np.array([x, ys[max(int(ok.sum()) - 1, 0)], z])
    def turned(p):  # into the room
        e = 0.004
        g = np.array([field(np.array([p + np.eye(3)[i] * e]))[0] - field(np.array([p - np.eye(3)[i] * e]))[0] for i in (0, 1)])
        return -np.array([g[0], g[1], 0]) / np.linalg.norm(g)
    fine = np.concatenate([np.linspace(90, 30, 26), np.linspace(26, 0, 14)])
    X, Y, Z = seat_at
    def sheet(zs, d, color, matter, s):
        rows = np.array([[wall(a, z, d) * (1, s, 1) for a in fine] for z in zs])
        n, m = len(zs), len(fine)
        f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
        k.add(rows.reshape(-1, 3), f if s > 0 else [q[::-1] for q in f], color, matter)
    line = lambda z, d, s: np.array([wall(a, z, d) * (1, s, 1) for a in fine])
    foot = [wall(a, floor + 0.05, -0.05) for a in fine]
    k.flat(np.array([(p[0], -p[1]) for p in foot] + [(p[0], p[1]) for p in foot[-2::-1]]), carpet, "cloth", floor + 0.010)
    for s in (-1, 1):
        sheet(np.linspace(floor + 0.02, lo - 0.05, 6), 0.012, wood, mat, s)
        k.tube(line(floor + 0.05, 0.016, s), 0.024, trim, mat, 6)
        k.tube(line(lo - 0.055, 0.026, s), 0.026, trim, mat, 8)
        if ceil - hi > 0.15:
            sheet(np.linspace(hi + 0.05, ceil - 0.02, 4), 0.010, frieze, "cloth" if not metal else "paint", s)
            k.tube(line(hi + 0.055, 0.014, s), 0.014, trim, mat, 7)
            k.tube(line(ceil - 0.035, 0.022, s), 0.028, trim, mat, 7)
        # battens and raised panels, every 45 centimetres along the wall
        zm = (floor + lo) / 2
        run = line(zm, 0.012, 1)
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(run, axis=0), axis=1))])
        n = max(3, round(far[-1] / 0.45))
        for i in range(n):
            for at, half, col, deep in ((i, 0.024, trim, 0.012), (i + 0.5, far[-1] / n / 2 - 0.055, panel, 0.007)):
                a = np.interp(at / n * far[-1], far, fine)
                p = wall(a, zm, 0.012)
                w = turned(p)
                with k.on(p * (1, s, 1), w * (1, s, 1)):
                    k.box((0, 0 if deep > 0.01 else 0.045, deep / 2), (half * 2, lo - floor - (0.13 if deep > 0.01 else 0.27), deep), col, mat, 0.004, vary=0.06)
        # the desk at the elbow
        room = abeam(X, lo - 0.1, 0.0)[1] - Y - 0.27
        wide = min(0.24, room * 0.72)
        y, top = (abeam(X + 0.15, lo - 0.1, 0.0)[1] - wide / 2 - 0.004) if room < 0.9 else Y + 0.29 + wide / 2, lo - 0.075 if room < 0.9 else Z + 0.10
        if wide > 0.07:
            k.box((X + 0.20, s * y, top - 0.02), (0.86, wide, 0.04), trim, mat, 0.010)
            k.box((X + 0.20, s * y, top - 0.10), (0.80, wide - 0.03, 0.13), panel, mat, 0.006)
            if room >= 0.9:
                k.box((X + 0.20, s * y, (floor + top - 0.16) / 2), (0.62, wide - 0.08, top - 0.16 - floor), "#24272c", "paint", 0.02)
            with k.on((X + 0.20, s * y, top + 0.001), (0, 0, 1), (1, 0, 0)):  # x to the right, y forward
                r = min(0.040, wide * 0.27)
                for v, name, hand in ((0.33, "PRESSION", 0.55), (0.22, "BALLAST", 0.42), (0.11, "TEMP", 0.36)) if s > 0 else ((0.33, "HUILE", 0.6), (0.22, "AMP", 0.5)):
                    k.dial(0, v, r, ("0", "", "5", "", "10"), name, ticks=16, hand=hand, ring="#b08a45", deep=0.006)
                for i in range(4):
                    k.toggle(0, 0.03 - i * 0.032, i % 3 != 1) if s > 0 else k.knob((i % 2 - 0.5) * wide * 0.4, 0.11 - (i // 2) * 0.05, 0.012, 0.018, ("#c4261d", "#e9e0c9")[i % 2])
                    k.lamp(wide * 0.30, 0.03 - i * 0.032, 0.0055, ("#46e08a", "#46e08a", "#ffb02e", "#ff4a2e")[i])
                if s > 0:  # a log and its pencil
                    k.box((0, -0.24, 0.007), (min(wide * 0.8, 0.15), 0.21, 0.014), "#2f4a3a", "leather", 0.003)
                    k.box((0.004, -0.24, 0.015), (min(wide * 0.74, 0.14), 0.198, 0.004), "#efe8d6", "plain", 0.0)
                    k.bar((-0.04, -0.30, 0.021), (0.03, -0.18, 0.021), 0.0036, "#d9a441", "wood", 6)
                else:  # binoculars, a mug
                    for u in (-0.028, 0.028):
                        k.lathe([(0.0, 0.0), (0.0, 0.021), (0.05, 0.024), (0.10, 0.017), (0.135, 0.019), (0.137, 0.0)], (u, -0.06, 0), "#1b1c1f", "leather", "Z", 20)
                    k.box((0, -0.06, 0.075), (0.035, 0.020, 0.045), "#1b1c1f", "rubber", 0.005)
                    k.lathe([(0.0, 0.0), (0.0, 0.030), (0.085, 0.034), (0.086, 0.031), (0.012, 0.028), (0.012, 0.0)], (0, -0.27, 0), "#e9e4d8", "paint", "Z", 24)
                    k.lathe([(0.066, 0.0305), (0.0662, 0.0)], (0, -0.27, 0), "#3b2114", "water", "Z", 18)
        # the frames of the windows, over the raw edge of the holes
        def ahead(y, z, d):
            xs = np.linspace(x0, x0 + 6, 900)
            ok = field(np.column_stack([xs, np.full(900, y), np.full(900, z)])) < -t - d
            return np.array([xs[max(int(ok.sum()) - 1, 0)], y, z])
        from real_kit import grown as larger
        for loop, at in ([(rect(*side, lo, hi), lambda q: abeam(q[0], q[1], -0.004) * (1, s, 1))] if side else []) + [(rect(s * a if s > 0 else -b, s * b if s > 0 else -a, lo, hi), lambda q: ahead(q[0], q[1], -0.004)) for a, b in fronts]:
            loop = resample(larger(k.round_loop(loop, 0.07, 4), 0.020), 0.05)
            k.tube(np.array([at(q) for q in [*loop, *loop[:2]]]), 0.022, trim, mat, 8, False)
        # over the side window: a rail to hold, small instruments on the frieze
        if ceil - hi > 0.16:
            ends = [abeam(x, hi + 0.03, 0.055) * (1, s, 1) for x in np.linspace(X - 0.45, X + 0.55, 9)]
            k.tube(np.array(ends), 0.011, "#b08a45", "chrome", 10)
            for q in (ends[0], ends[4], ends[-1]):
                k.bar(q, q + (0, s * 0.055, 0), 0.008, "#b08a45", "chrome", 8)
            zf = (hi + ceil) / 2 + 0.01
            for x, name, hand in ((X + 0.42, "HUMIDITE", 0.6), (X + 0.30, "GAZ", 0.7)) if s > 0 else ((X + 0.42, "ALT", 0.5), (X + 0.30, "M/S", 0.5)):
                p = abeam(x, zf, 0.012)
                with k.on(p * (1, s, 1), turned(p) * (1, s, 1) + (0, 0, -0.30)):
                    k.dial(0, 0, 0.044, range(0, 10) if name == "ALT" else ("-6", "-3", "0", "3", "6") if name == "M/S" else ("0", "", "50", "", "100"), name, ticks=20, hand=hand, ring="#b08a45", face="#efe6cc" if s > 0 else "#0c0d0f", ink="#1b1712" if s > 0 else "#ece5d2", lit=False)
            p = abeam(X + 0.02, zf, 0.012)
            with k.on(p * (1, s, 1), turned(p) * (1, s, 1)):
                k.plate(k.round_loop([(-0.13, -0.030), (0.13, -0.030), (0.13, 0.030), (-0.13, 0.030)], 0.008, 3), 0.004, "#b08a45", "steel", bevel=0.001)
                k.words("BABORD" if s > 0 else "TRIBORD", 0, 0, 0.034, "#2a2118", "plain", 0.005)
        # the post behind the window: a clock (or a barometer), a lamp of brass, the curtain drawn back
        if post is not None:
            p = abeam(post, lo + (hi - lo) * 0.36, 0.010)
            with k.on(p * (1, s, 1), turned(p) * (1, s, 1)):
                k.dial(0, 0, 0.050, ("12", "2", "4", "6", "8", "10", "12") if s > 0 else ("720", "740", "760", "780"), "HEURE" if s > 0 else "BAROMETRE", *((0, 360) if s > 0 else (-128, 128)), ticks=24, face="#efe6cc", ink="#1b1712", ring="#b08a45", hand=0.79 if s > 0 else 0.62, lit=False)
            q = abeam(post, hi - 0.10, 0.0) * (1, s, 1)
            k.tube(smooth_path([q, q + (0, -s * 0.07, 0.0), q + (0, -s * 0.09, -0.05)], 5), 0.007, "#b08a45", "chrome", 8)
            k.lathe([(-0.085, 0.045), (-0.080, 0.050), (-0.02, 0.026), (0.0, 0.012)], q + (0, -s * 0.09, -0.04), "#efe2c0", "lamp", "Z", 20)
            back = -1 if X - post < 0.4 else 1  # never between the eye and the window
            for i in range(5):
                u = post + back * (0.075 + i * 0.030)
                k.tube(smooth_path([abeam(u + 0.01 * (i - 2), hi + 0.03, 0.035) * (1, s, 1), abeam(u, (lo + hi) / 2, 0.040) * (1, s, 1), abeam(post + back * (0.10 + i * 0.012), lo + 0.16, 0.040) * (1, s, 1), abeam(u - 0.01, lo - 0.02, 0.060) * (1, s, 1)], 5), 0.019, cloth, "cloth", 7)
            k.box(abeam(post + back * 0.124, lo + 0.16, 0.035) * (1, s, 1), (0.085, 0.052, 0.024), "#b08a45", "steel", 0.006)
        # on the corner of the nose: the speaking tube, a framed drawing where there is room; at the foot of the wall an extinguisher
        if not metal:
            ang = float(np.interp(side[1] + 0.075, [wall(a, lo + 0.1, 0.02)[0] for a in fine], fine)) if side else 47
            p, w = wall(ang, lo + 0.10, 0.02), turned(wall(ang, lo + 0.10, 0.02))
            k.tube(smooth_path([(p + w * 0.03) * (1, s, 1), (p + w * 0.03 - (0, 0, 0.16)) * (1, s, 1), (wall(ang, floor + 0.1, 0.05)) * (1, s, 1)], 5), 0.013, "#b08a45", "steel", 9)
            with k.on((p + w * 0.03) * (1, s, 1), (w + (0, 0, 0.5)) * (1, s, 1)):
                k.lathe([(-0.02, 0.013), (0.02, 0.016), (0.05, 0.030), (0.065, 0.046), (0.066, 0.040), (0.03, 0.014), (0.025, 0.0)], (0, 0, 0), "#b08a45", "chrome", "Z", 24)
        if chart:
            a, cw, ch = chart
            zc = (lo + hi) / 2 - 0.02
            if side and fronts:  # between the frames of the two windows
                run = np.array([wall(q, zc, 0.012) for q in fine])
                a0, a1 = np.interp(side[1] + 0.045, run[:, 0], fine), np.interp(-(max(q for _, q in fronts) + 0.045), -run[:, 1], fine)
                a = float(a0 + a1) / 2
                cw = min(cw, 0.80 * float(np.linalg.norm(wall(a0, zc, 0) - wall(a1, zc, 0))))
            p = wall(a, zc, 0.012)
            if cw > 0.12:  # no room for one between the windows of a small car
                with k.on(p * (1, s, 1), turned(p) * (1, s, 1)):
                    drawing(k, cw, min(ch, cw * 1.35), s > 0)
        e = abeam(X - 0.62, floor + 0.2, 0.085) * (1, s, 1)
        k.lathe([(floor + 0.03, 0.0), (floor + 0.03, 0.052), (floor + 0.05, 0.057), (floor + 0.34, 0.057), (floor + 0.385, 0.026), (floor + 0.42, 0.018), (floor + 0.42, 0.0)], (e[0], e[1], 0), "#b3201a", "paint", "Z", 24)
        k.box((e[0] + 0.02, e[1], floor + 0.435), (0.09, 0.022, 0.020), "#17181b", "rubber", 0.004)
        k.tube(smooth_path([(e[0], e[1], floor + 0.41), (e[0] + 0.075, e[1], floor + 0.36), (e[0] + 0.070, e[1], floor + 0.16)], 5), 0.008, "#17181b", "rubber", 7)


def drawing(k, w, h, plan=True):
    """A framed sheet: the ship herself in section, or the chart of the coast."""
    k.plate([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.018, "#4a2413", "wood", bevel=0.005)
    m = 0.028
    k.flat([(-w / 2 + m, -h / 2 + m), (w / 2 - m, -h / 2 + m), (w / 2 - m, h / 2 - m), (-w / 2 + m, h / 2 - m)], "#e9dfc6", "plain", 0.0105)
    ink = "#24324a"
    t = np.linspace(0, TAU, 49)
    pen = lambda pts, r=0.0011, c=ink: k.tube(np.column_stack([pts, np.full(len(pts), 0.0112)]), r, c, "plain", 3)
    if plan:
        a, b = w * 0.39, h * 0.19
        body = np.column_stack([np.cos(t) * a, np.sin(t) * b * (1 - 0.18 * np.cos(t) * -1) + h * 0.06])
        pen(body, 0.0016)
        for q in np.linspace(-0.8, 0.8, 11):
            y = b * math.sqrt(1 - q * q) * (1 + 0.18 * q)
            pen(np.array([(q * a, h * 0.06 - y), (q * a, h * 0.06 + y)]))
        pen(np.array([(-a, h * 0.06), (a, h * 0.06)]))
        pen(np.array([(a * 0.35, h * 0.06 - b * 1.02), (a * 0.38, h * 0.06 - b * 1.4), (a * 0.66, h * 0.06 - b * 1.4), (a * 0.70, h * 0.06 - b * 0.84)]), 0.0016, "#a5382c")
        k.words("COUPE LONGITUDINALE", 0, -h * 0.35, min(h * 0.055, w * 0.040), ink, "plain", 0.0112)
    else:
        for u, v, r in ((-w * 0.2, h * 0.08, h * 0.24), (w * 0.22, -h * 0.05, h * 0.18), (w * 0.05, h * 0.30, h * 0.07)):
            q = r * (1 + 0.20 * np.sin(3 * t + u * 9) + 0.08 * np.sin(7 * t))
            loop = np.column_stack([u + np.cos(t) * q, v + np.sin(t) * q])[:-1]
            k.flat(loop, "#bccb9f", "plain", 0.0110)
            pen(np.vstack([loop, loop[:1]]))
        for i in range(1, 5):
            pen(np.array([(-w / 2 + m, -h / 2 + h * i / 5), (w / 2 - m, -h / 2 + h * i / 5)]), 0.0006, "#8fa3a8")
            pen(np.array([(-w / 2 + w * i / 5, -h / 2 + m), (-w / 2 + w * i / 5, h / 2 - m)]), 0.0006, "#8fa3a8")
        pen(np.array([(-w * 0.32, -h * 0.30), (-w * 0.02, -h * 0.02), (w * 0.10, h * 0.20), (w * 0.36, h * 0.32)]), 0.0018, "#b3261d")
        k.words("CARTE DES COTES", 0, -h * 0.40, min(h * 0.055, w * 0.050), ink, "plain", 0.0112)


# -- the airships ----------------------------------------------------------------------------------------------------------------------------
def fins(k, z, angles, rows, color, thick=0.08, edge=None, rows2=None):
    """Fins round an envelope at height z: `rows` [(distance from the axis, leading x, chord)...]; `rows2` the rudder behind, in `edge`."""
    for t in angles:
        u = np.array([0, math.cos(math.radians(t)), math.sin(math.radians(t))])
        w = np.cross(u, (1, 0, 0))
        for rr, col in ((rows, color), (rows2, edge)):
            if rr:
                sk = [[np.array([lead - p[0], 0, z]) + u * d + w * p[1] for p in k.airfoil(chord, thick, camber=0)] for d, lead, chord in rr]
                k.rows(sk, col)
                k.lid(sk[-1], col, "paint", u)


def engine_car(k, at, r, long, color, trim, prop, blades=4):
    x, y, z = at
    k.lathe([(-long * 0.62, 0.0), (-long * 0.60, r * 0.25), (-long * 0.40, r * 0.72), (-long * 0.05, r), (long * 0.20, r), (long * 0.36, r * 0.78), (long * 0.38, r * 0.5)], at, color, "paint", "X", 28)
    k.lathe([(long * 0.10, r * 1.004), (long * 0.15, r * 1.004)], at, trim, "paint", "X", 28)
    k.lid(np.array([(x + long * 0.378, y + math.cos(a) * r * 0.52, z + math.sin(a) * r * 0.52) for a in np.linspace(0, TAU, 20, endpoint=False)]), "#2a2d30", "steel", (1, 0, 0))
    propeller(k, (x + long * 0.38, y, z), prop, blades, color="#6b4526", tip="#c8a13a", spinner="#9aa1a6")


def giant():
    k = Deck()
    z, navy, gold, line = 14.2, "#1d3250", "#c89b3c", "#8d9396"
    Q = Profile([(-59, 0.05, 0.05, z), (-57.5, 0.9, 0.9, z), (-52, 3.1, 3.1, z), (-42, 6.5, 6.5, z), (-28, 9.5, 9.5, z), (-12, 11.0, 11.0, z), (4, 11.2, 11.2, z), (22, 11.1, 11.1, z), (35, 10.2, 10.2, z), (46, 7.8, 7.8, z), (53, 5.1, 5.1, z), (57, 2.6, 2.6, z), (58.7, 0.9, 0.9, z), (59, 0.05, 0.05, z)])
    tones = ("#b7bbbc", "#bcc0c1", "#b1b5b7", "#b9bcbb", "#adb2b4")
    def paint(m):
        t = math.degrees(math.atan2(m[2] - z, m[1])) % 360
        if m[0] > 56.2:
            return "#6d7479"
        if t > 205 and t < 335:
            return "#9a9fa1"  # the belly takes the oil and the dust
        return tones[int(math.floor(m[0] / 6) * 7 + math.floor(t / 10) * 5) % 5]
    side = fuselage(k, Q.stations(100, 0.3), paint, 72)
    for x in np.arange(-54, 57, 6.0):  # the rings, and the girders that run from nose to tail, under tight cloth
        k.tube(Q.point(np.full(73, x), np.linspace(0, 360, 73), -0.012), 0.045, line, "cloth", 3, False)
    xs = Q.stations(46, 0.3)[1:-1, 0]
    for a in np.arange(5, 360, 20):
        k.tube(np.vstack([Q.point(np.array([x]), a, -0.012) for x in xs]), 0.040, line, "cloth", 3)
    k.lathe([(58.55, 0.95), (58.95, 0.62), (59.3, 0.22), (60.1, 0.16), (60.12, 0.0)], (0, 0, z), "#8f979c", "steel", "X", 24)
    F = [(6.0, -33, 17.5), (9.5, -36.5, 13.0), (12.6, -40, 8.4)]
    fins(k, z, (0, 90, 180, 270), F, "#aeb3b5", 0.07, navy, [(4.0, -50.2, 3.6), (9.3, -49.9, 3.7), (12.4, -48.8, 3.3)])
    for t in (0, 90, 180, 270):
        u = np.array([0, math.cos(math.radians(t)), math.sin(math.radians(t))])
        w = np.cross(u, (1, 0, 0))
        for sg in (-1, 1):
            for d, a, b in ((7.6, -35.8, -49.5), (9.5, -38, -49.4), (11.2, -40, -48.6)):
                k.line(np.array([a, 0, z]) + u * d + w * sg * 0.42, np.array([b, 0, z]) + u * d + w * sg * 0.12, 0, 0.035, line, "cloth", 3)
            k.line(np.array([-41, 0, z]) + u * 11.6 + w * sg * 0.2, np.array([-38, 0, z]) + u * 6.2 + w * sg * 6.0, 0, 0.03, "#7c8489", "steel", 2)
    for sg in (-1, 1):  # gold bars on the upright rudders
        for i in range(3):
            k.box((-52.0 + i * 0.12, sg * (0.115 - i * 0.004), z + 6.7 + i * 1.5), (2.5 - i * 0.3, 0.05, 0.5), gold, "paint", 0.02)
    # the promenade: two rows of slanted windows along the belly, lit from inside
    def deck():
        for row, up in ((0, -6.4), (1, -8.1)):
            for x in np.arange(2.0, 23.5, 1.55 if row == 0 else 1.9):
                loop = resample(k.round_loop(rect(x - 0.58, x + 0.58, z + up - (0.42 if row == 0 else 0.30), z + up + (0.42 if row == 0 else 0.30)), 0.14, 4), 0.25)
                k.pane(side, loop, 0.02, "#e8c98a" if int(x * 3 + row) % 4 else "#26323a", "lamp" if int(x * 3 + row) % 4 else "glass", 0.5)
                k.rim(side, grown(loop, 0.09), loop, 0.03, "#dfe2e2", "paint")
        for x, y, zz in ((12, -13.3, 6.2), (-17, -12.6, 6.0)):  # an engine car on its struts
            engine_car(k, (x, y, zz), 1.15, 5.6, "#c3c7c8", navy, 2.9)
            for a, b, up in ((-1.4, 232, 0.6), (1.2, 232, 0.6), (-0.2, 212, 0.9)):
                p = Q.point(np.array([x + a * 1.6]), b, -0.2)[0]
                k.tube([(x + a * 0.7, y + 0.6, zz + up), tuple(p)], 0.085, "#8f979c", "steel", 8)
            k.box((x - 0.4, y, zz + 1.25), (1.4, 0.7, 0.5), "#c3c7c8", "paint", 0.08)
            k.tube([(x - 1.2, y - 0.7, zz + 0.7), (x - 2.6, y - 1.0, zz + 1.1)], 0.10, "#6b6259", "steel", 10)
    both(k, deck)
    # the control car
    f, lo = 1.22, 2.05
    _, body = car(k, 28.4, 38.0, 1.45, 0.86, 4.7, "#c3c7c8", [(a - 0.44, a + 0.44) for a in np.arange(29.9, 36.6, 1.08)], [(0.04, 1.06), (-1.06, -0.04)], (lo, 3.05), f, 3.36, 0.09, navy, 1.0)
    k.bridge(36.05, 1.92, f, 0.50, 0.62, body, levers=5)
    lining(k, body, [29.36, 30.44, 31.52, 32.60, 33.68, 34.76, 35.84, 37.3], f, lo, ceil=3.36)
    bulwark(k, body, 35.84, (36.05, 0.50, 1.92), f, lo, 3.05, 3.36, post=35.84, frieze="#e2dcc9", cloth=navy, chart=(47, 0.30, 0.38), side=(35.94, 36.82), fronts=((0.04, 1.06),))
    k.chart_table(33.2, -0.78, f, 1.7, 0.62)
    k.chart_table(30.9, 0.80, f, 1.3, 0.58, seed=3)
    for x, y in ((32.7, -0.12), (33.8, -0.12), (31.0, 0.20)):  # stools screwed to the floor
        k.lathe([(f, 0.13), (f + 0.03, 0.05), (f + 0.50, 0.04), (f + 0.51, 0.17), (f + 0.56, 0.18), (f + 0.585, 0.12), (f + 0.59, 0.0)], (x, y, 0), "#4a2413", "leather", "Z", 24)
    k.sitter("crew_chart", 33.8, -0.12, f + 0.585, -90)
    k.sitter("crew_log", 31.0, 0.20, f + 0.585, 90)
    for y in (0.72, 1.10):  # the ladder that climbs into the hull
        k.bar((34.6, y, f), (34.1, y, 3.36), 0.022, "#c9ced2", "steel", 10)
    for i in range(8):
        k.bar((34.6 - 0.055 * (i + 0.7), 0.72, f + 0.235 * (i + 0.7)), (34.6 - 0.055 * (i + 0.7), 1.10, f + 0.235 * (i + 0.7)), 0.014, "#c9ced2", "steel", 8)
    for x in (30.6, 33.0, 35.4):
        k.dome((x, 0, 3.337), (0.13, 0.13, 0.05), "#ffeec8", "lamp", 20, 5, (0, 0, -1))
    k.tube([(31.5, 0, 0.9), (31.5, 0, 0.45)], 0.11, "#8f979c", "steel", 12)
    wheel(k, (31.5, 0, 0.42), 0.42, 0.26)
    wheel(k, (-45.0, 0, 5.2), 0.55, 0.30)
    k.tube([(-45, 0, 6.2), (-45, 0, 9.0)], 0.13, "#8f979c", "steel", 12)
    k.dome((0, 0, z + 11.18), (0.28, 0.28, 0.28), "#ff3b2a", "lamp", 12, 5)
    for sg in (-1, 1):
        k.dome((-43.0, sg * 12.62, z), (0.22, 0.22, 0.22), "#ff3b2a" if sg > 0 else "#38d46a", "lamp", 12, 5)
    for fl in (False, True):
        k.decal(side, "SYMPHONIE", 28.0, z + 1.4, 3.5, navy, flip=fl, off=0.07, step=0.45)
        k.decal(side, "ML-129", -26.0, z - 0.9, 2.1, navy, flip=fl, off=0.06)
    return k.done("airship_giant", reach=3.0)


def blimp():
    k = Deck()
    z, red, cream, navy = 8.5, "#c23327", "#efe7d2", "#24324a"
    Q = Profile([(-19.5, 0.05, 0.05, z), (-18.9, 0.75, 0.75, z), (-15.5, 2.35, 2.35, z), (-9, 4.45, 4.45, z), (-2, 5.45, 5.45, z), (3, 5.55, 5.55, z), (9, 5.0, 5.0, z), (14.5, 3.55, 3.55, z), (17.8, 1.95, 1.95, z), (19.2, 0.85, 0.85, z), (19.5, 0.05, 0.05, z)])
    def paint(m):
        t = math.degrees(math.atan2(m[2] - z, m[1])) % 360
        if m[0] > 17.9:
            return navy
        return red if int(((t - 2.8125) % 360) // 22.5) % 2 else cream  # on the rows of the skin: no steps
    side = fuselage(k, Q.stations(80, 0.3), paint, 64)
    for i in range(16):
        k.tube(np.vstack([Q.point(np.array([x]), 2.8125 + 22.5 * i, 0.0) for x in Q.stations(40, 0.3)[2:-3, 0]]), 0.022, "#d3cab2", "cloth", 5)
    for i in range(12):
        k.tube(np.vstack([Q.point(np.array([x]), 30 * i + 6, 0.03) for x in np.linspace(16.2, 19.1, 8)]), 0.045, "#d9dcdd", "paint", 6)
    k.lathe([(19.15, 0.86), (19.45, 0.5), (19.6, 0.14), (20.0, 0.10), (20.02, 0)], (0, 0, z), STEEL, "steel", "X", 20)
    fins(k, z, (90, 210, 330), [(1.9, -12.0, 5.6), (4.6, -14.2, 4.2), (6.1, -15.3, 3.1)], cream, 0.08, red, [(1.5, -17.75, 1.3), (4.6, -18.5, 1.35), (6.0, -18.5, 1.1)])
    # the lit sign: a board of lamps on each flank
    def sign():
        loop = resample(k.round_loop(rect(-7.2, 7.6, z - 1.35, z + 1.75), 0.35, 5), 0.4)
        k.pane(side, loop, 0.05, "#0d0f13", "rubber", 0.5)
        k.rim(side, grown(loop, 0.12), loop, 0.07, "#d9dcdd", "paint")
    both(k, sign)
    for fl in (False, True):
        k.decal(side, "MELODISCAPE", 0.2, z + 0.12, 1.12, "#ffb43c", "lamp", off=0.075, flip=fl)
        k.decal(side, "LA MUSIQUE DEVIENT UN MONDE", 0.2, z - 0.92, 0.42, "#7fd8ff", "lamp", off=0.075, flip=fl)
    # the car, its two engines, one wheel, the ropes of the ground crew
    f, lo = 1.10, 1.78
    _, body = car(k, -1.3, 4.7, 0.98, 0.84, 3.7, navy, [(a - 0.36, a + 0.36) for a in (0.1, 0.98, 1.86, 2.74)] + [(3.22, 3.90)], [(0.035, 0.74), (-0.74, -0.035)], (lo, 2.62), f, 2.90, 0.065, red, 1.0)
    k.bridge(2.86, 1.60, f, 0.40, 0.46, body, "#7a2f28")
    lining(k, body, [-0.70, 0.54, 1.42, 2.30, 3.05, 4.1], f, lo, carpet="#24324a", ceil=2.90)
    bulwark(k, body, 3.05, (2.86, 0.40, 1.60), f, lo, 2.62, 2.90, post=2.30, cloth=red, chart=(44, 0.17, 0.26), side=(3.22, 3.90), fronts=((0.035, 0.74),), carpet="#24324a")
    for x in (1.55, 0.62, -0.32):
        for y in (-0.44, 0.44):
            k.armchair(x, y, 1.55, 0.44, "#e4d8bc", red, 14, head=True, belt=True, high=0.50, step=0.021, keep=0.14)
            row(k, x, y, 1.55, int(round((1.55 - x) / 0.93)) * 2 + int(y > 0), "DWCRW.")
            k.box((x, y, 1.26), (0.30, 0.28, 0.30), "#24272c", "paint", 0.02)
    for y in (-0.62, 0.62):
        k.box((0.9, y, 2.868), (3.0, 0.07, 0.03), "#ffeec8", "lamp", 0.008)
    def engine():
        k.tube([(-0.3, -0.90, 1.7), (-0.3, -1.9, 1.9)], 0.075, STEEL, "steel", 10)
        k.line((0.3, -0.85, 2.4), (-0.2, -1.8, 2.0), 0, 0.02, STEEL, "steel", 2)
        k.lathe([(-1.0, 0.0), (-0.95, 0.12), (-0.55, 0.30), (0.10, 0.34), (0.40, 0.24), (0.42, 0.1)], (-0.3, -2.1, 1.95), red, "paint", "X", 24)
        propeller(k, (0.12, -2.1, 1.95), 0.88, 3, spinner=cream)
        k.line((11.5, -1.3, 3.6), (12.6, -1.6, 0.9), 0, 0.018, n=2)
    both(k, engine)
    k.tube([(1.5, 0, 0.95), (1.5, 0, 0.42)], 0.05, STEEL, "steel", 10)
    wheel(k, (1.5, 0, 0.30), 0.30, 0.17)
    k.dome((0, 0, z + 5.5), (0.15, 0.15, 0.15), "#ff3b2a", "lamp", 12, 5)
    return k.done("airship_blimp", reach=1.8)


def hybrid():
    k = Deck()
    white, teal, amber, z = "#e6e8e6", "#1f6f78", "#e39b2d", 14.6
    lobes = lambda P: smin(ell(P, (0, 0, z), (44, 12.6, 11.2)), smin(ell(P, (-2.5, 10.6, z - 0.9), (40, 10.8, 9.6)), ell(P, (-2.5, -10.6, z - 0.9), (40, 10.8, 9.6)), 0.01), 0.9)
    s = k.solid(lobes, (-46, -23, 1), (46, 23, 28), 0.62, 0.45)
    for lo, hi, col in ((-9, z - 5.2, teal), (z - 5.2, z - 4.5, amber), (z - 4.5, 99, white)):
        k.put(s.piece(prism([(-60, lo), (60, lo), (60, hi), (-60, hi)], "y", -40, 40)), col, "paint", (col, "paint"), 0.05)
    def section(x, n=121, off=0.0):
        t = np.linspace(0, TAU, n)
        a, b = np.zeros(n), np.full(n, 26.0)
        for _ in range(18):
            m = (a + b) / 2
            out = lobes(np.column_stack([np.full(n, x), np.cos(t) * m, z - 0.6 + np.sin(t) * m])) > 0
            a, b = np.where(out, a, m), np.where(out, m, b)
        return np.column_stack([np.full(n, x), np.cos(t) * (a + off), z - 0.6 + np.sin(t) * (a + off)])
    for x in np.arange(-36, 40, 8.0):
        k.tube(section(x, off=0.075), 0.035, "#b4b9b8", "cloth", 5, False)
    side = k.thrown(lobes, "side", -23, 0, 120)
    k.lathe([(43.3, 1.9), (43.9, 1.1), (44.2, 0.3), (44.9, 0.2), (44.92, 0)], (0, 0, z), "#8f979c", "steel", "X", 24)
    # hold with its glazed bridge, the ramp behind, four air cushions
    f, lo = 1.80, 2.62
    _, body = car(k, -19.5, 21.5, 4.3, 0.9, 5.6, white, [(a - 0.62, a + 0.62) for a in np.arange(13.15, 18.7, 1.75)], [(0.12, 1.5), (-1.5, -0.12), (1.75, 2.9), (-2.9, -1.75)], (lo, 3.70), f, 3.82, 0.13, keep=0.5, hold=12.2, clear=1.9)
    k.bridge(19.1, 2.46, f, 0.62, 0.86, body, "#2c4a50", "#d8cba8", "#39424a", 4)
    lining(k, body, [12.3, 14.02, 15.78, 17.52, 19.3, 20.7], f, lo, "#b8bdbd", "#39424a", "#3a4448", 3.82)
    bulwark(k, body, 19.3, (19.1, 0.62, 2.46), f, lo, 3.70, 3.82, wood="#aeb4b4", panel="#c2c7c6", trim="#39424a", metal=True, chart=(66, 0.62, 0.46), side=(17.78, 19.02), fronts=((0.12, 1.5), (1.75, 2.9)), carpet="#39424a")
    for y in (-2.0, 2.0):  # heaters along the foot of the nose
        k.box((20.72, y, f + 0.17), (0.42, 2.1, 0.34), "#39424a", "paint", 0.03)
        for i in range(12):
            k.box((20.503, y - 0.88 + i * 0.16, f + 0.17), (0.012, 0.11, 0.20), "#24272c", "paint", 0.0)
    # the wall of the hold, its door and its round window
    k.box((12.44, 1.6, f + 1.0), (0.06, 0.92, 2.0), teal, "paint", 0.02)
    k.lathe([(12.42, 0.24), (12.49, 0.24), (12.50, 0.18)], (0, 1.6, f + 1.5), "#c9ced2", "steel", "X", 28)
    k.lathe([(12.48, 0.185), (12.482, 0)], (0, 1.6, f + 1.5), "#26404a", "chrome", "X", 28)
    k.chart_table(15.4, -1.5, f, 2.2, 1.1, "#5d6469")
    k.chart_table(15.4, 2.0, f, 1.8, 0.9, "#5d6469", 3)
    for i in range(5):
        k.box((12.72, -3.2 + i * 0.62, f + 0.95), (0.5, 0.58, 1.9), ("#8f979c", "#868e93")[i % 2], "paint", 0.012)
        k.box((12.985, -3.02 + i * 0.62, f + 1.0), (0.02, 0.03, 0.14), "#24272c", "paint", 0.004)
    for x in (14.0, 16.4, 18.8):
        for y in (-1.6, 1.6):
            k.box((x, y, 3.785), (1.3, 0.16, 0.04), "#f2f4ee", "lamp", 0.01)
    def flank():
        for x in (-12.5, -5.5, 1.5):  # cargo doors with their ribs
            loop = k.round_loop(rect(x - 2.6, x + 2.6, 1.8, 4.3), 0.25, 4)
            k.tube(np.array([(a, -4.31, b) for a, b in loop]), 0.06, "#5d6469", "steel", 6, False)
            for a in np.arange(x - 2.0, x + 2.1, 1.0):
                k.box((a, -4.30, 3.05), (0.10, 0.10, 2.3), "#cfd3d2", "paint", 0.0)
        for x in (14.5, -16.5):
            y = -11.2
            k.lathe([(0.0, 3.3), (0.35, 3.75), (1.2, 3.85), (1.9, 3.5), (2.2, 3.0)], (x, y, 0), "#3a3f43", "rubber", "Z", 44)
            k.lathe([(0.0, 3.3), (0.6, 2.9), (0.62, 0.0)], (x, y, 0), "#24272a", "rubber", "Z", 44, inside=True)
            top = float(section(x)[:, 2][np.abs(section(x)[:, 1] - y).argsort()[:4]].min())
            k.lathe([(2.1, 3.05), (2.6, 2.9), (top + 1.6, 3.7)], (x, y, 0), teal, "paint", "Z", 44)
        for x, zz in ((23, z - 1.6), (-25, z - 1.6)):  # ducted propellers that swing
            edge = -float(np.abs(section(x)[:, 1]).max())
            y = edge - 3.6
            k.tube([(x, edge + 0.8, zz), (x, y + 2.5, zz)], [0.55, 0.42], white, "paint", 16)
            k.lathe([(-0.9, 2.42), (-0.6, 2.60), (0.2, 2.68), (0.75, 2.56), (0.85, 2.44), (0.7, 2.34)], (x, y, zz), amber, "paint", "X", 48)
            k.lathe([(-0.9, 2.42), (-0.2, 2.30), (0.7, 2.34)], (x, y, zz), "#3a3f43", "paint", "X", 48, inside=True)
            k.lathe([(-1.5, 0.0), (-1.2, 0.25), (-0.4, 0.46), (0.2, 0.42), (0.22, 0.2)], (x, y, zz), "#8f979c", "paint", "X", 24)
            for i in range(4):
                a = i * TAU / 4 + TAU / 8
                k.tube([(x - 0.55, y + math.cos(a) * 0.35, zz + math.sin(a) * 0.35), (x - 0.55, y + math.cos(a) * 2.40, zz + math.sin(a) * 2.40)], 0.07, "#8f979c", "steel", 8)
            propeller(k, (x + 0.2, y, zz), 2.2, 6, color="#2b2e31", tip=amber, spinner=white)
    both(k, flank)
    k.box((-20.9, 0, 1.0), (4.2, 6.2, 0.22), "#8f979c", "steel", 0.03, ("Y", -20))
    for y in (-2.9, 2.9):
        k.bar((-19.0, y, 3.6), (-22.4, y, 0.5), 0.09, "#d9dcdd", "steel", 8)
    fins(k, z, (42, 138), [(5.0, -23.5, 14.0), (12.0, -28.5, 10.5), (17.0, -32.0, 7.4)], white, 0.08, teal, [(5.0, -37.9, 2.6), (12.0, -39.4, 2.8), (16.8, -39.7, 2.5)])
    fins(k, z - 0.9, (-22, 202), [(12.0, -23.0, 12.0), (19.0, -28.0, 9.0), (23.0, -30.6, 6.6)], white, 0.08, teal, [(12.0, -35.4, 2.6), (19.0, -37.4, 2.6), (22.8, -37.6, 2.3)])
    k.dome((0, 0, z + 11.1), (0.3, 0.3, 0.3), "#ff3b2a", "lamp", 12, 5)
    for fl in (False, True):
        k.decal(side, "LEGATO", -1.0, z + 0.9, 4.6, teal, flip=fl, off=0.10, step=0.45)
        k.decal(side, "FRET AERIEN  ML-900", -1.0, z - 2.75, 1.25, "#5d6469", flip=fl, off=0.10)
    return k.done("airship_cargo", reach=3.0)


MODELS = {"plane_biplane": biplane, "plane_glider": glider, "plane_jet": jet, "plane_cargo": cargo, "airship_giant": giant, "airship_blimp": blimp, "airship_cargo": hybrid}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
