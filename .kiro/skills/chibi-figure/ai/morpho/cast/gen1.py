"""Generations 1 and 4: the hooded armoured villain. Plated mask with eyes behind it, hood, cape, tunic, jointed armour, engine.

~/.venvs/bpy/bin/python -m morpho.cast.gen1 - OUT.blend [--parts mask,hood,body,armour,cape,base]     (from ai/)
Measures: the 2800 x 3500 source divided by 2.8 (axis x = 515, sole y = 1235, eyes' line y = 350); back views for the hood's tip.
"""
import argparse

import numpy as np

from .. import figure
from ..kit import V, bump, cone, curve, ell, mesh, noise, pchip, relax, sheet, smooth01, spline, ssub, sun
from .gen3 import dome, on_front, path2
from .stage import Stage, box, column, disc, frame, lathe, local, mix, posed_hand, rgb, ridge, ring, rot, wash
from .toy import poly, surf

AT = V(0, -8, 885)
GREEN, STEEL, BRONZE, GOLD, BELT = (82, 148, 74), (172, 171, 176), (92, 72, 60), (232, 170, 40), (112, 78, 62)
BROW = [(12, 20), (9, -4), (27, -10), (60, 5), (95, 23), (120, 29), (152, 24), (157, 50), (146, 75), (118, 86), (92, 80), (70, 60), (44, 34)]
FRAME = [(140, 28), (137, -31), (40, -42), (24, -8), (34, 28)]
WINDOW = [(122, 34), (109, -17), (45, -28), (36, -8), (36, 34)]
PLATE = [(0, -99), (32, -99), (44, -104), (50, -122), (57, -147), (63, -147), (76, -132), (78, -106), (86, -86), (106, -73), (152, -62), (190, -30), (190, 220), (-90, 220), (-90, -99)]
SLOT = [(118, -80), (100, -79), (86, -92), (82, -126), (104, -112), (116, -96)]
CHIN = [(-90, -146), (34, -146), (47, -178), (40, -200), (-90, -204)]
RIVETS = [(2, 106), (27, 109), (53, 118), (72, 134), (135, -43), (116, -48), (94, -52), (73, -55), (52, -57), (5, -92), (28, -92), (50, -90), (66, -127), (150, -6), (148, 104)]
EYE = V(79, -84, 0)


def skull(P):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    d = sun(ell(Q, (0, 20, 44), (158, 172, 158)), ell(Q, (0, -8, -78), (130, 138, 112)), 50)
    d = sun(d, ell(Q, (0, -96, -140), (56, 48, 54)), 34)
    return sun(d, cone(Q, (0, 20, -120), (0, 30, -260), 62, 60), 20)


def mask(P):
    x, z = np.abs(P[:, 0]), P[:, 2]
    base = skull(P)
    f = P[:, 1] < 0
    d = base.copy()
    n = f & (np.abs(base) < 70)
    q, w, b = x[n], z[n], base[n]
    up = lambda pts, h, e=5: h * smooth01(0.5 - poly(q, w, pts) / e)
    plate = up(PLATE, 9, 4)
    h = plate + 1.5 * bump(poly(q, w, PLATE) + 4, 2.5)
    h = np.maximum(h, up(FRAME, 15, 4))
    cap = np.interp(q, [0, 30, 60, 90], [117, 121, 134, 158]) - w                                    # the crown under the forehead plate
    h = np.where(cap < 0, np.maximum(h - 9 * smooth01(-cap / 4), 0), h)
    h = np.maximum(h, up(CHIN, 15, 6) + 2 * bump(poly(q, w, CHIN) + 8, 3))
    p = poly(q, w, BROW)
    brow = 11 * smooth01(0.5 - p / 5) + 19 * np.sqrt(np.clip(1 - np.clip(1 + (p - 1) / 24, 0, 1) ** 2, 0, 1))
    b = b - np.maximum(h, brow)
    s = np.clip((-2 - w) / 68, 0, 1)                                                                # the nose: a wedge with bevelled sides
    side = q - (9 + 23 * s)
    ny = NOSE - 2 - 38 * s
    wedge = np.maximum(np.maximum(side, -(P[n, 1] - ny) + 0.55 * np.maximum(q - 5 - 10 * s, 0)), np.maximum(w + 2, -72 - w))
    b = np.minimum(b, wedge)
    b = ssub(b, np.maximum(np.maximum(poly(q, w, WINDOW), 3 - p), base[n] - 40), 3)                          # windows, side slots, mouth
    slot = np.maximum(poly(q, w, SLOT), -base[n] - 26)
    mouth = np.maximum(poly(q, w, [(-90, -104), (40, -104), (51, -128), (-90, -128)]), -base[n] - 24)
    bars = np.minimum(np.abs(w + 115) - 3, np.abs(q - 22 - 0.5 * (np.abs(w + 115) - 3)) - 3)
    mouth = np.maximum(mouth, -np.maximum(bars, -base[n] - 9))
    b = ssub(ssub(b, slot, 2.5), mouth, 2.5)
    d[n] = b
    d = ssub(d, np.maximum(np.maximum(poly(x, z, WINDOW), 3 - poly(x, z, BROW)), np.maximum(-base - 60, P[:, 1])), 3)
    return d


