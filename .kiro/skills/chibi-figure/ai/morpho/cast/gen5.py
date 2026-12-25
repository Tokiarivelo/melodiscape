"""Generation 5: a man with curls and a goatee, arms crossed, printed T-shirt, cargo trousers, high-top shoes.

~/.venvs/bpy/bin/python -m morpho.cast.gen5 SHEET.png OUT.blend --panels DIR [--parts head,hair,...] [--curls 1] [--fine 1]   (from ai/)
The head is `head.py`'s anatomy carried to an adult's proportions by `grow` (longer chin, wider nose and mouth, deeper skull). Its rows are the
reconciled ones of `morpho.panels` (DIR); what the boards still ask for, on every angle, is in gen5.json (`morpho.calibrate`).
The body's tables are read on the sheet, which looks down on the figure by EL degrees: `lift` gives each point its true height.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from .. import figure, hair, head, oval, paint
from ..kit import V, bump, cone, curve, ell, evaluate, grad, grid_faces, mesh, noise, pchip, relax, smooth01, ssub, sun, tubes
from .stage import Stage, box, column, disc, frame, hand_colour, lathe, local, mix, posed_hand, print_on, rgb, ridge, rot, tube

X0, Z0 = 318, 1180                                   # the sheet's pixel of the axis and of the soles
K = 1.093                                            # head units -> pixels (129 px between the pupils)
EL = 6.5                                             # the sheet's camera looks down: asin(height / width of the plinth's top)
SIN, COS = math.sin(math.radians(EL)), math.cos(math.radians(EL))
AT, ROLL = V(2.5, -108, 917), 9.1                    # fitted: morpho.posefit
YAW, PITCH = -8.3, 6.9                              # the figure looks a little to its right, chin up
FIT = json.loads(Path(__file__).with_suffix(".json").read_text()) if Path(__file__).with_suffix(".json").exists() else {}


def lift(rows):
    """Table rows read on the sheet ((x, y, z, ...), z on the picture) -> their true height under a camera that looks down."""
    return [(q[0], q[1], (q[2] - q[1] * SIN) / COS, *q[3:]) for q in rows]


def seen(P):
    """Figure points as the sheet's picture shows them: where a print must be read."""
    return np.c_[P[:, 0], P[:, 1], P[:, 2] * COS + P[:, 1] * SIN]


SHIFT = [(-200, -27), (-112, -13), (-60, -12.5), (-20, -3), (20, 0), (150, 0)]     # the drawn face is turned a little
SKIN = None

# his own measures (head.py's tables hold generation 8's): hairline, lids, the profile's front line
head.HAIRLINE = [(-64, 107), (-10, 107), (12, 107), (22, 66), (26, 46), (34, 37), (46, 29), (52, 18), (53, 4), (57, -22), (62, -32), (69, -32), (74, -16), (82, 0), (92, 6), (104, 0),
                 (112, -22), (120, -70), (128, -98), (138, -110), (320, -118)]
hair.FRONT = [(-10, 150), (18, 150), (30, 130), (40, 123), (52, 118), (75, 116), (92, 115), (110, 110), (125, 100)]
hair.FADE = 0.45
hair.FRINGE = [(-1, 0), (1, 0)]
hair.MORE = dict(front=26, back=-4, top=-10, all=-13)
hair.RING = dict(size=14.0, turns=(1.2, 2.1), space=11.2, strands=24, gauge=0.46)
head.EAR_RAKE, head.EAR_DROP = (2.0, 11.0), 13.0
head.EAR_ROOT = ((18, -62, -12, 10), (4, -62, -22, 11), (-12, -58, -32, 12))      # the lobe runs into the cheek
head.EAR_U, head.EAR_N = V(0.44, 0.898, 0.0), V(0.898, -0.44, 0.0)      # his ears lie closer to the head than the child's
head.EYE = dict(x=60.0, y=18.0, z=0.0, r=36.0, iris_x=60.0, iris_r=17.0, pupil=10.5, glints=((-6.5, 5.5, 3.6, 1.0), (5.5, -7.5, 1.8, 0.35)))
head.EAR_SIZE, head.EAR_Y = (0.90, 0.98), -40.0
hair.STYLE = "ringlets"
head.LID = np.array([(33, -9, -8), (38, -10.8, -1.5), (45, -12, 5.6), (52, -12.5, 9.6), (59, -12.2, 10.6), (67, -11, 10), (74, -8.4, 7.6),
                     (81, -4.4, 4.4), (87, -0.2, 1.0)], float)
# the head from its own outlines (oval.py); the "profile" is a drawing seen from 66 degrees (morpho.angles), set back here to a true one
SKULL = [(218, 1, 98, 99, 99.5, 101), (216, 22, 78, 99, 100, 124), (212, 42, 60, 98, 101, 146), (205, 62, 40, 96, 103, 170),
         (195, 79, 21, 92, 106, 191), (180, 96, 2, 84, 110, 212), (160, 109, -8, 74, 112, 228), (140, 116, -18, 64, 114, 237),
         (120, 119, -24, 56, 116, 242), (100, 119, -26, 50, 118, 244), (80, 118.5, -27, 48, 120, 244), (60, 119, -27, 48, 120, 243),
         (40, 121, -28.3, 48, 120, 241), (20, 124.5, -25.4, 48, 120, 239), (0, 127, -17, 48, 120, 235), (-20, 127.5, -13, 48, 118, 226),
         (-40, 126.5, -17.2, 48, 115, 212), (-60, 123.5, -22.1, 47, 108, 194), (-80, 118, -24.4, 45, 98, 173), (-90, 113.5, -24.6, 43, 86, 157),
         (-100, 108.5, -24.2, 40, 72, 140), (-110, 103, -23.4, 37, 58, 120), (-120, 95.5, -22.2, 33, 45, 100), (-130, 85.5, -22, 27, 35, 82),
         (-140, 74, -20, 21, 27, 66), (-150, 60, -16, 14, 20, 53), (-160, 45, -10, 9, 15, 45), (-168, 31, -3, 7, 11, 31), (-173, 20, 2, 7, 10, 21),
         (-175, 12, 5, 8.5, 9.5, 14), (-176, 1, 8, 8.8, 9.2, 10)]
