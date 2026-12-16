"""Arm modeller: shoulder -> elbow -> wrist as a chain of round cones along the arm's centre line on the front panel.

Centre (y) and half-width per row (figure.arm_c / arm_w) from where the arm leaves the trunk down to the sleeve's
cuff plus 0.03 head (the wrist, under the cuff); sampled every 0.06 head, smoothed; the arm's depth centre is the
trunk's `xc` (arms hang at the sides). The shoulder joint starts inside the trunk (y pulled in by the radius, z at the
shoulder cap) so the arm grows out of it instead of touching it. Radius = half-width (the sleeve's: the clothes
modeller wears it, the arm itself is `inset` thinner).
"""
import numpy as np

from .sdf import chain
from .util import smooth1


def measure(f, side, xc, step=0.06):
    a = f.arms[side]
    rows = a["rows"]
    wrist = (a["cuff"] or rows.max()) + 0.03 * f.hh
    rows = rows[(rows <= wrist) & (rows > rows.min() + 0.04 * f.hh)]
    cy = smooth1(f.arm_c[rows, side], 3)
    rw = smooth1(f.arm_w[rows, side], 3)
    zs = f.z(rows)
    out_z = np.arange(zs.max(), zs.min() - 1e-6, -step)
    pts = [(xc, f.y(float(np.interp(-zz, -zs, cy))), zz) for zz in out_z]
    radii = [float(np.interp(-zz, -zs, rw)) / f.hh for zz in out_z]
    t = f.trunk
    sgn = 1 if pts[0][1] > 0 else -1
    sh = (xc, sgn * (t["w_top"] - 0.6 * radii[0]), t["z_top"] - 0.5 * t["cap"])
    return {"pts": [sh] + pts, "radii": [radii[0] * 1.05] + radii, "sleeve_end": float(f.z(a["cuff"])) if a["cuff"]
            else None}


def margin(a, X, Y, z, inset=0.0):
    pts, radii = a["pts"], a["radii"]
    zmax = max(p[2] for p in pts) + max(radii)
    zmin = min(p[2] for p in pts) - max(radii)
    if z > zmax or z < zmin:
        return np.full(X.shape, -1.0)
    return chain(X, Y, z, pts, [r - inset for r in radii], k=0.02)
