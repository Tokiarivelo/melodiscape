"""Generation 9: Ondin, the lighthouse keeper. Original character: teal rain hat, yellow coat, brass lantern on a chain. The face is traced (`traced.py`).

~/.venvs/bpy/bin/python -m morpho.cast.gen9 - OUT.blend [--parts head,hat,body,lantern] [--fine 1.0]     (from ai/)
Frame: 1 unit = 1 pixel of the drawing at twice its size (1024 x 1280); the soles at z = 0. The camera of the drawing looks down 8 degrees.
"""
import argparse
import os

import bpy
import numpy as np

from .. import figure
from ..drawnpaint import camera
from ..kit import V, bump, curve, ell, evaluate, mesh, noise, pchip, relax, smooth01, spline, ssub, sun
from .stage import Stage, box, column, disc, frame, lathe, local, rgb, ridge, ring, rot
from .toy import poly, surf
from .traced import Rows, Traced, closed, line, pose, relief

FACE_BOX = (330, 230, 780, 590)                                                    # the face on the drawing, for `morpho.facescore`
FACE_PARTS = {"right eye": (388, 385, 478, 472), "left eye": (545, 380, 648, 468), "brows": (380, 330, 645, 382), "mouth": (480, 495, 555, 530), "jaw": (385, 480, 690, 575)}
CAM = dict(az=0, el=8, centre=(-28, 0, 511), span=1280, aspect=0.8, height=1280)
SEE = camera(CAM)[0]
HEAD, AT = pose(-13, -2.6, -5), V(4, 0, 724)
ZOOM, OX, OY = 1.28, 100, 20                                                       # the enlarged head picture in the drawing
TEAL, YELLOW, HAIR = (34, 104, 106), (242, 180, 48), (104, 46, 34)
BRASS, BROWN, BLACK = (132, 98, 52), (92, 46, 38), (30, 30, 34)


def place(v):
    return v @ HEAD.T + AT


def to_head(P):
    """Head frame to the enlarged picture."""
    q = SEE(place(P))[:, :2]
    return (q - [OX, OY]) * ZOOM


# z: half width, front, back; the outlines of the drawing for the widths, TripoSR's profile for the depths
# last two: how full the cheeks are, and the jaw's shift to the image's left (the drawing's two outlines are not even)
BALD = [(-140, 16, -78, -10, 2.2, -12), (-133, 58, -100, 24, 2.6, -12), (-121, 88, -112, 52, 3.0, -11), (-105, 111, -121, 84, 3.0, -10), (-90, 125, -126, 108, 3.0, -9), (-70, 138, -129, 130, 2.9, -7), (-40, 152, -129, 152, 2.5, -3), (0, 165, -126, 172),
        (45, 176, -131, 184), (90, 180, -128, 184), (130, 182, -132, 182), (180, 176, -120, 174), (222, 150, -92, 150), (252, 106, -54, 108), (272, 52, -8, 60), (280, 12, 14, 36)]
FACE = Traced(os.path.join(os.path.dirname(__file__), "gen9-face.json"), BALD, to_head, ZOOM)

# ---- ears: the drawn outline on a plate hinged at the head's side
EAR_AT, EAR_R = V(160, 18, -8), rot(z=34)


def ear_plane():
    """The drawing's pixels to the ear's plate (x outwards, z up), through the drawing's camera."""
    g = np.array([(0, 0), (50, 0), (0, 50), (50, 50)], float)
    px = to_head(np.stack([g[:, 0], 0.1 * g[:, 0] - 6, g[:, 1]], 1) @ EAR_R.T + EAR_AT) / ZOOM + [OX, OY]
    M = np.linalg.lstsq(np.c_[px, np.ones(4)], g, rcond=None)[0]
    return lambda pts: np.c_[np.array(pts, float), np.ones(len(pts))] @ M


ON_EAR = ear_plane()
EAR = closed(ON_EAR([(706, 384), (722, 382), (736, 382), (749, 388), (757, 401), (762, 420), (760, 441), (752, 458), (740, 471), (722, 483), (702, 488), (683, 488), (672, 470), (676, 430), (690, 394)]))
HELIX = ON_EAR([(712, 407), (722, 403), (735, 402), (745, 411), (749, 426), (745, 446)])                # the fold inside the rim
CONCHA = closed(ON_EAR([(700, 420), (714, 417), (726, 422), (732, 435), (727, 448), (714, 456), (699, 459), (690, 440)]))


def ear_at(P):
    q = (np.c_[np.abs(P[:, 0]), P[:, 1:]] - EAR_AT) @ EAR_R                              # x along the plate, outwards; -y its face
    f = q[:, [0, 2]]
    return q, poly(*f.T, EAR), line(f, HELIX, [1, 2, 2.5, 2.5, 2, 1]), poly(*f.T, CONCHA)


