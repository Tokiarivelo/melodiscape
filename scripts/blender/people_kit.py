"""People aboard the aircraft (bpy 5): whole bodies at real size sitting in the seats of `cabin_kit.armchair`, own designs, nobody's face.
`build_people.py` makes a file of each (seen from the seat beside), `Deck.sitter` puts a light copy in the model (seen from the town).

Metres, Z up, facing +X. The origin is the middle of the top of the cushion, as (x, y, z) of `armchair`. A body is a line of bones: the back leans with the
chair, a hand or a foot is put where it belongs (yoke, wheel, knee, pedal, floor) and elbow and knee follow (`bend`).
"""

from __future__ import annotations

import math

import numpy as np
from sculpt_kit import chain, ell, slab_box, smax, smin

THIGH, SHIN, UPPER, FORE = 0.435, 0.435, 0.300, 0.265
HIP = np.array((-0.10, 0.0, 0.085))
NAVY, WHITE, GOLD, INK = "#1b2436", "#ece9e1", "#c79a3c", "#17181b"


def bend(a, b, l1, l2, hint):
    """The joint between a and b of two bones, on the side of `hint`. Too far: the bones stretch as far as they go."""
    a, b, hint = (np.asarray(q, float) for q in (a, b, hint))
    d = b - a
    n = np.linalg.norm(d)
    u = d / n
    n = min(n, l1 + l2 - 0.004)
    along = (l1 * l1 - l2 * l2 + n * n) / (2 * n)
    out = hint - hint @ u * u
    return a + u * along + out / np.linalg.norm(out) * math.sqrt(max(l1 * l1 - along * along, 0))


def frame(way, up):
    """Columns: `way`, across, `up` as near as it can be."""
    x = np.asarray(way, float) / np.linalg.norm(way)
    z = np.asarray(up, float) - np.asarray(up, float) @ x * x
    z /= np.linalg.norm(z)
    return np.column_stack([x, np.cross(z, x), z])


def folds(P, d, deep, way=(3.0, 1.0, 26.0)):
    a, w = np.array(way), 2.2 * np.sin(P[:, 0] * 11 + P[:, 1] * 7)
    big = np.sin(P @ a + w)
    return d + deep * (0.75 * big + 0.40 * np.sin(P @ a[[2, 0, 1]] * 1.6 + 1.7 * w) + 0.55 * np.maximum(np.sin(P @ a * 2.3 + 2 * w), 0.2) ** 3)


