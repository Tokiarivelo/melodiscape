"""Generation 2: the shield hero. Big cowled head, real eyes in the mask, mail shirt, belt, gloves with fingers, round shield.

~/.venvs/bpy/bin/python -m morpho.cast.gen2 - OUT.blend [--parts head,body,shield]     (from ai/)
No photograph of the source is stored: the design (cowl, letter, star, wings, belt, pack, shield) follows the earlier build.
"""
import argparse

import numpy as np

from .. import figure
from ..kit import V, bump, cone, curve, ell, mesh, noise, pchip, relax, smooth01, ssub, sun
from .stage import Stage, box, column, disc, frame, hand_colour, lathe, local, mix, posed_hand, rgb, ridge, ring, rot
from .toy import Toy, poly, star, surf

AT = V(0, -22, 770)
BLUE, RED, WHITE, BROWN = (46, 92, 204), (196, 26, 38), (240, 238, 236), (112, 78, 56)
FACE = Toy(((0, 22, 66), (250, 240, 246)), ((0, -26, -78), (208, 184, 128)), ((0, -150, -160), (58, 46, 36)), dict(x=98, a=50, b=44, r=66, iris=35),
           nose_z=-70, mouth_z=-122, mouth_w=44, ear=((226, 12, -28), 1.02), iris=(74, 124, 190))
EDGE = [(0, -84), (12, -80), (26, -92), (44, -98), (60, -66), (74, -8), (84, 34), (98, 42), (112, 22), (122, -50), (134, -128), (180, -150)]


def low(P):
    a = np.degrees(np.arctan2(np.abs(P[:, 0]), -(P[:, 1] - 22)))
    return pchip(*np.array(EDGE, float).T, a)


def cowl(P):
    x, z = np.abs(P[:, 0]), P[:, 2]
    d = np.minimum(FACE.bald(P), sun(FACE.bald(P), curve(np.c_[x, P[:, 1:]], [(0, FACE.ny + 4, -24, 8), (0, FACE.ny - 8, -66, 16)], 8), 24))
    e = low(P) - z
    d = d - 9 - 3.2 * bump(e + 5, 5)                                              # a rolled edge
    g = np.abs(x - 122 + 0.10 * z)
    d = d - 4.6 * np.sqrt(np.clip(1 - (g / 6) ** 2, 0, 1)) * smooth01((z - 58) / 14)          # piping, front to back
    d = d + 1.6 * bump(x, 1.8) * smooth01((z - 60) / 10) * (P[:, 1] > 40)                                   # the back seam
    o = FACE.opening(P)
    d = d - 3.0 * bump(o - 15, 4.5) * (P[:, 1] < -60)
    d = ssub(d, np.maximum(o - 10, P[:, 1] + 60), 3)
    d = np.maximum(d, e)
    return np.maximum(d, -(FACE.bald(P) + 1.5))


def letter(P):
    x, z = P[:, 0], P[:, 2] - 168
    out = poly(x, z, [(-22, 84), (22, 84), (66, -84), (32, -84), (22, -46), (-22, -46), (-32, -84), (-66, -84)])
    d2 = np.maximum(out, -poly(x, z, [(-14, -20), (14, -20), (0, 40)]))
    return -sun(-np.maximum(FACE.bald(P) - 20, 4 - FACE.bald(P)), -np.maximum(d2, P[:, 1]), 6)


def feathers(side):
    d = []
    for i in range(5):
        a = np.radians(24 + i * 19)
        ln = 128 - 15 * i
        o = V(0, np.cos(a), np.sin(a))
        o = o * [1, 1, 1] + [0.40, 0, 0]
        o /= np.linalg.norm(o)
        R = frame(o, (1, 0, 0))
        root = V(238 + 2 * i, 28 - 4 * i, 66 - 5 * i)
        d.append((root + o * ln * 0.5, R, ln * 0.56, 19 - i))

    def f(P):
        Q = P * [side, 1, 1]
        r = None
        for c, R, h, w in d:
            q = local(Q, c, R)
            t = q[:, 2] / h
            e = ell(q, (0, 0, 0), (w, 8, h)) if abs(R[0, 0]) < 0.5 else ell(q, (0, 0, 0), (8, w, h))
            u = q[:, 0] if abs(R[0, 0]) < 0.5 else q[:, 1]
            e = e + 1.4 * bump(u, 1.6) + 0.7 * np.maximum(np.sin((np.abs(u) * 0.8 + q[:, 2]) * 0.55), 0) * (np.abs(t) < 0.9)     # quill, barbs
            r = e if r is None else np.minimum(r, e)
        return sun(r, ell(Q, (240, 20, 62), (13, 26, 24)), 10)
    return f