NOSE = surf(skull, 0, -30)


def rivets(P):
    d = None
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    for c in SPOTS:
        e = ell(Q, tuple(c), (4.6, 4.6, 4.6))
        d = e if d is None else np.minimum(d, e)
    return d


SPOTS = [V(x, surf(mask, x, z) - 0.6, z) for x, z in RIVETS]


def eye(P, s):
    return ell(P, tuple(EYE * [s, 1, 1]), (47, 46, 33))


def eye_colour(v, s):
    x, z = v[:, 0] * s - EYE[0], v[:, 2] - 1
    r, a = np.hypot(x, z), np.arctan2(z, x)
    c = np.repeat(rgb(240, 232, 212)[None], len(v), 0)
    mix(c, 0.5 * smooth01((z - 6) / 14), rgb(150, 138, 122))
    mix(c, smooth01((21 - r) / 1.2), rgb(16, 8, 6))
    ir = rgb(226, 84, 14)[None] * (0.55 + 0.25 * np.sin(a * 37)[:, None] * np.sin(a * 13)[:, None] + 0.9 * smooth01((-z + 2) / 14)[:, None])
    m = smooth01((18.4 - r) / 1.2)
    c += m[:, None] * (ir - c)
    mix(c, smooth01((9.4 - r) / 1.2), rgb(10, 5, 4))
    u = v[:, 0] - s * EYE[0]
    for dx, dz, k in ((-7, 5, 4.2), (10, -3, 3.4)):
        mix(c, smooth01((k - np.hypot(u - dx, z - dz)) / 1.0), (1.0, 1.0, 1.0))
    return c


# ---- hood
HOOD = [(664, 0, 52, 172, 142), (690, 0, 46, 226, 190), (730, 0, 38, 252, 216), (800, 0, 26, 263, 236), (860, 0, 16, 262, 244), (930, 0, 4, 248, 243), (1000, 2, -4, 222, 226),
        (1060, 0, -4, 190, 194), (1105, -5, 2, 156, 162), (1140, -9, 8, 118, 126), (1164, -10, 12, 82, 90), (1179, -10, 14, 50, 56), (1187, -10, 14, 26, 30), (1190, -10, 14, 8, 9)]
RIM = [(0, 1066), (58, 1056), (112, 1030), (148, 986), (172, 930), (181, 866), (174, 806), (146, 752), (92, 716), (0, 700)]
MOUTH = [tuple(p) for p in spline(np.c_[np.array(RIM, float), np.zeros(len(RIM))], 60)[:, :2]]
HOOD = [(z, x, y - 24, a, b + 24 * min(1, b / 180)) for z, x, y, a, b in HOOD]


