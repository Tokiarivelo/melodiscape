"""Generation 3: the hammer hero. Winged steel helmet over straight blond hair, round eyes, tunic, discs, cape, hammer.

~/.venvs/bpy/bin/python -m morpho.cast.gen3 - OUT.blend [--parts head,helmet,body,cape,hammer]     (from ai/)
Measures: the 400 x 500 source seen three times larger, axis x = 625, soles y = 1395, seen from about 20 degrees.
"""
import argparse

import numpy as np

from .. import figure
from ..kit import V, bump, cone, curve, ell, evaluate, mesh, noise, pchip, relax, sheet, smooth01, spline, ssub, sun
from .stage import Stage, box, column, disc, frame, hand_colour, local, mix, posed_hand, rgb, ridge, ring, rot, wash
from .toy import Toy, surf

AT = V(36, -8, 934)
BLOND, LEATHER, DARK, STEEL = (236, 184, 100), (122, 86, 62), (54, 58, 64), (188, 192, 198)
SKIN = (244, 198, 168)
FACE = Toy(((0, 20, 88), (258, 248, 258)), ((0, -24, -80), (236, 200, 128)), ((0, -120, -150), (110, 60, 52)), dict(x=124, a=70, b=67, r=125, inward=16, iris=52, top=0.94),
           nose_z=-80, mouth_z=-122, mouth_w=56, ear=None, smile=15, skin=SKIN, iris=(38, 78, 94), line=True, soft=True, flat=2.7, gaze=7, glint=(0.30, 0.42, 0.31), pupil=0.62)
EYE_BOX = FACE.eye["r"] + 14                                                        # the cornea stands out of the ball: a shorter box cuts it open
RIM = [(0, 50), (5, 62), (18, 90), (36, 108), (54, 106), (68, 86), (76, 30), (83, -60), (92, -140), (102, -70), (112, 10), (124, -10), (180, -40)]


def place(v):
    """The head on the body: broader and lower in the dome than its ball, the wings swept out (measured on the source)."""
    a = np.abs(v[:, 0])
    x = np.sign(v[:, 0]) * (1.065 * a + 0.12 * np.maximum(a - 275, 0))
    z = np.where(v[:, 2] > 40, 40 + (v[:, 2] - 40) * 1.02, v[:, 2])
    return np.c_[x, v[:, 1], z] + AT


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


def helmet(P):
    x, z = np.abs(P[:, 0]), P[:, 2]
    base = FACE.bald(P)
    az = azimuth(P)
    e = pchip(*np.array(RIM, float).T, az) - z
    off = 15 * smooth01((60 - z) / 150) * smooth01((az - 62) / 12) * smooth01((122 - az) / 14)        # the cheek plate stands off the hair
    d = base - 20 - off
    near = (np.abs(d) < 60)
    h = np.zeros(len(P))
    q, zq, eq, f = x[near], z[near], e[near], P[near, 1] < 0
    g = band(np.abs(eq + 15), 15, 9) + band(np.abs(eq + 15), 7, 4)                                    # rolled rim, two steps
    v = path2(q, zq, [(0, 62), (30, 122), (60, 196), (66, 250), (84, 320)])
    g = np.maximum(g, f * band(v, 13, 9) + f * band(v, 5, 3))                                         # the V
    g = np.maximum(g, f * band(path2(q, zq, [(0, 84), (16, 130), (34, 180)]), 6, 6))
    arch = path2(q, zq, [(96, 124), (104, 190), (130, 238), (176, 246), (222, 206), (244, 150)])
    g = np.maximum(g, f * band(arch, 9, 7) + f * band(arch, 3.5, 3))
    crest = f * smooth01((v - 0) / 8) * (q < np.interp(zq, [62, 122, 196, 250, 320], [0, 30, 60, 66, 84]))
    g = np.maximum(g, 5 * crest)                                                                     # the central plate
    back = ~f
    g = np.maximum(g, back * band(np.abs(q - 60), 9, 6) * smooth01((zq - 10) / 10))
    side = band(path2(P[near, 1], zq, [(20, 70), (70, 120), (130, 130), (190, 90)]), 8, 6) * back
    h[near] = np.maximum(g, side)
    d = d - h
    return np.maximum(np.maximum(d, 9 + off - base), e)


