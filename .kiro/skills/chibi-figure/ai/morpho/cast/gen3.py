"""Generation 3: the hammer hero. Winged steel helmet over straight blond hair, round eyes, tunic, discs, cape, hammer.

~/.venvs/bpy/bin/python -m morpho.cast.gen3 - OUT.blend [--parts head,helmet,body,cape,hammer]     (from ai/)
Measures: the 400 x 500 source seen three times larger, axis x = 625, soles y = 1395, seen from about 20 degrees.
"""
import argparse
import functools

import numpy as np

from .. import figure
from ..kit import V, bump, cone, curve, ell, evaluate, mesh, noise, pchip, relax, sheet, smooth01, spline, ssub, sun
from .stage import Stage, box, column, disc, frame, local, mix, rgb, ridge, ring, rot, wash
from .toy import Toy, surf

AT = V(36, -8, 934)
BLOND, LEATHER, DARK, STEEL = (236, 184, 100), (122, 86, 62), (54, 58, 64), (188, 192, 198)
SKIN = (244, 198, 168)
SKULL = Toy(((0, 20, 88), (258, 248, 258)), ((0, -24, -80), (236, 200, 128)), ((0, -120, -150), (110, 60, 52)), dict(x=124, a=70, b=67, r=100, iris=52, top=0.94),
            nose_z=-80, mouth_z=-122, mouth_w=56, line=True, soft=True, flat=2.7)       # what the helmet sits on


class Drawn(Toy):
    """The face as the drawing has it, every number read on it at eight times its size and carried back through its 21 degrees:
    a wide block, flat in front, its lower corners round; eyes like discs set flush, 19 degrees apart from straight ahead."""
    BOX, POW = (V(0, 10, -20), V(255, 214, 180)), (2.3, 2.45)                    # centre, half sizes; roundness seen from above, from the front
    EYE = dict(x=128, z=5, a=69, b=63, r=170, yaw=19.0, iris=50, top=1.0)
    PUPIL = 0.76
    LOOK = {1: (15, -8, 5, 0.49, 0.48), -1: (27, 4, 0, -0.03, 0.48)}              # by side: iris off the eye's centre, pupil off the iris (u, w), main light (irises)

    def __init__(self):
        self.line, self.soft, self.skin, self.iris, self.eye = True, True, SKIN, (44, 82, 98), self.EYE
        self.nose_z, self.mouth_z, self.mouth_w, self.ear = -74, -112, 48, None
        E, a = self.EYE, np.radians(self.EYE["yaw"])
        self.axis = V(np.sin(a), -np.cos(a), 0)
        self.face = V(E["x"], surf(self.bald, E["x"], E["z"]), E["z"])           # the middle of the eye, on the skin
        self.ball = self.face - self.axis * (E["r"] + 1.0)
        self.ny = surf(self.bald, 0, self.nose_z)
        x = np.linspace(-self.mouth_w, self.mouth_w, 13)
        z = self.mouth_z + 15 * np.abs(x / self.mouth_w) ** 2.2
        self.lip = np.c_[x, [surf(self.bald, a, b) for a, b in zip(x, z)], z]

    def bald(self, P):
        (c, h), (n, m) = self.BOX, self.POW
        y = P[:, 1] + 56 * smooth01((-P[:, 2] - 80) / 100) - c[1]                 # the lower face comes forward
        z = P[:, 2] - c[2]
        up = z > 0
        k = (((np.abs(P[:, 0]) / h[0]) ** n + (np.abs(y) / h[1]) ** n) ** (m / n) + np.where(up, 0, np.abs(z) / h[2]) ** m) ** (1 / m) + 1e-9
        d = (k - 1) * np.sqrt(P[:, 0] ** 2 + y ** 2 + np.where(up, 0, z) ** 2) / k
        d = np.where(k < 0.25, -40.0, d)
        return np.maximum(d, SKULL.bald(P) + 3 - 60 * smooth01((70 - P[:, 2]) / 50))                        # inside the helmet above the rim

    def side(self, s):
        """The eye's own axes: across (to the image's right), up, out."""
        a = self.axis * [s, 1, 1]
        return V(-a[1], a[0], 0), V(0, 0, 1), a

    def opening(self, P):
        """Distance to the lids' edge, measured on the plane of the eye (negative inside)."""
        E = self.eye
        s = np.where(P[:, 0] < 0, -1.0, 1.0)
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]] - self.face
        u = (Q @ V(-self.axis[1], self.axis[0], 0)) / (E["a"] / np.cos(np.radians(E["yaw"])) * 1.03)
        z = Q[:, 2] - 0.08 * E["b"] * u
        k = (np.abs(u) ** 2.15 + np.abs(z / E["b"]) ** 2.15) ** (1 / 2.15) + 1e-6
        return (k - 1) * E["b"] + 0 * s

    def skin_field(self, P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = self.bald(P)
        o = self.opening(P)
        front = Q[:, 1] < self.face[1] + 70
        d = sun(d, np.linalg.norm(Q - self.ball, axis=1) - self.eye["r"] - 3.0 + 0.5 * np.maximum(o - 4, 0) + 400 * ~front, 26)      # flush lids
        d = ssub(d, np.maximum(o, Q[:, 1] - self.face[1] - 60), 2.5)
        n, m = self.ny, self.nose_z
        d = sun(d, ell(P, (0, n - 7, m), (15, 17, 12)), 12)                                                   # a small nose, turned up
        d = sun(d, ell(P, (0, n - 1, m + 15), (9, 9, 15)), 16)
        near = (np.abs(P[:, 0]) < self.mouth_w + 25) & (np.abs(P[:, 2] - self.mouth_z) < 45) & (P[:, 1] < 0)
        if near.any():
            d[near] = ssub(d[near], curve(P[near], self.drawn(), 24), 2.5)
        return d

    def drawn(self):
        t = np.linspace(-1, 1, 13) ** 2
        return np.c_[self.lip - [0, 0.6, 0], 1.0 - 0.3 * t + 1.0 * (t > 0.95)]

    def colour(self, P, N=None):
        f = P[:, 1] < 0
        c = np.repeat(rgb(*self.skin)[None], len(P), 0) * (1 + 0.02 * noise(P, 60, 3))[:, None]
        low = smooth01((-P[:, 2] - 70) / 55) * smooth01((P[:, 2] + 215) / 60)                               # the drawing's flush: a band over the whole lower face
        ck = np.exp(-((np.abs(P[:, 0]) - 165) / 62) ** 2 - ((P[:, 2] + 112) / 40) ** 2)
        red = f * np.clip(0.55 * low + 0.75 * ck, 0, 1) + 0.35 * bump(np.linalg.norm(P - [0, self.ny - 16, self.nose_z], axis=1), 16)
        c = c * (1 + np.outer(red, [-0.06, -0.36, -0.48]))
        d = curve(P, self.drawn(), 24)
        mix(c, 0.9 * smooth01((1.6 - d) / 1.5) * f, rgb(120, 54, 40))
        o, z = self.opening(P), P[:, 2] - self.eye["z"]
        w = 1.6 + 4.6 * smooth01((z + 8) / 34)                                                             # the lid's line: thick above, a hair below
        mix(c, (0.55 + 0.4 * smooth01((z + 10) / 30)) * smooth01((w - o) / 1.8) * f, rgb(62, 34, 34))
        mix(c, smooth01((-2.0 - o) / 1.5) * f, rgb(196, 186, 186))
        return np.clip(c, 0, 1)

    def eyeball(self, P, s):
        d = np.linalg.norm(P - self.ball * [s, 1, 1], axis=1) - self.eye["r"]
        return np.maximum(np.maximum(d, self.opening(P) - 8), P[:, 1] - self.face[1] - 45)

    def eye_colour(self, P, s):
        U, _, a = self.side(s)
        q = P - self.face * [s, 1, 1]
        gu, pu, pw, lu, lw = self.LOOK[s]
        R = self.eye["iris"]
        u, w = q @ U - gu, q[:, 2]
        rho, phi = np.hypot(u, w), np.arctan2(w, u)
        o = self.opening(P)
        c = np.repeat(rgb(240, 240, 242)[None], len(P), 0)
        mix(c, 0.75 * smooth01((o + 26) / 26) * smooth01((w + 30) / 60), rgb(120, 104, 108))                 # the lid's shadow, above and at the back
        mix(c, 0.40 * smooth01((-u - 1.05 * R) / 40), rgb(176, 166, 170))
        mix(c, 0.8 * bump(rho - R - 3, 5), rgb(252, 252, 253))
        base = rgb(*self.iris)
        streak = 0.5 + 0.5 * np.sin(phi * 47 + 3 * np.sin(phi * 9)) * np.sin(phi * 19 + 1)
        iris = base * (0.55 + 0.12 * streak[:, None] + 0.75 * smooth01((-w + 0.2 * R) / (1.1 * R))[:, None])
        m = smooth01((R + 0.8 - rho) / 1.6)
        c += m[:, None] * (iris - c)
        mix(c, 0.85 * bump(rho - R + 1.2, 2.4), base * 0.10)
        mix(c, smooth01((self.PUPIL * R - np.hypot(u - pu, w - pw)) / 1.6), rgb(5, 5, 9))
        mix(c, smooth01((0.285 * R - np.hypot(u - lu * R, w - lw * R)) / 1.4), (1.0, 1.0, 1.0))
        return c


FACE = Drawn()
EYE_BOX = 105                                                                       # half the box an eye is meshed in, round its middle
RIM = [(0, 50), (5, 58), (18, 82), (36, 98), (54, 102), (68, 84), (76, 30), (83, -60), (91, -176), (95, -186), (100, -96), (107, -10), (114, 12), (126, -10), (180, -40)]


NAPE = [(0, 6), (30, 60), (52, 130), (66, 210), (78, 270), (84, 320)]                                   # the crest behind: from the crown down to a point at the nape
NAPE_AT = ([6, 60, 130, 210, 270, 320], [0, 30, 52, 66, 78, 84])
BACK_ARCH = [(72, 30), (90, 110), (118, 176), (160, 210), (202, 196), (232, 140), (246, 60)]
ARCH = [(100, 112), (108, 176), (128, 232), (166, 268), (212, 258), (250, 214)]            # the raised double band round each brow boss
BOSS_AT = (178, 210)
BLADE = [(0, 66, 3), (20, 112, 13), (40, 158, 17), (56, 204, 13), (66, 240, 2)]                      # the V is two feather blades, pointed at the top: x, z, half width


def place(v):
    """The head on the body: broader and lower in the dome than its ball, the wings swept out (measured on the source)."""
    a = np.abs(v[:, 0])
    x = np.sign(v[:, 0]) * (1.065 * a + 0.12 * np.maximum(a - 275, 0))
    z = np.where(v[:, 2] > 40, 40 + (v[:, 2] - 40) * 1.02, v[:, 2])
    y = np.maximum(v[:, 1], 0)
    y = v[:, 1] + 0.22 * y * y / (y + 60)                                             # a deep back of the head, as TripoSR reads it from the drawing: seen from the side it was as flat as a coin
    return np.c_[x, y, z] + AT


def azimuth(P):
    return np.degrees(np.arctan2(np.abs(P[:, 0]), -(P[:, 1] - 20)))


def radial(field, az, z, r0=420):
    """Distance from the axis (x 0, y 20) to a field's surface, along an azimuth in degrees."""
    r = np.arange(r0, 20, -1.0)
    a = np.radians(az)
    d = evaluate(field, np.c_[r * np.sin(a), 20 - r * np.cos(a), np.full(len(r), float(z))])
    k = np.flatnonzero(d < 0)
    return r[k[0]] if len(k) else 20.0


def path2(x, z, pts):
    d = np.full(len(x), 1e9)
    s = spline(np.c_[np.array(pts, float), np.zeros(len(pts))], 24)[:, :2]
    for a, b in zip(s[:-1], s[1:]):
        e = b - a
        t = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / (e @ e + 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * e[0], z - a[1] - t * e[1]))
    return d


