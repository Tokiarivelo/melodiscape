"""What Tany wears (generation 16). Same rules as `gen12_wear`: closed parts of their own, named `<slot>_<piece>`. x from the middle of the figure (536), z from the soles.
Read on the drawing and on the owner's sheet: a brown wool pea coat, shirt and striped tie, a mustard scarf whose end hangs behind her left shoulder, a pleated skirt over dark shorts,
fallen white socks, penny loafers, knitted earmuffs."""
import numpy as np
from scipy.spatial import cKDTree

from ..kit import V, bump, curve, ell, evaluate, noise, smooth01, ssub, sun
from .gen12_wear import HAND, HAND_R, WRIST, band, button, closed, coat, flap, foot, laid, tint
from .stage import column, frame, hand_colour, local, mix, posed_hand, rgb
from .toy import poly

COAT, SEAM, SCARF, WHITE, NAVY, BLACK, HORN, SOCK, OXBLOOD, PINK, ROSE, FUR = (104, 67, 54), (62, 38, 32), (182, 134, 60), (236, 235, 240), (42, 49, 70), (38, 36, 43), (30, 27, 30), (236, 234, 240), (92, 46, 36), (214, 146, 160), (160, 88, 106), (246, 240, 242)
SKIN = (238, 206, 193)
SHELL = [(330, 0, 3, 137, 106), (380, 0, 3, 130, 101), (455, 0, 3, 119, 92), (520, 0, 4, 112, 85), (580, 0, 5, 109, 79), (612, 0, 6, 94, 67), (640, 0, 8, 66, 56), (652, 0, 9, 56, 50)]
SLEEVE = [(92, 3, 590, 44), (130, 0, 550, 46), (160, -2, 502, 44), (184, -8, 448, 43), (205, -13, 388, 45)]
SHIRT = [(z, x, y, a - 10, b - 10) for z, x, y, a, b in SHELL if z > 440] + [(656, 0, 10, 44, 42)]
VEE = [(-46, 690), (-37, 604), (-5, 490), (5, 490), (37, 604), (46, 690)]


def wool(c, seed=0, much=0.16, also=None):
    """Boiled wool: broad worn patches and a fine heather."""
    c = rgb(*c)

    def f(v):
        k = np.repeat(c[None], len(v), 0) * (1 + 0.5 * much * noise(v, 46, seed) + much * noise(v, 5, seed + 1))[:, None]
        return also(v, k) if also else k
    return f


def shirt(st, fine):
    b = closed(SHIRT)
    st.vol("top_shirt", lambda P: np.maximum(b(P), 446 - P[:, 2]), (-108, -90, 444), (108, 96, 678), 1.6, tint(WHITE, 40, 0.03), "cotton", 2)
    for k, n in ((-1, "r"), (1, "l")):                                                # the collar's two points
        p = np.array([(2, 636), (30, 652), (44, 618), (30, 566), (14, 596)], float) * [k, 1]
        laid(st, "top_collar_" + n, b, lambda P, p=p: poly(P[:, 0], P[:, 2], p), (p.min(0), p.max(0)), 7, tint(WHITE, 40, 0.02), "cotton", 4, step=0.9, smooth=2, deep=4)

    def stripes(v, c):
        s = (v[:, 2] * 0.80 + v[:, 0] * -0.60) % 17
        mix(c, smooth01((1.5 - np.abs(s - 5)) / 0.8), rgb(206, 208, 216))
        return mix(c, smooth01((1.2 - np.abs(s - 12)) / 0.8), rgb(176, 138, 80))
    tie = np.array([(-9, 604), (9, 604), (18, 520), (15, 460), (-15, 460), (-18, 520)], float)
    laid(st, "top_tie", b, lambda P: poly(P[:, 0], P[:, 2], tie), (tie.min(0), tie.max(0)), 9, tint(NAVY, 30, 0.06, 1, stripes), "cotton", 7, step=0.8, smooth=1, deep=4)
    knot = np.array([(-15, 630), (15, 630), (9, 600), (-9, 600)], float)
    laid(st, "top_knot", b, lambda P: poly(P[:, 0], P[:, 2], knot), (knot.min(0), knot.max(0)), 15, tint(NAVY, 30, 0.06, 1, stripes), "cotton", 9, step=0.8, smooth=1, deep=4)


