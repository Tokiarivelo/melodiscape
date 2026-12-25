"""Generation 10: Kapiteny Ravinala, a captain from Madagascar. Original character: red helmet with zebu horns and the fan of the ravinala (the traveller's
palm), green tunic, ivory sash (the lamba), woven belt, a pointed shield in white, red and green. The face is traced (`traced.py`).

~/.venvs/bpy/bin/python -m morpho.cast.gen10 - OUT.blend [--parts head,hat,body,shield] [--fine 1.0]     (from ai/)
Frame: 1 unit = 1 pixel of the drawing (1024 x 1280); the soles at z = 0. The camera of the drawing looks down 8 degrees.
Two enlarged pictures were read: H, the head (768 x 768), and B, the body (768 x 768); every number written in H or B is a pixel of one of them.
"""
import argparse
import os

import bpy
import numpy as np

from .. import figure
from ..drawnpaint import camera
from ..kit import V, bump, curve, ell, evaluate, grad, mesh, noise, pchip, relax, smooth01, spline, ssub, sun
from .stage import Stage, column, disc, frame, lathe, local, rgb, ridge, ring, rot
from .toy import poly
from .traced import Rows, Traced, closed, line, pose, relief

FACE_BOX = (330, 330, 700, 612)                                                    # the face on the drawing, for `morpho.facescore`
FACE_PARTS = {"right eye": (380, 378, 480, 475), "left eye": (545, 378, 645, 475), "brows": (380, 335, 645, 375), "nose": (480, 475, 548, 505), "mouth": (455, 518, 570, 560), "jaw": (340, 490, 690, 610)}
CAM = dict(az=0, el=8, centre=(0, 0, 542), span=1280, aspect=0.8, height=1280)
SEE = camera(CAM)[0]
HEAD, AT = pose(0, 0, -5), V(0, 0, 762)
HZ, HO = 768 / 624, V(200, 20)                                                      # the enlarged head in the drawing: scale, corner
BZ, BO = 1.2, V(220, 580)                                                           # the enlarged body
RED, GREEN, IVORY, GOLD, BROWN, SKIN = (168, 32, 38), (30, 108, 68), (236, 228, 216), (240, 184, 84), (104, 56, 40), (158, 102, 76)
HAIR, HORN, GEM = (38, 31, 32), (222, 208, 188), (170, 10, 26)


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


# z: half width, front, back, how full the front quarters, shift; widths measured on the cut's outline, depths after TripoSR's profile, shortened
BALD = [(-181, 12, -72, -22), (-176, 34, -88, 4, 2.4, 0), (-168, 53, -100, 28, 2.6, 0), (-160, 66, -108, 44, 2.7, 0), (-152, 79, -114, 60, 2.7, 0), (-144, 92, -119, 78, 2.8, 0), (-131, 109, -125, 102, 2.8, 0), (-119, 121.5, -128, 122, 2.8, 0),
        (-107, 130.5, -130, 138, 2.7, 0), (-94, 137, -131, 150, 2.6, 0), (-70, 145, -130, 164, 2.5, 0), (-30, 151, -128, 180), (0, 154, -127, 188), (45, 160, -130, 194), (90, 165, -132, 196), (130, 166, -132, 194), (180, 160, -122, 184),
        (222, 138, -96, 160), (252, 100, -58, 118), (272, 50, -10, 66), (280, 12, 14, 36)]
FACE = Traced(os.path.join(os.path.dirname(__file__), "gen10-face.json"), BALD, to_head, HZ, 2.2, SKIN)

# ---- ears: the drawn outline on a plate hinged at the head's side
EAR_AT, EAR_R = V(147, 14, -18), rot(z=30)


def ear_plane():
    """Picture H to the ear's plate (x outwards, z up)."""
    g = np.array([(0, 0), (50, 0), (0, 50), (50, 50)], float)
    M = np.linalg.lstsq(np.c_[to_head(np.stack([g[:, 0], 0.1 * g[:, 0] - 6, g[:, 1]], 1) @ EAR_R.T + EAR_AT), np.ones(4)], g, rcond=None)[0]
    return lambda pts: np.c_[np.array(pts, float), np.ones(len(pts))] @ M


ON_EAR = ear_plane()
EAR = closed(ON_EAR([(588, 462), (603, 457), (618, 458), (632, 470), (640, 488), (642, 508), (639, 530), (630, 552), (615, 568), (594, 577), (570, 578), (552, 570), (548, 530), (560, 490)]))
HELIX = ON_EAR([(603, 486), (614, 479), (625, 484), (630, 500), (627, 520), (620, 536)])
CONCHA = closed(ON_EAR([(586, 520), (597, 504), (608, 505), (613, 519), (608, 536), (596, 548), (580, 553), (574, 538)]))


def ear_at(P):
    q = (np.c_[np.abs(P[:, 0]), P[:, 1:]] - EAR_AT) @ EAR_R                              # x along the plate, outwards; -y its face
    f = q[:, [0, 2]]
    return q, poly(*f.T, EAR), line(f, HELIX, [1, 2, 2.6, 2.6, 2, 1]), poly(*f.T, CONCHA)


def ear(P):
    q, d2, h, c = ear_at(P)
    y = q[:, 1] - 0.10 * q[:, 0]
    dome = 12 * np.sqrt(np.clip(1 - (1 - np.clip(-d2 / 12, 0, 1)) ** 2, 0, 1))
    cut = 5.0 * np.exp(-(np.maximum(h, 0) / 4.5) ** 2) + 9.0 * smooth01(-c / 9 + 0.15)
    return np.maximum(np.maximum(0.8 * (-y - dome + cut), y - dome), d2 * 0.8)