def band(d, w, h, e=2.5):
    return h * smooth01((w - d) / e + 0.5)


ROUND = 215                                                                        # the helmet's radius: turns an angle into a length along its surface


def along(P, back=False):
    """How far round the helmet from its middle line: a pattern laid out along the surface keeps its width on the sides, where one laid out seen from the front tears."""
    a = azimuth(P)
    return np.radians(180 - a if back else a) * ROUND


@functools.lru_cache(maxsize=None)
def wrapped(name):
    """An arch drawn seen from the front or the back, laid along the surface."""
    out = []
    for x, z in globals()[name]:
        back = name == "BACK_ARCH"
        a = np.arange(0, 88, 0.5)
        X = np.array([(radial(SKULL.bald, 180 - t if back else t, z) + 30) * np.sin(np.radians(t)) for t in a])
        k = np.flatnonzero(X >= x)
        out.append((np.radians(a[k[0]] if len(k) else 87) * ROUND, z))
    return tuple(out)


def rim(P):
    """Distance above the helmet's edge, square to it: the cheek plate's edges are nearly upright."""
    t = np.arange(0, 180.5, 0.5)
    h = pchip(*np.array(RIM, float).T, t)
    k = np.hypot(1, np.gradient(h, np.radians(t) * ROUND))
    from scipy.ndimage import gaussian_filter1d
    az = azimuth(P)
    return (np.interp(az, t, h) - P[:, 2]) / np.interp(az, t, gaussian_filter1d(k, 4))


