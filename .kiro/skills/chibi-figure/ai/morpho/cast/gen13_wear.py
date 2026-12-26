"""Generation 13: what Vavahady wears. Same rules as `gen12_wear`: closed parts of their own, named `<slot>_<piece>`. x is read on the drawing from its middle (536), z from the soles.
The ten rings are ten parts (`gloves_ring_r0` to `_l4`): each has its joint in the skeleton, so that they leave his arms and line up into a doorway."""
import numpy as np

from .. import hand
from ..kit import V, bump, curve, ell, noise, smooth01, ssub, sun
from .gen12_wear import ARM, HAND, HAND_R, WRIST, around, band, boot, button, closed, coat, first, laid, pocket, shell_opening, tint, trousers
from .stage import box, column, hand_colour, mix, posed_hand, rgb
from .toy import poly

SAND, TRIM, INK, SASH, BRONZE, LINEN, SKIN = (198, 164, 120), (84, 48, 122), (32, 40, 52), (134, 54, 56), (214, 152, 58), (226, 220, 212), (206, 164, 132)
EDGE = [(-108, 60), (-101, 118), (-90, 240), (-79, 340), (-70, 430), (-62, 510), (-52, 580), (-44, 622), (-44, 720), (44, 720), (44, 622), (52, 580), (62, 510), (70, 430), (79, 340), (90, 240), (101, 118), (108, 60)]
COAT = [(100, 0, 6, 213, 152), (160, 0, 6, 193, 142), (215, 0, 5, 174, 131), (275, 0, 4, 156, 121), (340, 0, 3, 142, 112), (405, 0, 3, 132, 104), (466, 0, 4, 125, 98), (520, 0, 4, 122, 94), (570, 0, 5, 118, 88), (605, 0, 6, 106, 78),
        (628, 0, 7, 85, 64), (646, 0, 8, 62, 54), (656, 0, 9, 55, 50)]
TUNIC = [(268, 0, 2, 124, 92), (300, 0, 2, 119, 89), (360, 0, 3, 110, 85), (433, 0, 3, 100, 79), (520, 0, 4, 101, 77), (580, 0, 5, 101, 73), (612, 0, 6, 88, 63), (636, 0, 8, 64, 53), (652, 0, 9, 51, 47)]
SKIRT = [(184, 0, 1, 131, 98), (230, 0, 1, 124, 94), (300, 0, 2, 108, 85), (330, 0, 2, 102, 82)]
SLEEVE = [(92, 3, 592, 45), (134, 0, 556, 47), (156, -2, 524, 51), (170, -3, 496, 57)]


def _hollow(rows, thick, top):
    """A body open at its bottom: cloth, not a block."""
    return lambda P: ssub(column(P, rows, 2.3), np.maximum(column(P, [(z - 1, cx, cy, a - thick, b - thick) for z, cx, cy, a, b in rows], 2.3), P[:, 2] - top), 1.5)