def hood_out(P):
    d = column(P, HOOD, 2.05)
    d = sun(d, curve(P, [(20, 120, 1080, 84), (84, 186, 1086, 50), (140, 224, 1056, 28), (166, 236, 1026, 12)], 12), 46)       # the tip, folded over
    d = d + 9 * bump(np.hypot((P[:, 0] - 110) / 1.6, (P[:, 2] - 1012 + 0.3 * (P[:, 0] - 110))), 15) * (P[:, 1] > 60)
    w = ridge(P, 230, 4, (1.2, 0.8, 0.8)) * smooth01((P[:, 2] - 900) / 120)
    d = d - 8 * w
    a = np.arctan2(P[:, 0], P[:, 1])
    return d - 5 * np.sin(a * 7 + P[:, 2] / 60) * bump(P[:, 2] - 700, 45) - 1.0 * noise(P, 16, 6) * 0.35


def hood(P):
    d = hood_out(P)
    x, z = np.abs(P[:, 0]), P[:, 2]
    inner = column(P, [(z_, cx, cy, max(rx - 25, 4), max(ry - 25, 4)) for z_, cx, cy, rx, ry in [(h[0] - 26 if h[0] > 900 else h[0] + 14, *h[1:]) for h in HOOD]], 2.05)
    d = ssub(d, inner, 6)
    o = poly(x, z, MOUTH + [(-90, 700), (-90, 1066)])
    return ssub(d, np.maximum(o, P[:, 1] + 20), 16)


# ---- body
TUNIC = [(395, 2, 4, 142, 112), (440, 2, 4, 130, 104), (495, 3, 4, 130, 104), (520, 4, 2, 143, 114), (560, 4, 2, 140, 112), (620, 5, 2, 128, 104), (665, 5, 6, 112, 86), (700, 4, 10, 82, 70)]
KNEE_L, KNEE_R = V(-68, -34, 205), V(206, -150, 338)


def tunic(P):
    d = column(P, TUNIC, 2.2)
    a = np.arctan2(P[:, 0], -P[:, 1])
    g = bump(P[:, 2] - 520, 34)
    f = 4.2 * (np.abs(np.sin(a * 6.5 + 0.5)) ** 0.6) * g
    d = d - f + 2.0
    y = P[:, 2] - 596 + 0.0012 * (P[:, 0] - 10) ** 2 * -1
    d = d - 3.5 * bump(y, 9) * (P[:, 1] < 0) * bump(P[:, 0], 90) - 2.0 * ridge(P, 120, 8, (1, 1, 0.8))
    d = d + 2.4 * bump(P[:, 2] - 654 + 0.0016 * P[:, 0] ** 2, 3) * (P[:, 1] < 0)
    return d + 0.5 * noise(P, 7, 3)


def skirt(P):
    x, z = P[:, 0], P[:, 2]
    a = np.arctan2(x, -P[:, 1])
    s = smooth01((x - 10) / 150) * smooth01((60 - P[:, 1]) / 90)                                     # the cloth climbs over the raised thigh
    body = column(P, [(240, -4, 6, 158, 128), (300, -2, 6, 152, 124), (380, 0, 4, 142, 114), (452, 2, 4, 128, 102)], 2.2)
    thigh = curve(P, [(48, -10, 402, 98), (120, -72, 388, 92), (186, -128, 372, 80), (216, -152, 362, 74)], 10)
    o = sun(body, thigh, 40)
    fold = 5.5 * np.maximum(np.sin(a * 11 + 1), -0.2) * smooth01((440 - z) / 60) * (1 - 0.7 * s)
    drag = 4.5 * np.sin((z - 0.75 * x) / 11.0) * s * smooth01((x - 10) / 60) * smooth01((230 - x) / 40)
    o = o - fold - drag
    hem = 274 + 118 * smooth01((x - 20) / 190) * smooth01((70 - P[:, 1]) / 80) + 5 * np.sin(a * 4)
    d = np.maximum(np.abs(o + 5) - 6, np.maximum(hem - z, z - 450))
    n = V(0.80, -0.55, -0.05)
    n /= np.linalg.norm(n)
    d = np.maximum(d, (P - V(222, -166, 362)) @ n - 8)
    return d