oval.ROWS = {n: [(r[0], r[i + 1]) for r in SKULL] for i, n in enumerate(("width", "front", "from", "to", "back"))}
oval.ROWS["square"] = [(-176, 2), (-120, 2), (-100, 2.2), (-80, 2.35), (-60, 2.46), (-30, 2.53), (20, 2.6), (60, 2.5), (110, 2.2), (150, 2), (218, 2)]
oval.LINE = [(218, 98, 60), (100, -31, 60), (80, -32, 60), (60, -33, 58), (45, -35.5, 52), (32, -38, 44), (22, -38, 34), (12, -35.5, 26), (0, -33, 22), (-20, -32, 22), (-40, -33, 24), (-60, -37, 28), (-68, -42, 34),
             (-76, -47, 38), (-84, -44.5, 41), (-92, -41, 43), (-101, -36, 43), (-110, -34, 41), (-116, -33.5, 38), (-122, -32.5, 34), (-128, -30, 31), (-136, -28.5, 31), (-146, -27.5, 33), (-155, -25, 34),
             (-162, -20, 34), (-168, -13, 34), (-172, -6, 34), (-175, 1, 34), (-176, 8, 34)]
oval.NOSE = dict(bridge=((0, -9, 8), (0, -28, -38), 12, 17), tip=((0, -41.5, -54), (21, 18, 15.5)), wing=((26.5, -31, -55.5), (13.5, 13.5, 11.5)), nostril=((19, -42, -64.5), (7.5, 9, 4.2)))
oval.LIPS = dict(top=[(0, -88), (6, -86.4), (12, -85.4), (20, -87.4), (30, -91), (40, -95), (48, -97.3), (54, -98)], seam=[(0, -101), (6, -100.2), (14, -99), (25, -99.4), (38, -98.8), (48, -97.6), (54, -97.4)],
                 low=[(0, -115), (10, -114.6), (20, -112.8), (30, -109.4), (40, -104.4), (48, -99.8), (54, -98)], bulge=(5.6, 7.2))
oval.NECK, oval.CHEST, oval.NECK_FLAT = ((0, 103, -60), (0, 102, -275), 57, 57), ((0, 108, -268), (108, 60, 66)), 1.13
oval.FOLD = (((42, -58), (52, -72), (60, -84), (64, -98), (60, -112)), 0.7)
head.SHAPE, head.TILT = oval.shape, 0.24
oval.RELIEF = FIT.get("relief", {})                     # brow, sockets, cheeks: what TripoSR's heads agree on (morpho.prior)
paint.MOUTH, paint.NOSTRIL, paint.FACE_HALF, paint.FRONT_TO = (-99, 53), (19, -42, -65), 127.0, 118.0
hair.FIT = np.array(FIT.get("hair", []), float).reshape(-1, 4)
# the head-only panels in the grown head's frame over K (view_face.png, view_profile.png)
FACE_PANEL = (134.8, 175.8, -2.7, 1.531, -205, 205, -190, 250)
SIDE_PANEL = (89.7, 179.3, 0.0, 1.531, -140, 270, -190, 260)


def grow(v):
    return np.asarray(v, float) * K


def pose(v):
    """The head's own turn, nod, lean and place."""
    a = math.radians(ROLL)
    w = smooth01((v[:, 2] + 262) / 62)                   # the turn fades down the neck, below the chin (-188): higher, the jaw stays behind
    y0 = 90.0
    b, t = np.radians(YAW) * w, np.radians(PITCH) * w
    x, y = v[:, 0], v[:, 1] - y0
    x, y = np.cos(b) * x - np.sin(b) * y, np.sin(b) * x + np.cos(b) * y
    z = v[:, 2] + 150
    y, z = np.cos(t) * y + np.sin(t) * z, np.cos(t) * z - np.sin(t) * y
    v = np.stack([x, y + y0, z - 150], 1)
    c, s = math.cos(a), math.sin(a)
    return np.stack([c * v[:, 0] - s * v[:, 2], v[:, 1], s * v[:, 0] + c * v[:, 2]], 1) + AT


def place(v):
    return pose(grow(v))


def under_collar(v, own):
    """The bust stays inside the T-shirt: nothing is wider than the neck's opening. own: the same points in the head's own frame; a leaning
    head brings one corner of the jaw down to the collar, and the jaw must not be pressed."""
    q = v - V(*NECK)
    h = q[:, 2] - NECK_TILT * q[:, 1] - 0.07 * q[:, 0]
    r = np.hypot(q[:, 0] / 66, q[:, 1] / 61) + 1e-9
    jaw = np.maximum(smooth01((own[:, 2] + 188) / 22), smooth01((own[:, 2] + 225) / 25) * smooth01((38 - own[:, 1]) / 20))      # above the throat, or the chin before it
    top = 1.02 + 3.0 * np.maximum(smooth01((h - 58) / 60), jaw)
    k = (1 + (r / top) ** 24) ** (-1 / 24)                                       # a soft limit: a hard one is a ledge round the neck
    return np.c_[q[:, :2] * k[:, None], q[:, 2] + 0.8 * np.minimum(h, 0)] + V(*NECK)          # its cut end hides deep in the shirt


