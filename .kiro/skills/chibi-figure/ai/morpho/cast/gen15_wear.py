"""What Landy wears (generation 15). Same rules as `gen12_wear`: closed parts of their own, named `<slot>_<piece>`. x from the middle of the figure (536), z from the soles.
Read on the drawing; rows of the skirt and the bodice after its outline, depth 0.82 of the width after TripoSR. The bodice is a plain crossed one, closed to the neck."""
import numpy as np

from .. import hand
from ..kit import V, bump, curve, ell, grid_faces, noise, smooth01, ssub, sun
from .gen12_wear import ALONG, ARM, GRIP, HAND, HAND_R, WRIST, around, band, closed, first, laid, tint
from .stage import box, column, disc, frame, hand_colour, local, mix, posed_hand, rgb, ring, rot
from .toy import poly

BLACK, CRIMSON, GOLD, ROSE, IVORY, SILK, PEARL = (38, 33, 42), (158, 32, 82), (240, 196, 122), (214, 92, 134), (238, 226, 226), (238, 208, 214), (244, 238, 236)
SKIN = (242, 214, 200)
TRUNK = [(440, 0, 3, 90, 71), (480, 0, 3, 91, 72), (530, 0, 4, 96, 75), (572, 0, 5, 98, 73), (606, 0, 6, 86, 62), (632, 0, 8, 58, 48), (658, 0, 11, 38, 39), (690, 0, 12, 36, 38)]
BODICE = [(452, 0, 3, 95, 76), (480, 0, 3, 95, 77), (530, 0, 4, 100, 80), (572, 0, 5, 102, 78), (606, 0, 6, 91, 68), (632, 0, 8, 63, 54), (662, 0, 10, 46, 47)]
SKIRT = [(96, 0, 2, 176, 143), (150, 0, 2, 166, 135), (220, 0, 2, 150, 122), (300, 0, 2, 130, 106), (380, 0, 3, 112, 91), (440, 0, 3, 100, 81), (470, 0, 3, 97, 78)]
SLEEVE = np.array([(118, 0, 580, 37), (142, -1, 540, 41), (164, -4, 480, 47), (182, -9, 420, 54), (196, -14, 360, 62), (203, -17, 326, 66)], float)


def skin(st, fine):
    """Neck, shoulders and arms down to the hands."""
    st.vol("top_skin", lambda P: column(P, TRUNK, 2.25), (-104, -80, 500), (104, 90, 692), 1.6, tint(SKIN, 60, 0.012), "toyskin", 2)
    for k, n in ((-1, "r"), (1, "l")):
        a = ARM[k] - [0, 0, 0, 2]
        st.vol("top_arm_" + n, lambda P: curve(P, a, 24), tuple(a[:, :3].min(0) - 40), tuple(a[:, :3].max(0) + 40), 1.4, tint(SKIN, 50, 0.012), "toyskin", 1)


SHAPE = [(-112, 440), (-112, 566), (-88, 590), (-58, 622), (-52, 676), (52, 676), (58, 622), (88, 590), (112, 566), (112, 440)]
OPEN = [(-34, 700), (-30, 650), (-2, 596), (30, 650), (34, 700)]


