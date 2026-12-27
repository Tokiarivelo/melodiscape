"""What one sees and touches inside a vehicle (bpy 5): dials with their figures, screens, switches, vents, levers, wheels, seats in fluted leather with their
piping, stitches, trimmed panels, straps, wicker. On top of `craft_kit.py`; used by `build_cabins.py` for the views from inside.

Everything on a panel is drawn in the frame of that panel: `k.on(place, towards)` then x to the right **as the traveller sees it**, y up, z towards the eye.
"""

from __future__ import annotations

import math
from contextlib import contextmanager

import numpy as np
from build_motor import SILVER, both
from craft_kit import Craft
from mathutils import Matrix, Vector
from real_kit import rrect, smooth_path
from sculpt_kit import resample, slab_box, smax, smin

INK, IVORY, RED = "#0c0d0f", "#ece5d2", "#d8321f"
UPRIGHT = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # letters are drawn on the plane y, upright along z


# What a dial shows, from its name (`engine/cabin-life.ts` moves the needle); any other name is a needle that trembles where it stands.
SHOWS = (("speed", ("KM", "NOEUDS")), ("alt", ("ALT", "PIEDS", "FOND", "PROF")), ("climb", ("M/S", "M / S")), ("turn", ("VIRAGE",)), ("heading", ("CAP",)), ("engine", ("TOURS", "TR/MIN", "GAZ", "ROTOR")))
FULL = ("alt", "heading")  # needles that go round and round


