"""What Nofy wears (generation 18). Same rules as `gen12_wear`: closed parts of their own, named `<slot>_<piece>`. x from the middle of the figure (536), z from the soles.
The headset is read on the photograph (a white band over the brow that widens into a disc at each ear, 14 % of the head high and a disc of 28 %, blue light on every edge, dark glass before the brow);
the silver cloth is the one seen at her neck; the suit, the belt and the boots are ours. Everything that gives light is `neon`: it shines by itself in the file."""
import numpy as np

from ..kit import V, bump, curve, ell, noise, smooth01, ssub, sun
from .gen12_wear import BODY, HAND, HAND_R, WRIST, around, band, closed, coat, first, foot, laid, shell_opening, tint
from .stage import box, column, disc, frame, hand_colour, local, mix, posed_hand, rgb, ridge
from .toy import poly

SILVER, WHITE, GREY, SUIT, PLUM, GLASS, NEON, SKIN = (212, 210, 230), (238, 238, 246), (176, 175, 194), (50, 34, 74), (96, 60, 132), (30, 20, 44), (86, 206, 255), (246, 214, 204)
SUIT_ROWS = [(z, x, y, a - 3, c - 3) for z, x, y, a, c in BODY]
SHELL = [(446, 0, 3, 116, 92), (470, 0, 3, 117, 93), (520, 0, 4, 116, 90), (580, 0, 5, 112, 84), (612, 0, 6, 97, 72), (640, 0, 8, 68, 58), (652, 0, 9, 58, 52)]
SLEEVE = [(92, 3, 590, 45), (130, 0, 550, 47), (160, -2, 502, 46), (184, -8, 448, 46), (204, -13, 392, 48)]
EDGES = [(-54, 430), (-40, 470), (-31, 540), (-32, 600), (-46, 710), (46, 710), (32, 600), (31, 540), (40, 470), (54, 430)]


def holo(seed=0, dark=0.0):
    """Silver cloth that takes a colour with the fold: lilac, rose, ice."""
    def f(v):
        c = np.repeat(rgb(*SILVER)[None], len(v), 0) * (1 - dark + 0.10 * noise(v, 34, seed))[:, None]
        t = noise(v * [0.7, 0.7, 0.5], 80, seed + 3) * 1.5 + v[:, 2] / 60
        for k, col in ((0.0, (206, 166, 236)), (2.1, (160, 208, 246)), (4.2, (244, 188, 220))):
            mix(c, 0.34 * np.clip(np.cos(t * 2.2 - k), 0, 1) ** 2, rgb(*col))
        return c
    return f


def glow(st, name, f, lo, hi, step=0.9):
    st.vol(name, f, lo, hi, step, rgb(*NEON), "neon", 1)


def suit(st, fine):
    """A close suit of night violet up to the neck, two lines of light down its sides, a small one at the throat."""
    b = closed(SUIT_ROWS)
    st.vol("top_suit", lambda P: b(P) + 0.9 * bump(P[:, 0], 1.3) * (P[:, 1] < 0) * (P[:, 2] < 610), (-108, -90, 352), (108, 96, 692), 1.5 / fine, tint(SUIT, 50, 0.10, 2), "leather", 2, 0.35)
    for k, n in ((-1, "r"), (1, "l")):
        d, bx = band([(k * 24, 590), (k * 30, 540), (k * 46, 500), (k * 56, 462), (k * 60, 430), (k * 60, 400)], 2.2)
        laid(st, "top_ray_" + n, b, d, bx, 3.4, NEON, "neon", 2.4, step=0.8, deep=4)
        d, bx = band([(k * 60, 610), (k * 34, 566), (0, 552)], 7)
        laid(st, "top_panel_" + n, b, d, bx, 2.6, tint(PLUM, 40, 0.08, 3), "leather", 5, step=1.0, deep=4)
    around(st, "top_choker", b, 660, 7, 4, tint(PLUM, 30, 0.08), "leather", inn=3, lo=80, step=1.0)
    p = first(b, 0, 660) + V(0, -4, 0)
    glow(st, "top_drop", lambda P: ell(P, p, (5.5, 3.6, 5.5)), tuple(p - 9), tuple(p + 9), 0.6)


