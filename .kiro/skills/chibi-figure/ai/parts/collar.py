"""Collar modeller (clothes at the neck): a shirt collar as a garment, not a block, round the neck's ellipse at the
collar's front row (the face panel's collar row on the profile's rows):

- the stand: a band 0.018 head thick standing 0.006 head off the neck, from `s_top` down into the vest's neckline;
- the fall: folded down from the stand's top and out at 56 degrees (slope 1.5; at 42 it stood off as a disc), 0.018
  head thick, reaching 0.05 head from the neck at the back and 0.09 at the front (the collar points);
- open in front in a V above the collar's front row (the neck shows between the points), no wider than the face
  panel's cloth.

The former collar (the cloth's width and the profile's depth, cut 0.06 round the neck) stood round the neck as a box
with a flat top and straight sides, its back painted with the vest's knit. The body build makes the vest and the
shoulders; the collar only lies on them.
"""
import numpy as np


def _neck(g, s):
    nb_, nf_ = float(np.interp(s, g.S, g.nb)), float(np.interp(s, g.S, g.nf))
    return (nb_ + nf_) / 2, max((nf_ - nb_) / 2, 0.02)


def margin(g, X, Y, s, z, stand=0.05, thick=0.018, gap=0.006, slope=1.5):
    m = np.full(X.shape, -1.0)
    if s < g.t_start:
        return m
    s_c = float(g.f2p(g.collar_f))
    s_top = s_c - stand + 0.01                      # the stand's top, just above the collar's front row
    s_bot = s_c + 0.13
    if s < s_top - 0.01 or s > s_bot:
        return m
    ncx, nd = _neck(g, s_c)                          # one ellipse: the neck where the collar sits
    rn = np.sqrt(((X - ncx) / nd) ** 2 + (Y / g.neck_w) ** 2)
    d = (rn - 1) * min(nd, g.neck_w) - gap            # distance out from the collar's inside
    # the stand: upright against the neck, down into the vest's neckline (stopped at its top, the fall floated as a
    # disc over a bare ring of neck)
    st = np.minimum(np.minimum(d, thick - d), np.minimum(s - s_top, s_bot - s))
    # the fall: a plate whose middle descends from the stand's top outward, longer in front (the points)
    cos_t = (X - ncx) / np.maximum(np.sqrt((X - ncx) ** 2 + Y ** 2), 1e-6)
    reach = 0.05 + 0.04 * np.clip(cos_t, 0, 1)
    mid = s_top + thick / 2 + slope * np.maximum(d, 0)
    fa = np.minimum(np.minimum(thick / 2 - np.abs(s - mid) / np.sqrt(1 + slope ** 2), reach - d), d + thick)
    m = np.maximum(st, fa)
    tw = float(np.interp(min(s, s_bot), g.S, g.CW))
    if tw > 0.02:
        m = np.minimum(m, tw - np.abs(Y))
    if s < s_c + 0.06:                                # the V in front, between the points
        vw = g.neck_w * 0.95 * float(np.clip((s_c + 0.06 - s) / 0.1, 0.25, 1.0))
        m = np.minimum(m, np.maximum(np.abs(Y) - vw, ncx - X))
    return m