def helmet_colour(v, base):
    """Bright rolled edges, the sunk fields between them darker: the contrast the drawing gets from its lights."""
    x, z = np.abs(v[:, 0]), v[:, 2]
    f = v[:, 1] < 0
    V_ = path2(x, z, [(0, 62), (30, 122), (60, 196), (66, 250), (84, 320)])
    arch = path2(x, z, [(96, 124), (104, 190), (130, 238), (176, 246), (222, 206), (244, 150)])
    e = pchip(*np.array(RIM, float).T, azimuth(v)) - z
    right = np.interp(x, [0, 30, 60, 66, 84], [62, 122, 196, 250, 320])
    field = f * smooth01((V_ - 15) / 8) * smooth01((arch - 10) / 8) * smooth01((-e - 34) / 8) * (z < 320)
    outside = field * (x > np.interp(z, [62, 122, 196, 250, 320], [0, 30, 60, 66, 84])) * (z - right > -400)
    c = base.copy()
    mix(c, 0.42 * outside * smooth01((300 - z) / 60), rgb(74, 66, 66))
    edge = f * np.maximum(bump(V_, 6), bump(arch, 5)) + bump(e + 15, 9)
    return mix(c, 0.6 * np.clip(edge, 0, 1), rgb(236, 238, 242))


def helmet_parts(P):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    d = None
    for (x, z), r in (((168, 186), 40),):                                                            # brow bosses
        y = BOSS[0]
        n = BOSS[1]
        c = V(x, y, z) + n * 4
        e = np.minimum(ssub(disc(Q, c, frame(n), r, 13, 4), disc(Q, c + n * 12, frame(n), r - 9, 6, 2), 2), ell(local(Q, c + n * 5, frame(n)), (0, 0, 0), (r - 11, r - 11, 15)))
        d = e
    n = V(1, 0.02, 0)                                                                                # ear discs
    c = V(SIDE + 19, 24, -6)
    e = np.minimum(ssub(disc(Q, c, frame(n), 46, 12, 4), disc(Q, c + n * 12, frame(n), 35, 6, 2), 2), ell(local(Q, c + n * 4, frame(n)), (0, 0, 0), (32, 32, 14)))
    return np.minimum(d, e)


def _boss():
    y = surf(FACE.bald, 168, 186)
    p = [V(168, y, 186), V(172, surf(FACE.bald, 172, 186), 186), V(168, surf(FACE.bald, 168, 190), 190)]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    n = n / np.linalg.norm(n)
    n = n if n[1] < 0 else -n
    return y + n[1] * 18, n


BOSS = _boss()
SIDE = radial(FACE.bald, 90, -6) + 8


HORN = [(226, 24, 112, 56), (272, 14, 142, 66), (314, 6, 192, 60), (342, 0, 252, 47), (348, -4, 314, 32), (338, -6, 368, 16), (328, -6, 402, 3)]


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
    w = k * 1.0 + 9 * np.abs(u) + 1.2 * noise(Q, 50, 4)                          # barbs sweep back from the quill
    g = (w % 6.5) / 6.5
    cut = 2.2 * bump(g - 0.5, 0.16) * smooth01((np.abs(u) - 0.12) / 0.3) * smooth01((1.0 - np.abs(u)) / 0.2) * (k > 8) * (k < 58)
    nick = 7.0 * bump(((w + 3) % 19.5) - 9.7, 1.0) * smooth01((u - 0.60) / 0.35) * (k > 22) * (k < 58)
    return d + cut + nick + 1.5 * bump(u, 0.05) * (k > 12)


def wing_colour(v):
    t = smooth01((v[:, 2] - 200) / 170) * 0.8 + 0.30 * noise(v * [1, 1, 0.4], 26, 5)
    c = np.repeat(rgb(62, 48, 44)[None], len(v), 0)
    return mix(c, np.clip(t, 0, 1) * 0.55, rgb(158, 132, 118)) * (1 + 0.10 * noise(v, 12, 6))[:, None]