def cuisse(P, a, b, r0, r1):
    """A plated limb between two points: a slightly swollen tube."""
    a, b = V(*a), V(*b)
    ax = (b - a) / np.linalg.norm(b - a)
    t = np.clip((P - a) @ ax / np.linalg.norm(b - a), 0, 1)
    return cone(P, a, b, r0, r1) - 3 * np.sin(np.pi * t)


def limb(P, a, b, ra, rb, t=6):
    """Armour sleeve open at a (wide rim) towards b."""
    a, b = V(*a), V(*b)
    L = np.linalg.norm(b - a)
    R = frame(b - a)
    q = local(P, a, R)
    r = np.hypot(q[:, 0], q[:, 1])
    k = np.clip(q[:, 2] / L, 0, 1)
    w = ra + (rb - ra) * k ** 0.8
    d = np.maximum(r - w, np.maximum(-q[:, 2], q[:, 2] - L))
    d = ssub(d, np.maximum(r - w + t, q[:, 2] - 16), 2)
    d = sun(d, ring(P, a, R, ra, 6.5), 3)
    return sun(d, ring(P, b, R, rb, 5), 3)


ARM = {-1: dict(sh=(-186, 2, 640), up=(-190, 6, 590), el=(-198, 12, 528), wr=(-248, -34, 412), top=(-206, 2, 506)),
       1: dict(sh=(172, 2, 642), up=(180, 10, 588), el=(188, 8, 532), wr=(264, -100, 540), top=(206, -16, 531))}


def arm(P, s):
    A = ARM[s]
    n = V(s * 0.75, -0.25, 0.60)
    c = V(*A["sh"])
    q = local(P, c, frame(n))
    d = np.maximum(ell(q, (0, 0, -6), (58, 58, 56)), -12 - q[:, 2])                                  # pauldron and its rolled rim
    d = sun(d, ring(P, c - n / np.linalg.norm(n) * 14, frame(n), 57, 7), 3)
    lo = np.maximum(np.abs(ell(q, (0, 0, -34), (52, 52, 62))) - 4, np.maximum(-34 - q[:, 2], q[:, 2] - 6))
    d = np.minimum(d, sun(lo, ring(P, c - n / np.linalg.norm(n) * 35, frame(n), 51, 5), 3))
    d = np.minimum(d, cuisse(P, A["up"], A["el"], 41, 37))
    ax = V(*A["el"]) - V(*A["up"])
    for k in (0.55, 0.72, 0.89, 1.06):                                                               # lames of the elbow
        d = np.minimum(d, ring(P, V(*A["up"]) + ax * k, frame(ax), 35, 8, 1.2))
    out = V(s * 0.9, 0.30, 0.1) if s < 0 else V(0.1, 0.8, -0.5)
    d = np.minimum(d, disc(P, V(*A["el"]) + out / np.linalg.norm(out) * 40, frame(out), 31, 9, 6))
    d = np.minimum(d, ell(local(P, V(*A["el"]), None), (0, 0, 0), (40, 40, 40)))
    return np.minimum(d, limb(P, A["top"], A["wr"], 60, 42))


def hand_place(s):
    A = ARM[s]
    w, ax = V(*A["wr"]), V(*A["wr"]) - V(*A["top"])
    ax /= np.linalg.norm(ax)
    if s < 0:
        return w + ax * 2, frame(-ax) @ rot(z=26), 1.62
    y = V(0.30, 0.10, -0.95)                                                                         # the raised fist: knuckles up, thumb to the front
    z = -ax
    y -= z * (y @ z)
    y /= np.linalg.norm(y)
    return w + ax * 2, np.stack([np.cross(y, z), y, z], 1), 1.62


def gauntlet(P, s):
    w, R, k = hand_place(s)
    d = posed_hand(P, w, R, k, -s if s < 0 else s, True)
    q = local(P, w, R)
    d = np.maximum(d, q[:, 2] - 14)
    d = np.minimum(d, box(P, w + R @ V(9 * (1 if s > 0 else -1) + 0, 2, -34), (27, 39, 27), 11, R))
    return np.minimum(d, ring(P, w, R, 38, 8))