def person(k, c: dict, fine: float = 1.0) -> None:
    """`c`: what they wear and do (`build_people.py`, `PEOPLE`). `fine`: 1 to be looked at from half a metre, 3 for a window seen from the town."""
    from real_kit import srgb
    near = fine < 1.5
    size = c.get("size", 1.0)
    lean = math.radians(c.get("lean", 13))
    up, fore = np.array((-math.sin(lean), 0, math.cos(lean))), np.array((math.cos(lean), 0, math.sin(lean)))
    wide = c.get("wide", 1.0)
    at = lambda a, f=0.0, y=0.0: HIP + up * a + fore * f + np.array((0, y, 0))
    coat, stuff, skin, hair_ = c["coat"], c.get("stuff", "cloth"), c["skin"], c["hair"]
    S = lambda q: np.asarray(q, float) * size

    def paint(field, lo, hi, color, matter="cloth", step=0.011, vary=0.0, rank=None, keep=0.26, tint=None):
        f = (lambda P: field(P / size) * size) if size != 1 else field
        k.put(k.solid(f, S(lo), S(hi), step * fine, keep if near else 0.42), color, matter, tol=9.0, rank=rank, vary=vary, tint=(lambda P, N: tint(P / size, N)) if tint else None)

    # -- legs ---------------------------------------------------------------------------------------------------------------------
    feet = c.get("feet") or [(0.40, -0.115, -0.365), (0.36, 0.115, -0.365)]  # ankles
    toes = math.radians(c.get("toes", 0))
    legs = []
    for s, foot in zip((-1, 1), feet):
        a, ankle = HIP + np.array((0, s * 0.092, 0)), np.array(foot, float)
        j = bend(a, ankle, THIGH, SHIN, (0.45, s * 0.10, 1.0))
        legs.append((a, j, ankle))
        r = 0.053 if c.get("loose") else 0.043
        leg = lambda P, a=a, j=j, q=ankle, r=r: folds(P, chain(P, [(*a, 0.090), (*(a * 0.5 + j * 0.5), 0.079), (*j, 0.061), (*(j * 0.55 + q * 0.45), r + 0.010), (*(q + (0, 0, 0.03)), r)], 6), 0.0042)
        box = np.array([a, j, ankle])
        if not c.get("skirt"):
            paint(leg, box.min(0) - 0.12, box.max(0) + 0.12, c["legs"], "cloth", 0.014)
        else:
            bare = lambda P, j=j, q=ankle: chain(P, [(*j, 0.055), (*(j * 0.6 + q * 0.4), 0.054), (*q, 0.034)], 6)
            paint(bare, box.min(0) - 0.10, box.max(0) + 0.10, c["legs"], "cloth", 0.012)
        T = frame((math.cos(toes), s * 0.12, -math.sin(toes)), (math.sin(toes), 0, math.cos(toes)))

        def shoe(P, at_=ankle, T=T):
            q = (P - at_) @ T
            d = smin(ell(q, (0.095, 0, -0.045), (0.108, 0.043, 0.036)), ell(q, (-0.012, 0, -0.030), (0.060, 0.036, 0.055)), 0.04)
            return np.maximum(d, -0.077 - q[:, 2])
        paint(shoe, ankle - 0.17, ankle + 0.24, c.get("shoe", INK), "leather", 0.011)
    if c.get("skirt"):
        (a0, j0, _), (a1, j1, _) = legs

        def skirt(P):
            d = smin(chain(P, [(*a0, 0.105), (*j0, 0.082)], 6), chain(P, [(*a1, 0.105), (*j1, 0.082)], 6), 0.16)
            return folds(P, smax(d, P[:, 0] - max(j0[0], j1[0]) - 0.035, 0.03), 0.004, (4.0, 30.0, 3.0))
        paint(skirt, np.minimum(a0, a1) - 0.17, np.maximum(j0, j1) + 0.17, c["skirt"], "cloth", 0.012)

    # -- the trunk ----------------------------------------------------------------------------------------------------------------
    belly = c.get("belly", 0.0)
    line = [(*at(0.0), 0.128), (*at(0.13, 0.01 + belly * 0.5), 0.126 + belly * 0.5), (*at(0.30, 0.012), 0.138), (*at(0.41), 0.126), (*at(0.505, -0.005), 0.070)]
    sh = [at(0.445, -0.005, s * 0.158 * wide) for s in (-1, 1)]
    bust = c.get("bust", 0.0)

    def trunk(P):
        q = P * (1.0, 0.80 / wide, 1.0)
        d = smin(chain(q, line, 7), chain(P, [(*sh[0], 0.062), (*sh[1], 0.062)], 2), 0.07)
        if bust:
            for s in (-1, 1):
                d = smin(d, ell(P, at(0.30, 0.095, s * 0.070), (bust, bust, bust)), 0.05)
        d = smax(d, (HIP + up * -0.075 - P) @ up, 0.02)
        return folds(P, d, 0.0050 if stuff == 'cloth' else 0.0034, (5.0, 2.0, 21.0))

    along, out = (lambda P: (P - HIP) @ up), (lambda P: (P - HIP) @ fore)
    opened = c.get("shirt")  # a jacket open on a shirt and a tie
    vee = lambda P: np.clip((along(P) - 0.17) / 0.32, 0, 1) * 0.085
    gap = lambda P: np.maximum(np.maximum((np.abs(P[:, 1]) - vee(P)) * 0.95, 0.155 - along(P)), 0.02 - out(P))  # negative in the opening
    band = lambda P: (np.abs((along(P) / 0.068) % 1 - 0.5) - 0.25) * 0.068
    jacket = (lambda P: smax(trunk(P), -gap(P), 0.004)) if opened else (lambda P: np.maximum(trunk(P), -band(P))) if c.get("stripes") else trunk
    if near and not opened and not c.get("stripes"):
        jacket = lambda P: trunk(P) + 0.0030 * np.exp(-((P[:, 1] / 0.0045) ** 2)) * (out(P) > 0.02)  # the edge where it closes

    def patch(field, region, lift, color, lo, hi, step=0.006, matter=stuff, rank=None):
        paint(lambda P: np.maximum(np.maximum(field(P) - lift, lift - 2.7 * step * (fine if fine > 1 else 1) - field(P)), region(P)), lo, hi, color, matter, step, keep=0.34, rank=rank)
    b = np.array([at(-0.1), at(0.55), at(0.3, 0.2), at(0.0, 0.2)])
    paint(jacket, b.min(0) - (0.18, 0.27, 0.06), b.max(0) + (0.10, 0.27, 0.05), coat, stuff, 0.0085, keep=0.34)
    lo, hi = b.min(0) - (0.18, 0.27, 0.06), b.max(0) + (0.10, 0.27, 0.05)
    if opened:
        patch(trunk, lambda P: np.maximum(np.maximum(np.abs(P[:, 1]) - vee(P) - 0.02, 0.13 - along(P)), 0.02 - out(P)), -0.006, opened, lo, hi, 0.008, "cloth")
        if c.get("tie"):
            wide_ = lambda P: 0.013 + 0.026 * np.clip((0.44 - along(P)) / 0.3, 0, 1) + 0.010 * np.exp(-(((along(P) - 0.468) / 0.016) ** 2))
            patch(trunk, lambda P: np.maximum(np.maximum(np.abs(P[:, 1]) - wide_(P), 0.12 - along(P)), 0.02 - out(P)), 0.003, c["tie"], lo, hi, 0.0045, "cloth")
        flap = lambda P: 0.010 + 0.034 * np.clip((along(P) - 0.16) / 0.20, 0, 1) * (1 - 0.55 * np.clip((along(P) - 0.375) / 0.012, 0, 1)) * (1 - 0.3 * np.clip((along(P) - 0.40) / 0.08, 0, 1))
        patch(trunk, lambda P: np.maximum(np.maximum(np.abs(P[:, 1]) - vee(P) - flap(P), vee(P) - 0.001 - np.abs(P[:, 1])), np.maximum(0.165 - along(P), 0.015 - out(P))), 0.0058, c.get("lapel", coat), lo, hi, 0.0050)
    if c.get("stripes"):
        patch(trunk, band, 0.0004, c["stripes"], lo, hi, 0.0075)

    def front(a, y=0.0):  # a point of the cloth, before the body at the height a
        f = np.linspace(0.30, 0.0, 200)
        d = trunk(np.array([at(a, q, y) for q in f]))
        return at(a, f[int(np.argmax(d < 0))], y)
    if near:
        for i in range(c.get("buttons", 3)):
            p = front(0.03 + i * 0.085 if not opened else 0.01 + i * 0.07, 0.018 if opened else 0.0)
            k.dome(tuple(S(p)), (0.006, 0.006, 0.004), c.get("button", GOLD), "steel", 10, 3, normal=tuple(fore))
        if c.get("wings"):  # a badge of our own: a note between two wings
            p = front(0.355, 0.082)
            for s in (-1, 1):
                k.dome(tuple(p + (0.002, s * 0.017, 0.001)), (0.015, 0.005, 0.002), GOLD, "steel", 12, 3, normal=tuple(fore))
            k.dome(tuple(p + (0.003, 0, 0)), (0.006, 0.007, 0.004), GOLD, "steel", 12, 3, normal=tuple(fore))
    collar = c.get("collar", opened or coat)
    ring = lambda P: np.hypot(np.hypot(P[:, 0] - at(0.52, 0.0)[0], P[:, 1] * 0.94) - 0.058, ((P - at(0.525)) @ up - 0.25 * out(P)) * 0.55) - 0.0125
    paint(ring, at(0.52) - (0.11, 0.10, 0.09), at(0.52) + (0.11, 0.10, 0.09), collar, "cloth", 0.0075)
    if c.get("ranks"):
        for s in (-1, 1):
            p = at(0.512, -0.005, s * 0.125)
            with_ = np.array(p)
            k.box(tuple(with_), (0.050, 0.095, 0.010), NAVY, "cloth", 0.004, ("X", -s * 17))
            for i in range(c["ranks"]):
                k.box(tuple(with_ + (0, s * (0.030 - i * 0.017), 0.0055 - (0.030 - i * 0.017) * 0.30)), (0.051, 0.008, 0.003), GOLD, "steel", 0.0, ("X", -s * 17))

    # -- arms and hands -----------------------------------------------------------------------------------------------------------
    for s, hold in zip((-1, 1), c["hands"]):
        what, wrist, way, axis = hold[0], np.array(hold[1], float), hold[2], hold[3]
        a = at(0.445, 0.0, s * 0.180 * wide)
        e = bend(a, wrist, UPPER, FORE, hold[4] if len(hold) > 4 else (-0.35, s * 0.75, -1.0))
        r = c.get("sleeve", 0.040)

        def arm(P, a=a, e=e, w=wrist, r=r):
            return folds(P, chain(P, [(*a, 0.063), (*(a * 0.5 + e * 0.5), 0.054), (*e, 0.047), (*(e * 0.4 + w * 0.6), r + 0.002), (*w, r - 0.004)], 6), 0.0040, (16.0, 3.0, 20.0))
        box = np.array([a, e, wrist])
        paint(arm, box.min(0) - 0.08, box.max(0) + 0.08, coat, stuff, 0.0095, keep=0.34)
        off = lambda P, e=e, w=wrist: (w - P) @ ((w - e) / np.linalg.norm(w - e))  # metres up from the wrist
        rings = [(0.045 + 0.018 * i, 0.0045, GOLD, 0.0024, "cloth") for i in range(c.get("cuffs") or 0)] + ([(-0.004, 0.010, c["shirt"], -0.0045, "cloth")] if opened else [])
        if c.get("stripes"):
            ring_ = lambda P, a=a, e=e, w=wrist: (np.abs((np.where((P - e) @ (w - e) > 0, (P - e) @ ((w - e) / np.linalg.norm(w - e)), (P - e) @ ((e - a) / np.linalg.norm(e - a))) / 0.068) % 1 - 0.5) - 0.25) * 0.068
            patch(arm, ring_, 0.0014, c["stripes"], box.min(0) - 0.08, box.max(0) + 0.08, 0.0075)
        for d, half, col, lift, mat in rings:
            q = wrist + (a - wrist) * 0 + (e - wrist) / np.linalg.norm(e - wrist) * min(d, 0.27)
            if d < 0.30:
                patch(arm, lambda P, d=d, half=half, off=off: np.abs(off(P) - d) - half, lift, col, q - 0.085, q + 0.085, 0.0036, mat)
        T = frame(way, axis)
        w = wrist + T[:, 0] * 0.008
        paint(lambda P, T=T, w=w, s=s, what=what: _hand((P - w) @ T, s, what), w - 0.16, w + 0.16, c.get("glove") or skin, "leather" if c.get("glove") else "skin", 0.0042 if near else 0.0042, keep=0.30)

    # -- the head -----------------------------------------------------------------------------------------------------------------
    head, H = at(0.655, 0.030) + np.array((0.012, 0, 0)), c.get("head", 1.0)
    face = lambda P: _face((P - head) / H, (at(0.47) - head) / H, near, c) * H
    paint(face, head - (0.17, 0.12 * H, 0.25), head + np.array((0.16, 0.12, 0.16)) * H, skin, "skin", 0.0042 if near else 0.0034, keep=0.42, tint=lambda P, N: _complexion((P - head) / H, srgb(skin), srgb(hair_), c, srgb))
    if near:
        big = c.get("eye", 1.0)
        for s in (-1, 1):
            e = head + np.array((0.0745, s * 0.0315, 0.0145)) * H
            k.dome(tuple(S(e)), tuple(S(np.full(3, 0.0124 * H * big))), "#ded8ce", "plain", 16, 8, normal=(1, 0, 0))
            k.dome(tuple(S(e + np.array((0.0112, 0, -0.0004)) * H * big)), tuple(S(np.array((0.0057, 0.0057, 0.0018)) * H * big)), c.get("eyes", "#4a2f1c"), "plain", 14, 3, normal=(1, 0, 0))
            k.dome(tuple(S(e + np.array((0.0123, 0, -0.0004)) * H * big)), tuple(S(np.array((0.0027, 0.0027, 0.0010)) * H * big)), "#0b0a0a", "chrome", 10, 3, normal=(1, 0, 0))
        q = lambda P: (P - head) / H
        lip = lambda P: (np.abs(q(P)[:, 2] + 0.0530) - 0.0094 * np.sqrt(np.clip(1 - (np.abs(q(P)[:, 1]) / 0.0245) ** 2, 0, 1)) + 0.0018 * np.exp(-((q(P)[:, 1] / 0.006) ** 2)) * (q(P)[:, 2] > -0.053)) * 0.8
        tone = np.clip(srgb(skin) * np.array((0.84, 0.60, 0.56)), 0, 1) ** (1 / 2.2) * 255
        patch(face, lambda P: np.maximum(lip(P), 0.060 - q(P)[:, 0]), 0.0004, c.get("lips") or "#%02x%02x%02x" % tuple(int(v) for v in tone), head + np.array((0.055, -0.03, -0.072)) * H, head + np.array((0.115, 0.03, -0.034)) * H, 0.0022, "skin")
        if c.get("hat") != "cap":
            y = lambda P: (np.abs(q(P)[:, 1]) - 0.0135) / 0.0385
            arch = lambda P: 0.0350 + 0.0075 * np.sin(np.clip(y(P), 0, 1) * 2.3)
            brow = lambda P: np.maximum(np.abs(q(P)[:, 2] - arch(P)) - 0.0040 * (1 - 0.75 * np.clip(y(P), 0, 1) ** 2), np.maximum(-y(P), y(P) - 1) * 0.0385)
            patch(face, lambda P: np.maximum(brow(P), 0.03 - q(P)[:, 0]), 0.0011, c["hair"], head + np.array((0.03, -0.062, 0.022)) * H, head + np.array((0.115, 0.062, 0.055)) * H, 0.0026, "fur")
    if not near:  # from two metres on: the whites, the iris, the brow, the mouth
        for s in (-1, 1):
            e = head + np.array((0.0800, s * 0.0315, 0.0142)) * H
            k.dome(tuple(S(e)), tuple(S(np.array((0.0112, 0.0052, 0.0085)) * H)), "#ded8ce", "plain", 8, 2, normal=(1, 0, 0))
            k.dome(tuple(S(e + np.array((0.0060, 0, 0)) * H)), tuple(S(np.array((0.0040, 0.0048, 0.0048)) * H)), "#1c130d", "plain", 7, 2, normal=(1, 0, 0))
            if c.get("hat") != "cap":
                k.box(tuple(S(head + np.array((0.0835, s * 0.033, 0.0400)) * H)), tuple(S(np.array((0.010, 0.034, 0.0060)) * H)), c["hair"], "fur", 0.0, ("Z", -s * 14))
        k.box(tuple(S(head + np.array((0.0835, 0, -0.0530)) * H)), tuple(S(np.array((0.010, 0.036, 0.0100)) * H)), c.get("lips") or "#9c5a4c", "skin", 0.003)
    _hair(paint, c, head, near, H)
    _worn(k, paint, c, head, near, S)
    if c.get("holds"):
        _held(k, c, S)
    k.life["neck"] = k._here(S(at(0.50))) + [round(0.085 * size, 4)]  # where the head turns, and over how many metres the neck twists


