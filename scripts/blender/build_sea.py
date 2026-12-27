"""What swims in the sea worlds (headless Blender): `python build_sea.py --out DIR [--only shark]`.

Humpback whale 13.5 m, great white shark 4.6 m, bottlenose dolphin 2.8 m, manta ray 3.9 m across, green turtle 1.2 m, sea nettle, common octopus at real size;
clownfish, puffer, seahorse and the school are drawn ten times their size (eight for the seahorse), else the mesher has no room for a scale. After free photographs
(credits in `realistic-objects/MEMORY.md`). Metres, Z up, **nose at +X and the length along x**: the vertex shader bends them there (`SWIM_BODY`, polished-materials.ts)."""

from __future__ import annotations

import math

import build_architecture
import numpy as np
from beast_kit import TAU, UP, Beast, barrel, cells, fbm, folded, limb, limb_at, paint, turned
from build_enchanted import mixed, unit
from real_kit import srgb
from sculpt_kit import chain, ease, ell, smax, smin, smooth_path


class Fish(Beast):
    def blade(self, spine, chords, thick, color, rows=18, cols=22, matter="skin", ripple=0.0, tips=0.0):
        """A fin with a true section: `spine` its middle line from the body out, `chords` one vector a point (trailing to leading edge), `thick` one number a point.
        `color(V, t, u)`: linear colours from the place, the share of the span and of the chord (1 = leading edge). `ripple`: knobs on the leading edge."""
        rows, cols = (6, 8) if self.coarse else (rows, cols)
        q = np.column_stack([np.asarray(spine, float), np.asarray(chords, float), np.asarray(thick, float)])
        q = smooth_path(q, 10)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1))]
        t = np.linspace(0, 1, rows) ** 0.9
        q = np.stack([np.interp(t * s[-1], s, q[:, i]) for i in range(7)], -1)
        mid, ch, th = q[:, :3], q[:, 3:6], np.maximum(q[:, 6], 1e-4)
        tan = np.gradient(mid, axis=0)
        n = unit(np.cross(ch, tan))
        a = np.linspace(0, TAU, cols, endpoint=False)
        u = 0.5 * np.cos(a)
        lead = 1 + ripple * np.sin(t * 34)[:, None] * np.clip(u * 2, 0, 1)[None] if not self.coarse else 1.0
        sec = 0.5 * np.sin(a) * (0.62 + 0.38 * np.cos(a)) * 1.25
        V = mid[:, None] + ch[:, None] * (u[None] * lead)[..., None] + n[:, None] * (th[:, None] * sec[None])[..., None]
        T, U = np.broadcast_to(t[:, None], V.shape[:2]), np.broadcast_to(u[None] + 0.5, V.shape[:2])
        c = np.broadcast_to(srgb(color), V.shape).copy() if isinstance(color, str) else color(V.reshape(-1, 3), T.ravel(), U.ravel()).reshape(V.shape)
        V = np.concatenate([V, np.broadcast_to(V[-1].mean(0), (1, cols, 3))])
        c = np.concatenate([c, c[-1:]])
        i = rows // 2
        nn = np.cross(V[i + 1, 1] - V[i, 1], V[i, 2] - V[i, 1])
        flip = np.dot(nn, n[i] * sec[1]) < 0
        self.grid(V[:, ::-1] if flip else V, c[:, ::-1] if flip else c, matter, True)

    def mirror_blades(self, spine, chords, *args, **more):
        for s in (1, -1):
            m = np.array((1, s, 1))
            self.blade(np.asarray(spine, float) * m, np.asarray(chords, float) * m, *args, **more)

    def dyed(self, n0, tone):
        """Gives a colour to all that was added since `n0 = len(self.v)`."""
        for i in range(n0, len(self.v)):
            self.c[i] = np.clip(tone(np.asarray(self.v[i]), self.c[i]), 0, 1)


def groove(P, path, wide, deep):
    """How much to add to a field to press a thin line in it along `path` (x, y, z)."""
    d = np.full(len(P), 9.0)
    q = np.asarray(path, float)
    for a, b in zip(q[:-1], q[1:]):
        ab = b - a
        t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * ab, axis=1))
    return deep * np.exp(-((d / wide) ** 2)), d


# -- whale ----------------------------------------------------------------------------------------------------------------
def whale():
    """Humpback whale, 13.5 m: a flat knobbed upper jaw on a wider lower one, pleats from the chin to the navel, flippers of 4.3 m with a lumpy edge and white
    beneath, a low fin on a hump, flukes of 4.6 m with a ragged edge, scars and barnacles."""
    k = Fish(151)
    upper = [(6.72, 0.24, -0.10, 0.20), (6.2, 0.48, -0.20, 0.52), (5.2, 0.80, -0.40, 0.84), (4.2, 1.08, -0.7, 1.15), (3.0, 1.34, -1.1, 1.42), (1.0, 1.50, -1.45, 1.55), (-1.0, 1.36, -1.30, 1.34), (-3.0, 0.98, -0.80, 0.86), (-4.6, 0.62, -0.42, 0.42), (-5.7, 0.38, -0.20, 0.19), (-6.15, 0.27, -0.13, 0.10)]
    lower = [(6.78, 0.06, -0.24, 0.28), (6.3, 0.10, -0.74, 0.74), (5.3, 0.02, -1.22, 1.14), (4.2, -0.12, -1.58, 1.38), (2.6, 0.0, -1.86, 1.50), (0.8, 0.2, -1.78, 1.45), (-1.2, 0.1, -1.36, 1.15), (-2.6, 0.0, -0.95, 0.75)]
    knobs = [(x, y, 0) for x, y in ((6.45, 0), (6.1, 0.0), (5.7, 0), (5.3, 0), (4.9, 0), (6.25, 0.30), (5.85, 0.42), (5.4, 0.55), (4.95, 0.66), (4.5, 0.76), (6.0, 0.22), (5.55, 0.27), (5.1, 0.33))]
    chin = [(6.55, 0.48), (6.25, 0.74), (5.85, 0.95), (5.4, 1.12), (4.95, 1.24), (4.5, 1.33), (6.4, 0.45), (6.0, 0.72), (5.6, 0.93)]
    U = np.array(smooth_path(np.array(upper)[::-1], 8))
    tops = np.array([(x, y, np.interp(x, U[:, 0], U[:, 1]) * math.sqrt(max(0.05, 1 - (y / np.interp(x, U[:, 0], U[:, 3])) ** 2))) for x, y, _ in knobs])
    sides = np.array([(x, y, -0.12 - 0.10 * (i > 5) * 3) for i, (x, y) in enumerate(chin)])

    def plain(P):
        d = smin(barrel(P, upper), barrel(P, lower, 2.3), 0.10)
        d = smin(d, ell(P, (-1.75, 0, 1.18), (0.85, 0.20, 0.26)), 0.35)
        return smin(d, ell(P, (4.05, 0, 1.08), (0.42, 0.20, 0.10)), 0.12)

    def body(P):
        F = folded(P)
        d = plain(P)
        a = np.arctan2(F[:, 1], -(P[:, 2] + 0.12))
        on = ease((P[:, 0] + 1.4) / 1.2) * ease((6.35 - P[:, 0]) / 0.5) * ease((1.32 - a) / 0.14) * (P[:, 2] < 0.1)
        d = d + 0.040 * on * np.clip(np.sin(a * 27 + 0.6 * np.sin(P[:, 0] * 0.6)) - 0.35, 0, 1)
        head = P[:, 0] > 4.2
        if head.any():
            q = F[head]
            b = np.zeros(len(q))
            for c in np.vstack([tops, sides]):
                b = np.maximum(b, np.exp(-(np.linalg.norm(q - c, axis=1) / 0.10) ** 2))
            d[head] -= 0.095 * b
        g, _ = groove(F, [(4.02, 0.045, 1.22), (3.72, 0.13, 1.20)], 0.035, 0.07)
        return d + g

    def tone(P, N):
        x, y, z = P.T
        a = np.arctan2(np.abs(y), -(z + 0.12))
        belly = ease((1.02 + 0.28 * fbm(P, 0.7, 3) - a) / 0.22) * ease((x + 3.4) / 1.6)
        pleat = belly * ease((x + 1.4) / 1.0) * np.clip(np.sin(a * 27 + 0.6 * np.sin(x * 0.6)) - 0.1, 0, 1)
        c = paint("#3d4852", ("#56636d", np.clip(0.4 + 0.6 * fbm(P, 0.9, 1), 0, 1) * 0.6), ("#cfd0c8", belly * np.clip(0.8 + 0.6 * fbm(P, 1.6, 5), 0, 1)), ("#7d6a66", pleat * 0.75))
        s = np.abs(np.sin(P @ (1.9, 2.7, 1.1) + 3 * fbm(P, 0.5, 9)))
        scar = ease((0.020 - s) / 0.015) * ease((fbm(P, 1.1, 12) - 0.1) / 0.1)
        a1, _, w = cells(P, 2.6, 7)
        barn = ease((0.13 - a1) / 0.05) * (w > 0.72) * ease((x - 2.4) / 1.0)
        return paint(c, ("#a9b2b5", scar * 0.7), ("#d6cfbc", barn * 0.85)) * (0.90 + 0.18 * fbm(P, 5, 2))[:, None]
    k.body(body, (-6.4, -1.8, -2.1), (7.0, 1.8, 1.8), 0.075, tone, far=2.6, plain=plain, head=(0, 3.4, 0.042))

    def flip(V, t, u):
        below = ease((0.5 + 0.35 * fbm(V, 1.4, 3) - (V[:, 2] * 0 + 0)) / 0.3)
        spots = ease((fbm(V, 1.8, 6) + 0.35 - 0.8 * (1 - t)) / 0.25)
        return paint("#414c55", ("#dcdcd3", np.clip(spots + 0.55 * (u > 0.82), 0, 1) * below))

    def tail(V, t, u):
        under = ease((0.05 - V[:, 2]) / 0.03)
        return paint("#3d4852", ("#d5d5cc", under * ease((0.75 + 0.5 * fbm(V, 1.2, 2) - t) / 0.2)), ("#262d33", (u < 0.06) * 0.8)) * (0.92 + 0.2 * fbm(V, 4, 3))[:, None]

    def rest():
        k.mirror_blades([(3.0, 1.10, -0.70), (2.75, 1.75, -1.10), (2.25, 2.75, -1.60), (1.55, 3.75, -1.95), (0.85, 4.55, -2.05)], [(1.05, 0.25, -0.1), (1.12, 0.35, -0.2), (0.95, 0.42, -0.2), (0.66, 0.38, -0.1), (0.10, 0.08, 0)], (0.42, 0.34, 0.24, 0.14, 0.03), flip, 40, 26, ripple=0.085)
        k.mirror_blades([(-5.95, 0.0, 0.07), (-6.05, 0.55, 0.07), (-6.22, 1.25, 0.07), (-6.42, 1.9, 0.10), (-6.72, 2.36, 0.14)], [(0.85, 0.1, 0), (1.05, 0.15, 0), (0.86, 0.30, 0), (0.50, 0.32, 0), (0.06, 0.05, 0)], (0.26, 0.20, 0.13, 0.08, 0.02), tail, 34, 24)
        k.blade([(-1.75, 0, 1.28), (-1.95, 0, 1.52), (-2.20, 0, 1.70)], [(1.05, 0, -0.10), (0.55, 0, 0.02), (0.08, 0, 0.02)], (0.22, 0.12, 0.03), "#38424b", 12, 18)
        for s in (-1, 1):
            k.eye_on(plain, (3.85, 0, -0.42), (0.10, s, 0.05), 0.085, ("#3a2a1c", "#140d08"), 0.5, lid="#39434c", lids=0.8, sunk=0.3)
    k.twins(rest)
    return k.finish("whale", 1.2, 0.9)