def bodice(st, fine):
    """Black silk crossed left over right, an ivory band along the crossing, a crimson line under it."""
    b = closed(BODICE)
    seam = lambda P: 1.5 * bump(np.abs(P[:, 0]) - 52 - 0.10 * (P[:, 2] - 480), 1.5) * (P[:, 2] < 590)

    def f(P):
        d = np.maximum(b(P), poly(P[:, 0], P[:, 2], SHAPE) * 0.9)
        d = np.maximum(d, -np.maximum(column(P, [(z, x, y, a - 9, c - 9) for z, x, y, a, c in BODICE], 2.3), -(P[:, 2] - 500)))
        return ssub(d + seam(P), np.maximum(poly(P[:, 0], P[:, 2], OPEN), P[:, 1] - 6), 2)
    st.vol("top_cloth", f, (-112, -92, 444), (112, 96, 680), 1.3 / fine, tint(BLACK, 50, 0.14, 5), "cotton", 2, 0.25)
    for i, (n, pts, w, h, c) in enumerate((("in", [(-46, 670), (-36, 640), (-14, 604), (14, 570), (40, 540)], 13, 4.5, IVORY), ("out", [(46, 670), (36, 640), (12, 604), (-20, 562), (-46, 530)], 14, 8.0, IVORY))):
        d, bx = band(pts, w)
        laid(st, "top_band_" + n, b, d, bx, h, tint(c, 40, 0.03, i), "cotton", 4, step=1.0, smooth=2, deep=5)
        d, bx = band([(x - (11 if n == "out" else -11), z - 3) for x, z in pts], 3)
        laid(st, "top_line_" + n, b, d, bx, h + 2.2, CRIMSON, "cotton", 2.5, step=0.9, deep=5)

    def nape(P):                                                                      # the band goes on behind the neck
        q = P - V(0, 10, 0)
        rho = np.hypot(q[:, 0], q[:, 1])
        e = np.stack([np.abs(rho - 48 + 0.1 * (P[:, 2] - 660)) - 5, np.abs(P[:, 2] - 664 + 0.05 * q[:, 1]) - 15], 1) + 3
        return np.maximum(np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3, -(P[:, 1] + 24))
    st.vol("top_nape", nape, (-62, -34, 640), (62, 72, 690), 1.1, tint(IVORY, 40, 0.03), "cotton", 2)
    flower(st, "top_flower_0", b, 66, 548, 15)
    flower(st, "top_flower_1", b, -70, 566, 11, 5, 0.5)


def flower(st, name, field, x, z, r, petals=5, turn=0.3, col=GOLD, mat="gold", heart=None, high=5.0):
    """An embroidered blossom: petals, a groove between them, a heart."""
    def d2(P):
        u, w = P[:, 0] - x, P[:, 2] - z
        a = np.arctan2(w, u) + turn
        return np.hypot(u, w) - r * (0.72 + 0.28 * np.abs(np.cos(a * petals / 2)) ** 0.7)
    laid(st, name, field, d2, ((x - r, z - r), (x + r, z + r)), high, col, mat, r * 0.45, step=0.8)
    laid(st, name + "_h", field, lambda P: np.hypot(P[:, 0] - x, P[:, 2] - z) - r * 0.26, ((x - r / 3, z - r / 3), (x + r / 3, z + r / 3)), high + 3, heart or (150, 92, 44), mat, r * 0.26, step=0.7)


def belt(st, fine):
    """A black obi with a gold edge, the crimson sash tied over it, its two tails."""
    b = closed(BODICE)
    around(st, "top_obi", b, 508, 26, 13, tint(BLACK, 40, 0.10, 2), "cotton", inn=2)
    around(st, "top_gold", b, 480, 5.5, 14.5, GOLD, "gold", inn=2, round_=2)
    flower(st, "top_flower_2", lambda P: b(P) - 13, -50, 511, 15, turn=0.9)
    flower(st, "top_flower_3", lambda P: b(P) - 13, 38, 507, 14, turn=0.1)
    d, bx = band([(26, 506), (8, 500), (-10, 503)], 2.6)
    laid(st, "top_twig", lambda P: b(P) - 13, d, bx, 3, GOLD, "gold", 2.6, step=0.7)
    s = closed(SKIRT)
    wrap = lambda P: np.minimum(b(P), s(P)) + 1.8 * (bump(P[:, 2] - 458 - 0.06 * P[:, 0], 2.2) + bump(P[:, 2] - 444 + 0.05 * P[:, 0], 2.2))
    around(st, "top_sash", wrap, 451, 23, 15, tint(CRIMSON, 40, 0.10, 2), "cotton", inn=2)
    k = first(s, 0, 450) + V(0, -18, 0)
    st.vol("top_knot", lambda P: sun(box(P, k, (17, 10, 22), 8), ell(P, k + V(0, -5, 0), (14, 9, 18)), 4) + 1.4 * bump(P[:, 0] - k[0] + 0.3 * (P[:, 2] - k[2]), 2), tuple(k - 34), tuple(k + 34), 0.9, tint(CRIMSON, 30, 0.10, 3), "cotton", 1, 0.4)
    for n, pts, w, h in (("a", [(-10, 432), (-19, 350), (-23, 256)], 17, 8.0), ("b", [(10, 432), (19, 350), (24, 278)], 18, 6.5)):
        p = np.array(pts, float)
        mid = lambda z, p=p: np.interp(z, p[::-1, 1], p[::-1, 0])
        wide = lambda z, w=w: w * (0.7 + 0.3 * smooth01((432 - z) / 80))
        q = lambda P, p=p: np.maximum(np.abs(P[:, 0] - mid(P[:, 2])) - wide(P[:, 2]), np.abs(P[:, 2] - (p[0, 1] + p[-1, 1]) / 2) - (p[0, 1] - p[-1, 1]) / 2)
        rib = lambda P: s(P) - 4 + 1.4 * bump(np.abs(P[:, 0] - mid(P[:, 2])) - 0.42 * wide(P[:, 2]), 1.8)
        laid(st, "top_tail_" + n, rib, q, ((p[:, 0].min() - w, p[-1, 1]), (p[:, 0].max() + w, p[0, 1])), h, tint(CRIMSON, 30, 0.10, 4), "cotton", 3, step=1.0, smooth=2, deep=6)