def helmet(P):
    x, z = np.abs(P[:, 0]), P[:, 2]
    base = SKULL.bald(P)
    az = azimuth(P)
    e = rim(P)
    off = 9 * smooth01((60 - z) / 150) * smooth01((az - 62) / 12) * smooth01((122 - az) / 14)        # the cheek plate stands off the hair
    a = np.degrees(np.arctan2(np.maximum(z - 60, 0), x))                                              # the dome is squarer than a ball: fuller between the wing and the crown
    off = off + (18 - 10 * np.sign(P[:, 0])) * bump(a - 50, 24) * smooth01((z - 90) / 60)
    d = base - 20 - off
    near = (np.abs(d) < 60)
    h = np.zeros(len(P))
    q, zq, eq, f = x[near], z[near], e[near], smooth01((8 - P[near, 1]) / 14)
    g = band(np.abs(eq + 15), 15, 9) + band(np.abs(eq + 15), 7, 4)                                    # rolled rim, two steps
    v = path2(q, zq, [(0, 62), (30, 122), (60, 196), (66, 250), (84, 320)])
    g = np.maximum(g, f * band(v, 13, 9) + f * band(v, 5, 3))                                         # the V
    b = path2(q, zq, [p[:2] for p in BLADE])
    wide = np.interp(zq, [p[1] for p in BLADE], [p[2] for p in BLADE], left=0, right=0)
    barb = 5 * bump(((zq + 0.8 * q) % 34) - 17, 4) * (q > np.interp(zq, [p[1] for p in BLADE], [p[0] for p in BLADE])) * (zq > 120)     # barbs on the outer edge
    g = np.maximum(g, f * (14 * smooth01((wide - barb - b) / 3 + 0.5) * (1 - 0.35 * np.clip(b / (wide + 1e-6), 0, 1))) * (wide > 0))
    arch = path2(along(P[near]), zq, wrapped("ARCH"))
    g = np.maximum(g, f * band(arch, 12, 6) + f * band(np.abs(arch - 6), 3.4, 5))
    crest = f * smooth01((v - 0) / 8) * (q < np.interp(zq, [62, 122, 196, 250, 320], [0, 30, 60, 66, 84]))
    g = np.maximum(g, 5 * crest)                                                                     # the central plate
    back = 1 - f                                                                                     # behind, the front's own design carried over: crest, arches, a low band
    low = back * smooth01((az[near] - 118) / 10)                                                      # the band and its rivets stop short of the ear plates
    bk = path2(q, zq, NAPE)
    g = np.maximum(g, back * (band(bk, 12, 8) + band(bk, 5, 3)))
    g = np.maximum(g, back * 5 * (q < np.interp(zq, *NAPE_AT)) * smooth01(bk / 8))
    ba = path2(along(P[near], True), zq, wrapped("BACK_ARCH"))
    g = np.maximum(g, back * (band(ba, 11, 6) + band(np.abs(ba - 5.5), 3.2, 4)) * smooth01((-eq - 40) / 8))
    g = np.maximum(g, low * band(np.abs(eq + 52), 5, 5))
    st = np.degrees(np.arctan2(q, P[near, 1] - 20)) % 14 - 7                                         # rivets between the rim and the band
    g = np.maximum(g, low * 6 * np.sqrt(np.clip(1 - (np.hypot(st * 4.2, eq + 38) / 5.5) ** 2, 0, 1)))
    side = band(path2(P[near, 1], zq, [(20, 70), (60, 112), (110, 126)]), 8, 6) * back
    h[near] = np.maximum(g, side)
    d = d - h
    return np.maximum(np.maximum(d, 9 + off - base), e)


def helmet_colour(v, base):
    """Bright rolled edges, the sunk fields between them darker: the contrast the drawing gets from its lights."""
    x, z = np.abs(v[:, 0]), v[:, 2]
    f = smooth01((8 - v[:, 1]) / 14)
    V_ = path2(x, z, [(0, 62), (30, 122), (60, 196), (66, 250), (84, 320)])
    arch = path2(along(v), z, wrapped("ARCH"))
    e = rim(v)
    right = np.interp(x, [0, 30, 60, 66, 84], [62, 122, 196, 250, 320])
    field = f * smooth01((V_ - 15) / 8) * smooth01((arch - 10) / 8) * smooth01((-e - 34) / 8) * (z < 320)
    outside = field * (x > np.interp(z, [62, 122, 196, 250, 320], [0, 30, 60, 66, 84])) * (z - right > -400)
    c = base.copy()
    mix(c, 0.72 * outside * smooth01((300 - z) / 60), rgb(52, 44, 44))
    bk, ba = path2(x, z, NAPE), path2(along(v, True), z, wrapped("BACK_ARCH"))                                               # the same dark fields and bright edges behind
    inside = (z < np.interp(x, [72, 90, 118, 160, 202, 232, 246], [30, 110, 176, 210, 196, 140, 60], left=-999, right=-999))
    mix(c, 0.72 * (1 - f) * inside * smooth01((ba - 10) / 8) * smooth01((-e - 58) / 8), rgb(52, 44, 44))
    mix(c, 0.45 * (1 - f) * (x < np.interp(z, *NAPE_AT)) * smooth01((bk - 13) / 8) * (z < 330) * (z > 6), rgb(92, 96, 104))
    edge = f * np.maximum(bump(V_, 6), bump(arch, 5)) + bump(e + 15, 9) + (1 - f) * np.maximum(np.maximum(bump(bk, 6), bump(ba, 5)), bump(e + 52, 5) * smooth01((azimuth(v) - 118) / 10))
    return mix(c, 0.6 * np.clip(edge, 0, 1), rgb(236, 238, 242))


def helmet_parts(P):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    d = None
    for (x, z), r in ((BOSS_AT, 43),):                                                            # brow bosses
        y = BOSS[0]
        n = BOSS[1]
        c = V(x, y, z) + n * 4
        Q = Q - np.outer(np.where(P[:, 0] < 0, 24, 11), n)                                       # the squarer dome stands that much further out
        e = np.minimum(ssub(disc(Q, c, frame(n), r, 13, 4), disc(Q, c + n * 12, frame(n), r - 9, 6, 2), 2), ell(local(Q, c + n * 5, frame(n)), (0, 0, 0), (r - 11, r - 11, 15)))
        d = e
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    n = V(1, 0.02, 0)                                                                                # ear discs
    c = V(SIDE + 20, 22, 6)
    e = np.minimum(ssub(disc(Q, c, frame(n), 42, 12, 4), disc(Q, c + n * 12, frame(n), 32, 6, 2), 2), ell(local(Q, c + n * 4, frame(n)), (0, 0, 0), (29, 29, 14)))
    return np.minimum(d, e)


def _boss():
    x, z = BOSS_AT
    y = surf(SKULL.bald, *BOSS_AT)
    p = [V(x, y, z), V(x + 4, surf(SKULL.bald, x + 4, z), z), V(x, surf(SKULL.bald, x, z + 4), z + 4)]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    n = n / np.linalg.norm(n)
    n = n if n[1] < 0 else -n
    return y + n[1] * 18, n


BOSS = _boss()
SIDE = radial(SKULL.bald, 90, -6) + 8


HORN = [(268, 10, 154, 52), (296, 14, 178, 64), (315, 18, 221, 64), (331, 16, 264, 54), (346, 6, 301, 39), (353, -8, 330, 27), (353, -20, 353, 18), (349, -22, 377, 12), (343, -24, 397, 2)]      # one line that fits both wings of the drawing (solved through its camera)


