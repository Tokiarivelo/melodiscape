"""The panel's face, fringe and colours put back to the character sheet's: every line comes from `gen16-face.json` (written by face.py).
python repaint.py FOLDER         (final.png in it; writes drawing.png)"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../ai"))
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from sketch import Sketch
from morpho.cast.traced import closed

H = sys.argv[1] + "/"
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../ai/morpho/cast/gen16-face.json")))
page = lambda p: np.array(p, float)[:, :2] / 1.5 + [280, 72]
im = np.asarray(Image.open(H + "final.png").convert("RGB").resize((1024, 1280), Image.LANCZOS), float)
Y, X = np.mgrid[:1280, :1024]


def recolour(im, box, near, want, tol, keep=1.0):
    """Moves one material of the panel to the sheet's own colour, its light and shade kept."""
    x0, y0, x1, y1 = box
    m = np.exp(-(np.linalg.norm(im / (im.sum(-1, keepdims=True) + 9) - np.array(near) / (sum(near) + 9), axis=-1) / tol) ** 4) * (X > x0) * (X < x1) * (Y > y0) * (Y < y1)
    m = gaussian_filter(m, 0.8)[..., None] * keep
    return im * (1 - m) + np.clip(im * (np.array(want, float) / near), 0, 255) * m


im = recolour(im, (400, 500, 672, 690), (222, 176, 52), (176, 130, 62), 0.10)          # scarf
im = recolour(im, (300, 560, 772, 920), (108, 76, 58), (101, 65, 52), 0.05)            # coat
im = recolour(im, (400, 1100, 672, 1230), (120, 78, 56), (92, 50, 40), 0.07)           # loafers
im = recolour(im, (300, 90, 772, 480), (214, 140, 160), (204, 148, 158), 0.04)         # knitted muffs
s = Sketch(1024, 1280, Image.fromarray(im.astype(np.uint8)), k=2)
COAT, SCARF, NAVY = (101, 65, 52), (178, 132, 62), (44, 50, 68)                        # the chest as on the sheet: collar, tie in the middle, wide lapels, the scarf in rolls over it
s.shape([(462, 590), (610, 590), (590, 640), (552, 716), (520, 716), (482, 640)], (226, 226, 232), soft=8, smooth=False)
for k in (-1, 1):
    s.shape([(536 + k * 4, 600), (536 + k * 58, 600), (536 + k * 34, 650)], (240, 240, 244), soft=5, smooth=False)
t = s.shape([(522, 604), (550, 604), (545, 626), (560, 700), (538, 726), (514, 700), (528, 626)], NAVY, soft=8, smooth=False)
for i, c in enumerate(((206, 208, 214), (190, 150, 88)) * 4):
    s.line([(508, 626 + 14 * i), (566, 600 + 14 * i)], c, 2.2, soft=1, clip=t)
s.shape([(452, 596), (486, 600), (512, 660), (546, 722), (530, 742), (486, 706), (446, 660)], COAT, soft=9, smooth=False)
s.shape([(620, 596), (586, 600), (566, 660), (534, 742), (560, 726), (600, 700), (628, 660)], COAT, soft=9, smooth=False)
for pts, r in (([(432, 598), (480, 612), (536, 618), (592, 612), (640, 598)], 36), ([(430, 566), (478, 590), (536, 600), (596, 584), (642, 556)], 40), ([(446, 552), (500, 560), (560, 588), (628, 612)], 34)):
    s.line(pts, SCARF, r, soft=22, gloss=.02)
SKIN = (231, 197, 185)
OUT = [(134, 300), (136, 360), (134, 407), (130, 440), (119, 470), (98, 500), (74, 522), (46, 538), (16, 547)]          # half width of the face, page row
s.shape([(536 - w, y) for w, y in OUT] + [(536 + w, y) for w, y in OUT[::-1]] + [(640, 230), (536, 180), (432, 230)], SKIN, soft=60, gloss=0)
for (x, y), r, k in J["blush"]:
    s.tint(280 + x / 1.5, 72 + y / 1.5, r / 1.1, r / 1.4, (206, 132, 124), much=k * 1.9, soft=16)
s.tint(536, 440, 7, 34, (246, 222, 212), much=0.5, soft=7)                              # the light down the nose, its shade, its wings
for k in (-1, 1):
    s.tint(536 + k * 12, 462, 5, 7, (196, 146, 134), much=.7, soft=5)
s.tint(536, 460, 6, 5, (248, 224, 214), much=.8, soft=4)
s.tint(536, 471, 12, 3, (186, 134, 122), much=.6, soft=4)
for x, y in J["nostrils"]:
    s.oval(280 + x / 1.5, 72 + y / 1.5, 3, 1.5, J["nostril_colour"], soft=.5, gloss=0)
for k, e in J["eyes"].items():
    m = s.shape(page(closed(e["lid"])), J["white"], soft=6, smooth=False, gloss=0)
    cx, cy, rx, ry = e["iris"][0] / 1.5 + 280, e["iris"][1] / 1.5 + 72, e["iris"][2] / 1.5, e["iris"][3] / 1.5
    t = np.clip((np.mgrid[:2560, :2048][0] / 2 - cy) / ry * .6 + .5, 0, 1)[..., None]
    s.oval(cx, cy, rx, ry, J["iris"]["rim"], soft=.1, gloss=0, clip=m)
    s.oval(cx, cy, rx - 2.4, ry - 2.4, (np.array(J["iris"]["top"]) * (1 - t) + np.array(J["iris"]["low"]) * t) * 1.1, soft=.1, gloss=0, clip=m)
    s.oval(cx, cy, e["pupil"][2] / 1.5, e["pupil"][2] / 1.5, J["iris"]["pupil"], soft=.1, gloss=0, clip=m)
    for g in e["lights"]:
        s.shape(page(g), (255, 252, 250), soft=.1, gloss=.4)
    s.shape(page(closed(e["lash"], 260)), J["lash"], soft=3, smooth=False, gloss=.04)
    s.line(page(e["crease"]), J["crease"], 1.8, soft=1)
for p in J["brows"].values():
    s.shape(page(closed(p, 260)), J["brow"], soft=5, smooth=False, gloss=.03)
for p, c, _ in J["lips"]:
    s.shape(page(closed(p)), c, soft=9, smooth=False, gloss=.16)
s.line(page(J["mouth"]["line"]), J["mouth"]["colour"], 1.8, soft=1)
s.shape([(398, 380), (401, 318), (418, 276), (452, 258), (500, 262), (536, 270), (590, 264), (634, 262), (660, 290), (672, 330), (674, 380), (690, 300), (660, 190), (536, 120), (412, 190), (384, 300)], (29, 27, 31), soft=20, gloss=.02)
for k in (-1, 1):                                                                       # the long locks before the cheeks
    s.line([(536 + k * x, y) for x, y in ((112, 200), (138, 300), (143, 400), (134, 480), (124, 560), (122, 660), (134, 742))], (30, 28, 32), [30, 34, 30, 30, 34, 30, 3], soft=16, gloss=.12)
for k in "afbced":
    p = np.array(J["fringe"][k])
    s.line(page(p), (31, 29, 33), p[:, 2] * 2 / 1.5, soft=14, gloss=.12)
s.save(H + "drawing.png")
