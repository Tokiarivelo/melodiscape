"""How far the outline of each level is from the full model's: what the eye of a player reads first."""
import numpy as np
from scipy.ndimage import distance_transform_edt

from . import body, rays

ROUND = [view for view in body.VIEWS if view[1] == 8]                                   # eight angles at the height of the eyes


def shadow(v, f, centre):
    return rays.depths(body.eyes(v, centre, ROUND), f, body.SIZE, 0.02) > -1e8


def gap(a, b):
    """The furthest a point of one outline is from the other, in pixels."""
    off = a ^ b
    if not off.any():
        return 0.0
    y, x = (np.flatnonzero((a | b).any(k)) for k in (1, 0))
    box = np.s_[max(0, y[0] - 1):y[-1] + 2, max(0, x[0] - 1):x[-1] + 2]
    a, b, off = a[box], b[box], off[box]
    return float(max(distance_transform_edt(~a)[off & b].max(initial=0), distance_transform_edt(~b)[off & a].max(initial=0)))


def outlines(full, light, levels, times=1):
    """For each level: (mean overlap 0-1, smallest overlap, where, largest gap in shares of the height). As modelled, then `times` moments of every clip, from eight angles, without the plinth."""
    plinth = np.isin(full.part, [i for i, n in enumerate(full.names) if n.startswith("plinth")])
    ours = full.f[~plinth]
    got = [[] for _ in levels]
    height = np.ptp(full.v[ours.ravel(), 1])
    for clip, t in body.moments(full.player, times):
        v, w = body.posed(full, clip, t), body.posed(light, clip, t)
        centre = v[np.unique(ours)].mean(0)
        a = shadow(v, ours, centre)
        for rows, f in zip(got, levels):
            b = shadow(w, f, centre)
            for k in range(len(ROUND)):
                rows.append(((a[k] & b[k]).sum() / max(1, (a[k] | b[k]).sum()), "%s %.1f s, %d deg" % (clip or "as modelled", t, ROUND[k][0]), gap(a[k], b[k]) * body.SPAN / body.SIZE / height))
    return [(float(np.mean([r[0] for r in rows])), *min(rows)[:2], float(max(r[2] for r in rows))) for rows in got]
