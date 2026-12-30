"""What is under the skin of what floats and flies (bpy 5): frames, stringers, keels, ribs and spars, cut to the very shape of the finished model.

The shape is not measured again: `caught` runs the builder of the model as far as its hull or its cabin and keeps what it was given (the drawing of a
hull, the field of a fuselage, the stations of an envelope). `Hull` and `Body` answer where the skin is; all that is drawn here stays inside it.
"""

from __future__ import annotations

import math

import numpy as np
from mech_kit import ALU, BLACK, DOWN, SATIN, SIDE, ZINC, BELOW, Mech

TAU = math.tau
PRIMER, OXIDE, OAK = "#868b5c", "#8d4a35", "#a9793f"
UNDER = 0.6
smooth = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))


class _Enough(Exception):
    pass


def caught(owner, name: str, build):
    """What `build()` gives to `owner.name` the first time it calls it; the rest of the model is not built."""
    kept, real = {}, getattr(owner, name)

    def stop(*a, **kw):
        kept.update(a=a, kw=kw)
        raise _Enough

    setattr(owner, name, stop)
    try:
        build()
    except _Enough:
        pass
    finally:
        setattr(owner, name, real)
    return kept["a"], kept["kw"]


# -- boats ----------------------------------------------------------------------------------------------------------------
class Hull:
    """The outside of a boat of `build_boats.py`, and below what the sea hides of the model, a belly down to `depth`."""

    def __init__(self, builder, depth: float = 0.0, run: float = 0.2) -> None:
        from craft_kit import Craft
        (k, form), _ = caught(Craft, "hull", builder)
        self.c, self.L = form, form["L"]
        k.hull(form)
        self.edge, self.depth, self.run = k.edge, depth, run
        self.belly = depth > UNDER

    def low(self, t: float) -> float:
        """The lowest point of the hull there; the belly rises toward the stern, over the screw."""
        if not self.belly:
            return max(self.c["keel"](t), -UNDER)
        return -UNDER - (self.depth - UNDER) * float(smooth((t + 0.005) / self.run))

    def side(self, t: float, z: float) -> np.ndarray:
        """The port side at the share `t` of the length."""
        x, y = self.edge(t, max(z, -UNDER) if self.belly else z)
        if self.belly and z < -UNDER:
            low = self.low(t)
            y *= max(0.0, (z - low) / max(-UNDER - low, 1e-6)) ** (0.16 + 0.5 * float(1 - smooth(t / 0.32)) + 0.5 * float(smooth((t - 0.72) / 0.28)))
        return np.array([x, y, z])

    def at(self, x: float) -> float:
        a, b = 0.0, 1.0
        for _ in range(30):
            m = (a + b) / 2
            a, b = (m, b) if self.edge(m, 0.0)[0] < x else (a, m)
        return (a + b) / 2

    def under(self, x: float) -> float:
        """The height of the bottom at `x`, where the stern overhangs too."""
        t = np.linspace(0, 1, 400)
        low = np.array([self.low(a) for a in t])
        return float(low[np.abs(np.array([self.edge(a, z)[0] for a, z in zip(t, low)]) - x).argmin()])

    def frame(self, t: float, drop: float, inset: float, n: int = 13) -> np.ndarray:
        """From the keel up the port side, `inset` metres inside the skin."""
        z0, z1 = self.low(t), self.c["sheer"](t) - drop
        q = np.linspace(0, 1, n) ** 1.7
        p = np.array([self.side(t, z0 + (z1 - z0) * a) for a in q])
        d = np.gradient(p, axis=0)
        way = np.column_stack([np.zeros(n), -d[:, 2], d[:, 1]])
        way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
        p = p + way * inset
        p[:, 1] = np.maximum(p[:, 1], 0.0)
        return p