def jacket(st, fine):
    """Silver, cropped above the belt, open; padded in rolls, a high collar that frames the jaw."""
    g = coat(SHELL, SLEEVE, 1.4, 52, seed=8)
    rolls = lambda P: 4.8 * (np.sqrt(np.sin((P[:, 2] + 0.10 * np.abs(P[:, 0]) - 8 * smooth01((P[:, 1] + 20) / 40)) / 15.5) ** 2 + 0.03) - 0.17) * smooth01((612 - P[:, 2]) / 26)
    puffy = lambda P: g(P) - rolls(P) + 1.3 * ridge(P, 46, 4, (0.8, 0.8, 1.6))
    f = shell_opening(puffy, SHELL, EDGES, 6.5)
    st.vol("top_cloth", f, (-272, -134, 366), (272, 134, 668), 1.45 / fine, holo(1), "foil", 2, 0.42)

    def collar(P):
        q = P - V(0, 10, 0)
        rho, a = np.hypot(q[:, 0], q[:, 1] * 1.02), np.arctan2(np.abs(q[:, 0]), -q[:, 1])
        top = 676 + 12 * smooth01((a - 0.5) / 1.3)
        r = 54 + 0.32 * (P[:, 2] - 636) + 4 * np.sin((P[:, 2] - 632) / 9)
        e = np.stack([np.abs(rho - r) - 6.0, np.abs(P[:, 2] - (top + 622) / 2) - (top - 622) / 2], 1) + 5
        d = np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - 5
        return np.maximum(d, np.where(P[:, 1] < 0, (22 + 0.42 * (P[:, 2] - 622) - np.abs(P[:, 0])) * 0.8, -99))
    st.vol("top_collar", collar, (-92, -86, 612), (92, 100, 696), 1.1 / fine, holo(5), "foil", 2, 0.4)
    b = closed(SHELL)
    hem = lambda P: np.maximum(np.maximum(b(P) - 6.5, -b(P) - 5), np.abs(P[:, 2] - 448) - 7.5)
    st.vol("top_hem", lambda P: np.maximum(hem(P), -np.maximum(poly(P[:, 0], P[:, 2], EDGES) - 1, P[:, 1] - 4)), (-130, -108, 436), (130, 108, 462), 1.0, tint(WHITE, 40, 0.03), "rubber", 1)
    for k, n in ((-1, "r"), (1, "l")):
        S = np.array(SLEEVE, float) * [k, 1, 1, 1]
        end, way = S[-1, :3], S[-1, :3] - S[-2, :3]
        way = way / np.linalg.norm(way)
        lead = np.r_[S, [[*(end + way * 40), 50]]]
        at = lambda P, end=end, way=way: (P - end) @ way
        tube = lambda P, lead=lead: curve(P, lead, 26)
        lo, hi = tuple(end - [66, 66, 34]), tuple(end + [66, 66, 74])
        st.vol("top_cuff_" + n, lambda P: np.maximum(np.maximum(tube(P) - 5.5, -(tube(P) + 6)), np.abs(at(P) + 6) - 9), lo, hi, 1.0, tint(WHITE, 40, 0.03), "rubber", 2)
        glow(st, "top_cuffray_" + n, lambda P: np.maximum(np.maximum(tube(P) - 6.4, -(tube(P) + 2)), np.abs(at(P) + 19) - 2.4), lo, hi, 0.9)


def belt(st, fine):
    b = closed(SUIT_ROWS)
    around(st, "top_belt", b, 404, 15, 8, tint(WHITE, 40, 0.03), "rubber", inn=3, round_=5, lo=130)
    p = first(b, 0, 404) + V(0, -11, 0)
    R = frame((0, -1, 0.05))
    st.vol("top_buckle", lambda P: disc(P, p, R, 20, 5, 3), tuple(p - 26), tuple(p + 26), 0.8, tint(GREY, 20, 0.03), "steel", 1)
    glow(st, "top_heart", lambda P: disc(P, p + V(0, -4, 0), R, 11, 4, 3), tuple(p - 18), tuple(p + 14), 0.7)


