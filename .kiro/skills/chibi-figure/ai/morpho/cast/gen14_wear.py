"""What Sakamanga wears (generation 14): one fleece suit from the neck to the ankles, paws at the hands and the feet. Loose parts named `<slot>_<piece>`, as `gen12_wear`.
Read on the drawing: half widths of the suit row by row; its depth is TripoSR's (she is as deep as wide at the belly)."""
import numpy as np

from ..kit import V, bump, curve, ell, noise, pchip, sint, smooth01, ssub, sun
from .gen12_wear import first
from .gen14 import fluff
from .stage import column, frame, local, mix, rgb, ring
from .toy import poly

BLUE, DEEP, CREAM, PAD, CLAW = (180, 202, 234), (136, 165, 218), (244, 241, 238), (166, 172, 196), (236, 226, 216)
HANG = np.array([(92, 3, 598, 58), (146, 1, 532, 61), (198, -3, 464, 68), (240, -8, 408, 77), (262, -11, 379, 78)], float)       # the arm's middle line, shoulder to the end of the sleeve
WIDE = np.array([(92, 3, 612, 58), (176, 2, 624, 62), (262, 0, 630, 70), (334, -2, 630, 77), (372, -3, 630, 78)], float)       # as the drawing holds it
BODY = [(238, 0, -4, 164, 122), (300, 0, -6, 177, 132), (350, 0, -5, 173, 128), (414, 0, -2, 162, 118), (470, 0, 1, 149, 106), (516, 0, 4, 138, 96), (560, 0, 5, 121, 84), (600, 0, 6, 98, 68), (630, 0, 8, 72, 56), (662, 0, 10, 48, 46)]
LEG = [(176, 85, 0, 50, 52), (186, 86, 0, 68, 70), (206, 88, -3, 84, 90), (244, 88, -6, 91, 108), (290, 80, -6, 92, 118), (326, 72, -5, 74, 98), (352, 66, -4, 34, 54)]


def trunk(P):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    d = sun(column(P, BODY, 2.25), column(Q, LEG, 2.2), 14)
    gap = 5 * smooth01((292 - P[:, 2]) / 40) - Q[:, 0] - 60 * smooth01((P[:, 2] - 262) / 26)      # between the legs only: a gap that stays 0 at x = 0 above them cut the belly with a black line
    return np.maximum(d, gap * 0.9)


def way(arm, k):
    """A sleeve's end: its middle, and which way it looks."""
    a = arm * [k, 1, 1, 1]
    n = a[-1, :3] - a[-2, :3]
    return a, n / np.linalg.norm(n)


def sleeve(P, arm, k):
    a, n = way(arm, k)
    d = curve(P, np.r_[a, [np.r_[a[-1, :3] + n * 60, a[-1, 3]]]], 24)
    return sint(d, (P - a[-1, :3]) @ n, 34)


def suit(arm):
    def f(P):
        d = trunk(P)
        for k in (-1, 1):
            d = sun(d, sleeve(P, arm, k), 14)
        d = d + 1.5 * bump(P[:, 0], 3.2) * (P[:, 1] < -30) * (P[:, 2] > 236) * (P[:, 2] < 610)       # the opening down the front
        return fluff(d, P, 0.7, 14, 3)
    return f


def along(v, arm):
    """How far down the arm a point is, 0 at the shoulder, 1 at the end of the sleeve; 0 on the trunk."""
    a = arm * [1, 1, 1, 1]
    Q = np.c_[np.abs(v[:, 0]), v[:, 1:]]
    d = a[-1, :3] - a[0, :3]
    t = np.clip((Q - a[0, :3]) @ d / (d @ d), 0, 1.1)
    near = np.linalg.norm(Q - a[0, :3] - t[:, None] * d, axis=1) < 96
    return t * near * (trunk(v) > -4 + 0 * t)


