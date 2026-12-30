"""Tany's face, read on the character sheet (front close-up enlarged four times: its midline x 556, the eyes' line y 480, half face 200, chin 820) and carried to a chibi's face.

One place for every line: this file writes `ai/morpho/cast/gen16-face.json`, `repaint.py` draws the panel from it and `morpho/cast/gen16.py` models from it.
What is kept from the sheet: the outline of each lid, the iris half under the upper lid, the crease close to it, straight brows, a long nose with its wings, full lips
with a flat smile, the swept fringe with its gap on her right. What a chibi changes: eyes 1.14 wider and 1.50 higher, nose and mouth nearer to the eyes.
Picture H: 768 x 768, corner (280, 72) of the page, factor 1.5; middle 384, eyes 502, chin 712.
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MID, EYE = 384.0, 502.0


def close(x, y):
    """A point of the lids' close-up (3.75 times the sheet's crop, corner 360, 360) to sheet pixels from the midline and the eyes' line."""
    return 360 + x / 3.75 - 556, 360 + y / 3.75 - 480


def eye(pts, cx, kx=1.14, ky=1.50):
    """Round the eye's own middle, then set at its chibi place."""
    s = -1 if cx < 0 else 1
    out = []
    for x, y in pts:
        a, b = close(x, y)
        out.append([round(MID + s * 122 + (a - cx) * kx, 2), round(EYE + b * ky, 2)])
    return out


def o(cx, cy, rx, ry):
    return [[round(cx + rx * np.cos(t), 2), round(cy + ry * np.sin(t), 2)] for t in np.linspace(0, 2 * np.pi, 10, endpoint=False)]


R, L = -116.0, 112.0                                                                   # each eye's middle on the sheet
low = lambda p: [[x, y] for x, y in p]
r_up = [(95, 456), (150, 412), (210, 387), (290, 376), (370, 390), (430, 428), (470, 478), (497, 520)]
r_dn = [(497, 520), (440, 528), (370, 540), (300, 545), (220, 530), (150, 498), (95, 456)]
l_up = [(953, 514), (985, 470), (1035, 412), (1100, 378), (1180, 366), (1260, 382), (1325, 414), (1375, 446)]
l_dn = [(1375, 446), (1335, 500), (1270, 530), (1190, 542), (1110, 534), (1030, 520), (953, 514)]
r_lash = [(78, 478), (78, 478), (84, 448), (100, 428), (150, 392), (210, 366), (290, 352), (375, 364), (438, 402), (478, 456), (503, 524), (503, 524), (468, 486), (428, 438), (368, 402), (290, 390), (212, 400), (152, 428), (112, 456)]
l_lash = [(1396, 470), (1396, 470), (1388, 438), (1372, 416), (1325, 384), (1262, 356), (1180, 341), (1096, 352), (1028, 388), (978, 450), (947, 518), (947, 518), (990, 476), (1040, 424), (1104, 392), (1180, 380), (1256, 395), (1318, 426), (1360, 452)]
r_cr = [(88, 418), (130, 372), (200, 334), (290, 318), (380, 332), (440, 368), (470, 404)]
l_cr = [(980, 402), (1016, 360), (1080, 322), (1170, 306), (1260, 320), (1336, 356), (1372, 392)]
thin = lambda p: [[x, y + 9 * (4 <= i <= 8)] for i, (x, y) in enumerate(p)]     # a finer line over the lid
eyes = {}
for k, c, up, dn, lash, cr, ir, li in (("r", R, r_up, r_dn, r_lash, r_cr, (308, 452), (334, 416)), ("l", L, l_up, l_dn, l_lash, l_cr, (1146, 446), (1150, 410))):
    i, g = eye([ir], c)[0], eye([li], c)[0]
    lid = [up[0]] + up[:-1] + [up[-1], up[-1]] + dn[1:-1]
    eyes[k] = dict(lid=eye(lid, c), lash=eye(thin(lash), c), crease=[[x, y + 9] for x, y in eye(cr, c)], iris=[i[0], i[1], 39, 40], pupil=[i[0], i[1] - 1, 19],
                   lights=[o(g[0] + 2, g[1] + 3, 7, 7.5), o(i[0] - 14, i[1] + 19, 3.2, 3.2)])