def _hand(q, s, what):
    """A hand from its wrist: x to the knuckles, z the back of the hand (flat) or the axis it grips (fist). `s`: -1 on the right of the body."""
    if what == "flat":
        d = smin(ell(q, (0.045, 0, 0.004), (0.052, 0.041, 0.017)), chain(q, [(-0.03, 0, 0, 0.026), (0.02, 0, 0.002, 0.024)], 3), 0.02)
        for i in range(4):
            y, long = (0.030 - i * 0.020), (0.066, 0.080, 0.076, 0.060)[i if s > 0 else 3 - i]
            d = smin(d, chain(q, [(0.082, y, 0.004, 0.0100), (0.082 + long * 0.55, y * 1.12, 0.000, 0.0088), (0.082 + long, y * 1.16, -0.014, 0.0074)], 4), 0.007)
        t = -s  # the thumb is on the inner side
        return smin(d, chain(q, [(0.018, t * 0.034, 0.0, 0.015), (0.056, t * 0.058, -0.004, 0.0112), (0.084, t * 0.062, -0.010, 0.0090)], 4), 0.012)
    # a fist round a bar along z, 2.7 cm thick, that stands 7 cm before the wrist: the palm on the outer side
    d = smin(ell(q, (0.036, s * 0.024, 0.0), (0.050, 0.019, 0.042)), chain(q, [(-0.03, 0, 0, 0.026), (0.010, s * 0.008, 0, 0.024)], 3), 0.02)
    for i in range(4):
        z = 0.032 - i * 0.021
        d = smin(d, chain(q, [(0.062, s * 0.026, z, 0.0115), (0.098, s * 0.014, z, 0.0105), (0.098, -s * 0.014, z, 0.0098), (0.074, -s * 0.024, z, 0.0085)], 4), 0.006)
    return smin(d, chain(q, [(0.018, -s * 0.004, 0.038, 0.015), (0.055, -s * 0.024, 0.052, 0.0115), (0.088, -s * 0.020, 0.050, 0.0090)], 4), 0.010)