def suit_colour(arm):
    def f(v):
        c = np.repeat(rgb(*BLUE)[None], len(v), 0)
        mix(c, smooth01((400 - v[:, 2]) / 170), rgb(*DEEP))
        pale = np.exp(-(np.abs(v[:, 0]) / 84) ** 2.6) * smooth01((v[:, 2] - 292) / 130) * smooth01((40 - v[:, 1]) / 60)
        mix(c, 0.95 * pale, rgb(*CREAM))
        mix(c, smooth01((along(v, arm) - 0.30) / 0.34), rgb(*CREAM))
        mix(c, 0.42 * np.exp(-(v[:, 0] / 2.4) ** 2) * (v[:, 1] < -30) * (v[:, 2] < 600), rgb(150, 164, 196))      # the seam of the opening
        return c * (1 + 0.05 * noise(v, 13, 3) + 0.04 * noise(v, 60, 5))[:, None]
    return f


def fur(seed, much=0.06, col=CREAM):
    return lambda v: np.repeat(rgb(*col)[None], len(v), 0) * (1 + much * noise(v, 12, seed))[:, None]


def collar(st, fine):
    """Two soft lobes that close on the badge."""
    half = np.array([(0, -100, 618, 15), (30, -98, 626, 21), (62, -80, 646, 24), (88, -42, 668, 24), (92, 8, 684, 24), (66, 56, 690, 23), (0, 78, 692, 23)], float)
    f = lambda P: fluff(np.minimum(curve(P, half, 26), curve(P, half * [-1, 1, 1, 1], 26)), P, 1.3, 13, 7)
    st.vol("top_collar", f, (-124, -130, 594), (124, 110, 722), 1.4 / fine, fur(7), "cotton", 0, 0.35)


CAT = np.array([(-33, 12), (-31, 40), (-14, 28), (0, 29), (14, 28), (31, 40), (33, 12), (35, -4), (26, -21), (0, -28), (-26, -21), (-35, -4)], float)


def badge(st, fine):
    c = V(0, -118, 664)
    from .traced import closed, line
    out = closed([CAT[0], CAT[1], CAT[1], CAT[2], CAT[3], CAT[4], CAT[5], CAT[5], *CAT[6:]], 120)
    face = lambda P: poly(P[:, 0], P[:, 2] - c[2], out)
    lean = lambda P: P[:, 1] - c[1] - 0.10 * (P[:, 2] - c[2])

    def f(P):
        e = face(P)
        return np.maximum(np.abs(lean(P)) - 3.5 - 6 * np.sqrt(np.clip(1 - (1 - np.clip(-e / 16, 0, 1)) ** 2, 0, 1)), e) * 0.85

    def paint(v):
        q = np.c_[v[:, 0], v[:, 2] - c[2]]
        k = np.repeat(rgb(214, 216, 224)[None], len(v), 0) * (1 + 0.05 * noise(v, 9, 1))[:, None]
        for s in (-1, 1):
            mix(k, smooth01((3.9 - np.hypot(q[:, 0] - s * 13, q[:, 1] - 2)) / 1.2), rgb(40, 42, 56))
            mix(k, 0.75 * smooth01((7 - np.hypot(q[:, 0] - s * 21, q[:, 1] + 7)) / 4), rgb(240, 180, 182))
            mix(k, 0.7 * smooth01((6 - np.hypot((q[:, 0] - s * 26) * 1.2, (q[:, 1] - 27) * 0.7)) / 3), rgb(240, 180, 182))
        w = line(q, [(-8, -8), (-4, -11), (0, -8), (4, -11), (8, -8)], 0.7)
        mix(k, smooth01((0.8 - w) / 0.9), rgb(70, 72, 92))
        return mix(k, smooth01((2.4 - np.hypot(q[:, 0], q[:, 1] + 5)) / 1), rgb(214, 130, 138))
    st.vol("top_badge", f, (-40, -138, 630), (40, -96, 710), 0.7, paint, "cotton", 1)
    p = V(0, -122, 607)
    st.vol("top_pom", lambda P: fluff(ell(P, p, (29, 28, 29)), P, 1.7, 8, 4), tuple(p - 38), tuple(p + 38), 1.1, fur(4, 0.10), "cotton", 0)


