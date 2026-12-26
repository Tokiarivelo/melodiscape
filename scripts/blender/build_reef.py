"""What stands on the floor of the sea (headless Blender): `python build_reef.py --out DIR [--only brain_coral]`.

Staghorn, brain coral, sea fan, tube sponges, anemone, starfish, urchin, crab, conch, kelp, seagrass and a wooden wreck of 15 m. After free photographs (credits in
`realistic-objects/MEMORY.md`). Metres, Z up, the foot at 0; the small ones (starfish, urchin, crab, conch, anemone) are drawn three to four times their size, so that
their grain has room. The vertex shader sways kelp, seagrass, fan and anemone by their height."""

from __future__ import annotations

import math

import build_architecture
import numpy as np
from beast_kit import TAU, UP, cells, fbm, folded, limb_at, paint, turned
from build_enchanted import mixed, unit
from build_sea import Fish, groove
from real_kit import srgb
from sculpt_kit import chain, ease, ell, smax, smin, smooth_path


def bedrock(k, r, h=0.10, seed=1, colors=("#8d8574", "#a08f86", "#6f7462")):
    """The lump of old reef a colony grows on: pitted stone, pink crusts, a skirt that goes under the sand."""
    def f(P):
        d = ell(P, (0, 0, -0.02), (r, r * 0.9, h))
        return (d - 0.20 * h * fbm(P, 2.2 / r, seed) - 0.08 * h * fbm(P, 9 / r, seed + 1)) * 0.8

    def tone(P, N):
        a, _, w = cells(P, 7 / r, seed)
        return paint(colors[0], (colors[1], ease((fbm(P, 3 / r, 5) - 0.05) / 0.2)), (colors[2], ease((fbm(P, 4 / r, 8) - 0.1) / 0.2)), ("#c98f98", ease((0.3 - a) / 0.2) * (w > 0.7) * 0.7)) * (0.85 + 0.25 * fbm(P, 22 / r, 2))[:, None]
    k.body(f, (-r * 1.25, -r * 1.2, -0.06), (r * 1.25, r * 1.2, h * 1.5), r / 34, tone, "stone", far=2.4, far_keep=0.7)


def staghorn_coral():
    """Staghorn thicket, 1.5 m across, 1.0 m high: some 90 round branches that fork and turn up, sleeved with small cups, tan with white growing tips."""
    k = Fish(181)
    bedrock(k, 0.52, 0.10, 3)
    d = np.random.default_rng(6)
    sticks = []

    def grow(p, way, r, long, depth):
        n = 5
        pts = [p]
        for i in range(n):
            way = unit(way + d.normal(0, 0.13, 3) + UP * 0.10)
            pts.append(pts[-1] + way * long / n)
        end = depth == 0 or long < 0.10
        sticks.append((np.array(pts), np.linspace(r, r * (0.42 if end else 0.72), n + 1), end))
        if end:
            return
        for i in range(2 + (d.random() < 0.55)):
            side = unit(np.cross(way, d.normal(0, 1, 3)))
            at = pts[-1] if i < 2 else pts[3]
            grow(at, unit(way * 0.75 + side * (0.62 if i else 0.35) + UP * 0.18), r * (0.74 if i < 2 else 0.62), long * d.uniform(0.66, 0.92), depth - 1)
    for i in range(11):
        a = TAU * i / 11 + d.normal(0, 0.2)
        lean = d.uniform(0.35, 1.0) if i else 0.05
        grow(np.array((0.22 * math.cos(a) * lean, 0.22 * math.sin(a) * lean, 0.05)), unit(np.array((math.cos(a) * lean, math.sin(a) * lean, 0.75))), d.uniform(0.030, 0.038), d.uniform(0.24, 0.32), 3)

    def build():
        for pts, r, end in sticks:
            q = smooth_path(np.column_stack([pts, r]), 1 if k.coarse else 3)
            c0 = len(k.v)
            k.tube(q[:, :3], q[:, 3], "#ffffff", "stone", 5 if k.coarse else 9, True)

            def dye(V, c):
                far = np.linalg.norm(V - pts[-1], axis=1)
                w = ease((0.075 - far) / 0.07) if end else np.zeros(len(V))
                return paint("#a9743c", ("#c99a58", np.clip(0.5 + 0.9 * fbm(V, 7, 2), 0, 1) * 0.6), ("#6f4a28", ease((0.30 - V[:, 2]) / 0.3) * 0.5), ("#f3e8d6", w * 0.95))
            k.dyed(c0, dye)
            if k.coarse:
                continue
            m = max(6, int(np.linalg.norm(pts[-1] - pts[0]) / 0.0150))
            for j in range(m):  # cups: short open cones that point to the tip
                u = (j + 0.5) / m * (len(q) - 1)
                i = min(int(u), len(q) - 2)
                p = q[i] + (q[i + 1] - q[i]) * (u - i)
                w = unit(q[i + 1, :3] - q[i, :3])
                side = unit(np.cross(w, UP + 0.3))
                b = j * 2.4
                o = side * math.cos(b) + np.cross(w, side) * math.sin(b)
                c = p[:3] + o * p[3] * 0.85
                way = unit(o + w * 0.8)
                e1 = unit(np.cross(way, w))
                e2 = np.cross(way, e1)
                A = np.linspace(0, TAU, 6)[:-1]
                ring = lambda rr, h: c + way * h + (e1[None] * np.cos(A)[:, None] + e2[None] * np.sin(A)[:, None]) * rr
                V = np.stack([ring(0.0072, 0), ring(0.0046, 0.0085), ring(0.002, 0.0055)])
                n = np.cross(V[1, 0] - V[0, 0], V[0, 1] - V[0, 0])
                tip = end and np.linalg.norm(p[:3] - pts[-1]) < 0.06
                cc = np.stack([np.broadcast_to(srgb(h), (5, 3)) for h in (("#dcc6a4", "#f6ecdc", "#c9ab84") if tip else ("#b07c42", "#dcb478", "#6a4726"))])
                f = np.dot(n, o) < 0
                k.grid(V[:, ::-1] if f else V, cc[:, ::-1] if f else cc, "stone", True)
    k.twins(build)
    return k.finish("staghorn_coral", 0.35, 0.9)


def brain_coral():
    """Brain coral, a boulder 1.1 m across and 0.62 m high: ridges that wind over the whole dome with a green valley between them, a dead patch near the foot, a pink skirt."""
    k = Fish(183)
    d = np.random.default_rng(12)
    ways = unit(d.normal(0, 1, (18, 3))) * TAU / 0.088
    ph = d.uniform(0, TAU, 18)

    def maze(P):
        Q = P + 0.02 * np.column_stack([fbm(P, 4, 1), fbm(P, 4, 2), fbm(P, 4, 3)])
        return np.cos(Q @ ways.T + ph).sum(1) / 4.2

    def plain(P):
        e = ell(P, (0, 0, 0.02), (0.54, 0.51, 0.58)) - 0.030 * fbm(P, 2.4, 4)
        return smax(e, -0.05 - P[:, 2], 0.03) * 0.92

    def body(P):
        d_ = plain(P)
        near = np.abs(d_) < 0.09
        if near.any():
            v = maze(P[near])
            w_ = np.clip((np.sqrt(v * v + 0.012) - 0.11) / 0.80, 0, 1)
            d_[near] -= (0.017 * np.sin(w_ * math.pi / 2) - 0.003 * ease((w_ - 0.72) / 0.28) - 0.009) * ease((P[near, 2] - 0.02) / 0.05)
        return d_

    def tone(P, N):
        v = np.abs(maze(P))
        ridge = ease((v - 0.10) / 0.34)
        crest = np.exp(-(((v - 0.52) / 0.10) ** 2))
        dead = ease((fbm(P, 2.6, 21) - 0.34) / 0.05)
        c = paint("#63703a", ("#a5824a", ridge), ("#8b6a34", crest * 0.5), ("#d9bd84", ease((v - 0.75) / 0.3) * 0.5), ("#8f8a78", dead * 0.85), ("#b98088", ease((0.06 - P[:, 2]) / 0.05) * 0.8))
        return c * (0.92 + 0.14 * fbm(P, 30, 3))[:, None]
    k.body(body, (-0.62, -0.60, -0.05), (0.62, 0.60, 0.66), 0.0098, tone, "stone", far=3.0, plain=plain, far_keep=0.8)
    return k.finish("brain_coral", 0.2, 0.9)


def coral_fan():
    """Gorgonian sea fan, 1.25 m high and 1.4 m wide, flat across the current: a short trunk, main ribs that fork, and a net of twigs that join them; wine red to violet."""
    k = Fish(185)
    bedrock(k, 0.20, 0.07, 7)
    d = np.random.default_rng(9)
    lines = []

    def grow(p, a, r, long, depth):
        n = 5
        pts = [p]
        for i in range(n):
            a += d.normal(0, 0.07) - 0.035 * (a if abs(a) > 1.35 else 0)
            q = pts[-1] + np.array((d.normal(0, 0.0045), math.sin(a), math.cos(a))) * long / n
            q[0] = np.clip(q[0], -0.03, 0.03)
            pts.append(q)
        lines.append((np.array(pts), r, r * 0.74, depth))
        if depth == 0 or r < 0.0016:
            return
        spread = 0.42 if depth > 4 else 0.36
        for s in (-1, 1):
            grow(pts[-1], a + s * spread * d.uniform(0.7, 1.15), r * 0.72, long * d.uniform(0.80, 0.94), depth - 1)
        if depth > 1:
            grow(pts[2], a + d.choice((-1, 1)) * 0.75, r * 0.5, long * 0.72, min(depth - 2, 3))
    grow(np.array((0, 0, 0.03)), 0.0, 0.021, 0.180, 8)
    pts = np.concatenate([l[0][2:] for l in lines])
    links = []
    for i in d.permutation(len(pts))[:4200]:  # the net: short bridges between neighbours
        e = pts - pts[i]
        dist = np.linalg.norm(e, axis=1)
        near = np.where((dist > 0.014) & (dist < 0.042) & (np.abs(e[:, 1]) > np.abs(e[:, 2]) * 0.8))[0]
        if len(near):
            links.append((pts[i], pts[d.choice(near)]))

    def build():
        for q, r0, r1, depth in lines:
            if k.coarse and r0 < 0.0024 and depth == 0 and (len(q) + int(q[-1][2] * 1000)) % 2:
                continue
            n0 = len(k.v)
            k.tube(q[:: 5 if k.coarse else 1], np.linspace(r0, r1, len(q[:: 5 if k.coarse else 1])) * (1.7 if k.coarse else 1), "#ffffff", "skin", 3 if k.coarse else (10 if r0 > 0.006 else 4), depth == 0)
            k.dyed(n0, lambda V, c, r_=r0: paint("#a3264a", ("#7a3a8c", ease((V[:, 2] - 0.55) / 0.6) * 0.8), ("#5d1730", np.full(len(V), 0.6 if r_ > 0.007 else 0.0)), ("#d86a86", np.clip(fbm(V, 14, 2), 0, 1) * 0.6)))
        for a, b in links[:: 4 if k.coarse else 1]:
            k.tube(np.array([a, b]), 0.0013 if not k.coarse else 0.003, "#9c3566", "skin", 3 if k.coarse else 4, False)
    k.twins(build)
    return k.finish("coral_fan", 0.3, 0.9)