def _face(q, neck, near, c):
    """The skull, the jaw, the nose, the lids, the lips. `q` from the middle of the head."""
    jaw = c.get("jaw", 1.0)
    d = smin(ell(q, (-0.012, 0, 0.030), (0.098, 0.077, 0.098)), ell(q, (0.022, 0, -0.045), (0.066, 0.056 * jaw, 0.066)), 0.05)
    d = smin(d, ell(q, (0.066, 0, 0.034), (0.022, 0.052, 0.012)), 0.020)  # brow
    for s in (-1, 1):
        d = smin(d, ell(q, (0.056, s * 0.042, -0.018), (0.026, 0.020, 0.018)), 0.024)  # cheeks
        d = -smin(-d, ell(q, (0.099, s * 0.0315, 0.0150), (0.022, 0.019, 0.013)), 0.012)  # the hollow of the eyes
    n = c.get("nose", 1.0)
    d = smin(d, chain(q, [(0.082, 0, 0.018, 0.0085), (0.084 + 0.020 * n, 0, -0.014, 0.0105 * n), (0.080 + 0.016 * n, 0, -0.024, 0.0100)], 4), 0.014)
    if near:
        for s in (-1, 1):
            d = smin(d, ell(q, (0.087, s * 0.0115 * n, -0.021), (0.010, 0.0075, 0.0075)), 0.006)  # nostrils
            e = q - np.array((0.0745, s * 0.0315, 0.0145))
            big = c.get("eye", 1.0)
            lid = np.sqrt((e * e).sum(1)) - 0.0146 * big
            slit = np.maximum(np.abs(e[:, 2] + 0.0011) - 0.0043 * big * np.sqrt(np.clip(1 - (e[:, 1] / (0.0118 * big)) ** 2, 0, 1)), 0.004 - e[:, 0])
            d = smin(d, np.maximum(lid, -slit), 0.004)
        for z, r, x in ((-0.0478, 0.0052, 0.0835), (-0.0582, 0.0062, 0.0820)):  # two lips
            d = smin(d, chain(q * (1, 0.95, 1), [(x - 0.013, -0.024, -0.0525, 0.0030), (x, -0.007, z, r), (x, 0.007, z, r), (x - 0.013, 0.024, -0.0525, 0.0030)], 5), 0.007)
        d = np.maximum(d, -(np.hypot((q[:, 0] - 0.093) * 0.4, q[:, 2] + 0.0525 - 6 * q[:, 1] ** 2) - 0.0014))
    else:
        d = smin(d, ell(q, (0.080, 0, -0.052), (0.014, 0.024, 0.009)), 0.010)
    d = smin(d, ell(q, (0.072, 0, -0.088), (0.022, 0.026 * jaw, 0.018)), 0.024)  # chin
    for s in (-1, 1):
        ear = ell((q - np.array((-0.010, s * 0.079, -0.002))) @ frame((0.95, s * 0.30, 0), (0.12, 0, 1)), (0, 0, 0), (0.019, 0.0085, 0.031))
        if near:
            ear = smax(ear, -ell(q, (-0.006, s * 0.090, 0.001), (0.0105, 0.0075, 0.018)), 0.004)
        d = smin(d, ear, 0.006)
    a, b = np.array((-0.026, 0, -0.055)), np.asarray(neck, float)
    return smin(d, chain(q, [(*a, 0.049), (*(a * 0.4 + b * 0.6), 0.051), (*b, 0.060)], 5), 0.030)