def locks():
    """Few, wide, smooth locks: a big one in front of each cheek that flicks outwards, the others a curtain behind."""
    out = []
    for s in (-1, 1):
        for i, (az, low, wide, flick) in enumerate(((60, -244, 40, 46), (79, -238, 38, 14), (104, -214, 40, 4), (128, -210, 42, 6), (152, -206, 42, 4), (174, -210, 40, 6))):
            r = lambda z, k: radial(FACE.bald, az, z) + k
            a = np.radians(az)
            pts = []
            back = -10 * (i == 1) - 20 * (i == 2)                                  # under the helmet's cheek plate
            for z, k, w in ((118, -34 if i < 2 else -40, 0.55 if i < 2 else 0.4), (40, -16 if i < 2 else -26, 0.92 if i < 2 else 0.72), (-50, -4 + back, 1.0), (-128, 8 + back, 1.0), (-190 if i < 2 else -176, 14 + 0.25 * flick, 0.72), (low, 10 + flick, 0.10 if i < 2 else 0.34)):
                q = max(r(max(z, -110), k), 168)
                da = 0.05 * s * np.sin(z / 60) * (i == 0)                          # the front lock is a slow S
                pts.append((s * q * np.sin(a + s * da), 20 - q * np.cos(a + s * da), z, w * wide))
            out.append(pts)
    for s in (-1, 1):                                                              # the fringe under the rim, swept aside
        q = []
        for x, z, w in ((26, 86, 4), (70, 106, 9), (130, 114, 12), (190, 92, 15), (226, 30, 16)):
            q.append((s * x, surf(FACE.bald, x, z) - 3, z, w))
        out.append(q)
    return out


def hair_field(L):
    def f(P):
        d = None
        for p in L:
            e = curve(P, p, 48)
            d = e if d is None else sun(d, e, 9)
        a = np.arctan2(P[:, 0], -(P[:, 1] - 20))
        return d + 1.1 * np.sin(a * 62 + 2 * np.sin(P[:, 2] / 60) + 1.5 * noise(P * [1, 1, 0.3], 90, 3)) * smooth01((np.abs(P[:, 0]) - 60) / 60 + (P[:, 1] > 0)) * smooth01((70 - P[:, 2]) / 40)
    return f


TRUNK = [(350, 0, 6, 158, 118), (410, 0, 4, 150, 112), (470, 0, 2, 148, 112), (560, 0, 2, 158, 116), (620, 0, 4, 152, 106),
         (665, 0, 6, 118, 84), (695, 0, 6, 74, 62), (740, 0, 4, 62, 56)]
ARMS = {1: [(138, 6, 612, 58), (206, 6, 574, 57), (256, 0, 524, 52), (272, -24, 462, 47), (272, -42, 426, 43)],
        -1: [(-138, 6, 612, 58), (-178, 10, 562, 53), (-211, 12, 526, 46), (-236, -2, 498, 42), (-244, -18, 474, 38)]}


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
HAND_R = V(-214, -80, 400)
LONG = V(0.735, 0.02, -0.67)
LONG -= HANDLE * (LONG @ HANDLE)
LONG /= np.linalg.norm(LONG)
HEAD_C = HAND_R + HANDLE * 288


def hand_frame(s):
    b, ax = grip(s)
    if s > 0:
        return b + ax * 4, frame(-ax) @ rot(z=-14), 1.52
    # the fist closes round the handle: the fingers' axis (local y) runs along it
    z = -ax - HANDLE * (-ax @ HANDLE)
    z = 0.6 * z / np.linalg.norm(z) - 0.75 * ax          # held aslant, so the wrist runs on into the forearm
    z /= np.linalg.norm(z)
    y = HANDLE - z * (HANDLE @ z)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    R = np.stack([x, y, z], 1)
    # the ring of the fingers is at local (-10, -6, -80) * s of the wrist
    return HAND_R + R @ (V(12, 6, 80) * 1.34), R, 1.34


