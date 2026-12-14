"""Anatomy helpers for the forge figurines (spec 18 phase 13): statue proportions instead of chibi blobs.

Blender is Z up, the figure faces -Y (three.js +z). Every helper adds closed surfaces to a `Builder` and paints them;
seeded only, so every build gives the same file. Proportions follow a collectible statue: about 6.5 heads tall.
"""

from __future__ import annotations

import math
from contextlib import contextmanager

import bmesh
from mathutils import Vector, noise

from build_models import Builder
from build_ocean import chain, ell

TAU = math.pi * 2


@contextmanager
def swaying(b: Builder, ref: float, span: float, origin=None, power: float = 1.0):
    """Marks everything built inside the block as loose cloth or hair that sways in the forge (spec 18).

    The weight of a vertex is 0 where it is pinned and 1 at the free end: `(ref - z) / span` for a hanging part (cape,
    hair, hem), or the distance to `origin` over `span` for a part that grows away from a root (a tail). It is stored
    per vertex (`_sway`, exported in the GLB) and read by the paint shader, which moves the vertex with the music.
    Coordinates are the ones of the build, before `collectible` warps them: call `apply_sway` just before it.
    """
    if b.bm.verts.layers.float.get("_sway") is None:
        b.bm.verts.layers.float.new("_sway")  # first: adding a layer later would invalidate the vertices recorded below
    before = set(b.bm.verts)
    yield
    groups = b.__dict__.setdefault("sway_groups", [])
    groups.append(([v for v in b.bm.verts if v not in before], ref, span, origin, power))


def apply_sway(b: Builder) -> None:
    """Writes the `_sway` vertex weights of every `swaying` block into the mesh (before `collectible` and `finish`)."""
    layer = b.bm.verts.layers.float.get("_sway")
    if layer is None:
        return
    for verts, ref, span, origin, power in b.__dict__.get("sway_groups", []):
        for v in verts:
            if not v.is_valid:
                continue
            d = (Vector(origin) - v.co).length if origin is not None else ref - v.co.z
            w = min(1.0, max(0.0, d / span)) ** power
            v[layer] = max(v[layer], w)


def vloft(b: Builder, stations, color, seg=20, amp=0.0, seed=0.0, power=2.0):
    """Vertical body through `stations` = (z, half-width x, half-depth y, centre x, centre y), bottom to top.

    A station with zero radii closes the surface at a point. `power` > 2 squares the section (armour, cabinets).
    `color` is a colour or a function `(point, normal) -> colour`; `amp` adds seeded noise along the normal (cloth).
    """
    rings = []
    for z, rx, ry, cx, cy in stations:
        if rx <= 0 and ry <= 0:
            rings.append([b.bm.verts.new((cx, cy, z))])
            continue
        ring = []
        for k in range(seg):
            a = TAU * k / seg
            c, s = math.cos(a), math.sin(a)
            e = 2.0 / power
            x = cx + rx * math.copysign(abs(c) ** e, c)
            y = cy + ry * math.copysign(abs(s) ** e, s)
            v = Vector((x, y, z))
            if amp:
                v += Vector((c, s, 0)) * noise.noise(v * 9.0 + Vector((seed, seed, seed))) * amp
            ring.append(b.bm.verts.new(v))
        rings.append(ring)
    faces = []
    for i in range(len(rings) - 1):
        lo, hi = rings[i], rings[i + 1]
        for k in range(seg):
            quad = [lo[k % len(lo)], lo[(k + 1) % len(lo)], hi[(k + 1) % len(hi)], hi[k % len(hi)]]
            uniq = list(dict.fromkeys(quad))
            if len(uniq) >= 3:
                faces.append(b.bm.faces.new(uniq))
    for ring in (rings[0], rings[-1]):
        if len(ring) > 2:
            faces.append(b.bm.faces.new(ring))
    bmesh.ops.recalc_face_normals(b.bm, faces=faces)
    for f in faces:
        b._paint([f], color(f.calc_center_median(), f.normal) if callable(color) else color)
    return faces