def gap(P):
    """The over skirt opens in front: distance to its opening, negative in it."""
    return np.maximum(np.abs(P[:, 0]) - 2 - 17 * smooth01((470 - P[:, 2]) / 370), P[:, 1])


def hem(P):
    """Its lower edge: higher at the sides, round at the two corners of the opening."""
    a = np.arctan2(np.abs(P[:, 0]), -P[:, 1])
    return 104 + 20 * smooth01((a - 0.25) / 1.2) - 12 * smooth01((a - 1.9) / 1.0) + 34 * np.exp(-((np.abs(P[:, 0]) - 18) / 22) ** 2) * (P[:, 1] < 0)


def skirt(st, fine):
    """Black silk open in front over a pleated crimson one; a gold edge, blossoms and twigs."""
    s = closed(SKIRT)
    fold = lambda P: 2.2 * np.sin(np.arctan2(P[:, 0], -P[:, 1]) * 13 + 0.6) * smooth01((400 - P[:, 2]) / 240)
    out = lambda P: s(P) + fold(P)
    inn = lambda P: column(P, [(z - 1, x, y, a - 8, c - 8) for z, x, y, a, c in SKIRT], 2.3)

    def cloth(P):
        d = ssub(out(P), np.maximum(inn(P) + fold(P), P[:, 2] - 420), 1.5)
        return np.maximum(ssub(d, gap(P), 3), (hem(P) - P[:, 2]) * 0.9)
    st.vol("bottom_cloth", cloth, (-186, -152, 92), (186, 152, 474), 1.6 / fine, tint(BLACK, 60, 0.14, 3), "cotton", 2, 0.4)
    edge = lambda P: np.minimum(np.where(P[:, 1] < 0, np.abs(gap(P) - 4) - 2.6, 99), np.abs(P[:, 2] - hem(P) - 4) - 2.8)

    def trim(P):
        return np.maximum(np.maximum(np.maximum(np.maximum(out(P) - 1.8, -(out(P) + 4)), edge(P) * 0.85), hem(P) - P[:, 2] + 0.5), 1.2 - gap(P))
    st.vol("bottom_trim", lambda P: np.maximum(trim(P), P[:, 2] - 420), (-190, -156, 90), (190, 156, 430), 1.2 / fine, tint(GOLD, 30, 0.05), "gold", 1)
    pleat = lambda P: 3.2 * np.abs(np.sin(np.arctan2(P[:, 0], -P[:, 1]) * 21)) * smooth01((330 - P[:, 2]) / 160)
    g = lambda P: column(P, [(74, 0, 2, 168, 136), (100, 0, 2, 165, 133), (150, 0, 2, 156, 126), (220, 0, 2, 140, 113), (300, 0, 2, 119, 96), (380, 0, 3, 101, 82), (440, 0, 3, 89, 71)], 2.3) + pleat(P)
    st.vol("bottom_under", lambda P: ssub(g(P), np.maximum(g(P) + 9, P[:, 2] - 330), 1.5), (-176, -144, 70), (176, 146, 442), 1.7 / fine, tint(CRIMSON, 50, 0.10, 6), "cotton", 2, 0.5)
    for i, (x, z, r, c) in enumerate(((-62, 300, 16, GOLD), (65, 310, 15, GOLD), (-68, 164, 18, GOLD), (74, 176, 18, GOLD), (-96, 230, 21, ROSE), (101, 243, 21, ROSE))):
        flower(st, "bottom_flower_%d" % i, out, x, z, r, turn=0.4 * i, col=c, mat="gold" if c is GOLD else "cotton", heart=None if c is GOLD else (250, 214, 160))
    for k, n in ((-1, "r"), (1, "l")):
        d0, bx = band([(k * 98, 214), (k * 104, 196), (k * 116, 178), (k * 128, 160)], 2.6)
        d1, _ = band([(k * 110, 186), (k * 128, 184), (k * 142, 190)], 2.4)
        d2, _ = band([(k * 105, 196), (k * 96, 186), (k * 92, 172)], 2.2)
        laid(st, "bottom_twig_" + n, out, lambda P: np.minimum(np.minimum(d0(P), d1(P)), d2(P)), ((min(k * 88, k * 146), 154), (max(k * 88, k * 146), 218)), 3.4, GOLD, "gold", 2.6, step=0.8)


