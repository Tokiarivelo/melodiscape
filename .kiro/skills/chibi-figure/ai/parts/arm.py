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


def upper_radius(f, side):
    """The upper arm's radius (head units): the 75th percentile of the arm's half-width over its upper half, the
    strip under the vest's strap excluded by the percentile."""
    rows = f.arms[side]["rows"]
    wrist = (f.arms[side]["cuff"] or rows.max())
    rows = rows[rows <= wrist]
    up = rows[: max(3, len(rows) // 2)]
    return float(np.nanpercentile(f.arm_w[up, side], 75)) / f.hh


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
    # the upper arm under the vest's strap: the panel shows only the strip outside the strap (0.01-0.03 head), and the
    # arm started as a thin stalk under the shoulder (a separation). Above the elbow the radius is at least the upper
    # arm's, the outer edge kept where the panel has it
    n_up = max(2, len(radii) // 2)
    # both arms alike (the panel shows one arm wider than the other where the strap covers them differently)
    r_u = float(np.nanmean([upper_radius(f, 0), upper_radius(f, 1)]))
    for i in range(n_up):
        if radii[i] < r_u:
            outer = abs(pts[i][1]) + radii[i]
            pts[i] = (pts[i][0], sgn * (outer - r_u), pts[i][2])
            radii[i] = r_u
    # the shoulder ball: the deltoid's round, just above the first arm point and drawn in toward the neck, so its top
    # meets the trunk's sloping shoulder (at 0.6 of the shoulder slope it stood above the shoulders as two knobs)
    z_sh = pts[0][2] + 0.25 * r_u
    sh = (xc, sgn * (abs(pts[0][1]) - 0.4 * r_u), z_sh)
    return {"pts": [sh] + pts, "radii": [r_u * 1.0] + radii, "sleeve_end": float(f.z(a["cuff"])) if a["cuff"]
            else None}


def margin(a, X, Y, z, inset=0.0):
    pts, radii = a["pts"], a["radii"]
    zmax = max(p[2] for p in pts) + max(radii)
    zmin = min(p[2] for p in pts) - max(radii)
    if z > zmax or z < zmin:
        return np.full(X.shape, -1.0)
    return chain(X, Y, z, pts, [r - inset for r in radii], k=0.02)