def tube_sponge():
    """Tube sponges, a clump of nine pipes 0.35 to 1.05 m high that share one foot: open mouths with a thin paler lip, dark inside, lumpy ribbed walls, orange to violet."""
    k = Fish(187)
    d = np.random.default_rng(14)
    pipes = []
    for i in range(9):
        a = TAU * i / 8 + d.normal(0, 0.25)
        r = 0.0 if i == 8 else d.uniform(0.17, 0.27)
        h = 1.05 if i == 8 else d.uniform(0.35, 0.92)
        lean = d.uniform(0.10, 0.28) * (r > 0)
        pipes.append((np.array((r * math.cos(a), r * math.sin(a), 0.0)), np.array((math.cos(a) * lean, math.sin(a) * lean, 1.0)), h, d.uniform(0.060, 0.085), ("#d9722a", "#c9581f", "#e08c3a", "#8a4a8c")[i % 4], i))

    def foot(P):
        x = ell(P, (0, 0, 0.0), (0.36, 0.34, 0.13)) - 0.02 * fbm(P, 7, 3)
        for p, w, h, r, *_ in pipes:
            x = smin(x, chain(P, [(p[0], p[1], 0.0, r * 0.95), (*(p + unit(w) * 0.10), r * 0.85)]), 0.05)
        return x
    k.body(foot, (-0.46, -0.44, -0.04), (0.46, 0.44, 0.24), 0.0145, lambda P, N: paint("#b0592c", ("#6f3f5c", np.clip(fbm(P, 4, 2) + 0.2, 0, 1) * 0.6), ("#8d8574", ease((0.03 - P[:, 2]) / 0.05))) * (0.9 + 0.2 * fbm(P, 26, 4))[:, None], "stone", far=2.6)

    def build():
        for p, w, h, r, col, i in pipes:
            rows, cols = (6, 9) if k.coarse else (64, 48)
            w = unit(w)
            e1 = unit(np.cross(w, (0.2, 1, 0)))
            e2 = np.cross(w, e1)
            a = np.linspace(0, TAU, cols, endpoint=False)
            t = np.linspace(0, 1, rows)[:, None]
            bend = np.array((math.cos(i * 1.7), math.sin(i * 1.7), 0)) * 0.05
            axis = p + w * (t * h) + bend * np.sin(t * math.pi)
            ring3 = np.stack(np.broadcast_arrays(np.cos(a) * 0.75 + i * 3, np.sin(a) * 0.75, t * h * 5.5), -1).reshape(-1, 3)
            lump = 0.0 if k.coarse else (0.17 * fbm(ring3, 1.5, i) + 0.09 * np.abs(fbm(ring3, 4.5, i + 9)) - 0.05).reshape(rows, cols) + 0.030 * np.sin(a * 11 + 2.5 * np.sin(t * h * 9 + i)) + 0.03 * np.sin(t * h * 34 + i)
            R = r * (0.86 + 0.22 * t + 0.10 * np.sin(t * 7 + i)) * (1 + lump) * (1 - 0.10 * ease((t - 0.93) / 0.07))
            ring = lambda A, r_: A[:, None] + r_[..., None] * (e1 * np.cos(a)[None, :, None] + e2 * np.sin(a)[None, :, None])
            V = ring(axis, R * np.ones_like(a))
            c = mixed(col, "#f2c08a", ease((t - 0.90) / 0.10) * np.ones_like(a)) * (0.80 + 1.6 * lump + 0.20 * t)[..., None]
            n = np.cross(V[1, 0] - V[0, 0], V[0, 1] - V[0, 0])
            f = np.dot(n, V[0, 0] - axis[0]) < 0
            k.grid(V[:, ::-1] if f else V, np.clip(c, 0, 1)[:, ::-1] if f else np.clip(c, 0, 1), "stone", True)
            ti = np.linspace(1, 0.25, 4 if k.coarse else 16)[:, None]
            ax = p + w * (ti * h) + bend * np.sin(ti * math.pi)
            Ri = R[-1:] * (1 - 0.16 * ease((1 - ti) / 0.03) - 0.2 * (1 - ti))
            V = np.concatenate([V[-1:], ring(ax, Ri)[1:]])
            c = mixed("#f2c08a", "#3a1a12", ease((1 - ti) / 0.35) * np.ones_like(a))
            k.grid(V[:, ::-1] if f else V, c[:, ::-1] if f else c, "stone", True)
    k.twins(build)
    return k.finish("tube_sponge", 0.4, 0.9)


def sea_anemone():
    """Magnificent anemone (40 cm, drawn at 1.0 m): a violet column, a wavy disc and 210 fingers that lean with the water, olive to tan, each with a swollen pink tip."""
    k = Fish(189)

    def build():
        s = 14 if k.coarse else 56
        a = np.linspace(0, TAU, s, endpoint=False)
        prof = np.array([(0.30, -0.02), (0.27, 0.05), (0.225, 0.13), (0.235, 0.21), (0.30, 0.27), (0.37, 0.31), (0.33, 0.325), (0.20, 0.30), (0.05, 0.285), (0.004, 0.28)])
        if not k.coarse:
            prof = smooth_path(np.column_stack([prof[:, 0], np.zeros(len(prof)), prof[:, 1]]), 5)[:, [0, 2]]
        wav = 1 + (0.05 * np.sin(a * 5) + 0.04 * np.sin(a * 8 + 1)) * np.clip((prof[:, 0:1] - 0.22) / 0.12, 0, 1)
        V = np.stack([prof[:, :1] * wav * np.cos(a), prof[:, :1] * wav * np.sin(a), prof[:, 1:] + 0.0 * a + 0.03 * np.sin(a * 5) * np.clip((prof[:, :1] - 0.25) / 0.1, 0, 1)], -1)
        c = mixed("#6d4a62", "#a98668", ease((prof[:, 1:] - 0.10) / 0.16) * np.ones_like(a)) * (0.92 + 0.10 * np.sin(a * 24))[None, :, None]
        n = np.cross(V[2, 0] - V[1, 0], V[1, 1] - V[1, 0])
        f = np.dot(n, V[1, 0] * (1, 1, 0)) < 0
        k.grid(V[:, ::-1] if f else V, c[:, ::-1] if f else c, "skin", True)
        m = 210
        for i in range(m):
            if k.coarse and i % 3:
                continue
            r = 0.10 + 0.255 * math.sqrt((i + 0.5) / m)
            b = i * 2.39996
            out = r / 0.36
            p = np.array((r * math.cos(b), r * math.sin(b), 0.285 + 0.03 * out))
            long = 0.26 + 0.10 * math.sin(i * 1.3) * 0.6
            way = np.array((math.cos(b) * out * 1.25, math.sin(b) * out * 1.25, 1.25 - 0.85 * out**2))
            t = np.linspace(0, 1, 4 if k.coarse else 11)[:, None]
            w = np.array((math.sin(i * 0.9), math.cos(i * 1.7), 0)) * 0.06
            q = p + unit(way) * long * t + np.array((0.10, 0.03, 0)) * t**2 + w * np.sin(t * 4) * t + UP * 0.03 * np.sin(t * math.pi)
            rad = 0.0155 * (1 - 0.30 * t[:, 0]) * (1 + 0.55 * np.exp(-(((t[:, 0] - 0.93) / 0.07) ** 2)))
            n0 = len(k.v)
            k.tube(q, rad * (1.5 if k.coarse else 1), "#ffffff", "skin", 4 if k.coarse else 9, True)
            tip, foot = q[-1], q[0]
            k.dyed(n0, lambda V, c_, tip=tip, foot=foot, i=i: paint("#a9924e", ("#7d7a3c", np.full(len(V), 0.5 + 0.5 * math.sin(i * 2.2))), ("#d9c48a", ease((np.linalg.norm(V - foot, axis=1) - 0.10) / 0.15) * 0.7), ("#e07fa8", ease((0.048 - np.linalg.norm(V - tip, axis=1)) / 0.02))))
    k.twins(build)
    return k.finish("sea_anemone", 0.2, 0.9)