def pea_coat(st, fine):
    """Double breasted, wide lapels, two welts, a strap on each cuff."""
    b, cloth = closed(SHELL), coat(SHELL, SLEEVE, 2.0, 50, VEE, seed=5)

    def f(P):
        front = (P[:, 1] < 0) * smooth01((540 - P[:, 2]) / 20)
        d = cloth(P) - 2.4 * front * smooth01((58 - P[:, 0]) / 1.6) * smooth01((P[:, 0] + 120) / 60)                       # its right side lies over the left one
        d = d + 1.2 * (bump(P[:, 0] + 62, 1.5) * front + (bump(P[:, 0], 1.6) * (P[:, 1] > 0) + bump(np.abs(P[:, 0]) - 92, 1.5)) * (P[:, 2] < 560))
        return np.maximum(d, np.where((P[:, 1] > 0) & (P[:, 2] < 392), (1.5 + 0.03 * (392 - P[:, 2]) - np.abs(P[:, 0])) * 0.9, -99))       # the vent behind
    st.vol("top_cloth", f, (-262, -128, 326), (262, 122, 668), 1.5 / fine, wool(COAT, 3), "cotton", 2, 0.4)
    flap(st, "top_lapel", b, [(48, 640), (88, 624), (100, 586), (80, 578), (96, 566), (66, 524), (26, 500), (4, 486), (24, 548), (36, 604)], COAT, high=9.0)
    for i, z in enumerate((484, 428, 374)):
        for k, n in ((-1, "r"), (1, "l")):
            button(st, "top_button_%s%d" % (n, i), lambda P: b(P) - 2.4, k * 36 - 2, z, 12.5, 5, lambda v: tint(HORN, 12, 0.2)(v), "leather", dome=6)
    for k, n in ((-1, "r"), (1, "l")):
        d2, bx = band([(k * 93, 432), (k * 100, 400), (k * 104, 370)], 6.5)
        laid(st, "top_welt_" + n, b, d2, bx, 6, wool(COAT, 4), "cotton", 4, step=0.9, deep=5)
        S = np.array(SLEEVE, float) * [k, 1, 1, 1]
        end, way = S[-1, :3], S[-1, :3] - S[-2, :3]
        way = way / np.linalg.norm(way)
        lead = np.r_[S, [[*(end + way * 40), 47]]]
        at = lambda P, end=end, way=way: (P - end) @ way
        tube = lambda P, lead=lead: curve(P, lead, 26)
        lo, hi = tuple(end - [62, 62, 34]), tuple(end + [62, 62, 74])
        st.vol("top_cuff_" + n, lambda P: np.maximum(np.maximum(tube(P) - 5.5, -(tube(P) + 3)), np.abs(at(P) + 28) - 8.5), lo, hi, 1.0, wool(COAT, 6), "cotton", 2)
        out = V(k * 0.93, -0.36, 0.0)
        c = end - way * 28 + out * 48
        R = frame(out / np.linalg.norm(out))
        st.vol("top_stud_" + n, lambda P, c=c, R=R: ell(local(P, c, R), (0, 0, 0), (8.5, 8.5, 5.5)), tuple(c - 14), tuple(c + 14), 0.7, rgb(*HORN), "leather", 1)


def loops():
    """The scarf's rolls: (points x, y, z along each one, half thickness, half height)."""
    q = np.linspace(0, 2 * np.pi, 260, endpoint=False)
    r = lambda a, b, front, back, slope, dy=8: np.c_[a * np.sin(q), dy - b * np.cos(q), front + (back - front) * (0.5 - 0.5 * np.cos(q)) ** 0.8 + slope * np.sin(q)]
    return [(r(78, 74, 640, 672, 7), 15, 24), (r(92, 88, 616, 664, -26), 15, 24), (r(100, 96, 603, 650, 24), 16, 21)]


