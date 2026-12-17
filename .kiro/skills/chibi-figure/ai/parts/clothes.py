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


def _reach(th):
    """How far the collar's fall reaches out from the neck, by azimuth `th` (0 = the face): 0.055 head at the back,
    0.085 at the sides, and the points, 0.17, at +-32 degrees from the front, the outline a triangle (wide at the
    roll, tapering to the tip): a narrow bump gave fingers, not collar points."""
    th = np.asarray(th, float)
    return 0.055 + 0.03 * np.sin(th) ** 2 + 0.085 * np.clip(1 - np.abs(np.abs(th) - 0.56) / 0.6, 0, 1) ** 1.5


def collar_prepare(f, nk, gap=0.006, stand=0.04, n=72):
    """Where the fall's edge lands, by azimuth: the vest's top surface at the reach (scanned down from the stand's top
    with the trunk's margin). Stored in `nk` (az, z_edge)."""
    cx, nd, nw = nk["cx"], nk["nd"], nk["nw"]
    th = np.linspace(-np.pi, np.pi, n, endpoint=False)
    c, s_ = np.cos(th), np.sin(th)
    k = min(nd, nw)
    r = 1 + (gap + _reach(th)) / k                       # the same ellipse norm as in `collar`
    px, py = cx + r * nd * c, r * nw * s_
    z_top = nk["z_c"] + stand
    ze = np.full(n, z_top - 0.15)
    found = np.zeros(n, bool)
    for zz in np.arange(z_top, z_top - 0.35, -0.004):
        inside = (T.margin(f, px, py, zz) >= 0) & ~found
        ze[inside] = zz
        found |= inside
    # smoothed round the neck (7 samples): a scan's steps made a notch at the back
    ze = np.convolve(np.concatenate([ze[-3:], ze, ze[:3]]), np.ones(7) / 7, mode="valid")
    nk["az"], nk["z_edge"] = th, ze
    return nk


def collar_box(nk, pad=0.03):
    """The collar's own grid box (x0, y0, x1, y1, z0, z1): on the figure's grid its 0.014 head plates were under two
    voxels thick and came out holed, as the fingers did."""
    rmax = float(_reach(np.linspace(-np.pi, np.pi, 73)).max()) + 0.03
    cx, nd, nw = nk["cx"], nk["nd"], nk["nw"]
    return (cx - nd - rmax - pad, -nw - rmax - pad, cx + nd + rmax + pad, nw + rmax + pad,
            float(nk["z_edge"].min()) - 0.05, nk["z_c"] + 0.06)


def collar(f, X, Y, z, nk, thick=0.016, gap=0.006, stand=0.04, wing_t=0.014):
    """The shirt collar (reference, a polo-like shirt collar under a knitted vest): a stand round the neck, and two
    wings rolling over at its top and falling outward as straight, thick plates down to the vest's neckline, where
    their edge rests; open wide in front (the neck and the shirt's buttoned front show between the wings).
    `nk` is the head build's `collar_neck` (neck ellipse cx, nd, nw and the collar row z_c) after
    `collar_prepare` (the vest's height under each wing's edge).
    The fall is a plate from the roll to the edge, solid down into the vest under it: a shell following the vest's
    surface lay flat like a printed patch, not a collar; a plate at one slope everywhere floated at the back or left
    the shoulders as a cape."""
    m = np.full(X.shape, -1.0)
    z_top = nk["z_c"] + stand
    if z > z_top + 0.01 or z < nk["z_c"] - 0.3:
        return m
    cx, nd, nw = nk["cx"], nk["nd"], nk["nw"]
    rn = np.sqrt(((X - cx) / nd) ** 2 + (Y / nw) ** 2)
    d = (rn - 1) * min(nd, nw) - gap                                # out from the collar's inside
    th = np.arctan2(Y, X - cx)
    cos_t = np.cos(th)
    reach = _reach(th)
    z_edge = np.interp(th, nk["az"], nk["z_edge"], period=2 * np.pi)
    # the stand: lower in front (the band dips to the top button)
    zs_top = z_top - 0.025 * np.clip(cos_t, 0, 1) ** 2
    st = np.minimum(np.minimum(d, thick - d), np.minimum(zs_top - z, z - (nk["z_c"] - 0.12)))
    # the fold: the fall starts over the stand's top (the roll) and comes back down against its outside, nearly
    # upright, then flares out to the edge resting on the vest (upper face z = top - drop * t^0.5; a straight plate
    # from the stand's top stuck out like a shelf, not folded like the reference's collar). The plate is `wing_t`
    # thick across: vertically wing_t x sqrt(1 + slope^2) with the local slope, or the steep part came out holed;
    # filled down to the vest only near the edge, where it rests
    t = np.clip(d / np.maximum(reach, 1e-3), 0, 1)
    drop = zs_top + 0.006 - (z_edge + wing_t)
    upper = zs_top + 0.006 - drop * np.sqrt(t)
    slope = np.minimum(drop * 0.5 / np.sqrt(np.maximum(t, 1e-3)) / np.maximum(reach, 1e-3), 8.0)
    nrm = np.sqrt(1 + slope ** 2)
    lower = upper - wing_t * nrm
    lower = np.where(t > 0.8, np.minimum(lower, z_edge - 0.03), lower)
    wing = np.minimum(np.minimum(upper - z, z - lower) / nrm, np.minimum(reach - d, d + thick))
    m = smooth_union(st, wing, 0.012)                               # the roll at the fold
    # the opening in front: the wings part from 0.35 of the neck's width at the stand's top, wider downward
    half = 0.35 * nw + 0.45 * max(zs_top.max() - z, 0.0)
    m = np.minimum(m, np.maximum(np.abs(Y) - half, cx + 0.2 * nd - X))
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
