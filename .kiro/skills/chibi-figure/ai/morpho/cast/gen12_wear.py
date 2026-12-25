"""Generation 12: what the boy wears and holds. Each item is a function (stage, fineness) that adds its own closed parts, named `<slot>_<piece>`: nothing is shared between two items, so any item can leave
or be worn by somebody else (`chibi-animate/motion/wardrobe.py`). Slots: hat, top, bottom, shoes, gloves, prop. A top with short sleeves brings the arms it shows (`arm_*`); the colour of those follows the wearer's skin.

Read on the five panels (enlarged to 1024 x 1280): x from the middle of the figure, z from the soles. Depths are the boy's own trunk; what is behind is imagined after TripoSR.
"""
import functools

import numpy as np

from .. import hand
from ..kit import V, bump, curve, ell, evaluate, grad, noise, pchip, smooth01, ssub, sun
from .stage import box, column, disc, finger_joints, frame, lathe, local, mix, posed_hand, rgb, ridge, rot
from .toy import poly
from .traced import line

YELLOW, RED, GOLD, LEATHER, DARK = (244, 190, 70), (176, 24, 28), (206, 150, 58), (92, 50, 36), (34, 28, 27)
SKIN = (240, 204, 176)
ARM = {k: np.array([(k * 98, 3, 592, 37), (k * 139, 0, 548, 34), (k * 163, -2, 506, 31.5), (k * 186, -8, 448, 29.5), (k * 203, -13, 398, 27)], float) for k in (-1, 1)}
WRIST = {k: V(k * 204, -13, 396) for k in (-1, 1)}


def _hand_frame(k):
    """Third axis up the forearm; the back of the hand looks outwards and a little to the front."""
    up = ARM[k][3, :3] - WRIST[k]
    up /= np.linalg.norm(up)
    x = V(1, -0.35 * k, 0)
    x = x - up * (x @ up)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(up, x), up], 1)


HAND_R, HAND = {k: _hand_frame(k) for k in (-1, 1)}, 1.14
GRIP = WRIST[-1] + HAND_R[-1] @ (V(-3, 0, -77) * HAND)                              # the middle of what the right hand holds
ALONG = -HAND_R[-1][:, 1]                                                           # the handle's way through the fist: its top goes forwards while the arm hangs


def tint(c, scale=60, much=0.05, seed=0, also=None):
    c = rgb(*c)

    def f(v):
        k = np.repeat(c[None], len(v), 0) * (1 + much * noise(v, scale, seed))[:, None]
        return also(v, k) if also else k
    return f


def first(field, x, z, back=False):
    """The point of a surface seen at (x, z) from the front (or the back)."""
    y = np.arange(-330, 330, 1.0) * (-1 if back else 1)
    d = evaluate(field, np.c_[np.full(len(y), float(x)), y, np.full(len(y), float(z))])
    i = np.flatnonzero(d < 0)
    return V(x, y[i[0]] if len(i) else 0.0, z)


def button(st, name, field, x, z, r, h, col, mat="leather", back=False, dome=0.0):
    p = first(field, x, z, back)
    n = grad(field, p[None])[0]
    R = frame(n / np.linalg.norm(n))
    f = lambda P: disc(P, p, R, r, h, min(h, r) * 0.8) if not dome else np.maximum(ell(local(P, p, R), (0, 0, 0), (r, r, dome)), -local(P, p, R)[:, 2] - h)
    st.vol(name, f, tuple(p - r - dome - 6), tuple(p + r + dome + 6), max(0.7, r / 24), col if callable(col) else rgb(*col), mat, 1)
    return p, R


def laid(st, name, field, d2, box_, high, col, mat="leather", round_=2.5, back=False, step=1.1, smooth=1, deep=3.0):
    """A thin part lying on `field`, its outline d2(x, z) drawn from the front (or the back)."""
    def f(P):
        e, b = d2(P), field(P)
        t = np.clip(-e / round_, 0, 1)
        d = np.maximum(np.maximum(b - high * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)), -b - deep), e * 0.85)
        return np.maximum(d, (-P[:, 1] if back else P[:, 1]) - 12)
    (x0, z0), (x1, z1) = box_
    st.vol(name, f, (x0 - 6, -20 if back else -260, z0 - 6), (x1 + 6, 260 if back else 20, z1 + 6), step, col if callable(col) else rgb(*col), mat, smooth)


def band(pts, wide):
    p = np.array(pts, float)
    return lambda P: line(P[:, [0, 2]], p, wide), ((p[:, 0].min() - wide, p[:, 1].min() - wide), (p[:, 0].max() + wide, p[:, 1].max() + wide))


def around(st, name, field, z, h, out, col, mat="leather", tilt=0.0, lo=230, step=1.3, inn=3.0, round_=2.5):
    """A belt: a band round a body."""
    def f(P):
        b = field(P)
        e = np.stack([b - out, -b - inn, np.abs(P[:, 2] - z - tilt * P[:, 0]) - h], 1) + round_
        return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - round_
    k = abs(tilt) * 130 + h + 6
    st.vol(name, f, (-lo, -lo, z - k), (lo, lo, z + k), step, col if callable(col) else rgb(*col), mat, 1, 0.3)


# ---- tops
BODY = [(300, 0, 3, 100, 78), (380, 0, 3, 99, 78), (455, 0, 3, 95, 75), (520, 0, 4, 98, 74), (580, 0, 5, 99, 70), (612, 0, 6, 86, 60), (636, 0, 8, 62, 50), (660, 0, 11, 43, 43), (690, 0, 12, 40, 41)]


def trunk(P):
    return column(P, BODY, 2.3)


def coat(rows, sleeve, wide, neck=46.0, vee=None, ribs=0.0, seed=1):
    """A garment on the trunk, hollow under the belt and in its sleeves. sleeve: points of its middle line (x, y, z, r) for the left side, the last one its open end."""
    S = {k: np.array(sleeve, float) * [k, 1, 1, 1] for k in (-1, 1)}
    low = min(r[0] for r in rows)

    def arm(P, k, less=0.0):
        s = S[k] - [0, 0, 0, less]
        n = s[-1, :3] - s[-2, :3]
        n /= np.linalg.norm(n)
        over = np.r_[s, [np.r_[s[-1, :3] + n * 40, s[-1, 3] + 40 * (s[-1, 3] - s[-2, 3]) / np.linalg.norm(s[-1, :3] - s[-2, :3])]]]
        return curve(P, over, 26), (P - s[-1, :3]) @ n

    def f(P):
        d = column(P, rows, 2.3)
        d = d + 2.4 * ridge(P, 105, seed, (1, 1, 0.45)) * smooth01((455 - P[:, 2]) / 40) * smooth01((P[:, 2] - low - 8) / 30)
        d = np.maximum(d, -np.maximum(column(P, [(z - 1, cx, cy, a - 7, b - 7) for z, cx, cy, a, b in rows], 2.3), P[:, 2] - 440))
        for k in (-1, 1):
            a, h = arm(P, k)
            a = a + wide * ridge(P, 80, seed + k, (0.7, 1, 1.3)) * smooth01((-h) / 20)
            a = np.maximum(a, h)
            d = sun(d, a, 9) + 1.7 * bump(np.abs(P[:, 0]) - 95 + 0.15 * (P[:, 2] - 500), 1.8) * (P[:, 2] > 470) * (np.abs(a) < 10)
            i, h = arm(P, k, 7.5 + wide)
            d = ssub(d, np.maximum(i, -h - 52), 2)
        hole = column(P, [(590, 0, 8, neck - 4, neck - 4), (650, 0, 10, neck, neck), (720, 0, 12, neck + 8, neck + 8)], 2.0)
        if vee is not None:
            hole = np.minimum(hole, np.maximum(poly(P[:, 0], P[:, 2], vee), P[:, 1] - 10))
        return ssub(d, hole, 2.5)
    return f


def closed(rows):
    """The same body without its hollows: what belts, straps and badges lie on."""
    return lambda P: column(P, rows, 2.3)


def shell_opening(f, rows, edges, thick=8.0):
    """An open jacket: a shell round what is under it, its front cut between two drawn edges."""
    inner = lambda P: column(P, [(z, cx, cy, a - thick, b - thick) for z, cx, cy, a, b in rows], 2.3)
    return lambda P: ssub(np.maximum(f(P), -inner(P)), np.maximum(poly(P[:, 0], P[:, 2], edges), P[:, 1] - 4), 2.0)


def arms(st, fine, low=None):
    """The skin the sleeves show, down to the glove."""
    for k, n in ((-1, "r"), (1, "l")):
        a = ARM[k]
        st.vol("top_arm_" + n, lambda P: curve(P, a, 24), tuple(a[:, :3].min(0) - 40), tuple(a[:, :3].max(0) + 40), 1.4, tint(SKIN, 50, 0.02), "toyskin", 1)


def stand(st, name, col, z0, z1, r, gap, mat="cotton", flare=0.10, lean=0.06):
    """A collar that stands round the neck, open in front by `gap` (half width at its top)."""
    def f(P):
        q = P - V(0, 9, 0)
        rho, z = np.hypot(q[:, 0], q[:, 1] * 1.02), P[:, 2] - lean * (P[:, 1] - 9)
        e = np.stack([np.abs(rho - r - flare * (z - z0)) - 4.0, np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2], 1) + 3
        d = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3
        return np.maximum(d, np.where(P[:, 1] < 0, (gap * smooth01((z - z0 + 6) / (z1 - z0)) + 1.5 - np.abs(P[:, 0])) * 0.8, -99))
    st.vol(name, f, (-r - 24, -r - 24, z0 - 14), (r + 24, r + 34, z1 + 14), 1.1, tint(col), mat, 2, 0.3)


