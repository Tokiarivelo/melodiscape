"""Forearm and hand from their bones: carpus, metacarpals, three phalanges a finger, thumb, pads, nails, creases."""
import numpy as np
from .cloth import CX
from .kit import bump, cone, curve, ell, noise, smooth01, sun
from .paint import srgb, to_linear

# joints and radii (x from the body's axis outwards, y depth, z up): knuckle, two joints, tip. The fist is half open.
FINGERS = [[(177, -21, 268, 10.5), (178, -25, 249, 9.4), (163, -27, 236, 8.6), (147, -25, 236, 7.4)],
           [(181, -7, 265, 10.8), (181, -9, 244, 9.8), (165, -10, 229, 8.8), (147, -9, 231, 7.6)],
           [(180, 7, 266, 10.4), (179, 7, 246, 9.4), (163, 7, 233, 8.5), (147, 7, 236, 7.3)],
           [(175, 19, 270, 9.4), (173, 21, 254, 8.3), (159, 21, 243, 7.5), (147, 20, 246, 6.6)]]
THUMB = [(158, -20, 303, 13), (148, -31, 283, 11), (141, -36, 266, 9.4), (138, -36, 254, 7.8)]


# the closed fist: fingertips tucked in the palm, the thumb laid across them
FIST = [[(177, -21, 268, 10.8), (179, -25, 246, 9.8), (160, -28, 240, 9.0), (155, -24, 258, 8.0)],
        [(181, -7, 266, 11.0), (182, -9, 243, 10.0), (162, -10, 236, 9.2), (156, -8, 255, 8.0)],
        [(180, 7, 266, 10.6), (180, 7, 244, 9.7), (161, 7, 238, 8.9), (156, 7, 256, 7.8)],
        [(175, 19, 269, 9.6), (174, 21, 251, 8.6), (158, 21, 245, 7.9), (155, 19, 259, 7.0)]]
FIST_THUMB = [(156, -20, 303, 13.5), (145, -36, 283, 11.4), (151, -43, 263, 10), (166, -41, 252, 8.6)]

# an open hand at rest: long enough to be seen as five fingers, bent a little; the pose from which a rig closes them
OPEN = [[(177, -22, 268, 10.6), (181, -27, 247, 9.7), (177, -29, 229, 8.9), (170, -29, 214, 7.7)],
        [(181, -8, 265, 10.9), (184, -10, 242, 10.0), (179, -11, 222, 9.1), (171, -11, 206, 7.9)],
        [(180, 7, 266, 10.5), (182, 8, 244, 9.6), (177, 9, 225, 8.7), (169, 9, 210, 7.6)],
        [(175, 20, 270, 9.5), (177, 24, 252, 8.5), (173, 26, 236, 7.7), (166, 26, 223, 6.9)]]
OPEN_THUMB = [(158, -20, 303, 13), (149, -34, 285, 11.2), (144, -42, 268, 9.8), (142, -45, 253, 8.2)]


def _q(P):
    return np.stack([np.abs(P[:, 0] - CX), P[:, 1], P[:, 2]], 1)


def skin(P, fingers=FINGERS, thumb=THUMB):
    Q = _q(P)
    d = curve(Q, [(160, -4, 402, 27), (161, -5, 372, 26.5), (163, -6, 340, 23.5), (164.5, -6, 316, 20)], 10)
    d = sun(d, ell(Q, (170, -2, 284), (18.5, 28, 27)), 14)                         # carpus and back of the hand
    d = sun(d, ell(Q, (156, -12, 291), (12, 14, 18)), 12)                          # the thumb's pad
    d += 1.0 * bump(Q[:, 2] - 316 - 0.10 * (Q[:, 0] - 164), 2.0)                   # a toddler's wrist crease
    f = None
    for J in fingers:
        e = None
        for a, b in zip(J[:-1], J[1:]):
            c = cone(Q, a[:3], b[:3], a[3], b[3])
            e = c if e is None else sun(e, c, 3.0)
        f = e if f is None else sun(f, e, 0.6)                                    # fingers touch, they do not melt
    d = sun(d, f, 5)
    t = None
    for a, b in zip(thumb[:-1], thumb[1:]):
        c = cone(Q, a[:3], b[:3], a[3], b[3])
        t = c if t is None else sun(t, c, 4)
    d = sun(d, t, 6)
    for J in fingers:                                                              # dimples of the knuckles, creases
        k = np.array(J[0][:3]) + [9, 0, 5]
        d += 1.2 * bump(np.linalg.norm(Q - k, axis=1), 6)
    for c, r in nails(fingers, thumb):
        d = np.minimum(d, ell(Q - 0, c, r))
    return d


def nails(fingers=FINGERS, thumb=THUMB):
    out = []
    if fingers is FIST:                                                            # they face the palm
        return out
    if fingers is OPEN:                                                            # on the back of the last phalanx
        for J in fingers:
            a, b = np.array(J[-2][:3], float), np.array(J[-1][:3], float)
            r = J[-1][3]
            out.append((tuple(b + (a - b) * 0.10 + [r * 0.86, 0, 0]), (1.9, 4.9, 6.2)))
        b = thumb[-1]
        out.append(((b[0] + 1.0, b[1] - b[3] * 0.82, b[2] + 2), (4.8, 1.9, 6.0)))
        return out
    for J in fingers:
        a, b = np.array(J[-2][:3], float), np.array(J[-1][:3], float)
        r = J[-1][3]
        out.append((tuple(b + [0.5, 0, -r * 0.80]), (6.0, 4.9, 1.9)))
    b = thumb[-1]
    out.append(((b[0] + 1.0, b[1] - b[3] * 0.82, b[2] + 1), (4.8, 1.9, 6.0)))
    return out


def colour(P, base, fingers=FINGERS, thumb=THUMB):
    Q = _q(P)
    c = np.repeat(base[None], len(P), 0) * (1 + 0.05 * noise(P, 40, 5) + 0.03 * noise(P, 8, 6))[:, None]
    red = np.zeros(len(P))
    for J in fingers + [thumb]:
        red = np.maximum(red, bump(np.linalg.norm(Q - J[-1][:3], axis=1), 11))
        red = np.maximum(red, 0.6 * bump(np.linalg.norm(Q - J[1][:3], axis=1), 9))
    c = c * (1 + np.outer(red, [0.10, -0.12, -0.14]))
    for n, r in nails(fingers, thumb):
        m = smooth01((1.12 - np.sqrt((((Q - n) / r) ** 2).sum(1))) / 0.10)
        c += m[:, None] * (to_linear(srgb(236, 172, 142)) - c)
    return c
