"""The animals of the zoo at real size (headless Blender), nose toward +X, ground at 0: `python build_savanna.py --out DIR [--only zebra]`.

After free photographs (credits in `realistic-objects/MEMORY.md`). Each body is one field of distance: a trunk through sections, limbs, a head drawn in its own
frame; its coat is worked out at each point of the skin (stripes and patches run round the body without a seam). `savanna_elephant`: the older `elephant.glb` keeps
its named parts for the object editor."""

from __future__ import annotations

import math

import build_architecture
import numpy as np
from beast_kit import TAU, UP, Beast, barrel, cells, fbm, folded, limb, limb_at, paint, turned, within
from build_enchanted import mixed, unit
from real_kit import srgb
from sculpt_kit import chain, cone, ease, ell, evaluate, gradient, smax, smin


def back_to(p, at, y=0.0, z=0.0):
    """A point of a head's own frame, in the world (`turned` the other way)."""
    p = np.asarray(p, float)
    cy, sy, cz, sz = math.cos(math.radians(y)), math.sin(math.radians(y)), math.cos(math.radians(z)), math.sin(math.radians(z))
    q = np.stack([p[..., 0] * cy + p[..., 2] * sy, p[..., 1], -p[..., 0] * sy + p[..., 2] * cy], -1)
    return np.stack([q[..., 0] * cz - q[..., 1] * sz, q[..., 0] * sz + q[..., 1] * cz, q[..., 2]], -1) + np.asarray(at, float)


def onto(field, p, way, far=0.6):
    """Where a line from inside the body along `way` leaves it."""
    p, way = np.asarray(p, float), unit(way)
    lo, hi = np.zeros(p.shape[:-1]), np.full(p.shape[:-1], far)
    for _ in range(18):
        mid = (lo + hi) / 2
        inside = evaluate(field, (p + way * mid[..., None]).reshape(-1, 3)).reshape(mid.shape) < 0
        lo, hi = np.where(inside, mid, lo), np.where(inside, hi, mid)
    return p + way * lo[..., None]


# -- elephant ------------------------------------------------------------------------------------------------------------
def elephant():
    """African elephant, a bull walking: 3.2 m at the shoulder, 6.2 m from the tail to the tusks. Hollow back, sloping rump, columns for legs with nails, big ears
    held a little open, ringed trunk that curls above the ground, cream tusks stained at the root, dusty brown-grey wrinkled skin."""
    k = Beast(91)
    legs = [[(1.15, 0.50, 2.15, 0.46), (1.32, 0.52, 1.45, 0.31), (1.42, 0.50, 0.85, 0.235), (1.46, 0.50, 0.30, 0.225), (1.50, 0.50, 0.02, 0.27)],
            [(1.00, -0.50, 2.15, 0.46), (0.92, -0.52, 1.45, 0.31), (0.82, -0.50, 0.90, 0.235), (0.66, -0.50, 0.32, 0.225), (0.66, -0.50, 0.02, 0.27)],
            [(-1.40, 0.44, 2.05, 0.60), (-1.48, 0.50, 1.35, 0.37), (-1.62, 0.48, 0.78, 0.235), (-1.86, 0.48, 0.28, 0.215), (-1.84, 0.48, 0.02, 0.26)],
            [(-1.35, -0.44, 2.05, 0.60), (-1.16, -0.50, 1.35, 0.37), (-1.12, -0.48, 0.80, 0.235), (-1.14, -0.48, 0.30, 0.215), (-1.10, -0.48, 0.02, 0.26)]]
    trunk = [(2.45, 0, 2.72, 0.42), (2.86, 0, 2.40, 0.285), (3.02, 0, 1.85, 0.205), (2.98, 0, 1.25, 0.155), (3.00, 0, 0.72, 0.120), (3.17, 0, 0.36, 0.098), (3.42, 0, 0.30, 0.084), (3.56, 0, 0.44, 0.070)]

    def plain(P):
        d = barrel(P, [(-2.12, 2.42, 2.02, 0.16), (-1.95, 2.80, 1.66, 0.52), (-1.45, 3.08, 1.34, 0.80), (-0.70, 3.02, 1.22, 0.92), (0.1, 2.93, 1.26, 0.90), (0.75, 3.08, 1.42, 0.78), (1.25, 3.14, 1.66, 0.62), (1.75, 2.95, 2.05, 0.42), (2.0, 2.8, 2.3, 0.25)], 2.2)
        for q in legs:
            d = smin(d, limb_at(P, q), 0.32)
        F = folded(P)
        d = smin(d, ell(P, (2.12, 0, 2.86), (0.62, 0.44, 0.52)), 0.25)  # skull
        d = smin(d, ell(F, (2.00, 0.17, 3.18), (0.36, 0.24, 0.24)), 0.16)  # two bumps on the top
        d = smin(d, ell(F, (2.42, 0.30, 2.62), (0.26, 0.15, 0.30)), 0.14)  # cheek and the root of the tusk
        d = smin(d, cone(F, (2.52, 0.22, 2.55), (2.76, 0.30, 2.16), 0.17, 0.115), 0.10)
        d = smin(d, chain(P, [(2.05, 0, 2.45, 0.28), (2.35, 0, 2.18, 0.17), (2.60, 0, 1.98, 0.08)]), 0.14)  # lower jaw

        def ringed(p):
            t, s = limb(p, trunk)
            return t - 0.007 * np.sin(s * TAU / 0.085 + 0.8 * np.sin(p[:, 1] * 9)) * np.clip((s - 0.75) * 1.6, 0, 1)
        d = smin(d, within(P, (2.0, -0.45, 0.1), (3.7, 0.45, 3.2), ringed), 0.16)
        d = smin(d, limb_at(P, [(-2.05, 0, 2.55, 0.10), (-2.24, 0.02, 2.2, 0.055), (-2.32, 0.05, 1.7, 0.034), (-2.36, 0.10, 1.25, 0.022)]), 0.10)
        d = smax(d, -ell(F, (2.44, 0.395, 2.78), (0.10, 0.028, 0.08)), 0.09)  # the hollow of the eye
        d = smax(d, -ell(F, (2.16, 0.475, 2.98), (0.16, 0.05, 0.16)), 0.12)  # temple
        return smax(d, 0.0 - P[:, 2], 0.05)

    def body(P):
        d = plain(P)
        # soft folds that hang on the flanks and lie round the legs, broken here and there
        w = np.sin(P[:, 0] * 5.1 + P[:, 2] * 3.3) * np.sin(P[:, 2] * 6.7 - P[:, 0] * 2.9 + P[:, 1] * 4)
        hang = np.sin(P[:, 0] * 30 + 3.0 * np.sin(P[:, 2] * 3.1 + P[:, 1]) + 2.2 * w)
        lie = np.sin(P[:, 2] * 52 + 2.4 * np.sin(P[:, 0] * 7 + P[:, 1] * 6) + 2.0 * w)
        low = ease((1.55 - P[:, 2]) / 0.5)
        return d + 0.0045 * (hang * (1 - low) + lie * low) * np.clip(0.55 + w, 0, 1) * (P[:, 0] < 2.4)

    def tone(P, N):
        a, b, _ = cells(P + 0.05 * np.column_stack([fbm(P, 5, 1), fbm(P, 5, 2), fbm(P, 5, 3)]), 15.0, 3)
        a2, b2, _ = cells(P, 38.0, 5)
        crease = np.clip(1 - (b - a) / 0.16, 0, 1) * 0.55 + np.clip(1 - (b2 - a2) / 0.2, 0, 1) * 0.22
        dust = np.clip(0.35 + 0.5 * N[:, 2] + 0.7 * fbm(P, 1.4, 4), 0, 1)
        c = paint("#6f6258", ("#94806a", dust * 0.8), ("#5a4f48", ease((1.1 - P[:, 2]) / 0.9) * 0.45), ("#a1705a", np.clip(fbm(P, 2.2, 8) - 0.25, 0, 1) * 0.4 * (P[:, 0] > 2)))
        nail = np.zeros(len(P))
        for q in legs:
            x, y = q[-1][0], q[-1][1]
            a_ = np.arctan2(P[:, 1] - y, P[:, 0] - x)
            r = np.hypot(P[:, 1] - y, P[:, 0] - x)
            for w in (-1.0, -0.35, 0.35, 1.0):
                nail = np.maximum(nail, (r < 0.45) * np.clip(1.6 - 1.2 * np.hypot((a_ - w) / 0.27, (P[:, 2] - 0.075) / 0.075), 0, 1))
        c = paint(c, ("#b8a78c", nail), ("#4a4039", (P[:, 2] < 0.02) * 0.6))
        return c * (1 - 0.62 * crease * (1 - nail))[:, None] * (0.92 + 0.16 * fbm(P, 9, 6))[:, None]
    lo, hi = (-2.55, -1.12, -0.06), (3.75, 1.12, 3.55)
    k.body(body, lo, hi, 0.027, tone, far=3.2, plain=plain, head=(0, 1.9, 0.019))

    def rest():
        for s in (-1, 1):
            root = [(2.12, 0.40 * s, 3.26), (1.98, 0.47 * s, 3.05), (1.96, 0.50 * s, 2.75), (2.02, 0.48 * s, 2.45), (2.14, 0.42 * s, 2.22)]
            tip = [(2.05, 0.52 * s, 3.40), (1.60, 0.86 * s, 3.46), (1.20, 1.16 * s, 3.16), (1.08, 1.22 * s, 2.62), (1.28, 1.08 * s, 2.12), (1.62, 0.84 * s, 1.80), (1.96, 0.56 * s, 1.98)]
            n0 = len(k.v)
            k.fin(root, tip, "#6b5c50", 0.050, wave=0.06, rows=30, cols=50, bow=(0, 0.10 * s, 0), edge="#7d6758")
            for i in range(n0, len(k.v)):  # veins, dust and creases of the ears
                V = k.v[i]
                a, b, _ = cells(V + 0.10 * np.column_stack([fbm(V, 3, 1), fbm(V, 3, 2), fbm(V, 3, 3)]), 7.0, 6, (1, 0.3, 1))
                a2, b2, _ = cells(V, 24.0, 3, (1, 0.3, 1))
                k.c[i] = np.clip(k.c[i] * (1 + 0.22 * np.clip(1 - (b - a) / 0.12, 0, 1) - 0.34 * np.clip(1 - (b2 - a2) / 0.16, 0, 1) + 0.25 * fbm(V, 2.0, 4))[:, None], 0, 1)
            k.eye_on(plain, (2.45, 0, 2.785), (0.02, s, 0.0), 0.047, ("#7a4a1c", "#2c1608"), 0.45, lid="#5b5048", lids=0.8, sunk=0.25)
            tusk = np.array([(2.70, 0.29 * s, 2.24), (2.92, 0.36 * s, 1.93), (3.22, 0.44 * s, 1.72), (3.52, 0.46 * s, 1.70), (3.74, 0.42 * s, 1.84)])
            from sculpt_kit import smooth_path
            q = smooth_path(tusk, 4 if k.coarse else 9)
            t = np.linspace(0, 1, len(q))
            n = 8 if k.coarse else 22
            tan = unit(np.gradient(q, axis=0))
            e1 = unit(np.cross(tan, UP))
            e2 = np.cross(tan, e1)
            r = 0.078 * (1 - t**2.2 * 0.93)
            A = np.linspace(0, TAU, n, endpoint=False)
            V = q[:, None] + r[:, None, None] * (e1[:, None] * np.cos(A)[None, :, None] + e2[:, None] * np.sin(A)[None, :, None])
            k.grid(V[:, ::-1], np.broadcast_to(mixed("#a88a5e", "#e6dcc2", np.clip(t * 2.2, 0, 1))[:, None] * (1 - 0.10 * np.abs(np.sin(A * 5)))[None, :, None], V.shape), "paint")
    k.twins(rest)
    d = np.random.default_rng(5)
    n = 120
    k.locks(np.array((-2.36, 0.10, 1.27)) + d.normal(0, 0.018, (n, 3)), np.column_stack([d.normal(-0.15, 0.25, n), d.normal(0.05, 0.25, n), -np.ones(n)]), d.uniform(0.22, 0.42, n), 0.012, ("#2a2320", "#3a302a"), droop=0.05)
    return k.finish("savanna_elephant", 0.75, 0.9)