# -- shark ----------------------------------------------------------------------------------------------------------------
def shark():
    """Great white, 4.6 m: a torpedo that ends in a cone, black round eye, crescent mouth with rows of triangles, five gill slits, tall dorsal, long pectorals, keeled tail
    stalk and a tail almost even; slate back, white belly, a ragged line between."""
    k = Fish(153)
    st = [(2.30, 0.10, 0.02, 0.05), (2.16, 0.19, -0.05, 0.14), (1.90, 0.29, -0.15, 0.245), (1.45, 0.40, -0.31, 0.355), (0.85, 0.50, -0.48, 0.455), (0.20, 0.54, -0.55, 0.485), (-0.50, 0.44, -0.44, 0.385), (-1.15, 0.27, -0.25, 0.215), (-1.62, 0.155, -0.12, 0.115), (-1.92, 0.12, -0.07, 0.085)]
    slits = [[(1.13 - 0.085 * i, 0.60, 0.13 - 0.01 * i), (1.17 - 0.085 * i, 0.60, -0.04), (1.12 - 0.085 * i, 0.55, -0.27)] for i in range(5)]

    def plain(P):
        d = barrel(P, st, 2.1)
        return smin(d, ell(P, (-1.72, 0, 0.02), (0.36, 0.155, 0.030)), 0.05)

    def maw(P):  # the open crescent under the snout
        q = turned(P, (1.74, 0, -0.235), y=-14)
        bow = q[:, 0] + 1.35 * q[:, 1] ** 2 * 3.0
        return np.maximum(np.maximum(np.abs(bow) - 0.062, np.abs(q[:, 1]) - 0.215), np.abs(q[:, 2]) - 0.13)

    def body(P):
        F = folded(P)
        d = smax(plain(P), -maw(P), 0.018)
        near = (P[:, 0] > 0.6) & (P[:, 0] < 1.35)
        if near.any():
            q = F[near].copy()
            g = np.zeros(len(q))
            for s in slits:
                e = np.array(s)
                x = np.interp(q[:, 2], e[::-1, 2], e[::-1, 0])
                g = np.maximum(g, np.exp(-(((q[:, 0] - x) / 0.0125) ** 2)) * (q[:, 2] < e[0, 2]) * (q[:, 2] > e[2, 2]) * (q[:, 1] > 0.15))
            d[near] += 0.032 * g
        return d + 0.02 * np.exp(-((np.linalg.norm(F - (2.10, 0.105, 0.0), axis=1) / 0.022) ** 2))

    def tone(P, N):
        x, y, z = P.T
        line = 0.02 + 0.055 * fbm(P, 3.2, 3) + 0.03 * fbm(P, 14, 4) - 0.10 * ease((x - 1.0) / 0.8) + 0.03 * np.sin(x * 2.4)
        back = ease((z - line) / 0.035)
        c = paint("#e2e1da", ("#67727a", back), ("#4d575e", back * ease((z - 0.22) / 0.3) * 0.8))
        F = folded(P)
        g = np.zeros(len(P))
        for s in slits:
            e = np.array(s)
            xx = np.interp(z, e[::-1, 2], e[::-1, 0])
            g = np.maximum(g, np.exp(-(((x - xx) / 0.013) ** 2)) * (z < e[0, 2]) * (z > e[2, 2]) * (F[:, 1] > 0.15) * (x > 0.6))
        a, _, w = cells(F, 34, 3)
        pits = ease((0.22 - a) / 0.1) * (w > 0.55) * ease((x - 1.8) / 0.2)
        inside = maw(P) < 0.012
        c = paint(c, ("#2b2527", g * 0.85), ("#3a4147", pits * 0.55), ("#8f3b3b", inside * 1.0), ("#3a1417", inside * ease((z + 0.24) / 0.10)))
        return c * (0.93 + 0.10 * fbm(P, 7, 8))[:, None]
    k.body(body, (-2.1, -0.62, -0.62), (2.38, 0.62, 0.62), 0.030, tone, far=2.8, plain=lambda P: smax(plain(P), -maw(P), 0.03), head=(0, 0.75, 0.0125))
    grey = lambda V, t, u: paint("#626d75", ("#454e55", ease((t - 0.75) / 0.25) * 0.6)) * (0.95 + 0.12 * fbm(V, 6, 2))[:, None]

    def pect(V, t, u):
        return paint("#626d75", ("#dddcd5", ease((0.0 + 0.02 - (V[:, 2] + 0.36 + 0.30 * (np.abs(V[:, 1]) - 0.42))) / 0.012)), ("#2b3136", ease((t - 0.88) / 0.08) * 0.9))

    def rest():
        k.blade([(0.32, 0, 0.44), (0.20, 0, 0.66), (0.02, 0, 0.88), (-0.22, 0, 1.08)], [(0.82, 0, 0), (0.56, 0, 0.02), (0.34, 0, 0.04), (0.05, 0, 0.02)], (0.11, 0.075, 0.045, 0.012), grey, 20, 22)
        k.mirror_blades([(0.62, 0.30, -0.33), (0.52, 0.60, -0.46), (0.30, 0.95, -0.62), (0.02, 1.26, -0.76)], [(0.62, 0.05, 0), (0.50, 0.12, -0.02), (0.32, 0.12, -0.02), (0.05, 0.03, 0)], (0.11, 0.08, 0.05, 0.012), pect, 22, 22)
        k.mirror_blades([(-0.78, 0.14, -0.33), (-0.90, 0.26, -0.44), (-1.02, 0.34, -0.52)], [(0.30, 0, 0), (0.20, 0.02, 0), (0.04, 0, 0)], (0.05, 0.03, 0.008), pect, 10, 14)
        k.blade([(-1.28, 0, 0.21), (-1.36, 0, 0.29), (-1.44, 0, 0.35)], [(0.16, 0, 0), (0.10, 0, 0), (0.02, 0, 0)], (0.03, 0.02, 0.006), grey, 8, 12)
        k.blade([(-1.36, 0, -0.17), (-1.44, 0, -0.25), (-1.52, 0, -0.31)], [(0.15, 0, 0), (0.09, 0, 0), (0.02, 0, 0)], (0.03, 0.02, 0.006), grey, 8, 12)
        k.blade([(-1.86, 0, 0.02), (-1.98, 0, 0.24), (-2.12, 0, 0.52), (-2.28, 0, 0.80)], [(0.34, 0, -0.10), (0.33, 0, 0.02), (0.22, 0, 0.05), (0.04, 0, 0.01)], (0.13, 0.07, 0.045, 0.01), grey, 18, 18)
        k.blade([(-1.86, 0, 0.02), (-1.97, 0, -0.18), (-2.08, 0, -0.40), (-2.20, 0, -0.60)], [(0.34, 0, 0.10), (0.30, 0, -0.02), (0.19, 0, -0.05), (0.03, 0, -0.01)], (0.13, 0.07, 0.04, 0.01), grey, 18, 18)
        for s in (-1, 1):
            k.eye_on(plain, (1.83, 0, 0.115), (0.12, s, 0.10), 0.034, ("#0d0d10", "#050506"), 0.5, white="#0a0a0c", lids=0, sunk=0.45)
        for row, (r, z, down) in enumerate(((1.0, -0.150, -1), (0.92, -0.232, 1))):  # triangles along both jaws
            for i in range(13 if not k.coarse else 0):
                y = (i - 6) / 6 * 0.175 * r
                x = 1.735 + (0.050 if row == 0 else -0.042) - 4.05 * y * y
                h = 0.052 * (1 - 0.45 * abs(i - 6) / 6)
                p = np.array((x, y, z + 0.02 * -down + (0.10 * y * y if row else 0)))
                a, b, tip = p + (0, -0.0135, 0), p + (0, 0.0135, 0), p + (-0.012 if row == 0 else 0.008, 0, h * down)
                back = p + (-0.012, 0, 0)
                f = [(0, 1, 2), (1, 3, 2), (3, 0, 2)]
                vv = np.array([a, b, tip, back])
                if np.dot(np.cross(b - a, tip - a), (1, 0, 0)) < 0:
                    f = [q[::-1] for q in f]
                k.add(vv, f, "#efece2", "paint")
    k.twins(rest)
    return k.finish("shark", 0.5, 0.9)


