"""Collar modeller (clothes at the neck): the shirt collar and the top of the chest, from the cloth pixels of both
panels: width from the face panel's cloth, depth from the profile's cloth front to its back; open in front of the
neck above the collar's front row (the neck shows between the collar points)."""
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
    if g.p2f(s) < g.collar_f:
        nb_, nf_ = float(np.interp(s, g.S, g.nb)), float(np.interp(s, g.S, g.nf))
        m = np.minimum(m, np.maximum(np.abs(Y) - (g.neck_w + 0.015), (nb_ + nf_) / 2 - X))
    return m