def skin(P):
    d = FACE.skin_field(P)
    near = np.abs(P[:, 0]) > 100
    if near.any():
        d[near] = sun(d[near], ear(P[near]), 7)
    return sun(d, column(P, [(-262, 0, 24, 56, 62), (-240, 0, 21, 54, 56), (-205, 0, 20, 47, 47), (-90, 0, 22, 46, 48)], 2.0), 10)


def skin_colour(v):
    c = FACE.colour(v)
    q, d2, h, k = ear_at(v)
    on = smooth01((4 - d2) / 4) * (np.abs(v[:, 0]) > 130) * smooth01((6 - q[:, 1]) / 6)
    m = on * (0.62 * np.exp(-(np.maximum(h, 0) / 5) ** 2) + 0.66 * smooth01(-k / 8 + 0.2))
    return c * (1 - np.outer(m, [0.40, 0.52, 0.56]))


# ---- helmet: a tall dome of planks, its lower edge arched over the face; everything on it was drawn
DOME = Rows([(40, 203, -172, 212), (112, 203, -174, 212), (163, 197, -166, 206), (214, 180, -146, 192), (260, 152, -116, 168), (299, 113, -76, 134), (320, 69, -36, 90), (333, 36, -8, 56), (339, 8, 16, 26)], 2.1)
PLANKS, SHORT = (36.5, 71, 118.5, 160), (51, 112, 178)                              # the grooves: planes, read on the front view
SEAM = 50


def low(P):
    """Height of the helmet's edge at a point: up over the forehead, down by the ears, level behind."""
    a = np.degrees(np.arctan2(np.abs(P[:, 0]), -(P[:, 1] - 17)))
    return pchip(*np.array([(0, 131), (25, 127), (50, 117), (75, 107), (90, 103), (120, 97), (180, 90)], float).T, a)


def helmet(P):
    d, e = DOME(P), P[:, 2] - low(P)
    x = np.abs(P[:, 0])
    cut = lambda xs: np.max([bump(x - i, 1.9) for i in xs], 0)
    g = np.maximum(np.where(e > SEAM, cut(PLANKS), cut(SHORT)), bump(e - SEAM, 1.9)) * smooth01((d + 9) / 4)
    s = d + 3.4 * g - 1.2 * smooth01((SEAM - e) / 3)                                 # the lower row stands a little proud
    return np.maximum(np.maximum(s, -d - 10), -e)


def band(P):
    d, e = DOME(P), P[:, 2] - low(P)
    q = np.stack([np.abs(d - 1) - 4, np.abs(e - 7) - 6.5], 1)
    return 0.9 * (np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - 4 + 1.1 * bump(e - 1, 1.4))


FAN = [([(382, 137), (382, 165), (382, 205)], [1.5, 10, 13]), ([(342, 166), (357, 171), (367, 190), (362, 218)], [4, 9, 9, 9]), ([(317, 183), (334, 189), (350, 208), (354, 230)], [4, 9, 10, 10]),
       ([(290, 208), (315, 212), (342, 230), (358, 252)], [4, 9, 10, 11]), ([(283, 235), (310, 243), (345, 264), (380, 294)], [3, 9, 11, 7])]
CORE = closed([(382, 192), (357, 206), (345, 232), (356, 264), (382, 303), (382, 303), (408, 264), (419, 232), (407, 206)])


def fan(P):
    q = to_head(P)
    q[:, 0] = 382 - np.abs(q[:, 0] - 382)
    b = DOME(P)
    leaf = [relief(P, q, b, line(q, p, w) / HZ, 7.5, 6.5) for p, w in FAN]
    d = leaf[0]
    for i in leaf[1:]:
        d = sun(d, i, 1.0)
    gem = np.hypot(q[:, 0] - 382, (q[:, 1] - 239) * 0.93) / HZ
    return ssub(sun(d, relief(P, q, b, poly(*q.T, CORE) / HZ, 11, 12), 2.5), np.maximum(gem - 16.5, 4 - b), 1.5)


GEM_AT = FACE.lay(np.array([(382.5, 239)], float), DOME)[0]
BOSS = FACE.lay(np.array([(174, 281)], float), DOME)[0]
BOSS_AX = V(-0.86, -0.38, 0.30) / np.linalg.norm((-0.86, -0.38, 0.30))
HORNS = np.array([(*at_h(p, y), r / HZ) for p, y, r in (((152, 272), -80, 24), ((140, 264), -84, 28), ((110, 236), -84, 31), ((82, 196), -86, 29.5), ((71, 150), -84, 27), ((79, 110), -80, 22), ((98, 76), -76, 15), ((117, 54), -72, 9), ((130, 42), -70, 4))])


def left(P):
    return np.c_[-np.abs(P[:, 0]), P[:, 1:]]


def horn(P):
    Q = left(P)
    d = curve(Q, HORNS, 40)
    s = spline(HORNS, 40)
    for i in (9, 14, 20):                                                           # the rings of growth
        t = s[i + 1, :3] - s[i - 1, :3]
        d = d + 0.9 * bump((Q - s[i, :3]) @ (t / np.linalg.norm(t)), 1.0) * (np.linalg.norm(Q - s[i, :3], axis=1) < 45)
    return d


