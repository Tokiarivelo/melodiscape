"""Signed margins (> 0 inside, head units) of the shapes the body modellers are made of, on one horizontal slice.

Every function takes the slice grid X (depth, face +X), Y (the figure's left +Y) and the slice height z, and returns a
margin array: parts combine with np.maximum (union), smooth_union (a fillet of radius k), np.minimum (intersection).
"""
import numpy as np


def smooth_union(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return a * h + b * (1 - h) + k * h * (1 - h)


def round_cone(X, Y, z, p0, p1, r0, r1):
    """A capsule from p0 to p1 whose radius goes from r0 to r1 (a limb segment)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L2 = float(d @ d) or 1e-9
    t = ((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (z - p0[2]) * d[2]) / L2
    t = np.clip(t, 0, 1)
    dist = np.sqrt((X - p0[0] - t * d[0]) ** 2 + (Y - p0[1] - t * d[1]) ** 2 + (z - p0[2] - t * d[2]) ** 2)
    return (r0 + (r1 - r0) * t) - dist


def chain(X, Y, z, pts, radii, k=0.01):
    """Round cones through a list of points (a limb or a finger), smoothly united at the joints."""
    m = None
    for i in range(len(pts) - 1):
        mi = round_cone(X, Y, z, pts[i], pts[i + 1], radii[i], radii[i + 1])
        m = mi if m is None else smooth_union(m, mi, k)
    return m


def ellipsoid(X, Y, z, c, r, n=2.0):
    """A superellipsoid (n = 2: an ellipsoid; larger: boxier) with centre c and radii r."""
    q = (np.abs((X - c[0]) / r[0]) ** n + np.abs((Y - c[1]) / r[1]) ** n + abs((z - c[2]) / r[2]) ** n) ** (1 / n)
    return (1 - q) * min(r)


def rounded_box(X, Y, z, c, half, rad):
    qx = np.abs(X - c[0]) - (half[0] - rad)
    qy = np.abs(Y - c[1]) - (half[1] - rad)
    qz = abs(z - c[2]) - (half[2] - rad)
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + max(qz, 0) ** 2)
    ins = np.minimum(np.maximum(np.maximum(qx, qy), qz), 0)
    return rad - (out + ins)


def slab(z, z0, z1):
    """Inside between the heights z0 < z1."""
    return min(z - z0, z1 - z)