def beard(rng, n=3000):
    """A goatee: short hairs rooted on the chin, combed down and in."""
    v, _ = mesh(lambda P: head.skin(P, ears=False), (-80, -70, -185), (80, 60, -112), 2.0)
    x, z = np.abs(v[:, 0]), v[:, 2]
    v = v[(x < 55) & (v[:, 1] < 26) & (z < -118) & (z > -182)]
    x, z = np.abs(v[:, 0]), v[:, 2]
    w = 0.02 + smooth01((-133 + 0.05 * x + 6 * noise(v, 14, 4) - z) / 26) ** 2.2       # sparse under the lip, dense under the chin: no hedge
    w *= smooth01((55 - x) / 13) + 0.03
    p = v[rng.choice(len(v), n, p=w / w.sum())] + rng.normal(0, 0.8, (n, 3))
    f = lambda P: head.skin(P, ears=False)
    N = grad(f, p)
    p -= N * evaluate(f, p)[:, None]
    d = N * 0.12 + np.c_[-p[:, 0] * 0.012, np.full(n, 0.05), np.full(n, -0.8)] + rng.normal(0, 0.30, (n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    k = np.linspace(0, 1, 7)
    ln = rng.uniform(2.2, 5.0, (n, 1, 1)) * (0.6 + 0.4 * smooth01((-142 - p[:, 2:3, None]) / 12))
    P = p[:, None] + ln * k[None, :, None] * d[:, None] + ln * 0.25 * (k ** 2)[None, :, None] * V(0, 0.6, -0.5)
    return tubes(P, np.repeat(0.27 * (1 - 0.7 * k)[None], n, 0), 3)


# ---- body: rows are (z, cx, cy, rx, ry) read on the sheet; the depths are an adult chibi's ratios
SHIRT = [(334, 5, 0, 144, 106), (360, 5, 0, 142, 105), (410, 8, 2, 132, 100), (470, 7, 2, 130, 98), (560, 9, 2, 132, 97), (620, 18, 4, 134, 90),
         (655, 30, 4, 134, 82), (680, 37, 3, 112, 75), (700, 39, 0, 86, 71), (726, 37, -3, 75, 66)]
ARM_R = [(154, -12, 588, 40), (158, -28, 550, 42), (128, -68, 474, 41), (100, -100, 462, 40)]          # viewer's right: upper arm to elbow
FORE_R = [(118, -84, 462, 40), (60, -122, 468, 38), (-20, -132, 490, 33), (-88, -118, 508, 26), (-112, -108, 514, 24), (-140, -92, 516, 22)]
ARM_L = [(-122, -8, 586, 30), (-141, -24, 545, 37), (-157, -50, 476, 39), (-152, -76, 452, 38)]
FORE_L = [(-160, -66, 455, 38), (-110, -98, 450, 36), (-30, -104, 462, 31), (30, -108, 498, 27), (52, -112, 512, 24)]
ARM_R, FORE_R, ARM_L, FORE_L = map(lift, (ARM_R, FORE_R, ARM_L, FORE_L))
FINGERS = [[(44, -122, 538, 10), (72, -131, 556, 9), (98, -128, 567, 7.6)], [(46, -126, 528, 10.4), (78, -136, 549, 9.6), (109, -131, 558, 8)],
           [(48, -127, 519, 10), (80, -137, 536, 9.2), (105, -134, 543, 7.8)], [(50, -124, 510, 9), (72, -134, 521, 8.2), (89, -134, 526, 7)]]
FINGERS = [lift(J) for J in FINGERS]
LEG_L = [(84, -76, 4, 60, 66), (120, -76, 4, 63, 70), (150, -77, 2, 62, 70), (180, -75, 0, 62, 72), (225, -73, 0, 61, 74), (290, -67, 0, 70, 82), (345, -62, 2, 78, 94)]
LEG_R = [(82, 134, 2, 58, 66), (118, 130, 2, 69, 72), (150, 125, 0, 62, 70), (180, 111, -2, 68, 74), (225, 97, -2, 70, 78), (290, 74, 0, 77, 86), (345, 66, 2, 80, 94)]
SHOES = [((-110, -18, 0), -56), ((145, -36, 0), 20)]


NECK, NECK_TILT = (34, -5, 690), 0.50                  # the neckline: its centre and its slope from front to back


SLEEVES = [([(122, 4, 630, 60), (154, -8, 604, 61), (147, -36, 510, 58)], (0.10, -0.42, -0.90)),
           ([(-94, 6, 612, 52), (-126, -4, 577, 53), (-146, -26, 516, 55)], (-0.30, -0.30, -0.90))]          # the axis, what the opening looks at
# the same man with his arms open (`--pose open`), read on the drawing src/open/drawing.png: his right arm (watch) first
OPEN_SLEEVES = [([(122, 4, 630, 60), (152, 0, 600, 60), (184, -8, 520, 54)], (0.33, -0.08, -0.94)),
                ([(-94, 6, 612, 52), (-124, 2, 580, 54), (-164, -6, 514, 52)], (-0.33, -0.08, -0.94))]
OPEN_ARM = {-1: lift([(-124, 0, 590, 30), (-148, -2, 545, 38), (-180, -8, 470, 39), (-203, -17, 420, 35.5), (-221, -27, 380, 26)]),
            1: lift([(150, 0, 590, 34), (172, -2, 545, 40), (200, -8, 470, 39.5), (222, -17, 420, 35.5), (239, -27, 380, 26)])}
OPEN_HAND = 1.06                                       # the hands' size
OPENED = False


def open_wrist(k):
    """(wrist, frame) of a hanging hand: the third axis up the forearm, the back of the hand half to the front."""
    a, b = (V(*OPEN_ARM[k][i][:3]) for i in (-2, -1))
    up = (a - b) / np.linalg.norm(a - b)
    x = V(k, -0.80, 0.0)
    x = x - up * (x @ up)
    x /= np.linalg.norm(x)                             # the back of the hand
    y = np.cross(up, x) * k
    return b - up * 4, np.stack([x * k, y, up], 1)


HEM, CUFF = 17.0, 15.0                                 # the folded bands at the bottom and on the sleeves


def shirt_parts(P):
    """Distances to the trunk and the sleeves, and each sleeve's height above its opening."""
    out = [column(P, SHIRT)]
    for a, c in OPEN_SLEEVES if OPENED else SLEEVES:
        c = V(*c) / np.linalg.norm(c)
        out.append((curve(P, a, 9), (P - V(*a[2][:3])) @ c))
    return out


def shirt(P, hollow=True):
    x, z = P[:, 0], P[:, 2]
    d, *arms = shirt_parts(P)
    band = z - 334 - HEM
    d = d - 1.8 * smooth01(-band / 1.2) + 0.9 * bump(band - 1.2, 1.1)                                        # the hem is folded twice: a step and its stitching
    trunk = d
    for t, h in arms:
        t = t - 1.8 * smooth01((h + CUFF) / 1.2) + 0.9 * bump(h + CUFF + 1.2, 1.1)
        t = np.maximum(t, h)
        d = sun(d, t, 14) + 1.5 * bump(trunk - t, 2.6) * smooth01((z - 520) / 40)                              # the armhole's seam
    w = 0.7 * ridge(P, 120, 3, (0.8, 0.8, 1.5)) * smooth01((500 - z) / 60) * smooth01((z - 352) / 30)
    w = w + 1.0 * ridge(P, 95, 9, (0.7, 1, 1.2)) * smooth01((np.abs(x - 10) - 95) / 25) * smooth01((z - 540) / 40)
    slant = np.c_[x, P[:, 1], z + 0.45 * np.abs(x - 10)]                                                   # cloth hangs from the armpits and gathers over the belt
    w = w + 1.1 * ridge(slant, 80, 21, (0.6, 0.8, 1.6)) * smooth01((470 - z) / 50) * smooth01((z - 354) / 20)
    d = d - 3.4 * w
    if hollow:
        q = P - V(*NECK)
        n = q[:, 2] - NECK_TILT * q[:, 1] - 0.07 * q[:, 0]
        neck = np.maximum((np.hypot(q[:, 0] / 74, q[:, 1] / 68) - 1) * 68, -4 - n)
        lid = n - 2 - 0.5 * np.maximum(np.abs(q[:, 0]) - 82, 0)                                              # nothing stands above the neckline
        d = -sun(-ssub(d, neck, 3), -lid, 6)
        for (a, c), (_, h) in zip(OPEN_SLEEVES if OPENED else SLEEVES, arms):
            q = local(P, a[2][:3], frame(c))
            d = ssub(d, np.maximum(np.hypot(q[:, 0], q[:, 1]) - a[2][3] + 7, -22 - q[:, 2]), 2)
    return d


def decal(sheet, step=0.35):
    """The chest's print as a thin film of its own, cut along the letters: the shirt's mesh is too coarse to carry their edges."""
    from PIL import Image
    from scipy import ndimage as nd
    x0, y0, x1, y1 = 232, 575, 348, 656
    im = np.asarray(Image.open(sheet).convert("RGB").crop((x0, y0, x1, y1)).resize(((x1 - x0) * 8, (y1 - y0) * 8), Image.BICUBIC), float) / 255
    r, g, b = [nd.gaussian_filter(im[..., i], 2.5) for i in range(3)]
    white, red = np.minimum(r, np.minimum(g, b)) > 0.55, (r - g > 0.26) & (g < 0.36)
    u, v = np.meshgrid(np.arange(x0 + 1, x1 - 1, step), np.arange(y0 + 1, y1 - 1, step))
    at = lambda m: nd.map_coordinates(nd.gaussian_filter(m.astype(float), 2.0), [(v - y0) * 8, (u - x0) * 8], order=1) > 0.5
    w, k = at(white), at(red)
    lab, n = nd.label(w | k)                                                   # crumbs between letters, the watch's glint
    size = nd.sum(w | k, lab, range(n + 1))
    ink = (w | k) & (size[lab] > 120) & (OPENED | ~((u - X0 < -56) & (Z0 - v < 541)))
    x, sz = u.ravel() - X0, Z0 - v.ravel()
    y = np.full(len(x), -190.0)
    f = lambda P: shirt(P)
    use = ink.ravel()
    for _ in range(40):                                                        # along the sheet's line of sight to the cloth
        P = np.c_[x, y, (sz - y * SIN) / COS]
        y[use] += np.maximum(evaluate(f, P[use]), -2) * 0.9
    P = np.c_[x, y - 0.45, (sz - y * SIN) / COS]
    n = u.shape[1]
    q = grid_faces(n, u.shape[0])
    q = q[ink.ravel()[q].all(1)]
    keep, inv = np.unique(q, return_inverse=True)
    v = P[keep]
    decal.colour = np.where(w.ravel()[keep][:, None], rgb(240, 238, 236), rgb(206, 34, 40))
    lo, m = v + V(0, 1.6, 0), len(v)
    f = inv.reshape(-1, 4)
    e = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)])
    _, first, count = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True)
    e = e[first[count == 1]]
    return np.r_[v, lo], np.r_[f, f[:, ::-1] + m, np.c_[e[:, ::-1], e + m]]