def ear(P):
    q, d2, h, c = ear_at(P)
    y = q[:, 1] - 0.10 * q[:, 0]
    dome = 12 * np.sqrt(np.clip(1 - (1 - np.clip(-d2 / 12, 0, 1)) ** 2, 0, 1))
    cut = 5.0 * np.exp(-(np.maximum(h, 0) / 4.5) ** 2) + 9.0 * smooth01(-c / 9 + 0.15)
    return np.maximum(np.maximum(0.8 * (-y - dome + cut), y - dome), d2 * 0.8)


def skin(P):
    d = FACE.skin_field(P)
    near = np.abs(P[:, 0]) > 110
    if near.any():
        d[near] = sun(d[near], ear(P[near]), 7)
    return sun(d, column(P, [(-235, 0, 20, 56, 54), (-60, 0, 20, 52, 54)], 2.0), 12)


def skin_colour(v):
    c = FACE.colour(v)
    q, d2, h, k = ear_at(v)
    on = smooth01((4 - d2) / 4) * (np.abs(v[:, 0]) > 140) * smooth01((6 - q[:, 1]) / 6)
    m = on * (0.42 * np.exp(-(np.maximum(h, 0) / 5) ** 2) + 0.44 * smooth01(-k / 8 + 0.2))
    return c * (1 - np.outer(m, [0.14, 0.42, 0.52]))


# ---- hair: the fringe traced lock by lock, a mass behind
F = lambda *p: closed([((x - OX) * ZOOM, (y - OY) * ZOOM) for x, y in p], 200)
#        outline on the drawing (a point twice is a tip); how thick; the line its strands follow
LOCKS = [("side_r", F((420, 235), (380, 262), (345, 292), (327, 340), (328, 380), (338, 415), (354, 445), (370, 462), (387, 474), (387, 474), (384, 440), (377, 410), (376, 380), (384, 330), (400, 280), (430, 240)), 21,
          [(400, 240), (360, 320), (358, 400), (386, 474)]),
         ("temple_r", F((430, 232), (388, 275), (370, 320), (364, 360), (372, 392), (382, 401), (382, 401), (388, 380), (391, 350), (396, 320), (404, 290), (440, 240)), 26,
          [(430, 235), (385, 310), (382, 401)]),
         ("small", F((470, 228), (425, 236), (400, 262), (398, 296), (404, 310), (412, 315), (412, 315), (419, 300), (430, 286), (447, 272), (460, 264), (480, 240)), 27, [(460, 235), (418, 275), (412, 315)]),
         ("swoop", F((450, 225), (450, 250), (459, 270), (472, 292), (490, 312), (514, 331), (542, 344), (564, 350), (577, 348), (577, 348), (570, 334), (556, 317), (540, 298), (527, 280), (519, 255), (520, 225)), 30,
          [(480, 228), (492, 280), (530, 325), (577, 348)]),
         ("fringe", F((505, 225), (522, 270), (537, 283), (560, 287), (590, 312), (620, 330), (645, 342), (664, 366), (684, 384), (700, 384), (722, 340), (712, 280), (660, 230)), 24,
          [(520, 228), (570, 275), (640, 325), (690, 380)]),
         ("side_l", F((640, 235), (640, 300), (652, 338), (668, 366), (677, 392), (677, 425), (672, 453), (672, 453), (687, 449), (700, 439), (702, 445), (702, 445), (711, 430), (716, 408), (719, 389), (729, 366), (738, 335), (738, 285), (720, 240)), 29,
          [(680, 240), (695, 330), (697, 400), (686, 449)])]


def strands(q, guide, step=15.0):
    """0 on a strand, 1 in the groove between two, along a guide."""
    g = [((x - OX) * ZOOM, (y - OY) * ZOOM) for x, y in guide]
    a = spline(np.array(g, float), 40)
    d, side = np.full(len(q), 1e9), np.ones(len(q))
    for p0, p1 in zip(a[:-1], a[1:]):
        e = p1 - p0
        t = np.clip(((q - p0) @ e) / (e @ e + 1e-9), 0, 1)
        w = q - p0 - t[:, None] * e
        r = np.linalg.norm(w, axis=1)
        k = r < d
        d[k], side[k] = r[k], np.sign(e[0] * w[k, 1] - e[1] * w[k, 0])
    return np.abs(np.cos(np.pi * d * side / ZOOM / step)) ** 6


def lock(k):
    _, out, high, guide = LOCKS[k]

    def f(P):
        q = to_head(P)
        b = FACE.bald(P)
        d2 = np.maximum(poly(*q.T, out) / ZOOM, np.maximum(P[:, 1] - 4 + 58 * smooth01((40 - P[:, 2]) / 64), P[:, 2] - 215))        # it stops before the ear and under the hat
        return 0.5 * (relief(P, q, b, d2, high, 15, 6) + 1.5 * strands(q, guide) * smooth01((b - 6) / 8))
    return f