WING_THIN = 1.1                                                                    # nearly as deep as wide: TripoSR's own guess from the drawing; at 1.55 the profile showed a spike
HORN_LINE = spline([(a, b * WING_THIN, z, r) for a, b, z, r in HORN], 64)


def wing(P):
    """A swept feather wing, one smooth crescent: shallow barbs lie along it, only a few part at the outer edge."""
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    c = HORN_LINE
    f = Q * [1, WING_THIN, 1]
    k = np.argmin(((f[:, None, [0, 2]] - c[None, :, [0, 2]]) ** 2).sum(2), 1) if len(Q) else np.zeros(0, int)
    d = curve(f, [(a, b * WING_THIN, z, r) for a, b, z, r in HORN], 40)
    t = c[np.minimum(k + 1, len(c) - 1), :3] - c[np.maximum(k - 1, 0), :3]
    t = t / (np.linalg.norm(t, axis=1, keepdims=True) + 1e-9)
    n = np.stack([t[:, 2], 0 * t[:, 0], -t[:, 0]], 1)                              # across the wing: + on its outer side
    u = ((f - c[k, :3] * 1.0) * n).sum(1) / np.maximum(c[k, 3], 6)
    e = c[np.minimum(k + 1, len(c) - 1), :3] - c[np.maximum(k - 1, 0), :3]
    k = k + np.clip(((f - c[k, :3])[:, [0, 2]] * e[:, [0, 2]]).sum(1) * 2 / ((e[:, [0, 2]] ** 2).sum(1) + 1e-9), -0.6, 0.6)      # between two points of the line: whole steps chop the barbs
    w = k + 9 * np.abs(u) + 1.2 * noise(Q, 50, 4)                          # barbs sweep back from the quill
    g = (w % 6.5) / 6.5
    cut = 1.8 * bump(g - 0.5, 0.16) * smooth01((np.abs(u) - 0.12) / 0.3) * smooth01((1.0 - np.abs(u)) / 0.2) * (k > 8) * (k < 58)
    lap = 1.8 * smooth01((((k + 5 * np.abs(u)) % 13) / 13 - 0.80) / 0.2) * smooth01((u - 0.45) / 0.4) * (k > 10) * (k < 54)      # feather tips: soft steps along the outer edge, no notch
    return d + cut + lap + 1.5 * bump(u, 0.05) * (k > 12)


def wing_colour(v):
    t = smooth01((v[:, 2] - 230) / 150) * 0.7 + 0.30 * noise(v * [1, 1, 0.4], 26, 5)
    c = np.repeat(rgb(40, 32, 32)[None], len(v), 0)
    return mix(c, np.clip(t, 0, 1) * 0.55, rgb(158, 132, 118)) * (1 + 0.10 * noise(v, 12, 6))[:, None]


FRONT_LOCK = {1: [(206, -139, 118, 17), (218, -128, 83, 19), (234, -116, 66, 21), (236, -109, 45, 23), (245, -105, 0, 27), (248, -107, -44, 32), (248, -114, -66, 36), (244, -122, -88, 39), (241, -126, -110, 43),
                  (237, -125, -133, 45), (230, -121, -155, 44), (228, -116, -178, 33), (227, -112, -202, 18), (226, -110, -225, 3)],
              -1: [(-229, -102, 117, 16), (-247, -84, 84, 16), (-252, -78, 68, 16), (-249, -81, 45, 17), (-242, -90, -1, 19), (-233, -115, -24, 23), (-230, -135, -46, 30), (-233, -140, -69, 37), (-233, -145, -92, 43), (-229, -150, -114, 49), (-225, -150, -137, 51), (-225, -144, -160, 45), (-226, -140, -183, 33), (-233, -143, -203, 19), (-247, -151, -216, 10), (-265, -159, -222, 3)]}
# x, y, z, half width by side: they are not the same, one falls straight, the other flicks out; laid on the cheek along the drawing's own rays


def locks():
    """Few, wide, smooth locks: a big S in front of each cheek, the others a curtain behind."""
    out = [list(FRONT_LOCK[s]) for s in (-1, 1)]
    for s in (-1, 1):
        for az, low, wide, flick in ((107 if s > 0 else 103, -232 if s > 0 else -243, 34, 0), (128, -206, 42, 4), (152, -206, 42, 4), (174, -210, 40, 6)):
            r = lambda z, k: radial(SKULL.bald, az, z) + k - (10 if az < 110 else 0)
            a = np.radians(az)
            pts = []
            back = -14 if az < 110 else 0                                          # under the helmet's cheek plate
            for z, k, w in ((118, -40, 0.4), (40, -26, 0.72), (-50, -4 + back, 1.0), (-128, 8 + back, 1.0), (-180, 14 + 0.25 * flick, 0.72), (low, 10 + flick, 0.22)):
                q = max(r(max(z, -110), k), 168)
                pts.append((s * q * np.sin(a), 20 - q * np.cos(a), z, w * wide))
            out.append(pts)
    return out


def hair_field(L, front=True):
    def f(P):
        d = None
        for i, p in enumerate(L):
            q, g = P, 0
            if front:                                                              # a ribbon: thin across the cheek's normal, three ridges along it
                p_ = np.array(p, float)[::-1]
                s = np.sign(p_[0, 0])
                n = V(0.60 * s, -0.80, 0)
                c = np.stack([np.interp(P[:, 2], p_[:, 2], p_[:, k]) for k in (0, 1)] + [P[:, 2]], 1)
                w = np.interp(P[:, 2], p_[:, 2], p_[:, 3])
                h, u = (P - c) @ n, (P - c) @ V(0.80 * s, 0.60, 0)
                q = P + np.outer(0.75 * h, n)
                g = np.minimum(0.09 * w, 3.2) * (bump(u / (w + 1e-6) - 0.30, 0.10) + bump(u / (w + 1e-6) + 0.38, 0.10))
            e = curve(q, p, 48) + g
            d = e if d is None else sun(d, e, 9)
        a = np.arctan2(P[:, 0], -(P[:, 1] - 20))
        return d + (0.9 * (P[:, 1] > -60)) * np.sin(a * 62 + 2 * np.sin(P[:, 2] / 60) + 1.5 * noise(P * [1, 1, 0.3], 90, 3)) * smooth01((np.abs(P[:, 0]) - 60) / 60 + (P[:, 1] > 0)) * smooth01((70 - P[:, 2]) / 40)
    return f


TRUNK = [(350, 0, 6, 158, 118), (410, 0, 4, 150, 112), (470, 0, 2, 148, 112), (560, 0, 2, 158, 116), (620, 0, 4, 152, 106),
         (665, 0, 6, 118, 84), (695, 0, 6, 74, 62), (740, 0, 4, 62, 56)]
ARMS = {1: [(138, 6, 612, 58), (206, 6, 574, 57), (256, 0, 524, 52), (272, -24, 462, 47), (272, -42, 426, 43)],
        -1: [(-136, 6, 612, 56), (-166, 10, 562, 48), (-193, 12, 524, 39), (-220, -4, 492, 36), (-240, -20, 466, 34)]}


