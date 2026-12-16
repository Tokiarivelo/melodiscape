"""Leg modeller: hip -> knee -> ankle as round cones along each leg's centre line on the front panel.

Centre and half-width per row (figure.leg_c / leg_w) from the crotch to the ankle (the narrowest leg row above the
shoes), every 0.06 head, smoothed; the hip joint starts inside the trunk 0.1 head above the crotch. Depth: round
(the front width), centre = the trunk's xc. Radius = the trousers' (clothes.py wears them), the leg is `inset` thinner.
"""
import numpy as np

from .sdf import chain
from .util import smooth1


def measure(f, side, xc, step=0.06):
    rows = np.flatnonzero(np.isfinite(f.leg_c[:, side]))
    rows = rows[rows <= f.ankle]
    cy = smooth1(f.leg_c[rows, side], 4)
    rw = smooth1(f.leg_w[rows, side], 4)
    zs = f.z(rows)
    out_z = np.arange(zs.max(), zs.min() - 1e-6, -step)
    pts = [(xc, f.y(float(np.interp(-zz, -zs, cy))), zz) for zz in out_z]
    radii = [float(np.interp(-zz, -zs, rw)) / f.hh for zz in out_z]
    hip = (xc, pts[0][1] * 0.9, pts[0][2] + 0.1)
    return {"pts": [hip] + pts, "radii": [radii[0]] + radii, "ankle": float(f.z(f.ankle))}


def margin(lg, X, Y, z, inset=0.0):
    pts, radii = lg["pts"], lg["radii"]
    if z > pts[0][2] + radii[0] or z < pts[-1][2] - radii[-1]:
        return np.full(X.shape, -1.0)
    return chain(X, Y, z, pts, [r - inset for r in radii], k=0.03)