def mass(P):
    """The hair behind the fringe: a thick shell on the skull, cut along a hairline that turns round the ears."""
    b = FACE.bald(P)
    a = np.degrees(np.arctan2(np.abs(P[:, 0]), -P[:, 1]))
    low = pchip(*np.array([(0, 178), (30, 170), (52, 120), (70, 46), (84, 36), (96, 48), (112, 22), (124, -30), (140, -64), (180, -78)], float).T, a)
    e = low - P[:, 2]
    x = np.arctan2(P[:, 0], P[:, 1])
    groove = np.abs(np.cos(x * 13 + 0.6 * np.sin(P[:, 2] / 37) + 0.5 * np.sin(x * 5))) ** 6
    d = b - (17 + 6 * bump(a - 90, 45)) * np.sqrt(np.clip(1 - (1 - np.clip(-e / 24, 0, 1)) ** 2, 0, 1)) + 1.6 * groove
    d = np.maximum(np.maximum(np.maximum(d, e * 0.8), -b - 4), P[:, 2] - 225)
    q = local(P, HAT, HAT_R)
    return 0.5 * np.where(q[:, 2] > -12, np.maximum(d, HAT_FORM(q) + 14), d)                 # under the hat, never through it


def hair_colour(v):
    c = np.repeat(rgb(*HAIR)[None], len(v), 0)
    return c * (0.86 + 0.20 * noise(v * [1, 1, 0.25], 26, 6) + 0.22 * smooth01((60 - v[:, 2]) / 160))[:, None]


# ---- hat: crown and brim leaned back; the brim's rim is a tilted, nearly round ring
HAT, HAT_R = V(-6, 24, 181), rot(x=-20, y=1.5)
BRIM = [(0, 262, -75), (40, 310, -90), (75, 390, -120), (100, 410, -140), (130, 396, -168), (160, 372, -192), (180, 362, -198)]      # azimuth from the front, how far out, how high its rim


HAT_FORM = Rows([(-30, 205, -212, 205), (0, 205, -208, 205), (40, 201, -196, 202), (74, 189, -180, 196), (105, 173, -160, 176), (132, 143, -131, 149), (146, 116, -106, 122)], 2.1)
DENTS = [([(500, 112), (512, 98), (534, 88), (552, 85)], 9), ([(554, 118), (582, 103), (612, 96), (634, 101)], 9), ([(408, 132), (436, 112), (462, 97)], 7)]      # as drawn


def crown(P):
    q = local(P, HAT, HAT_R)
    d = HAT_FORM(q)
    d = sun(d, ell(q, (0, 6, 98), (158, 152, 71)), 12)
    near = d < 40
    p = SEE(place(P[near]))[:, :2]
    for pts, k in DENTS:
        d[near] += k * np.exp(-(np.maximum(line(p, pts, 0.1), 0) / 11) ** 2) * smooth01((50 - q[near, 1]) / 90)
    return d


def brim_line(q):
    a = np.degrees(np.arctan2(np.abs(q[:, 0]), -q[:, 1]))
    t = np.array([(-m, *r) for m, *r in BRIM[2:0:-1]] + BRIM + [(360 - m, *r) for m, *r in BRIM[-2:-4:-1]], float)
    r, z = pchip(t[:, 0], t[:, 1:], a).T
    return r, z


def hat(P):
    q = local(P, HAT, HAT_R)
    r, z1 = brim_line(q)
    rho = np.hypot(q[:, 0] - 4, q[:, 1])
    t = np.clip((rho - 196) / np.maximum(r - 196, 1), 0, 1)
    mid = z1 * (0.55 * t + 0.45 * t ** 2) - 14 * (1 - t)
    sheet = np.abs(q[:, 2] - mid) * 0.86 - 4.2
    d = np.maximum(np.maximum(sheet, rho - r), 188 - rho)
    d = sun(d, np.hypot(rho - r, q[:, 2] - z1) - 6.2, 3)                            # a rolled rim
    c = crown(P)
    shell = np.maximum(np.maximum(c, -c - 11), -q[:, 2] - 28)
    d = sun(d, shell, 5)
    return d - 2.2 * bump(q[:, 2] + 9, 5) * (c > -3) * (c < 9)              # the piping where the brim starts


# ---- body
def X(px):
    return px - 540.0


def Z(py, y=-90.0):
    return 511 + (640 - py - 0.139 * y) / 0.99


COAT = [(220, -9, 14, 193, 150), (300, -8, 14, 177, 142), (360, -6, 14, 158, 132), (420, -4, 14, 141, 122), (480, -4, 14, 128, 112), (535, -2, 16, 114, 100), (575, 0, 18, 86, 84), (600, 0, 20, 62, 66)]
SLEEVES = {-1: [(-80, 14, 534, 44), (-126, -8, 482, 46), (-172, -42, 425, 50), (-206, -78, 392, 50)], 1: [(80, 14, 534, 44), (126, 8, 480, 47), (166, 0, 396, 48), (196, -10, 322, 47)]}
CUFF = {-1: (V(-206, -78, 392), V(-0.62, -0.60, -0.36)), 1: (V(196, -10, 322), V(0.34, -0.14, -0.93))}