def tunic(P):
    d = column(P, TRUNK, 2.2)
    for s in ARMS:
        d = sun(d, curve(P, ARMS[s][:3], 12), 24)
    a, z = np.arctan2(P[:, 0], -P[:, 1]) * 130, P[:, 2]
    k = np.minimum(np.abs((a + z) % 34 - 17), np.abs((a - z) % 34 - 17))
    quilt = smooth01((np.abs(P[:, 0]) - 96) / 16) * smooth01((z - 520) / 30)
    d = d + 2.6 * bump(k, 2.6) * quilt
    d = d + 2.0 * bump((z - 24 * smooth01(np.abs(P[:, 0]) / 120)) % 58 - 29, 2.4) * (1 - quilt) * (z > 490) * (np.abs(P[:, 0]) < 110)
    return d - 1.6 * ridge(P, 90, 6, (0.7, 0.7, 1.3)) * (1 - quilt)


def sleeves(P):
    d = np.minimum(*[curve(P, ARMS[s], 24) for s in ARMS])
    t = (P[:, 2] + 0.5 * np.abs(P[:, 0])) % 27 - 13.5
    return d + 2.6 * bump(t, 3)


def grip(s):
    a, b = V(*ARMS[s][3][:3]), V(*ARMS[s][4][:3])
    ax = (b - a) / np.linalg.norm(b - a)
    return b, ax


HANDLE = V(-0.65, -0.25, -0.718)
HANDLE /= np.linalg.norm(HANDLE)
HAND_R = V(-232, -80, 412)
LONG, DOWN = V(0.805, 0.068, -0.590), V(-0.560, -0.244, -0.792)                     # the hammer head: along it, and the way its handle points (fitted on its drawn outline)
HEAD_C = V(-389, -150, 191)                                                          # the handle enters it a little off its middle, as drawn


FIST = V(264, -74, 366)


def grasp(P):
    """The hammer hand: a chunky fist closed round the handle, four fingers over it, the thumb across them, the wrist running into the sleeve."""
    H = HANDLE
    c, e = HAND_R + H * 4, V(*ARMS[-1][4][:3])
    x = (e - c) - H * ((e - c) @ H)                                                  # from the handle towards the forearm: the palm's side
    x /= np.linalg.norm(x)
    y = np.cross(H, x)
    q = np.stack([(P - c) @ x, (P - c) @ y, (P - c) @ H], 1)
    d = None
    for i, (o, r, t) in enumerate(((-31, 28, 14.5), (-10.5, 31, 15.5), (10.5, 31, 15.5), (31, 28, 14))):
        f = np.hypot(np.hypot(q[:, 0] - 2, q[:, 1]) - r, q[:, 2] - o) - t
        d = f if d is None else sun(d, f, 4)
    d = sun(d, ell(q, (22, 0, 0), (32, 40, 45)), 10)                                 # palm and knuckles
    d = sun(d, curve(q, [(30, 30, -30, 15), (6, 44, -20, 15), (-20, 40, -6, 14), (-36, 20, 4, 12)], 20), 5)
    return sun(d, cone(P, c + x * 26 - H * 14, e - (c - e) * 0.05, 32, 29), 16)


def fist(P):
    """The free hand: one soft round fist, the thumb folded over the first finger, three creases towards the thigh."""
    R = rot(z=-18)
    q = local(P, FIST, R)
    d = sun(ell(q, (0, 2, -4), (57, 60, 58)), ell(q, (6, 6, 26), (50, 50, 44)), 26)
    side = smooth01((14 - q[:, 0]) / 22) * smooth01((26 - q[:, 2]) / 20)
    for y in (-20, 6, 30):
        d = d + 4.5 * bump(q[:, 1] - y - 0.10 * q[:, 2], 3.6) * side
    t = curve(q, [(-18, -34, 34, 19), (-36, -50, 10, 19), (-34, -56, -14, 16), (-22, -56, -28, 11)], 20)
    d = np.minimum(d + 5 * bump(t, 5) * smooth01((30 - q[:, 2]) / 20), sun(d, t, 7))
    e = V(*ARMS[1][4][:3])
    return sun(d, cone(P, FIST + [4, 6, 30], e + [0, 2, 10], 44, 40), 14)


def bracer(P, s):
    """Snug on the forearm, wider at the elbow: overlapping plates with raised edges, a rolled cuff at the wrist."""
    b, ax = grip(s)
    a = V(*ARMS[s][2][:3])
    ln = np.linalg.norm(b - a)
    ax = (b - a) / ln
    q = local(P, a + (b - a) * 0.50, frame(ax))
    r = np.hypot(q[:, 0], q[:, 1])
    h = ln * 0.56
    w = (52 if s > 0 else 37) - 5 * q[:, 2] / h
    an = np.degrees(np.arctan2(q[:, 1], q[:, 0]))
    end = q[:, 2] + 9 * np.cos(np.radians(3 * an))                                   # the elbow edge is cut in points
    d = np.maximum(np.abs(r - w) - 4, np.maximum(q[:, 2] - h, -end - h))
    if s > 0:
        t = (an + 22) % 60
        d = d - 4.5 * smooth01((t - 6) / 4) * smooth01((58 - t) / 3) * (np.abs(q[:, 2]) < h - 13) - 2.0 * bump(t - 7, 3)
    else:
        d = d - 3.5 * smooth01(((q[:, 2] + h) % (0.67 * h)) / (0.5 * h))                      # three leather bands, each over the next
    return d - 4 * bump(q[:, 2] - h + 7, 6) - 2.5 * bump(end + h - 6, 4)


def skirt(P):
    """Leather strips hanging from the belt, each with its own thickness."""
    a = np.arctan2(P[:, 0] / 170, -(P[:, 1] - 6) / 132)
    n = 15
    t = (a / (2 * np.pi) * n + 0.5) % 1 - 0.5
    z = P[:, 2]
    odd = np.floor(a / (2 * np.pi) * n + 0.5) % 2
    b = column(P, [(262, 0, 8, 178, 140), (330, 0, 8, 168, 128), (415, 0, 5, 152, 114)], 2.1)
    lo = 284 - 12 * odd + 20 * (2 * t) ** 2
    d = np.maximum(np.abs(b - 6 - 5 * odd) - 6, np.maximum(lo - z, z - 415))
    d = np.maximum(d, (np.abs(t) - 0.47) * 60)
    return d + 1.6 * bump((np.abs(t) - 0.34) * 60, 2)


LEG = [(330, 74, 8, 76, 88), (280, 92, 6, 74, 80), (230, 110, 4, 69, 72), (196, 120, 4, 53, 55), (60, 129, 4, 46, 48)]
LX, TOE = 12, {1: 18, -1: 32}                                                       # the stance's middle, how far each toe points out
FOOT, SOLE = {1: 154, -1: -134}, 11                                                 # where each ankle stands, the ground
SHAFT = {1: [(60, 158), (123, 152), (188, 130), (222, 126)], -1: [(60, -115), (123, -114), (188, -111), (222, -112)]}      # the leg's middle by height: the near one leans in