def skeleton(k: Mech, h: Hull, n: int, color: str, matter: str, wide: float, deep: float, drop: float, stringers=(0.45, 0.75), floors: float = 0.35, t0: float = 0.03, t1: float = 0.965, bulkheads=(), beams: bool = True, inside: float = 0.0) -> None:
    """Chapters `keel` and `frames`: the backbone, then frames from the stern to the bow, their floors, what ties them, the beams of the deck. `inside`: metres the
    backbone stays off a skin moulded in one piece; else its edge is seen, as on a real one."""
    skin = 0.016 + 0.0013 * h.L  # the model's skin is made of flat faces: a frame that follows its curve would come through
    k.begin("keel")
    t = np.linspace(0.0, 1.0, 60)
    line = np.array([(h.edge(a, h.low(a) if not h.belly else -UNDER)[0], 0, h.low(a) + deep * 0.7 + inside) for a in t])
    cut = [0.0, 0.36, 0.7, 1.0]
    for a, b in zip(cut, cut[1:]):  # three lengths, scarfed
        k.part(DOWN)
        k.strip(line[int(a * 59) : int(b * 59) + 2], (0, 1, 0), wide * 1.8, deep * 1.5, color, matter)
        k.strip(line[int(a * 59) : int(b * 59) + 2] + (0, 0, deep * 1.3), (0, 1, 0), wide * 3.0, deep * 0.35, color, matter)
    for end, s in ((1.0, 1), (0.0, -1)):  # stem and stern post
        k.part(DOWN)
        z = np.linspace(h.low(end) + deep * 0.6 + inside, h.c["sheer"](end) - 0.02, 12)
        k.strip([(h.edge(end, q)[0] - s * (deep * 0.9 + inside * 2), 0, q) for q in z], (0, 1, 0), wide * 1.8, deep * 1.5, color, matter)
    k.begin("frames")
    where = t0 + (t1 - t0) * np.linspace(0, 1, n)
    for i, a in enumerate(where):
        k.part(DOWN)
        p = h.frame(a, drop + deep * 0.6, deep * 0.62 + skin)
        whole = np.vstack([p[::-1], p[1:] * (1, -1, 1)])
        k.strip(whole, (1, 0, 0), wide, deep, color, matter)
        z0, z1 = h.low(a), h.c["sheer"](a) - drop
        top = z0 + (z1 - z0) * (0.93 if i in bulkheads else floors)
        low = p[p[:, 2] < top]
        if len(low) > 2 and low[:, 1].max() > 3 * deep:  # the floor, pierced; or a wall from side to side
            edge = np.interp(top, p[:, 2], p[:, 1])
            q = np.vstack([low[:, 1:], [(edge, top)]])
            q = np.vstack([q[1:], (q[1:] * (-1, 1))[::-1]])
            half, high = q[:, 0].max(), top - q[:, 1].min()
            holes = [] if i in bulkheads else [np.column_stack([y + np.cos(np.arange(16) * TAU / 16) * high * 0.2, top - high * 0.36 + np.sin(np.arange(16) * TAU / 16) * high * 0.2]) for y in np.arange(-3, 4) * high * 0.75 if abs(y) < half - high * 0.75]
            k.across(q, low[:, 0].mean(), wide * 0.3, color, matter, holes)
    for s in stringers:
        for side in (1, -1):
            k.part(SIDE)
            pts = [h.frame(a, drop, deep * 1.15 + skin, 21)[int(round((s ** (1 / 1.7)) * 20))] * (1, side, 1) for a in np.linspace(t0, 0.93, 40)]
            k.strip(np.array(pts)[:: side], (0, 0, 1), wide * 0.9, deep * 0.45, color, matter)
    if beams:
        for a in where[1:-2]:
            k.part(DOWN)
            x, y, z = h.frame(a, drop + deep * 0.5, deep * 0.5 + skin)[-1]
            k.beam([(x, -y, z), (x, y, z)], wide * 0.8, deep * 0.8, color, matter)


def shores(k: Mech, h: Hull, xs, floor: float, color: str, r: float, high: float = 0.4) -> None:
    """The poles that hold a hull upright until it is closed."""
    from mech_kit import STAND
    for x in xs:
        t = h.at(x)
        z = h.low(t) + (h.c["sheer"](t) - h.low(t)) * high
        for s in (1, -1):
            p = h.side(t, z)
            k.part(STAND)
            foot = np.array([p[0], s * (p[1] + 0.55 * (z - floor)), floor])
            k.tube([foot, p * (1, s, 1)], r, color, "paint", 10)
            k.box(foot + (0, 0, r * 0.4), (r * 6, r * 6, r * 0.8), color, "paint", r * 0.1)
            k.box(p * (1, s, 1), (r * 5, r * 2.0, r * 7), color, "paint", r * 0.3)