def leggings(st, fine):
    rows = [(150, 80, 6, 37, 38), (184, 78, 4, 42, 42), (222, 74, 1, 48, 50), (262, 68, 1, 54, 58), (300, 60, 2, 57, 65), (326, 52, 2, 53, 68), (352, 42, 3, 50, 62), (380, 34, 3, 42, 54)]

    def f(P):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = np.maximum(column(Q, rows, 2.15), 5 * smooth01((292 - P[:, 2]) / 30) - Q[:, 0])
        s = column(P, [(272, 0, 3, 62, 34), (286, 0, 3, 84, 52), (304, 0, 3, 98, 66), (326, 0, 3, 104, 77), (380, 0, 3, 100, 78), (412, 0, 3, 98, 77)], 2.35)
        return sun(d, s, 16)
    st.vol("bottom_cloth", f, (-140, -92, 146), (140, 94, 416), 1.5 / fine, tint(SUIT, 50, 0.10, 4), "leather", 2, 0.4)
    for k, n in ((-1, "r"), (1, "l")):
        d, bx = band([(k * 86, 366), (k * 96, 320), (k * 100, 270), (k * 98, 220), (k * 97, 176)], 2.4)
        laid(st, "bottom_ray_" + n, f, d, bx, 3.4, NEON, "neon", 2.6, step=0.8, deep=4)


def boots(st, fine):
    """White, to the middle of the shin, a plum strap at the ankle, a sole of light."""
    def upper(P, k):
        q = foot(P, k)
        d = sun(ell(q, (3, -44, 30), (56, 62, 41)), ell(q, (0, 14, 34), (46, 48, 42)), 20)
        d = sun(d, column(q, [(26, 0, 6, 45, 47), (70, 0, 4, 43, 44), (110, -2, 4, 44, 45), (168, -5, 3, 49, 50), (180, -5, 3, 50, 51)], 2.1), 18)
        d = ssub(d, column(q, [(150, -5, 3, 42, 43), (200, -5, 3, 44, 45)], 2.1), 2)
        d = d + 1.6 * bump(np.hypot((q[:, 0] - 2) / 40, (q[:, 1] + 40) / 46) * 40 - 40, 1.8) * (q[:, 2] > 30) * (q[:, 1] < -30)
        return np.maximum(d, 14 - q[:, 2])

    def flat(P, k, more=0.0):
        q = foot(P, k)
        return curve(np.c_[q[:, :2], 0 * q[:, 2]], [(3, -46, 0, 59 + more), (1, -8, 0, 52 + more), (0, 22, 0, 48 + more)], 8), q

    def slab(P, k, z0, z1, more=0.0, r=2.5):
        p, q = flat(P, k, more)
        e = np.stack([p, np.abs(q[:, 2] - (z0 + z1) / 2) - (z1 - z0) / 2], 1) + r
        return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(1), 0) - r
    for k, n in ((-1, "r"), (1, "l")):
        lo, hi = (min(k * 8, k * 176), -122, 8), (max(k * 8, k * 176), 80, 188)
        st.vol("shoes_boot_" + n, lambda P: upper(P, k), lo, hi, 1.3 / fine, tint(WHITE, 40, 0.03, 2), "rubber", 1, 0.4)
        st.vol("shoes_sole_" + n, lambda P: slab(P, k, 0, 9), (*lo[:2], -3), (*hi[:2], 14), 1.1, tint(GREY, 40, 0.04), "rubber", 1)
        glow(st, "shoes_ray_" + n, lambda P: slab(P, k, 8, 15, 0.8, 2), (*lo[:2], 4), (*hi[:2], 20), 1.0)
        st.vol("shoes_strap_" + n, lambda P: np.maximum(np.maximum(upper(P, k) - 4, -(upper(P, k) + 3)), np.abs(foot(P, k)[:, 2] - 84 + 0.12 * foot(P, k)[:, 1]) - 9), lo, hi, 1.0, tint(PLUM, 40, 0.08, 4), "leather", 1)
        st.vol("shoes_top_" + n, lambda P: np.maximum(np.maximum(upper(P, k) - 3.2, -(upper(P, k) + 3)), np.abs(foot(P, k)[:, 2] - 172) - 6), lo, hi, 1.0, tint(GREY, 40, 0.04, 4), "rubber", 1)


def nails(c, skin):
    """The hand's own colours, its nails varnished: where `hand_colour` made them pink."""
    k = c / np.maximum(c.sum(1, keepdims=True), 1e-6) - skin / skin.sum()
    return mix(c, 0.92 * smooth01((k[:, 0] - k[:, 2] - 0.07) / 0.035), rgb(150, 92, 196))


def hands(st, fine):
    for k, n in ((-1, "r"), (1, "l")):
        w, R = WRIST[k], HAND_R[k]
        st.vol("hand_" + n, lambda P: posed_hand(P, w, R, HAND * 0.94, k, pose="open"), tuple(w - [75, 75, 140]), tuple(w + [75, 75, 34]), 0.9, lambda v: nails(hand_colour(v, w, R, HAND * 0.94, rgb(*SKIN), k, "open"), rgb(*SKIN)), "toyskin", 2, 0.3)


