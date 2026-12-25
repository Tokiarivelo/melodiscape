"""Generation 11: Feo ("voice, sound" in Malagasy), a girl with two afro puffs, over-ear headphones and a music player. Original character: teal hoodie with a
quaver, navy joggers, high-top shoes, a vinyl record under her feet. The face is traced (`traced.py`), the rest read on the drawing.

~/.venvs/bpy/bin/python -m morpho.cast.gen11 - OUT.blend [--parts face,hair,phones,body] [--fine 1.0] [--only NAMES] [--skip NAMES]     (from ai/)
Frame: 1 unit = 1 pixel of the drawing (1024 x 1280); the soles at z = 0. The camera of the drawing looks down 4 degrees: read on the record, 110 high for 631 wide.
Two enlarged pictures were read: H, the head (768 x 768), and B, the body (828 x 828); every number written in H or B is a pixel of one of them.
"""
import argparse
import os

import bpy
import numpy as np
from scipy.spatial import cKDTree

from .. import figure
from ..drawnpaint import camera
from ..kit import V, bump, curve, ell, evaluate, mesh, noise, pchip, relax, smooth01, spline, ssub, sun
from .stage import Stage, column, frame, hand_colour, lathe, local, mix, posed_hand, rgb, ridge, rot
from .toy import poly
from .traced import Rows, Traced, closed, line, pose, relief

FACE_BOX = (365, 325, 662, 600)                                                     # the face on the drawing, for `morpho.facescore`
FACE_PARTS = {"right eye": (376, 385, 478, 478), "left eye": (546, 385, 650, 478), "brows": (385, 342, 640, 380), "nose": (480, 470, 545, 505), "mouth": (455, 515, 570, 562), "jaw": (376, 490, 650, 600)}
CAM = dict(az=0, el=4, centre=(0, 0, 544.5), span=1280, aspect=0.8, height=1280)
SEE = camera(CAM)[0]
HEAD, AT = pose(0, 0, -2.3), V(0, 0, 747.6)
HZ, HO = 768 / 624, V(200, 40)                                                      # the enlarged head in the drawing: scale, corner
BZ, BO = 1.2, V(130, 580)                                                           # the enlarged body
SKIN, TEAL, NAVY, CORAL, CREAM, HAIR, GOLD = (164, 101, 78), (31, 138, 146), (26, 30, 50), (240, 92, 82), (238, 230, 226), (30, 22, 25), (240, 184, 84)


def place(v):
    return v @ HEAD.T + AT


def to_head(P):
    """Head frame to picture H."""
    return (SEE(place(P))[:, :2] - HO) * HZ


def at_h(p, y):
    """The point of the head frame at depth y that picture H shows at p."""
    q = np.array([0.0, y, 0.0])
    for _ in range(5):
        e = np.asarray(p, float) - to_head(q[None])[0]
        q += [e[0] / HZ, 0, -e[1] / HZ]
    return q


# z: half width, front, back[, how full the front quarters, shift]; widths on the drawing's outline, depths after TripoSR's profile, its back shortened
BALD = [(-164, 14, -72, -18), (-157, 39, -90, 4, 2.4, 0), (-149, 59, -100, 28, 2.6, 0), (-140.6, 75, -107, 46, 2.7, 0), (-124, 98, -115, 76, 2.8, 0), (-108, 116, -120, 99, 2.8, 0), (-92, 127, -123, 116, 2.8, 0), (-75.6, 132, -125, 130, 2.7, 0),
        (-59, 136.5, -126, 142, 2.6, 0), (-27, 140, -125, 158, 2.4, 0), (0, 143, -124, 166), (45, 147, -128, 172), (90, 150, -131, 174), (130, 149, -130, 170), (165, 136, -118, 156), (192, 112, -94, 132), (211, 78, -60, 98), (222, 42, -24, 62), (227, 10, 8, 30)]
FACE = Traced(os.path.join(os.path.dirname(__file__), "gen11-face.json"), BALD, to_head, HZ, 2.2, SKIN)


def skin(P):
    return sun(FACE.skin_field(P), column(P, [(-262, 0, 12, 52, 58), (-238, 0, 12, 50, 58), (-206, 0, 18, 46, 49), (-180, 0, 20, 45, 45), (-90, 0, 22, 44, 46)], 2.0), 10)


# ---- hair: every curl a small ball with its own coil; a row of large ones was drawn along the forehead
def balls(P, c, soft=3.0):
    """Union of balls (x, y, z, r), each one cut by a shallow spiral so that it reads as a coil of hair, not as a berry."""
    c = np.asarray(c, float)
    d, i = cKDTree(c[:, :3]).query(P, k=min(5, len(c)))
    e = d - c[i, 3]
    o = np.argsort(e, 1)[:, 0]
    k = i[np.arange(len(P)), o]
    m = -soft * np.log(np.exp(-np.clip(e - e.min(1, keepdims=True), 0, 40) / soft).sum(1)) + e.min(1)
    q = P - c[k, :3]
    a = k * 2.4                                                                        # each coil turned its own way
    u, v = q[:, 0] * np.cos(a) + q[:, 1] * np.sin(a), -q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)
    t = np.arctan2(np.hypot(v, 0.8 * u - 0.6 * q[:, 2]), 0.8 * q[:, 2] + 0.6 * u)
    s = np.arctan2(v, 0.8 * u - 0.6 * q[:, 2])
    return m + 0.055 * c[k, 3] * np.abs(np.cos(3.2 * t + 0.5 * s)) ** 10


