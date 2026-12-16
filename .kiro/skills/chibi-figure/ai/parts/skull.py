"""Skull modeller: the head's skin surface (cranium, face, jaw) and the neck, as a margin field.

The outer head (`outer`) is fitted slice by slice to both panels: width from the face panel, depth from the profile,
a superellipse per slice whose centre moves from the ear (cranium) forward over the lower face; the profile's nose,
lips and chin come back as a ridge on the centre line (width g.ridge_sig, which mouth.py narrows to the lips); the
jaw's underside cuts the face from the jaw angle to the throat. Under the hair, the bald cranium is the outer head
inset by the hair's thickness (hair.split): the skull is built first, the hair is laid on it.
"""
import numpy as np

from .sheet import sample_rows


def outer(g, X, Y, s, z, n=2.4, skin=False):
    """Margin of the head surface over skin and hair (s <= 1), -1 elsewhere. skin: the head under the side hair, as
    narrow at the temples as the face panel's temple skin (hairline.temples) in front of the side hair, widening behind
    it over 0.2 head, and with the forehead's skin under the fringe (g.plane_skin): a cut in front of the side hair
    stood as a vertical flap beside the eyes."""
    m = np.full(X.shape, -1.0)
    if s > 1.0:
        return m
    w = float(np.interp(s, g.S, g.W))
    wx = w
    if skin and getattr(g, "temple_d", None) is not None:
        d = float(np.interp(s, g.S, g.temple_d))
        if d > 0.0:
            # narrower in front of the side hair's front edge (x forward), widening to the full width over 0.2 head
            # from 0.15 in front of it to 0.05 behind it
            t = np.clip((X - float(np.interp(s, g.S, g.temple_hx)) + 0.05) / 0.2, 0, 1)
            wx = w - d * t * t * (3 - 2 * t)
    b_ = float(sample_rows(g, np.nan_to_num(g.fb, nan=0.0), z))
    plane = g.plane_skin if (skin and getattr(g, "plane_skin", None) is not None) else g.plane
    p_ = float(sample_rows(g, np.nan_to_num(plane, nan=0.0), z))
    c_ = float(sample_rows(g, g.xc, z))
    rd = float(sample_rows(g, g.ridge, z))
    sig = float(sample_rows(g, g.ridge_sig, z))
    if w <= 0.01 or p_ <= b_:
        return m
    c_ = min(max(c_, b_ + 0.02), p_ - 0.02)
    # the slice as a superellipse radius r (r = 1 on the surface), front half deep to the profile's front plus the
    # ridge on the centre line, back half to the profile's back: the same surface as c + (front - c) x prof(|y| / w),
    # but a margin with a slope near 1 everywhere (the "front - x" form was almost vertical at the side of the head,
    # and the mesher cut it into terraces: rings above the ear)
    df = np.maximum((p_ - c_) + rd * np.exp(-(Y / sig) ** 2), 0.01)
    db = max(c_ - b_, 0.01)
    fwd = X >= c_
    dx = np.where(fwd, (X - c_) / df, (c_ - X) / db)
    r = ((np.abs(Y) / wx) ** n + dx ** n) ** (1 / n)
    m = (1 - r) * np.minimum(wx, np.where(fwd, df, db))
    if s > g.s_ja - 0.06:
        keep = X - g.jaw_x(s)                                   # the face, above the jaw's underside
        if s < g.s_nape + 0.12:                                 # the back of the head down to the nape
            # its underside slopes back over the last 0.12 head into the neck (a level cut at the nape stood as a
            # shelf over the neck); smooth max (0.04 head): a plain max left a square notch under the ear
            b = float(np.interp(s, g.S, (g.nb + g.nf) / 2)) - X - 3.0 * max(0.0, s - (g.s_nape - 0.04))
            h = np.clip(0.5 + 0.5 * (keep - b) / 0.04, 0, 1)
            keep = keep * h + b * (1 - h) + 0.04 * h * (1 - h)
        m = np.minimum(m, keep)
    return m


def neck(g, X, Y, s, z):
    """Margin of the neck: an elliptic cylinder from the throat to the nape skin."""
    if s <= g.s_ja - 0.05:
        return np.full(X.shape, -1.0)
    nb_, nf_ = float(np.interp(s, g.S, g.nb)), float(np.interp(s, g.S, g.nf))
    ncx, nd = (nb_ + nf_) / 2, max((nf_ - nb_) / 2, 0.02)
    rn = np.sqrt(((X - ncx) / nd) ** 2 + (Y / g.neck_w) ** 2)
    return (1 - rn) * min(nd, g.neck_w)