# ---- the headset, in the head's frame
EAR = V(224, 34, -28)
LOOK = {k: frame((k * 0.975, -0.22, 0.02)) for k in (-1, 1)}                          # third axis: outwards, a little to the front


def headset(dome):
    """One outline for the whole band and its two discs, so that they flow into each other as on the photograph; the light runs all along that outline."""
    out = []
    A = np.array([0, 25, 45, 62, 78, 92, 104, 118], float)
    Z = np.array([86, 84, 75, 59, 34, 4, -22, -38], float)                              # the band's middle line, falling to the disc
    H = np.array([31, 31, 30, 28, 27, 29, 33, 33], float)
    slope = np.gradient(Z, A * 3.6)

    def outline(P):
        a = np.degrees(np.arctan2(np.abs(P[:, 0]), 34 - P[:, 1]))
        e = np.abs(P[:, 2] - np.interp(a, A, Z)) / np.sqrt(1 + np.interp(a, A, slope) ** 2) - np.interp(a, A, H)
        e = np.maximum(e, (a - 98) * 3.6)
        q = local(np.c_[np.abs(P[:, 0]), P[:, 1:]], EAR, LOOK[1])
        d = np.hypot(q[:, 0], q[:, 1]) - 68 + 0.7 * np.maximum(-q[:, 2] - 55, 0)
        return sun(e, d, 46)

    def plate(P, e, r0, half, round_):
        k = np.stack([e, np.abs(dome(P) - r0) - half], 1) + round_
        return np.linalg.norm(np.maximum(k, 0), axis=1) + np.minimum(k.max(1), 0) - round_
    box_ = ((-276, -204, -112), (276, 132, 134))
    white = lambda v: mix(tint(WHITE, 60, 0.02)(v), 0.55 * smooth01((outline(v) + 13) / 13), rgb(158, 214, 250))       # the light of the edges on the white
    out.append(("hat_band", lambda P: plate(P, outline(P) + 1.5, 15, 13, 9), *box_, 1.2, white, "rubber"))
    out.append(("hat_ray", lambda P: plate(P, np.abs(outline(P) - 0.6) - 3.1, 17, 8.0, 2.8), *box_, 0.95, NEON, "neon"))
    for k, n in ((-1, "r"), (1, "l")):
        c, R = EAR * [k, 1, 1], LOOK[k]
        c = c + R[:, 2] * 22

        def cup(P, c=c, R=R):                                                             # a dish with a ring round its button
            q = local(P, c, R)
            rho = np.hypot(q[:, 0], q[:, 1])
            top = 10 + 5 * np.sqrt(np.clip(1 - (rho / 60) ** 2, 0, 1)) - 4.5 * smooth01((45 - rho) / 3)
            return np.maximum(rho - 55, np.abs(q[:, 2]) - top) * 0.9
        out.append(("hat_disc_" + n, cup, tuple(c - 66), tuple(c + 66), 0.9, lambda v, c=c, R=R: mix(tint(WHITE, 60, 0.02)(v), 0.8 * (np.hypot(*local(v, c, R)[:, :2].T) < 46), rgb(*GREY)), "rubber"))
        out.append(("hat_button_" + n, lambda P, c=c, R=R: disc(P, c, R, 25, 14.5, 3), tuple(c - 32), tuple(c + 32), 0.8, tint((150, 148, 170), 12, 0.04), "steel"))

    def lens(P):
        a = np.degrees(np.arctan2(np.abs(P[:, 0]), 34 - P[:, 1]))
        low = 37 + 3 * np.cos(np.radians(a * 7))
        e = np.maximum(np.maximum(low - P[:, 2], P[:, 2] - 66), (a - 50) * 3.4)
        return plate(P, e, 13, 7, 5)
    out.append(("hat_lens", lens, (-190, -200, 26), (190, -20, 74), 0.95, lambda v: mix(np.repeat(rgb(*GLASS)[None], len(v), 0), 0.5 * smooth01((48 - v[:, 2]) / 8), rgb(112, 70, 160)), "lacquer"))
    return out


ITEMS = dict(suit=suit, jacket=jacket, belt=belt, leggings=leggings, boots=boots, hands=hands)

__all__ = ["ITEMS", "box", "headset"]