def trousers(P):
    Q = np.c_[np.abs(P[:, 0] - LX), P[:, 1:]]
    d = sun(column(Q, LEG, 2.1), column(P, [(300, 0, 8, 130, 100), (380, 0, 6, 144, 108), (440, 0, 6, 118, 86), (470, 0, 6, 100, 70)], 2.2), 18)      # up into the trunk: one piece
    a = np.arctan2(Q[:, 0] - 105, -Q[:, 1]) * 70
    k = np.minimum(np.abs((a + P[:, 2]) % 30 - 15), np.abs((a - P[:, 2]) % 30 - 15))
    return d + 1.6 * bump(k, 2.2) * (P[:, 2] > 236) - 1.5 * ridge(P, 70, 12) * (P[:, 2] < 236)


def foot(P, s):
    return local((P - [FOOT[s], 0, SOLE]) * [s, 1, 1], (0, 6, 0), rot(z=TOE[s]))


def boot(P, s):
    """Three pieces of leather and a shoe, as drawn: a folded cuff, one tall smooth panel, a short wrap at the ankle."""
    q = foot(P, s)
    d = ell(q, (4, -64, 35), (69, 77, 46))
    d = sun(d, cone(q, (2, -26, 46), (0, 6, 80), 50, 50), 22)
    d = sun(d, ell(q, (0, 26, 40), (53, 50, 48)), 22)
    d = d - 3.5 * smooth01((q[:, 2] - 40 - 0.30 * (q[:, 1] + 66)) / 3) * smooth01((q[:, 1] + 84) / 4)       # the wrap over the shoe
    d = np.maximum(d, 7 - q[:, 2])
    x = P[:, 0] - pchip(*np.array(SHAFT[s], float).T, np.clip(P[:, 2], 60, 222))
    t = P[:, 2] + 0.11 * x * -s + 0.05 * (P[:, 1] + 60)                                                # every edge dips a little towards the inside
    leg = column(np.c_[x, P[:, 1] - 4, t], [(62, 0, 0, 52, 56), (88, 0, 0, 54, 57), (121, 0, 0, 58, 60), (124, 0, 0, 62, 64), (184, 0, 0, 67, 69), (188, 0, 0, 75, 77), (204, 0, 0, 78, 80), (221, 0, 0, 75, 77)], 2.05)
    fold = bump(t - 99 - 0.12 * P[:, 1], 5) + 0.8 * bump(t - 82 - 0.22 * P[:, 1], 5)                  # two soft creases where the ankle bends
    leg = leg + 2.2 * fold * (P[:, 1] < 40) + 2.6 * bump(t - 122.5, 2.4) + 3.0 * bump(t - 186, 2.6)
    return sun(d, leg, 7)


def sole(P, s):
    """A thin welt flush with the shoe, not a slab."""
    q = foot(P, s)
    p = curve(np.c_[q[:, :2], 0 * q[:, 2]], [(4, -74, 0, 62), (3, -20, 0, 55), (0, 26, 0, 50)], 9)
    d = np.stack([p + 4, np.abs(q[:, 2] - 7) - 7 + 4], 1)
    return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - 4


def dome(P, c, n, r, h=20):
    """A steel disc: ring, groove, dome."""
    R = frame(n)
    n = V(*n) / np.linalg.norm(n)
    c = V(*c)
    e = np.minimum(disc(P, c, R, r, 9, 3), ring(P, c + n * 8, R, r - 6, 5))
    q = local(P, c + n * 6, R)
    return np.minimum(e, ell(q, (0, 0, 0), (r - 15, r - 15, h)))


def on_front(field, x, z, lift=0.0):
    y = surf(field, x, z)
    return V(x, y - lift, z)


def straps(P, F):
    d = None
    for pts in (((-82, 612), (-66, 540), (-46, 480)), ((84, 612), (64, 540), (40, 480)), ((-70, 668), (0, 606), (72, 540), (128, 478))):
        p = [np.r_[on_front(F, x, z, 3), 0] for x, z in pts]
        a = np.array(p)[:, [0, 2]]
        t = path2(P[:, 0], P[:, 2], a)
        e = np.maximum(np.abs(F(P) - 3) - 5, np.maximum(t - 15, P[:, 1]))
        e = e + 1.4 * bump(t - 11, 1.6)
        d = e if d is None else np.minimum(d, e)
    return d


def cape():
    U = np.linspace(0, 1, 260)
    ctl = [(0.00, [(-84, -52, 700), (-60, 40, 722), (10, 84, 730), (92, 36, 724), (108, -58, 700)]),
           (0.09, [(-140, -34, 684), (-120, 90, 690), (10, 128, 690), (176, 84, 694), (206, -48, 686)]),
           (0.24, [(-206, 60, 600), (-120, 142, 590), (40, 158, 585), (238, 118, 606), (305, -12, 612)]),
           (0.60, [(-196, 110, 330), (-90, 176, 330), (90, 186, 325), (296, 160, 345), (441, 34, 374)]),
           (1.00, [(-172, 128, 22), (-40, 204, 12), (160, 226, 12), (380, 214, 32), (534, 96, 120)])]
    rows = np.stack([pchip([0, 0.25, 0.5, 0.75, 1], np.array(p, float), U) for _, p in ctl])
    W = np.linspace(0, 1, 300)
    G = pchip([k for k, _ in ctl], rows, W)
    from ..kit import grid_normals
    n = grid_normals(G)
    w = 5.2 * U + 0.35 * np.sin(4 * U)
    f = np.sin(2 * np.pi * w)[None] * 0.7 + 0.3 * np.sin(4 * np.pi * w + 1)[None]
    f = np.sign(f) * np.abs(f) ** 0.8
    amp = (30 * smooth01((W - 0.10) / 0.8) + 3)[:, None] * (0.55 + 0.45 * np.sin(np.pi * np.clip(U, 0.06, 0.94)))[None]
    G = G + n * (f * amp)[..., None]
    wrap = np.sin(2 * np.pi * (W[:, None] * 24 + 0.8 * U[None])) * 5.0 * bump(W - 0.07, 0.055)[:, None]          # gathers on the shoulders
    G = G + n * wrap[..., None]
    s = np.sign(((G[0, 130] - [0, 0, 720]) * n[0, 130]).sum())
    dark = np.repeat((1 - 0.5 * smooth01(-f[0] * s * 0.9 + 0.1))[None], len(W), 0)
    dark = 1 - (1 - dark) * smooth01((W[:, None] - 0.15) / 0.3)
    v, q = sheet(G if s > 0 else G[:, ::-1], 9)
    return v, q, np.tile((dark if s > 0 else dark[:, ::-1]).ravel(), 2)