TRUNK = [(322, 0, 4, 103, 83), (335, 0, 4, 104, 84), (365, 0, 2, 102, 82), (410, 0, 0, 108, 84), (460, 0, 0, 122, 92), (505, 0, 2, 124, 90), (540, 0, 6, 104, 76), (565, 0, 8, 70, 60), (590, 0, 8, 56, 52)]
ARMS = {-1: [(-112, 4, 512, 40), (-150, 6, 476, 40), (-184, 6, 420, 36), (-196, -30, 376, 33), (-200, -66, 352, 30)],
        1: [(112, 4, 512, 40), (152, 6, 476, 40), (188, 4, 420, 36), (208, -18, 372, 33), (218, -36, 338, 30)]}


def torso(P):
    x = np.abs(P[:, 0])
    Q = np.c_[x, P[:, 1:]]
    d = column(P, TRUNK, 2.2)
    d = sun(d, ell(Q, (48, -62, 478), (52, 34, 38)), 26)                          # chest
    d = sun(d, ell(Q, (52, 66, 490), (46, 26, 48)), 30)                           # shoulder blades
    d = d + 2.2 * bump(x, 7) * smooth01((P[:, 2] - 440) / 40)
    for s in ARMS:
        d = sun(d, curve(P, ARMS[s][:3], 12), 20)
    top = smooth01((P[:, 2] - 408 - 14 * bump(P[:, 0], 60)) / 3)
    a = np.arctan2(P[:, 0], -P[:, 1]) * 92
    r = np.floor(P[:, 2] / 15)
    m = np.hypot(((a / 19 + 0.5 * (r % 2)) % 1 - 0.5) * 19, (P[:, 2] % 15) - 16)
    d = d - top * 2.6 * smooth01((14 - m) / 7) * smooth01((np.hypot(P[:, 0], P[:, 2] - 478) - 46) / 8 + (P[:, 1] > 0)) * smooth01((230 - np.abs(P[:, 0])) / 30)               # mail: overlapping scales
    return d - 1.6 * bump(P[:, 2] - 408 - 14 * bump(P[:, 0], 60), 4)


def torso_colour(v):
    c = np.repeat(rgb(*BLUE)[None], len(v), 0) * (1 + 0.06 * noise(v, 60, 2))[:, None]
    a = np.degrees(np.arctan2(v[:, 0], -v[:, 1]))
    low_ = v[:, 2] < 408 + 14 * bump(v[:, 0], 60) - 2
    k = np.floor((a + 7.5) / 15) % 2 == 0
    low_ &= np.abs(v[:, 0]) < 125
    mix(c, low_ & k, rgb(*RED))
    return mix(c, low_ & ~k, rgb(*WHITE))


def arms(P):
    d = np.minimum(*[curve(P, ARMS[s], 24) for s in ARMS])
    return d - 1.8 * ridge(P, 60, 5, (0.8, 0.8, 1.3)) * bump(P[:, 2] - 428, 36)


def gauntlet(s):
    a, b = V(*ARMS[s][3][:3]), V(*ARMS[s][4][:3])
    ax = (b - a) / np.linalg.norm(b - a)
    R = frame(-ax)
    return b + ax * 6, R


def cuff(P, s):
    c, R = gauntlet(s)
    q = local(P, c, R)
    r = np.hypot(q[:, 0], q[:, 1])
    w = 33 + 12 * smooth01(q[:, 2] / 64)
    d = np.maximum(np.abs(r - w) - 4.5, np.maximum(-q[:, 2] - 6, q[:, 2] - 62))
    return sun(d, ring(P, c + R[:, 2] * 62, R, 45, 6), 3)


def glove(P, s):
    c, R = gauntlet(s)
    return posed_hand(P, c + R[:, 2] * 4, R, 1.30, s, s > 0)