# -- dolphin --------------------------------------------------------------------------------------------------------------
def dolphin():
    """Bottlenose dolphin, 2.8 m: a round melon over a short beak with its smile, blowhole, hooked dorsal fin, flippers, flat flukes; three greys that melt into each other."""
    k = Fish(155)
    st = [(1.10, 0.115, -0.115, 0.095), (0.98, 0.205, -0.150, 0.148), (0.75, 0.262, -0.200, 0.200), (0.40, 0.300, -0.255, 0.245), (0.0, 0.300, -0.275, 0.255), (-0.40, 0.235, -0.225, 0.200), (-0.80, 0.140, -0.130, 0.105), (-1.10, 0.075, -0.070, 0.050), (-1.24, 0.045, -0.045, 0.028)]
    smile = [(1.42, 0, -0.052), (1.33, 0.05, -0.050), (1.20, 0.068, -0.062), (1.08, 0.10, -0.066), (1.02, 0.12, -0.048)]

    def plain(P):
        d = barrel(P, st, 2.0)
        d = smin(d, ell(P, (1.02, 0, 0.055), (0.155, 0.118, 0.125)), 0.05)
        beak = smin(chain(P, [(1.02, 0, -0.030, 0.072), (1.24, 0, -0.030, 0.046), (1.39, 0, -0.036, 0.028)]), chain(P, [(1.02, 0, -0.080, 0.070), (1.24, 0, -0.074, 0.043), (1.415, 0, -0.066, 0.025)]), 0.012)
        return smin(d, beak, 0.035)

    def body(P):
        F = folded(P)
        g, _ = groove(F * (1, 0.0, 1), np.array(smile) * (1, 0.0, 1), 0.006, 0.010)
        hole, _ = groove(P, [(0.93, -0.022, 0.235), (0.945, 0, 0.235), (0.93, 0.022, 0.235)], 0.008, 0.012)
        return plain(P) + g * (P[:, 0] > 1.015) + hole

    def tone(P, N):
        x, y, z = P.T
        h = z + 0.02 * fbm(P, 3, 2)
        cape = ease((h - 0.12 - 0.05 * np.sin(x * 2.2)) / 0.07)
        belly = ease((-0.07 - h + 0.05 * ease(-x / 0.5)) / 0.08)
        F = folded(P)
        _, line = groove(F * (1, 0, 1), np.array(smile) * (1, 0, 1), 1, 0)
        stripe = np.exp(-((np.abs(z - 0.012 - 0.10 * (x - 1.0)) / 0.018) ** 2)) * ease((x - 0.99) / 0.03) * ease((1.16 - x) / 0.05)
        c = paint("#7f8b95", ("#56616c", cape), ("#e2dcd6", belly), ("#4f5963", stripe * 0.6), ("#2a3036", np.exp(-((line / 0.006) ** 2)) * (x > 1.015) * 0.8))
        return c * (0.95 + 0.08 * fbm(P, 6, 5))[:, None]
    k.body(body, (-1.32, -0.30, -0.32), (1.46, 0.30, 0.34), 0.017, tone, far=2.8, plain=plain, head=(0, 0.80, 0.0068))
    dark = lambda V, t, u: paint("#59646f", ("#454f59", t)) * (0.96 + 0.1 * fbm(V, 6, 2))[:, None]

    def rest():
        k.blade([(0.10, 0, 0.25), (0.02, 0, 0.38), (-0.11, 0, 0.49), (-0.27, 0, 0.545)], [(0.46, 0, -0.02), (0.30, 0, 0.02), (0.17, 0, 0.06), (0.03, 0, 0.02)], (0.07, 0.045, 0.028, 0.008), dark, 18, 20)
        k.mirror_blades([(0.60, 0.15, -0.16), (0.55, 0.27, -0.24), (0.45, 0.37, -0.31), (0.33, 0.44, -0.36)], [(0.21, 0.04, 0), (0.18, 0.05, -0.02), (0.12, 0.05, -0.02), (0.02, 0.01, 0)], (0.055, 0.04, 0.026, 0.007), dark, 16, 18)
        k.mirror_blades([(-1.18, 0, 0), (-1.21, 0.13, 0), (-1.27, 0.25, 0.005), (-1.37, 0.35, 0.01)], [(0.20, 0, 0), (0.21, 0.03, 0), (0.14, 0.05, 0), (0.02, 0.01, 0)], (0.05, 0.035, 0.022, 0.006), dark, 16, 18)
        for s in (-1, 1):
            k.eye_on(plain, (1.0, 0, -0.012), (0.10, s, 0.05), 0.019, ("#3a2a20", "#140d0a"), 0.55, lid="#5f6a74", lids=0.75, sunk=0.35)
    k.twins(rest)
    return k.finish("dolphin", 0.3, 0.9)


# -- manta ----------------------------------------------------------------------------------------------------------------
def manta_ray():
    """Reef manta, 3.9 m across, 2.9 m with its whip: pointed wings that lift at the tips, a wide mouth between two rolled horns, white shoulders on a black back, white
    belly with five gill slits a side and spots of its own."""
    k = Fish(157)

    def wing(P):
        s = np.clip(np.abs(P[:, 1]) / 1.95, 0, 1)
        front = 0.62 + 0.10 * np.sin(s * math.pi) - 0.98 * s**2.2 - 0.12 * s
        back = -0.72 + 0.60 * s**0.8 - 0.42 * s**3
        mid, half = (front + back) / 2, np.maximum((front - back) / 2, 0.012)
        z0 = 0.05 * np.sin(s * math.pi) + 0.34 * s**2.6
        u = (P[:, 0] - mid) / half
        h = (0.165 * (1 - s) ** 1.1 + 0.012) * np.sqrt(np.clip(1 - np.abs(u) ** 2.4, 0, 1)) * (0.8 + 0.2 * u)
        flat = np.abs(P[:, 2] - z0) - h
        off = (np.abs(u) - 1) * half
        d = np.where(off > 0, np.hypot(np.maximum(flat, 0), off), np.maximum(flat, off * 0.5)) * 0.75
        return np.maximum(d, np.abs(P[:, 1]) - 1.95)

    def plain(P):
        d = smin(wing(P), barrel(P, [(0.74, 0.07, -0.10, 0.36), (0.60, 0.14, -0.155, 0.42), (0.20, 0.205, -0.175, 0.44), (-0.30, 0.16, -0.13, 0.30), (-0.75, 0.06, -0.05, 0.09), (-0.95, 0.03, -0.03, 0.035)], 2.4), 0.12)
        d = smax(d, -barrel(P, [(0.60, -0.005, -0.045, 0.24), (0.68, 0.02, -0.085, 0.29), (0.80, 0.045, -0.115, 0.32), (0.95, 0.06, -0.13, 0.33)], 3), 0.03)
        return smin(d, limb_at(P, [(-0.80, 0, 0.0, 0.035), (-1.3, 0, 0.02, 0.016), (-1.8, 0, -0.03, 0.010), (-2.15, 0, 0.01, 0.006)]), 0.04)

    def body(P):
        F = folded(P)
        g = np.zeros(len(P))
        for i in range(5):
            x = 0.38 - 0.115 * i + 0.22 * (F[:, 1] - 0.2)
            g = np.maximum(g, np.exp(-(((P[:, 0] - x) / 0.013) ** 2)) * ease((F[:, 1] - 0.13) / 0.02) * ease((0.36 - 0.025 * i - F[:, 1]) / 0.02) * (P[:, 2] < 0))
        return plain(P) + 0.03 * g

    def tone(P, N):
        F = folded(P)
        x, y, z = F.T
        under = ease((-N[:, 2] - 0.05) / 0.25)
        shoulder = ease((0.15 - np.abs(x - 0.34 - 0.18 * np.sin(y * 3) - 0.05 * fbm(P, 5, 2)) - 0.10 * np.abs(y - 0.55)) / 0.05) * ease((y - 0.20) / 0.06) * ease((0.92 - y) / 0.10)
        c = paint("#2b3138", ("#414b55", np.clip(0.3 + 0.6 * fbm(P, 3, 4), 0, 1)), ("#c3c8c8", shoulder * 0.8))
        edge = ease(np.abs(P[:, 1]) / 1.95 * 4 - 3) + 0.7 * ease((-0.28 - x + 0.35 * y) / 0.1)
        a, _, w = cells(P * (1, 1, 0), 7.5, 5)
        spots = ease((0.06 + 0.16 * w - a) / 0.09) * (w > 0.5) * ease((0.75 - np.hypot(x + 0.18, y)) / 0.1)
        b = paint("#e3e2dc", ("#4a525a", np.clip(edge, 0, 1) * 0.8), ("#22272d", spots))
        g = np.zeros(len(P))
        for i in range(5):
            xx = 0.38 - 0.115 * i + 0.22 * (y - 0.2)
            g = np.maximum(g, np.exp(-(((x - xx) / 0.022) ** 2)) * (y > 0.13) * (y < 0.36 - 0.025 * i))
        b = paint(b, ("#33383e", g))
        maw = (x > 0.61) & (y < 0.31) & (barrel(P, [(0.60, 0.0, -0.05, 0.25), (0.80, 0.05, -0.12, 0.33), (0.95, 0.06, -0.13, 0.34)], 3) < 0.012)
        return paint(c * (1 - under)[:, None] + b * under[:, None], ("#7c5450", maw * 0.8))
    k.body(body, (-2.2, -1.98, -0.24), (0.86, 1.98, 0.50), 0.0150, tone, far=3.4, plain=plain)

    def rest():
        k.mirror_blades([(0.66, 0.38, -0.02), (0.82, 0.43, -0.03), (0.97, 0.42, -0.09), (1.05, 0.37, -0.16)], [(0.02, 0.10, 0.17), (0.02, 0.06, 0.17), (0.05, 0.02, 0.13), (0.02, 0, 0.03)], (0.07, 0.045, 0.03, 0.01), lambda V, t, u: paint("#333a42", ("#d8d8d2", ease((0.41 - np.abs(V[:, 1])) / 0.02) * 0.8)), 16, 16)
        k.blade([(-0.82, 0, 0.03), (-0.90, 0, 0.09), (-0.98, 0, 0.13)], [(0.15, 0, 0), (0.09, 0, 0), (0.02, 0, 0)], (0.03, 0.02, 0.006), "#2b3138", 8, 12)
        for s in (-1, 1):
            k.eye((0.66, 0.462 * s, 0.015), (0.25, s, 0.05), 0.026, ("#5a4a30", "#1a120a"), 0.5, lid="#2b3138", lids=0.8)
    k.twins(rest)
    return k.finish("manta_ray", 0.3, 0.9)


