"""A child's head from its anatomy: cranium, forehead, orbits, eyeballs under real lids, nose, lips, chin, ears.

Head frame: x = 0 the face's centre, z = 0 the pupils' line, y as read on the profile (nose tip -57, ear 118..188).
The two panels are not drawn at one size: the profile is scaled so that hair top, mouth and chin fall on the front's rows.
"""
import functools

import numpy as np
from .kit import V, bump, cone, curve, ell, evaluate, pchip, smooth01, ssub, sun

EYE = dict(x=55.0, y=18.8, z=0.0, r=32.0, iris_x=54.8, iris_r=15.2)
# the opening between the lids: x from the inner to the outer corner, lower and upper edge (both eyes of the panel, averaged)
LID = np.array([(31, -9.5, -8.5), (36, -11, 0.5), (42, -12.6, 7.5), (49, -14, 12), (56, -14.2, 13.6), (63, -12.8, 13),
                (69, -9.6, 10.2), (75, -5.2, 6), (81, -0.8, 0.4)], float)
# the face's front line on the profile (z -> y) and its half width on the front panel (z -> x): the last word on the volumes
LINE = [(110, -46), (95, -49), (80, -50), (60, -49), (40, -46), (25, -41), (10, -35), (0, -33.5), (-10, -35), (-20, -41), (-28, -49), (-37, -55),
        (-44.5, -57), (-53, -53), (-60, -45.5), (-66, -44), (-72, -48), (-78, -53), (-81, -54.3), (-86, -54.3), (-91, -51.5), (-95, -46), (-98.5, -42),
        (-102, -45), (-106, -46.6), (-111, -46.3), (-115, -43), (-120, -35), (-126, -30), (-133, -29.5), (-141, -25.5), (-147, -18), (-150.5, -10)]
ORBIT = 13.0      # how deep the socket is dug under the brow: a shallow one looks calm, a deep one frowns
BROW = 9.0         # how far the bone over the eyes stands out; a small child has almost none
CREASE = -99.0    # from which x the fold over the eye is drawn: beside a flat bridge it reads as a scar
MIDFACE = 3.0     # nose and mouth: the profile draws them 6 units higher than the front does; the head holds the middle
WIDTH = [(100, 112), (80, 114), (60, 117), (40, 124), (30, 126), (20, 126), (0, 125), (-20, 122.5), (-40, 119), (-60, 116), (-80, 110), (-90, 105.8), (-100, 99.8), (-110, 92.5), (-120, 82), (-130, 66)]
# the ear on the profile: (y, z, radius) round the helix, from its root to the lobe
HELIX = [(143, -22, 3.0), (138, -8, 4.4), (145, 2, 5.6), (157, 8, 6.2), (170, 4.5, 6.2), (179.5, -6, 6), (182, -22, 6), (176, -42, 6), (164.5, -60, 6.4),
         (151, -71, 7.4), (137, -76, 8.4), (126, -74, 8), (121, -64, 6)]
ANTIHELIX = [(152, -3, 2.6), (163, -14, 4.2), (167, -29, 4.8), (162, -44, 5), (151, -53, 4.8), (139, -57, 4)]
EAR_AT = (116.0, 118.0)           # where the ear leaves the cheek (x, y)
EAR_RAKE, EAR_DROP = (11.0, 10.0), 0.0        # the lobe comes back to the head, the top stands out; the whole ear lower
EAR_Y = 0.0                       # the whole ear further back (+) or forward (-) than the table
EAR_SIZE = (1.0, 1.0)             # the ear's width (from its root) and height, shares of the drawn table
NOSE = ()                        # more flesh on the nose: (centre, radii), right side mirrored
EAR_ROOT = ()                    # more of its root, in the ear's plane (u, z, n, radius): a lobe that runs into the cheek
EAR_U = V(0.581, 0.8139, 0.0)      # from the cheek to the ear's back rim: it stands off the head
EAR_N = V(0.8139, -0.581, 0.0)     # what the ear faces


def lid_edges(x):
    return np.interp(x, LID[:, 0], LID[:, 1]), np.interp(x, LID[:, 0], LID[:, 2])


def lid_distance(x, z):
    """Distance to the opening's outline in the front view, negative inside."""
    a, b = LID[0, 0], LID[-1, 0]
    t = np.linspace(a, b, 90)
    lo, up = pchip(LID[:, 0], LID[:, 1], t), pchip(LID[:, 0], LID[:, 2], t)
    O = np.r_[np.c_[t, lo], np.c_[t, up]]
    from scipy.spatial import cKDTree
    d, _ = cKDTree(O).query(np.c_[x, z])
    ins = (x > a) & (x < b) & (z > np.interp(x, t, lo)) & (z < np.interp(x, t, up))
    return np.where(ins, -d, d)