LEGS = [(300, 54, 6, 58, 66), (270, 56, 5, 57, 64), (220, 58, 2, 52, 57), (170, 60, 2, 47, 50), (130, 62, 4, 41, 44), (90, 62, 6, 36, 38)]


def legs(P):
    Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    d = sun(column(Q, LEGS, 2.1), column(P, [(262, 0, 8, 88, 74), (300, 0, 6, 104, 82), (345, 0, 4, 102, 82)], 2.2), 14)
    d = sun(d, ell(Q, (60, -40, 196), (30, 18, 26)), 22)                          # knee
    return d - 2.6 * ridge(P, 70, 21, (0.7, 0.7, 1.6)) * smooth01((280 - P[:, 2]) / 40)


def boot(P, s):
    q = local(P * [s, 1, 1], (62, 4, 0), rot(z=9))
    d = ell(q, (4, -62, 34), (47, 54, 40))
    d = sun(d, cone(q, (2, -30, 44), (0, 6, 78), 40, 43), 20)
    d = sun(d, ell(q, (0, 26, 40), (43, 44, 46)), 20)
    d = sun(d, column(q, [(50, 0, 2, 46, 50), (100, 0, 2, 47, 50), (138, 0, 0, 52, 54)], 2.0), 12)
    d = np.maximum(d, 15 - q[:, 2])
    d = d + 1.6 * bump(q[:, 1] + 58 - 0.006 * q[:, 0] ** 2, 2.0) * (q[:, 2] > 15)                          # toe cap seam
    d = d - 1.8 * ridge(q, 50, 8, (0.6, 1, 1.6)) * bump(q[:, 2] - 82, 18)
    return d


def sole(P, s):
    q = local(P * [s, 1, 1], (62, 4, 0), rot(z=9))
    f = np.c_[q[:, :2], 0 * q[:, 2]]
    p = curve(f, [(4, -66, 0, 49), (3, -20, 0, 45), (0, 30, 0, 44)], 9)
    d = np.stack([p + 4, np.abs(q[:, 2] - 9) - 9 + 4], 1)
    return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - 4 + 1.0 * bump(q[:, 2] - 11, 1.2)


SHIELD, SR = V(-252, -156, 332), frame((-0.50, -0.86, 0.06))
SR = np.stack([SR[:, 0], SR[:, 1], SR[:, 2]], 1)
RAD = 168


def shield_solid():
    out = [(r, 40 * (1 - (r / RAD) ** 2)) for r in np.linspace(RAD, 0.5, 110)]
    inn = [(r, 40 * (1 - (r / RAD) ** 2) - 9) for r in np.linspace(0.5, RAD - 5, 40)]
    return lathe(inn + [(RAD - 1, -6), (RAD + 2, -3)] + out, SHIELD, 220, SR)


def shield_colour(v):
    q = local(v, SHIELD, SR)
    r = np.hypot(q[:, 0], q[:, 1])
    c = np.repeat(rgb(*RED)[None], len(v), 0)
    mix(c, smooth01((132 - r) / 1.5), rgb(*WHITE))
    mix(c, smooth01((96 - r) / 1.5), rgb(*RED))
    mix(c, smooth01((61 - r) / 1.5), rgb(*BLUE))
    back = q[:, 2] < 40 * (1 - (r / RAD) ** 2) - 5
    return mix(c, back, rgb(120, 122, 128)) * (1 + 0.05 * np.sin(r * 2.4))[:, None]