def horn_colour(v):
    q = to_head(left(v))
    c = np.repeat(rgb(*HORN)[None], len(v), 0) * (1 + 0.05 * noise(v * [1, 1, 0.4], 30, 4))[:, None]
    m = smooth01((q[:, 0] * 0.42 + 72 - q[:, 1]) / 2.4 + 0.5)[:, None]                 # the dark tip, cut aslant as drawn
    return c * (1 - m) + rgb(62, 30, 22) * m


def boss(P):
    Q, R = left(P), frame(BOSS_AX)
    d = sun(disc(Q, BOSS + BOSS_AX * 4, R, 30, 10, 7), disc(Q, BOSS + BOSS_AX * 16, R, 27.5, 9, 7), 2)
    return d + 0.9 * bump(np.hypot(*local(Q, BOSS, R)[:, :2].T) - 20, 1.3)


# ---- hair: the locks as drawn, a mass behind
LOCKS = [("side_r", closed([(152, 340), (149, 385), (147, 425), (152, 456), (166, 462), (171, 490), (179, 516), (189, 536), (201, 546), (201, 546), (199, 520), (198, 480), (202, 440), (214, 405), (234, 376), (262, 345), (210, 296)], 200), 18, [(200, 335), (178, 400), (182, 470), (200, 545)]),
         ("fringe_r", closed([(268, 300), (255, 365), (246, 397), (246, 397), (262, 397.5), (290, 392), (325, 378), (352, 362), (366, 353), (378, 300)], 200), 20, [(375, 335), (330, 362), (247, 396)]),
         ("fringe_l", closed([(350, 300), (366, 354), (385, 370), (410, 384), (440, 390), (464, 391), (464, 391), (495, 395), (531, 397), (531, 397), (530, 380), (518, 300)], 200), 22, [(360, 335), (420, 372), (530, 396)]),
         ("side_l", closed([(508, 335), (535, 375), (552, 405), (565, 440), (571, 480), (571, 515), (569, 542), (569, 542), (581, 540), (593, 520), (601, 490), (606, 460), (620, 455), (625, 430), (622, 395), (616, 340), (560, 296)], 200), 18, [(560, 335), (590, 400), (592, 470), (570, 541)])]


def strands(q, guide, step=15.0):
    """0 on a strand, 1 in the groove between two, along a guide."""
    a = spline(np.array(guide, float), 40)
    d, side = np.full(len(q), 1e9), np.ones(len(q))
    for p0, p1 in zip(a[:-1], a[1:]):
        e = p1 - p0
        t = np.clip(((q - p0) @ e) / (e @ e + 1e-9), 0, 1)
        w = q - p0 - t[:, None] * e
        r = np.linalg.norm(w, axis=1)
        k = r < d
        d[k], side[k] = r[k], np.sign(e[0] * w[k, 1] - e[1] * w[k, 0])
    return np.abs(np.cos(np.pi * d * side / HZ / step)) ** 6


def under_hat(P, d):
    e = P[:, 2] - low(P)
    return np.where(e > -14, np.maximum(d, DOME(P) + 13 * smooth01((e + 14) / 12)), d)


def lock(k):
    _, out, high, guide = LOCKS[k]

    def f(P):
        q = to_head(P)
        b = FACE.bald(P)
        d2 = np.maximum(poly(*q.T, out) / HZ, np.maximum(P[:, 1] - 4 + 50 * smooth01((30 - P[:, 2]) / 60), P[:, 2] - 190))
        return under_hat(P, 0.5 * (relief(P, q, b, d2, high, 14, 6) + 1.3 * strands(q, guide) * smooth01((b - 6) / 8)))
    return f


def mass(P):
    b = FACE.bald(P)
    a = np.degrees(np.arctan2(np.abs(P[:, 0]), -P[:, 1]))
    line_ = pchip(*np.array([(0, 140), (30, 138), (50, 112), (64, 70), (76, 38), (90, 40), (104, 22), (118, -20), (136, -74), (180, -92)], float).T, a)
    e = line_ - P[:, 2]
    x = np.arctan2(P[:, 0], P[:, 1])
    groove = np.abs(np.cos(x * 13 + 0.6 * np.sin(P[:, 2] / 37) + 0.5 * np.sin(x * 5))) ** 6
    d = b - (20 + 9 * bump(a - 84, 34)) * np.sqrt(np.clip(1 - (1 - np.clip(-e / (24 + 50 * smooth01((a - 105) / 45)), 0, 1)) ** 2, 0, 1)) + 1.6 * groove
    return 0.5 * under_hat(P, np.maximum(np.maximum(np.maximum(d, e * 0.8), -b - 4), P[:, 2] - 200))


def hair_colour(v):
    return np.repeat(rgb(*HAIR)[None], len(v), 0) * (0.9 + 0.25 * noise(v * [1, 1, 0.25], 26, 6))[:, None]


# ---- body
def b_px(P):
    """Figure to picture B."""
    return (SEE(P)[:, :2] - BO) * BZ


def X(bx):
    return bx / BZ + BO[0] - 512.0


def Z(by, y=-90.0):
    return 542 + (640 - by / BZ - BO[1] - 0.139 * y) / 0.99


def at(bx, by, y):
    return V(X(bx), y, Z(by, y))


def hit(field, bx, by, up=0.0):
    """Where the sight line of B's pixel meets a surface."""
    y = np.arange(-260, 80, 1.0)
    q = np.stack([0 * y + X(bx), y, Z(by, y)], 1)
    i = np.flatnonzero(evaluate(field, q) < up)
    return q[i[0]]