def _complexion(q, skin, hair, c, srgb):
    """Rosier cheeks, ears and nose, lips, brows, the shade of a beard."""
    col = np.tile(skin, (len(q), 1))
    red = np.array((1.06, 0.84, 0.80))
    warm = lambda m, w: col * (1 - w * m[:, None]) + col * red * w * m[:, None]
    blob = lambda x, y, z, r: np.exp(-((q[:, 0] - x) ** 2 + (np.abs(q[:, 1]) - y) ** 2 + (q[:, 2] - z) ** 2) / r**2)
    col = warm(np.clip(blob(0.07, 0.042, -0.020, 0.026) + blob(0.10, 0, -0.018, 0.016) + blob(-0.01, 0.085, 0, 0.026), 0, 1), 0.8)
    if c.get("stubble"):
        m = np.clip((-0.030 - q[:, 2]) / 0.02, 0, 1) * np.clip((q[:, 0] + 0.02) / 0.04, 0, 1) * (q[:, 2] > -0.125)
        col = col * (1 - 0.35 * c["stubble"] * m[:, None]) + hair * (0.35 * c["stubble"] * m[:, None])
    return col


def _hair(paint, c, head, near, H=1.0):
    kind = c.get("cut", "short")
    if kind == "none":
        return
    waves, tall = (30, 0.0045) if kind == "curls" else (46, 0.0020)

    def hair(P):
        q = (P - head) / H
        full = 0.014 if kind == "curls" else 0.0
        d = ell(q, (-0.020, 0, 0.036), (0.103 + full, 0.086 + full, 0.103 + full))
        if kind in ("bun", "long"):
            d = smin(d, ell(q, (-0.055, 0, -0.030), (0.070, 0.080, 0.080)), 0.03)
        if kind == "bun":
            d = smin(d, ell(q, (-0.135, 0, 0.030), (0.040, 0.044, 0.042)), 0.010)
        if kind == "long":
            fall = chain(q * (1, 0.60, 1), [(-0.050, 0, 0.0, 0.056), (-0.062, 0, -0.10, 0.052), (-0.070, 0, -0.19, 0.040), (-0.066, 0, -0.245, 0.020)], 7)
            d = smin(d, fall, 0.03)
        a = np.arctan2(q[:, 1], q[:, 2] + 0.05)
        if kind == "curls":
            d = d + tall * (np.sin(q[:, 0] * 230 + 3 * np.sin(q[:, 1] * 90)) * np.sin(q[:, 1] * 230 + 2 * np.sin(q[:, 2] * 80)) + np.sin(q[:, 2] * 210 + q[:, 0] * 60))
        else:
            part = c.get("part", 0.02)
            d = d + (tall * np.sin(a * waves + 9 * q[:, 0])) * (1 if kind == 'short' else (q[:, 2] > 0.0)) + 0.0012 * np.sin(a * 117 + 31 * q[:, 0]) + 0.004 * np.exp(-((q[:, 1] - part) / 0.004) ** 2) * (q[:, 2] > 0.08)
        if kind in ("long", "bun"):  # combed back, then down
            v = np.arctan2(q[:, 1], -q[:, 0] - 0.03)
            d = d + (tall * np.sin(v * 26 + 5 * q[:, 2]) + 0.0012 * np.sin(v * 71 - 14 * q[:, 2])) * (q[:, 2] < 0.04)
        line = 0.036 if kind != "bald" else -0.055
        edge = q[:, 0] - line - 0.55 * np.maximum(q[:, 2] - 0.045, 0) + 0.9 * np.maximum(0.030 - q[:, 2], 0)
        if kind in ("long", "bun"):
            edge = np.minimum(edge, np.maximum(q[:, 0] + 0.008, -q[:, 2] - 0.30) if kind == "long" else edge)
        edge = edge + 0.0035 * np.sin(q[:, 1] * 310) * np.sin(q[:, 1] * 95 + 1) + 0.0030 * np.sin(q[:, 2] * 260)
        d = np.maximum(d + 0.0115 * np.exp(np.minimum(edge, 0) / 0.010), edge)
        return np.maximum(d, (q[:, 2] - 0.045) if kind == "bald" else -9.0) * H
    paint(hair, head - np.array((0.21, 0.13, 0.30)) * H, head + np.array((0.13, 0.13, 0.17)) * H, c["hair"], "fur" if near else "cloth", 0.0052 if near else 0.0036, 0.05, keep=0.36)
    if c.get("beard"):
        def beard(P):
            q = P - head
            d = _face(q, (-0.05, 0, -0.2), True, c) - 0.0075 + 0.0022 * np.sin(q[:, 1] * 330 + 60 * q[:, 2]) * np.sin(q[:, 2] * 120 + 1)
            gone = np.maximum(q[:, 2] + 0.012 + 0.45 * np.clip(q[:, 0] - 0.02, 0, 1), -0.128 - q[:, 2])
            mouth = np.hypot((q[:, 1]) / 0.0275, (q[:, 2] + 0.054) / 0.0130) - 1
            return np.maximum(np.maximum(d, gone), np.maximum(np.where(q[:, 0] > 0.05, -0.012 * mouth, -1.0), -0.012 - q[:, 0]))
        paint(beard, head - (0.10, 0.11, 0.16), head + (0.14, 0.11, 0.02), c["hair"], "fur" if near else "cloth", 0.0050 if near else 0.0038, keep=0.36)