def flap(st, name, base, pts, col, mat="cotton", high=6.0, mirror=True):
    """A collar's fall lying on the chest: its outline on the figure's left, and mirrored."""
    p = np.array(pts, float)
    for k, n in ((-1, "r"), (1, "l")) if mirror else ((1, ""),):
        q = p * [k, 1]
        laid(st, name + "_" + n, base, lambda P: poly(P[:, 0], P[:, 2], q), (q.min(0), q.max(0)), high, tint(col), mat, 4.0, step=1.0, smooth=2, deep=4)


def back_collar(st, name, col, z0, z1, r, thick=6, mat="cotton"):
    """What joins two falls behind the neck."""
    def f(P):
        q = P - V(0, 9, 0)
        rho = np.hypot(q[:, 0], q[:, 1])
        e = np.stack([np.abs(rho - r + 0.55 * (P[:, 2] - z0)) - thick, np.abs(P[:, 2] - (z0 + z1) / 2) - (z1 - z0) / 2], 1) + 4
        d = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 4
        return np.maximum(d, -(P[:, 1] + 0.42 * r))
    st.vol(name, f, (-r - 16, -r - 6, z0 - 6), (r + 16, r + 24, z1 + 6), 1.2, tint(col), mat, 2, 0.3)


def buckle(st, name, body, x, z, a, b, col=GOLD, round_=False, out=9.0, bar=True):
    p = first(body, x, z) + V(0, -out, 0)
    n = grad(body, first(body, x, z)[None])[0] * [1, 1, 0]
    R = frame(n / np.linalg.norm(n))

    def f(P):
        q = local(P, p, R)
        if round_:
            d = np.hypot(np.hypot(q[:, 0], q[:, 1]) - a, q[:, 2]) - b
            return np.minimum(d, np.maximum(np.hypot(q[:, 0], q[:, 1]) - a + 3, np.abs(q[:, 2]) - 2.5)) if bar else d
        d = np.maximum(box(q, (0, 0, 0), (a, b, 3.2), 3), -box(q, (0, 0, 0), (a - 6.5, b - 6.5, 9), 2))
        return np.minimum(d, box(q, (a * 0.3, 0, 1.5), (a * 0.7, 2.2, 2.2), 1.5)) if bar else d
    st.vol(name, f, tuple(p - max(a, b) - 9), tuple(p + max(a, b) + 9), 0.8, rgb(*col), "gold", 1)


def pocket(st, name, base, c, h, col, flap_=True, mat="cotton", tilt=0.0):
    R = rot(y=tilt)[np.ix_([0, 2], [0, 2])]
    q = lambda P: (P[:, [0, 2]] - V(*c)) @ R
    rect = lambda a, dz, e: lambda P: (lambda u: np.linalg.norm(np.maximum(u, 0), axis=1) + np.minimum(u.max(1), 0) - 5)(np.abs(q(P) - [0, dz]) - V(*a) + 5 + e)
    b = ((c[0] - h[0] - 8, c[1] - h[1] - 8), (c[0] + h[0] + 8, c[1] + h[1] + 12))
    laid(st, name, base, rect(h, 0, 0), b, 4.0, tint(col), mat, 3)
    if flap_:
        laid(st, name + "_flap", base, rect((h[0] + 2, h[1] * 0.30), h[1] * 0.72, 0), b, 6.5, tint(col), mat, 3)


def stitch(d, c, much=0.5, col=(150, 96, 30)):
    """Sewing threads painted beside a drawn line: d = distance to the line."""
    return lambda v, k: mix(k, much * bump(d(v) - c, 0.9), rgb(*col))


T1 = [(314, 0, 2, 139, 104), (350, 0, 2, 130, 99), (425, 0, 3, 110, 87), (452, 0, 3, 106, 84), (500, 0, 4, 110, 85), (560, 0, 5, 111, 81), (600, 0, 6, 103, 73), (626, 0, 7, 82, 60), (646, 0, 8, 58, 50), (656, 0, 9, 50, 46)]
SHORT = [(88, 3, 592, 46), (124, 1, 562, 48), (150, 0, 522, 52)]


def tunic(st, fine):
    """Panel 1: a red band on the front, two red bands crossed on the chest, medals, cords at the armholes, a belt with two pouches."""
    f, b = coat(T1, SHORT, 3.0, 45, [(-24, 700), (0, 586), (24, 700)]), closed(T1)
    st.vol("top_cloth", f, (-215, -125, 306), (215, 125, 665), 1.5 / fine, tint(YELLOW, 90, 0.04, 2, stitch(lambda v: v[:, 2], 324)), "leather", 2, 0.4)
    arms(st, fine)
    stand(st, "top_collar", YELLOW, 632, 668, 46, 17)
    red = tint(RED, 70, 0.06, 5)
    laid(st, "top_stripe", b, *band([(-15, 316), (-16, 420), (-14, 480), (-6, 530), (16, 574), (46, 612), (66, 634)], 14.5), 3.6, red, "cotton")
    laid(st, "top_stripe_2", b, *band([(-62, 632), (-44, 600), (-22, 566), (-8, 540)], 13.5), 2.8, red, "cotton")
    for k, n in ((-1, "r"), (1, "l")):
        medal(st, "top_medal_" + n, b, k * 66, 566)
        for i, dx in enumerate((0, 9)):
            c = np.array([(k * (84 - dx), 0, 634), (k * (98 - dx), -46, 604), (k * (101 - dx), -66, 560), (k * (98 - dx), -62, 516), (k * (98 - dx), -30, 486)], float)
            p = np.array([first(f, x, z) + V(0, -1, 0) for x, _, z in c])
            st.vol("top_cord_%s%d" % (n, i), lambda P: curve(P, np.c_[p, np.full(len(p), 3.0)], 26), tuple(p.min(0) - 8), tuple(p.max(0) + 8), 0.8, rgb(170, 82, 28), "leather", 1)
    around(st, "top_belt", b, 452, 20, 9, tint(LEATHER, 40, 0.10))
    buckle(st, "top_buckle", b, -4, 452, 21, 4.5, GOLD, True, 11)
    for k, n in ((-1, "r"), (1, "l")):
        p = first(b, k * 84, 430) + V(k * 2, -12, 0)
        R = rot(x=6, y=-16 * k, z=-38 * k)
        st.vol("top_pouch_" + n, lambda P: sun(box(P, p - V(0, 0, 38), (12, 8, 34), 6, R), box(P, p - V(k * -4, 0, 4), (14, 10, 12), 6, R), 2) , tuple(p - [40, 36, 92]), tuple(p + [40, 36, 30]), 1.0, tint((70, 38, 30), 30, 0.1), "leather", 1, 0.3)


def medal(st, name, field, x, z, r=18.5):
    p = first(field, x, z)
    n = grad(field, p[None])[0]
    R = frame(n / np.linalg.norm(n))

    def f(P):
        q = local(P, p, R)
        rho, a = np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 1], q[:, 0])
        top = 3.2 + 1.6 * bump(rho - r + 3, 2.2) + 1.5 * np.cos(a * 5 + rho * 0.5) * bump(rho - 7, 5) + 1.2 * bump(rho, 2.6)
        e = np.stack([rho - r - 0.7 * np.cos(a * 16), np.abs(q[:, 2]) - top], 1)
        return e.max(1) * 0.8
    st.vol(name, f, tuple(p - r - 6), tuple(p + r + 6), 0.6, lambda v: mix(np.repeat(rgb(196, 146, 60)[None], len(v), 0), 0.75 * smooth01((3.4 - (local(v, p, R) @ V(0, 0, 1))) / 1.6), rgb(70, 40, 16)), "gold", 1)


T2 = [(318, 0, 2, 142, 106), (350, 0, 2, 134, 101), (425, 0, 3, 112, 88), (452, 0, 3, 107, 85), (500, 0, 4, 111, 86), (560, 0, 5, 113, 82), (600, 0, 6, 105, 74), (626, 0, 7, 84, 61), (646, 0, 8, 60, 51), (656, 0, 9, 52, 47)]


