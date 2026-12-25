"""The face of a figure that has one drawing only, judged alone: drawing | model | the drawing's lines on the model, and numbers a whole figure's outline hides.

$PY -m morpho.facescore FIGURE.blend CUT.png OUT.png --who gen9     (from ai/)
The cast module gives CAM (the drawing's camera, as in `drawnpaint`) and FACE_BOX (left, top, right, bottom on the drawing). Nothing is fitted: a face that is
out of place must read as out of place. Prints, in units: how far the model's lines (lids, lashes, brows, mouth, jaw) lie from the drawing's and the other way
round, each eye and the mouth on its own; the colour gap (Lab) of the skin and of the whole box.
"""
import argparse
import importlib

import numpy as np


def edges(im, hard=0.16, soft=1.1):
    """The lines of a picture: ridges of the brightness step, thin."""
    from scipy import ndimage as nd
    g = nd.gaussian_filter(np.asarray(im, float).mean(-1) / 255, soft)
    y, x = nd.sobel(g, 0), nd.sobel(g, 1)
    e = np.hypot(x, y)
    return (e > hard) & (e >= nd.maximum_filter(e, 3) * 0.75)


def gap(a, b, cap=20.0):
    """Mean distance of the lines of a to those of b, and of b to a (pixels, capped)."""
    from scipy.ndimage import distance_transform_edt as far
    if not a.any() or not b.any():
        return cap
    return float((np.minimum(far(~b)[a], cap).mean() + np.minimum(far(~a)[b], cap).mean()) / 2)


def lab(im):
    a = np.asarray(im, float) / 255
    a = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)
    xyz = a @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / [0.9505, 1, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def compare(a, b, parts=None, unit=1.0):
    """Two pictures of one size -> the numbers. parts: name -> (left, top, right, bottom)."""
    ea, eb = edges(a), edges(b)
    out = {"lines": gap(ea, eb) / unit}
    for k, (x0, y0, x1, y1) in (parts or {}).items():
        out[k] = gap(ea[y0:y1, x0:x1], eb[y0:y1, x0:x1]) / unit
    A, B = lab(a), lab(b)
    d = np.linalg.norm(A - B, axis=-1)
    skin = (A[..., 0] > 60) & (A[..., 1] > 3) & (A[..., 1] < 32) & (A[..., 2] > 6) & (A[..., 2] < 38)
    out["colour"], out["skin"] = float(d.mean()), float(d[skin].mean()) if skin.any() else float("nan")
    return out


def main():
    ap = argparse.ArgumentParser()
    for n in ("blend", "cut", "out"):
        ap.add_argument(n)
    ap.add_argument("--who", required=True)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--zoom", type=float, default=2.0)
    a = ap.parse_args()
    import bpy
    from PIL import Image
    from .render import shoot, studio
    who = importlib.import_module(".cast." + a.who, __package__)
    C, box = who.CAM, np.array(who.FACE_BOX)
    H, W = C["height"], round(C["height"] * C["aspect"])
    cut = Image.open(a.cut).convert("RGBA")
    ref = Image.new("RGBA", cut.size, (246, 246, 247, 255))
    ref.alpha_composite(cut)
    ref = ref.convert("RGB").resize((round(W * a.zoom), round(H * a.zoom)), Image.LANCZOS)
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    piv, cam = studio()
    sc = bpy.context.scene
    sc.render.use_border, sc.render.use_crop_to_border = True, False                              # only the face is computed
    sc.render.border_min_x, sc.render.border_max_x = box[0] / W, box[2] / W
    sc.render.border_min_y, sc.render.border_max_y = 1 - box[3] / H, 1 - box[1] / H
    im = shoot(piv, cam, (C["az"], C["el"], C["centre"], C["span"], C["aspect"]), a.out, round(H * a.zoom), a.samples)
    b = [round(v * a.zoom) for v in box]
    ref, im = ref.crop(b), im.crop(b)
    parts = {k: [round((v - box[i % 2]) * a.zoom) for i, v in enumerate(p)] for k, p in getattr(who, "FACE_PARTS", {}).items()}
    n = compare(ref, im, parts, a.zoom)
    print("  ".join("%s %.2f" % kv for kv in n.items()))
    over = np.asarray(im).copy()
    over[edges(ref)] = (255, 0, 200)
    o = Image.new("RGB", (ref.width * 3 + 20, ref.height), "white")
    for i, p in enumerate((ref, im, Image.fromarray(over))):
        o.paste(p, (i * (ref.width + 10), 0))
    o.save(a.out)


if __name__ == "__main__":
    main()