def leg(P, s):
    if s < 0:
        hip, k, an, yaw = V(-62, 4, 330), KNEE_L, V(-76, -6, 66), 8
    else:
        hip, k, an, yaw = V(90, -50, 384), KNEE_R, V(176, -112, 186), 24
    d = cuisse(P, hip, k, 62, 52)
    d = np.minimum(d, ell(P, tuple(k), (54, 54, 54)))
    n = V(0.12 * s, -1, 0.10) if s < 0 else V(0.45, -0.88, 0.12)
    n = n / np.linalg.norm(n)
    F = frame(n, (0, 0, 1))
    c = k + n * 8
    q = local(P, c, F)
    cop = np.maximum(ell(q, (0, 0, 0), (58, 60, 58)), 2 - q[:, 2])
    d = np.minimum(d, cop)
    rim = np.abs(np.hypot(np.hypot(q[:, 0], q[:, 1]) - 58, q[:, 2] - 4))
    d = np.minimum(d, rim - 6.5)
    for m in (-1, 1):
        o = c + F[:, 0] * m * 58 - n * 16
        d = np.minimum(d, disc(P, o, frame(F[:, 0] * m, tuple(n)), 34, 13, 9))
    ax = an - k
    L = np.linalg.norm(ax)
    ax /= L
    t = np.clip((P - k) @ ax / L, 0, 1)
    p = P - k - np.outer(t * L, ax)
    w = pchip([0, 0.25, 0.55, 0.85, 1.0], [44, 52, 53, 44, 47], t)
    ridge_ = 3.5 * bump(p @ F[:, 0], 7) * (p @ n > 0)
    d = np.minimum(d, np.linalg.norm(p, axis=1) - w - ridge_)
    d = sun(d, ring(P, k + ax * L * 0.93, frame(ax), 46, 6), 3)
    # sabaton
    R = rot(z=yaw * (1 if s > 0 else -1))
    f = local(P, V(an[0], an[1], an[2] - 66), R)
    b = ell(f, (0, -74, 26), (52, 62, 44))
    b = sun(b, cone(f, (0, -30, 40), (0, 4, 62), 45, 47), 20)
    b = sun(b, ell(f, (0, 26, 34), (45, 44, 40)), 18)
    b = np.maximum(b, -f[:, 2])
    g = f[:, 1] + 0.0042 * f[:, 0] ** 2 - 0.25 * f[:, 2]
    for m, y in enumerate((-66, -42, -16)):
        b = b - 3.4 * smooth01((g - y) / 2.5) + 2.0 * bump(g - y + 1.5, 1.8)
    d = np.minimum(d, b)
    for m in (-1, 1):
        d = np.minimum(d, disc(P, V(an[0], an[1], an[2]) + R[:, 0] * m * 48, frame(R[:, 0] * m), 21, 7, 5))
    return d