def shirt(st, fine):
    """Panel 2: a pleated shirt split under the belt, a strap from shoulder to hip, two dark badges, a dark undershirt at the neck."""
    slit = [(-3, 280), (-1.5, 432), (1.5, 432), (3, 280)]
    g, b = coat(T2, [(88, 3, 592, 47), (128, 1, 560, 52), (160, 0, 512, 60)], 3.0, 46, [(-34, 700), (0, 590), (34, 700)], seed=4), closed(T2)
    pleat = lambda P: 1.5 * sum(bump(np.abs(P[:, 0]) - x, 1.5) for x in (14, 36, 58)) * (P[:, 1] < 0) * smooth01((610 - P[:, 2]) / 8)
    f = lambda P: ssub(g(P) + pleat(P), np.maximum(poly(P[:, 0], P[:, 2], slit), P[:, 1]), 2)
    thread = lambda v, k: mix(mix(k, 0.5 * bump(v[:, 2] - 328, 0.9), rgb(150, 96, 30)), 0.40 * sum(bump(np.abs(v[:, 0]) - x, 1.3) for x in (14, 36, 58)) * (v[:, 1] < 0) * (v[:, 2] < 606), rgb(150, 92, 30))
    st.vol("top_cloth", f, (-240, -125, 310), (240, 125, 665), 1.5 / fine, tint((240, 186, 72), 90, 0.04, 3, thread), "leather", 2, 0.4)
    arms(st, fine)
    stand(st, "top_under", (74, 62, 60), 624, 664, 43, 15)
    flap(st, "top_collar", b, [(22, 668), (54, 648), (66, 622), (46, 600), (12, 578)], (240, 186, 72), "leather", 5)
    back_collar(st, "top_collar_b", (240, 186, 72), 634, 664, 56, 5, "leather")
    d, bx = band([(78, 634), (40, 580), (0, 522), (-44, 462), (-66, 430)], 12)
    laid(st, "top_strap", b, d, bx, 5.5, tint(LEATHER, 40, 0.10), step=1.0)
    d, bx = band([(78, 634), (30, 560), (-20, 500), (-66, 440)], 12)
    laid(st, "top_strap_b", b, d, bx, 5.5, tint(LEATHER, 40, 0.10), back=True, step=1.0)
    for k, n in ((-1, "r"), (1, "l")):
        q = np.array([(-17, 9), (0, 17), (17, 9), (13, -9), (0, -18), (-13, -9)], float) * 1.05 + [k * 63, 560]
        laid(st, "top_badge_" + n, b, lambda P: poly(P[:, 0], P[:, 2], q), (q.min(0), q.max(0)), 6, DARK, step=0.8, round_=5)
        button(st, "top_stud_" + n, b, k * 63, 562, 6.5, 8, (120, 110, 100), "gold", dome=11)
        c = V(k * 138, -30, 574)
        patch(st, "top_patch_" + n, f, c, 17)
    around(st, "top_belt", b, 452, 20, 9, tint(LEATHER, 40, 0.10))
    buckle(st, "top_buckle", b, 0, 452, 24, 4.0, GOLD, True, 11)
    q = np.array([(8, 262), (94, 268), (94, 300), (8, 296)], float)
    laid(st, "top_tab", closed([(z - 2, x, y, a - 14, c - 12) for z, x, y, a, c in T2[:1]] + [(240, 0, 2, 128, 94), (330, 0, 2, 128, 94)]), lambda P: poly(P[:, 0], P[:, 2], q), (q.min(0), q.max(0)), 5, (226, 160, 48), "leather")


def patch(st, name, field, near, r):
    """A round badge on a sleeve, turned to the front and outwards."""
    n = V(np.sign(near[0]) * 0.75, -0.62, 0.25)
    n /= np.linalg.norm(n)
    t = np.arange(90, -90, -0.8)
    d = evaluate(field, V(*near) + np.outer(t, n))
    i = np.flatnonzero(d < 0)
    p = V(*near) + n * (t[i[0]] if len(i) else 0)
    R = frame(n)
    st.vol(name, lambda P: disc(P, p, R, r, 4.0, 2.5), tuple(p - r - 6), tuple(p + r + 6), 0.8, lambda v: mix(np.repeat(rgb(*DARK)[None], len(v), 0), bump(np.hypot(*local(v, p, R)[:, :2].T) - r * 0.62, 1.6), rgb(*GOLD)), "leather", 1)


T3 = [(306, 0, 2, 168, 118), (345, 0, 2, 155, 112), (425, 0, 3, 131, 99), (452, 0, 3, 126, 96), (500, 0, 4, 125, 95), (560, 0, 5, 122, 90), (600, 0, 6, 110, 80), (626, 0, 7, 88, 66), (646, 0, 8, 63, 55), (656, 0, 9, 55, 50)]
VEST = [(300, 0, 3, 112, 84), (380, 0, 3, 111, 85), (452, 0, 3, 108, 84), (520, 0, 4, 107, 81), (580, 0, 5, 105, 75), (612, 0, 6, 91, 64), (636, 0, 8, 65, 53), (650, 0, 9, 52, 47)]


def under(st, fine, green, white, vee, folds=True, low=300):
    """What an open jacket shows: a green front, a white shirt and its collar."""
    f = lambda P: ssub(column(P, VEST, 2.3) + 2.0 * ridge(P, 60, 8, (1, 1, 0.6)) * smooth01((470 - P[:, 2]) / 30) + 1.6 * bump(P[:, 0], 1.4) * (P[:, 1] < 0), np.maximum(poly(P[:, 0], P[:, 2], vee), P[:, 1]), 2)
    st.vol("top_vest", f, (-120, -95, low), (120, 98, 655), 1.5 / fine, tint(green, 60, 0.08, 4), "cotton", 2, 0.4)
    s = lambda P: ssub(column(P, [(z, x, y, a - 5, b - 5) for z, x, y, a, b in VEST if z > 500] + [(664, 0, 10, 46, 45)], 2.3) + 1.4 * bump(P[:, 0], 1.2) * (P[:, 1] < 0), np.maximum(poly(P[:, 0], P[:, 2], [(-15, 720), (0, 606), (15, 720)]), P[:, 1]), 2)
    st.vol("top_shirt", s, (-110, -90, 512), (110, 95, 668), 1.3, tint(white, 60, 0.03, 4), "cotton", 2, 0.3)
    base = closed([(z, x, y, a - 3, b - 3) for z, x, y, a, b in VEST])
    flap(st, "top_shirt_collar", base, [(13, 664), (34, 660), (52, 640), (45, 612), (26, 596), (8, 622)], white, "cotton", 6)
    stand(st, "top_shirt_stand", white, 640, 668, 43, 13)


def jacket_short(st, fine):
    """Panel 3: an open jacket with short sleeves over green overalls; two thin straps cross on the chest and end on dark buttons."""
    edges = [(-64, 296), (-46, 430), (-42, 520), (-38, 590), (-44, 700), (44, 700), (38, 590), (42, 520), (52, 430), (88, 296)]
    g, b = coat(T3, [(94, 3, 590, 50), (138, 1, 552, 56), (168, 0, 506, 64)], 3.0, 50, seed=6), closed(T3)
    f = shell_opening(g, T3, edges)
    hem = lambda v, k: mix(mix(k, 0.5 * bump(v[:, 2] - 317, 0.9), rgb(150, 96, 30)), 0.5 * bump(poly(v[:, 0], v[:, 2], edges) - 7, 0.9) * (v[:, 1] < 0), rgb(150, 96, 30))
    st.vol("top_cloth", f, (-250, -130, 298), (250, 130, 665), 1.6 / fine, tint((240, 184, 62), 90, 0.04, 3, hem), "leather", 2, 0.4)
    arms(st, fine)
    under(st, fine, (24, 96, 70), (238, 234, 226), [(-34, 720), (0, 556), (34, 720)])
    flap(st, "top_collar", b, [(40, 664), (72, 656), (92, 628), (80, 606), (60, 596), (44, 566), (36, 600)], (240, 184, 62), "leather", 7)
    back_collar(st, "top_collar_b", (240, 184, 62), 628, 668, 66, 6, "leather")
    over = lambda P: np.minimum(b(P), closed(VEST)(P))
    for k, n in ((-1, "r"), (1, "l")):
        d, bx = band([(k * 72, 622), (k * 40, 588), (0, 546), (-k * 40, 512), (-k * 60, 500)], 4.8)
        laid(st, "top_strap_" + n, over, d, bx, 7 if k > 0 else 5, tint((66, 40, 32), 30, 0.08), step=0.9, round_=3)
        button(st, "top_button_" + n, b, k * 64, 500, 16, 5, DARK, "leather", dome=11)
        pocket(st, "top_pocket_" + n, b, (k * 110, 356), (32, 34), (240, 184, 62), mat="leather", tilt=4 * k)
    button(st, "top_button_t", b, 72, 584, 13, 5, DARK, "leather", dome=9)
    w = first(b, -74, 584) + V(0, -7, 0)
    st.vol("top_whistle", lambda P: sun(curve(P, [(*(w + [-14, 0, 14]), 6), (*(w + [12, -2, -14]), 7)], 4), curve(P, [(*(w + [-20, 0, -2]), 5), (*(w + [10, 0, 18]), 5)], 4), 2), tuple(w - 34), tuple(w + 34), 0.8, rgb(60, 40, 30), "leather", 1)
    around(st, "top_belt", over, 452, 20, 9, tint(LEATHER, 40, 0.10))
    buckle(st, "top_buckle", over, 4, 452, 27, 20, (120, 62, 40), False, 10)


T4 = [(306, 0, 2, 158, 114), (345, 0, 2, 146, 108), (425, 0, 3, 126, 97), (452, 0, 3, 122, 95), (500, 0, 4, 122, 94), (560, 0, 5, 119, 90), (600, 0, 6, 108, 80), (626, 0, 7, 87, 66), (646, 0, 8, 62, 55), (656, 0, 9, 55, 50)]


