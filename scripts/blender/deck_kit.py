"""Where one flies from, inside the aircraft of the towns (bpy 5): the flight deck of an aeroplane, the bridge of an airship, what stands behind them.
On top of `cabin_kit.py`; used by `build_aircraft.py` and `build_flyers.py`. One file serves the town and the seat (`xr/views/ride-cabins.ts`).

Metres, Z up, nose toward +X. (x, z) is always the middle of the top of a pilot's cushion: the eye is 0.72 above it.
"""

from __future__ import annotations

import math

import numpy as np
from build_tour import Craft
from real_kit import rrect, smooth_path
from sculpt_kit import slab_box, smax, smin

TAU, BRASS, WALNUT, SILVER, BLACK = math.tau, "#b08a45", "#5b2f17", "#c9ced2", "#17181b"


class Deck(Craft):
    def flight_deck(self, x, z, floor, y=0.42, wide=0.54, field=None, screens=False, engines=2, leather="#5a3a26", piping="#d9c7a4", board="#2b2e31", name="", roof=None, shelf=1.5) -> None:
        """Two pilots side by side: chairs, board of instruments (`screens` or the dials of old), yokes, pedals, the pedestal with a lever for each of the
        `engines`. `field`: the body, which cuts the board to its shape; `wide`: half the board; `roof`: height of a panel of switches overhead;
        `shelf`: how far ahead of the cushion the dark cover over the board runs, to the foot of the windscreen."""
        for s in (-1, 1):
            self.armchair(x, s * y, z, 0.46, leather, piping, 13, head=screens, belt=True, high=0.50, step=0.018, keep=0.14)
            self.box((x, s * y, (floor + z - 0.13) / 2), (0.32, 0.30, max(z - 0.13 - floor, 0.04)), "#24272c", "paint", 0.01)
            for p in (-0.09, 0.09):
                self.box((x + 0.98, s * y + p, floor + 0.14), (0.03, 0.09, 0.16), SILVER, "steel", 0.006, ("Y", 20))
        cut = (lambda P: field(P) + 0.055) if field else (lambda P: np.full(len(P), -9.0))
        self.put(self.solid(lambda P: smax(slab_box(P, (x + 0.80, -wide, z - 0.06), (x + 1.10, wide, z + 0.36), 0.045), cut(P), 0.02), (x + 0.7, -wide - 0.1, z - 0.15), (x + 1.2, wide + 0.1, z + 0.45), 0.016, 0.25), "#1f2024", "leather")
        top = lambda P: smax(slab_box(P, (x + 1.0, -wide - 0.5, z + 0.24), (x + shelf, wide + 0.5, z + 0.335), 0.02), cut(P), 0.01)
        self.put(self.solid(top, (x + 0.95, -wide - 0.6, z + 0.18), (x + shelf + 0.05, wide + 0.6, z + 0.40), 0.025, 0.2), "#1f2024", "leather")
        h = wide - 0.055
        with self.on((x + 0.792, 0, z + 0.150)):
            self.plate(self.round_loop([(-h, -0.175), (h, -0.175), (h, 0.160), (-h, 0.160)], 0.04, 5), 0.014, board, "paint", bevel=0.003)
            with self.on((0, 0, 0.0085), (0, 0, 1), (0, 1, 0)):
                self._screens(y, engines) if screens else self._dials(y, engines)
                for i in range(6):
                    self.toggle((i - 2.5) * 0.030, -0.148, i % 3 != 1)
                if name:
                    self.words(name, h - 0.09, -0.148, 0.018, "#e9e0c9", "plain", 0.001)
        for s in (-1, 1):
            q = s * y
            self.bar((x + 0.82, q, z + 0.045), (x + 0.635, q, z + 0.075), 0.0125, SILVER, "chrome", 12)
            p = np.array([(0, -0.145, 0.105), (0, -0.150, 0.050), (0, -0.135, -0.012), (0, -0.06, -0.030), (0, 0, -0.018), (0, 0.06, -0.030), (0, 0.135, -0.012), (0, 0.150, 0.050), (0, 0.145, 0.105)])
            self.tube(smooth_path(p + (x + 0.625, q, z + 0.09), 5), 0.0135, BLACK, "rubber", 10)
            self.box((x + 0.622, q, z + 0.073), (0.034, 0.10, 0.055), "#24272c", "paint", 0.010)
        self.box((x + 0.52, 0, (floor + z + 0.06) / 2), (0.50, 0.22, z + 0.06 - floor), "#24272c", "paint", 0.015)
        with self.on((x + 0.56, 0, z + 0.061), (0, 0, 1), (1, 0, 0)):
            colors = ("#17181b", "#17181b", "#c4261d", "#2a6fd0")
            self.quadrant(0, 0.04, [(colors[i % 4], 0.62) for i in range(max(3, min(engines, 4)))], 0.11)
            for i in range(4):
                self.knob((i - 1.5) * 0.045, -0.12, 0.013, 0.018, ("#c4261d", "#e9e0c9")[i % 2])
        if roof:
            with self.on((x + 0.42, 0, roof), (-0.25, 0, -1), (1, 0, 0)):
                self.plate(self.round_loop([(-0.24, -0.17), (0.24, -0.17), (0.24, 0.17), (-0.24, 0.17)], 0.03, 4), 0.02, "#3a3f45", "paint", bevel=0.003)
                with self.on((0, 0, 0.0115), (0, 0, 1), (0, 1, 0)):
                    for i in range(24):
                        a, b = (i % 8 - 3.5) * 0.052, 0.10 - (i // 8) * 0.09
                        self.toggle(a, b, i % 3 != 0)
                        self.lamp(a, b + 0.034, 0.006, ("#46e08a", "#ffb02e", "#e9e0c9")[(i * 7) % 3])

    def _dials(self, y, engines) -> None:
        """The six dials of blind flight before each pilot, the engines in the middle."""
        six = (("KM/H", range(0, 7)), ("HORIZON", ()), ("ALT", range(0, 10)), ("VIRAGE", ("G", "", "D")), ("CAP", ("S", "O", "N", "E", "S")), ("M/S", ("-6", "-3", "0", "3", "6")))
        r = 0.041
        for s in (-1, 1):
            for i, (title, figures) in enumerate(six):
                u, v = s * y + (i % 3 - 1) * 0.098, 0.092 - (i // 3) * 0.100
                if title == "HORIZON":
                    self.lathe([(-0.002, r * 0.93), (0.010, r * 0.93), (0.012, r), (0.006, r * 1.09), (-0.004, r * 1.09)], (u, v, 0), SILVER, "chrome", "Z", 32)
                    a = np.linspace(0, math.pi, 17)
                    for sg, c in ((1, "#2f86cf"), (-1, "#7a4d24")):
                        self.flat(np.column_stack([u + r * 0.93 * np.cos(a), v + sg * r * 0.93 * np.sin(a)]), c, "screen", 0.003)
                    self.flat(rrect(u, v, r * 1.1, 0.0030, 0.001), "#ffd23c", "screen", 0.005)
                else:
                    self.dial(u, v, r, figures, title, ticks=20, hand=0.25 + 0.13 * i)
        for i in range(min(engines, 4)):
            u = (i - (min(engines, 4) - 1) / 2) * 0.078
            for v, title, hand in ((0.112, "TOURS", 0.62), (0.036, "HUILE", 0.5), (-0.040, "TEMP", 0.44)):
                self.dial(u, v, 0.030, ("0", "", "5", "", "10"), title, ticks=12, hand=hand + 0.02 * i)

    def _screens(self, y, engines) -> None:
        """Two lit displays before each pilot, one for the engines, the small round ones kept for a bad day."""
        for s in (-1, 1):
            self.lcd(s * y - 0.080, 0.050, 0.134, 0.150, "horizon")
            self.lcd(s * y + 0.080, 0.050, 0.134, 0.150, "map", seed=11 + s)
        self.lcd(0, 0.062, 0.115, 0.125, "bars", seed=5 + engines)
        for i in range(3):
            self.dial((i - 1) * 0.046, -0.052, 0.018, (), "", ticks=8, hand=0.3 + 0.2 * i)
        for s in (-1, 1):
            for i in range(5):
                self.button(s * y + (i - 2) * 0.03, -0.070, 0.020, 0.012, "#3a3f45")

    def bridge(self, x, z, floor, y=0.44, half=0.46, field=None, leather="#6e3c1c", piping="#e9d8b6", wood=WALNUT, levers=3, seed=12) -> None:
        """The front of an airship's car: two armchairs, a wheel each as in the great airships, a desk of dark wood with its dials and two lit maps."""
        for s in (-1, 1):
            self.armchair(x, s * y, z, 0.50, leather, piping, 13, head=False, belt=True, high=0.54, step=0.018, keep=0.16)
            self.box((x, s * y, (floor + z - 0.12) / 2), (0.36, 0.36, max(z - 0.12 - floor, 0.04)), "#24272c", "paint", 0.02)
        cut = (lambda P: field(P) + 0.06) if field else (lambda P: np.full(len(P), -9.0))
        hood = lambda P: smax(smin(slab_box(P, (x + 0.80, -half, z - 0.06), (x + 1.24, half, z + 0.26), 0.06), slab_box(P, (x + 0.16, -0.10, floor - 0.02), (x + 1.08, 0.10, z - 0.02), 0.04), 0.10), cut(P), 0.02)
        self.put(self.solid(hood, (x + 0.05, -half - 0.1, floor - 0.06), (x + 1.4, half + 0.1, z + 0.36), 0.018, 0.2), "#1f2024", "leather")
        h = half - 0.03
        with self.on((x + 0.792, 0, z + 0.115), (-1, 0, 0.12)):
            self.plate(self.round_loop([(-h, -0.125), (h, -0.125), (h, 0.115), (-h, 0.115)], 0.05, 5), 0.014, wood, "wood", bevel=0.003)
            with self.on((0, 0, 0.0080), (0, 0, 1), (0, 1, 0)):
                self.lcd(-h + 0.13, 0.0, 0.18, 0.145, "horizon")
                self.lcd(h - 0.13, 0.0, 0.18, 0.145, "map", seed=seed)
                for i, (figs, name, hand) in enumerate(((range(0, 7), "ALTITUDE", 0.5), (range(0, 9, 2), "GAZ", 0.7), (range(0, 81, 20), "KM / H", 0.55), (("-2", "0", "2"), "M / S", 0.5))):
                    self.dial(-0.125 + (i % 2) * 0.125, 0.050 - (i // 2) * 0.104, 0.046, figs, name, ticks=24, hand=hand, ring=BRASS)
                for i in range(4):
                    self.toggle(0.085 + i * 0.030, -0.075, i % 2 == 0)
                    self.lamp(0.085 + i * 0.030, 0.075, 0.007, ("#46e08a", "#ffb02e")[i % 2])
        with self.on((x + 0.40, 0, z - 0.018), (0, 0, 1), (1, 0, 0)):
            self.quadrant(0, 0.02, [(("#17181b", "#17181b", "#c4261d", "#c4261d", "#e7a72e")[i % 5], 0.6) for i in range(levers)], 0.12)
        for s in (-1, 1):
            self.bar((x + 0.78, s * y * 0.80, z + 0.04), (x + 0.50, s * y * 0.95, z + 0.17), 0.016, BRASS, "steel", 12)
            self.helm((x + 0.49, s * y * 0.95, z + 0.175), (-1, 0, 0.42), 0.140, "#4a2413")

    def chart_table(self, x, y, floor, long=1.5, deep=0.75, wood=WALNUT, seed=7) -> None:
        """A table with a chart held by its weights, a lamp on an arm, rolls of maps under it."""
        top = floor + 0.80
        self.box((x, y, top), (long, deep, 0.045), wood, "wood", 0.010)
        for a in (-1, 1):
            for b in (-1, 1):
                self.box((x + a * (long / 2 - 0.07), y + b * (deep / 2 - 0.07), floor + 0.39), (0.06, 0.06, 0.78), wood, "wood", 0.006)
        with self.on((x, y, top + 0.024), (0, 0, 1), (1, 0, 0)):
            self.flat([(-deep * 0.42, -long * 0.40), (deep * 0.42, -long * 0.40), (deep * 0.42, long * 0.40), (-deep * 0.42, long * 0.40)], "#e6dcc0", "plain", 0.001)
            rnd = np.random.default_rng(seed)
            t = np.linspace(0, TAU, 26, endpoint=False)
            for u, v, r in ((-0.05, 0.12, 0.17), (0.10, -0.22, 0.11)):
                q = r * (1 + 0.25 * np.sin(3 * t + seed) + 0.10 * rnd.random(26))
                self.flat(np.column_stack([u + np.cos(t) * q * 0.8, v + np.sin(t) * q]), "#b9c79a", "plain", 0.0025)
            for a, b in (((-0.25, -0.45), (0.02, 0.10)), ((0.02, 0.10), (0.20, 0.44))):
                self.tube([(*a, 0.004), (*b, 0.004)], 0.0022, "#b3261d", "plain", 4)
        for a in (-1, 1):
            self.box((x + a * long * 0.34, y + deep * 0.30, top + 0.04), (0.09, 0.05, 0.03), BRASS, "steel", 0.006)
        self.tube(smooth_path([(x + long * 0.42, y - deep * 0.4, top), (x + long * 0.42, y - deep * 0.4, top + 0.36), (x + long * 0.25, y - deep * 0.2, top + 0.44)], 5), 0.009, BRASS, "steel", 8)
        self.lathe([(0.0, 0.085), (0.05, 0.06), (0.09, 0.02)], (x + long * 0.24, y - deep * 0.19, top + 0.36), "#2f5a45", "paint", "Z", 24)
        self.dome((x + long * 0.24, y - deep * 0.19, top + 0.37), (0.05, 0.05, 0.02), "#fff0cc", "lamp", 14, 4, (0, 0, -1))
        for i in range(4):
            self.bar((x - long * 0.3, y - 0.12 + i * 0.08, floor + 0.20 + 0.03 * (i % 2)), (x + long * 0.3, y - 0.12 + i * 0.08, floor + 0.20 + 0.03 * (i % 2)), 0.035, ("#e6dcc0", "#d8cba8")[i % 2], "cloth", 10)