def cape():
    U = np.linspace(0, 1, 280)
    ctl = [(0.00, [(-96, -98, 668), (-128, 30, 706), (6, 104, 712), (136, 34, 706), (104, -98, 668)]),
           (0.10, [(-238, -52, 704), (-206, 96, 690), (6, 146, 676), (206, 92, 690), (226, -40, 706)]),
           (0.22, [(-276, -34, 620), (-214, 146, 590), (6, 172, 580), (204, 146, 590), (256, 24, 610)]),
           (0.60, [(-322, 0, 390), (-212, 186, 380), (6, 214, 375), (206, 196, 385), (276, 70, 385)]),
           (1.00, [(-356, -4, 128), (-220, 210, 188), (6, 250, 176), (218, 234, 190), (312, 74, 178)])]
    rows = np.stack([pchip([0, 0.25, 0.5, 0.75, 1], np.array(p, float), U) for _, p in ctl])
    W = np.linspace(0, 1, 320)
    G = pchip([k for k, _ in ctl], rows, W)
    from ..kit import grid_normals
    n = grid_normals(G)
    if ((G[0, 140] - [0, 0, 700]) * n[0, 140]).sum() < 0:
        n = -n
    ph = 2 * np.pi * (6.2 * U + 0.3 * np.sin(5 * U))
    f = np.sin(ph) + 0.25 * np.sin(2 * ph + 1)
    f = np.sign(f) * np.abs(f) ** 0.75
    amp = (38 * smooth01((W - 0.16) / 0.7) + 2)[:, None] * (0.45 + 0.55 * np.sin(np.pi * np.clip(U, 0.05, 0.95)))[None]
    G = G + n * (f * amp)[..., None]
    # swags hanging between the shoulders
    sw = np.maximum(np.sin(2 * np.pi * (W[:, None] + 5.0 * (U[None] - 0.5) ** 2) / 0.085), -0.35)
    G = G + n * (9 * sw * bump(U[None] - 0.5, 0.15) * smooth01((0.44 - W[:, None]) / 0.10) * smooth01((W[:, None] - 0.03) / 0.05))[..., None]
    v, q = sheet(G, 10)
    dark = 1 - 0.62 * smooth01((-f * 0.9 + 0.1)[None] * smooth01((W[:, None] - 0.2) / 0.3)) * np.ones_like(W[:, None])
    return v, q, np.tile(dark.ravel(), 2)


def belt_shell(P):
    return np.maximum(np.abs(column(P, [(420, 3, 4, 138, 111), (515, 3, 4, 138, 111)], 2.2)) - 6, np.abs(P[:, 2] - 470 - 0.02 * P[:, 0]) - 27)


def buckle(P):
    y = surf(belt_shell, 54, 472) - 19
    q = local(P, V(54, y, 473), rot(y=-3) @ rot(z=17))
    a, b = np.abs(q[:, 0]), np.abs(q[:, 2])
    wave = 3.0 * np.sin(q[:, 0] / 5.2) * np.sin(q[:, 2] / 5.2)
    out = np.maximum(a - 50 - 5 * (b / 42) ** 3, b - 42 - 5 * (a / 50) ** 3)
    inn = np.maximum(a - 33, b - 25)
    m = np.maximum(out, -inn)
    d = sun(-sun(-m, -(np.abs(q[:, 1]) - 10 - 0.7 * wave), 7), curve(q, [(-34, -6, 2, 5), (-10, -11, 2, 5.4), (6, -11, 2, 3.4)], 6), 4)
    return d


def rope():
    a, b = V(-22, -118, 646), V(78, -114, 654)
    t = np.linspace(0, 1, 60)
    m = a + np.outer(t, b - a) + np.outer(np.sin(np.pi * t), V(0, -4, -15))
    return m


def rope_field(P):
    m = rope()
    from scipy.spatial import cKDTree
    _, i = cKDTree(m).query(P)
    T = np.gradient(m, axis=0)[i]
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    q = P - m[i]
    u = np.cross(T, V(0, 1, 0))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    a = np.arctan2((q * np.cross(T, u)).sum(1), (q * u).sum(1))
    s = i / 59 * 9 * 2 * np.pi
    return np.linalg.norm(q, axis=1) - 7.4 - 2.2 * np.abs(np.cos((a + s) * 1.0)) ** 0.7


BLOCK = V(190, -150, 0)