TUNIC = [(231, 0, 8, 126, 100), (262, 0, 8, 116, 94), (292, 0, 8, 103, 86), (330, 0, 8, 96, 82), (370, 0, 8, 93, 80), (430, 0, 8, 101, 84), (480, 0, 9, 106, 84), (522, 0, 10, 98, 76), (552, 0, 12, 76, 62), (574, 0, 14, 52, 52)]
ARMS = {-1: [(-92, 12, 516, 42), (-128, 10, 482, 44), (-158, 4, 438, 45), (-184, -6, 396, 45)], 1: [(92, 12, 516, 42), (128, 8, 482, 44), (154, -8, 440, 44), (166, -36, 404, 42)]}
WRIST = {-1: ((-187, -8, 388), (-152, -36, 318)), 1: ((168, -42, 396), (160, -92, 350))}


def trunk(P):
    d = column(P, TUNIC, 2.2)
    return d + 1.8 * ridge(P, 140, 4, (1.0, 1.0, 0.35)) * smooth01((285 - P[:, 2]) / 50)


OPEN = closed([(290, 8), (290, 8), (318, 62), (346, 92), (353, 122), (353, 122), (360, 92), (388, 62), (412, 8), (412, 8)], 200)


def tunic(P):
    s = trunk(P)
    s = np.maximum(s, -np.maximum(column(P, [(180, 0, 8, 112, 86), (268, 0, 8, 100, 78)], 2.2), P[:, 2] - 262))      # hollow under the hem
    neck = np.maximum(neck_form(P) + 9, 497 - P[:, 2])                                 # open at the neck and between the collar's flaps: the skin shows there
    s = ssub(s, np.minimum(neck, np.maximum(poly(*b_px(P).T, OPEN) / BZ, P[:, 1] - 14)), 2)
    for k, a in ARMS.items():
        top, end = V(*WRIST[k][0]), V(*WRIST[k][1])
        ax = (end - top) / np.linalg.norm(end - top)
        r = curve(P, a, 20)
        w = r + 3.2 * ridge(P, 88, 7 + k, (0.8, 1, 1.3)) * smooth01((455 - P[:, 2]) / 60) - 1.5
        s = sun(s, np.maximum(w, (P - top) @ ax), 9)
        s = s + 1.0 * bump((np.abs(P[:, 0]) - 96) + 0.10 * (P[:, 2] - 480), 1.6) * (P[:, 2] > 400) * (np.abs(r) < 14)                      # the sleeve's seam
    return s


def cuff(P, k):
    top, end = V(*WRIST[k][0]), V(*WRIST[k][1])
    ax = (end - top) / np.linalg.norm(end - top)
    q = local(P, top + ax * 2, frame(ax))
    r = np.hypot(q[:, 0], q[:, 1])
    e = np.stack([np.abs(r - 41) - 6, np.abs(q[:, 2]) - 14], 1) + 5
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 5


def bracer(P, k):
    top, end = V(*WRIST[k][0]), V(*WRIST[k][1])
    ax = (end - top) / np.linalg.norm(end - top)
    t = (P - top) @ ax
    n = np.linalg.norm(end - top)
    d = curve(P, [(*(top - ax * 10), 37), (*(top + ax * n * 0.5), 31.5), (*end, 26.5)], 60)
    d = d + 1.8 * bump(t - n * 0.36, 1.8) + 1.4 * bump(t - n * 0.82, 1.4) - 1.6 * smooth01((t - n * 0.84) / 3)
    return np.maximum(np.maximum(d, t - n), -t - 6)


def hand(P, k):
    """A chubby fist: on the hip, its knuckles towards the belt; or round the shield's grip."""
    if k > 0:
        c = V(158, -104, 340)
        d = sun(ell(P, c, (28, 26, 29)), curve(P, [(158, -88, 356, 24), (158, -98, 346, 25)], 4), 8)
        return sun(d, curve(P, [(140, -112, 354, 9), (146, -124, 344, 8.5), (158, -127, 338, 8)], 8), 4)
    c = at(201, 366, -62)
    d = sun(ell(P, c, (33, 31, 32)), curve(P, [(*at(181, 350, -46), 26), (*at(196, 360, -58), 28)], 4), 8)
    for i, (bx, by, r) in enumerate(((232, 333, 11.5), (234, 356, 11.5), (231, 377, 10.5), (222, 394, 9.5))):                   # four short fingers bent on the hip
        d = sun(d, curve(P, [(*at(bx - 28, by + 4, -88 + 2 * i), r), (*at(bx - 6, by + 2, -92 + 2 * i), r), (*at(bx, by, -78 + 2 * i), r - 1)], 8), 2.5)
    return sun(d, curve(P, [(*at(192, 336, -74), 12), (*at(208, 322, -84), 11), (*at(222, 318, -80), 9.5)], 8), 5)


# the sash and what is on it, drawn on the tunic
TRIM = [(233, 233), (262, 208), (300, 176), (345, 137), (400, 90), (446, 50)]
SASH = closed([(236, 237), (236, 237), (302, 181), (347, 142), (402, 95), (446, 58), (446, 58), (492, 84), (492, 84), (480, 130), (462, 172), (424, 212), (424, 212), (365, 256), (365, 256), (318, 222), (318, 222), (243, 257), (243, 257)], 260)
STRAP = closed([(243, 257), (243, 257), (318, 222), (318, 222), (365, 256), (365, 256), (424, 212), (424, 212), (430, 222), (372, 280), (305, 334), (305, 334), (264, 332), (240, 318), (240, 318)], 260)