FRINGE = [(203, 365, 24), (222, 318, 35), (275, 285, 42), (340, 270, 45)]
FRINGE = FRINGE + [(768 - x, y, r) for x, y, r in FRINGE]
HAIRLINE = np.array([(0, 158), (25, 154), (45, 138), (62, 112), (74, 84), (84, 40), (95, 10), (112, -30), (135, -66), (180, -84)], float)      # azimuth from the front, height


def edge(P):
    return P[:, 2] - pchip(*HAIRLINE.T, np.degrees(np.arctan2(np.abs(P[:, 0]), -P[:, 1])))


def scalp(n=430):
    """Curls all over the skull, evenly thrown, larger in front; none below the hairline."""
    g = np.arange(n) + 0.5
    phi, th = np.arccos(1 - 2 * g / n), np.pi * (1 + 5 ** 0.5) * g
    d = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)
    t = np.linspace(20, 260, 400)
    P = np.stack([V(0, 15, 40) + a * t[:, None] for a in d]).reshape(-1, 3)
    f = evaluate(FACE.bald, P).reshape(n, -1)
    p = P.reshape(n, -1, 3)[np.arange(n), (f > 2).argmax(1)]
    p = p[edge(p) > 12]
    f = fringe()
    p = p[cKDTree(f[:, :3]).query(p)[0] > 25]                                        # room for the drawn row
    r = 19 + 3.0 * np.sin(np.arange(len(p)) * 2.1)
    return np.c_[p, r]


def fringe():
    out = []
    for x, y, r in FRINGE:
        q = FACE.lay(np.array([(x, y - 4)], float))[0]
        out.append((*(q + [0, -2, 0]), r / HZ * 0.98))
    return np.array(out)


PUFF = V(184, 72, 257)                                                              # H (158, 172): its middle, behind the headphones' band


def puff(k, n=44):
    g = np.arange(n) + 0.5
    phi, th = np.arccos(1 - 2 * g / n), np.pi * (1 + 5 ** 0.5) * g + (0 if k < 0 else 0.7)
    d = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)
    r = 26 + 3.6 * np.sin(np.arange(n) * 1.7 + k)
    return np.c_[PUFF * [k, 1, 1] + d * (69 + 3 * np.cos(np.arange(n) * 2.9))[:, None], r]


def hair_colour(v):
    return np.repeat(rgb(*HAIR)[None], len(v), 0) * (0.9 + 0.25 * noise(v, 22, 6))[:, None]


# ---- headphones, in the head's frame: a band over the head, a slider, a cup and its cushion
EAR_Y = 12.0


def arch(P, r0, dz, wide, thick, low):
    """A flat band bent over the head: half ellipse of half width r0, top `dz` over z = 115, down to `low`."""
    a = np.linspace(0, np.pi, 90)
    leg = np.linspace(low, 115, 12, endpoint=False)
    p = np.r_[np.c_[np.full(12, r0), leg], np.c_[r0 * np.cos(a), 115 + dz * np.sin(a)], np.c_[np.full(12, -r0), leg[::-1]]]
    d, i = cKDTree(p).query(P[:, [0, 2]])
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    e = np.stack([np.abs((P[:, [0, 2]] - p[i]) @ V(1, 0)[:2] * t[i, 1] - (P[:, 2] - p[i, 1]) * t[i, 0]) - thick, np.abs(P[:, 1] - EAR_Y) - wide], 1) + 5
    f = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 5
    return np.maximum(f, low - P[:, 2])


CUP_R = {k: frame((k * 0.985, -0.17, 0.0)) for k in (-1, 1)}                        # third axis: outwards, a little to the front


def cup_at(P, k, out):
    q = local(P, V(k * out, EAR_Y - 4, 5), CUP_R[k])
    return np.hypot(q[:, 0], q[:, 1]), q[:, 2], np.arctan2(q[:, 1], q[:, 0])


def plate(r, h, R, half, soft):
    e = np.stack([r - R, np.abs(h) - half], 1) + soft
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - soft


def cushion(P, k):
    r, h, a = cup_at(P, k, 158)
    d = np.hypot(np.maximum(np.abs(r - 47) - 9, 0), h * 0.82) - 15.5
    return d + 0.8 * np.abs(np.cos(a * 15)) ** 12 * smooth01((r - 40) / 20)              # stitched folds


def cup(P, k):
    r, h, _ = cup_at(P, k, 181)
    d = plate(r, h, 62, 16, 9)
    s, g, _ = cup_at(P, k, 203)
    d = sun(d, plate(s, g, 47, 15, 9), 3)
    return ssub(d, plate(s, g - 16, 33, 3.2, 1.5), 1.0)