class Cabin(Craft):
    # -- what lives in a cabin: drawn by the app, not by the file (`cabin-life.json`) ----------------------------------------
    @property
    def life(self) -> dict:
        return self.__dict__.setdefault("_life", {"dials": [], "horizons": [], "seats": []})

    def _here(self, p, way=False) -> list:
        """A point (or a direction) of the present frame, in the frame of the app: x forward, y up, z to the right."""
        q = self.at.to_3x3() @ Vector(p) if way else self.at @ Vector(p)
        return [round(float(v), 4) for v in (q.x, q.z, -q.y)]

    def sitter(self, who, x, y, z, turn=0.0, look=0.0) -> None:
        """Someone of `build_people.py` on the cushion whose top has its middle at (x, y, z), turned to the left by `turn` degrees; `look`: where the head rests, degrees to the left."""
        a = math.radians(turn)
        self.life["seats"].append([who, *self._here((x, y, z)), *self._here((math.cos(a), math.sin(a), 0), True), *self._here((0, 0, 1), True), look])

    def horizon(self, x, y, w, h, round_=False, z=0.0028) -> None:
        """The artificial horizon: sky and ground lean in the app."""
        self.life["horizons"].append([*self._here((x, y, z)), *self._here((1, 0, 0), True), *self._here((0, 1, 0), True), round(w, 4), round(h, 4), int(round_)])

    @contextmanager
    def on(self, place, towards=(-1, 0, 0), up=(0, 0, 1), turn: float = 0.0):
        """The frame of a panel: origin at `place`, z along `towards` (to the eye), y as near `up` as it can be, turned by `turn` degrees."""
        w = Vector(towards).normalized()
        u = Vector(up).cross(w).normalized()
        v = w.cross(u)
        M = Matrix(((u.x, v.x, w.x, place[0]), (u.y, v.y, w.y, place[1]), (u.z, v.z, w.z, place[2]), (0, 0, 0, 1)))
        keep = self.at.copy()
        self.at = self.at @ M @ Matrix.Rotation(math.radians(turn), 4, "Z")
        yield self
        self.at = keep

    def words(self, text, x, y, high, color=IVORY, matter="plain", z=0.001, turn=0.0) -> None:
        """Flat letters centred at (x, y) of the panel."""
        if not str(text).strip():
            return
        keep = self.at.copy()
        self.at = self.at @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ UPRIGHT
        self.text(str(text), 0, 0, 0, high, color, matter, deep=0.0004)
        self.at = keep

    def flat(self, loop, color, matter="plain", z=0.0) -> None:
        """A flat shape on the panel."""
        p = np.asarray(loop, float)
        self.lid(np.column_stack([p, np.full(len(p), z)]), color, matter)

    # -- instruments -----------------------------------------------------------------------------------------------------
    def dial(self, x, y, r, figures=(), title="", start=-128.0, end=128.0, ticks=40, face=INK, ink=IVORY, ring=SILVER, hand=0.3, red=None, deep=0.012, hub=True, lit=True) -> None:
        """A round instrument: bezel, sunk face, ticks (a long one at each figure), figures, name. The app draws the needle: by the name of the dial (`SHOWS`), or
        trembling at the share `hand` of its way. An altimeter goes round once in a hundred (figures 0 to 9), a compass is a full circle (N E S O)."""
        name = str(title).upper()
        what = next((k for k, words in SHOWS if any(w in name for w in words)), "still") if name else "still"
        if what in FULL:
            start, end = 0.0, 360.0 * (len(figures) - 1) / max(len(figures), 1)
            ticks = max(1, round(ticks / max(len(figures), 1))) * (len(figures) - 1)
        self.lathe([(-deep, r * 0.93), (0.004, r * 0.93), (0.007, r * 0.97), (0.005, r * 1.05), (-0.002, r * 1.09), (-deep - 0.012, r * 1.09)], (x, y, 0), ring, "chrome", "Z", 48)
        self.lathe([(-deep, r * 0.94), (0.004, r * 0.93)], (x, y, 0), ring, "steel", "Z", 48, inside=True)
        a = np.linspace(0, math.tau, 48, endpoint=False)
        self.flat(np.column_stack([x + r * 0.94 * np.cos(a), y + r * 0.94 * np.sin(a)]), face, "plain", -deep)
        z = -deep + 0.0012
        way = lambda s: math.radians(90 - (start + (end - start) * s))
        big = max(1, ticks // max(1, len(figures) - 1)) if figures else max(1, ticks // 8)
        glow = "screen" if lit else "plain"
        for i in range(ticks + 1):
            s = i / ticks
            t, long = way(s), i % big == 0
            c, q = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
            r0, r1, w = r * (0.74 if long else 0.81), r * 0.89, r * (0.016 if long else 0.008)
            o = np.array([x, y])
            self.flat([o + c * r0 + q * w, o + c * r0 - q * w, o + c * r1 - q * w, o + c * r1 + q * w], RED if red and s >= red else ink, glow, z)
        for i, n in enumerate(figures):
            t = way(i / max(1, len(figures) - 1))
            self.words(n, x + math.cos(t) * r * 0.59, y + math.sin(t) * r * 0.59, r * 0.17, ink, glow, z)
        if title:
            self.words(title, x, y - r * 0.38, r * 0.11, ink, glow, z)
        self.life["dials"].append([*self._here((x, y, z + 0.003)), *self._here((1, 0, 0), True), *self._here((0, 1, 0), True), round(r, 4), *((0, 360) if what in FULL else (start, end)), what, 0.5 if hand is None else round(hand, 3)])
        if hub:
            self.dome((x, y, z + 0.002), (r * 0.09, r * 0.09, 0.006), "#1c1d20", "steel", 18, 5)

    def lcd(self, x, y, w, h, what="map", frame="#0b0c0e", seed=3) -> None:
        """A lit display in its black frame: "map" streets and a blue way, "horizon" the artificial horizon, "list" lines of text, "bars" levels, "stops" a line and its stations."""
        rnd = np.random.default_rng(seed)
        self.flat(rrect(x, y, w + 0.024, h + 0.024, 0.012), frame, "paint", 0.0015)
        put = lambda loop, c, z=0.0032: self.flat(loop, c, "screen", z)
        box = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
        x0, x1, y0, y1 = x - w / 2, x + w / 2, y - h / 2, y + h / 2
        if what == "map":
            put(box(x0, x1, y0, y1), "#10202c", 0.0024)
            for i in range(5):
                a = x0 + w * (0.1 + 0.2 * i + 0.04 * rnd.random())
                put(box(a, a + w * 0.010, y0, y1), "#3a5262")
                b = y0 + h * (0.12 + 0.19 * i + 0.04 * rnd.random())
                put(box(x0, x1, b, b + w * 0.010), "#3a5262", 0.0033)
            for i in range(7):
                a, b = x0 + w * rnd.uniform(0.02, 0.8), y0 + h * rnd.uniform(0.02, 0.75)
                put(box(a, a + w * 0.13, b, b + h * 0.14), "#1c3a30" if i % 3 == 0 else "#1a2e3b", 0.0028)
            way = [(x - w * 0.02, y0 + h * 0.06), (x - w * 0.02, y - h * 0.06), (x + w * 0.20, y + h * 0.10), (x + w * 0.20, y1 - h * 0.10)]
            for (a, b), (c, d) in zip(way, way[1:]):
                n = np.array([-(d - b), c - a]) / math.hypot(c - a, d - b) * w * 0.012
                put([(a - n[0], b - n[1]), (c - n[0], d - n[1]), (c + n[0], d + n[1]), (a + n[0], b + n[1])], "#38a9ff", 0.0036)
            put([(x - w * 0.055, y0 + h * 0.03), (x - w * 0.02, y0 + h * 0.055), (x + w * 0.015, y0 + h * 0.03), (x - w * 0.02, y0 + h * 0.15)], "#ffffff", 0.0040)
            self.words("2.4 KM", x0 + w * 0.17, y1 - h * 0.10, h * 0.075, "#ffffff", "screen", 0.0042)
        elif what == "horizon":
            self.horizon(x, y, w, h)
            for s in (-1, 1):
                put(box(*sorted((x + s * w * 0.10, x + s * w * 0.26)), y - h * 0.014, y + h * 0.014), "#ffd23c", 0.0038)
                put(box(*sorted((x + s * w * 0.36, x + s * w * 0.49)), y0 + h * 0.08, y1 - h * 0.08), "#14181c", 0.0034)
                for i in range(6):
                    self.words(str(120 + 10 * i) if s < 0 else str(1100 + 100 * i), x + s * w * 0.425, y - h * 0.32 + i * h * 0.13, h * 0.05, "#ffffff", "screen", 0.0040)
        elif what == "stops":
            put(box(x0, x1, y0, y1), "#0e1a2a", 0.0024)
            put(box(x0 + w * 0.05, x1 - w * 0.05, y - h * 0.05, y + h * 0.05), "#f2b632")
            for i in range(8):
                a = np.linspace(0, math.tau, 18, endpoint=False)
                cx = x0 + w * (0.07 + 0.123 * i)
                put(np.column_stack([cx + h * 0.10 * np.cos(a), y + h * 0.10 * np.sin(a)]), "#ffffff", 0.0036)
                put(np.column_stack([cx + h * 0.055 * np.cos(a), y + h * 0.055 * np.sin(a)]), "#0e1a2a" if i != 2 else "#e8472e", 0.0040)
                self.words(("QUAI", "OPERA", "PARC", "PORT", "MUSEE", "GARE", "PLAGE", "PHARE")[i], cx, y + h * (0.27 if i % 2 else -0.27), h * 0.11, "#ffffff", "screen", 0.0036)
        else:
            put(box(x0, x1, y0, y1), "#0c1a16" if what == "list" else "#101820", 0.0024)
            n = 6
            for i in range(n):
                b = y1 - h * (0.14 + 0.15 * i)
                if what == "list":
                    for j in range(rnd.integers(3, 6)):
                        a = x0 + w * (0.08 + 0.15 * j)
                        put(box(a, a + w * rnd.uniform(0.06, 0.13), b, b + h * 0.05), "#46e08a" if i else "#ffd23c")
                else:
                    put(box(x0 + w * 0.08, x0 + w * (0.10 + 0.8 * rnd.uniform(0.3, 1)), b, b + h * 0.08), ("#38a9ff", "#46e08a", "#ffd23c")[i % 3])

    def button(self, x, y, w=0.018, h=0.012, color="#1d1f23", mark=None, z=0.0) -> None:
        self.box((x, y, z + 0.003), (w, h, 0.006), color, "rubber", 0.0016)
        if mark:
            self.flat(rrect(x, y, w * 0.45, h * 0.16, h * 0.05), mark, "screen", z + 0.0063)

    def lamp(self, x, y, r=0.006, color="#38d46a", z=0.0) -> None:
        self.lathe([(z, r * 1.35), (z + 0.003, r * 1.3), (z + 0.004, r)], (x, y, 0), SILVER, "chrome", "Z", 14)
        self.dome((x, y, z + 0.003), (r, r, r * 0.6), color, "lamp", 12, 4)

    def knob(self, x, y, r=0.014, high=0.016, color="#1b1c1f", cap=SILVER, z=0.0) -> None:
        """A knurled knob with its bright cap and its mark."""
        self.lathe([(z, r * 1.15), (z + 0.002, r * 1.1), (z + 0.003, r), (z + high, r * 0.94), (z + high + 0.0015, r * 0.86)], (x, y, 0), color, "rubber", "Z", 24)
        for i in range(16):
            a = i * math.tau / 16
            self.box((x + math.cos(a) * r, y + math.sin(a) * r, z + high * 0.55), (0.0018, 0.0018, high * 0.8), color, "rubber", 0.0)
        self.lathe([(z + high + 0.0012, r * 0.84), (z + high + 0.0022, r * 0.78), (z + high + 0.0022, 0)], (x, y, 0), cap, "steel", "Z", 24)
        self.flat(rrect(x, y + r * 0.5, r * 0.10, r * 0.5, r * 0.04), IVORY, "plain", z + high + 0.003)

    def toggle(self, x, y, up=True, z=0.0) -> None:
        """A bat switch in its nut."""
        self.lathe([(z, 0.0075), (z + 0.004, 0.0075), (z + 0.005, 0.0045)], (x, y, 0), SILVER, "chrome", "Z", 6)
        s = 1 if up else -1
        self.tube([(x, y, z + 0.003), (x, y + s * 0.006, z + 0.014), (x, y + s * 0.011, z + 0.024)], [0.0022, 0.003, 0.0042], SILVER, "chrome", 10)

    def vent(self, x, y, w=0.14, h=0.07, round_=False) -> None:
        """An outlet of air: its frame, slats that lean, a wheel in the middle."""
        if round_:
            r = w / 2
            self.lathe([(-0.03, r * 0.88), (0.004, r * 0.88), (0.008, r * 0.94), (0.005, r * 1.05), (-0.002, r * 1.10)], (x, y, 0), SILVER, "chrome", "Z", 40)
            self.lathe([(-0.03, r * 0.9), (0.004, r * 0.88)], (x, y, 0), "#17181b", "plain", "Z", 40, inside=True)
            a = np.linspace(0, math.tau, 40, endpoint=False)
            self.flat(np.column_stack([x + r * 0.9 * np.cos(a), y + r * 0.9 * np.sin(a)]), "#050506", "plain", -0.03)
            for i in range(-3, 4):
                yy = i * r * 0.25
                half = math.sqrt(max((r * 0.87) ** 2 - yy**2, 0))
                self.box((x, y + yy, -0.008), (2 * half, 0.0022, 0.016), "#26282c", "rubber", 0.0008, ("X", 24))
            self.box((x, y, -0.004), (0.005, 2 * r * 0.86, 0.010), "#26282c", "rubber", 0.001)
            self.knob(x, y, r * 0.16, 0.006, z=0.0)
            return
        self.flat(rrect(x, y, w, h, 0.012), "#050506", "plain", 0.0006)
        loop = rrect(x, y, w, h, 0.012)
        self.tube(np.column_stack([np.vstack([loop, loop[:1]]), np.full(len(loop) + 1, 0.004)]), 0.0042, SILVER, "chrome", 8, False)
        for i in range(5):
            self.box((x, y - h / 2 + h * (i + 0.5) / 5, 0.004), (w - 0.012, 0.0024, 0.010), "#2a2c31", "rubber", 0.0008, ("X", 26))
        for i in (-1, 1):
            self.box((x + i * w * 0.2, y, 0.003), (0.003, h - 0.01, 0.008), "#2a2c31", "rubber", 0.0008)
        self.box((x, y, 0.010), (0.022, 0.012, 0.010), SILVER, "steel", 0.003)

    def grill(self, x, y, r=0.07, color="#a9adb2") -> None:
        """A loudspeaker under its pierced plate."""
        self.lathe([(0.0, r * 1.06), (0.004, r * 1.04), (0.005, r * 0.97), (0.002, r * 0.95)], (x, y, 0), SILVER, "chrome", "Z", 40)
        a = np.linspace(0, math.tau, 40, endpoint=False)
        self.flat(np.column_stack([x + r * 0.96 * np.cos(a), y + r * 0.96 * np.sin(a)]), color, "steel", 0.0022)
        for ring in range(1, 9):
            n = ring * 6
            for i in range(n):
                t = i * math.tau / n
                c = (x + math.cos(t) * r * 0.105 * ring, y + math.sin(t) * r * 0.105 * ring)
                q = np.linspace(0, math.tau, 6, endpoint=False)
                self.flat(np.column_stack([c[0] + r * 0.030 * np.cos(q), c[1] + r * 0.030 * np.sin(q)]), "#0a0a0b", "plain", 0.0028)

    def quadrant(self, x, y, levers, high=0.10) -> None:
        """Levers in their slots: `levers` = [(colour of the knob, share of the way)...]."""
        n = len(levers)
        self.box((x, y, 0.004), (0.05 * n + 0.02, 0.16, 0.012), "#24262a", "paint", 0.004)
        for i, (color, s) in enumerate(levers):
            a = x + (i - (n - 1) / 2) * 0.05
            self.flat(rrect(a, y, 0.008, 0.13, 0.004), "#050506", "plain", 0.0106)
            b = y - 0.055 + 0.11 * s
            self.bar((a, b * 0.4 + y * 0.6, 0.0), (a, b, high), 0.004, SILVER, "chrome", 10)
            self.dome((a, b, high), (0.017, 0.013, 0.015), color, "paint", 18, 9)
            self.dome((a, b, high), (0.017, 0.013, 0.015), color, "paint", 18, 9, (0, 0, -1))

    # -- trim ------------------------------------------------------------------------------------------------------------
    def stitch(self, path, color="#e9d8b6", long=0.007, gap=0.004, r=0.0009) -> None:
        """A seam: small threads one after the other along a path that lies on the leather."""
        p = resample(np.asarray(path, float), long + gap, False)
        d = np.gradient(p, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        for a, t in zip(p, d):
            self.tube([a - t * long / 2, a, a + t * long / 2], [r * 0.7, r * 1.25, r * 0.7], color, "cloth", 4, False)

    def pad(self, lo, hi, color, matter="leather", r=0.03, step=0.014, keep=0.5, tufts=None, wave=0.004) -> None:
        """A stuffed block. `tufts` = (axis along which the flutes follow each other, pitch): seams pressed in between two flutes."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)

        def f(P):
            d = slab_box(P, lo, hi, r)
            if tufts:
                q = P[:, "xyz".index(tufts[0])] - (lo + hi)["xyz".index(tufts[0])] / 2
                d = d + wave * (1 - np.abs(np.sin(math.pi * q / tufts[1])) ** 0.55) * 1.0
            return d
        self.put(self.solid(f, lo - 0.03, hi + 0.03, step, keep), color, matter)

    def armchair(self, x, y, z, w=0.52, color="#8b4a26", piping="#e9d8b6", lean=17.0, head=True, belt=True, high=0.66, matter="leather", flutes=0.062, step=0.012, shell=None, keep=0.35) -> None:
        """A seat worth a photograph: fluted cushion and back, fat bolsters, piping, head rest on its rods, belt and buckle. (x, y, z): middle of the cushion's top; faces +X."""
        o = np.array([x, y, z])
        a = math.radians(lean)
        R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])  # from the frame of the back to the seat's
        hinge = np.array([-0.22, 0, 0.0])

        def body(P):
            q = P - o
            b = (q - hinge) @ R
            n = np.abs(np.sin(math.pi * q[:, 1] / flutes)) ** 0.5
            inner = np.clip((w / 2 - 0.09 - np.abs(q[:, 1])) / 0.02, 0, 1)
            groove = 0.007 * (1 - n) * inner
            cushion = slab_box(q, (-0.25, -w / 2 + 0.05, -0.12), (0.29, w / 2 - 0.05, 0.0), 0.045) + groove
            back = slab_box(b, (-0.12, -w / 2 + 0.05, -0.04), (0.0, w / 2 - 0.05, high), 0.05) + groove * np.clip((high - 0.10 - b[:, 2]) / 0.03, 0, 1)
            d = smin(cushion, back, 0.03)
            for s in (-1, 1):
                t = np.clip((q[:, 0] + 0.25) / 0.5, 0, 1)
                bol = np.hypot(q[:, 1] - s * (w / 2 - 0.055), q[:, 2] + 0.02 - 0.012 * t) - 0.062
                d = smin(d, smax(bol, np.abs(q[:, 0] - 0.01) - 0.27, 0.04), 0.022)
                u = np.clip(b[:, 2] / high, 0, 1)
                bol = np.hypot(b[:, 1] - s * (w / 2 - 0.055 - 0.035 * u**3), b[:, 0] - 0.012 + 0.03 * u**2) - (0.060 - 0.012 * u)
                d = smin(d, smax(bol, np.abs(b[:, 2] - high * 0.48) - high * 0.50, 0.05), 0.022)
            if head:
                c = b - np.array([0.012, 0, high + 0.13])
                d = np.minimum(d, slab_box(c, (-0.09, -0.135, -0.095), (0.0, 0.135, 0.085), 0.042) + 0.004 * (1 - np.abs(np.sin(math.pi * c[:, 1] / flutes)) ** 0.5) * (np.abs(c[:, 1]) < 0.1))
            return d

        self.put(self.solid(body, o + (-0.62, -w / 2 - 0.08, -0.20), o + (0.36, w / 2 + 0.08, high + 0.30), step, keep), color, matter)
        back = lambda p: (np.atleast_2d(np.asarray(p, float)) @ R.T + hinge + o)
        for s in (-1, 1):
            yy = s * (w / 2 - 0.098)
            self.tube(smooth_path([o + (0.27, yy, -0.012), o + (0.10, yy, 0.004), o + (-0.12, yy, 0.004)], 5), 0.0036, piping, "leather", 7)
            self.tube(smooth_path(back([(0.006, yy, 0.08), (0.006, yy, 0.30), (0.004, yy * 0.97, high - 0.10)]), 5), 0.0036, piping, "leather", 7)
            if head:
                self.tube(back([(-0.045, s * 0.055, high - 0.04), (-0.045, s * 0.055, high + 0.06)]), 0.0055, SILVER, "chrome", 10)
        if shell:
            self.box(o + (0.0, 0, -0.16), (0.46, w * 0.86, 0.09), shell, "paint", 0.03)
        if belt:
            s = 1 if y > 0 else -1
            p = back([(-0.03, s * (w / 2 - 0.02), high + 0.05), (0.022, s * (w / 2 - 0.09), high - 0.08), (0.016, s * 0.03, 0.20)])
            self.webbing([*p, o + (-0.10, -s * (w / 2 - 0.05), 0.03)])
            self.box(o + (-0.08, -s * (w / 2 + 0.012), 0.02), (0.035, 0.022, 0.07), "#17181a", "rubber", 0.005, ("Y", 20))
            self.box(o + (-0.075, -s * (w / 2 + 0.012), 0.056), (0.024, 0.016, 0.006), "#c22a1c", "rubber", 0.002, ("Y", 20))

    def webbing(self, path, w=0.046, color="#1a1b1e") -> None:
        """A flat strap along a path."""
        p = smooth_path([tuple(q) for q in path], 8)
        d = np.gradient(p, axis=0)
        side = np.cross(d, (0.35, 0, 1.0))
        side /= np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
        n = np.cross(side, d)
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        v = np.vstack([p + side * w / 2, p - side * w / 2, p + side * w / 2 + n * 0.0018, p - side * w / 2 + n * 0.0018])
        m = len(p)
        f = [(i, i + 1, i + 1 + m, i + m) for i in range(m - 1)]
        self.add(v[: 2 * m], f, color, "cloth")
        self.add(v[2 * m :], [t[::-1] for t in f], color, "cloth")

    def gaiter(self, x, y, z, r=0.055, high=0.09, color="#1f2023") -> None:
        """The leather boot of a lever, in folds."""
        prof = [(high * i / 12, r * (1 - 0.62 * (i / 12)) * (1 + 0.10 * (i % 2))) for i in range(13)]
        self.lathe(prof, (x, y, z), color, "leather", "Z", 20)

    def steering(self, r=0.19, rim="#4a2413", matter="wood", spokes=3, drop=0.0, hub="M") -> None:
        """A wheel in its own frame: centre at the origin, its face along +z (to the driver), y up. Rim, pierced spokes of polished steel, boss, rivets."""
        a = np.linspace(0, math.tau, 145)
        grip = 0.0138 - 0.0016 * np.abs(np.sin(a * 9)) ** 6
        self.tube(np.column_stack([r * np.cos(a), r * np.sin(a), np.zeros(145)]), grip, rim, matter, 14, False)
        self.tube(np.column_stack([(r - 0.0005) * np.cos(a), (r - 0.0005) * np.sin(a), np.full(145, 0.0128)]), 0.0022, "#c99a5b" if matter == "wood" else "#e9d8b6", matter, 6, False)
        angles = {2: (0, 180), 3: (0, 180, 270), 4: (30, 150, 210, 330)}[spokes]
        for t in angles:
            t = math.radians(t)
            c, q = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
            out = [c * 0.035 + q * 0.024, c * (r - 0.004) + q * 0.017, c * (r - 0.004) - q * 0.017, c * 0.035 - q * 0.024]
            holes = [np.array([c * d + (c * math.cos(b) + q * math.sin(b)) * h for b in np.linspace(0, math.tau, 18, endpoint=False)]) for d, h in ((r * 0.42, 0.0115), (r * 0.60, 0.0095), (r * 0.76, 0.0078))]
            self.plate(out, 0.0035, SILVER, "steel", Matrix.Translation((0, 0, -0.012)), holes=holes, bevel=0.0008)
        self.lathe([(-0.06, 0.030), (-0.018, 0.034), (-0.013, 0.050), (-0.006, 0.050), (-0.004, 0.044), (0.004, 0.040), (0.007, 0.030), (0.008, 0.0)], (0, 0, 0), "#1a1b1e", "leather", "Z", 40)
        self.lathe([(0.0065, 0.024), (0.0095, 0.023), (0.0100, 0.0)], (0, 0, 0), SILVER, "chrome", "Z", 32)
        self.words(hub, 0, 0, 0.018, "#8c1d18", "paint", 0.0105)
        for i in range(6):
            t = i * math.tau / 6 + 0.5
            self.dome((math.cos(t) * 0.043, math.sin(t) * 0.043, -0.0055), (0.0028, 0.0028, 0.002), SILVER, "chrome", 8, 3)

    def strap(self, p, color="#e9e6de", drop=0.24) -> None:
        """A strap for a standing traveller: the loop of webbing and its ring, under the bar at `p`."""
        x, y, z = p
        self.box((x, y, z - drop * 0.36), (0.026, 0.006, drop * 0.72), "#3a3e44", "cloth", 0.002)
        t = np.linspace(0, math.tau, 25)
        s = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.8
        self.tube(np.column_stack([x + 0.052 * s, np.full(25, y), z - drop * 0.72 - 0.048 + 0.046 * np.sin(t)]), 0.0085, color, "plain", 9, False)

    def wicker(self, loop, z0, z1, r=0.011, stakes=0.055, colors=("#b07d45", "#a06f3a", "#bd8c52", "#94632f"), inward=False) -> None:
        """A wall of woven willow round `loop` (closed, x y): strands over and under the stakes, no two rows in step."""
        p = np.asarray(loop, float)
        q = np.vstack([p, p[:1]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        n = int(round(s[-1] / stakes / 2)) * 2
        fine = 3
        u = np.linspace(0, s[-1], n * fine, endpoint=False)
        xy = np.column_stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])])
        d = np.roll(xy, -1, 0) - np.roll(xy, 1, 0)
        out = np.column_stack([d[:, 1], -d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
        rows = int((z1 - z0) / (r * 1.72))
        for i in range(rows):
            z = z0 + (i + 0.5) * (z1 - z0) / rows
            weave = np.cos(np.arange(len(u)) / fine * math.pi + (i % 2) * math.pi) * r * 1.05
            path = np.column_stack([xy + out * weave[:, None], z + 0.0016 * np.sin(u * 9 + i * 2.1)])
            self.tube(np.vstack([path, path[:1]]), r * (0.92 + 0.10 * math.sin(i * 5.3)), colors[(i * 7 + i // 3) % len(colors)], "wood", 5, False)
        for i in range(0, n * fine, fine):
            self.bar((*xy[i], z0), (*xy[i], z1 + 0.01), r * 0.8, colors[(i // fine) % 4], "wood", 5)


__all__ = ["Cabin", "both", "IVORY", "INK", "RED"]