def on_trunk(d2, high, round_=4.0):
    """A thin part on the front of the tunic; d2(q): its drawn outline in B's pixels."""
    return lambda P: np.maximum(relief(P, None, tunic(P), d2(b_px(P)) / BZ, high, round_), P[:, 1] - 12)


def behind(P):
    """The sash over the back: from the left shoulder to the right hip."""
    a, b = V(84, 556), V(-96, 322)
    e = (b - a) / np.linalg.norm(b - a)
    w = P[:, [0, 2]] - a
    d2 = np.abs(w[:, 0] * e[1] - w[:, 1] * e[0]) - 27
    return np.maximum(np.maximum(relief(P, None, tunic(P), d2, 4.5, 4.0), 4 - P[:, 1]), -np.minimum(w @ e + 8, 300 - w @ e))


def neck_form(P):
    return column(P, [(490, 0, 10, 80, 84), (525, 0, 12, 68, 70), (560, 0, 14, 58, 58), (592, 0, 16, 55, 54)], 2.0)


FLAPS = [closed(p, 200) for p in ([(300, 14), (300, 14), (287, 28), (279, 46), (268, 72), (268, 72), (300, 92), (351, 126), (351, 126), (351, 98), (346, 84), (330, 68), (312, 52), (301, 36)],
                                  [(402, 14), (402, 14), (416, 28), (427, 46), (442, 62), (442, 62), (400, 92), (355, 126), (355, 126), (356, 98), (361, 84), (380, 68), (395, 52), (403, 36)])]


def collar(P):
    q = b_px(P)
    base = sun(trunk(P), neck_form(P), 10)
    front = np.min([relief(P, None, base, poly(*q.T, f) / BZ, 7.5, 5, 5) for f in FLAPS], 0)
    d = neck_form(P)
    back = np.maximum(np.maximum(np.abs(d - 2) - 4.5, 500 + 38 * smooth01((P[:, 1] - 10) / 40) - P[:, 2]), P[:, 2] - (588 - 3 * smooth01((P[:, 1]) / 40)))
    return sun(np.maximum(front, P[:, 1] - 26), np.maximum(back, 14 - P[:, 1]), 3)


# ---- epaulettes: a board on each shoulder, turned a little to the front
BOARD = V(-116, -8, 540)


def board(P, k):
    """Along the board (outwards), across it (forwards), above it."""
    n = V(-0.46, -0.44, 0.77) / np.linalg.norm((-0.46, -0.44, 0.77))
    u = np.cross(V(0, 1, 0), n)
    u = u * -np.sign(u[0]) / np.linalg.norm(u)
    Q = np.c_[P[:, 0] * -k, P[:, 1:]] - BOARD
    return Q @ u, Q @ np.cross(n, u), Q @ n


def epaulette(P, k, gold=False):
    a, b, h = board(P, k)
    h = h + 0.0040 * a ** 2 + 0.0030 * b ** 2
    wide = 35 - 0.10 * a
    e = np.stack([np.abs(a) - 52, np.abs(b) - wide], 1) + 5
    d2 = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 5
    if gold:
        return np.maximum(np.abs(d2 + 11) - 2.6, np.abs(h - 6.5) - 3.4)
    q = np.stack([d2, np.abs(h) - 6.5], 1) + 3
    return 0.9 * (np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - 3)


# ---- shield: its outline and fields are the drawn ones, on a plate bent round the arm
S_AT, S_R = V(209, -150, 330), rot(z=22)
OUT = closed([(482, 98), (482, 98), (505, 121), (540, 141), (575, 150), (610, 152), (645, 144), (675, 128), (694, 108), (704, 91), (718, 91), (718, 91), (729, 130), (737, 190), (741, 260), (739, 320), (729, 390), (709, 455), (678, 525), (645, 588), (615, 624), (615, 624),
              (575, 588), (540, 545), (508, 485), (485, 415), (470, 340), (465, 260), (470, 180)], 400)
SPLIT = [(577, 120), (574, 190), (570, 270), (570, 340), (572, 420), (563, 480), (551, 545), (540, 600)]
ROSE = (610, 367)


def shield_at(P):
    q = local(P, S_AT, S_R)
    return q[:, 0], q[:, 1] + 0.0016 * 0 - 0.0019 * q[:, 0] ** 2 - 0.0002 * (q[:, 2] - 20) ** 2


def plate(P, thick, inset, round_=2.5):
    _, h = shield_at(P)
    q = np.stack([poly(*b_px(P).T, OUT) / BZ * 0.95 + inset, np.abs(h) - thick], 1) + round_
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - round_


def rim(P):
    d2 = poly(*b_px(P).T, OUT) / BZ * 0.95
    _, h = shield_at(P)
    q = np.stack([np.abs(d2 + 8) - 8, np.abs(h) - 10], 1) + 3.5
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - 3.5


def shield_colour(v):
    q = b_px(v)
    _, h = shield_at(v)
    s = np.array(SPLIT, float)
    white = smooth01((np.interp(q[:, 1], s[:, 1], s[:, 0]) - q[:, 0]) / 1.6 + 0.5)[:, None]
    up = smooth01((385 - 0.27 * (q[:, 0] - 570) - q[:, 1]) / 1.6 + 0.5)[:, None]
    c = white * rgb(238, 232, 224) + (1 - white) * (up * rgb(178, 26, 32) + (1 - up) * rgb(20, 92, 56))
    back = smooth01((h - 1) / 2)[:, None]
    return c * (1 - back) + back * rgb(*BROWN)