def badge(P, k):
    """A cream disc in the cup, a quaver on it."""
    q = local(P, V(k * 203, EAR_Y - 4, 5), CUP_R[k])
    return plate(np.hypot(q[:, 0], q[:, 1]), q[:, 2] - 14, 31, 2.4, 1.2)


def badge_colour(k):
    def f(v):
        q = local(v, V(k * 203, EAR_Y - 4, 5), CUP_R[k])
        c = np.repeat(rgb(*CREAM)[None], len(v), 0)
        up, side = V(0, 0, 1), V(0, -k, 0)
        x, y = q @ (CUP_R[k].T @ side), q @ (CUP_R[k].T @ up)
        return mix(c, smooth01(0.5 - quaver(np.c_[x + 2, y], 0.62) / 1.2), rgb(*CORAL))
    return f


def slider(P, k):
    q = np.abs(P - V(k * 193, EAR_Y, 92)) - V(14, 21, 22) + 6
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - 6


def quaver(q, s=1.0):
    """Distance to an eighth note, about 56 high at scale 1, its middle on the origin; q (x right, y up)."""
    q = np.asarray(q, float) / s
    c, n = np.cos(0.42), np.sin(0.42)
    u, v = (q[:, 0] + 8) * c + (q[:, 1] + 20) * n, -(q[:, 0] + 8) * n + (q[:, 1] + 20) * c
    head = (np.hypot(u / 11.5, v / 8.2) - 1) * 9
    d = np.minimum(head, line(q, [(2, -17), (2, 10), (2, 31)], 2.3))
    return np.minimum(d, line(q, [(2, 29), (8, 20), (18, 12), (19, -1)], [4.0, 4.0, 3.4, 1.2])) * s


# ---- body
def b_px(P):
    """Figure to picture B."""
    return (SEE(P)[:, :2] - BO) * BZ


def at(bx, by, y):
    """The point of the figure at depth y that picture B shows at (bx, by)."""
    q = V(0.0, y, 500.0)
    for _ in range(7):
        e = V(bx, by) - b_px(q[None])[0]
        q = q + V(e[0], 0, -e[1]) / BZ
    return q


TRUNK = [(250, 0, 6, 115, 98), (271, 0, 6, 118, 100), (293, 0, 6, 119, 101), (307, 0, 6, 126, 107), (334, 0, 6, 125, 105), (378, 0, 6, 107, 93), (428, 0, 6, 102, 88), (477, 0, 7, 101, 85), (517, 0, 8, 92, 78), (544, 0, 10, 74, 66), (566, 0, 12, 54, 54)]
ARMS = {-1: [(-90, 10, 512, 42), (-126, 4, 454, 44), (-166, -10, 380, 46), (-205, -40, 371, 41), (-237, -72, 385, 35)], 1: [(90, 10, 512, 42), (130, 6, 470, 44), (160, 0, 416, 46), (181, -6, 362, 51), (192, -10, 324, 45)]}
CUFF = {-1: (V(-230, -64, 381), V(-252, -86, 396), 37), 1: (V(193, -10, 332), V(206, -13, 294), 39)}      # from, to, radius


def trunk(P):
    d = column(P, TRUNK, 2.2)
    rib = P[:, 2] - 293 - 0.045 * P[:, 1]
    d = d + 1.6 * bump(rib, 2.0) - 0.8 * np.abs(np.cos(np.arctan2(P[:, 0], P[:, 1]) * 46)) * smooth01((-rib - 4) / 4)               # the ribbed hem
    return d + 2.2 * ridge(P, 120, 4, (1.0, 1.0, 0.4)) * smooth01((400 - P[:, 2]) / 50) * smooth01((rib - 2) / 14)


HOOD = [(0, -94, 516, 15), (32, -91, 528, 20), (67, -69, 543, 25), (90, -22, 552, 28), (88, 34, 558, 31), (50, 74, 560, 35), (0, 88, 558, 38)]
HOOD = np.array(HOOD + [(-x, y, z, r) for x, y, z, r in HOOD[-2:0:-1]] + HOOD[:1], float)


def hood(P):
    """The hood lying round the neck: a thick fold in front, its bag on the back."""
    d = curve(P, HOOD, 70)
    bag = sun(ell(P, (0, 90, 514), (90, 46, 60)), ell(P, (0, 110, 480), (56, 30, 40)), 18)
    d = sun(d, bag, 16)
    neck = column(P, [(460, 0, 12, 50, 52), (535, 0, 14, 53, 54), (575, 0, 16, 68, 64), (640, 0, 18, 90, 84)], 2.0)
    d = ssub(d, neck, 8)
    return d + 1.7 * ridge(P, 70, 8, (0.8, 1, 0.5)) * smooth01((P[:, 1] - 20) / 40)


def sleeve(P, k):
    a, b, _ = CUFF[k]
    ax = (b - a) / np.linalg.norm(b - a)
    r = curve(P, ARMS[k], 24)
    w = r + 3.6 * ridge(P, 74, 7 + k, (0.8, 1, 1.4)) * smooth01((470 - P[:, 2]) / 60) - 1.5
    return np.maximum(w, (P - a) @ ax)