def scarf(st, fine):
    L = loops()
    knit = lambda P: 0.6 * noise(P * [1, 1, 1.6], 5, 8)

    def roll(p, w, h, seed):
        T = cKDTree(p)

        def f(P):
            _, i = T.query(P, workers=-1)
            a = p[i]
            n = a[:, :2] - [0, 8]
            n = n / np.linalg.norm(n, axis=1, keepdims=True)
            u = ((P[:, :2] - a[:, :2]) * n).sum(1) + 0.18 * (P[:, 2] - a[:, 2])           # leans outwards at its foot
            v = P[:, 2] - a[:, 2]
            k = np.sqrt((u / w) ** 2 + (np.abs(v) / h) ** 2.6 + 1e-6)
            d = (k - 1) * w * 0.9
            return d + 2.6 * np.sin(v / 5.6 + 1.1 * np.sin(i / 22 + seed) + seed) * smooth01((14 - np.abs(d)) / 14) * smooth01((h - np.abs(v)) / 8) - knit(P)
        return f
    for i, (p, w, h) in enumerate(L):
        st.vol("top_scarf_%d" % i, roll(p, w, h, 2.1 * i), tuple(p.min(0) - 34), tuple(p.max(0) + 34), 1.2 / fine, wool(SCARF, 9 + i, 0.20), "cotton", 1, 0.45)
    b = closed(SHELL)                                                                   # its end lies on her back, on the left, a fringe at its foot
    mid = lambda z: 44 + 16 * smooth01((640 - z) / 300)

    def tail(P):
        e = np.maximum(np.abs(P[:, 0] - mid(P[:, 2])) - 27, np.abs(P[:, 2] - 508) - 142)
        d = np.abs(b(P) - 9 - 5 * smooth01((P[:, 2] - 600) / 40)) - 6 - 1.6 * np.cos((P[:, 0] - mid(P[:, 2])) / 8)
        k = np.stack([d, e], 1) + 4
        k = np.linalg.norm(np.maximum(k, 0), axis=1) + np.minimum(k.max(1), 0) - 4
        return np.maximum(k, 10 - P[:, 1]) - knit(P)
    st.vol("top_tail", tail, (0, 20, 360), (100, 140, 656), 1.3 / fine, wool(SCARF, 12, 0.20), "cotton", 1, 0.3)
    fr = []
    for i, x in enumerate(np.linspace(-23, 23, 9)):
        c = V(mid(372) + x, 0, 370)
        y = [8 + _back(b, c[0], z) for z in (372, 350, 326)]
        fr.append(np.array([(c[0], y[0], 372, 3.0), (c[0] + 1.5 * np.sin(i * 2.0), y[1], 350, 3.3), (c[0] + 3 * np.sin(i * 1.3), y[2], 326 + 4 * np.sin(i * 2.7), 2.4)]))
    a = np.concatenate(fr)
    st.vol("top_tail_fringe", lambda P: np.min([curve(P, p, 8) for p in fr], 0) + 0.5 * np.sin(P[:, 2] * 1.1 + P[:, 0]), tuple(a[:, :3].min(0) - 6), tuple(a[:, :3].max(0) + 6), 0.9, wool(SCARF, 13, 0.2), "cotton", 1)


def _back(f, x, z):
    y = np.arange(160, 0, -1.0)
    return y[np.flatnonzero(evaluate(f, np.c_[np.full(160, x), y, np.full(160, max(z, 342))]) < 0)[0]]


WAIST = [(222, 0, 2, 143, 112), (262, 0, 2, 134, 105), (330, 0, 3, 118, 92), (400, 0, 3, 104, 82), (440, 0, 3, 98, 77)]


