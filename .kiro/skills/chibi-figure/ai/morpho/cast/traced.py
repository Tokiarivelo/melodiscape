"""A face traced from one drawing: every line of it (lids, lashes, crease, brows, iris, mouth) is a curve read on the drawing, enlarged under a grid, and laid
on the head through the drawing's own camera. Nothing is an ellipse typed by eye, and the two eyes are measured each on its own.

Three things a toy face lacked before: the lines are thin parts of their own, meshed finely (paint on a coarse skin has saw teeth), the brows exist, and the
head's rows (width, front, back) come from the outlines and from TripoSR's profile, not from a sum of balls.

Pictures: x right, y down, in the enlarged drawing's pixels. Head frame: z = 0 on the eyes' line, front = negative y.
"""
import json

import numpy as np

from ..kit import V, bump, ell, evaluate, grad, noise, pchip, smooth01, spline, ssub, sun
from .stage import mix, rgb
from .toy import poly


def pose(turn, roll, nod):
    """Head to figure: nod back, then lean, then turn (degrees)."""
    t, r, n = np.radians([turn, roll, nod])
    Z = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]])
    Y = np.array([[np.cos(r), 0, np.sin(r)], [0, 1, 0], [-np.sin(r), 0, np.cos(r)]])
    X = np.array([[1, 0, 0], [0, np.cos(n), -np.sin(n)], [0, np.sin(n), np.cos(n)]])
    return Z @ Y @ X