def build(_, out, parts=(), fine=1.0, curls=1.0):
    st = Stage(parts)
    at = lambda v: v + AT
    steel = lambda v: rgb(*STEEL) * (1 + 0.10 * noise(v, 70, 5) + 0.06 * noise(v, 11, 6))[:, None]
    cloth = lambda v: rgb(*GREEN) * (1 + 0.07 * noise(v, 90, 2) + 0.07 * noise(v, 5, 3))[:, None]
    if st.want("mask"):
        v, f = mesh(mask, (-190, -235, -215), (190, 210, 215), 1.25 / fine)
        dark = lambda w: smooth01((skull(w) + 7) / -8)
        figure.add("mask", at(relax(v, f, 2)), f, mix(steel(v), 0.95 * dark(v) * (v[:, 1] < 0), rgb(16, 15, 17)) * wash(mask, v, 0.75)[:, None], "steel")
        v, f = mesh(rivets, (-175, -235, -150), (175, 60, 150), 0.9)
        figure.add("rivets", at(v), f, rgb(190, 190, 196), "steel")
        for s, n in ((-1, "r"), (1, "l")):
            c = EYE * [s, 1, 1]
            v, f = mesh(lambda P: eye(P, s), tuple(c - 64), tuple(c + 64), 1.0)
            figure.add("eye_" + n, at(v), f, eye_colour(v, s), "eye")
        st.say("mask")
    if st.want("hood"):
        st.vol("hood", hood, (-290, -260, 655), (290, 300, 1200), 2.0 / fine, cloth, "cape", 3, 0.6)
        st.say("hood")
    if st.want("body"):
        st.vol("tunic", tunic, (-160, -130, 430), (165, 125, 705), 1.5 / fine, cloth, "cape", 2, 0.6)
        st.vol("skirt", skirt, (-190, -260, 255), (300, 160, 456), 1.5 / fine, cloth, "cape", 2, 0.6)
        st.vol("belt", lambda P: belt_shell(P) - 1.6 * bump(np.abs(P[:, 2] - 470 - 0.02 * P[:, 0]) - 22, 2), (-155, -130, 436), (160, 130, 505), 1.3, lambda v: rgb(*BELT) * (1 + 0.12 * noise(v, 9, 3))[:, None], "leather", 1)
        st.vol("buckle", buckle, (-15, -175, 415), (125, -60, 530), 0.9, rgb(*GOLD), "gold", 1)

        def clasps(P):
            d = None
            for x, z, r in ((-46, 650, 33), (98, 660, 30)):
                p = on_front(tunic, x, z, 6)
                e = ell(local(P, p, frame((x / 260, -1, 0.35))), (0, 0, 0), (r, r, 15))
                d = e if d is None else np.minimum(d, e)
            return d
        st.vol("clasps", clasps, (-95, -160, 600), (145, -30, 710), 1.0, rgb(*GOLD), "gold", 1)
        st.vol("rope", rope_field, (-50, -145, 610), (110, -90, 680), 0.8, rgb(*GOLD), "gold", 1)
        st.vol("collar", lambda P: np.minimum(ring(P * [1, 1.25, 1], (4, 0, 684), rot(-6, 0), 112, 17), ring(P * [1, 1.25, 1], (4, 8, 700), rot(-10, 0), 98, 16)) - 3 * ridge(P, 70, 5), (-150, -130, 640), (160, 135, 740), 1.8, cloth, "cape", 3, 0.6)
        st.say("body")
    if st.want("armour"):
        for s, n in ((-1, "r"), (1, "l")):
            st.vol("arm_" + n, lambda P: arm(P, s), (-330, -130, 385) if s < 0 else (90, -160, 440), (-105, 90, 715) if s < 0 else (345, 95, 715), 1.4, steel, "steel", 1, 0.75)
            w = hand_place(s)[0]
            st.vol("hand_" + n, lambda P: gauntlet(P, s), tuple(w - 190), tuple(w + 190), 1.3, steel, "steel", 1, 0.75)
            st.vol("leg_" + n, lambda P: leg(P, s), (-190, -150, -4) if s < 0 else (20, -290, 112), (20, 80, 400) if s < 0 else (330, 40, 460), 1.5, steel, "steel", 1, 0.75)
        st.say("armour")
    if st.want("cape"):
        v, q, dark = cape()
        st.solid("cape", (v, q), cloth(v) * dark[:, None], "cape")
        st.say("cape")
    if st.want("base"):
        rust = lambda v: rgb(*BRONZE) * (1 + 0.20 * noise(v, 60, 3) + 0.10 * noise(v, 12, 4))[:, None]
        prof = [(372, -190), (384, -182), (388, -160), (384, -132), (368, -118), (330, -110), (318, -104), (308, -98), (300, -20), (290, -6), (276, 0), (262, 0), (258, -4), (250, -4), (246, 0), (3, 0)]
        st.solid("plinth", lathe(prof, n=240), rust, "bronze")
        fin = [(98, 0)]
        for i in range(5):
            z = 8 + i * 20
            fin += [(98, z), (118, z + 2), (121, z + 6), (118, z + 11), (98, z + 13)]
        fin += [(110, 108), (112, 114), (106, 119), (86, 119), (84, 115), (3, 115)]
        st.solid("engine", lathe(fin, BLOCK, 180), rust, "bronze")

        def housing(P):
            d = None
            for c, h, a in ((V(66, -176, 54), (30, 44, 54), 12), (V(-10, 200, 44), (58, 34, 44), 0), (V(160, 150, 40), (44, 40, 40), -30), (V(-190, 120, 30), (40, 44, 30), 40)):
                R = rot(z=a)
                q = local(P, c, R)
                e = box(P, c, h, 6, R)
                m = np.maximum(np.abs(q[:, 0]), np.abs(q[:, 2]) * h[0] / h[2])
                e = e + 3.0 * bump(m - h[0] * 0.66, 3) * (np.abs(q[:, 1]) > h[1] - 9)
                for x in (-0.82, 0.82):
                    for z in (-0.82, 0.82):
                        for y in (-1, 1):
                            e = np.minimum(e, np.linalg.norm(q - [x * h[0], y * h[1], z * h[2]], axis=1) - 4.2)
                d = e if d is None else np.minimum(d, e)
            for p in ([(60, 150, 30, 14), (90, 190, 34, 14), (118, 214, 40, 14), (120, 214, 76, 14), (120, 170, 80, 14)], [(-60, 214, 20, 11), (-110, 220, 22, 11), (-140, 190, 26, 11), (-150, 150, 30, 11)],
                      [(100, -160, 20, 12), (40, -215, 18, 12), (-20, -238, 16, 12), (-30, -238, -6, 12)], [(210, 40, 24, 13), (228, 90, 26, 13), (214, 130, 34, 13)]):
                c = curve(P, p, 24)
                d = np.minimum(d, c)
                for k in (0, 2, len(p) - 1):
                    k = min(k, len(p) - 1)
                    t = V(*p[min(k + 1, len(p) - 1)][:3]) - V(*p[max(k - 1, 0)][:3])
                    d = np.minimum(d, disc(P, p[k][:3], frame(t), p[k][3] + 5, 5, 2))
            for i in range(20):
                a = 2 * np.pi * i / 20
                d = np.minimum(d, np.linalg.norm(P - BLOCK - [98 * np.cos(a), 98 * np.sin(a), 119], axis=1) - 4)
            for i in range(28):
                a = 2 * np.pi * i / 28
                d = np.minimum(d, np.linalg.norm(P - [303.5 * np.cos(a), 303.5 * np.sin(a), -52], axis=1) - 6)
            return d
        st.vol("machinery", housing, (-312, -312, -62), (330, 312, 126), 1.6, rust, "bronze", 1, 0.6)
        st.say("base")
    st.save(out, {"ref": (0, 4, (0, 0, 490), 1420, 0.80), "face": (0, 2, (0, -120, 880), 440, 0.95), "head": (0, 2, (0, 0, 920), 600, 0.98), "head_quarter": (38, 3, (0, 0, 920), 600, 0.98),
                  "head_side": (90, 2, (0, 20, 920), 620, 0.98), "torso": (0, 4, (10, -40, 540), 380, 1.5), "hand": (10, 4, (300, -90, 540), 260, 0.95),
                  "legs": (15, 6, (70, -60, 210), 480, 1.15), "back_low": (180, 6, (0, 60, 420), 760, 1.0), "engine": (20, 14, (110, -100, 40), 380, 1.3)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--curls", type=float, default=1.0)
    a = ap.parse_args()
    build(a.sheet, a.out, [p for p in a.parts.split(",") if p], a.fine, a.curls)
