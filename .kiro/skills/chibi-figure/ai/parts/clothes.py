"""Clothes modeller: garments as shells worn over the body parts, each its own mesh and colour.

- vest (or shirt body): the trunk inflated by `t` from the shoulders to the hem, armholes cut around the arms, a V
  neck down to the vest's V on the front panel;
- sleeves: the arm chain at full radius from the shoulder to the cuff (the arm inside is inset), cuff rolled 1.3x;
- trousers: each leg at full radius from the hips to the ankle, plus the seat (the trunk under the hem);
- collar: the shirt's collar, one garment with the shirt and lying on the vest (`collar`): a stand round the neck, a
  fall folded from the stand's top down onto the vest's surface as a shell on it, points over the V; the head build's
  own collar (collar.py, a ring at the neck) floated above the vest, apart from the rest of the clothes.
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
            # the inner half from the armpit up, the outer half over the sleeve's top cap only (0.05 under the
            # arm's first point): the armhole runs from the shoulder point down to the armpit, as on the reference,
            # and the sleeve's round top no longer shows against the vest from the side
            z_cap = a["pts"][0][2] - 0.05
            wrap = A.margin(a, X, Y, z, inset=-0.006)
            wrap = np.minimum(wrap, np.maximum(yc + 0.005 - sgn * Y, (z - z_cap) * 0.6))
            wrap = np.minimum(wrap, (z - z_ap) * 0.6)
            m = smooth_union(m, wrap, 0.03)
    zt = f.trunk["z_top"]
    if z > zt - v_depth:                                           # V neck in front
        half = 0.13 * (z - (zt - v_depth)) / v_depth
        m = np.minimum(m, np.maximum(np.abs(Y) - half, f.trunk["xc"] - X))
    return m


def collar(f, X, Y, z, nk, thick=0.018, gap=0.006, stand=0.04, slope=2.0):
    """The shirt collar on the vest (reference: a wide collar lying flat on the vest's top, its points down over the
    V's upper edges, the shirt's front between them). `nk` is the head build's `collar_neck`: the neck ellipse (cx,
    nd, nw) and the collar's front row z_c. Stand: a band `thick` wide, `gap` off the neck, from inside the trunk
    up to z_c + `stand`. Fall: from the stand's top down outward (`slope`) until it meets the vest, then a shell
    `thick` on the vest's surface out to its reach: 0.07 head from the neck at the back, 0.10 at the sides, 0.13 at
    the front (the points). Front opening between the points widening downward."""
    m = np.full(X.shape, -1.0)
    z_top = nk["z_c"] + stand
    if z > z_top + 0.01 or z < nk["z_c"] - 0.22:
        return m
    cx, nd, nw = nk["cx"], nk["nd"], nk["nw"]
    rn = np.sqrt(((X - cx) / nd) ** 2 + (Y / nw) ** 2)
    d = (rn - 1) * min(nd, nw) - gap                                # out from the collar's inside
    mv = T.margin(f, X, Y, z)                                       # the vest's outer surface (> 0 inside)
    # a slice's margin is a horizontal distance: on the shoulders' near-flat top a shell `thick` wide across the
    # slice is far thinner than a voxel up and down, and the fall vanished there (the points stood as islands);
    # divided by the surface's slope it is the distance along the normal
    mv_lo = T.margin(f, X, Y, z - 0.006)
    gz = np.where((mv > -1) & (mv_lo > -1), (mv - mv_lo) / 0.006, 0.0)
    mv = mv / np.sqrt(1 + gz ** 2)
    st = np.minimum(np.minimum(d, thick - d), np.minimum(z_top - z, z - (nk["z_c"] - 0.12)))
    r = np.maximum(np.sqrt((X - cx) ** 2 + Y ** 2), 1e-6)
    cos_t = (X - cx) / r
    reach = 0.07 + 0.03 * (1 - cos_t ** 2) + 0.11 * np.clip(cos_t, 0, 1) ** 2
    mid = z_top - thick / 2 - slope * np.maximum(d, 0)
    plate = np.minimum(thick / 2 - np.abs(z - mid) / np.sqrt(1 + slope ** 2), 0.004 - mv)
    shell = np.minimum(mv + thick, 0.004 - mv)
    # the plate runs steeply (slope 2) down to the vest and stops at the reach: at slope 1.4 and the reach it hung over
    # a gap at the back; unbounded, it left the shoulders' slope and stood out as a cape
    plate = np.minimum(plate, np.minimum(reach + 0.01 - d, d + thick))
    shell = np.minimum(shell, np.minimum(reach - d, d + thick))
    fa = np.maximum(plate, shell)
    m = smooth_union(st, fa, 0.008)
    # the opening in front: closed at the stand's top (the top button), the points parting downward
    half = 0.008 + 0.3 * max(z_top - z, 0.0)          # at 0.55 it ate the points from inside: islands on the vest
    m = np.minimum(m, np.maximum(np.abs(Y) - half, cx + 0.3 * nd - X))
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
