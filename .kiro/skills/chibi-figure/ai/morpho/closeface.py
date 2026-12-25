"""The face alone, large, at every drawing's own angle: drawing | model | the drawing's lines laid on the model, on one grid of head units.

The boards score a whole head: hair hides a wrong cheek. Here each view is laid on the head's axis found by `morpho.angles` (never fitted on the
picture), so a cheek, an eye corner or a lip that is off shows by its number of units.

~/.venvs/bpy/bin/python -m morpho.closeface FIGURE.blend PANELS_DIR OUT.png --who gen8 --marks MARKS.json [--views face,quarter,side]     (from ai/)
"""
import argparse
import importlib
import json
from pathlib import Path

import bpy
import numpy as np

from . import boards
from .boards import drawn
from .lineup import camera
from .render import shoot, studio
from .tilt import views

WIDE, TOP, LOW = 330, 75, -165                                    # units seen
K = 3.0                                                           # pixels per unit


def lines(im):
    """Where the picture has a drawn line: outline, lids, nostrils, lips."""
    from scipy import ndimage as nd
    g = nd.gaussian_filter(np.asarray(im, float).mean(-1), 1.6)
    e = np.hypot(nd.sobel(g, 0), nd.sobel(g, 1))
    return e > 55


def outline(im):
    m = drawn(im) > 0
    return {z: (np.flatnonzero(m[int((TOP - z) * K)])[[0, -1]] / K - WIDE / 2).round(1) for z in range(-150, 60, 10) if m[int((TOP - z) * K)].any()}


def ruled(im):
    from PIL import ImageDraw
    im = im.copy()
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(-160, 161, 20):
        d.line([((x + WIDE / 2) * K, 0), ((x + WIDE / 2) * K, im.height)], fill=(0, 90, 255, 110 if x else 220))
    for z in range(-160, 80, 20):
        d.line([(0, (TOP - z) * K), (im.width, (TOP - z) * K)], fill=(0, 90, 255, 110 if z else 220))
        d.text((2, (TOP - z) * K), str(z), fill=(200, 0, 0, 255))
    return im


def main():
    ap = argparse.ArgumentParser()
    for n in ("blend", "panels", "out"):
        ap.add_argument(n)
    ap.add_argument("--who", required=True)
    ap.add_argument("--marks", default="", help="none: PANELS_DIR is a folder of straight views written by morpho.rectify")
    ap.add_argument("--views", default="face,quarter,side")
    ap.add_argument("--samples", type=int, default=12)
    a = ap.parse_args()
    from PIL import Image
    who = importlib.import_module(".cast." + a.who, __package__)
    boards.use(who)
    ang, axis = views(a.panels, a.marks)
    size = json.loads((Path(a.panels) / "panels.json").read_text())["size"]
    s, h, w = size / boards.H, round((TOP - LOW) * K), round(WIDE * K)
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    piv, cam = studio()
    rows = []
    for v in a.views.split(","):
        im = Image.open(Path(a.panels) / (v + ".png")).convert("RGB")
        x0, y0 = im.width / 2 + (axis[v] - WIDE / 2) * s, (1.12 * boards.H - TOP) * s
        ref = im.transform((w, h), Image.AFFINE, (s / K, 0, x0, 0, s / K, y0), Image.BICUBIC, fillcolor=(255, 255, 255))
        axes, _ = camera(who, ang[v])
        c = who.pose(np.array([[0, 0, (TOP + LOW) / 2.0]]))[0]
        mod = shoot(piv, cam, (ang[v] + who.YAW, 0, tuple(c), (TOP - LOW) * who.K, w / h), a.out + ".tmp", h, a.samples, far=6000, axes=axes).convert("RGB").resize((w, h))
        over = np.asarray(mod).copy()
        over[lines(ref)] = (0, 230, 255)
        rows.append(np.hstack([np.asarray(ruled(ref)), np.asarray(ruled(mod)), over]))
        A, B = outline(ref), outline(mod)
        print("%-8s seen from %.0f: model minus drawing, left and right outline" % (v, ang[v]))
        print("   " + "  ".join("z%d %+.0f/%+.0f" % (z, B[z][0] - A[z][0], B[z][1] - A[z][1]) for z in A if z in B))
    Image.fromarray(np.vstack(rows)).save(a.out)


if __name__ == "__main__":
    main()