def thread(c, line, along, on=1.0, k=0.35, col=None):
    """Stitches: short light dashes on a line (0 on it) that runs along a coordinate."""
    return mix(c, bump(line, 0.9) * (np.sin(along * 1.15) > -0.35) * on * k, rgb(128, 118, 122) if col is None else col)


def body_colour():
    def f(v):
        c = np.repeat(rgb(58, 51, 55)[None], len(v), 0) * (1 + 0.08 * noise(v, 5, 2) + 0.06 * noise(v, 70, 5))[:, None]
        _, *arms = shirt_parts(v)
        a = np.arctan2(v[:, 1], v[:, 0] - 6) * 130
        thread(c, v[:, 2] - 334 - HEM + 2.5, a)
        for t, h in arms:
            thread(c, h + CUFF - 2.5, v[:, 0] + v[:, 1], np.abs(t) < 6)
        return c
    return f


def fore(P, pts):
    return curve(P, pts, 26)


def arm_l(P):
    d = sun(curve(P, ARM_L, 14), fore(P, FORE_L), 14)
    return d


def hand_l(P):
    """The hand that comes out over the other arm: back, four fingers, nails."""
    d = curve(P, lift([(20, -106, 492, 27), (36, -112, 508, 24), (48, -116, 520, 22)]), 8)
    d = sun(d, ell(P, lift([(50, -118, 524)])[0], (20, 13, 21)), 8)
    f = None
    for J in FINGERS:
        e = curve(P, J, 12)
        f = e if f is None else sun(f, e, 0.8)
    d = sun(d, f, 5)
    for c, r in nails():
        d = np.minimum(d, ell(P, c, r))
    return d