FIST = V(264, -74, 366)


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
    b, ax = grip(s)
    a = V(*ARMS[s][2][:3])
    ln = np.linalg.norm(b - a)
    ax = (b - a) / ln
    c = a + (b - a) * 0.55
    q = local(P, c, frame(ax))
    r = np.hypot(q[:, 0], q[:, 1])
    h = ln * 0.52
    w = (57 if s > 0 else 46) - 6 * q[:, 2] / h
    d = np.maximum(np.abs(r - w) - 4, np.abs(q[:, 2]) - h)
    an = np.arctan2(q[:, 1], q[:, 0])
    d = d - 3 * bump(np.abs(q[:, 2]) - h + 7, 5) - 2.6 * bump(np.abs((an * 6 / np.pi) % 2 - 1) * 26, 5) * (np.abs(q[:, 2]) < h - 10)
    return d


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
LX, TOE = 6, {1: 10, -1: 32}                                                       # the stance's middle, how far each toe points out


def trousers(P):
    Q = np.c_[np.abs(P[:, 0] - LX), P[:, 1:]]
    d = sun(column(Q, LEG, 2.1), column(P, [(300, 0, 8, 130, 100), (380, 0, 6, 144, 108), (440, 0, 6, 118, 86), (470, 0, 6, 100, 70)], 2.2), 18)      # up into the trunk: one piece
    a = np.arctan2(Q[:, 0] - 105, -Q[:, 1]) * 70
    k = np.minimum(np.abs((a + P[:, 2]) % 30 - 15), np.abs((a - P[:, 2]) % 30 - 15))
    return d + 1.6 * bump(k, 2.2) * (P[:, 2] > 236) - 1.5 * ridge(P, 70, 12) * (P[:, 2] < 236)


def boot(P, s):
    q = local((P - [LX, 0, 0]) * [s, 1, 1], (134, 6, 0), rot(z=TOE[s]))
    d = ell(q, (4, -66, 38), (57, 70, 45))
    d = sun(d, cone(q, (2, -26, 48), (0, 8, 84), 48, 50), 22)
    d = sun(d, ell(q, (0, 28, 42), (50, 50, 48)), 22)
    d = np.maximum(d, 13 - q[:, 2])
    d = d - 5 * smooth01((q[:, 2] - 40 - 0.22 * (q[:, 1] + 60)) / 3) * smooth01((q[:, 1] + 78) / 4)     # the wrap over the shoe
    leg = column(q, [(66, 0, 4, 54, 58), (110, -2, 3, 57, 60), (170, -5, 2, 62, 64), (212, -8, 1, 68, 70)], 2.0)
    t = q[:, 2] + 0.16 * q[:, 0] + 0.10 * q[:, 1]
    k = (t % 36) / 36
    leg = leg - 6.5 * (1 - k) ** 1.3 + 2.0 * bump((k - 1) * 36, 2.5) - 5 * smooth01((q[:, 2] - 186) / 4)   # leather bands, each over the next
    d = sun(d, leg, 5)
    return d - 1.2 * ridge(q, 46, 8, (0.7, 1, 1.4)) * (q[:, 2] > 40)


def sole(P, s):
    q = local((P - [LX, 0, 0]) * [s, 1, 1], (134, 6, 0), rot(z=TOE[s]))
    f = np.c_[q[:, :2], 0 * q[:, 2]]
    p = curve(f, [(4, -72, 0, 59), (3, -20, 0, 53), (0, 30, 0, 51)], 9)
    d = np.stack([p + 4, np.abs(q[:, 2] - 8) - 8 + 4], 1)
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
           (0.24, [(-206, 60, 600), (-120, 142, 590), (40, 158, 585), (234, 118, 606), (298, -12, 610)]),
           (0.60, [(-196, 110, 330), (-90, 176, 330), (90, 186, 325), (290, 160, 345), (412, 34, 372)]),
           (1.00, [(-172, 128, 40), (-40, 204, 24), (160, 226, 22), (385, 214, 30), (536, 96, 92)])]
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
    for o, z0, r in ((0, 4, 1.0), (24, -14, 0.92), (48, -36, 0.82), (70, -62, 0.66)):
        c = [(96, -84, 660 - 0.35 * o, 8), (138 + 0.9 * o, -58, 690 + z0, 18), (152 + o, 16, 712 + z0, 24), (104 + 0.8 * o, 92 + 0.6 * o, 722 + z0, 25),
             (0, 112 + 0.7 * o, 726 + z0, 25), (-100 - 0.6 * o, 84 + 0.6 * o, 718 + z0, 24), (-138 - 0.5 * o, 14, 700 + z0, 19), (-122 - 0.35 * o, -52, 682 + 0.8 * z0, 13), (-96, -80, 658 - 0.25 * o, 7)]
        e = curve(P, [(x, y, z, q * r) for x, y, z, q in c], 60)
        d = e if d is None else sun(d, e, 4)
    a = np.arctan2(P[:, 0], P[:, 1])
    return d + 1.6 * np.sin(a * 7 + 0.06 * P[:, 2])