# -- a horse-like head, for the zebra ----------------------------------------------------------------------------------------
def zebra():
    """Plains zebra, 1.36 m at the withers, 2.4 m from nose to rump: strong round barrel, stripes upright on the flanks, fanning over the rump and lying across the
    legs, fine on the face; stiff striped mane, black muzzle, white belly, hoofs."""
    k = Beast(93)
    legs = [[(0.40, 0.13, 0.98, 0.155), (0.40, 0.145, 0.78, 0.095), (0.44, 0.13, 0.46, 0.056), (0.45, 0.13, 0.40, 0.047), (0.44, 0.13, 0.20, 0.034), (0.44, 0.13, 0.115, 0.042), (0.475, 0.13, 0.05, 0.043)],
            [(0.38, -0.13, 0.98, 0.155), (0.34, -0.145, 0.78, 0.095), (0.32, -0.13, 0.46, 0.056), (0.31, -0.13, 0.40, 0.047), (0.28, -0.13, 0.20, 0.034), (0.27, -0.13, 0.115, 0.042), (0.305, -0.13, 0.05, 0.043)],
            [(-0.50, 0.12, 1.04, 0.225), (-0.42, 0.155, 0.80, 0.150), (-0.60, 0.13, 0.56, 0.066), (-0.67, 0.125, 0.48, 0.050), (-0.66, 0.125, 0.24, 0.036), (-0.655, 0.125, 0.12, 0.044), (-0.62, 0.125, 0.05, 0.043)],
            [(-0.48, -0.12, 1.04, 0.225), (-0.36, -0.155, 0.80, 0.150), (-0.47, -0.13, 0.56, 0.066), (-0.53, -0.125, 0.48, 0.050), (-0.47, -0.125, 0.24, 0.036), (-0.45, -0.125, 0.12, 0.044), (-0.415, -0.125, 0.05, 0.043)]]
    poll, tilt = np.array((0.97, 0, 1.70)), 47.0
    here = lambda P: turned(P, poll, y=tilt)

    def head(q):
        F = folded(q)
        d = ell(q, (0.09, 0, -0.075), (0.135, 0.085, 0.105))
        d = smin(d, chain(q, [(0.08, 0, -0.07, 0.078), (0.26, 0, -0.062, 0.062), (0.42, 0, -0.080, 0.050), (0.49, 0, -0.095, 0.052)]), 0.05)
        d = smin(d, ell(F, (0.13, 0.042, -0.150), (0.125, 0.042, 0.115)), 0.045)  # the round cheek
        d = smin(d, chain(q, [(0.16, 0, -0.205, 0.045), (0.33, 0, -0.160, 0.034), (0.46, 0, -0.146, 0.034)]), 0.05)
        d = smin(d, ell(q, (0.505, 0, -0.105), (0.052, 0.056, 0.060)), 0.03)
        d = smin(d, ell(F, (0.165, 0.074, -0.040), (0.045, 0.018, 0.020)), 0.02)  # bone over the eye
        d = smax(d, -ell(F, (0.532, 0.036, -0.083), (0.020, 0.012, 0.014)), 0.012)
        return smax(d, -(np.hypot(np.where(q[:, 0] < 0.41, q[:, 0] - 0.41, 0), q[:, 2] + 0.128) - 0.0035), 0.006)

    def body(P):
        d = barrel(P, [(-0.86, 1.18, 1.00, 0.07), (-0.80, 1.28, 0.86, 0.17), (-0.60, 1.375, 0.78, 0.255), (-0.30, 1.345, 0.755, 0.290), (0.0, 1.305, 0.735, 0.300), (0.28, 1.335, 0.78, 0.262), (0.46, 1.36, 0.86, 0.205), (0.66, 1.30, 0.95, 0.13), (0.74, 1.22, 1.02, 0.06)], 2.15)
        for q in legs:
            d = smin(d, limb_at(P, q), 0.085)
        neck = np.array([(0.42, 0, 1.14, 0.225), (0.63, 0, 1.33, 0.165), (0.80, 0, 1.50, 0.128), (0.95, 0, 1.63, 0.105)])
        d = smin(d, limb_at(P, neck, flat=0.72), 0.12)
        d = smin(d, within(P, (0.86, -0.2, 1.15), (1.45, 0.2, 1.85), lambda p: head(here(p))), 0.055)
        for x, y, r in ((0.475, 0.13, 0.050), (0.305, -0.13, 0.050), (-0.62, 0.125, 0.050), (-0.415, -0.125, 0.050)):
            d = smin(d, cone(P, (x + 0.02, y, 0.0), (x, y, 0.055), r + 0.008, r - 0.008), 0.008)
        return smax(d, -P[:, 2], 0.006)

    def tone(P, N):
        x, y, z = P.T
        q = here(P)
        wob = fbm(P, 3.0, 2)
        # how far along the animal each place is, in stripes: trunk, then a fan round the flank, then down the legs
        t = np.arctan2(-0.34 - x, np.maximum(z - 0.74, 1e-3))
        fan = -0.34 - np.clip(t, 0, math.pi / 2) * 0.52
        u = np.where(x > -0.34, x, np.where(z > 0.74, fan, -0.34 - 0.817 - (0.74 - z))) / 0.105
        leg = (0.80 - z) / 0.062
        neck = 3.6 + ((x - 0.42) * 0.70 + (z - 1.14) * 0.714) / 0.092
        w = ease(((x - 0.36) * 0.7 + (z - 1.10) * 0.71 + 0.02) / 0.20)
        ph = u * (1 - w) + neck * w
        hard = lambda phase, half: ease((np.sin(TAU * phase + wob * 0.9 + 0.9) + half) / 0.24 + 0.5)
        dark = hard(ph, 0.12)  # where two flows of stripes meet they cut each other, as on the animal: the stripes are mixed, not their count
        fore = ease((0.90 + 0.35 * (x - 0.40) - z) / 0.03 + 0.5) * (x > 0.12)
        dark = dark * (1 - fore) + hard(3.4 + leg * np.where(z > 0.6, 0.8, 1.0), 0.05) * fore
        hind = ease((0.90 - 0.55 * (x + 0.42) - z) / 0.03 + 0.5) * (x < -0.12)
        dark = dark * (1 - hind) + hard((0.80 - z + 0.40 * (x + 0.5) * ease((z - 0.5) / 0.2)) / np.where(z > 0.62, 0.082, 0.064) + 0.2, 0.06) * hind
        belly = ease((0.90 - z) / 0.10) * (N[:, 2] < -0.35) * (np.abs(x + 0.05) < 0.42)
        dark = dark * (1 - belly)
        spine = (np.abs(y) < 0.018) * (N[:, 2] > 0.6) * (z > 1.2) * (x < 0.4)
        # the face: lines along the brow, bows over the cheek
        cheek = q[:, 0] / 0.036 + np.abs(q[:, 1]) * 8 + q[:, 2] * 12
        brow = np.abs(q[:, 1]) / 0.0155 + q[:, 0] * 3
        up = ease((q[:, 2] + 0.062) / 0.03 + 0.5) * (q[:, 0] > 0.03)
        fph = cheek * (1 - up) + brow * up
        face = ease(np.sin(TAU * fph + wob * 1.4) / 0.35 + 0.5) * (1 - 0.0 * up)
        face = np.maximum(face, np.exp(-((np.hypot(q[:, 0] - 0.170, (q[:, 2] + 0.060) * 1.5) / 0.036) ** 4)) * (np.abs(y) > 0.04))
        on = ease((0.020 - head(q)) / 0.03 + 0.5) * ease((q[:, 0] + 0.02) / 0.05)
        dark = np.maximum(dark * (1 - on) + face * on, spine)
        c = paint("#e6dccb", ("#d8c5a4", np.clip(0.5 * fbm(P, 2, 7) + 0.35 * (N[:, 2] > 0.4), 0, 0.6)), ("#1d1714", dark))
        muzzle = ease((q[:, 0] - 0.415) / 0.05) * on
        hoof = z < 0.062
        c = paint(c, ("#2a211d", muzzle), ("#6b4a34", np.exp(-(((q[:, 0] - 0.40) / 0.035) ** 2)) * on * 0.55), ("#4b433b", hoof * 1.0), ("#0b0908", np.exp(-(((q[:, 2] + 0.128) / 0.006) ** 2)) * (q[:, 0] > 0.40) * on * 0.8))
        return c * (0.93 + 0.12 * fbm(P, 28, 9))[:, None]
    lo, hi = (-0.96, -0.36, -0.02), (1.50, 0.36, 1.86)
    k.body(body, lo, hi, 0.0112, tone, "fur", far=2.6, keep=1.0, far_keep=0.9, head=(0, 0.93, 0.0062))
    W = lambda p: back_to(p, poll, tilt)

    def rest():
        for s in (-1, 1):
            k.eye_on(body, W((0.168, 0, -0.066)), W((0.22, 1.0 * s, 0.08)) - poll, 0.0235, ("#3a2412", "#140b06"), 0.55, 1.6, lid="#17110e", lids=0.95, sunk=0.42)
            k.ear(W((0.005, 0.052 * s, -0.005)), W((-0.75, 0.30 * s, 0.85)) - poll, W((0.7, 0.75 * s, 0.25)) - poll, 0.185, 0.098, "#ddd2c0", "#6d6054", 0.55, 0.45, edge="#1d1714")
    k.twins(rest)
    # the mane: stiff, upright, in the stripes of the neck
    d = np.random.default_rng(7)
    n = 2600
    t = d.random(n)
    ridge = np.array([(0.36, 0, 1.36), (0.55, 0, 1.45), (0.76, 0, 1.62), (0.93, 0, 1.74), (1.02, 0, 1.755)])
    from sculpt_kit import smooth_path
    line = smooth_path(ridge, 8)
    s = np.linspace(0, 1, len(line))
    root = np.stack([np.interp(t, s, line[:, i]) for i in range(3)], -1)
    nrm = unit(np.stack([np.interp(t, s, g) for g in (-np.gradient(line[:, 2]), np.zeros(len(line)), np.gradient(line[:, 0]))], -1))
    root[:, 1] += d.normal(0, 0.012, n)
    root -= nrm * 0.03
    ph = 3.6 + ((root[:, 0] - 0.42) * 0.70 + (root[:, 2] - 1.14) * 0.714) / 0.092
    black = np.sin(TAU * ph + fbm(root, 3.0, 2) * 0.9 + 0.9) > -0.1
    ways = nrm + np.column_stack([d.normal(0.08, 0.08, n), d.normal(0, 0.10, n), np.zeros(n)])
    long = 0.115 * np.clip(np.sin(np.clip(0.10 + 0.9 * t, 0, 1) * math.pi) ** 0.5, 0.35, 1) + d.normal(0, 0.006, n)
    for pick, pal in ((black, ("#1a1411", "#241b16")), (~black, ("#d9ccb4", "#c7b594"))):
        k.locks(root[pick], ways[pick], long[pick], 0.012, pal, droop=0.0, curl=0.012, out=np.column_stack([np.zeros(pick.sum()), np.sign(root[pick, 1]), 0.3 * np.ones(pick.sum())]))
    n = 260  # tail: a striped stalk with a black tuft
    k.tube(np.array([(-0.83, 0, 1.22), (-0.92, 0, 1.12), (-0.95, 0.01, 0.95), (-0.95, 0.02, 0.82)]), 0.022, "#cfc2ae", "fur", 10)
    a = d.random(n)
    k.locks(np.column_stack([-0.95 + d.normal(0, 0.012, n), 0.015 + d.normal(0, 0.012, n), 0.98 - 0.18 * a]), np.column_stack([d.normal(0, 0.10, n), d.normal(0, 0.10, n), -np.ones(n)]), 0.26 + 0.18 * a, 0.012, ("#17110e", "#2a211b"), droop=0.05, curl=0.04)
    return k.finish("zebra", 0.7, 0.35)


