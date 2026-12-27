"""The vehicles of the ride views, made to be seen from the seat (bpy 5). One is drawn at a time, half a metre from the eye: figures on the
dials, stitches in the leather, straps, wicker. Each is whole outside too: "my car", "my balloon" are seen from behind in the chase view.

    scripts/blender/tools/run.sh build_cabins ride_car ride_wheel ride_train ride_cable ride_balloon ride_heli ride_plane ride_propeller ride_boat

- `ride_car`      open two-seat roadster, top down, 4.05 x 1.76 m, wheelbase 2.42 m; the driver sits on the left
- `ride_wheel`    its steering wheel alone, in its own frame (the app turns it with the bend); the boat has the same
- `ride_train`    the front saloon of a train without a driver: 11.6 m of seats, doors, straps and bands of light, the great pane ahead
- `ride_cable`    a cabin of the cable car, glass nearly to the floor
- `ride_balloon`  the wicker basket, its bottles and burners, and the envelope from within (the app lets the sun through the cloth)
- `ride_heli`, `ride_plane` (and `ride_propeller`), `ride_boat`   cockpits of `heli_city`, `plane_light` and a runabout of mahogany
Eyes, pivots and scales are in `RIDE_CABINS` (`apps/web/src/xr/views/ride-cabins.ts`): keep them in step.
Own designs, no make, no badge; photographs read for proportions, parts and colours are credited in the memory of `realistic-objects`.
Metres, Z up, nose toward +X, left = +Y, the road (or the rail, the rope) at z = 0.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_motor import ALLOY, SILVER, wheel  # noqa: E402
from cabin_kit import Cabin, both  # noqa: E402
from mathutils import Matrix  # noqa: E402
from real_kit import MATTER, grown, rrect, smooth_path, srgb  # noqa: E402
from sculpt_kit import chain, drum, ease, ell, outline, prism, resample, slab_box, smax, smin  # noqa: E402

RED, TAN, TAN_DARK, WALNUT, CREAM = "#7d0f14", "#a4602f", "#6e3c1c", "#5b2f17", "#eadfc4"
CARPET, BLACK, SOFT = "#2a2523", "#111214", "#211d1b"


# -- the roadster --------------------------------------------------------------------------------------------------------
CAR_L, CAR_W, CAR_R = 4.05, 1.76, 0.325
CAR_FO, CAR_WB = 0.82, 2.42
WHEEL_AT, WHEEL_LEAN = (0.055, 0.36, 0.835), 24.0


def roadster_field():
    L, h = CAR_L, CAR_W / 2
    X = lambda u: L / 2 - u
    top = smooth_path([(0.0, 0.50), (0.05, 0.62), (0.28, 0.715), (0.75, 0.795), (1.25, 0.855), (1.62, 0.885), (1.95, 0.868), (2.40, 0.838), (2.75, 0.865), (3.05, 0.900), (3.45, 0.875), (3.85, 0.785), (4.02, 0.66), (4.05, 0.52)], 8)
    side = outline([(X(u), z) for u, z in top] + [(X(3.98), 0.36), (X(3.70), 0.22), (X(0.45), 0.19), (X(0.08), 0.30)])
    sec = [(0, 0.17), (h * 0.80, 0.17), (h * 0.95, 0.24), (h * 1.0, 0.44), (h * 0.995, 0.60), (h * 0.975, 0.735), (h * 0.90, 0.835), (h * 0.72, 0.895), (h * 0.4, 0.93), (0, 0.945)]
    section = outline([*sec, *[(-y, z) for y, z in sec[::-1][1:-1]]])
    a = np.linspace(-math.pi / 2, math.pi / 2, 40)
    e = lambda s, p: np.sign(s) * np.abs(s) ** (2 / p)
    plan = outline([(L / 2 - 0.9 + 0.9 * e(np.cos(q), 2.1), h * 1.01 * e(np.sin(q), 2.9)) for q in a] + [(-L / 2 + 0.7 - 0.7 * e(np.cos(q), 2.2), -h * 1.01 * e(np.sin(q), 3.0)) for q in a])
    wheels = [X(CAR_FO), X(CAR_FO + CAR_WB)]

    def field(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        n = np.abs(y) / h
        d = smax(smax(side(x, z), section(y, z), 0.12), plan(x, y), 0.16)
        for w in wheels:  # long wings that rise over the wheels
            hip = ell(P * (1, 0, 1) + np.column_stack([0 * x, np.abs(y), 0 * x]), (w, h - 0.20, 0.52), (0.66, 0.235, 0.375 if w > 0 else 0.40))
            d = smin(d, hip, 0.16)
        crease = np.exp(-(((z - 0.665 - 0.02 * x) / 0.018) ** 2)) * ease((n - 0.85) / 0.1) * ease((1.35 - np.abs(x)) / 0.4)
        bonnet = np.exp(-(((np.abs(y) - 0.30 + 0.05 * (x - 0.6)) / 0.03) ** 2)) * ease((x - 0.5) / 0.3) * ease((1.75 - x) / 0.4) * ease((z - 0.68) / 0.05)
        return d - 0.006 * crease - 0.008 * bonnet

    return field, wheels, X


def ride_car():
    k = Cabin()
    field, wheels, X = roadster_field()
    L, h = CAR_L, CAR_W / 2
    floor = 0.24
    level = lambda P: np.column_stack([P[:, 0], P[:, 1], np.minimum(P[:, 2], 0.62)])  # the walls go straight up: open to the sky
    tub = lambda P: smax(field(level(P)) + 0.085, slab_box(P, (-0.94, -h, floor), (0.60, h, 3), 0.10), 0.05)
    shell = lambda P: np.maximum(field(P), -tub(P))
    s = k.solid(shell, (-L / 2 - 0.08, -h - 0.10, 0.08), (L / 2 + 0.08, h + 0.10, 1.10), 0.02, 0.55, lambda P: np.where(np.abs(field(P)) > 0.004, 1.0, np.where(P[:, 2] < 0.26, 0.8, 0.02)))
    s.field = field
    side = k.thrown(field, "side", -h - 0.08, -0.15)
    front = k.thrown(field, "front", L / 2 + 0.06, 0.25)
    back = k.thrown(field, "back", -L / 2 - 0.06, -0.15)
    top = k.thrown(field, "top", 1.05, 0.5)
    cut = [drum((w, sgn * (h - 0.07), CAR_R + 0.005), CAR_R + 0.045, 0.24, "y", 84) for w in wheels for sgn in (-1, 1)]
    t = np.linspace(0, math.tau, 40, endpoint=False)
    # the mouth, the round lamps and their pockets
    mouth = np.column_stack([0.46 * np.cos(t), 0.44 + 0.085 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.8])
    cut.append(k.slab(front, mouth, 0.06, 0.16, 0.06))
    lamp = np.column_stack([0.60 + 0.086 * np.cos(t), 0.600 + 0.086 * np.sin(t)])
    tail = np.column_stack([0.60 + 0.058 * np.cos(t), 0.665 + 0.058 * np.sin(t)])
    for sgn in (1, -1):
        cut.append(k.slab(front, (lamp * (sgn, 1))[:: sgn], 0.06, 0.09, 0.05))
        cut.append(k.slab(back, (tail * (sgn, 1))[:: sgn], 0.05, 0.05, 0.05))
    door = [(X(1.62), 0.80), (X(1.60), 0.42), (X(1.70), 0.30), (X(2.62), 0.29), (X(2.72), 0.40), (X(2.70), 0.80)]
    v, f = k.gap(side, smooth_path(door, 4), 0.0055, 0.016, 0.05, False)
    cut += [(v, f), (v * (1, -1, 1), [q[::-1] for q in f])]
    hood = [(X(1.42), -0.60), (X(0.75), -0.58), (X(0.40), -0.42), (X(0.30), 0.0), (X(0.40), 0.42), (X(0.75), 0.58), (X(1.42), 0.60)]
    cut.append(k.gap(top, smooth_path(hood, 5), 0.0055, 0.016, 0.05, False))
    boot = [(X(3.10), -0.52), (X(3.75), -0.50), (X(3.86), -0.30), (X(3.88), 0.0), (X(3.86), 0.30), (X(3.75), 0.50), (X(3.10), 0.52)]
    cut.append(k.gap(top, smooth_path(boot, 5), 0.0055, 0.016, 0.05, False))
    s = s.cut(*cut)
    low, s = s.split(prism([(3, 0.225), (-3, 0.225), (-3, 0), (3, 0)], "y", -2, 2))
    k.put(low, "#1b1c1f", "rubber", ("#141517", "rubber"))
    k.put(s, RED, "livery", ("#151516", "rubber"))
    hollow = np.abs(tub(k.v[-1])) < 0.02  # what the tub opened is leather, the gaps stay dark
    k.c[-1][hollow], k.m[-1][hollow] = srgb(TAN_DARK), MATTER["leather"]
    for w in wheels:
        for sgn in (-1, 1):
            k.place(lambda: wheel(k, CAR_R, 0.205, "ten"), (w, sgn * (h - 0.125), CAR_R), 0 if sgn < 0 else 180)

    # -- the outside ---------------------------------------------------------------------------------------------------
    for z in np.linspace(0.385, 0.495, 5):
        y = 0.44 * math.sqrt(max(1 - ((z - 0.44) / 0.095) ** 2, 0.04))
        q = np.linspace(-y, y, 21)
        k.tube(front(np.column_stack([q, np.full(21, z)])) - (0.03, 0, 0), 0.006, SILVER, "chrome", 8)
    p = front(mouth) + (0.004, 0, 0)
    k.tube(np.vstack([p, p[:1]]), 0.011, SILVER, "chrome", 10, False)

    def lights():
        c = front(np.array([[0.60, 0.600]]))[0]
        k.lathe([(-0.075, 0.02), (-0.06, 0.055), (-0.02, 0.080), (0.0, 0.084)], c, "#dfe3e8", "chrome", "X", 32, inside=True)
        k.dome(c - (0.055, 0, 0), (0.028, 0.028, 0.022), "#fff3d8", "lamp", 18, 6, (1, 0, 0))
        r = front(np.column_stack([0.60 + 0.090 * np.cos(t), 0.600 + 0.090 * np.sin(t)])) + (0.004, 0, 0)
        k.tube(np.vstack([r, r[:1]]), 0.0085, SILVER, "chrome", 10, False)
        k.pane(front, np.column_stack([0.60 + 0.084 * np.cos(t), 0.600 + 0.084 * np.sin(t)]), -0.002, "#dfe8ec", "glass", 0.04)
        k.pane(back, np.column_stack([0.60 + 0.057 * np.cos(t), 0.665 + 0.057 * np.sin(t)]), -0.010, "#a3120f", "paint", 0.03)
        c = back(np.array([[0.60, 0.665]]))[0]
        k.dome(c + (0.012, 0, 0), (0.030, 0.030, 0.014), "#ff3a24", "lamp", 20, 5, (-1, 0, 0))
        r = back(np.column_stack([0.60 + 0.061 * np.cos(t), 0.665 + 0.061 * np.sin(t)])) - (0.003, 0, 0)
        k.tube(np.vstack([r, r[:1]]), 0.006, SILVER, "chrome", 8, False)
        for surf, z, sg in ((front, 0.315, 1), (back, 0.40, -1)):  # slim bumpers in two halves
            q = np.linspace(0.16, 0.74, 14)
            k.tube(surf(np.column_stack([q, np.full(14, z) + 0.02 * ((q - 0.16) / 0.58) ** 2])) + (sg * 0.020, 0, 0), np.interp(np.arange(14), [0, 2, 11, 13], [0.010, 0.022, 0.022, 0.010]), SILVER, "chrome", 12)
        for surf, z, sg in ((front, 0.325, 1), (back, 0.41, -1)):
            c = surf(np.array([[0.45, z]]))[0]
            k.bar(c - (sg * 0.03, 0, 0), c + (sg * 0.022, 0, 0), 0.012, SILVER, "chrome", 10)
        k.lathe([(0, 0.024), (0.10, 0.026), (0.104, 0.021)], (-L / 2 + 0.02, -0.45, 0.235), SILVER, "chrome", "X", 18)
        # the door handle and the mirror on its stalk
        q = side(np.array([[X(2.56), 0.735], [X(2.44), 0.735]]))
        k.tube(smooth_path([q[0], q[0] + (0.01, -0.022, 0), q[1] + (-0.01, -0.022, 0), q[1]], 5), 0.008, SILVER, "chrome", 10)
        b = np.array([0.36, -h + 0.115, 0.862])
        o = b + (-0.02, -0.115, 0.115)
        k.tube(smooth_path([b, b + (0, -0.05, 0.05), o + (0.025, 0.02, -0.02)], 5), 0.0095, SILVER, "chrome", 10)
        egg = lambda P: smax(ell(P, o, (0.075, 0.092, 0.068)), -(P[:, 0] - (o[0] - 0.012)), 0.012)
        k.put(k.solid(egg, o - 0.14, o + 0.14, 0.006, 0.5), SILVER, "chrome")
        with k.on(o + (-0.0125, 0, 0)):
            k.flat(np.column_stack([0.085 * np.cos(t), 0.062 * np.sin(t)]), "#b9c6cf", "chrome", 0.001)
    both(k, lights)

    # -- the tub: carpet, leather doors with their panels -------------------------------------------------------------------
    lining = lambda P: np.maximum(np.maximum(tub(P), -(tub(P) + 0.022)), P[:, 2] - 0.815)
    q = k.solid(lining, (-1.0, -h, 0.2), (0.68, h, 0.86), 0.014, 0.5)
    low, up = q.split(prism([(2, 0.33), (-2, 0.33), (-2, 0), (2, 0)], "y", -2, 2))
    k.put(low, CARPET, "cloth", (CARPET, "cloth"))
    k.put(up, TAN_DARK, "leather", (TAN_DARK, "leather"))
    wall = k.thrown(lambda P: -tub(P) - 0.022, "side", -0.35, -h)  # the inner face of the starboard door, met from the middle

    def door_card():
        # what lies on the door: armrest, pull, handle, pocket, loudspeaker; drawn on a flat sheet just inside the lining
        y = lambda x, z: wall(np.array([[x, z]]))[0][1]
        pts = lambda ps, off: np.array([(x, y(x, z) + off, z) for x, z in ps])
        rest = smooth_path([(0.30, 0.62), (0.12, 0.615), (-0.15, 0.60), (-0.42, 0.60)], 6)
        k.tube(pts(rest, 0.022), np.interp(np.arange(len(rest)), [0, 3, len(rest) - 4, len(rest) - 1], [0.012, 0.034, 0.034, 0.012]), TAN, "leather", 14)
        k.stitch(pts(rest, 0.022) + (0, 0.010, 0.0345))
        k.tube(smooth_path(pts([(0.22, 0.665), (0.19, 0.675), (0.02, 0.675), (-0.01, 0.665)], 0.0) + [(0, 0.004, 0), (0, 0.040, 0), (0, 0.040, 0), (0, 0.004, 0)], 6), 0.0085, SILVER, "chrome", 12)
        for z0 in (0.745, 0.505):
            line = resample(np.array([(0.40, z0), (-0.62, z0)]), 0.05, False)
            k.stitch(pts(line, 0.0025))
        k.tube(pts(resample(np.array([(0.42, 0.795), (-0.66, 0.795)]), 0.08, False), 0.006), 0.014, SOFT, "leather", 10)
        with k.on((0.33, y(0.33, 0.47) + 0.004, 0.47), (0, 1, 0)):
            k.grill(0, 0, 0.066)
        line = resample(np.array([(0.44, 0.715), (-0.60, 0.715)]), 0.06, False)
        k.tube(pts(line, 0.004), 0.003, "#ffdca8", "glow", 8)
        pocket = smooth_path([(-0.05, 0.42), (-0.30, 0.415), (-0.60, 0.42)], 5)
        k.tube(pts(pocket, 0.030), 0.010, TAN, "leather", 8)
    both(k, door_card)

    # -- the dashboard --------------------------------------------------------------------------------------------------
    def dash(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        face = 0.36 - 0.05 * np.abs(y) ** 2.2
        body = slab_box(np.column_stack([x - face, y, z]), (0.035, -0.78, 0.60), (0.42, 0.78, 0.905), 0.055)
        brow = ell(P, (0.415, 0.36, 0.895), (0.165, 0.30, 0.080))  # the hood over the dials
        lip = slab_box(np.column_stack([x - face, y, z]), (-0.035, -0.79, 0.868), (0.30, 0.79, 0.912), 0.022)
        return smax(smin(smin(body, lip, 0.03), brow, 0.05), np.maximum(field(np.column_stack([x, y, np.minimum(z, 0.79)])) + 0.045, x - 0.575 + 0.20 * np.abs(y / 0.715) ** 2.2), 0.012)
    k.put(k.solid(dash, (0.20, -0.86, 0.55), (0.86, 0.86, 1.02), 0.012, 0.5), SOFT, "leather")
    F = 0.352
    k.stitch([(F - 0.030, y, 0.9145 - 0.0) for y in np.linspace(-0.72, 0.04, 40)])
    with k.on((F, 0, 0.775)):
        # x to the right: the driver is at x = -0.36
        ring = lambda x, y, r: np.column_stack([x + r * np.cos(t), y + r * np.sin(t)])
        dials = [(-0.445, 0.012, 0.062), (-0.275, 0.012, 0.062)]
        small = [(-0.105, 0.030, 0.036), (-0.010, 0.030, 0.036), (0.085, 0.030, 0.036)]
        vents = [(-0.625, 0.020, 0.050), (0.625, 0.020, 0.050)]
        board = [(-0.70, -0.055), (-0.695, 0.075), (-0.60, 0.086), (0.60, 0.086), (0.695, 0.075), (0.70, -0.055), (0.60, -0.080), (-0.60, -0.080)]
        loop = k.round_loop(board, 0.05, 6)
        k.plate(loop, 0.012, WALNUT, "wood", Matrix.Translation((0, 0, -0.006)), holes=[ring(*d)[::1] for d in dials + small + vents], bevel=0.003)
        edge = np.column_stack([loop, np.full(len(loop), 0.0)])
        k.tube(np.vstack([edge, edge[:1]]), 0.0035, SILVER, "chrome", 8, False)
        k.dial(*dials[0], figures=range(0, 9), title="TOURS x1000", ticks=40, hand=None, red=0.82)
        k.dial(*dials[1], figures=range(0, 241, 30), title="KM / H", ticks=48, hand=None)
        for (x, y, r), figs, name, hd in zip(small, (("C", "", "H"), ("0", "", "1"), ("0", "4", "8")), ("EAU", "ESSENCE", "HUILE"), (0.5, 0.72, 0.6)):
            k.dial(x, y, r, figs, name, -70, 70, 12, hand=hd)
        for x, y, r in vents:
            k.vent(x, y, 2 * r, round_=True)
        for i in range(5):  # toggles under the small dials
            k.toggle(-0.105 + i * 0.047, -0.042, i % 3 != 1, 0.0)
        for i, c in enumerate(("#46e08a", "#ffb02e", "#4aa8ff")):
            k.lamp(-0.36 + (i - 1) * 0.018, 0.066, 0.0045, c)
        # the glove box, its gap, its lock and the maker's word that names nothing
        k.tube(np.column_stack([np.vstack([q := rrect(0.40, 0.002, 0.34, 0.125, 0.018), q[:1]]), np.full(len(q) + 1, 0.0006)]), 0.0018, "#1a0d06", "plain", 6, False)
        k.knob(0.40, -0.035, 0.009, 0.008, SILVER)
        k.words("Cantilena", 0.40, 0.022, 0.020, SILVER, "chrome", 0.0022)
    # the middle: a screen in the leather, three knobs, the tunnel -----------------------------------------------------------
    k.put(k.solid(lambda P: smin(slab_box(P, (0.24, -0.135, 0.30), (0.46, 0.135, 0.685), 0.030), slab_box(P, (-0.80, -0.125, 0.22), (0.36, 0.125, 0.455), 0.040), 0.10), (-0.86, -0.2, 0.18), (0.52, 0.2, 0.74), 0.011, 0.45), TAN, "leather")
    with k.on((0.236, 0, 0.605), (-1, 0, 0.18)):
        k.lcd(0, 0.0, 0.20, 0.108, "map")
    with k.on((0.236, 0, 0.500), (-1, 0, 0.10)):
        k.flat(rrect(0, 0, 0.235, 0.058, 0.014), "#0f1012", "paint", 0.001)
        for i in (-1, 0, 1):
            k.knob(i * 0.076, 0, 0.019, 0.017)
            k.lathe([(0.001, 0.0245), (0.003, 0.0240), (0.003, 0.0215)], (i * 0.076, 0, 0), SILVER, "chrome", "Z", 28)
    k.plate(rrect(0, 0, 0.36, 0.175, 0.04), 0.006, WALNUT, "wood", Matrix.Translation((0.02, 0, 0.457)), bevel=0.002)
    k.gaiter(0.10, 0, 0.460, 0.062, 0.085, "#231a15")
    k.tube([(0.10, 0, 0.53), (0.092, 0, 0.585), (0.085, 0, 0.632)], 0.0062, SILVER, "chrome", 12)
    for n_ in ((0, 0, 1), (0, 0, -1)):
        k.dome((0.084, 0, 0.652), (0.026, 0.026, 0.027), "#4a2413", "wood", 26, 12, n_)
    with k.on((0.084, 0, 0.6795), (0, 0, 1), (1, 0, 0)):
        k.words("I-I-I", 0, 0, 0.008, CREAM)
    for i in range(3):
        k.toggle_at = None
        with k.on((-0.085 + i * 0.034, 0.055, 0.4605), (0, 0, 1), (1, 0, 0)):
            k.button(0, 0, 0.016, 0.024, "#1d1f23", "#ffdca8")
    k.pad((-0.62, -0.085, 0.440), (-0.22, 0.085, 0.515), TAN, r=0.030, step=0.010)
    k.stitch(smooth_path([(-0.60, -0.066, 0.513), (-0.24, -0.066, 0.513)], 2))
    k.stitch(smooth_path([(-0.60, 0.066, 0.513), (-0.24, 0.066, 0.513)], 2))
    k.tube(smooth_path([(-0.28, 0.105, 0.44), (-0.16, 0.105, 0.485), (-0.03, 0.105, 0.545)], 5), [0.011] * 6 + [0.014] * (len(smooth_path([(-0.28, 0.105, 0.44), (-0.16, 0.105, 0.485), (-0.03, 0.105, 0.545)], 5)) - 6), "#1b1c1f", "leather", 12)
    # the seats, the pedals, the column
    for y in (-0.36, 0.36):
        k.armchair(-0.42, y, 0.475, 0.50, TAN, CREAM, 20, high=0.52)
        k.box((-0.42, y, 0.325), (0.44, 0.40, 0.10), CARPET, "cloth", 0.02)
    for y, w_ in ((0.24, 0.05), (0.36, 0.07), (0.48, 0.07)):
        with k.on((0.50, y, 0.38), (-1, 0, 0.45)):
            k.box((0, 0, 0), (w_, 0.085, 0.010), "#c3c7cb", "steel", 0.004)
            for i in range(4):
                k.box((0, -0.028 + i * 0.019, 0.007), (w_ * 0.8, 0.007, 0.006), "#17181a", "rubber", 0.002)
        k.bar((0.51, y, 0.40), (0.60, y, 0.60), 0.008, "#2a2c30", "steel", 8)
    a = math.radians(WHEEL_LEAN)
    axis = np.array([math.cos(a), 0, -math.sin(a)])
    o = np.array(WHEEL_AT)
    k.tube([o + axis * 0.055, o + axis * 0.10, o + axis * 0.36], [0.036, 0.044, 0.050], SOFT, "leather", 24)
    for s_ in (-1, 1):  # the two stalks
        k.tube(smooth_path([o + axis * 0.085, o + axis * 0.08 + (0, s_ * 0.07, 0.012), o + axis * 0.06 + (0, s_ * 0.145, 0.030)], 5), [0.0065] * 6 + [0.009] * 5, "#17181b", "rubber", 10)
    # -- the windscreen: a frame of polished steel, its glass, the mirror, the wipers -----------------------------------------
    y = np.linspace(-1, 1, 41)
    base = np.column_stack([0.62 - 0.20 * np.abs(y) ** 2.2, 0.715 * y, 0.893 - 0.022 * np.abs(y) ** 3])
    head = np.column_stack([0.335 - 0.10 * np.abs(y) ** 2.4, 0.625 * y, 1.262 - 0.022 * np.abs(y) ** 3])
    t_ = np.linspace(0, 1, 9)[:, None, None]
    glass = base[None] * (1 - t_) + head[None] * t_ + np.array([0.030, 0, 0.0]) * (np.sin(np.pi * t_))
    n, m = glass.shape[:2]
    f = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(n - 1) for i in range(m - 1)]
    k.add(glass.reshape(-1, 3), f, "#cfe0e4", "glass")
    k.tube(head, 0.0125, SILVER, "chrome", 12)
    k.tube(base + (0, 0, 0.002), 0.011, "#141517", "rubber", 10)
    for e in (0, -1):
        k.tube(glass[:, e], np.linspace(0.017, 0.013, 9), SILVER, "chrome", 12)
    k.box((0.355, 0, 1.243), (0.05, 0.07, 0.012), SILVER, "chrome", 0.004)
    k.bar((0.345, 0, 1.24), (0.300, 0, 1.205), 0.006, SILVER, "chrome", 10)
    with k.on((0.290, 0, 1.190), (-0.985, 0.15, -0.09)):
        k.plate(rrect(0, 0, 0.225, 0.060, 0.026), 0.018, "#17181b", "plain", bevel=0.005)
        k.flat(rrect(0, 0, 0.212, 0.049, 0.021), "#c4d2dc", "chrome", 0.0096)
    for y0 in (0.10, -0.42):  # wipers asleep on the glass
        p0, p1 = np.array([0.655 - 0.02, y0, 0.905]), np.array([0.590, y0 + 0.40, 0.955])
        k.tube([p0, (p0 + p1) / 2 + (0.018, 0, 0.012), p1], [0.006, 0.0045, 0.0035], "#1d1f22", "steel", 8)
        k.box((0.598, y0 + 0.30, 0.945), (0.010, 0.40, 0.010), "#101112", "rubber", 0.002, ("X", 6))
    # -- behind the seats: hoops, the hood folded under its cover ------------------------------------------------------------
    for y0 in (-0.36, 0.36):
        k.tube(smooth_path([(-0.965, y0 - 0.17, 0.80), (-0.97, y0 - 0.165, 0.98), (-0.97, y0 - 0.10, 1.055), (-0.97, y0 + 0.10, 1.055), (-0.97, y0 + 0.165, 0.98), (-0.965, y0 + 0.17, 0.80)], 6), 0.018, SILVER, "chrome", 16)
    fold = lambda P: slab_box(P, (-1.30, -0.68, 0.80), (-0.985, 0.68, 0.955), 0.07) - 0.008 * np.abs(np.sin(P[:, 0] * 34 + np.sin(P[:, 1] * 3) * 0.6)) - 0.006 * np.sin(P[:, 1] * 9) * np.sin(P[:, 0] * 11)
    k.put(k.solid(fold, (-1.38, -0.75, 0.72), (-0.90, 0.75, 1.02), 0.013, 0.45), "#2b2420", "cloth")
    for y0 in (-0.42, 0.0, 0.42):
        k.webbing([(-0.975, y0, 0.86), (-1.02, y0, 0.968), (-1.15, y0, 0.978), (-1.28, y0, 0.958), (-1.32, y0, 0.87)], 0.030, TAN)
    # the plate, the seals along the doors
    k.box((-L / 2 - 0.012, 0, 0.47), (0.012, 0.52, 0.11), "#e8e6de", "paint", 0.004)
    with k.on((-L / 2 - 0.0185, 0, 0.47)):
        k.words("MW 440 LA", 0, 0, 0.062, BLACK, "plain", 0.0006)
    return k.done("ride_car", hollow=0.72, reach=0.6, rays=40)


def ride_wheel():
    """In the frame the app wants after the axes are turned: the face along -X (to the driver), up = +Z, centre at the origin."""
    k = Cabin()
    with k.on((0, 0, 0)):
        k.steering(0.185, "#4a2413", "wood", 3, hub="C")
    return k.done("ride_wheel", hollow=0.5, reach=0.1)


# -- the front saloon of a train without a driver ---------------------------------------------------------------------------
W_, F_, C_ = 1.42, 1.36, 3.50  # half width inside, floor above the rails, ceiling


def _side(z):
    """Half width of the saloon at a height: upright, then rolling into the ceiling."""
    z = np.asarray(z, float)
    t = np.clip((z - 2.72) / (C_ - 2.72), 0, 1)
    return W_ - 0.42 * (1 - np.sqrt(np.maximum(1 - t**2, 0)))


def ride_train():
    """The whole front car, 11.6 m of it, seen from the first seats behind the great pane: nothing of its outside is drawn."""
    k = Cabin()
    x0, x1 = -5.80, 5.72
    wall, dado, dark, seat = "#e4e0d6", "#b9b4a8", "#24272c", "#1f4d6b"
    # floor: speckled dark cloth of rubber, yellow warning strips at the doors, an aisle of ribs
    k.box(((x0 + x1) / 2, 0, F_ - 0.03), (x1 - x0, 2 * W_ + 0.1, 0.06), "#3a3f45", "rubber", 0.0)
    doors = (-3.9, 0.0, 3.0)
    for d in doors:
        for s in (-1, 1):
            k.box((d, s * (W_ - 0.09), F_ + 0.003), (1.36, 0.16, 0.006), "#e2b31c", "rubber", 0.002)
            for i in range(27):
                k.box((d - 0.65 + i * 0.05, s * (W_ - 0.09), F_ + 0.008), (0.014, 0.14, 0.006), "#c99c12", "rubber", 0.002)
    for i in range(-9, 10):
        k.box(((x0 + x1) / 2, i * 0.036, F_ + 0.002), (x1 - x0 - 0.2, 0.010, 0.004), "#4b5057", "rubber", 0.001)
    # walls: one skin a side with its windows, doors apart
    surf = lambda p: np.column_stack([p[:, 0], -_side(p[:, 1]), p[:, 1]])
    wins = [(-5.0, 1.0), (-2.55, 1.02), (-1.38, 1.02), (1.32, 1.0), (4.42, 1.16), (5.28, 0.0)]
    loops = [k.round_loop([(x - w / 2, 2.00), (x + w / 2, 2.00), (x + w / 2, 2.96), (x - w / 2, 2.96)], 0.10, 5) for x, w in wins if w]
    openings = [k.round_loop([(d - 0.67, F_ + 0.004), (d + 0.67, F_ + 0.004), (d + 0.67, 3.20), (d - 0.67, 3.20)], 0.05, 4) for d in doors]
    outer = k.round_loop([(x0, F_), (5.18, F_), (5.18, C_ - 0.02), (x0, C_ - 0.02)], 0.001, 2)

    def flank():
        k.skin(surf, outer, [*loops, *openings], wall, "paint", 0.12, inward=True, depth=0.0)
        for l in loops:
            n = lambda q, d: surf(q) + (0, d, 0)
            for a, b, c0, m0 in ((0.0, -0.075, "#2b2e33", "rubber"),):
                p, q = n(l, 0.004), n(l, b)
                m = len(l)
                k.add(np.vstack([p, q]), [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)], c0, m0)
                k.add(np.vstack([p, q]), [(i + m, (i + 1) % m + m, (i + 1) % m, i) for i in range(m)], c0, m0)
            r = n(l, 0.006)
            k.tube(np.vstack([r, r[:1]]), 0.012, "#c5cacf", "steel", 8, False)
            v, tri = k._cdt(grown(l, 0.004), [], 0.5)
            k.add(n(v, -0.06), tri[:, ::-1], "#dfe8ec", "glass")
        # wainscot of brushed steel, its rail, the warm line of light above the windows
        for a, b in zip([x0, *[d + 0.70 for d in doors]], [*[d - 0.70 for d in doors], x1]):
            if b - a > 0.3:
                k.box(((a + b) / 2, -W_ + 0.012, F_ + 0.23), (b - a, 0.02, 0.44), dado, "steel", 0.004)
                k.tube([(a, -W_ + 0.03, 1.93), (b, -W_ + 0.03, 1.93)], 0.011, "#c5cacf", "steel", 10)
        # the doors: two leaves in their frame, a tall pane each, black rubber where they meet
        for d in doors:
            for s in (-1, 1):
                cx = d + s * 0.335
                pane = k.round_loop([(cx - 0.215, 2.02), (cx + 0.215, 2.02), (cx + 0.215, 2.98), (cx - 0.215, 2.98)], 0.09, 5)
                leaf = k.round_loop([(cx - 0.33, F_ + 0.01), (cx + 0.33, F_ + 0.01), (cx + 0.33, 3.19), (cx - 0.33, 3.19)], 0.012, 3)
                sd = lambda q: surf(q) - (0, 0.035, 0)
                k.skin(sd, leaf, [pane], "#cfd4d8", "steel", 0.2, inward=True)
                p = sd(pane) + (0, 0.004, 0)
                k.tube(np.vstack([p, p[:1]]), 0.013, "#1b1c1f", "rubber", 8, False)
                v, tri = k._cdt(pane, [], 0.5)
                k.add(sd(v) - (0, 0.012, 0), tri[:, ::-1], "#dfe8ec", "glass")
                k.box((cx - s * 0.255, -W_ - 0.028 + 0.012, 1.72), (0.05, 0.014, 0.20), "#e2b31c", "paint", 0.004)
            k.box((d, -W_ - 0.026, (F_ + 3.1) / 2), (0.018, 0.02, 3.1 - F_), "#101113", "rubber", 0.004)
            p = surf(openings[doors.index(d)]) + (0, 0.006, 0)
            k.tube(np.vstack([p, p[:1]]), 0.016, "#aab0b5", "steel", 8, False)
            for s in (-1, 1):  # glass wings and poles on both sides of each door
                x = d + s * 0.80
                k.tube([(x, -W_ + 0.52, F_), (x, -W_ + 0.52, 3.32)], 0.0165, "#d5d9dc", "chrome", 14)
                wing = k.round_loop([(-W_ + 0.03, 1.66), (-W_ + 0.50, 1.66), (-W_ + 0.50, 2.62), (-W_ + 0.03, 2.62)], 0.08, 5)
                for f in (1, -1):
                    v, tri = k._cdt(wing, [], 1.0)
                    k.add(np.column_stack([np.full(len(v), x + f * 0.004), v]), tri if f > 0 else tri[:, ::-1], "#cfe2e6", "glass")
                q = np.column_stack([np.full(len(wing), x), wing])
                k.tube(np.vstack([q, q[:1]]), 0.009, "#d5d9dc", "chrome", 8, False)
            with k.on((d + 0.52, -W_ + 0.055, 3.10), (0, 1, 0)):
                k.box((0, 0, 0), (0.26, 0.07, 0.02), "#1b1c1f", "paint", 0.006)
                k.lamp(-0.09, 0, 0.012, "#ffb02e", 0.01)
                k.words("PORTE", 0.03, 0, 0.022, CREAM, "screen", 0.0115)
        # a map of the line above each window, a poster frame between two
        for x in (-4.9, -1.96, 1.40):
            with k.on((x, -float(_side(3.13)) + 0.030, 3.13), (0, 1, -0.32)):
                k.lcd(0, 0, 0.92, 0.155, "stops")
    both(k, flank)

    # the ceiling: panels, two long bands of light, grilles of air, loudspeakers, a hatch
    ys = np.linspace(-1.12, 1.12, 27)
    top = np.array([[(x, y, C_ + 0.02 - 0.035 * abs(y) ** 3) for y in ys] for x in np.linspace(x0, x1, 25)])
    n, m = top.shape[:2]
    k.add(top.reshape(-1, 3), [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(n - 1) for i in range(m - 1)], "#efece4", "paint")

    def ceiling():
        k.box(((x0 + x1) / 2, -0.60, C_ - 0.005), (x1 - x0 - 0.5, 0.19, 0.03), "#b9bec2", "steel", 0.006)
        k.box(((x0 + x1) / 2, -0.60, C_ - 0.022), (x1 - x0 - 0.56, 0.135, 0.012), "#fff0d2", "glow", 0.005)
        for x in np.arange(x0 + 0.6, x1 - 0.2, 0.96):
            k.box((x, -0.60, C_ - 0.024), (0.02, 0.19, 0.014), "#b9bec2", "steel", 0.003)
        for x in np.arange(x0 + 0.4, x1 - 0.3, 0.030):
            k.box((x, -0.36, C_ - 0.004), (0.016, 0.11, 0.012), "#34373b", "plain", 0.0)
        k.box(((x0 + x1) / 2, -0.36, C_ + 0.002), (x1 - x0 - 0.5, 0.15, 0.012), "#c9cdd0", "steel", 0.003)
        # the bar and its straps
        k.tube([(x0 + 0.3, -0.52, 3.24), (4.05, -0.52, 3.24), (4.20, -0.52, 3.30), (4.24, -0.52, 3.46)], 0.0165, "#d5d9dc", "chrome", 14)
        for x in np.arange(x0 + 0.7, 4.0, 0.9):
            k.tube([(x, -0.52, 3.24), (x, -0.52, C_ - 0.01)], 0.012, "#d5d9dc", "chrome", 10)
        for i, x in enumerate(np.arange(x0 + 0.55, 3.95, 0.30)):
            k.strap((x, -0.52, 3.228), "#efece2" if i % 6 else "#e2b31c", 0.20 + 0.012 * math.sin(i * 2.3))
        for d in doors:
            k.lathe([(C_ - 0.008, 0.075), (C_ - 0.020, 0.070), (C_ - 0.020, 0.0)], (d, -0.12, 0), "#c5cacf", "steel", "Z", 28)
    both(k, ceiling)
    # seats: along the walls between the doors, and the first row that looks ahead ---------------------------------------------
    fabric = ("#1f4d6b", "#245a7c", "#1a4460")

    def bench(a, b):
        n = max(1, round((b - a) / 0.46))
        w = (b - a) / n
        for i in range(n):
            x = a + w * (i + 0.5)

            def cup(P):
                q = P - np.array([x, -W_ + 0.03, F_])
                sit = slab_box(q, (-w / 2 + 0.012, 0.06, 0.40), (w / 2 - 0.012, 0.50, 0.465), 0.028) + 0.10 * np.maximum(0, 0.10 - np.abs(q[:, 0] / w) ** 2 * 0.4) * np.exp(-(((q[:, 1] - 0.27) / 0.16) ** 2)) * 0.9
                t = np.array([0, math.sin(0.20), math.cos(0.20)])
                b_ = np.column_stack([q[:, 0], q[:, 1] * math.cos(0.20) + (q[:, 2] - 0.42) * math.sin(0.20) * 1.0, -q[:, 1] * math.sin(0.20) + (q[:, 2] - 0.42) * math.cos(0.20)])
                back = slab_box(b_, (-w / 2 + 0.012, 0.03, 0.0), (w / 2 - 0.012, 0.115, 0.50), 0.030)
                return smin(sit, back, 0.05)
            k.put(k.solid(cup, (x - w / 2 - 0.03, -W_ - 0.05, F_ + 0.32), (x + w / 2 + 0.03, -W_ + 0.60, F_ + 1.0), 0.013, 0.45), fabric[i % 3], "cloth")
            for j in range(5):  # a pattern woven in the cloth
                for q in range(3):
                    k.box((x - w * 0.32 + j * w * 0.16, -W_ + 0.24 + q * 0.09, F_ + 0.4655), (0.022, 0.008, 0.0015), "#e9a23b" if (j + q + i) % 3 == 0 else "#7fb6d6", "cloth", 0.0)
        k.box(((a + b) / 2, -W_ + 0.28, F_ + 0.36), (b - a - 0.02, 0.36, 0.07), "#c5cacf", "steel", 0.012)
        k.box(((a + b) / 2, -W_ + 0.10, F_ + 0.18), (b - a - 0.10, 0.14, 0.34), "#4b5057", "paint", 0.02)
    spans = [(-5.70, -4.75), (-3.05, -0.86), (0.86, 2.14)]
    both(k, lambda: [bench(*s) for s in spans])
    for y in (-0.87, -0.40, 0.40, 0.87):
        k.armchair(4.06, y, F_ + 0.47, 0.45, "#1f4d6b", "#e9a23b", 14, head=True, belt=False, high=0.58, matter="cloth", step=0.013, shell="#c5cacf")
        k.box((4.02, y, F_ + 0.22), (0.10, 0.10, 0.40), "#8d9297", "steel", 0.02)
    for s in (-1, 1):  # the handle on the shoulder of the first seats
        k.tube(smooth_path([(3.70, s * 0.18, F_ + 0.98), (3.685, s * 0.18, F_ + 1.12), (3.685, s * 0.18 + s * 0.20, F_ + 1.12), (3.70, s * 0.38, F_ + 0.98)], 5), 0.012, "#e2b31c", "paint", 12)
    # the front: a great curved pane, its console with the lit line, the grab rail, the wiper ------------------------------------
    yy = np.linspace(-1, 1, 33)
    bow = lambda y, z: x1 + 0.02 - 0.30 * np.abs(y) ** 2.6 - 0.26 * np.clip((z - 2.05) / 1.35, 0, 1) ** 1.5
    zz = np.linspace(2.02, 3.36, 13)
    side = lambda z: _side(z) - 0.10
    g = np.array([[(bow(y, z), y * side(z), z) for y in yy] for z in zz])
    n, m = g.shape[:2]
    k.add(g.reshape(-1, 3), [(j * m + i, (j + 1) * m + i, (j + 1) * m + i + 1, j * m + i + 1) for j in range(n - 1) for i in range(m - 1)], "#dfe8ec", "glass")
    for row, r in ((g[0], 0.030), (g[-1], 0.034)):
        k.tube(row, r, dark, "rubber", 10)
    for e in (0, -1):
        k.tube(g[:, e], 0.052, dark, "paint", 12)
    k.rows([np.array([(bow(y, 3.36) - 0.02, y * side(3.36), 3.36) for y in yy]), np.array([(bow(y, 3.40) - 0.34, y * 1.02, C_ + 0.01) for y in yy])], "#cfd0cb", "paint", closed=False, inward=True)
    for e in (-1, 1):  # the corner posts back to the side walls
        k.rows([np.array([(bow(e, z) + 0.02, e * side(z), z) for z in zz]), np.array([(5.16, e * (_side(z) - 0.004), z) for z in zz])], dark, "paint", closed=False, inward=e < 0)
        k.rows([np.array([(bow(e, z) + 0.02, e * side(z), z) for z in zz]), np.array([(5.16, e * (_side(z) - 0.004), z) for z in zz])], dark, "paint", closed=False, inward=e > 0)
    desk = lambda P: smax(slab_box(P, (4.98, -1.36, F_), (5.9, 1.36, 2.06), 0.09), np.maximum(P[:, 0] - bow(P[:, 1] / 1.40, 0 * P[:, 0]) - 0.02, 0.72 * (P[:, 2] - 2.04) - 0.70 * (P[:, 0] - 5.26)), 0.05)
    k.put(k.solid(desk, (4.9, -1.45, F_ - 0.05), (5.95, 1.45, 2.15), 0.022, 0.4), "#2a2e34", "paint")
    k.tube(smooth_path([(5.02, -1.18, 1.80), (4.93, -1.10, 1.92), (4.93, 1.10, 1.92), (5.02, 1.18, 1.80)], 5), 0.0165, "#d5d9dc", "chrome", 14)
    for y in (-0.55, 0.0, 0.55):
        k.tube([(4.93, y, 1.92), (5.08, y, 1.86)], 0.011, "#d5d9dc", "chrome", 10)
    with k.on((5.135, 0, 1.965), (-0.72, 0, 0.70)):
        k.lcd(0, 0, 0.86, 0.15, "stops")
        k.lcd(-0.72, 0, 0.26, 0.15, "map", seed=4)
        k.lcd(0.72, 0, 0.26, 0.15, "bars", seed=6)
        for i in range(7):
            k.lamp(0.50 + (i % 2) * 0.03, -0.055 + i * 0.018, 0.0055, ("#46e08a", "#ffb02e", "#4aa8ff")[i % 3], 0.0)
    k.tube(np.array([(bow(y, 2.03) - 0.055, y * side(2.03), 2.055) for y in yy]), 0.006, "#ffd9a0", "glow", 8)
    k.tube([(bow(-0.5, 2.05) + 0.03, -0.62, 2.045), (bow(0, 2.06) + 0.035, 0.0, 2.075), (bow(0.5, 2.05) + 0.03, 0.62, 2.045)], [0.010, 0.008, 0.005], "#17181a", "steel", 8)  # the wiper, asleep
    # the far end: a wall, its glazed door to the next car, the fire extinguisher, the plate of the maker
    ends = np.vstack([[(-_side(z), z) for z in np.linspace(F_, C_, 20)], [(_side(z), z) for z in np.linspace(C_, F_, 20)]])
    door = k.round_loop([(-0.40, F_ + 0.01), (0.40, F_ + 0.01), (0.40, 3.24), (-0.40, 3.24)], 0.07, 5)
    pane = k.round_loop([(-0.28, 2.02), (0.28, 2.02), (0.28, 3.05), (-0.28, 3.05)], 0.10, 5)
    aft = lambda q: np.column_stack([np.full(len(q), x0), q])
    k.skin(aft, ends[::-1], [door], wall, "paint", 0.4)
    k.skin(lambda q: aft(q) - (0.03, 0, 0), door, [pane], "#cfd4d8", "steel", 0.4)
    k.pane(lambda q: aft(q) - (0.045, 0, 0), pane, 0.0, "#dfe8ec")
    for l in (door, pane):
        q = aft(l) + (0.004, 0, 0)
        k.tube(np.vstack([q, q[:1]]), 0.013, "#1b1c1f", "rubber", 8, False)
    k.tube([(x0 + 0.05, 0.31, 2.0), (x0 + 0.05, 0.31, 2.36)], 0.011, "#d5d9dc", "chrome", 10)
    k.lathe([(F_ + 0.30, 0.0), (F_ + 0.31, 0.062), (F_ + 0.74, 0.062), (F_ + 0.80, 0.03), (F_ + 0.86, 0.02), (F_ + 0.86, 0)], (x0 + 0.12, 0.86, 0), "#c4261d", "paint", "Z", 24)
    with k.on((x0 + 0.01, 0.0, 3.36), (1, 0, 0)):
        k.words("LIGNE MELODIE", 0, 0, 0.055, "#24272c", "paint", 0.002)
    return k.done("ride_train", hollow=0.62, reach=0.7, rays=32)


# -- the cabin of the cable car ----------------------------------------------------------------------------------------------
def ride_cable():
    """2.40 x 1.96 m, walls that lean out down to the waist: panes nearly down to the floor, two benches of slatted ash, a floor of ribbed aluminium."""
    k = Cabin()
    hx, hy, z0, z1 = 1.20, 0.98, 0.06, 2.06
    lean = lambda z: 1 - 0.13 * np.clip((np.asarray(z, float) - 0.85) / (z1 - 0.85), 0, 1) - 0.10 * np.clip((0.85 - np.asarray(z, float)) / 0.85, 0, 1)
    base = k.round_loop([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], 0.26, 8)
    ring = lambda z, out=0.0: np.column_stack([base * (lean(z) + out), np.full(len(base), z)])
    # floor and the shell below the panes
    k.lid(ring(z0), "#565b61", "steel")
    for i in range(-11, 12):
        w = hx * 0.86
        k.box((0, i * 0.075, z0 + 0.004), (2 * w, 0.030, 0.007), "#8b9197", "steel", 0.002)
    k.rows([ring(z) for z in (z0, 0.20, 0.36, 0.52)], "#e6e2d7", "paint", inward=True)
    k.rows([ring(z, 0.03) for z in (z0 - 0.02, 0.20, 0.36, 0.52)], RED, "paint")
    for z, c, r in ((0.54, "#c9cdd2", 0.024), (0.13, "#4b5057", 0.012)):
        p = ring(z, 0.005)
        k.tube(np.vstack([p, p[:1]]), r, c, "steel", 10, False)
    # posts and panes: the corners stay open to the view, the glass is bent round them
    zs = np.linspace(0.55, 1.86, 9)
    skin = np.array([ring(z, 0.012) for z in zs])
    m = len(base)
    f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(len(zs) - 1) for i in range(m)]
    k.add(skin.reshape(-1, 3), [q[::-1] for q in f], "#dfe8ec", "glass")
    p = ring(1.88, 0.006)
    k.tube(np.vstack([p, p[:1]]), 0.030, "#c9cdd2", "steel", 12, False)
    for x, y in ((-0.62, -1), (0.62, -1), (-0.62, 1), (0.62, 1), (1, -0.42), (1, 0.42), (-1, -0.42), (-1, 0.42)):
        q = np.array([[(x if abs(x) < 1 else x * hx) * (1 if abs(x) < 1 else lean(z)), (y if abs(y) < 1 else y * hy) * (1 if abs(y) < 1 else lean(z)), z] for z in np.linspace(0.52, 1.90, 9)])
        k.tube(q, 0.017, "#c9cdd2", "steel", 10)
        k.tube(q * (1.012, 1.012, 1), 0.024, "#17181b", "rubber", 8)
    # the door on the right: two leaves, their black joint, the lever
    for s in (-1, 1):
        q = np.array([[s * 0.022, -hy * lean(z), z] for z in np.linspace(0.12, 1.88, 9)])
        k.tube(q, 0.016, "#17181b", "rubber", 8)
    k.box((0.10, -hy * float(lean(0.95)) + 0.035, 0.98), (0.03, 0.03, 0.26), "#e2b31c", "paint", 0.008)
    # the roof: a white dome, a ring of light, the vents, the hatch, the bars and their straps
    rr = [(1.88, 0.0), (1.97, -0.045), (2.03, -0.14), (2.065, -0.32), (2.075, -0.60)]
    k.rows([np.column_stack([base * max(lean(z) + o, 0.02), np.full(m, z)]) for z, o in rr], "#efece4", "paint", inward=True)
    k.lid(np.column_stack([base * (lean(2.075) - 0.60), np.full(m, 2.075)]), "#efece4", "paint", (0, 0, -1))
    q = np.column_stack([base * 0.70, np.full(m, 2.035)])
    k.tube(np.vstack([q, q[:1]]), 0.013, "#fff0d2", "glow", 10, False)
    k.lathe([(2.045, 0.20), (2.030, 0.19), (2.030, 0.0)], (0, 0, 0), "#c9cdd2", "steel", "Z", 40)
    for i in range(6):
        a = i * math.tau / 6
        k.box((math.cos(a) * 0.12, math.sin(a) * 0.12, 2.027), (0.07, 0.014, 0.004), "#17181b", "plain", 0.001, ("Z", math.degrees(a)))
    for s in (-1, 1):
        k.tube(smooth_path([(-0.86, s * 0.40, 2.05), (-0.84, s * 0.40, 1.94), (0.84, s * 0.40, 1.94), (0.86, s * 0.40, 2.05)], 5), 0.0125, "#d5d9dc", "chrome", 12)
        for x in (-0.6, -0.2, 0.2, 0.6):
            k.strap((x, s * 0.40, 1.93), "#a4602f", 0.17)
    # the pole, the two benches along the ends, slats of ash on steel brackets
    k.tube([(0.0, 0.0, z0), (0.0, 0.0, 2.03)], 0.018, "#d5d9dc", "chrome", 16)
    for z in (z0 + 0.004, 2.022):
        k.lathe([(z, 0.055), (z + 0.010, 0.050), (z + 0.012, 0.0)] if z < 1 else [(z + 0.012, 0.055), (z, 0.050), (z, 0.0)], (0, 0, 0), "#c9cdd2", "steel", "Z", 28)

    def bench():
        for i in range(6):
            k.box((-1.00 + i * 0.066, 0, 0.475 - 0.004 * math.sin(i / 5 * math.pi)), (0.054, 1.36, 0.026), ("#b98a55", "#b0804b", "#c1935e")[i % 3], "wood", 0.007)
        for i in range(3):
            k.box((-1.075 - 0.004 * i, 0, 0.585 + i * 0.075), (0.022, 1.36, 0.058), ("#b98a55", "#c1935e", "#b0804b")[i], "wood", 0.007, ("Y", -9))
        for y in (-0.5, 0.0, 0.5):
            k.tube(smooth_path([(-1.06, y, 0.12), (-0.98, y, 0.20), (-0.70, y, 0.44), (-0.68, y, 0.462), (-1.02, y, 0.462), (-1.09, y, 0.76)], 4), 0.013, "#4b5057", "steel", 10)
    k.place(bench)
    k.place(bench, turn=180)
    # small things: plate of rules, a window that slides, the lamp of the call, the wood under the hand
    with k.on((0.0, hy * float(lean(0.36)) - 0.012, 0.34), (0, -1, 0)):
        k.box((0, 0, 0), (0.42, 0.20, 0.008), "#24272c", "paint", 0.003)
        k.words("8 PERSONNES", 0, 0.045, 0.030, CREAM, "plain", 0.0045)
        k.words("640 KG", 0, -0.005, 0.030, CREAM, "plain", 0.0045)
        k.words("CABINE 07", 0, -0.055, 0.024, "#e2b31c", "plain", 0.0045)
    with k.on((0.36, -hy * float(lean(0.36)) + 0.012, 0.36), (0, 1, 0)):
        k.box((0, 0, 0), (0.12, 0.16, 0.012), "#c9cdd2", "steel", 0.004)
        k.grill(0, 0.03, 0.030)
        k.button(0, -0.045, 0.034, 0.034, "#c4261d", None, 0.006)
    for s in (-1, 1):
        y = s * (hy * float(lean(0.92)) - 0.03)
        k.tube(smooth_path([(-0.52, y, 0.92), (-0.46, y - s * 0.05, 0.92), (0.46, y - s * 0.05, 0.92), (0.52, y, 0.92)], 5), 0.017, "#8a5a30", "wood", 14)
        for x in (-0.44, 0.44):
            k.lathe([(-0.02, 0.0215), (0.02, 0.0215)], (x, y - s * 0.05, 0.92), "#c9cdd2", "steel", "X", 18)
    # over the roof, seen through nothing but part of the shadow: the hanger and its grip
    k.rows([np.column_stack([base * (float(lean(1.9)) + o), np.full(m, z)]) for z, o in ((1.86, 0.035), (2.0, 0.0), (2.09, -0.12), (2.13, -0.4))], RED, "paint")
    k.lid(np.column_stack([base * (float(lean(1.9)) - 0.4), np.full(m, 2.13)]), RED, "paint")
    k.tube([(0, 0, 2.12), (0, 0.0, 2.80)], 0.045, "#8d9297", "steel", 14)
    return k.done("ride_cable", hollow=0.62, reach=0.6, rays=36)


# -- the basket of the balloon, and the envelope from within --------------------------------------------------------------------
def ride_balloon():
    k = Cabin()
    pal = ["#c8342b", "#e9862f", "#f2c23c", "#f4ead0", "#2f8f8a", "#24558f"]
    hx, hy = 0.85, 0.64
    loop = k.round_loop([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], 0.18, 6)
    k.wicker(loop, 0.06, 1.10, 0.0105, 0.055)
    k.lid(np.column_stack([loop * 0.97, np.full(len(loop), 0.07)]), "#7b5433", "wood")
    for i in range(-5, 6):  # boards of the floor
        k.box((0, i * 0.105, 0.078), (2 * hx * 0.93, 0.098, 0.014), ("#8a6038", "#7e5631", "#94683f")[i % 3], "wood", 0.003)
    # the rim: suede over foam, sewn, with its rope handles; pads and pockets on the inside
    dense = resample(loop, 0.04)
    rim = np.column_stack([dense * 0.995, np.full(len(dense), 1.135)])
    k.tube(np.vstack([rim, rim[:1]]), 0.052 + 0.0025 * np.cos(np.arange(len(rim) + 1) * 0.9), "#6b3d22", "leather", 14, False)
    inn = np.column_stack([dense * 0.94, np.full(len(dense), 1.105)])
    k.stitch(np.vstack([inn, inn[:1]]), "#e9d8b6", 0.012, 0.009, 0.0016)
    skirt = [np.column_stack([dense * s, np.full(len(dense), z)]) for s, z in ((0.947, 1.12), (0.962, 1.03), (0.958, 0.93))]
    k.rows(skirt, "#6b3d22", "leather", inward=True)
    for x, y, t in ((0.30, -hy, 0), (-0.42, -hy, 0), (0.30, hy, 180), (-0.42, hy, 180), (hx, 0.0, 90)):
        q = np.array([(-0.13, 0, 0), (-0.11, 0.035, -0.09), (0, 0.045, -0.13), (0.11, 0.035, -0.09), (0.13, 0, 0)])
        a = math.radians(t)
        R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        k.tube(smooth_path(q @ R.T + (x * 0.93, y * 0.93, 0.86), 6), 0.013, "#c9b184", "cloth", 10)
    # two bottles of propane in padded jackets with their straps, their taps, their hoses
    for x, y in ((-0.60, -0.38), (-0.60, 0.38), (0.60, 0.38)):
        k.lathe([(0.09, 0.0), (0.09, 0.150), (0.13, 0.165), (0.74, 0.165), (0.80, 0.150), (0.83, 0.09), (0.83, 0)], (x, y, 0), "#5a3a28", "leather", "Z", 32)
        for i in range(12):
            a = i * math.tau / 12
            k.stitch([(x + math.cos(a) * 0.1662, y + math.sin(a) * 0.1662, z) for z in np.linspace(0.16, 0.72, 20)], "#e9d8b6", 0.012, 0.010, 0.0012)
        for z in (0.28, 0.58):
            k.lathe([(z, 0.168), (z + 0.004, 0.1705), (z + 0.040, 0.1705), (z + 0.044, 0.168)], (x, y, 0), "#e07a1f", "cloth", "Z", 32)
            k.box((x + 0.12, y - math.copysign(0.12, y), z + 0.022), (0.05, 0.05, 0.05), "#c9cdd2", "steel", 0.008, ("Z", 45))
        k.lathe([(0.82, 0.075), (0.93, 0.075), (0.94, 0.068), (0.94, 0.062)], (x, y, 0), "#b9bec2", "steel", "Z", 28)
        k.lathe([(0.82, 0.02), (0.90, 0.02), (0.90, 0.034), (0.925, 0.034), (0.925, 0)], (x, y, 0), "#c9a13b", "chrome", "Z", 16)
        k.box((x, y, 0.945), (0.10, 0.020, 0.012), "#c4261d", "paint", 0.004, ("Z", 25))
        s = np.sign(y)
        k.tube(smooth_path([(x, y, 0.90), (x * 1.08, y * 1.12, 1.02), (x * 1.10, y * 1.12, 1.30), (x * 0.95, y * 1.0, 1.9), (x * 0.72, y * 0.82, 2.40), (x * 0.3, y * 0.4, 2.52)], 6), 0.0095, "#17181b", "rubber", 10)
    # instruments hung on the rim: height, climb, the warmth of the crown
    with k.on((0.735, -0.10, 1.03), (-1, 0, 0.25)):
        k.box((0, 0, -0.040), (0.44, 0.165, 0.05), "#4a2413", "leather", 0.014)
        k.dial(-0.140, 0, 0.062, range(0, 10), "ALT  x100 M", hand=0.42)
        k.dial(0.0, 0, 0.062, ("-6", "-3", "0", "3", "6"), "M / S", hand=0.58)
        k.dial(0.140, 0, 0.062, ("0", "40", "80", "120"), "DEG C", ticks=12, hand=0.70, red=0.85)
    k.tube(smooth_path([(0.80, 0.22, 1.18), (0.74, 0.24, 1.10), (0.72, 0.26, 0.92), (0.74, 0.30, 0.70)], 5), 0.004, "#c9a13b", "cloth", 8)  # the cord of the vent
    k.box((-0.05, -0.560, 0.70), (0.46, 0.045, 0.34), "#c9b184", "cloth", 0.018)  # a satchel with its map
    k.box((-0.05, -0.530, 0.79), (0.47, 0.020, 0.17), "#b39a6b", "cloth", 0.008)
    k.box((0.0, -0.545, 0.90), (0.26, 0.012, 0.10), "#efe8d6", "plain", 0.002, ("Y", 5))
    # the frame of the burner: four posts in padded sleeves, the ring of steel, two burners with their coils
    bx, by, bz = 0.50, 0.38, 2.42
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = np.array([sx * hx * 0.92, sy * hy * 0.92, 1.14]), np.array([sx * bx, sy * by, bz])
            path = np.array([a + (b - a) * t for t in np.linspace(0, 1, 14)])
            k.tube(path, 0.034 + 0.003 * np.cos(np.arange(14) * 2.2), "#6b3d22", "leather", 14)
            d = (b - a) / np.linalg.norm(b - a)
            n = np.cross(d, (0, 0, 1))
            n /= np.linalg.norm(n)
            k.stitch([p - n * np.sign(sx * sy) * 0.0375 for p in path], "#e9d8b6", 0.016, 0.012, 0.0014)
            k.webbing([a - (0, 0, 0.95), a - (0, 0, 0.3), a + d * 0.05], 0.03, "#c9b184")
            for t in (-0.32, -0.1, 0.1, 0.32):
                u = math.atan2(sy, sx) + t
                e = np.array([math.cos(u) * 1.14, math.sin(u) * 1.14, 4.50])
                k.line(b, e, 0.0, 0.0045, "#9aa0a5", "steel", 3)
            t = np.linspace(0, math.tau, 21)
            k.tube(np.column_stack([b[0] + 0.026 * np.cos(t), np.full(21, b[1]), b[2] + 0.055 + 0.042 * np.sin(t)]), 0.006, "#d5d9dc", "chrome", 8, False)
    frame = k.round_loop([(-bx, -by), (bx, -by), (bx, by), (-bx, by)], 0.09, 6)
    for z in (bz, bz + 0.055):
        p = np.column_stack([frame, np.full(len(frame), z)])
        k.tube(np.vstack([p, p[:1]]), 0.017, "#c9cdd2", "steel", 12, False)
    for x in (-0.17, 0.17):
        k.tube([(x, -by, bz + 0.03), (x, by, bz + 0.03)], 0.014, "#c9cdd2", "steel", 12)
    for y in (-0.17, 0.17):
        k.box((0, y, bz + 0.03), (0.34, 0.09, 0.07), "#24272c", "paint", 0.012)
        for i in range(9):  # the coils where the gas warms
            t = np.linspace(0, math.tau, 33)
            r = 0.128 + 0.004 * (i % 2)
            k.tube(np.column_stack([r * np.cos(t), y + r * np.sin(t), np.full(33, bz + 0.11 + i * 0.030)]), 0.0095, "#c58b4e" if i > 5 else "#cfd3d6", "steel", 8, False)
        k.lathe([(bz + 0.09, 0.105), (bz + 0.36, 0.118)], (0, y, 0), "#8d9297", "steel", "Z", 32, inside=True)
        k.lathe([(bz + 0.10, 0.0), (bz + 0.10, 0.075), (bz + 0.13, 0.075), (bz + 0.13, 0)], (0, y, 0), "#c9a13b", "chrome", "Z", 28)
        k.box((0.22, y, bz - 0.03), (0.16, 0.018, 0.014), "#c4261d" if y < 0 else "#2f6fb0", "paint", 0.005)  # the levers one squeezes
        k.box((0.22, y, bz - 0.055), (0.14, 0.016, 0.010), "#17181b", "rubber", 0.004, ("Y", 9))
    # the envelope from within (thin cloth: the app lets the sun through), its load tapes, the scoop, the crown and its vent
    n = 24
    prof = [(1.15, 5.6), (1.9, 6.6), (3.2, 8.3), (4.7, 10.5), (6.0, 13.0), (6.9, 15.7), (7.15, 18.2), (6.75, 20.6), (5.7, 22.6), (4.1, 24.0), (2.2, 24.75), (0.0, 25.0)]
    pr = smooth_path(prof, 4)
    m = 7
    for g in range(n):
        a = (g + np.linspace(0, 1, m)) * math.tau / n
        puff = 1 + 0.030 * np.sin(np.linspace(0, math.pi, m))
        grid = np.array([np.column_stack([np.cos(a) * r * puff, np.sin(a) * r * puff, np.full(m, z)]) for r, z in pr])
        cells: dict = {}
        for j in range(len(pr) - 1):
            wave = (j + abs((g % 6) - 3) * 2) // 5
            cells.setdefault(pal[wave % len(pal)], []).extend((j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for i in range(m - 1))
        v = grid.reshape(-1, 3)
        for col, f in cells.items():
            k.add(v, [q[::-1] for q in f], col, "cloth")
            k.add(v * (1.004, 1.004, 1), f, col, "cloth")
        k.tube(grid[:, 0] * (0.996, 0.996, 1), 0.016, "#efe8d6", "leather", 4)
    for i in range(2, len(pr) - 3, 3):  # tapes that go round
        t = np.linspace(0, math.tau, 97)
        k.tube(np.column_stack([np.cos(t) * pr[i][0] * 0.997, np.sin(t) * pr[i][0] * 0.997, np.full(97, pr[i][1])]), 0.010, "#efe8d6", "leather", 4, False)
    t = np.linspace(0, math.tau, 97)
    k.tube(np.column_stack([np.cos(t) * 2.2, np.sin(t) * 2.2, np.full(97, 24.70)]), 0.03, "#24272c", "leather", 6, False)
    for i in range(12):
        a = i * math.tau / 12
        k.line((math.cos(a) * 2.2, math.sin(a) * 2.2, 24.70), (0, 0, 21.8), 0.0, 0.010, "#efe8d6", "leather", 3)
    k.line((0, 0, 21.8), (0.72, 0.26, 1.2), 0.0, 0.006, "#c4261d", "leather", 8)
    for i in range(24):
        a0, a1 = i * math.tau / 24, (i + 1) * math.tau / 24
        p = [(math.cos(a0) * 1.05, math.sin(a0) * 1.05, 4.55), (math.cos(a1) * 1.05, math.sin(a1) * 1.05, 4.55), (math.cos(a1) * 1.17, math.sin(a1) * 1.17, 5.62), (math.cos(a0) * 1.17, math.sin(a0) * 1.17, 5.62)]
        col = pal[0] if i % 2 else pal[3]
        k.add(p, [(0, 1, 2, 3)], col, "cloth")
        k.add(p, [(3, 2, 1, 0)], col, "cloth")
    return k.done("ride_balloon", hollow=0.62, reach=0.45, rays=36)


# -- aircraft --------------------------------------------------------------------------------------------------------------------
def nacelle(k, field, lo, hi, room, glass, out, inn, step=0.015, thick=0.035, cord=None, keep=0.5, rubber=0.021):
    """The fore part of a fuselage, hollow. `glass(P)` is negative where the wall is a pane: a volume, not a drawing thrown on the side, so
    that a windscreen wraps round the nose with a clean edge. `out` is its paint, `inn` what lines it: from the seat one sees both. `cord`: step of
    the rubber, 1.2 cm at most or it comes out torn. `keep`: share of the triangles left, 0.18 for a body of 10 m, with a
    `rubber` thicker by a few millimetres to hide the edge of the wall."""
    shell = lambda P: np.maximum(field(P), -smax(field(P) + thick, room(P), 0.03))
    wall = lambda P: smax(shell(P), -glass(P), 0.006)
    s = k.solid(wall, lo, hi, step, keep)
    s.field = field
    k.put(s, out, "paint", (inn, "cloth"), 0.003)
    ring = lambda P: np.hypot(glass(P) - 0.002, field(P) + thick / 2) - rubber  # the rubber round every pane: a cord along its edge
    k.put(k.solid(ring, lo, hi, cord or step * 0.6, 0.44 * keep), "#17181b", "rubber")
    pane = k.solid(lambda P: np.maximum(field(P) + 0.014, glass(P) - 0.004), lo, hi, step, keep)
    on = np.abs(field(pane.v) + 0.014) < 0.003
    pane.f = pane.f[on[pane.f].all(1)]  # one sheet: two faces a few millimetres apart would cross each other
    k.put(pane, "#dfe8ec", "glass")


def headset(k, p, color="#2f6f5b") -> None:
    """Two green shells on a sprung band, a microphone on its stalk, hung on a hook at `p`."""
    x, y, z = p
    t = np.linspace(0, math.pi, 15)
    k.tube(np.column_stack([np.full(15, x), y + 0.075 * np.cos(t), z - 0.075 + 0.075 * np.sin(t)]), 0.006, "#17181b", "leather", 8)
    for s in (-1, 1):
        k.dome((x, y + s * 0.080, z - 0.105), (0.034, 0.044, 0.026), color, "paint", 20, 7, (0, s, 0))
        k.lathe([(0, 0.032), (s * -0.020, 0.036), (s * -0.024, 0.022)][:: 1 if s < 0 else -1], (x, y + s * 0.080, z - 0.105), "#17181b", "leather", "Y", 20)
    k.tube(smooth_path([(x, y + 0.085, z - 0.12), (x + 0.03, y + 0.075, z - 0.17), (x + 0.07, y + 0.02, z - 0.185)], 5), 0.0028, "#17181b", "rubber", 6)
    k.dome((x + 0.07, y + 0.015, z - 0.185), (0.011, 0.016, 0.011), "#17181b", "cloth", 10, 5)


def ride_heli():
    """The four-seater of the city (`heli_city`) from its right-hand seat: the glass comes down to the feet, the pedestal stands between the pilots."""
    k = Cabin()
    def field(P):
        d = ell(P, (1.35, 0, 1.55), (2.05, 0.80, 0.88))
        d = smin(d, chain(P, [(0.4, 0, 1.75, 0.72), (-1.0, 0, 1.92, 0.55)], 5), 0.25)
        d = smin(d, slab_box(P, (-1.5, -0.42, 2.0), (1.0, 0.42, 2.72), 0.20), 0.25)
        return smax(smax(d, 0.72 - P[:, 2], 0.18), -0.62 - P[:, 0], 0.02)
    room = lambda P: slab_box(P, (-0.50, -0.9, 0.92), (3.3, 0.9, 2.32), 0.08)
    def glass(P):
        ay = np.abs(P[:, 1])
        nose = smax(slab_box(P, (1.46, -1.2, 1.20), (4.0, 1.2, 2.33), 0.10), 0.026 - ay, 0.03)
        door = smax(slab_box(P, (0.06, -1.2, 1.38), (1.30, 1.2, 2.20), 0.10), 0.35 - ay, 0.03)
        feet = np.maximum(slab_box(np.column_stack([P[:, 0], ay, P[:, 2]]), (2.2, 0.07, 0.70), (4.0, 0.47, 1.13), 0.07), 2.45 - P[:, 0])
        return np.minimum(np.minimum(nose, door), feet)
    nacelle(k, field, (-0.7, -1.0, 0.5), (3.6, 1.0, 3.0), room, glass, "#17335f", "#565b62")
    # floor, seats, headsets
    k.box((1.2, 0, 0.925), (3.0, 1.2, 0.03), "#2a2d31", "rubber", 0.004)
    for x in (1.42, 0.22):
        for y in (-0.33, 0.33):
            k.armchair(x, y, 1.24, 0.47, "#7a4a2a", "#e9d8b6", 12, head=True, belt=True, high=0.52)
            k.sitter({(1, 1): "crew_stick", (1, -1): "crew_stick", (0, 1): "guest_dreamer", (0, -1): "guest_window"}[int(x > 1), 1 if y > 0 else -1], x, y, 1.24, look=0 if x > 1 else 55 * (1 if y > 0 else -1))
            k.box((x + 0.02, y, 1.04), (0.36, 0.36, 0.22), "#24272c", "paint", 0.03)
    for y in (-0.10, 0.10):
        headset(k, (1.12, y, 2.20))
    # the panel under its hood, the pedestal between the knees
    hood = lambda P: smin(slab_box(P, (2.12, -0.36, 1.36), (2.62, 0.36, 1.595), 0.05), slab_box(P, (1.42, -0.105, 0.92), (2.40, 0.105, 1.26), 0.04), 0.10)
    k.put(k.solid(lambda P: smax(hood(P), field(P) + 0.05, 0.02), (1.3, -0.45, 0.85), (2.75, 0.45, 1.68), 0.012, 0.45), "#1b1c1f", "leather")
    with k.on((2.112, 0, 1.475), (-1, 0, 0.10)):
        k.plate(k.round_loop([(-0.345, -0.10), (0.345, -0.10), (0.345, 0.105), (-0.345, 0.105)], 0.04, 5), 0.014, "#2c2f34", "paint", Matrix.Translation((0, 0, 0.0)), bevel=0.003)
    with k.on((2.102, 0, 1.475), (-1, 0, 0.10)):
        k.lcd(-0.20, 0.0, 0.20, 0.155, "horizon")
        k.lcd(0.20, 0.0, 0.20, 0.155, "map", seed=8)
    with k.on((2.088, 0, 1.475), (-1, 0, 0.10)):
        k.dial(0, 0.050, 0.043, range(0, 10), "ALT", hand=0.4)
        k.dial(0, -0.047, 0.043, range(0, 5), "ROTOR", hand=0.78, red=0.9)
    slope = (-0.42, 0, 0.90)
    with k.on((1.80, 0, 1.262), (0, 0, 1), (1, 0, 0)):
        for i in range(3):
            k.flat(rrect(0, -0.24 + i * 0.13, 0.17, 0.11, 0.008), "#0f1012", "paint", 0.001)
            k.flat(rrect(-0.035, -0.225 + i * 0.13, 0.080, 0.040, 0.004), "#0b1d16", "screen", 0.002)
            k.words(("118.70", "121.50", "7000")[i], -0.035, -0.225 + i * 0.13, 0.022, "#6dffb0", "screen", 0.003)
            k.knob(0.052, -0.225 + i * 0.13, 0.013, 0.016)
            for j in range(4):
                k.button(-0.062 + j * 0.028, -0.268 + i * 0.13, 0.020, 0.012, "#2a2d31", CREAM if j % 2 else "#ffb02e", 0.001)
        for i in range(6):
            k.toggle(-0.065 + i * 0.026, 0.13, i % 2 == 0, 0.0)
        k.lamp(0, 0.17, 0.010, "#ff4a2e")
    # sticks, levers, pedals
    for y in (-0.33, 0.33):
        k.tube(smooth_path([(1.90, y, 0.93), (1.86, y, 1.15), (1.78, y, 1.33), (1.76, y, 1.46)], 5), 0.012, "#2a2d31", "paint", 12)
        k.tube(smooth_path([(1.763, y, 1.44), (1.755, y, 1.52), (1.775, y, 1.60)], 5), np.array([0.016, 0.019, 0.021, 0.019, 0.017, 0.019, 0.021, 0.020, 0.019, 0.019, 0.018][: len(smooth_path([(1.763, y, 1.44), (1.755, y, 1.52), (1.775, y, 1.60)], 5))]), "#17181b", "rubber", 14)
        k.dome((1.776, y, 1.602), (0.020, 0.020, 0.010), "#c4261d", "paint", 14, 5)
        k.tube([(1.20, y - 0.265, 1.02), (1.62, y - 0.265, 1.20)], 0.012, "#c9cdd2", "steel", 10)
        k.tube([(1.60, y - 0.265, 1.192), (1.76, y - 0.265, 1.26)], 0.019, "#17181b", "rubber", 14)
        for s in (-1, 1):
            with k.on((2.36, y + s * 0.10, 1.05), (-1, 0, 0.35)):
                k.box((0, 0, 0), (0.09, 0.13, 0.012), "#c9cdd2", "steel", 0.004)
                for i in range(4):
                    k.box((0, -0.045 + i * 0.03, 0.008), (0.075, 0.010, 0.006), "#17181b", "rubber", 0.002)
            k.bar((2.37, y + s * 0.10, 1.03), (2.52, y + s * 0.10, 0.94), 0.010, "#2a2d31", "steel", 8)
    with k.on((1.40, 0, 2.235), (0, 0, -1), (-1, 0, 0)):  # overhead: breakers and lights
        k.box((0, 0, -0.01), (0.30, 0.34, 0.03), "#24272c", "paint", 0.008)
        for i in range(5):
            for j in range(4):
                k.toggle(-0.10 + i * 0.05, -0.11 + j * 0.06, (i + j) % 3 != 0, 0.005)
        for i in range(5):
            k.lamp(-0.10 + i * 0.05, 0.14, 0.006, ("#46e08a", "#ffb02e")[i % 2], 0.005)
    k.tube(smooth_path([(1.34, 0.66, 2.00), (1.34, 0.62, 1.95), (1.34, 0.65, 1.80), (1.34, 0.74, 1.74)], 5), 0.010, "#c9ad7a", "leather", 10)
    k.lathe([(-0.02, 0.040), (0.004, 0.042), (0.010, 0.036), (0.012, 0)], (2.30, 0, 1.63), "#17181b", "rubber", "Z", 24)  # the compass on the hood
    k.dome((2.30, 0, 1.64), (0.034, 0.034, 0.034), "#24272c", "paint", 20, 8)
    k.words("", 0, 0, 0.01)
    return k.done("ride_heli", hollow=0.62, reach=0.5, rays=36)


def ride_plane():
    """The light plane (`plane_light`) from its left-hand seat: nose and turning propeller ahead, the wing overhead, the strut at the side."""
    k = Cabin()
    red = "#b3282a"
    def field(P):
        d = chain(P, [(-2.4, 0, 1.42, 0.30), (-0.9, 0, 1.34, 0.50), (0.6, 0, 1.30, 0.56), (1.9, 0, 1.24, 0.46), (2.9, 0, 1.22, 0.36)], 5)
        d = smin(d, smax(slab_box(P, (-1.15, -0.54, 1.2), (1.55, 0.54, 2.12), 0.16), (P[:, 0] * 0.62 + P[:, 2] * 0.78) - 2.34, 0.10), 0.22)
        return smax(smax(d, P[:, 0] - 3.02, 0.06), -1.18 - P[:, 0], 0.02)
    room = lambda P: np.minimum(slab_box(P, (-1.05, -0.62, 0.98), (1.32, 0.62, 2.2), 0.06), slab_box(P, (1.0, -0.62, 1.50), (2.3, 0.62, 2.2), 0.04))
    def glass(P):
        x, ay, z = P[:, 0], np.abs(P[:, 1]), P[:, 2]
        slope = x * 0.62 + z * 0.78
        screen = smax(smax(2.275 - slope, 1.715 - 0.42 * np.maximum(ay - 0.22, 0) - z, 0.05), np.maximum(z - 2.075, x - 1.95), 0.06)
        door = smax(smax(slab_box(P, (0.20, -1, 1.47), (1.9, 1, 2.03), 0.07), slope - 2.205, 0.06), 0.30 - ay, 0.03)
        rear = smax(slab_box(P, (-0.86, -1, 1.50), (0.10, 1, 2.02), 0.09), 0.25 - ay, 0.03)
        return np.minimum(np.minimum(screen, door), rear)
    nacelle(k, field, (-1.3, -0.8, 0.6), (3.2, 0.8, 2.3), room, glass, "#f1f0ea", "#8f8676")
    k.box((2.2, 0, 1.70 - 0.02), (0.5, 0.012, 0.004), "#8d9297", "steel", 0.001)
    def wing():
        k.wing([(1.05, -0.35, 2.10, 1.60, 0.14), (1.05, -3.0, 2.16, 1.60, 0.14), (0.85, -5.0, 2.22, 1.20, 0.13)], "#f1f0ea")
        k.wing([(0.85, -5.0, 2.22, 1.20, 0.13), (0.70, -5.45, 2.25, 0.85, 0.10)], red)
        k.tube([(0.55, -0.50, 0.95), (0.40, -2.75, 2.10)], 0.045, "#f1f0ea", "paint", 14)
        k.tube([(0.10, -0.42, 0.88), (0.05, -0.95, 0.55), (0.05, -1.18, 0.24)], [0.05, 0.04, 0.035], "#f1f0ea", "paint", 12)
        k.lathe([(-0.07, 0.10), (-0.075, 0.17), (0, 0.20), (0.075, 0.17), (0.07, 0.10)], (0.0, -1.22, 0.20), BLACK, "rubber", "Y", 28)
    both(k, wing)
    k.lathe([(3.02, 0.16), (3.10, 0.14), (3.22, 0.07), (3.26, 0.0)], (0, 0, 1.24), red, "paint", "X", 28)
    for x in (0.42, -0.52):
        for y in (-0.25, 0.25):
            k.armchair(x, y, 1.20, 0.42, "#6e3c1c", "#e9d8b6", 14, head=x < 0, belt=True, high=0.44)
            k.sitter({(1, 1): "crew_light", (1, -1): "crew_light", (0, 1): "guest_reader", (0, -1): "guest_window"}[int(x > 0), 1 if y > 0 else -1], x, y, 1.20, look=0 if x > 0 or y > 0 else -55)
            k.box((x, y, 1.03), (0.34, 0.30, 0.16), "#24272c", "paint", 0.02)
    k.box((0.3, 0, 0.985), (2.4, 1.0, 0.03), "#2b2624", "cloth", 0.004)
    # the board of instruments: the six of old on the left, the radios in the middle, the engine on the right
    board = lambda P: smax(slab_box(P, (1.03, -0.60, 1.14), (1.34, 0.60, 1.585), 0.045) - 0.0, field(P) + 0.03, 0.02)
    k.put(k.solid(board, (0.95, -0.7, 1.05), (1.42, 0.7, 1.66), 0.011, 0.45), "#1f2024", "leather")
    k.stitch([(1.035, y, 1.580) for y in np.linspace(-0.48, 0.48, 50)])
    with k.on((1.020, 0, 1.365)):
        k.plate(k.round_loop([(-0.50, -0.175), (0.50, -0.175), (0.50, 0.165), (-0.50, 0.165)], 0.04, 5), 0.016, "#4a4d52", "paint", Matrix.Translation((0, 0, -0.010)), bevel=0.004)
        names = (("NOEUDS", range(0, 17, 2)), None, ("PIEDS x100", range(0, 10)), ("VIRAGE", ("G", "", "D")), ("CAP", ("N", "E", "S", "O")), ("M / S", ("-6", "-3", "0", "3", "6")))
        for i, it in enumerate(names):
            x, y = -0.40 + (i % 3) * 0.108, 0.085 - (i // 3) * 0.112
            with_ = 0.047
            if it is None:
                k.lathe([(-0.012, with_ * 0.93), (0.012, with_ * 0.93), (0.013, with_ * 1.0), (0.008, with_ * 1.09), (-0.004, with_ * 1.09)], (x, y, 0), SILVER, "chrome", "Z", 40)
                k.horizon(x, y, with_ * 1.86, with_ * 1.86, True, 0.003)
                k.flat(rrect(x, y, with_ * 1.1, 0.0030, 0.001), "#ffd23c", "screen", 0.005)
            else:
                k.place(lambda: None)
                with k.on((x, y, 0.013), (0, 0, 1), (0, 1, 0)):
                    k.dial(0, 0, with_, it[1], it[0], ticks=20, hand=(0.45, 0, 0.62, 0.5, 0.3, 0.55)[i])
        for i in range(3):
            y = 0.105 - i * 0.075
            k.flat(rrect(0.03, y, 0.20, 0.064, 0.006), "#0f1012", "paint", 0.0005)
            k.flat(rrect(0.0, y + 0.006, 0.105, 0.034, 0.004), "#0b1d16", "screen", 0.0015)
            k.words(("118.70  124.35", "110.30  113.90", "7000 ALT")[i], 0.0, y + 0.006, 0.013, "#6dffb0", "screen", 0.0025)
            k.knob(-0.050 + 0.0, y - 0.022, 0.006, 0.008)
            for x in (0.082, 0.112):
                k.knob(x, y, 0.010, 0.014)
        for i in range(4):
            with k.on((0.235 + (i % 2) * 0.082, 0.095 - (i // 2) * 0.082, 0.013), (0, 0, 1), (0, 1, 0)):
                k.dial(0, 0, 0.034, ("0", "", "1"), ("HUILE", "TEMP", "AMP", "ESS")[i], -70, 70, 12, hand=(0.6, 0.45, 0.5, 0.75)[i])
        with k.on((0.435, 0.055, 0.013), (0, 0, 1), (0, 1, 0)):
            k.dial(0, 0, 0.052, range(0, 36, 5), "TOURS x100", ticks=35, hand=0.66, red=0.78)
        for i in range(8):
            k.toggle(-0.42 + i * 0.034, -0.140, i % 3 != 1)
        for i, c in enumerate(("#17181b", "#2a6fd0", "#c4261d")):  # air, power, mixture: three pushes
            x = 0.0 + i * 0.05
            k.bar((x, -0.128, -0.01), (x, -0.128, 0.05), 0.005, SILVER, "chrome", 10)
            k.lathe([(0.045, 0.008), (0.052, 0.017), (0.064, 0.018), (0.070, 0.010), (0.070, 0)], (x, -0.128, 0), c, "paint", "Z", 20)
        k.words("ML-SOL", 0.40, -0.10, 0.020, CREAM, "plain", 0.0)
    for y in (-0.25, 0.25):  # the yokes
        k.bar((1.08, y, 1.27), (0.86, y, 1.27), 0.0125, SILVER, "chrome", 14)
        q = np.array([(0, -0.145, 0.105), (0, -0.150, 0.050), (0, -0.135, -0.012), (0, -0.06, -0.030), (0, 0, -0.018), (0, 0.06, -0.030), (0, 0.135, -0.012), (0, 0.150, 0.050), (0, 0.145, 0.105)])
        path = smooth_path(q + (0.855, y, 1.285), 6)
        k.tube(path, 0.0135, "#17181b", "rubber", 14)
        k.box((0.852, y, 1.268), (0.034, 0.10, 0.055), "#24272c", "paint", 0.010)
        k.box((0.838, y - 0.147 if y < 0 else y + 0.147, 1.375), (0.010, 0.014, 0.022), "#c4261d", "rubber", 0.003)
        with k.on((0.834, y, 1.270)):
            k.words("C", 0, 0, 0.024, SILVER, "chrome", 0.001)
    k.lathe([(-0.012, 0.030), (0.0, 0.034), (0.004, 0.030), (0.004, 0)], (1.12, 0, 1.62), "#17181b", "rubber", "Z", 24)
    k.dome((1.12, 0, 1.622), (0.028, 0.028, 0.030), "#24272c", "paint", 20, 8)
    for s in (-1, 1):  # visors, handles on the door posts, a chart in its pocket
        k.box((0.80, s * 0.24, 1.985), (0.16, 0.34, 0.010), "#33463a", "glass", 0.004, ("Y", 24))
        k.tube(smooth_path([(0.16, s * 0.50, 1.96), (0.16, s * 0.46, 1.95), (-0.02, s * 0.46, 1.95), (-0.02, s * 0.50, 1.96)], 4), 0.009, "#c9ad7a", "leather", 10)
    headset(k, (0.90, 0.0, 1.98), "#24272c")
    return k.done("ride_plane", hollow=0.62, reach=0.45, rays=36)


def ride_propeller():
    """Two blades at the origin, turning round X."""
    k = Cabin()
    for s in (1, -1):
        rows = []
        for q in np.linspace(0.08, 1, 14):
            tw = math.radians(62 - 44 * q)
            c = 0.085 * (1 - 0.35 * q) * min(1, q * 5) * (1 if q < 0.93 else 0.6)
            a = np.array([(-1, 0), (-0.3, 0.14), (1, 0), (-0.3, -0.06)]) * c
            rows.append(np.column_stack([a[:, 0] * math.sin(tw) + a[:, 1] * math.cos(tw), s * (a[:, 0] * math.cos(tw) - a[:, 1] * math.sin(tw)), np.full(4, s * q * 0.98)]))
        k.rows(rows[:12], "#1d1f22", "paint")
        k.rows(rows[11:], "#e7a72e", "paint")
    return k.done("ride_propeller", hollow=0.4, reach=0.3)


# -- the runabout ------------------------------------------------------------------------------------------------------------------
def ride_boat():
    """An open motor boat of mahogany, 7.4 m: planked deck with pale seams, cream leather, a bent windscreen in chrome. z = 0 is the water."""
    from craft_kit import rect  # noqa: F401
    k = Cabin()
    maho, pale, cream = "#5e2514", "#c08a55", "#e6dcc6"
    k.hull(dict(L=7.4, B=2.5, n=72, sheer=lambda t: 0.80 + 0.28 * t**2, keel=lambda t: -0.42 + 0.35 * max(0, t - 0.7) / 0.3, rake=1.3, m=8, beam=lambda t: (0.90 + 0.10 * float(ease(t / 0.3))) * (1 - max(0, (t - 0.45) / 0.55) ** 2.6), full=lambda t: 0.36 + 0.5 * t**2,
                bands=[(0.05, "#7a1a14"), (0.11, "#ece5d6"), ("-0.20", maho, "wood"), ("-0.165", "#d9dcde", "chrome"), (None, maho, "wood")]))
    edge = k.deck_line(0.0, 0.0, n=70)
    out = np.vstack([edge[:, :2], (edge * (1, -1, 1))[::-1][1:, :2]])
    tub = resample(k.plan(-2.75, 0.62, 1.86, 0.22, 0.28), 0.10)
    zt = lambda q: 0.80 + 0.28 * np.clip((q[:, 0] + 3.7) / 7.4, 0, 1) ** 2 + 0.055 * (1 - np.minimum(np.abs(q[:, 1]) / 1.2, 1) ** 2)
    v, tri = k._cdt(out, [tub], 0.10)
    k.add(np.column_stack([v, zt(v)]), tri, maho, "wood")
    for y in np.arange(-1.12, 1.13, 0.085):  # the pale seams between the planks
        runs, cur = [], []
        for x in np.arange(-3.6, 3.7, 0.05):
            q = np.array([x, y])
            in_deck = abs(y) < np.interp(x, edge[:, 0], -edge[:, 1]) - 0.07
            in_tub = tub[:, 0].min() - 0.03 < x < np.interp(abs(y), [0, 0.93], [tub[:, 0].max() + 0.03, tub[:, 0].max() - 0.10]) and abs(y) < 0.96
            if in_deck and not in_tub:
                cur.append(q)
            elif cur:
                runs.append(cur)
                cur = []
        for r in runs + [cur]:
            if len(r) > 3:
                p = np.array(r)
                a, b = p + (0, 0.004), p - (0, 0.004)
                n = len(p)
                k.add(np.vstack([np.column_stack([a, zt(a) + 0.0016]), np.column_stack([b, zt(b) + 0.0016])]), [(i + n, i + n + 1, i + 1, i) for i in range(n - 1)], pale, "wood")
    both(k, lambda: k.tube(edge + (0, 0.004, 0.004), 0.016, "#d9dcde", "chrome", 12))
    # the well: cream leather in flutes, a floor of teak, the coaming in chrome
    ring = np.column_stack([tub, zt(tub) - 0.012])
    k.tube(np.vstack([ring, ring[:1]]), 0.044, cream, "leather", 12, False)
    k.rows([np.column_stack([tub, zt(tub)]), np.column_stack([tub, np.full(len(tub), 0.30)])], cream, "leather", inward=True)
    dense = resample(tub, 0.075)
    for q in dense:
        k.tube([(q[0] * 0.998, q[1] * 0.995, 0.40), (q[0] * 0.998, q[1] * 0.995, float(zt(q[None])[0]) - 0.035)], 0.030, cream, "leather", 8)
    k.lid(np.column_stack([tub, np.full(len(tub), 0.30)]), "#a9743f", "wood")
    for i in range(-10, 11):
        k.box((-1.06, i * 0.088, 0.302), (3.3 if abs(i) < 9 else 2.9, 0.006, 0.004), "#2a211a", "rubber", 0.0)
    for y in (-0.44, 0.44):
        k.armchair(-0.62, y, 0.80, 0.56, cream, "#8c1d18", 16, head=False, belt=False, high=0.50)
        k.box((-0.62, y, 0.52), (0.44, 0.44, 0.44), maho, "wood", 0.03)
    k.armchair(-2.18, 0.0, 0.76, 1.66, cream, "#8c1d18", 16, head=False, belt=False, high=0.44, flutes=0.075, step=0.016)
    k.box((-2.18, 0, 0.50), (0.46, 1.50, 0.40), maho, "wood", 0.03)
    # windscreen: four panes in chrome, bent back at the sides
    w = np.linspace(-1, 1, 41)
    low = np.column_stack([0.98 - 0.62 * np.abs(w) ** 2.6, w * 0.98, np.zeros(41)])
    low[:, 2] = zt(low) + 0.012
    high = np.column_stack([0.56 - 0.72 * np.abs(w) ** 2.6, w * 0.88, 1.40 - 0.05 * np.abs(w) ** 2])
    k.add(np.vstack([low, high]), [(i, i + 1, i + 42, i + 41) for i in range(40)], "#dfe8ec", "glass")
    k.tube(high, 0.0125, "#d9dcde", "chrome", 12)
    k.tube(low, 0.014, "#d9dcde", "chrome", 12)
    for i in (0, 10, 20, 30, 40):
        k.tube([low[i], high[i]], 0.0105, "#d9dcde", "chrome", 12)
    # the dash: varnished wood, round dials, the key, the lever of the engine
    dash = lambda P: slab_box(P, (0.34, -0.90, 0.86), (0.66, 0.90, 1.055), 0.045)
    k.put(k.solid(dash, (0.28, -0.95, 0.80), (0.72, 0.95, 1.10), 0.014, 0.45), cream, "leather")
    with k.on((0.322, 0, 0.965), (-1, 0, 0.12)):
        k.plate(k.round_loop([(-0.84, -0.072), (0.84, -0.072), (0.84, 0.072), (-0.84, 0.072)], 0.03, 5), 0.016, "#74331b", "wood", Matrix.Translation((0, 0, -0.008)), bevel=0.003)
        loop = np.column_stack([k.round_loop([(-0.84, -0.072), (0.84, -0.072), (0.84, 0.072), (-0.84, 0.072)], 0.03, 5), np.zeros(20)])
        k.tube(np.vstack([loop, loop[:1]]), 0.003, SILVER, "chrome", 8, False)
        for x, r, figs, name, hd in ((0.30, 0.052, range(0, 9), "TOURS", 0.42), (0.44, 0.052, range(0, 61, 10), "NOEUDS", 0.38), (0.58, 0.052, ("0", "", "1"), "ESSENCE", 0.7), (0.10, 0.040, ("0", "4", "8"), "HUILE", 0.6), (0.0, 0.040, ("8", "12", "16"), "VOLTS", 0.6)):
            with k.on((x, 0.0, 0.013), (0, 0, 1), (0, 1, 0)):
                k.dial(0, 0, r, figs, name, hand=hd)
        for i in range(6):
            k.toggle(-0.10 - i * 0.045, 0.0, i % 3 != 2)
        k.words("Cantilena", -0.60, 0.0, 0.034, SILVER, "chrome", 0.002)
        k.knob(-0.40, 0, 0.014, 0.012, SILVER)
    o = np.array([0.0, -0.44, 1.10])  # (the wheel itself is `ride_wheel`)
    a = math.radians(32)
    axis = np.array([math.cos(a), 0, -math.sin(a)])
    k.tube([o + axis * 0.05, o + axis * 0.40], [0.026, 0.040], "#d9dcde", "chrome", 20)
    k.box((0.02, -0.90, 0.93), (0.16, 0.035, 0.12), "#d9dcde", "chrome", 0.012)
    k.bar((0.02, -0.875, 0.95), (0.07, -0.855, 1.10), 0.008, "#d9dcde", "chrome", 12)
    k.dome((0.072, -0.853, 1.112), (0.020, 0.020, 0.022), "#8c1d18", "paint", 18, 8)
    # on the fore deck: horn, cleat, bow light, the flag at the stern
    k.lathe([(1.30, 0.016), (1.36, 0.018), (1.50, 0.026), (1.56, 0.050), (1.565, 0.046)], (0, 0.34, 1.02), "#d9dcde", "chrome", "X", 24)
    k.box((1.38, 0.34, 0.985), (0.10, 0.03, 0.05), "#d9dcde", "chrome", 0.008)
    for x, y in ((2.7, 0.0), (-3.1, 0.62), (-3.1, -0.62)):
        z = float(zt(np.array([[x, y]]))[0])
        k.tube(smooth_path([(x - 0.13, y, z + 0.055), (x - 0.05, y, z + 0.045), (x + 0.05, y, z + 0.045), (x + 0.13, y, z + 0.055)], 4), 0.011, "#d9dcde", "chrome", 12)
        for s in (-1, 1):
            k.bar((x + s * 0.045, y, z), (x + s * 0.045, y, z + 0.045), 0.010, "#d9dcde", "chrome", 10)
    k.lathe([(1.035, 0.050), (1.06, 0.048), (1.075, 0.036), (1.075, 0)], (3.05, 0, 0.0), "#d9dcde", "chrome", "Z", 24)
    for s, c in ((1, "#c4261d"), (-1, "#2f9a57")):
        k.dome((3.05, s * 0.012, 1.075), (0.028, 0.026, 0.030), c, "lamp", 16, 7, (0.3, s, 0.6))
    k.bar((-3.60, 0, 0.84), (-3.85, 0, 1.72), 0.012, "#a9743f", "wood", 12)
    k.flag((-3.84, 0.0, 1.70), ("#f4f2ec", "#c8372d", "#2f7a57"), 0.62, 0.40)
    return k.done("ride_boat", hollow=0.62, reach=0.45, rays=36)


MODELS = {n: f for n, f in globals().items() if n.startswith("ride_") and callable(f)}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