def long_coat(st, fine):
    """A worn driving coat, open, sleeves cut at the elbow; its lining shows as a violet edge."""
    b = closed(COAT)
    f = shell_opening(coat(COAT, SLEEVE, 2.5, 50, seed=21), COAT, EDGE, 8.5)
    ends = {k: (V(*SLEEVE[-1][:3]) * [k, 1, 1], (V(*SLEEVE[-1][:3]) - V(*SLEEVE[-2][:3])) * [k, 1, 1]) for k in (-1, 1)}
    seam = lambda P: f(P) + 1.4 * bump(P[:, 0], 1.6) * (P[:, 1] > 0) * (P[:, 2] < 600)
    inside = lambda v, c: mix(c, smooth01((-b(v) - 5.5) / 1.5) * (v[:, 2] < 440) * (np.abs(v[:, 0]) < 230), rgb(*TRIM))
    st.vol("top_cloth", seam, (-245, -165, 92), (245, 170, 665), 1.7 / fine, tint(SAND, 50, 0.07, 3, inside), "cotton", 2, 0.45)

    def trim(P):                                                                      # a ribbon sewn over the edge: a part of its own, so that its border stays a line
        near = np.minimum(np.where(P[:, 1] < 20, poly(P[:, 0], P[:, 2], EDGE), 99) - 9.5, P[:, 2] - 112)
        for p, n in ends.values():
            near = np.minimum(near, np.maximum(-((P - p) @ (n / np.linalg.norm(n))) - 9, np.linalg.norm(P - p, axis=1) - 78))
        return np.maximum(f(P) - 1.5, near)
    st.vol("top_trim", trim, (-248, -168, 88), (248, 174, 668), 1.3 / fine, tint(TRIM, 50, 0.05, 3), "cotton", 1, 0.2)
    def collar(P):                                                                    # stands behind the neck, its two points turned out
        q = P - V(0, 9, 0)
        rho, az = np.hypot(q[:, 0], q[:, 1]), np.degrees(np.arctan2(np.abs(q[:, 0]), -q[:, 1]))
        z = P[:, 2] - 626
        k = 0.42 + 0.78 * smooth01((150 - az) / 70)
        d = np.stack([np.abs(rho - 56 - k * z) - 4.2, np.abs(z - 31) - 31 + 8 * smooth01((az - 100) / 60)], 1) + 3
        d = np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - 3
        return np.maximum(d, np.where(P[:, 1] < 10, (42 + 1.36 * np.maximum(z, -4) - np.abs(P[:, 0])) * 0.6, -99))
    st.vol("top_collar", collar, (-140, -110, 612), (140, 120, 700), 1.2, tint(SAND, 50, 0.05, 3), "cotton", 2, 0.35)
    for i, z in enumerate((560, 500, 440)):                                           # horn buttons on his left, two pockets
        button(st, "top_button_%d" % i, b, 70 + 0.10 * (560 - z), z, 7.5, 4, (58, 40, 34), "leather", dome=5)
    for k, n in ((-1, "r"), (1, "l")):
        pocket(st, "top_pocket_" + n, b, (k * 118, 338), (24, 30), SAND, tilt=6 * k)


def tunic(st, fine):
    """A fighter's tunic closed on the side, a bronze edge, a skirt of the lining's colour under it."""
    b = closed(TUNIC)
    vee = [(-32, 700), (0, 592), (32, 700)]
    fold = [(150, 700), (40, 650), (22, 590), (-10, 520), (-66, 448), (-170, 440), (-170, 200), (150, 200)]
    f = _hollow(TUNIC, 7, 420)
    slit = lambda P: np.maximum(np.abs(P[:, 0] - 16) - 1.8, P[:, 2] - 400)

    def cloth(P):
        d = f(P) - 2.2 * smooth01((-poly(P[:, 0], P[:, 2], fold)) / 3) * (P[:, 1] < 0) * (P[:, 2] > 300)
        d = d + 2.0 * bump(slit(P), 2) * (P[:, 1] < 0)
        return ssub(d, np.maximum(poly(P[:, 0], P[:, 2], vee), P[:, 1] - 8), 2)
    st.vol("top_under", cloth, (-140, -110, 262), (140, 110, 668), 1.4 / fine, tint(INK, 60, 0.10, 5), "cotton", 2, 0.4)
    d, bx = band([(38, 648), (22, 590), (-10, 520), (-66, 448)], 3.6)
    laid(st, "top_piping", b, d, bx, 5.6, BRONZE, "gold", step=0.8)

    def neck(P):                                                                      # a low standing collar, open in front
        q = P - V(0, 10, 0)
        rho, z = np.hypot(q[:, 0], q[:, 1]), P[:, 2]
        e = np.stack([np.abs(rho - 47 - 0.05 * (z - 640)) - 4, np.abs(z - 664) - 24], 1) + 3
        d = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3
        return np.maximum(d, np.where(P[:, 1] < 0, (6 + 0.62 * np.maximum(z - 636, 0) - np.abs(P[:, 0])) * 0.8, -99))
    st.vol("top_neck", neck, (-60, -48, 634), (60, 70, 694), 1.0, tint(INK, 60, 0.08, 5), "cotton", 2, 0.3)
    g = _hollow(SKIRT, 6, 310)
    pleat = lambda P: 1.0 * np.sin(np.arctan2(P[:, 0], -P[:, 1]) * 15) + 3.0 * bump(np.abs(P[:, 0]) - 15, 2.5) * (P[:, 1] < 0)
    st.vol("bottom_skirt", lambda P: g(P) + pleat(P), (-140, -110, 178), (140, 110, 336), 1.4, tint(TRIM, 50, 0.09, 6), "cotton", 2, 0.5)


