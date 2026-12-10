"""Stylised collectible faces for the forge figurines (spec 18): a smooth head, big readable eyes, a small nose, a
mouth that smiles or frowns, brows that give the attitude. Original designs only: a face is a few numbers
(`FaceStyle`), never a likeness of a real or fictional person.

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
    brow_ridge: float = 0.0  # 0 none, 1 heavy brow shelf


def head_stations(j: float) -> list[tuple[float, float, float, float]]:
    """(z in w, half width, half depth, forward shift) of the head loft, bottom to top; `j` widens the jaw."""
    return [
        (-1.16, 0.0, 0.0, 0.0),
        (-1.12, 0.2 * j, 0.22, 0.34),
        (-0.98, 0.46 * j, 0.46, 0.26),
        (-0.72, 0.74 * j ** 0.6, 0.72, 0.14),
        (-0.36, 0.95, 0.93, 0.05),
        (0.0, 1.0, 0.99, 0.0),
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


def head_shape(b: Builder, c, w: float, style: FaceStyle, F: float) -> None:
    """The skull and jaw: a loft, widest at the cheekbones, narrowing to a rounded chin; ears and cheek volume."""
    cx, cy, cz = c
    j = style.jaw
    st = head_stations(j)
    vloft(b, [(cz + z * w, rx * w, ry * w, cx, cy + F * fwd * w) for z, rx, ry, fwd in st], style.skin, seg=30, power=2.15)
    for side in (-1, 1):
        ell(b, (cx + 0.99 * w * side, cy, cz - 0.05 * w), (0.12 * w, 0.2 * w, 0.28 * w), style.skin, rot=(0, 0, 0.25 * side), seg=12, rings=8)  # ear
        ell(b, (cx + 1.04 * w * side, cy + F * 0.02 * w, cz - 0.05 * w), (0.05 * w, 0.12 * w, 0.17 * w), shade(style.skin, 0.85), seg=8, rings=5)  # inner ear


def eyes(b: Builder, c, w: float, style: FaceStyle, F: float) -> None:
    cx, cy, cz = c
    s = style.eye_size
    for side in (-1, 1):
        ex = cx + (0.42 + 0.06 * style.eye_gap) * w * side
        ez = cz - 0.06 * w
        ey = cy + F * 0.8 * w
        ell(b, (ex, ey, ez), (0.25 * s * w, 0.14 * w, 0.27 * s * w), lin("#f6f3ee"), seg=16, rings=10)  # eyeball
        ell(b, (ex + 0.015 * w * side, ey + F * 0.11 * w, ez - 0.01 * w), (0.165 * s * w, 0.06 * w, 0.185 * s * w), style.iris, seg=14, rings=9)
        ell(b, (ex + 0.015 * w * side, ey + F * 0.14 * w, ez - 0.02 * w), (0.1 * s * w, 0.04 * w, 0.115 * s * w), shade(style.iris, 1.3), seg=12, rings=7)  # lower iris glow
        ell(b, (ex + 0.015 * w * side, ey + F * 0.165 * w, ez - 0.005 * w), (0.075 * s * w, 0.03 * w, 0.085 * s * w), lin("#0c0a0e"), seg=10, rings=6)  # pupil
        ell(b, (ex - 0.06 * w * side, ey + F * 0.19 * w, ez + 0.07 * w), (0.045 * s * w, 0.02 * w, 0.05 * s * w), lin("#ffffff"), seg=8, rings=5)  # catch-light
        ell(b, (ex + 0.07 * w * side, ey + F * 0.18 * w, ez - 0.08 * w), (0.02 * s * w, 0.012 * w, 0.02 * s * w), lin("#ffffff"), seg=6, rings=4)
        # Upper lid: a skin shell over the top of the eyeball, with the lash line on its edge.
        lid_z = ez + (0.17 - style.lid * 0.28) * w * s
        tilt = -0.1 * style.brow_tilt * side
        ell(b, (ex, ey + F * 0.02 * w, lid_z + 0.08 * w * s), (0.27 * s * w, 0.12 * w, 0.16 * s * w), style.skin, rot=(0, tilt, 0), seg=16, rings=8)
        ell(b, (ex, ey + F * 0.12 * w, lid_z), (0.255 * s * w, 0.05 * w, 0.035 * w), style.lash, rot=(0, tilt, 0), seg=14, rings=6)
        ell(b, (ex + 0.24 * s * w * side, ey + F * 0.1 * w, lid_z + 0.0 * w), (0.06 * s * w, 0.04 * w, 0.03 * w), style.lash, rot=(0, tilt - 0.5 * side, 0), seg=8, rings=4)  # lash flick
        ell(b, (ex, ey + F * 0.1 * w, ez - 0.24 * s * w), (0.2 * s * w, 0.03 * w, 0.025 * w), shade(style.skin, 0.93), seg=12, rings=5)  # lower lid
        # Brow.
        bz = cz + (0.4 + 0.12 * style.brow_height) * w + style.brow_ridge * 0.02 * w
        by = cy + F * (0.9 - 0.05 * style.brow_ridge) * w
        tilt_b = 0.38 * style.brow_tilt * side
        chain(b, [(ex - 0.26 * w * side, by, bz + 0.0 * w + 0.2 * w * style.brow_tilt),
                  (ex, by + F * 0.03 * w, bz + 0.04 * w + 0.02 * w * style.brow_tilt),
                  (ex + 0.27 * w * side, by, bz - 0.04 * w - 0.12 * w * style.brow_tilt)], 0.058 * w, 0.044 * w, style.brow, seg=8)
        if style.brow_ridge:
            ell(b, (ex, cy + F * 0.88 * w, cz + 0.36 * w), (0.32 * w, 0.12 * w, 0.1 * w), style.skin, rot=(0, tilt_b * 0.4, 0), seg=14, rings=6)
    # Brow bridge.
    ell(b, (cx, cy + F * 0.94 * w, cz + 0.2 * w), (0.12 * w, 0.07 * w, 0.2 * w), style.skin, seg=10, rings=6)


def nose_and_mouth(b: Builder, c, w: float, style: FaceStyle, F: float) -> None:
    cx, cy, cz = c
    n = style.nose
    ell(b, (cx, cy + F * 0.95 * w, cz - 0.3 * w), (0.065 * n * w, 0.06 * n * w, 0.12 * n * w), style.skin, rot=(-0.3, 0, 0), seg=10, rings=6)  # bridge
    ell(b, (cx, cy + F * 1.0 * w, cz - 0.46 * w), (0.1 * n * w, 0.08 * n * w, 0.075 * n * w), shade(style.skin, 1.03), seg=12, rings=8)  # tip
    for side in (-1, 1):
        ell(b, (cx + 0.085 * n * w * side, cy + F * 0.95 * w, cz - 0.49 * w), (0.045 * n * w, 0.04 * n * w, 0.04 * n * w), style.skin, seg=8, rings=5)  # wing
        ell(b, (cx + 0.04 * n * w * side, cy + F * 1.05 * w, cz - 0.51 * w), (0.02 * w, 0.014 * w, 0.014 * w), shade(style.skin, 0.55), seg=6, rings=4)  # nostril
    mz = cz - 0.86 * w
    surf = front_at(-0.86, style.jaw)  # the face surface at the mouth: lips and mouth sit on it, nothing floats
    my = cy + F * (surf - 0.02) * w
    smile = style.smile
    half = 0.25 * w * (1 + 0.2 * style.open_mouth)
    pts = []
    for k in range(7):
        t = k / 6 * 2 - 1
        pts.append((cx + t * half, my + F * (0.0 if abs(t) < 0.6 else -0.02) * w, mz + smile * 0.12 * w * (t * t) - 0.02 * w))
    if style.open_mouth > 0.05:
        o = style.open_mouth
        ell(b, (cx, my + F * 0.01 * w, mz - 0.07 * w * o), (0.2 * w, 0.06 * w, 0.09 * w * o + 0.02 * w), lin("#4a1620"), seg=14, rings=8)  # mouth
        ell(b, (cx, my + F * 0.05 * w, mz + 0.0 * w), (0.17 * w, 0.03 * w, 0.03 * w), lin("#f7f3ea"), seg=12, rings=5)  # upper teeth
        ell(b, (cx, my + F * 0.045 * w, mz - 0.14 * w * o - 0.02 * w), (0.12 * w, 0.025 * w, 0.045 * w * o + 0.01 * w), lin("#d85a66"), seg=10, rings=5)  # tongue
    chain(b, pts, 0.015 * w, 0.015 * w, shade(style.lips, 0.55), seg=6)  # mouth line
    ell(b, (cx, my + F * 0.045 * w, mz + 0.045 * w), (0.17 * w, 0.05 * w, 0.05 * w), style.lips, seg=12, rings=6)  # upper lip
    if style.open_mouth < 0.4:
        ell(b, (cx, my + F * 0.045 * w, mz - 0.055 * w), (0.15 * w, 0.05 * w, 0.055 * w), style.lips, seg=12, rings=6)  # lower lip
    ell(b, (cx, my + F * 0.01 * w, mz + 0.13 * w), (0.07 * w, 0.03 * w, 0.025 * w), shade(style.skin, 0.95), seg=8, rings=4)  # philtrum
    for side in (-1, 1):  # smile creases and cheeks
        ell(b, (cx + (0.34 + 0.1 * smile) * w * side, cy + F * 0.8 * w, cz - 0.46 * w), (0.19 * w, 0.14 * w, 0.17 * w), style.skin, seg=12, rings=8)
        if style.blush is not None:
            ell(b, (cx + 0.55 * w * side, cy + F * 0.8 * w, cz - 0.36 * w), (0.17 * w, 0.05 * w, 0.1 * w), style.blush, seg=10, rings=6)
    ell(b, (cx, cy + F * (front_at(-1.0, style.jaw) - 0.03) * w, cz - 1.0 * w), (0.17 * w * style.jaw, 0.11 * w, 0.1 * w), style.skin, seg=12, rings=8)  # chin
    ell(b, (cx, cy + F * (front_at(-0.99, style.jaw) + 0.0) * w, cz - 0.99 * w), (0.06 * w, 0.025 * w, 0.025 * w), shade(style.skin, 1.05), seg=8, rings=4)  # chin dimple light


def toy_face(b: Builder, c, w: float, style: FaceStyle, F: float = -1.0) -> None:
    """A whole head (skull, jaw, ears, eyes, brows, nose, mouth) centred on `c`, half width `w`."""
    head_shape(b, c, w, style, F)
    eyes(b, c, w, style, F)
    nose_and_mouth(b, c, w, style, F)
