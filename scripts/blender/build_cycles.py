"""People on bicycles, at real size (bpy 5): what a town has more of than buses. Own designs, no make, nobody's face.

    ~/.venvs/bpy/bin/python scripts/blender/build_cycles.py --out <scratch> [--only bicycle,bicycle_basket]

- `bicycle`: a town bicycle with a straight frame, mudguards, lamps and a rack with a satchel; somebody in a jacket and a helmet
- `bicycle_basket`: a Dutch roadster one steps through, chain case, skirt guard, wicker basket with bread and flowers; somebody in a long coat and a scarf

Sizes: wheels of 0.70 m, 1.10 m between the axles, saddle at 0.94, grips at 1.08, rider 1.72 m tall. The frame takes the colour of the app (matter `livery`). A leg is drawn by its two bones: hip and pedal are
known, the knee follows (`knee`), so a foot is always on its pedal. Nose toward +X, wheels on z = 0.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as ba  # noqa: E402
import numpy as np  # noqa: E402
from sculpt_kit import Sculpt, chain, ell, smin  # noqa: E402

R, REAR, FRONT, CRANK = 0.35, -0.52, 0.58, np.array((-0.07, 0.0, 0.29))
CHROME, BLACK, TAN = "#b9bdc0", "#17181a", "#7a4d2c"


def wheel(k: Sculpt, x: float, spokes: int = 28) -> None:
    w = 0.019
    ring = [(w * math.cos(a), R - w + w * math.sin(a)) for a in np.linspace(0, math.tau, 11)]
    k.ranked(0, lambda: k.lathe(ring, (x, 0, R), "#1a1a1b", "rubber", "Y", 56))
    rim = R - 2 * w
    k.lathe([(0.012, rim + 0.004), (0.013, rim - 0.012), (0, rim - 0.018), (-0.013, rim - 0.012), (-0.012, rim + 0.004)], (x, 0, R), CHROME, "steel", "Y", 56)
    k.lathe([(0.045, 0.0), (0.045, 0.024), (0.03, 0.016), (-0.03, 0.016), (-0.045, 0.024), (-0.045, 0.0)], (x, 0, R), CHROME, "steel", "Y", 16)

    def fan():
        for i in range(spokes):                                                          # crossed, from one flange then the other, as wheels are laced
            a, s = i * math.tau / spokes, 1 if i % 2 else -1
            b = a + (0.9 if i % 4 < 2 else -0.9)
            k.bar((x + 0.022 * math.cos(b), s * 0.036, R + 0.022 * math.sin(b)), (x + rim * math.cos(a), 0, R + rim * math.sin(a)), 0.0014, CHROME, "steel", 4)
    k.ranked(2, fan)


def mudguard(k: Sculpt, x: float, a0: float, a1: float, color: str, matter: str) -> None:
    r, half, n = R + 0.022, 0.030, 26
    arc = [(x + r * math.cos(a), R + r * math.sin(a)) for a in np.radians(np.linspace(a0, a1, n))]
    v, f = [], []
    for (px, pz), a in zip(arc, np.radians(np.linspace(a0, a1, n))):
        for y, d in ((-half, -0.016), (-half * 0.6, -0.003), (0, 0.0), (half * 0.6, -0.003), (half, -0.016)):
            v.append((px + d * math.cos(a), y, pz + d * math.sin(a)))
    for i in range(n - 1):
        for j in range(4):
            q = i * 5 + j
            f += [(q, q + 1, q + 6), (q, q + 6, q + 5), (q, q + 6, q + 1), (q, q + 5, q + 6)]           # seen from under as well
    k.add(np.array(v), f, color, matter)
    end = arc[-1] if x < 0 else arc[0]
    for s in (-1, 1):
        k.bar((x, s * 0.05, R), (end[0], s * 0.03, end[1]), 0.0025, CHROME, "steel", 5)


def knee(hip, foot, thigh: float = 0.435, shin: float = 0.435):
    """Where the knee is, forward of the line from the hip to the ankle."""
    d = foot - hip
    n = min(np.linalg.norm(d), thigh + shin - 0.004)
    along = (thigh * thigh - shin * shin + n * n) / (2 * n)
    u = d / np.linalg.norm(d)
    out = np.array((1.0, 0.0, 0.0)) - u[0] * u
    return hip + u * along + out / np.linalg.norm(out) * math.sqrt(max(thigh * thigh - along * along, 0))


def rider(k: Sculpt, c: dict) -> None:
    """Somebody sitting upright: clothes as volumes with their folds, hands round the grips, a head that looks at the road."""
    def paint(field, lo, hi, color, matter="cloth", step=0.012, vary=0.03, rank=0, keep=0.5):
        k.put(k.solid(field, lo, hi, step, keep), color, matter, rank=rank, vary=vary)

    def folds(P, d, deep, way=(3.0, 1.0, 26.0)):
        return d + deep * np.sin(P @ np.array(way) + 2.2 * np.sin(P[:, 0] * 11 + P[:, 1] * 7))

    hip, chest = np.array((-0.215, 0, 1.015)), np.array((-0.085, 0, 1.40))
    thighs = []
    for s, down in ((-1, True), (1, False)):
        turn = math.radians(-78 if down else 102)
        pedal = CRANK + np.array((0.17 * math.cos(turn), s * 0.125, 0.17 * math.sin(turn)))
        a, ankle = hip + np.array((0, s * 0.095, 0)), pedal + np.array((-0.095, 0, 0.105))
        j = knee(a, ankle) + np.array((0, s * 0.012, 0))
        thighs.append((a, j))
        leg = lambda P, a=a, j=j, ankle=ankle: chain(P, [(*a, 0.092), (*(a * 0.55 + j * 0.45), 0.078), (*j, 0.060), (*(j * 0.5 + ankle * 0.5), 0.060 if c["loose"] else 0.052), (*(ankle + (0, 0, 0.035)), 0.053 if c["loose"] else 0.036)], 6)
        box = np.array([a, j, ankle])
        paint(lambda P, leg=leg: folds(P, leg(P), 0.0028), box.min(0) - 0.13, box.max(0) + 0.13, c["legs"], "cloth")
        bare = lambda P, ankle=ankle: chain(P, [(*(ankle + (0, 0, 0.06)), 0.026), (*(ankle - (0, 0, 0.02)), 0.028)], 3)
        paint(bare, ankle - 0.07, ankle + 0.11, c["sock"], "cloth", 0.008)

        def shoe(P, at=ankle, pedal=pedal):
            Q = P - pedal
            up = smin(ell(Q, (0.030, 0, 0.036), (0.108, 0.043, 0.036)), ell(Q, (-0.085, 0, 0.052), (0.062, 0.036, 0.050)), 0.04)
            return np.maximum(up, 0.013 - Q[:, 2])
        paint(shoe, pedal - (0.19, 0.08, 0.02), pedal + (0.18, 0.08, 0.13), c["shoe"], "leather" if c["leather"] else "cloth", 0.008)
        k.plate([(0.027 + (0.108 if math.cos(a) > 0 else 0.170) * math.cos(a), (0.041 if math.cos(a) > 0 else 0.036) * math.sin(a) * (1.0 if abs(math.sin(a)) < 0.7 else 1.02)) for a in np.linspace(0, math.tau, 24, endpoint=False)], 0.013, "#e6e2d8", "rubber", at=[[1, 0, 0, pedal[0]], [0, 1, 0, pedal[1]], [0, 0, 1, pedal[2] + 0.010], [0, 0, 0, 1]])
    trunk = [(*(hip + (-0.005, 0, 0.0)), 0.125), (*(hip + (0.02, 0, 0.13)), 0.128), (*(chest - (0.03, 0, 0.10)), 0.140), (*(chest + (0, 0, 0.02)), 0.128), (*(chest + (0.012, 0, 0.115)), 0.075)]

    def jacket(P):
        Q = P * (1.0, 0.80, 1.0)                                                         # wider than deep
        d = smin(chain(Q, trunk, 7), chain(P, [(-0.075, -0.15, 1.475, 0.066), (-0.075, 0.15, 1.475, 0.066)], 2), 0.07)
        if c["long"]:                                                                    # the skirts of a coat: over the thighs down to a straight hem, and behind the saddle
            back = chain(P * (1, 0.62, 1), [(-0.25, 0, 1.02, 0.118), (-0.315, 0, 0.90, 0.092), (-0.345, 0, 0.76, 0.078)], 6)
            d = smin(d, np.maximum(back, 0.815 - P[:, 2]), 0.05)
            for a, j in thighs:
                u = (j - a) / np.linalg.norm(j - a)
                over = chain(P, [(*a, 0.112), (*(a * 0.6 + j * 0.4), 0.103), (*(a * 0.2 + j * 0.8), 0.098)], 6)
                d = smin(d, np.maximum(over, (P - a) @ u - 0.265), 0.05)
        else:
            d = np.maximum(d, 0.955 - P[:, 2] + 0.16 * (P[:, 0] + 0.2))                  # a straight hem
        return folds(P, d, 0.0035, (6.0, 2.0, 19.0))
    paint(jacket, (-0.50, -0.30, 0.60), (0.20, 0.30, 1.62), c["coat"], c["stuff"], 0.009)
    def chest_at(z):
        x = np.linspace(-0.12, 0.16, 281)
        hit = jacket(np.column_stack([x, np.zeros(281), np.full(281, z)])) < 0
        return x[np.flatnonzero(hit)[-1]] if hit.any() else -0.1

    front = [(chest_at(z) + 0.0015, 0.0, z) for z in np.linspace(1.03 if c["long"] else 1.00, 1.475, 22)]
    if c["long"]:
        for q in front[2::4]:
            k.dome((q[0] + 0.001, -0.022, q[2]), (0.004, 0.012, 0.012), "#3a2a1f", "leather", 10, 4, normal=(1, 0, 0))
        k.ranked(2, lambda: k.tube(front, 0.0022, "#46574d", "cloth", 5))
    else:
        k.ranked(2, lambda: k.tube(front, 0.0040, "#8d9194", "steel", 6))
        ring = lambda P: np.hypot(np.hypot(P[:, 0] + 0.066, P[:, 1] * 0.94) - 0.064, (P[:, 2] - 1.522 + 0.30 * (P[:, 0] + 0.066)) * 0.55) - 0.014
        paint(ring, (-0.17, -0.11, 1.45), (0.04, 0.11, 1.60), c["coat"], c["stuff"], 0.007)
    for s in (-1, 1):
        shoulder, hand = np.array((-0.075, s * 0.185, 1.465)), np.array((0.205, s * 0.285, 1.105))
        elbow = shoulder * 0.52 + hand * 0.48 + np.array((-0.075, s * 0.055, -0.095))
        paint(lambda P, a=shoulder, e=elbow, h=hand: folds(P, chain(P, [(*a, 0.066), (*(a * 0.5 + e * 0.5), 0.056), (*e, 0.050), (*(e * 0.4 + h * 0.6), 0.043), (*(h + (-0.05, 0, 0.018)), 0.036)], 6), 0.0028, (16.0, 3.0, 20.0)),
              np.minimum(shoulder, np.minimum(elbow, hand)) - 0.10, np.maximum(shoulder, np.maximum(elbow, hand)) + 0.10, c["coat"], c["stuff"])

        def fist(P, h=hand, s=s):
            d = ell(P, h + (-0.012, 0, 0.014), (0.050, 0.044, 0.030))
            for i in range(4):
                y = h[1] + s * (0.033 - i * 0.021)
                d = smin(d, chain(P, [(h[0] + 0.012, y, h[2] + 0.030, 0.0125), (h[0] + 0.040, y, h[2] + 0.012, 0.0115), (h[0] + 0.036, y, h[2] - 0.018, 0.0105)], 3), 0.006)
            return smin(d, chain(P, [(h[0] - 0.02, h[1] - s * 0.042, h[2] + 0.012, 0.013), (h[0] + 0.012, h[1] - s * 0.052, h[2] - 0.012, 0.011)], 2), 0.010)
        paint(fist, hand - 0.09, hand + 0.09, c["glove"] or c["skin"], "leather" if c["glove"] else "skin", 0.006)
    head = np.array((-0.030, 0, 1.665))

    def face(P):
        Q = P - head
        d = smin(ell(Q, (-0.012, 0, 0.030), (0.098, 0.077, 0.098)), ell(Q, (0.026, 0, -0.045), (0.066, 0.058, 0.066)), 0.05)
        d = smin(d, chain(Q, [(0.088, 0, 0.018, 0.010), (0.106, 0, -0.018, 0.0125), (0.092, 0, -0.026, 0.012)], 3), 0.016)                     # nose
        d = smin(d, ell(Q, (0.082, 0, -0.052), (0.014, 0.024, 0.009)), 0.010)                                                                 # lips
        d = smin(d, ell(Q, (0.076, 0, -0.088), (0.020, 0.024, 0.018)), 0.022)                                                                 # chin
        for s in (-1, 1):
            d = -smin(-d, ell(Q, (0.096, s * 0.031, 0.016), (0.020, 0.018, 0.012)), 0.012)                                                    # the hollow of the eyes
            d = smin(d, ell(Q, (-0.008, s * 0.080, -0.006), (0.020, 0.010, 0.030)), 0.006)                                                    # ears
        return smin(d, chain(Q, [(-0.030, 0, -0.06, 0.050), (-0.048, 0, -0.17, 0.056)], 3), 0.035)
    paint(face, head - (0.16, 0.12, 0.24), head + (0.15, 0.12, 0.16), c["skin"], "skin", 0.006, 0.015, keep=0.7)
    for s in (-1, 1):
        k.dome(tuple(head + (0.080, s * 0.031, 0.014)), (0.009, 0.011, 0.008), "#1b1512", "plain", 8, 5, normal=(1, 0, 0))
        k.bar(tuple(head + (0.090, s * 0.018, 0.034)), tuple(head + (0.082, s * 0.046, 0.034)), 0.0035, c["hair"], "cloth", 5)

    def hair(P):
        Q = P - head
        d = ell(Q, (-0.020, 0, 0.036), (0.104, 0.087, 0.104))
        if c["bun"]:
            d = smin(d, ell(Q, (-0.055, 0, -0.030), (0.070, 0.080, 0.080)), 0.03)
            d = smin(d, ell(Q, (-0.125, 0, 0.055), (0.044, 0.044, 0.042)), 0.012)
        d = d + 0.0022 * np.sin(np.arctan2(Q[:, 1], Q[:, 2] + 0.05) * 46 + 9 * Q[:, 0])
        front = Q[:, 0] - 0.036 - 0.55 * np.maximum(Q[:, 2] - 0.045, 0) + 0.9 * np.maximum(0.030 - Q[:, 2], 0)                                 # the hairline: over the brow, behind the ears
        return np.maximum(d, front)
    paint(hair, head - (0.20, 0.12, 0.14), head + (0.13, 0.12, 0.17), c["hair"], "cloth", 0.007, 0.05, keep=0.6)
    if c["helmet"]:
        def shell(P):
            Q = P - head - np.array((-0.006, 0, 0.052))
            d = np.abs(ell(Q, (0, 0, 0.0), (0.136, 0.106, 0.098)) + 0.009) - 0.010
            for y in (-0.052, 0.0, 0.052):                                               # three rows of slots along it
                d = np.maximum(d, -np.maximum(np.abs(Q[:, 1] - y) - 0.012, np.maximum(0.018 - Q[:, 2], np.abs(np.mod(Q[:, 0] + 0.03, 0.082) - 0.041) - 0.029)))
            return np.maximum(d, -0.002 - Q[:, 2] - 0.10 * Q[:, 0])
        paint(shell, head - (0.17, 0.13, 0.02), head + (0.16, 0.13, 0.18), c["helmet"], "paint", 0.005, 0.0, keep=0.6)
        for s in (-1, 1):
            k.tube([tuple(head + p) for p in ((0.045, s * 0.090, 0.045), (0.012, s * 0.080, -0.055), (0.020, s * 0.030, -0.108), (0.024, 0, -0.112))], 0.0045, BLACK, "cloth", 6)
    if c["scarf"]:
        def scarf(P):
            Q = P - head
            d = np.hypot(np.hypot((Q[:, 0] + 0.045) / 1.0, Q[:, 1] / 1.0) - 0.070, (Q[:, 2] + 0.125 - 0.25 * Q[:, 0]) * 0.72) - 0.034
            tail = chain(P * (1, 0.6, 1), [(-0.13, 0.02, 1.53, 0.030), (-0.25, 0.03, 1.50, 0.034), (-0.36, 0.02, 1.52, 0.032), (-0.47, 0.035, 1.47, 0.026)], 6)      # it flies behind
            return smin(d, tail, 0.02) + 0.003 * np.sin(Q[:, 2] * 150 + 3 * np.sin(Q[:, 1] * 40))
        paint(scarf, (-0.54, -0.17, 1.38), (0.10, 0.17, 1.64), c["scarf"], "cloth", 0.008, 0.05)


def cycle(name: str, c: dict):
    k = Sculpt(seed=c["seed"])
    for x in (REAR, FRONT):
        wheel(k, x)
    coat = lambda path, r, seg=10: k.ranked(0, lambda: k.tube(path, r, "#ffffff", "livery", seg))
    seat, crown, low = np.array((-0.215, 0, 0.80)), np.array((0.375, 0, 0.90)), np.array((0.435, 0, 0.68))
    axle = lambda s: (REAR, s * 0.058, R)
    coat([tuple(CRANK + (0, 0, -0.01)), tuple(seat)], 0.0155)
    coat([tuple(low), tuple(crown)], 0.0185)
    if c["step"]:                                                                        # one steps through: both tubes sweep down
        coat([tuple(low + (-0.005, 0, 0.02)), (0.24, 0, 0.42), (0.08, 0, 0.31), tuple(CRANK)], 0.0175)
        coat([tuple(crown - (0, 0, 0.05)), (0.20, 0, 0.60), (0.02, 0, 0.47), (-0.125, 0, 0.50)], 0.0145)
    else:
        coat([tuple(low), tuple(CRANK)], 0.0175)
        coat([tuple(crown - (0, 0, 0.03)), tuple(seat - (0, 0, 0.03))], 0.0150)
    for s in (-1, 1):
        coat([tuple(CRANK + (-0.02, s * 0.03, 0)), axle(s)], 0.0095, 8)
        coat([tuple(seat + (0.012, s * 0.014, -0.06)), axle(s)], 0.0080, 8)
        coat([tuple(low + (0.006, s * 0.028, -0.02)), (0.475, s * 0.048, 0.52), (FRONT, s * 0.052, R)], 0.0110, 8)
        k.lathe([(s * 0.066, 0.0), (s * 0.066, 0.011), (s * 0.052, 0.011)][::s], (REAR, 0, R), CHROME, "steel", "Y", 8)
        k.lathe([(s * 0.062, 0.0), (s * 0.062, 0.010), (s * 0.048, 0.010)][::s], (FRONT, 0, R), CHROME, "steel", "Y", 8)
    k.box(tuple(low + (0.004, 0, -0.02)), (0.036, 0.075, 0.03), "#ffffff", "livery", 0.008)
    mudguard(k, REAR, 48, 205, "#ffffff", "livery")
    mudguard(k, FRONT, -8 if c["step"] else 20, 128, "#ffffff", "livery")
    # what turns under the feet
    k.lathe([(-0.048, 0.093), (-0.052, 0.090), (-0.052, 0.060), (-0.046, 0.058)], tuple(CRANK), CHROME, "steel", "Y", 40)
    if c["step"]:                                                                        # chain case: a flat box round the chain
        n = 14
        case = [(CRANK[0] + 0.115 * math.cos(a), CRANK[2] + 0.115 * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, n)] + [(REAR + 0.062 * math.cos(a), R + 0.062 * math.sin(a)) for a in np.linspace(math.pi / 2, 1.5 * math.pi, n)]
        k.ranked(0, lambda: k.plate(case, 0.030, "#ffffff", "livery", at=[[1, 0, 0, 0], [0, 0, -1, -0.050], [0, 1, 0, 0], [0, 0, 0, 1]], bevel=0.004))
    else:
        for z0, z1 in ((0.092, 0.036), (-0.092, -0.036)):
            k.tube([(CRANK[0], -0.050, CRANK[2] + z0), (REAR, -0.050, R + z1)], 0.0045, "#4a4542", "steel", 5)
        k.lathe([(-0.044, 0.040), (-0.054, 0.038), (-0.054, 0.0)], (REAR, 0, R), "#6f6a64", "steel", "Y", 20)
    for s, a in ((-1, -78), (1, 102)):
        end = CRANK + np.array((0.17 * math.cos(math.radians(a)), s * 0.072, 0.17 * math.sin(math.radians(a))))
        k.bar(tuple(CRANK + (0, s * 0.060, 0)), tuple(end), 0.0095, CHROME, "steel", 8)
        k.box((end[0], end[1] + s * 0.053, end[2]), (0.085, 0.090, 0.018), BLACK, "rubber", 0.004)
    # saddle, post, bars
    k.bar(tuple(seat - (0, 0, 0.02)), (-0.243, 0, 0.90), 0.0128, CHROME, "steel", 10)

    def saddle(P):
        Q = P - np.array((-0.245, 0, 0.925))
        return np.maximum(smin(ell(Q, (-0.055, 0, 0.0), (0.090, 0.092, 0.036)), chain(Q, [(0.02, 0, 0.004, 0.030), (0.145, 0, 0.004, 0.019)], 4), 0.05), -0.020 - Q[:, 2])
    k.put(k.solid(saddle, (-0.42, -0.12, 0.86), (-0.05, 0.12, 0.99), 0.008, 0.5), c["saddle"], "leather", rank=0)
    if c["step"]:
        for s in (-1, 1):
            turns = 7
            k.tube([(-0.315 + 0.017 * math.cos(q), s * 0.050 + 0.017 * math.sin(q), 0.835 + 0.065 * i / (turns * 8)) for i in range(turns * 8 + 1) for q in (i * math.tau / 8,)], 0.0028, CHROME, "steel", 5)
    top = crown + (crown - low) / np.linalg.norm(crown - low) * 0.17
    k.bar(tuple(crown), tuple(top), 0.0125, CHROME, "steel", 10)
    k.bar(tuple(top - (0.004, 0, 0)), tuple(top + (0.05, 0, 0.012)), 0.0130, CHROME, "steel", 8)
    for s in (-1, 1):
        k.ranked(0, lambda s=s: k.tube([tuple(top + (0.05, 0, 0.012)), tuple(top + (0.045, s * 0.12, 0.020)), (0.300, s * 0.255, 1.100), (0.215, s * 0.285, 1.095), (0.150, s * 0.292, 1.090)], 0.0108, CHROME, "steel", 8))
        k.bar((0.245, s * 0.278, 1.097), (0.135, s * 0.294, 1.089), 0.0160, c["saddle"], "leather", 10)
        k.tube([(0.300, s * 0.245, 1.085), (0.255, s * 0.262, 1.055), (0.185, s * 0.283, 1.050)], 0.0045, CHROME, "steel", 5)
        k.tube([(0.300, s * 0.245, 1.085), (0.42, s * 0.12, 1.02), (0.43, s * 0.03, 0.86), (0.455, s * 0.03, 0.70)], 0.0028, BLACK, "rubber", 4)
    k.dome((0.330, 0.150, 1.115), (0.024, 0.024, 0.020), CHROME, "steel", 12, 6)
    # lamps
    lamp = np.array((0.625, 0, 0.735)) if c["step"] else top + (0.075, 0, -0.085)          # under the basket, on the mudguard
    k.lathe([(-0.045, 0.0), (-0.040, 0.020), (0.0, 0.037), (0.018, 0.038), (0.020, 0.033)], tuple(lamp), CHROME, "steel", "X", 20)
    k.lathe([(0.017, 0.034), (0.024, 0.020), (0.026, 0.0)], tuple(lamp), "#fff3d0", "lamp", "X", 16)
    k.box((-0.838, 0, 0.735), (0.026, 0.060, 0.040), "#d1191c", "lamp", 0.006)
    # rack
    for s in (-1, 1):
        k.tube([(-0.245, s * 0.030, 0.735), (-0.34, s * 0.062, 0.760), (-0.66, s * 0.062, 0.760), (-0.80, s * 0.052, 0.752), (-0.82, 0, 0.750)], 0.0055, BLACK, "steel", 6)
        k.bar((-0.62, s * 0.062, 0.758), (REAR, s * 0.064, R), 0.0048, BLACK, "steel", 6)
    for x in (-0.42, -0.52, -0.62, -0.72):
        k.bar((x, -0.062, 0.760), (x, 0.062, 0.760), 0.0045, BLACK, "steel", 5)
    if c["step"]:
        basket(k)
    else:
        satchel(k)
    rider(k, c)
    return k.finish(name, 0.7, 0.5, 28, ground=True)


def satchel(k: Sculpt) -> None:
    def bag(P):
        Q = np.abs(P - np.array((-0.56, -0.115, 0.605))) - np.array((0.165, 0.042, 0.125)) + 0.03
        return np.linalg.norm(np.maximum(Q, 0), axis=1) + np.minimum(Q.max(1), 0) - 0.03 - 0.010 * np.maximum(0.62 - P[:, 2], 0) / 0.12
    k.put(k.solid(bag, (-0.76, -0.19, 0.45), (-0.36, -0.04, 0.76), 0.010, 0.4), TAN, "leather", rank=0, vary=0.03)
    k.box((-0.56, -0.162, 0.665), (0.322, 0.010, 0.135), "#6d4326", "leather", 0.004)
    for x in (-0.65, -0.47):
        k.box((x, -0.169, 0.62), (0.026, 0.006, 0.215), "#4c2d19", "leather", 0.002)
        k.box((x, -0.174, 0.575), (0.034, 0.006, 0.030), "#b98f45", "steel", 0.002)


def basket(k: Sculpt) -> None:
    x0, x1, z0, z1 = 0.475, 0.735, 0.80, 1.01
    ring = lambda z, g: [(x0 - g, -0.17 - g), (x1 + g, -0.17 - g), (x1 + g, 0.17 + g), (x0 - g, 0.17 + g), (x0 - g, -0.17 - g)]
    for i in range(11):                                                                  # willow woven round its stakes
        t = i / 10
        z, g, path = z0 + (z1 - z0) * t, -0.022 + 0.030 * t, []
        pts = ring(z, g)
        for a, b in zip(pts, pts[1:]):
            n = 9
            for j in range(n):
                q, out = j / n, 0.006 * (1 if (i + j) % 2 else -1)
                nx, ny = (b[1] - a[1]), -(b[0] - a[0])
                l = math.hypot(nx, ny)
                path.append((a[0] + (b[0] - a[0]) * q + nx / l * out, a[1] + (b[1] - a[1]) * q + ny / l * out, z))
        k.tube(path + path[:1], 0.0095 if i < 10 else 0.0135, "#b08a55" if i % 3 else "#a37c48", "wood", 5)
    k.box(((x0 + x1) / 2, 0, z0), (x1 - x0 - 0.03, 0.31, 0.012), "#8d6a3e", "wood", 0.003)
    for y in (-0.10, 0.10):                                                              # it hangs from the bar and stands on two stays to the axle
        k.bar((0.40, y, 0.99), (0.485, y, 0.995), 0.005, BLACK, "steel", 6)
        k.tube([(0.60, y, 0.795), (0.60, y * 0.75, 0.74), (FRONT, y * 0.66, R)], 0.0045, BLACK, "steel", 6)
    for q in range(3):                                                                   # two loaves in paper, a bunch of flowers
        k.ranked(None, lambda q=q: k.tube([(0.53 + q * 0.055, -0.11, 0.84), (0.55 + q * 0.060, -0.10 + q * 0.016, 1.00), (0.565 + q * 0.066, -0.09 + q * 0.028, 1.13 + 0.02 * (q % 2))], [0.026, 0.030, 0.014], "#c98f4d", "cloth", 9))
    k.lathe([(0.0, 0.028), (0.10, 0.045), (0.20, 0.085)], (0.61, 0.080, 0.84), "#e9e2cf", "cloth", "Z", 14)
    rng = np.random.default_rng(5)
    for i in range(26):
        a, r = i * 2.4, 0.095 * math.sqrt((i + 0.5) / 26)
        p = (0.61 + r * math.cos(a), 0.080 + r * math.sin(a), 1.065 + 0.045 * (1 - (r / 0.095) ** 2) + rng.uniform(-0.01, 0.01))
        k.dome(p, (0.020, 0.020, 0.014), ("#e8b23a", "#d9566b", "#f3ead8", "#8a5bb0")[i % 4], "cloth", 8, 4)
        if i % 2:
            k.dome((p[0] + 0.02, p[1], p[2] - 0.022), (0.024, 0.014, 0.007), "#4f7a37", "leaf", 6, 3)


def town():
    """Straight frame, jacket, helmet."""
    return cycle("bicycle", dict(seed=3, step=False, saddle="#2a211c", coat="#c98a2b", stuff="cloth", legs="#2c3644", loose=False, sock="#d8d4c8", shoe="#e7e4dc", leather=False, glove=None, skin="#a8734f", hair="#1f1713", bun=False, helmet="#eceae4", scarf=None, long=False))


def dutch():
    """Step-through frame, long coat, scarf, basket."""
    return cycle("bicycle_basket", dict(seed=5, step=True, saddle="#7a4a2a", coat="#5b6f63", stuff="cloth", legs="#23262c", loose=True, sock="#23262c", shoe="#5a3420", leather=True, glove="#6b4630", skin="#d9a884", hair="#6a3f24", bun=True, helmet=None, scarf="#b8432f", long=True))


MODELS = {"bicycle": town, "bicycle_basket": dutch}

if __name__ == "__main__":
    raise SystemExit(ba.run(MODELS))