def starfish():
    """Red-knobbed cushion star (28 cm, drawn at 1.0 m): five thick arms, one lifted, rows of knobs along each and round the edge, a net of red lines on warm orange."""
    k = Fish(191)
    arms = []
    for i in range(5):
        a = TAU * i / 5 + 0.10 * math.sin(i * 2.0)
        bend = 0.22 * math.sin(i * 1.7 + 0.5)
        q = []
        for t in np.linspace(0, 1, 6):
            b = a + bend * t**2
            q.append((0.50 * t * math.cos(b), 0.50 * t * math.sin(b), 0.052 - 0.022 * t + (0.10 * t**3 if i == 1 else 0), 0.105 * (1 - t) ** 0.8 + 0.034))
        arms.append(np.array(q))
    knobs = []
    for q in arms:
        s = smooth_path(q, 10)
        for t in np.linspace(0.10, 0.97, 9):
            p = np.array([np.interp(t, np.linspace(0, 1, len(s)), s[:, j]) for j in range(4)])
            i = min(int(t * (len(s) - 1)), len(s) - 2)
            w = unit(s[i + 1, :3] - s[i, :3])
            side = np.array((-w[1], w[0], 0))
            knobs.append((*(p[:3] + UP * p[3] * 0.62), 0.021 * (1.15 - 0.45 * t)))
            for e in (-1, 1):
                knobs.append((*(p[:3] + side * e * p[3] * 0.93 + UP * 0.010), 0.016 * (1.15 - 0.4 * t)))
                knobs.append((*(p[:3] + side * e * p[3] * 0.52 + UP * p[3] * 0.52 + w * 0.024), 0.014 * (1.15 - 0.4 * t)))
    knobs = np.array(knobs)

    def plain(P):
        Q = P * (1, 1, 1.45)
        d = ell(P, (0, 0, 0.045), (0.16, 0.16, 0.088))
        for q in arms:
            d = smin(d, limb_at(Q, q * (1, 1, 1.45, 1), 6, margin=0.12), 0.055)
        return smax(d, -P[:, 2], 0.012) * 0.8

    def body(P):
        d = plain(P)
        near = np.abs(d) < 0.05
        if near.any():
            e = np.linalg.norm(P[near][:, None] - knobs[None, :, :3], axis=2) - knobs[None, :, 3]
            a, b, _ = cells(P[near], 30, 3)
            d[near] = smin(d[near] - 0.0035 * ease((b - a) / 0.3) * (P[near, 2] > 0.01), e.min(1), 0.012)
        return d

    def tone(P, N):
        e = (np.linalg.norm(P[:, None] - knobs[None, :, :3], axis=2) - knobs[None, :, 3]).min(1)
        a, b, _ = cells(P, 30, 3)
        c = paint("#d8702c", ("#efa35a", np.clip(0.4 + fbm(P, 6, 1), 0, 1) * 0.6), ("#a8301f", ease((0.20 - (b - a)) / 0.10) * 0.8), ("#b5241c", ease((0.006 - e) / 0.005)))
        return paint(c, ("#e6c29a", ease((0.02 - P[:, 2]) / 0.02) * 0.7)) * (0.93 + 0.12 * fbm(P, 24, 6))[:, None]
    k.body(body, (-0.56, -0.58, -0.01), (0.60, 0.58, 0.22), 0.0072, tone, "skin", far=3.2, plain=plain)
    return k.finish("starfish", 0.12, 0.9)


def sea_urchin():
    """Long-spined urchin (test 8 cm, drawn at 1.1 m over the spines): a dark ball ribbed in five, 420 needles of two lengths ringed pale and violet, turned mostly up and out."""
    k = Fish(193)

    def build():
        s = 16 if k.coarse else 60
        n0 = len(k.v)
        k.lathe([(0.0, 0.001), (0.0, 0.10), (0.03, 0.17), (0.09, 0.205), (0.16, 0.195), (0.22, 0.14), (0.25, 0.05), (0.252, 0.001)], (0, 0, 0.02), "#ffffff", "skin", "Z", s)
        k.dyed(n0, lambda V, c: paint("#2a1e38", ("#5a3f78", ease((np.cos(np.arctan2(V[:, 1], V[:, 0]) * 10) - 0.3) / 0.4)), ("#7fb4d8", ease((np.cos(np.arctan2(V[:, 1], V[:, 0]) * 5) - 0.975) / 0.02) * 0.8)))
        m = 420
        i = np.arange(m) + 0.5
        z = 1 - 1.55 * i / m
        th = i * 2.39996
        d = np.stack([np.sqrt(1 - z * z) * np.cos(th), np.sqrt(1 - z * z) * np.sin(th), z], -1)
        for j, w in enumerate(d):
            if k.coarse and j % 3:
                continue
            foot = np.array((0, 0, 0.13)) + w * (0.195, 0.195, 0.12)
            way = unit(w * (1, 1, 0.9) + np.array((0.10 * math.sin(j), 0.10 * math.cos(j * 1.7), 0.14)))
            long = (0.40 + 0.07 * math.sin(j * 1.9)) * (1 if j % 4 else 0.45)
            if foot[2] + way[2] * long < 0.012:
                long = max(0.05, (foot[2] - 0.012) / max(-way[2], 1e-3))
            n = 3 if k.coarse else 9
            t = np.linspace(0, 1, n)
            n0 = len(k.v)
            k.tube(foot + way * long * t[:, None], (0.0085 if not k.coarse else 0.012) * (1 - 0.90 * t), "#ffffff", "paint", 3 if k.coarse else 6, False)
            k.dyed(n0, lambda V, c, foot=foot: paint("#38264c", ("#cdbfdc", ease((np.sin(np.linalg.norm(V - foot, axis=1) * 62) - 0.1) / 0.3) * 0.75)))
    k.twins(build)
    return k.finish("sea_urchin", 0.2, 0.9)