def below(pts, kx, y0, ky, r0):
    """Nose and mouth: sheet pixels from the midline, rows from r0 put at y0."""
    return [[round(MID + (x - 556) * kx, 2), round(y0 + (y - r0) * ky, 2)] for x, y in pts]


m = lambda p: below(p, 0.58, 645, 0.51, 700)
line = m([(481, 695), (500, 700), (525, 702), (545, 701), (556, 703.5), (567, 701), (588, 702), (611, 700), (630, 694)])
upper = m([(481, 697), (481, 697), (502, 690), (524, 681), (540, 677), (548, 677.5), (556, 681), (564, 677.5), (573, 677), (588, 681), (609, 690), (630, 696), (630, 696), (590, 703), (556, 704.5), (522, 703)])
lower = m([(494, 700), (494, 700), (525, 703), (556, 704.5), (588, 703), (618, 700), (618, 700), (608, 717), (588, 733), (566, 741), (546, 741), (524, 733), (504, 717)])
brow_r = [[172, 436], [172, 436], [186, 425], [206, 417.5], [230, 414], [256, 414.5], [282, 418], [306, 424], [314, 432], [314, 432], [290, 433.5], [262, 431.5], [234, 430], [206, 431.5], [188, 434]]
J = dict(about=__doc__.split("\n")[0], ball=150, fade=44, white=[232, 222, 222],
         iris=dict(top=[34, 22, 21], low=[116, 80, 62], rim=[30, 19, 18], pupil=[16, 11, 12], wide=2.6, soft=0.5),
         lash=[25, 18, 20], crease=[142, 92, 84], brow=[70, 53, 51], nose=[384, 588], nose_size=0.58, wing=7.5, nostrils=[[374, 599], [394, 599]], nostril=0.62, nostril_colour=[132, 78, 70], lid_edge=[176, 116, 108],
         mouth=dict(line=line, wide=[0.5, 1.1, 1.0, 0.9, 1.0, 0.9, 1.0, 1.1, 0.5], colour=[122, 58, 57]),
         lips=[[upper, [180, 106, 102], 1.6], [lower, [212, 134, 127], 2.5]],
         blush=[[[240, 572], 56, 1.05], [[528, 572], 56, 1.05], [[384, 578], 26, 0.36], [[262, 470], 48, 0.34], [[508, 470], 48, 0.34]],
         eyes=eyes, brows=dict(r=brow_r, l=[[768 - x, y] for x, y in brow_r]))
f = lambda p: [[round(MID + (x - 556) * 1.05, 1), round(EYE + (y - 480) * 1.08, 1), w] for x, y, w in p]       # the fringe: centre lines read on the sheet, with half widths
J["fringe"] = dict(
    a=f([(545, 92, 10), (478, 165, 26), (428, 240, 32), (398, 320, 29), (380, 395, 21), (370, 450, 11), (366, 492, 2)]),
    g=f([(541, 92, 8), (490, 168, 15), (456, 250, 14), (444, 320, 11), (446, 380, 7), (454, 424, 4), (466, 452, 1.2)]),
    h=f([(557, 92, 8), (622, 165, 15), (672, 240, 15), (704, 320, 12), (722, 385, 8), (733, 432, 4), (740, 462, 1.2)]),
    b=f([(543, 92, 10), (508, 170, 23), (492, 250, 22), (491, 320, 18), (505, 385, 13), (526, 430, 7), (548, 456, 1.5)]),
    c=f([(549, 92, 10), (536, 170, 23), (532, 250, 26), (541, 325, 22), (560, 392, 15), (580, 437, 8), (600, 463, 1.5)]),
    d=f([(553, 92, 10), (568, 170, 23), (582, 250, 27), (601, 325, 23), (624, 385, 15), (645, 425, 8), (668, 452, 1.5)]),
    e=f([(556, 92, 10), (604, 165, 26), (640, 240, 31), (667, 320, 27), (692, 385, 18), (714, 435, 9), (736, 474, 1.5)]),
    f=f([(559, 92, 10), (646, 160, 28), (700, 235, 33), (726, 320, 29), (740, 400, 21), (748, 455, 11), (754, 496, 2)]))
json.dump(J, open(os.path.join(HERE, "../../../ai/morpho/cast/gen16-face.json"), "w"), separators=(",", ":"))
