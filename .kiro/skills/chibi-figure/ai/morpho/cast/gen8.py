"""Generation 8 (the child in the red vest) seen by the tools of every angle: `figure.py` builds it, this names its pose, scale and camera.

~/.venvs/bpy/bin/python -m morpho.cast.gen8 SHEET.png OUT.blend [--parts head,hair,vest,arms,legs] [--fine 1] [--curls 1]     (from ai/)
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

from .. import cloth, figure, hair, head, oval, paint
from ..kit import smooth01
from ..paint import srgb, to_linear

K, H = 1.0, 282.0                                        # head units are the sheet's pixels (110 between the pupils); eyes to the hair's top
EL, X0, Z0 = 7.0, 323.0, 1080.0                          # the sheet's camera
YAW, PITCH, ROLL, AT = -figure.HEAD_YAW, 0.0, figure.HEAD_ROLL, figure.HEAD_AT
SKIN = head.skin
# the profile's hairline as seen from 61 degrees, set back to a true profile: the temples' hair comes 40 units further forward, down to the ear's top
head.HAIRLINE = [(-64, 116), (-46, 116), (-24, 124), (-8, 130), (4, 121), (12, 103), (17, 82), (22, 58), (27, 32), (33, 8), (40, -12), (51, -20), (62, -2), (69, 14),
                 (94, 20), (122, -18), (138, -46), (156, -72), (174, -94), (320, -108)]
head.ORBIT, head.CREASE, head.BROW = 5.0, 30.0, 1.0
head.LID = np.array([(31, -9.5, -8.5), (36, -11, 0.5), (42, -13, 7.5), (49, -14.4, 12), (56, -14.6, 13.6), (63, -13.2, 12.8), (69, -10.2, 9.8), (75, -6.2, 5.4), (81, -2.0, -0.6)], float)
head.EYE.update(glints=((-5.5, 4.0, 3.0, 0.95), (5.0, 4.6, 2.1, 0.8)), shade=0.30)
figure.MAT["eye"] = dict(rough=0.42, spec=0.25)                   # its catch lights are the drawing's two round ones, not the studio's square window
cloth.RED = to_linear(srgb(222, 12, 18))
head.EAR_Y = -58                                       # both turned drawings and the profile drawn again at 90 degrees: 60 units further forward than first modelled
hair.STYLE = "ringlets"                                  # flat coils read as rosettes from the side and the back
hair.RING = dict(size=18.5, turns=(1.2, 2.0), space=12.8, strands=28, gauge=0.48, loose=(1.06, 1.0, 0.75, 6, 0.55))
hair.MORE = dict(front=5, back=18, top=10, all=5)
hair.FRINGE = [(-125, -4), (-95, -10), (-60, -6), (0, -6), (22, 1), (45, 5), (75, 3), (100, -4), (130, 0)]
hair.FRONT = [(-10, 150), (18, 144), (32, 128), (45, 119), (60, 114), (75, 110), (88, 106), (100, 101), (112, 96), (125, 92)]      # rounded corners: the temples' hair hangs over them


FIT = json.loads(Path(__file__).with_suffix(".json").read_text()) if Path(__file__).with_suffix(".json").exists() else {}
hair.FIT = np.array(FIT.get("hair", []), float).reshape(-1, 4)
oval.RELIEF = FIT.get("relief", {})                      # brow, sockets, cheeks: what TripoSR's three heads agree on (morpho.prior --teach)
# one skin from its own outlines (oval.py): a sum of volumes showed its seams round the eyes as soon as they came forward to where the drawings have
# them. Features stand on the rows the drawings agree on (nose -66, mouth -103, chin -156), depths on what both turned drawings and TripoSR ask for.
# z: half width, front (without nose, lips, chin), where the front's curve ends, where the back's begins, back
SKULL = [(218, 1, 98, 99, 101, 103), (212, 38, 62, 98, 101, 140), (206, 56, 40, 96, 102, 159), (194, 79, 10, 90, 103, 180), (182, 95, -6, 84, 105, 196),
         (170, 106, -18, 78, 106, 208), (158, 115, -28, 72, 108, 218), (146, 122, -36, 66, 110, 226), (134, 128, -41, 62, 111, 232), (122, 132, -44, 58, 112, 237),
         (110, 134, -46, 55, 113, 240), (98, 135, -47, 53, 113, 242), (80, 134, -48, 51, 113, 244), (62, 131, -48.5, 50, 113, 243), (45, 129, -48, 50, 113, 240),
         (28, 127, -44, 50, 113, 235), (14, 126, -40, 50, 113, 231), (0, 124.5, -37, 50, 112, 226), (-20, 124, -40.5, 50, 111, 219), (-40, 121.5, -44.5, 50, 108, 206),
         (-60, 118.5, -47.5, 48, 100, 188), (-80, 113.5, -49, 45, 90, 168), (-92, 108, -49, 42, 80, 152), (-104, 100, -49.5, 38, 66, 134), (-114, 91, -47.5, 33, 53, 114),
         (-124, 80, -45, 27, 41, 94), (-134, 66, -41, 20, 31, 76), (-142, 52, -36, 13, 23, 61), (-149, 37, -28, 6, 16, 46), (-154, 22, -18, 2, 9, 30), (-157, 9, -9, 0, 4, 14),
         (-158, 1, -4, -2, -1, 2)]
oval.ROWS = {n: [(r[0], r[i + 1]) for r in SKULL] for i, n in enumerate(("width", "front", "from", "to", "back"))}
oval.ROWS["square"] = [(-158, 2), (-134, 2.15), (-114, 2.35), (-92, 2.42), (-60, 2.34), (-20, 2.24), (30, 2.25), (62, 2.25), (100, 2.15), (146, 2), (218, 2)]
oval.LINE = [(218, 98, 60), (110, -47, 60), (95, -50, 60), (80, -51.5, 60), (60, -52, 58), (45, -51, 52), (32, -48.5, 44), (22, -46, 36), (12, -41.5, 28), (0, -37, 24), (-20, -38, 24),
             (-40, -45.5, 26), (-60, -52, 30), (-70, -57.5, 34), (-79, -64, 34), (-88, -65.5, 36), (-97, -63, 38), (-105, -60.5, 38), (-114, -57.5, 37), (-122, -54, 35), (-129, -52, 32),
             (-137, -51, 32), (-144, -47, 33), (-150, -38, 33), (-154, -26, 33), (-157, -11, 33), (-158, -4, 33)]
oval.CHEEK = (((78, -62), (30, 46), 7.5), ((40, -48), (13, 24), 2.0))
oval.NOSE = dict(bridge=((0, -12, 8), (0, -40, -33), 11, 15), tip=((0, -61.5, -47), (18.5, 18, 15.5)), wing=((22, -47, -56.5), (11.5, 13.5, 11.5)), soft=(20, 16, 12), nostril=((14, -58, -66.5), (7, 9, 4)))
oval.LIPS = dict(top=[(0, -88), (5, -87), (9, -86.2), (16, -89), (24, -95), (31, -101), (37, -105)], seam=[(0, -103.5), (6, -102.6), (14, -102.8), (24, -104), (32, -105.4), (37, -106)],
                 low=[(0, -121.5), (8, -121), (16, -118.5), (24, -114), (31, -109.4), (37, -106.6)], bulge=(5.5, 7.0))
oval.NECK, oval.CHEST, oval.NECK_FLAT = ((0, 118, -60), (0, 116, -250), 53, 51), ((0, 112, -225), (104, 62, 66)), 1.0
oval.CROWN = ((0, 100, 78), (139, 144, 138), 78, 140)
oval.FOLD, oval.FLAT = (), 145.0
head.SHAPE, head.TILT = oval.shape, 0.20
head.EYE["y"] = -3.0
paint.MOUTH, paint.NOSTRIL, paint.FACE_HALF, paint.FRONT_TO = (-103.5, 38), (14, -58, -66.5), 114.0, 110.0
# the photo is the whole figure's: where it has each row (head z, photo minus head)
figure.ROWS = [(-175, 3), (-156, 3), (-140, 1.5), (-121.5, 0.5), (-103.5, 1.0), (-87, -3.0), (-66.5, 1.5), (-57, 1.0), (-40, 0), (160, 0)]
NAPE = [(-175, 0), (-130, 32), (-100, 42), (-60, 20), (-10, 0)]                        # the nape comes in, hair and all
rigid = figure.to_figure


def bend(table, z, soft=14):
    """A table of rows read without a corner: a corner on the bare throat is a line."""
    a = np.array(table, float)
    t = np.linspace(-260, 100, 361)
    return np.interp(z, t, gaussian_filter1d(np.interp(t, a[:, 0], a[:, 1]), soft, mode="nearest"))


def grow(v):
    v = np.array(v, float)
    q = v.reshape(-1, 3)
    q[:, 1] -= bend(NAPE, q[:, 2]) * smooth01((q[:, 1] - 110) / 90)
    return v


def pose(v):
    return rigid(np.asarray(v, float))


place = pose
figure.to_figure = HAIR_AT = lambda v: rigid(grow(v))
figure.CAST = "gen8"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--curls", type=float, default=1.0)
    a = ap.parse_args()
    figure.build(a.sheet, a.out, [p for p in a.parts.split(",") if p], a.fine, a.curls)
