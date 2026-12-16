"""Mouth modeller: lips as wide as the face panel draws them, a mouth line between them.

measure(g): the lips' half-width (red pixels around the face panel's mouth row) and the lip line row (the profile's
mouth row); narrows the skull's ridge (g.ridge_sig) over the lip rows so the profile's lips come forward only across
the lips' width. relief(): a groove along the lip line, as wide as the lips, deepest at the centre.
"""
import numpy as np

from .util import FA


def measure(g):
    mr = g.F["mouth"]
    rows = range(int(mr - 0.04 * g.fhh), int(mr + 0.04 * g.fhh))
    hw = []
    for r in rows:
        c = np.flatnonzero((g.fk[r] == FA.RED) & g.fm[r])
        c = c[np.abs(c - g.cx) < 0.25 * g.fhh]
        if len(c) > 2:
            hw.append(max(g.cx - c[0], c[-1] + 1 - g.cx) / g.fhh)
    lw = float(np.percentile(hw, 80)) if hw else 0.09
    s_m = g.ps(g.P["mouth"])
    # over the lip rows, faded in and out over 0.03 head (a hard band edge drew a line across the face)
    band = np.clip((0.07 - np.abs(g.S - s_m)) / 0.03, 0, 1)
    band = band * band * (3 - 2 * band)
    g.ridge_sig = g.ridge_sig + band * (np.minimum(g.ridge_sig, lw / 1.3) - g.ridge_sig)
    g.lips = {"half_width": lw, "line": s_m}
    return g.lips


def relief(g, X, Y, s, z, depth=0.004):
    lp = g.lips
    if abs(s - lp["line"]) > 0.03:
        return np.zeros(X.shape)
    gz = np.exp(-((s - lp["line"]) / 0.006) ** 2)
    gy = np.clip(1 - (np.abs(Y) / (0.9 * lp["half_width"])) ** 2, 0, 1)
    front = X > float(np.interp(s, g.S, g.xc))
    return -depth * gz * gy * front