# -- giraffe -----------------------------------------------------------------------------------------------------------------
def giraffe():
    """Reticulated giraffe, 4.9 m to its horns, 3.0 m at the withers: short sloping trunk on long legs, neck of 2 m with a short stiff mane, jagged brown patches
    between cream lines, pale shins, long face with dark lips, two horns with black tufts."""
    k = Beast(95)
    legs = [[(0.52, 0.17, 2.30, 0.27), (0.56, 0.20, 1.85, 0.155), (0.62, 0.19, 1.16, 0.085), (0.63, 0.19, 1.02, 0.080), (0.64, 0.19, 0.60, 0.050), (0.64, 0.19, 0.20, 0.060), (0.70, 0.19, 0.07, 0.066)],
            [(0.48, -0.17, 2.30, 0.27), (0.42, -0.20, 1.85, 0.155), (0.38, -0.19, 1.16, 0.085), (0.36, -0.19, 1.02, 0.080), (0.28, -0.19, 0.60, 0.050), (0.22, -0.19, 0.20, 0.060), (0.28, -0.19, 0.07, 0.066)],
            [(-0.72, 0.15, 2.18, 0.31), (-0.62, 0.19, 1.80, 0.195), (-0.86, 0.17, 1.22, 0.092), (-0.92, 0.17, 1.08, 0.078), (-0.94, 0.17, 0.60, 0.050), (-0.96, 0.17, 0.20, 0.060), (-0.90, 0.17, 0.07, 0.066)],
            [(-0.70, -0.15, 2.18, 0.31), (-0.54, -0.19, 1.80, 0.195), (-0.66, -0.17, 1.22, 0.092), (-0.71, -0.17, 1.08, 0.078), (-0.62, -0.17, 0.60, 0.050), (-0.58, -0.17, 0.20, 0.060), (-0.52, -0.17, 0.07, 0.066)]]
    neck = np.array([(0.50, 0, 2.55, 0.40), (0.78, 0, 2.95, 0.285), (1.02, 0, 3.45, 0.215), (1.20, 0, 3.98, 0.170), (1.33, 0, 4.42, 0.145)])
    poll, tilt = np.array((1.30, 0, 4.63)), 24.0
    here = lambda P: turned(P, poll, y=tilt)

    def head(q):
        F = folded(q)
        d = ell(q, (0.10, 0, -0.10), (0.17, 0.115, 0.135))
        d = smin(d, chain(q, [(0.12, 0, -0.10, 0.100), (0.34, 0, -0.125, 0.070), (0.54, 0, -0.165, 0.052), (0.66, 0, -0.185, 0.056)]), 0.07)
        d = smin(d, chain(q, [(0.12, 0, -0.215, 0.060), (0.36, 0, -0.205, 0.038), (0.62, 0, -0.222, 0.034)]), 0.05)
        d = smin(d, ell(F, (0.14, 0.055, -0.170), (0.13, 0.045, 0.10)), 0.05)
        d = smin(d, ell(q, (0.675, 0, -0.195), (0.058, 0.058, 0.052)), 0.03)
        d = smin(d, ell(F, (0.215, 0.100, -0.085), (0.065, 0.026, 0.030)), 0.03)
        d = smin(d, ell(q, (0.225, 0, -0.018), (0.075, 0.036, 0.048)), 0.05)  # the bump of the forehead
        d = smin(d, cone(F, (0.055, 0.050, 0.0), (-0.03, 0.078, 0.185), 0.036, 0.027), 0.035)  # horns
        d = smin(d, ell(F, (-0.034, 0.080, 0.192), (0.032, 0.032, 0.026)), 0.012)
        return smax(d, -ell(F, (0.700, 0.030, -0.168), (0.024, 0.010, 0.011)), 0.012)

    def body(P):
        d = barrel(P, [(-1.10, 2.32, 2.05, 0.10), (-1.02, 2.46, 1.92, 0.24), (-0.72, 2.60, 1.78, 0.34), (-0.25, 2.70, 1.72, 0.385), (0.20, 2.88, 1.80, 0.37), (0.52, 2.98, 1.98, 0.31), (0.80, 2.86, 2.18, 0.20), (0.92, 2.70, 2.35, 0.08)], 2.15)
        for q in legs:
            d = smin(d, limb_at(P, q), 0.12)
        d = smin(d, limb_at(P, neck, flat=0.70), 0.16)
        d = smin(d, within(P, (1.1, -0.2, 4.2), (2.05, 0.2, 4.9), lambda p: head(here(p))), 0.07)
        for q in legs:
            x, y = q[-1][:2]
            d = smin(d, cone(P, (x + 0.03, y, 0.0), (x, y, 0.09), 0.088, 0.066), 0.012)
        return smax(d, -P[:, 2], 0.008)

    def tone(P, N):
        x, y, z = P.T
        q = here(P)
        _, s = limb(P, neck)
        up = ease((z - 2.9) / 0.5)
        low = ease((1.75 - z) / 0.9)
        on = ease((0.030 - head(q)) / 0.04 + 0.5) * (z > 4.1)
        out = np.zeros(len(P))
        warp = np.column_stack([fbm(P, 3.2, i) for i in (1, 2, 3)]) * 0.035
        tone_ = np.zeros(len(P))
        for size, share in ((4.6, (1 - low) * (1 - on)), (7.4, low * (1 - on)), (17.0, on)):
            a, b, who = cells(P + warp, size, 11, (1, 1, 1 - 0.28 * (size < 5)), 0.80)
            gap = 0.085 + 0.10 * low + 0.22 * on
            out += share * ease((b - a - gap) / 0.045 + 0.5)
            tone_ += share * (0.85 + 0.35 * who) * (0.80 + 0.35 * a)
        fade = ease((z - 0.78) / 0.45) * (1 - 0.92 * on * ease((q[:, 0] - 0.10) / 0.18)) * (1 - 0.7 * (N[:, 2] < -0.6) * (z > 1.5) * (z < 2.3))
        out = out * fade
        c = paint("#e2cfa6", ("#efe4cb", np.maximum(on * 0.75, 0.4 * (z < 1.0))), ("#b98f5c", (1 - fade) * 0.18 * (z < 1.3)))
        brown = paint("#6d4222", ("#4d2d18", np.clip(fbm(P, 1.1, 5) + 0.35, 0, 1) * 0.7), ("#80532f", low * 0.6)) * tone_[:, None]
        c = c * (1 - out)[:, None] + brown * out[:, None]
        lips = ease((q[:, 0] - 0.545) / 0.09) * on
        horn = ease((q[:, 2] - 0.135) / 0.03) * on
        nose = on * ease((q[:, 0] - 0.20) / 0.14) * ease((q[:, 2] + 0.145 + 0.10 * (q[:, 0] - 0.2)) / 0.04)
        socket = np.exp(-((np.hypot(q[:, 0] - 0.225, (q[:, 2] + 0.106) * 1.4) / 0.055) ** 4)) * (np.abs(y) > 0.05) * on
        c = paint(c, ("#a98a66", on * 0.35), ("#8a6a4a", nose * 0.75), ("#4a372b", socket * 0.75), ("#4c3a31", lips * 0.9), ("#17110d", horn), ("#3a3028", (z < 0.095) * 0.95))
        c = paint(c, ("#1a1210", np.exp(-(((q[:, 2] + 0.205 + 0.0 * q[:, 0]) / 0.006) ** 2)) * (q[:, 0] > 0.42) * on * 0.8))
        return c * (0.93 + 0.12 * fbm(P, 20, 9))[:, None]
    lo, hi = (-1.22, -0.48, -0.02), (2.08, 0.48, 4.92)
    k.body(body, lo, hi, 0.0165, tone, "fur", far=2.8, keep=1.0, far_keep=0.9, head=(2, 4.18, 0.0090))
    W = lambda p: back_to(p, poll, tilt)

    def rest():
        for s in (-1, 1):
            k.eye_on(body, W((0.222, 0, -0.105)), W((0.22, 1.0 * s, -0.03)) - poll, 0.034, ("#3a2412", "#120a06"), 0.55, 1.5, lid="#2a1d15", lids=1.0, sunk=0.40)
            k.ear(W((0.00, 0.085 * s, -0.045)), W((-0.42, 1.0 * s, 0.22)) - poll, W((0.9, 0.35 * s, 0.0)) - poll, 0.255, 0.115, "#dccba6", "#cbb898", 0.5, 0.25, edge="#a88b62")
    k.twins(rest)
    d = np.random.default_rng(9)
    from sculpt_kit import smooth_path
    line = np.array([onto(body, q[:3], unit(np.cross((0, 1.0, 0), t)) * -1) for q, t in zip(smooth_path(neck, 6), np.gradient(smooth_path(neck, 6)[:, :3], axis=0))])
    n = 2200
    t, s = d.random(n), np.linspace(0, 1, len(line))
    root = np.stack([np.interp(t, s, line[:, i]) for i in range(3)], -1)
    g = np.gradient(line, axis=0)
    nrm = unit(np.stack([np.interp(t, s, v) for v in (-g[:, 2], np.zeros(len(line)), g[:, 0])], -1))
    root[:, 1] += d.normal(0, 0.012, n)
    k.locks(root - nrm * 0.02, nrm + np.column_stack([d.normal(0, 0.12, n), d.normal(0, 0.12, n), d.normal(0.25, 0.1, n)]), d.uniform(0.075, 0.115, n), 0.018, ("#7a4421", "#5e3318", "#8f5a30"), droop=0.0, curl=0.012, out=np.column_stack([np.zeros(n), np.sign(root[:, 1]), 0.3 * np.ones(n)]))
    k.tube(smooth_path(np.array([(-1.06, 0, 2.34), (-1.17, 0, 2.18), (-1.21, 0.01, 1.85), (-1.20, 0.03, 1.50)]), 6), 0.024, "#b98f5c", "fur", 10)
    n = 260
    k.locks(np.column_stack([-1.20 + d.normal(0, 0.014, n), 0.03 + d.normal(0, 0.014, n), d.uniform(1.44, 1.62, n)]), np.column_stack([d.normal(0, 0.14, n), d.normal(0, 0.14, n), -np.ones(n)]), d.uniform(0.35, 0.62, n), 0.016, ("#17110d", "#251a14"), droop=0.05, curl=0.05)
    return k.finish("giraffe", 0.7, 0.6)