def edges(z):
    """The coat's two front edges, read on the drawing."""
    zz = [Z(p, -120) for p in (950, 880, 820, 760, 700, 640, 560)]
    return np.interp(z, zz, [-94, -78, -70, -63, -58, -54, -56]), np.interp(z, zz, [50, 40, 32, 28, 26, 32, 40])


# the hood's two flaps on the drawing: long, smooth, each one ending in a point on the shoulder
FLAPS = [closed(p, 200) for p in ([(452, 540), (430, 565), (415, 585), (403, 603), (403, 603), (412, 608), (426, 603), (438, 595), (447, 588), (455, 600), (461, 617), (461, 617), (479, 609), (484, 590), (480, 565), (470, 540)],
                                  [(610, 540), (650, 530), (658, 546), (669, 567), (682, 590), (694, 611), (694, 611), (686, 618), (672, 610), (655, 601), (640, 596), (628, 588), (614, 585), (602, 591), (598, 601), (587, 607), (583, 598), (589, 582), (603, 566), (606, 552)])]
CAPE = Rows([(505, 166, -128, 120), (530, 153, -117, 122), (554, 137, -106, 126), (580, 121, -90, 130), (605, 105, -68, 128), (632, 90, -44, 116)], 2.3)


def bulk(P):
    d = column(P, COAT, 2.2)
    return d + 2.0 * ridge(P, 150, 4, (1.0, 1.0, 0.35)) * smooth01((330 - P[:, 2]) / 90) - 1.0


def coat(P):
    d = bulk(P)
    lo, hi = edges(P[:, 2])
    s = np.abs(d + 5) - 5
    s = np.maximum(s, np.where(P[:, 1] < 30, np.minimum(P[:, 0] - lo, hi - P[:, 0]), -9) * 0.95)
    s = np.maximum(s, 227 - P[:, 2] - 6 * smooth01((np.abs(P[:, 0]) - 60) / 120))
    s = s + 1.3 * bump(np.minimum(P[:, 0] - lo, hi - P[:, 0]) + 13, 1.6) * (P[:, 1] < 0) * smooth01((d + 4) / 4)      # the seam along the edges
    for k, a in SLEEVES.items():
        c, ax = CUFF[k]
        ax = ax / np.linalg.norm(ax)
        t = (P - c) @ ax
        r = curve(P, a, 20)
        w = np.maximum(r + 2.2 * ridge(P, 95, 7 + k, (1, 1, 0.6)) - 1, t - 2)
        s = sun(s, w, 8)
    return s


def cuff(P, k):
    c, ax = CUFF[k]
    R = frame(ax)
    q = local(P, c, R)
    r = np.hypot(q[:, 0], q[:, 1])
    w = 52 + 0.05 * q[:, 2]
    d = np.maximum(np.abs(r - w) - 5.5, np.abs(q[:, 2] - 4) - 25)
    return sun(d, ring(P, c + R[:, 2] * 28, R, 53, 6), 3)


def collar(P):
    """The hood lying on the shoulders: one smooth cape cut along the two drawn flaps, a roll round the nape, a sack behind."""
    Q = np.c_[np.abs(P[:, 0] - 4), P[:, 1:]]
    q = SEE(P)[:, :2]
    cape = CAPE(P - [2, 0, 0])
    side = np.max([-poly(*q.T, f) for f in FLAPS], 0)                                   # inside a flap: positive
    front = -sun(-(np.maximum(cape, -cape - 15)), side, 7)
    front = np.maximum(front, P[:, 1] - 34)
    back = np.maximum(np.maximum(cape, -cape - 15), np.maximum(24 - P[:, 1], 546 - 42 * smooth01((132 - np.abs(P[:, 0])) / 90) - P[:, 2]))
    roll = curve(Q, [(84, 26, 588, 14), (74, 70, 594, 24), (44, 100, 598, 30), (0, 112, 600, 32)], 24)
    sack = ell(Q, (0, 112, 548), (96, 40, 56))
    return sun(sun(front, back, 8), sun(roll, sack, 24), 14)


def seen(pts):
    return closed(pts, 160)


def on_coat(name, pts, high=4.0, round_=4.0):
    p = seen(pts)
    return lambda P: relief(P, None, bulk(P), poly(*SEE(P)[:, :2].T, p), high, round_)


VEST = [(344, -6, 10, 118, 98), (400, -6, 10, 112, 98), (480, -4, 10, 104, 92), (540, -2, 12, 92, 80), (580, 0, 14, 70, 64)]


def breeches(P):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    d = column(P, [(216, -4, 10, 120, 96), (262, -4, 10, 152, 118), (300, -4, 10, 142, 112), (358, -4, 10, 117, 99)], 2.2)
    d = sun(d, ell(Q, (88, 4, 192), (95, 104, 72)), 22)
    d = -sun(-d, P[:, 2] - 139, 16)                                                     # gathered flat over the socks
    d = d + 5 * bump(P[:, 0], 7) * smooth01((262 - P[:, 2]) / 40)
    a = np.arctan2(Q[:, 0] - 88, -Q[:, 1])
    return d + 3.0 * np.abs(np.sin(a * 5 + 1)) ** 3 * smooth01((186 - P[:, 2]) / 40)


