"""A character's silhouette against its reference cut-out (alpha), both framed on their own box and set to one height.

~/.venvs/bpy/bin/python -m morpho.cast.score FIGURE.blend CUT.png OUT.png --az 21 --el 3 [--below 1.0]     (from ai/)
"""
import argparse

import bpy  # noqa: I001
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("cut")
    ap.add_argument("out")
    ap.add_argument("--az", type=float, default=0)
    ap.add_argument("--el", type=float, default=4)
    ap.add_argument("--below", type=float, default=1.0, help="share of the height scored from the top (a base cut off by the photo)")
    a = ap.parse_args()
    from PIL import Image
    from .. import render
    ref = Image.open(a.cut).convert("RGBA")
    m = np.asarray(ref)[..., 3] > 128
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    piv, cam = render.studio()
    s = render.shots()["front"]
    H = 1000
    im = render.shoot(piv, cam, (a.az, a.el, *s[2:4], 1.1), a.out, H, 24)
    r = np.abs(np.asarray(im, int) - [246, 246, 247]).max(-1) > 9

    from scipy import ndimage
    lab, n = ndimage.label(~r)                            # highlights as pale as the backdrop are part of the figure
    size = np.bincount(lab.ravel())
    r |= (size < 900)[lab] & (lab > 0)

    def box(k):
        y, x = np.flatnonzero(k.any(1)), np.flatnonzero(k.any(0))
        return x[0], y[0], x[-1] + 1, y[-1] + 1
    bm, br = box(m), box(r)
    h = 900
    k = h / (bm[3] - bm[1])
    top = br[1]
    if a.below < 1:                                       # the photo ends before the base does
        br = (br[0], top, br[2], top + int((br[3] - top) * a.below))
    q = h / (br[3] - br[1])
    W = 1000
    best = (0, None)
    white = Image.new("RGBA", ref.size, (255, 255, 255, 255))
    white.alpha_composite(ref)

    def lay(img, b, z, dx, dz):
        c = img.crop(b).resize((max(1, round((b[2] - b[0]) * z)), max(1, round((b[3] - b[1]) * z))), Image.LANCZOS)
        o = Image.new(c.mode, (W, h + 60), 0 if c.mode == "L" else (255, 255, 255))
        o.paste(c, (W // 2 - c.width // 2 + dx, 30 + dz))
        return o
    M = np.asarray(lay(Image.fromarray(m.astype(np.uint8) * 255), bm, k, 0, 0)) > 127
    R0 = Image.fromarray(r.astype(np.uint8) * 255)
    for z in np.linspace(0.94, 1.06, 7):
        for dx in range(-60, 61, 6):
            for dz in range(-24, 25, 6):
                R = np.asarray(lay(R0, br, q * z, dx, dz)) > 127
                i = (M & R).sum() / (M | R).sum()
                if i > best[0]:
                    best = (i, (z, dx, dz))
    z, dx, dz = best[1]
    print("IoU %.3f (scale %.2f, shift %d %d)" % (best[0], z, dx, dz))
    R = np.asarray(lay(R0, br, q * z, dx, dz)) > 127
    d = np.full((*M.shape, 3), 255, np.uint8)
    d[M & R], d[M & ~R], d[R & ~M] = (190, 190, 190), (220, 60, 60), (60, 90, 220)
    o = Image.new("RGB", (W * 3, h + 60))
    for i, p in enumerate((lay(white.convert("RGB"), bm, k, 0, 0), lay(im, br, q * z, dx, dz), Image.fromarray(d))):
        o.paste(p, (i * W, 0))
    o.save(a.out)


if __name__ == "__main__":
    main()