# -- lion --------------------------------------------------------------------------------------------------------------------
def lion():
    """Lion, a male standing: 1.15 m at the shoulder, 1.95 m from nose to rump, 0.9 m of tail with a dark tuft. Lean tawny body, heavy paws, wide square muzzle with
    a white chin, amber eyes, mane of long strands, gold round the face and dark brown on the chest."""
    k = Beast(97)
    legs = [[(0.42, 0.16, 0.86, 0.165), (0.42, 0.19, 0.62, 0.105), (0.47, 0.17, 0.36, 0.072), (0.49, 0.17, 0.12, 0.060), (0.53, 0.17, 0.055, 0.070)],
            [(0.40, -0.16, 0.86, 0.165), (0.34, -0.19, 0.62, 0.105), (0.28, -0.17, 0.36, 0.072), (0.22, -0.17, 0.12, 0.060), (0.26, -0.17, 0.055, 0.070)],
            [(-0.66, 0.13, 0.82, 0.190), (-0.52, 0.18, 0.60, 0.135), (-0.72, 0.16, 0.36, 0.062), (-0.80, 0.155, 0.27, 0.050), (-0.76, 0.155, 0.10, 0.052), (-0.71, 0.155, 0.052, 0.064)],
            [(-0.64, -0.13, 0.82, 0.190), (-0.44, -0.18, 0.60, 0.135), (-0.54, -0.16, 0.36, 0.062), (-0.62, -0.155, 0.27, 0.050), (-0.51, -0.155, 0.10, 0.052), (-0.46, -0.155, 0.052, 0.064)]]
    poll, tilt, turn = np.array((0.80, 0, 1.24)), 8.0, 0.0
    here = lambda P: turned(P, poll, y=tilt)

    def head(q):
        F = folded(q)
        d = ell(q, (0.10, 0, -0.03), (0.165, 0.130, 0.130))
        d = smin(d, chain(q, [(0.14, 0, -0.015, 0.085), (0.26, 0, -0.045, 0.060), (0.345, 0, -0.065, 0.045)]), 0.05)  # bridge of the nose
        d = smin(d, ell(F, (0.305, 0.044, -0.098), (0.088, 0.060, 0.056)), 0.035)  # the two pads of the muzzle
        d = smin(d, ell(q, (0.262, 0, -0.158), (0.098, 0.064, 0.046)), 0.045)  # chin
        d = smin(d, ell(F, (0.16, 0.085, -0.095), (0.10, 0.055, 0.075)), 0.05)  # cheek
        d = smin(d, ell(F, (0.215, 0.074, 0.040), (0.042, 0.040, 0.020)), 0.035)  # brow
        d = smax(d, -ell(F, (0.268, 0.092, 0.002), (0.030, 0.026, 0.017)), 0.030)
        d = smin(d, ell(q, (0.375, 0, -0.063), (0.020, 0.040, 0.025)), 0.012)  # nose leather
        d = smax(d, -ell(F, (0.390, 0.022, -0.068), (0.014, 0.010, 0.009)), 0.006)
        d = smax(d, -cone(q, (0.395, 0, -0.085), (0.380, 0, -0.128), 0.004, 0.004), 0.008)
        mouth = np.hypot(np.minimum(q[:, 0] - 0.215, 0), q[:, 2] + 0.140 + 0.9 * np.minimum(F[:, 1], 0.05) * 0.45) - 0.004
        return smax(d, -mouth, 0.007)

    def body(P):
        d = barrel(P, [(-0.93, 0.98, 0.80, 0.06), (-0.86, 1.05, 0.70, 0.135), (-0.62, 1.085, 0.60, 0.190), (-0.25, 1.045, 0.555, 0.195), (0.10, 1.06, 0.50, 0.205), (0.38, 1.13, 0.52, 0.200), (0.58, 1.12, 0.62, 0.150), (0.68, 1.05, 0.75, 0.07)], 2.2)
        for q in legs:
            d = smin(d, limb_at(P, q), 0.075)
        d = smin(d, chain(P, [(0.40, 0, 0.95, 0.20), (0.62, 0, 1.10, 0.165), (0.82, 0, 1.20, 0.13)]), 0.10)
        d = smin(d, within(P, (0.72, -0.2, 0.95), (1.28, 0.2, 1.44), lambda p: head(here(p)), 0.2), 0.04)
        for q in legs:
            x, y = q[-1][:2]
            def paw(p, x=x, y=y):
                e = ell(p, (x + 0.015, y, 0.045), (0.100, 0.072, 0.055))
                for i in (-1.5, -0.5, 0.5, 1.5):
                    e = smin(e, ell(p, (x + 0.085 - 0.012 * i * i, y + 0.036 * i, 0.038), (0.042, 0.021, 0.036)), 0.010)
                return e
            d = smin(d, within(P, (x - 0.1, y - 0.08, 0), (x + 0.14, y + 0.08, 0.1), paw, 0.2), 0.02)
        d = smin(d, limb_at(P, [(-0.90, 0, 0.95, 0.045), (-1.05, 0, 0.80, 0.030), (-1.14, 0.03, 0.55, 0.022), (-1.24, 0.07, 0.36, 0.018), (-1.40, 0.10, 0.31, 0.016)]), 0.05)
        return smax(d, -P[:, 2], 0.006)

    def tone(P, N):
        q = here(P)
        F = folded(q)
        on = ease((0.03 - head(q)) / 0.04 + 0.5) * (q[:, 0] > -0.02)
        c = paint("#9a7040", ("#b58c56", np.clip(0.4 + fbm(P, 2.5, 1), 0, 1) * 0.6), ("#8a6236", np.clip(N[:, 2] - 0.35, 0, 1) * 0.6), ("#d9c09a", np.clip(-N[:, 2] - 0.1, 0, 1) * 0.75), ("#d2b58a", ease((0.42 - P[:, 2]) / 0.3) * 0.35))
        under = ease((P[:, 0] - 0.22) / 0.16) * (1 - on) * ease((P[:, 2] - 0.62) / 0.12)
        c = paint(c, ("#4a2e19", under * 0.9))
        pale = np.maximum(ease((-0.085 - q[:, 2]) / 0.03 + 0.3) * (q[:, 0] > 0.20), np.exp(-((np.hypot(q[:, 0] - 0.255, (q[:, 2] + 0.034) * 1.6) / 0.026) ** 2)) * (F[:, 1] > 0.05) * 0.6)
        chin = ease((-0.135 - q[:, 2]) / 0.02) * (q[:, 0] > 0.15)
        spots = 0.0
        for i in range(4):
            for j in range(3):
                spots = spots + np.exp(-((np.hypot(q[:, 0] - (0.335 - 0.022 * i), q[:, 2] + 0.088 + 0.014 * j) / 0.0042) ** 2)) * (F[:, 1] > 0.02)
        leather = np.exp(-((np.linalg.norm((q - (0.383, 0, -0.060)) / (0.022, 0.034, 0.024), axis=1)) ** 4))
        line = np.maximum(np.exp(-(((q[:, 2] + 0.140 + 0.40 * np.minimum(F[:, 1], 0.05)) / 0.006) ** 2)) * (q[:, 0] > 0.20) * (F[:, 1] < 0.085), np.exp(-((q[:, 1] / 0.004) ** 2)) * (q[:, 0] > 0.36) * (q[:, 2] < -0.08) * (q[:, 2] > -0.145))
        rim = np.exp(-((np.hypot(q[:, 0] - 0.254 + 0.4 * q[:, 2], (q[:, 2] - 0.002) * 1.9) / 0.030) ** 4)) * (F[:, 1] > 0.045)
        c = paint(c, ("#a67d4c", on * 0.6), ("#7a5630", on * 0.55 * np.exp(-((F[:, 1] / 0.030) ** 2)) * ease((q[:, 2] + 0.06) / 0.05)), ("#dccba8", pale * on * 0.85), ("#dfd2ba", chin * on * 0.9), ("#33241c", np.clip(spots, 0, 1) * on * 0.8), ("#241814", rim * on * 0.75), ("#4a2c26", leather * on), ("#170f0c", line * on * 0.95))
        gap = 0.0
        for g in legs:
            x, y = g[-1][:2]
            for i in (-1, 0, 1):
                gap = gap + np.exp(-(((P[:, 1] - y - 0.036 * i) / 0.0045) ** 2)) * (P[:, 0] > x + 0.05) * (P[:, 0] < x + 0.16) * (P[:, 2] < 0.075)
        return paint(c, ("#3e2a1a", np.clip(gap, 0, 1) * 0.7)) * (0.92 + 0.14 * fbm(P, 34, 9))[:, None]
    lo, hi = (-1.50, -0.34, -0.02), (1.30, 0.34, 1.46)
    k.body(body, lo, hi, 0.0125, tone, "fur", far=2.6, far_keep=0.8, head=(0, 0.84, 0.0060))
    W = lambda p: back_to(p, poll, tilt)

    def rest():
        for s in (-1, 1):
            k.eye_on(body, W((0.17, 0.066 * s, 0.002)), W((1.0, 0.34 * s, 0.02)) - poll, 0.0215, ("#c98b2c", "#6b3f10"), 0.30, sharp=0.9, lid="#2a1b13", lids=0.8, sunk=0.55)
            k.ear(W((0.045, 0.098 * s, 0.070)), W((-0.15, 0.62 * s, 0.85)) - poll, W((0.9, 0.42 * s, -0.10)) - poll, 0.100, 0.115, "#4a321e", "#a98a62", 0.45, 1.0, edge="#b98f5c")
            if not k.coarse:
                for i in range(9):
                    a = np.array(W((0.335 - 0.02 * (i % 4), 0.080 * s, -0.095 - 0.012 * (i // 3))))
                    w = unit(W((0.12 - 0.05 * (i % 4), s, -0.10 * (i // 3) + 0.02)) - poll)
                    k.tube(np.array([a, a + w * 0.08, a + w * 0.17 - UP * 0.03]), 0.0011, "#efe8da", "paint", 4)
    k.twins(rest)
    # the mane: rings of strands from round the face back to the shoulders and down the chest
    d = np.random.default_rng(11)
    n = 8000
    t = d.random(n) ** 1.05
    a = d.uniform(-math.pi, math.pi, n)
    axis = np.array([(0.975, 0, 1.205), (0.87, 0, 1.20), (0.70, 0, 1.13), (0.52, 0, 1.00), (0.36, 0, 0.92)])
    s = np.linspace(0, 1, len(axis))
    c = np.stack([np.interp(t, s, axis[:, i]) for i in range(3)], -1)
    ax = unit(axis[0] - axis[-1])
    side = np.array((0, 1.0, 0))
    upw = np.cross(ax, side) * -1
    upw = upw if upw[2] > 0 else -upw
    way = side * np.sin(a)[:, None] + upw * np.cos(a)[:, None]
    root = onto(body, c, way, 0.45)
    down = 0.5 - 0.5 * np.cos(a)  # 1 under the throat
    keep = ~((t > 0.72) & (down < 0.35) & (d.random(n) < 0.6))
    lie = way * (0.62 - 0.30 * t)[:, None] - ax * (0.60 + 0.35 * t)[:, None] - UP * (0.25 + 0.45 * down)[:, None] + d.normal(0, 0.16, (n, 3))
    front = ease((0.16 - t) / 0.16)
    lie += way * front[:, None] * 0.35 + ax * front[:, None] * 0.05
    long = (0.105 + 0.17 * np.sin(np.clip(t, 0, 1) * math.pi * 0.8) + 0.12 * down) * d.uniform(0.75, 1.2, n)
    dark = np.clip(1.25 * (t - 0.22) + 0.35 * down + d.normal(0, 0.13, n), 0, 1)
    for lo_, hi_, pal in ((-1, 0.22, ("#b98a4c", "#c99c5e", "#a5753c")), (0.22, 0.50, ("#8f6130", "#a5753c", "#744a24")), (0.50, 0.78, ("#5e3c20", "#744a24", "#4a2e19")), (0.78, 2, ("#35221a", "#4a2e19", "#271914"))):
        pick = keep & (dark > lo_) & (dark <= hi_)
        k.locks(root[pick] - way[pick] * 0.02, lie[pick], long[pick], 0.0245, pal, droop=0.34, curl=0.05, rows=5, out=way[pick], keep=0.2)
    n = 240
    k.locks(np.array((-1.39, 0.10, 0.31)) + d.normal(0, 0.014, (n, 3)), np.column_stack([-np.ones(n), d.normal(0.1, 0.3, n), d.normal(-0.2, 0.3, n)]), d.uniform(0.09, 0.16, n), 0.014, ("#2a1b13", "#3f2a1c"), droop=0.2)
    return k.finish("lion", 0.7, 0.3)


# -- the gate ----------------------------------------------------------------------------------------------------------------
def shadow_of(animal, high, step=0.02):
    """The outline of one of our animals seen from its side, as closed drawings (x, z) `high` metres tall, feet at 0, middle at 0."""
    from skimage.measure import find_contours

    class Got(Exception):
        pass

    def stop(self, field, lo, hi, *_, **more):
        raise Got(more.get("plain") or field, lo, hi)
    kept, Beast.body = Beast.body, stop
    try:
        animal()
    except Got as got:
        field, lo, hi = got.args
    finally:
        Beast.body = kept
    x, z = np.arange(lo[0], hi[0], step), np.arange(lo[2], hi[2], step)
    X, Z = np.meshgrid(x, z, indexing="ij")
    d = np.full(X.shape, 9.0)
    for y in np.linspace(lo[1] * 0.8, hi[1] * 0.8, 19):
        d = np.minimum(d, evaluate(field, np.column_stack([X.ravel(), np.full(X.size, y), Z.ravel()])).reshape(X.shape))
    size = high / (z[(d < 0).any(0)].max())
    mid = (x[(d < 0).any(1)].min() + x[(d < 0).any(1)].max()) / 2
    loops = []
    for c in find_contours(np.pad(d, 1, constant_values=9.0), 0.0):
        p = np.column_stack([np.interp(c[:, 0] - 1, np.arange(len(x)), x) - mid, np.interp(c[:, 1] - 1, np.arange(len(z)), z)])[:-1]
        area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) / 2
        if abs(area) > 0.02:
            loops.append(((p if area > 0 else p[::-1])[::3] * size, abs(area)))
    loops.sort(key=lambda q: -q[1])
    return loops[0][0], [q[0] for q in loops[1:]]


def zoo_gate():
    """Entrance of a zoo, 12.5 m wide, 7.4 m to the giraffe's horns: two piers of field stone 4.3 m high carry two peeled logs; between them carved letters, above them our
    animals cut out of rusted steel. Iron leaves stand open; a ticket hut under shakes on one side, a map under its little roof among plants on the other."""
    from legend_kit import Legend
    from hamlet_kit import SHAKE
    from mathutils import Matrix
    k = Legend(99)
    rnd = k.rnd
    stones = ("#8f8371", "#a09480", "#7b7164", "#998a72", "#6f675d", "#aa9d86")

    def pier(cx, cy, w, d, high, cap=True):
        k.box((cx, cy, high / 2), (w - 0.10, d - 0.10, high), "#6a6258", "rubble", 0)
        for side in range(4):
            run, out = (w, d) if side % 2 == 0 else (d, w)
            z = 0.0
            row = 0
            while z < high - 0.05:
                h = min(rnd.uniform(0.17, 0.33), high - z)
                h = high - z if high - z - h < 0.12 else h
                x = -run / 2
                corner = 0.30 if (row + side) % 2 else 0.52
                while x < run / 2 - 0.02:
                    long = corner if x == -run / 2 else rnd.uniform(0.22, 0.58)
                    if run / 2 - x - long < 0.16:
                        long = run / 2 - x
                    a = math.radians(90 * side)
                    p = np.array((x + long / 2, -out / 2 + 0.03 - rnd.uniform(0, 0.03)))
                    q = (cx + p[0] * math.cos(a) - p[1] * math.sin(a), cy + p[0] * math.sin(a) + p[1] * math.cos(a))
                    k.box((*q, z + h / 2), (long - 0.022, 0.16, h - 0.022), stones[rnd.integers(6)], "stone", 0.022, ("Z", 90 * side + rnd.uniform(-1.2, 1.2)), 0.16)
                    x += long
                z += h
                row += 1
        if cap:
            k.box((cx, cy, high + 0.07), (w + 0.18, d + 0.18, 0.14), "#b0a48c", "stone", 0.025)

    def log(a, b, r, color="#8a6a48"):
        t = np.linspace(0, 1, 15)[:, None]
        path = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
        path[1:-1] += rnd.normal(0, 0.012, (13, 3))
        k.tube(path, r * (1 + 0.05 * np.sin(t[:, 0] * 9 + a[2]) - 0.08 * t[:, 0]), color, "wood", 16)
        for end, way in ((path[0], path[0] - path[1]), (path[-1], path[-1] - path[-2])):
            k.lathe([(0, r * 0.93), (0.012, r * 0.86), (0.014, 0.001)], end, "#c9a878", "wood", "X" if way[0] > 0 else "X", 14) if way[0] > 0 else k.lathe([(-0.014, 0.001), (-0.012, r * 0.86), (0, r * 0.93)], end, "#c9a878", "wood", "X", 14)
    for s in (-1, 1):
        pier(2.95 * s, 0, 1.35, 1.35, 4.2)
        for y in (-0.36, 0.36):  # iron shoes that hold the posts of the lintel
            k.box((2.95 * s, y, 4.23), (0.36, 0.30, 0.18), "#2b2d2f", "cast", 0.01)
            log((2.95 * s, y, 4.2), (2.95 * s, y, 5.92), 0.13) if False else k.tube(np.array([(2.95 * s, y, 4.15), (2.95 * s, y, 5.0), (2.95 * s, y, 5.95)]), 0.13, "#7e6040", "wood", 14)
    for y in (-0.36, 0.36):
        log((-4.05, y, 4.62), (4.05, y, 4.66), 0.165)
        log((-3.85, y, 5.86), (3.85, y, 5.83), 0.145, "#94734e")
    for x in np.linspace(-3.6, 3.6, 7):  # cross pieces
        k.tube(np.array([(x, -0.52, 6.00), (x, 0.52, 6.00)]), 0.055, "#7e6040", "wood", 10)
    for s in (-1, 1):  # rope lashings
        for z, r in ((4.64, 0.18), (5.85, 0.16)):
            for i in range(6):
                k.lathe([(-0.014, r), (0.0, r + 0.016), (0.014, r)], (2.95 * s + 0.032 * (i - 2.5), -0.36, z), "#b79a68", "cloth", "X", 14)
    k.box((0, -0.545, 5.26), (5.75, 0.07, 0.94), "#5b4129", "board", 0.012)
    k.box((0, -0.585, 5.70), (5.85, 0.06, 0.07), "#8a6a48", "wood", 0.01)
    k.box((0, -0.585, 4.82), (5.85, 0.06, 0.07), "#8a6a48", "wood", 0.01)
    k.text("MELODY ZOO", 0, -0.59, 4.98, 0.56, "#e9d9b0", "paint", 0.07)
    for x in (-2.0, 0.0, 2.0):  # small lamps over the letters
        k.tube(np.array([(x, -0.58, 5.74), (x, -0.78, 5.90), (x, -0.94, 5.84)]), 0.014, "#2b2d2f", "steel", 7)
        k.lathe([(-0.07, 0.075), (0.02, 0.030), (0.05, 0.022)], (x, -0.95, 5.83), "#2b2d2f", "paint", "Z", 14)
        k.dome((x, -0.95, 5.77), (0.05, 0.05, 0.03), "#ffe2a0", "lamp", 10, 4, (0, 0, -1))
    up = lambda x, y, z: Matrix(((1, 0, 0, x), (0, 0, -1, y), (0, 1, 0, z), (0, 0, 0, 1)))
    for animal, x, high, flip in ((elephant, -1.55, 1.05, 1), (giraffe, 0.55, 1.55, 1), (zebra, 1.90, 0.72, 1), (lion, -3.05, 0.55, -1)):
        loop, holes = shadow_of(animal, high, 0.02 if animal is not giraffe else 0.03)
        if flip < 0:
            loop, holes = loop[::-1] * (-1, 1), [h[::-1] * (-1, 1) for h in holes]
        k.plate(loop, 0.025, "#6b3d25", "cast", up(x, -0.36, 5.985), holes)
    # the leaves of the gate, folded back inward
    for s in (-1, 1):
        def leaf_(s=s):
            w = 2.12
            for z in (0.16, 1.15, 2.35):
                k.box((w / 2, 0, z), (w, 0.035, 0.06), "#23282a", "cast", 0.006)
            for x in (0.02, w - 0.02):
                k.box((x, 0, 1.32), (0.06, 0.06, 2.50), "#23282a", "cast", 0.006)
            for i in range(1, 17):
                x = w * i / 17
                top = 2.35 + 0.42 * math.sin(math.pi * i / 17)
                k.tube(np.array([(x, 0, 0.10), (x, 0, top)]), 0.011, "#23282a", "cast", 6, False)
                k.lathe([(0, 0.020), (0.03, 0.026), (0.13, 0.001)], (x, 0, top), "#b8923c", "cast", "Z", 8)
            k.lathe([(-0.02, 0.24), (0.02, 0.24), (0.02, 0.21), (-0.02, 0.21), (-0.02, 0.24)], (w / 2, 0, 1.75), "#b8923c", "cast", "Y", 26)
        k.place(leaf_, (2.24 * s, 0.35, 0), 90 + 12 * s if s < 0 else 90 - 12)
    # lanterns on the piers
    for s in (-1, 1):
        k.place(lambda: k.lantern(0, 0, 0, 1.5), (2.95 * s, -0.70, 2.75))
    # wings: a low stone wall with a fence of split pales
    for a, b in ((-6.25, -5.85), (3.65, 6.25)):
        L = b - a
        k.on(a, -0.18, 0, lambda L=L: k.block(0, L, 0, 0.36, 0, 0.82, "#8a7f6d", "rubble"))
        k.box(((a + b) / 2, 0, 0.87), (L + 0.06, 0.46, 0.10), "#a99d86", "stone", 0.02)
        for i in range(int(L / 0.145)):
            h = rnd.uniform(1.05, 1.25)
            k.box((a + 0.08 + i * 0.145, 0.02 + rnd.normal(0, 0.008), 0.9 + h / 2), (0.115, 0.045, h), ("#6d5236", "#7e6040", "#5f4830")[rnd.integers(3)], "wood", 0.01, ("Y", rnd.uniform(-1.2, 1.2)), 0.1)
        for z in (1.2, 1.85):
            k.box(((a + b) / 2, 0.08, z), (L, 0.06, 0.09), "#5f4830", "wood", 0.008)
    # the ticket hut
    x0, x1, y0, y1 = -5.85, -3.68, -0.95, 0.95
    hatch, door = (0.50, 1.72, 1.05, 1.95), (0.55, 1.35, 0.1, 2.0)
    k.on(x0, y0, 0, lambda: (k.wall(x1 - x0, 0.0, 2.45, [hatch], "#7c6244", "batten", 0.10, ("#5a4530", "wood")),
                              k.window(*hatch, y=0.10, cols=2, frame="#e6dcc0", rooms=1, high=2.6),
                              k.box((1.11, -0.17, 1.02), (1.46, 0.42, 0.055), "#a5834f", "wood", 0.012),
                              k.box((1.085, -0.03, 2.20), (1.36, 0.045, 0.25), "#27433a", "paint", 0.01), k.text("TICKETS", 1.085, -0.06, 2.125, 0.15, "#efe6cf", "paint", 0.015)))
    k.on(x1, y0, 90, lambda: k.wall(y1 - y0, 0.0, 2.45, [], "#7c6244", "batten", 0.10, ("#5a4530", "wood")))
    k.on(x1, y1, 180, lambda: (k.wall(x1 - x0, 0.0, 2.45, [door], "#7c6244", "batten", 0.10, ("#5a4530", "wood")), k.planks(*door, "#4d5b3c", 0.08)))
    k.on(x0, y1, 270, lambda: k.wall(y1 - y0, 0.0, 2.45, [], "#7c6244", "batten", 0.10, ("#5a4530", "wood")))
    for x in (x0, x1):
        for y in (y0, y1):
            k.tube(np.array([(x, y, 0), (x, y, 1.2), (x, y, 2.5)]), 0.085, "#6a4f34", "wood", 12)
    k.hip_roof(x0 - 0.42, x1 + 0.16, y0 - 0.45, y1 + 0.45, [(0, 2.40), (1.30, 3.55)], SHAKE, 0.22, 0.17, 0.02, 0.10)
    # the map on the other side, among plants
    for x in (4.05, 5.75):
        k.tube(np.array([(x, -0.75, 0), (x, -0.75, 1.0), (x, -0.75, 2.15)]), 0.06, "#6a4f34", "wood", 12)
    k.box((4.90, -0.75, 1.48), (1.62, 0.06, 1.02), "#5b4129", "wood", 0.01)
    k.box((4.90, -0.79, 1.48), (1.50, 0.02, 0.90), "#cfd8a8", "paint", 0.004)
    for i in range(9):  # paths, ponds, pens
        x, z = 4.90 + rnd.uniform(-0.6, 0.6), 1.45 + rnd.uniform(-0.28, 0.26)
        k.dome((x, -0.800, z), (rnd.uniform(0.07, 0.16), rnd.uniform(0.05, 0.10), 0.003), ("#7fa35c", "#5f9ab0", "#d8b878", "#8fb46a")[i % 4], "paint", 14, 2, (0, -1, 0))
    for a, b in (((4.2, 1.15), (5.1, 1.55)), ((5.1, 1.55), (5.6, 1.25)), ((5.1, 1.55), (4.7, 1.82))):
        k.tube(np.array([(a[0], -0.803, a[1]), (b[0], -0.803, b[1])]), 0.010, "#f4eddc", "paint", 5)
    for s in (-1, 1):
        k.box((4.90, -0.75 + 0.17 * s, 2.24), (1.95, 0.44, 0.04), "#6d5236", "wood", 0.008, ("X", -28 * s))
    for x, y, r, h in ((3.95, -0.45, 0.30, 0.55), (4.55, -0.42, 0.36, 0.60), (5.25, -0.42, 0.34, 0.75), (5.95, -0.50, 0.32, 0.60), (6.0, 0.45, 0.35, 0.9), (4.4, 0.5, 0.36, 0.8), (-6.05, -0.5, 0.26, 0.6), (-2.1, 0.0, 0.0, 0)):
        if r:
            k.shrub(x, y, 0, r, h)
    for x, y in ((3.8, -0.95), (4.5, -1.05), (5.3, -1.0), (5.95, -0.95), (-6.1, -0.9), (3.7, 0.9), (5.3, 0.8)):
        k.grass(x, y, 0, rnd.uniform(0.6, 1.0))
        k.rock(x + 0.25, y - 0.05, 0.05, rnd.uniform(0.09, 0.17))
    k.box((0, 0, 0.02), (4.5, 3.0, 0.04), "#9a8f7c", "stone", 0)
    return k.done("zoo_gate", 1.2)


MODELS = {"zoo_gate": zoo_gate, "savanna_elephant": elephant, "zebra": zebra, "giraffe": giraffe, "lion": lion}
if __name__ == "__main__":
    raise SystemExit(build_architecture.run(MODELS))