def boot(P, k):
    """k: -1 the image's left one, its toe turned out more."""
    q = local(P * [k, 1, 1], (70, 8, 0), rot(z=26 if k < 0 else 16))
    d = ell(q, (2, -62, 30), (53, 56, 38))
    d = sun(d, column(q, [(8, 0, 6, 47, 46), (60, 0, 4, 52, 50), (84, 0, 4, 54, 52), (92, 0, 4, 57, 55), (102, 0, 4, 63, 61), (111, 0, 4, 63, 61)], 2.1), 16)
    d = np.maximum(d, 7 - q[:, 2])
    cut = column(q, [(88, 0, 4, 48, 47), (122, 0, 4, 58, 56)], 2.1)
    d = ssub(d, np.maximum(cut, 90 - q[:, 2]), 4)
    d = d + 1.6 * bump(q[:, 1] + 34 + 0.012 * q[:, 0] ** 2, 2.2) * (q[:, 2] > 12)
    return d


def sole(P, k):
    q = local(P * [k, 1, 1], (70, 8, 0), rot(z=26 if k < 0 else 16))
    p = curve(np.c_[q[:, :2], 0 * q[:, 2]], [(2, -66, 0, 53), (1, -20, 0, 49), (0, 14, 0, 48)], 9)
    e = np.stack([p + 3, np.abs(q[:, 2] - 5) - 7 + 3], 1)
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3


def at(px, py, y):
    return V(X(px), y, Z(py, y))


def capsules(P, pts):
    return curve(P, [(*at(x, py, y), r) for x, py, y, r in pts], 16)


def hand(P, k):
    """Both hands as drawn: a round mitten with its thumb, and a chubby fist round the chain."""
    if k > 0:
        d = capsules(P, [(748, 842, -12, 23), (757, 876, -13, 27), (759, 900, -14, 24), (755, 915, -15, 15)])
        for y in (-27, -14, -1):                                                        # the fingers only show from the side
            d = d + 1.8 * bump(P[:, 1] - y, 2.6) * smooth01((P[:, 0] - X(764)) / 8) * smooth01((Z(884) - P[:, 2]) / 14)
        return sun(d, capsules(P, [(742, 864, -22, 15), (733, 888, -35, 11.5), (738, 908, -38, 8.5)]), 5)
    d = capsules(P, [(334, 768, -76, 25), (312, 778, -88, 31), (290, 789, -100, 28)])
    d = sun(d, capsules(P, [(294, 759, -100, 14), (283, 758, -108, 14)]), 5)
    d = sun(d, capsules(P, [(272, 779, -104, 13), (259, 773, -112, 12.5)]), 3)
    d = sun(d, capsules(P, [(272, 796, -118, 14), (290, 803, -122, 13)]), 4)
    return sun(d, capsules(P, [(302, 774, -114, 11), (286, 777, -130, 10.5)]), 4)


GRIP, LAMP = at(258, 780, -118), V(-317, -132, 0)


def chain_links():
    p = spline(np.array([GRIP, (-296, -138, 343), (-307, -140, 296), (-314, -136, 250), LAMP + [0, 0, 212]], float), 300)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    out = []
    for i, t in enumerate(np.arange(4, s[-1], 8.6)):
        j = min(np.searchsorted(s, t), 298)
        out.append((p[j], (p[j + 1] - p[j]) / np.linalg.norm(p[j + 1] - p[j]), i % 2))
    return out


def links(P):
    d = np.full(len(P), 1e9)
    for c, ax, odd in chain_links():
        near = np.linalg.norm(P - c, axis=1) < 22
        if near.any():
            q = local(P[near], c, frame(ax))
            a, b = (q[:, 0], q[:, 1]) if odd else (q[:, 1], q[:, 0])
            z = q[:, 2] - np.clip(q[:, 2], -3.2, 3.2)
            d[near] = np.minimum(d[near], np.hypot(np.hypot(a, z) - 4.0, b) - 1.9)
    return d