def sash(st, fine):
    b = closed(TUNIC)
    wrap = lambda P: b(P) + 1.8 * (bump(P[:, 2] - 441 - 0.05 * P[:, 0], 2.2) + bump(P[:, 2] - 425 + 0.06 * P[:, 0], 2.2))
    around(st, "top_belt", wrap, 433, 25, 9, tint(SASH, 40, 0.10, 2), "cotton", inn=2)
    k = first(b, -30, 424) + V(0, -11, 0)
    st.vol("top_knot", lambda P: sun(box(P, k, (20, 11, 17), 8), ell(P, k + V(0, -5, 0), (15, 10, 13)), 4) + 1.5 * bump(P[:, 0] - k[0] + 0.4 * (P[:, 2] - k[2]), 2), tuple(k - 32), tuple(k + 32), 0.9, tint(SASH, 30, 0.10, 3), "cotton", 1, 0.4)
    out = lambda P: b(P)
    for n, pts, w, h in (("a", [(-44, 414), (-52, 340), (-56, 286), (-57, 244)], 18, 9.0), ("b", [(-14, 414), (-12, 350), (-11, 312), (-11, 280)], 18, 7.0)):
        p = np.array(pts, float)
        mid = lambda z, p=p: np.interp(z, p[::-1, 1], p[::-1, 0])
        q = lambda P, p=p, w=w, mid=mid: np.maximum(np.abs(P[:, 0] - mid(P[:, 2])) - w, np.abs(P[:, 2] - (p[0, 1] + p[-1, 1]) / 2) - (p[0, 1] - p[-1, 1]) / 2)
        rib = lambda P, w=w, mid=mid: out(P) + 1.4 * bump(np.abs(P[:, 0] - mid(P[:, 2])) - 0.45 * w, 1.6)
        laid(st, "top_tail_" + n, rib, q, ((p[:, 0].min() - w, p[-1, 1]), (p[:, 0].max() + w, p[0, 1])), h, tint(SASH, 30, 0.10, 4), "cotton", 3, step=1.0, smooth=2)


def key(st, fine):
    """The key of his grandfather's house, whose door is gone."""
    b = closed(TUNIC)
    s = lambda x, z, o=5: first(b, x, z) + V(0, -o, 0)
    for n, pts in (("a", [(-43, 640), (-30, 606), (-16, 580), (0, 556)]), ("b", [(43, 640), (30, 606), (16, 580), (0, 556)])):
        c = np.array([(*s(x, z, 7.5), 1.9) for x, z in pts])
        st.vol("top_chain_" + n, lambda P: curve(P, c, 30) + 0.5 * np.sin(P[:, 2] * 1.6), tuple(c[:, :3].min(0) - 5), tuple(c[:, :3].max(0) + 5), 0.7, rgb(*BRONZE), "gold", 1)
    m = s(0, 526, 14)
    q = lambda P: P - m

    def f(P):
        p = q(P)
        rho = np.hypot(p[:, 0], p[:, 2])
        d = np.hypot(rho - 15.5, p[:, 1]) - 4.8
        d = np.minimum(d, np.hypot(np.hypot(p[:, 0], p[:, 2] - 24) - 5, p[:, 1]) - 1.8)
        d = np.minimum(d, curve(p, [(0, 0, -19, 4.2), (0, 0, -66, 4.2)], 4))
        for x0, x1, z in ((-9, 9, -30), (0, 17, -52), (0, 15, -63)):
            d = np.minimum(d, box(p, ((x0 + x1) / 2, 0, z), ((x1 - x0) / 2, 3, 3), 1.2))
        return d
    st.vol("top_key", f, tuple(m - [26, 9, 74]), tuple(m + [26, 9, 36]), 0.7, tint(BRONZE, 14, 0.10, 2), "gold", 1, 0.3)
    st.vol("top_gem", lambda P: ell(q(P), (0, 1, 0), (11.6, 5, 11.6)), tuple(m - 15), tuple(m + 15), 0.7, rgb(70, 38, 104), "lacquer", 1)