def hammer(P):
    R = np.stack([LONG, np.cross(HANDLE, LONG), HANDLE], 1)
    q = local(P, HEAD_C, R)
    a = np.abs(q)
    q = q / 1.15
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
    q = local(v, HEAD_C, np.stack([LONG, np.cross(HANDLE, LONG), HANDLE], 1)) / 1.15
    c = np.repeat(rgb(112, 114, 118)[None], len(v), 0)
    mix(c, 0.85 * smooth01((np.abs(q[:, 0]) - 86) / 4), rgb(158, 172, 182))                    # the two striking ends, pale steel
    rng = np.random.default_rng(1)
    return c * (1 + 0.10 * noise(v, 70, 3) + 0.10 * (rng.random(len(v)) - 0.5))[:, None]


def handle(P):
    a, b = HAND_R - HANDLE * 74, HEAD_C - HANDLE * 92
    q = local(P, a, frame(HANDLE))
    d = cone(P, a, b, 22, 24)
    t = (q[:, 2] + np.arctan2(q[:, 1], q[:, 0]) * 15 / (2 * np.pi)) % 15
    d = d - 2.6 * np.sqrt(np.clip(1 - ((t - 7.5) / 7.5) ** 2, 0, 1))
    d = np.minimum(d, disc(P, b + HANDLE * -6, frame(HANDLE), 38, 14, 4))
    return np.minimum(d, disc(P, a, frame(HANDLE), 27, 11, 5))


