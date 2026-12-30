"""The mechanics of a road vehicle, part by part (bpy 5): engine, clutch and gearbox, frame, axles and brakes, for the song that builds a car.

Every part remembers when and how it comes: `Mech.part(how)` opens the next part, all that is drawn after it belongs to it. The attribute
`_step` = chapter * 10000 + order * 64 + from (0 above, 1-2 +X -X, 3-4 +Y -Y, 5 low, 6 a stand, 7 the engine's stand) + 8 if it is screwed in, + 16 if it
turns round X once the engine runs, + 32 round Y, + 48 round Z; `apps/web/src/engine/making/mechanics.ts` reads it.

Drawn after photographs of open engines, bare suspensions on their stands and running gear without a body (credits: realistic-objects/MEMORY.md).
Metres, Z up, nose toward +X, the ground at z = 0: the frame of the world's own model of the vehicle, so that both fit without a move.
An engine is drawn round its crankshaft: along X, pulleys at +X, intake on +Y, exhaust on -Y; `k.place(..., turn=90)` lays it across a car.
"""

from __future__ import annotations

import math

import numpy as np
from mathutils import Matrix
from sculpt_kit import Sculpt

DOWN, SCREW, SIDE, BELOW, AHEAD, BEHIND, SIDE_SCREW, STAND, CRADLE = range(9)
CHAPTERS = {"engine": 0, "gearbox": 1, "frame": 2, "axles": 3}

ALU, IRON, STEEL, ZINC = "#b9bec3", "#858b91", "#a4a9ae", "#d3d7da"
BLACK, RUBBER, SATIN, COAT = "#2a2c30", "#1b1c1f", "#4d545c", "#8f979f"
RED, YELLOW, BLUE, COPPER, BRASS, HOT = "#c4261c", "#e3a916", "#2459a6", "#b8693a", "#c79a3c", "#a07c5c"
TAU = math.tau


def circle(y: float, z: float, r: float, n: int = 24) -> np.ndarray:
    a = np.arange(n) * TAU / n
    return np.column_stack([y + np.cos(a) * r, z + np.sin(a) * r])


def around(circles, grow: float = 0.0) -> np.ndarray:
    """The string pulled tight round wheels (y, z, r): a belt, a chain, the edge of a cover."""
    p = np.vstack([circle(y, z, r + grow, 40) for y, z, r in circles])
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    turn = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    halves = []
    for q in (p, p[::-1]):
        h: list[np.ndarray] = []
        for one in q:
            while len(h) > 1 and turn(h[-2], h[-1], one) <= 1e-9:
                h.pop()
            h.append(one)
        halves += h[:-1]
    return np.array(halves)


def gear(y: float, z: float, r: float, teeth: int, deep: float = 0.004) -> np.ndarray:
    a = np.arange(teeth * 4) * TAU / (teeth * 4)
    rr = np.where(np.arange(teeth * 4) % 4 < 2, r, r - deep)
    return np.column_stack([y + np.cos(a) * rr, z + np.sin(a) * rr])


def rect(w: float, h: float, y: float = 0.0, z: float = 0.0, r: float = 0.012) -> np.ndarray:
    from real_kit import rrect
    return rrect(y, z, w, h, r, 3)


