"""Collar modeller (clothes at the neck): the shirt collar and the top of the chest, from the cloth pixels of both
panels: width from the face panel's cloth, depth from the profile's cloth front to its back; hugging the neck 0.006
head away and open in front in a V above the collar's front row (the neck shows between the collar points)."""
import numpy as np


def margin(g, X, Y, s, z):
    m = np.full(X.shape, -1.0)
    if s < g.t_start:
        return m
    tb, tf = float(np.interp(s, g.S, g.torso[:, 0])), float(np.interp(s, g.S, g.torso[:, 1]))
    tw = float(np.interp(s, g.S, g.CW))
    if tw <= 0.02 or tf <= tb + 0.02:
        return m
    tc, td = (tb + tf) / 2, (tf - tb) / 2
    u = np.clip(np.abs(Y) / tw, 0, 1)
    prof = (1 - u ** 2.6) ** (1 / 2.6)
    m = np.minimum(np.minimum(tc + td * prof - X, X - (tc - td * prof)), tw - np.abs(Y))
    # around the neck: the collar hugs it 0.006 head away (a slot as wide as the neck + 0.015 in front left dark gaps
    # beside the neck), and opens in front in a V from the collar's front row up (the neck shows between the points)
    nb_, nf_ = float(np.interp(s, g.S, g.nb)), float(np.interp(s, g.S, g.nf))
    ncx, nd = (nb_ + nf_) / 2, max((nf_ - nb_) / 2, 0.02)
    rn = np.sqrt(((X - ncx) / nd) ** 2 + (Y / g.neck_w) ** 2)
    m = np.minimum(m, (rn - 1) * min(nd, g.neck_w) - 0.006)
    s_c = float(g.f2p(g.collar_f))
    if s < s_c:
        vw = g.neck_w * 0.95 * min((s_c - s) / 0.08, 1.0)
        m = np.minimum(m, np.maximum(np.abs(Y) - vw, ncx - X))
    return m