def hip(st, name, field, d2, c, high, col, round_, step):
    """A cushion laid on the side of the belly: cut to the place around it, where a drawing's outline is not stretched along the flank."""
    p = first(field, c[0], c[1])

    def f(P):
        e, b = d2(P), field(P)
        t = np.clip(-e / round_, 0, 1)
        d = np.maximum(np.maximum(b - high * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)), -b - 4), e * 0.8)
        return np.maximum(d, np.linalg.norm(P - p, axis=1) - 74)
    st.vol(name, f, tuple(p - 72), tuple(p + 72), step, col, "cotton", 1)


def pockets(st, fine):
    """A paw on each hip: a cushion, its pad and three beans."""
    for s, n in ((-1, "r"), (1, "l")):
        c, a = V(s * 122, 392), s * 0.14
        u = lambda P: (P[:, 0] - c[0]) * np.cos(a) * s - (P[:, 2] - c[1]) * np.sin(a) * s
        w = lambda P: (P[:, 2] - c[1]) * np.cos(a) + (P[:, 0] - c[0]) * np.sin(a)
        oval = lambda P, x, z, rx, rz: (np.hypot((u(P) - x) / rx, (w(P) - z) / rz) - 1) * min(rx, rz)
        d = lambda P: np.minimum(sun(oval(P, 0, -8, 31, 36), oval(P, 2, 22, 27, 18), 10), np.min([oval(P, x, z, 10.5, 13) for x, z in ((-19, 33), (1, 42), (21, 33))], 0))
        box = ((c[0] - 44, c[1] - 56), (c[0] + 44, c[1] + 66))
        hip(st, "top_pocket_" + n, trunk, d, c, 11, fur(9 + s), 9, 1.2)
        over = lambda P: trunk(P) - 10
        beans = lambda P: np.min([oval(P, 0, -10, 17, 15), *[oval(P, x, z, 6.5, 8) for x, z in ((-16, 14), (1, 21), (18, 14))]], 0)
        hip(st, "top_bean_" + n, over, beans, c, 4.5, rgb(*PAD), 5, 0.9)


def ribs(st, fine):
    for s, n in ((-1, "r"), (1, "l")):
        def f(P):
            q = P - V(s * 85, 0, 0)
            d = column(P, [(110, s * 84, 2, 48, 50), (150, s * 85, 1, 50, 52), (190, s * 85, 0, 55, 57), (202, s * 85, 0, 52, 54)], 2.0)
            return d + 1.7 * np.sin(np.arctan2(q[:, 1], q[:, 0]) * 26) + 2.2 * bump(P[:, 2] - 164, 3)
        st.vol("top_rib_" + n, f, (s * 85 - 66, -66, 106), (s * 85 + 66, 70, 206), 1.1 / fine, lambda v: np.repeat(rgb(150, 180, 230)[None], len(v), 0), "cotton", 1, 0.45)


def boots(st, fine):
    """Cat feet: four toes, a claw on each, a cuff folded with a notch in front; a string and a small ball round the ankle."""
    toes = ((-49, -72, 30, 23), (-17, -92, 32, 25), (17, -93, 32, 25), (49, -74, 30, 23))
    for s, n in ((-1, "r"), (1, "l")):
        at = lambda P: np.c_[s * P[:, 0] - 80, P[:, 1:]]

        def f(P):
            q = at(P)
            d = sun(ell(q, (0, -20, 38), (69, 78, 48)), ell(q, (0, 34, 34), (56, 48, 44)), 18)
            for x, y, z, r in toes:
                d = sun(d, ell(q, (x, y, z), (r, r + 3, r + 3)), 7)
            d = sun(d, column(q, [(50, 0, 6, 54, 56), (92, 0, 4, 60, 60), (134, 1, 2, 66, 66), (143, 1, 2, 64, 64)], 2.2), 12)
            d = ssub(d, column(q, [(110, 1, 1, 51, 53), (160, 1, 1, 53, 55)], 2.0), 3)
            d = ssub(d, np.maximum((np.abs(q[:, 0]) * 0.86 + 118 - q[:, 2]) * 0.75, q[:, 1]), 5)
            d = d + 2.6 * bump(q[:, 2] - 88 - 5 * np.cos(q[:, 0] / 30), 4)
            return fluff(np.maximum(d, 1 - P[:, 2]), P, 0.6, 15, 5)
        x0, x1 = sorted((s * 4, s * 158))
        st.vol("shoes_boot_" + n, f, (x0, -132, -2), (x1, 92, 154), 1.4 / fine, fur(5), "cotton", 0, 0.45)
        claw = lambda P: np.min([curve(at(P), [(x, y - r + 1, z + 2, 7), (x, y - r - 7, z - 9, 6), (x, y - r - 8, z - 20, 1.5)], 8) for x, y, z, r in toes], 0)
        st.vol("shoes_claw_" + n, claw, (x0, -136, 2), (x1, -80, 46), 0.9, rgb(*CLAW), "lacquer", 1)
        c = V(s * 141, -28, 128)
        R = frame(V(0.35 * s, -0.94, 0.1))
        st.vol("shoes_string_" + n, lambda P: ring(P, c, R, 20, 3.2), tuple(c - 28), tuple(c + 28), 0.9, rgb(196, 208, 236), "cotton", 1)
        b = V(s * 168, -34, 100)
        st.vol("shoes_ball_" + n, lambda P: fluff(ell(P, b, (24, 24, 24)), P, 1.5, 7, 2), tuple(b - 32), tuple(b + 32), 1.0, fur(2, 0.12, (166, 184, 222)), "cotton", 0)