def nails():
    return [((J[-1][0] - 1, J[-1][1] - J[-1][3] * 0.78, J[-1][2] + 1), (6.4, 2.0, 4.6)) for J in FINGERS]


def arm_r(P):
    d = sun(curve(P, ARM_R, 14), fore(P, FORE_R), 14)
    return sun(d, ell(P, lift([(-140, -96, 516)])[0], (22, 15, 21)), 9)


def flesh(base):
    def f(v):
        c = np.repeat(base[None], len(v), 0) * (1 + 0.05 * noise(v, 55, 5) + 0.03 * noise(v, 9, 6))[:, None]
        r = np.zeros(len(v))
        for J in FINGERS:
            r = np.maximum(r, bump(np.linalg.norm(v - J[-1][:3], axis=1), 11))
        for e in ((106, -98, 450), (-160, -66, 442)):
            r = np.maximum(r, 0.7 * bump(np.linalg.norm(v - V(*e), axis=1), 34))
        c = c * (1 + np.outer(r, [0.08, -0.10, -0.13]))
        for n, q in nails():
            mix(c, smooth01((1.12 - np.sqrt((((v - n) / q) ** 2).sum(1))) / 0.1), rgb(238, 176, 148))
        return c
    return f


def trousers(P):
    x, z = P[:, 0], P[:, 2]
    legs = [column(P, r, 2.1) for r in (LEG_L, LEG_R)]
    d = sun(legs[0], legs[1], 6)
    d = sun(d, column(P, [(276, 8, 2, 52, 60), (290, 6, 2, 104, 82), (308, 4, 2, 130, 92), (345, 4, 0, 136, 98), (372, 5, 0, 132, 96)]), 16)
    low = smooth01((215 - z) / 70)
    lean = np.c_[P[:, 0], P[:, 1], P[:, 2] + 0.35 * P[:, 0] + 0.2 * P[:, 1]]                                   # folds run aslant, not in rings
    d = d - ((1.7 + 4.8 * low) * ridge(lean, 120, 11, (0.55, 0.55, 1.6)) + 2.2 * low * ridge(lean, 62, 4, (0.6, 0.6, 1.5))) * smooth01((z - 98) / 22) + 1.5 * low
    top = z - 104 - 0.06 * np.where(x < 20, -x - 76, x - 134)
    d = d - 2.8 * smooth01(-top / 1.4) + 1.2 * bump(top - 1.6, 1.4)               # the turned-up cuff
    seam = np.where(x < 20, np.abs(P[:, 1] + 4), np.abs(P[:, 1] + 2))
    d = d + 1.0 * bump(seam, 1.6) * (np.abs(x - 20) > 60)
    d = d + 1.4 * bump(np.hypot((x + 3) / 1.0, (z - 318) / 2.2) - 16, 1.6) * (P[:, 1] < 0) * (x > -3)   # the fly
    return d


def denim(v):
    c = rgb(62, 53, 55) * (1 + 0.10 * noise(v, 4, 2) + 0.06 * noise(v, 60, 5))[:, None]
    x, z = v[:, 0], v[:, 2]
    top = z - 104 - 0.06 * np.where(x < 20, -x - 76, x - 134)
    a = np.arctan2(v[:, 1], x - np.where(x < 20, -76, 130)) * 64
    thread(c, top + 3.5, a, k=0.25)
    return c


def pocket(P, c, R, k=1.0):
    d = box(P, c, (30 * k, 13, 52), 6, R)
    q = local(P, c, R)
    d = d + 1.6 * bump(q[:, 0] - 6, 2) * (q[:, 2] < 14)
    flap = box(P, V(*c) + R @ V(0, -3, 32), (30 * k + 3.5, 15, 19), 5, R)
    return np.minimum(d, flap)