VEE = np.array([(372, -60), (380, 18), (458, 88), (537, 18), (545, -60)], float)


def hoodie(P):
    s = trunk(P)
    s = np.maximum(s, -np.maximum(column(P, [(180, 0, 6, 104, 86), (285, 0, 6, 104, 86)], 2.2), P[:, 2] - 274))      # hollow under the hem
    neck = column(P, [(470, 0, 10, 46, 46), (560, 0, 12, 52, 50), (640, 0, 14, 60, 56)], 2.0)
    for k in (-1, 1):
        w = sleeve(P, k)
        s = sun(s, w, 9) + 1.6 * bump(np.abs(P[:, 0]) - 92 + 0.16 * (P[:, 2] - 470), 1.8) * (P[:, 2] > 410) * (np.abs(w) < 12)     # the armhole's seam
    v = np.maximum(np.maximum(poly(*b_px(P).T, VEE) / BZ, P[:, 1] - 10), 506 - P[:, 2])          # open in front, down to where the hood crosses
    return ssub(s, np.minimum(neck, v), 3)


def cuff(P, k):
    a, b, r = CUFF[k]
    n = np.linalg.norm(b - a)
    q = local(P, a, frame((b - a) / n))
    h, p = q[:, 2], np.hypot(q[:, 0], q[:, 1])
    e = np.stack([np.abs(p - (r - 5.5 - 0.08 * h)) - 6.5, np.abs(h - n / 2) - n / 2], 1) + 5
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 5 - 0.7 * np.abs(np.cos(np.arctan2(q[:, 1], q[:, 0]) * 20)) * smooth01(e[:, 0] / 3)


def on_front(d2, high, round_=4.0):
    """A thin part on the front of the hoodie; d2(q): its drawn outline in B's pixels."""
    return lambda P: np.maximum(relief(P, None, trunk(P), d2(b_px(P)) / BZ, high, round_), P[:, 1])


POCKET = closed([(387, 286), (387, 286), (458, 285), (530, 286), (530, 286), (551, 330), (576, 382), (576, 382), (520, 391), (458, 395), (396, 391), (340, 382), (340, 382), (364, 330)], 240)
note = lambda q: quaver(np.c_[q[:, 0] - 457, 207 - q[:, 1]], 1.42)


def cord(P, k):
    """Falls straight from its eyelet in the hood, in front of the hoodie."""
    p = cord_way(k)
    return sun(curve(P, np.c_[p, np.full(len(p), 5.2)], 20), ell(P, p[-1], (6.2, 6.2, 9)), 2)


_WAY = {}


def cord_way(k):
    if k not in _WAY:
        way = [(419, 88), (418.5, 100), (418, 112), (417.5, 135), (417.5, 158), (418, 179)] if k < 0 else [(497, 88), (497.5, 100), (498, 112), (498.5, 135), (499, 158), (499, 178)]
        y = np.arange(-200, 40, 1.0)
        first = lambda f, a: y[np.flatnonzero(evaluate(f, np.stack([at(*a, t) for t in y])) < 0)[0]]
        both = lambda P: np.minimum(trunk(P), hood(P))
        y0 = [first(both, a) - (0 if i == 0 else 4.5) for i, a in enumerate(way)]
        hang = np.linspace(y0[2], y0[-1], 4)                                         # from the hood's edge it hangs, it does not climb back up the chest
        _WAY[k] = np.array([at(*a, d if i < 2 else min(d, hang[i - 2])) for i, (a, d) in enumerate(zip(way, y0))])
    return _WAY[k]


# ---- the player and the hand that holds it
P_AT, P_R = V(-291, -104, 497), rot(x=-6, y=-6.5, z=-6)
P_HALF = V(43, 11, 66)
WHEEL = V(2, -11, -32)


def rounded(q, h, r, thick, soft=3.0):
    """A slab with round corners in x-z, half sizes h, its thickness along y."""
    e = np.abs(q[:, [0, 2]]) - np.array(h) + r
    d = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - r
    f = np.stack([d, np.abs(q[:, 1]) - thick], 1) + soft
    return np.linalg.norm(np.maximum(f, 0), axis=1) + np.minimum(f.max(1), 0) - soft


def player(P):
    q = local(P, P_AT, P_R)
    d = rounded(q, (43, 66), 11, 11, 4)
    d = ssub(d, rounded(q - V(0, -12, 20), (33, 34), 4, 3, 1), 0.8)
    return ssub(d, plate(np.hypot(q[:, 0] - WHEEL[0], q[:, 2] - WHEEL[2]), q[:, 1] + 12, 22, 2.6, 1), 0.8)


def screen_colour(v):
    q = local(v, P_AT, P_R) - V(0, 0, 20)
    c = np.repeat(rgb(16, 18, 32)[None], len(v), 0)
    for i, h in enumerate((18, 36, 56, 40, 27, 46, 24)):
        x = -25.5 + 8.5 * i
        m = np.maximum(np.abs(q[:, 0] - x) - 2.9, np.maximum(-28 - q[:, 2], q[:, 2] + 28 - h))
        mix(c, smooth01(0.5 - m / 1.0), rgb(86, 226, 212))
    return c