def jacket_long(st, fine):
    """Panel 4: a leather jacket with long sleeves over a green vest and a white shirt."""
    edges = [(-36, 296), (-32, 430), (-32, 540), (-40, 600), (-46, 700), (46, 700), (40, 600), (34, 540), (38, 430), (60, 296)]
    long = [(92, 3, 590, 48), (134, 0, 550, 47), (164, -2, 505, 45), (188, -8, 445, 42), (200, -12, 410, 42)]
    g, b = coat(T4, long, 4.5, 50, seed=9), closed(T4)
    f = shell_opening(g, T4, edges)
    hem = lambda v, k: mix(mix(k, 0.5 * bump(v[:, 2] - 317, 0.9), rgb(150, 92, 26)), 0.5 * bump(poly(v[:, 0], v[:, 2], edges) - 7, 0.9) * (v[:, 1] < 0), rgb(150, 92, 26))
    st.vol("top_cloth", f, (-255, -130, 298), (255, 130, 665), 1.6 / fine, tint((236, 172, 50), 60, 0.07, 3, hem), "leather", 2, 0.45)
    under(st, fine, (28, 92, 66), (232, 232, 232), [(-40, 720), (0, 520), (40, 720)])
    flap(st, "top_collar", b, [(40, 666), (72, 656), (96, 630), (78, 606), (50, 590), (38, 606)], (236, 172, 50), "leather", 7)
    back_collar(st, "top_collar_b", (236, 172, 50), 628, 668, 66, 6, "leather")
    over = lambda P: np.minimum(b(P), closed(VEST)(P))
    for k, n in ((-1, "r"), (1, "l")):
        d, bx = band([(k * 44, 594), (k * 20, 556), (0, 526), (-k * 24, 494), (-k * 36, 474)], 6.5)
        laid(st, "top_strap_" + n, over, d, bx, 6 if k > 0 else 4.2, tint((112, 52, 38), 30, 0.08), step=0.9, round_=3)
        button(st, "top_button_" + n, b, k * 70, 580, 20, 5, DARK, "leather", dome=11)
        for i, z in enumerate((500, 400)):
            button(st, "top_stud_%s%d" % (n, i), b, k * (44 if i == 0 else 52), z, 5, 4, GOLD, "gold", dome=5)
        pocket(st, "top_pocket_" + n, b, (k * 104, 360), (30, 32), (236, 172, 50), mat="leather", tilt=4 * k)
    around(st, "top_belt", over, 452, 20, 9, tint((104, 48, 34), 40, 0.10))
    buckle(st, "top_buckle", over, 2, 452, 23, 21, (190, 176, 150), False, 10)


T5 = [(258, 0, 0, 178, 128), (300, 0, 1, 162, 118), (360, 0, 2, 140, 105), (425, 0, 3, 117, 90), (452, 0, 3, 111, 86), (500, 0, 4, 116, 88), (560, 0, 5, 116, 83), (600, 0, 6, 106, 74), (626, 0, 7, 84, 61), (646, 0, 8, 59, 51), (656, 0, 9, 51, 47)]


def dress(st, fine):
    """Panel 5: a long tunic with wide sleeves, crossed straps, an emblem, a flask on a strap, a hook at the belt."""
    wide = [(88, 3, 590, 48), (134, 0, 552, 55), (168, -2, 502, 66), (192, -7, 452, 78)]
    f, b = coat(T5, wide, 4.0, 45, [(-26, 700), (0, 596), (26, 700)], seed=12), closed(T5)
    seam = lambda P: 1.6 * bump(P[:, 0] + 20 + 0.10 * (452 - P[:, 2]), 1.5) * (P[:, 1] < 0) * (P[:, 2] < 560)
    hem = lambda v, k: mix(mix(k, 0.45 * bump(v[:, 2] - 272, 0.9), rgb(160, 104, 34)), 0.45 * bump(v[:, 0] + 12 + 0.10 * (452 - v[:, 2]), 0.9) * (v[:, 1] < 0) * (v[:, 2] < 560), rgb(160, 104, 34))
    st.vol("top_cloth", lambda P: f(P) + seam(P), (-285, -140, 250), (285, 140, 665), 1.6 / fine, tint((246, 200, 84), 90, 0.04, 3, hem), "leather", 2, 0.4)
    arms(st, fine)
    stand(st, "top_collar", (246, 200, 84), 632, 672, 46, 19)
    strap = tint((112, 42, 32), 30, 0.08)
    for k, n in ((-1, "r"), (1, "l")):
        d, bx = band([(k * 62, 640), (k * 36, 604), (4, 566), (-k * 48, 512), (-k * 84, 478)] if k > 0 else [(-62, 640), (-34, 602), (4, 566), (50, 522), (88, 480)], 10)
        laid(st, "top_strap_" + n, b, d, bx, 5.5 if k > 0 else 4.0, strap, step=1.0)
        d, bx = band([(k * 62, 640), (0, 560), (-k * 84, 478)], 10)
        laid(st, "top_strap_b_" + n, b, d, bx, 5.5 if k > 0 else 4.0, strap, back=True, step=1.0)
    emblem(st, "top_emblem", b, 76, 552, 22)
    button(st, "top_pin", b, -74, 556, 12, 4, DARK, "leather", dome=7)
    around(st, "top_belt", b, 452, 20, 9, tint((92, 44, 34), 40, 0.10))
    buckle(st, "top_buckle", b, 0, 452, 22, 20, (150, 118, 82), False, 11, False)
    d, bx = band([(-80, 628), (-94, 560), (-100, 500), (-104, 440)], 9)
    laid(st, "top_sling", b, d, bx, 10, DARK, step=1.1)
    d, bx = band([(-80, 628), (-94, 560), (-102, 500), (-104, 440)], 9)
    laid(st, "top_sling_b", b, d, bx, 8, DARK, back=True, step=1.1)
    p, R = V(-136, -52, 356), rot(y=14)
    st.vol("top_flask", lambda P: flask(local(P, p, R)), tuple(p - [52, 40, 82]), tuple(p + [56, 40, 90]), 1.0, tint((30, 28, 30), 30, 0.05), "leather", 1)
    h = first(b, 92, 420) + V(6, -16, 0)
    st.vol("top_hook", lambda P: np.minimum(curve(P, [(*(h + [-22, 6, 18]), 6), (*(h + [-24, -2, -22]), 7), (*(h + [0, -6, -48]), 7), (*(h + [26, -2, -34]), 6.5), (*(h + [28, 0, -8]), 4)], 24), box(P, h + V(-4, 6, 22), (26, 6, 11), 3, rot(z=36))), tuple(h - [48, 40, 68]), tuple(h + [48, 40, 44]), 1.0, rgb(*DARK), "leather", 1)
    q = np.array([(-120, 392), (-84, 396), (-82, 330), (-116, 326)], float)
    laid(st, "top_label", b, lambda P: poly(P[:, 0], P[:, 2], q), (q.min(0), q.max(0)), 4, lambda v: mix(np.repeat(rgb(222, 140, 52)[None], len(v), 0), smooth01((np.sin(v[:, 0] * 0.42) * np.sin(v[:, 2] * 0.36) - 0.1) * 4), rgb(150, 34, 26)), "cotton")


def flask(q):
    d = column(q, [(-70, 0, 0, 27, 27), (-64, 0, 0, 31, 31), (20, 0, 0, 30, 30), (36, 0, 0, 24, 24), (42, 0, 0, 17, 17), (62, 0, 0, 17, 17), (66, 0, 0, 20, 20), (80, 0, 0, 20, 20)], 2.0)
    return d + 1.6 * bump(q[:, 2] + 52, 2) + 1.6 * bump(q[:, 2] - 8, 2)


def emblem(st, name, field, x, z, r):
    """An embroidered flower in a ring: eight round petals, never hooked arms (four of them in a circle read as something else)."""
    def d(P):
        u, w = P[:, 0] - x, P[:, 2] - z
        q, a = np.hypot(u, w), np.arctan2(w, u)
        petals = np.abs(q - r * (0.34 + 0.36 * np.abs(np.cos(4 * a)))) - 1.2
        return np.minimum(np.minimum(np.abs(q - r) - 1.7, petals), q - 0.13 * r)
    laid(st, name, field, d, ((x - r, z - r), (x + r, z + r)), 2.2, (150, 84, 26), "cotton", 1.6, step=0.7)


# ---- bottoms
LEG = 70.0