# ---- shoe in its own frame: u across, v along (toe negative), z up
def plan(q, k=0.0):
    a = np.stack([q[:, 0], q[:, 1], 0 * q[:, 2]], 1)
    return curve(a, [(3, -64, 0, 38), (2, -20, 0, 38), (0, 24, 0, 33), (0, 56, 0, 34)], 12) - k


def slab(q, k, z0, z1, e=3):
    d = np.stack([plan(q, k) + e, np.maximum(z0 - q[:, 2], q[:, 2] - z1) + e], 1)
    return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - e


def upper(q):
    d = ell(q, (3, -62, 28), (37, 40, 24))
    d = sun(d, cone(q, (2, -42, 40), (0, 22, 72), 32, 35), 14)
    d = sun(d, ell(q, (0, 48, 46), (34, 40, 58)), 14)
    d = sun(d, cone(q, (0, 38, 60), (0, 42, 96), 37, 40), 12)
    d = np.maximum(d, plan(q, -1))
    d = ssub(d, cone(q, (0, 40, 96), (0, 42, 140), 31, 36), 4)
    d = np.maximum(d, np.maximum(24 - q[:, 2], q[:, 2] - 108))
    return d - 1.5 * smooth01((toe_cap(q) + 1.2) / 2.4) - 1.2 * smooth01((lace_panel(q) + 1.2) / 2.4) - 1.2 * smooth01((heel(q) + 1.2) / 2.4)


def toe_cap(q):
    """> 0 on the dark rand round the toe."""
    return np.minimum(-34 - q[:, 1] + 0.10 * np.abs(q[:, 0]), np.hypot(q[:, 0] * 1.05, (q[:, 1] + 58) * 0.95) - 26)


def lace_panel(q):
    return np.minimum(25 + 0.05 * (q[:, 1] + 30) - np.abs(q[:, 0]) + 12 * bump(q[:, 1] + 30, 12), np.minimum(q[:, 1] + 40, 24 - q[:, 1]))


def heel(q):
    return q[:, 1] - 44 - 0.35 * (60 - q[:, 2])


def stripe(q):
    """The side panel's curved stripe."""
    t = np.clip((q[:, 1] + 26) / 66, 0, 1)
    mid = 40 + 30 * t ** 1.6 + 10 * (1 - smooth01(t / 0.25))
    return np.where((q[:, 1] > -26) & (q[:, 1] < 40), 6.5 * np.sin(np.pi * np.clip(0.12 + 0.88 * (1 - t), 0, 1)) ** 0.7 - np.abs(q[:, 2] - mid), -9)


def shoe_colour(at, R):
    def f(v):
        q = local(v, at, R)
        black, red = rgb(30, 27, 29), rgb(178, 24, 32)
        c = np.repeat(rgb(238, 235, 232)[None], len(v), 0)
        side = np.abs(q[:, 0]) > 14
        mix(c, smooth01((stripe(q) + 0.6) / 1.2) * side, rgb(150, 144, 142))
        mix(c, bump(stripe(q), 0.9) * side * (stripe(q) > -5), rgb(80, 76, 76))
        h = heel(q)
        mix(c, smooth01((h + 0.6) / 1.2), black)
        mix(c, bump(h - 2, 2.4), red)
        for g in (toe_cap(q), lace_panel(q)):
            mix(c, smooth01((g + 0.6) / 1.2), black)
        mix(c, smooth01((q[:, 2] - 84) / 3), black)
        dots = bump(np.hypot((q[:, 0] + 9) % 9 - 4.5, (q[:, 1] + 9) % 9 - 4.5), 1.0) * (np.hypot(q[:, 0], q[:, 1] + 58) < 17)
        return mix(c, dots * 0.6, rgb(120, 116, 114))
    return f


def watch():
    a, b = (V(*p[:3]) for p in (OPEN_ARM[-1][3:] if OPENED else FORE_R[3:5]))
    ax = (b - a) / np.linalg.norm(b - a)
    c = a + (b - a) * (0.66 if OPENED else 0.25)
    out = V(-0.42, -0.90, 0.0) if OPENED else V(-0.18, -0.92, 0.36)
    out -= ax * (out @ ax)
    out /= np.linalg.norm(out)
    F = np.stack([ax, np.cross(out, ax), out], 1)
    return c, frame(ax), c + out * (32.5 if OPENED else 28), F


def open_arm(P, k):
    d = curve(P, OPEN_ARM[k], 30)
    return d + 0.8 * bump(np.linalg.norm(P - V(*OPEN_ARM[k][2][:3]) - V(0, 40, 0), axis=1), 9)         # the elbow's dimple, behind


