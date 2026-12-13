"""Score a chibi render against its reference image: the number the refinement loop drives down.

    python score.py ref.jpg render.png [--out diff.png] [--json report.json] [--thr 45] [--bands 20] [--grid 6x8]

Both images are reduced to a figure mask (alpha if present; a reference without alpha is cut out with rembg first,
see load_ref; the border-colour threshold is only the fallback; holes filled, largest blob kept), aligned on their bounding box (same height, same horizontal centre of mass), then compared:

- iou: silhouette overlap (1.0 = identical outline). Noise floor: the same figure scores ~0.94 (cut-out edges), so
  >= 0.90 is the target for the reference view, < 0.85 means a proportion or pose error.
- bands: figure width per horizontal band, as % of the figure height (head, shoulders, belt, boots...); the worst bands
  say where the outline is too wide or too narrow, top to bottom.
- colour: mean CIE76 delta E per grid cell inside both masks (> 15 is a visibly different colour).
- diff.png: reference | render | overlap map (grey both, red reference only = missing, blue render only = extra).

Pure numpy + PIL (both ship with the bpy venv). Importable: mask_of(), align(), score().
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image


def _fill_holes(m):
    """Background = what grows from the border through non-figure pixels; everything else is figure."""
    free = ~m
    bg = np.zeros_like(m)
    bg[0], bg[-1], bg[:, 0], bg[:, -1] = free[0], free[-1], free[:, 0], free[:, -1]
    while True:
        g = bg.copy()
        g[1:] |= bg[:-1]
        g[:-1] |= bg[1:]
        g[:, 1:] |= bg[:, :-1]
        g[:, :-1] |= bg[:, 1:]
        g &= free
        if (g == bg).all():
            return ~bg
        bg = g


def _largest(m):
    """Keep the largest connected blob (4-connectivity, iterative labelling on a downscaled grid is enough here)."""
    h, w = m.shape
    lab = np.zeros((h, w), np.int32)
    best, best_n, cur = 0, 0, 0
    ys, xs = np.nonzero(m)
    for y0, x0 in zip(ys[:: max(1, len(ys) // 400)], xs[:: max(1, len(xs) // 400)]):
        if lab[y0, x0]:
            continue
        cur += 1
        stack, n = [(y0, x0)], 0
        lab[y0, x0] = cur
        while stack:
            y, x = stack.pop()
            n += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = cur
                    stack.append((yy, xx))
        if n > best_n:
            best, best_n = cur, n
    return lab == best if best else m


def mask_of(img, thr=45.0, max_side=420):
    """Figure mask and RGB array, downscaled so the longest side is max_side."""
    img = img.copy()
    img.thumbnail((max_side, max_side))
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    rgb = a[..., :3]
    if img.mode == "RGBA" and a[..., 3].min() < 250:
        m = a[..., 3] > 230                       # shadow-catcher shadows are semi-transparent: dropped
    else:
        border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
        bg = np.median(border, axis=0)
        m = np.linalg.norm(rgb - bg, axis=-1) > thr
        if bg.mean() > 200:          # light product shot: drop the soft grey floor shadow (light and colourless)
            chroma = rgb.max(-1) - rgb.min(-1)
            m &= ~((chroma < 22) & (rgb.mean(-1) > 105))
    m = _largest(_fill_holes(m))
    return m, rgb


def load_ref(path, cut=True):
    """Open a reference image. Without alpha, cut the figure out with rembg (isnet-general-use, MIT; the model is
    downloaded once from GitHub to ~/.rembg) and cache it as <name>_cut.png. Colour thresholds alone lose white parts
    on white backgrounds and keep floor shadows; rembg does not. Falls back to the threshold mask if rembg is missing."""
    import os
    img = Image.open(path)
    if not cut or (img.mode == "RGBA" and np.asarray(img)[..., 3].min() < 250):
        return img
    cached = os.path.splitext(path)[0] + "_cut.png"
    if os.path.exists(cached):
        return Image.open(cached)
    try:
        from rembg import new_session, remove
    except ImportError:
        print("rembg missing: threshold mask used (uv pip install 'rembg[cpu]')", file=sys.stderr)
        return img
    out = remove(img.convert("RGB"), session=new_session("isnet-general-use"))
    out.save(cached)
    return out


def _bbox(m):
    ys, xs = np.nonzero(m)
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def align(m, rgb, H=400):
    """Crop to the figure, scale to height H, centre on the horizontal centre of mass in a 2H-wide canvas."""
    y0, y1, x0, x1 = _bbox(m)
    s = H / (y1 - y0)
    W = max(1, int(round((x1 - x0) * s)))
    mi = Image.fromarray((m[y0:y1, x0:x1] * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    ci = Image.fromarray(rgb[y0:y1, x0:x1].astype(np.uint8)).resize((W, H), Image.BILINEAR)
    mm = np.asarray(mi) > 127
    cx = int(round(np.nonzero(mm)[1].mean()))
    off = H - cx
    M = np.zeros((H, 2 * H), bool)
    C = np.full((H, 2 * H, 3), 255.0)
    xa, xb = max(0, off), min(2 * H, off + W)
    M[:, xa:xb] = mm[:, xa - off:xb - off]
    C[:, xa:xb] = np.asarray(ci).astype(np.float32)[:, xa - off:xb - off]
    return M, C


def _lab(c):
    c = c / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def score(ref_img, ren_img, thr=45.0, bands=20, grid=(6, 8)):
    mr, cr = align(*mask_of(ref_img, thr))
    mn, cn = align(*mask_of(ren_img, thr))
    H = mr.shape[0]
    iou = float((mr & mn).sum() / max(1, (mr | mn).sum()))
    out_bands = []
    for b in range(bands):
        r0, r1 = b * H // bands, (b + 1) * H // bands
        wr = mr[r0:r1].any(0).sum() / H * 100
        wn = mn[r0:r1].any(0).sum() / H * 100
        out_bands.append({"band": b, "from_top_pct": round(100 * b / bands), "ref_w": round(float(wr), 1),
                          "render_w": round(float(wn), 1), "diff": round(float(wn - wr), 1)})
    both = mr & mn
    dE = np.linalg.norm(_lab(cr) - _lab(cn), axis=-1)
    gx, gy = grid
    cells = []
    xs = np.nonzero(mr.any(0) | mn.any(0))[0]
    X0, X1 = xs.min(), xs.max() + 1
    for j in range(gy):
        for i in range(gx):
            ys_, ye = j * H // gy, (j + 1) * H // gy
            xs_, xe = X0 + i * (X1 - X0) // gx, X0 + (i + 1) * (X1 - X0) // gx
            sel = both[ys_:ye, xs_:xe]
            if sel.sum() < 30:
                continue
            cells.append({"row": j, "col": i, "dE": round(float(dE[ys_:ye, xs_:xe][sel].mean()), 1),
                          "ref_rgb": [int(v) for v in cr[ys_:ye, xs_:xe][sel].mean(0)],
                          "render_rgb": [int(v) for v in cn[ys_:ye, xs_:xe][sel].mean(0)]})
    rep = {"iou": round(iou, 4), "missing_pct": round(float((mr & ~mn).sum() / mr.sum() * 100), 1),
           "extra_pct": round(float((mn & ~mr).sum() / mr.sum() * 100), 1),
           "mean_dE": round(float(dE[both].mean()), 1) if both.any() else None,
           "worst_bands": sorted(out_bands, key=lambda d: -abs(d["diff"]))[:5],
           "worst_cells": sorted(cells, key=lambda d: -d["dE"])[:5], "bands": out_bands, "cells": cells}
    return rep, (mr, cr, mn, cn)


def diff_image(parts, path):
    mr, cr, mn, cn = parts
    H, W = mr.shape
    ov = np.full((H, W, 3), 255, np.uint8)
    ov[mr & mn] = (170, 170, 170)
    ov[mr & ~mn] = (220, 30, 30)
    ov[mn & ~mr] = (30, 80, 230)
    xs = np.nonzero(mr.any(0) | mn.any(0))[0]
    x0, x1 = max(0, xs.min() - 10), min(W, xs.max() + 10)
    tiles = [cr[:, x0:x1].astype(np.uint8), cn[:, x0:x1].astype(np.uint8), ov[:, x0:x1]]
    Image.fromarray(np.concatenate(tiles, 1)).save(path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ref")
    ap.add_argument("render")
    ap.add_argument("--out", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--thr", type=float, default=45.0)
    ap.add_argument("--bands", type=int, default=20)
    ap.add_argument("--grid", default="6x8")
    ap.add_argument("--no-cut", action="store_true", help="skip rembg, use the border-colour threshold")
    a = ap.parse_args(argv)
    gx, gy = (int(v) for v in a.grid.split("x"))
    rep, parts = score(load_ref(a.ref, not a.no_cut), load_ref(a.render, False), a.thr, a.bands, (gx, gy))
    if a.out:
        diff_image(parts, a.out)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(rep, f, indent=1)
    print(f"iou {rep['iou']:.3f}  missing {rep['missing_pct']}%  extra {rep['extra_pct']}%  mean dE {rep['mean_dE']}")
    for b in rep["worst_bands"]:
        print(f"  band {b['from_top_pct']:>3}% from top: width ref {b['ref_w']} render {b['render_w']} ({b['diff']:+})")
    for c in rep["worst_cells"]:
        print(f"  cell r{c['row']} c{c['col']}: dE {c['dE']}  ref {c['ref_rgb']} render {c['render_rgb']}")
    return rep


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
