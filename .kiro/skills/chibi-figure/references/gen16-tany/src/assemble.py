"""The best drawn version (seed 3), corrected towards the character sheet: knitted pink cups, a braided band, shirt and striped tie, cuff buttons, loafers without laces, a calm mouth.
python assemble.py FOLDER        (sketch.png and r3_42.png in it; writes joined.png)"""
import os
import sys

sys.path.insert(0, os.environ.get("CHIBI_AI") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../ai"))
import numpy as np
from PIL import Image
from sketch import Sketch

H = sys.argv[1] + "/"
s = Sketch(1024, 1280, Image.open(H + "r3_42.png").convert("RGB").resize((1024, 1280), Image.LANCZOS), k=2)
PINK, DEEP, NAVY, PALE, WHITE, SKIN, SHOE, HORN = (222, 138, 160), (188, 104, 130), (38, 46, 78), (214, 196, 160), (238, 238, 240), (238, 205, 190), (112, 66, 44), (30, 27, 30)

for k in (-1, 1):                                                                        # the cups: a knitted cushion, rows of stitches across it
    x, y = 536 + k * 195, 406
    m = s.oval(x, y, 23, 57, PINK, soft=16, turn=-k * .06)
    for i in range(-4, 5):
        b = 50 * np.sin(i * .28)
        a = 21 * np.sqrt(max(1 - (b / 57) ** 2, 0))
        s.line([(x - a, y + b + 5), (x, y + b - 3), (x + a, y + b + 5)], DEEP, 2.4, soft=2, clip=m)
q = np.linspace(-1.32, 1.32, 46)                                                         # the band: small twisted strands over the head
for a in q:
    x, y = 536 + 186 * np.sin(a), 297 - 187 * np.cos(a)
    u = np.array([np.cos(a), np.sin(a)])
    v = np.array([np.sin(a), -np.cos(a)])
    p, r = np.array([x, y]) - u * 7 - v * 6, np.array([x, y]) + u * 7 + v * 6
    s.line([p, r], PINK, 11, soft=6)
s.shape([(494, 608), (560, 622), (584, 654), (556, 682), (520, 664)], WHITE, soft=6, smooth=False)   # shirt, tie
t = s.shape([(500, 604), (538, 616), (560, 662), (548, 684), (526, 668)], NAVY, soft=8, smooth=False)
for i in range(4):
    s.line([(498 + 11 * i, 628 + 15 * i), (548 + 6 * i, 606 + 15 * i)], PALE, 3.4, soft=2, clip=t)
for k in (-1, 1):
    s.oval(536 + k * 206, 826, 7, 7, HORN, soft=5)                                       # the button of each cuff
    c = 536 + k * 82                                                                     # the loafer: a tongue and a strap in place of the laces
    s.shape([(c - 40, 1138), (c - 20, 1124), (c + 20, 1124), (c + 40, 1138), (c + 40, 1158), (c, 1166), (c - 40, 1158)], SHOE, soft=10)
    s.line([(c - 44, 1156), (c, 1168), (c + 44, 1156)], (92, 52, 36), 13, soft=7)
    s.line([(c - 11, 1165), (c + 11, 1165)], (60, 34, 26), 4, soft=2)
s.oval(536, 495, 22, 12, SKIN, soft=0.1, gloss=0)
s.shape([(520, 494), (529, 490), (536, 492), (543, 490), (552, 494), (543, 500), (536, 502), (529, 500)], (190, 98, 98), soft=5)
s.line([(519, 494), (536, 495.5), (553, 493)], (112, 54, 56), 2, soft=1)
s.save(H + "joined.png")
