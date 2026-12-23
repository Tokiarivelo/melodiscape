"""A toy's head with a person's features: skull and cheeks, eyes under real lids, button nose, lips, ears, set by a few numbers.

Head frame: z = 0 on the eyes' line, front = negative y.
"""
import numpy as np

from .. import head
from ..kit import V, bump, curve, ell, evaluate, smooth01, ssub, sun
from .stage import mix, rgb


def surf(field, x, z, y0=-420, y1=150):
    """Depth of the front surface at (x, z)."""
    y = np.arange(y0, y1, 1.0)
    d = evaluate(field, np.c_[np.full(len(y), float(x)), y, np.full(len(y), float(z))])
    i = np.flatnonzero(d < 0)
    return y[i[0]] if len(i) else y1


def poly(x, z, pts):
    """Signed distance to a closed 2D outline, negative inside."""
    a = np.array(pts, float)
    b = np.roll(a, -1, 0)
    q = np.c_[x, z]
    d, w = np.full(len(q), 1e9), np.zeros(len(q), bool)
    for p0, p1 in zip(a, b):
        e = p1 - p0
        t = np.clip((q - p0) @ e / (e @ e), 0, 1)
        d = np.minimum(d, np.linalg.norm(q - p0 - t[:, None] * e, axis=1))
        up = (p0[1] > q[:, 1]) != (p1[1] > q[:, 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            w ^= up & (q[:, 0] < (p1[0] - p0[0]) * (q[:, 1] - p0[1]) / (p1[1] - p0[1]) + p0[0])
    return np.where(w, -d, d)


def star(cx, cz, r, inner=0.42):
    a = np.pi / 2 + np.arange(10) * np.pi / 5
    k = np.where(np.arange(10) % 2, r * inner, r)
    return np.c_[cx + k * np.cos(a), cz + k * np.sin(a)]


class Toy:
    """skull/jaw/chin: (centre, radii); eye: x, a, b (half opening), r (ball); nose_z, mouth_z, mouth_w, ear: (place, scale)."""

    def __init__(self, skull, jaw, chin, eye, nose_z, mouth_z, mouth_w, ear=None, smile=9, skin=(240, 196, 168), iris=(66, 110, 150)):
        self.__dict__.update(locals())
        E = eye
        yb = surf(self.bald, E["x"], 0)
        self.ball = V(E["x"], yb + E["r"] - 5, 0)
        self.ny = surf(self.bald, 0, nose_z)
        self.my = surf(self.bald, 0, mouth_z)
        x = np.linspace(-mouth_w, mouth_w, 11)
        z = mouth_z + smile * (x / mouth_w) ** 2
        self.lip = np.c_[x, [surf(self.bald, a, b) for a, b in zip(x, z)], z]
        yaw = np.arctan2(E["x"], -(self.ball[1] - skull[0][1])) * 0.06
        self.axis = V(np.sin(yaw), -np.cos(yaw), 0)

    def bald(self, P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = sun(ell(Q, *self.skull), ell(Q, *self.jaw), 60)
        return sun(d, ell(Q, *self.chin), 45)

    def opening(self, P):
        """Distance to the lids' edge in the front view (negative in the eye)."""
        E = self.eye
        x, z = (np.abs(P[:, 0]) - E["x"]) / E["a"], P[:, 2]
        z = z - 0.10 * E["b"] * x                                                   # the outer corner is higher
        b = np.where(z > 0, E["b"] * E.get("top", 1.0), E["b"] * 0.92)
        k = (np.abs(x) ** 2.1 + np.abs(z / b) ** 2.1) ** (1 / 2.1) + 1e-6
        return (k - 1) * min(E["a"], E["b"])

    def skin_field(self, P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = self.bald(P)
        E = self.eye
        s = E["a"] / 40
        n, m = self.ny, self.nose_z
        d = ssub(d, ell(Q, (E["x"] - 6, self.ball[1] - E["r"] - 12, 4), (E["a"] * 1.15, 17, E["b"] * 1.1)), 26)   # socket
        d = sun(d, np.linalg.norm(Q - self.ball, axis=1) - E["r"] - 4.5, 12)
        o = self.opening(P)
        r = np.linalg.norm(Q - self.ball, axis=1) - E["r"] - 4.5
        front = Q[:, 1] < self.ball[1]
        d = d + front * 1.8 * bump(o - 9 * s, 2.4) * smooth01(Q[:, 2] / 14) * bump(r, 9)          # upper crease
        d = ssub(d, np.maximum(o, Q[:, 1] - self.ball[1] + E["r"] * 0.35), 3)
        d = sun(d, curve(Q, [(0, n + 7, m + 46, 7), (0, n + 1, m + 22, 9), (0, n - 5, m + 3, 13)], 10), 20)       # bridge, tip
        d = sun(d, ell(Q, (0, n - 6, m), (14, 13, 11.5)), 8)
        d = sun(d, ell(Q, (13, n + 1, m - 4), (9, 10, 8)), 7)
        d = ssub(d, ell(Q, (7, n - 5, m - 12), (4.4, 6, 3.4)), 3)
        up, lo = self.lips()
        near = (np.abs(P[:, 0]) < self.mouth_w + 25) & (np.abs(P[:, 2] - self.mouth_z) < 40) & (P[:, 1] < 0)
        if near.any():
            L = P[near]
            d[near] = sun(d[near], sun(curve(L, up, 18), curve(L, lo, 18), 1.0), 7)
            e = L.copy()
            e[:, 0] = np.abs(e[:, 0])
            c = self.lip[-1] + [3, 0, 1]
            d[near] = ssub(d[near], ell(e, tuple(c), (3.5, 5, 3.5)), 7)                                       # the corners sink
        if self.ear is not None:
            at, k = self.ear
            q = (Q - V(*at)) / k + [122, 116, -26]
            near = (np.abs(q[:, 0] - 135) < 60) & (np.abs(q[:, 1] - 140) < 75) & (np.abs(q[:, 2] + 26) < 80)
            if near.any():
                d[near] = sun(d[near], head.ear(q[near]) * k, 9)
        return d

    def lips(self):
        t = 1 - np.abs(np.linspace(-1, 1, 11)) ** 2
        s = self.mouth_w / 45
        bow = 1 - 0.35 * bump(np.linspace(-1, 1, 11), 0.16)
        up = np.c_[self.lip + np.c_[0 * t, 1.5 - 1.0 * t, 4.2 * s * t * bow], 1.4 + 4.4 * s * t * bow]
        lo = np.c_[self.lip + np.c_[0 * t, 2.0 - 0.6 * t, -5.2 * s * t], 1.2 + 5.6 * s * t]
        return up, lo

    def colour(self, P, N):
        from ..kit import noise
        c = np.repeat(rgb(*self.skin)[None], len(P), 0) * (1 + 0.03 * noise(P, 60, 3))[:, None]
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        E = self.eye
        ck = V(E["x"] * 1.12, 0, (self.nose_z + self.mouth_z) / 2 + 4)
        red = 0.8 * bump(np.hypot(Q[:, 0] - ck[0], Q[:, 2] - ck[2]), 44) * (P[:, 1] < 0) + 0.45 * bump(np.linalg.norm(Q - [0, self.ny - 12, self.nose_z], axis=1), 16)
        if self.ear is not None:
            red = red + 0.6 * bump(np.linalg.norm(Q - V(*self.ear[0]) - [14, 24, 0], axis=1), 34)
        c = c * (1 + np.outer(red, [0.03, -0.26, -0.30]))
        up, lo = self.lips()
        for L, col in ((up, (196, 104, 96)), (lo, (214, 122, 112))):
            d = curve(P, L, 18)
            mix(c, 0.8 * smooth01((3.4 - d) / 3.0) * (np.abs(P[:, 2] - self.mouth_z) < 40) * (P[:, 1] < 0), rgb(*col))
        o = self.opening(P)
        rim = smooth01((3.2 - o) / 2.4) * (P[:, 1] < self.ball[1])
        mix(c, rim * smooth01((P[:, 2] + 6) / 8), rgb(44, 26, 22))
        mix(c, rim * (1 - smooth01((P[:, 2] + 6) / 8)) * 0.7, rgb(178, 104, 92))
        nos = bump(np.linalg.norm((Q - [7, self.ny - 4, self.nose_z - 11]) / [5, 8, 4], axis=1), 0.9)
        return np.clip(mix(c, 0.7 * nos, rgb(96, 46, 38)), 0, 1)

    def eyeball(self, P, s):
        c = self.ball * [s, 1, 1]
        d = np.linalg.norm(P - c, axis=1) - self.eye["r"]
        R = self.eye["iris"]
        a = self.axis * [s, 1, 1]
        k = R * 1.12
        h = np.sqrt(self.eye["r"] ** 2 - k ** 2)
        rr = R * 1.5
        return sun(d, np.linalg.norm(P - (c + a * (h - np.sqrt(rr ** 2 - k ** 2) + 1.5)), axis=1) - rr, 3)

    def eye_colour(self, P, s):
        c0 = self.ball * [s, 1, 1]
        a = self.axis * [s, 1, 1]
        q = P - c0
        t = q @ a
        p = q - np.outer(t, a)
        side = V(-a[1], a[0], 0)
        u, w = p @ side, p[:, 2]
        R = self.eye["iris"]
        rho, phi = np.hypot(u, w / 1.08), np.arctan2(w, u)
        c = np.repeat(rgb(244, 240, 238)[None], len(P), 0)
        mix(c, 0.5 * smooth01((rho - 1.5 * R) / R), rgb(214, 170, 160))
        mix(c, 0.35 * smooth01((w - 0.8 * R) / (0.5 * R)), rgb(120, 104, 108))                            # the lid's shade
        streak = 0.5 + 0.5 * np.sin(phi * 47 + 3 * np.sin(phi * 9)) * np.sin(phi * 19 + 1)
        base = rgb(*self.iris)
        iris = base * (0.40 + 0.35 * streak[:, None] + 1.0 * smooth01((-w + 0.1 * R) / R)[:, None])
        m = smooth01((R + 1 - rho) / 2)
        c += m[:, None] * (iris - c)
        mix(c, 0.9 * bump(rho - R + 1.5, 3.0), base * 0.10)
        mix(c, smooth01((0.55 * R - rho) / 1.6), rgb(6, 6, 8))
        mix(c, smooth01((0.24 * R - np.hypot(u + 0.36 * R, w - 0.42 * R)) / 1.4), (1.0, 1.0, 1.0))        # painted lights, as on the toy
        mix(c, 0.8 * smooth01((0.11 * R - np.hypot(u - 0.40 * R, w + 0.45 * R)) / 1.2), (1.0, 1.0, 1.0))
        c[t < 0] = rgb(244, 240, 238)
        return c