def cowl(P):
    """The cape's thick folds round the neck, gathered under the two chest discs, fuller on the shoulder it hangs from."""
    d = None
    for o, z0, r in ((0, 6, 1.0), (24, -8, 0.95), (48, -24, 0.86)):
        c = [(96, -84, 660 - 0.35 * o, 8), (138 + 0.9 * o, -58, 690 + z0, 18), (152 + o, 16, 712 + z0, 24), (104 + 0.8 * o, 92 + 0.6 * o, 722 + z0, 25),
             (0, 112 + 0.7 * o, 726 + z0, 25), (-100 - 0.6 * o, 84 + 0.6 * o, 718 + z0, 24), (-138 - 0.5 * o, 14, 700 + z0, 19), (-122 - 0.35 * o, -52, 682 + 0.8 * z0, 13), (-96, -80, 658 - 0.25 * o, 7)]
        e = curve(P, [(x, y, z, q * r) for x, y, z, q in c], 60)
        d = e if d is None else sun(d, e, 4)
    a = np.arctan2(P[:, 0], P[:, 1])
    return d + 1.6 * np.sin(a * 7 + 0.06 * P[:, 2])


def hammer(P):
    R = np.stack([LONG, np.cross(DOWN, LONG), DOWN], 1)
    q = local(P, HEAD_C, R)
    a = np.abs(q)
    q = q / [1.073, 1.129, 1.174]
    a = np.abs(q)
    d = box(q, (0, 0, 0), (122, 84, 84), 3)
    d = np.maximum(d, (a[:, 0] + a[:, 1] - 176) / 1.414)                          # wide chamfers at both faces
    d = np.maximum(d, (a[:, 0] + a[:, 2] - 176) / 1.414)
    edge = np.minimum(np.abs(a[:, 0] - 88), 99)
    d = d + 2.4 * bump(edge, 2.6)
    face = (a[:, 0] < 74) & (np.minimum(a[:, 1], a[:, 2]) < 64)
    m = np.minimum(np.abs(a[:, 0] - 66), np.abs(np.minimum(a[:, 1], a[:, 2]) - 66))
    d = d + 1.6 * bump(m, 2) * (a[:, 0] < 68) * (np.minimum(a[:, 1], a[:, 2]) < 68)
    return (d + 0.6 * noise(P, 22, 2) * face) * 1.15


def hammer_colour(v):
    q = local(v, HEAD_C, np.stack([LONG, np.cross(DOWN, LONG), DOWN], 1)) / 1.12
    c = np.repeat(rgb(112, 114, 118)[None], len(v), 0)
    mix(c, 0.85 * smooth01((np.abs(q[:, 0]) - 86) / 4), rgb(158, 172, 182))                    # the two striking ends, pale steel
    rng = np.random.default_rng(1)
    return c * (1 + 0.10 * noise(v, 70, 3) + 0.10 * (rng.random(len(v)) - 0.5))[:, None]


def handle(P):
    a, b = HAND_R - HANDLE * 34, HAND_R + HANDLE * 196
    q = local(P, a, frame(HANDLE))
    d = cone(P, a, b, 22, 24)
    t = (q[:, 2] + np.arctan2(q[:, 1], q[:, 0]) * 15 / (2 * np.pi)) % 15
    d = d - 2.6 * np.sqrt(np.clip(1 - ((t - 7.5) / 7.5) ** 2, 0, 1))
    d = np.minimum(d, disc(P, b + HANDLE * -6, frame(HANDLE), 38, 14, 4))
    return np.minimum(d, disc(P, a, frame(HANDLE), 27, 11, 5))