def build(_, out, parts=(), fine=1.0, curls=1.0):
    st = Stage(parts)
    at = lambda v: v + AT
    if st.want("head"):
        v, f = mesh(FACE.skin_field, (-300, -300, -215), (300, 290, 330), 1.9 / fine)
        v = relax(v, f, 2)
        figure.add("head", at(v), f, FACE.colour(v, None), "skin")
        for s, n in ((-1, "r"), (1, "l")):
            b = FACE.ball * [s, 1, 1]
            v, f = mesh(lambda P: FACE.eyeball(P, s), tuple(b - 76), tuple(b + 76), 1.2)
            figure.add("eye_" + n, at(v), f, FACE.eye_colour(v, s), "eye")
            v, f = mesh(feathers(s), *[tuple(sorted((s * 215, s * 330))[i:i + 1]) + t for i, t in ((0, (-20, 10)), (1, (185, 230)))], 1.3)
            figure.add("wing_" + n, at(v), f, rgb(*WHITE), "paint")
        v, f = mesh(cowl, (-290, -310, -170), (290, 300, 345), 1.9 / fine)
        figure.add("cowl", at(relax(v, f, 5)), f, rgb(*BLUE) * (1 + 0.04 * noise(v, 70, 2))[:, None], "paint")
        v, f = mesh(letter, (-80, -290, 70), (80, -60, 265), 1.2)
        figure.add("letter", at(relax(v, f, 1)), f, rgb(*WHITE), "paint")
        st.say("head")
    if st.want("body"):
        st.vol("torso", torso, (-250, -130, 296), (250, 125, 600), 1.4 / fine, torso_colour, "cotton", 2, 0.5)
        st.vol("star", lambda P: -sun(-np.maximum(torso(P) - 9, -4 - torso(P)), -np.maximum(poly(P[:, 0], P[:, 2], star(0, 478, 46)), P[:, 1]), 5),
               (-60, -150, 420), (60, 0, 535), 1.0, rgb(*WHITE), "paint", 1)
        st.vol("arms", arms, (-250, -110, 320), (265, 60, 565), 1.5, lambda v: rgb(*BLUE) * (1 + 0.06 * noise(v, 60, 2))[:, None], "cotton")
        for s, n in ((-1, "r"), (1, "l")):
            c, R = gauntlet(s)
            st.vol("hand_" + n, lambda P: glove(P, s), tuple(c - 135), tuple(c + 60), 1.2, rgb(*RED), "leather", 2, 0.5)
            st.vol("cuff_" + n, lambda P: cuff(P, s), tuple(c - 90), tuple(c + 100), 1.2, rgb(176, 20, 32), "leather")
            lo, hi = (min(s * 0, s * 140), -125, -4), (max(s * 0, s * 140), 85, 160)
            st.vol("boot_" + n, lambda P: boot(P, s), lo, hi, 1.3, lambda v: rgb(98, 60, 44) * (1 + 0.08 * noise(v, 40, 3))[:, None], "leather", 2, 0.5)
            st.vol("sole_" + n, lambda P: sole(P, s), lo, hi, 1.3, rgb(44, 34, 30), "rubber")
            Rb = rot(z=9 * s)
            st.vol("bootcuff_" + n, lambda P: np.minimum(ring(P * [s, 1, 1], (62, 4, 138), rot(4, 0), 50, 9, 0.8), ring(P * [s, 1, 1], (62, 4, 122), rot(4, 0), 49, 8, 0.8)), lo, (hi[0], hi[1], 165), 1.2, rgb(*RED), "leather")
        st.vol("legs", legs, (-130, -100, 86), (130, 105, 350), 1.5, lambda v: rgb(*BLUE) * (1 + 0.06 * noise(v, 60, 4))[:, None], "cotton")
        belt = lambda P: np.maximum(np.abs(column(P, [(310, 0, 5, 108, 88), (365, 0, 4, 109, 89)], 2.2)) - 5, np.abs(P[:, 2] - 334) - 17)
        st.vol("belt", lambda P: belt(P) - 1.2 * bump(np.abs(P[:, 2] - 334) - 13, 1.5), (-130, -110, 310), (130, 110, 358), 1.2, rgb(*BROWN), "leather", 1)

        def pouches(P):
            d = None
            for a in (-128, -82, -46, 46, 82, 128):
                t = np.radians(a)
                n = V(np.sin(t), -np.cos(t), 0)
                c = V(np.sin(t) * 117, -np.cos(t) * 96 + 4, 330)
                R = frame((0, 0, 1), tuple(n))
                R = np.stack([np.cross(n, V(0, 0, 1)), -n, V(0, 0, 1)], 1)
                e = np.minimum(box(P, c, (17, 11, 21), 6, R), box(P, c + n * 1.5 + [0, 0, 11], (18.5, 12, 11), 5, R))
                e = np.minimum(e, disc(P, c + n * 14 + [0, 0, 5], frame(n), 3.4, 2, 1))
                d = e if d is None else np.minimum(d, e)
            return d
        st.vol("pouches", pouches, (-150, -125, 300), (150, 130, 366), 1.1, rgb(126, 88, 62), "leather", 1, 0.5)
        y = surf(belt, 0, 334)
        st.vol("buckle", lambda P: np.minimum(ssub(box(P, (0, y - 4, 334), (29, 6, 21), 4), box(P, (0, y - 9, 334), (19, 6, 12), 2), 1.5), box(P, (0, y - 6, 334), (12, 3, 6), 2)),
               (-36, y - 16, 306), (36, y + 6, 362), 0.8, rgb(236, 236, 236), "paint", 1)
        st.vol("pack", lambda P: np.minimum(box(P, (0, 116, 470), (52, 27, 44), 13), np.minimum(box(P, (0, 121, 496), (55, 28, 22), 11), box(P, (0, 147, 474), (8, 4, 20), 3))),
               (-70, 80, 415), (70, 160, 525), 1.2, lambda v: rgb(116, 82, 60) * (1 + 0.08 * noise(v, 40, 3))[:, None], "leather")
        for s, n in ((-1, "r"), (1, "l")):
            p = []
            for x, z, front in ((46, 505, 0), (58, 540, 0), (62, 566, 0), (58, 574, 1), (60, 548, 2), (66, 500, 2), (74, 452, 2), (80, 400, 2), (80, 352, 2)):
                q = np.array([[s * x, y_, z] for y_ in (np.arange(0, 140, 1.0) if front == 0 else np.arange(0, -160, -1.0))], float)
                d = torso(q)
                k = np.flatnonzero(d > 3)
                p.append([s * x, 6, z + 6] if front == 1 else q[k[0]] if len(k) else q[-1])
            st.vol("strap_" + n, lambda P: curve(P, np.c_[np.array(p), np.full(len(p), 6.5)], 40), (-105, -130, 335), (105, 130, 600), 1.2, rgb(*BROWN), "leather")
        st.say("body")
    if st.want("shield"):
        st.solid("shield", shield_solid(), shield_colour, "paint")

        def emblem(P):
            q = local(P, SHIELD, SR)
            h = 40 * (1 - (q[:, 0] ** 2 + q[:, 1] ** 2) / RAD ** 2)
            return -sun(-np.maximum(q[:, 2] - h - 5, h - 3 - q[:, 2]), -poly(q[:, 0], q[:, 1], star(0, 0, 57, 0.40)), 3)
        st.vol("shield_star", emblem, tuple(SHIELD - 75), tuple(SHIELD + 75), 1.0, rgb(*WHITE), "paint", 1)
        st.vol("grip", lambda P: np.minimum(*[curve(local(P, SHIELD, SR), [(x, -44, 26, 6), (x, -26, 2, 7), (x, 0, -8, 7), (x, 26, 2, 7), (x, 44, 26, 6)], 16) for x in (-34, 34)]),
               tuple(SHIELD - 80), tuple(SHIELD + 80), 1.2, rgb(*BROWN), "leather")
        st.say("shield")
    st.save(out, {"face": (0, 2, (0, -100, 770), 480, 0.95), "head": (0, 2, (0, 0, 820), 620, 0.95), "head_quarter": (38, 3, (0, 0, 820), 620, 0.95),
                  "head_side": (90, 2, (0, 20, 820), 620, 0.95), "torso": (0, 4, (0, -40, 430), 360, 1.35), "hand": (30, 4, (205, -40, 320), 240, 0.95), "arms": (30, 6, (0, -40, 420), 420, 1.25),
                  "shield": (-28, 6, (-200, -100, 340), 420, 1.0), "shoes": (24, 12, (0, -20, 80), 260, 1.4), "pack": (160, 8, (0, 60, 440), 380, 1.2)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sheet")
    ap.add_argument("out")
    ap.add_argument("--parts", default="")
    ap.add_argument("--fine", type=float, default=1.0)
    ap.add_argument("--curls", type=float, default=1.0)
    a = ap.parse_args()
    build(a.sheet, a.out, [p for p in a.parts.split(",") if p], a.fine, a.curls)
