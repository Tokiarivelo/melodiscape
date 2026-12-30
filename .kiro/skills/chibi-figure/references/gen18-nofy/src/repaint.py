"""The refined drawing put right: the image model gave her the face of nobody, a second band over the crown and white gloves. The face is laid again from `gen18-face.json` (measured by face.py on the photograph).
python repaint.py REFINED.png OUT.png"""
import json
import os
import sys

AI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../ai")
sys.path.insert(0, AI)
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from sketch import Sketch
from morpho.cast.traced import closed

J = json.load(open(os.path.join(AI, "morpho/cast/gen18-face.json")))
page = lambda p: np.array(p, float)[:, :2] / 1.5 + [280, 72]
im = np.asarray(Image.open(sys.argv[1]).convert("RGB").resize((1024, 1280), Image.LANCZOS), float)
Y, X = np.mgrid[:1280, :1024]
SKIN = np.array((240, 208, 198), float)

pale = (im.sum(-1) > 560) & (im.max(-1) - im.min(-1) < 40)                              # the glove: white; it becomes skin, its shade kept
hand = pale & (Y > 838) & (Y < 960) & ((X < 392) | (X > 680)) & (np.abs(X - 536) < 215) & (im.sum(-1) < 705)
m = gaussian_filter(hand.astype(float), 1.0)[..., None]
im = im * (1 - m) + np.clip(im.mean(-1, keepdims=True) / 205, 0, 1.06) * SKIN * m
band = (im.min(-1) > 168) & (np.abs(X - 536) < 190) & (Y > 100) & (Y < 262)              # the band over the crown: hair again
band &= ~((Y > 200) & (np.abs(X - 536) < 150)) & (np.hypot((X - 536) / 220, (Y - 390) / 288) < 1)
m = np.clip(gaussian_filter(band.astype(float), 3.5) * 3, 0, 1)[..., None]
keep = gaussian_filter((1 - m) * im, (9, 9, 0)) / (gaussian_filter(1 - m, (9, 9, 0)) + 1e-3)
im = im * (1 - m) + keep * m

s = Sketch(1024, 1280, Image.fromarray(im.clip(0, 255).astype(np.uint8)), k=2)
s.shape([(536, 352), (450, 356), (424, 372), (416, 420), (424, 462), (450, 500), (496, 530), (536, 540), (576, 530), (622, 500), (648, 462), (656, 420), (648, 372), (622, 356)], SKIN, soft=40, gloss=0)
for sgn in (-1, 1):
    s.tint(536 + sgn * 84, 462, 32, 16, (222, 140, 146), 0.35, 12)
    s.tint(536 + sgn * 78, 384, 56, 28, J["shade"]["violet"], 0.7, 12)
    s.tint(536 + sgn * 78, 392, 48, 20, J["shade"]["indigo"], 0.8, 10)
    s.tint(536 + sgn * 78, 436, 42, 9, J["shade"]["rose"], 0.6, 7)
s.tint(536, 430, 7, 26, (252, 226, 216), 0.5, 7)
s.tint(536, 460, 9, 5, (252, 226, 216), 0.7, 4)
s.tint(536, 469, 13, 3, (186, 134, 128), 0.6, 4)
for k, e in J["eyes"].items():
    m = s.shape(page(closed(e["lid"])), J["white"], soft=6, smooth=False, gloss=0)
    cx, cy, rx, ry = e["iris"][0] / 1.5 + 280, e["iris"][1] / 1.5 + 72, e["iris"][2] / 1.5, e["iris"][3] / 1.5
    s.oval(cx, cy, rx, ry, J["iris"]["rim"], soft=.1, gloss=0, clip=m)
    s.oval(cx, cy, rx - 2.6, ry - 2.6, J["iris"]["top"], soft=.1, gloss=0, clip=m)
    s.oval(cx, cy, e["pupil"][2] / 1.5, e["pupil"][2] / 1.5, J["iris"]["pupil"], soft=.1, gloss=0, clip=m)
    for g in e["lights"]:
        s.shape(page(g), (250, 252, 255), soft=.1, gloss=.3)
    s.shape(page(closed(e["lash"], 260)), J["lash"], soft=3, smooth=False, gloss=.04)
for p, c, _ in J["lips"]:
    s.shape(page(closed(p)), c, soft=9, smooth=False, gloss=.16)
s.line(page(J["mouth"]["line"]), J["mouth"]["colour"], 1.8, soft=1)
s.save(sys.argv[2])