# -- turtle ---------------------------------------------------------------------------------------------------------------
def sea_turtle():
    """Green turtle, 1.2 m, shell of 1 m: thirteen great plates with rays of amber and brown and a rim of small ones, plated head with a hooked beak, long front flippers,
    paddles behind, cream belly."""
    k = Fish(159)
    seeds = np.array([(0.37, 0), (0.18, 0), (-0.01, 0), (-0.20, 0), (-0.37, 0)] + [(x, s * y) for x, y in ((0.27, 0.215), (0.085, 0.265), (-0.115, 0.250), (-0.29, 0.175)) for s in (1, -1)])

    def plates(P):
        """(second nearest - nearest) to the middles of the plates, which one, and the share of the way to the rim."""
        q = P[:, :2]
        r = np.hypot(q[:, 0] / 0.52, q[:, 1] / (0.435 - 0.10 * np.clip(-q[:, 0], 0, 1)))
        d = np.sqrt(((q[:, None] - seeds[None]) ** 2 * (1.0, 0.8)).sum(-1))
        o = np.sort(d, 1)
        return o[:, 1] - o[:, 0], d.argmin(1), r

    def shell(P):
        w = 0.435 - 0.12 * np.clip(-P[:, 0], 0, 1) ** 1.2
        r = np.hypot(P[:, 0] / 0.52, P[:, 1] / w)
        top = 0.02 + 0.235 * np.clip(1 - r**2.3, 0, 1) ** 0.75
        low = -0.035 - 0.075 * np.clip(1 - r**4, 0, 1) ** 0.6
        out = (r - 1) * w
        flat = np.maximum(P[:, 2] - top, low - P[:, 2])
        return np.where(out > 0, np.hypot(out, np.maximum(flat, 0)), np.maximum(flat, out)) * 0.72

    def head(P):
        d = smin(ell(P, (0.685, 0, 0.055), (0.115, 0.076, 0.078)), ell(P, (0.775, 0, 0.030), (0.062, 0.050, 0.055)), 0.03)
        d = smin(d, chain(P, [(0.40, 0, 0.0, 0.10), (0.56, 0, 0.025, 0.075), (0.64, 0, 0.040, 0.068)]), 0.04)
        g, _ = groove(folded(P) * (1, 0, 1), [(0.84, 0, 0.005), (0.78, 0, 0.012), (0.70, 0, 0.004)], 0.005, 0.008)
        return d + g * (P[:, 0] > 0.69)

    def plain(P):
        d = np.minimum(shell(P), head(P))
        F = folded(P)
        return smin(d, limb_at(F, [(0.34, 0.24, -0.03, 0.085), (0.42, 0.40, -0.04, 0.060)], margin=0.2), 0.02)

    def body(P):
        gap, _, r = plates(P)
        up = P[:, 2] > 0.0
        a = np.arctan2(P[:, 1], P[:, 0])
        edge = np.abs(np.sin(a * 12.5)) * 0.02 + 0.0
        cut = np.where(r < 0.84, np.exp(-((gap / 0.010) ** 2)), np.maximum(np.exp(-(((r - 0.845) / 0.014) ** 2)), np.exp(-((edge / 0.0024) ** 2)) * (r > 0.84)))
        return plain(P) + 0.007 * cut * up * (shell(P) < 0.03)

    def scales(P, k_, seed, light="#c9b27c", dark="#4a3a28"):
        a, b, w = cells(P, k_, seed)
        line = ease((0.13 - (b - a)) / 0.07)
        return paint(dark, ("#6b5233", w * 0.6), (light, line))

    def tone(P, N):
        gap, who, r = plates(P)
        c = P[:, :2] - seeds[who]
        a = np.arctan2(c[:, 1], c[:, 0] + 0.05)
        ray = np.clip(0.5 + 0.5 * np.sin(a * 17 + 5 * fbm(P, 9, 1) + who) + 0.5 * fbm(P, 16, 3), 0, 1)
        top = paint("#3b3322", ("#9a7a3c", ray * 0.85), ("#5c6034", np.clip(fbm(P, 4, 6), 0, 1) * 0.7), ("#1d1911", np.exp(-((gap / 0.008) ** 2)) * (r < 0.84)))
        rim = paint("#4a4028", ("#a48a4c", np.clip(fbm(P, 14, 2) + 0.3, 0, 1) * 0.8), ("#c8b888", ease((r - 0.985) / 0.02) * 0.7))
        top = np.where((r < 0.845)[:, None], top, rim)
        under = ease((-0.02 - P[:, 2]) / 0.02)
        s = top * (1 - under)[:, None] + srgb("#d9cda4") * under[:, None] * (0.92 + 0.12 * fbm(P, 8, 4))[:, None]
        skin = scales(P, 26, 3) * np.where(P[:, 2] < 0.0, 1.5, 1.0)[:, None]
        skin = paint(skin, ("#d9cda4", ease((-0.01 - P[:, 2]) / 0.03) * 0.8), ("#b79f63", ease((P[:, 0] - 0.79) / 0.02) * 0.7), ("#241c12", ((P[:, 0] > 0.69) & (np.abs(P[:, 2] - 0.008) < 0.004)) * 0.8))
        return np.clip(np.where((shell(P) < 0.010)[:, None], s, skin), 0, 1)
    k.body(body, (-0.56, -0.48, -0.14), (0.88, 0.48, 0.30), 0.0068, tone, far=3.6, plain=plain, far_keep=0.8)
    limbs = lambda V, t, u: paint(scales(V, 24, 8), ("#d2c394", ease((np.abs(u - 0.5) - 0.44) / 0.04) * 0.6))

    def rest():
        k.mirror_blades([(0.36, 0.30, -0.035), (0.44, 0.44, -0.045), (0.38, 0.60, -0.07), (0.20, 0.74, -0.09), (0.0, 0.82, -0.09)], [(0.18, -0.06, 0), (0.17, 0.04, 0), (0.14, 0.12, 0), (0.09, 0.11, 0), (0.02, 0.02, 0)], (0.075, 0.055, 0.036, 0.022, 0.008), limbs, 30, 22, "scale")
        k.mirror_blades([(-0.40, 0.17, -0.04), (-0.50, 0.25, -0.05), (-0.60, 0.30, -0.06), (-0.67, 0.32, -0.06)], [(0.12, 0.06, 0), (0.12, 0.10, 0), (0.09, 0.11, 0), (0.02, 0.03, 0)], (0.05, 0.035, 0.02, 0.007), limbs, 18, 18, "scale")
        k.blade([(-0.47, 0, -0.04), (-0.56, 0, -0.04), (-0.63, 0, -0.045)], [(0, 0.07, 0), (0, 0.04, 0), (0, 0.01, 0)], (0.04, 0.025, 0.008), limbs, 8, 12, "scale")
        for s in (-1, 1):
            k.eye_on(head, (0.725, 0, 0.068), (0.25, s, 0.12), 0.0175, ("#2a2018", "#0d0906"), 0.5, lid="#6b5233", lids=0.9, sunk=0.5)
    k.twins(rest)
    return k.finish("sea_turtle", 0.15, 0.9)