def belly(k: Mech, h: Hull, color: str, lengths: int = 7) -> None:
    """What the sea hides of a ship, plate after plate."""
    t = 1 - (1 - np.linspace(0, 1, lengths * 8 + 1)) ** 1.3
    for i in range(lengths):
        for s in (1, -1):
            k.part(SIDE)
            rows = []
            for a in t[i * 8 : i * 8 + 9]:
                lo = h.low(a)
                rows.append([h.side(a, lo + (-UNDER - lo) * q) * (1, s, 1) for q in np.linspace(0, 1, 12) ** 2.2])
            r = np.array(rows)
            m = r.shape[1]
            f = [(j * m + b, (j + 1) * m + b, (j + 1) * m + b + 1, j * m + b + 1) for j in range(len(r) - 1) for b in range(m - 1)]
            v = r.reshape(-1, 3)
            k.add(v, [q[::-1] for q in f] if s > 0 else f, color, "paint")
            k.add(v, f if s > 0 else [q[::-1] for q in f], "#6b4a40", "plain")


# -- fuselages, envelopes, wings ------------------------------------------------------------------------------------------
class Body:
    """A closed body given by its field (negative inside)."""

    def __init__(self, field, lo, hi) -> None:
        self.field, self.lo, self.hi = field, np.asarray(lo, float), np.asarray(hi, float)

    def middle(self, x: float) -> float:
        z = np.linspace(self.lo[2], self.hi[2], 400)
        inside = z[self.field(np.column_stack([np.full(400, x), np.zeros(400), z])) < 0]
        return float(inside.mean())

    def ring(self, x: float, inset: float = 0.0, n: int = 48, angles=None) -> np.ndarray:
        """The outline there as (y, z), `inset` inside the skin."""
        c = self.middle(x)
        a = np.arange(n) * TAU / n if angles is None else np.radians(np.asarray(angles, float))
        far = float(max(self.hi[1], self.hi[2] - c, c - self.lo[2])) * 1.05
        q = np.linspace(0, far, 900)
        way = np.column_stack([np.cos(a), np.sin(a)])
        p = np.stack([np.full((len(a), 900), x), way[:, :1] * q, c + way[:, 1:] * q], 2)
        inside = self.field(p.reshape(-1, 3)).reshape(len(a), 900) < 0
        r = q[899 - inside[:, ::-1].argmax(1)] - inset
        return np.column_stack([way[:, 0] * r, c + way[:, 1] * r])


def stations_body(st, power: float = 2.0) -> Body:
    st = np.asarray(st, float)
    st = st[np.argsort(st[:, 0])]

    def field(P):
        w, h, z = (np.interp(P[:, 0], st[:, 0], st[:, i]) for i in (1, 2, 3))
        return (np.abs(P[:, 1] / w) ** power + np.abs((P[:, 2] - z) / h) ** power) ** (1 / power) - 1
    return Body(field, (st[0, 0], -st[:, 1].max(), (st[:, 3] - st[:, 2]).min()), (st[-1, 0], st[:, 1].max(), (st[:, 3] + st[:, 2]).max()))


def fuselage_bones(k: Mech, b: Body, xs, inset: float, deep: float, thick: float, angles, color: str = PRIMER, r: float = 0.008, n: int = 48, matter: str = "paint", solid=()) -> None:
    """Frames one after the other, then the stringers that tie them. `solid`: numbers of the frames that are walls."""
    for i, x in enumerate(xs):
        k.part(DOWN)
        o = b.ring(x, inset, n)
        hole = b.ring(x, inset + deep, n)
        k.across(o, x, thick, color, matter, [] if i in solid else [hole])
        if i in solid:
            c = o.mean(0)
            for f in (0.45, 0.75):
                k.tube(np.column_stack([np.full(n + 1, x + thick), c + (np.vstack([o, o[:1]]) - c) * f]), thick * 0.6, color, matter, 6, caps=False)
    fine = np.linspace(min(xs), max(xs), 36)
    rows = np.array([b.ring(x, inset + r * 1.1, angles=angles) for x in fine])
    for j in range(len(angles)):
        k.part(SIDE)
        k.tube(np.column_stack([fine, rows[:, j]]), r, color, matter, 6)