def wheel_colour(v):
    q = local(v, P_AT, P_R) - WHEEL
    c = np.repeat(rgb(*CREAM)[None], len(v), 0)
    return mix(c, smooth01(0.5 - (np.hypot(q[:, 0], q[:, 2]) - 8.5) / 1.0), rgb(*CORAL))


GRIP = [[(-258, -78, 453, 14), (-313, -80, 470, 13), (-341, -99, 475, 12.4), (-329, -121, 472, 12), (-299, -126, 471, 10.5)], [(-258, -78, 437, 14), (-312, -80, 447, 13.2), (-340, -98, 451, 12.6), (-326, -121, 448, 12.2), (-295, -127, 448, 10.6)],
        [(-259, -78, 422, 14), (-306, -80, 425, 13), (-333, -96, 428, 12.2), (-320, -119, 426, 11.8), (-291, -125, 427, 10.2)], [(-258, -80, 410, 13), (-294, -80, 406, 12), (-319, -94, 407, 11.2), (-308, -115, 406, 10.8), (-284, -121, 408, 9.4)]]
GRIP_THUMB = [(-247, -78, 418, 18), (-239, -98, 436, 15.5), (-243, -118, 453, 13), (-256, -126, 470, 11)]


def holding(P):
    """Her right hand: the palm behind the player, four fingers round its edge, the thumb in front."""
    d = sun(ell(P, (-268, -78, 427), (40, 21, 40)), curve(P, [(*(CUFF[-1][1] - 14 * V(-0.65, -0.6, 0.46)), 25), (-258, -86, 411, 27)], 6), 14)
    f = None
    for J in GRIP:
        e = curve(P, J, 16)
        f = e if f is None else sun(f, e, 0.8)
    d = sun(d, f, 6)
    d = sun(d, curve(P, GRIP_THUMB, 14), 8)
    d = ssub(d, rounded(local(P, P_AT, P_R), (43.6, 66.6), 11, 11.6, 4), 1.0)         # the player's own room
    for c, r in grip_nails():
        d = np.minimum(d, ell(P, c, r))
    return d


def grip_nails():
    return [((J[-1][0] + 1, J[-1][1] - J[-1][3] * 0.80, J[-1][2] + (0.5 if J is not GRIP_THUMB else 1)), (6.2, 2.0, 4.6)) for J in [*GRIP, GRIP_THUMB]]


def flesh(v):
    c = np.repeat(rgb(*SKIN)[None], len(v), 0) * (1 + 0.04 * noise(v, 45, 5))[:, None]
    for n, r in grip_nails():
        mix(c, smooth01((1.12 - np.sqrt((((v - n) / r) ** 2).sum(1))) / 0.1), rgb(214, 142, 118))
    return c


# her left hand hangs open, the back of it to the front
WRIST = V(208, -14, 287)
_up = V(-0.20, 0.06, 0.98) / np.linalg.norm((-0.20, 0.06, 0.98))
_back = V(0.45, -0.89, 0.0) - _up * (V(0.45, -0.89, 0.0) @ _up)
_back /= np.linalg.norm(_back)
WRIST_R, HAND = np.stack([_back, np.cross(_up, _back), _up], 1), 0.98


def left_hand(P):
    return posed_hand(P, WRIST, WRIST_R, HAND, 1, pose="open")


# ---- the cable, from the cup to the player
def cable():
    a = place(V(-176, EAR_Y - 2, -56)[None])[0]
    pts = [a + [0, 0, 6], a - [0, 0, 14]]
    for (px, py), y in (((321, 545), -8), ((306, 580), -26), ((280, 604), -50), ((244, 610), -74), ((206, 611), -92), ((186, 611), -100), ((174, 616), -104)):
        pts.append(at((px - BO[0]) * BZ, (py - BO[1]) * BZ, y))
    top = P_AT + P_R @ V(-31, 0, 66)
    return np.array(pts + [top + P_R @ V(0, 0, 3), top + P_R @ V(0, 0, -4)])


def cord_plug(P):
    top, a = P_AT + P_R @ V(-31, 0, 66), place(V(-176, EAR_Y - 2, -56)[None])[0]
    q = local(P, top + P_R @ V(0, 0, 1), P_R)
    r = a - P
    return np.minimum(plate(np.hypot(q[:, 0], q[:, 1]), q[:, 2], 6.4, 5, 2.5), plate(np.hypot(r[:, 0], r[:, 1]), r[:, 2] - 4, 7.5, 13, 3))