# -- fish -----------------------------------------------------------------------------------------------------------------
def rayed(k, root, tip, tone, thick, rays, **more):
    n0 = len(k.v)
    k.fin(root, tip, "#ffffff", thick, rays=rays, matter=more.pop("matter", "scale"), **more)
    k.dyed(n0, lambda V, c: tone(V) * (c / np.maximum(c.max(), 1e-6)) ** 0.8)


def clownfish():
    """Clownfish (Amphiprion ocellaris, 9 cm, drawn at 0.95 m): deep flat body, three white bands edged with black, the middle one with its bulge forward, round fins with a black hem."""
    k = Fish(161)
    st = [(0.480, 0.03, -0.035, 0.030), (0.445, 0.085, -0.075, 0.068), (0.34, 0.155, -0.140, 0.108), (0.18, 0.215, -0.190, 0.128), (0.0, 0.230, -0.205, 0.118), (-0.16, 0.175, -0.160, 0.085), (-0.29, 0.095, -0.095, 0.045), (-0.37, 0.082, -0.082, 0.026)]

    def plain(P):
        return barrel(P, st, 2.0)

    def body(P):
        F = folded(P)
        g, _ = groove(F * (1, 0, 1), [(0.487, 0, -0.018), (0.435, 0, -0.030)], 0.006, 0.012)
        gill = np.exp(-(((np.hypot(P[:, 0] - 0.30, P[:, 2] * 0.85) - 0.115) / 0.007) ** 2)) * (P[:, 0] < 0.27) * (np.abs(P[:, 2]) < 0.10)
        return plain(P) + g + 0.006 * gill

    def bands(x, z):
        """How far inside a white band (positive), all three."""
        a = 0.036 - np.abs(x - 0.225 + 0.9 * (z - 0.02) ** 2)
        b = 0.040 + 0.035 * np.exp(-((z / 0.05) ** 2)) * (x > -0.06) - np.abs(x + 0.055)
        c = 0.026 - np.abs(x + 0.315)
        return np.maximum(np.maximum(a, b), c)

    def tone(P, N=None):
        x, z = P[:, 0], P[:, 2]
        b = bands(x, z) + 0.003 * fbm(P, 20, 2)
        c = paint("#ef6a12", ("#f58a24", ease((-z) / 0.15) * 0.7), ("#d9500c", ease((z - 0.08) / 0.12) * 0.6), ("#14100e", ease((b + 0.016) / 0.005)), ("#f6f4ee", ease(b / 0.004)))
        q = np.column_stack([P[:, 0], P[:, 1] * 0.2, P[:, 2]])
        a, bb, _ = cells(q, 46, 4, loose=0.35)
        return c * (0.88 + 0.16 * np.clip((bb - a) * 2.2, 0, 1))[:, None]
    k.body(body, (-0.40, -0.15, -0.23), (0.50, 0.15, 0.25), 0.0062, tone, "scale", far=3.4, plain=plain)

    def hem(outline, width=0.022):
        q = smooth_path(np.array(outline, float), 8)

        def f(V):
            d = np.sqrt(((V[:, None, [0, 2]] - q[None][:, :, [0, 2]]) ** 2).sum(-1)).min(1)
            return paint(tone(V), ("#120f0e", ease((width - d) / 0.006)), ("#e8f0f4", ease((0.004 - d) / 0.003) * 0.8))
        return f

    def rest():
        up = [(0.25, 0, 0.255), (0.17, 0, 0.305), (0.06, 0, 0.300), (-0.03, 0, 0.262), (-0.09, 0, 0.315), (-0.19, 0, 0.305), (-0.27, 0, 0.205), (-0.27, 0, 0.115)]
        rayed(k, [(0.24, 0, 0.175), (0.05, 0, 0.205), (-0.12, 0, 0.170), (-0.26, 0, 0.085)], up, hem(up), 0.016, 15, wave=0.004, rows=16, cols=50)
        low = [(-0.03, 0, -0.215), (-0.08, 0, -0.300), (-0.18, 0, -0.300), (-0.27, 0, -0.205), (-0.27, 0, -0.110)]
        rayed(k, [(-0.02, 0, -0.185), (-0.14, 0, -0.155), (-0.26, 0, -0.085)], low, hem(low), 0.016, 9, wave=0.004, rows=16, cols=34)
        end = [(-0.375, 0, 0.082), (-0.45, 0, 0.130), (-0.54, 0, 0.105), (-0.575, 0, 0.0), (-0.54, 0, -0.105), (-0.45, 0, -0.130), (-0.375, 0, -0.082)]
        rayed(k, [(-0.355, 0, 0.070), (-0.355, 0, 0), (-0.355, 0, -0.070)], end, hem(end), 0.014, 11, wave=0.005, rows=18, cols=40)
        for s in (-1, 1):
            side = [(0.185, 0.13 * s, 0.035), (0.10, 0.235 * s, 0.075), (0.03, 0.265 * s, 0.015), (0.03, 0.235 * s, -0.075), (0.11, 0.17 * s, -0.105), (0.175, 0.13 * s, -0.075)]
            rayed(k, [(0.175, 0.108 * s, 0.020), (0.165, 0.108 * s, -0.02), (0.165, 0.103 * s, -0.060)], side, lambda V, s_=side: paint("#f07a1a", ("#120f0e", ease((0.020 - np.sqrt(((V[:, None] - smooth_path(np.array(s_), 8)[None]) ** 2).sum(-1)).min(1)) / 0.006))), 0.010, 10, rows=14, cols=30)
            down = [(0.17, 0.05 * s, -0.185), (0.12, 0.085 * s, -0.290), (0.05, 0.085 * s, -0.300), (0.03, 0.055 * s, -0.215)]
            rayed(k, [(0.165, 0.035 * s, -0.165), (0.04, 0.035 * s, -0.180)], down, lambda V, s_=down: paint("#ef6a12", ("#120f0e", ease((0.022 - np.sqrt(((V[:, None] - smooth_path(np.array(s_), 8)[None]) ** 2).sum(-1)).min(1)) / 0.006))), 0.012, 7, rows=12, cols=22)
            k.eye_on(plain, (0.365, 0, 0.055), (0.12, s, 0.06), 0.031, ("#e8842c", "#7a2f0c"), 0.62, white="#1a1210", lids=0, sunk=0.5, sharp=0.86)
    k.twins(rest)
    return k.finish("clownfish", 0.12, 0.9)