def ear_points(rows, lift):
    """Profile points to the ear's own plane, which is hinged on the cheek."""
    o = V(*EAR_AT, 0)
    out = []
    for y, z, r in rows:
        u = (y - EAR_AT[1]) / EAR_U[1]
        p = o + EAR_U * u + EAR_N * (lift(u, z) if callable(lift) else lift)
        out.append((p[0], p[1], z, r))
    return out


def ear_frame(P):
    """Points in the ear's own frame: along the plate, up, out of it."""
    Q = P.copy()
    Q[:, 1] -= EAR_Y
    Q[:, 2] = (Q[:, 2] + 34) / EAR_SIZE[1] - 34 + EAR_DROP
    Q[:, 1] = EAR_AT[1] + (Q[:, 1] - EAR_AT[1]) / EAR_SIZE[0]
    z = Q[:, 2]
    # the front panel's rim is widest at the top and comes back to the head at the lobe; its lobe also ends higher
    Q[:, 0] = np.abs(Q[:, 0]) + smooth01((Q[:, 1] - 112) / 40) * (EAR_RAKE[0] * smooth01((-22 - z) / 55) - EAR_RAKE[1] * smooth01((z + 20) / 30))
    Q[:, 2] = np.where(z < -30, (z + 30) * 1.13 - 30, z)
    o = V(*EAR_AT, 0)
    u = (Q - o) @ EAR_U
    n = (Q - o) @ EAR_N
    z = Q[:, 2]
    return np.stack([u, z, n], 1), Q, o


def ear(P):
    L, Q, o = ear_frame(P)
    d = ell(L, (42, -33, -3), (38, 39, 6.5))                       # the plate
    d = sun(d, ell(L, (34, -37, -11), (24, 25, 9)), 10)            # the bowl's back, a dome behind the ear
    d = sun(d, ell(L, (20, -70, -1), (17, 13, 6.5)), 8)            # the lobe
    root = [tuple(o + EAR_U * u0 + EAR_N * n0 + V(0, 0, z0)) + (r0,) for u0, z0, n0, r0 in ((24, -34, -10, 13), (10, -34, -14, 15), (-8, -34, -22, 16))]
    d = sun(d, curve(Q, root, 40), 7)                              # its root in the skull: without it a raked ear floats beside the head
    if EAR_ROOT:
        d = sun(d, curve(Q, [tuple(o + EAR_U * u0 + EAR_N * n0 + V(0, 0, z0)) + (r0,) for u0, z0, n0, r0 in EAR_ROOT], 30), 9)
    d = sun(d, curve(Q, ear_points(HELIX, 1.5), 34), 5)
    d = ssub(d, ell(L, (31, -42, 5), (19, 13, 13)), 4)             # concha, its floor
    d = ssub(d, ell(L, (43, -26, 5), (12.5, 13, 12)), 4)             # concha, under the crus
    d = ssub(d, ell(L, (40, -8, 5), (15, 7.5, 9)), 3)              # triangular fossa
    d = ssub(d, curve(Q, ear_points([(168, -3, 1.5), (174.5, -14, 2.6), (175, -30, 2.6), (170, -46, 2.2), (161, -57, 1.4)], 5.5), 18), 3)  # scapha
    d = sun(d, curve(Q, ear_points(ANTIHELIX, 1.0), 16), 4)
    d = sun(d, ell(L, (13, -39, 3), (6, 10, 6.5)), 5)              # tragus
    d = sun(d, ell(L, (27, -58, 2), (9, 5.5, 5.5)), 5)             # antitragus
    return d


@functools.lru_cache(None)
def residue():
    """What the volumes still miss of LINE and WIDTH, row by row, smoothed: (z, forward shift, share of the width)."""
    from scipy.ndimage import gaussian_filter1d
    zs = np.arange(-156, 132, 2.0)
    ys, xs = np.arange(-85, 90, 0.5), np.arange(60, 160, 0.5)
    line, width = np.array(sorted(LINE), float), np.array(sorted(WIDTH), float)
    dy, wx = np.zeros(len(zs)), np.ones(len(zs))
    for i, z in enumerate(zs):
        d = volumes(np.c_[0 * ys, ys, 0 * ys + z], lids=False)
        dy[i] = pchip(line[:, 0], line[:, 1], [z])[0] - ys[np.argmax(d < 0)]
        if z > width[0, 0] - 6:
            X, Y = np.meshgrid(xs, np.arange(0, 126 - 54 * smooth01((z - 22) / 25), 4.0))     # above the ear only what the hair leaves bare
            d = volumes(np.c_[X.ravel(), Y.ravel(), 0 * X.ravel() + z], lids=False).reshape(X.shape)
            wx[i] = pchip(width[:, 0], width[:, 1], [z])[0] / xs[(d < 0).any(0)][-1]
    dy *= smooth01((zs + 156) / 8)
    wx = 1 + (wx - 1) * smooth01((126 - zs) / 22)
    return zs, gaussian_filter1d(dy, 1.2, mode="nearest"), gaussian_filter1d(wx, 4, mode="nearest")


