"""Stylised collectible faces for the forge figurines (spec 18): a smooth head, big readable eyes, a small nose, a
mouth that smiles or frowns, brows that give the attitude. Original designs only: a face is a few numbers
(`FaceStyle`), never a likeness of a real or fictional person.

The head is ONE dense skin surface, like a finished toy: features (eye sockets, brow ridge, nose, cheeks, lips, chin)
are smooth bumps and dents added to it, and brows, lips, blush, lash lines and nostrils are painted on it with soft
vertex colours. Only the eyeballs are separate (they sit in the sockets). No lumps stuck on a ball.

`toy_face(b, centre, w, style, F)` builds in the figurine's pre-warp coordinates (see `collectible`). `w` is the half
width of the head in metres; the head is about 2.5 w tall. `F` is the front direction on y (-1: toward the camera).
Everything is built from the head, so a hood, helmet or hair is placed by the caller around `w`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from build_models import Builder, shade
from build_ocean import chain, ell, lin
from forge_anatomy import vloft


@dataclass(frozen=True)
class FaceStyle:
    """What makes one face different from another. All numbers are unitless ratios of the head half width."""

    skin: tuple[float, float, float, float]
    iris: tuple[float, float, float, float]
    brow: tuple[float, float, float, float]
    lips: tuple[float, float, float, float]
    lash: tuple[float, float, float, float] = lin("#2a1c18")
    blush: tuple[float, float, float, float] | None = None
    smile: float = 0.3  # -1 frown, 0 flat, 1 wide grin
    open_mouth: float = 0.0  # 0 closed, 1 open (teeth shown)
    brow_tilt: float = 0.0  # -1 angry (inner ends down), 0 neutral, 1 worried / hopeful (inner ends up)
    brow_height: float = 0.0  # raised brows (+) or lowered (-)
    eye_size: float = 1.0
    eye_gap: float = 0.0  # + eyes further apart
    lid: float = 0.35  # how far the upper lid covers the eye (0 wide open, 0.6 sleepy or stern)
    nose: float = 1.0
    jaw: float = 1.0  # 1 soft, > 1 strong square jaw
    brow_ridge: float = 0.0
    beard: tuple[float, float, float, float] | None = None  # colour of a beard sculpted and painted on the jaw
    freckles: float = 0.0  # 0 none, 1 clear dots across the cheeks  # 0 none, 1 heavy brow shelf


def head_stations(j: float) -> list[tuple[float, float, float, float]]:
    """(z in w, half width, half depth, forward shift) of the head loft, bottom to top; `j` widens the jaw."""
    return [
        (-1.16, 0.0, 0.0, 0.0),
        (-1.12, 0.2 * j, 0.22, 0.34),
        (-0.98, 0.46 * j, 0.46, 0.26),
        (-0.72, 0.74 * j ** 0.6, 0.70, 0.14),
        (-0.36, 0.95, 0.89, 0.05),
        (-0.12, 0.99, 0.95, 0.02),
        (0.15, 1.0, 0.99, 0.0),
        (0.45, 1.0, 1.0, 0.0),
        (0.85, 0.88, 0.93, 0.0),
        (1.1, 0.62, 0.7, 0.0),
        (1.23, 0.3, 0.36, 0.0),
        (1.28, 0.0, 0.0, 0.0),
    ]


def front_at(z: float, j: float = 1.0) -> float:
    """Forward distance (in head half widths from the head centre) of the head's front surface on the centre line at
    height `z` (in w). Everything stuck on the face (lips, nose, chin) is placed from it, so nothing floats."""
    st = head_stations(j)
    for (z0, _, d0, f0), (z1, _, d1, f1) in zip(st, st[1:]):
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0) if z1 > z0 else 0.0
            return (d0 + f0) + ((d1 + f1) - (d0 + f0)) * t
    return 0.0



SEG_AROUND = 104
SEG_RINGS = 72
POWER = 2.15


def _smooth(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _g(x: float, z: float, x0: float, z0: float, sx: float, sz: float) -> float:
    """Gaussian bump in the face plane (units of the head half width)."""
    return math.exp(-(((x - x0) / sx) ** 2) - (((z - z0) / sz) ** 2))


def _seg_dist(px: float, pz: float, a: tuple[float, float], b_: tuple[float, float]) -> tuple[float, float]:
    """Distance from a point to a segment and the position along it (0-1)."""
    dx, dz = b_[0] - a[0], b_[1] - a[1]
    n = dx * dx + dz * dz
    t = 0.0 if n == 0 else min(1.0, max(0.0, ((px - a[0]) * dx + (pz - a[1]) * dz) / n))
    return math.hypot(px - (a[0] + t * dx), pz - (a[1] + t * dz)), t


def _rings(style: FaceStyle) -> list[tuple[float, float, float, float]]:
    """Catmull-Rom resampling of the head stations: SEG_RINGS rings from the chin to the crown."""
    st = head_stations(style.jaw)
    out = []
    for k in range(SEG_RINGS + 1):
        t0 = k / SEG_RINGS
        # Rings are denser where the face is (z about -0.2): slope 1 - a cos(2 pi (t - 0.4)), still 0 -> 1.
        f = t0 - 0.55 * (math.sin(2 * math.pi * (t0 - 0.4)) - math.sin(-2 * math.pi * 0.4)) / (2 * math.pi)
        z = st[0][0] + (st[-1][0] - st[0][0]) * f
        i = 0
        while i < len(st) - 2 and z > st[i + 1][0]:
            i += 1
        t = (z - st[i][0]) / (st[i + 1][0] - st[i][0])
        p0, p1, p2, p3 = st[max(i - 1, 0)], st[i], st[i + 1], st[min(i + 2, len(st) - 1)]
        h = p2[0] - p1[0]
        vals = []
        for c in (1, 2, 3):
            m1 = (p2[c] - p0[c]) / max(p2[0] - p0[0], 1e-6) * h  # tangents from the real z spacing
            m2 = (p3[c] - p1[c]) / max(p3[0] - p1[0], 1e-6) * h
            t2, t3 = t * t, t * t * t
            v = (2 * t3 - 3 * t2 + 1) * p1[c] + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * p2[c] + (t3 - t2) * m2
            vals.append(max(0.0, v))
        out.append((z, *vals))
    return out


def face_fields(style: FaceStyle, X: float, Z: float) -> tuple[float, dict[str, float]]:
    """Displacement (in w, along the surface normal) and paint weights of the face features at the face-plane point
    `(X, Z)`: X across (units of w), Z up from the head centre."""
    sm, n, eg, es = style.smile, style.nose, style.eye_gap, style.eye_size
    ax = abs(X)
    d = 0.0
    ex = 0.42 + 0.06 * eg
    ez = -0.06
    d += -0.05 * es * _g(ax, Z, ex, ez, 0.3, 0.27)  # eye sockets
    d += (0.025 + 0.05 * style.brow_ridge) * _g(ax, Z, 0.4, 0.31 + 0.1 * style.brow_height, 0.34, 0.1)  # brow ridge
    lid_z = ez + (0.17 - max(0.0, style.lid - 0.3) * 0.5) * es  # lower edge of the upper lid
    d += 0.1 * _g(ax, Z, ex, lid_z + 0.1 * es, 0.27 * es, 0.085 * es)  # the upper lid covers the top of the eyeball
    # (no separate lower-lid bump: it left a light band across the cheeks)
    d += 0.08 * n * _g(X, Z, 0.0, -0.25, 0.08, 0.22)  # nose bridge
    d += 0.17 * n * _g(X, Z, 0.0, -0.46, 0.12, 0.1)  # nose tip
    d += 0.07 * n * _g(ax, Z, 0.13, -0.5, 0.07, 0.06)  # wings
    d += -0.03 * _g(ax, Z, 0.05, -0.54, 0.03, 0.022)  # nostrils
    d += (0.035 + 0.03 * max(0.0, sm)) * _g(ax, Z, 0.58, -0.48, 0.28, 0.24)  # cheeks
    mouth_z = -0.87 + sm * 0.12 * min(1.0, (X / 0.25) ** 2)
    d += 0.075 * _g(X, Z, 0.0, mouth_z + 0.075, 0.21, 0.055)  # upper lip
    d += 0.09 * _g(X, Z, 0.0, mouth_z - 0.08, 0.18, 0.062)  # lower lip
    d += -(0.05 + 0.1 * style.open_mouth) * _g(X, Z, 0.0, mouth_z, 0.27, 0.02)  # mouth line
    d += -0.012 * _g(X, Z, 0.0, -0.7, 0.05, 0.08)  # philtrum
    d += 0.04 * style.jaw * _g(X, Z, 0.0, -1.02, 0.2, 0.12)  # chin
    beard = 0.0
    if style.beard is not None:
        jaw = _smooth((-0.7 - Z) / 0.1) * (1.0 - 0.97 * _g(X, Z, 0.0, mouth_z + 0.01, 0.2, 0.075))
        side = _smooth((ax - 0.68) / 0.12) * _smooth((Z + 0.95) / 0.2) * _smooth((-0.1 - Z) / 0.25)
        moustache = _g(ax, Z, 0.15, mouth_z + 0.17, 0.17, 0.045)
        beard = min(1.0, max(jaw, side, moustache))
        d += 0.075 * beard + 0.03 * _g(X, Z, 0.0, -1.05, 0.18, 0.12) * beard  # the beard has volume, most of all on the chin
    # Paint.
    paint: dict[str, float] = {}
    paint["lips"] = min(1.0, _g(X, Z, 0.0, mouth_z + 0.07, 0.19, 0.045) + _g(X, Z, 0.0, mouth_z - 0.075, 0.16, 0.052))
    paint["mouth"] = _g(X, Z, 0.0, mouth_z, 0.26, 0.02)
    paint["blush"] = 0.8 * _g(ax, Z, 0.58, -0.38, 0.2, 0.12)
    paint["nostril"] = _g(ax, Z, 0.05, -0.54, 0.03, 0.02)
    paint["shade"] = 0.3 * _g(X, Z, 0.0, -0.6, 0.16, 0.05) + 0.25 * _g(X, Z, 0.0, mouth_z - 0.2, 0.2, 0.05) + 0.12 * _g(ax, Z, 0.28, -0.4, 0.06, 0.2)  # soft shadows under the nose, the lower lip and beside the nose
    dots = 0.0
    if style.freckles > 0:
        for fx, fz in ((0.5, -0.3), (0.58, -0.36), (0.44, -0.37), (0.52, -0.44), (0.64, -0.29), (0.38, -0.31)):
            dots = max(dots, _g(ax, Z, fx, fz, 0.022, 0.022))
    paint["freckle"] = dots * style.freckles
    paint["beard"] = beard
    # Brows: a tapered stroke from the inner end to the outer end.
    bz = 0.33 + 0.1 * style.brow_height
    inner = (0.12, bz + 0.2 * style.brow_tilt)
    mid = (ex, bz + 0.05 + 0.02 * style.brow_tilt)
    outer = (ex + 0.3, bz - 0.04 - 0.12 * style.brow_tilt)
    brow = 0.0
    for p, q, s0, s1 in ((inner, mid, 0.062, 0.058), (mid, outer, 0.058, 0.032)):
        dist, t = _seg_dist(ax, Z, p, q)
        sigma = s0 + (s1 - s0) * t
        brow = max(brow, math.exp(-((dist / sigma) ** 2) * 1.6))
    paint["brow"] = brow
    # Lash line: an arc hugging the top of the eyeball, thicker at the outer corner, with a flick.
    edge = lid_z
    arc = [(ex + 0.22 * es * math.sin(a), edge + 0.06 * es * math.cos(a) - 0.06 * es * 0.3) for a in [math.radians(v) for v in (-88, -62, -32, 0, 32, 62, 88)]]
    arc.append((ex + 0.28 * es, edge + 0.01))
    lash = 0.0
    for p, q in zip(arc, arc[1:]):
        dist, _ = _seg_dist(ax, Z, p, q)
        lash = max(lash, math.exp(-((dist / 0.03) ** 2)))
    paint["lash"] = lash
    paint["socket"] = 0.35 * _g(ax, Z, ex, ez, 0.3, 0.3)  # a touch of shade around the eye
    return d, paint


def sculpted_head(b: Builder, c, w: float, style: FaceStyle, F: float) -> None:
    """The head: one dense skin surface with the face sculpted and painted into it (see the module doc)."""
    cx, cy, cz = c
    rings = _rings(style)
    skin = style.skin
    verts = []
    colors = []
    for k, (z, rx, ry, fwd) in enumerate(rings):
        if rx <= 1e-6 or ry <= 1e-6 or k in (0, len(rings) - 1):
            verts.append([b.bm.verts.new((cx, cy + F * fwd * w, cz + z * w))])
            colors.append([skin])
            continue
        ring_v, ring_c = [], []
        for m in range(SEG_AROUND):
            u = 2 * m / SEG_AROUND
            u = u if u <= 1 else u - 2  # -1..1 round the head, 0 = the front, which gets the denser share
            psi = math.pi * (0.55 * u + 0.45 * u * abs(u))
            sn, cs = math.sin(psi), math.cos(psi)
            xs = math.copysign(abs(sn) ** (2 / POWER), sn)
            ys = math.copysign(abs(cs) ** (2 / POWER), cs)  # > 0 toward the front
            X = rx * xs
            depth = ry * ys
            d = 0.0
            col = skin
            if ys > 0.2:
                d, p = face_fields(style, X, z)
                gate = _smooth((ys - 0.2) / 0.5)
                d *= gate
                # Normal in the horizontal plane of the superellipse.
                nx = math.copysign(abs(xs) ** (POWER - 1), xs) / max(rx, 1e-6)
                ny = math.copysign(abs(ys) ** (POWER - 1), ys) / max(ry, 1e-6)
                col = _mix(skin, shade(skin, 0.86), min(1.0, p["socket"] + p["shade"]) * gate)
                if style.blush is not None:
                    col = _mix(col, style.blush, p["blush"] * gate)
                if style.beard is not None:
                    col = _mix(col, style.beard, p["beard"] * gate)
                col = _mix(col, style.lips, min(1.0, p["lips"] * 1.1) * gate)
                col = _mix(col, shade(style.lips, 0.5), p["mouth"] * gate)
                col = _mix(col, style.brow, min(1.0, p["brow"] * 1.15) * gate)
                col = _mix(col, shade(skin, 0.5), p["nostril"] * gate)
                col = _mix(col, shade(skin, 0.68), min(1.0, p["freckle"]) * gate)
                col = _mix(col, style.lash, p["lash"] * gate)
            else:
                nx, ny = math.copysign(abs(xs) ** (POWER - 1), xs) / max(rx, 1e-6), math.copysign(abs(ys) ** (POWER - 1), ys) / max(ry, 1e-6)
            norm = math.hypot(nx, ny) or 1.0
            nx, ny = nx / norm, ny / norm
            x = cx + (X + d * nx) * w
            y = cy + F * (fwd + depth + d * ny) * w
            ring_v.append(b.bm.verts.new((x, y, cz + z * w)))
            ring_c.append(col)
        verts.append(ring_v)
        colors.append(ring_c)
    faces = []
    for i in range(len(verts) - 1):
        lo, hi = verts[i], verts[i + 1]
        clo, chi = colors[i], colors[i + 1]
        for m in range(SEG_AROUND):
            idx = [(lo, clo, m % len(lo)), (lo, clo, (m + 1) % len(lo)), (hi, chi, (m + 1) % len(hi)), (hi, chi, m % len(hi))]
            quad = [(v[j], cc[j]) for v, cc, j in idx]
            uniq = []
            for v, col in quad:
                if all(v is not u for u, _ in uniq):
                    uniq.append((v, col))
            if len(uniq) >= 3:
                f = b.bm.faces.new([v for v, _ in uniq])
                faces.append((f, [col for _, col in uniq]))
    import bmesh as _bmesh

    _bmesh.ops.recalc_face_normals(b.bm, faces=[f for f, _ in faces])
    for f, cols in faces:
        b._paint([f], skin)
        for loop, col in zip(f.loops, cols):
            loop[b.layer] = col
    for side in (-1, 1):
        ell(b, (cx + 0.99 * w * side, cy, cz - 0.05 * w), (0.12 * w, 0.2 * w, 0.28 * w), skin, rot=(0, 0, 0.25 * side), seg=14, rings=8)  # ear
        ell(b, (cx + 1.04 * w * side, cy + F * 0.02 * w, cz - 0.05 * w), (0.05 * w, 0.12 * w, 0.17 * w), shade(skin, 0.85), seg=8, rings=5)  # inner ear


def _mix(a, b_, t: float):
    t = min(1.0, max(0.0, t))
    return (a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t, a[2] + (b_[2] - a[2]) * t, 1.0)


def eyeballs(b: Builder, c, w: float, style: FaceStyle, F: float) -> None:
    """The eyes: white, a dark iris rim, the iris with a lighter lower half, the pupil and two catch-lights, seated in the sockets."""
    cx, cy, cz = c
    s = style.eye_size
    for side in (-1, 1):
        ex = cx + (0.42 + 0.06 * style.eye_gap) * w * side
        ez = cz - 0.06 * w
        ey = cy + F * 0.78 * w
        ell(b, (ex, ey, ez), (0.245 * s * w, 0.14 * w, 0.265 * s * w), lin("#f6f3ee"), seg=20, rings=12)  # eyeball
        ell(b, (ex + 0.015 * w * side, ey + F * 0.1 * w, ez - 0.01 * w), (0.18 * s * w, 0.06 * w, 0.2 * s * w), shade(style.iris, 0.55), seg=20, rings=10)  # iris rim
        ell(b, (ex + 0.015 * w * side, ey + F * 0.115 * w, ez - 0.01 * w), (0.158 * s * w, 0.06 * w, 0.178 * s * w), style.iris, seg=20, rings=10)
        ell(b, (ex + 0.015 * w * side, ey + F * 0.14 * w, ez - 0.045 * w), (0.1 * s * w, 0.04 * w, 0.08 * s * w), shade(style.iris, 1.3), seg=14, rings=8)  # lower iris glow
        ell(b, (ex + 0.015 * w * side, ey + F * 0.165 * w, ez - 0.005 * w), (0.075 * s * w, 0.03 * w, 0.085 * s * w), lin("#0c0a0e"), seg=12, rings=8)  # pupil
        ell(b, (ex - 0.06 * w * side, ey + F * 0.19 * w, ez + 0.07 * w), (0.06 * s * w, 0.022 * w, 0.065 * s * w), lin("#ffffff"), seg=10, rings=6)  # catch-light
        ell(b, (ex + 0.07 * w * side, ey + F * 0.18 * w, ez - 0.08 * w), (0.022 * s * w, 0.012 * w, 0.022 * s * w), lin("#ffffff"), seg=8, rings=5)


def toy_face(b: Builder, c, w: float, style: FaceStyle, F: float = -1.0) -> None:
    """A whole head (sculpted and painted skin, ears, eyes) centred on `c`, half width `w`."""
    cx, cy, cz = c
    sculpted_head(b, c, w, style, F)
    eyeballs(b, c, w, style, F)
    if style.open_mouth > 0.05:
        o = style.open_mouth
        my = cy + F * (front_at(-0.87, style.jaw) - 0.05) * w
        ell(b, (cx, my, cz - 0.9 * w), (0.18 * w, 0.05 * w, 0.06 * w * o + 0.015 * w), lin("#4a1620"), seg=14, rings=8)  # mouth
        ell(b, (cx, my + F * 0.03 * w, cz - 0.84 * w), (0.15 * w, 0.02 * w, 0.025 * w), lin("#f7f3ea"), seg=12, rings=5)  # upper teeth