def trousers(col, rows=None, extra=None):
    rows = rows or [(128, 78, 2, 46, 46), (140, 77, 2, 56, 54), (160, 76, 1, 63, 60), (184, 75, 0, 63, 60), (222, 72, 0, 56, 56), (262, 67, 1, 57, 61), (300, 60, 2, 61, 68), (326, 52, 2, 60, 72)]

    def f(P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = column(Q, rows, 2.2)
        d = np.maximum(d, 5 * smooth01((292 - P[:, 2]) / 30) - Q[:, 0])
        d = d + 2.6 * ridge(P, 85, 5, (0.6, 0.6, 1.3)) * smooth01((280 - P[:, 2]) / 50) + 2.0 * bump(P[:, 2] - 150 - 8 * np.sin(np.arctan2(Q[:, 0] - 74, -Q[:, 1]) * 2), 5)
        s = column(P, [(298, 0, 3, 104, 76), (326, 0, 3, 106, 80), (400, 0, 3, 102, 79), (452, 0, 3, 97, 77), (462, 0, 3, 96, 76)], 2.35)
        return sun(d, s, 16) + 1.3 * bump(np.abs(P[:, 0]) - 76, 1.2) * (P[:, 1] < 0) * (P[:, 2] < 285) * (P[:, 2] > 170)
    return lambda st, fine: st.vol("bottom_cloth", f, (-148, -98, 122), (148, 98, 468), 1.5 / fine, tint(col, 60, 0.09, 3, extra), "cotton", 2, 0.5)


def bare_legs(st, fine):
    """Panel 5: shorts hidden by the tunic, bare knees."""
    def f(P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = column(Q, [(110, 81, 6, 30, 30), (160, 81, 6, 33, 33), (190, 79, 4, 37, 38), (214, 75, 1, 44, 46), (300, 62, 1, 54, 60)], 2.1)
        return sun(d, ell(Q, (76, -24, 222), (25, 20, 22)), 14)
    st.vol("bottom_leg", f, (-130, -78, 104), (130, 80, 300), 1.5, tint(SKIN, 50, 0.02), "toyskin", 2)
    trousers((150, 104, 52), [(236, 70, 0, 60, 62), (262, 67, 1, 61, 64), (300, 60, 2, 62, 68), (326, 52, 2, 60, 72)])(st, fine)


# ---- shoes
def foot(P, k):
    return local(P * [k, 1, 1], (84, 4, 0), rot(z=8))


def boot(top, col, toe=None, shaft=((46, 44, 46), (48, 48, 50)), laces=True, wear=()):
    """A leather boot: a round toe, a welt, laces up the front, a shaft up to `top`."""
    def upper(P, k):
        q = foot(P, k)
        d = ell(q, (3, -44, 30), (57, 62, 42))
        d = sun(d, ell(q, (0, 14, 34), (46, 48, 42)), 20)
        d = sun(d, column(q, [(26, 0, 6, 46, 48), (70, 0, 4, *shaft[0][1:]), (110, -2, 4, *shaft[0][1:]), (top, -4, 3, *shaft[1][1:])], 2.1), 18)
        d = ssub(d, column(q, [(top - 30, -4, 3, shaft[1][1] - 7, shaft[1][2] - 7), (top + 20, -4, 3, shaft[1][1] - 5, shaft[1][2] - 5)], 2.1), 2)
        d = d + 1.6 * bump(q[:, 1] + 58 - 0.35 * np.abs(q[:, 0]) + 0.5 * (q[:, 2] - 40), 1.7) * (q[:, 2] < 80) + 1.6 * bump(np.abs(q[:, 0]) - 17, 1.4) * (q[:, 1] < -20) * (q[:, 2] > 62) + 1.8 * ridge(P, 60, 3 + k, (0.6, 0.6, 1.5)) * smooth01((q[:, 2] - 70) / 20)
        return np.maximum(d, 10 - q[:, 2])

    def welt(P, k):
        q = foot(P, k)
        p = curve(np.c_[q[:, :2], 0 * q[:, 2]], [(3, -46, 0, 60), (1, -8, 0, 53), (0, 22, 0, 49)], 8)
        e = np.stack([p, np.abs(q[:, 2] - 9) - 9], 1) + 3
        return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3 + 0.8 * bump(q[:, 2] - 11, 1.2)

    def make(st, fine):
        c0, c1 = rgb(*col), rgb(*(toe or col))
        for k, n in ((-1, "r"), (1, "l")):
            lo, hi = (min(k * 8, k * 176), -122, 6), (max(k * 8, k * 176), 80, top + 14)
            paint = lambda v: mix(np.repeat(c0[None], len(v), 0) * (1 + 0.09 * noise(v, 40, 2))[:, None], smooth01((-(foot(v, k)[:, 1] + 58 - 0.35 * np.abs(foot(v, k)[:, 0]) + 0.5 * (foot(v, k)[:, 2] - 40))) / 3) * (v[:, 2] < 80), c1)
            st.vol("shoes_boot_" + n, lambda P: upper(P, k), lo, hi, 1.3 / fine, paint, "leather", 1, 0.45)
            st.vol("shoes_sole_" + n, lambda P: welt(P, k), (*lo[:2], -3), (*hi[:2], 24), 1.2, tint((58, 32, 24), 40, 0.06), "rubber", 1)
            if laces:
                rows = []
                for t in np.linspace(0, 1, laces if laces is not True else 6):
                    z = 62 + (top - 84) * t
                    for m in (-1, 1):
                        x = np.linspace(-15, 15, 5)
                        way = V(0, 0.80, -0.60) if t < 0.2 else V(0, 1, 0)
                        p = np.c_[x, np.full(5, -110.0), z + m * x * 0.28 + (14 if t < 0.2 else 0)]
                        inv = rot(z=8)
                        for _ in range(50):
                            p = p + np.outer(np.maximum(evaluate(lambda P: upper(P, 1), p @ inv.T + V(84, 4, 0)) - 1.0, 0) * 0.8, way)
                        rows.append(np.c_[p @ inv.T + V(84, 4, 0), np.full(5, 2.7)] * [k, 1, 1, 1])
                f = lambda P: np.min([curve(P, r, 8) for r in rows], 0)
                a = np.concatenate(rows)[:, :3]
                st.vol("shoes_lace_" + n, f, tuple(a.min(0) - 7), tuple(a.max(0) + 7), 0.9, rgb(44, 26, 20), "cotton", 1)
            for w in wear:
                w(st, k, n, lambda P: upper(P, k))
    return make


def turnover(z0, z1, a, b, col, thick=7, flare=0.10, mat="leather"):
    """A folded cuff round the shaft."""
    def add(st, k, n, up):
        def f(P):
            q = foot(P, k)
            z = q[:, 2]
            g = flare * (z - z0)
            o = column(np.c_[q[:, 0] * a / (a + g), q[:, 1] * b / (b + g), z], [(z0, -3, 3, a, b), (z1, -3, 3, a, b)], 2.1)
            i = column(q, [(z0 - 5, -3, 3, a - thick, b - thick), (z1 + 5, -3, 3, a - thick + 2, b - thick + 2)], 2.1)
            return ssub(o, i, 2) + 1.2 * bump(z - z0 - 7, 1.4)
        c = V(k * 81, 6, (z0 + z1) / 2)
        st.vol("shoes_cuff_" + n, f, tuple(c - [a + 20, b + 20, (z1 - z0) / 2 + 6]), tuple(c + [a + 20, b + 20, (z1 - z0) / 2 + 6]), 1.2, tint(col, 40, 0.09), mat, 2, 0.35)
    return add


def on_boot(name, x, z, make):
    """Something fastened on the front of a cuff: make(q) in its own frame (x outwards, y up, z off the leather)."""
    def add(st, k, n, up):
        fld, half, col, mat = make
        a = np.radians(x)
        n_ = V(k * np.sin(a), -np.cos(a), 0)
        c = V(k * 81, 6, z) + n_ * 67
        R = np.stack([V(k * np.cos(a), np.sin(a), 0), V(0, 0, 1), n_], 1)
        st.vol("shoes_%s_%s" % (name, n), lambda P: fld(local(P, c, R)), tuple(c - half), tuple(c + half), 0.8, rgb(*col), mat, 1)
    return add


FRAME = (lambda q: np.minimum(np.maximum(box(q, (0, 0, 5), (17, 20, 4), 3), -box(q, (0, 0, 8), (9, 12, 6), 2)), box(q, (0, 0, 5), (17, 3, 4), 2)), 30, (196, 142, 60), "gold")
KNOB = (lambda q: ell(q, (0, 0, 4), (11, 11, 6)), 18, (196, 142, 52), "gold")
EAR_STRAP = (lambda q: sun(box(q, (0, 4, 5), (15, 25, 4), 4), box(q, (0, -20, 8), (17, 7, 4), 3), 2), 40, (190, 116, 62), "leather")
RIBBON = (lambda q: np.minimum(np.minimum(np.hypot(np.hypot(q[:, 0] - 11, q[:, 1] * 1.25) - 9, q[:, 2] - 4) - 3.2, np.hypot(np.hypot(q[:, 0] + 11, q[:, 1] * 1.25) - 9, q[:, 2] - 4) - 3.2), ell(q, (0, 0, 5), (6, 6, 5))), 30, (168, 38, 30), "cotton")
BOOTS = {
    1: boot(186, (66, 38, 30), (120, 66, 46), wear=(turnover(140, 190, 69, 70, (54, 44, 42)), on_boot("knob", 14, 164, KNOB))),
    2: boot(168, (112, 54, 42), (128, 66, 52), wear=(turnover(140, 170, 54, 56, (122, 62, 48), 6, 0.05), on_boot("ribbon", 58, 156, RIBBON), on_boot("knob", 10, 154, (KNOB[0], 18, (176, 104, 60), "gold")))),
    3: boot(140, (112, 58, 38), (150, 84, 54), laces=2, wear=(turnover(84, 140, 67, 67, (104, 56, 40)), on_boot("buckle", 12, 112, FRAME), on_boot("plate", 62, 112, FRAME))),
    4: boot(150, (118, 62, 42), (150, 80, 56), laces=3, wear=(turnover(92, 154, 67, 67, (192, 116, 60)), on_boot("strap", 66, 122, EAR_STRAP))),
    5: boot(206, (112, 50, 38), (130, 62, 48), laces=5, wear=(turnover(158, 208, 59, 61, (132, 62, 46)), on_boot("buckle", 8, 178, (FRAME[0], 30, (160, 116, 70), "gold")))),
}


# ---- gloves
def cuff(P, k, r=38.0, long=66.0, flare=0.15):
    """A gauntlet round the wrist, wider towards the elbow, two rolled edges."""
    q = local(P, WRIST[k] + HAND_R[k] @ V(0, 0, 6), HAND_R[k])
    h, rho = q[:, 2], np.hypot(q[:, 0], q[:, 1])
    e = np.stack([np.abs(rho - r - flare * h) - 4.2 - 1.8 * bump(h - 5, 4) - 1.8 * bump(h - long + 5, 4), np.abs(h - long / 2) - long / 2], 1) + 3
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3 + 1.2 * bump(h - 14, 1.4)


def fist(P):
    d = posed_hand(P, WRIST[-1], HAND_R[-1], HAND, -1, fist=True)
    return ssub(d, np.hypot(*(local(P, GRIP, frame(ALONG))[:, :2]).T) - 9.5, 1.5)


def gloves(col, bare=(), lining=None, r=38.0, long=66.0):
    """bare: the hands ("r", "l") that show their skin."""
    def make(st, fine):
        c = tint(col, 40, 0.09, 4)
        for k, n in ((-1, "r"), (1, "l")):
            w = WRIST[k]
            st.vol("gloves_cuff_" + n, lambda P: cuff(P, k, r, long), tuple(w - [70, 70, 14]), tuple(w + [70, 70, 90]), 1.1, c, "leather", 1, 0.35)
            if lining:
                st.vol("gloves_lining_" + n, lambda P: cuff(P, k, r - 5, long + 13), tuple(w - [70, 70, 14]), tuple(w + [70, 70, 104]), 1.1, rgb(*lining), "leather", 1)
            f = fist if k < 0 else lambda P: posed_hand(P, w, HAND_R[k], HAND, k, pose="open")
            paint = c if n not in bare else (lambda v: _flesh(v, k))
            st.vol("hand_" + n, f, tuple(w - [75, 75, 140]), tuple(w + [75, 75, 34]), 0.9, paint, "toyskin" if n in bare else "leather", 2, 0.35)
    return make


def _flesh(v, k):
    from .stage import hand_colour
    return hand_colour(v, WRIST[k], HAND_R[k], HAND, rgb(*SKIN), k, "fist" if k < 0 else "open")


# ---- hats. Frame of the head: z = 0 on the eyes' line; the crown of the hair is at z = 243
EYES = V(0, 0, 834)


def on_hat(st, name, f, lo, hi, step, col, mat, smooth=1, ao=0.0):
    st.vol("hat_" + name, lambda P: f(P - EYES), tuple(V(*lo) + EYES), tuple(V(*hi) + EYES), step, (lambda v: col(v - EYES)) if callable(col) else rgb(*col), mat, smooth, ao)


def horn(st, name, pts, col, rings=0.0, mat="toyhair", tip=None):
    p = np.array(pts, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))]
    from scipy.spatial import cKDTree
    from ..kit import spline
    c = spline(p, 200)
    tree, t = cKDTree(c[:, :3]), np.linspace(0, s[-1], 200)

    def f(P):
        d, i = tree.query(P)
        return d - c[i, 3] + rings * bump((t[i] % 17) - 8.5, 1.6)

    def paint(v):
        i = tree.query(v)[1]
        k = np.repeat(rgb(*col)[None], len(v), 0) * (1 + 0.08 * noise(v, 24, 3) - 0.10 * bump((t[i] % 17) - 8.5, 2) * (rings > 0))[:, None]
        return mix(k, smooth01((t[i] / s[-1] - 0.45) / 0.5), rgb(*tip)) if tip else k
    on_hat(st, name, f, p[:, :3].min(0) - p[:, 3].max() - 4, p[:, :3].max(0) + p[:, 3].max() + 4, 1.2, paint, mat)