def pufferfish():
    """Porcupine puffer blown up (20 cm, drawn at 1.0 m): a ball with a blunt face, beak, great glassy eyes, some 330 spines, sandy back with brown blots, white belly, small round fins."""
    k = Fish(163)

    def plain(P):
        d = ell(P, (0.0, 0, 0.0), (0.385, 0.335, 0.325))
        d = smin(d, ell(P, (0.33, 0, 0.02), (0.135, 0.19, 0.125)), 0.14)
        d = smin(d, chain(P, [(-0.30, 0, 0.015, 0.13), (-0.44, 0, 0.02, 0.055), (-0.50, 0, 0.02, 0.045)]), 0.10)
        return smin(d, ell(folded(P), (0.27, 0.155, 0.105), (0.085, 0.06, 0.075)), 0.05)

    def body(P):
        g, _ = groove(P * (1, 0, 1), [(0.50, 0, 0.005), (0.44, 0, 0.0)], 0.007, 0.014)
        lips = 0.020 * np.exp(-((np.hypot(P[:, 1] / 1.6, P[:, 2] - 0.003) - 0.038) / 0.014) ** 2) * (P[:, 0] > 0.40)
        return plain(P) + g - lips

    def tone(P, N=None):
        z = P[:, 2]
        a, _, w = cells(P + 0.05 * fbm(P, 5, 2)[:, None], 6.2, 5)
        blot = ease((0.30 + 0.12 * w - a) / 0.07) * ease((z - 0.02) / 0.10)
        dots, _, _ = cells(P, 26, 8)
        c = paint("#c9a468", ("#a57f48", np.clip(fbm(P, 6, 3), 0, 1)), ("#f1ece0", ease((0.03 - z + 0.05 * fbm(P, 6, 1)) / 0.09)), ("#5a3d22", blot * 0.9), ("#4f3820", ease((0.17 - dots) / 0.08) * ease((z + 0.02) / 0.10) * 0.6))
        return paint(c, ("#efe6d2", ((P[:, 0] > 0.452) & (np.abs(z - 0.003) < 0.034) & (np.abs(P[:, 1]) < 0.065)) * 0.9), ("#1c1410", ((P[:, 0] > 0.44) & (np.abs(z - 0.003) < 0.005)) * 0.9))
    k.body(body, (-0.54, -0.42, -0.36), (0.52, 0.42, 0.36), 0.0085, tone, "skin", far=3.2, plain=plain)

    def rest():
        n = 330
        i = np.arange(n) + 0.5
        ph, th = np.arccos(1 - 2 * i / n), i * 2.39996
        d = np.stack([np.cos(ph), np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th)], -1)
        for j, w in enumerate(d):
            if w[0] > 0.80 or w[0] < -0.90 or (w[0] > 0.45 and abs(w[1]) > 0.3 and w[2] > 0.05) or (k.coarse and j % 3):
                continue
            t = np.linspace(0.2, 0.6, 200)
            p = w * t[np.argmax(plain(w * t[:, None]) > 0)]
            way = unit(w + np.array((-0.55, 0, 0)))
            long = 0.085 + 0.02 * math.sin(j * 2.3)
            k.tube(np.array([p - way * 0.01, p + way * long * 0.5, p + way * long]), np.array([0.0105, 0.0070, 0.0010]) * (1.6 if k.coarse else 1), "#eadfc4" if p[2] < 0.03 else "#d9bd84", "paint", 3 if k.coarse else 6, False)
        fin = lambda V: paint("#d8b878", ("#5a3d22", ease((0.22 - cells(V, 22, 2)[0]) / 0.08) * 0.7))
        rayed(k, [(-0.36, 0, 0.11), (-0.47, 0, 0.065)], [(-0.40, 0, 0.21), (-0.47, 0, 0.23), (-0.54, 0, 0.18), (-0.54, 0, 0.10)], fin, 0.014, 9, wave=0.006, rows=10, cols=26, matter="skin")
        rayed(k, [(-0.36, 0, -0.075), (-0.47, 0, -0.03)], [(-0.40, 0, -0.17), (-0.47, 0, -0.19), (-0.54, 0, -0.14), (-0.54, 0, -0.06)], fin, 0.014, 9, wave=0.006, rows=10, cols=26, matter="skin")
        rayed(k, [(-0.49, 0, 0.055), (-0.49, 0, -0.015)], [(-0.55, 0, 0.115), (-0.65, 0, 0.105), (-0.68, 0, 0.02), (-0.65, 0, -0.065), (-0.55, 0, -0.075)], fin, 0.014, 10, wave=0.006, rows=12, cols=30, matter="skin")
        for s in (-1, 1):
            rayed(k, [(0.10, 0.325 * s, 0.07), (0.09, 0.330 * s, -0.07)], [(0.05, 0.40 * s, 0.13), (-0.06, 0.47 * s, 0.10), (-0.10, 0.48 * s, 0.0), (-0.06, 0.47 * s, -0.10), (0.04, 0.40 * s, -0.13)], fin, 0.014, 13, wave=0.012, rows=12, cols=36, matter="skin")
            k.eye_on(plain, (0.27, 0.10 * s, 0.105), (0.35, s, 0.18), 0.062, ("#e8e2c0", "#4a7a6a"), 0.55, white="#c9a468", lid="#c9a468", lids=1.0, sunk=0.45, sharp=0.84)
    k.twins(rest)
    return k.finish("pufferfish", 0.12, 0.9)


def fish_school():
    """A school of 46 blue-striped snappers (each 24 cm, the whole 2.6 m long): all one way, none quite level with the next, yellow with four blue lines and a white belly."""
    k = Fish(165)
    d = np.random.default_rng(4)
    places = []
    while len(places) < 46:
        p = d.uniform((-1.15, -0.50, -0.38), (1.15, 0.50, 0.38))
        if (p[0] / 1.25) ** 2 + (p[1] / 0.55) ** 2 + (p[2] / 0.42) ** 2 < 1 and all(np.linalg.norm((p - q) / (1.0, 0.6, 0.6)) > 0.175 for q in places):
            places.append(p)
    st = np.array([(0.120, 0.004, -0.006, 0.003), (0.100, 0.018, -0.016, 0.011), (0.070, 0.034, -0.026, 0.018), (0.025, 0.042, -0.034, 0.020), (-0.025, 0.034, -0.030, 0.016), (-0.065, 0.016, -0.017, 0.008), (-0.085, 0.012, -0.012, 0.004)])

    def one(size, bend, bright):
        rows, cols = (6, 6) if k.coarse else (26, 18)
        s = smooth_path(st, 6)
        t = np.linspace(0, 1, rows)
        s = np.stack([np.interp(t, np.linspace(0, 1, len(s)), s[:, i]) for i in range(4)], -1)
        a = np.linspace(0, TAU, cols, endpoint=False)
        z = ((s[:, 1] + s[:, 2]) / 2)[:, None] + ((s[:, 1] - s[:, 2]) / 2)[:, None] * np.sin(a)
        y = s[:, 3][:, None] * np.cos(a)
        x = np.broadcast_to(s[:, 0][:, None], z.shape)
        sway = lambda X: bend * np.clip(0.03 - X, 0, 1) ** 1.6 * 1.7
        V = np.stack([x, y + sway(x), z], -1)
        zz = z - 0.10 * (x - 0.02)
        c = paint("#e8bd2c", ("#f3efe4", ease((-0.012 - zz) / 0.008).ravel()), ("#4f93c9", np.maximum.reduce([np.exp(-(((zz - h) / 0.0024) ** 2)) for h in (0.024, 0.012, 0.0, -0.011)]).ravel() * 0.95), ("#7a6a3a", ease((z - 0.030) / 0.01).ravel() * 0.5)).reshape(V.shape) * bright
        n = np.cross(V[2, 0] - V[1, 0], V[1, 1] - V[1, 0])
        flip = np.dot(n, V[1, 0] - V[1].mean(0)) < 0
        k.grid((V[:, ::-1] if flip else V) * size, c[:, ::-1] if flip else c, "scale", True)
        f = lambda *q: [(x_ * size, (y_ + float(sway(np.array(x_)))) * size, z_ * size) for x_, y_, z_ in q]
        y0 = "#eec234"
        k.fin(f((-0.080, 0, 0.011), (-0.080, 0, 0), (-0.080, 0, -0.011)), f((-0.128, 0, 0.040), (-0.112, 0, 0.0), (-0.128, 0, -0.040)), y0, 0.003, 0 if k.coarse else 7, rows=6, cols=15, matter="scale")
        k.fin(f((0.055, 0, 0.036), (0.0, 0, 0.038), (-0.055, 0, 0.020)), f((0.035, 0, 0.060), (-0.02, 0, 0.058), (-0.070, 0, 0.034)), y0, 0.0025, 0 if k.coarse else 9, rows=4, cols=19, matter="scale")
        if k.coarse:
            return
        k.fin(f((-0.030, 0, -0.027), (-0.060, 0, -0.018)), f((-0.040, 0, -0.050), (-0.072, 0, -0.032)), y0, 0.0025, 5, rows=4, cols=11, matter="scale")
        for s_ in (-1, 1):
            k.fin(f((0.050, 0.018 * s_, 0.0), (0.050, 0.018 * s_, -0.012)), f((0.018, 0.036 * s_, 0.002), (0.022, 0.032 * s_, -0.020)), y0, 0.002, 5, rows=4, cols=11, matter="scale")
            k.lathe([(-0.003, 0.0072), (0.0010, 0.0062), (0.0022, 0.0040), (0.0024, 0.001)] if s_ > 0 else [(-0.0024, 0.001), (-0.0022, 0.0040), (-0.0010, 0.0062), (0.003, 0.0072)], (0.086 * size, 0.0140 * s_ * size, 0.010 * size), "#f1e6b8", "paint", "Y", 10)
            k.lathe([(0.0015, 0.0036), (0.0030, 0.0030), (0.0033, 0.0006)] if s_ > 0 else [(-0.0033, 0.0006), (-0.0030, 0.0030), (-0.0015, 0.0036)], (0.086 * size, 0.0140 * s_ * size, 0.010 * size), "#0b0b0c", "paint", "Y", 9)

    def build():
        for i, p in enumerate(places):
            k.place(lambda i=i: one(1 + 0.18 * math.sin(i * 1.9), 1.2 * math.sin(i * 2.7), 0.92 + 0.10 * math.sin(i * 3.1)), tuple(p), 7 * math.sin(i * 1.3))
    k.twins(build)
    return k.finish("fish_school", 0.1, 0.9)