def build(_, out, parts=(), fine=1.0, only=(), skip=()):
    st = Stage(parts)
    st.only, st.skip = only, skip
    head = lambda name, f, lo, hi, step, col, mat, smooth=2: figure.add(name, *(lambda v, t: (place(v), t, col(v) if callable(col) else rgb(*col)))(*(lambda v, t: (relax(v, t, smooth) if smooth else v, t))(*mesh(f, lo, hi, step / fine))), mat)
    around = lambda pts, k: (tuple(pts.min(0) - k), tuple(pts.max(0) + k))
    if st.want("head") or st.want("face"):
        head("head", skin, (-235, -175, -236), (235, 200, 205), 1.7, skin_colour, "toyskin")
        for s in ("r", "l"):
            c = FACE.ball[s][0]
            head("eye_" + s, lambda P: FACE.eyeball(P, s), tuple(c - [58, 40, 58]), tuple(c + [58, 45, 58]), 0.75, lambda v: FACE.eye_colour(v, s), "toyeye", 1)
        for name, f, col, pts in FACE.lines():
            head(name, f, *around(pts, 9), 0.6, col, "toyhair" if name[:4] == "brow" else "paint", 2)
        st.say("face")
    if st.want("head") or st.want("hair"):
        for k, (name, *_r) in enumerate(LOCKS):
            pts = FACE.lay(LOCKS[k][1][::6])
            head("hair_" + name, lock(k), *around(pts, 36), 1.3, hair_colour, "toyhair", 4)
        head("hair", mass, (-215, -165, -90), (215, 215, 235), 1.8, hair_colour, "toyhair", 5)
        st.say("hair")
    if st.want("head") or st.want("hat"):
        teal = lambda v: rgb(*TEAL) * (1 + 0.05 * noise(v, 5, 2) + 0.04 * noise(v, 70, 5))[:, None]
        head("hat", hat, (-440, -330, -190), (440, 440, 385), 2.1, teal, "rubber", 2)
        st.say("hat")
    if st.want("body"):
        st.vol("coat", coat, (-275, -160, 214), (275, 185, 615), 1.8 / fine, lambda v: rgb(*YELLOW) * (1 + 0.03 * noise(v, 80, 2))[:, None], "rubber", 2, 0.55)
        for k, n in ((-1, "r"), (1, "l")):
            c = CUFF[k][0]
            st.vol("cuff_" + n, lambda P: cuff(P, k), tuple(c - 85), tuple(c + 85), 1.3, rgb(*YELLOW), "rubber", 2, 0.35)
            pts = np.array([at(334, 740, -76), at(240, 826, -140)] if k < 0 else [at(790, 830, 20), at(715, 935, -56)])
            st.vol("hand_" + n, lambda P: hand(P, k), tuple(pts.min(0) - 14), tuple(pts.max(0) + 14), 1.0, rgb(247, 205, 174), "toyskin", 2, 0.5)
        st.vol("collar", collar, (-175, -135, 480), (180, 175, 650), 1.3, rgb(*YELLOW), "rubber", 4, 0.45)
        trims = {"pocket_r": [(386, 776), (386, 776), (417, 779), (417, 779), (384, 872), (384, 872), (354, 864), (354, 864)],
                 "pocket_l": [(640, 789), (640, 789), (681, 790), (681, 790), (708, 876), (708, 876), (673, 887), (673, 887)]}
        for n, p in trims.items():
            a = np.array(p, float)
            st.vol(n, on_coat(n, p, 6, 5), (X(a[:, 0].min()) - 8, -165, Z(a[:, 1].max()) - 25), (X(a[:, 0].max()) + 8, 20, Z(a[:, 1].min()) + 25), 1.1, rgb(*YELLOW), "rubber", 1)
        for n, (px, py), r in (("button_r", (439, 711), 20), ("button_l", (617, 713), 22), ("knob", (623, 603), 15)):
            y = np.arange(-190, 0, 1.0)
            q = np.stack([0 * y + X(px), y, Z(py, y)], 1)
            i = np.flatnonzero(np.minimum(evaluate(bulk, q), evaluate(collar, q)) < 0)[0]
            c, R = q[i] - [0, 12 if n == "knob" else 0, 0], frame((X(px) * 0.004, -1, 0.10))
            st.vol(n, lambda P: ssub(disc(P, c, R, r, 8, 4), np.maximum(np.hypot(*local(P, c, R)[:, :2].T) - r * 0.62, 5.5 - local(P, c, R)[:, 2]), 2), tuple(c - 30), tuple(c + 30), 0.9, rgb(*BLACK), "toyhair", 1)
        on = lambda px, py, up=2.0: (lambda q: q[np.flatnonzero(np.minimum(evaluate(bulk, q), evaluate(collar, q)) < up)[0]])(np.stack([0 * np.arange(-190, 0, 1.0) + X(px), np.arange(-190, 0, 1.0), Z(py, np.arange(-190, 0, 1.0))], 1))
        st.vol("cord", lambda P: curve(P, [(*on(*p), 2.8) for p in ((614, 612), (613, 640), (615, 670), (619, 700))], 24), (40, -190, 430), (110, -40, 580), 0.9, rgb(70, 34, 26), "leather", 1)
        for n, (a, b) in (("toggle_r", ((427, 830), (447, 830))), ("toggle_l", ((592, 832), (612, 834)))):
            p, q = on(*a), on(*b)
            st.vol(n, lambda P: curve(P, [(*p, 5), (*((p + q) / 2 + [0, -2, 0]), 6.2), (*q, 5)], 8), tuple(np.minimum(p, q) - 12), tuple(np.maximum(p, q) + 12), 0.8, rgb(*BLACK), "toyhair", 1)
        vest = lambda P: column(P, VEST, 2.2)
        neck = lambda P: np.maximum(np.maximum(P[:, 2] - Z(618, -95), 0) * 0 + poly(*SEE(P)[:, :2].T, np.array([(478, 550), (487, 585), (521, 655), (570, 606), (602, 575), (602, 550)], float)), P[:, 1])
        st.vol("vest", lambda P: ssub(vest(P) + 1.4 * bump(P[:, 0] + 22, 1.6) * (P[:, 1] < 0), np.maximum(neck(P), -vest(P) - 7), 2) - 3.0 * bump(neck(P) - 9, 7) * (P[:, 1] < -20), (-135, -115, 332), (135, 125, 600), 1.5, rgb(42, 104, 110), "cotton", 2, 0.4)
        st.vol("shirt", lambda P: np.maximum(vest(P) + 5, -vest(P) - 12) + 0.8 * bump(P[:, 0] + 20, 1.4), (-90, -115, 440), (90, 60, 600), 1.4, rgb(232, 226, 218), "cotton")
        for k, n in ((-1, "r"), (1, "l")):                                             # the shirt's two points
            p = seen([(493, 566), (493, 566), (512, 590), (524, 601), (524, 601), (510, 604), (492, 597), (492, 597)] if k < 0 else [(593, 570), (593, 570), (560, 588), (540, 601), (540, 601), (568, 600), (586, 588), (586, 588)])
            st.vol("point_" + n, lambda P: relief(P, None, np.minimum(vest(P), column(P, [(480, 0, 20, 62, 60), (640, 0, 16, 60, 60)], 2.0)), poly(*SEE(P)[:, :2].T, p), 7, 5), (-60, -120, 500), (65, 0, 620), 1.0, rgb(240, 236, 230), "cotton", 1)
        for i, py in enumerate((675,)):
            c = on(518, py) * [1, 0, 1]
            c[1] = [y for y in np.arange(-140, 0, 1.0) if evaluate(vest, np.array([[c[0], y, Z(py, y)]]))[0] < 0][0]
            c[2] = Z(py, c[1])
            st.vol("clasp_%d" % i, lambda P: np.minimum(ssub(disc(P, c, frame((0, -1, 0.1)), 11, 4, 2), disc(P, c + [0, -5, 0], frame((0, -1, 0.1)), 6, 3, 1), 1), curve(P, [(c[0] - 7, c[1] - 2, c[2], 3), (c[0] + 7, c[1] - 2, c[2], 3)], 4)),
                   tuple(c - 18), tuple(c + 18), 0.7, rgb(*BRASS), "bronze", 1)
        ends = [on(484, 719, 4), on(576, 722, 4)]
        mid = V(X(519), ends[0][1] * 0.5 + ends[1][1] * 0.5 - 6, Z(721, -118))
        st.vol("loop", lambda P: curve(P, [(*ends[0], 2.4), (*(mid - [22, 0, 0]), 2.4), (*(mid + [22, 0, 0]), 2.4), (*ends[1], 2.4)], 20), (-75, -165, 420), (55, -70, 470), 0.8, rgb(120, 58, 34), "leather", 1)
        st.vol("loop_toggle", lambda P: curve(P, [(*(mid - [12, 2, 2]), 5.5), (*(mid + [0, -3, -2]), 7), (*(mid + [12, -2, -2]), 5.5)], 8), tuple(mid - 28), tuple(mid + 28), 0.8, rgb(40, 24, 22), "toyhair", 1)
        st.vol("cord_r", lambda P: curve(P, [(*on(*p, 0.5), 1.8) for p in ((447, 640), (443, 662), (438, 694))], 20), (-125, -190, 440), (-70, -40, 560), 0.8, rgb(96, 52, 20), "leather", 1)
        belt = lambda P: np.maximum(np.abs(vest(P) - 4) - 4.5, np.abs(P[:, 2] - Z(806, -105)) - 16)
        st.vol("belt", belt, (-135, -120, 330), (135, 125, 385), 1.2, rgb(*BROWN), "leather", 1)
        y = surf(belt, -24, Z(806, -105)) - 1
        st.vol("buckle", lambda P: ssub(box(P, (-24, y, Z(806, y)), (17, 5, 15), 5), box(P, (-24, y - 4, Z(806, y)), (12, 7, 10), 3), 1.5), (-48, y - 12, 325), (0, y + 10, 385), 0.7, rgb(190, 132, 70), "bronze", 1)
        st.vol("breeches", breeches, (-195, -120, 116), (195, 125, 362), 1.7 / fine, lambda v: rgb(38, 98, 102) * (1 + 0.04 * noise(v, 60, 2))[:, None], "rubber", 2, 0.5)
        fly = seen([(505, 826), (505, 826), (532, 826), (532, 826), (534, 905), (528, 912), (506, 919), (506, 919)])
        st.vol("fly", lambda P: relief(P, None, breeches(P), poly(*SEE(P)[:, :2].T, fly), 3.5, 4), (-55, -140, 215), (15, -40, 345), 1.0, rgb(38, 98, 102), "rubber", 1)
        for k, n in ((-1, "r"), (1, "l")):
            lo, hi = (min(0, k * 185), -140, -4), (max(0, k * 185), 90, 140)
            st.vol("sock_" + n, lambda P: column(P * [k, 1, 1], [(90, 72, 10, 47, 45), (170, 74, 10, 50, 49)], 2.0) + 1.5 * bump((P[:, 2] - 128) % 14 - 7, 3), lo[:2] + (90,), hi[:2] + (172,), 1.5, rgb(22, 46, 66), "wool")
            st.vol("boot_" + n, lambda P: boot(P, k), lo, hi, 1.4, lambda v: rgb(*BROWN) * (1 + 0.06 * noise(v, 40, 3))[:, None], "leather", 2, 0.45)
            st.vol("sole_" + n, lambda P: sole(P, k), lo, hi[:2] + (20,), 1.3, rgb(46, 24, 22), "rubber")
            c = V(*((-96, 0, 97) if k < 0 else (90, 0, 97)))
            c[1] = [y for y in np.arange(-120, 40, 1.0) if boot(np.array([[c[0], y, 97.0]]), k)[0] < 0][0] - 4
            st.vol("bootring_" + n, lambda P: ring(P, c, frame((0.25 * k, -1, 0.1)), 13, 3.4), tuple(c - 18), tuple(c + 18), 0.8, rgb(*BRASS), "bronze", 1)
        n = 64
        st.solid("plinth", lathe([(0.5, -38)] + [(r, -38) for r in np.linspace(20, 217, n)] + [(220, -35), (221, -6), (218, -1)] + [(r, 0) for r in np.linspace(214, 0.5, n)], (0, 0, 0), 260), rgb(66, 42, 40), "lacquer")
        st.say("body")
    if st.want("lantern"):
        b = float(-12)
        prof = [(0.5, b), (40, b), (46, b + 7), (47, b + 14), (42, b + 22), (34, b + 27), (30, b + 32), (29, b + 58), (36, b + 62), (38, b + 68), (33, b + 74)]
        top = [(33, b + 142), (40, b + 148), (54, b + 152), (53, b + 158), (40, b + 172), (24, b + 186), (13, b + 196), (9, b + 204), (0.5, b + 206)]
        st.solid("lamp_foot", lathe(prof + [(0.5, b + 74)], LAMP, 120), rgb(*BRASS), "bronze")
        st.solid("lamp_roof", lathe([(0.5, b + 142)] + top, LAMP, 120), rgb(*BRASS), "bronze")
        st.vol("lamp_glass", lambda P: column(P, [(b + 70, LAMP[0], LAMP[1], 27, 27), (b + 146, LAMP[0], LAMP[1], 27, 27)], 2.0) + 0.9 * np.abs(np.sin((P[:, 0] + P[:, 2]) * 0.55) * np.sin((P[:, 0] - P[:, 2]) * 0.55)),
               tuple(LAMP + [-34, -34, b + 66]), tuple(LAMP + [34, 34, b + 150]), 0.9, rgb(206, 200, 184), "lacquer", 1)
        bars = [V(np.sin(a), -np.cos(a), 0) * 31 for a in np.radians(np.arange(0, 360, 60) + 30)]
        st.vol("lamp_bars", lambda P: np.min([curve(P, [(*(LAMP + q + [0, 0, b + 66]), 3.4), (*(LAMP + q + [0, 0, b + 150]), 3.4)], 3) for q in bars], 0), tuple(LAMP + [-40, -40, b + 60]), tuple(LAMP + [40, 40, b + 156]), 1.0, rgb(*BRASS), "bronze")
        st.vol("lamp_ring", lambda P: ring(P, LAMP + [0, 0, b + 212], frame((0, -1, 0)), 15, 3.2), tuple(LAMP + [-22, -8, b + 190]), tuple(LAMP + [22, 8, b + 234]), 0.8, rgb(*BRASS), "bronze", 1)
        st.vol("chain", links, (-345, -170, 170), (-262, -110, 392), 0.7, rgb(100, 74, 40), "bronze", 1)
        st.say("lantern")
    bpy.context.scene["rig"] = "right"                                                   # the drawing is lit from its right
    c = (4, 0, 700)
    st.save(out, {"draw": (0, 8, (-28, 0, 511), 1280, 0.8), "front": (-13, 4, (-20, 0, 510), 1290, 0.8), "face": (0, 8, (-10, 0, 700), 420, 1.2), "face_front": (-13, 3, c, 420, 1.2), "face_side": (77, 3, c, 480, 1.2), "face_quarter": (32, 3, c, 440, 1.2),
                  "head": (0, 8, (0, 0, 800), 640, 1.35), "back": (167, 4, (0, 0, 510), 1290, 0.8), "side": (77, 4, (0, 0, 510), 1290, 0.8), "quarter": (32, 4, (0, 0, 510), 1290, 0.8), "lamp": (0, 8, (-290, -130, 190), 460, 0.7)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="", help="beginnings of names: coat,cuff")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    build(a.sheet, a.out, [p for p in a.parts.split(",") if p], a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)))