def build(_, out, parts=(), fine=1.0, curls=1.0):
    st = Stage(parts)
    at = place
    steel = lambda v: rgb(*STEEL) * (1 + 0.07 * noise(v * [1, 1, 6], 60, 4) + 0.10 * noise(v, 90, 5))[:, None]
    if st.want("head"):
        v, f = mesh(FACE.skin_field, (-290, -290, -225), (290, 290, 370), 1.9 / fine)
        v = relax(v, f, 2)
        c = FACE.colour(v, None)
        for s in (-1, 1):                                                             # brows, half under the rim
            b = path2(v[:, 0] * s, v[:, 2], [(74, 76), (110, 90), (150, 92), (186, 78)])
            mix(c, 0.75 * smooth01((6.5 - b) / 3) * (v[:, 1] < 0), rgb(168, 112, 58))
        figure.add("head", at(v), f, c, "skin")
        for s, n in ((-1, "r"), (1, "l")):
            b = FACE.ball * [s, 1, 1]
            v, f = mesh(lambda P: FACE.eyeball(P, s), tuple(b - EYE_BOX), tuple(b + EYE_BOX), 1.3)
            figure.add("eye_" + n, at(v), f, FACE.eye_colour(v, s), "eye")
        L = locks()
        v, f = mesh(hair_field(L), (-345, -300, -275), (345, 350, 150), 1.9)
        c = rgb(*BLOND) * (0.62 + 0.50 * smooth01((60 - v[:, 2]) / 200) + 0.16 * noise(v * [1, 1, 0.15], 16, 7))[:, None]
        figure.add("hair", at(relax(v, f, 5)), f, c, "button")
        st.say("head and hair")
    if st.want("helmet"):
        v, f = mesh(helmet, (-335, -330, -155), (335, 330, 392), 1.7 / fine)
        figure.add("helmet", at(relax(v, f, 2)), f, helmet_colour(v, steel(v)) * wash(helmet, v, 0.7)[:, None], "chrome")
        v, f = mesh(helmet_parts, (-360, -340, -70), (360, 90, 250), 1.5)
        figure.add("bosses", at(relax(v, f, 1)), f, rgb(222, 224, 228) * wash(helmet_parts, v, 0.6)[:, None], "chrome")
        v, f = mesh(wing, (-425, -80, 20), (425, 110, 418), 1.6)
        figure.add("wings", at(relax(v, f, 1)), f, wing_colour(v), "button")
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
            for x, z, r, fld in ((-88, 648, 43, F), (80, 652, 52, F), (0, 440, 56, belt), (-112, 440, 34, belt), (112, 440, 34, belt)):
                p = on_front(fld, x, z)
                a = on_front(fld, x + 4 * np.sign(x or 1), z)
                n = np.cross(a - p, V(0, 0, 1))
                n = n if n[1] < 0 else -n
                n = n / np.linalg.norm(n) + [0, 0, 0.30 if z > 600 else 0]
                e = dome(P, p + n / np.linalg.norm(n) * 9, n, r, 24 if r > 40 else 17)
                d = e if d is None else np.minimum(d, e)
            return d
        st.vol("discs", discs, (-170, -190, 370), (170, -20, 710), 1.2, rgb(200, 203, 208), "steel", 1, 0.7)
        for i, (x, tip, lean) in enumerate(((-128, 262, -26), (70, 268, 4), (122, 250, 30))):
            y = surf(skirt, x, 380) - 4
            p = [(x, y, 402), (x + lean * 0.45, y - 9, 335), (x + lean, y - 12, tip)]
            R = frame(V(*p[-1]) - V(*p[0]), (0, 1, 0))
            c, h = (V(*p[0]) + V(*p[-1])) / 2, np.linalg.norm(V(*p[-1]) - V(*p[0])) / 2
            st.vol("tab_%d" % i, lambda P: np.maximum(box(P, c, (15, 5, h), 4, R) + 1.3 * bump(np.abs(local(P, c, R)[:, 0]) - 10.5, 1.5), (np.abs(local(P, c, R)[:, 0]) + local(P, c, R)[:, 2] - h) / 1.41),
                   tuple(c - h - 20), tuple(c + h + 20), 1.3, rgb(146, 104, 76), "leather", 1)
        for s, n in ((-1, "r"), (1, "l")):
            b, ax = grip(s)
            st.vol("bracer_" + n, lambda P: bracer(P, s), tuple(b - 130), tuple(b + 150), 1.4, steel if s > 0 else rgb(116, 104, 100), "chrome" if s > 0 else "steel", 2, 0.7)
            if s > 0:
                st.vol("hand_l", fist, tuple(FIST - 100), tuple(FIST + 125), 1.3, lambda v: rgb(*SKIN) * (1 + 0.03 * noise(v, 40, 3))[:, None], "skin", 2, 0.35)
            w, R, k = hand_frame(s)
            base = rgb(*SKIN)
            end = V(*ARMS[s][4][:3])
            if s < 0:
                st.vol("hand_" + n, lambda P: sun(np.maximum(posed_hand(P, w, R, k, s, s > 0), local(P, w, R)[:, 2] - 12), cone(P, end - ax * 20, w - R[:, 2] * 8, 33, 31), 12), tuple(w - 185), tuple(w + 185), 1.3, lambda v: hand_colour(v, w, R, k, base, s), "skin")
            lo, hi = (min(0, s * 260), -150, -4), (max(0, s * 260), 115, 222)
            st.vol("boot_" + n, lambda P: boot(P, s), lo, hi, 1.4, lambda v: rgb(116, 80, 60) * ((0.62 + 0.38 * smooth01((v[:, 2] - 40) / 30)) * (1 + 0.12 * noise(v, 40, 3) + 0.05 * noise(v, 8, 4)))[:, None], "leather", 2, 0.65)
            st.vol("sole_" + n, lambda P: sole(P, s), lo, (hi[0], hi[1], 24), 1.4, rgb(40, 30, 26), "rubber")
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