# -- soft bodies ----------------------------------------------------------------------------------------------------------
def jellyfish():
    """Sea nettle, bell 0.9 m drawn wide, 1.9 m with its trail: a ribbed amber dome with sixteen darker rays and a scalloped hem, four frilled arms like torn lace, 32 thread tentacles."""
    k = Fish(167)

    def build():
        rows, cols = (9, 24) if k.coarse else (34, 128)
        a = np.linspace(0, TAU, cols, endpoint=False)
        prof = smooth_path(np.array([(0.004, 0, 1.900), (0.16, 0, 1.880), (0.31, 0, 1.800), (0.41, 0, 1.670), (0.445, 0, 1.530), (0.425, 0, 1.430)]), 10)
        inner = smooth_path(np.array([(0.415, 0, 1.432), (0.41, 0, 1.53), (0.37, 0, 1.65), (0.26, 0, 1.755), (0.10, 0, 1.80), (0.004, 0, 1.805)]), 10)
        for q, sign in ((prof, 1), (inner, -1)):
            t = np.linspace(0, 1, rows)
            r = np.interp(t, np.linspace(0, 1, len(q)), q[:, 0])[:, None]
            z = np.interp(t, np.linspace(0, 1, len(q)), q[:, 2])[:, None]
            h = t[:, None] if sign > 0 else 1 - t[:, None]
            rib = np.cos(a * 32) * h**2
            lap = np.abs(np.sin(a * 16)) * ease((h - 0.86) / 0.14)
            R = r * (1 + 0.012 * rib)
            V = np.stack([R * np.cos(a), R * np.sin(a), np.broadcast_to(z + 0.0 * a, R.shape) - 0.035 * lap], -1)
            ray = np.clip(np.cos(a * 16) * 1.8 - 0.75, 0, 1) * ease((h - 0.18) / 0.2) * (1 - 0.5 * h)
            c = mixed("#f0b05a", "#d9762a", h * np.ones_like(a)) * (1 - 0.62 * ray)[..., None] * (0.92 + 0.10 * rib)[..., None]
            c = c * (0.62 if sign < 0 else 1.0)
            n = np.cross(V[4, 0] - V[3, 0], V[3, 1] - V[3, 0])
            flip = np.dot(n, sign * (V[3, 0] - np.array((0, 0, 1.3)))) < 0
            k.grid(V[:, ::-1] if flip else V, c[:, ::-1] if flip else c, "glow", True)
        d = np.random.default_rng(8)
        for i in range(8 if k.coarse else 32):  # threads from the notches of the hem
            b = TAU * (i + 0.5) / (8 if k.coarse else 32)
            long = d.uniform(0.75, 1.30)
            t = np.linspace(0, 1, 5 if k.coarse else 26)
            w = d.uniform(0.02, 0.055)
            q = np.column_stack([(0.42 - 0.12 * t) * math.cos(b) + w * np.sin(t * 9 + i) * t, (0.42 - 0.12 * t) * math.sin(b) + w * np.cos(t * 8 + i * 1.7) * t, 1.42 - long * t])
            k.tube(q, (0.0065 if not k.coarse else 0.011) * (1 - 0.75 * t), "#a84a20", "glow", 3 if k.coarse else 5, False)
        for i in range(4):  # lace arms: a ribbon whose two edges are longer than its middle
            b = TAU * i / 4 + 0.4
            nt, nu = (12, 5) if k.coarse else (210, 13)
            t, u = np.meshgrid(np.linspace(0, 1, nt), np.linspace(-1, 1, nu), indexing="ij")
            wide = 0.095 * (1 - t) ** 0.55 * (0.8 + 0.3 * np.sin(t * 14 + i)) + 0.004
            turn = b + 2.4 * t + 0.5 * i
            cx = 0.07 * math.cos(b) + 0.10 * np.sin(t * 5 + i) * t
            cy = 0.07 * math.sin(b) + 0.10 * np.cos(t * 4.3 + i * 2) * t
            frill = 0.045 * np.abs(u) ** 1.5 * (np.sin(t * 78 + i + 2 * u) + 0.35 * np.sin(t * 131 + 3 * i)) * (1 - 0.5 * t) * (0 if k.coarse else 1)
            V = np.stack([cx + u * wide * np.cos(turn) - frill * np.sin(turn), cy + u * wide * np.sin(turn) + frill * np.cos(turn), 1.76 - 1.55 * t + 0.012 * np.abs(u) * np.sin(t * 60)], -1)
            c = mixed("#f6dfc0", "#e7a878", np.abs(u) * 0.7 + 0.3 * t) * (0.86 + 0.18 * np.sin(t * 78 + i))[..., None]
            k.sheet(V, np.clip(c, 0, 1), 0.006, "glow")
    k.twins(build)
    return k.finish("jellyfish", 0.2, 0.9)


def octopus():
    """Common octopus on the sea floor, 1.7 m across: a bag of a mantle leaning back, eyes on two hillocks with a bar for a pupil, webbed foot, eight arms each in its own curl with two
    rows of suckers, warts and marbling of brick, rust and cream."""
    k = Fish(169)
    arms = []
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        curl = (1, -1)[i % 2] * (1.0 + 0.35 * math.sin(i * 2.1))
        long = 0.86 + 0.10 * math.sin(i * 1.7)
        t = np.linspace(0, 1, 13)
        head = a + curl * 1.3 * t**1.6 + curl * 4.2 * np.clip(t - 0.72, 0, 1) ** 1.2 * 3
        step = np.gradient(t) * long
        x, y = 0.09 * math.cos(a) + np.cumsum(np.cos(head) * step), 0.09 * math.sin(a) + np.cumsum(np.sin(head) * step)
        r = 0.066 * (1 - t) ** 0.85 + 0.007
        lift = 0.0 + 0.10 * np.sin(t * math.pi * 1.0 + 0.3) * (1 - t) + 0.05 * (i % 3 == 0) * np.clip(t - 0.6, 0, 1) * 3
        arms.append(np.column_stack([x, y, r + 0.05 * (1 - t) ** 3 + lift, r]))

    def plain(P):
        d = smin(ell(turned(P, (-0.16, 0, 0.40), y=28), (0, 0, 0), (0.235, 0.155, 0.175)), ell(P, (0.055, 0, 0.235), (0.125, 0.115, 0.115)), 0.09)
        d = smin(d, ell(folded(P), (0.085, 0.072, 0.325), (0.045, 0.036, 0.046)), 0.035)
        R, A = np.hypot(P[:, 0], P[:, 1]), np.arctan2(P[:, 1], P[:, 0])
        edge = 0.225 + 0.055 * np.cos(A * 8 - math.pi)  # the web hangs in a bow from arm to arm
        h = 0.022 + 0.165 * np.clip(1 - R / 0.30, 0, 1) ** 0.75
        web = np.hypot(np.maximum(R - edge, 0), np.maximum(np.abs(P[:, 2] - 0.022 - h / 2) - h / 2, 0)) - 0.012
        d = smin(d, web * 0.85, 0.05)
        for q in arms:
            d = smin(d, limb_at(P, q, 4, margin=0.09), 0.028)
        return d

    def body(P):
        a, _, w = cells(P, 24, 3)
        up = ease((P[:, 2] - 0.06) / 0.06)
        return plain(P) - 0.012 * np.clip(1 - (a / 0.48) ** 2, 0, 1) * np.clip(w * 1.6 - 0.4, 0, 1) * up

    def tone(P, N):
        a, b, w = cells(P + 0.03 * fbm(P, 8, 1)[:, None], 17, 6)
        a2, _, w2 = cells(P, 46, 9)
        c = paint("#a4482c", ("#c9764a", w * 0.8), ("#6e2a1e", ease((0.12 - (b - a)) / 0.06) * 0.55), ("#e0b48c", ease((0.24 - a2) / 0.1) * (w2 > 0.6) * 0.8), ("#7c3322", np.clip(fbm(P, 3, 7), 0, 1) * 0.7), ("#ddb594", ease((-N[:, 2] - 0.15) / 0.3) * 0.75))
        return c * (0.92 + 0.14 * fbm(P, 14, 3))[:, None]
    k.body(body, (-1.02, -1.02, -0.02), (1.02, 1.02, 0.66), 0.0105, tone, "skin", far=2.6, plain=plain)

    def rest():
        for q in arms:
            s = smooth_path(q, 14)
            run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s[:, :3], axis=0), axis=1))]
            tan = unit(np.gradient(s[:, :3], axis=0))
            at, j = 0.16, 0
            while at < run[-1] * 0.97 and not k.coarse:
                p = np.array([np.interp(at, run, s[:, m]) for m in range(4)])
                w = unit(np.array([np.interp(at, run, tan[:, m]) for m in range(3)]))
                side = unit(np.cross(UP, w))
                for e in (-1, 1):
                    out = unit(side * e * 0.62 - UP * 0.78)
                    r = p[3] * 0.40
                    c = p[:3] + out * p[3] * 0.93
                    f1 = unit(np.cross(out, w))
                    f2 = np.cross(out, f1)
                    A = np.linspace(0, TAU, 9)[:-1]
                    ring = lambda rr, h: c + out * h + (f1[None] * np.cos(A)[:, None] + f2[None] * np.sin(A)[:, None]) * rr
                    V = np.stack([ring(r * 0.75, -r * 0.3), ring(r, r * 0.35), ring(r * 0.72, r * 0.5), ring(r * 0.25, r * 0.12)])
                    n = np.cross(V[1, 0] - V[0, 0], V[0, 1] - V[0, 0])
                    flip = np.dot(n, V[0, 0] - c) < 0
                    cc = np.stack([np.broadcast_to(srgb(h), (8, 3)) for h in ("#d9a98c", "#f0dcc8", "#e8c8b0", "#8f5a48")])
                    k.grid(V[:, ::-1] if flip else V, cc[:, ::-1] if flip else cc, "skin", True)
                at += p[3] * 0.92
                j += 1
        for s in (-1, 1):
            k.eye_on(plain, (0.085, 0.045 * s, 0.335), (0.45, s, 0.18), 0.027, ("#e0a83c", "#8a5418"), 0.42, slit=2.8, white="#5a2a1e", lid="#8a3c28", lids=0.9, sunk=0.45, sharp=0.86)
        k.tube(smooth_path(np.array([(0.10, 0.09, 0.22), (0.15, 0.13, 0.20), (0.18, 0.17, 0.215)]), 5), 0.022, "#b8684a", "skin", 6 if k.coarse else 14, True)
    k.twins(rest)
    return k.finish("octopus", 0.25, 0.9)