def build(sheet, out, panels, parts=(), fine=1.0, curls=1.0, pose="crossed"):
    """sheet: the character sheet; for the open pose the drawing with his arms open, its axis on the same column."""
    global OPENED
    OPENED = pose == "open"
    st = Stage(parts)
    size = json.loads((Path(panels) / "panels.json").read_text())["size"]          # the hero's face, upright, on the reconciled rows
    photo = paint.FacePhoto(str(Path(panels) / "hero.png"), int(2.4 * size) / 2, int(1.12 * size), 0.0, 231.4 / size, lambda z: np.interp(z, *np.array(SHIFT, float).T), None,
                            lambda X, Z: (np.abs(X) < 68) & (Z < -88) & (np.abs(X) > 5 * (Z > -93)),
                            drop=lambda X, Z: X < -np.interp(Z, [-150, -118, -98, -58, -30, 0, 40], [44, 60, 80, 95, 105, 110, 150]))      # the far cheek ends there on a turned face; beyond it an ear is drawn
    rng = np.random.default_rng(5)
    if st.want("head"):
        v, f = mesh(head.skin, (-185, -80, -275), (185, 255, 225), 1.3 / fine)
        v = relax(v, f, 3)
        c = paint.head_skin(v, grad(head.skin, v), photo)
        stub = smooth01((-137 - v[:, 2]) / 18) * smooth01((55 - np.abs(v[:, 0])) / 14) * smooth01((34 - v[:, 1]) / 15)
        lid = head.lid_distance(np.abs(v[:, 0]), v[:, 2])                          # the dark line of the lashes, thicker above and outwards
        up = smooth01((v[:, 2] + 2 - 0.05 * (np.abs(v[:, 0]) - 60)) / 5)
        out_ = smooth01((np.abs(v[:, 0]) - 45) / 35)
        c = mix(c, (0.35 + 0.6 * up) * smooth01(((0.9 + (1.3 + 1.4 * out_) * up) - lid) / 1.2) * (lid > -4) * (v[:, 1] < 25), rgb(24, 13, 11))
        figure.add("head", under_collar(place(v), grow(v)), f, mix(c, 0.5 * stub * (1 + 0.5 * noise(v, 5, 7)), rgb(62, 38, 30)), "skin")
        for s, side in ((-1, "r"), (1, "l")):
            v, f = mesh(lambda P: head.eyeball(P, s), (s * 60 - 42, -30, -42), (s * 60 + 42, 70, 42), 0.9)
            figure.add("eye_" + side, place(v), f, paint.eye(v, s), "eye")
            v, f = hair.lashes(s)
            figure.recalc(figure.add("lashes_" + side, place(v), f, (0.006,) * 3, "hair"))
        v, q = beard(rng)
        figure.recalc(figure.add("lashes_beard", place(v), q, rgb(38, 26, 23), "hair"))
        st.say("head")
    if st.want("hair"):
        h = hair.build(seed=5, density=curls, K=22 if curls >= 1 else 11, thick=1.0 if curls >= 1 else 2.1)
        v, f = h["cap"]
        figure.add("hair_mass", place(v), f, (0.006, 0.0045, 0.0045), "mass")
        v, q, tone = h["curls"]
        figure.add("curls", place(v), q, np.outer(0.35 + 1.4 * tone ** 1.5, rgb(60, 50, 55)), "hair")
        st.say("hair")
    skin = flesh(photo.base)
    if st.want("shirt"):
        st.vol("shirt", shirt, (-250, -140, 325), (270, 125, 760), 1.25 / fine, body_colour(), "cotton", 2, 0.5)
        rib = [(NECK[0] + 74 * np.cos(a), NECK[1] - 5 + 76 * np.sin(a), NECK[2] + NECK_TILT * 71 * np.sin(a) + 0.07 * 74 * np.cos(a) + 1) for a in np.linspace(0, 2 * np.pi, 60)[:-1]]
        p = np.array(rib + rib[:3])

        def band(P):                                                  # a flat ribbed strip, a little wider at its foot
            q = P - V(*NECK)
            h = q[:, 2] - NECK_TILT * q[:, 1] - 0.07 * q[:, 0]
            k = 1 - 0.004 * np.clip(h, -20, 20)
            q = np.c_[q[:, 0] / k, q[:, 1] / k, h * 0.62]
            w = np.c_[(p - V(*NECK)) * [1, 1, 0], np.full(len(p), 5.0)]
            return curve(q, w, 90) + 0.5 * bump(h + 8.5, 1.0)
        st.vol("collar", band, (-70, -95, 625), (140, 90, 760), 1.1, lambda v: rgb(58, 52, 56) * (1 + 0.10 * np.sin(np.arctan2(v[:, 1] - NECK[1], v[:, 0] - NECK[0]) * 170))[:, None], "cotton")
        st.solid("print", decal(sheet), lambda v: np.r_[decal.colour, decal.colour], "cotton")
        st.say("shirt")
    if st.want("arms") and OPENED:
        for k, n in ((-1, "r"), (1, "l")):
            p = np.array(OPEN_ARM[k])[:, :3]
            st.vol("arm_" + n, lambda P: open_arm(P, k), tuple(p.min(0) - 46), tuple(p.max(0) + 46), 1.2, skin, "skin")
            w, R = open_wrist(k)
            st.vol("hand_" + n, lambda P: posed_hand(P, w, R, OPEN_HAND, k, pose="open"), tuple(w - [75, 80, 145]), tuple(w + [75, 80, 26]), 0.8,
                   lambda v: hand_colour(v, w, R, OPEN_HAND, photo.base, k, "open"), "skin")
    elif st.want("arms"):
        st.vol("arm_r", arm_r, (-175, -180, 405), (215, 60, 680), 1.3, skin, "skin")
        st.vol("arm_l", arm_l, (-215, -155, 400), (90, 60, 665), 1.3, skin, "skin")
        st.vol("hand_l", hand_l, (-15, -160, 455), (130, -70, 585), 0.8, skin, "skin")
    if st.want("arms"):
        c, R, w, F = watch()
        st.vol("strap", lambda P: np.maximum(np.abs(np.hypot(*local(P, c, R)[:, :2].T) - (30.5 if OPENED else 28.5)) - 2.4, np.abs(local(P, c, R)[:, 2]) - 11), tuple(c - 45), tuple(c + 45), 0.9, rgb(22, 21, 23), "rubber")
        st.vol("watch", lambda P: np.minimum(ssub(disc(P, w, F, 23, 6, 2), disc(P, w + F[:, 2] * 6, F, 18, 2.5, 0.6), 0.8), disc(P, w + F[:, 0] * 23, F @ rot(0, 90), 3.6, 3, 1)),
               tuple(w - 34), tuple(w + 34), 0.7, lambda v: watch_colour(v, w, F), "paint")
        st.say("arms")
    if st.want("legs"):
        st.vol("trousers", trousers, (-190, -125, 74), (245, 125, 380), 1.4 / fine, lambda v: denim(v), "denim", 2, 0.55)
        for i, (c, a, k) in enumerate((((-127, -22, 280), 74, 1.0), ((134, -62, 282), -34, 1.18))):
            R = rot(0, 5 if i else -2, -a)
            st.vol("pocket_%d" % i, lambda P: pocket(P, c, R, k), tuple(V(*c) - 72), tuple(V(*c) + 72), 1.1, lambda v: rgb(60, 52, 54) * (1 + 0.10 * noise(v, 4, 2))[:, None], "denim", 2, 0.6)
        for i, (at, a) in enumerate(SHOES):
            R = rot(0, 0, a)
            q = lambda P: local(P, at, R)
            lo, hi = tuple(V(*at) - [125, 125, 4]), tuple(V(*at) + [125, 125, 112])
            st.vol("shoe_%d" % i, lambda P: upper(q(P)), lo, hi, 0.95, shoe_colour(V(*at), R), "leather", 1)
            st.vol("midsole_%d" % i, lambda P: slab(q(P), 3, 9, 28) + 0.7 * bump(q(P)[:, 2] - 22, 1), lo, hi, 1.0, rgb(238, 234, 230), "rubber", 1)
            st.vol("outsole_%d" % i, lambda P: slab(q(P), 2.6, 0, 10.5, 2), lo, hi, 1.0, rgb(168, 22, 30), "rubber", 1)
            f = lambda P: upper(P)
            laces = []
            for j, y in enumerate(np.linspace(-34, 16, 6)):
                for m in (-1, 1):
                    x = np.linspace(-21, 21, 9)
                    p = np.c_[x, y + m * x * 0.20, np.full(9, 120.0)]
                    for _ in range(40):
                        p[:, 2] -= np.maximum(evaluate(f, p) - 2.0, 0) * 0.8
                    laces.append(np.c_[p @ R.T + V(*at), np.full(9, 3.0)])
            for j, p in enumerate(laces):
                st.solid("lace_%d_%d" % (i, j), tube(p[:, :3], 2.7, 16, 6), rgb(26, 24, 26), "cotton")
        prof = [(280, -65), (287, -63.5), (290, -58), (287, -38), (281, -9), (276, -3), (268, 0), (255, 0), (252, -1.8), (249, 0), (120, 0), (4, 0)]
        def base(v):
            c = np.repeat(rgb(32, 30, 32)[None], len(v), 0)
            m, _ = print_on(seen(v), sheet, X0, Z0, (180, 1212, 440, 1268), lambda r, g, b: np.minimum(r, np.minimum(g, b)) > 0.6)
            return mix(c, m * (v[:, 1] < -150), rgb(240, 238, 236))
        v, q, t = lathe(dense(prof, 0.7), n=2800)
        st.solid("plinth", (v, q, t), base, "lacquer")
        st.say("legs, shoes, plinth")
    st.save(out, {"face": (0, 2, (-10, -40, 880), 420, 0.95), "head": (0, 2, (-20, 0, 930), 600, 0.9), "head_quarter": (38, 3, (-20, 0, 930), 600, 0.9),
                  "head_quarter_r": (-33, 2, (-20, 0, 930), 600, 0.9), "head_side": (90, 2, (-20, 20, 930), 600, 0.95), "head_back": (180, 3, (-20, 0, 930), 600, 0.9), "torso": (0, 4, (10, -40, 560), 400, 1.25),
                  "arms": (30, 10, (0, -60, 530), 380, 1.25), "shoes": (18, 16, (25, -30, 50), 330, 1.5), "legs": (30, 5, (10, 0, 190), 430, 1.0),
                  "ear": (75, 2, (140, 20, 880), 220, 0.95)}, "gen5")


