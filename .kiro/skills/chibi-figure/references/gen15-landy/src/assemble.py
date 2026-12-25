"""The best of the drawn versions joined: the second one, the sword of the sketch, magenta under the hair instead of the ear tassels, the gold frames of the owner's picture on the ears."""
import os, sys
sys.path.insert(0, os.environ.get('CHIBI_AI') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../ai'))
import numpy as np
from PIL import Image, ImageFilter
from sketch import Sketch
H = os.path.dirname(os.path.abspath(__file__)) + "/"
a = Image.open(H + "r8_42.png").convert("RGB").resize((1024, 1280), Image.LANCZOS); b = Image.open(H + "sketch.png").convert("RGB")
paper = np.array(a.getpixel((40, 40)), float)
m = np.zeros((1280, 1024)); 
def poly(pts):
    from PIL import ImageDraw
    k = Image.new("L", (1024, 1280)); ImageDraw.Draw(k).polygon(pts, fill=255); return k
wipe = poly([(270, 800), (372, 800), (384, 880), (364, 960), (360, 1120), (270, 1120)]).filter(ImageFilter.GaussianBlur(2))
a = Image.composite(Image.new("RGB", a.size, tuple(int(v) for v in paper)), a, wipe)
hand = poly([(296, 846), (400, 846), (398, 900), (386, 944), (340, 960), (338, 1040), (306, 1192), (286, 1192), (292, 940)]).filter(ImageFilter.GaussianBlur(1.5))
a = Image.composite(b, a, hand)
from PIL import ImageOps
side = poly([(622, 612), (680, 606), (700, 640), (790, 846), (700, 900), (664, 896), (640, 740)]).filter(ImageFilter.GaussianBlur(1.5))      # her left sleeve, mirrored over the right one
a = Image.composite(ImageOps.mirror(a).transform(a.size, Image.AFFINE, (1, 0, -48, 0, 1, 0)), a, ImageOps.mirror(side).transform(a.size, Image.AFFINE, (1, 0, -48, 0, 1, 0)))
s = Sketch(1024, 1280, a, k=2)
PINK, GOLD, PEARL = (170, 34, 90), (212, 162, 92), (240, 232, 232)
rgb = np.asarray(a.resize((2048, 2560)), float)
skin = (rgb.min(-1) > 118).astype(float)                                            # never over the face or the shoulders
for k in (-1, 1):
    for x, w, y in ((150, 13, 602), (126, 15, 606), (102, 11, 588)): s.line([(536 + k * (x + 2), 498), (536 + k * (x + 4), 548), (536 + k * (x - 6), y)], PINK, [w * .7, w, 3], soft=9, clip=1 - skin)
    x = 536 + k * 150
    s.line([(x, 452), (x, 468)], GOLD, 4, soft=2); s.shape([(x - 9, 468), (x + 9, 468), (x + 9, 502), (x - 9, 502)], GOLD, soft=3, smooth=False); s.shape([(x - 5, 473), (x + 5, 473), (x + 5, 497), (x - 5, 497)], (34, 26, 34), soft=2, smooth=False); s.oval(x, 512, 8, 8, PEARL, soft=5)
s.save(H + "joined.png")