def legs(st, fine):
    def f(P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        return column(Q, [(34, 82, 6, 30, 31), (110, 80, 5, 34, 35), (200, 74, 2, 44, 46), (300, 58, 2, 54, 60), (360, 46, 3, 50, 62)], 2.1)
    st.vol("bottom_leg", f, (-130, -78, 34), (130, 80, 358), 1.7, tint((226, 214, 216), 50, 0.03), "cotton", 2)


def shoes(st, fine):
    """Black slippers with a crimson sole."""
    for k, n in ((-1, "r"), (1, "l")):
        at = lambda P: local(P * [k, 1, 1], (84, -2, 0), rot(z=6))

        def upper(P):
            q = at(P)
            d = sun(ell(q, (0, -34, 26), (54, 62, 40)), ell(q, (0, 26, 28), (46, 48, 40)), 22)
            d = ssub(d, column(q, [(52, 0, 6, 32, 34), (90, 0, 6, 38, 40)], 2.0), 3)
            return np.maximum(d, 12 - q[:, 2]) + 1.4 * bump(np.abs(q[:, 0]) - 1, 1.5) * (q[:, 1] < -30)

        def sole(P):
            q = at(P)
            p = curve(np.c_[q[:, :2], 0 * q[:, 2]], [(0, -38, 0, 57), (0, 0, 0, 51), (0, 28, 0, 48)], 8)
            e = np.stack([p, np.abs(q[:, 2] - 8) - 8], 1) + 3
            return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 3
        lo, hi = (min(k * 12, k * 162), -116, -2), (max(k * 12, k * 162), 88, 78)
        st.vol("shoes_boot_" + n, upper, lo, hi, 1.3 / fine, tint(BLACK, 40, 0.10), "lacquer", 1, 0.3)
        st.vol("shoes_sole_" + n, sole, lo, (*hi[:2], 22), 1.2, rgb(*CRIMSON), "lacquer", 1)


def sleeves(st, fine):
    """Wide sleeves of thin silk that leave the shoulders bare, tied by a crimson band with a tassel and a string of pearls."""
    for k, n in ((-1, "r"), (1, "l")):
        S = SLEEVE * [k, 1, 1, 1]
        end, way = S[-1, :3], S[-1, :3] - S[-2, :3]
        way = way / np.linalg.norm(way)
        a, up = S[0, :3], S[0, :3] - S[1, :3]
        up = up / np.linalg.norm(up)
        more = np.r_[S, [[*(end + way * 40), S[-1, 3] + 5]]]
        lead = np.r_[[[*(a + up * 40), 36]], more]
        R = frame(-up)

        def turn(P):
            q = local(P, a, R)
            return np.arctan2(q[:, 1], q[:, 0])
        rib = lambda P: 1.7 * np.sin(turn(P) * 9 + 0.02 * P[:, 2]) * smooth01((560 - P[:, 2]) / 120)
        body = lambda P: curve(P, lead, 24) + rib(P)
        cut = lambda P: np.maximum((P - end) @ way, (P - a) @ up)

        def f(P):
            return ssub(np.maximum(body(P), cut(P)), body(P) + 5.5, 1.0)
        lo, hi = S[:, :3].min(0) - 76, S[:, :3].max(0) + 76
        blush = lambda v, c, a=a: mix(c, 0.55 * smooth01((400 - v[:, 2]) / 80), rgb(228, 172, 190))
        st.vol("top_sleeve_" + n, f, tuple(lo), tuple(hi), 1.4 / fine, tint(SILK, 40, 0.05, 3, blush), "cotton", 2, 0.35)
        st.vol("top_cuff_" + n, lambda P: np.maximum(np.maximum(body(P) - 1.6, -(body(P) + 7)), np.abs((P - end) @ way + 4) - 4.5), tuple(lo), tuple(hi), 1.1, rgb(*CRIMSON), "cotton", 1)
        st.vol("top_ring_" + n, lambda P: np.maximum(np.maximum(curve(P, lead, 24) - 3.6, -(curve(P, lead, 24) + 6)), np.abs((P - a) @ up + 5) - 7), tuple(a - 60), tuple(a + 60), 1.0, tint(CRIMSON, 30, 0.08), "cotton", 1)
        p = a + V(k * 26, -26, -8)
        st.vol("top_tassel_" + n, lambda P: sun(ell(P, p, (6.5, 6.5, 7)), curve(P, [(*p, 4), (*(p + V(k * 3, -3, -22)), 6.5), (*(p + V(k * 5, -4, -46)), 7.5)], 8), 2) + 0.9 * np.sin(np.arctan2(P[:, 1] - p[1], P[:, 0] - p[0]) * 7) * (P[:, 2] < p[2] - 8), tuple(p - [18, 18, 58]), tuple(p + [18, 18, 12]), 0.8, tint(CRIMSON, 20, 0.12), "cotton", 1)
        f0 = closed(BODICE)
        body = lambda P, k=k: np.minimum(column(P, TRUNK, 2.25), curve(P, ARM[k] - [0, 0, 0, 2], 24))
        c = np.array([first(f0, k * 50, 640) + V(0, -3, 0), first(body, k * 74, 618) + V(0, -5, 0), first(body, k * 98, 604) + V(0, -5, 0), a + V(k * 4, -41, 4), a + V(k * 22, -34, -4)])      # a string of pearls from the collar to the band
        from ..kit import spline
        dots = spline(np.c_[c, np.full(5, 4.2)], 16)[1:-1, :3]
        st.vol("top_pearls_" + n, lambda P: np.minimum(np.min([np.linalg.norm(P - q, axis=1) for q in dots], 0) - 4.2, curve(P, np.c_[c, np.full(5, 1.5)], 16)), tuple(c.min(0) - 8), tuple(c.max(0) + 8), 0.8, rgb(*PEARL), "lacquer", 1)


# ---- hands and the sword
BENT = rot(x=26)
RIGHT = HAND_R[-1] @ BENT                                                            # the wrist gives way: the fist's hole looks further down
GRIP_AT = WRIST[-1] + RIGHT @ (V(-3, 0, -77) * HAND)
HOLE = RIGHT[:, 1] / np.linalg.norm(RIGHT[:, 1])
HOLE = HOLE if HOLE[2] > 0 else -HOLE                                                # up along the handle, to its pommel


def _sword():
    """Third axis to the point. A hand holds a handle aslant: a little more upright than its hole."""
    z = -HOLE * 0.80 + V(-0.10, -0.12, -0.62)
    z /= np.linalg.norm(z)
    x = np.cross(V(0, 1, 0), z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


SWORD = _sword()
LONG = 262.0


def held(st, name, f, lo, hi, step, col, mat, smooth=1, ao=0.0):
    c = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float) @ SWORD.T + GRIP_AT
    st.vol("prop_" + name, lambda P: f(local(P, GRIP_AT, SWORD)), tuple(c.min(0) - 3), tuple(c.max(0) + 3), step, (lambda v: col(local(v, GRIP_AT, SWORD))) if callable(col) else rgb(*col), mat, smooth, ao)


def sword(st, fine):
    """A straight two-edged blade, a gold guard like two clouds, a crimson tassel."""
    z = np.r_[34, np.linspace(40, LONG - 26, 30), LONG - 26 * (1 - np.sin(np.linspace(0.12, np.pi / 2, 12)))]          # built as rows, not as a volume: a grid leaves teeth on an edge this thin
    t = (z - 40) / (LONG - 40)
    w = 11.5 * (1 - 0.30 * np.clip(t, 0, 1)) * np.sqrt(np.clip((LONG - z) / 26, 0.0004, 1))
    x = np.array([1.0, 0.62, 0.34, 0.20, 0.0, -0.20, -0.34, -0.62])
    y = np.array([0.0, 2.6, 4.2, 3.2, 2.9, 3.2, 4.2, 2.6])                                              # flat towards the edges, a groove down its middle
    ring_ = np.r_[np.c_[x, y], np.c_[-x, -y]]
    G = np.stack([np.c_[ring_[:, 0] * k, ring_[:, 1] * min(1, k / 6), 0 * x.repeat(2) + h] for h, k in zip(z, w)])
    R, K = G.shape[:2]
    cap = np.array([[0, i + 1, i] for i in range(1, K - 1)] + [[(R - 1) * K + i for i in (0, j, j + 1)] for j in range(1, K - 1)])
    steel = lambda v: mix(np.repeat(rgb(206, 216, 230)[None], len(v), 0), 0.5 * (np.abs(local(v, GRIP_AT, SWORD)[:, 0]) < 3.4), rgb(150, 164, 190))
    st.solid("prop_blade", (G.reshape(-1, 3) @ SWORD.T + GRIP_AT, grid_faces(K, R, True), cap), steel, "lacquer")
    held(st, "guard", lambda q: np.minimum(np.minimum(sun(ell(q, (0, 0, 33), (15, 8, 8)), curve(q, [(-34, 0, 40, 3), (-24, 0, 33, 6), (0, 0, 32, 7), (24, 0, 33, 6), (34, 0, 40, 3)], 14), 4), ell(q, (0, 0, -38), (10, 10, 9))), np.maximum(np.hypot(q[:, 0], q[:, 1]) - 8.6, np.abs(np.abs(q[:, 2]) - 27) - 3)), (-40, -12, -50), (40, 12, 46), 0.9, GOLD, "gold", 1, 0.3)
    held(st, "handle", lambda q: np.maximum(np.hypot(q[:, 0], q[:, 1]) - 7.6 + 0.7 * np.sin(q[:, 2] * 0.9 + 2 * np.arctan2(q[:, 1], q[:, 0])), np.abs(q[:, 2]) - 32), (-10, -10, -34), (10, 10, 34), 0.8, (40, 28, 34), "leather")
    p = GRIP_AT + SWORD @ V(0, 0, -47)
    pts = np.array([(*p, 2.4), (*(p + V(-10, 8, 2)), 2.2), (*(p + V(-20, 14, -14)), 2.2)], float)
    e = pts[-1, :3]
    st.vol("prop_cord", lambda P: curve(P, pts, 14), tuple(pts[:, :3].min(0) - 6), tuple(pts[:, :3].max(0) + 6), 0.8, rgb(*CRIMSON), "cotton", 1)
    st.vol("prop_tassel", lambda P: sun(ell(P, e, (8, 8, 8)), curve(P, [(*e, 5), (*(e + V(-1, 1, -26)), 8.5), (*(e + V(-2, 2, -66)), 10.5)], 10), 2) + 1.1 * np.sin(np.arctan2(P[:, 1] - e[1], P[:, 0] - e[0]) * 8) * (P[:, 2] < e[2] - 9), tuple(e - [18, 18, 82]), tuple(e + [18, 18, 14]), 0.8, tint(CRIMSON, 20, 0.12), "cotton", 1)


def hands(st, fine):
    w = WRIST[-1]
    f = lambda P: ssub(posed_hand(P, w, RIGHT, HAND * 0.94, -1, fist=True), np.hypot(*(local(P, GRIP_AT, SWORD)[:, :2]).T) - 7.8, 1.2)
    st.vol("hand_r", f, tuple(w - [80, 80, 140]), tuple(w + [80, 80, 40]), 0.9, lambda v: hand_colour(v, w, RIGHT, HAND * 0.94, rgb(*SKIN), -1, "fist"), "toyskin", 2, 0.3)
    w1 = WRIST[1]
    st.vol("hand_l", lambda P: posed_hand(P, w1, HAND_R[1], HAND * 0.94, 1, pose="open"), tuple(w1 - [75, 75, 140]), tuple(w1 + [75, 75, 34]), 0.9, lambda v: hand_colour(v, w1, HAND_R[1], HAND * 0.94, rgb(*SKIN), 1, "open"), "toyskin", 2, 0.3)


def jewels(face, dome, ear):
    """The flower in her hair with its gold drops, and the earrings: (name, field, lo, hi, step, colour, material) in the head's frame."""
    out = []
    c = face.lay(np.array([[621, 322]], float), lambda P: dome(P) - 14)[0]
    n = V(0.62, -0.72, 0.10)
    R = frame(n / np.linalg.norm(n))
    q = lambda P: local(P, c, R)

    def petals(P):
        p, d = q(P), None
        for i in range(6):
            a = np.pi / 3 * i + 0.25
            u, w = p[:, 0] * np.cos(a) + p[:, 1] * np.sin(a), -p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a)
            e = (np.sqrt(((u - 17) / 15) ** 2 + (w / 9.5) ** 2 + ((p[:, 2] - 4 - 0.010 * u ** 2) / 3.4) ** 2) - 1) * 3.4
            d = e if d is None else np.minimum(d, e)
        return d
    box_ = lambda k: (tuple(c - k), tuple(c + k))
    out.append(("hat_flower", petals, *box_(38), 0.8, lambda v: mix(np.repeat(rgb(248, 240, 240)[None], len(v), 0), 0.7 * smooth01((15 - np.linalg.norm(q(v), axis=1)) / 9), rgb(224, 110, 150)), "cotton"))
    out.append(("hat_heart", lambda P: ell(q(P), (0, 0, 7), (6.5, 6.5, 5)), *box_(18), 0.7, GOLD, "gold"))
    drops = [c + V(3 + 0.4 * i, -9, -34 - 15 * i) for i in range(4)]
    out.append(("hat_drops", lambda P: np.minimum(np.min([ell(P, d, (3.4, 3.4, 6.6)) for d in drops], 0), curve(P, [(*(c + V(2, -7, -8)), 1.2), (*drops[-1], 1.2)], 4)), tuple(drops[-1] - 14), tuple(c + V(14, 14, 0)), 0.7, GOLD, "gold"))
    for k, n_ in ((-1, "r"), (1, "l")):
        a = V(k * 151, -28, -56)                                                      # hangs in front of the lobe, clear of the locks

        def frame_(P, a=a):
            u = np.abs(P - a - V(0, 0, -20))
            d = lambda x, z, r: np.hypot(np.maximum(u[:, 0] - x + r, 0), np.maximum(u[:, 2] - z + r, 0)) + np.minimum(np.maximum(u[:, 0] - x + r, u[:, 2] - z + r), 0) - r
            return np.maximum(np.maximum(d(11, 17, 3), -d(6.5, 12.5, 2)), u[:, 1] - 3.2)
        hook = lambda P, a=a: curve(P, [(*(a + V(0, 8, 14)), 1.7), (*(a + V(0, -1, 10)), 1.7), (*(a + V(0, 0, -3)), 1.7)], 10)
        out.append(("hat_earring_" + n_, lambda P, f=frame_, h=hook: np.minimum(f(P), h(P)), tuple(a - [16, 12, 42]), tuple(a + [16, 14, 20]), 0.7, GOLD, "gold"))
        out.append(("hat_onyx_" + n_, lambda P, a=a: np.maximum(np.maximum(np.abs(P[:, 0] - a[0]) - 7, np.abs(P[:, 2] - a[2] + 20) - 13), np.abs(P[:, 1] - a[1]) - 2), tuple(a - [10, 6, 36]), tuple(a + [10, 6, -4]), 0.7, (28, 22, 28), "lacquer"))
        out.append(("hat_pearl_" + n_, lambda P, a=a: ell(P, a + V(0, 0, -45), (8, 8, 8)), tuple(a - [11, 11, 56]), tuple(a + [11, 11, -34]), 0.7, PEARL, "lacquer"))
    return out


ITEMS = dict(skin=skin, bodice=bodice, belt=belt, skirt=skirt, legs=legs, shoes=shoes, sleeves=sleeves, hands=hands, sword=sword)

__all__ = ["ALONG", "GRIP", "ITEMS", "disc", "hand", "jewels", "noise", "ring"]
