"""Helpers shared by the older builders (villages, adverts, forge): raw-hex colours, ellipsoids, tapered chains, lofted bodies.

The sea life this file once made is now at real size with the realism kits: `build_sea.py`, `build_reef.py` (task 2.93).
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_models import Builder, bmesh, noise  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

PI = math.pi


def lin(hex_color: str, gain: float = 1.0) -> tuple[float, float, float, float]:
    """`#rrggbb` as the raw value of the byte-colour layer. Blender stores that layer as sRGB bytes and the glTF
    exporter linearises it, so the file ends up with exactly the colour written here (no extra darkening)."""
    h = hex_color.lstrip("#")
    return (*(min(1.0, int(h[i : i + 2], 16) / 255 * gain) for i in (0, 2, 4)), 1.0)


def clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def mix(a, b, t: float):
    t = clamp01(t)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3)) + (1.0,)


def ell(b: Builder, c, r, color, rot=(0.0, 0.0, 0.0), seg=9, rings=6, amp=0.0, seed=0.0):
    """Ellipsoid centred on `c`, radii `r` (x, y, z), turned by the Euler angles `rot`; optional seeded noise."""
    m = Matrix.Translation(c) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*r, 1.0))
    verts = b._add(bmesh.ops.create_uvsphere, m, color, u_segments=seg, v_segments=rings, radius=1.0)
    if amp:
        for v in verts:
            n = noise.noise(v.co * 1.7 + Vector((seed, seed * 0.7, seed * 1.3)))
            v.co += (v.co - Vector(c)).normalized() * n * amp * max(r)
    return verts


def chain(b: Builder, pts, r0: float, r1: float, color, seg=6, tip=None):
    """A tapered tube through `pts` (radius r0 at the first point, r1 at the last)."""
    n = len(pts) - 1
    for i in range(n):
        ra = r0 + (r1 - r0) * i / n
        rb = r0 + (r1 - r0) * (i + 1) / n
        col = color(i / max(1, n - 1)) if callable(color) else color
        b.cylinder(pts[i], pts[i + 1], ra, rb, col, seg=seg, cap=(i == n - 1))
        if i < n - 1:
            ell(b, pts[i + 1], (rb, rb, rb), col, seg=seg, rings=4)
    if tip is not None:
        ell(b, pts[-1], (r1 * 1.3,) * 3, tip, seg=seg, rings=4)


def loft(b: Builder, stations, color_fn, seg=12, amp=0.0):
    """Body through `stations` = (x, half-height, half-width, centre y, centre z) along +X; closed at zero radii."""
    rings = []
    for x, ry, rz, cy, cz in stations:
        if ry <= 0 and rz <= 0:
            rings.append([b.bm.verts.new((x, cy, cz))])
        else:
            rings.append([b.bm.verts.new((x, cy + rz * math.sin(2 * PI * k / seg), cz + ry * math.cos(2 * PI * k / seg))) for k in range(seg)])
    faces = []
    for i in range(len(rings) - 1):
        for k in range(seg):
            quad = [rings[i][k % len(rings[i])], rings[i][(k + 1) % len(rings[i])], rings[i + 1][(k + 1) % len(rings[i + 1])], rings[i + 1][k % len(rings[i + 1])]]
            uniq = list(dict.fromkeys(quad))
            if len(uniq) >= 3:
                faces.append(b.bm.faces.new(uniq))
    bmesh.ops.recalc_face_normals(b.bm, faces=faces)
    for f in faces:
        centre = f.calc_center_median()
        b._paint([f], color_fn(centre, f.normal))
    return faces


def countershade(back, belly, split=0.0, soft=0.55):
    """Colour by the face normal: dark back, pale belly, a soft transition on the flanks."""

    def fn(_p, n):
        return mix(back, belly, (-n.z - split) / soft + 0.5)

    return fn
