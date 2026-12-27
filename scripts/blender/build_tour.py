"""The craft of the tour line (`engine/tour.ts`), at real size, whole outside and furnished inside: one file is seen from the shore and from its seat.

    scripts/blender/tools/run.sh build_tour tour_sub tour_bathy tour_zeppelin tour_saucer tour_diver tour_galleon tour_screw tour_propeller

- `tour_sub`        sightseeing submarine "Barcarolle", 14.6 x 3.5 m, 5.9 m to its masts: pressure hull of 2.6 m, eight bolted ports a side, bow of clear acrylic,
                    saddle tanks, red deck, tower with periscopes, planes, screw in its ring; benches back to back, two seats at the bow
- `tour_bathy`      steel sphere of 4 m after a real one (white cap, yellow ball, bolted ports, crown of pipes), 5.9 m high on its legs; walnut, brass and leather inside
- `tour_zeppelin`   airship "Arietta", 36 x 9.8 m, its cabin of 8.8 m under the first third, three fins, engines on outriggers
- `tour_saucer`     flying saucer of 9.2 m in brushed metal, a glass dome of 4 m over a round cockpit of the sixties
- `tour_diver`      research submersible "Arpege", 6.9 m: two seats in a ball of acrylic of 2.4 m, pontoons, four thrusters, two arms and a basket
- `tour_galleon`    ship that flies "Rhapsodie", hull of 13 m in oak under a bag of 19 m in its net: wheel, compass, lanterns, fans of cloth
- `tour_screw`, `tour_propeller`   the turning parts, each at its own hub (`SPINNERS` in `engine/tour.ts`, `parts` in `views/ride-cabins.ts`)
Own designs, invented names; the photographs read for parts and proportions are credited in the memory of `realistic-objects`. Eyes and rooms: `ride-seats.ts`,
`ride-cabins.ts`: keep them in step. Metres, Z up, nose toward +X, left = +Y, the lowest part at z = 0 or a little above.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from build_aircraft import fuselage  # noqa: E402
from build_cabins import headset, nacelle  # noqa: E402
from build_motor import SILVER  # noqa: E402
from cabin_kit import Cabin, both  # noqa: E402
from mathutils import Matrix  # noqa: E402
from real_kit import MATTER, rrect, smooth_path, srgb  # noqa: E402
from sculpt_kit import cone, drum, ell, prism, slab_box, smax, smin  # noqa: E402

BRASS, WALNUT, CREAM, BLACK, IRON = "#b08a45", "#5b2f17", "#e9e0c9", "#121315", "#4d5358"
TAU = math.tau


class Craft(Cabin):
    def port(self, at, way, r, color, pane=0.0, bulge=0.05, out=0.06, deep=0.16, wide=0.085, bolts=16, matter="paint", bolt=SILVER, inner=None, seg=40) -> None:
        """A round window in its boss: the ring that carries it, the bore, a pane bent outward, bolts on both faces. `at` lies on the hull, `way` looks out."""
        R = r + wide
        with self.on(at, way):
            self.lathe([(-deep, r + 0.004), (-deep, R - 0.01), (-deep + 0.01, R), (out - 0.012, R), (out, R - 0.012), (out, r + 0.012), (out - 0.012, r)], (0, 0, 0), color, matter, "Z", seg)
            if inner:
                self.lathe([(-deep - 0.022, R + 0.004), (-deep + 0.11, R + 0.004)], (0, 0, 0), inner, "steel", "Z", seg)
                self.lathe([(-deep - 0.022, r + 0.002), (-deep - 0.022, R - 0.012), (-deep - 0.008, R)], (0, 0, 0), inner, "steel", "Z", seg)
            self.lathe([(-deep - (0.022 if inner else 0), r), (out - 0.012, r)], (0, 0, 0), BLACK if not inner else inner, "rubber" if not inner else "steel", "Z", seg, inside=True)
            t = np.linspace(1, 0, 6)
            self.lathe([(pane + bulge * (1 - q * q), r * q) for q in t], (0, 0, 0), "#dfe8ec", "glass", "Z", seg)
            for i in range(bolts):
                a = (i + 0.5) * TAU / bolts
                p = (math.cos(a) * (r + wide * 0.52), math.sin(a) * (r + wide * 0.52))
                self.lathe([(out - 0.002, 0.017), (out + 0.014, 0.017), (out + 0.017, 0.012), (out + 0.017, 0)], (*p, 0), bolt, "steel", "Z", 6)
                if inner:
                    self.dome((*p, -deep - 0.022), (0.013, 0.013, 0.009), inner, "steel", 6, 2, (0, 0, -1))

    def hoop(self, centre, radius, r, color, matter="steel", axis="X", a0=0.0, a1=360.0, n=61, seg=8) -> None:
        """A ring, or an arc of it: round X, 0 = +Y and 90 = up; round Z, 0 = +X and 90 = +Y."""
        a = np.radians(np.linspace(a0, a1, n))
        c, s = np.cos(a) * radius, np.sin(a) * radius
        p = {"X": np.column_stack([0 * c, c, s]), "Z": np.column_stack([c, s, 0 * c])}[axis] + np.asarray(centre, float)
        self.tube(p, r, color, matter, seg, abs(a1 - a0) < 359)

    def valve(self, at, way, r=0.055, color="#b3261d") -> None:
        """A hand wheel on its spindle."""
        with self.on(at, way):
            self.bar((0, 0, -0.03), (0, 0, 0.05), 0.008, BRASS, "steel", 8)
            a = np.linspace(0, TAU, 25)
            self.tube(np.column_stack([np.cos(a) * r, np.sin(a) * r, np.full(25, 0.045)]), 0.0075, color, "paint", 7, False)
            for i in range(3):
                b = i * TAU / 6
                self.bar((-math.cos(b) * r, -math.sin(b) * r, 0.045), (math.cos(b) * r, math.sin(b) * r, 0.045), 0.0045, color, "paint", 6)

    def dial(self, x, y, r, *a, deep=0.012, **kw) -> None:
        """An instrument laid on its board, its face just above the wood and not sunk below it."""
        with self.on((0, 0, deep + 0.001), (0, 0, 1), (0, 1, 0)):
            super().dial(x, y, r, *a, deep=deep, **kw)

    def helm(self, at, way, r=0.16, wood=WALNUT) -> None:
        """A wheel of a ship: six turned spokes that pass the rim, a boss of brass."""
        with self.on(at, way):
            a = np.linspace(0, TAU, 49)
            self.tube(np.column_stack([np.cos(a) * r, np.sin(a) * r, 0 * a]), 0.013, wood, "wood", 12, False)
            self.tube(np.column_stack([np.cos(a) * r * 0.93, np.sin(a) * r * 0.93, 0 * a + 0.008]), 0.005, BRASS, "chrome", 8, False)
            for i in range(6):
                c, s = math.cos(i * TAU / 6 + 0.26), math.sin(i * TAU / 6 + 0.26)
                q = np.array([0.15, 0.4, 0.62, 0.8, 0.96, 1.06, 1.2, 1.38])
                w = np.array([0.012, 0.009, 0.014, 0.009, 0.012, 0.009, 0.014, 0.010])
                self.tube(np.column_stack([q * r * c, q * r * s, 0 * q]), w, wood, "wood", 10)
            self.lathe([(-0.03, 0.020), (-0.012, 0.045), (0.012, 0.045), (0.022, 0.030), (0.030, 0.012), (0.031, 0)], (0, 0, 0), BRASS, "chrome", "Z", 28)

    def lamp_pod(self, at, way, r=0.13, color="#2a2d31", light="#fff2cf") -> None:
        """A search lamp in its bucket: ribs behind, a bright bezel, the reflector and the bulb."""
        with self.on(at, way):
            self.lathe([(-r * 1.5, 0), (-r * 1.5, r * 0.45), (-r * 1.1, r * 0.72), (-r * 0.4, r * 0.95), (0, r), (r * 0.10, r * 1.08), (r * 0.20, r * 1.05), (r * 0.20, r * 0.93)], (0, 0, 0), color, "paint", "Z", 28)
            self.lathe([(-r * 0.7, 0.0), (-r * 0.45, r * 0.55), (r * 0.18, r * 0.93)], (0, 0, 0), "#e2e6ea", "chrome", "Z", 28, inside=True)
            self.dome((0, 0, -r * 0.45), (r * 0.42, r * 0.42, r * 0.34), light, "lamp", 16, 6)

    def note(self, at, way, s, color) -> None:
        """Two quavers under one beam: the sign of the line."""
        with self.on(at, way):
            for x in (-0.32, 0.30):
                a = np.linspace(0, TAU, 20, endpoint=False)
                p = np.column_stack([np.cos(a) * 0.19, np.sin(a) * 0.135]) @ np.array([[0.94, 0.34], [-0.34, 0.94]]) + (x, -0.42 + (0.10 if x > 0 else 0))
                self.flat(p * s, color, "paint", 0.004)
                self.flat(np.array([(x + 0.125, -0.38), (x + 0.185, -0.38), (x + 0.185, 0.42), (x + 0.125, 0.42)]) * s, color, "paint", 0.004)
            self.flat(np.array([(-0.195, 0.32), (0.485, 0.44), (0.485, 0.64), (-0.195, 0.52)]) * s, color, "paint", 0.004)


def tinted(*rules):
    """Colours of a shell by place: ((test(P, N), colour), ...), the last rule that holds wins."""
    def tint(P, N):
        c = np.zeros((len(P), 3))
        for test, color in rules:
            c[np.broadcast_to(test(P, N), (len(P),))] = srgb(color)
        return c
    return tint


# -- the submarine -----------------------------------------------------------------------------------------------------------------
SUB_Z, SUB_R, SUB_IN, SUB_BOW = 2.0, 1.30, 1.16, 5.35
PORTS = [0.575 + 1.15 * n for n in range(-4, 4)]


def tour_sub():
    k = Craft()
    yellow, red, white, blue = "#e3a514", "#a92a1f", "#eceae2", "#2c5f86"
    prof = np.array([(-7.6, 0.17), (-7.0, 0.36), (-6.3, 0.70), (-5.5, 1.05), (-4.8, 1.24), (-4.2, 1.30), (SUB_BOW + 1, 1.30)])
    xs = np.linspace(prof[0, 0], prof[-1, 0], 200)
    rs = np.convolve(np.pad(np.interp(xs, *prof.T), 8, mode="edge"), np.ones(17) / 17, "valid")
    ring = lambda P: np.hypot(P[:, 1], P[:, 2] - SUB_Z)

    def field(P):
        ay = np.abs(P[:, 1])
        Q = np.column_stack([P[:, 0], ay, P[:, 2]])
        d = (ring(P) - np.interp(P[:, 0], xs, rs)) * 0.93
        d = smax(smax(d, P[:, 0] - SUB_BOW, 0.03), -7.55 - P[:, 0], 0.05)
        d = smin(d, cone(Q, (-3.7, 1.26, 1.12), (3.9, 1.26, 1.12), 0.40, 0.40), 0.22)  # the saddle tanks
        top = 3.55 - 0.012 * np.maximum(P[:, 0] - 2, 0) ** 2.6
        deck = smax(smax(slab_box(P, (-5.0, -0.70, 2.7), (4.75, 0.70, 3.9), 0.10), P[:, 2] - top, 0.05), ay - 0.70 + 0.030 * np.maximum(P[:, 0] - 2.2, 0) ** 2, 0.08)
        d = smin(d, deck, 0.16)
        X = P[:, 0] - 0.10 * (P[:, 2] - 3.5)
        tower = smax(np.hypot(np.maximum(np.abs(X - 0.25) - 0.62, 0), ay) - 0.50 + 0.045 * (P[:, 2] - 3.5), P[:, 2] - 4.78, 0.07)
        return smin(d, np.maximum(tower, 3.2 - P[:, 2]), 0.10)

    hollow = lambda P: np.maximum(ring(P) - SUB_IN, -4.42 - P[:, 0])
    s = k.solid(lambda P: np.maximum(field(P), -hollow(P)), (-7.8, -1.9, 0.4), (5.6, 1.9, 5.0), 0.05, 0.10)
    s = s.cut(*[drum((x, sg * 1.3, 2.10), 0.44, 0.55, "y", 48) for x in PORTS for sg in (-1, 1)])
    s.field = field
    inside = lambda P, N: hollow(P) < 0.02
    bands = [(-9, 0.98, red), (0.98, 2.70, yellow), (2.70, 2.80, white), (2.80, 9, yellow)]
    for lo, hi, col in bands:
        q = s.piece(prism([(-9, lo - 0.0015), (9, lo - 0.0015), (9, hi + 0.0015), (-9, hi + 0.0015)], "y", -3, 3))
        q.field = lambda P: np.where(hollow(P) < 0.03, -hollow(P), field(P))
        k.put(q, col, "paint", (col, "paint"), 0.02, tint=tinted((lambda P, N: True, col), (inside, CREAM)))
    side = k.thrown(field, "side", -1.95, -0.20)
    # the red deck: a sheet of rubber with its bright edge, hatches, cleats, rails
    top = k.thrown(field, "top", 3.75, 3.2)
    edge = lambda x: 0.58 - 0.030 * max(x - 2.2, 0) ** 2
    q = np.array([(x, -edge(x)) for x in np.linspace(-4.85, 4.45, 40)] + [(x, edge(x)) for x in np.linspace(4.45, -4.85, 40)])
    hole = np.array([(0.25 + (0.76 if math.cos(a) > 0 else -0.76) + math.cos(a) * 0.52, math.sin(a) * 0.55) for a in np.linspace(0, TAU, 40, endpoint=False)])
    k.skin(top, q, [hole], red, "rubber", 0.3, push=0.006)
    for y in (-1, 1):
        rail = np.array([(x, y * (edge(x) + 0.02), 3.50 - 0.012 * max(x - 2, 0) ** 2.6) for x in (*np.linspace(-4.7, -1.5, 4), *np.linspace(2.0, 4.2, 4))])
        for part in (rail[:4], rail[4:]):
            k.rails(part, 0.72, "#d9dcdd", 2, 1.1, 0.017, "steel")
    for x in (-3.4, 2.9):
        k.lathe([(3.54, 0.36), (3.60, 0.36), (3.63, 0.33), (3.66, 0.12), (3.66, 0)], (x, 0, 0), yellow, "paint", "Z", 36)
        k.valve((x, 0, 3.68), (0, 0, 1), 0.13, SILVER)
    for x, y in ((-4.5, 0.32), (-4.5, -0.32), (3.9, 0.24), (3.9, -0.24)):
        for a in (-0.06, 0.06):
            k.bar((x + a, y, 3.48), (x + a, y, 3.60), 0.016, IRON, "steel", 8)
        k.bar((x - 0.13, y, 3.60), (x + 0.13, y, 3.60), 0.020, IRON, "steel", 8)
    # the tower: cap, ports, sign, masts
    k.lathe([(4.76, 0.34), (4.84, 0.34), (4.88, 0.30), (4.90, 0)], (0.60, 0, 0), white, "paint", "Z", 32)
    for y in (-1, 1):
        for x in (-0.12, 0.86):
            with k.on((x, y * 0.452, 4.36), (0, y, 0.045)):
                k.dome((0, 0, 0.013), (0.118, 0.118, 0.003), "#101c22", "chrome", 28, 3)
            k.port((x, y * 0.452, 4.36), (0, y, 0.045), 0.12, white, 0.018, 0.02, 0.040, 0.05, 0.04, 10)
        k.lathe([(0, 0.215), (0.012, 0.215), (0.014, 0.20), (0.014, 0)] if y > 0 else [(0, 0.215), (-0.012, 0.215), (-0.014, 0.20), (-0.014, 0)], (0.37, y * 0.462, 4.32), white, "paint", "Y", 40)
        k.note((0.37, y * 0.478, 4.32), (0, y, 0), 0.24, blue)
    for x, y, h, r in ((-0.15, 0.10, 5.75, 0.050), (0.10, -0.12, 5.40, 0.038)):
        k.bar((x, y, 4.7), (x, y, h - 0.28), r * 1.5, "#c4c9cc", "steel", 16)
        k.bar((x, y, h - 0.30), (x, y, h), r, SILVER, "chrome", 16)
        k.box((x + 0.03, y, h + 0.06), (0.17, 0.12, 0.15), IRON, "paint", 0.03)
        k.dome((x + 0.115, y, h + 0.06), (0.042, 0.042, 0.02), "#0e1a22", "chrome", 14, 4, (1, 0, 0))
    k.bar((-0.42, 0, 4.7), (-0.42, 0, 5.86), 0.018, white, "paint", 10)
    k.dome((-0.42, 0, 5.86), (0.045, 0.045, 0.07), "#ffcf7a", "lamp", 12, 5)
    for z in np.arange(3.72, 4.7, 0.24):  # rungs at the back of the tower
        k.tube([(-0.80 + 0.1 * (z - 3.5), -0.15, z), (-0.92 + 0.1 * (z - 3.5), -0.15, z), (-0.92 + 0.1 * (z - 3.5), 0.15, z), (-0.80 + 0.1 * (z - 3.5), 0.15, z)], 0.013, SILVER, "steel", 7)
    for fl in (False, True):
        k.decal(side, "BARCAROLLE", 2.55, 3.09, 0.24, "#1f3f5c", flip=fl, off=0.008)
        k.decal(side, "ML-07", -3.7, 3.09, 0.20, "#1f3f5c", flip=fl, off=0.008)
    # the ports, on their bosses
    for x in PORTS:
        for sg in (-1, 1):
            k.port((x, sg * 1.27, 2.10), (0, sg, 0.0), 0.385, yellow, -0.02, 0.07, 0.075, 0.20, 0.075, 16, inner="#9aa3a8")
    # the bow: a flange, its bolts, half a ball of clear acrylic
    k.lathe([(SUB_BOW - 0.14, SUB_R + 0.005), (SUB_BOW - 0.14, SUB_R + 0.07), (SUB_BOW - 0.12, SUB_R + 0.085), (SUB_BOW + 0.05, SUB_R + 0.085), (SUB_BOW + 0.07, SUB_R + 0.065), (SUB_BOW + 0.07, 1.215)], (0, 0, SUB_Z), white, "paint", "X", 96)
    k.lathe([(SUB_BOW - 0.02, 1.155), (SUB_BOW + 0.07, 1.215)], (0, 0, SUB_Z), "#9aa3a8", "steel", "X", 96, inside=True)
    for i in range(36):
        a = i * TAU / 36
        k.lathe([(SUB_BOW + 0.065, 0.024), (SUB_BOW + 0.092, 0.024), (SUB_BOW + 0.096, 0.017), (SUB_BOW + 0.096, 0)], (0, math.cos(a) * 1.30, SUB_Z + math.sin(a) * 1.30), SILVER, "steel", "X", 6)
    k.lathe([(SUB_BOW + 0.03 + 1.10 * math.sin(a), 1.205 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 20)], (0, 0, SUB_Z), "#dfe8ec", "glass", "X", 72)
    for sg in (-1, 1):  # lamps on their brackets, a bumper under the bow
        for z, y, w in ((1.22, 1.22, 0.15), (3.30, 0.80, 0.12)):
            b = (y / math.hypot(y, z - SUB_Z), (z - SUB_Z) / math.hypot(y, z - SUB_Z))
            k.tube(smooth_path([(4.95, sg * b[0] * 1.27, SUB_Z + b[1] * 1.27), (5.08, sg * b[0] * 1.48, SUB_Z + b[1] * 1.48), (5.50, sg * b[0] * 1.56, SUB_Z + b[1] * 1.56)], 6), 0.030, IRON, "steel", 10)
            k.lamp_pod((5.62, sg * b[0] * 1.56, SUB_Z + b[1] * 1.56), (1, sg * 0.05, -0.12), w)
    # skids, planes, rudders, the ring of the screw
    def low():
        y = -0.78
        k.tube(smooth_path([(-3.9, y, 0.34), (-3.5, y, 0.09), (-1, y, 0.08), (3.2, y, 0.08), (4.1, y, 0.12), (4.6, y, 0.42)], 6), 0.075, IRON, "steel", 14)
        for x in (-3.0, -1.0, 1.0, 3.0):
            k.box((x, y - 0.02, 0.45), (0.28, 0.05, 0.70), IRON, "paint", 0.01)
        k.wing([(-5.15, -0.85, 2.0, 1.15, 0.13), (-5.45, -1.60, 2.0, 0.85, 0.12), (-5.60, -1.72, 2.0, 0.55, 0.10)], red)
        k.wing([(4.05, -1.48, 1.12, 0.75, 0.13), (3.92, -1.80, 1.10, 0.55, 0.12)], red)
        k.box((-6.45, -1.20, 2.0), (0.40, 0.86, 0.035), white, "paint", 0.012)
        k.bar((-5.9, -0.68, 2.0), (-6.6, -0.68, 2.0), 0.04, IRON, "steel", 10)
    both(k, low)
    k.wing([(-5.15, 0, 2.85, 1.70, 0.11), (-5.65, 0, 3.55, 1.25, 0.11), (-6.10, 0, 4.05, 0.80, 0.10)], red, upright=True)
    k.wing([(-5.40, 0, 1.15, 1.45, 0.11), (-5.90, 0, 0.42, 0.95, 0.10)][::-1], red, upright=True)
    for z, h in ((3.40, 0.90), (0.88, 0.75)):
        k.box((-7.05, 0, z), (0.42, 0.045, h), white, "paint", 0.015)
    foil = k.airfoil(0.52, 0.13, 12, 0.0)
    a = np.linspace(0, TAU, 49)[:-1]
    k.rows([np.column_stack([np.full(48, -7.50 - p[0]), np.cos(a) * (0.68 + p[1]), SUB_Z + np.sin(a) * (0.68 + p[1])]) for p in np.vstack([foil, foil[:1]])], white)
    k.f[-1] = k.f[-1] if _outward(k, (-7.75, 0, SUB_Z), 0.68) else k.f[-1][:, ::-1]
    for i in range(3):
        t = i * TAU / 3 + math.pi / 2
        k.tube([(-7.25, math.cos(t) * 0.2, SUB_Z + math.sin(t) * 0.2), (-7.68, math.cos(t) * 0.68, SUB_Z + math.sin(t) * 0.68)], 0.030, white, "paint", 8)
    k.lathe([(-7.70, 0.13), (-7.50, 0.175)], (0, 0, SUB_Z), IRON, "steel", "X", 24)
    _sub_inside(k, blue)
    return k.done("tour_sub", hollow=0.62, reach=0.6, rays=30)


def _outward(k, centre, r):
    """Whether the last part, a ring of radius `r` round X, looks away from its own core."""
    v, f = k.v[-1], k.f[-1] - (k.count - len(k.v[-1]))
    p = v[f]
    m = p.mean(1) - np.asarray(centre)
    d = np.hypot(m[:, 1], m[:, 2])
    core = np.column_stack([0 * d, m[:, 1] / d * r, m[:, 2] / d * r])
    return (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * (m - core)).sum() > 0


def _sub_inside(k, blue):
    floor, z0 = 1.05, SUB_Z
    # ribs between the ports, the floor of teak in its frame
    for n in range(-3, 5):
        x = 1.15 * n
        k.lathe([(x - 0.085, SUB_IN + 0.004), (x - 0.080, SUB_IN - 0.013), (x + 0.080, SUB_IN - 0.013), (x + 0.085, SUB_IN + 0.004)], (0, 0, z0), "#d9d6c8", "paint", "X", 72, inside=True)
        k.hoop((x, 0, z0), SUB_IN - 0.028, 0.030, "#cfd8d8", "paint", "X", -52, 232, 49, 8)
        for t in np.arange(-40, 225, 17):
            c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
            for d in (-0.055, 0.055):
                k.dome((x + d, c * (SUB_IN - 0.013), z0 + s * (SUB_IN - 0.013)), (0.011, 0.011, 0.008), "#b7c0c1", "steel", 6, 2, (0, -c, -s))
    k.box((0.45, 0, floor - 0.045), (9.7, 1.33, 0.05), "#2a2420", "wood", 0.0)
    for i in range(-6, 7):
        k.box((0.45, i * 0.100, floor - 0.012), (9.7, 0.092, 0.024), "#8c5e34", "wood", 0.003, vary=0.10)
    # the benches, back to back, each looking at its port
    def bench():
        for x in PORTS[1:-1]:
            k.pad((x - 0.255, -0.52, floor + 0.36), (x + 0.255, -0.09, floor + 0.46), blue, "leather", 0.035, 0.02, 0.2, ("x", 0.085), 0.006)
            k.pad((x - 0.255, -0.125, floor + 0.44), (x + 0.255, -0.03, floor + 0.90), blue, "leather", 0.035, 0.02, 0.2, ("x", 0.085), 0.006)
            k.tube([(x - 0.25, -0.128, floor + 0.86), (x + 0.25, -0.128, floor + 0.86)], 0.005, CREAM, "leather", 6)
    both(k, bench)
    k.box((-0.575 + 0.575, 0, floor + 0.18), (6.75, 0.72, 0.36), "#d8d6cc", "paint", 0.02)
    k.box((0, 0, floor + 0.93), (6.85, 0.13, 0.035), "#8c5e34", "wood", 0.012)
    for x in (-3.42, 3.42):
        k.box((x, 0, floor + 0.46), (0.04, 0.95, 0.92), "#8c5e34", "wood", 0.012)
    # above: a rail for the hand, pipes in their colours with valves, lights, blowers
    for y in (-0.30, 0.30):
        k.bar((-3.9, y, 2.93), (3.5, y, 2.93), 0.017, BRASS, "chrome", 12)
        for x in np.arange(-3.45, 3.6, 1.15):
            k.bar((x, y, 2.93), (x, y * 1.02, 3.10), 0.010, BRASS, "chrome", 8)
    for deg, r, col in ((90, 0.055, "#d8d6cc"), (103, 0.032, "#3f7f5c"), (110, 0.022, BRASS), (78, 0.032, "#2c5f86"), (71, 0.022, "#b3261d")):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        q = SUB_IN - 0.075 - r
        k.bar((-4.4, c * q, z0 + s * q), (4.7, c * q, z0 + s * q), r, col, "paint", 14)
        for x in np.arange(-3.9, 4.5, 1.15):
            k.lathe([(-0.03, r + 0.008), (0.03, r + 0.008)], (x, c * q, z0 + s * q), SILVER, "steel", "X", 14)
    for x, deg in ((-2.3, 103), (1.15, 78), (3.45, 103), (-0.6, 71)):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        k.valve((x + 0.2, c * 0.97, z0 + s * 0.97), (0, -c * 0.4, -s))
    for x in PORTS:
        for sg in (-1, 1):
            c, s = math.cos(math.radians(52)) * sg, math.sin(math.radians(52))
            with k.on((x, c * (SUB_IN - 0.012), z0 + s * (SUB_IN - 0.012)), (0, -c, -s), (1, 0, 0)):
                k.box((0, 0, 0.012), (0.085, 0.50, 0.03), "#b7c0c1", "steel", 0.010)
                k.box((0, 0, 0.028), (0.055, 0.45, 0.012), "#fff0cc", "lamp", 0.005)
            c, s = math.cos(math.radians(-32)) * sg, math.sin(math.radians(-32))
            with k.on((x, c * (SUB_IN - 0.006), z0 + s * (SUB_IN - 0.006)), (0, -c, -s)):  # the plate of each port: what fish swims there
                k.flat(rrect(0, 0, 0.26, 0.09, 0.012), BRASS, "steel", 0.003)
                k.words(("DO", "RE", "MI", "FA", "SOL", "LA", "SI", "UT")[PORTS.index(x)], 0, 0, 0.042, BLACK, "plain", 0.004)
    # the after bulkhead and its round door
    k.lathe([(-4.40, SUB_IN), (-4.40, 0.0)], (0, 0, z0), "#d9d2bd", "paint", "X", 64)
    k.f[-1] = _facing(k, (1, 0, 0))
    k.hoop((-4.39, 0, z0 - 0.05), 0.62, 0.045, "#b7c0c1", "steel", n=49, seg=10)
    k.lathe([(-4.40, 0.57), (-4.35, 0.56), (-4.31, 0.40), (-4.29, 0.0)], (0, 0, z0 - 0.05), CREAM, "paint", "X", 48)
    k.valve((-4.25, 0, z0 - 0.05), (1, 0, 0), 0.19, "#b7c0c1")
    for i in range(20):
        a = i * TAU / 20
        k.dome((-4.352, math.cos(a) * 0.51, z0 - 0.05 + math.sin(a) * 0.51), (0.016, 0.016, 0.012), "#b7c0c1", "steel", 8, 3, (1, 0, 0))
    # the bow: two seats and the desk under the dome
    for y in (-0.37, 0.37):
        k.armchair(3.98, y, floor + 0.47, 0.50, "#7a2f1e", CREAM, 14, head=False, belt=True, high=0.52, step=0.014, keep=0.2)
        k.lathe([(floor, 0.17), (floor + 0.03, 0.15), (floor + 0.05, 0.05), (floor + 0.34, 0.05)], (3.98, y, 0), IRON, "steel", "Z", 24)
    desk = lambda P: smax(slab_box(P, (4.78, -0.90, 0.98), (5.30, 0.90, 1.70), 0.06), np.hypot(P[:, 1], P[:, 2] - z0) - 1.12, 0.03)
    desk2 = lambda P: smax(desk(P), (P[:, 2] - 1.70) * 0.86 - (P[:, 0] - 5.02) * 0.50, 0.02)
    k.put(k.solid(desk2, (4.7, -1.0, 0.9), (5.4, 1.0, 1.8), 0.018, 0.2), "#2a2d31", "leather")
    with k.on((4.905, 0, 1.655), (-0.50, 0, 0.86), (0.86, 0, 0.50)):
        k.plate(k.round_loop([(-0.80, -0.130), (0.80, -0.130), (0.80, 0.130), (-0.80, 0.130)], 0.05, 5), 0.012, "#6b3a1d", "wood", bevel=0.003)
        with k.on((0, 0, 0.0070), (0, 0, 1), (0, 1, 0)):
            k.lcd(0.40, 0.0, 0.30, 0.19, "map", seed=5)
            k.lcd(-0.40, 0.0, 0.26, 0.19, "bars", seed=9)
            for x, figs, name, h in ((-0.155, range(0, 101, 20), "METRES", 0.36), (0.0, ("N", "E", "S", "O", "N"), "CAP", 0.30), (0.155, range(0, 7), "NOEUDS", 0.44)):
                k.dial(x, 0.025, 0.068, figs, name, ticks=30, hand=h, ring=BRASS)
            for i in range(8):
                k.toggle(-0.17 + i * 0.049, -0.082, i % 3 != 1)
            for i in range(5):
                k.lamp(0.62 + (i % 2) * 0.05, 0.08 - i * 0.035, 0.008, ("#46e08a", "#ffb02e", "#46e08a", "#ff4a2e", "#46e08a")[i])
            for i in range(3):
                k.knob(-0.66 + i * 0.05, 0.05, 0.015, 0.018)
                k.button(-0.66 + i * 0.05, -0.04, 0.034, 0.022, "#1d1f23", ("#46e08a", "#ffb02e", "#ff4a2e")[i])
    k.tube(smooth_path([(4.70, 0.37, 1.32), (4.66, 0.37, 1.50), (4.60, 0.37, 1.62)], 5), 0.013, IRON, "paint", 12)
    k.tube(smooth_path([(4.604, 0.37, 1.61), (4.590, 0.37, 1.67), (4.605, 0.37, 1.74)], 4), 0.021, BLACK, "rubber", 14)
    k.box((4.66, 0.37, 1.24), (0.20, 0.16, 0.12), "#2a2d31", "paint", 0.02)
    headset(k, (3.70, 0.0, 2.90), "#2c5f86")
    k.tube(np.array([(SUB_BOW - 0.05, math.cos(a) * 1.135, z0 + math.sin(a) * 1.135) for a in np.linspace(math.radians(-42), math.radians(222), 60)]), 0.034, "#8c5e34", "wood", 10)


def _facing(k, way):
    """The triangles of the last part, all turned to look along `way`."""
    f = k.f[-1]
    p = k.v[-1][f - (k.count - len(k.v[-1]))]
    bad = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) @ np.asarray(way, float) < 0
    f = f.copy()
    f[bad] = f[bad][:, ::-1]
    return f


# -- the bathysphere ---------------------------------------------------------------------------------------------------------------
BALL, BALL_C = 2.0, np.array([0.0, 0.0, 2.95])


def aim(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])


def tour_bathy():
    k = Craft()
    yellow, white = "#dba21b", "#e4e3dc"
    C, R = BALL_C, BALL
    # (azimuth, elevation, radius of the pane, bulge)
    ports = [(0, 0, 1.17, 0.42), (74, 0, 0.42, 0.09), (-74, 0, 0.42, 0.09), (126, 4, 0.30, 0.06), (-126, 4, 0.30, 0.06), (0, -58, 0.26, 0.05), (52, -44, 0.24, 0.05), (-52, -44, 0.24, 0.05)]
    ball = lambda P: np.linalg.norm(P - C, axis=1) - R
    s = k.solid(lambda P: np.maximum(ball(P), -(ball(P) + 0.11)), C - 2.2, C + 2.2, 0.075, 0.25)
    cuts = []
    for az, el, r, _ in ports:
        v, f = drum((0, 0, 0), r + 0.035, 1.2, "z", 72)
        w = aim(az, el)
        u = np.cross((0, 0, 1) if abs(w[2]) < 0.95 else (1, 0, 0), w)
        u /= np.linalg.norm(u)
        M = np.column_stack([u, np.cross(w, u), w])
        cuts.append((v @ M.T + C + w * (1.2 + math.sqrt(R * R - r * r) * 0.72), f))
    s = s.cut(*cuts)
    waist = C[2] + 1.42
    for lo, hi, col in ((0, waist, yellow), (waist, 9, white)):
        q = s.piece(prism([(-3, lo - 0.0015), (3, lo - 0.0015), (3, hi + 0.0015), (-3, hi + 0.0015)], "y", -3, 3))
        q.field = lambda P: np.where(ball(P) < -0.06, -(ball(P) + 0.11), ball(P))
        k.put(q, col, "paint", (col, "paint"), 0.02, tint=tinted((lambda P, N: True, col), (lambda P, N: ball(P) < -0.06, CREAM)))
    for az, el, r, bulge in ports:
        w = aim(az, el)
        d = math.sqrt(R * R - r * r)
        k.port(C + w * d, w, r, yellow, 0.02, bulge, 0.10 if r > 1 else 0.13, 0.13, 0.11 if r > 1 else 0.085, 32 if r > 1 else 14, bolt="#c9b06a", inner=BRASS, seg=72 if r > 1 else 40)
    # the weld at the waist with its bolts, seams of the plates, the crown of pipes
    rw = math.sqrt(R * R - 1.42**2)
    k.lathe([(-0.09, rw + 0.02), (-0.07, rw + 0.10), (0.06, rw + 0.08), (0.09, rw - 0.05)], (0, 0, waist), yellow, "paint", "Z", 80)
    for i in range(40):
        a = i * TAU / 40
        k.dome((math.cos(a) * (rw + 0.035), math.sin(a) * (rw + 0.035), waist + 0.068), (0.022, 0.022, 0.018), "#c9b06a", "steel", 8, 3)
    for az in (30, 98, 150, 210, 262, 330):
        p = np.array([C + aim(az, e) * (R - 0.005) for e in np.linspace(47, 84, 12)])
        k.tube(p, 0.010, "#cfcec6", "paint", 6)
    for az in (100, 153, 207, 260):
        p = np.array([C + aim(az, e) * (R - 0.005) for e in np.linspace(42, -70, 26)])
        k.tube(p, 0.010, "#c8921a", "paint", 6)
    k.lathe([(C[2] + 1.90, 0.62), (C[2] + 2.02, 0.60), (C[2] + 2.05, 0.56), (C[2] + 2.07, 0.0)], (0, 0, 0), white, "paint", "Z", 48)
    k.lathe([(C[2] + 2.06, 0.36), (C[2] + 2.13, 0.36), (C[2] + 2.17, 0.31), (C[2] + 2.18, 0.0)], (0, 0, 0), yellow, "paint", "Z", 40)
    k.valve((0, 0, C[2] + 2.20), (0, 0, 1), 0.16, SILVER)
    k.hoop((0, 0, C[2] + 2.62), 0.86, 0.082, white, "paint", "Z", n=65, seg=16)
    for az in (45, 135, 225, 315):
        c, q = math.cos(math.radians(az)), math.sin(math.radians(az))
        k.tube(smooth_path([(c * 0.80, q * 0.80, C[2] + 1.78), (c * 0.92, q * 0.92, C[2] + 2.10), (c * 0.88, q * 0.88, C[2] + 2.52)], 5), 0.055, white, "paint", 14)
        k.box((c * 0.88, q * 0.88, C[2] + 2.60), (0.25, 0.25, 0.22), "#c4c9cc", "cast", 0.03, ("Z", az))
        k.valve((c * 1.02, q * 1.02, C[2] + 2.62), (c, q, 0), 0.10)
    # lamps on arms over the great window, bottles and thrusters at the back, legs with their feet
    def sided():
        for y, z in ((-0.80, C[2] + 1.72),):
            k.tube(smooth_path([(0.60, y, z - 0.04), (0.82, y * 1.06, z + 0.24), (1.30, y * 1.15, z + 0.30), (1.72, y * 1.15, z + 0.14)], 6), 0.034, IRON, "steel", 12)
            with k.on((0.61, y, z), (0.61, y, 1.72)):
                k.lathe([(-0.03, 0.10), (0.02, 0.10), (0.03, 0.085), (0.03, 0)], (0, 0, 0), white, "paint", "Z", 24)
            k.lamp_pod((1.86, y * 1.15, z + 0.10), (1, 0.06, -0.30), 0.17, white)
        for i, az in enumerate((-146, -160)):
            c, q = math.cos(math.radians(az)), math.sin(math.radians(az))
            x, y, h = c * 2.18, q * 2.18, C[2] - 1.15
            k.lathe([(h, 0.0), (h + 0.04, 0.10), (h + 0.12, 0.165), (h + 1.12, 0.165), (h + 1.24, 0.10), (h + 1.28, 0.05), (h + 1.36, 0.05), (h + 1.36, 0)], (x, y, 0), "#a92a1f" if i else "#d9dcdd", "paint", "Z", 24)
            for z in (0.3, 0.92):
                k.lathe([(h + z, 0.172), (h + z + 0.05, 0.172)], (x, y, 0), IRON, "steel", "Z", 24)
                k.bar((c * 1.92, q * 1.92, h + z + 0.025), (x, y, h + z + 0.025), 0.03, IRON, "steel", 8)
        y = -2.42
        k.bar((-0.55, -1.75, C[2] - 0.62), (-0.55, y, C[2] - 0.62), 0.075, IRON, "steel", 14)
        k.lathe([(-1.05, 0.26), (-0.95, 0.31), (-0.60, 0.34), (-0.36, 0.33), (-0.32, 0.30)], (0, y, C[2] - 0.62), yellow, "paint", "X", 36)
        k.lathe([(-1.05, 0.26), (-0.60, 0.28), (-0.32, 0.30)], (0, y, C[2] - 0.62), "#2a2d31", "paint", "X", 36, inside=True)
        k.lathe([(-0.92, 0.0), (-0.85, 0.06), (-0.50, 0.075), (-0.38, 0.0)], (0, y, C[2] - 0.62), BRASS, "steel", "X", 18)
        for i in range(5):
            t = i * TAU / 5
            k.box((-0.66, y + math.cos(t) * 0.165, C[2] - 0.62 + math.sin(t) * 0.165), (0.03, 0.10, 0.20), BRASS, "steel", 0.008, Matrix.Rotation(t - math.pi / 2, 3, "X") @ Matrix.Rotation(0.6, 3, "Z"))
    both(k, sided)
    for az in (38, 142, 218, 322):
        c, q = math.cos(math.radians(az)), math.sin(math.radians(az))
        k.tube([(c * 1.10, q * 1.10, C[2] - 1.55), (c * 1.62, q * 1.62, 0.16)], [0.14, 0.10], yellow, "paint", 18)
        k.tube([(c * 0.55, q * 0.55, C[2] - 1.86), (c * 1.50, q * 1.50, 0.44)], 0.045, yellow, "paint", 10)
        k.lathe([(0.0, 0.29), (0.05, 0.29), (0.09, 0.24), (0.14, 0.13), (0.24, 0.12)], (c * 1.64, q * 1.64, 0), IRON, "cast", "Z", 28)
    k.hoop((0, 0, 0.62), 1.46, 0.045, yellow, "paint", "Z", n=65, seg=10)
    k.lathe([(C[2] - 2.16, 0.60), (C[2] - 1.90, 0.66)], (0, 0, 0), yellow, "paint", "Z", 40)
    k.lid(np.array([(math.cos(a) * 0.60, math.sin(a) * 0.60, C[2] - 2.16) for a in np.linspace(0, TAU, 40, endpoint=False)]), "#9a7413", "paint", (0, 0, -1))
    side = k.thrown(ball, "side", -2.2, 0.0)
    for fl in (False, True):
        k.decal(side, "CANTILENA", 0.0, C[2] + 0.98, 0.21, "#2a2620", flip=fl, off=0.006)
        k.decal(side, "ML-12   1100 M", 0.0, C[2] + 0.72, 0.105, "#2a2620", flip=fl, off=0.006)
    for z in np.arange(C[2] - 1.0, C[2] + 1.75, 0.30):  # rungs up the back, to the hatch
        x = -math.sqrt(R * R - (z - C[2]) ** 2)
        k.tube([(x + 0.03, -0.17, z), (x - 0.11, -0.17, z + 0.01), (x - 0.11, 0.17, z + 0.01), (x + 0.03, 0.17, z)], 0.017, "#d9dcdd", "steel", 8)
    _bathy_inside(k)
    return k.done("tour_bathy", hollow=0.62, reach=0.6, rays=32)


def _bathy_inside(k):
    C, ri, floor = BALL_C, BALL - 0.12, 1.72
    r0 = math.sqrt(ri**2 - (C[2] - floor) ** 2)
    k.lathe([(floor - 0.05, r0 - 0.02), (floor - 0.02, r0), (floor - 0.02, 0.0)], (0, 0, 0), "#2a2420", "wood", "Z", 56)
    for i in range(-14, 15):  # planks across the ball, a brass ring round them
        y = i * 0.098
        half = math.sqrt(max((r0 - 0.05) ** 2 - (abs(y) + 0.046) ** 2, 0))
        if half > 0.08:
            k.box((0, y, floor - 0.008), (2 * half, 0.091, 0.022), "#7d4a26", "wood", 0.003, vary=0.12)
    k.hoop((0, 0, floor + 0.004), r0 - 0.025, 0.020, BRASS, "chrome", "Z", n=65, seg=8)
    # meridians of brass between the ports, riveted; they meet round the lamp of the ceiling
    for az in (47, 100, 152, 180, 208, 260, 313):
        p = np.array([C + aim(az, e) * (ri - 0.012) for e in np.linspace(-41, 76, 36)])
        k.tube(p, 0.017, BRASS, "steel", 8)
        for q in p[1:-1:3]:
            for sd in (-1, 1):
                w = q + np.cross(aim(az, 0), (0, 0, 1)) * 0.045 * sd
                d = w - C
                d /= np.linalg.norm(d)
                k.dome(C + d * (ri - 0.002), (0.011, 0.011, 0.008), BRASS, "steel", 7, 3, -d)
    k.hoop((0, 0, C[2] + math.sin(math.radians(76)) * ri), math.cos(math.radians(76)) * ri, 0.030, BRASS, "chrome", "Z", n=41, seg=10)
    k.lathe([(C[2] + 1.55, 0.0), (C[2] + 1.57, 0.12), (C[2] + 1.66, 0.19), (C[2] + 1.80, 0.21)], (0, 0, 0), "#ffe6b0", "lamp", "Z", 32)
    for i in range(6):
        t = i * TAU / 6
        k.tube([(math.cos(t) * 0.225 * a, math.sin(t) * 0.225 * a, C[2] + z) for a, z in ((0.1, 1.53), (0.6, 1.55), (0.95, 1.65), (1.02, 1.80))], 0.008, BRASS, "chrome", 7)
    for y in (-0.42, 0.42):
        k.armchair(0.10, y, floor + 0.46, 0.60, "#641a16", "#d9b86a", 15, head=False, belt=False, high=0.60, step=0.014, keep=0.2)
        k.box((0.10, y, floor + 0.20), (0.46, 0.50, 0.30), WALNUT, "wood", 0.03)
        for s in (-1, 1):
            k.box((0.13, y + s * 0.315, floor + 0.60), (0.40, 0.055, 0.045), WALNUT, "wood", 0.016)
            k.bar((0.28, y + s * 0.315, floor + 0.32), (0.28, y + s * 0.315, floor + 0.58), 0.014, BRASS, "chrome", 10)
    # the boards of instruments on both sides of the great window: walnut, brass bezels
    names = ((("0", "2", "4", "6", "8"), "FOND x100"), (("0", "20", "40"), "PRESSION"), (("N", "E", "S", "O", "N"), "CAP")), ((("-2", "0", "2"), "ASSIETTE"), (("0", "10", "20", "30"), "OXYGENE"), (("0", "12", "24"), "VOLTS"))
    for sg, three in ((1, names[0]), (-1, names[1])):
        w = aim(sg * 50, -4)
        with k.on(C + w * (ri - 0.115), -w):
            k.plate(k.round_loop([(-0.125, -0.42), (0.125, -0.42), (0.125, 0.42), (-0.125, 0.42)], 0.05, 5), 0.030, WALNUT, "wood", bevel=0.006)
            loop = np.column_stack([k.round_loop([(-0.125, -0.42), (0.125, -0.42), (0.125, 0.42), (-0.125, 0.42)], 0.05, 5), np.full(20, 0.010)])
            k.tube(np.vstack([loop, loop[:1]]), 0.006, BRASS, "chrome", 8, False)
            for i, (figs, name) in enumerate(three):
                with k.on((0, 0.27 - i * 0.215, 0.016), (0, 0, 1), (0, 1, 0)):
                    k.dial(0, 0, 0.088, figs, name, ticks=40, face="#efe6cc", ink="#1b1712", ring=BRASS, hand=(0.55, 0.35, 0.62)[i], lit=False)
            for i in range(4):
                with k.on((-0.075 + i * 0.05, -0.345, 0.016), (0, 0, 1), (0, 1, 0)):
                    k.toggle(0, 0, i % 2 == 0)
        for z in (-0.42, 0.42):  # what holds the board to the ball
            q = C + w * (ri - 0.10) + np.array([0, 0, z * 0.7])
            k.bar(q, q + w * 0.16, 0.014, BRASS, "steel", 8)
        k.valve(C + aim(sg * 50, -27) * (ri - 0.14), -aim(sg * 50, -27), 0.085)
        k.valve(C + aim(sg * 100, -20) * (ri - 0.12), -aim(sg * 100, -20), 0.10, "#2c5f86")
        n = np.linspace(0, 1, 44)
        run = np.minimum(np.minimum(n, 1 - n) / 0.06, 1)  # out of the wall, along it, and back into it
        k.tube(np.array([C + aim(sg * (56 + 100 * q), -29 + 7 * min(q / 0.35, 1) ** 2 * (3 - 2 * min(q / 0.35, 1))) * (ri + 0.03 - 0.085 * w * w * (3 - 2 * w)) for q, w in zip(n, run)]), 0.024, "#a9683f", "steel", 12)
        k.tube(np.array([C + aim(sg * (76 + 92 * q), -29) * (ri + 0.03 - 0.075 * w * w * (3 - 2 * w)) for q, w in zip(n, run)]), 0.016, BRASS, "steel", 10)
    # the lever that steers, low before the window; a chart table and a lamp behind
    k.lathe([(floor, 0.15), (floor + 0.02, 0.15), (floor + 0.04, 0.05), (floor + 0.50, 0.035), (floor + 0.52, 0.0)], (0.92, 0, 0), BRASS, "steel", "Z", 28)
    k.helm((0.92, 0, floor + 0.53), (-0.75, 0, 1), 0.17)
    k.box((-1.12, 0, floor + 0.62), (0.44, 1.05, 0.035), WALNUT, "wood", 0.012)
    k.box((-1.12, 0.02, floor + 0.641), (0.32, 0.58, 0.004), "#e8dcb8", "cloth", 0.0)
    for s in (-1, 1):
        k.bar((-1.12, s * 0.42, floor), (-1.12, s * 0.42, floor + 0.60), 0.020, BRASS, "steel", 12)
    k.lathe([(floor + 0.64, 0.06), (floor + 0.66, 0.05), (floor + 0.67, 0.012), (floor + 0.86, 0.012)], (-1.22, -0.40, 0), BRASS, "chrome", "Z", 20)
    k.lathe([(floor + 0.84, 0.10), (floor + 0.95, 0.045)], (-1.22, -0.40, 0), "#2f6f4f", "paint", "Z", 24)
    k.dome((-1.22, -0.40, floor + 0.85), (0.05, 0.05, 0.03), "#ffe6b0", "lamp", 14, 5, (0, 0, -1))


# -- the airship ---------------------------------------------------------------------------------------------------------------------
AIR_Z, AIR_X = 8.0, -3.4


def tour_zeppelin():
    k = Craft()
    ivory, teal, copper = "#e9e4d6", "#1d5b63", "#b8703a"
    L, R = 36.0, 4.9
    x = np.linspace(-1, 1, 84)
    r = R * np.maximum(1 - np.abs(np.where(x > 0.15, (x - 0.15) / 0.85, (x - 0.15) / 1.15)) ** np.where(x > 0.15, 2.5, 2.1), 0) ** np.where(x > 0.15, 0.5, 0.72)
    st = [(AIR_X + q * L / 2, max(w, 0.02), max(w, 0.02), AIR_Z) for q, w in zip(x, r)]

    def paint(m):
        t = math.degrees(math.atan2(m[2] - AIR_Z, abs(m[1])))  # along the gores: the lines run to the nose
        if m[0] > AIR_X + L * 0.476:
            return copper
        return teal if t < -33 else copper if t < -27 else ivory
    side = fuselage(k, st, paint, 60)
    for i in range(20):  # the seams of its cloth
        t = (i + 0.5) * TAU / 20
        k.tube([(a, math.cos(t) * w * 1.001, AIR_Z + math.sin(t) * w * 1.001) for a, w, _, _ in st[2:-2]], 0.016, "#c9c4b4" if math.sin(t) > -0.5 else "#174a51", "cloth", 3)
    nose = AIR_X + L / 2
    k.lathe([(nose - 0.10, 0.30), (nose + 0.02, 0.26), (nose + 0.10, 0.10), (nose + 0.42, 0.07), (nose + 0.44, 0)], (0, 0, AIR_Z), "#c9ced2", "steel", "X", 24)
    for i in range(12):  # battens of the nose
        t = (i + 0.1) * TAU / 12
        k.tube([(a, math.cos(t) * (w - 0.014), AIR_Z + math.sin(t) * (w - 0.014)) for a, w, _, _ in st[-9:-1]], 0.026, "#8f5529", "paint", 6)
    for t in (90, 210, 330):  # three fins, each with its rudder and the stays
        u = np.array([0, math.cos(math.radians(t)), math.sin(math.radians(t))])
        w = np.cross(u, (1, 0, 0))
        for lead, chord, col, thick in (((-13.4, -15.2, -16.2), (4.3, 3.1, 2.2), teal, 0.09), ((-17.75, -18.35, -18.45), (1.15, 1.0, 0.8), ivory, 0.06)):
            rows = [[np.array([a - p[0], 0, AIR_Z]) + u * d + w * p[1] for p in k.airfoil(c, thick, camber=0)] for d, a, c in zip((1.7, 4.0, 5.1), lead, chord)]
            k.rows(rows, col)
            k.lid(rows[-1], col, "paint", u)
        for s in (-1, 1):
            k.line(np.array([-15.6, 0, AIR_Z]) + u * 4.0, np.array([-14.4, 0, AIR_Z]) + u * 2.2 + w * s * 2.2, 0, 0.016, "#7c8489", "steel", 2)
    def engine():
        cy, cz = -5.95, AIR_Z - 1.4
        k.tube([(-1.3, -4.35, cz + 0.2), (-1.3, cy + 0.3, cz)], [0.17, 0.13], ivory, "paint", 14)
        k.line((-0.2, -4.5, cz + 0.7), (-0.9, cy + 0.2, cz + 0.1), 0, 0.022, "#c9ced2", "steel", 2)
        k.line((-2.4, -4.5, cz + 0.7), (-1.7, cy + 0.2, cz + 0.1), 0, 0.022, "#c9ced2", "steel", 2)
        k.lathe([(-2.45, 0.0), (-2.40, 0.12), (-2.0, 0.34), (-1.2, 0.42), (-0.55, 0.40), (-0.28, 0.30), (-0.26, 0.2)], (0, cy, cz), teal, "paint", "X", 32)
        k.lathe([(-0.60, 0.408), (-0.50, 0.406)], (0, cy, cz), copper, "paint", "X", 32)
        for i in range(5):
            k.box((-1.3 + i * 0.09, cy - 0.415, cz), (0.05, 0.03, 0.26), BLACK, "plain", 0.004)
        k.tube([(-1.9, cy - 0.30, cz - 0.20), (-2.2, cy - 0.40, cz - 0.24)], 0.05, "#6b6259", "steel", 10)
    both(k, engine)
    k.lathe([(-21.75, 0.24), (-21.2, 0.32), (-20.6, 0.55)], (0, 0, AIR_Z), teal, "paint", "X", 28)
    for fl in (False, True):
        k.decal(side, "ARIETTA", -3.2, AIR_Z + 0.95, 1.75, teal, flip=fl, off=0.012)
    k.note((3.7, -_wide(st, 3.7, 1.0), AIR_Z + 1.0), (0.05, -1, 0.21), 1.9, copper)
    k.note((3.7, _wide(st, 3.7, 1.0), AIR_Z + 1.0), (0.05, 1, 0.21), 1.9, copper)
    k.dome((-1.5, 0, AIR_Z + R + 0.0), (0.12, 0.12, 0.12), "#ff3b2a", "lamp", 12, 5)
    _gondola(k, ivory, teal, copper)
    return k.done("tour_zeppelin", hollow=0.62, reach=0.7, rays=28)


def _wide(st, x, up):
    q = np.array(st)
    return math.sqrt(np.interp(x, q[:, 0], q[:, 1]) ** 2 - up**2) + 0.02


def _gondola(k, ivory, teal, copper):
    def field(P):
        d = slab_box(P, (-4.3, -1.18, 0.62), (4.9, 1.18, 3.62), 0.34)
        return smax(d, ell(P, (-0.9, 0, 2.05), (5.45, 1.75, 1.95)), 0.35)
    room = lambda P: slab_box(P, (-3.9, -1.2, 0.86), (4.8, 1.2, 3.02), 0.10)

    def glass(P):
        ay = np.abs(P[:, 1])
        bay = np.abs((P[:, 0] / 1.15 + 0.5) % 1 - 0.5) * 1.15  # a post at each 1.15 m, as the light of the cabin reckons
        band = smax(smax(slab_box(P, (-3.45, -2, 1.55), (2.30, 2, 2.62), 0.10), 0.085 - bay, 0.07), 0.7 - ay, 0.03)
        front = slab_box(P, (2.42, -2, 1.26), (6.0, 2, 2.70), 0.16)
        return np.minimum(band, front)
    nacelle(k, field, (-4.6, -1.35, 0.4), (4.9, 1.35, 3.8), room, glass, ivory, "#d9d2c0", 0.030, 0.048, 0.012, 0.18, 0.030)
    grid = np.linspace(0, 6, 601)
    def edge(z, x=None):  # the shell at height z: how far forward on the middle line, or how wide at x
        P = np.column_stack([grid, 0 * grid, 0 * grid + z]) if x is None else np.column_stack([0 * grid + x, grid / 4, 0 * grid + z])
        return (grid if x is None else grid / 4)[max(int((field(P) < 0).sum()) - 1, 0)]
    up = np.linspace(1.22, 2.74, 20)  # the posts of the great pane, bent like it
    k.tube([(edge(z) - 0.012, 0, z) for z in up], 0.024, ivory, "paint", 14)
    for s in (-1, 1):
        k.tube([(3.42, s * (edge(z, 3.42) - 0.012), z) for z in up], 0.026, ivory, "paint", 14)
        k.tube([(x, s * (edge(1.0, x) + 0.014), 1.0) for x in np.linspace(-4.2, 4.0, 40)], 0.013, copper, "paint", 8)
    for z, wide in ((1.255, 0.030), (2.715, 0.028)):  # the padded edge under and over the great pane, seen from the seats
        xs = [2.52, *np.linspace(2.7, edge(z) - 0.10, 14), *(edge(z) - np.array([0.07, 0.045, 0.03]))]
        half = [(x, edge(z, x) - 0.035) for x in xs]
        k.tube([(x, -y, z) for x, y in half] + [(x, y, z) for x, y in half[::-1]], wide, "#1c1d20", "leather", 12)
    # a skirt in teal, the copper line, the seam with the envelope, wheel, steps
    skirt = lambda P: np.maximum(field(P) - 0.018, np.maximum(P[:, 2] - 1.00, -(field(P) + 0.045)))
    s = k.solid(skirt, (-4.7, -1.4, 0.4), (4.9, 1.4, 1.1), 0.034, 0.15)
    s.field = lambda P: field(P) - 0.018
    k.put(s, teal, "paint", (teal, "paint"), 0.006)
    k.bar((0.7, 0, 0.70), (0.7, 0, 0.36), 0.06, "#c9ced2", "steel", 12)
    k.box((0.7, 0, 0.42), (0.10, 0.30, 0.06), "#c9ced2", "steel", 0.02)
    k.lathe([(-0.09, 0.12), (-0.10, 0.24), (0, 0.27), (0.10, 0.24), (0.09, 0.12)], (0.7, 0, 0.27), BLACK, "rubber", "Y", 24)
    k.lathe([(-0.10, 0.02), (-0.095, 0.12), (0.095, 0.12), (0.10, 0.02)], (0.7, 0, 0.27), SILVER, "steel", "Y", 20)
    k.lamp_pod((4.02, 0, 0.92), (1, 0, -0.25), 0.11, teal)
    # the saloon: floor, panels of wood under the windows, ceiling with its lights
    ys = np.linspace(0.02, 1.2, 60)  # the carpet, as wide as the shell lets it be
    half = [(x, ys[max(int((field(np.column_stack([np.full(60, x), ys, np.full(60, 0.89)])) < -0.05).sum()) - 1, 0)]) for x in np.linspace(-3.85, 4.15, 40)]
    k.flat(np.array([(x, -y) for x, y in half] + [(x, y) for x, y in half[::-1]]), "#3b2f2a", "cloth", 0.905)
    k.box((-0.55, 0, 0.909), (6.4, 0.46, 0.010), teal, "cloth", 0.002)
    def walls():
        for i in range(5):
            x = -2.875 + i * 1.15
            y = -min(1.085, edge(0.93, x + 0.545) - 0.05)
            k.box((x, y, 1.20), (1.09, 0.03, 0.52), "#7a4a28", "wood", 0.008, vary=0.08)
            k.box((x, y + 0.019, 1.20), (0.94, 0.012, 0.38), "#8f5a32", "wood", 0.006, vary=0.08)
        k.box((-0.58, -1.05, 1.50), (5.8, 0.11, 0.035), "#6b3a1d", "wood", 0.012)
        k.bar((-3.3, -0.93, 2.80), (2.2, -0.93, 2.80), 0.014, BRASS, "chrome", 10)
        k.box((-0.55, -0.72, 2.985), (5.6, 0.07, 0.03), "#ffeec8", "lamp", 0.008)
        for x in np.arange(-3.45, 2.4, 1.15):  # curtains tied at the posts
            for q in range(4):
                k.tube(smooth_path([(x - 0.055 + q * 0.037, -0.955, 2.78), (x - 0.045 + q * 0.030, -0.965, 2.3), (x - 0.028 + q * 0.018, -0.985, 1.98), (x - 0.045 + q * 0.030, -0.975, 1.58)], 4), 0.021, copper, "cloth", 7)
            k.box((x, -0.965, 1.98), (0.105, 0.055, 0.03), BRASS, "steel", 0.008)
        for x in (1.30, 0.15, -1.00, -2.15):
            k.armchair(x, -0.62, 1.34, 0.50, "#d8c7a4", teal, 16, head=True, belt=True, high=0.56, step=0.0195, keep=0.2)
            k.box((x, -0.62, 1.06), (0.36, 0.34, 0.30), "#4a2a17", "wood", 0.025)
    both(k, walls)
    for x, y, who, look in ((1.30, 0.62, "guest_window", 58), (1.30, -0.62, "guest_elder", -12), (0.15, 0.62, "guest_child", 48), (0.15, -0.62, "guest_reader", 0), (-1.00, -0.62, "guest_dreamer", -30), (-2.15, 0.62, "guest_reader", 0)):
        k.sitter(who, x, y, 1.34, look=look)
    k.box((-3.55, 0, 1.95), (0.05, 2.06, 2.10), "#7a4a28", "wood", 0.0)  # the after wall with its door
    k.box((-3.515, 0, 1.86), (0.03, 0.72, 1.86), "#8f5a32", "wood", 0.01)
    k.lathe([(-3.500, 0.20), (-3.485, 0.20), (-3.480, 0.15)], (0, 0, 2.25), BRASS, "chrome", "X", 32)
    k.lathe([(-3.490, 0.155), (-3.488, 0)], (0, 0, 2.25), "#26404a", "chrome", "X", 32)
    k.dome((-3.49, -0.27, 1.80), (0.03, 0.03, 0.04), BRASS, "chrome", 14, 6, (1, 0, 0))
    k.box((2.36, 0, 2.94), (0.06, 1.9, 0.12), "#6b3a1d", "wood", 0.02)
    # the two seats before the great pane
    for y in (-0.44, 0.44):
        k.armchair(2.72, y, 1.36, 0.50, "#6e3c1c", "#e9d8b6", 13, head=False, belt=True, high=0.54, step=0.014, keep=0.2)
        k.sitter("crew_helm" if y > 0 else "crew_helm_b", 2.72, y, 1.36)
        k.box((2.72, y, 1.08), (0.36, 0.36, 0.34), "#24272c", "paint", 0.03)
    hood = lambda P: smin(slab_box(P, (3.52, -0.46, 1.30), (3.98, 0.46, 1.62), 0.06), slab_box(P, (2.86, -0.10, 0.88), (3.80, 0.10, 1.34), 0.04), 0.10)
    k.put(k.solid(lambda P: smax(hood(P), field(P) + 0.05, 0.02), (2.75, -0.55, 0.82), (4.1, 0.55, 1.72), 0.014, 0.2), "#1f2024", "leather")
    with k.on((3.512, 0, 1.475), (-1, 0, 0.12)):
        k.plate(k.round_loop([(-0.43, -0.125), (0.43, -0.125), (0.43, 0.115), (-0.43, 0.115)], 0.05, 5), 0.014, "#5b2f17", "wood", bevel=0.003)
        with k.on((0, 0, 0.0080), (0, 0, 1), (0, 1, 0)):
            k.lcd(-0.30, 0.0, 0.18, 0.145, "horizon")
            k.lcd(0.30, 0.0, 0.18, 0.145, "map", seed=12)
            for i, (figs, name, h) in enumerate(((range(0, 10), "ALTITUDE", 0.5), (range(0, 9, 2), "GAZ", 0.7), (range(0, 81, 20), "KM / H", 0.55), (("-2", "0", "2"), "M / S", 0.5))):
                k.dial(-0.125 + (i % 2) * 0.25 * 0.5 + (0.0 if i % 2 == 0 else 0.0), 0.050 - (i // 2) * 0.104, 0.046, figs, name, ticks=24, hand=h, ring=BRASS)
            for i in range(4):
                k.toggle(0.085 + i * 0.030, -0.075, i % 2 == 0)
                k.lamp(0.085 + i * 0.030, 0.075, 0.007, ("#46e08a", "#ffb02e")[i % 2])
    with k.on((3.12, 0, 1.352), (0, 0, 1), (1, 0, 0)):
        k.quadrant(0, 0.02, [("#17181b", 0.6), ("#c4261d", 0.6), ("#e7a72e", 0.35)], 0.12)
    for y in (-0.44, 0.44):  # a wheel each, as in the great airships
        k.bar((3.50, y * 0.80, 1.40), (3.22, y * 0.95, 1.53), 0.016, BRASS, "steel", 12)
        k.helm((3.21, y * 0.95, 1.535), (-1, 0, 0.42), 0.140, "#4a2413")
    headset(k, (2.50, 0.0, 2.80), "#1d5b63")


# -- the saucer ----------------------------------------------------------------------------------------------------------------------
def tour_saucer():
    k = Craft()
    metal, dark, cyan = "#b4bac0", "#50575e", "#8ff0ff"
    seg = 96
    low = smooth_path([(0.0, 0.52), (0.9, 0.53), (1.8, 0.66), (2.8, 0.98), (3.7, 1.36), (4.28, 1.62)], 5)
    high = smooth_path([(4.32, 2.14), (3.9, 2.26), (3.2, 2.42), (2.6, 2.56), (2.25, 2.68), (2.10, 2.80)], 5)
    def plates(path, edges, up):
        for j in range(len(edges) - 1):
            r = np.linspace(edges[j] + 0.007, edges[j + 1] - 0.007, 9)
            q = path[np.argsort(path[:, 0])]
            z = np.interp(r, q[:, 0], q[:, 1])
            for i in range(20):
                t = [np.radians(9 + 18 * i) + np.linspace(0.007 / a, math.radians(18) - 0.007 / a, 7) for a in r]
                v = np.array([(a * math.cos(b), a * math.sin(b), c) for a, c, row in zip(r, z, t) for b in row])
                f = [(m * 7 + n, (m + 1) * 7 + n, (m + 1) * 7 + n + 1, m * 7 + n + 1)[::up] for m in range(8) for n in range(6)]
                g = 0.93 + 0.13 * ((i * 7 + j * 5) % 9) / 8
                k.add(v, f, "#" + "".join(f"{min(int(int(metal[c:c + 2], 16) * g), 255):02x}" for c in (1, 3, 5)), "steel")
    k.ranked(0, lambda: (k.lathe([(z + 0.016, r) for r, z in low], (0, 0, 0), dark, "plain", "Z", seg), k.lathe([(z - 0.016, r) for r, z in high], (0, 0, 0), dark, "plain", "Z", seg)))
    k.ranked(0, lambda: (plates(high, (2.10, 3.35, 4.32), 1), plates(low, (0.55, 1.55, 2.9, 4.28), -1)))
    a = np.linspace(-math.pi / 2, math.pi / 2, 13)  # the rim: two bright lips and the band of light between them
    k.ranked(0, lambda: (k.lathe([(1.62 + 0.10 * (1 + math.sin(t)), 4.28 + 0.20 * math.cos(t) * 0.9 + 0.02) for t in a], (0, 0, 0), "#d6dade", "chrome", "Z", seg),
                         k.lathe([(1.94 + 0.10 * (1 + math.sin(t)), 4.30 + 0.20 * math.cos(t) * 0.9) for t in a], (0, 0, 0), "#d6dade", "chrome", "Z", seg),
                         k.lathe([(1.80, 4.36), (1.88, 4.41), (1.96, 4.36)], (0, 0, 0), cyan, "lamp", "Z", seg)))
    # plates: seams along the radius and round, rivets on both sides of them
    def seam(path, n, shift, r0, r1, up):
        p = np.array([q for q in path if r0 <= q[0] <= r1])
        for i in range(n):
            t = (i + shift) * TAU / n
            c, s = math.cos(t), math.sin(t)
            for w in (-0.045, 0.045):
                L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
                for d in np.arange(0.08, L[-1], 0.17):
                    r, z = np.interp(d, L, p[:, 0]), np.interp(d, L, p[:, 1])
                    k.dome((r * c - s * w, r * s + c * w, z), (0.013, 0.013, 0.008), metal, "steel", 6, 2, (0, 0, up))
    seam(high, 20, 0.5, 2.15, 4.3, 1)
    seam(low, 20, 0.5, 1.55, 4.25, -1)
    for az in (90, 270):  # its name, small, on both flanks
        c, q = math.cos(math.radians(az)), math.sin(math.radians(az))
        with k.on((3.86 * c, 3.86 * q, np.interp(3.86, high[::-1, 0], high[::-1, 1]) + 0.012), (0.27 * c, 0.27 * q, 1), (-c, -q, 0)):
            k.words("OVERTURE", 0, 0.06, 0.15, "#2f4d63", "paint", 0.004)
            k.words("ML-42", 0, -0.12, 0.09, "#2f4d63", "paint", 0.004)
    # hatches and grilles on the top, lamps under the rim, the engine in the belly, three feet
    for az in (60, 180, 300):
        c, s = math.cos(math.radians(az)), math.sin(math.radians(az))
        with k.on((3.62 * c, 3.62 * s, np.interp(3.62, high[::-1, 0], high[::-1, 1]) + 0.004), (0.24 * c, 0.24 * s, 1), (c, s, 0)):
            k.plate(rrect(0, 0, 0.72, 0.34, 0.08), 0.020, "#9aa1a8", "steel", bevel=0.006)
            for i in range(9):
                k.box((-0.28 + i * 0.07, 0, 0.014), (0.028, 0.25, 0.012), "#1c1f22", "plain", 0.004)
    for i in range(30):
        t = i * TAU / 30
        c, s = math.cos(t), math.sin(t)
        r = 3.95
        z = np.interp(r, low[:, 0], low[:, 1])
        with k.on((r * c, r * s, z), (0.45 * c, 0.45 * s, -1), (c, s, 0)):
            k.lathe([(-0.02, 0.105), (0.012, 0.105), (0.020, 0.090), (0.016, 0.075)], (0, 0, 0), "#d6dade", "chrome", "Z", 18)
            k.dome((0, 0, 0.0), (0.078, 0.078, 0.045), "#ffe9b8" if i % 3 else cyan, "lamp", 14, 4)
    k.lathe([(0.36, 0.0), (0.38, 0.42), (0.44, 0.52), (0.56, 0.60)], (0, 0, 0), "#30353a", "steel", "Z", 56)
    k.lathe([(0.340, 0.0), (0.345, 0.16), (0.375, 0.20)], (0, 0, 0), cyan, "glow", "Z", 40)
    for r in (0.30, 0.42):
        k.hoop((0, 0, 0.385 + (r - 0.3) * 0.25), r, 0.020, cyan, "glow", "Z", n=49, seg=8)
    for az in (0, 120, 240):
        c, s = math.cos(math.radians(az)), math.sin(math.radians(az))
        k.lathe([(0.34, 0.0), (0.37, 0.16), (0.46, 0.30), (0.62, 0.38), (0.82, 0.41)], (2.05 * c, 2.05 * s, 0), "#9aa1a8", "steel", "Z", 40)
        k.hoop((2.05 * c, 2.05 * s, 0.76), 0.43, 0.028, "#d6dade", "chrome", "Z", n=41, seg=8)
    # the collar and the dome: clear glass in ten ribs, none straight ahead
    k.lathe([(2.72, 2.17), (2.80, 2.18), (2.88, 2.14), (2.91, 2.06), (2.90, 1.99)], (0, 0, 0), "#d6dade", "chrome", "Z", seg)
    for i in range(40):
        t = i * TAU / 40
        k.dome((math.cos(t) * 2.165, math.sin(t) * 2.165, 2.80), (0.016, 0.016, 0.012), dark, "steel", 8, 3, (math.cos(t), math.sin(t), 0))
    dome = lambda e: (2.03 * math.cos(e), 2.88 + 1.46 * math.sin(e))
    k.lathe([dome(e)[::-1] for e in np.linspace(0, math.pi / 2, 20)], (0, 0, 0), "#dfe8ec", "glass", "Z", 80)
    for i in range(10):
        t = math.radians(18 + 36 * i)
        k.tube([(dome(e)[0] * math.cos(t), dome(e)[0] * math.sin(t), dome(e)[1]) for e in np.linspace(0, math.radians(76), 18)], 0.026, "#c6cbd0", "steel", 10)
    k.hoop((0, 0, dome(math.radians(76))[1]), dome(math.radians(76))[0], 0.034, "#c6cbd0", "steel", "Z", n=49, seg=10)
    k.lathe([(4.31, 0.50), (4.355, 0.42), (4.38, 0.16), (4.44, 0.12), (4.47, 0.0)], (0, 0, 0), "#d6dade", "chrome", "Z", 40)
    k.lathe([(4.30, 0.49), (4.29, 0.0)][::-1], (0, 0, 0), "#e8e6df", "paint", "Z", 40)
    k.bar((0, 0, 4.45), (0, 0, 4.95), 0.012, "#d6dade", "chrome", 8)
    k.dome((0, 0, 4.95), (0.035, 0.035, 0.05), "#ff5a3c", "lamp", 12, 5)
    _saucer_inside(k, cyan)
    return k.done("tour_saucer", hollow=0.60, reach=0.6, rays=30)


def _saucer_inside(k, cyan):
    floor, orange, white = 1.74, "#c9521c", "#e6e3da"
    k.lathe([(floor, 0.0), (floor, 1.97)][::-1], (0, 0, 0), "#30343a", "rubber", "Z", 72)
    k.f[-1] = _facing(k, (0, 0, 1))
    for r in (0.62, 1.22, 1.88):
        k.hoop((0, 0, floor + 0.002), r, 0.014, "#c6cbd0", "steel", "Z", n=73, seg=6)
    k.hoop((0, 0, floor + 0.004), 1.80, 0.022, cyan, "lamp", "Z", n=73, seg=6)
    k.lathe([(floor, 1.975), (floor + 0.25, 1.985), (2.90, 1.985)], (0, 0, 0), white, "leather", "Z", 80, inside=True)
    f = k.f[-1]
    p = k.v[-1][f - (k.count - len(k.v[-1]))]
    if (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, :2] * p.mean(1)[:, :2]).sum() > 0:
        k.f[-1] = f[:, ::-1]
    for i in range(40):  # the wall in stuffed flutes
        t = (i + 0.5) * TAU / 40
        k.tube([(1.985 * math.cos(t), 1.985 * math.sin(t), floor + 0.05), (2.0 * math.cos(t), 2.0 * math.sin(t), 2.46)], 0.072, white, "leather", 8)
    # the ring of the desk, open at the back where one comes in
    arc = np.radians(np.linspace(-118, 118, 73))
    def ring(rows, color, matter):
        rows = np.array([[(r * math.cos(t), r * math.sin(t), z) for t in arc] for r, z in rows])
        n, m = rows.shape[:2]
        f = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(n - 1) for i in range(m - 1)]
        k.add(rows.reshape(-1, 3), [q[::-1] for q in f], color, matter)
    ring([(1.62, floor + 0.10), (1.50, floor + 0.55), (1.44, 2.40), (1.46, 2.43)], white, "paint")
    ring([(1.46, 2.43), (1.82, 2.62)], "#22262b", "paint")
    ring([(1.82, 2.62), (1.86, 2.63), (2.02, 2.60)], white, "paint")
    for t in (arc[0], arc[-1]):  # its two ends
        c, s = math.cos(t), math.sin(t)
        q = np.array([(r * c, r * s, z) for r, z in ((1.62, floor + 0.10), (1.50, floor + 0.55), (1.44, 2.40), (1.46, 2.43), (1.82, 2.62), (2.0, 2.60), (2.0, floor + 0.10))])
        k.lid(q, white, "paint", (-s, c, 0) if t > 0 else (s, -c, 0))
    k.tube([(1.443 * math.cos(t), 1.443 * math.sin(t), 2.415) for t in arc], 0.013, "#d6dade", "chrome", 8)
    k.tube([(1.60 * math.cos(t), 1.60 * math.sin(t), floor + 0.11) for t in arc], 0.018, cyan, "lamp", 8)
    def board(az, build):
        t = math.radians(az)
        c, s = math.cos(t), math.sin(t)
        with k.on((1.64 * c, 1.64 * s, 2.527), (-0.467 * c, -0.467 * s, 0.884), (0.884 * c, 0.884 * s, 0.467)):
            build()
    def screen(what, seed):
        k.plate(rrect(0, 0, 0.52, 0.31, 0.06), 0.016, "#c6cbd0", "steel", bevel=0.004)
        with k.on((0, 0, 0.017), (0, 0, 1), (0, 1, 0)):
            k.lcd(0, 0, 0.42, 0.235, what, seed=seed)
    def keys(n):
        for i in range(n):
            for j in range(4):
                k.button(-0.155 + i * 0.062, -0.095 + j * 0.060, 0.046, 0.040, "#3a3f46", ("#8ff0ff", "#ffb02e", "#ff5a3c", "#8df0a0", "#f4ecd8")[(i * 3 + j * 2) % 5], 0.002)
    def dials():
        for i, (figs, name, h) in enumerate(((range(0, 10, 3), "PARSECS", 0.6), (range(0, 7), "G", 0.25))):
            with k.on((0, 0, 0.004), (0, 0, 1), (0, 1, 0)):
                k.dial(-0.095 + i * 0.19, 0.02, 0.080, figs, name, ticks=30, hand=h, face="#0f1c22")
        for i in range(6):
            k.lamp(-0.15 + i * 0.06, -0.105, 0.010, ("#8ff0ff", "#ffb02e", "#8df0a0")[i % 3])
    def slides():
        for i in range(5):
            x = -0.14 + i * 0.07
            k.flat(rrect(x, 0, 0.014, 0.24, 0.006), "#050607", "plain", 0.002)
            k.box((x, -0.07 + (i * 37 % 100) / 700, 0.016), (0.042, 0.026, 0.026), (orange, "#e6e3da")[i % 2], "paint", 0.006)
    for az, b in ((0, lambda: screen("horizon", 3)), (24, lambda: keys(6)), (-24, lambda: keys(6)), (48, lambda: screen("map", 21)), (-48, lambda: screen("bars", 4)), (72, dials), (-72, dials), (96, slides), (-96, slides)):
        board(az, b)
    # a small world of light in the middle, on its foot
    k.lathe([(floor, 0.24), (floor + 0.03, 0.22), (floor + 0.06, 0.07), (floor + 0.42, 0.055), (floor + 0.48, 0.13), (floor + 0.50, 0.14)], (0.95, 0, 0), "#d6dade", "chrome", "Z", 36)
    for up in (1, -1):
        k.dome((0.95, 0, floor + 0.60), (0.115, 0.115, 0.115), cyan, "glow", 28, 10, (0, 0, up))
    k.tube([(0.95 + 0.165 * math.cos(t), 0.165 * math.sin(t), floor + 0.60 + 0.05 * math.cos(t)) for t in np.linspace(0, TAU, 41)], 0.006, orange, "paint", 7)
    # three shells of the sixties: white outside, orange inside, on trumpet feet
    for x, y, turn in ((0.12, -0.55, 0), (0.12, 0.55, 0), (-1.02, 0, 0)):
        def egg():
            k.armchair(0, 0, floor + 0.44, 0.56, orange, "#f0c9a8", 15, head=True, belt=False, high=0.54, matter="cloth", step=0.0155, keep=0.2)
            n, c0, cut = np.array([0.80, 0, 0.60]), np.array([-0.05, 0, floor + 0.82]), np.array([0.20, 0, floor + 0.80])
            for size, color, matter, turn in (((0.47, 0.44, 0.66), white, "paint", 1), ((0.445, 0.415, 0.635), "#8d3a15", "cloth", -1)):
                E = np.array(size)  # an egg cut by a slanting plane: rings round the way it opens
                m = E * n
                d = float(n @ (cut - c0)) / np.linalg.norm(m)
                m /= np.linalg.norm(m)
                u = np.cross(m, (0, 1, 0))
                a, b = np.linspace(0.02, math.acos(-d), 18), np.linspace(0, TAU, 41)
                q = np.array([(-m * math.cos(i) + (u * math.cos(j) + np.array([0, 1, 0]) * math.sin(j)) * math.sin(i)) * E + c0 for i in a for j in b])
                k.add(q, [(i * 41 + j, i * 41 + j + 1, (i + 1) * 41 + j + 1, (i + 1) * 41 + j)[::turn] for i in range(17) for j in range(40)], color, matter)
                f = k.f[-1]
                p = q[f - (k.count - len(q))]
                if ((np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * (p.mean(1) - c0)).sum() > 0) != (turn == 1):
                    k.f[-1] = f[:, ::-1]
                if turn == 1:
                    rim = q[-41:]
                else:
                    k.tube((q[-41:] + rim) / 2, 0.017, white, "paint", 10, False)
            k.lathe([(floor - 0.18, 0.27), (floor - 0.16, 0.26), (floor - 0.12, 0.14), (floor - 0.04, 0.06), (floor + 0.22, 0.05)], (-0.03, 0, 0), "#d6dade", "chrome", "Z", 36)
        k.place(egg, (x, y, 0.18), turn)  # high enough to look over the rim
    for s in (-1, 1):  # sticks between seat and desk
        k.tube(smooth_path([(1.47, s * 0.52, 2.30), (1.10, s * 0.54, 2.34), (0.98, s * 0.55, 2.42)], 5), 0.013, "#d6dade", "chrome", 10)
        for up in (1, -1):
            k.dome((0.975, s * 0.55, 2.45), (0.036, 0.036, 0.036), "#1d2024", "rubber", 18, 7, (0, 0, up))


# -- what turns ----------------------------------------------------------------------------------------------------------------------
# -- the diving bell of glass ----------------------------------------------------------------------------------------------------------
DIVE_C, DIVE_R = np.array([1.55, 0.0, 2.05]), 1.22


def tour_diver():
    k = Craft()
    orange, white, dark, C, R = "#d8641c", "#e6e5df", "#26292d", DIVE_C, DIVE_R
    # the ball of clear acrylic: one sheet, held by a ring of steel behind and a cradle below, a hatch on its top
    back = -0.52  # where the ring stands, from the middle of the ball
    rb = math.sqrt(R * R - back * back)
    el = np.linspace(math.acos(back / R), 0, 34)
    k.lathe([(math.cos(a) * R, math.sin(a) * R) for a in el], C, "#dcebee", "glass", "X", 72)
    k.lathe([(back - 0.10, rb - 0.05), (back - 0.10, rb + 0.07), (back - 0.03, rb + 0.10), (back + 0.05, rb + 0.085), (back + 0.07, rb + 0.03)], C, "#aeb4b8", "steel", "X", 72)
    k.lathe([(back - 0.10, rb - 0.05), (back + 0.05, rb - 0.03), (back + 0.07, rb + 0.03)], C, "#8f969b", "steel", "X", 72, inside=True)
    for i in range(24):
        a = i * TAU / 24
        k.dome((C[0] + back + 0.085, math.cos(a) * (rb + 0.05), C[2] + math.sin(a) * (rb + 0.05)), (0.012, 0.018, 0.018), SILVER, "steel", 8, 3, (1, 0, 0))
    k.lathe([(R * 0.965, 0.34), (R * 1.005, 0.355), (R * 1.03, 0.33), (R * 1.035, 0.0)], (C[0], C[1], C[2]), "#aeb4b8", "steel", "Z", 40)
    k.lathe([(R * 0.955, 0.0), (R * 0.965, 0.34)], (C[0], C[1], C[2]), "#8f969b", "steel", "Z", 40, inside=True)
    k.valve((C[0], 0, C[2] + R * 1.045), (0, 0, 1), 0.13, "#d9dcdd")
    # the body behind and above: a shell of orange, white below, with its spine and its tail
    body = lambda P: np.maximum(smin(smin(ell(P, (-1.35, 0, 2.25), (2.35, 0.92, 0.98)), ell(P, (-2.6, 0, 2.35), (1.6, 0.55, 0.62)), 0.35), cone(P, (-0.7, 0, 2.18), (1.3, 0, 2.05), 0.84, rb + 0.05), 0.30), P[:, 0] - (C[0] + back - 0.09))
    s = k.solid(body, (-4.4, -1.35, 0.75), (1.2, 1.35, 3.6), 0.065, 0.7)
    low, s = s.split(prism([(-5, 0), (2, 0), (2, 1.90), (-1.0, 1.82), (-5, 2.12)], "y", -2, 2))
    k.put(low, white, "paint", ("#5d6469", "steel"), 0.01)
    k.put(s, orange, "paint", ("#5d6469", "steel"), 0.01)
    side = k.thrown(body, "side", -1.4, 0.0)
    k.lid(np.array([(C[0] + back - 0.085, math.cos(a) * rb, C[2] + math.sin(a) * rb) for a in np.linspace(0, TAU, 60, endpoint=False)]), "#c9ccca", "paint", (1, 0, 0))
    k.wing([(-2.7, 0, 2.85, 1.35, 0.10), (-3.25, 0, 3.55, 0.85, 0.09), (-3.50, 0, 3.72, 0.50, 0.08)], orange, upright=True)
    for sg in (1, -1):
        for i in range(3):
            k.box((-3.42 - i * 0.06, sg * 0.052, 3.02 + i * 0.16), (0.62 - i * 0.10, 0.012, 0.06), white, "paint", 0.0)
    k.dome((-3.75, 0, 3.74), (0.05, 0.05, 0.06), "#ff3b2a", "lamp", 12, 5)
    # a bar of lamps over the ball
    k.tube(smooth_path([(0.50, -0.74, 2.82), (0.80, -0.92, 3.36), (1.10, 0, 3.62), (0.80, 0.92, 3.36), (0.50, 0.74, 2.82)], 8), 0.040, dark, "steel", 12)
    for y, z in ((-0.80, 3.62), (-0.40, 3.71), (0.0, 3.75), (0.40, 3.71), (0.80, 3.62)):
        k.lamp_pod((1.14 - abs(y) * 0.12, y, z), (1, y * 0.25, -0.35), 0.105, dark)

    def sided():
        # the pontoon with its batteries, its struts, the skid below
        y = -1.62
        P = lambda Q: smin(cone(Q, (2.05, y, 0.72), (-2.55, y, 0.72), 0.36, 0.36), slab_box(Q, (-2.2, y - 0.30, 0.36), (1.7, y + 0.30, 1.00), 0.14), 0.08)
        q = k.solid(P, (-3.05, y - 0.45, 0.25), (2.55, y + 0.45, 1.20), 0.050, 0.5)
        nose, q = q.split(prism([(1.75, 0), (3, 0), (3, 2), (1.75, 2)], "y", -4, 4))
        k.put(nose, white, "paint", (white, "paint"), 0.01)
        k.put(q, orange, "paint", (orange, "paint"), 0.01)
        for x in (-2.1, -0.9, 0.3, 1.5):
            t = np.linspace(0, TAU, 49)
            k.tube(np.column_stack([np.full(49, x), y + np.cos(t) * 0.385, 0.70 + np.sin(t) * 0.385]), 0.013, dark, "rubber", 6, False)
        for x in (-1.9, 0.75):
            k.tube([(x, y + 0.12, 0.98), (x + 0.10, -0.86, 1.62), (x + 0.12, -0.45, 1.95)], 0.075, dark, "steel", 14)
            k.tube([(x + 0.5, y + 0.12, 0.98), (x + 0.45, -0.80, 1.60)], 0.040, dark, "steel", 10)
        k.tube(smooth_path([(2.10, y, 0.30), (1.85, y, 0.06), (0.8, y, 0.04), (-2.0, y, 0.04), (-2.35, y, 0.12), (-2.5, y, 0.36)], 6), 0.045, dark, "steel", 12)
        for x in (1.2, -0.3, -1.8):
            k.bar((x, y, 0.05), (x, y, 0.42), 0.030, dark, "steel", 8)
        k.decal(k.thrown(P, "side", y - 0.6, y), "ML-21", -0.30, 0.74, 0.30, white, off=0.006)
        # thrusters: one behind the pontoon, one that lifts, both in their rings
        for at, way, r in (((-3.18, y, 0.72), (1, 0, 0), 0.34), ((-2.45, -1.22, 2.42), (0, 0, 1), 0.30)):
            with k.on(at, way, (0, 1, 0)):
                k.lathe([(-0.17, r * 0.90), (-0.13, r * 1.03), (0.04, r * 1.10), (0.15, r * 1.05), (0.18, r * 0.98)], (0, 0, 0), white, "paint", "Z", 40)
                k.lathe([(-0.17, r * 0.90), (0.02, r * 0.90), (0.18, r * 0.98)], (0, 0, 0), dark, "paint", "Z", 40, inside=True)
                k.lathe([(-0.16, 0.0), (-0.12, 0.055), (0.10, 0.075), (0.18, 0.05), (0.20, 0.0)], (0, 0, 0), dark, "paint", "Z", 18)
                for i in range(5):
                    a = i * TAU / 5
                    k.box((math.cos(a) * r * 0.53, math.sin(a) * r * 0.53, 0.0), (r * 0.72, 0.12, 0.018), BRASS, "steel", 0.004, Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(0.55, 3, "X"))
                for i in range(3):
                    a = i * TAU / 3 + 0.4
                    k.bar((math.cos(a) * 0.05, math.sin(a) * 0.05, -0.12), (math.cos(a) * r * 0.95, math.sin(a) * r * 0.95, -0.10), 0.014, dark, "steel", 6)
        k.tube([(-2.45, -0.90, 2.42), (-2.45, -0.45, 2.42)], 0.060, dark, "steel", 12)
        k.tube([(-2.95, y, 0.72), (-2.78, y, 0.72)], 0.16, dark, "steel", 16)
        # the arm: shoulder, two links, wrist and a claw, its hoses
        J = [(1.55, -1.40, 1.02), (2.25, -1.32, 1.42), (2.95, -1.02, 1.00), (3.22, -0.88, 0.80)]
        k.box((1.45, -1.46, 0.98), (0.34, 0.26, 0.24), dark, "steel", 0.03)
        for a, b, r in zip(J[:-1], J[1:], (0.060, 0.050, 0.038)):
            k.bar(a, b, r, "#d9b13b", "paint", 14)
        for p, r in zip(J[:-1], (0.105, 0.090, 0.070)):
            k.lathe([(-r * 0.9, 0.0), (-r * 0.9, r * 0.9), (r * 0.9, r * 0.9), (r * 0.9, 0.0)], p, dark, "steel", "Y", 22)
        k.tube(smooth_path([(1.5, -1.36, 1.10), (1.9, -1.24, 1.42), (2.3, -1.22, 1.50), (2.65, -1.08, 1.30), (2.98, -0.94, 1.02)], 6), 0.016, INKY, "rubber", 8)
        for sg in (-1, 1):
            k.tube([(3.20, -0.88 + sg * 0.02, 0.81), (3.32, -0.84 + sg * 0.10, 0.74), (3.46, -0.79 + sg * 0.09, 0.64), (3.53, -0.77 + sg * 0.015, 0.58)], [0.026, 0.024, 0.018, 0.012], SILVER, "steel", 10)
        k.lathe([(-0.55, 0.0), (-0.52, 0.09), (-0.44, 0.13), (0.44, 0.13), (0.52, 0.09), (0.55, 0.0)], (-0.55, -0.72, 3.02), white, "paint", "X", 24)  # a bottle of air
        for x in (-0.30, 0.30):
            k.lathe([(x - 0.025, 0.135), (x + 0.025, 0.135)], (-0.55, -0.72, 3.02), dark, "steel", "X", 24)
            k.bar((-0.55 + x, -0.66, 2.92), (-0.55 + x, -0.50, 2.75), 0.022, dark, "steel", 8)
    both(k, sided)
    # the basket between the skids, with what the arms have found
    for z in (0.52, 0.72):
        k.tube(np.array([(2.05, -1.0, z), (3.0, -0.85, z), (3.0, 0.85, z), (2.05, 1.0, z)]), 0.020, SILVER, "steel", 8, False)
    for y in np.linspace(-0.85, 0.85, 15):
        k.bar((2.06, y * 1.12, 0.52), (3.0, y, 0.52), 0.008, SILVER, "steel", 6)
        k.bar((3.0, y, 0.52), (3.0, y, 0.72), 0.008, SILVER, "steel", 6)
    for y in (-0.62, 0.62):
        k.bar((0.9, y, 1.0), (2.10, y, 0.55), 0.036, dark, "steel", 10)
    k.dome((2.55, 0.42, 0.54), (0.17, 0.13, 0.15), "#a9796a", "stone", 12, 5)
    k.dome((2.72, -0.15, 0.54), (0.12, 0.14, 0.10), "#7d8a82", "stone", 10, 4)
    k.lathe([(0.54, 0.075), (0.80, 0.075), (0.82, 0.06), (0.86, 0.03), (0.86, 0.0)], (2.42, -0.45, 0), "#4f8a5b", "glass", "Z", 18)
    for fl in (False, True):
        k.decal(side, "ARPEGE", -0.95, 2.52, 0.30, white, flip=fl, off=0.008)
    _diver_inside(k)
    return k.done("tour_diver", hollow=0.62, reach=0.6, rays=30)


INKY = "#141518"


def _diver_inside(k):
    """A round deck in the ball, two chairs of leather, a low desk before them, a wall of instruments behind."""
    C, R = DIVE_C, DIVE_R
    floor = C[2] - 0.78
    r0 = math.sqrt(R * R - 0.78**2) - 0.05
    front = np.linspace(-118, 118, 50)
    loop = np.array([(C[0] + math.cos(math.radians(a)) * r0, math.sin(math.radians(a)) * r0, floor) for a in front])
    k.lid(loop, "#3a2c22", "wood")
    k.tube(loop, 0.020, BRASS, "chrome", 8, False)
    k.lid(loop - (0, 0, 0.05), "#2a2d31", "paint", (0, 0, -1))
    for y in (-0.42, 0.42):
        k.armchair(C[0] - 0.12, y, floor + 0.42, 0.54, "#8b3b20", "#e9d8b6", 16, head=False, belt=True, high=0.62, step=0.015, keep=0.2)
        k.lathe([(floor, 0.16), (floor + 0.02, 0.16), (floor + 0.05, 0.05), (floor + 0.34, 0.05)], (C[0] - 0.12, y, 0), "#3d4247", "steel", "Z", 22)
    # desk: a crescent with a screen for each and dials between
    k.box((C[0] + 0.62, 0, floor + 0.20), (0.16, 0.50, 0.40), "#23262a", "paint", 0.04)
    with k.on((C[0] + 0.60, 0, floor + 0.47), (-0.62, 0, 1)):
        k.plate(k.round_loop([(-0.52, -0.13), (0.52, -0.13), (0.44, 0.15), (-0.44, 0.15)], 0.05, 5), 0.035, "#23262a", "rubber", bevel=0.006)
        for x in (-0.30, 0.30):
            with k.on((x, 0.02, 0.020), (0, 0, 1), (0, 1, 0)):
                k.lcd(0, 0, 0.24, 0.15, "map", seed=5 if x < 0 else 8)
        with k.on((0, 0.03, 0.018), (0, 0, 1), (0, 1, 0)):
            k.dial(0, 0, 0.085, ("0", "3", "6", "9", "12"), "FOND x100", hand=0.52, face="#efe6cc", ink="#1b1712", ring=BRASS)
        for i in range(7):
            with k.on((-0.36 + i * 0.12, -0.10, 0.020), (0, 0, 1), (0, 1, 0)):
                k.toggle(0, 0, i % 3 != 0) if i % 2 else k.lamp(0, 0, 0.009, ("#38d46a", "#ffb43c", "#38d46a", "#ff4b3a")[i // 2])
    for y in (-0.72, 0.72):  # the sticks that fly it, beside the outer arms of the chairs
        k.box((C[0] + 0.12, y, floor + 0.30), (0.30, 0.10, 0.52), "#23262a", "paint", 0.03)
        k.tube([(C[0] + 0.18, y, floor + 0.56), (C[0] + 0.19, y, floor + 0.68)], 0.013, SILVER, "chrome", 10)
        k.dome((C[0] + 0.19, y, floor + 0.67), (0.026, 0.026, 0.05), INKY, "rubber", 14, 6)
    # the wall behind: racks, gauges, a bottle, a small lamp, straps
    x = C[0] - 0.60
    for y, z, w, h in ((-0.46, 0.42, 0.62, 0.42), (0.46, 0.42, 0.62, 0.42), (0.0, 0.86, 0.80, 0.20)):
        with k.on((x + 0.05, y, C[2] + z - 0.10), (1, 0, 0)):
            k.plate(k.round_loop([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.03, 4), 0.06, "#d8d5c9", "paint", bevel=0.006)
            for i in range(4 if h > 0.3 else 5):
                for j in range(2 if h > 0.3 else 1):
                    u, v = (i - (1.5 if h > 0.3 else 2)) * 0.145, (0.09 - j * 0.18) if h > 0.3 else 0
                    with k.on((u, v, 0.032), (0, 0, 1), (0, 1, 0)):
                        if (i + j) % 2 or h < 0.3:
                            k.dial(0, 0, 0.052, (), "", ticks=20, hand=0.2 + 0.11 * (i + j), lit=False)
                        else:
                            k.toggle(-0.025, 0, True)
                            k.lamp(0.025, 0.0, 0.009, "#38d46a" if j else "#ffb43c")
    k.dome((x + 0.55, 0, C[2] + R * 0.93), (0.09, 0.09, 0.03), "#ffe6b0", "lamp", 18, 5, (0, 0, -1))
    k.lathe([(-0.30, 0.0), (-0.28, 0.05), (-0.22, 0.07), (0.22, 0.07), (0.28, 0.05), (0.30, 0.0)], (x + 0.16, 0, floor + 0.12), "#3f7f56", "paint", "Y", 18)


# -- the ship that flies ----------------------------------------------------------------------------------------------------------------
SHIP_BAG = 12.6


def tour_galleon():
    from build_aircraft import Profile
    k = Craft()
    oak, tar, blue, gold, cream, red = "#8a5a30", "#4a3020", "#22506a", "#c69a3e", "#e9dcbd", "#a83a26"
    L, B = 13.0, 3.9
    rise = lambda t: 0.95 * max(0.0, (0.30 - t) / 0.30) ** 1.3 + 0.75 * max(0.0, (t - 0.60) / 0.40) ** 1.8
    k.hull({"L": L, "B": B, "n": 60, "m": 12, "rake": 1.5, "back": 0.5, "beam": lambda t: (0.72 + 0.28 * min(1.0, t / 0.35) ** 0.8) * max(1 - max(0.0, (t - 0.55) / 0.45) ** 2.3, 0.0) ** 0.62 if t < 1 else 0.0,
            "sheer": lambda t: 3.05 + rise(t), "keel": lambda t: 0.42 + 1.5 * max(0.0, (t - 0.72) / 0.28) ** 2 + 0.9 * max(0.0, (0.22 - t) / 0.22) ** 1.6, "full": lambda t: 0.42 + 0.35 * t,
            "bands": [(1.55, tar, "wood"), ("-0.62", oak, "wood"), ("-0.16", blue, "paint"), (None, gold, "paint")]})
    # planks laid on the flank, wales, the keel, the nails of brass
    def flank_():
        for z in np.arange(0.95, 2.35, 0.235):
            p = [k.edge(t, z) for t in np.linspace(0.02, 0.985, 46) if z > k.form["keel"](t) + 0.03]
            k.tube(np.array([(x, -y - 0.012, z) for x, y in p]), 0.007, "#3b2616", "wood", 5)
        for d, r, col in ((0.62, 0.045, gold), (0.16, 0.030, gold), (1.45, 0.055, tar)):
            p = np.array([(lambda e, z: (e[0], -e[1] - 0.012, z))(k.edge(t, k.form["sheer"](t) - d), k.form["sheer"](t) - d) for t in np.linspace(0.0, 0.992, 60)])
            k.tube(p, r, col, "paint" if col == gold else "wood", 8)
    both(k, flank_)
    k.tube(np.array([(k.edge(t, k.form["keel"](t))[0], 0, k.form["keel"](t) - 0.02) for t in np.linspace(0, 1, 40)]), 0.085, tar, "wood", 8)
    # main deck and quarterdeck behind it, one step of 0.75 m, bulwarks and rails
    deck, high, step = 2.15, 2.90, -2.35
    edge_at = lambda x, z, inset=0.07: max(float(-k.flank([(x, z)])[0][1]) - inset, 0.0)
    def boards(x0, x1, z):
        xs = np.linspace(x0, x1, 40)
        half = np.array([edge_at(x, z) for x in xs])
        for y in np.arange(-1.92, 1.95, 0.16):
            ok = xs[half > abs(y) + 0.02]
            if len(ok) > 2:
                k.box(((ok[0] + ok[-1]) / 2, y, z - 0.03), (ok[-1] - ok[0], 0.152, 0.05), "#a87848", "wood", 0.0, vary=0.14)
        k.lid(np.vstack([np.column_stack([xs, -half, 0 * xs + z - 0.03]), np.column_stack([xs, half, 0 * xs + z - 0.03])[::-1]]), "#7a5232", "wood")  # the margin plank, between the boards and the wall
    boards(step, 5.25, deck)
    boards(-6.35, step, high)
    zs = np.linspace(k.form["keel"](1.0) + 0.02, k.form["sheer"](1.0), 24)
    stem = (np.array([k.edge(1.0, z)[0] for z in zs]), zs)
    def inner(x0, x1, z):
        xs = np.linspace(x0, x1, 36)
        top = np.array([np.interp(x, [k.edge(t, k.form["sheer"](t))[0] for t in np.linspace(0, 1, 80)], [k.form["sheer"](t) for t in np.linspace(0, 1, 80)]) for x in xs])
        foot = np.maximum(z - 0.05, np.interp(xs, *stem) + 0.10)  # past the foot of the stem the wall stands on the stem
        foot = np.minimum(foot, top - 0.02)
        a = np.array([(x, -edge_at(x, max(z, f)), f) for x, f in zip(xs, foot)])
        b = np.array([(x, -edge_at(x, zz - 0.01), zz) for x, zz in zip(xs, top)])
        k.add(np.vstack([a, b]), [(i + 1, i, i + 36, i + 37) for i in range(35)], "#c9a36c", "wood")
    both(k, lambda: (inner(step, k.edge(1.0, k.form["sheer"](1.0))[0] - 0.12, deck), inner(-6.42, step, high), k.tube(k.deck_line(-0.02, 0.03, 0.0, 0.997, 60), 0.055, tar, "wood", 10)))
    y0 = edge_at(step, deck)
    k.box((step + 0.02, 0, (deck + high) / 2 - 0.02), (0.05, 2 * y0, high - deck), "#6d4526", "wood", 0.0)
    for sd in (-1, 1):
        for i in range(3):
            k.box((step + 0.62 - i * 0.24, sd * 1.25, deck + 0.19 + i * 0.19), (0.27, 0.72, 0.045), "#a87848", "wood", 0.008)
        k.box((step + 0.03, sd * 0.48, deck + 0.34), (0.05, 0.56, 0.62), "#4a2c18", "wood", 0.012)
        k.dome((step + 0.065, sd * 0.28, deck + 0.34), (0.02, 0.02, 0.02), BRASS, "chrome", 10, 4, (1, 0, 0))
    def rail(path, z, tall=0.86):  # turned balusters
        p = np.array(path, float)
        k.tube(np.column_stack([p, np.full(len(p), z + tall)]), 0.042, tar, "wood", 10)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        for q in np.arange(0.06, d[-1], 0.20):
            x, y = np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])
            k.lathe([(z, 0.032), (z + 0.06, 0.032), (z + 0.10, 0.016), (z + 0.28, 0.034), (z + 0.50, 0.015), (z + tall - 0.08, 0.026), (z + tall, 0.026)], (x, y, 0), "#c9a36c", "wood", "Z", 10)
    rail([(step, -0.82), (step, 0.82)], high)
    # the stern: a gallery of lit windows, carved frame, two lanterns
    zt = k.form["sheer"](0.0)
    (xa, ya), (xb, yb) = k.edge(0.0, zt), k.edge(0.0, high)
    k.tube([(xa, -ya, zt + 0.02), (xa, ya, zt + 0.02)], 0.055, tar, "wood", 10)
    k.add([(xa + 0.05, -ya, zt), (xa + 0.05, ya, zt), (xb + 0.05, yb, high - 0.05), (xb + 0.05, -yb, high - 0.05)], [(0, 3, 2, 1)], "#c9a36c", "wood")
    stern = min(k.edge(0.0, z)[0] for z in (1.6, 2.4, 3.2, zt)) - 0.03
    for i in range(5):
        y = (i - 2) * 0.46
        loop = k.round_loop([(-0.17, -0.30), (0.17, -0.30), (0.17, 0.22), (0.0, 0.34), (-0.17, 0.22)], 0.05, 4)
        for z in (2.72,):
            with k.on((k.edge(0.0, z)[0] - 0.02, y, z), (-1, 0, 0.12)):
                k.flat(loop, "#ffcf7a", "lamp", 0.004)
                k.tube(np.column_stack([loop, np.full(len(loop), 0.012)]), 0.026, gold, "paint", 8, False)
                for u in (-0.06, 0.06):
                    k.bar((u, -0.29, 0.012), (u, 0.27, 0.012), 0.008, gold, "paint", 6)
                k.bar((-0.17, 0.0, 0.012), (0.17, 0.0, 0.012), 0.008, gold, "paint", 6)
    for z in (2.30, 3.16):
        w = k.edge(0.0, z)[1]
        k.tube([(k.edge(0.0, z)[0] - 0.03, -w, z), (k.edge(0.0, z)[0] - 0.05, 0, z + 0.05), (k.edge(0.0, z)[0] - 0.03, w, z)], 0.045, gold, "paint", 10)
    for sd in (-1, 1):
        x, y = stern - 0.02, sd * 1.12
        k.tube(smooth_path([(x + 0.15, y, zt), (x, y, zt + 0.35), (x - 0.18, y, zt + 0.45)], 5), 0.022, BRASS, "steel", 8)
        k.lathe([(zt + 0.42, 0.05), (zt + 0.46, 0.11), (zt + 0.50, 0.11)], (x - 0.18, y, 0), BRASS, "chrome", "Z", 8)
        k.lathe([(zt + 0.50, 0.085), (zt + 0.76, 0.115)], (x - 0.18, y, 0), "#ffd58a", "lamp", "Z", 8)
        k.lathe([(zt + 0.76, 0.14), (zt + 0.86, 0.09), (zt + 0.94, 0.03), (zt + 0.98, 0.0)], (x - 0.18, y, 0), BRASS, "chrome", "Z", 8)
    # the wheel before the traveller, its stand, the compass in its box
    k.box((-3.35, 0, high + 0.42), (0.16, 0.26, 0.84), WALNUT, "wood", 0.03)
    k.bar((-3.50, 0, high + 0.86), (-3.18, 0, high + 0.86), 0.035, BRASS, "chrome", 14)
    k.helm((-3.52, 0, high + 0.86), (-1, 0, 0.0), 0.44)
    k.lathe([(high, 0.20), (high + 0.05, 0.20), (high + 0.10, 0.12), (high + 0.72, 0.10), (high + 0.80, 0.17), (high + 0.95, 0.17)], (-2.75, 0, 0), WALNUT, "wood", "Z", 24)
    with k.on((-2.75, 0, high + 0.955), (-0.35, 0, 1)):
        k.dial(0, 0, 0.145, ("N", "E", "S", "O", "N"), "CAP", ticks=36, face="#efe6cc", ink="#1b1712", ring=BRASS, hand=0.35, lit=False)
    k.box((-5.55, -0.0, high + 0.22), (0.42, 1.9, 0.40), "#6d4526", "wood", 0.02)  # a bench at the taffrail, with its cushion
    k.pad((-5.76, -0.94, high + 0.42), (-5.34, 0.94, high + 0.53), red, "leather", r=0.05, step=0.035)
    with k.on((-2.95, -1.42, high + 0.02), (0, 0, 1), (0, 1, 0)):  # a telescope on its three legs
        for a in (0, 2.1, 4.2):
            k.bar((math.cos(a) * 0.26, math.sin(a) * 0.26, 0), (0, 0, 1.02), 0.014, WALNUT, "wood", 8)
    k.bar((-3.25, -1.36, high + 0.98), (-2.55, -1.50, high + 1.18), 0.040, BRASS, "chrome", 18)
    k.bar((-2.62, -1.486, high + 1.16), (-2.35, -1.54, high + 1.236), 0.052, "#6b2f1c", "leather", 18)
    # on the main deck: hatch, barrels, a coil, crates, the capstan
    k.box((1.15, 0, deck + 0.10), (1.5, 1.25, 0.20), "#6d4526", "wood", 0.02)
    for i in range(6):
        k.box((0.52 + i * 0.252, 0, deck + 0.215), (0.06, 1.13, 0.04), "#a87848", "wood", 0.0)
        k.box((1.15, -0.50 + i * 0.20, deck + 0.235), (1.38, 0.05, 0.03), "#a87848", "wood", 0.0)
    for x, y in ((-1.75, 1.32), (-1.10, 1.42), (-1.72, -1.34)):
        k.lathe([(0.0, 0.0), (0.0, 0.215), (0.20, 0.265), (0.40, 0.28), (0.60, 0.265), (0.78, 0.215), (0.78, 0.0)], (x, y, deck), "#8a5a30", "wood", "Z", 24)
        for z, r in ((0.12, 0.247), (0.26, 0.274), (0.54, 0.274), (0.67, 0.247)):
            k.lathe([(z - 0.02, r + 0.004), (z + 0.02, r + 0.004)], (x, y, deck), "#3d4247", "steel", "Z", 24)
    k.box((-1.05, -1.36, deck + 0.24), (0.55, 0.50, 0.46), "#a87848", "wood", 0.015, ("Z", 12))
    a = np.linspace(0, TAU * 6, 160)
    k.tube(np.column_stack([3.0 + np.cos(a) * (0.12 + a * 0.0075), 0.72 + np.sin(a) * (0.12 + a * 0.0075), np.full(160, deck + 0.03)]), 0.024, "#c4a878", "cloth", 7)
    k.lathe([(0.0, 0.26), (0.10, 0.26), (0.16, 0.16), (0.46, 0.13), (0.54, 0.22), (0.68, 0.22), (0.70, 0.0)], (3.7, 0, deck), WALNUT, "wood", "Z", 20)
    # the bow: a scroll like the head of a violin, and the bowsprit
    bx, bz = k.edge(1.0, k.form["sheer"](1.0))[0], k.form["sheer"](1.0)
    k.tube(smooth_path([(bx - 0.9, 0, bz - 0.15), (bx + 0.6, 0, bz + 0.30), (bx + 3.0, 0, bz + 0.95)], 6), 0.085, oak, "wood", 14)
    th = np.linspace(0, TAU * 1.9, 70)
    rr = 0.50 * (1 - th / (TAU * 2.15))
    on_stem = [(k.edge(1.0, z)[0] + 0.03, 0, z) for z in np.linspace(max(zs[0], bz - 1.6), bz - 0.85, 5)]  # it grows out of the stem
    k.tube(np.vstack([smooth_path(on_stem + [(bx + 0.30, 0, bz - 0.72)], 5)[:-1], np.column_stack([bx + 0.30 + np.sin(th) * rr, 0 * th, bz - 0.22 - np.cos(th) * rr])]), 0.095, gold, "paint", 14)
    k.lathe([(-0.15, 0.0), (-0.14, 0.085), (0.14, 0.085), (0.15, 0.0)], (bx + 0.30, 0, bz - 0.22), gold, "paint", "Y", 20)
    # the bag of gas in its net, a keel of wood under it, cloth of two colours with patches
    bag = Profile([(-9.6, 0.05, 0.05, SHIP_BAG), (-9.2, 0.62, 0.62, SHIP_BAG), (-7.4, 1.75, 1.75, SHIP_BAG), (-4.0, 3.05, 3.05, SHIP_BAG), (0.5, 3.65, 3.65, SHIP_BAG), (4.5, 3.25, 3.25, SHIP_BAG), (7.4, 2.05, 2.05, SHIP_BAG), (8.9, 0.95, 0.95, SHIP_BAG), (9.35, 0.40, 0.40, SHIP_BAG), (9.45, 0.05, 0.05, SHIP_BAG)])
    def paint(m):
        t = (math.degrees(math.atan2(m[2] - SHIP_BAG, m[1])) - 2.5) % 360
        if m[0] > 8.6 or m[0] < -8.9:
            return "#7d5a32"
        if (int(m[0] // 1.7) * 7 + int(t // 30) * 3) % 23 == 0:
            return "#c9b27e"
        return red if int(t // 30) % 3 == 0 else cream
    side = fuselage(k, bag.stations(84, 0.3), paint, 72, matter="cloth")
    xs = bag.stations(44, 0.3)[2:-2, 0]
    for i in range(12):
        k.tube(np.vstack([bag.point(np.array([x]), 2.5 + 30 * i, 0.012) for x in xs]), 0.022, "#c4a878", "cloth", 6)
    for x in np.linspace(-7.6, 7.6, 9):
        k.tube(bag.point(np.full(61, x), np.linspace(0, 360, 61), 0.018), 0.026, "#7d5a32", "cloth", 6, False)
    for way in (1, -1):
        for i in range(12):
            q = np.linspace(-6.9, 6.9, 38)
            k.tube(np.vstack([bag.point(np.array([x]), 30 * i + way * x * 11, 0.036) for x in q]), 0.011, "#c4a878", "cloth", 5)
    k.lathe([(9.25, 0.50), (9.42, 0.40), (9.58, 0.16), (10.1, 0.02), (10.12, 0.0)], (0, 0, SHIP_BAG), BRASS, "chrome", "X", 24)
    under = np.array([bag.point(np.array([x]), 270, 0.16)[0] for x in np.linspace(-7.2, 7.2, 40)])
    k.tube(under, 0.13, oak, "wood", 12)
    # ropes down to the rails, blocks at their feet
    def ropes():
        lit = []
        for i, x in enumerate(np.linspace(-5.7, 5.0, 9)):
            low = (x, -edge_at(x, 3.2, 0.0) - 0.02, float(np.interp(x, [k.edge(t, 3.0)[0] for t in np.linspace(0, 1, 60)], [k.form["sheer"](t) for t in np.linspace(0, 1, 60)])))
            top = bag.point(np.array([x * 1.12]), 214, 0.02)[0]
            k.line(low, top, 0.0, 0.021, "#b59a68", n=2)
            if i in (2, 7):
                lit.append((np.array(low), np.array(top)))
            mid = np.array(low) * 0.93 + np.array(top) * 0.07
            k.dome(mid, (0.045, 0.030, 0.075), "#4a3020", "wood", 10, 5)
            k.lathe([(-0.04, 0.03), (0.0, 0.05), (0.05, 0.02)], (low[0], low[1], low[2]), BRASS, "steel", "Z", 10)
            if i in (0, 4, 8):
                k.line(low, bag.point(np.array([x * 0.9]), 264, 0.05)[0], 0.0, 0.016, "#b59a68", n=2)
        # a wing of cloth on ribs of wood, like a fan
        hub = np.array([0.6, -edge_at(0.6, 2.75, 0.0), 2.70])
        tips = [hub + np.array([math.cos(math.radians(g)) * 1.0 * q, -q * 0.92, 0.55 + 0.15 * math.sin(math.radians(g))]) for g, q in ((38, 2.9), (68, 3.3), (98, 3.4), (128, 3.2), (155, 2.7))]
        for q in tips:
            k.tube([hub, (hub + q) / 2 + (0, 0, 0.12), q], [0.040, 0.030, 0.016], oak, "wood", 8)
        for a_, b_ in zip(tips[:-1], tips[1:]):
            rows = []
            for u in np.linspace(0.24, 1.0, 9):
                p, q = hub + (a_ - hub) * u + (0, 0, 0.48 * u * (1 - u)), hub + (b_ - hub) * u + (0, 0, 0.48 * u * (1 - u))
                w = np.linspace(0, 1, 9)[:, None]
                rows.append(p * (1 - w) + q * w + np.array([0, 0, -0.13]) * u * 4 * w * (1 - w) + (hub - p) * 0.10 * u * 4 * w * (1 - w) * (u > 0.95))
            rows = np.array(rows)
            for d, sgn in ((0.006, False), (-0.006, True)):
                f = [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(8) for i in range(8)]
                k.add(rows.reshape(-1, 3) + (0, 0, d), [t[::-1] for t in f] if sgn else f, cream, "cloth")
        k.line(tips[2], bag.point(np.array([0.7]), 208, 0.02)[0], 0, 0.012, "#b59a68", n=2)
        for low, top in lit:  # deck lanterns on the ropes
            p = low * 0.76 + top * 0.24 - (0, 0, 0.60)
            k.lathe([(-0.16, 0.05), (-0.12, 0.085), (-0.10, 0.085)], p, BRASS, "chrome", "Z", 8)
            k.lathe([(-0.10, 0.065), (0.08, 0.085)], p, "#ffd58a", "lamp", "Z", 8)
            k.lathe([(0.08, 0.10), (0.15, 0.06), (0.20, 0.0)], p, BRASS, "chrome", "Z", 8)
            k.bar(p + (0, 0, 0.18), p + (0, 0, 0.60), 0.007, "#b59a68", "cloth", 5)
    both(k, ropes)
    # tail of the bag: four fins of cloth on ribs; shaft of the propeller, the anchor
    for t in (0, 90, 180, 270):
        u = np.array([0, math.cos(math.radians(t)), math.sin(math.radians(t))])
        w = np.cross(u, (1, 0, 0))
        rows = [[np.array([lead - p[0], 0, SHIP_BAG]) + u * d + w * p[1] for p in k.airfoil(c, 0.06, camber=0)] for d, lead, c in ((1.2, -6.4, 3.6), (2.6, -7.5, 3.1), (3.7, -8.5, 2.3))]
        k.rows(rows, blue, "cloth")
        k.lid(rows[-1], blue, "cloth", u)
        for q in (0.12, 0.38, 0.64, 0.92):
            for sg in (-1, 1):
                k.tube([np.array([lead - q * c, 0, SHIP_BAG]) + u * d + w * sg * 0.10 * (1 - abs(q - 0.35)) for d, lead, c in ((1.3, -6.4, 3.6), (2.6, -7.5, 3.1), (3.72, -8.5, 2.3))], 0.020, gold, "paint", 6)
    k.bar((-5.6, 0, 2.02), (-7.28, 0, 2.02), 0.085, BRASS, "steel", 18)
    k.dome((-7.36, 0, 2.02), (0.20, 0.20, 0.14), BRASS, "chrome", 20, 6, (-1, 0, 0))  # the cap behind the propeller
    k.lathe([(-6.95, 0.10), (-6.90, 0.17), (-6.60, 0.17), (-6.55, 0.10)], (0, 0, 2.02), tar, "cast", "X", 20)
    k.bar((-6.75, 0, 2.02), (-6.35, 0, 2.75), 0.055, tar, "cast", 10)
    for x in (4.55,):
        y = -edge_at(x, 3.0, 0.0) - 0.16
        k.bar((x, y, 3.15), (x, y, 1.85), 0.045, "#2f3337", "cast", 12)
        k.tube(smooth_path([(x - 0.52, y, 2.28), (x - 0.36, y, 1.92), (x, y, 1.76), (x + 0.36, y, 1.92), (x + 0.52, y, 2.28)], 6), 0.048, "#2f3337", "cast", 10)
        k.bar((x, y - 0.38, 3.02), (x, y + 0.06, 3.02), 0.036, WALNUT, "wood", 10)
        k.hoop((x, y, 3.24), 0.09, 0.018, "#2f3337", "cast", n=25)
    for fl in (False, True):
        k.decal(side, "RHAPSODIE", 0.6, SHIP_BAG - 0.35, 1.15, "#2a3a4a", flip=fl, off=0.055, step=0.16)
    return k.done("tour_galleon", hollow=0.62, reach=0.7, rays=28)


def _blades(k, r, n, chord, pitch0, pitch1, color, matter, tip=None, skew=0.0):
    """Blades round X; an even number, so that the box of the file has the hub in its middle."""
    for i in range(n):
        t = i * TAU / n
        u, w = np.array([0, math.cos(t), math.sin(t)]), np.array([0, -math.sin(t), math.cos(t)])
        rows = []
        for q in np.linspace(0.12, 1, 15):
            g = math.radians(pitch0 + (pitch1 - pitch0) * q)
            c = chord(q)
            m = u * q * r + w * skew * q * q * r
            rows.append([m + (w * math.cos(g) + np.array([-math.sin(g), 0, 0])) * a * c + np.array([math.cos(g), 0, 0]) * b * c for a, b in ((0.5, 0), (0.2, 0.055), (-0.2, 0.05), (-0.5, 0), (-0.2, -0.02), (0.2, -0.02))])
        k.rows(rows[:13] if tip else rows, color, matter)
        if tip:
            k.rows(rows[12:], tip, matter)
        k.lid(rows[-1], tip or color, matter, u)


def tour_screw():
    """The screw of the submarine, four blades of bronze, 1.1 m."""
    k = Craft()
    k.force = 0
    _blades(k, 0.55, 4, lambda q: 0.34 * math.sin(math.pi * (0.16 + 0.76 * q)) ** 0.8, 66, 28, "#a97c36", "steel", skew=0.10)
    k.lathe([(-0.24, 0.0), (-0.20, 0.07), (-0.08, 0.125), (0.10, 0.13)], (0, 0, 0), "#a97c36", "steel", "X", 24)
    return k.done("tour_screw", hollow=0.4, reach=0.3)


def tour_propeller():
    """A propeller of the airship, four blades of laminated wood with copper tips, 2.7 m."""
    k = Craft()
    k.force = 0
    _blades(k, 1.35, 4, lambda q: 0.20 * math.sin(math.pi * (0.20 + 0.66 * q)) ** 0.7, 58, 20, "#7a4a28", "wood", "#b8703a")
    k.lathe([(-0.12, 0.20), (0.06, 0.20), (0.20, 0.15), (0.32, 0.07), (0.35, 0.0)], (0, 0, 0), "#b8703a", "paint", "X", 28)
    return k.done("tour_propeller", hollow=0.4, reach=0.3)


MODELS = {n: f for n, f in globals().items() if n.startswith("tour_") and callable(f)}
if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