def skin(P, ears=True, detail=True):
    """The whole head and neck, bald, eyes open: the volumes, drawn onto the two measured lines."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    if SHAPE:
        return with_ears(SHAPE(P, detail), P) if ears else SHAPE(P, detail)
    zs, dy, wx = residue()
    k = np.interp(z, zs, wx, left=1, right=1)
    side = smooth01((x - 40) / 40) * smooth01((150 - 45 * smooth01((z - 22) / 25) - y) / 45)
    Q = np.stack([x / (1 + (k - 1) * side), y - np.interp(z, zs, dy, left=0) * np.exp(-(x / 26) ** 2) * smooth01((45 - y) / 45), z], 1)
    d = volumes(Q, detail)
    return with_ears(d, P) if ears else d


def with_ears(d, P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    near = (x > 80) & (y > 85 + EAR_Y) & (y < 210 + EAR_Y) & (z > -110) & (z < 45)
    if near.any():
        d[near] = sun(d[near], ear(P[near]), 6)
    return d


SHAPE = None                     # another way to build the head (oval.shape), with TILT: how fast its eyes turn back towards the temple
TILT = 0.0


def tilt(x, z):
    return TILT * (np.clip(x, 24, 104) - EYE["x"]) * smooth01((44 - np.abs(z)) / 16)


def recess(x, z):
    """How far the outer corner of the eye lies back, towards the temple: a round ball alone leaves it too far forward."""
    if SHAPE:
        return tilt(x, z)
    return 9.0 * smooth01((x - LID[-1, 0] + 15) / 18) * smooth01((36 - np.abs(z + 1)) / 20)


def volumes(P, detail=True, lids=True):
    """Bone, fat and muscle as smooth volumes, before the last fit."""
    x = np.abs(P[:, 0])
    y, z = P[:, 1], P[:, 2]
    y = y - recess(x, z) * smooth01((62 - y) / 45)
    z = z + MIDFACE * smooth01((-22 - z) / 18) * smooth01((z + 146) / 24)
    Q = np.stack([x, y, z], 1)
    d = ell(Q, (0, 100, 78), (139, 144, 138))                                        # cranium
    d = sun(d, ell(Q, (0, 136, -8), (103, 82, 78)), 30)                             # occiput
    d = sun(d, ell(Q, (0, 51.5, 62), (119, 93, 88)), 30)                              # frontal bone
    d = sun(d, ell(Q, (0, 62, -45), (119, 90, 106)), 34)                            # maxilla, mandible
    d = sun(d, ell(Q, (56, 26, -66), (52, 52, 44)), 30)                             # cheek fat
    d = sun(d, ell(Q, (0, 0, -86), (45, 40, 34)), 32)                               # muzzle
    d = sun(d, ell(Q, (25, -2, -98), (21, 21, 19)), 18)                            # what holds the corners of the mouth
    d = sun(d, ell(Q, (0, -3, -131), (27, 23, 18)), 26)                             # chin
    d = sun(d, curve(Q, [(0, 14, -128, 22), (32, 22, -121, 22), (56, 48, -102, 22), (80, 88, -80, 20)], 9), 26)  # jaw
    d = sun(d, cone(Q, (0, 122, -60), (0, 116, -250), 53, 50), 24)                  # neck
    d = sun(d, ell(Q, (0, 112, -225), (104, 62, 66)), 34)                          # clavicles, top of the chest
    # brow and orbit
    d = sun(d, cone(Q, (26, -25 + 9 - BROW, 38), (84, 2 + 9 - BROW, 35), 9, 9), 28)
    d = ssub(d, ell(Q, (54, -32, 3), (33, ORBIT, 16)), 34)
    d = ssub(d, ell(Q, (87, -12, 0), (15, 12, 12)), 18)                           # the outer corner lies back on the temple
    # nose: bridge, tip, wings
    d = sun(d, cone(Q, (0, -17, 14), (0, -38, -33), 8, 10), 20)
    d = sun(d, ell(Q, (0, -43, -43), (15.5, 14.5, 12.5)), 10)
    d = sun(d, ell(Q, (21, -33, -50), (11.5, 14, 11)), 13)
    for c, r in NOSE:
        d = sun(d, ell(Q, c, r), 9)
    if detail:
        d = ssub(d, ell(Q, (12.5, -42, -59), (6.4, 8.5, 4.6)), 2.5)                     # nostrils
        d = ssub(d, cone(Q, (0, -58, -67), (0, -59, -77), 2.5, 4), 7)               # philtrum
        # lips: two rolls that touch, thin at the corners
        lips = (x < 56) & (np.abs(z + 97) < 36) & (y < 25)
        L = Q[lips]
        up = curve(L, [(0, -44, -84, 9.4), (9, -43, -82.6, 9.7), (19, -35, -87, 7.8), (28, -26.5, -94, 5), (36, -22, -100.5, 1.6)], 16)
        lo = curve(L, [(0, -36.5, -104.5, 10.4), (11, -35, -104.5, 10), (22, -28, -103, 7), (35, -21.5, -101, 2)], 14)
        d[lips] = sun(d[lips], curve(L, [(0, -34.5, -95.5, 5), (18, -28.5, -97, 4.5), (33, -21, -100.5, 2)], 10), 4)      # closed behind the line
        d[lips] = sun(d[lips], sun(up, lo, 1.2), 7)
        d += 1.6 * bump(np.hypot(x - 39, z + 101), 4) * (y < 20)                      # the corners sink
        d = ssub(d, cone(Q, (0, -41, -120), (16, -36, -119), 3.5, 2.5), 10)         # under the lower lip
    return open_lids(d, Q, detail) if lids else d


def open_lids(d, Q, detail=True):
    """Lids: a skin over the eyeball, opened along the measured outline, with a crease over the upper one."""
    x, y, z = Q.T
    e = (EYE["x"], EYE["y"], EYE["z"])
    B = np.stack([x, y - tilt(x, z), z], 1)                                        # the eyeball's own frame
    d = sun(d, ell(B, e, (EYE["r"] + 4.0,) * 3), 9)
    if detail:
        near = (np.abs(x - 57) < 46) & (np.abs(z) < 38) & (y < 40)
        if near.any():
            o = lid_distance(x[near], z[near])
            r = np.linalg.norm(B[near] - V(*e), axis=1)
            dn = d[near]
            above = smooth01((z[near] + 1) / 6)
            dn = dn + 1.5 * bump(o - 8.5, 1.8) * above * smooth01((x[near] - CREASE) / 14) * bump(r - EYE["r"] - 4, 8)  # upper crease
            dn = dn - 1.3 * bump(o - 6.0, 5.0) * (1 - above) * bump(r - EYE["r"] - 4, 8)  # the soft roll under the eye
            dn = ssub(dn, np.maximum((o - 0.5) * 0.9, B[near][:, 1] - 22), 2.2)
            d[near] = dn
    return d


def scalp(P):
    """The bald head the hair grows on."""
    return skin(P, ears=False, detail=False)


# hairline on the profile (y -> lowest z of the hair)
HAIRLINE = [(-64, 116), (-46, 116), (-20, 126), (0, 138), (24, 141), (41, 126), (52, 107), (61, 88), (71, 64), (88, 42), (98, 20), (104, 0),
            (107, -27), (117, -4), (124, 14), (150, 20), (166, -30), (172, -76), (180, -104), (320, -110)]


def hairline(y):
    a = np.array(HAIRLINE, float)
    return np.interp(y, a[:, 0], a[:, 1])


def eyeball(P, side):
    c = V(side * EYE["x"], EYE["y"], EYE["z"])
    a = iris_axis(side)
    P = P - np.c_[0 * P[:, 0], recess(np.abs(P[:, 0]), P[:, 2]), 0 * P[:, 0]]
    d = np.linalg.norm(P - c, axis=1) - EYE["r"]
    d = sun(d, np.linalg.norm(P - (c + a * (EYE["r"] - 15.2)), axis=1) - 17.0, 3)     # the cornea's bulge
    return sun(d, ell(P, (side * 35, -5, -8.5), (7, 9, 6)), 6)                          # the inner corner's pink


def iris_axis(side):
    c = V(side * EYE["x"], EYE["y"], EYE["z"])
    dx, dz = side * EYE["iris_x"] - c[0], 0.6
    a = V(dx, -np.sqrt(EYE["r"] ** 2 - dx ** 2 - dz ** 2), dz)
    return a / EYE["r"]
