"""Plinth modeller: the round base under the shoes, from the front panel's widest bottom rows: radius = half its
width, from the soles' level down to the panel's last row, edges rounded (radius 0.25 of the height)."""
import numpy as np


def margin(f, X, Y, z, bevel=0.25):
    p = f.plinth
    zt, zb = f.sole + 0.008, p["z_bot"]                  # the soles sink 0.008 into it: nothing floats
    if z > zt or z < zb:
        return np.full(X.shape, -1.0)
    h = zt - zb
    rb = bevel * h
    r = np.sqrt((X - p.get("x0", 0.0)) ** 2 + (Y - p["y0"]) ** 2)
    dz = min(z - zb, zt - z)
    if dz < rb:                                                   # rounded rim
        inset = rb - np.sqrt(max(rb * rb - (rb - dz) ** 2, 0.0))
    else:
        inset = 0.0
    return np.minimum(p["r"] - inset - r, dz)
