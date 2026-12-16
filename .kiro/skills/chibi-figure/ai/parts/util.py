"""Shared helpers of the part modellers: panel loading, masks, 1-D profiles, PLY output."""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import face_axes as FA  # noqa: E402


def load(path):
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im).astype(float)
    rgb, alpha = a[..., :3], a[..., 3] / 255.0
    white = rgb * alpha[..., None] + 255.0 * (1 - alpha[..., None])
    return white, alpha


def clean_mask(alpha):
    from scipy import ndimage as ndi
    m = alpha > 0.5
    m = ndi.binary_fill_holes(m)
    lab, n = ndi.label(m)
    if n > 1:
        sizes = ndi.sum(m, lab, range(1, n + 1))
        m = lab == (1 + int(np.argmax(sizes)))
    return m


def classes(rgb):
    from skimage.color import rgb2lab
    lab = rgb2lab(rgb / 255.0)
    return FA.classify(lab), lab[..., 0]


def runs(row, min_len=3, gap=4):
    r = [(a, b) for a, b in FA._runs(row) if b - a >= min_len]
    out = []
    for a, b in r:
        if out and a - out[-1][1] <= gap:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


def smooth1(v, sigma):
    from scipy.ndimage import gaussian_filter1d
    ok = np.isfinite(v)
    if not ok.any():
        return v
    x = np.arange(len(v))
    w = np.interp(x, x[ok], v[ok])
    return gaussian_filter1d(w, sigma, mode="nearest")


def smooth_top(v, S, sig, top_sig=2.0, s0=0.06, s1=0.2):
    """Strong smoothing on the hair rows, light at the crown (a dome stays a dome, not a cone)."""
    t = np.clip((S - s0) / (s1 - s0), 0, 1)
    return (1 - t) * smooth1(v, top_sig) + t * smooth1(v, sig)


def opening1(v, size):
    from scipy.ndimage import grey_opening
    return grey_opening(v, size=size, mode="nearest")


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def write_ply(path, verts, faces, col):
    with open(path, "wb") as f:
        f.write(("ply\nformat binary_little_endian 1.0\nelement vertex %d\nproperty float x\nproperty float y\n"
                 "property float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\n"
                 "element face %d\nproperty list uchar int vertex_indices\nend_header\n"
                 % (len(verts), len(faces))).encode())
        vd = np.zeros(len(verts), dtype=[("p", "<f4", 3), ("c", "u1", 3)])
        vd["p"], vd["c"] = verts, col
        f.write(vd.tobytes())
        fd = np.zeros(len(faces), dtype=[("n", "u1"), ("i", "<i4", 3)])
        fd["n"], fd["i"] = 3, faces
        f.write(fd.tobytes())