def _worn(k, paint, c, head, near, S):
    """Caps, a flying helmet with its goggles, glasses, a headset, a scarf."""
    hat = c.get("hat")
    if hat == "cap":  # peaked: a band, a wide soft crown, a shining peak
        n = 40
        a = np.linspace(0, math.tau, n, endpoint=False)
        ring = lambda rx, ry, z, tilt, x=0.0: np.column_stack([head[0] - 0.012 + x + np.cos(a) * rx, np.sin(a) * ry, head[2] + z + np.cos(a) * tilt])
        color = c.get("hat_color", NAVY)
        k.rows([ring(0.108, 0.088, 0.055, 0.004), ring(0.109, 0.089, 0.090, 0.008)], INK, "cloth")
        k.rows([ring(0.109, 0.089, 0.090, 0.008), ring(0.118, 0.100, 0.100, 0.014), ring(0.140, 0.124, 0.117, 0.022), ring(0.146, 0.130, 0.128, 0.026), ring(0.138, 0.122, 0.138, 0.027), ring(0.09, 0.08, 0.146, 0.022), ring(0.03, 0.03, 0.149, 0.010)], color, "cloth")
        k.lid(ring(0.03, 0.03, 0.149, 0.010), color, "cloth")
        t = np.linspace(-1.02, 1.02, 15)
        peak = [np.column_stack([head[0] - 0.012 + np.cos(t) * (0.108 + d), np.sin(t) * (0.088 + d * 0.72), head[2] + 0.060 + np.cos(t) * 0.004 - drop * np.cos(t)]) for d, drop in ((0.0, 0.0), (0.022, 0.010), (0.044, 0.026), (0.050, 0.032))]
        k.rows(peak, "#0f1012", "leather", closed=False)
        k.rows([p - (0, 0, 0.004) for p in peak[::-1]], "#0f1012", "leather", closed=False, inward=True)
        k.tube(np.column_stack([head[0] - 0.012 + np.cos(t) * 0.111, np.sin(t) * 0.091, head[2] + 0.066 + 0 * t]), 0.0034, GOLD, "steel", 6)
        k.dome(tuple(head + (0.106, 0, 0.088)), (0.011, 0.013, 0.004), GOLD, "steel", 14, 4, normal=(1, 0, 0.35))
    elif hat == "helmet":  # leather, with its flaps and its goggles
        def shell(P):
            q = P - head
            d = smin(ell(q, (-0.016, 0, 0.034), (0.108, 0.090, 0.107)), ell(q, (-0.022, 0, -0.045), (0.066, 0.086, 0.070)), 0.03)
            d = d - 0.0030 * np.exp(-(q[:, 1] / 0.004) ** 2) - 0.0025 * np.exp(-((q[:, 0] + 0.03) / 0.004) ** 2)  # seams
            return np.maximum(np.abs(d) - 0.005, q[:, 0] - 0.040 - 0.35 * np.maximum(q[:, 2] - 0.045, 0) + 0.30 * np.maximum(0.03 - q[:, 2], 0))
        paint(shell, head - (0.15, 0.12, 0.14), head + (0.13, 0.12, 0.17), c.get("hat_color", "#5a3520"), "leather", 0.0055 if near else 0.0038, keep=0.4)
        k.tube(np.column_stack([head[0] - 0.016 + np.cos(t := np.linspace(0.45, math.tau - 0.45, 30)) * 0.114, np.sin(t) * 0.096, head[2] + 0.060 - 0.0 * t]), 0.007, INK, "rubber", 6)
        for s in (-1, 1):
            p = head + (0.086, s * 0.036, 0.070)
            with k.on(tuple(p), (1, s * 0.30, 0.55)):
                k.lathe([(-0.018, 0.034), (0.0, 0.032), (0.005, 0.029), (0.005, 0.025), (-0.002, 0.024)], (0, 0, 0), "#b08a45", "steel", "Z", 22)
                k.lathe([(-0.001, 0.0245), (0.001, 0.0)], (0, 0, 0), "#5c7680", "chrome", "Z", 22)
    elif hat == "headset":
        t = np.linspace(-0.05, math.pi + 0.05, 22)
        k.tube(np.column_stack([np.full(22, head[0] - 0.012), np.cos(t) * 0.094, head[2] + 0.020 + np.sin(t) * 0.128]), 0.007, INK, "rubber", 8)
        for s in (-1, 1):
            k.lathe([(-0.012, 0.030), (-0.004, 0.037), (0.012, 0.036), (0.020, 0.026), (0.021, 0.0)] if s > 0 else [(-0.021, 0.0), (-0.020, 0.026), (-0.012, 0.036), (0.004, 0.037), (0.012, 0.030)], (head[0] - 0.012, s * 0.092, head[2] + 0.002), "#24272c", "rubber", "Y", 24)
        k.tube(head + np.array([(0.0, -0.100, -0.010), (0.045, -0.090, -0.050), (0.085, -0.045, -0.062), (0.098, -0.015, -0.060)]), 0.0028, INK, "rubber", 6)
        k.dome(tuple(head + (0.100, -0.012, -0.060)), (0.010, 0.012, 0.010), INK, "rubber", 10, 6)
    elif hat == "beret":
        def beret(P):
            q = P - head
            d = smin(ell(q, (-0.012, 0.010, 0.108), (0.125, 0.118, 0.034)), ell(q, (-0.014, 0, 0.060), (0.104, 0.088, 0.060)), 0.03)
            return np.maximum(folds(P, d, 0.0016), 0.070 - q[:, 2] - 0.25 * q[:, 0])
        paint(beret, head - (0.16, 0.14, -0.03), head + (0.14, 0.15, 0.17), c["hat_color"], "cloth", 0.007, keep=0.4)
    if c.get("glasses") and near:
        for s in (-1, 1):
            a = np.linspace(0, math.tau, 23)
            y, z = s * 0.0325 + np.cos(a) * 0.0215, 0.0125 + np.sin(a) * 0.0180
            k.tube(S(head + np.column_stack([0.1015 - np.abs(y) * 0.12, y, z])), 0.0017, c["glasses"], "rubber", 6, False)
            k.tube(S(head + np.array([(0.0950, s * 0.054, 0.018), (0.060, s * 0.080, 0.018), (-0.004, s * 0.090, 0.016), (-0.022, s * 0.088, -0.004)])), 0.0018, c["glasses"], "rubber", 6)
        k.tube(S(head + np.array([(0.1010, -0.0115, 0.016), (0.1040, 0, 0.019), (0.1010, 0.0115, 0.016)])), 0.0018, c["glasses"], "rubber", 6)
    if c.get("scarf"):
        def scarf(P):
            q = P - head
            d = np.hypot(np.hypot(q[:, 0] + 0.050, q[:, 1]) - 0.066, (q[:, 2] + 0.142 - 0.25 * q[:, 0]) * 0.72) - 0.028
            tail = chain(P - head, [(0.02, 0.03, -0.15, 0.022), (0.055, 0.045, -0.24, 0.026), (0.052, 0.050, -0.36, 0.024)], 5)
            return smin(d, tail, 0.02) + 0.0026 * np.sin(q[:, 2] * 150 + 3 * np.sin(q[:, 1] * 40))
        paint(scarf, head - (0.17, 0.15, 0.42), head + (0.13, 0.15, 0.02), c["scarf"], "cloth", 0.0085, keep=0.4)