class Mech(Sculpt):
    def __init__(self, chapters: dict[str, int] | None = None) -> None:
        super().__init__()
        self.names, self.last = chapters or CHAPTERS, {}
        self.steps: list[np.ndarray] = []
        self.told: list[dict] = []
        self.now, self.chapter, self.order = 0, 0, -1

    # -- when and how ----------------------------------------------------------------------------------------------------
    def begin(self, chapter: str) -> None:
        self.last[self.chapter] = self.order
        self.chapter = self.names[chapter]
        self.order = self.last.get(self.chapter, -1)

    def part(self, how: int = DOWN, runs: str = "") -> None:
        """`runs`: the axis it turns round once the engine runs, "x", "y" or "z" of the place where it is drawn."""
        self.order += 1
        if self.order > 155:
            raise ValueError("a chapter holds 156 parts at most")
        self.now = len(self.told)
        self.told.append(dict(code=self.chapter * 10000 + self.order * 64, how=how, runs=runs, side=0.0, at=np.array(self.at)[:3, :3]))

    def add(self, v, faces, *a, **kw) -> None:
        super().add(v, faces, *a, **kw)
        self.steps.append(np.full(len(v), self.now))
        self.told[self.now]["side"] += float(np.asarray(v, float)[:, 1].sum())

    def codes(self) -> np.ndarray:
        """What `_step` says of each part, seen from the vehicle: an engine laid across has its front on one side of the car."""
        out = []
        for t in self.told:
            how, bits = t["how"], 0
            local = {AHEAD: (1, 0, 0), BEHIND: (-1, 0, 0)}.get(how) or ((0, 1 if t["side"] > 0 else -1, 0) if how in (SIDE, SIDE_SCREW) else None)
            if local:
                way = t["at"] @ np.array(local, float)
                axis = int(np.abs(way[:2]).argmax())
                bits = 1 + axis * 2 + (0 if way[axis] > 0 else 1)
            else:
                bits = {BELOW: 5, STAND: 6, CRADLE: 7}.get(how, 0)
            bits += 8 if how in (SCREW, SIDE_SCREW) else 0
            if t["runs"]:
                turn = np.abs(t["at"] @ np.eye(3)["xyz".index(t["runs"])])
                bits += (16, 32, 48)[int(turn.argmax())]
            out.append(t["code"] + bits)
        return np.array(out, float)

    def made(self, name: str):
        self.k = [0] * len(self.v)
        obj = self.finish(name, 0.62, 0.22, 24, ground=False, lift=0.002)
        obj.data.attributes.new("_step", "FLOAT", "POINT").data.foreach_set("value", self.codes()[np.concatenate(self.steps)])
        return obj

    def sides(self, build) -> None:
        """`build()` on the -Y side, then its twin on the other: each has parts of its own."""
        for flip in (False, True):
            self.place(build, flip_y=flip)

    def sized(self, build, move=(0, 0, 0), s: float = 1.0, axes=None) -> None:
        """`build()` `s` times as large, moved, its three axes laid along `axes` (rows: where X, Y, Z of the drawing go)."""
        keep = self.at.copy()
        turn = Matrix(np.array(axes, float).T.tolist()).to_4x4() if axes is not None else Matrix.Identity(4)
        self.at = self.at @ Matrix.Translation(move) @ turn @ Matrix.Scale(s, 4)
        build()
        self.at = keep

    def strip(self, path, side, wide: float, deep: float, color: str = COAT, matter: str = "paint", closed: bool = False) -> None:
        """A flat bar bent along a path that lies square to `side`: `wide` along it, `deep` toward the inside of the bend."""
        p, s = np.asarray(path, float), np.asarray(side, float)
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
        u = np.cross(np.broadcast_to(s, t.shape), t)
        ring = np.stack([p + s * wide / 2 * a + u * deep / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3)
        n = len(p)
        f = [(k * 4 + i, (k + 1) % n * 4 + i, (k + 1) % n * 4 + (i + 1) % 4, k * 4 + (i + 1) % 4) for k in range(n if closed else n - 1) for i in range(4)]
        self.add(ring, f + ([] if closed else [(3, 2, 1, 0), tuple((n - 1) * 4 + i for i in range(4))]), color, matter)

    # -- plates in the three planes ----------------------------------------------------------------------------------------
    def across(self, loop, x, thick, color, matter="steel", holes=(), bevel=0.0) -> None:
        """A plate square to X, drawn in (y, z)."""
        self.plate(loop, thick, color, matter, Matrix(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), holes, bevel)

    def upright(self, loop, y, thick, color, matter="steel", holes=(), bevel=0.0) -> None:
        """A plate square to Y, drawn in (x, z)."""
        self.plate(loop, thick, color, matter, Matrix(((1, 0, 0, 0), (0, 0, -1, y), (0, 1, 0, 0), (0, 0, 0, 1))), holes, bevel)

    def flat(self, loop, z, thick, color, matter="steel", holes=(), bevel=0.0) -> None:
        self.plate(loop, thick, color, matter, Matrix.Translation((0, 0, z)), holes, bevel)

    # -- small things ------------------------------------------------------------------------------------------------------
    def bolt(self, p, way=(0, 0, 1), r: float = 0.008, high: float = 0.008, color: str = ZINC) -> None:
        """A hexagonal head on its washer."""
        p, w = np.asarray(p, float), np.asarray(way, float)
        self.tube([p - w * 0.004, p + w * 0.002], r * 1.45, color, "steel", 12)
        self.tube([p + w * 0.002, p + w * high], r, color, "steel", 6)

    def curve(self, points, r, color, matter="steel", seg: int = 12, n: int = 7) -> None:
        """A pipe or a hose through these points, without a corner."""
        from real_kit import smooth_path
        self.tube(smooth_path([np.asarray(p, float) for p in points], n), r, color, matter, seg)

    def clamp(self, a, b, r: float) -> None:
        self.tube([a, b], r, ZINC, "steel", 14)

    def bellows(self, a, b, r0: float, r1: float, folds: int = 6, color: str = RUBBER) -> None:
        t = np.linspace(0, 1, folds * 4 + 1)
        big = r0 + (r1 - r0) * t
        self.tube(np.asarray(a, float) + np.outer(t, np.subtract(b, a)), big * (1 - 0.16 * (0.5 + 0.5 * np.cos(t * folds * TAU))), color, "rubber", 16)

    def coil(self, a, b, r: float, wire: float, turns: float, color: str = RED) -> None:
        """A spring from `a` to `b`; its last turns lie flat."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        axis = (b - a) / np.linalg.norm(b - a)
        u = np.cross(axis, (1, 0, 0) if abs(axis[0]) < 0.8 else (0, 1, 0))
        u /= np.linalg.norm(u)
        w = np.cross(axis, u)
        q = np.linspace(0, 1, int(turns * 18))
        rise = (np.clip(q, 0.09, 0.91) - 0.09) / 0.82 * (np.linalg.norm(b - a) - 2 * wire) + wire + 0.0 * q
        g = q * turns * TAU
        self.tube(a + np.outer(rise, axis) + r * (np.outer(np.cos(g), u) + np.outer(np.sin(g), w)), wire, color, "paint", 8)

    def beam(self, path, wide: float, high: float, color: str = COAT, matter: str = "paint") -> None:
        """A square tube bent along a path."""
        p = np.asarray(path, float)
        t = np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        s = np.cross(t, (0, 0, 1))
        s /= np.maximum(np.linalg.norm(s, axis=1), 1e-9)[:, None]
        u = np.cross(s, t)
        ring = np.stack([p + s * wide / 2 * a + u * high / 2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3)
        n = len(p)
        f = [(k * 4 + i, k * 4 + (i + 1) % 4, (k + 1) * 4 + (i + 1) % 4, (k + 1) * 4 + i) for k in range(n - 1) for i in range(4)]
        self.add(ring, [q[::-1] for q in f] + [(0, 1, 2, 3), tuple((n - 1) * 4 + i for i in (3, 2, 1, 0))], color, matter)

    def link(self, a, b, r: float = 0.014, color: str = ALU, eye: float = 0.024, way=(1, 0, 0)) -> None:
        """A suspension arm: a tube with a rubber bush in an eye at each end; `way`: the axis of the eyes."""
        a, b, w = np.asarray(a, float), np.asarray(b, float), np.asarray(way, float)
        self.tube([a, b], r, color, "steel", 12)
        for p in (a, b):
            self.tube([p - w * eye * 0.9, p + w * eye * 0.9], eye, color, "steel", 18)
            self.tube([p - w * eye * 1.05, p + w * eye * 1.05], eye * 0.66, RUBBER, "rubber", 14)
            self.tube([p - w * eye * 1.2, p + w * eye * 1.2], eye * 0.32, ZINC, "steel", 8)


# -- the engine -----------------------------------------------------------------------------------------------------------
def engine(k: Mech, n: int = 4, cover: str = RED, diesel: bool = False, turbo: bool = True, fan: bool = False, stand: bool = True) -> dict:
    """An engine in line, its crankshaft along X at the origin. Answers where things can be fixed to it."""
    p, b, hub = 0.090, 0.040, 0.040  # from bore to bore, radius of a bore, radius of the crank
    L, H = n * p + 0.05, 0.225
    xs = (np.arange(n) - (n - 1) / 2) * p
    turns = {3: [0, 120, 240], 4: [0, 180, 180, 0], 6: [0, 120, 240, 240, 120, 0]}[n]
    x1, x0 = L / 2, -L / 2
    k.begin("engine")
    if stand:
        k.part(CRADLE)  # the stand it is built on: two trestles and their feet
        for x in (x0 + 0.03, x1 - 0.03):
            for s in (-1, 1):
                k.bar((x, s * 0.10, -0.075), (x, s * 0.20, k.floor), 0.013, YELLOW, "paint", 10)
            k.box((x, 0, -0.082), (0.035, 0.28, 0.022), YELLOW, "paint", 0.004)
            k.box((x, 0, k.floor + 0.012), (0.05, 0.50, 0.024), YELLOW, "paint", 0.004)
        k.box((0, 0, (k.floor - 0.075) / 2), (L - 0.06, 0.022, 0.022), YELLOW, "paint", 0.004)

    k.part(DOWN)  # the block, its bores open
    bores = [circle(x, 0, b, 28) for x in xs]
    k.flat(rect(L, 0.196, r=0.02), H - 0.007, 0.014, ALU, "cast", bores, 0.0)
    for x in xs:
        k.lathe([(0.075, b), (H - 0.0005, b)], (x, 0, 0), "#d5d9dc", "chrome", "Z", 28, inside=True)
        k.lathe([(0.065, b + 0.009), (H - 0.014, b + 0.009)], (x, 0, 0), ALU, "cast", "Z", 24)
    for s in (-1, 1):
        k.box((0, s * 0.091, 0.142), (L, 0.014, 0.146), ALU, "cast", 0.004)
        k.box((0, s * 0.112, 0.012), (L, 0.014, 0.125), ALU, "cast", 0.004)
        k.box((0, s * 0.102, 0.072), (L, 0.034, 0.012), ALU, "cast", 0.004)
        k.box((0, s * 0.122, -0.048), (L, 0.036, 0.012), ALU, "cast", 0.003)
        for x in np.linspace(x0 + 0.02, x1 - 0.02, n + 1):
            k.box((x, s * 0.103, 0.145), (0.012, 0.018, 0.13), ALU, "cast", 0.003)
        for x in xs:  # core plugs
            k.lathe([(s * 0.098, 0.017), (s * 0.1005, 0.017), (s * 0.0985, 0.013), (s * 0.0985, 0.0)], (x, 0, 0.135), BRASS, "steel", "Y", 18)
    for x in (x0 + 0.006, x1 - 0.006):
        k.box((x, 0, 0.142), (0.012, 0.18, 0.146), ALU, "cast", 0.003)
        k.across(rect(0.22, 0.125, 0, 0.012, 0.01), x, 0.012, ALU, "cast", [circle(0, 0, 0.034)])
    for x in (np.arange(n + 1) - n / 2) * p:  # where the crankshaft turns
        k.across(rect(0.20, 0.075, 0, 0.048, 0.008), x, 0.016, ALU, "cast", [])

    k.part(BELOW)  # the crankshaft
    k.bar((x0 - 0.03, 0, 0), (x1 + 0.055, 0, 0), 0.026, ZINC, "steel", 20)
    for x, a in zip(xs, turns):
        y, z = math.sin(math.radians(a)) * hub, math.cos(math.radians(a)) * hub
        k.bar((x - 0.020, y, z), (x + 0.020, y, z), 0.023, ZINC, "steel", 18)
        for s in (-1, 1):
            k.across(around([(y, z, 0.030), (0, 0, 0.034), (-y * 0.7, -z * 0.7, 0.046)]), x + s * 0.0265, 0.013, IRON, "cast", bevel=0.002)
    for x, a in zip(xs, turns):  # the pistons on their rods
        k.part(DOWN)
        y, z = math.sin(math.radians(a)) * hub, math.cos(math.radians(a)) * hub
        top = z + 0.135
        k.lathe([(-0.020, b - 0.004), (-0.014, b - 0.001), (0.008, b - 0.001), (0.008, b - 0.004), (0.011, b - 0.004), (0.011, b - 0.001), (0.016, b - 0.001), (0.016, b - 0.004), (0.019, b - 0.004), (0.019, b - 0.001), (0.031, b - 0.001), (0.033, b - 0.004), (0.030, 0.022), (0.029, 0.0)], (x, 0, top), ALU, "steel", "Z", 28)
        k.across(np.array([(y - 0.020, z), (y - 0.009, z + 0.03), (-0.008, top - 0.02), (0.008, top - 0.02), (y + 0.009, z + 0.03), (y + 0.020, z)]), x, 0.012, IRON, "steel", bevel=0.002)
        k.bar((x - 0.013, y, z), (x + 0.013, y, z), 0.033, IRON, "steel", 20)
        k.bar((x - 0.034, 0, top - 0.004), (x + 0.034, 0, top - 0.004), 0.011, ZINC, "chrome", 14)

    k.part(BELOW)  # the sump
    k.box((-0.02, 0, -0.092), (L - 0.04, 0.215, 0.072), BLACK, "cast", 0.02)
    k.box((-L * 0.18, 0, -0.140), (L * 0.52, 0.20, 0.075), BLACK, "cast", 0.024)
    k.flat(rect(L, 0.25, r=0.02), -0.058, 0.008, BLACK, "cast")
    for x in np.linspace(-L * 0.38, 0.0, 5):
        k.box((x, 0, -0.180), (0.007, 0.17, 0.010), BLACK, "cast", 0.002)
    k.bolt((-L * 0.40, -0.095, -0.145), (0, -1, 0), 0.012, 0.012, BRASS)
    k.part(SCREW)
    for x in np.linspace(x0 + 0.02, x1 - 0.02, n + 2):
        for s in (-1, 1):
            k.bolt((x, s * 0.131, -0.040), (0, 0, 1), 0.006, 0.007)

    k.part(DOWN)  # the gasket
    k.flat(rect(L - 0.004, 0.19, r=0.02), H + 0.0015, 0.003, COPPER, "steel", bores)
    k.part(DOWN)  # the head
    z = H + 0.003
    k.box((0, 0, z + 0.045), (L, 0.20, 0.090), ALU, "cast", 0.006)
    for x in xs:
        k.box((x, -0.106, z + 0.040), (0.062, 0.016, 0.054), ALU, "cast", 0.006)
        k.lathe([(-0.1145, 0.019), (-0.1147, 0.0)], (x, 0, z + 0.040), "#1d1e20", "plain", "Y", 18)
        k.lathe([(0.100, 0.026), (0.112, 0.024), (0.1125, 0.018)], (x, 0, z + 0.052), ALU, "cast", "Y", 18)
        k.lathe([(0.1126, 0.018), (0.1128, 0.0)], (x, 0, z + 0.052), "#1d1e20", "plain", "Y", 18)
        for s in (-1, 1):  # valve springs
            k.coil((x - 0.014, s * 0.046, z + 0.088), (x - 0.014, s * 0.046, z + 0.112), 0.011, 0.002, 4, ZINC)
            k.coil((x + 0.014, s * 0.046, z + 0.088), (x + 0.014, s * 0.046, z + 0.112), 0.011, 0.002, 4, ZINC)
    k.part(SCREW)
    for x in (np.arange(n + 1) - n / 2) * p:
        k.bolt((x, 0.0, z + 0.092), (0, 0, 1), 0.009, 0.011, "#8a9096")
    for s in (-1, 1):  # two camshafts
        k.part(DOWN)
        k.bar((x0 + 0.01, s * 0.046, z + 0.124), (x1 + 0.03, s * 0.046, z + 0.124), 0.010, ZINC, "steel", 14)
        for i, x in enumerate(xs):
            q = math.radians(turns[i] / 2 + (90 if s > 0 else 20))
            for d in (-0.014, 0.014):
                k.across(around([(s * 0.046, z + 0.124, 0.015), (s * 0.046 + math.cos(q) * 0.011, z + 0.124 + math.sin(q) * 0.011, 0.008)]), x + d, 0.011, ZINC, "chrome")
    xt = x1 + 0.016
    cams = [(s * 0.046, z + 0.124, 0.040) for s in (-1, 1)]
    k.part(AHEAD)  # the timing: three toothed wheels and their chain
    for y, h, r in [*cams, (0, 0, 0.024)]:
        k.across(gear(y, h, r + 0.004, int(r * 700)), xt, 0.007, ZINC, "steel", [circle(y + math.cos(a) * r * 0.55, h + math.sin(a) * r * 0.55, r * 0.17, 10) for a in np.arange(5) * TAU / 5] if r > 0.03 else ())
        k.bolt((xt + 0.004, y, h), (1, 0, 0), 0.008, 0.008)
    k.across(around([*cams, (0, 0, 0.024)], 0.0065), xt, 0.010, "#3a3d41", "steel", [around([*cams, (0, 0, 0.024)], 0.0015)])
    k.part(AHEAD)
    k.across(around([(-0.055, z + 0.10, 0.055), (0.055, z + 0.10, 0.055), (0, 0.0, 0.095)], 0.004), x1 + 0.028, 0.010, ALU, "cast", [circle(0, 0, 0.022)], 0.003)
    for y, h in ((-0.10, z + 0.115), (0.10, z + 0.115), (-0.105, 0.17), (0.105, 0.17), (-0.092, 0.03), (0.092, 0.03)):
        k.bolt((x1 + 0.034, y * 0.93, h), (1, 0, 0), 0.006, 0.007)

    k.part(DOWN)  # the cover over the valves
    zc = z + 0.088
    k.box((0, 0, zc + 0.035), (L - 0.01, 0.196, 0.070), cover, "paint", 0.022)
    k.flat(rect(L, 0.206, r=0.016), zc + 0.004, 0.008, cover, "paint")
    for s in (-1, 1):
        for i in range(3):
            k.box((0, s * (0.030 + i * 0.020), zc + 0.072), (L - 0.09, 0.006, 0.007), cover, "paint", 0.002)
    k.lathe([(0.066, 0.026), (0.082, 0.026), (0.084, 0.022), (0.084, 0.0)], (x1 - 0.055, 0.052, zc), RUBBER, "rubber", "Z", 8)
    k.part(SCREW)
    for x in np.linspace(x0 + 0.03, x1 - 0.03, n):
        for s in (-1, 1):
            k.bolt((x, s * 0.093, zc + 0.012), (0, 0, 1), 0.0055, 0.008)
    for x in xs:  # one coil, or one injector, for each cylinder
        k.part(SCREW)
        k.box((x, 0, zc + 0.080), (0.030, 0.040, 0.022), RUBBER, "rubber", 0.005)
        k.lathe([(0.068, 0.015), (0.086, 0.015), (0.092, 0.010), (0.092, 0.0)], (x, 0, zc), RUBBER if not diesel else ZINC, "rubber" if not diesel else "steel", "Z", 14)
        k.curve([(x, 0.012, zc + 0.086), (x, 0.045, zc + 0.095), (x - 0.02, 0.085, zc + 0.085), (x - 0.03, 0.112, zc + 0.045)], 0.004, "#26282c", "rubber", 6, 5)

    # what the belt drives --------------------------------------------------------------------------------------------
    xb = x1 + 0.056
    wheels = [(0, 0, 0.062), (0.150, 0.185, 0.027), (0.165, 0.020, 0.048), (0.0, 0.120, 0.045)]  # crankshaft, alternator, compressor, water pump
    k.part(SIDE)  # the alternator
    y, h, _ = wheels[1]
    k.lathe([(-0.115, 0.030), (-0.108, 0.052), (-0.060, 0.058), (-0.030, 0.056), (-0.022, 0.040), (0.0, 0.012)], (xb, y, h), ALU, "cast", "X", 28)
    for a in np.arange(12) * TAU / 12:
        k.box((xb - 0.070, y + math.cos(a) * 0.056, h + math.sin(a) * 0.056), (0.040, 0.004, 0.009), "#33363a", "plain", 0.0, ("X", math.degrees(a)))
    k.box((xb - 0.07, y - 0.045, h - 0.045), (0.05, 0.05, 0.03), ALU, "cast", 0.006)
    k.part(SIDE)  # the compressor of the air conditioning
    y, h, _ = wheels[2]
    k.lathe([(-0.150, 0.030), (-0.145, 0.046), (-0.090, 0.050), (-0.080, 0.056), (-0.030, 0.056), (-0.022, 0.030)], (xb, y, h), ALU, "cast", "X", 28)
    k.box((xb - 0.11, y - 0.035, h), (0.07, 0.06, 0.06), ALU, "cast", 0.008)
    for i, (y, h, r) in enumerate(wheels):
        k.part(AHEAD, runs="x")
        k.lathe([(-0.014, r * 0.55), (-0.012, r), (-0.007, r), (-0.007, r - 0.004), (0.007, r - 0.004), (0.007, r), (0.012, r), (0.013, r * 0.82), (0.004, r * 0.72), (0.004, r * 0.36), (0.012, r * 0.32), (0.012, 0.0)], (xb, y, h), "#3b3f44" if i % 2 == 0 else ZINC, "steel", "X", 36)
        for a in np.arange(4) * TAU / 4:
            k.bar((xb + 0.003, y + math.cos(a) * r * 0.55, h + math.sin(a) * r * 0.55), (xb + 0.0055, y + math.cos(a) * r * 0.55, h + math.sin(a) * r * 0.55), r * 0.11, "#15161a", "plain", 10)
        k.bolt((xb + 0.012, y, h), (1, 0, 0), 0.009, 0.010)
    k.part(AHEAD)
    k.across(around(wheels, 0.0015), xb, 0.018, RUBBER, "rubber", [around(wheels, -0.0025)])
    if fan:
        k.part(AHEAD, runs="x")
        y, h = 0.0, 0.120
        k.lathe([(0.0, 0.045), (0.05, 0.045), (0.056, 0.03), (0.056, 0.0)], (xb + 0.02, y, h), BLACK, "plain", "X", 20)
        for a in np.arange(9) * TAU / 9:
            c, s = math.cos(a), math.sin(a)
            q = [(xb + 0.030, 0.04, -0.02), (xb + 0.055, 0.04, 0.02), (xb + 0.062, 0.20, 0.055), (xb + 0.026, 0.20, -0.005)]
            v = [(x, y + u * c - w * s, h + u * s + w * c) for x, u, w in q]
            k.add(np.array(v + [(x - 0.003, a_, b_) for x, a_, b_ in v]), [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], BLACK, "plain")

    k.part(SIDE)  # the intake: a chamber and one pipe a cylinder
    yi, zi = 0.235, z + 0.075
    k.lathe([(x0 + 0.0, 0.0), (x0 + 0.002, 0.030), (x0 + 0.015, 0.042), (x1 - 0.05, 0.042), (x1 - 0.035, 0.030), (x1 - 0.034, 0.0)], (0, yi, zi), "#3a3d42" if not diesel else ALU, "cast", "X", 24)
    for x in xs:
        k.curve([(x, 0.108, z + 0.052), (x, 0.150, z + 0.040), (x - 0.004, 0.195, z + 0.045), (x - 0.006, yi - 0.012, zi - 0.012)], 0.0215, "#3a3d42" if not diesel else ALU, "cast", 14, 5)
        k.box((x, 0.117, z + 0.052), (0.066, 0.010, 0.058), "#3a3d42" if not diesel else ALU, "cast", 0.004)
    k.lathe([(-0.055, 0.033), (-0.05, 0.036), (0.002, 0.036)], (x0, yi, zi), ALU, "cast", "X", 22)
    k.part(SIDE)  # the fuel rail
    k.bar((x0 + 0.02, 0.150, z + 0.094), (x1 - 0.02, 0.150, z + 0.094), 0.010, BRASS, "steel", 14)
    for x in xs:
        k.tube([(x, 0.150, z + 0.090), (x, 0.128, z + 0.066)], [0.008, 0.006], BLUE if not diesel else ZINC, "paint", 10)
    k.curve([(x0 + 0.02, 0.150, z + 0.094), (x0 - 0.03, 0.150, z + 0.09), (x0 - 0.05, 0.13, z - 0.02), (x0 - 0.05, 0.12, 0.05)], 0.005, BRASS, "steel", 8)

    k.part(SIDE)  # the exhaust: hot pipes that meet
    ye, ze = -0.205, z - 0.075
    for x in xs:
        k.box((x, -0.119, z + 0.040), (0.064, 0.010, 0.056), HOT, "steel", 0.003)
        k.curve([(x, -0.120, z + 0.040), (x * 0.92, -0.165, z + 0.036), (x * 0.60, -0.198, z - 0.005), (x * 0.18, ye, ze)], 0.0185, HOT, "steel", 14, 6)
        for s in (-1, 1):
            k.bolt((x + s * 0.024, -0.125, z + 0.040 + s * 0.018), (0, -1, 0), 0.005, 0.007, BRASS)
    k.lathe([(-0.04, 0.026), (0.0, 0.036), (0.035, 0.034)], (0, ye, ze - 0.03), HOT, "steel", "Z", 20)
    if turbo:
        k.part(SIDE)
        zt = ze - 0.10
        for x, col, matter in ((-0.045, HOT, "cast"), (0.050, ALU, "cast")):  # two snails back to back
            a = np.linspace(0, TAU * 1.02, 30)
            k.tube(np.column_stack([np.full(30, x), ye + np.cos(a) * 0.042, zt + np.sin(a) * 0.042]), np.linspace(0.026, 0.013, 30), col, matter, 12)
            k.bar((x - 0.018, ye, zt), (x + 0.018, ye, zt), 0.038, col, matter, 22)
        k.bar((-0.03, ye, zt), (0.03, ye, zt), 0.026, IRON, "cast", 18)
        k.lathe([(0.066, 0.026), (0.100, 0.028), (0.101, 0.022)], (0, ye, zt), ALU, "steel", "X", 20)
        k.lathe([(0.1005, 0.022), (0.092, 0.0)], (0, ye, zt), "#26282b", "plain", "X", 18)
        k.curve([(0.05, ye - 0.042, zt + 0.01), (0.05, ye - 0.06, zt + 0.06), (0.05, ye - 0.05, zt + 0.12)], 0.021, ALU, "steel", 14)
        ze = zt
    k.part(SIDE_SCREW)  # the oil filter
    k.lathe([(-0.112, 0.030), (-0.200, 0.036), (-0.207, 0.030), (-0.207, 0.0)], (x1 - 0.09, 0, 0.005), "#e8e4d8" if not diesel else BLUE, "paint", "Y", 14)
    k.part(DOWN)  # the dip stick
    k.curve([(x0 + 0.06, -0.128, 0.0), (x0 + 0.055, -0.150, 0.12), (x0 + 0.05, -0.135, z + 0.08), (x0 + 0.05, -0.120, zc + 0.05)], 0.0045, ZINC, "steel", 8)
    a = np.linspace(0, TAU, 17)
    k.tube(np.column_stack([np.full(17, x0 + 0.05), -0.120 + np.cos(a) * 0.012, zc + 0.062 + np.sin(a) * 0.012]), 0.003, YELLOW, "paint", 6, caps=False)
    return dict(L=L, x0=x0, x1=x1, xb=xb, top=zc + 0.10, exhaust=(0.0 if not turbo else -0.045, ye, ze - (0.03 if not turbo else 0.0)), intake=(x0 - 0.05, yi, zi), hose=(x1, 0.0, z + 0.05))


# -- clutch and gearbox ---------------------------------------------------------------------------------------------------
def gearbox(k: Mech, x0: float, across: bool, diff: tuple[float, float] = (0.0, 0.0)) -> float:
    """Behind the engine, from `x0` toward -X. `across`: the box of a car whose engine lies across, with the axle's differential at
    (y, z) `diff`; otherwise a long box with a flange for the propeller shaft. Answers the x of its end."""
    k.begin("gearbox")
    k.part(BEHIND, runs="x")  # the flywheel
    k.across(gear(0, 0, 0.138, 96, 0.004), x0 - 0.022, 0.010, ZINC, "steel", [circle(0, 0, 0.115, 40)])
    k.lathe([(x0 - 0.034, 0.0), (x0 - 0.034, 0.060), (x0 - 0.028, 0.066), (x0 - 0.030, 0.116), (x0 - 0.012, 0.116), (x0 - 0.012, 0.0)], (0, 0, 0), STEEL, "steel", "X", 44)
    for a in np.arange(8) * TAU / 8:
        k.bolt((x0 - 0.034, math.cos(a) * 0.036, math.sin(a) * 0.036), (-1, 0, 0), 0.007, 0.007)
    k.part(BEHIND)  # the clutch: the disc and its springs, then the cover and its fingers
    k.across(circle(0, 0, 0.108, 44), x0 - 0.041, 0.007, "#6b4a35", "cloth", [circle(0, 0, 0.074, 36)])
    k.across(circle(0, 0, 0.076, 36), x0 - 0.041, 0.004, STEEL, "steel", [circle(math.cos(a) * 0.050, math.sin(a) * 0.050, 0.013, 10) for a in np.arange(6) * TAU / 6])
    for a in np.arange(6) * TAU / 6:
        t = np.array([0, -math.sin(a), math.cos(a)])
        c = np.array([x0 - 0.041, math.cos(a) * 0.050, math.sin(a) * 0.050])
        k.coil(c - t * 0.014, c + t * 0.014, 0.0065, 0.002, 5, BLUE)
    k.part(BEHIND)
    k.lathe([(x0 - 0.034, 0.120), (x0 - 0.046, 0.120), (x0 - 0.050, 0.108), (x0 - 0.066, 0.096), (x0 - 0.066, 0.066)], (0, 0, 0), STEEL, "steel", "X", 40)
    for a in np.arange(16) * TAU / 16:
        c, s = math.cos(a), math.sin(a)
        k.box((x0 - 0.069, c * 0.050, s * 0.050), (0.003, 0.044, 0.011), ZINC, "steel", 0.001, ("X", math.degrees(a)))
    k.part(BEHIND)  # the bell
    k.lathe([(x0 - 0.002, 0.150), (x0 - 0.014, 0.156), (x0 - 0.020, 0.146), (x0 - 0.110, 0.108), (x0 - 0.125, 0.10)], (0, 0, 0), ALU, "cast", "X", 40)
    for a in np.arange(10) * TAU / 10 + 0.2:
        c, s = math.cos(a), math.sin(a)
        k.tube([(x0 - 0.018, c * 0.147, s * 0.147), (x0 - 0.112, c * 0.108, s * 0.108)], 0.006, ALU, "cast", 6)
        k.bolt((x0 - 0.014, c * 0.150, s * 0.150), (-1, 0, 0), 0.007, 0.008)
    k.part(SIDE)  # the starter motor
    k.lathe([(x0 - 0.03, 0.028), (x0 + 0.03, 0.030), (x0 + 0.035, 0.036), (x0 + 0.130, 0.036), (x0 + 0.137, 0.028), (x0 + 0.137, 0.0)], (0, -0.150, 0.050), BLACK, "steel", "X", 22)
    k.lathe([(x0 + 0.03, 0.018), (x0 + 0.105, 0.018), (x0 + 0.108, 0.0)], (0, -0.150, 0.101), ZINC, "steel", "X", 16)
    if across:
        end = x0 - 0.36
        k.part(BEHIND)
        k.box((x0 - 0.225, 0.010, 0.020), (0.21, 0.200, 0.215), ALU, "cast", 0.035)
        k.box((x0 - 0.345, 0.010, 0.025), (0.055, 0.165, 0.180), ALU, "cast", 0.024)
        for x in np.linspace(x0 - 0.15, x0 - 0.31, 6):
            k.box((x, 0.010, 0.020), (0.007, 0.214, 0.228), ALU, "cast", 0.004)
        y, h = diff  # the differential in its bulge
        k.lathe([(x0 - 0.075, 0.050), (x0 - 0.090, 0.092), (x0 - 0.150, 0.102), (x0 - 0.205, 0.092), (x0 - 0.225, 0.050)], (0, y, h), ALU, "cast", "X", 30)
        k.box((x0 - 0.150, y * 0.5, h * 0.5), (0.115, abs(y) + 0.06, 0.16), ALU, "cast", 0.03)
        k.part(SCREW)
        for i in range(6):
            a = i * TAU / 6 + 0.3
            k.bolt((x0 - 0.373, 0.010 + math.cos(a) * 0.062, 0.025 + math.sin(a) * 0.070), (-1, 0, 0), 0.006, 0.007)
        k.part(DOWN)  # the lever that changes gear, and its cables
        k.lathe([(0.120, 0.016), (0.165, 0.014), (0.166, 0.0)], (x0 - 0.22, 0.02, 0), ZINC, "steel", "Z", 14)
        k.box((x0 - 0.22, 0.055, 0.160), (0.022, 0.090, 0.008), ZINC, "steel", 0.002)
        for d in (0.0, 0.03):
            k.curve([(x0 - 0.22 + d, 0.095, 0.160), (x0 - 0.20 + d, 0.18, 0.165), (x0 - 0.12 + d, 0.30, 0.10), (x0 - 0.10 + d, 0.40, 0.03)], 0.005, RUBBER, "rubber", 8)
        return end
    k.part(BEHIND)
    k.box((x0 - 0.245, 0, -0.005), (0.25, 0.200, 0.225), ALU, "cast", 0.035)
    for x in np.linspace(x0 - 0.15, x0 - 0.35, 6):
        k.box((x, 0, -0.005), (0.008, 0.212, 0.236), ALU, "cast", 0.004)
    k.box((x0 - 0.245, 0, -0.125), (0.21, 0.165, 0.020), BLACK, "cast", 0.006)
    k.part(BEHIND)
    k.lathe([(x0 - 0.365, 0.098), (x0 - 0.385, 0.094), (x0 - 0.52, 0.056), (x0 - 0.575, 0.050), (x0 - 0.58, 0.0)], (0, 0, 0), ALU, "cast", "X", 30)
    for a in np.arange(8) * TAU / 8:
        k.bolt((x0 - 0.385, math.cos(a) * 0.086, math.sin(a) * 0.086), (-1, 0, 0), 0.006, 0.007)
    k.part(DOWN)
    k.lathe([(0.105, 0.030), (0.135, 0.026), (0.140, 0.0)], (x0 - 0.30, 0, 0), BLACK, "cast", "Z", 18)
    k.tube([(x0 - 0.30, 0, 0.13), (x0 - 0.33, 0, 0.30)], [0.009, 0.007], ZINC, "steel", 10)
    k.dome((x0 - 0.332, 0, 0.305), (0.022, 0.022, 0.026), RUBBER, "rubber", 14, 5)
    return x0 - 0.58


def joint(k: Mech, a, b, r: float) -> None:
    """A universal joint between two shafts: two forks and their cross."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = (b - a) / np.linalg.norm(b - a)
    m = (a + b) / 2
    up, out = np.array([0, 0, 1.0]), np.array([0, 1.0, 0])
    for p, w, s in ((a, up, 1), (b, out, -1)):
        k.tube([p, p + t * s * 0.012], r * 1.25, IRON, "steel", 20)
        for q in (-1, 1):
            k.box(m + w * q * r * 0.92 - t * s * 0.010, (0.05, 0.030 if w is up else 0.012, 0.012 if w is up else 0.030), IRON, "steel", 0.004)
        k.tube([m - w * r, m + w * r], 0.010, ZINC, "steel", 12)


def propeller(k: Mech, x0: float, z0: float, x1: float, z1: float, r: float = 0.036) -> None:
    """The long shaft to the driven axle, with its joints; a middle bearing when it is long."""
    a, b = np.array([x0, 0, z0]), np.array([x1, 0, z1])
    at = lambda q: a + (b - a) * q
    long = np.linalg.norm(b - a)
    cuts = [0.0, 0.5, 1.0] if long > 2.2 else [0.0, 1.0]
    j = 0.035 / long
    for i, (p, q) in enumerate(zip(cuts, cuts[1:])):
        k.part(BELOW, runs="x")
        joint(k, at(p + j * (0.2 if i == 0 else 1.0)), at(p + 3 * j), r * 1.05)
        k.tube([at(p + 3 * j), at(p + 4.2 * j), at(p + 4.4 * j), at(q - 3 * j), at(q - 2.8 * j), at(q - 2 * j)], [r * 0.8, r * 0.8, r, r, r * 0.8, r * 0.8], COAT, "steel", 22)
        k.tube([at(p + 5 * j), at(p + 5.3 * j)], r + 0.001, YELLOW, "paint", 22)
    joint(k, at(1 - 2 * j), at(1 - 0.2 * j), r * 1.05)
    if len(cuts) > 2:
        k.part(BELOW)
        m = at(0.5)
        k.across(circle(m[1], m[2], 0.072, 28), m[0], 0.040, BLACK, "cast", [circle(m[1], m[2], 0.042, 24)])
        k.box(m + (0, 0, 0.082), (0.05, 0.24, 0.018), BLACK, "cast", 0.004)


# -- brakes and wheels' ends ----------------------------------------------------------------------------------------------
def brake(k: Mech, x: float, y: float, z: float, r: float, caliper: str = RED, front: bool = True, studs: int = 5) -> None:
    """On the -Y side (y < 0, its outer face): hub, vented disc with its bell, caliper, hose."""
    k.part(SIDE)
    k.lathe([(y + 0.105, 0.030), (y + 0.10, 0.050), (y + 0.045, 0.052), (y + 0.020, 0.066), (y - 0.004, 0.066), (y - 0.004, 0.034), (y - 0.022, 0.032), (y - 0.022, 0.0)], (x, 0, z), IRON, "steel", "Y", 28)
    k.part(SIDE)  # two faces, and the vanes between them
    thick = 0.026 if front else 0.014
    y0 = y + 0.040
    bell = r * 0.56
    for a, b in ((y0 - thick / 2, 0.006), (y0 + thick / 2 - 0.006, 0.006)):
        k.lathe([(a, bell - 0.004), (a, r), (a + b, r), (a + b, bell - 0.004)], (x, 0, z), "#b4b8bc", "chrome", "Y", 56)
    if front:
        for a in np.arange(36) * TAU / 36:
            c, s = math.cos(a), math.sin(a)
            k.box((x + c * (r + bell) / 2, y0, z + s * (r + bell) / 2), (r - bell, thick - 0.012, 0.004), IRON, "cast", 0.0, ("Y", -math.degrees(a)))
        holes = [(x + math.cos(a + i * 0.16) * (bell + (r - bell) * (0.28 + 0.22 * i)), z + math.sin(a + i * 0.16) * (bell + (r - bell) * (0.28 + 0.22 * i))) for a in np.arange(12) * TAU / 12 for i in range(3)]
        for hx, hz in holes:
            k.lathe([(y0 - thick / 2 - 0.0004, 0.0042), (y0 - thick / 2 - 0.0005, 0.0)], (hx, 0, hz), "#2a2c2f", "plain", "Y", 8)
    k.lathe([(y0 + 0.004, bell), (y - 0.002, bell), (y - 0.008, bell - 0.008), (y - 0.008, 0.036)], (x, 0, z), STEEL, "steel", "Y", 40)
    k.part(SIDE_SCREW)
    for a in np.arange(studs) * TAU / studs + 0.6:
        k.tube([(x + math.cos(a) * bell * 0.62, y - 0.006, z + math.sin(a) * bell * 0.62), (x + math.cos(a) * bell * 0.62, y - 0.034, z + math.sin(a) * bell * 0.62)], 0.0065, ZINC, "chrome", 8)
    k.part(SIDE)  # the caliper, astride the disc
    a0 = math.radians(158 if front else 22)
    c, s = math.cos(a0), math.sin(a0)
    m = np.array([x + c * r * 0.86, 0, z + s * r * 0.86])
    turn = ("Y", -math.degrees(a0))
    long = r * 0.92 if front else r * 0.66
    for yy, w in ((y0 - thick / 2 - 0.024, 0.030), (y0 + thick / 2 + 0.026, 0.036)):
        k.box(m + (0, yy, 0), (r * 0.34, w, long), caliper, "paint", 0.012, turn)
    k.box(m + (c * r * 0.20, y0, s * r * 0.20), (r * 0.09, thick + 0.090, long * 0.86), caliper, "paint", 0.010, turn)
    for q in (-0.26, 0.26):
        t = np.array([-s, 0, c]) * long * q
        k.lathe([(y0 - thick / 2 - 0.036, r * 0.12), (y0 - thick / 2 - 0.044, r * 0.11), (y0 - thick / 2 - 0.045, 0.0)], m + t, caliper, "paint", "Y", 18)
        k.bar(m + t * 1.7 + (c * r * 0.16, y0 + 0.02, s * r * 0.16), m + t * 1.7 + (c * r * 0.16, y0 + 0.062, s * r * 0.16), 0.008, ZINC, "steel", 8)
    k.bolt(m + (0, y0 - thick / 2 - 0.045, 0), (0, -1, 0), 0.006, 0.006, BRASS)
    k.part(SIDE)  # its hose
    q = m + (0.0, y0 + 0.055, 0)
    k.curve([q, q + (0.0, 0.05, 0.03), q + (0.02 * -c, 0.09, 0.10), q + (0.0, 0.13, 0.16)], 0.0055, RUBBER, "rubber", 8)
    k.bar(q + (0, 0.13, 0.155), q + (0, 0.13, 0.180), 0.008, BRASS, "steel", 6)


def strut(k: Mech, foot, head, spring: float = 0.062, color: str = RED, tube: str = YELLOW) -> None:
    """A damper with its spring round it and the mount that holds the body."""
    a, b = np.asarray(foot, float), np.asarray(head, float)
    t = (b - a) / np.linalg.norm(b - a)
    long = np.linalg.norm(b - a)
    k.part(SIDE)
    k.tube([a, a + t * 0.02, a + t * 0.021, a + t * long * 0.55], [0.022, 0.022, 0.026, 0.026], tube, "paint", 20)
    k.tube([a + t * long * 0.55, a + t * (long - 0.01)], 0.010, ZINC, "chrome", 14)
    k.tube([a + t * long * 0.36, a + t * (long * 0.36 + 0.008)], [spring + 0.016, spring + 0.020], BLACK, "steel", 28)
    k.part(DOWN)
    k.coil(a + t * (long * 0.36 + 0.006), b - t * 0.030, spring, 0.0068, max(4.5, long * 13), color)
    k.part(DOWN)
    k.tube([b - t * 0.032, b - t * 0.020, b - t * 0.018, b, b + t * 0.012], [spring + 0.018, spring + 0.018, spring * 0.9, spring * 0.8, spring * 0.45], BLACK, "rubber", 28)
    k.tube([b + t * 0.01, b + t * 0.03], 0.007, ZINC, "steel", 8)
    for g in np.arange(3) * TAU / 3:
        u = np.cross(t, (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(t, u)
        o = b + (u * math.cos(g) + w * math.sin(g)) * spring * 0.72
        k.tube([o - t * 0.01, o + t * 0.022], 0.005, ZINC, "steel", 6)


# -- axles ----------------------------------------------------------------------------------------------------------------
def front_axle(k: Mech, c: dict) -> None:
    """Struts, wishbones, steering, brakes and drive shafts of a car whose front wheels steer."""
    x, r, y = c["xf"], c["r"], c["half"] - 0.075  # `y`: the outer face of the hub
    inner, low = c.get("arm", 0.36), r - 0.075
    top = np.array([x - 0.035, -c["tower"][0], c["tower"][1]])
    k.part(BELOW)  # the steering rack
    xr, zr = x - 0.155, r + 0.02
    k.bar((xr, -0.30, zr), (xr, 0.30, zr), 0.024, ALU, "cast", 18)
    k.box((xr, 0.22, zr + 0.03), (0.07, 0.09, 0.08), ALU, "cast", 0.012)
    for s in (-1, 1):
        k.box((xr, s * 0.20, zr - 0.02), (0.055, 0.04, 0.05), RUBBER, "rubber", 0.008)
    k.part(DOWN)
    k.bar((xr, 0.24, zr + 0.06), (xr - 0.16, 0.30, zr + 0.22), 0.010, ZINC, "steel", 10)
    k.bar((xr - 0.17, 0.302, zr + 0.23), (xr - 0.45, 0.36, zr + 0.43), 0.013, SATIN, "steel", 12)

    def one():
        k.part(SIDE)  # the wishbone, pressed out of aluminium
        ball = np.array([x + 0.005, -(y - 0.075), low])
        a, b = np.array([x + 0.03, -inner, low + 0.015]), np.array([x - 0.26, -inner, low + 0.015])
        loop = np.array([(ball[0] - 0.035, ball[1] - 0.030), (ball[0] + 0.035, ball[1] - 0.030), (ball[0] + 0.040, ball[1] + 0.06), (a[0] + 0.03, a[1]), (a[0] - 0.03, a[1]), (a[0] - 0.055, a[1] - 0.085), (b[0] + 0.10, b[1] - 0.075), (b[0] + 0.03, b[1]), (b[0] - 0.03, b[1]), (b[0] - 0.015, b[1] - 0.10), (ball[0] - 0.055, ball[1] + 0.05)])
        k.flat(loop if (loop[:, 0] * np.roll(loop[:, 1], -1) - np.roll(loop[:, 0], -1) * loop[:, 1]).sum() > 0 else loop[::-1], low + 0.008, 0.024, c.get("arms", ALU), "steel", (), 0.005)
        for p in (a, b):
            k.bar(p - (0.026, 0, 0), p + (0.026, 0, 0), 0.027, c.get("arms", ALU), "steel", 18)
            k.bar(p - (0.030, 0, 0), p + (0.030, 0, 0), 0.018, RUBBER, "rubber", 14)
            k.bolt(p + (0.030, 0, 0), (1, 0, 0), 0.009, 0.010)
        k.tube([ball - (0, 0, 0.012), ball + (0, 0, 0.03), ball + (0, 0, 0.055)], [0.022, 0.024, 0.010], RUBBER, "rubber", 16)
        k.part(SIDE)  # the upright
        k.tube([ball + (0, 0, 0.04), (x, -(y - 0.075), r - 0.02), (x, -(y - 0.080), r + 0.06), (x - 0.012, -(y - 0.105), r + 0.135)], [0.020, 0.044, 0.036, 0.026], IRON, "cast", 16)
        k.lathe([(-(y - 0.115), 0.050), (-(y - 0.050), 0.054), (-(y - 0.045), 0.040)], (x, 0, r), IRON, "cast", "Y", 24)
        k.tube([(x - 0.02, -(y - 0.080), r - 0.01), (xr + 0.015, -(y - 0.085), zr - 0.01)], [0.020, 0.013], IRON, "cast", 12)
        strut(k, (x - 0.014, -(y - 0.110), r + 0.075), top, c.get("spring", 0.060), c.get("springs", RED), c.get("damper", YELLOW))
        k.part(SIDE)  # the tie rod under its gaiter
        k.bellows((xr, -0.30, zr), (xr, -0.42, zr), 0.034, 0.020, 7)
        k.bar((xr, -0.40, zr), (xr, -(y - 0.085), zr - 0.005), 0.008, ZINC, "steel", 10)
        k.dome((xr + 0.004, -(y - 0.085), zr - 0.004), (0.016, 0.016, 0.02), BLACK, "steel", 12, 5)
        if c.get("driven", True):
            k.part(SIDE, runs="y")  # the drive shaft and its two gaiters
            yi = c.get("stub", 0.17)
            k.bar((c["xd"], -yi, c["zd"]), (c["xd"], -(yi + 0.06), c["zd"]), 0.046, IRON, "steel", 20)
            u, w = np.array([c["xd"], -(yi + 0.06), c["zd"]]), np.array([x, -(y - 0.115), r])
            at = lambda q: u + (w - u) * q
            long = np.linalg.norm(w - u)
            k.bellows(at(0), at(min(0.35, 0.10 / long)), 0.046, 0.022)
            k.tube([at(min(0.35, 0.10 / long)), at(1 - min(0.35, 0.10 / long))], 0.0135, IRON, "steel", 14)
            k.bellows(at(1 - min(0.35, 0.10 / long)), at(1), 0.022, 0.048)
        brake(k, x, -y, r, c["disc"], c.get("caliper", RED), True)
    k.sides(one)
    k.part(BELOW)  # the anti-roll bar
    xs, zs, ye = x - 0.20, low + 0.055, y - 0.17
    k.curve([(x - 0.02, -ye, zs + 0.01), (xs + 0.06, -ye, zs), (xs, -ye + 0.07, zs - 0.005), (xs, -0.22, zs - 0.01), (xs, 0.22, zs - 0.01), (xs, ye - 0.07, zs - 0.005), (xs + 0.06, ye, zs), (x - 0.02, ye, zs + 0.01)], 0.0115, BLUE, "paint", 12, 6)
    for s in (-1, 1):
        k.link((x - 0.02, s * ye, zs + 0.01), (x - 0.025, s * (ye + 0.012), r + 0.17), 0.006, BLACK, 0.012, (0, 1, 0))


def rear_axle(k: Mech, c: dict) -> None:
    """Behind: `beam` (trailing arms and a beam that twists), `links` (three arms a side), `driven` (links, a differential and its shafts)."""
    x, r, y, how = c["xr"], c["r"], c["half"] - 0.070, c["rear"]
    if how == "beam":
        k.part(BELOW)
        k.beam([(x + 0.13, -(y - 0.13), r - 0.045), (x + 0.13, (y - 0.13), r - 0.045)], 0.085, 0.060, SATIN, "paint")
        k.bar((x + 0.10, -(y - 0.14), r - 0.050), (x + 0.10, y - 0.14, r - 0.050), 0.011, BLUE, "paint", 12)
    else:
        k.part(BELOW)  # a cradle
        for s in (-1, 1):
            k.beam([(x + 0.30, s * 0.36, r + 0.02), (x + 0.12, s * 0.30, r + 0.03), (x - 0.12, s * 0.30, r + 0.03), (x - 0.24, s * 0.36, r + 0.04)], 0.055, 0.060, SATIN, "paint")
        for d in (0.12, -0.13):
            k.beam([(x + d, -0.30, r + 0.03), (x + d, 0.30, r + 0.03)], 0.060, 0.055, SATIN, "paint")
    if how == "driven":
        k.part(BELOW)
        k.dome((x, 0, r - 0.01), (0.085, 0.10, 0.13), ALU, "cast", 24, 8, (1, 0, 0))
        k.dome((x, 0, r - 0.01), (0.085, 0.10, 0.09), ALU, "cast", 24, 7, (-1, 0, 0))
        for a in np.linspace(-0.09, 0.09, 6):
            k.box((x - 0.02, a, r - 0.01), (0.15, 0.006, 0.17), ALU, "cast", 0.004)
        k.bar((x + 0.11, 0, r - 0.01), (x + 0.16, 0, r - 0.01), 0.035, IRON, "steel", 18)

    def one():
        hub = np.array([x, -(y - 0.06), r])
        k.part(SIDE)
        if how == "beam":
            k.beam([(x + 0.42, -(y - 0.17), r + 0.005), (x + 0.24, -(y - 0.15), r - 0.03), (x + 0.10, -(y - 0.12), r - 0.045), (x - 0.05, -(y - 0.11), r - 0.03)], 0.055, 0.070, SATIN, "paint")
            k.bar((x + 0.42, -(y - 0.22), r + 0.005), (x + 0.42, -(y - 0.12), r + 0.005), 0.038, SATIN, "paint", 20)
            k.bar((x + 0.42, -(y - 0.226), r + 0.005), (x + 0.42, -(y - 0.114), r + 0.005), 0.026, RUBBER, "rubber", 16)
            k.flat(circle(x - 0.02, -(y - 0.20), 0.066, 28), r - 0.02, 0.008, SATIN, "paint")
        else:
            k.lathe([(-(y - 0.120), 0.050), (-(y - 0.050), 0.055), (-(y - 0.045), 0.040)], (x, 0, r), c.get("arms", ALU), "cast", "Y", 24)
            k.tube([(x, -(y - 0.085), r - 0.10), (x, -(y - 0.085), r), (x - 0.01, -(y - 0.10), r + 0.12)], [0.020, 0.040, 0.020], c.get("arms", ALU), "cast", 14)
            for d, h, to in ((0.07, -0.085, 0.13), (-0.09, -0.080, -0.13), (-0.01, 0.115, 0.02)):
                k.part(SIDE)
                k.link((x + to, -0.32, r + (0.01 if h < 0 else 0.10)), (x + d * 0.4, -(y - 0.090), r + h), 0.015, c.get("arms", ALU), 0.022)
            k.part(SIDE)  # the long arm that pulls
            k.beam([(x + 0.40, -(y - 0.16), r + 0.02), (x + 0.20, -(y - 0.13), r - 0.02), (x + 0.02, -(y - 0.10), r - 0.02)], 0.022, 0.060, SATIN, "paint")
            k.bar((x + 0.40, -(y - 0.20), r + 0.02), (x + 0.40, -(y - 0.12), r + 0.02), 0.032, RUBBER, "rubber", 18)
            k.flat(circle(x - 0.02, -(y - 0.24), 0.062, 28), r - 0.055, 0.010, SATIN, "paint")
        base = r - 0.016 if how == "beam" else r - 0.05
        ys = -(y - (0.20 if how == "beam" else 0.24))
        k.part(DOWN)
        k.coil((x - 0.02, ys, base), (x - 0.02, ys, base + 0.24), 0.052, 0.0068, 5.5, c.get("springs", RED))
        k.part(DOWN)
        k.lathe([(base + 0.232, 0.062), (base + 0.246, 0.062), (base + 0.250, 0.030), (base + 0.250, 0.0)], (x - 0.02, ys, 0), RUBBER, "rubber", "Z", 24)
        k.part(SIDE)  # the damper
        a, b = np.array([x - 0.13, -(y - 0.13), r - 0.03]), np.array([x - 0.17, -(y - 0.21), r + 0.40])
        t = b - a
        k.tube([a + t * 0.06, a + t * 0.52], 0.023, c.get("damper", YELLOW), "paint", 18)
        k.tube([a + t * 0.50, a + t * 0.74], 0.027, BLACK, "rubber", 18)
        k.tube([a + t * 0.70, a + t * 0.97], 0.008, ZINC, "chrome", 12)
        for p in (a, b):
            k.bar(p - (0, 0.020, 0), p + (0, 0.020, 0), 0.019, BLACK, "rubber", 16)
        if how == "driven":
            k.part(SIDE, runs="y")
            u, w = np.array([x, -0.13, r - 0.01]), hub + (0, 0.05, 0)
            q = (w - u) * 0.28
            k.bellows(u, u + q, 0.044, 0.020, 5)
            k.tube([u + q, w - q], 0.013, IRON, "steel", 14)
            k.bellows(w - q, w, 0.020, 0.044, 5)
        brake(k, x, -y, r, c["disc"] * 0.94, c.get("caliper", RED), False)
    k.sides(one)


def leaf_spring(k: Mech, x: float, y: float, z: float, long: float, leaves: int = 7, wide: float = 0.07) -> None:
    """Leaves in a pack, their clips, the shackle; `z`: where the pack lies on the axle."""
    k.part(BELOW)
    for i in range(leaves):
        half = long / 2 * (1 - 0.115 * i)
        q = np.linspace(-1, 1, 15) * half
        k.beam(np.column_stack([x + q, np.full(15, y), z + (q / (long / 2)) ** 2 * 0.13 - i * 0.0125]), wide, 0.010, "#5a6067", "steel")
    for s in (-1, 1):
        k.bar((x + s * long / 2, y - wide * 0.6, z + 0.135), (x + s * long / 2, y + wide * 0.6, z + 0.135), 0.022, IRON, "steel", 16)
        k.box((x + s * long * 0.27, y, z + 0.018), (0.028, wide + 0.012, 0.060), ZINC, "steel", 0.003)
        k.box((x + s * long / 2 - 0.0, y, z + 0.185), (0.05, wide + 0.02, 0.09), BLACK, "cast", 0.008)
    for s in (-1, 1):  # U bolts
        for d in (-0.055, 0.055):
            k.tube([(x + d, y + s * wide * 0.62, z - 0.16), (x + d, y + s * wide * 0.62, z + 0.03)], 0.009, ZINC, "steel", 8)
            k.bolt((x + d, y + s * wide * 0.62, z + 0.025), (0, 0, 1), 0.011, 0.012)
    k.box((x, y, z + 0.018), (0.15, wide + 0.05, 0.016), BLACK, "cast", 0.004)


def air_spring(k: Mech, x: float, y: float, z: float, high: float = 0.26, r: float = 0.13) -> None:
    """A rubber bellow between axle and frame, as under a bus."""
    k.part(DOWN)
    k.lathe([(0.0, r * 0.62), (0.05, r * 0.62), (0.055, r * 0.80), (0.085, r), (high * 0.5, r * 1.02), (high - 0.045, r), (high - 0.018, r * 0.82), (high - 0.015, r * 0.95), (high, r * 0.95), (high, 0.0)], (x, y, z), RUBBER, "rubber", "Z", 30)
    k.lathe([(high, r * 0.98), (high + 0.012, r * 0.98), (high + 0.012, 0.0)], (x, y, z), ZINC, "steel", "Z", 30)
    k.lathe([(-0.02, r * 0.70), (0.045, r * 0.66)], (x, y, z), ZINC, "steel", "Z", 26)


def solid_axle(k: Mech, x: float, r: float, y: float, driven: bool, s: float = 1.0, drop: float = 0.0) -> None:
    """The bridge of a heavy vehicle: a beam with its kingpins in front, a banjo with the differential and the half shafts behind. `y`: the face of the hub."""
    k.part(BELOW)
    if driven:
        k.tube([(x, -(y - 0.12), r), (x, -0.22 * s, r), (x, -0.14 * s, r), (x, 0.14 * s, r), (x, 0.22 * s, r), (x, y - 0.12, r)], [0.055 * s, 0.060 * s, 0.11 * s, 0.11 * s, 0.060 * s, 0.055 * s], IRON, "cast", 20)
        k.dome((x - 0.03 * s, 0, r), (0.165 * s, 0.165 * s, 0.13 * s), IRON, "cast", 28, 8, (-1, 0, 0))
        for a in np.arange(12) * TAU / 12:
            k.bolt((x - 0.045 * s, math.cos(a) * 0.148 * s, r + math.sin(a) * 0.148 * s), (-1, 0, 0), 0.008 * s, 0.010)
        k.part(AHEAD)
        k.lathe([(0.0, 0.16 * s), (0.03 * s, 0.155 * s), (0.10 * s, 0.10 * s), (0.20 * s, 0.062 * s), (0.215 * s, 0.05 * s), (0.215 * s, 0.0)], (x, 0, r), ALU, "cast", "X", 28)
        for a in np.arange(8) * TAU / 8 + 0.2:
            c, q = math.cos(a), math.sin(a)
            k.tube([(x + 0.03 * s, c * 0.150 * s, r + q * 0.150 * s), (x + 0.17 * s, c * 0.070 * s, r + q * 0.070 * s)], 0.008 * s, ALU, "cast", 6)
    else:
        w = y - 0.20
        k.beam([(x, -w, r), (x, -w * 0.80, r - 0.02 - drop), (x, -w * 0.45, r - 0.05 - drop), (x, w * 0.45, r - 0.05 - drop), (x, w * 0.80, r - 0.02 - drop), (x, w, r)], 0.07 * s, 0.085 * s, SATIN, "cast")
        for d in (-1, 1):
            k.beam([(x, -w * 0.45, r - 0.05 - drop + d * 0.045 * s), (x, w * 0.45, r - 0.05 - drop + d * 0.045 * s)], 0.10 * s, 0.014, SATIN, "cast")
        k.part(BELOW)  # track rod
        k.bar((x - 0.20, -w * 0.98, r - 0.06), (x - 0.20, w * 0.98, r - 0.06), 0.016, ZINC, "steel", 12)
        for q in (-1, 1):
            k.box((x - 0.10, q * w * 0.98, r - 0.05), (0.22, 0.045, 0.035), IRON, "cast", 0.008)
            k.bar((x, q * w, r - 0.12 * s), (x, q * w, r + 0.12 * s), 0.030 * s, IRON, "cast", 16)
            k.bar((x, q * w, r + 0.12 * s), (x, q * w, r + 0.135 * s), 0.022 * s, BRASS, "steel", 14)


def heavy_brake(k: Mech, x: float, y: float, r: float, big: float, caliper: str = "#3c4249") -> None:
    """Disc, caliper and air chamber of a heavy wheel, on the -Y side; `y` < 0: the face of the hub."""
    brake(k, x, y, r, big, caliper, True, 10)
    k.part(SIDE)
    k.lathe([(0.0, 0.0), (0.0, 0.062), (0.045, 0.078), (0.05, 0.078), (0.095, 0.060), (0.095, 0.0)], (x - 0.10, y + 0.14, r + big * 0.52), BLACK, "steel", "Y", 24)
    k.lathe([(0.043, 0.081), (0.052, 0.081)], (x - 0.10, y + 0.14, r + big * 0.52), ZINC, "steel", "Y", 24)
    k.curve([(x - 0.10, y + 0.235, r + big * 0.52), (x - 0.10, y + 0.30, r + big * 0.55), (x - 0.10, y + 0.38, r + big * 0.80), (x - 0.10, y + 0.42, r + big * 1.1)], 0.008, BLUE, "rubber", 8)


# -- frame, cooling, exhaust ----------------------------------------------------------------------------------------------
def stands(k: Mech, spots) -> None:
    """The yellow stands the work rests on until it has wheels."""
    for x, y, z in spots:
        k.part(STAND)
        for a in (45, 135, 225, 315):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            k.beam([(x + c * 0.115, y + s * 0.115, 0.004), (x + c * 0.030, y + s * 0.030, z * 0.72)], 0.030, 0.008, YELLOW, "paint")
        for h, w in ((0.02, 0.17), (z * 0.40, 0.108)):
            for q in range(4):
                c, s = math.cos(q * TAU / 4), math.sin(q * TAU / 4)
                k.box((x + c * w / 2, y + s * w / 2, h), (0.006 if q % 2 == 0 else w, w if q % 2 == 0 else 0.006, 0.022), YELLOW, "paint", 0.001)
        k.box((x, y, z * 0.74), (0.062, 0.062, 0.030), YELLOW, "paint", 0.004)
        k.box((x, y, z * 0.84), (0.026, 0.026, z * 0.26), ZINC, "steel", 0.003)
        k.box((x, y, z - 0.008), (0.10, 0.046, 0.016), ZINC, "steel", 0.004)


def radiator(k: Mech, x: float, z0: float, z1: float, wide: float, fans: int = 2, to=None, blades: bool = True) -> None:
    """Core, tanks, electric fans; `to`: the places of the engine its hoses go to."""
    k.part(DOWN)
    m, h = (z0 + z1) / 2, z1 - z0
    k.box((x, 0, m), (0.032, wide - 0.08, h), "#3b4046", "plain", 0.0)
    for z in np.arange(z0 + 0.012, z1, 0.014):
        k.box((x, 0, z), (0.038, wide - 0.08, 0.004), "#a9aeb3", "steel", 0.0)
    for s in (-1, 1):
        k.box((x, s * (wide / 2 - 0.02), m), (0.055, 0.045, h + 0.02), BLACK, "plain", 0.012)
    k.part(BEHIND)
    k.box((x - 0.035, 0, z1 - 0.006), (0.03, wide - 0.09, 0.012), BLACK, "plain", 0.003)
    k.box((x - 0.035, 0, z0 + 0.006), (0.03, wide - 0.09, 0.012), BLACK, "plain", 0.003)
    for i in range(fans if blades else 0):
        y = 0.0 if fans == 1 else (i - (fans - 1) / 2) * wide * 0.44
        R = min(h * 0.46, wide * 0.21 if fans > 1 else wide * 0.4)
        k.across(circle(y, m, R + 0.012, 36), x - 0.042, 0.030, BLACK, "plain", [circle(y, m, R, 36)])
        for a in np.arange(3) * TAU / 3:
            k.bar((x - 0.055, y, m), (x - 0.055, y + math.cos(a) * R, m + math.sin(a) * R), 0.004, BLACK, "plain", 6)
        k.part(BEHIND, runs="x")
        k.lathe([(-0.062, 0.0), (-0.060, 0.030), (-0.030, 0.032)], (x, y, m), BLACK, "plain", "X", 18)
        for a in np.arange(7) * TAU / 7:
            c, s = math.cos(a), math.sin(a)
            q = [(-0.048, 0.028, -0.014), (-0.036, 0.028, 0.014), (-0.034, R * 0.94, 0.038), (-0.052, R * 0.94, 0.002)]
            v = [(x + e, y + u * c - w * s, m + u * s + w * c) for e, u, w in q]
            k.add(np.array(v + [(e - 0.002, f, g) for e, f, g in v]), [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "#3a3d42", "plain")
    if to is not None:
        for s, z, p in ((-1, z1 - 0.05, to[0]), (1, z0 + 0.05, to[1])):
            k.part(DOWN)
            a = np.array([x - 0.03, s * (wide / 2 - 0.03), z])
            p = np.asarray(p, float)
            k.curve([a, a - (0.07, 0, 0), (a * 0.45 + p * 0.55) + (0, 0, 0.02), p + (0.02, 0, 0.01), p], 0.019, RUBBER, "rubber", 14)
            k.clamp(a - (0.028, 0, 0), a - (0.040, 0, 0), 0.0215)


def silencer(k: Mech, a, b, r: float, flat: float = 0.62) -> None:
    """An oval box along the pipe from `a` to `b`."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, TAU, 28, endpoint=False)
    axis = 0 if abs(b[0] - a[0]) > abs(b[1] - a[1]) else 1
    rows = []
    for q, s in ((0.0, 0.35), (0.02, 0.92), (0.05, 1.0), (0.95, 1.0), (0.98, 0.92), (1.0, 0.35)):
        c = a + (b - a) * q
        off = np.column_stack([np.zeros(28), np.cos(t) * r * s, np.sin(t) * r * flat * s])
        rows.append(c + (off if axis == 0 else off[:, [1, 0, 2]]))
    v = np.vstack(rows)
    f = [(j * 28 + i, j * 28 + (i + 1) % 28, (j + 1) * 28 + (i + 1) % 28, (j + 1) * 28 + i) for j in range(5) for i in range(28)]
    out = [q[::-1] for q in f] if (axis == 0) == ((b - a)[axis] < 0) else f
    k.add(v, out, "#aaa49a", "steel")


def exhaust(k: Mech, start, path, box, tails, r: float = 0.027) -> None:
    """From the engine: catalyser, pipe, silencer (`box`: its two ends), tail pipes."""
    p = [np.asarray(q, float) for q in path]
    k.part(BELOW)
    k.curve([start, *p[:2]], r, HOT, "steel", 16)
    t = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0])
    silencer(k, p[1], p[1] + (p[2] - p[1]) * min(0.9, 0.34 / np.linalg.norm(p[2] - p[1])), 0.066, 0.75)
    del t
    k.part(BELOW)
    k.curve([p[1] + (p[2] - p[1]) * min(0.9, 0.34 / np.linalg.norm(p[2] - p[1])), *p[2:]], r, "#aaa49a", "steel", 16)
    for q in p[2:-1]:
        k.box(q + (0, 0, 0.045), (0.03, 0.05, 0.05), RUBBER, "rubber", 0.008)
    k.part(BELOW)
    silencer(k, *box, 0.125 if r > 0.026 else 0.10)
    for a, b in tails:
        k.part(BEHIND)
        k.curve([a, (np.asarray(a, float) * 0.5 + np.asarray(b, float) * 0.5) + (0, 0, 0.01), b], r, ZINC, "chrome", 16)


def battery(k: Mech, x: float, y: float, z: float, s: float = 1.0) -> None:
    k.part(DOWN)
    k.box((x, y, z), (0.17 * s, 0.24 * s, 0.17 * s), "#24262a", "plain", 0.008)
    k.box((x, y, z + 0.090 * s), (0.172 * s, 0.242 * s, 0.018), "#33507e", "plain", 0.004)
    for d, col in ((-0.08, RED), (0.08, "#17181b")):
        k.lathe([(0.098 * s, 0.010), (0.118 * s, 0.009), (0.118 * s, 0.0)], (x - 0.05 * s, y + d * s, z), ZINC, "steel", "Z", 12)
        k.box((x - 0.05 * s, y + d * s, z + 0.112 * s), (0.036, 0.030, 0.014), col, "plain", 0.004)
        k.curve([(x - 0.05 * s, y + d * s, z + 0.112 * s), (x - 0.12 * s, y + d * s, z + 0.135 * s), (x - 0.17 * s, y + d * s * 1.2, z + 0.05 * s), (x - 0.17 * s, y + d * s * 1.3, z - 0.12 * s)], 0.007, col, "rubber", 8)


def ladder_frame(k: Mech, x0: float, x1: float, y: float, z: float, high: float, crosses, color: str = SATIN, wide: float = 0.07, kick=None) -> None:
    """Two rails and their rungs, riveted. `kick(x)`: how much higher the rails are there."""
    up = kick or (lambda x: 0.0)
    xs = np.linspace(x0, x1, 2 if kick is None else 25)
    for s in (-1, 1):
        k.part(BELOW)
        k.beam([(x, s * y, z + up(x)) for x in xs], wide, high, color, "paint")
        for x in np.arange(min(x0, x1) + 0.12, max(x0, x1) - 0.08, 0.24):
            k.lathe([(s * (y + wide / 2 + 0.0004), 0.015), (s * (y + wide / 2 + 0.0008), 0.0)], (x, 0, z + up(x)), "#22252a", "plain", "Y", 12)
    for x in crosses:
        k.part(BELOW)
        k.beam([(x, -y + wide / 2, z + up(x)), (x, y - wide / 2, z + up(x))], 0.075, high * 0.72, color, "paint")
        for s in (-1, 1):
            for d in (-0.05, 0.05):
                k.bolt((x + d, s * (y + wide / 2), z + up(x)), (0, s, 0), 0.007, 0.007)


def tank(k: Mech, x: float, y: float, z: float, size, color: str = BLACK, straps: bool = True) -> None:
    k.part(BELOW)
    k.box((x, y, z), size, color, "steel" if color != BLACK else "plain", 0.045)
    if straps:
        for d in (-0.28, 0.28):
            k.box((x + d * size[0], y, z), (0.030, size[1] + 0.008, size[2] + 0.008), ZINC, "steel", 0.045)