def build(_, out, parts=(), fine=1.0, curls=1.0):
    st = Stage(parts)
    at = place
    steel = lambda v: rgb(*STEEL) * (1 + 0.07 * noise(v, 90, 5))[:, None]
    if st.want("head"):
        v, f = mesh(FACE.skin_field, (-290, -290, -225), (290, 290, 370), 1.9 / fine)
        v = relax(v, f, 2)
        c = FACE.colour(v, None)
        for s in (-1, 1):                                                             # brows, half under the rim
            b = path2(v[:, 0] * s, v[:, 2], [(50, 78), (88, 98), (130, 120), (170, 136)])
            mix(c, 0.85 * smooth01((5.5 - b) / 2.5) * (v[:, 1] < 0), rgb(150, 86, 40))
        figure.add("head", at(v), f, c, "toyskin")
        for s, n in ((-1, "r"), (1, "l")):
            b = FACE.face * [s, 1, 1]
            v, f = mesh(lambda P: FACE.eyeball(P, s), tuple(b - EYE_BOX), tuple(b + EYE_BOX), 1.2)
            figure.add("eye_" + n, at(v), f, FACE.eye_colour(v, s), "toyeye")
        v, f = mesh(hair_field(locks()[:2]), (-345, -300, -275), (345, 100, 150), 1.7)
        figure.add("hair_front", at(relax(v, f, 4)), f, rgb(*BLOND) * (0.9 + 0.14 * noise(v * [1, 1, 0.12], 22, 7))[:, None], "toyhair")
        L = locks()[2:]
        v, f = mesh(hair_field(L, False), (-345, -300, -275), (345, 350, 150), 1.9)
        c = rgb(*BLOND) * (0.60 + 0.45 * smooth01((60 - v[:, 2]) / 200) + 0.14 * noise(v * [1, 1, 0.12], 22, 7))[:, None] * wash(hair_field(L, False), v, 0.75)[:, None] ** [0.8, 1.0, 1.3]
        figure.add("hair", at(relax(v, f, 5)), f, c, "toyhair")
        st.say("head and hair")
    if st.want("helmet"):
        v, f = mesh(helmet, (-335, -330, -155), (335, 330, 392), 1.7 / fine)
        figure.add("helmet", at(relax(v, f, 2)), f, helmet_colour(v, steel(v)) * wash(helmet, v, 0.8)[:, None], "mirror")
        v, f = mesh(helmet_parts, (-360, -340, -70), (360, 90, 250), 1.5)
        figure.add("bosses", at(relax(v, f, 1)), f, rgb(232, 234, 238) * wash(helmet_parts, v, 0.6)[:, None], "chrome")
        v, f = mesh(wing, (-425, -80, 20), (425, 110, 418), 1.6)
        figure.add("wings", at(relax(v, f, 1)), f, wing_colour(v), "feather")
        st.say("helmet")
    if st.want("body"):
        st.vol("tunic", tunic, (-305, -145, 340), (305, 150, 745), 1.6 / fine, lambda v: rgb(*DARK) * (1 + 0.10 * noise(v, 50, 2) + 0.05 * noise(v, 7, 3))[:, None], "leather", 2, 0.6)
        st.vol("sleeves", sleeves, (-290, -120, 380), (325, 80, 690), 1.6, rgb(60, 60, 64), "cotton", 2, 0.6)
        st.vol("trousers", trousers, (-185, -100, 170), (185, 115, 480), 1.6, rgb(46, 48, 54), "denim")
        st.vol("skirt", skirt, (-205, -160, 262), (205, 175, 422), 1.5, lambda v: rgb(58, 60, 66) * (1 + 0.12 * noise(v, 30, 2))[:, None], "leather", 1, 0.6)
        belt = lambda P: np.maximum(np.abs(column(P, [(380, 0, 5, 160, 124), (500, 0, 2, 156, 120)], 2.2)) - 7, np.abs(P[:, 2] - 440) - 46)
        st.vol("belt", lambda P: belt(P) - 3.0 * bump(np.abs(P[:, 2] - 440) - 38, 5), (-185, -150, 385), (185, 150, 496), 1.5, lambda v: rgb(84, 60, 46) * (1 + 0.10 * noise(v, 40, 2))[:, None], "leather", 1)
        F = tunic
        st.vol("straps", lambda P: straps(P, F), (-160, -160, 465), (165, 10, 690), 1.4, lambda v: rgb(*LEATHER) * (1 + 0.12 * noise(v, 30, 5))[:, None], "leather", 1)

        def discs(P):
            d = None
            for x, z, r, fld in ((-88, 648, 43, F), (62, 650, 52, F), (-30, 446, 55, belt), (112, 442, 30, belt)):
                p = on_front(fld, x, z)
                a = on_front(fld, x + 4 * np.sign(x or 1), z)
                n = np.cross(a - p, V(0, 0, 1))
                n = n if n[1] < 0 else -n
                n = n / np.linalg.norm(n) + [0, 0, 0.30 if z > 600 else 0]
                e = dome(P, p + n / np.linalg.norm(n) * 9, n, r, 24 if r > 40 else 17)
                d = e if d is None else np.minimum(d, e)
            return d
        st.vol("discs", discs, (-170, -190, 370), (170, -20, 710), 1.2, rgb(200, 203, 208), "steel", 1, 0.7)
        for i, (x, tip, lean) in enumerate(((-128, 262, -56), (77, 322, 6), (118, 274, 92))):
            y = surf(skirt, x, 380) - 4
            p = [(x, y, 402), (x + lean * 0.45, y - 9, 335), (x + lean, y - 12, tip)]
            R = frame(V(*p[-1]) - V(*p[0]), (0, 1, 0))
            c, h = (V(*p[0]) + V(*p[-1])) / 2, np.linalg.norm(V(*p[-1]) - V(*p[0])) / 2
            st.vol("tab_%d" % i, lambda P: np.maximum(box(P, c, (15, 5, h), 4, R) + 1.3 * bump(np.abs(local(P, c, R)[:, 0]) - 10.5, 1.5), (np.abs(local(P, c, R)[:, 0]) + local(P, c, R)[:, 2] - h) / 1.41),
                   tuple(c - h - 20), tuple(c + h + 20), 1.3, rgb(146, 104, 76), "leather", 1)
        y = surf(skirt, 96, 312) - 16
        ringed = lambda P: np.hypot(np.hypot(P[:, 0] - 97, P[:, 2] - 294) - 12, P[:, 1] - y) - 4                       # the small buckle under the short tab
        st.vol("ring", lambda P: np.minimum(ringed(P), box(P, V(91, y + 5, 316), (7, 5, 13), 3)), (70, y - 16, 270), (132, y + 30, 332), 1.0, rgb(205, 206, 210), "steel", 1)
        hip = lambda P: np.maximum(np.abs(belt(P) - 4) - 7, np.maximum(np.abs(P[:, 2] - 446) - 47, np.abs(P[:, 0] + 128 - 0.1 * (P[:, 2] - 446)) - 34))
        st.vol("hip", hip, (-185, -150, 385), (-80, 40, 506), 1.4, rgb(186, 192, 198), "steel", 2, 0.6)
        for s, n in ((-1, "r"), (1, "l")):
            b, ax = grip(s)
            st.vol("bracer_" + n, lambda P: bracer(P, s), tuple(b - 130), tuple(b + 150), 1.4, steel if s > 0 else rgb(116, 104, 100), "chrome" if s > 0 else "steel", 2, 0.7)
            if s > 0:
                st.vol("hand_l", fist, tuple(FIST - 100), tuple(FIST + 125), 1.3, lambda v: rgb(*SKIN) * (1 + 0.03 * noise(v, 40, 3))[:, None], "skin", 2, 0.35)
            if s < 0:
                st.vol("hand_r", grasp, tuple(HAND_R - 110), tuple(HAND_R + 120), 1.3, lambda v: rgb(*SKIN) * (1 + 0.03 * noise(v, 40, 3))[:, None], "skin", 2, 0.35)
            lo, hi = (min(0, s * 260), -150, -4), (max(0, s * 260), 115, 246)
            st.vol("boot_" + n, lambda P: boot(P, s), lo, hi, 1.4, lambda v: rgb(116, 80, 60) * ((0.62 + 0.38 * smooth01((v[:, 2] - 40) / 30)) * (1 + 0.12 * noise(v, 40, 3) + 0.05 * noise(v, 8, 4)))[:, None], "leather", 2, 0.65)
            st.vol("sole_" + n, lambda P: sole(P, s), lo, (hi[0], hi[1], 34), 1.4, rgb(40, 30, 26), "rubber")
        st.say("body")
    if st.want("cape"):
        st.vol("cape_cowl", cowl, (-270, -150, 600), (280, 215, 775), 1.8, lambda v: rgb(188, 36, 28) * (1 + 0.05 * noise(v, 60, 2))[:, None], "cape", 3, 0.75)
        v, q, dark = cape()
        st.solid("cape", (v, q), rgb(188, 36, 28) * ((1 + 0.05 * noise(v, 80, 2) + 0.03 * noise(v, 5, 3)) * dark)[:, None], "cape")
        st.say("cape")
    if st.want("hammer"):
        st.vol("hammer", hammer, tuple(HEAD_C - 200), tuple(HEAD_C + 200), 1.5, hammer_colour, "steel", 1, 0.6)
        lo, hi = np.minimum(HAND_R, HEAD_C) - 110, np.maximum(HAND_R, HEAD_C) + 110
        st.vol("handle", handle, tuple(lo), tuple(hi), 1.3, lambda v: rgb(96, 66, 50) * (1 + 0.12 * noise(v, 20, 3))[:, None], "leather", 1)
        st.say("hammer")
    import bpy
    bpy.context.scene["rig"] = "drawn"
    st.save(out, {"ref": (21, 3, (20, 0, 680), 1500, 0.80), "face": (8, 2, (0, -100, 930), 560, 0.95), "head": (0, 2, (0, 0, 1000), 760, 0.98), "head_quarter": (38, 3, (0, 0, 1000), 760, 0.98),
                  "head_side": (90, 2, (0, 20, 1000), 760, 0.98), "torso": (10, 4, (0, -40, 520), 430, 1.3), "hand": (20, 6, (262, -60, 370), 260, 0.95),
                  "hammer": (-20, 8, (-320, -110, 290), 460, 1.0), "shoes": (24, 12, (0, -20, 110), 320, 1.4), "legs": (20, 5, (0, 0, 230), 480, 1.1)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--curls", type=float, default=1.0)
    a = ap.parse_args()
    build(a.sheet, a.out, [p for p in a.parts.split(",") if p], a.fine, a.curls)