def tilted(P, c, a):
    """A hat's own frame: a degrees back."""
    return local(P, V(*c), rot(x=-a))


def cap(st, fine):
    """Panel 1: a soft yellow cap low on the neck, two ivory horns, a ruby in front."""
    A, C = 26, (0, 34, 66)

    def shape(P, less=0.0):
        q = tilted(P, C, A)
        d = ell(q, (0, 0, 42), (233 - less, 222 - less, 191 - less))
        return d, q

    def f(P):
        d, q = shape(P)
        i, _ = shape(P, 11)
        d = np.maximum(d, -i)
        d = np.maximum(d, 58 - q[:, 2] - 0.10 * q[:, 1])
        a = np.arctan2(q[:, 0], -q[:, 1])
        d = d + 1.6 * bump(np.sin(3 * a) * np.hypot(q[:, 0], q[:, 1]) / 3, 1.6) + 1.4 * bump(q[:, 2] - 74 - 0.10 * q[:, 1], 1.8)
        return d
    on_hat(st, "cloth", f, (-240, -210, 40), (240, 262, 300), 1.8 / fine, tint((244, 190, 66), 80, 0.05, 2), "leather", 2, 0.3)
    horn(st, "horn_r", [(-176, 18, 146, 42), (-214, 12, 168, 38), (-246, 6, 212, 29), (-256, 2, 262, 17), (-250, 0, 312, 4)], (232, 220, 194), 1.6)
    horn(st, "horn_l", [(176, 18, 146, 42), (214, 12, 168, 38), (246, 6, 212, 29), (256, 2, 262, 17), (250, 0, 312, 4)], (232, 220, 194), 1.6)
    s = lambda P: f(P)
    n = V(0, -0.50, 0.866)
    t = np.arange(420, 0, -0.8)
    p = V(0, 20, 60) + n * t[np.flatnonzero(evaluate(s, V(0, 20, 60) + np.outer(t, n)) < 0)[0]]
    R = frame(n)
    ruby = np.array([(-34, 10), (-18, 27), (0, 31), (18, 27), (34, 10), (0, -34)], float)
    plate = lambda g, h0, h1: lambda P: (lambda q: np.maximum(poly(q[:, 0], q[:, 1], ruby) + g + 0.35 * np.maximum(q[:, 2] - h1 * 0.4, 0), np.maximum(h0 - q[:, 2], q[:, 2] - h1)) * 0.85)(local(P, p, R))
    on_hat(st, "ruby_frame", plate(-7, -16, 7), p - 50, p + 50, 1.0, GOLD, "gold")
    on_hat(st, "ruby", plate(0, -2, 13), p - 46, p + 46, 0.9, lambda v: mix(np.repeat(rgb(196, 22, 28)[None], len(v), 0), smooth01(0.5 - line(local(v, p, R)[:, :2], [(-17, 12), (0, 17), (17, 12), (0, -12), (-17, 12)], 2.0)), rgb(250, 214, 190)), "toyeye")


def brimmed(name, C, A, R0, R1, crown, col, rim=9.0, up=0.0, lining=None, band_=None, weave=None, mat="cotton"):
    """A round hat worn far back, so that its brim makes a disc behind the head: R0 the head's hole, R1 the brim; crown: (radius, height)."""
    def f(P):
        q = tilted(P, C, A)
        rho = np.hypot(q[:, 0], q[:, 1])
        z = q[:, 2] - up * np.maximum(rho - R0, 0) ** 2 / (R1 - R0)
        e = np.stack([np.abs(rho - (R0 + R1) / 2) - (R1 - R0) / 2, np.abs(z) - rim], 1) + rim * 0.9
        d = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - rim * 0.9
        o = column(q, [(-6, 0, 0, R0 + 8, R0 + 8), (crown[1] * 0.75, 0, 0, crown[0], crown[0]), (crown[1] * 0.94, 0, 0, crown[0] * 0.93, crown[0] * 0.93), (crown[1], 0, 0, crown[0] * 0.84, crown[0] * 0.84)], 2.0)
        i = column(q, [(-30, 0, 0, R0, R0), (crown[1] * 0.75, 0, 0, crown[0] - 9, crown[0] - 9), (crown[1] - 9, 0, 0, crown[0] * 0.90 - 9, crown[0] * 0.90 - 9)], 2.0)
        return ssub(sun(d, o, 6), i, 3) + (weave(q, rho) if weave else 0)
    return f


def helm_green(st, fine):
    """Panel 2: a wide white brim, a green band and a rope against the hair, a red medallion at the ear, a golden horn of plenty like a spear."""
    C, A = (0, 92, 96), 52
    f = brimmed("helm", C, A, 222, 272, (206, 150), None, 13, 0.70)
    on_hat(st, "brim", f, (-290, -100, -160), (290, 350, 340), 2.0 / fine, tint((236, 230, 212), 70, 0.03, 2), "leather", 2, 0.25)
    ring_ = lambda r, t0, z0, flat: lambda P: (lambda q: np.hypot((np.hypot(q[:, 0], q[:, 1]) - r) / flat, q[:, 2] - z0) - t0)(tilted(P, C, A))
    on_hat(st, "band", ring_(224, 11, -14, 1.5), (-250, -90, -150), (250, 330, 310), 1.5, tint((28, 108, 70), 60, 0.06, 2), "leather", 1, 0.2)
    rope = lambda P: (lambda q: np.hypot(np.hypot(q[:, 0], q[:, 1]) - 206, q[:, 2] + 20) - 9.5 + 1.8 * np.sin(np.arctan2(q[:, 1], q[:, 0]) * 66 + np.arctan2(q[:, 2] + 22, np.hypot(q[:, 0], q[:, 1]) - 206)))(tilted(P, C, A))
    on_hat(st, "rope", rope, (-230, -100, -150), (230, 330, 300), 1.4, tint((206, 158, 92), 30, 0.10, 2), "cotton", 1)
    p, n = V(206, -22, 62), V(0.72, -0.69, 0.05) / np.linalg.norm((0.72, -0.69, 0.05))
    R = frame(n)
    on_hat(st, "medal", lambda P: disc(P, p, R, 25, 8, 4), p - 40, p + 40, 1.0, lambda v: mix(np.repeat(rgb(*GOLD)[None], len(v), 0), smooth01((19 - np.hypot(*local(v, p, R)[:, :2].T)) / 1.5), rgb(168, 38, 28)), "gold")
    a, b = V(-108, -96, 178), V(-300, -118, 322)                                       # the golden spear: a ribbed stem, a pointed head
    d = (b - a) / np.linalg.norm(b - a)
    R2, L = frame(d), np.linalg.norm(b - a)
    prof = np.array([(-8, 17), (0, 18), (40, 20), (90, 22), (128, 23), (132, 23), (138, 42), (146, 42), (190, 24), (L, 3), (L + 3, 1)], float)

    def spear(P):
        q = local(P, a, R2)
        h = np.clip(q[:, 2], prof[0, 0], prof[-1, 0])
        g = np.interp(h, prof[:, 0], prof[:, 1]) - 2.6 * bump((h % 21) - 10, 2.2) * (h < 130)
        return np.maximum(np.hypot(q[:, 0], q[:, 1]) - g, np.abs(q[:, 2] - h)) * 0.8
    on_hat(st, "spear", spear, np.minimum(a, b) - 50, np.maximum(a, b) + 50, 1.2, tint((232, 178, 60), 30, 0.08, 2), "gold")


