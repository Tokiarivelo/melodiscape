"""Nofy's face, read on the photograph (a profile seen from about 72 degrees, the chin lifted by 13) and carried to a chibi's face.

A profile gives what no front view does: the line of the nose, the lips and the chin, and the true height of each. Its points were turned back by 13 degrees round the eye,
then written as shares: down = from the eye's line (0) to the under side of the chin (1), out = in front of the root of the upper lip, same unit.
The shares down are kept as they are: they make her. What a chibi changes: the eyes, 2.1 times larger, and nothing else on that line.
Writes `ai/morpho/cast/gen18-face.json`: `repaint.py` draws from it, `morpho/cast/gen18.py` models from it.
Picture H: 768 x 768, corner (280, 72) of the page, factor 1.5; middle 384, eyes 502, under the chin 712.
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MID, EYE, CHIN = 384.0, 502.0, 712.0
#            photograph (enlarged twice, eye at 450, 245)
MARKS = dict(root=(690, 150), bridge=(800, 330), tip=(945, 510), under=(840, 670), upper=(905, 810), mouth=(880, 880), lower=(935, 950), fold=(905, 1040), chin=(935, 1190), jaw=(890, 1320))
TILT = np.radians(13)


def shares():
    p = {k: np.array(v, float) - (450, 245) for k, v in MARKS.items()}
    q = {k: np.array([v[0] * np.cos(TILT) - v[1] * np.sin(TILT), v[0] * np.sin(TILT) + v[1] * np.cos(TILT)]) for k, v in p.items()}
    d = q["jaw"][1]
    return {k: (round((v[0] - q["under"][0]) / d, 3), round(v[1] / d, 3)) for k, v in q.items()}


S = shares()
row = lambda k: EYE + S[k][1] * (CHIN - EYE)
o = lambda cx, cy, rx, ry: [[round(cx + rx * np.cos(t), 2), round(cy + ry * np.sin(t), 2)] for t in np.linspace(0, 2 * np.pi, 10, endpoint=False)]

# an almond, its outer corner higher, heavy lashes that end in a wing: the photograph's eye seen from the front. From the eye's middle, outwards positive.
LID = [(-60, 15), (-60, 15), (-47, -5), (-29, -22), (-5, -32), (21, -32), (45, -23), (65, -8), (65, -8), (53, 10), (33, 22), (7, 28), (-19, 27), (-42, 22)]
LASH = [(-66, 19), (-66, 19), (-52, -10), (-32, -30), (-6, -42), (22, -44), (40, -41), (40, -41), (56, -53), (54, -36), (54, -36), (74, -43), (69, -28), (69, -28), (97, -29), (97, -29), (80, -13), (65, -5), (65, -5), (45, -20), (21, -29), (-5, -29), (-29, -19), (-47, -2)]
CREASE = [(-46, -36), (-26, -51), (0, -59), (28, -59), (54, -52), (74, -42)]
BROW = [(-58, -86), (-58, -86), (-30, -93), (0, -98), (32, -99), (62, -91), (88, -76), (88, -76), (60, -84), (32, -90), (0, -89), (-30, -83), (-52, -76)]
AWAY = 121
eyes, brows = {}, {}
for k, s in (("r", -1), ("l", 1)):
    at = lambda p, s=s: [[round(MID + s * (AWAY + x), 2), round(EYE + y, 2)] for x, y in p]
    cx, cy = MID + s * (AWAY + 1), EYE - 4
    moon = [(cx + 19 * np.cos(t), cy - 1 + 21 * np.sin(t)) for t in np.linspace(-1.15, 0.75, 7)] + [(cx + 6 + 9 * np.cos(t), cy - 3 + 15 * np.sin(t)) for t in np.linspace(0.75, -1.15, 6)]      # the crescent of light in her iris, on the same side in both eyes
    eyes[k] = dict(lid=at(LID), lash=at(LASH), crease=at(CREASE), iris=[cx, cy, 37, 38], pupil=[cx - 1, cy, 15.5], lights=[[[round(a, 2), round(b, 2)] for a, b in moon], o(cx - 17, cy + 15, 3.4, 3.4)])
    brows[k] = at(BROW)

m = row("mouth")
up, low = m - row("upper"), row("lower") - m
half = 43
both = lambda p: [[round(MID - x, 2), round(m + y, 2)] for x, y in p] + [[round(MID + x, 2), round(m + y, 2)] for x, y in p[::-1] if x]
line = both([(half, -1), (30, 0.5), (16, 1), (0, 1.8)])
top = [[MID - half, m - 1]] + both([(half, -1), (29, -9), (15, -17.5), (7, -19), (0, -16)]) + [[MID + half, m - 1]] + [[MID + x, m + y] for x, y in ((30, 0), (15, 0.5), (0, 0.5), (-15, 0.5), (-30, 0))]
bot = [[MID - 38, m + 1]] + both([(38, 1), (20, 3), (0, 4)]) + [[MID + 38, m + 1]] + [[MID + x, m + y] for x, y in ((29, 12), (14, 20), (0, 22), (-14, 20), (-29, 12))]
J = dict(about=__doc__.split("\n")[0], shares=S, ball=150, fade=44, white=[238, 236, 246],
         iris=dict(top=[34, 52, 98], low=[142, 184, 226], rim=[24, 28, 62], pupil=[10, 12, 28], wide=2.6, soft=0.5),
         lash=[30, 21, 46], crease=[84, 62, 128], brow=[104, 74, 120], nose=[MID, round(row("tip"), 2)], nose_size=0.5, nostrils=[[MID - 9, round(row("under") - 5, 2)], [MID + 9, round(row("under") - 5, 2)]], nostril=0.6,
         nostril_colour=[168, 74, 84], lid_edge=[150, 84, 150],
         mouth=dict(line=line, wide=[0.6, 1.0, 1.7, 2.0, 1.7, 1.0, 0.6], colour=[116, 40, 60]), lips=[[top, [190, 112, 138], 4.0], [bot, [218, 144, 164], 4.8]],
         blush=[[[242, 578], 54, 0.62], [[526, 578], 54, 0.62], [[384, row("tip")], 22, 0.22]],
         shade=dict(indigo=[62, 58, 142], violet=[138, 92, 176], rose=[176, 98, 168]), eyes=eyes, brows=brows)
json.dump(J, open(os.path.join(HERE, "../../../ai/morpho/cast/gen18-face.json"), "w"), separators=(",", ":"))
print(S, "rows", {k: round(row(k)) for k in S})
