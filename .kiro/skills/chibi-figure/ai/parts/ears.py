"""Ear modeller: a modelled ear on the profile panel's ear outline, standing off the head to the face panel's width.

Outline: the ear's skin blob on the profile (signed distance g.ear_sd, head units, > 0 inside). In the ear's own
frame (u = how far back across the ear, 0 at its front edge, 1 at its back edge; sd = how far inside the outline):
- root: the front 40 % is joined to the head (inner face 0.03 inside the head's side), so the ear is attached and
  prints, and is flush there (the tragus area): no block in front of the ear;
- the back edge lifts off the head: inner face rises with u^1.3 so its outer face reaches `flare` x the face panel's
  ear width (the ear seen from the front); a gap stays between the ear's back and the head, as on a real ear;
- the outline is the blob rounded by its moment ellipse x 1.08 (the blob's front edge is a straight cut on the cheek);
- thickness 0.03 head, thinning to a quarter over the front 30 % (the tragus side blends into the cheek), a helix rim
  +0.016 along the outline (sd 0.012), an antihelix ridge +0.007 inside it (sd 0.034), a concha bowl -0.024 (sd >
  0.03, middle of the ear), never thinner than 0.01.
check(): the ears' occupancy against the panels: profile outline IoU, the front half-width against the face panel's
ear width, the ear's top and bottom against the face panel's ear rows (head units).
"""
import numpy as np

from .util import smoothstep


def _ellipse(g):
    """The ear outline's best ellipse (moments of the profile's ear blob), head units: centre (x, s), half-axes."""
    if not hasattr(g, "ear_ell"):
        ys, xs_ = np.nonzero(g.ear_m)
        x = (g.ear_col - xs_) / g.phh
        sv = (ys - g.p_top) / g.phh
        cx_, cs = x.mean(), sv.mean()
        cov = np.cov(np.stack([x - cx_, sv - cs]))
        ev, evec = np.linalg.eigh(cov)
        g.ear_ell = (cx_, cs, 2.0 * np.sqrt(ev), evec)
    return g.ear_ell


def _frame(g, s, xs):
    r = g.p_top + s * g.phh
    cols = np.clip(np.round(g.pcol(xs)).astype(int), 0, g.ear_m.shape[1] - 1)
    rr_ = int(round(np.clip(r, 0, g.ear_m.shape[0] - 1)))
    sd = g.ear_sd[rr_, cols]
    # the blob's front edge is the straight line where the ear detection stopped on the cheek: round the outline
    # with its ellipse (x 1.08), so the ear's front is a curve, not a vertical wall
    cx_, cs, ax, evec = _ellipse(g)
    d = np.stack([xs - cx_, np.full_like(xs, s - cs)])
    q = evec.T @ d
    rho = np.sqrt((q[0] / (1.08 * ax[0])) ** 2 + (q[1] / (1.08 * ax[1])) ** 2)
    sd = np.minimum(sd, (1 - rho) * float(ax.min()))
    u = np.clip((g.ear_front - xs) / max(g.ear_front - g.ear_back, 1e-3), 0, 1)
    return sd, u


def margin(g, X, Y, s, z, xs, flare=1.0, thick=0.03, rim=0.016, concha=0.024, antihelix=0.007):
    m = np.full(X.shape, -1.0)
    r = g.p_top + s * g.phh
    if r < g.eys.min() - 0.02 * g.phh or r > g.eys.max() + 0.02 * g.phh:
        return m
    sd, u = _frame(g, s, xs)
    if not (sd > -0.02).any():
        return m
    # the ear's root on the head's own width (g.Wsk under the side hair's edge: W there holds the side hair)
    y_head = float(np.interp(s, g.S, g.W if getattr(g, "Wsk", None) is None else g.Wsk)) * 0.97
    # the lobe hugs the head: the lift fades over the lowest quarter of the ear (a lobe standing off read as a fin)
    cx_, cs, ax, _ = _ellipse(g)
    lobe = 1 - 0.7 * smoothstep((s - cs - 0.4 * ax.max()) / (0.5 * ax.max()))
    lift = max(flare * g.ear_out - y_head - thick, 0.0) * u ** 1.3 * lobe
    root = 1 - smoothstep((u - 0.3) / 0.3)                       # 1 on the front 30-40 %, 0 behind 60 %
    # the back of the ear (the side facing the head): a convex cup bridged to the head over its middle, free only
    # near the back rim. A flat inner face at the full lift read as a plate standing on edge from behind
    bridge = smoothstep((u - 0.45) / 0.5) ** 1.5
    cup = 0.012 * np.sin(np.pi * np.clip(sd / 0.06, 0, 1)) * (1 - root)
    inner = (y_head - 0.03) * root + (y_head - 0.01 + lift * bridge - cup) * (1 - root)
    # the front quarter (tragus side) thins into the cheek: no wall standing 0.02 off the face in front of the ear
    th_ = thick * (0.25 + 0.75 * smoothstep(u / 0.3))
    bump = rim * np.exp(-((sd - 0.012) / 0.008) ** 2) * smoothstep((u - 0.15) / 0.2)
    ridge = antihelix * np.exp(-((sd - 0.034) / 0.008) ** 2) * smoothstep((u - 0.3) / 0.2)
    bowl = concha * smoothstep((sd - 0.02) / 0.03) * np.exp(-((u - 0.45) / 0.25) ** 2)
    outer = np.maximum(y_head - 0.01 + lift + th_ + bump + ridge - bowl, inner + 0.01)
    for sgn in (1, -1):
        yy = sgn * Y
        mm = np.minimum(sd[:, None], np.minimum(outer[:, None] - yy, yy - inner[:, None]))
        m = np.maximum(m, mm)
    return m


def check(g, G, occ):
    """Ear occupancy (both sides) against the panels."""
    side = occ[:, G.ys > 0, :].max(1) > 0.5                       # (x, z): the ear seen from the side
    if not side.any():
        return {"ear_profile_iou": 0.0}
    XX, ZZ = np.meshgrid(G.xs, G.zs, indexing="ij")
    cols = np.round(g.pcol(XX)).astype(int)
    rows = np.round(g.p_top + (1 - ZZ) * g.phh).astype(int)
    ok = (cols >= 0) & (cols < g.ear_m.shape[1]) & (rows >= 0) & (rows < g.ear_m.shape[0])
    ref = np.zeros_like(side)
    ref[ok] = g.ear_m[rows[ok], cols[ok]]
    iou = float((ref & side).sum() / max((ref | side).sum(), 1))
    ii, jj, kk = np.nonzero(occ > 0.5)
    half = float(np.abs(G.ys[jj]).max())
    z_top, z_bot = float(G.zs[kk].max()), float(G.zs[kk].min())
    return {"ear_profile_iou": round(iou, 3), "ear_front_half_width": round(half, 3),
            "panel_ear_half_width": round(float(g.ear_out), 3),
            "ear_top_z": round(z_top, 3), "panel_ear_top_z": round(1 - g.f2p(g.ear_top_f), 3),
            "ear_bottom_z": round(z_bot, 3), "panel_ear_bottom_z": round(1 - g.f2p(g.ear_bot_f), 3)}