def dense(prof, step):
    """The outer wall of a profile cut finely enough to carry a print."""
    out = [prof[0]]
    for a, b in zip(prof[:-1], prof[1:]):
        n = max(1, int(abs(b[1] - a[1]) / step))
        out += [tuple(V(*a) + (V(*b) - V(*a)) * (i + 1) / n) for i in range(n)]
    return out


def watch_colour(v, w, F):
    q = local(v, w, F)
    r, a = np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 1], q[:, 0])
    c = np.repeat(rgb(26, 25, 27)[None], len(v), 0)
    face = (q[:, 2] > 1.5) & (r < 17.5)
    mix(c, face, rgb(44, 46, 50))
    mix(c, face * (r > 13) * bump(np.sin(a * 6), 0.18), rgb(120, 119, 118))
    for t, ln in ((0.9, 9), (2.4, 13)):
        u, s = q[:, 0] * np.cos(t) + q[:, 1] * np.sin(t), -q[:, 0] * np.sin(t) + q[:, 1] * np.cos(t)
        mix(c, face * (np.abs(s) < 0.9) * (u > -1) * (u < ln), rgb(130, 129, 128))
    return c


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--panels", required=True, help="the folder written by morpho.panels")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--curls", type=float, default=1.0)
    ap.add_argument("--pose", choices=("crossed", "open"), default="crossed")
    a = ap.parse_args()
    build(a.sheet, a.out, a.panels, [p for p in a.parts.split(",") if p], a.fine, a.curls, a.pose)
