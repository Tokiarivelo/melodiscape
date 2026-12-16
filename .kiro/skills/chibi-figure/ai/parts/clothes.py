"""Clothes modeller: garments as shells worn over the body parts, each its own mesh and colour.

- vest (or shirt body): the trunk inflated by `t` from the shoulders to the hem, armholes cut around the arms, a V
  neck down to the vest's V on the front panel;
- sleeves: the arm chain at full radius from the shoulder to the cuff (the arm inside is inset), cuff rolled 1.3x;
- trousers: each leg at full radius from the hips to the ankle, plus the seat (the trunk under the hem);
- collar: the head build's collar part (collar.py) belongs here.
The front panel shows the garments, so the measured widths are their outer surface (t = 0) and the body parts
under them are inset by 0.015 head (build_body.py): thick enough to print, thin enough to read as cloth.
"""
import numpy as np

from . import arm as A, leg as LG, torso as T
from .sdf import smooth_union


def vest(f, X, Y, z, arms, t=0.0, v_depth=0.2):
    if z > f.trunk["z_top"] or z < f.z(f.hem):
        return np.full(X.shape, -1.0)
    m = T.margin(f, X, Y, z) + t
    for a in arms:                                                 # armholes: the sleeve passes through
        m = np.minimum(m, -A.margin(a, X, Y, z, inset=-0.01))
    for a in arms:
        # the strap over the shoulder: above the armpit the vest wraps the inner half of the arm's top, smoothly
        # joined to the trunk (the sleeve's round top against the vest read as a cut between arm and shoulder)
        sgn = 1 if a["pts"][1][1] > 0 else -1
        yc = abs(a["pts"][1][1])
        z_ap = a["pts"][1][2] - 0.08
        if z > z_ap:
            wrap = A.margin(a, X, Y, z, inset=-0.006)
            wrap = np.minimum(wrap, yc + 0.005 - sgn * Y)
            wrap = np.minimum(wrap, (z - z_ap) * 0.6)
            m = smooth_union(m, wrap, 0.03)
    zt = f.trunk["z_top"]
    if z > zt - v_depth:                                           # V neck in front
        half = 0.13 * (z - (zt - v_depth)) / v_depth
        m = np.minimum(m, np.maximum(np.abs(Y) - half, f.trunk["xc"] - X))
    return m


def sleeves(f, X, Y, z, a, t=0.0):
    end = a["sleeve_end"]
    if end is None or z < end:
        return np.full(X.shape, -1.0)
    m = A.margin(a, X, Y, z) + t
    if z < end + 0.04:                                             # the rolled cuff
        m = m + 0.008
    return m


def trousers(f, X, Y, z, legs, t=0.0):
    m = np.full(X.shape, -1.0)
    for lg in legs:
        if z >= lg["ankle"]:
            m = np.maximum(m, LG.margin(lg, X, Y, z) + t)
    if f.z(f.hem) + 0.04 >= z >= f.trunk["z_bot"] - 0.08:          # the seat under the vest's hem
        m = smooth_union(m, T.margin(f, X, Y, z) + t, 0.03)
    return m