# ---- legs
def trousers(P):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    d = column(Q, [(97, 66, 2, 49, 47), (104, 66, 2, 53, 50), (118, 67, 2, 60, 55), (137, 67, 3, 64, 58), (158, 65, 3, 57, 55), (200, 68, 4, 63, 60), (232, 60, 5, 55, 58), (270, 48, 6, 50, 54)], 2.1)
    d = np.maximum(d, -(Q[:, 0] - 6 * smooth01((236 - P[:, 2]) / 24)))
    fold = 2.8 * bump(Q[:, 2] - 146 - 9 * np.sin(np.arctan2(Q[:, 0] - 62, -Q[:, 1]) * 1.5), 5) + 2.2 * ridge(P, 95, 9, (0.5, 0.5, 1.2)) * smooth01((230 - P[:, 2]) / 60)
    a = np.arctan2(Q[:, 1] - 4, Q[:, 0] - 61)
    return d + fold - 1.6 * smooth01((0.43 - np.abs(a + 0.2)) / 0.04) * (P[:, 2] > 108)


def trousers_colour(v):
    c = np.repeat(rgb(*NAVY)[None], len(v), 0) * (1 + 0.05 * noise(v, 5, 2))[:, None]
    a = np.arctan2(v[:, 1] - 4, np.abs(v[:, 0]) - 61)
    return mix(c, smooth01((0.425 - np.abs(a + 0.2)) / 0.02) * (v[:, 2] > 109), rgb(*CORAL))


def shoe_q(P, k):
    return local(P * [k, 1, 1], (80, 4, 0), rot(z=9))


def sole_plan(q, grow=0.0):
    p = np.c_[q[:, :2], 0 * q[:, 2]]
    return curve(p, [(3, -48, 0, 61), (1, -14, 0, 56), (0, 22, 0, 48), (0, 34, 0, 47)], 10) - grow


def slab(q, z0, z1, grow, soft=4):
    e = np.stack([sole_plan(q, grow), np.maximum(z0 - q[:, 2], q[:, 2] - z1)], 1) + soft
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - soft


def tongue(q, more=0.0):
    e = np.stack([np.abs(q[:, 0]) - 31, np.abs(q[:, 1] + 58 - 0.16 * (q[:, 2] - 95)) - 8 - more, np.abs(q[:, 2] - 96) - 28], 1) + 7
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 7


def shoe(P, k):
    q = shoe_q(P, k)
    d = ell(q, (3, -50, 32), (58, 59, 44))
    d = sun(d, curve(q, [(1, -46, 52, 46), (0, -34, 84, 38)], 6), 12)                  # the instep, up to the tongue
    d = sun(d, column(q, [(14, 0, 14, 49, 48), (60, 0, 12, 47, 46), (86, 0, 8, 47, 47), (100, 0, 8, 46, 46)], 2.1), 16)
    d = ssub(d, column(q, [(84, 0, 10, 40, 40), (130, 0, 10, 46, 46)], 2.0), 3)
    d = np.maximum(d, np.maximum(16 - q[:, 2], sole_plan(q, -1.5)))
    return sun(d, tongue(q), 2.5) - 1.5 * smooth01((panel(q) + 1.2) / 2.4)


def panel(q):
    """> 0 on the coral pieces: the toe and the two sides of the lacing."""
    toe = np.minimum(-70 - q[:, 1] + 0.05 * np.abs(q[:, 0]) + 0.35 * (q[:, 2] - 40), 46 - np.hypot(q[:, 0] - 3, (q[:, 2] - 50) * 1.3))
    side = np.minimum(np.minimum(q[:, 1] + 78 - 0.35 * (q[:, 2] - 40), 6 - q[:, 1] - 0.7 * (q[:, 2] - 60)), np.minimum(np.abs(q[:, 0]) - 20, np.minimum(q[:, 2] - 38 - 0.15 * q[:, 1], 92 - q[:, 2])))
    return np.maximum(toe, side)


def shoe_colour(k):
    def f(v):
        c = np.repeat(rgb(*CREAM)[None], len(v), 0) * (1 + 0.03 * noise(v, 40, 3))[:, None]
        g = panel(shoe_q(v, k))
        mix(c, smooth01((g + 0.6) / 1.2), rgb(*CORAL))
        return mix(c, 0.35 * bump(g - 3.2, 0.8), rgb(120, 34, 32))
    return f


def laces(k):
    """Five crossed laces from the toe up the instep, each point laid down on the shoe along its own way in."""
    out = []
    R, way = rot(z=9).T, V(0, 0.62, -0.78)
    for t in np.linspace(0, 1, 5):
        for m in (-1, 1):
            x = np.linspace(-25, 25, 9)
            p = np.c_[x, -92 + 34 * t + m * x * 0.06, 78 + 36 * t + m * x * 0.10] - way * 30
            for _ in range(60):
                p = p + np.outer(np.maximum(evaluate(lambda P: shoe(P, 1), p @ R + V(80, 4, 0)) - 2.0, 0) * 0.7, way)
            out.append(np.c_[(p @ R + V(80, 4, 0)) * [k, 1, 1], np.full(9, 3.0)])
    return out


# ---- the record under her feet
def record_colour(v):
    r, a = np.hypot(v[:, 0], v[:, 1]), np.arctan2(v[:, 1], v[:, 0])
    up = v[:, 2] > -3
    c = np.repeat(rgb(22, 21, 26)[None], len(v), 0)
    mix(c, up * 0.45 * smooth01((np.cos(2 * a + 0.6) - 0.55) / 0.4), rgb(74, 72, 84))                                              # the two sheens of a record
    mix(c, up * (r < 82), rgb(*CORAL))
    mix(c, up * bump(r - 76, 1.4), rgb(*CREAM))
    mix(c, up * (r < 9), rgb(*GOLD))
    return c


