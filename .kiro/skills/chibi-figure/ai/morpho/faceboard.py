"""The head over its two panels, in the head's own frame, on one grid: panel | model | where they differ, front and profile.

Both pictures go through the same colour classes (background, skin, hair, eye white, iris) and the same rulers, so every
number is a gap between two readings of the same kind, never a number typed by hand.

~/.venvs/bpy/bin/python -m morpho.faceboard FIGURE.blend SHEET.png OUT.png [--samples 24] [--res 3]     (from ai/)
"""
import argparse
import math

import numpy as np

# panel -> (centre px, roll, scale, x0, x1, z0, z1): the head frame of head.py on the sheet
FRONT = (318, 296.5, -4.6, 1.0, -205, 205, -150, 300)
SIDE = (1049, 307, 0.0, 1.322, -110, 330, -160, 300)      # drawn 7 % smaller than the front: scaled on hair top, mouth and chin
CLASSES = dict(ground=(255, 255, 255), skin=(226, 140, 92), hair=(46, 34, 30), white=(150, 190, 255))


def panel(im, spec, k):
    """The sheet's panel resampled in the head frame, k pixels per unit."""
    from PIL import Image
    cx, cy, roll, scale, x0, x1, z0, z1 = spec
    c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    X, Z = x0 / scale, -z1 / scale
    m = (c / k / scale, -s / k / scale, cx + c * X - s * Z, s / k / scale, c / k / scale, cy + s * X + c * Z)
    return im.convert("RGB").transform((int((x1 - x0) * k), int((z1 - z0) * k)), Image.AFFINE, m, Image.BICUBIC, fillcolor=(255, 255, 255))


def classes(im):
    """0 ground, 1 skin (and lips), 2 hair and iris, 3 eye white (only inside the skin)."""
    from scipy import ndimage as nd
    a = nd.gaussian_filter(np.asarray(im, float), (1, 1, 0))
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum, chroma = a.mean(-1), a.max(-1) - a.min(-1)
    out = np.ones(lum.shape, int)
    out[(lum < 78) & (chroma < 62)] = 2
    lab, n = nd.label(out == 1)                              # a glint between two curls is not skin
    small = np.flatnonzero(nd.sum(out == 1, lab, range(1, n + 1)) < 0.004 * lum.size) + 1
    out[np.isin(lab, small)] = 2
    pale = (lum > 150) & (chroma < 62)
    lab, _ = nd.label(pale)
    edge = np.unique(np.r_[lab[0], lab[:, 0], lab[:, -1]])
    out[pale] = 3
    out[np.isin(lab, edge[edge > 0])] = 0
    return out


def rulers(c, spec, k, front):
    """Named readings of a class map, head units."""
    x0, x1, z0, z1 = spec[4:]
    xs, zs = x0 + (np.arange(c.shape[1]) + 0.5) / k, z1 - (np.arange(c.shape[0]) + 0.5) / k
    row = lambda z: c[np.argmin(np.abs(zs - z))]
    span = lambda m: (xs[m][0], xs[m][-1]) if m.any() else (np.nan, np.nan)
    out = {}
    if front:
        for z in (-120, -110, -100, -90, -80):
            out["jaw L z%d" % z], out["jaw R z%d" % z] = span(row(z) == 1)
        for z in (-60, -45, -30, -15, 0, 10):
            out["ear rim L z%d" % z], out["ear rim R z%d" % z] = span(row(z) == 1)
        for side, sel in (("L", (xs > -100) & (xs < -25)), ("R", (xs > 25) & (xs < 100))):
            box = c[:, sel][(zs > -16) & (zs < 17)]
            Z, X = zs[(zs > -16) & (zs < 17)], xs[sel]
            w = box == 3
            out["white area " + side] = w.sum() / k ** 2 / 10
            out["white in " + side], out["white out " + side] = sorted((X[w.any(0)][0], X[w.any(0)][-1]), key=abs) if w.any() else (np.nan,) * 2
            mid = box[np.argmin(np.abs(Z + 2))] == 2
            out["iris width " + side] = mid.sum() / k
            out["iris centre " + side] = X[mid].mean() if mid.any() else np.nan
        for z in (40, 60, 80):
            r = row(z)
            m = np.abs(xs) < 150
            out["temple L z%d" % z], out["temple R z%d" % z] = span((r == 1) & m)
    else:
        for z in (80, 40, 5, -10, -25, -42, -60, -76, -84, -94, -103, -118, -132):
            r = np.flatnonzero(np.isin(row(z), (1, 2)) & (xs < 60))
            out["face line z%d" % z] = xs[r[0]] if len(r) else np.nan
        for z in (60, 40, 20, 0):
            r = row(z)
            dark = np.convolve(r == 2, np.ones(int(7 * k)), "same") > 5 * k
            m = dark & (xs > 25)
            out["sideburn z%d" % z] = xs[m][0] if m.any() else np.nan
        for z in (0, -20, -40, -60):
            m = (row(z) == 1) & (xs > 124) & (xs < 215)
            out["ear back z%d" % z] = xs[m][-1] if m.any() else np.nan
    return out