def _section(secs, u: float) -> np.ndarray:
    """The wing at the share `u` of its span: (x of the leading edge, y, z, chord, thickness)."""
    s = np.asarray(secs, float)
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s[:, 1:3], axis=0), axis=1))])
    return np.array([np.interp(u * long[-1], long, s[:, i]) for i in range(5)])


def wing_bones(k: Mech, secs, ribs: int, color: str = PRIMER, upright: bool = False, thick: float = 0.012, spars=(0.24, 0.66), u0: float = 0.03, u1: float = 0.97, matter: str = "paint", keep: float = 0.94) -> None:
    """Spars first, then the ribs, pierced; `upright`: a fin."""
    from craft_kit import Craft

    def outline(u, grow=keep):
        x, y, z, c, t = _section(secs, u)
        a = Craft.airfoil(c, t, camber=0 if upright else 0.02)
        m = np.array([c * 0.47, (a[:, 1].max() + a[:, 1].min()) / 2])
        return (a - m) * grow + m, np.array([x, y, z]), c, t

    def spot(u, share, up):
        a, o, c, _ = outline(u)
        half = len(a) // 2 + 1
        hi, lo = np.interp(share * c, a[:half, 0], a[:half, 1]), np.interp(share * c, a[half:][::-1, 0], a[half:][::-1, 1])
        h = lo + (hi - lo) * up
        return o + ((-share * c, h, 0) if upright else (-share * c, 0, h))
    grid = np.linspace(u0, u1, 9)
    for s in spars:  # an I: a web and two caps
        k.part(SIDE if not upright else DOWN)
        lo, hi = np.array([spot(u, s, 0.04) for u in grid]), np.array([spot(u, s, 0.96) for u in grid])
        w = thick * 0.7
        for a in (-w / 2, w / 2):
            v = np.vstack([lo, hi]) + (a, 0, 0)
            f = [(i, i + 1, i + 10, i + 9) for i in range(8)]
            k.add(v, f if (a > 0) == (not upright) else [q[::-1] for q in f], color, matter)
        for e in (lo, hi):
            k.tube(e, thick * 0.8, ALU, "steel", 6)
    for u in np.linspace(u0, u1, ribs):
        k.part(DOWN if not upright else SIDE)
        a, o, c, t = outline(u)
        holes = []
        for q in (0.12, 0.37, 0.50, 0.80):
            d = t * c * (0.24 if q < 0.6 else 0.13)
            up = (np.interp(q * c, a[:14, 0], a[:14, 1]) + np.interp(q * c, a[14:][::-1, 0], a[14:][::-1, 1])) / 2
            g = np.arange(14) * TAU / 14
            holes.append(np.column_stack([q * c + np.cos(g) * d, up + np.sin(g) * d]))
        flip = lambda l: l * (-1, 1)
        if upright:
            k.flat(np.column_stack([o[0] - a[:, 0], o[1] + a[:, 1]]), o[2], thick, color, matter, [np.column_stack([o[0] - h[:, 0], o[1] + h[:, 1]]) for h in holes])
        else:
            k.upright(flip(a) + (o[0], o[2]), o[1], thick, color, matter, [flip(h) + (o[0], o[2]) for h in holes])
    k.part(SIDE if not upright else DOWN)  # the rod that moves the flap, and its cranks
    rod = np.array([spot(u, 0.72, 0.5) for u in grid])
    k.tube(rod, thick * 0.7, ZINC, "steel", 8)
    for i in (3, 6):
        k.box(rod[i], (thick * 7, thick * 2, thick * 2), BLACK, "steel", thick * 0.3)


def cables(k: Mech, path, r: float, color: str = ZINC, pulleys=()) -> None:
    """A control cable, its pulleys where it turns."""
    k.part(SIDE)
    k.tube(path, r, color, "steel", 6)
    for p in pulleys:
        k.lathe([(-r * 3, r * 9), (-r, r * 7), (r, r * 7), (r * 3, r * 9), (r * 3, 0.0)], p, SATIN, "steel", "Y", 16)


_ = BELOW