def closed(pts, n=140):
    """A smooth closed outline through points; a point given twice is a corner."""
    a = np.array(pts, float)
    cut = [i for i in range(len(a)) if np.allclose(a[i], a[(i + 1) % len(a)])]
    if not cut:
        k = len(a)
        b = np.r_[a, a, a, a[:1]]
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(b, axis=0), axis=1))]
        return pchip(t, b, np.linspace(t[k], t[2 * k], n, endpoint=False))
    a = np.roll(a, -(cut[0] + 1), 0)                                                  # starts on a corner
    runs, run = [], [a[0]]
    for p in a[1:]:
        if np.allclose(p, run[-1]):
            runs.append(run)
            run = [p]
        else:
            run.append(p)
    if len(run) > 1 or not np.allclose(run[0], a[0]):
        runs.append(run + ([a[0]] if not np.allclose(run[-1], a[0]) else []))
    m = max(8, n // len(runs))
    return np.concatenate([spline(np.array(r), m)[:-1] if len(r) > 2 else np.linspace(r[0], r[-1], m)[:-1] for r in runs if len(r) > 1])


def line(q, pts, wide):
    """Distance to a drawn stroke of half width `wide` (one number a point, or one for all), its ends round."""
    a = np.array(pts, float)
    a = spline(np.c_[a, np.broadcast_to(wide, len(a))], 40)
    d = np.full(len(q), 1e9)
    for p0, p1 in zip(a[:-1], a[1:]):
        e = p1[:2] - p0[:2]
        t = np.clip(((q - p0[:2]) @ e) / (e @ e + 1e-9), 0, 1)
        d = np.minimum(d, np.linalg.norm(q - p0[:2] - t[:, None] * e, axis=1) - p0[2] - t * (p1[2] - p0[2]))
    return d


class Rows:
    """A closed form by its rows (z, half width, front, back[, fullness of its front quarters, middle's shift]): fuller than an ellipse by `n`, its ends round, distances true to first order."""

    def __init__(self, rows, n=2.2):
        self.a, self.n = np.array([(*r, n, 0)[:6] if len(r) == 4 else r for r in sorted(rows)], float), n
        self.z = np.linspace(self.a[0, 0], self.a[-1, 0], 900)
        self.t = pchip(self.a[:, 0], self.a[:, 1:], self.z)

    def at(self, z):
        return [np.interp(z, self.z, self.t[:, i]) for i in range(5)]

    def _k(self, x, y, z):
        w, f, b, m, s = self.at(z)
        c = (f + b) / 2
        r = np.maximum((b - f) / 2, 1)
        m = np.where(y < c, m, self.n)                                                # full cheeks: the front quarters alone
        return ((np.abs(x - s) / np.maximum(w, 1)) ** m + (np.abs(y - c) / r) ** m + 1e-9) ** (1 / m)

    def __call__(self, P):
        lo, hi = self.a[0, 0] + 0.5, self.a[-1, 0] - 0.5
        x, y, z = P[:, 0], P[:, 1], np.clip(P[:, 2], lo, hi)
        k, h = self._k(x, y, z), 0.7
        g = np.sqrt(((self._k(x + h, y, z) - k) / h) ** 2 + ((self._k(x, y + h, z) - k) / h) ** 2 + ((self._k(x, y, z + np.where(z + h > hi, -h, h)) - k) / h) ** 2)
        d = (k - 1) / np.maximum(g, 1 / 220)
        over = np.abs(P[:, 2] - z)
        return np.where(over > 0, np.hypot(np.maximum(d, 0), over), d)


def relief(P, q, base, d2, high, round_=8.0, deep=3.0):
    """A thin part lying on `base` (its distance at P): the drawn outline d2 (units), `high` in its middle, falling over `round_` to its edge."""
    t = np.clip(-d2 / round_, 0, 1)
    dome = high * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    return np.maximum(np.maximum(base - dome, -base - deep), d2 * 0.8)


class Traced:
    """data: the JSON of the traced lines; rows: the bald head; to(P): head frame to the drawing's pixels (of the enlarged picture); px: its pixels a unit."""

    def __init__(self, data, rows, to, px, square=2.2, skin=(247, 205, 174)):
        self.J = json.load(open(data)) if isinstance(data, str) else data
        self.bald, self.to, self.px, self.skin = Rows(rows, square), to, px, skin
        J = self.J
        self.lid = {s: closed(J["eyes"][s]["lid"]) for s in J["eyes"]}
        self.ball = {}
        for s, e in J["eyes"].items():
            c = self.lay(np.array([(np.min(self.lid[s], 0) + np.max(self.lid[s], 0)) / 2]))[0]
            n = grad(self.bald, c[None])[0]
            self.ball[s] = (c, n, c - n * (J["ball"] + 1.5))
        self.nose = self.lay(np.array([J["nose"]], float))[0]

    def lay(self, pts, base=None):
        """Where the drawing's points land on the head: each one walks along its own sight line to the first surface."""
        base = base or self.bald
        out = []
        for p in pts:
            y = np.arange(-260, 60, 1.5)
            q = np.zeros((len(y), 3))
            q[:, 1] = y
            for _ in range(4):                                                        # the drawing's x, y at each depth
                e = np.asarray(p) - self.to(q)
                q[:, 0] += e[:, 0] / self.px
                q[:, 2] -= e[:, 1] / self.px
            i = np.flatnonzero(evaluate(base, q) < 0)
            a = q[i[0]] if len(i) else q[np.argmin(np.abs(evaluate(base, q)))]
            out.append(a)
        return np.array(out)

    def eye_of(self, P):
        return np.where(P[:, 0] < 0, "r", "l")

    def opening(self, P, q=None):
        """Distance to the lids' edge as drawn (units, negative in the eye)."""
        q = self.to(P) if q is None else q
        return np.where(P[:, 0] < 0, poly(*q.T, self.lid["r"]), poly(*q.T, self.lid["l"])) / self.px

    def smooth_skin(self, P):
        """The face with its nose and lids, before the eyes are opened: what the drawn lines lie on."""
        J, d = self.J, self.bald(P)
        for (x, z), (rx, rz), out in J.get("cheek", []):
            d = d - out * np.exp(-((np.abs(P[:, 0]) - x) / rx) ** 2 - ((P[:, 2] - z) / rz) ** 2) * smooth01((20 - P[:, 1]) / 60)
        n = self.nose
        k = J.get("nose_size", 1)
        d = sun(d, ell(P, n + [0, 0, 3], (16 * k, 17, 12.5 * k)), 12)
        if "wing" in J:                                                              # a broader nose: its two wings, a little lower and behind the tip
            d = sun(d, ell(np.c_[np.abs(P[:, 0] - n[0]), P[:, 1:]], V(J["wing"], n[1] + 5, n[2] - 5), (11, 12, 9.5)), 7)
        d = sun(d, ell(P, n + [0, 9, 22], (8, 8, 20)), 24)
        for c, nn, b in self.ball.values():
            r = np.linalg.norm(P - c, axis=1)
            near = r < 75
            if near.any():
                e = sun(d[near], np.linalg.norm(P[near] - b, axis=1) - J["ball"] - 2.6 + 0.05 * np.maximum(r[near] - 48, 0) ** 1.5, 16)
                d[near] = d[near] + (e - d[near]) * (smooth01((75 - r[near]) / J["fade"]) if "fade" in J else 1)      # a narrow jaw shows where the ball stops: let it die out
        return d

    def skin_field(self, P):
        d = self.smooth_skin(P)
        front = (P[:, 1] < -30) & (d < 25) & (d > -40)
        if front.any():
            Q = P[front]
            q = self.to(Q)
            o = self.opening(Q, q)
            e = ssub(d[front], np.maximum(o, -d[front] - 22), 2.2)
            m = self.J["mouth"]
            e = e + 1.5 * bump(line(q, m["line"], 0.5) / self.px, 2.4)
            u = (q - np.mean(np.array(m["line"], float), 0)) / self.px
            wide = np.ptp(np.array(m["line"])[:, 0]) / 2 / self.px
            fall = np.exp(-(u[:, 0] / wide / 0.75) ** 4)
            for p, _, out in self.J.get("lips", []):                                      # drawn lips: each one a soft roll inside its outline
                e = e - out * np.sqrt(np.clip(1 - (1 - np.clip(-poly(*q.T, closed(p)) / self.px / 7, 0, 1)) ** 2, 0, 1))
            e = e - fall * (2.0 * bump(u[:, 1] - 6.5, 5.5) + 1.4 * bump(u[:, 1] + 5, 4.5))                     # the lips: two soft rolls, no paint
            k = self.J.get("nostril", 1)
            for x, y in self.J["nostrils"]:
                e = e + 1.8 * k * bump(np.hypot(*(q - [x, y]).T) / self.px, 2.6 * k)
            d[front] = e
        return d

    def eyeball(self, P, s):
        """The eye follows the lids' own surface, a little under it: a ball of its own leaves a pit at the corners as soon as the head turns."""
        o = poly(*self.to(P).T, self.lid[s]) / self.px
        d = self.smooth_skin(P)
        return np.maximum(np.maximum(d + 2.4, o - 6), -d - 14)

    def eye_colour(self, P, s):
        """Everything painted on the ball, from the drawing: iris and pupil ellipses, its two tones, the lid's shade, the lights."""
        e, q = self.J["eyes"][s], self.to(P)
        o = poly(*q.T, self.lid[s]) / self.px
        c = np.repeat(rgb(*self.J["white"])[None], len(P), 0)
        top = np.min(self.lid[s][:, 1])
        mix(c, 0.55 * smooth01((o + 16) / 16) * smooth01((top + 60 - q[:, 1]) / 60), rgb(120, 104, 108))
        cx, cy, rx, ry = e["iris"]
        u, w = (q[:, 0] - cx) / rx, (q[:, 1] - cy) / ry
        rho, R = np.hypot(u, w), (rx + ry) / 2 / self.px
        I = self.J["iris"]
        t = smooth01((w + 0.75) / 1.5)[:, None]
        iris = rgb(*I["top"]) * (1 - t) + rgb(*I["low"]) * t
        phi = np.arctan2(w, u)
        iris = iris * (1 + 0.07 * (np.sin(phi * 41 + 2 * np.sin(phi * 7)) * smooth01((rho - 0.45) / 0.3))[:, None])
        soft = 0.8 / R
        m = smooth01((1 - rho) / soft / 2 + 0.5)[:, None]
        c += m * (iris - c)
        w = I.get("wide", 1.7)                                                         # a thick rim is a band, not a line
        mix(c, 0.9 * bump(np.maximum(np.abs((rho - 1) * R + w * 0.9) - w * (w > 2) * 0.5, 0), max(1.7, w * 0.5)), rgb(*I["rim"]))
        px, py, pr = e["pupil"]
        d = np.hypot(q[:, 0] - px, q[:, 1] - py) / pr
        mix(c, smooth01((1.08 - d) / I.get("soft", 0.34)), rgb(*I["pupil"]))
        for g in e["lights"]:
            mix(c, smooth01(0.5 - poly(*q.T, closed(g)) / self.px / 1.2), (0.98, 0.98, 0.98))
        return c

    def lines(self):
        """Every drawn line as (name, field, colour, box points): thin parts of their own, to be meshed at half a unit."""
        J, out = self.J, []

        def part(name, d2, high, round_, col, pts, base=None):
            base = base or self.smooth_skin

            def f(P):
                q = self.to(P)
                return relief(P, q, base(P), d2(q) / self.px, high, round_)
            out.append((name, f, col, self.lay(np.array(pts, float))))
        for s, e in J["eyes"].items():
            part("lash_" + s, lambda q, p=closed(e["lash"], 260): poly(*q.T, p), 2.6, 3.5, J["lash"], e["lash"])
            if "crease" not in e:
                continue
            part("crease_" + s, lambda q, p=e["crease"]: line(q, p, np.r_[0.4, np.full(len(p) - 2, 1.1), 0.4]), 0.5, 1.0, J["crease"], e["crease"])
        for s, p in J["brows"].items():
            part("brow_" + s, lambda q, p=closed(p, 260): poly(*q.T, p), 4.2, 7.0, J["brow"], p)
        m = J["mouth"]
        part("mouth", lambda q: line(q, m["line"], m["wide"]), 1.5, 1.8, m["colour"], m["line"], self.skin_field)
        return out

    def colour(self, P):
        c = np.repeat(rgb(*self.skin)[None], len(P), 0) * (1 + 0.012 * noise(P, 60, 3))[:, None]
        q, f = self.to(P), P[:, 1] < -20
        red = np.zeros(len(P))
        for (x, y), r, k in self.J["blush"]:
            red += k * np.exp(-((q[:, 0] - x) ** 2 + ((q[:, 1] - y) * 1.15) ** 2) / r ** 2) * f
        o = self.opening(P, q)
        c = c * (1 + np.outer(red, [-0.01, -0.30, -0.33]))
        mix(c, 0.55 * bump(o - 0.5, 1.6) * f * smooth01((q[:, 1] - min(self.lid[s][:, 1].mean() for s in self.lid)) / 20), rgb(*self.J.get("lid_edge", (196, 122, 104))))      # the lower lid's edge
        for x, y in self.J["nostrils"]:
            k = self.J.get("nostril", 1)
            mix(c, min(0.65 * k, 1) * smooth01((3.6 * k - np.hypot(*((q - [x, y]) * [1 / k ** 0.5, 1]).T) / self.px) / 2.4) * f, rgb(*self.J.get("nostril_colour", (168, 92, 74))))
        for p, col, _ in self.J.get("lips", []):
            mix(c, smooth01(0.5 - poly(*q.T, closed(p)) / self.px / 2.6) * f, rgb(*col))
        return np.clip(c, 0, 1)


__all__ = ["Rows", "Traced", "V", "closed", "line", "pose", "relief"]