def crab():
    """Sally Lightfoot crab (shell 8 cm, drawn at 1.4 m across the legs), its face to +x: a domed shield scored with fine lines, four pairs of flat red legs with dark hairy tips,
    short stout claws, eyes on stalks over a blue face."""
    k = Fish(195)
    legs = []
    for i, (x, a, long) in enumerate(((0.13, 38, 0.98), (0.02, 12, 1.10), (-0.09, -14, 1.08), (-0.19, -42, 0.92))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        at = lambda r, z, x=x, c=c, s=s: (x + r * long * s, 0.20 + r * long * c, z)
        legs.append([(*at(-0.05, 0.125), 0.040), (*at(0.06, 0.150), 0.040), (*at(0.26, 0.275), 0.048), (*at(0.31, 0.265), 0.032), (*at(0.45, 0.120), 0.028), (*at(0.52, 0.004), 0.007)])

    def shield(P):
        w = 0.225 + 0.035 * np.exp(-(((P[:, 0] - 0.03) / 0.14) ** 2)) - 0.10 * np.clip((-P[:, 0] - 0.08) / 0.16, 0, 1) ** 1.5
        r = np.sqrt((np.abs(P[:, 0]) / 0.235) ** 2.6 + (np.abs(P[:, 1]) / w) ** 2.6)
        top = 0.150 + 0.095 * np.clip(1 - r**2.2, 0, 1) ** 0.7
        low = 0.125 - 0.062 * np.clip(1 - r**3, 0, 1) ** 0.6
        flat = np.maximum(P[:, 2] - top, low - P[:, 2])
        out = (r - 1) * 0.225
        return np.where(out > 0, np.hypot(out, np.maximum(flat, 0)), np.maximum(flat, out)) * 0.75

    def claw(F):
        d = limb_at(F, [(0.14, 0.15, 0.125, 0.042), (0.24, 0.235, 0.110, 0.045), (0.31, 0.245, 0.095, 0.038)], 4)
        palm = ell(turned(F, (0.375, 0.175, 0.090), z=-52), (0, 0, 0), (0.105, 0.043, 0.062))
        d = smin(d, palm, 0.022)
        d = smin(d, chain(F, [(0.415, 0.125, 0.110, 0.036), (0.440, 0.075, 0.108, 0.024), (0.430, 0.030, 0.090, 0.008)]), 0.012)
        return smin(d, chain(F, [(0.400, 0.120, 0.062, 0.030), (0.425, 0.072, 0.060, 0.019), (0.424, 0.034, 0.076, 0.007)]), 0.008)

    def plain(P):
        F = folded(P)
        d = smin(shield(P), claw(F), 0.012)
        for q in legs:
            d = smin(d, limb_at(F, q, 5, flat=1.0, margin=0.1), 0.014)
        return d

    def body(P):
        F = folded(P)
        s = np.sin(F[:, 1] * 95 + 22 * F[:, 0] + 2.0 * np.sin(P[:, 0] * 18))
        up = ease((P[:, 2] - 0.16) / 0.03) * (shield(P) < 0.02)
        g, _ = groove(F * (1, 1, 0), [(0.10, 0.0, 0), (0.03, 0.055, 0), (-0.05, 0.060, 0), (-0.09, 0.0, 0)], 0.007, 0.008)
        gap = 0.012 * np.exp(-(((np.hypot(F[:, 0] - 0.31, F[:, 1] - 0.245)) - 0.045) / 0.006) ** 2) * (F[:, 0] > 0.25)
        return plain(P) + up * (0.0032 * np.clip(s - 0.4, 0, 1) + g) + gap

    def tone(P, N):
        F = folded(P)
        s = np.sin(F[:, 1] * 95 + 22 * F[:, 0] + 2.0 * np.sin(P[:, 0] * 18))
        on = ease((0.012 - shield(P)) / 0.01)
        top = paint("#7e2a1c", ("#c9641f", np.clip(0.3 + fbm(P, 9, 2), 0, 1)), ("#e7b04a", ease((s - 0.45) / 0.3) * 0.75), ("#3f6f86", ease((P[:, 0] - 0.13) / 0.05) * 0.7), ("#d9c8b0", ease((0.105 - P[:, 2]) / 0.02) * 0.9))
        far = np.hypot(F[:, 0], F[:, 1])
        spots, _, w = cells(P, 42, 6)
        leg = paint("#c23a1e", ("#e8783a", np.clip(0.3 + fbm(P, 12, 5), 0, 1) * 0.8), ("#f2c78a", ease((0.24 - spots) / 0.08) * (w > 0.5) * 0.7), ("#5a1a12", ease((0.055 - P[:, 2]) / 0.05) * (far > 0.5)), ("#e8b0b8", ease((F[:, 0] - 0.39) / 0.03) * (F[:, 1] < 0.16) * 0.7))
        return (top * on[:, None] + leg * (1 - on)[:, None]) * (0.93 + 0.12 * fbm(P, 30, 3))[:, None]
    k.body(body, (-0.62, -0.82, -0.01), (0.86, 0.82, 0.34), 0.0088, tone, "scale", far=2.8, plain=plain)

    def rest():
        for s in (-1, 1):
            k.tube(np.array([(0.205, 0.085 * s, 0.165), (0.232, 0.095 * s, 0.200), (0.238, 0.098 * s, 0.222)]), np.array([0.016, 0.014, 0.012]), "#7e2a1c", "scale", 6 if k.coarse else 12, False)
            k.eye((0.240, 0.099 * s, 0.232), (0.8, 0.5 * s, 0.35), 0.0215, ("#2a1418", "#0c0608"), 0.4, white="#1a0c10", lids=0)
            for i in range(0 if k.coarse else 60):  # bristles near the claws of the legs
                q = legs[i % 4]
                t = 0.35 + 0.6 * ((i * 0.618) % 1)
                p = np.array(q[4][:3]) * (1 - t) + np.array(q[5][:3]) * t
                b = i * 2.4
                o = np.array((math.cos(b), math.sin(b), 0.15))
                k.tube(np.array([p * (1, s, 1), (p + o * (0.030 + 0.012 * math.sin(i))) * (1, s, 1)]), np.array([0.0022, 0.0004]), "#3a1410", "fur", 3, False)
    k.twins(rest)
    return k.finish("crab", 0.12, 0.9)


def seashell():
    """Queen conch (24 cm, drawn at 0.85 m) lying on its mouth: a spire of eight whorls, a crown of blunt horns on the last two, spiral ribs, a wide flared lip, pink and glossy within."""
    k = Fish(197)

    def build():
        turns, nt, nu = 6.6, 70 if k.coarse else 760, 10 if k.coarse else 40
        t = np.linspace(0, 1, nt)[:, None]
        th = t * turns * TAU
        grow = 0.0045 + 0.165 * np.exp(-(1 - t) * 4.0)
        u = np.linspace(0, TAU, nu, endpoint=False)[None]
        last = ease((t - 0.86) / 0.14)
        # the section of the tube: a drop, long toward the canal (-axis), a shoulder where the horns stand
        cx = 0.52 * np.cos(u) * (1 - 0.18 * np.sin(u))
        cz = 0.70 * np.sin(u) - 0.62 * np.clip(-np.sin(u), 0, 1) ** 1.6
        horn = np.clip(np.sin(th * 7.5 / 1.0), 0, 1) ** 2.2 * np.exp(-(((u - 0.95 + 0.0) / 0.42) ** 2)) * ease((t - 0.45) / 0.3) * (1 - 0.55 * last)
        rib = 0.0 if k.coarse else 0.014 * np.sin(u * 30) + 0.006 * np.sin(th * 41 + 2 * np.sin(u * 5))
        flare = last * np.exp(-(((np.mod(u + 0.5, TAU) - 0.75) / 0.95) ** 2)) * 1.25
        r = grow * (0.62 + cx * (1 + flare) + 0.62 * horn + rib)
        z = -1.0 * grow * 1.45 + grow * (cz * (1 + 0.42 * last) + 0.30 * horn)
        V = np.stack([r * np.cos(th), r * np.sin(th), z + 0.0 * r], -1)
        nn = np.cross(V[nt // 2 + 1, 0] - V[nt // 2, 0], V[nt // 2, 1] - V[nt // 2, 0])
        f = np.dot(nn, V[nt // 2, 0] - V[nt // 2].mean(0)) < 0
        P = V.reshape(-1, 3)
        stripe = ease((np.sin(th * 9 + 3 * fbm(P, 12, 3).reshape(V.shape[:2])) - 0.35) / 0.3)
        c = mixed("#e9d3ae", "#b57a48", stripe * 0.75) * (0.90 + 5.0 * rib + 0.10 * horn)[..., None]
        c = np.where((t > 0.975)[..., None], srgb("#f0a593"), c)
        tip = V[-1]
        inner = np.stack([tip * (1 - s) + (tip.mean(0) + np.array((0.0, 0.02, 0.05)) * s) * s for s in (0.0, 0.06, 0.25, 0.55, 0.85)])
        ci = np.stack([np.broadcast_to(srgb(h), (nu, 3)) for h in ("#f4b7a2", "#ef9a8c", "#e8838a", "#c9606c", "#7a2f3c")])
        # laid down: the spire to -x, the mouth to the ground
        a = math.radians(92)
        lay = np.array([[0, 0, -1.0], [0, 1.0, 0], [1.0, 0, 0]])
        spin = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        M = spin @ lay
        W, I = V @ M.T, inner @ M.T
        base = W[..., 2].min()
        W[..., 2] -= base + 0.012
        I[..., 2] -= base + 0.012
        k.grid(W[:, ::-1] if f else W, np.clip(c[:, ::-1] if f else c, 0, 1), "stone" if k.coarse else "paint", True)
        k.grid(I[:, ::-1] if f else I, ci[:, ::-1] if f else ci, "paint", True, both=0.004)
    k.twins(build)
    return k.finish("seashell", 0.12, 0.9)


def kelp():
    """Giant kelp, 4.2 m high: six stems that twist together from one holdfast, gas floats, each with its long crinkled blade toward the current, olive to gold where light comes through."""
    k = Fish(199)
    bedrock(k, 0.30, 0.09, 11)
    d = np.random.default_rng(21)
    stems = []
    for i in range(6):
        a = TAU * i / 6
        h = 4.1 * (1 - 0.10 * (i % 3)) - 0.25 * (i > 3)
        t = np.linspace(0, 1, 15)
        q = np.column_stack([0.07 * math.cos(a) + 0.13 * np.sin(t * 5 + i * 1.1) * t + 0.20 * t**2 * math.cos(a), 0.07 * math.sin(a) + 0.13 * np.cos(t * 4 + i * 2) * t + 0.20 * t**2 * math.sin(a), 0.05 + h * t])
        stems.append(smooth_path(q, 5))
    leaves = []
    for i, q in enumerate(stems):
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        at, j = 0.45 + 0.05 * i, 0
        while at < run[-1]:
            p = np.array([np.interp(at, run, q[:, m]) for m in range(3)])
            leaves.append((p, i * 1.3 + j * 2.4, d.uniform(0.42, 0.66) * (0.75 if at > run[-1] - 0.3 else 1), d.uniform(0.8, 1.2), at / run[-1]))
            at += d.uniform(0.15, 0.22)
            j += 1

    def build():
        for q in stems:
            k.tube(q[:: 6 if k.coarse else 1], 0.012 if not k.coarse else 0.018, "#6f6a2a", "skin", 4 if k.coarse else 8, True)
        for i in range(0 if k.coarse else 26):  # roots of the holdfast
            a = i * 2.4
            r = 0.10 + 0.12 * ((i * 0.37) % 1)
            k.tube(smooth_path(np.array([(0.03 * math.cos(a), 0.03 * math.sin(a), 0.15), (r * 0.6 * math.cos(a), r * 0.6 * math.sin(a), 0.12), (r * math.cos(a + 0.3), r * math.sin(a + 0.3), 0.045)]), 4), np.linspace(0.011, 0.006, 9), "#7d6a34", "skin", 6, True)
        for n, (p, a, long, wide, up) in enumerate(leaves):
            if k.coarse and n % 2:
                continue
            out = np.array((math.cos(a), math.sin(a), 0.0))
            w0 = unit(out + UP * 0.55 + np.array((0.35, 0, 0)))
            if not k.coarse:
                k.tube(np.array([p, p + w0 * 0.02, p + w0 * 0.035, p + w0 * 0.055, p + w0 * 0.075, p + w0 * 0.085]), np.array([0.004, 0.006, 0.015, 0.0185, 0.012, 0.005]), "#a8953a", "skin", 9, False)
            nt, nu = (5, 3) if k.coarse else (26, 9)
            t, u = np.meshgrid(np.linspace(0, 1, nt), np.linspace(-1, 1, nu), indexing="ij")
            side = unit(np.cross(UP, out) + 0.4 * UP * math.sin(n * 1.7))
            half = 0.052 * wide * np.clip(np.sin(np.clip(t * 0.93 + 0.045, 0, 1) * math.pi), 0.02, 1) ** 0.7 * (1.6 if k.coarse else 1)
            spine = (p + w0 * 0.08)[None, None] + (w0 * long)[None, None] * t[..., None] - UP * (long * 0.75 * t**1.8)[..., None] + np.array((0.16, 0.0, 0)) * (t**2)[..., None]
            nrm = unit(np.cross(side, w0))
            wave = 0 if k.coarse else 0.013 * np.abs(u) * np.sin(t * 40 + n + 2 * u) + 0.007 * np.sin(t * 23 + u * 5 + n)
            V = spine + side * (u * half)[..., None] + nrm * (wave * np.ones_like(t))[..., None] - UP * (0.012 * u * u)[..., None]
            c = mixed("#7a7424", "#b99a34", np.clip(up * 0.8 + 0.25 * np.sin(n * 2.1), 0, 1) * np.ones_like(t)) * (0.86 + 0.18 * np.sin(t * 40 + n) * np.abs(u) + 0.14 * np.exp(-((u / 0.12) ** 2)))[..., None]
            k.sheet(V, np.clip(c, 0, 1), 0.003 if not k.coarse else 0.006, "skin")
    k.twins(build)
    return k.finish("kelp", 0.5, 0.9)


def seagrass():
    """A tuft of eelgrass, 1.0 m high: 110 flat ribbons that lean and curl over, fresh green with a pale foot, some torn and brown at the end, tiny white rings of life on the old ones."""
    k = Fish(201)
    d = np.random.default_rng(23)
    blades = [(d.uniform(0, TAU), 0.17 * math.sqrt(d.random()), d.uniform(0.55, 1.02), d.uniform(0.006, 0.0095), d.uniform(0, TAU), d.random()) for _ in range(110)]

    def build():
        k.lathe([(-0.02, 0.001), (-0.02, 0.24), (0.01, 0.20), (0.035, 0.10), (0.042, 0.001)], (0, 0, 0), "#b6a27a", "stone", "Z", 8 if k.coarse else 28)
        for i, (a, r, h, w, tw, age) in enumerate(blades):
            if k.coarse and i % 3:
                continue
            nt, nu = (5, 2) if k.coarse else (22, 3)
            t, u = np.meshgrid(np.linspace(0, 1, nt), np.linspace(-1, 1, nu), indexing="ij")
            out = np.array((math.cos(a), math.sin(a), 0.0))
            side = np.array((math.cos(tw), math.sin(tw), 0.0))
            lean = out * (0.10 + 0.9 * r) + np.array((0.22, 0.05, 0))
            spine = out * r + lean * (t**1.8)[..., None] * h + UP * (h * (t - 0.20 * t**3))[..., None] + np.cross(side, UP) * (0.02 * np.sin(t * 6 + i))[..., None]
            half = w * (1.9 if k.coarse else 1) * np.clip(1.05 - t**7, 0.12, 1)
            V = spine + side * (u * half)[..., None] + np.cross(side, UP) * (0.0025 * u * u)[..., None]
            c = mixed("#3f7a2c", "#8fbf4a", np.clip(t * 0.8 + 0.2 * math.sin(i), 0, 1))
            c = mixed("#cfd49a", "#ffffff", 0 * t) * (1 - ease(t / 0.10))[..., None] + c * ease(t / 0.10)[..., None]
            if age > 0.6:
                brown = ease((t - 0.62 - 0.2 * math.sin(i * 3)) / 0.15)[..., None]
                c = c * (1 - brown) + srgb("#8a6a34") * brown
                spot = (np.sin(t * 61 + i) > 0.93)[..., None] * 0.6
                c = c * (1 - spot) + srgb("#e8e4d4") * spot
            k.sheet(V, np.clip(c * (0.9 + 0.12 * (1 - np.abs(u)))[..., None], 0, 1), 0.0016 if not k.coarse else 0.003, "skin")
    k.twins(build)
    return k.finish("seagrass", 0.3, 0.9)


# -- wreck ----------------------------------------------------------------------------------------------------------------
def shipwreck():
    """A wooden schooner of 15 m that has lain for a century on its side of the sand, bow to +x, heeled 14 degrees: oak ribs bare amidships where the planks are gone, strakes with gaps, half
    a deck on its beams with an open hatch, a snapped mast across the rail, stem post, rudder on two pintles, anchor, chain, weed, sponges and coral on all of it."""
    k = Fish(203)
    d = np.random.default_rng(31)
    LONG = 14.0
    heel = math.radians(14)

    def hull(s, h):
        """Half width and height of the skin; s 0 stern .. 1 bow, h 0 keel .. 1 rail."""
        full = np.clip(np.sin(np.clip(0.12 + 0.88 * s, 0, 1) ** 0.9 * math.pi) ** 0.55, 0, 1) * (1 - 0.0 * s)
        full = np.where(s < 0.35, np.maximum(full, 0.72 + 0.28 * s / 0.35), full) * np.where(s > 0.55, np.sqrt(np.clip(1 - ((s - 0.55) / 0.45) ** 2.6, 0, 1)), 1)
        y = 2.05 * full * np.clip(h, 0, 1) ** np.where(s > 0.6, 0.62 + 0.9 * (s - 0.6), np.where(s < 0.25, 0.62 + 1.4 * (0.25 - s), 0.62)) * (1 - 0.06 * np.clip(h - 0.8, 0, 1) * 5)
        z = 2.75 * h + 0.55 * np.abs(2 * s - 0.9) ** 2.2 * h
        return y, z

    def at(s, h, e):
        s, h = np.asarray(s, float), np.asarray(h, float)
        y, z = hull(s, h)
        x = -LONG / 2 + LONG * s + 0.9 * np.clip(s - 0.8, 0, 1) / 0.2 * h * 0.9
        return np.stack(np.broadcast_arrays(x, e * y, z), -1)

    def lie(V):
        V = np.asarray(V, float)
        c, s = math.cos(heel), math.sin(heel)
        return np.stack([V[..., 0], V[..., 1] * c - V[..., 2] * s, V[..., 1] * s + V[..., 2] * c - 0.62], -1)
    woods = ("#6b5a44", "#5a4c3a", "#77664c", "#4f4636", "#665f4a")

    def crust(V, c, more=0.0):
        a, _, w = cells(V, 3.2, 4)
        c = c * (0.80 + 0.35 * fbm(V, 6, 2) + 0.10 * np.sin(V[:, 2] * 60 + 4 * fbm(V, 2, 6)))[:, None]
        grown = ease((fbm(V, 0.9, 11) + more - 0.02) / 0.16)
        return paint(c, ("#5f6b45", grown * 0.75), ("#a5645e", ease((0.33 - a) / 0.12) * (w > 0.72) * grown), ("#c7b27a", ease((0.28 - a) / 0.12) * (w < 0.2) * grown), ("#a89a78", ease((0.25 - V[:, 2]) / 0.5) * 0.7))

    def beam(q, r, color, matter="wood", sides=4, more=0.0):
        n0 = len(k.v)
        k.tube(lie(q), r, color, matter, sides, True)
        k.dyed(n0, lambda V, c: crust(V, c, more))

    def build():
        lo = k.coarse
        # keel, stem and stern posts
        s = np.linspace(0.0, 0.93, 4 if lo else 18)
        beam(np.column_stack([-LONG / 2 + LONG * s, 0 * s, 0 * s - 0.05]), 0.17, woods[1])
        stem = smooth_path(np.array([(5.9, 0, -0.05), (6.55, 0, 0.45), (7.15, 0, 1.6), (7.75, 0, 3.0), (8.15, 0, 3.9)]), 2 if lo else 6)
        beam(stem, np.linspace(0.18, 0.14, len(stem)), woods[3])
        beam(np.array([(-7.0, 0, -0.05), (-7.15, 0, 1.5), (-7.35, 0, 3.1)]), 0.17, woods[3])
        # ribs
        n = 30
        for i in range(n):
            u = 0.035 + 0.90 * i / (n - 1)
            for e in (-1, 1):
                tall = 1.0 - 0.42 * max(0, math.sin(i * 1.7 + e)) * (0.30 < u < 0.72) * (e > 0) + 0.05 * math.sin(i * 2.9)
                h = np.linspace(0.0, tall, 4 if lo else 12)
                q = at(u, h, e) * (1, 0.955, 1)
                beam(q, np.linspace(0.105, 0.070, len(h)), woods[(i + (e > 0)) % 5], more=0.05)
        # strakes: each plank its own board, some gone
        rows = 15
        for e in (-1, 1):
            for j in range(rows):
                h0, h1 = 0.05 + 0.95 * j / rows, 0.05 + 0.95 * (j + 0.93) / rows
                start = 0.0
                while start < 0.955:
                    long = 0.22 + 0.10 * d.random()
                    a, b = start, min(0.955, start + long)
                    start = b + 0.003
                    mid = (a + b) / 2
                    hole = (e > 0 and 0.34 < mid < 0.70 and j > 4 + 3 * math.sin(mid * 21)) or (e < 0 and 0.42 < mid < 0.58 and 5 < j < 12) or (e > 0 and mid > 0.80 and 7 < j < 11)
                    if hole or d.random() < 0.055:
                        if d.random() < 0.8:
                            continue
                        b = a + (b - a) * 0.4  # a stump still hangs
                    m = 3 if lo else 14
                    s = np.linspace(a, b, m)
                    sag = 0.0 if d.random() < 0.8 else 0.05
                    hh = np.stack([np.full(m, h0), np.full(m, (h0 + h1) / 2), np.full(m, h1)])
                    V = at(s[None], hh - sag * np.linspace(0, 1, m)[None], e)
                    V = V + np.array((0, e * (0.012 + 0.02 * d.random()), 0))
                    n0 = len(k.v)
                    k.sheet(lie(V), woods[d.integers(0, 5)], 0.055, "wood")
                    k.dyed(n0, lambda V_, c: crust(V_, c, 0.02))
        # rails, deck beams, what is left of the deck
        for e in (-1, 1):
            for a, b in ((0.0, 0.30), (0.74, 0.95)) if e > 0 else ((0.0, 0.42), (0.60, 0.95)):
                s = np.linspace(a, b, 5 if lo else 20)
                beam(at(s, np.full(len(s), 1.02), e), 0.085, woods[3])
        for i in range(16):
            u = 0.06 + 0.84 * i / 15
            if 6 <= i <= 9 and i % 2:
                continue
            L, R = at(u, 0.80, -1), at(u, 0.80, 1)
            if 5 <= i <= 9:
                R = L + (R - L) * (0.45 + 0.2 * math.sin(i))
            beam(np.array([L, (L + R) / 2 + (0, 0, 0.07), R]), 0.085, woods[i % 5])
        for j in range(17):
            y = -1.8 + 3.6 * j / 16
            for a, b in ((0.03, 0.30), (0.30, 0.44), (0.68, 0.90)):
                if (a == 0.30 and y > -0.3) or d.random() < 0.13:
                    continue
                s = np.linspace(a, b * (1 - 0.1 * d.random()), 3 if lo else 9)
                w = np.array([hull(np.array(v), np.array(0.80))[0] for v in s]).ravel()
                ok = np.abs(y) < w - 0.04
                if ok.sum() < 2:
                    continue
                s = s[ok]
                z = at(s, np.full(len(s), 0.80), 1)[:, 2] + 0.12 - 0.02 * y * y
                x = -LONG / 2 + LONG * s
                V = np.stack([np.column_stack([x, np.full(len(s), y + o), z]) for o in (-0.10, 0.10)])
                n0 = len(k.v)
                k.sheet(lie(V), woods[d.integers(0, 5)], 0.05, "wood")
                k.dyed(n0, lambda V_, c: crust(V_, c, 0.06))
        # the mast: a stump, and the rest across the rail down to the sand
        sides = 8 if lo else 16
        beam(np.array([(1.4, 0, 0.2), (1.45, 0, 2.4), (1.5, 0.02, 4.3)]), np.array([0.20, 0.19, 0.17]), woods[2], sides=sides)
        n0 = len(k.v)
        q = np.array([(1.2, 1.1, 2.9), (0.4, 3.0, 1.75), (-0.5, 4.9, 0.55), (-0.85, 5.7, 0.05)])
        k.tube(q, np.array([0.18, 0.16, 0.13, 0.12]), woods[2], "wood", sides, True)
        k.tube(np.array([(-1.9, 3.7, 0.62), (0.9, 4.75, 0.50)]), np.array([0.08, 0.06]), woods[0], "wood", 6 if lo else 10, True)
        k.dyed(n0, lambda V_, c: crust(V_, c, 0.12))
        for i in range(0 if lo else 9):  # splinters where it broke
            a = i * 0.7
            p = lie(np.array((1.5 + 0.11 * math.cos(a), 0.02 + 0.11 * math.sin(a), 4.28)))
            k.tube(np.array([p, p + (0.02 * math.cos(a), 0.02 * math.sin(a), 0.16 + 0.12 * math.sin(i * 2.3))]), np.array([0.045, 0.004]), "#8a7656", "wood", 5, False)
        # bowsprit, rudder, bitts, capstan
        beam(np.array([(6.6, 0, 3.0), (8.0, 0, 3.75), (9.3, 0, 4.35)]), np.array([0.15, 0.13, 0.09]), woods[2], sides=sides)
        n0 = len(k.v)
        P = np.array([(-7.18, 0.0), (-8.10, -0.0), (-8.15, 0.9), (-7.75, 2.0), (-7.62, 3.2), (-7.36, 3.2)])
        for y in (-0.06, 0.06):
            V = lie(np.column_stack([P[:, 0], np.full(6, y), P[:, 1]]))
            k.add(V, [tuple(range(6))[:: -1 if y < 0 else 1]], woods[1], "wood")
            k.add(V, [tuple(range(6))[:: 1 if y < 0 else -1]], woods[1], "wood")
        k.dyed(n0, lambda V_, c: crust(V_, c, 0.05))
        c0 = lie(np.array((4.6, 0, 2.62)))
        n0 = len(k.v)
        k.lathe([(0, 0.30), (0.10, 0.28), (0.30, 0.17), (0.55, 0.17), (0.70, 0.27), (0.80, 0.27), (0.82, 0.001)], tuple(c0), "#4c3f32", "wood", "Z", 10 if lo else 28)
        k.dyed(n0, lambda V_, c: crust(V_, c, 0.05))
        # anchor in the sand by the bow, its chain up to the hawse
        n0 = len(k.v)
        k.tube(np.array([(8.3, -2.4, 0.10), (7.0, -2.9, 0.42)]), 0.055, "#7a4a30", "cast", 6 if lo else 12, True)
        k.tube(smooth_path(np.array([(8.0, -1.65, 0.42), (8.28, -1.95, 0.16), (8.36, -2.42, 0.08), (8.12, -2.9, 0.16), (7.75, -3.15, 0.42)]), 2 if lo else 6), 0.06, "#7a4a30", "cast", 6 if lo else 12, True)
        k.tube(np.array([(7.1, -3.4, 0.30), (6.95, -2.4, 0.55)]), 0.05, "#6f5238", "wood", 6 if lo else 10, True)
        path = smooth_path(np.array([(7.0, -2.9, 0.45), (6.6, -2.4, 0.05), (6.7, -1.5, 0.04), (7.0, -0.9, 0.9), (7.05, -0.55, 1.9)]), 14)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        if lo:
            k.tube(path[::8], 0.035, "#6f4630", "cast", 4, False)
        else:
            for i, s_ in enumerate(np.arange(0, run[-1], 0.115)):
                p = np.array([np.interp(s_, run, path[:, m]) for m in range(3)])
                w = unit(np.array([np.interp(s_ + 0.05, run, path[:, m]) for m in range(3)]) - p + 1e-6)
                o = unit(np.cross(w, UP if i % 2 else (0.3, 1, 0.1)))
                b = np.linspace(0, TAU, 11)
                k.tube(p + w * (np.cos(b) * 0.082)[:, None] + o * (np.sin(b) * 0.045)[:, None], 0.016, "#7d4c32", "cast", 6, False)
        k.dyed(n0, lambda V_, c: crust(V_, c, 0.0))
        # life on it: small fans of weed, tubes, plates of coral
        for i in range(34 if not lo else 12):
            u, h, e = 0.08 + 0.84 * ((i * 0.618) % 1), 0.35 + 0.65 * ((i * 0.37) % 1), (-1, 1)[i % 2]
            p = lie(at(u, h, e))
            if i % 3 == 0:
                for j in range(3 if lo else 7):
                    a = j * 0.9
                    way = unit(np.array((math.cos(a) * 0.5, e * 0.6, 0.9)))
                    k.tube(p + way * np.linspace(-0.05, 0.22 + 0.10 * math.sin(i + j), 4)[:, None], np.array([0.030, 0.036, 0.038, 0.034]) , ("#c9682c", "#8a4f86", "#d9a544")[i // 3 % 3], "stone", 5 if lo else 10, True)
            elif i % 3 == 1:
                b = np.linspace(-1.1, 1.1, 5 if lo else 15)
                r = np.linspace(0.02, 0.36 + 0.10 * math.sin(i), 3 if lo else 7)[:, None]
                V = np.stack([p[0] + r * np.sin(b), p[1] + e * 0.04 + r * 0.10 * np.sin(b * 6), p[2] - 0.05 + r * np.cos(b) * (1 + 0.08 * np.sin(b * 9))], -1)
                k.sheet(V, "#8f3b5c" if i % 2 else "#a5803a", 0.012, "skin")
            else:
                n0 = len(k.v)
                k.dome(tuple(p + (0, 0, 0.01)), (0.24, 0.22, 0.12), "#a08a58", "stone", 8 if lo else 22, 3 if lo else 9, (0, e * 0.5, 0.85))
                k.dyed(n0, lambda V_, c: paint("#8f8a52", ("#c7a86a", ease((0.35 - cells(V_, 24, 2)[0]) / 0.2))))
        for i in range(0 if lo else 70):  # ropes of weed that hang
            u, e = (i * 0.618) % 1, (-1, 1)[i % 2]
            p = lie(at(0.05 + 0.88 * u, 0.97, e))
            t = np.linspace(0, 1, 6)[:, None]
            q = p + np.array((0.10 * math.sin(i), e * 0.16, 0)) * t - UP * (0.20 + 0.35 * ((i * 0.37) % 1)) * t**1.3
            k.tube(q, np.linspace(0.014, 0.004, 6), ("#5a6b34", "#6f7a3a", "#4c5a30")[i % 3], "skin", 4, False)
    k.twins(build)

    for lo, m in ((False, 130), (True, 34)):  # the sand heaped round it, thin and uneven at its rim
        b, t = np.meshgrid(np.linspace(0, TAU, m, endpoint=False), np.linspace(0, 1, m // 4) ** 0.8, indexing="ij")
        rim = 1 + 0.07 * np.sin(b * 3 + 1) + 0.05 * np.sin(b * 7) + 0.025 * np.sin(b * 17)
        x, y = 9.7 * t * rim * np.cos(b), 5.0 * t * rim * np.sin(b)
        P = np.column_stack([x.ravel(), y.ravel(), np.zeros(x.size)])
        h = (0.52 * np.exp(-((x / 8.0) ** 4) - ((y / 2.9) ** 2)) * (1 + 0.5 * fbm(P, 0.35, 5).reshape(x.shape)) + 0.018 * np.sin(x * 9 + 2 * fbm(P, 0.6, 2).reshape(x.shape)) + 0.02) * (1 - t**5) - 0.10 * t**5
        c = (paint("#c4b088", ("#a8946c", np.clip(0.5 + fbm(P, 0.8, 3), 0, 1) * 0.6)) * (0.95 + 0.10 * fbm(P, 9, 1))[:, None]).reshape(*x.shape, 3)
        V = np.stack([x, y, h], -1).transpose(1, 0, 2)
        c = c.transpose(1, 0, 2)
        k.grid(V[:, ::-1] if np.cross(V[2, 0] - V[1, 0], V[1, 1] - V[1, 0])[2] < 0 else V, c, "stone", True, rank=3 if lo else 2)
    k.v = [np.column_stack([np.asarray(v)[:, :2], np.maximum(np.asarray(v)[:, 2], -0.10)]) for v in k.v]  # what lies deeper is never seen
    return k.finish("shipwreck", 1.6, 0.9)


# -- rocks and lost things ------------------------------------------------------------------------------------------------
def crag(k, field, lo, hi, step, seed):
    """Reef rock: holes, ledges, crusts of pink and ochre, weed on what looks up."""
    def tone(P, N):
        a, _, w = cells(P, 3.4, seed)
        b, _, u = cells(P, 11, seed + 1)
        c = paint("#6d675c", ("#8f8674", np.clip(0.5 + fbm(P, 2.2, seed), 0, 1) * 0.8), ("#3f4038", ease((-N[:, 2] + 0.1) / 0.6) * 0.7))
        return paint(c, ("#6a7440", ease((N[:, 2] - 0.25) / 0.4) * ease((fbm(P, 2.6, seed + 2) + 0.12) / 0.2) * 0.75), ("#b0707c", ease((0.40 - a) / 0.14) * (w > 0.62) * 0.8), ("#c98a3a", ease((0.34 - a) / 0.12) * (w < 0.18) * 0.8),
                     ("#d8cbb0", ease((0.22 - b) / 0.08) * (u > 0.75) * 0.8)) * (0.86 + 0.24 * fbm(P, 20, 3))[:, None]
    k.body(field, lo, hi, step, tone, "stone", far=2.6)


def rough(P, seed, big=0.16, small=0.05):
    a, _, _ = cells(P, 2.6, seed)
    b, _, _ = cells(P, 8.0, seed + 3)
    return big * fbm(P, 1.3, seed) + small * fbm(P, 5, seed + 1) + 0.10 * ease((0.30 - a) / 0.22) * -1 + 0.03 * ease((0.34 - b) / 0.2) * -1


def garnish(k, places):
    """Small life on a rock: sponges, a fan of weed, plates. `places`: (x, y, z, kind)."""
    def build():
        for i, (x, y, z, what) in enumerate(places):
            p = np.array((x, y, z))
            if what == "tube":
                for j in range(5):
                    a = j * 1.3 + i
                    w = unit(np.array((math.cos(a) * 0.45, math.sin(a) * 0.45, 1)))
                    r = 0.030 + 0.010 * math.sin(j * 2.1)
                    t = np.linspace(-0.05, 0.22 + 0.10 * math.sin(i + j * 1.7), 3 if k.coarse else 8)
                    k.tube(p + np.array((math.cos(a), math.sin(a), 0)) * 0.05 + w * t[:, None], r * (0.9 + 0.25 * np.linspace(0, 1, len(t))), ("#d0702c", "#7e4a86", "#d9b048")[i % 3], "stone", 6 if k.coarse else 14, True)
            elif what == "weed":
                for j in range(6 if k.coarse else 26):
                    a = j * 2.4
                    t = np.linspace(0, 1, 3 if k.coarse else 7)[:, None]
                    out = np.array((math.cos(a), math.sin(a), 0))
                    q = p + out * 0.03 * (j % 5) + out * 0.16 * t**1.6 + UP * (0.22 + 0.08 * math.sin(j)) * (t - 0.25 * t**3)
                    k.tube(q, (0.010 if k.coarse else 0.007) * (1 - 0.7 * t[:, 0]), ("#6f7a34", "#8a5a34", "#55682e")[i % 3], "skin", 3 if k.coarse else 5, False)
            else:
                m, nn = (3, 7) if k.coarse else (6, 22)
                for j in range(3):  # shelves of plate coral, one over the other
                    b = np.linspace(-1.5, 1.5, nn) + i * 1.7
                    r = np.linspace(0.02, 0.24 - 0.05 * j, m)[:, None]
                    rr = r * (1 + 0.09 * np.sin(b * 7 + j) + 0.05 * np.sin(b * 17))
                    V = np.stack([p[0] + rr * np.cos(b), p[1] + rr * np.sin(b), p[2] + 0.09 * j + 0.25 * r * r / 0.24 + 0.010 * np.sin(b * 9)], -1)
                    c = mixed("#a8824c", "#e9dcc0", ease((r / r.max() - 0.80) / 0.2) * np.ones_like(b))
                    k.sheet(V, c, 0.014, "stone")
    k.twins(build)


def reef_rock():
    """An outcrop of old reef, 3.0 m long, 1.5 m high: three shoulders with a gap one could swim through, holes, ledges, crusts, sponges, weed and plates of coral."""
    k = Fish(211)

    def f(P):
        d = smin(smin(ell(P, (-0.55, 0.05, 0.25), (0.85, 0.62, 0.95)), ell(P, (0.65, -0.10, 0.15), (0.75, 0.55, 0.72)), 0.25), ell(P, (0.1, 0.25, 0.0), (1.35, 0.72, 0.42)), 0.2)
        d = smax(d, -ell(P, (0.17, -0.25, 0.30), (0.26, 0.75, 0.24)), 0.10)
        return smax(d - rough(P, 4), -0.08 - P[:, 2], 0.03) * 0.7
    crag(k, f, (-1.7, -1.1, -0.10), (1.7, 1.2, 1.65), 0.030, 4)
    garnish(k, [(-0.55, 0.0, 1.22, "tube"), (-0.95, -0.25, 0.80, "plate"), (0.70, -0.10, 0.90, "weed"), (0.95, -0.35, 0.50, "plate"), (-0.2, -0.35, 0.75, "weed"), (0.45, 0.15, 0.85, "tube"), (-0.9, 0.35, 0.85, "weed")])
    return k.finish("reef_rock", 0.5, 0.9)


def reef_pinnacle():
    """A pinnacle of reef, 1.5 m wide at the foot, 3.3 m high: a leaning spire with a lower one on each side, ledges on which plates, sponges and weed have settled."""
    k = Fish(213)

    def f(P):
        x = P[:, 0] - 0.16 * np.sin(P[:, 2] * 1.1)
        r = np.interp(P[:, 2], [-0.1, 0.3, 1.0, 1.7, 2.4, 3.0, 3.35], [0.80, 0.64, 0.50, 0.42, 0.27, 0.13, 0.02]) * (1 + 0.16 * np.sin(np.arctan2(P[:, 1], x) * 3 + P[:, 2] * 1.4)) + 0.05 * np.sin(P[:, 2] * 6.5 + 1.2 * np.sin(np.arctan2(P[:, 1], x) * 2))
        d = np.hypot(x, P[:, 1] * 1.12) - r
        d = np.maximum(d, P[:, 2] - 3.35)
        d = smin(d, chain(P, [(0.42, -0.25, 0.0, 0.42), (0.55, -0.32, 0.9, 0.27), (0.62, -0.30, 1.55, 0.15), (0.72, -0.34, 1.95, 0.05)]), 0.12)  # a second, lower spire
        d = smin(d, chain(P, [(-0.42, 0.22, 0.0, 0.40), (-0.55, 0.28, 0.6, 0.24), (-0.60, 0.26, 1.05, 0.08)]), 0.12)
        return smax(d - rough(P, 9, 0.12, 0.05), -0.08 - P[:, 2], 0.03) * 0.62
    crag(k, f, (-1.2, -1.0, -0.10), (1.2, 1.0, 3.6), 0.030, 9)
    garnish(k, [(0.30, 0.18, 1.85, "plate"), (-0.12, -0.24, 2.0, "tube"), (0.62, -0.32, 1.72, "weed"), (-0.62, 0.10, 0.70, "plate"), (0.45, 0.25, 0.85, "tube"), (0.15, -0.55, 0.50, "weed"), (-0.05, 0.36, 2.2, "plate")])
    return k.finish("reef_pinnacle", 0.6, 0.9)


def rust(V, c, more=0.0):
    a, _, w = cells(V, 9, 3)
    return paint(c, ("#a35a2c", np.clip(0.3 + 0.9 * fbm(V, 5, 1), 0, 1) * 0.8), ("#4a2a1e", np.clip(fbm(V, 9, 4), 0, 1) * 0.8), ("#cfc3a4", ease((0.26 - a) / 0.08) * (w > 0.66) * 0.85), ("#5f6b3c", ease((fbm(V, 3, 8) + more - 0.08) / 0.15) * 0.7)) * (0.88 + 0.2 * fbm(V, 26, 2))[:, None]


def anchor():
    """An admiralty anchor, 2.6 m tall, 1.7 m from fluke to fluke, lost with its bed of stones: square shank, wooden stock bound with iron, ring, curved arms with palms; it leans in the sand, a few links of chain at its foot."""
    k = Fish(215)
    lean = math.radians(13)

    def tilt(V):
        V = np.asarray(V, float)
        c, s = math.cos(lean), math.sin(lean)
        return np.stack([V[..., 0] * c + (V[..., 2]) * s, V[..., 1], -V[..., 0] * s + V[..., 2] * c], -1) - (0.25, 0, 0.22)

    def build():
        lo = k.coarse
        n0 = len(k.v)
        k.tube(tilt([(0, 0, 0.10), (0, 0, 1.3), (0, 0, 2.55)]), np.array([0.105, 0.085, 0.070]), "#6d4a34", "cast", 6 if lo else 20, True)
        a = np.linspace(-1.12, 1.12, 7 if lo else 33)
        arc = np.column_stack([0.0 * a, 0.92 * np.sin(a), 1.02 - 0.92 * np.cos(a)])
        k.tube(tilt(arc), 0.095 - 0.035 * np.abs(a) / 1.12, "#6d4a34", "cast", 6 if lo else 18, True)
        for e in (-1, 1):  # palms: a spade on the inside of each arm, and the pointed bill
            tip = np.array((0, e * 0.92 * math.sin(1.12), 1.02 - 0.92 * math.cos(1.12)))
            way = unit(np.array((0, e * math.cos(1.12), math.sin(1.12))))
            back = unit(np.array((0, -e * math.sin(1.12), math.cos(1.12))))
            pts = [tip + way * 0.13 + back * 0.02, tip + np.array((0.13, 0, 0)) - way * 0.10 + back * 0.05, tip + np.array((0.17, 0, 0)) - way * 0.30 + back * 0.05, tip - way * 0.36 + back * 0.05,
                   tip + np.array((-0.17, 0, 0)) - way * 0.30 + back * 0.05, tip + np.array((-0.13, 0, 0)) - way * 0.10 + back * 0.05]
            top, low = tilt(np.array(pts) + back * 0.028), tilt(np.array(pts) - back * 0.028)
            idx = list(range(6))
            out = np.cross(top[1] - top[0], top[2] - top[0])
            face = tilt(tip + back) - tilt(tip)
            f = [idx] if np.dot(out, face) > 0 else [idx[::-1]]
            k.add(top, f, "#6d4a34", "cast")
            k.add(low, [q[::-1] for q in f], "#6d4a34", "cast")
            for i in range(6):
                j = (i + 1) % 6
                q = np.array([top[i], top[j], low[j], low[i]])
                m = np.cross(q[1] - q[0], q[2] - q[0])
                k.add(q if np.dot(m, q.mean(0) - top.mean(0)) > 0 else q[::-1], [(0, 1, 2, 3)], "#6d4a34", "cast")
            k.tube(tilt([tip - way * 0.05, tip + way * 0.10, tip + way * 0.20]), np.array([0.060, 0.045, 0.006]), "#6d4a34", "cast", 6 if lo else 14, True)
        b = np.linspace(0, TAU, 9 if lo else 33)
        k.tube(tilt(np.column_stack([0.17 * np.sin(b), 0 * b, 2.68 + 0.17 * np.cos(b)])), 0.027, "#6d4a34", "cast", 5 if lo else 12, False)
        k.dyed(n0, lambda V, c: rust(V, c))
        n0 = len(k.v)
        k.tube(tilt([(-0.92, 0, 2.28), (-0.4, 0, 2.29), (0.0, 0, 2.30), (0.4, 0, 2.29), (0.92, 0, 2.28)]), np.array([0.065, 0.095, 0.120, 0.095, 0.065]), "#6b563c", "wood", 6 if lo else 18, True)
        k.dyed(n0, lambda V, c: paint(c, ("#4f5a34", ease((fbm(V, 4, 2) + 0.02) / 0.2) * 0.8), ("#8f7a58", np.clip(fbm(V, 9, 5), 0, 1) * 0.7)))
        n0 = len(k.v)
        for x in (-0.62, -0.22, 0.22, 0.62):
            r = np.interp(abs(x), [0, 0.4, 0.92], [0.120, 0.095, 0.065]) + 0.010
            k.tube(tilt([(x - 0.03, 0, 2.29), (x + 0.03, 0, 2.29)]), r, "#5c3c2a", "cast", 6 if lo else 20, True)
        path = smooth_path(np.array([(0.55, 0.05, 2.35), (0.95, 0.10, 1.2), (1.05, 0.05, 0.12), (1.35, -0.25, 0.03), (1.15, -0.75, 0.03), (0.55, -0.9, 0.03)]), 12)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        if lo:
            k.tube(path[::9], 0.028, "#6f4630", "cast", 4, False)
        else:
            for i, s_ in enumerate(np.arange(0, run[-1], 0.105)):
                p = np.array([np.interp(s_, run, path[:, m]) for m in range(3)])
                w = unit(np.array([np.interp(s_ + 0.05, run, path[:, m]) for m in range(3)]) - p + 1e-6)
                o = unit(np.cross(w, UP if i % 2 else (0.3, 1, 0.1)))
                g = np.linspace(0, TAU, 13)
                k.tube(p + w * (np.cos(g) * 0.076)[:, None] + o * (np.sin(g) * 0.042)[:, None], 0.0145, "#7d4c32", "cast", 7, False)
        k.dyed(n0, lambda V, c: rust(V, c))
    k.twins(build)
    bed = lambda P: smax(ell(P, (-0.1, 0, -0.12), (0.85, 1.25, 0.30)) - rough(P, 6, 0.06, 0.03), -0.08 - P[:, 2], 0.02) * 0.7
    crag(k, bed, (-1.15, -1.5, -0.10), (1.0, 1.5, 0.40), 0.026, 6)
    garnish(k, [(-0.35, 0.35, 0.18, "weed"), (0.25, -0.45, 0.17, "tube"), (-0.45, -0.50, 0.15, "plate")])
    k.v = [np.column_stack([np.asarray(v)[:, :2], np.maximum(np.asarray(v)[:, 2], -0.08)]) for v in k.v]
    return k.finish("anchor", 0.5, 0.9)


def treasure_chest():
    """A sea chest, 1.05 x 0.62 m, 0.72 m high with its lid thrown back: oak staves, iron bands with nails, a hasp, ring handles; heaped with some 260 coins, a gold cup, strings of pearls and stones, coins spilt on the sand."""
    k = Fish(217)
    d = np.random.default_rng(41)
    L, W, H = 0.525, 0.31, 0.40
    oak = ("#6a4a2c", "#5c3f26", "#77552f", "#644a30")

    def block(a, b, color, matter):
        a, b = np.array(a, float), np.array(b, float)
        k.box(tuple((a + b) / 2), tuple(b - a), color, matter, 0 if k.coarse else 0.004)

    def coin(p, n, r=0.021):
        n = unit(np.asarray(n, float))
        e = unit(np.cross(n, (0.3, 1, 0.2)))
        g = np.cross(n, e)
        a = np.linspace(0, TAU, 7 if k.coarse else 15)[:-1]
        ring = lambda q, h: np.asarray(p) + n * h + (e[None] * np.cos(a)[:, None] + g[None] * np.sin(a)[:, None]) * q
        prof = [(r, -0.0022), (r, 0.0022)] if k.coarse else [(r * 0.99, -0.0022), (r, 0), (r * 0.99, 0.0024), (r * 0.86, 0.0024), (r * 0.82, 0.0012), (0.0006, 0.0014)]
        if k.coarse:
            prof.append((0.0006, 0.0022))
        V = np.stack([ring(*q) for q in prof])
        m = np.cross(V[1, 0] - V[0, 0], V[0, 1] - V[0, 0])
        c = d.choice(["#d9a52c", "#c99326", "#e6bc4a", "#bfc4c4"], p=[0.45, 0.25, 0.2, 0.1])
        k.grid(V[:, ::-1] if np.dot(m, V[0, 0] - p) < 0 else V, c, "chrome", True)

    def build():
        lo = k.coarse
        d.bit_generator.state = np.random.default_rng(41).bit_generator.state
        n0 = len(k.v)
        for i in range(5):  # staves of the four sides
            z0, z1 = 0.03 + H * i / 5, 0.03 + H * (i + 0.96) / 5
            for y in (-W, W - 0.028):
                block((-L, y, z0), (L, y + 0.028, z1), oak[(i + (y > 0)) % 4], "wood")
            for x in (-L, L - 0.028):
                block((x, -W + 0.028, z0), (x + 0.028, W - 0.028, z1), oak[(i + 2) % 4], "wood")
        block((-L, -W, 0.0), (L, W, 0.03), oak[1], "wood")
        # the lid: a half barrel, opened back on its hinges
        na = 7 if lo else 13
        A = np.linspace(0, math.pi, na)
        turn = math.radians(108)
        hinge = np.array((0, W, 0.03 + H))

        def lid(x, r, a):
            y, z = -r * np.cos(a) * 1.0, 0.72 * r * np.sin(a)
            y = y - W
            c, s = math.cos(-turn), math.sin(-turn)
            return np.stack(np.broadcast_arrays(x, hinge[1] + y * c - z * s, hinge[2] + y * s + z * c), -1)
        for i in range(na - 1):
            a = np.linspace(A[i] + 0.01, A[i + 1] - 0.01, 3)
            V = np.stack([lid(np.array(x), W, a) for x in (-L, 0.0, L)])
            k.sheet(V, oak[i % 4], 0.026, "wood")
        for x in (-L + 0.013, L - 0.013):
            r = np.linspace(0.01, W * 0.97, 3)[:, None]
            k.sheet(lid(np.full((3, na), x), r, A[None]), oak[2], 0.026, "wood")
        k.dyed(n0, lambda V, c: paint(c * (0.82 + 0.3 * fbm(V, 14, 3))[:, None], ("#55663a", ease((fbm(V, 4, 5) - 0.12) / 0.15) * 0.7), ("#3a2a1c", ease((0.06 - V[:, 2]) / 0.06) * 0.5)))
        n0 = len(k.v)
        for x in (-0.36, 0.0, 0.36):  # bands
            block((x - 0.026, -W - 0.008, 0.0), (x + 0.026, -W, 0.03 + H), "#6b4a36", "cast")
            block((x - 0.026, W, 0.0), (x + 0.026, W + 0.008, 0.03 + H), "#6b4a36", "cast")
            k.sheet(np.stack([lid(np.array(x + e), W + 0.020, np.linspace(0.02, math.pi - 0.02, na)) for e in (-0.026, 0.026)]), "#6b4a36", 0.010, "cast")
            for z in (0.07, 0.16, 0.25, 0.34) if not lo else ():
                k.dome((x, -W - 0.008, z), (0.010, 0.006, 0.010), "#8a6248", "cast", 10, 4, (0, -1, 0))
        block((-0.055, -W - 0.018, 0.30), (0.055, -W - 0.008, 0.42), "#8a6a3a", "cast")
        block((-0.010, -W - 0.021, 0.335), (0.010, -W - 0.018, 0.375), "#17120e", "cast")
        for e in (-1, 1):
            b = np.linspace(0, math.pi, 5 if lo else 15)
            k.tube(np.column_stack([np.full(len(b), e * (L + 0.030)) + e * 0.012 * np.sin(b), 0.085 * np.cos(b), 0.28 - 0.085 * np.sin(b)]), 0.011, "#6b4a36", "cast", 5 if lo else 10, True)
        k.dyed(n0, lambda V, c: rust(V, c, -0.05))
        # the heap
        x, y = np.meshgrid(np.linspace(-L + 0.03, L - 0.03, 6 if lo else 18), np.linspace(-W + 0.03, W - 0.03, 4 if lo else 11), indexing="ij")
        top = lambda X, Y: 0.36 + 0.13 * np.exp(-((X / 0.30) ** 2) - ((Y / 0.18) ** 2)) + 0.03 * np.sin(X * 13) * np.cos(Y * 11)
        V = np.stack([x, y, top(x, y) - 0.012], -1)
        k.grid(V[:, ::-1] if np.cross(V[1, 0] - V[0, 0], V[0, 1] - V[0, 0])[2] < 0 else V, "#a87c22", "chrome", False)
        for i in range(260):
            px, py = d.uniform(-L + 0.05, L - 0.05), d.uniform(-W + 0.05, W - 0.05)
            n = np.array((d.normal(0, 0.45), d.normal(0, 0.45), 1.0))
            if lo and i % 3:
                continue
            coin((px, py, float(top(px, py)) + 0.004 * (i % 3)), n)
        for i in range(46):
            a, r = d.uniform(0, TAU), d.uniform(0.02, 0.45)
            px, py = 0.05 + r * math.cos(a) * 1.3, -W - 0.05 - abs(r * math.sin(a))
            n = np.array((d.normal(0, 0.2), d.normal(0, 0.2), 1.0))
            if lo and i % 2:
                continue
            coin((px, py, 0.012), n, 0.023)
        k.lathe([(0.0, 0.045), (0.008, 0.043), (0.020, 0.012), (0.060, 0.010), (0.072, 0.020), (0.080, 0.036), (0.13, 0.052), (0.15, 0.050), (0.148, 0.046), (0.09, 0.034), (0.082, 0.001)], (0.22, 0.02, 0.44), "#d9a52c", "chrome", "Z", 10 if lo else 30)
        t = np.linspace(0, 1, 14 if lo else 44)
        q = smooth_path(np.array([(-0.30, 0.02, 0.44), (-0.18, -0.12, 0.46), (-0.16, -0.27, 0.45), (-0.17, -0.345, 0.36), (-0.12, -0.350, 0.24), (-0.20, -0.36, 0.17)]), 10)
        s = np.linspace(0, 1, len(q))
        for u in t:
            p = np.array([np.interp(u, s, q[:, m]) for m in range(3)])
            r = 0.0105
            k.lathe([(-r, 0.0005), (-r * 0.7, r * 0.71), (0, r), (r * 0.7, r * 0.71), (r, 0.0005)], tuple(p), "#efe6d6", "paint", "Z", 5 if lo else 10)
        for i, (px, py, c) in enumerate(((0.05, -0.12, "#b01f2e"), (-0.08, 0.10, "#1f7a4a"), (0.36, -0.10, "#2a4fae"), (-0.36, -0.10, "#b01f2e"), (0.30, -0.42, "#1f7a4a"))):
            z = float(top(px, py)) + 0.010 if py > -W else 0.010
            k.lathe([(0, 0.004), (0.012, 0.019), (0.020, 0.019), (0.027, 0.012), (0.0272, 0.001)], (px, py, z), c, "crystal", "Z", 8)
    k.twins(build)
    sandy = lambda P: smax(ell(P, (0, -0.05, -0.10), (0.95, 0.80, 0.145)) - 0.02 * fbm(P, 3, 2), -0.06 - P[:, 2], 0.02) * 0.8
    k.body(sandy, (-1.0, -0.95, -0.07), (1.0, 0.85, 0.08), 0.022, lambda P, N: paint("#c4b088", ("#a8946c", np.clip(0.5 + fbm(P, 4, 3), 0, 1) * 0.6)) * (0.95 + 0.1 * fbm(P, 20, 1))[:, None], "stone", far=2.4)
    return k.finish("treasure_chest", 0.25, 0.9)


MODELS = {"reef_rock": reef_rock, "reef_pinnacle": reef_pinnacle, "anchor": anchor, "treasure_chest": treasure_chest, "staghorn_coral": staghorn_coral, "brain_coral": brain_coral, "coral_fan": coral_fan, "tube_sponge": tube_sponge, "sea_anemone": sea_anemone, "starfish": starfish,
          "sea_urchin": sea_urchin, "crab": crab, "seashell": seashell, "kelp": kelp, "seagrass": seagrass, "shipwreck": shipwreck}
if __name__ == "__main__":
    raise SystemExit(build_architecture.run(MODELS))
