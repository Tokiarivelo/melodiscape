"""Clothes modeller: garments as shells worn over the body parts, each its own mesh and colour.

- vest (or shirt body): the trunk inflated by `t` from the shoulders to the hem, armholes cut around the arms, a V
  neck down to the vest's V on the front panel;
- sleeves: the arm chain at full radius from the shoulder to the cuff (the arm inside is inset), cuff rolled 1.3x;
- trousers: each leg at full radius from the hips to the ankle, plus the seat (the trunk under the hem);
- the shirt's collar and front are cut from sewing patterns and folded on the body: `garment.py` (skill
  chibi-garment-patterns), not here.
The front panel shows the garments, so the measured widths are their outer surface (t = 0) and the body parts
under them are inset by 0.015 head (build_body.py): thick enough to print, thin enough to read as cloth.
"""
import numpy as np

from . import arm as A, leg as LG, torso as T
from .sdf import smooth_union


def vest(f, X, Y, z, arms, t=0.0, v_depth=0.24, v_half=0.19):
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
            # the armhole, seen from the side, an oval from the shoulder point down to the armpit (reference): the
            # vest covers the arm outside it (its front and back near the top, the shoulder's crown) and the inner
            # half from the armpit up; its rim a ribbed band 0.005 proud. A horizontal cut over the sleeve's top cap
            # read as a lid, not an armhole
            x0, z_sh, r_u = a["pts"][0][0], a["pts"][0][2], a["radii"][0]
            z_top = z_sh + 0.6 * r_u
            # its bottom 0.05 under the armpit's cut: ending on it left a thin ring of vest round the arm, red spikes
            z_eb = z_ap - 0.05
            zc, ah = (z_top + z_eb) / 2, (z_top - z_eb) / 2
            # an egg, 0.8 of the arm's radius wide at the shoulder, 1.25 at the armpit: as wide everywhere it left the
            # arm wider than the hole under it, a keyhole
            bw = r_u * (0.8 + 0.45 * float(np.clip((z_top - z) / (2 * ah), 0, 1)))
            q = np.sqrt(((X - x0) / bw) ** 2 + ((z - zc) / ah) ** 2)
            wrap = A.margin(a, X, Y, z, inset=-0.006)
            # the rib on the upper half of the rim only: down at the armpit it stood out as red spikes
            wrap = wrap + 0.005 * np.clip(1 - np.abs(q - 1.12) / 0.12, 0, 1) * float(z > zc)
            wrap = np.minimum(wrap, np.maximum(yc + 0.005 - sgn * Y, (q - 1) * 0.1))
            wrap = np.minimum(wrap, (z - z_ap) * 0.6)
            m = smooth_union(m, wrap, 0.03)
    zt = f.trunk["z_top"]
    if z > zt - v_depth:                                           # V neck in front
        # reference: a deep, wide V (0.19 head each side at the top, 0.24 deep) showing the shirt's front; at 0.13
        # wide the collar's wings covered it and no shirt showed
        half = v_half * (z - (zt - v_depth)) / v_depth
        # the V's ribbed band, 0.024 head wide and 0.011 proud (more than a voxel of the figure's grid) along its edge (reference): without it the shirt in the
        # V read as a triangle painted on the vest
        e = np.abs(Y) - half
        m = m + 0.011 * np.clip(1 - np.abs(e - 0.012) / 0.012, 0, 1) * (X > f.trunk["xc"])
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
