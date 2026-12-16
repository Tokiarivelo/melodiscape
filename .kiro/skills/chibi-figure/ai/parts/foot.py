"""Foot modeller: the shoe (a chibi foot is its shoe) from the shoe rows of the front panel.

Shoe rows: from the ankle down to the soles (the plinth's top). Width = the widest leg run there; length = `ratio`
x width (a toddler's sneaker is about 1.45 times as long as it is wide; 1.9 made flat slabs), toe forward of the ankle by
`toe` of the length; height from the rows. Upper: a rounded box (radius 0.4 of the height) on a sole slab 0.18 of
the height, 6 % wider, so the sole reads as a separate rim.
"""
import numpy as np

from .sdf import rounded_box


def measure(f, side, xc, ratio=1.45, toe=0.2, under=0.05):
    rows = np.arange(f.ankle, f.plinth_top)
    w = f.leg_w[rows, side]
    c = f.leg_c[rows, side]
    ok = np.isfinite(w)
    if not ok.any():
        return None
    hw = float(np.nanmax(w)) / f.hh
    yc = f.y(float(np.nanmedian(c[ok])))
    zt, zb = f.z(f.ankle) + under, f.sole                          # the upper goes up under the trouser hem
    L = ratio * 2 * hw
    return {"y": yc, "hw": hw, "z_top": zt, "z_bot": zb, "len": L, "x": xc + toe * L}


def margin(s, X, Y, z, part="shoe"):
    if s is None or z > s["z_top"] + 0.02 or z < s["z_bot"] - 0.01:
        return np.full(X.shape, -1.0)
    h = s["z_top"] - s["z_bot"]
    hs = 0.18 * h
    if part == "sole":
        return rounded_box(X, Y, z, (s["x"], s["y"], s["z_bot"] + hs / 2), (s["len"] / 2 * 1.04, s["hw"] * 1.06,
                                                                              hs / 2), hs * 0.45)
    zc = s["z_bot"] + hs + (h - hs) / 2
    up = rounded_box(X, Y, z, (s["x"], s["y"], zc), (s["len"] / 2, s["hw"], (h - hs) / 2 + 0.01), 0.4 * h)
    # the upper is lower at the toe: cut by a plane rising from the toe to the ankle
    tz = s["z_bot"] + hs + 0.7 * (h - hs) + (s["x"] + s["len"] / 2 - X) / s["len"] * 0.3 * (h - hs)
    return np.minimum(up, (tz - z) + 0.02)