def limb(b: Builder, pts, radii, color, seg=14):
    """A limb through `pts` with its own radius at each point (thigh, knee, calf...), joints rounded."""
    for i in range(len(pts) - 1):
        b.cylinder(pts[i], pts[i + 1], radii[i], radii[i + 1], color, seg=seg, cap=False)
    for p, r in zip(pts, radii):
        ell(b, p, (r, r, r), color, seg=seg, rings=max(6, seg // 2))


def hand(b: Builder, wrist, forward, up, side, color, knuckle=None, scale=1.0, curl=0.9, seg=8):
    """A hand from `wrist`: palm along `forward`, back of the hand toward `up`, thumb toward `side` (unit vectors).

    Four fingers of three phalanges curled by `curl` (0 open, 1 fist) and a thumb; `knuckle` paints the knuckle plates
    of a gauntlet. About 0.07 long at scale 1.
    """
    f = Vector(forward).normalized()
    u = Vector(up).normalized()
    s = Vector(side).normalized()
    w = Vector(wrist)
    palm_c = w + f * 0.028 * scale
    ell(b, palm_c, (0.026 * scale, 0.026 * scale, 0.026 * scale), color, seg=10, rings=6)
    ell(b, palm_c + f * 0.004 * scale, (0.022 * scale,) * 3, color, seg=10, rings=6)
    for i in range(4):
        t = (i - 1.5) / 1.5
        base = palm_c + f * 0.022 * scale + s * (-t) * 0.016 * scale
        pts = [base]
        d = f.copy()
        lengths = (0.018, 0.013, 0.011)
        for k, ln in enumerate(lengths):
            ang = curl * (0.6 + 0.35 * k)
            d = (f * math.cos(ang * (k + 1) / 1.2) - u * math.sin(ang * (k + 1) / 1.2)).normalized()
            pts.append(pts[-1] + d * ln * scale * (1.0 - 0.12 * abs(t)))
        chain(b, pts, 0.0075 * scale, 0.006 * scale, color, seg=seg)
        if knuckle is not None:
            ell(b, base + u * 0.006 * scale, (0.008 * scale, 0.008 * scale, 0.005 * scale), knuckle, seg=8, rings=4)
    tb = palm_c + s * 0.02 * scale - f * 0.004 * scale
    chain(b, [tb, tb + s * 0.012 * scale + f * 0.012 * scale, tb + s * 0.01 * scale + f * 0.026 * scale - u * 0.006 * scale], 0.008 * scale, 0.0065 * scale, color, seg=seg)


def pleats(b: Builder, top, bottom, count, r_top, r_bottom, color, seed=0.0, seg=10):
    """Cloth falling in `count` folds: tubes from the arc `top` (list of points) to the arc `bottom`, widening downward.

    Neighbouring folds overlap, so the cloth reads as one heavy fabric with deep shadowed valleys.
    """
    for i in range(count):
        t = i / max(1, count - 1)
        a = _along(top, t)
        z = _along(bottom, t)
        mid = (a + z) / 2 + Vector((0, 0, 0)) + Vector((math.sin(seed + i * 1.7) * 0.01, math.cos(seed + i) * 0.008, 0))
        r0 = r_top * (0.85 + 0.3 * abs(math.sin(seed * 3 + i * 2.1)))
        r1 = r_bottom * (0.8 + 0.4 * abs(math.cos(seed * 2 + i * 1.3)))
        chain(b, [a, mid, z], r0, r1, color, seg=seg)


def _along(points, t):
    """Point at `t` (0..1) along a polyline."""
    pts = [Vector(p) for p in points]
    if len(pts) == 1:
        return pts[0]
    x = t * (len(pts) - 1)
    i = min(int(x), len(pts) - 2)
    return pts[i].lerp(pts[i + 1], x - i)


def plate(b: Builder, centre, radii, color, rot=(0.0, 0.0, 0.0), seg=16):
    """A curved armour plate: a flattened ellipsoid shell, rim slightly lighter (polished edge)."""
    ell(b, centre, radii, color, rot=rot, seg=seg, rings=8)


def collectible(b: Builder, neck: float, head_scale: float = 2.2, body_top: float = 0.58, body_xy: float = 1.22,
                band: float = 0.035, head_y: float = 0.0) -> None:
    """Turns a statue-proportioned figure into a premium collectible (big expressive head, short stocky body).

    Below `neck` the body is squashed to `body_top` high and widened by `body_xy`; above it the head (with its hood,
    hair, ears) is scaled by `head_scale` about the neck; the two blend smoothly over `band` so collars, scarves and
    mantles stay joined. Works on every vertex of the builder before `finish`, so seams and parts move together.
    """
    k = body_top / neck

    def body(v):
        return Vector((v.x * body_xy, v.y * body_xy, v.z * k))

    def head(v):
        return Vector((v.x * head_scale, (v.y - head_y) * head_scale + head_y * body_xy, body_top + (v.z - neck) * head_scale))

    for v in b.bm.verts:
        z = v.co.z
        if z <= neck - band:
            v.co = body(v.co)
        elif z >= neck:
            v.co = head(v.co)
        else:
            t = (z - (neck - band)) / band
            t = t * t * (3 - 2 * t)
            v.co = body(v.co).lerp(head(v.co), t)