def legs(st, fine):
    """Linen trousers gathered in three rolls over low boots."""
    trousers(LINEN)(st, fine)

    def rolls(P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = column(Q, [(112, 81, 3, 29, 29), (132, 81, 3, 34, 34), (184, 80, 3, 42, 42)], 2.0)
        for z, r in ((126, 49), (148, 50), (170, 51)):
            e = np.hypot(np.hypot(Q[:, 0] - 80, (Q[:, 1] - 3) * 1.02) - r + 11, (P[:, 2] - z) * 1.05) - 12.5 - 0.8 * noise(P, 30, 3)
            d = sun(d, e, 3)
        return d
    st.vol("bottom_rolls", rolls, (-150, -62, 96), (150, 68, 194), 1.2, tint(LINEN, 40, 0.06, 2), "cotton", 2, 0.5)


def bare(st, fine):
    """Forearms, linen under the sleeve, both hands open."""
    for k, n in ((-1, "r"), (1, "l")):
        a = ARM[k]
        st.vol("top_arm_" + n, lambda P: curve(P, a, 24), tuple(a[:, :3].min(0) - 40), tuple(a[:, :3].max(0) + 40), 1.4, tint(SKIN, 50, 0.02), "toyskin", 1)
        s = np.array([(k * 150, -1, 528, 41), (k * 166, -3, 498, 43), (k * 175, -5, 474, 42), (k * 180, -6, 462, 37)], float)
        st.vol("top_puff_" + n, lambda P: curve(P, s, 16) + 1.8 * bump(np.sin((P[:, 2] * 1.0 + k * P[:, 0] * 0.4) * 0.22) * 8, 3), tuple(s[:, :3].min(0) - 50), tuple(s[:, :3].max(0) + 50), 1.2, tint(LINEN, 40, 0.05, 2), "cotton", 2, 0.45)
        w = WRIST[k]
        st.vol("hand_" + n, lambda P: posed_hand(P, w, HAND_R[k], HAND, k, pose="open"), tuple(w - [75, 75, 140]), tuple(w + [75, 75, 34]), 0.9, lambda v: hand_colour(v, w, HAND_R[k], HAND, rgb(*SKIN), k, "open"), "toyskin", 2, 0.3)


RINGS = {k: [(0.10 + 0.19 * i, 36.5 - 1.1 * i) for i in range(5)] for k in (-1, 1)}      # how far down the forearm, radius


def ring_at(k, i):
    """Middle, axle and radius of a ring: strung on the forearm between the linen and the wrist."""
    a, b = V(k * 184, -7, 453), V(k * 203, -13, 393)
    t, r = RINGS[k][i]
    n = (b - a) / np.linalg.norm(b - a)
    return a + (b - a) * (t / 0.86), n, r


def rings(st, fine):
    for k, s in ((-1, "r"), (1, "l")):
        for i in range(5):
            c, n, r = ring_at(k, i)

            def f(P):
                q = P - c
                h = q @ n
                rho = np.linalg.norm(q - np.outer(h, n), axis=1)
                d = np.linalg.norm(np.maximum(np.c_[np.abs(rho - r + 1.5) - 4.6, np.abs(h) - 5.4] + 3.4, 0), axis=1) - 3.4 + np.minimum(np.maximum(np.abs(rho - r + 1.5) - 4.6, np.abs(h) - 5.4) + 3.4, 0)
                return d + 1.0 * bump(h, 1.4) * (rho > r - 1)                          # a groove round each
            st.vol("gloves_ring_%s%d" % (s, i), f, tuple(c - r - 9), tuple(c + r + 9), 0.8 / fine, tint(BRONZE, 18, 0.10, 3 + i), "gold", 1, 0.3)


ITEMS = dict(coat=long_coat, tunic=tunic, sash=sash, key=key, legs=legs, shoes=boot(128, (96, 58, 44), (104, 64, 48), shaft=((44, 43, 45), (45, 44, 46)), laces=False), arms=bare, rings=rings)

__all__ = ["ITEMS", "hand", "ring_at"]