def pith(st, fine):
    """Panel 3: a white pith helmet, its wide brim low behind the ears, two golden horns."""
    C, A = (0, 46, 92), 30

    def f(P):
        q = tilted(P, C, A)
        a = np.arctan2(q[:, 0], -q[:, 1])
        rho = np.hypot(q[:, 0], q[:, 1])
        dome = ell(q, (0, 0, 6), (244, 242, 183))
        inn = ell(q, (0, 0, 0), (233, 231, 174))
        d = np.maximum(dome, 6 - q[:, 2])
        far = 262 + 52 * np.exp(-((np.abs(a) - 1.85) / 0.62) ** 2) + 30 * smooth01((np.abs(a) - 2.2) / 0.6)
        z = q[:, 2] - 6 + 0.42 * np.maximum(rho - 232, 0)
        e = np.stack([np.abs(rho - (226 + far) / 2) - (far - 226) / 2, np.abs(z) - 8], 1) + 7
        d = sun(d, np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 7, 12)
        d = ssub(d, np.maximum(inn, -30 - q[:, 2]), 3)
        return d + 1.6 * bump(q[:, 0], 2) * (q[:, 2] > 60) + 1.4 * bump(q[:, 2] - 24, 2)
    on_hat(st, "shell", f, (-315, -205, -110), (315, 330, 300), 2.0 / fine, tint((238, 232, 218), 70, 0.03, 2), "leather", 2, 0.25)
    for k, n in ((-1, "r"), (1, "l")):
        horn(st, "horn_" + n, [(k * 160, -34, 182, 38), (k * 194, -44, 202, 36), (k * 218, -48, 238, 29), (k * 213, -48, 278, 18), (k * 184, -46, 312, 4)], (214, 156, 54), 1.8, "gold")


def boater(st, fine):
    """Panel 4: a straw hat pushed far back."""
    C, A = (0, 96, 104), 50
    weave = lambda q, rho: 0.9 * np.sin(rho * 1.15) * (np.abs(q[:, 2]) < 40) + 0.7 * np.sin(np.arctan2(q[:, 1], q[:, 0]) * 150)
    f = brimmed("boater", C, A, 218, 262, (204, 142), None, 13, 0.30, weave=weave)
    on_hat(st, "straw", f, (-280, -95, -155), (280, 345, 335), 1.7 / fine, tint((226, 184, 116), 18, 0.10, 2), "cotton", 1, 0.25)
    q = lambda P: tilted(P, C, A)
    on_hat(st, "ribbon", lambda P: np.maximum(np.abs(np.hypot(*q(P)[:, :2].T) - 214 + 0.09 * q(P)[:, 2]) - 6, np.abs(q(P)[:, 2] - 40) - 17), (-235, -60, -130), (235, 340, 320), 1.6, tint((110, 40, 34), 40, 0.08, 2), "cotton", 1)


TUFT = [(6, 34, 224, 16), (-10, 26, 256, 18), (-14, 16, 284, 14), (2, 8, 299, 3)]


def horns(st, fine):
    """Panel 5: two small horns that come out of the hair, and the drop of hair that stands on the crown."""
    on_hat(st, "tuft", lambda P: curve(P, TUFT, 20), (-44, -20, 196), (36, 62, 310), 1.0, (58, 36, 30), "toyhair")
    for k, n in ((-1, "r"), (1, "l")):
        horn(st, "horn_" + n, [(k * 112, 4, 186, 25), (k * 128, 0, 214, 22), (k * 140, -4, 240, 16), (k * 139, -6, 264, 9), (k * 126, -7, 284, 2.5)], (150, 92, 44), 0.8, tip=(74, 40, 22))


# ---- what the right hand holds. Own frame: the grip on the origin, z up along the handle; `along`: through the fist, `hang`: under the hand
def held(st, name, f, lo, hi, step, col, mat, hang=False, smooth=1, ao=0.0):
    R = HOLD["hang" if hang else "along"]
    lo, hi = V(*lo), V(*hi)
    c = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ R.T + GRIP
    st.vol("prop_" + name, lambda P: f(local(P, GRIP, R)), tuple(c.min(0) - 3), tuple(c.max(0) + 3), step, (lambda v: col(local(v, GRIP, R))) if callable(col) else rgb(*col), mat, smooth, ao)


def _along():
    z = ALONG / np.linalg.norm(ALONG)
    y = -HAND_R[-1][:, 2] * -1.0                                                     # its back towards the arm's back once the forearm is raised
    x = np.cross(y, z)
    return np.stack([x, np.cross(z, x), z], 1)


HOLD = dict(along=_along(), hang=np.eye(3))


def staff_flower(st, fine):
    """Panel 1: a dark staff, two arms that hold a red bud of folded petals."""
    held(st, "staff", lambda q: np.minimum(np.minimum(curve(q, [(0, 0, -250, 9), (0, 0, -120, 9), (0, 0, 60, 8.5), (0, 0, 172, 7.5)], 16), curve(q, [(0, -5, -252, 11.5), (0, -5, -196, 11.5)], 3)), curve(q, [(0, 0, -178, 3.5), (13, -4, -190, 3.5), (15, -4, -214, 3)], 8)), (-24, -24, -270), (24, 24, 184), 1.1, tint((48, 32, 28), 30, 0.10), "toyhair")
    U = [(-58, 0, 222, 2.5), (-56, 0, 196, 4.6), (-34, 0, 164, 5.4), (0, 0, 152, 6.2), (34, 0, 164, 5.4), (56, 0, 196, 4.6), (58, 0, 222, 2.5)]
    held(st, "fork", lambda q: curve(q, U, 40), (-70, -14, 140), (70, 14, 234), 1.0, rgb(38, 28, 26), "toyhair")

    def bud(q):
        d = None
        for i in range(5):
            a = i * 2 * np.pi / 5 + 0.3
            r = local(q, (15 * np.cos(a), 15 * np.sin(a), 176), rot(x=-13 * np.sin(a), y=13 * np.cos(a)) @ rot(z=np.degrees(a)))
            e = np.abs(ell(r, (0, 0, 58), (30, 40, 74))) - 2.6
            e = np.maximum(np.maximum(e, -r[:, 0] + 2), r[:, 2] - 116 - 9 * np.cos(r[:, 1] * 0.09) + 0.3 * np.abs(r[:, 1]))
            d = e if d is None else sun(d, e, 2.0)
        return sun(d, ell(q, (0, 0, 188), (24, 24, 26)), 6)
    held(st, "bud", bud, (-80, -80, 150), (80, 80, 322), 1.2, tint((190, 18, 26), 36, 0.14, 3), "toyhair", False, 2, 0.35)
    held(st, "tassel", lambda q: np.minimum(curve(q, [(9, -4, -16, 3.2), (15, -9, -70, 3.0), (16, -9, -150, 3.0), (16, -8, -176, 3)], 16), box(q, (16, -8, -182), (6, 5, 12), 2)), (0, -22, -200), (30, 8, -8), 0.9, rgb(84, 44, 32), "leather")


def lantern(st, fine):
    """Panel 2: a red lantern on a bent stem, and a feather duster on its hook, both under the hand."""
    stem = [(0, 0, 4, 9), (-28, 0, 2, 10.5), (-74, 0, -16, 10.5), (-112, 0, -58, 10.5), (-126, 0, -112, 10.5)]
    held(st, "stem", lambda q: curve(q, stem, 30), (-150, -16, -130), (16, 16, 22), 1.1, tint((140, 28, 26), 30, 0.08), "toyhair", True)
    c = -126
    body = lambda q: column(q - V(c, 0, 0), [(-322, 0, 0, 40, 40), (-314, 0, 0, 43, 43), (-303, 0, 0, 34, 34), (-292, 0, 0, 40, 40), (-262, 0, 0, 58, 58), (-228, 0, 0, 64, 64), (-196, 0, 0, 60, 60), (-168, 0, 0, 44, 44), (-160, 0, 0, 36, 36)], 2.0)
    held(st, "lantern", lambda q: body(q) + 1.8 * bump(np.sin(4 * np.arctan2(q[:, 1], q[:, 0] - c)) * 16, 2.2) * (q[:, 2] > -290), (c - 72, -72, -328), (c + 72, 72, -154), 1.3, tint((132, 24, 26), 40, 0.10), "toyhair", True)
    held(st, "lid", lambda q: column(q - V(c, 0, 0), [(-172, 0, 0, 50, 50), (-164, 0, 0, 52, 52), (-150, 0, 0, 34, 34), (-146, 0, 0, 24, 24), (-112, 0, 0, 23, 23), (-104, 0, 0, 25, 25)], 2.0), (c - 58, -58, -178), (c + 58, 58, -98), 1.1, tint((40, 24, 24), 30, 0.08), "toyhair", True)
    lamp = np.array([(0, 26), (17, 0), (0, -26), (-17, 0)], float) + [c, -232]
    held(st, "glass", lambda q: np.maximum(np.maximum(poly(q[:, 0], q[:, 2], lamp), body(q) - 4), -body(q) - 4) if True else 0, (c - 24, -74, -262), (c + 24, 0, -202), 0.9, lambda q: mix(np.repeat(rgb(255, 170, 70)[None], len(q), 0), smooth01((poly(q[:, 0], q[:, 2], lamp) + 5) / 1.5), rgb(60, 24, 20)), "toyeye", True)

    def duster(q):
        p = q - V(6, 0, -44)
        d = curve(q, [(0, 0, 0, 5), (3, 0, -40, 5), (6, 0, -66, 9)], 8)
        a, rho = np.arctan2(p[:, 1], p[:, 0]), np.hypot(p[:, 0], p[:, 1])
        for i, (n, z0, r1, r2) in enumerate(((11, -30, 22, 56), (13, -52, 24, 60), (9, -76, 18, 44))):
            for j in range(n):
                t = 2 * np.pi * (j + 0.5 * i) / n
                u = V(np.cos(t), np.sin(t), 0)
                w = 1 + 0.16 * np.sin(j * 2.3 + i)
                d = sun(d, curve(p, [(*(u[:2] * r1 * 0.5), z0 + 16, 7), (*(u[:2] * r1 * 1.25), z0 - 14, 13), (*(u[:2] * r2 * 0.92), z0 - 62 * w, 12), (*(u[:2] * r2), z0 - 104 * w, 2)], 9), 1.8)
        return d
    held(st, "duster", duster, (-66, -72, -272), (80, 72, 12), 1.7, tint((92, 58, 40), 20, 0.20, 5), "toyhair", True, 1, 0.45)