def build(_, out, parts=(), fine=1.0, only=(), skip=()):
    st = Stage(parts)
    st.only, st.skip = only, skip

    def head(name, f, lo, hi, step, col, mat, smooth=2):
        if not st.takes(name):
            return
        v, t = mesh(f, lo, hi, step / fine)
        v = relax(v, t, smooth) if smooth else v
        figure.add(name, place(v), t, col(v) if callable(col) else rgb(*col), mat)
    around = lambda pts, k: (tuple(np.min(pts, 0) - k), tuple(np.max(pts, 0) + k))
    coral = lambda v: rgb(*CORAL) * (1 + 0.03 * noise(v, 50, 2))[:, None]
    cream = lambda v: rgb(*CREAM) * (1 + 0.03 * noise(v, 50, 5))[:, None]
    if st.want("face"):
        head("head", skin, (-190, -172, -262), (190, 200, 245), 1.6, FACE.colour, "toyskin")
        for s in ("r", "l"):
            c = FACE.ball[s][0]
            head("eye_" + s, lambda P: FACE.eyeball(P, s), tuple(c - [58, 42, 58]), tuple(c + [58, 48, 58]), 0.75, lambda v: FACE.eye_colour(v, s), "toyeye", 1)
        for name, f, col, pts in FACE.lines():
            head(name, f, *around(pts, 9), 0.6, col, "toyhair" if name[:4] == "brow" else "paint", 2)
        st.say("face")
    if st.want("hair"):
        c = np.r_[scalp(), fringe()]
        cap = lambda P: np.maximum(np.maximum(FACE.bald(P) - 9, P[:, 2] - 196), 0.7 * (12 - edge(P)))                 # no skin shows between two curls
        head("hair", lambda P: np.minimum(balls(P, c), cap(P)), (-225, -185, -110), (225, 215, 275), 1.7, hair_colour, "toyhair", 1)
        for k, n in ((-1, "r"), (1, "l")):
            b = puff(k)
            core = lambda P: np.minimum(balls(P, b), ell(P, PUFF * [k, 1, 1], (74, 74, 74)))
            m = PUFF * [k, 1, 1]
            head("puff_" + n, core, tuple(m - 104), tuple(m + 104), 1.5, hair_colour, "toyhair", 1)
            r = frame(V(k * 0.74, 0.18, 0.62))
            tie = lambda P: np.hypot(np.hypot(*local(P, V(k * 128, 46, 192), r)[:, :2].T) - 33, local(P, V(k * 128, 46, 192), r)[:, 2] * 0.8) - 9.5
            head("tie_" + n, tie, tuple(V(k * 128, 46, 192) - 52), tuple(V(k * 128, 46, 192) + 52), 1.2, TEAL, "cotton", 1)
        st.say("hair")
    if st.want("phones"):
        head("phones_band", lambda P: arch(P, 190, 155, 19, 11, 70), (-210, -20, 64), (210, 44, 290), 1.2, coral, "rubber", 1)
        head("phones_pad", lambda P: np.maximum(arch(P, 169, 137, 16, 8.5, 100), 128 - P[:, 2]), (-190, -16, 118), (190, 40, 270), 1.2, cream, "cotton", 1)
        for k, n in ((-1, "r"), (1, "l")):
            box = lambda a, b, r: ((min(k * a, k * b), EAR_Y - r, 5 - r), (max(k * a, k * b), EAR_Y + r, 5 + r))
            head("phones_slider_" + n, lambda P: slider(P, k), (min(k * 176, k * 210), -14, 66), (max(k * 176, k * 210), 38, 118), 1.0, coral, "rubber", 1)
            head("phones_cushion_" + n, lambda P: cushion(P, k), *box(122, 200, 84), 1.1, cream, "cotton", 1)
            head("phones_cup_" + n, lambda P: cup(P, k), *box(150, 236, 80), 1.0, coral, "rubber", 1)
            head("phones_badge_" + n, lambda P: badge(P, k), *box(196, 234, 42), 0.6, badge_colour(k), "rubber", 1)
        p = cable()
        st.vol("cable", lambda P: curve(P, np.c_[p, np.full(len(p), 4.0)], 90), *around(p, 10), 0.9, coral, "rubber", 1)
        st.vol("cable_plugs", cord_plug, *around(p[[0, 1, -1, -2]], 20), 0.8, rgb(206, 66, 60), "rubber", 1)
        st.say("headphones")
    if st.want("body"):
        teal = lambda v: rgb(*TEAL) * (1 + 0.04 * noise(v, 80, 2) + 0.03 * noise(v, 5, 3))[:, None]
        st.vol("hoodie", hoodie, (-290, -130, 236), (250, 130, 590), 1.6 / fine, teal, "cotton", 2, 0.45)
        st.vol("hood", hood, (-140, -130, 440), (140, 165, 660), 1.4, teal, "cotton", 2, 0.4)
        front = (-125, -140, 240), (130, 20, 560)
        st.vol("pocket", on_front(lambda q: poly(*q.T, POCKET), 5.0, 3.0), *front, 1.2, teal, "cotton", 2, 0.2)
        st.vol("note", on_front(note, 4.6, 3.0), (-45, -130, 360), (45, -40, 500), 0.7, coral, "rubber", 1)
        for k, n in ((-1, "r"), (1, "l")):
            a, b, r = CUFF[k]
            st.vol("cuff_" + n, lambda P: cuff(P, k), *around(np.array([a, b]), r + 14), 1.1, teal, "cotton", 2, 0.3)
            c = cord_way(k)[[0, -1]].mean(0)
            st.vol("cord_" + n, lambda P: cord(P, k), tuple(c - [22, 45, 62]), tuple(c + [22, 40, 58]), 0.8, cream, "cotton", 1)
            lo, hi = (min(0, k * 170), -130, -4), (max(0, k * 170), 80, 140)
            st.vol("shoe_" + n, lambda P: shoe(P, k), lo, hi, 1.2, shoe_colour(k), "leather", 1, 0.3)
            st.vol("sole_" + n, lambda P: slab(shoe_q(P, k), 0, 17, 1.5), lo, (*hi[:2], 24), 1.1, rgb(70, 176, 182), "rubber", 1)
            st.vol("midsole_" + n, lambda P: slab(shoe_q(P, k), 14, 33, 2.5) + 0.8 * bump(P[:, 2] - 24, 1), lo, (*hi[:2], 40), 1.1, cream, "rubber", 1)
            for i, p in enumerate(laces(k)):
                st.vol("lace_%s_%d" % (n, i), lambda P: curve(P, p, 12), *around(p[:, :3], 6), 0.8, cream, "cotton", 1)
        st.vol("hand_r", holding, (-366, -150, 380), (-210, -45, 515), 0.9, flesh, "toyskin", 2, 0.4)
        st.vol("hand_l", left_hand, tuple(WRIST - [70, 75, 145]), tuple(WRIST + [80, 75, 30]), 0.8, lambda v: hand_colour(v, WRIST, WRIST_R, HAND, rgb(*SKIN), 1, "open"), "toyskin", 2, 0.4)
        box = around(P_AT + np.array([(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]) * P_HALF @ P_R.T, 8)
        st.vol("player", player, *box, 0.9, coral, "rubber", 1)
        st.vol("player_screen", lambda P: rounded(local(P, P_AT, P_R) - V(0, -9.6, 20), (32.4, 33.4), 3.6, 1.6, 0.5), *box, 0.6, screen_colour, "toyeye", 1)
        st.vol("player_wheel", lambda P: plate(np.hypot(*(local(P, P_AT, P_R) - WHEEL)[:, [0, 2]].T), local(P, P_AT, P_R)[:, 1] + 11.5, 20.5, 3.4, 2), *box, 0.7, wheel_colour, "rubber", 1)
        st.vol("trousers", trousers, (-135, -80, 92), (135, 85, 275), 1.4 / fine, trousers_colour, "cotton", 2, 0.5)
        n = 150
        rr = np.linspace(252, 0.5, n)
        groove = -1.5 * (np.abs(np.sin(rr / 1.9)) ** 2) * (rr > 90) * (np.abs(rr - 205) > 4) * (np.abs(rr - 150) > 4) + 1.2 * (rr < 82)
        prof = [(0.5, -27)] + [(r, -27) for r in np.linspace(20, 257, 20)] + [(261, -24), (263, -13), (261, -3), (257, 0)] + list(zip(rr, groove))
        st.solid("plinth", lathe(prof, (0, 0, 0), 280), record_colour, "lacquer")
        st.say("body")
    bpy.context.scene["rig"] = "left"
    c = (0, 0, 760)
    st.save(out, {"draw": (0, 4, (0, 0, 544.5), 1280, 0.8), "front": (0, 4, (0, 0, 548), 1290, 0.8), "face": (0, 4, (0, 0, 735), 420, 1.2), "face_side": (90, 3, c, 620, 1.2), "face_quarter": (38, 3, c, 560, 1.2),
                  "head": (0, 4, (0, 0, 820), 700, 1.1), "back": (180, 4, (0, 0, 548), 1290, 0.8), "side": (90, 4, (0, 0, 548), 1290, 0.8), "quarter": (42, 4, (0, 0, 548), 1290, 0.8), "other": (-50, 4, (0, 0, 548), 1290, 0.8), "chest": (0, 4, (-20, 0, 440), 420, 1.2),
                  "hand": (-15, 6, (-280, -100, 460), 260, 1.0), "open_hand": (20, 4, (212, -14, 250), 240, 1.0), "shoes": (15, 18, (0, -20, 50), 420, 1.5)}, "gen11")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="", help="beginnings of names: hoodie,cuff")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    build(a.sheet, a.out, [p for p in a.parts.split(",") if p], a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)))
