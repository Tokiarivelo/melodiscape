"""Hand modeller: a palm and five fingers (fingers.py), from the hand's skin blob on the front panel.

The hand hangs beside the thigh, palm toward the body: the blob gives its centre (y, z), its width (the palm's
thickness seen from the front is the hand's side) and its length (wrist to fingertips). The palm is a superellipsoid
(n 2.6) over the upper 55 %; four fingers leave its lower edge spread front to back (along X) and curl toward the
body; the thumb leaves the palm's front edge, lower and thicker, pointing down and forward. Chibi rule: chunky and
short; the fingers read as separate only on the front side (the photo paints the rest).
"""
import numpy as np

from . import fingers as FG
from .sdf import ellipsoid, smooth_union


def measure(f, side, xc):
    """The hand of one side (0 = image left = the figure's right): rows from the sleeve cuff down to the arm's end."""
    a = f.arms[side]
    rows = a["rows"][a["rows"] > (a["cuff"] or a["rows"].max() - 0.25 * f.hh)]
    if not len(rows):
        return None
    top, bot = rows.min(), rows.max()
    yc = f.y(np.nanmedian(f.arm_c[rows, side]))
    half_w = float(np.nanpercentile(f.arm_w[rows, side], 80)) / f.hh
    length = (bot - top) / f.hh
    sgn = 1 if yc > 0 else -1
    return {"side": side, "y": yc, "z_top": f.z(top), "z_bot": f.z(bot), "len": length, "half_w": half_w,
            "x": xc + 0.02, "sgn": sgn}


def box(h, pad=0.1):
    """The hand's bounding box (x0, y0, x1, y1, z0, z1) with a margin, for its own finer grid."""
    return (h["x"] - pad - 0.05, h["y"] - pad, h["x"] + pad + 0.05, h["y"] + pad, h["z_bot"] - 0.05, h["z_top"] + 0.08)


def margin(h, X, Y, z, curl=35):
    if h is None or z > h["z_top"] + 0.03 or z < h["z_bot"] - 0.03:
        return np.full(X.shape, -1.0)
    L, hw = h["len"], h["half_w"]
    palm_len = 0.55 * L
    pc = (h["x"], h["y"], h["z_top"] - palm_len / 2)
    pr = (1.25 * hw, 0.75 * hw, palm_len / 2)                 # wide front to back, thin across, from the front
    m = ellipsoid(X, Y, z, pc, pr, n=2.6)
    # the wrist: from inside the cuff into the palm (the arm under the sleeve is inset and thin: the hand hung from
    # it by a neck, a separation under the cuff)
    from .sdf import chain
    wt = (h["x"], h["y"], h["z_top"] + 0.045)
    m = smooth_union(m, chain(X, Y, z, [wt, (pc[0], pc[1], pc[2] + 0.3 * pr[2])], [0.85 * hw, 0.85 * hw], k=0.01),
                     0.015)
    fl = 0.85 * (L - palm_len + 0.02)                        # chibi: short fingers (full length read spidery)
    # chunky but apart: radius 0.27 hw against 0.62 hw between finger axes (at 0.375 hw they overlapped into a mitten)
    fr = 0.24 * hw * 1.25
    zb = pc[2] - pr[2] * 0.85
    inward = (0, -h["sgn"], 0)
    for i, off in enumerate((-0.78, -0.26, 0.26, 0.78)):
        base = (pc[0] + off * pr[0] * 0.95, h["y"], zb)
        length = fl * (0.85, 1.0, 0.95, 0.8)[i]
        m = smooth_union(m, FG.margin(X, Y, z, base, (0, -0.25 * h["sgn"], -1), (1, 0, 0) if h["sgn"] > 0 else
                                      (-1, 0, 0), length, fr, curl=curl), 0.006)
    tb = (pc[0] + pr[0] * 0.9, h["y"] - 0.2 * hw * h["sgn"], pc[2] - 0.1 * pr[2])
    m = smooth_union(m, FG.margin(X, Y, z, tb, (0.55, -0.3 * h["sgn"], -0.8), inward, 0.55 * fl, fr * 1.2,
                                  curl=20), 0.012)
    return m