def seahorse():
    """Seahorse (16 cm, drawn at 1.3 m), upright, its snout to +x: a body of bony rings with a thorn at each corner, belly forward, a tail wound twice, tube snout, crown, a fan of a fin
    on the back; ochre and cream with dark saddles."""
    k = Fish(171)
    turn = np.linspace(0, 1, 9)
    a = math.pi + 5.6 * turn
    spiral = np.column_stack([0.055 + (0.115 - 0.085 * turn) * np.cos(a) + 0.02, np.zeros(9), 0.115 + (0.105 - 0.08 * turn) * np.sin(a), 0.030 - 0.021 * turn])
    spine = np.vstack([[(0.10, 0, 1.06, 0.085), (0.02, 0, 0.98, 0.080), (-0.03, 0, 0.87, 0.098), (0.0, 0, 0.72, 0.135), (0.02, 0, 0.60, 0.125), (-0.03, 0, 0.47, 0.080), (-0.075, 0, 0.34, 0.056), (-0.075, 0, 0.21, 0.040)], spiral[1:]])

    def head(P):
        d = smin(ell(P, (0.135, 0, 1.115), (0.105, 0.068, 0.080)), chain(P, [(0.20, 0, 1.095, 0.038), (0.31, 0, 1.055, 0.027), (0.385, 0, 1.030, 0.033)]), 0.035)
        d = smin(d, chain(P, [(0.08, 0, 1.17, 0.034), (0.055, 0, 1.235, 0.022), (0.03, 0, 1.285, 0.012)]), 0.02)
        for x, z, y in ((0.085, 1.285, 0.0), (0.02, 1.25, 0.028), (0.02, 1.25, -0.028), (-0.01, 1.285, 0)):
            d = smin(d, chain(P, [(0.05, 0, 1.225, 0.014), (x, y, z, 0.005)]), 0.010)
        return smin(d, ell(folded(P), (0.165, 0.050, 1.145), (0.032, 0.022, 0.030)), 0.015)

    def plain(P):
        d, _ = limb(P, spine, 9, 0.72)
        return smin(d, head(P), 0.03)

    def body(P):
        d, s = limb(P, spine, 9, 0.72)
        ph = np.where(s < 0.62, s / 0.052, 0.62 / 0.052 + (s - 0.62) / 0.040)
        ring = np.abs(np.sin(ph * math.pi)) ** 0.5
        small = np.clip(1.05 - s / 1.9, 0.18, 1)
        d = d + (0.011 * ring - 0.006) * small * (P[:, 2] < 1.04)
        return smin(d, head(P), 0.022)

    def tone(P, N):
        d, s = limb(P, spine, 9, 0.72)
        ph = np.where(s < 0.62, s / 0.052, 0.62 / 0.052 + (s - 0.62) / 0.040)
        ridge = 1 - np.abs(np.sin(ph * math.pi)) ** 0.5
        body_ = (head(P) > 0.012) * 1.0
        saddle = ease((np.sin(s * 9.5 + 0.8 + fbm(P, 6, 2)) - 0.45) / 0.3)
        a_, _, w = cells(P, 48, 4)
        c = paint("#c99242", ("#8a5a28", np.clip(0.4 + fbm(P, 5, 3), 0, 1) * 0.6), ("#5c3a1e", saddle * body_ * 0.75), ("#f0d9a0", ridge * body_ * 0.75), ("#f4e6c0", ease((0.18 - a_) / 0.08) * (w > 0.5) * 0.8))
        snout = ease((np.sin((P[:, 0] - 0.2) * 85) - 0.2) / 0.3) * (P[:, 0] > 0.21)
        return paint(c, ("#6b4522", snout * 0.55), ("#f0d9a0", ease((P[:, 0] - 0.075) / 0.05) * (P[:, 2] < 0.92) * (P[:, 2] > 0.45) * 0.45))
    k.body(body, (-0.18, -0.16, -0.02), (0.44, 0.16, 1.32), 0.0062, tone, "skin", far=3.0, plain=plain)

    def rest():
        pts = smooth_path(spine, 14)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts[:, :3], axis=0), axis=1))]
        if not k.coarse:  # thorns at the four corners of each ring
            at = 0.13
            while at < run[-1] * 0.93:
                p = np.array([np.interp(at, run, pts[:, m]) for m in range(4)])
                i = int(np.searchsorted(run, at))
                w = unit(pts[min(i + 1, len(pts) - 1), :3] - pts[max(i - 1, 0), :3])
                side = np.array((0, 1.0, 0))
                front = np.cross(side, w)
                for e, g in ((1, 0.75), (-1, 0.75), (1, -0.75), (-1, -0.75)):
                    o = unit(side * e * 0.72 + front * g)
                    c = p[:3] + (side * e * 0.72 * 0.72 + front * g * 0.9) * p[3] * 0.92
                    k.tube(np.array([c - o * p[3] * 0.10, c + o * p[3] * 0.20]), np.array([0.10, 0.012]) * p[3], "#f0d9a0", "skin", 6, False)
                at += 0.052 if at < 0.62 else 0.040
        fan = lambda V: paint("#e0b768", ("#8a5a28", ease((V[:, 0] + 0.235) / -0.02) * 0.6))
        rayed(k, [(-0.105, 0, 0.71), (-0.100, 0, 0.62), (-0.095, 0, 0.55)], [(-0.200, 0, 0.77), (-0.245, 0, 0.68), (-0.225, 0, 0.575), (-0.150, 0, 0.515)], fan, 0.008, 15, wave=0.010, rows=12, cols=46, matter="skin")
        for s in (-1, 1):
            rayed(k, [(0.06, 0.052 * s, 1.07), (0.05, 0.052 * s, 1.02)], [(0.03, 0.085 * s, 1.095), (-0.01, 0.105 * s, 1.05), (0.015, 0.085 * s, 1.005)], fan, 0.006, 8, rows=7, cols=26, matter="skin")
            k.eye_on(head, (0.165, 0.02 * s, 1.145), (0.15, s, 0.05), 0.0205, ("#e8c860", "#7a4a18"), 0.45, white="#4a3018", lid="#a87434", lids=0.9, sunk=0.45, sharp=0.86)
    k.twins(rest)
    return k.finish("seahorse", 0.12, 0.9)


def bubble_column():
    """A spring of gas on the sea floor, 0.7 m wide, 2.4 m high: a cracked mound with pale crusts, and some 170 bubbles that rise from it, small and round at the foot, larger and flattened
    like caps toward the top, each a thin shell with a bright rim."""
    k = Fish(173)

    def rock(P):
        d = ell(P, (0, 0, -0.03), (0.17, 0.15, 0.11)) - 0.035 * fbm(P, 8, 3) - 0.014 * fbm(P, 22, 4)
        return smax(d, 0.03 - np.hypot(P[:, 0], P[:, 1]) - 0.3 * np.maximum(0.10 - P[:, 2], 0), 0.03) * 0.75
    k.body(rock, (-0.25, -0.23, -0.05), (0.25, 0.23, 0.17), 0.0075, lambda P, N: paint("#6f6a62", ("#a89c84", np.clip(fbm(P, 6, 2) + 0.2, 0, 1) * 0.7), ("#d8d2c0", ease((0.10 - np.hypot(P[:, 0], P[:, 1])) / 0.05) * 0.8), ("#55603f", ease((fbm(P, 4, 7) - 0.1) / 0.2) * 0.6)) * (0.9 + 0.2 * fbm(P, 24, 3))[:, None], "stone", far=2.6)

    def build():
        d = np.random.default_rng(5)
        for i in range(170):
            t = d.random() ** 0.8
            r = (0.010 + 0.030 * t * d.random() + (0.022 if d.random() < 0.10 else 0)) * (0.9 + 0.4 * t)
            a, w = d.uniform(0, TAU), abs(d.normal(0, 0.035 + 0.12 * t))
            at = (w * math.cos(a) + 0.05 * math.sin(t * 9), w * math.sin(a) + 0.05 * math.cos(t * 7), 0.10 + 2.25 * t)
            if k.coarse and i % 2:
                continue
            flat = 1 - min(0.5, r * 11)
            nt, na = (4, 6) if k.coarse else (9, 14)
            T, A = np.meshgrid(np.linspace(0.02, math.pi - 0.02, nt), np.linspace(0, TAU, na, endpoint=False), indexing="ij")
            V = np.stack([r * np.sin(T) * np.cos(A), r * np.sin(T) * np.sin(A), r * flat * np.cos(T) * np.where(np.cos(T) < 0, 0.7, 1.0)], -1)
            n = np.cross(V[2, 0] - V[1, 0], V[1, 1] - V[1, 0])
            V2 = V + np.array(at)
            k.grid(V2[:, ::-1] if np.dot(n, V[1, 0]) < 0 else V2, mixed("#f4fdff", "#7fb9d6", np.clip(np.sin(T) ** 3 * 0.9 + 0.25 * (np.cos(T) < 0), 0, 1)), "glow", True)
    k.twins(build)
    return k.finish("bubble_column", 0.2, 0.9)


MODELS = {"bubble_column": bubble_column, "whale": whale, "shark": shark, "dolphin": dolphin, "manta_ray": manta_ray, "sea_turtle": sea_turtle, "clownfish": clownfish, "pufferfish": pufferfish, "fish_school": fish_school,
          "jellyfish": jellyfish, "octopus": octopus, "seahorse": seahorse}
if __name__ == "__main__":
    raise SystemExit(build_architecture.run(MODELS))