def _held(k, c, S):
    """What is in the hands: a magazine of our own, a cup, a plush."""
    what, p = c["holds"]
    p = np.array(p, float)
    if what == "magazine":
        for s in (-1, 1):  # two leaves of an open magazine, tilted to the eyes
            n = 7
            u = np.linspace(0, 0.205, n)
            sag = 0.020 * np.sin(u / 0.205 * math.pi)
            T = frame((0.62, 0, 0.78), (-0.78, 0, 0.62))
            rows = [p + np.column_stack([np.full(n, h), s * u, sag]) @ T.T for h in (-0.14, 0.14)]
            for d, col, inward in ((0.0, "#ece6d8", False), (-0.004, c.get("cover", "#b8432f"), True)):
                v = np.vstack(rows) + T[:, 2] * d
                f = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
                k.add(v, f if (s > 0) == inward else [q[::-1] for q in f], col, "plain")
            for i in range(9):  # lines of text, one picture
                h = 0.105 - i * 0.022
                if s < 0 and i < 4:
                    continue
                q = np.array([(h, s * 0.022, 0.006), (h, s * 0.180, 0.006), (h - 0.007, s * 0.180, 0.006), (h - 0.007, s * 0.022, 0.006)])
                q[:, 2] += 0.020 * np.sin(np.abs(q[:, 1]) / 0.205 * math.pi) - 0.004
                k.add(p + q @ T.T, [(0, 1, 2, 3)] if s > 0 else [(3, 2, 1, 0)], "#8b8780", "plain")
            if s < 0:
                q = np.array([(0.115, -0.022, 0.012), (0.115, -0.180, 0.012), (0.035, -0.180, 0.012), (0.035, -0.022, 0.012)])
                q[:, 2] += 0.008
                k.add(p + q @ T.T, [(3, 2, 1, 0)], "#4f8a9a", "plain")
    elif what == "cup":
        k.lathe([(-0.045, 0.0), (-0.045, 0.026), (0.045, 0.036), (0.047, 0.034), (0.030, 0.032), (0.030, 0.0)], tuple(p), "#e9e4d8", "paint", "Z", 24)
        k.lathe([(0.031, 0.032), (0.0312, 0.0)], tuple(p), "#3b2114", "water", "Z", 20)
    elif what == "bear":
        bear = lambda P: smin(smin(ell(P - p, (0, 0, 0), (0.055, 0.060, 0.070)), ell(P - p, (0.012, 0, 0.100), (0.048, 0.052, 0.046)), 0.012),
                              np.minimum.reduce([ell(P - p, q, r) for q, r in (((0.004, 0.044, 0.142), (0.014, 0.020, 0.020)), ((0.004, -0.044, 0.142), (0.014, 0.020, 0.020)), ((0.052, 0, 0.090), (0.018, 0.020, 0.016)), ((0.050, 0.045, -0.050), (0.045, 0.022, 0.024)), ((0.050, -0.045, -0.050), (0.045, 0.022, 0.024)), ((0.030, 0.062, 0.030), (0.040, 0.020, 0.020)), ((0.030, -0.062, 0.030), (0.040, 0.020, 0.020)))]), 0.010)
        k.put(k.solid(bear, p - 0.13, p + (0.13, 0.13, 0.20), 0.006, 0.3), "#a8783f", "fur", tol=9.0)
        for q, r in (((0.069, 0, 0.096), 0.007), ((0.055, 0.018, 0.116), 0.005), ((0.055, -0.018, 0.116), 0.005)):
            k.dome(tuple(p + q), (r, r, r), INK, "chrome", 10, 5, normal=(1, 0, 0))
