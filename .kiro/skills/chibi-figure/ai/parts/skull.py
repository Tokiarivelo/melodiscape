"""Skull modeller: the head's skin surface (cranium, face, jaw) and the neck, as a margin field.

The outer head (`outer`) is fitted slice by slice to both panels: width from the face panel, depth from the profile,
a superellipse per slice whose centre moves from the ear (cranium) forward over the lower face; the profile's nose,
lips and chin come back as a ridge on the centre line (width g.ridge_sig, which mouth.py narrows to the lips); the
jaw's underside cuts the face from the jaw angle to the throat. Under the hair, the bald cranium is the outer head
inset by the hair's thickness (hair.split): the skull is built first, the hair is laid on it.
"""
import numpy as np

from .sheet import sample_rows


def outer(g, X, Y, s, z, n=2.4):
    """Margin of the head surface over skin and hair (s <= 1), -1 elsewhere."""
    m = np.full(X.shape, -1.0)
    if s > 1.0:
        return m
    w = float(np.interp(s, g.S, g.W))
    b_ = float(sample_rows(g, np.nan_to_num(g.fb, nan=0.0), z))
    p_ = float(sample_rows(g, np.nan_to_num(g.plane, nan=0.0), z))
    c_ = float(sample_rows(g, g.xc, z))
    rd = float(sample_rows(g, g.ridge, z))
    sig = float(sample_rows(g, g.ridge_sig, z))
    if w <= 0.01 or p_ <= b_:
        return m
    c_ = min(max(c_, b_ + 0.02), p_ - 0.02)
    u = np.clip(np.abs(Y) / w, 0, 1)
    prof = (1 - u ** n) ** (1 / n)
    front = c_ + (p_ - c_) * prof + rd * np.exp(-(Y / sig) ** 2) * prof
    back = c_ - (c_ - b_) * prof
    m = np.minimum(np.minimum(front - X, X - back), w - np.abs(Y))
    if getattr(g, "temple_d", None) is not None:
        d = float(np.interp(s, g.S, g.temple_d))
        if d > 0.002:
            # in front of the profile's side hairline the head's side is temple skin, as narrow as the face panel's
            # skin there; the full width (the side hair) only behind it, over 0.08 head (hairline.temples)
            t = np.clip((X - float(np.interp(s, g.S, g.temple_hx))) / 0.08 + 0.5, 0, 1)
            m = np.minimum(m, w - d * t * t * (3 - 2 * t) - np.abs(Y))
    if s > g.s_ja - 0.06:
        keep = X - g.jaw_x(s)                                   # the face, above the jaw's underside
        if s < g.s_nape:                                        # the back of the head down to the nape
            keep = np.maximum(keep, float(np.interp(s, g.S, (g.nb + g.nf) / 2)) - X)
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