def skirt(st, fine):
    """Black wool in knife pleats; dark shorts under it."""
    def pleats(P):
        a = np.arctan2(P[:, 0], -P[:, 1]) / (2 * np.pi) * 26
        t = a - np.floor(a)
        return 7.0 * (t - 0.5 - 1.0 * smooth01((t - 0.86) / 0.14)) * smooth01((420 - P[:, 2]) / 150)
    s = lambda P: column(P, WAIST, 2.2) - pleats(P)
    st.vol("bottom_cloth", lambda P: ssub(s(P), np.maximum(s(P) + 7, P[:, 2] - 380), 1.5), (-158, -126, 218), (158, 130, 442), 1.4 / fine, tint(BLACK, 50, 0.10, 5), "cotton", 1, 0.5)

    def shorts(P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = column(Q, [(238, 70, 3, 52, 54), (300, 62, 2, 57, 63), (372, 46, 3, 54, 66)], 2.1)
        return np.maximum(d, 4 * smooth01((296 - P[:, 2]) / 30) - Q[:, 0])
    st.vol("bottom_shorts", shorts, (-136, -78, 234), (136, 80, 376), 1.8, tint((30, 29, 36), 50, 0.06), "cotton", 2)


def legs(st, fine):
    def f(P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        return sun(column(Q, [(120, 80, 6, 34, 34), (165, 79, 5, 37, 37), (200, 76, 3, 41, 42), (250, 69, 2, 47, 50), (300, 62, 2, 50, 56)], 2.1), ell(Q, (78, -26, 212), (25, 17, 21)), 16)
    st.vol("bottom_leg", f, (-130, -78, 116), (130, 80, 300), 1.6, tint(SKIN, 50, 0.02, 0, lambda v, c: mix(c, 0.25 * np.exp(-(((np.abs(v[:, 0]) - 78) / 22) ** 2 + ((v[:, 2] - 212) / 20) ** 2)) * (v[:, 1] < 0), rgb(214, 146, 134))), "toyskin", 2)


def socks(st, fine):
    """White wool, ribbed at the top, fallen in soft folds on the ankle."""
    for k, n in ((-1, "r"), (1, "l")):
        def f(P, k=k):
            Q = P * [k, 1, 1]
            a = np.arctan2(Q[:, 1] - 6, Q[:, 0] - 81)
            d = column(Q, [(30, 82, 4, 36, 40), (66, 82, 6, 40, 42), (92, 81, 6, 42, 43), (124, 81, 6, 43, 43), (164, 80, 6, 42, 42), (172, 80, 6, 40, 40)], 2.05)
            z = P[:, 2] + 5 * np.sin(a + 0.8) + 3 * np.sin(2 * a)
            fold = 4.2 * np.abs(np.sin(z / 13.5)) ** 0.8 * smooth01((122 - z) / 12)
            return d - fold + 1.3 * np.abs(np.sin(a * 15)) * smooth01((z - 122) / 8) - 2.4 * smooth01((z - 156) / 5)
        st.vol("shoes_sock_" + n, f, (min(k * 28, k * 136), -52, 32), (max(k * 28, k * 136), 64, 174), 1.1 / fine, tint(SOCK, 40, 0.03), "cotton", 1, 0.5)


def loafers(st, fine):
    """Penny loafers in dark red leather: an apron, a strap with its slit, a stacked heel."""
    def upper(P, k):
        q = foot(P, k)
        d = sun(ell(q, (3, -42, 27), (54, 62, 38)), ell(q, (0, 18, 34), (46, 50, 44)), 22)
        d = ssub(d, column(q, [(44, -2, 8, 38, 40), (100, -2, 8, 46, 50)], 2.1), 3)
        d = ssub(d, np.maximum(ell(q, (0, -22, 78), (33, 34, 30)), 0 * d - 9), 3)
        apron = np.hypot((q[:, 0] - 2) / 34, (q[:, 1] + 44) / 40) - 1
        return np.maximum(d + 1.5 * bump(apron * 34, 1.7) * (q[:, 2] > 34) * (q[:, 1] < -34), 12 - q[:, 2])

    def sole(P, k):
        q = foot(P, k)
        p = curve(np.c_[q[:, :2], 0 * q[:, 2]], [(3, -44, 0, 58), (1, -8, 0, 51), (0, 24, 0, 48)], 8)
        up = np.where(q[:, 1] > 8, 0.0, 4.0)
        e = np.stack([p, np.abs(q[:, 2] - 8 - up / 2) - 8 + up / 2], 1) + 2.5
        return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 2.5
    for k, n in ((-1, "r"), (1, "l")):
        lo, hi = (min(k * 14, k * 162), -116, 8), (max(k * 14, k * 162), 84, 92)
        st.vol("shoes_boot_" + n, lambda P: upper(P, k), lo, hi, 1.2 / fine, tint(OXBLOOD, 40, 0.14, 2), "leather", 1, 0.45)
        st.vol("shoes_sole_" + n, lambda P: sole(P, k), (*lo[:2], -2), (*hi[:2], 22), 1.1, tint((44, 26, 24), 40, 0.06), "rubber", 1)

        def strap(P):
            q = foot(P, k)
            across = q[:, 1] + 34 + 0.55 * (q[:, 2] - 50)
            d = np.maximum(np.maximum(upper(P, k) - 3.4, -(upper(P, k) + 3)), np.maximum(np.abs(across) - 11 - 3 * np.exp(-(q[:, 0] / 12) ** 2), 26 - q[:, 2]))
            return ssub(d, np.maximum(np.maximum(np.abs(q[:, 0]) - 11, np.abs(across) - 2.6 - 1.5 * np.exp(-(q[:, 0] / 5) ** 2)), -(upper(P, k) + 0.5)), 0.8)
        st.vol("shoes_strap_" + n, strap, lo, hi, 0.9, tint((80, 39, 31), 40, 0.10, 4), "leather", 1)


def hands(st, fine):
    for k, n in ((-1, "r"), (1, "l")):
        w, R = WRIST[k], HAND_R[k]
        st.vol("hand_" + n, lambda P: posed_hand(P, w, R, HAND * 0.94, k, pose="open"), tuple(w - [75, 75, 140]), tuple(w + [75, 75, 34]), 0.9, lambda v: hand_colour(v, w, R, HAND * 0.94, rgb(*SKIN), k, "open"), "toyskin", 2, 0.3)


# ---- the earmuffs, in the head's frame
CUP = V(214, -20, -2)
LOOK = {k: frame((k * 0.95, -0.30, 0.0)) for k in (-1, 1)}                            # third axis: outwards, a little to the front


def braid(dome):
    """Three strands plaited over the head: their middle line lies on the hair."""
    t = np.linspace(-1.62, 1.62, 1500)
    n = np.stack([np.sin(t), 0 * t, np.cos(t)], 1)
    c = V(0, -34, 60)
    r = np.arange(120, 300, 2.0)
    way = n[::50]
    top = np.array([r[np.flatnonzero(evaluate(dome, c + np.outer(r, w)) < 0)[-1]] for w in way])
    R = np.interp(t, t[::50], top) + 15 + 9 * smooth01((np.abs(t) - 0.55) / 0.5) * smooth01((1.75 - np.abs(t)) / 0.4)
    m = c + n * R[:, None]
    m[:, 1] += 8 * smooth01((np.abs(t) - 0.9) / 0.7)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]
    f = s * 2 * np.pi / 62
    return [m + V(0, 1, 0) * (11.5 * np.sin(f + 2.094 * i))[:, None] + n * (4.6 * np.sin(2 * (f + 2.094 * i)))[:, None] for i in range(3)]


def weave(q, size=21.0):
    """A basket of broad strands laid aslant: height of the strand on top (0 in the gaps to 1)."""
    u, v = (q[:, 0] + q[:, 1]) / 1.414 / size, (q[:, 0] - q[:, 1]) / 1.414 / size
    a, b = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    one = (np.floor(u) + np.floor(v)) % 2 == 0
    x, y = np.where(one, a, b), np.where(one, b, a)                                    # across the strand on top, along it
    return np.sqrt(np.clip(1 - (np.abs(x) / 0.5) ** 2.4, 0, 1)) * (1 - 0.55 * (np.abs(y) / 0.5) ** 3)


def muffs(dome):
    out = []
    for i, p in enumerate(braid(dome)):
        T = cKDTree(p)
        out.append(("hat_braid_%d" % i, lambda P, T=T: T.query(P, workers=-1)[0] - 9.2 - 0.5 * noise(P, 5, 4), tuple(p.min(0) - 12), tuple(p.max(0) + 12), 1.1, wool(PINK, 20 + i, 0.14), "cotton"))
    for k, n in ((-1, "r"), (1, "l")):
        c, R = CUP * [k, 1, 1], LOOK[k]

        def cup(P, c=c, R=R):
            q = local(P, c, R)
            d = (np.sqrt((q[:, 0] / 55) ** 2 + (q[:, 1] / 57) ** 2 + (q[:, 2] / 31) ** 2) - 1) * 31
            return np.where(q[:, 2] > 0, d - 5.5 * (weave(q) - 0.6) * (np.abs(d) < 16), d)

        def paint(v, c=c, R=R):
            q = local(v, c, R)
            return mix(wool(PINK, 31, 0.14)(v), 0.85 * smooth01((0.50 - weave(q)) / 0.35) * (q[:, 2] > 0), rgb(*ROSE))

        def fur(P, c=c, R=R):
            q = local(P, c + R[:, 2] * -9, R)
            a = np.arctan2(q[:, 1], q[:, 0])
            u, w = np.hypot(q[:, 0], q[:, 1]) - 51, q[:, 2] * 0.85
            t = np.arctan2(w, u)
            tuft = np.c_[51 * a, 17 * np.cos(t), 17 * np.sin(t)]                        # the same all along a hair: tufts that stand out, no crumbs in the air
            d = np.hypot(u, w) - 16
            return d - (5.2 * np.abs(noise(tuft, 9, 3)) ** 0.7 + 2.4 * noise(tuft, 4, 5)) * smooth01((d + 9) / 9)
        out.append(("hat_cup_" + n, cup, tuple(c - 72), tuple(c + 72), 0.9, paint, "cotton"))
        out.append(("hat_fur_" + n, fur, tuple(c - 88), tuple(c + 88), 1.1, lambda v: wool(FUR, 33, 0.10)(v), "cotton"))
    return out


ITEMS = dict(shirt=shirt, coat=pea_coat, scarf=scarf, skirt=skirt, legs=legs, socks=socks, loafers=loafers, hands=hands)

__all__ = ["ITEMS", "SEAM", "muffs"]