def harp(st, fine):
    """Panel 3: a crescent of dark horn strung like a harp."""
    a = np.radians(np.linspace(38, 262, 13))
    R, c = 104, V(-10, 0, -74)
    arc = np.c_[c[0] + R * np.cos(a), 0 * a, c[2] + R * np.sin(a), 6 + 7.5 * np.sin(np.linspace(0, np.pi, 13))]
    shift = -arc[1, :3] * [1, 1, 1] + V(0, 0, 0)
    arc[:, :3] += shift
    c = c + shift
    hook = [tuple(arc[0]), (arc[0, 0] + 14, 0, arc[0, 2] - 22, 8), (arc[0, 0] + 2, 0, arc[0, 2] - 44, 10), (arc[0, 0] - 20, 0, arc[0, 2] - 40, 6)]
    held(st, "bow", lambda q: np.minimum(curve(q * [1, 1, 1], arc, 60), curve(q, hook, 16)), (arc[:, 0].min() - 18, -18, arc[:, 2].min() - 18), (arc[:, 0].max() + 34, 18, arc[:, 2].max() + 18), 1.1, tint((44, 28, 26), 30, 0.12), "toyhair", True)
    hub = V(arc[0, 0] - 14, 0, arc[0, 2] - 44)
    b = np.radians(np.linspace(80, 256, 15))
    ends = np.c_[c[0] + (R - 4) * np.cos(b), 0 * b, c[2] + (R - 4) * np.sin(b)]
    web = [np.array([hub + (e - hub) * t for e in ends]) for t in (0.45, 0.72)]
    held(st, "strings", lambda q: np.min([curve(q, [(*hub, 1.5), (*e, 1.5)], 2) for e in ends] + [curve(q, np.c_[w, np.full(len(w), 1.2)], 30) for w in web], 0), (ends[:, 0].min() - 5, -5, min(ends[:, 2].min(), hub[2]) - 5), (max(ends[:, 0].max(), hub[0]) + 6, 5, ends[:, 2].max() + 5), 0.8, rgb(214, 204, 186), "cotton", True, 0)


def lamp(st, fine):
    """Panel 4: a bronze lamp shaped like a hive, a little wing on its side."""
    R = rot(y=22)
    prof = [(-206, 0, 0, 20, 20), (-200, 0, 0, 29, 29), (-188, 0, 0, 30, 30), (-184, 0, 0, 24, 24), (-170, 0, 0, 25, 25), (-166, 0, 0, 38, 38), (-150, 0, 0, 44, 44), (-120, 0, 0, 52, 52), (-92, 0, 0, 52, 52), (-62, 0, 0, 40, 40), (-40, 0, 0, 24, 24), (-34, 0, 0, 24, 24), (-28, 0, 0, 16, 16), (-16, 0, 0, 14, 14)]
    ribs = lambda z: 2.6 * sum(bump(z + a, 2.4) for a in (158, 144, 130, 116)) - 3.0 * (bump(z + 104, 3) + bump(z + 168, 3))
    held(st, "lamp", lambda q: column(q @ R, prof, 2.0) + ribs((q @ R)[:, 2]), (-70, -62, -214), (110, 62, 6), 1.2, tint((120, 78, 42), 24, 0.18, 3), "bronze", True, 1, 0.5)
    held(st, "lamp_ring", lambda q: np.minimum(curve(q, [(0, 0, 0, 5), (3, 0, -12, 5), (8, 0, -22, 8)], 6), curve(q @ R, [(-52, 0, -150, 6), (-66, 0, -150, 7), (-62, 0, -164, 4)], 6)), (-90, -16, -196), (26, 16, 10), 1.0, rgb(96, 62, 34), "bronze", True)
    wing = np.array([(4, -26), (44, -46), (80, -62), (78, -92), (66, -104), (50, -100), (30, -84), (2, -70)], float)
    held(st, "lamp_wing", lambda q: np.maximum(poly((q @ R)[:, 0] - 14, (q @ R)[:, 2] - 8, wing), np.abs(q[:, 1] - 4 * np.sin(q[:, 2] * 0.07)) - 4), (0, -14, -150), (120, 14, 0), 1.0, rgb(44, 34, 30), "leather", True, 2)


def staff_fan(st, fine):
    """Panel 5: a wavy staff, a wheel of dark spokes, pleated leaves round its upper half."""
    held(st, "staff", lambda q: curve(q, [(-30, 0, -392, 6), (-44, 0, -366, 9), (-30, 0, -320, 10), (0, 0, -250, 10), (8, 0, -160, 10), (0, 0, -60, 10), (0, 0, 0, 9.4), (0, 0, 40, 9.4), (-14, 0, 96, 9), (-26, 0, 120, 8)], 60), (-62, -16, -406), (24, 16, 130), 1.2, tint((62, 36, 32), 30, 0.10), "toyhair")
    c, r = V(-70, 0, 186), 82

    def wheel(q):
        p = q - c
        rho, a = np.hypot(p[:, 0], p[:, 2]), np.arctan2(p[:, 2], p[:, 0])
        rim = np.hypot(rho - r, p[:, 1]) - 7
        d = np.maximum(rho - r, np.abs(p[:, 1] - 3) - 3.0)
        s = np.abs(np.sin(a * 6)) * np.maximum(rho, 8) / 6
        d = np.minimum(d, np.maximum(np.hypot(s, p[:, 1] + 1) - 2.6, rho - r))
        return np.minimum(np.minimum(d, rim), ell(p, (0, -2, 0), (16, 11, 16)))
    spokes = lambda q: np.abs(np.sin(np.arctan2(q[:, 2] - c[2], q[:, 0] - c[0]) * 6)) * np.hypot(q[:, 0] - c[0], q[:, 2] - c[2]) / 6
    held(st, "wheel", wheel, c - [94, 16, 94], c + [94, 16, 94], 1.1, lambda q: mix(mix(np.repeat(rgb(84, 26, 26)[None], len(q), 0), smooth01((3.4 - spokes(q)) / 1.2), rgb(156, 92, 66)), smooth01((np.hypot(q[:, 0] - c[0], q[:, 2] - c[2]) - 76) / 2), rgb(48, 26, 24)), "toyhair")

    def leaves(q):
        p = q - c
        rho, a = np.hypot(p[:, 0], p[:, 2]), np.degrees(np.arctan2(p[:, 2], p[:, 0]))
        a = np.where(a < -90, a + 360, a)
        n = 8
        t = (a - 28) / (190 - 28) * n
        i = np.clip(np.floor(t), 0, n - 1)
        u = t - i - 0.5
        half = np.radians((190 - 28) / n) * rho
        ribs = 2.0 * np.sin(u * 2 * np.pi * 2.5)
        e = np.stack([np.abs(u) * half - half * 0.46 + 1.0, np.abs(rho - 102) - 30 + 3 * np.cos(i * 2.1), np.abs(p[:, 1] - 2 - ribs - 3 * (i % 2)) - 2.6], 1)
        return e.max(1) * 0.8
    held(st, "leaves", leaves, c + [-140, -14, -50], c + [140, 16, 140], 1.0, tint((246, 218, 150), 20, 0.08, 2), "cotton", False, 1, 0.3)


BROWN = (98, 50, 36)
ITEMS = {"hat_1": cap, "hat_2": helm_green, "hat_3": pith, "hat_4": boater, "hat_5": horns, "top_1": tunic, "top_2": shirt, "top_3": jacket_short, "top_4": jacket_long, "top_5": dress,
         "bottom_1": trousers((128, 24, 26)), "bottom_2": trousers((92, 84, 52)), "bottom_3": trousers((22, 92, 68)), "bottom_4": trousers((122, 42, 42)), "bottom_5": bare_legs,
         **{"shoes_%d" % k: b for k, b in BOOTS.items()}, "gloves_1": gloves(BROWN, ("r",), (236, 178, 66)), "gloves_2": gloves((92, 44, 34)), "gloves_3": gloves((108, 52, 36), long=48), "gloves_4": gloves((112, 46, 36), r=43, long=46),
         "gloves_5": gloves((118, 54, 40), ("r",)), "prop_1": staff_flower, "prop_2": lantern, "prop_3": harp, "prop_4": lamp, "prop_5": staff_fan}
SLOTS = ("top", "bottom", "shoes", "gloves", "hat", "prop")
OUTFITS = {0: (), **{k: tuple("%s_%d" % (s, k) for s in SLOTS) for k in range(1, 6)}}

__all__ = ["ITEMS", "OUTFITS", "SLOTS", "finger_joints", "functools", "hand", "lathe", "pchip"]