def paws(arm):
    """Four toes, a thumb, claws; the pads on the side of the palm."""
    def make(st, fine):
        for k, n in ((-1, "r"), (1, "l")):
            a, d = way(arm, k)
            back = V(k, -0.35, 0) if arm is HANG else V(0, -0.35, 1)                    # which way the back of the hand looks
            x = back - d * (back @ d)
            x /= np.linalg.norm(x)
            R = np.stack([np.cross(x, d) * k, x, d], 1)                                 # side (the thumb's is +), back, fingers
            c = a[-1, :3] + d * 6
            toes = ((-29, 0, 54, 15.5), (-10, 2, 63, 16.5), (11, 2, 63, 16.5), (30, 0, 54, 15.5))

            def f(P):
                q = local(P, c, R)
                e = sun(ell(q, (0, 0, 26), (42, 34, 40)), ell(q, (0, 0, -16), (38, 34, 34)), 14)
                for u, w, z, r in toes:
                    e = sun(e, ell(q, (u, w, z), (r, r, r + 3)), 5)
                e = sun(e, curve(q, [(28, -6, 8, 15), (48, -9, 20, 14.5), (56, -9, 32, 13)], 8), 6)
                return fluff(e, P, 0.5, 14, 6)

            def paint(v):
                q = local(v, c, R)
                m = fur(6)(v)
                below = smooth01((-q[:, 1] - 4) / 6)
                for u, w, z, r in ((0, 0, 24, 19), (-28, 0, 56, 8), (-10, 0, 65, 8.5), (11, 0, 65, 8.5), (29, 0, 56, 8), (54, 0, 34, 7)):
                    mix(m, below * smooth01((r - np.hypot(q[:, 0] - u, (q[:, 2] - z) * (1.25 if r > 10 else 1))) / 3), rgb(*PAD))
                return m
            st.vol("hand_" + n, f, tuple(c - 92), tuple(c + 92), 1.1 / fine, paint, "cotton", 1, 0.35)
            nail = lambda P: np.min([curve(local(P, c, R), [(u, w + 3, z + r - 2, 5), (u, w + 3, z + r + 5, 3.8), (u, w - 1, z + r + 12, 0.9)], 6) for u, w, z, r in toes], 0)
            st.vol("gloves_claw_" + n, nail, tuple(c - 104), tuple(c + 104), 0.9, rgb(*CLAW), "lacquer", 1)
    return make


def items(wide=False):
    arm = WIDE if wide else HANG
    low, high = -(arm[:, 0].max() + 96), arm[:, 0].max() + 96
    return dict(suit=lambda st, fine: st.vol("top_cloth", suit(arm), (low, -160, 168), (high, 150, 730), 1.9 / fine, suit_colour(arm), "cotton", 1, 0.4), collar=collar, badge=badge, pockets=pockets, ribs=ribs, boots=boots, paws=paws(arm))


__all__ = ["HANG", "first", "items", "pchip", "trunk"]
