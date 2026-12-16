"""Ear modeller: the profile panel's ear outline, standing off the head to the face panel's ear width.

Outline: the ear's skin blob on the profile (signed distance g.ear_sd). The ear's root sits on the head's side
(the bridged width g.W, minus 0.03); its back edge stands out to `flare` x the face panel's ear width; the outer
face has a concha hollow away from the rim; the front third is filled to the head (the ear's root, the tragus).
"""
import numpy as np


def margin(g, X, Y, s, z, xs, flare=1.0, thick=0.045, concha=0.022):
    m = np.full(X.shape, -1.0)
    r = g.p_top + s * g.phh
    if r < g.eys.min() - 0.02 * g.phh or r > g.eys.max() + 0.02 * g.phh:
        return m
    cols = np.clip(np.round(g.pcol(xs)).astype(int), 0, g.ear_m.shape[1] - 1)
    rr_ = int(round(np.clip(r, 0, g.ear_m.shape[0] - 1)))
    sd = g.ear_sd[rr_, cols]
    if not (sd > -0.02).any():
        return m
    root = float(np.interp(s, g.S, g.W)) - 0.03
    tback = np.clip((g.ear_front - xs) / max(g.ear_front - g.ear_back, 1e-3), 0, 1)
    outer = root + 0.03 + (flare * g.ear_out - root - 0.03) * tback
    hollow = concha * np.clip((sd - 0.025) / 0.03, 0, 1) * np.clip(tback * 1.6, 0, 1)
    inner = np.maximum(root, outer - thick - 0.03 * (1 - tback))
    for sgn in (1, -1):
        yy = sgn * Y
        mm = np.minimum(sd[:, None], np.minimum(yy - (root - 0.02), (outer - hollow)[:, None] - yy))
        mm = np.minimum(mm, np.maximum(yy - inner[:, None], 0.35 - tback[:, None]))
        m = np.maximum(m, mm)
    return m