def grid(im, spec, k):
    from PIL import ImageDraw
    im = im.copy()
    d = ImageDraw.Draw(im, "RGBA")
    x0, x1, z0, z1 = spec[4:]
    for x in range(int(math.ceil(x0 / 20)) * 20, int(x1) + 1, 20):
        d.line([((x - x0) * k, 0), ((x - x0) * k, im.height)], fill=(0, 90, 255, 200 if x % 100 == 0 else 80))
        d.text(((x - x0) * k + 1, 1), str(x), fill=(255, 0, 0, 255))
    for z in range(int(math.ceil(z0 / 20)) * 20, int(z1) + 1, 20):
        d.line([(0, (z1 - z) * k), (im.width, (z1 - z) * k)], fill=(0, 90, 255, 200 if z % 100 == 0 else 80))
        d.text((1, (z1 - z) * k + 1), str(z), fill=(255, 0, 0, 255))
    return im


def model(spec, k, front, samples, tmp, back=100, pose=None, size=1.0):
    """The open .blend seen by a long lens along the head's own axis."""
    from . import figure, render
    x0, x1, z0, z1 = spec[4:]
    piv, cam = render.studio()
    c = V3((x0 + x1) / 2, back, (z0 + z1) / 2) if front else V3(0, (x0 + x1) / 2, (z0 + z1) / 2)
    if pose:                                                  # a cast member: its head turns, leans and nods; the camera follows it
        o, *e = pose(np.vstack([np.zeros(3), np.eye(3)]))
        ax, c = [(q - o) / np.linalg.norm(q - o) for q in e], pose(c[None])[0]
        im = render.shoot(piv, cam, (0, 0, tuple(c), (z1 - z0) * size, (x1 - x0) / (z1 - z0)), tmp, int((z1 - z0) * k), samples, far=4500,
                          axes=(ax[0], ax[2], -ax[1]) if front else (ax[1], ax[2], ax[0]))
        return im
    O = figure.to_figure(np.stack([c * 0, V3(1, 0, 0)]))
    d, c = O[1] - O[0], figure.to_figure(c[None], yaw=not front)[0]
    az, el = (0, 0) if front else (math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.asin(d[2])))
    im = render.shoot(piv, cam, (az, el, tuple(c), z1 - z0, (x1 - x0) / (z1 - z0)), tmp, int((z1 - z0) * k), samples,
                      far=4500, roll=figure.HEAD_ROLL if front else 0)
    return im


def V3(*a):
    return np.array(a, float)


def difference(a, b, ref):
    """Agreement in grey; red: the panel has skin or eye there, blue: the model has it; dark/light: hair gained or lost."""
    d = np.full(a.shape + (3,), 238, np.uint8)
    d[(a == b) & (a > 0)] = (196, 196, 196)
    d[(a == b) & (a == 2)] = (140, 140, 140)
    d[(a == 1) & (b != 1)] = (222, 60, 60)
    d[(b == 1) & (a != 1)] = (60, 90, 222)
    d[(a == 2) & (b == 0)] = (240, 170, 60)
    d[(b == 2) & (a == 0)] = (120, 60, 180)
    d[(a == 3) & (b != 3)] = (0, 170, 90)
    d[(b == 3) & (a != 3)] = (0, 220, 230)
    return d


def face_iou(a, b, spec, k, front):
    """Overlap of the skin above the collar: the number of the loop."""
    z0, z1 = spec[6:]
    n = int((z1 + 118) * k)
    m, w = a[:n] == 1, b[:n] == 1
    return (m & w).sum() / (m | w).sum()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blend")
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--res", type=float, default=2.4)
    ap.add_argument("--who", default="", help="a module of the cast with FACE_PANEL, SIDE_PANEL, pose and K")
    ap.add_argument("--side", default="", help="the profile panel when it is a file of its own")
    ap.add_argument("--limit", type=float, default=2.5, help="print the gaps above this")
    a = ap.parse_args()
    import bpy
    from PIL import Image
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    sheet, rows, who = Image.open(a.sheet), [], None
    if a.who:
        import importlib
        who = importlib.import_module(".cast." + a.who, __package__)
    for front, spec in ((True, who.FACE_PANEL if who else FRONT), (False, who.SIDE_PANEL if who else SIDE)):
        src = Image.open(a.side) if a.side and not front else sheet
        p, m = panel(src, spec, a.res), model(spec, a.res, front, a.samples, a.out, pose=who and who.pose, size=who.K if who else 1.0)
        m = m.resize(p.size)
        ca, cb = classes(p), classes(m)
        print("%s skin IoU %.3f" % ("front" if front else "side", face_iou(ca, cb, spec, a.res, front)))
        n = int((spec[7] + 118) * a.res)
        lab = [np.median(np.asarray(i, float)[:n][c[:n] == 1], 0) for i, c in ((p, ca), (m, cb))]
        print("  skin colour panel %s model %s" % tuple(np.round(q).astype(int).tolist() for q in lab))
        ra, rb = rulers(ca, spec, a.res, front), rulers(cb, spec, a.res, front)
        for n in ra:
            g = rb[n] - ra[n]
            if not abs(g) <= a.limit:
                print("  %-18s panel %7.1f  model %7.1f  gap %+6.1f" % (n, ra[n], rb[n], g))
        rows.append([grid(p, spec, a.res), grid(m, spec, a.res), grid(Image.fromarray(difference(ca, cb, p)), spec, a.res)])
    W, H = max(sum(i.width for i in r) for r in rows), sum(r[0].height for r in rows)
    o, y = Image.new("RGB", (W, H), "white"), 0
    for r in rows:
        x = 0
        for i in r:
            o.paste(i, (x, y))
            x += i.width
        y += r[0].height
    o.save(a.out)


if __name__ == "__main__":
    main()