def rose(P):
    q = (b_px(P) - ROSE) / [1.0, 1.17]
    _, h = shield_at(P)
    r, a = np.hypot(*q.T) / BZ, np.arctan2(q[:, 1], q[:, 0])
    flute = 2.6 * np.abs(np.cos(a * 10)) ** 1.5 * smooth01((r - 14) / 8)
    e = np.stack([r - 47 + 0.6 * np.abs(np.cos(a * 10)), np.abs(h + 6) - 9 + 0.05 * r + flute], 1) + 1.5
    return 0.8 * (np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 1.5)


# ---- legs
def trousers(P):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    d = column(Q, [(117, 73, 4, 46, 44), (123, 74, 4, 60, 58), (141, 75, 4, 65, 63), (156, 73, 4, 58, 56), (170, 70, 4, 52, 52), (207, 66, 4, 56, 57), (232, 58, 5, 50, 54), (262, 50, 6, 44, 48)], 2.1)
    d = np.maximum(d, -(Q[:, 0] - 6 * smooth01((240 - P[:, 2]) / 20)))
    fold = 2.6 * bump(Q[:, 2] - 163 - 10 * np.sin(np.arctan2(Q[:, 0] - 70, -Q[:, 1]) * 1.5), 5) + 1.8 * ridge(P, 110, 9, (0.5, 0.5, 1.2)) * smooth01((230 - P[:, 2]) / 60)
    return d + fold


def boot(P, k):
    q = local(P * [k, 1, 1], (73, 6, 0), rot(z=14))
    d = ell(q, (0, -46, 34), (58, 66, 42))
    d = sun(d, column(q, [(8, 0, 4, 48, 46), (76, 0, 4, 46, 45), (90, 0, 4, 46, 45)], 2.1), 18)
    d = np.maximum(d, 10 - q[:, 2])
    top = np.hypot(q[:, 0], q[:, 1] - 4)
    e = np.stack([np.abs(top - 48) - 8, np.abs(q[:, 2] - 98) - 25], 1) + 3
    d = sun(d, np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3, 1.5)
    return d + 1.6 * bump(q[:, 1] + 40 + 0.012 * q[:, 0] ** 2, 2.4) * (q[:, 2] > 20) * (q[:, 2] < 70)


