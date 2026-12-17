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


def _reach(th):
    """How far the collar's wing reaches out from the neck, by azimuth `th` (0 = the face): 0.055 head at the back,
    0.10 at the sides, 0.13 over the front (broad wings lying on the shoulders, reference and photos of shirt collars
    under a vest), the point at the outer-front corner (+-60 degrees, 0.03 longer). Narrow wings round the neck read
    as straps, not a shirt collar."""
    th = np.abs(np.asarray(th, float))
    front = 1 / (1 + np.exp((th - 1.05) / 0.05))
    tip = 0.03 * np.clip(1 - np.abs(th - 1.0) / 0.12, 0, 1)
    return 0.055 + 0.045 * np.sin(th) ** 2 + 0.03 * front + tip


def open_half(f, z):
    """Half-width of the shirt's opening in front at height z: one line from the collar's top (the neck's width) down
    to the first button (0), cutting the collar's wings and the shirt's fronts alike. The wings' front edges run into
    the shirt's front edges: one garment (reference: the collar open, a V of skin down to the first button)."""
    o = f.collar_open
    return o["w_hi"] * float(np.clip((z - o["z_lo"]) / (o["z_hi"] - o["z_lo"]), 0, None))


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
    f.collar_open = {"z_hi": z_top, "w_hi": 1.3 * nw, "z_lo": f.trunk["z_top"] - 0.09, "xc": cx}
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
    # the collar's cross-section as a centre line in the (distance out, height) plane, swept round the neck, and a
    # cloth of constant thickness about it: the stand up against the neck, the fold (a half circle over its top),
    # the wing coming back down against the stand's outside (0.025 head) then out to its edge resting on the vest's
    # neckline. The fold reads as a rounded ridge with the slit under it. (A blended stand and wing hid the fold; a
    # wing as a height profile was paper-thin where it is upright and came out as a ring floating over the collar.)
    zs_top = z_top - 0.015 * np.clip(cos_t, 0, 1) ** 2
    h = 0.5 * thick                                                 # half the cloth's thickness
    slit = 0.003
    d_st, d_w = h, 2 * h + slit + h                                 # the stand's and the wing's centre lines
    r_f = (d_w - d_st) / 2
    z_bot = nk["z_c"] - 0.12
    zf = zs_top - r_f - h * 0.3                                     # the fold's centre, just under the stand's top
    dist = np.abs(d - d_st) + np.maximum(np.maximum(z - zf, z_bot - z), 0) * 4   # the stand (down to z_bot)
    rc = np.sqrt((d - (d_st + r_f)) ** 2 + (z - zf) ** 2)
    dist = np.minimum(dist, np.where(z >= zf, np.abs(rc - r_f), 1.0))            # the fold
    z1 = zf - 0.025
    seg_v = np.abs(d - d_w) + np.maximum(np.maximum(z - zf, z1 - z), 0)          # the wing down against the stand
    dist = np.minimum(dist, seg_v)
    # the wing out to its edge: a segment from (d_w, z1) to (reach, z_edge + h)
    ax, az_ = d_w, z1
    bx, bz = np.maximum(reach, d_w + 0.02), z_edge + h
    vx, vz = bx - ax, bz - az_
    tt = np.clip(((d - ax) * vx + (z - az_) * vz) / (vx ** 2 + vz ** 2), 0, 1)
    dist = np.minimum(dist, np.sqrt((d - ax - tt * vx) ** 2 + (z - az_ - tt * vz) ** 2))
    m = h - dist
    # the opening in front, the same line as the shirt's (`open_half`): the collar is open, no band closes round
    # the throat (a closed stand read as a turtleneck)
    # below the opening's tip the wings stay 0.045 head apart: their inner corners rest on the shirt's front, the
    # placket and buttons between them (joined there, they made one band across the chest)
    m = np.minimum(m, np.maximum(np.abs(Y) - max(open_half(f, z), 0.045), cx + 0.2 * nd - X))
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
