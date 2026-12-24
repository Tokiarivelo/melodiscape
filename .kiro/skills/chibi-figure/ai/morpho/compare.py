"""The figure over its front panel: same scale, same feet. Prints IoU and, per band of height, the edges' gaps in panel pixels.

~/.venvs/bpy/bin/python -m morpho.compare FIGURE.blend SHEET.png OUT.png --panel 40,0,612,1199 --axis 323 --zero 1080     (from ai/)
"""
import argparse

import bpy  # noqa: I001
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--panel", default="40,0,612,1199")
    ap.add_argument("--axis", type=float, default=323)
    ap.add_argument("--zero", type=float, default=1080)
    a = ap.parse_args()
    from PIL import Image
    from . import render
    x0, y0, x1, y1 = map(int, a.panel.split(","))
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    piv, cam = render.studio()
    H, W = y1 - y0, x1 - x0
    sc = bpy.context.scene
    cx, cz = (x0 + x1) / 2 - a.axis, a.zero - (y0 + y1) / 2
    im = render.shoot(piv, cam, (0, 4, (cx, -40, cz), H, W / H), a.out, H, 24)
    alpha = np.abs(np.asarray(im, int) - [246, 246, 247]).max(-1) > 9
    ref = Image.open(a.sheet).convert("RGB").crop((x0, y0, x1, y1))
    r = np.asarray(ref, int)
    from scipy import ndimage as nd
    mask = r.min(-1) < 236
    lab, n = nd.label(mask)
    mask = lab == 1 + np.argmax(nd.sum(mask, lab, range(1, n + 1)))
    for m in (mask, alpha):
        m[:] = nd.binary_closing(m, iterations=2)
    base = int(H * 0.88)                                   # the plinth is seen in another perspective: figure only
    print("IoU figure %.3f" % ((mask & alpha)[:base].sum() / (mask | alpha)[:base].sum()))
    for y in range(20, base, 60):
        e = []
        for m in (mask, alpha):
            c = np.flatnonzero(m[y:y + 6].any(0))
            e.append((c[0], c[-1]) if len(c) else (0, 0))
        print("z %4d  left %+4d  right %+4d" % (a.zero - y0 - y, e[1][0] - e[0][0], e[1][1] - e[0][1]))
    d = np.full((H, W, 3), 255, np.uint8)
    d[mask & alpha], d[mask & ~alpha], d[alpha & ~mask] = (190, 190, 190), (220, 60, 60), (60, 90, 220)
    o = Image.new("RGB", (W * 3, H))
    for i, m in enumerate((ref, im, Image.fromarray(d))):
        o.paste(m, (i * W, 0))
    o.save(a.out)


if __name__ == "__main__":
    main()