def sole(P, k):
    q = local(P * [k, 1, 1], (73, 6, 0), rot(z=14))
    p = curve(np.c_[q[:, :2], 0 * q[:, 2]], [(0, -52, 0, 59), (1, -14, 0, 52), (0, 8, 0, 49)], 9)
    e = np.stack([p + 3, np.abs(q[:, 2] - 5) - 8 + 3], 1)
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3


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
    gold = lambda v: rgb(*GOLD) * (1 + 0.04 * noise(v, 30, 2))[:, None]
    if st.want("face"):
        head("head", skin, (-225, -175, -262), (225, 210, 205), 1.7, skin_colour, "toyskin")
        for s in ("r", "l"):
            c = FACE.ball[s][0]
            head("eye_" + s, lambda P: FACE.eyeball(P, s), tuple(c - [58, 42, 58]), tuple(c + [58, 48, 58]), 0.75, lambda v: FACE.eye_colour(v, s), "toyeye", 1)
        for name, f, col, pts in FACE.lines():
            head(name, f, *around(pts, 9), 0.6, col, "toyhair" if name[:4] == "brow" else "paint", 2)
        st.say("face")
    if st.want("hair"):
        for k, (name, o, *_r) in enumerate(LOCKS):
            head("hair_" + name, lock(k), *around(FACE.lay(o[::6]), 34), 1.3, hair_colour, "toyhair", 4)
        head("hair", mass, (-215, -165, -110), (215, 230, 205), 1.8, hair_colour, "toyhair", 5)
        st.say("hair")
    if st.want("hat"):
        red = lambda v: rgb(*RED) * (1 + 0.05 * noise(v * [1, 1, 0.3], 60, 5))[:, None] * (1 - 0.72 * np.maximum(np.where(v[:, 2] - low(v) > SEAM, np.max([bump(np.abs(v[:, 0]) - i, 2.2) for i in PLANKS], 0), np.max([bump(np.abs(v[:, 0]) - i, 2.2) for i in SHORT], 0)), bump(v[:, 2] - low(v) - SEAM, 2.2)))[:, None]
        head("helmet", helmet, (-222, -192, 80), (222, 228, 358), 1.3, red, "rubber", 1)
        head("band", band, (-226, -196, 80), (226, 232, 178), 1.1, gold, "bronze", 1)
        head("fan", fan, *around(FACE.lay(np.array([(283, 235), (482, 235), (382, 137), (382, 303)], float), DOME), 22), 0.8, gold, "bronze", 1)
        n = grad(DOME, GEM_AT[None])[0]
        head("gem", lambda P: ell(local(P, GEM_AT + n * 7, frame(n)), (0, 0, 0), (14.5, 15.5, 7)), tuple(GEM_AT - 26), tuple(GEM_AT + 26), 0.7, (20, 15, 16), "toyeye", 1)
        for k in (-1, 1):
            g = "r" if k < 0 else "l"
            m = lambda lo, hi: (lo, hi) if k < 0 else ((-hi[0], *lo[1:]), (-lo[0], *hi[1:]))
            head("horn_" + g, horn, *m(*around(HORNS[:, :3], 30)), 1.2, horn_colour, "toyskin", 1)
            head("boss_" + g, boss, *m(*around(np.array([BOSS]), 48)), 0.9, gold, "bronze", 1)
        st.say("helmet")
    if st.want("body"):
        green = lambda v: rgb(*GREEN) * (1 + 0.04 * noise(v, 80, 2))[:, None]
        st.vol("tunic", tunic, (-245, -120, 214), (245, 125, 582), 1.7 / fine, green, "cotton", 2, 0.45)
        st.vol("hem", lambda P: np.maximum(np.abs(trunk(P) - 0.5) - 3.2, np.abs(P[:, 2] - 240) - 9), (-140, -120, 226), (140, 125, 254), 1.2, gold, "bronze", 1)
        for k, n in ((-1, "r"), (1, "l")):
            a, b = V(*WRIST[k][0]), V(*WRIST[k][1])
            st.vol("cuff_" + n, lambda P: cuff(P, k), tuple(a - 62), tuple(a + 62), 1.2, rgb(150, 22, 32), "cotton", 2, 0.3)
            st.vol("bracer_" + n, lambda P: bracer(P, k), *around(np.array([a, b]), 46), 1.2, lambda v: rgb(*BROWN) * (1 + 0.06 * noise(v, 40, 3))[:, None], "leather", 2, 0.4)
            c = at(205, 360, -66) if k < 0 else V(155, -100, 344)
            st.vol("hand_" + n, lambda P: hand(P, k), tuple(c - 62), tuple(c + 62), 1.0, rgb(*SKIN), "toyskin", 2, 0.5)
            lo, hi = (-195, -90, 460), (-40, 70, 600)
            lo, hi = (lo, hi) if k < 0 else ((40, *lo[1:]), (195, *hi[1:]))
            st.vol("epaulette_" + n, lambda P: epaulette(P, k), lo, hi, 1.1, rgb(*IVORY), "cotton", 1, 0.3)
            st.vol("braid_" + n, lambda P: epaulette(P, k, True), lo, hi, 0.9, gold, "bronze", 1)
        st.vol("collar", collar, (-105, -110, 470), (105, 100, 600), 1.1, rgb(172, 24, 34), "cotton", 2, 0.35)
        front = (-125, -130, 300), (125, 20, 600)
        ivory = lambda v: rgb(*IVORY) * (1 + 0.03 * noise(v, 60, 5))[:, None]
        st.vol("sash", on_trunk(lambda q: poly(*q.T, SASH), 5.0), *front, 1.2, ivory, "cotton", 2, 0.2)
        st.vol("strap", on_trunk(lambda q: poly(*q.T, STRAP), 5.0), *front, 1.2, rgb(*BROWN), "leather", 2, 0.2)
        st.vol("trim", on_trunk(lambda q: line(q, TRIM, 5.2), 6.5, 4.0), *front, 1.0, rgb(158, 18, 30), "cotton", 1)
        st.vol("sash_back", behind, (-130, 0, 290), (130, 125, 590), 1.4, ivory, "cotton", 2, 0.2)
        over = lambda P: np.minimum(tunic(P), on_trunk(lambda q: np.minimum(poly(*q.T, SASH), poly(*q.T, STRAP)), 5.0)(P))
        for n, (bx, by), r in (("medal_r", (337, 242), 26), ("medal_l", (443, 196), 28.5), ("stud_r", (393, 146), 12.5), ("stud_l", (466, 120), 10)):
            c = hit(over, bx, by)
            ax = grad(tunic, c[None])[0]
            R, r = frame(ax), r / BZ
            if n[0] == "s":
                st.vol(n, lambda P: ell(local(P, c, R), (0, 0, 2), (r, r, r * 0.8)), tuple(c - 20), tuple(c + 20), 0.7, gold, "bronze", 1)
                continue

            def coin(P):
                q = local(P, c + ax * 2, R)
                rho, a = np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 1], q[:, 0])
                mark = np.abs(np.sin(rho * 0.62)) ** 3 if n == "medal_r" else np.abs(np.cos(a * 8)) ** 3 * smooth01((rho - 5) / 3) * smooth01((r - 5 - rho) / 2)
                return disc(P, c + ax * 2, R, r, 4.6, 2) + 1.5 * mark * (q[:, 2] > 2)
            st.vol(n, coin, tuple(c - 36), tuple(c + 36), 0.7, lambda v: rgb(196, 140, 58) * (0.72 + 0.28 * smooth01((local(v, c, R)[:, 2] - 4.2) / 1.8))[:, None], "bronze", 1)
        a, b = hit(over, 402, 154, 1), hit(over, 426, 170, 1)
        st.vol("chain", lambda P: curve(P, [(*a, 2), (*(a / 2 + b / 2), 2), (*b, 2)], 8), *around(np.array([a, b]), 8), 0.7, rgb(150, 92, 50), "bronze", 1)
        belt = lambda P: np.maximum(np.abs(column(P, TUNIC, 2.2) - 5) - 5, np.abs(P[:, 2] - 308) - 21)
        ribs = lambda P: np.max([bump(P[:, 0] - X(i), 1.0) for i in (246, 262, 285, 300, 402, 424, 440, 456)], 0) * (P[:, 1] < 20) + np.abs(np.cos(P[:, 0] / 9)) ** 24 * (P[:, 1] >= 20)
        st.vol("belt", lambda P: sun(belt(P), np.maximum(np.abs(column(P, TUNIC, 2.2) - 6) - 5.5, np.abs(np.abs(P[:, 2] - 308) - 18) - 3), 1) + 1.0 * ribs(P), (-130, -110, 280), (130, 115, 336), 1.0, lambda v: rgb(*IVORY) * (1 - 0.5 * ribs(v))[:, None], "cotton", 1, 0.2)
        for i, (bx, by, r) in enumerate(((272, 360, 5), (303, 365, 6), (258, 357, 4), (405, 367, 8), (432, 361, 5), (455, 356, 5))):
            c = hit(belt, bx, by)
            st.vol("point_%d" % i, lambda P: (np.abs(local(P, c)) @ V(1, 1, 1.15) - r) * 0.55, tuple(c - 10), tuple(c + 10), 0.6, gold, "bronze", 1)
        c = hit(belt, 352, 370)
        R = frame((0, -1, 0.05))
        st.vol("buckle", lambda P: ssub(disc(P, c, R, 28, 8, 3.5), disc(P, c + [0, -8, 0], R, 21.5, 6, 1), 1.5), tuple(c - 34), tuple(c + 34), 0.8, gold, "bronze", 1)
        st.vol("ruby", lambda P: ell(P, c + [0, -4, 0], (21.5, 11, 21.5)), tuple(c - 28), tuple(c + 28), 0.8, rgb(*GEM), "toyeye", 1)
        st.vol("trousers", trousers, (-150, -80, 112), (150, 90, 270), 1.5 / fine, rgb(*IVORY), "cotton", 2, 0.5)
        for k, n in ((-1, "r"), (1, "l")):
            lo, hi = (min(0, k * 165), -140, -4), (max(0, k * 165), 80, 130)
            st.vol("boot_" + n, lambda P: boot(P, k), lo, hi, 1.4, lambda v: rgb(*BROWN) * (1 + 0.06 * noise(v, 40, 3))[:, None], "leather", 2, 0.45)
            st.vol("sole_" + n, lambda P: sole(P, k), lo, hi[:2] + (22,), 1.3, rgb(48, 30, 28), "rubber")
        n = 64
        top = [(r, 0) for r in np.linspace(246, 0.5, n)]
        flat = lambda t: (t[0] * [1, 0.86, 1] + [2, 0, 0], *t[1:])                       # a little oval, as drawn
        st.solid("plinth", flat(lathe([(0.5, -30)] + [(r, -30) for r in np.linspace(20, 247, n)] + [(250, -27), (251, -5), (249, -1)] + top, (0, 0, 0), 260)), lambda v: np.where((v[:, 2] > -3)[:, None], rgb(120, 38, 38), rgb(66, 38, 38)), "lacquer")
        st.say("body")
    if st.want("shield"):
        box = (80, -240, 80), (345, -70, 570)
        st.vol("shield", lambda P: plate(P, 5.5, 5), *box, 1.3, shield_colour, "rubber", 1)
        st.vol("shield_rim", rim, *box, 1.2, gold, "bronze", 1)
        st.vol("rose", rose, (150, -230, 270), (270, -110, 390), 0.8, gold, "bronze", 1)
        c = hit(rose, *ROSE)
        st.vol("rose_gem", lambda P: ell(local(P, c + S_R @ V(6, 1, 0), S_R), (0, 0, 0), (17.5, 11, 19.5)), tuple(c - 30), tuple(c + 34), 0.8, rgb(*GEM), "toyeye", 1)
        y = lambda x, z: [t for t in np.arange(-240, 0, 1.0) if abs(shield_at(V(x, t, z)[None])[1][0]) < 1][0] + 4
        grip = [(158, y(158, 384), 384, 6.5), (158, -112, 366, 7.5), (158, -112, 316, 7.5), (158, y(158, 300), 300, 6.5)]
        st.vol("grip", lambda P: curve(P, grip, 16), (140, -190, 285), (176, -90, 400), 1.0, rgb(*BROWN), "leather", 1)
        st.say("shield")
    bpy.context.scene["rig"] = "left"                                                    # the drawing is lit from its left
    c = (0, 0, 780)
    st.save(out, {"draw": (0, 8, (0, 0, 542), 1280, 0.8), "front": (0, 4, (0, 0, 542), 1290, 0.8), "face": (0, 8, (0, 0, 745), 420, 1.2), "face_front": (0, 3, c, 440, 1.2), "face_side": (90, 3, c, 560, 1.2), "face_quarter": (38, 3, c, 500, 1.2),
                  "head": (0, 8, (0, 0, 850), 660, 1.1), "back": (180, 4, (0, 0, 542), 1290, 0.8), "side": (90, 4, (0, 0, 542), 1290, 0.8), "quarter": (42, 4, (0, 0, 542), 1290, 0.8), "other": (-50, 4, (0, 0, 542), 1290, 0.8), "chest": (0, 8, (-20, 0, 440), 420, 1.2),
                  "shield": (22, 8, (209, -150, 330), 540, 0.7)}, "gen10")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--only", default="", help="beginnings of names: tunic,cuff")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    build(a.sheet, a.out, [p for p in a.parts.split(",") if p], a.fine, *([p for p in v.split(",") if p] for v in (a.only, a.skip)))
