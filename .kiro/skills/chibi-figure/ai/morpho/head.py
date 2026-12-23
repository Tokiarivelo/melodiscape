"""A child's head from its anatomy: cranium, forehead, orbits, eyeballs under real lids, nose, lips, chin, ears.

Head frame: x = 0 the face's centre, z = 0 the pupils' line, y as read on the profile (nose tip -54, ear 110..175).
"""
import numpy as np
from .kit import V, bump, cone, curve, ell, evaluate, smooth01, ssub, sun

EYE = dict(x=60.0, y=17.0, z=0.0, r=36.0, iris_x=55.0, iris_r=15.5)
# the opening between the lids: x from the inner to the outer corner, lower and upper edge (measured on the face)
LID = np.array([(33, -10, -8.5), (38, -13, -2), (45, -14, 7), (52, -14, 12.3), (58, -13.6, 14), (66, -12.4, 12.6),
                (74, -10, 9), (82, -6, 4.2), (90, -0.5, 0.5)], float)
# the ear on the profile: (y, z, radius) round the helix, from its root to the lobe
HELIX = [(133, -24, 3.2), (124, -10, 4.4), (126, 2, 5.4), (136, 10, 6), (150, 12, 6), (163, 4, 6), (170, -12, 6),
         (170, -30, 5.8), (164, -46, 5.6), (152, -60, 6.2), (138, -69, 8), (124, -70, 8.5), (116, -62, 7)]
ANTIHELIX = [(143, 0, 2.6), (152, -14, 4.4), (154, -30, 4.8), (147, -45, 4.8), (134, -54, 4.4)]
EAR_U = V(0.54, 0.8417, 0.0)      # from the cheek to the ear's back rim: it stands off the head
EAR_N = V(0.8417, -0.54, 0.0)     # what the ear faces


def lid_edges(x):
    return np.interp(x, LID[:, 0], LID[:, 1]), np.interp(x, LID[:, 0], LID[:, 2])


def lid_distance(x, z):
    """Distance to the opening's outline in the front view, negative inside."""
    t = np.linspace(33, 90, 90)
    from .kit import pchip
    lo, up = pchip(LID[:, 0], LID[:, 1], t), pchip(LID[:, 0], LID[:, 2], t)
    O = np.r_[np.c_[t, lo], np.c_[t, up]]
    from scipy.spatial import cKDTree
    d, _ = cKDTree(O).query(np.c_[x, z])
    ins = (x > 33) & (x < 90) & (z > np.interp(x, t, lo)) & (z < np.interp(x, t, up))
    return np.where(ins, -d, d)


def ear_points(rows, lift):
    """Profile points to the ear's own plane, which is hinged on the cheek."""
    o = V(116, 113, 0)
    out = []
    for y, z, r in rows:
        u = (y - 113) / EAR_U[1]
        p = o + EAR_U * u + EAR_N * (lift(u, z) if callable(lift) else lift)
        out.append((p[0], p[1], z, r))
    return out


def ear(P):
    Q = P.copy()
    Q[:, 0] = np.abs(Q[:, 0])
    o = V(116, 113, 0)
    u = (Q - o) @ EAR_U
    n = (Q - o) @ EAR_N
    z = Q[:, 2]
    L = np.stack([u, z, n], 1)
    d = ell(L, (38, -26, -3), (35, 37, 6.5))                       # the plate
    d = sun(d, ell(L, (14, -62, -1), (15, 14, 6.5)), 8)            # the lobe
    d = sun(d, curve(Q, ear_points(HELIX, 1.5), 30), 5)
    d = ssub(d, ell(L, (22, -34, 6), (17, 17, 11)), 4)             # concha
    d = ssub(d, ell(L, (37, 0, 5), (17, 6.5, 6)), 4)               # triangular fossa and scapha
    d = sun(d, curve(Q, ear_points(ANTIHELIX, 1.0), 14), 4)
    d = sun(d, ell(L, (5, -36, 3), (6, 9, 6)), 5)                  # tragus
    d = sun(d, ell(L, (30, -52, 2), (9, 6, 5)), 5)                 # antitragus
    return d


def skin(P, ears=True, detail=True):
    """The whole head and neck, bald, eyes open."""
    x = np.abs(P[:, 0])
    y, z = P[:, 1], P[:, 2]
    Q = np.stack([x, y, z], 1)
    d = ell(Q, (0, 100, 78), (139, 144, 138))                                        # cranium
    d = sun(d, ell(Q, (0, 136, -8), (103, 82, 78)), 30)                             # occiput
    d = sun(d, ell(Q, (0, 51.5, 62), (119, 93, 88)), 30)                              # frontal bone
    d = sun(d, ell(Q, (0, 62, -45), (119, 90, 106)), 34)                            # maxilla, mandible
    d = sun(d, ell(Q, (56, 26, -66), (52, 52, 44)), 30)                             # cheek fat
    d = sun(d, ell(Q, (0, 4, -96), (46, 38, 36)), 34)                               # muzzle
    d = sun(d, ell(Q, (0, -3, -131), (27, 23, 18)), 26)                             # chin
    d = sun(d, curve(Q, [(0, 14, -128, 22), (32, 22, -121, 22), (56, 48, -102, 22), (80, 88, -80, 20)], 9), 26)  # jaw
    d = sun(d, cone(Q, (0, 122, -60), (0, 116, -250), 53, 50), 24)                  # neck
    d = sun(d, ell(Q, (0, 112, -225), (104, 62, 66)), 34)                          # clavicles, top of the chest
    # brow and orbit
    d = sun(d, cone(Q, (26, -25, 38), (84, 2, 35), 9, 9), 28)
    d = ssub(d, ell(Q, (54, -32, 3), (33, 13, 16)), 34)
    # nose: bridge, tip, wings
    d = sun(d, cone(Q, (0, -23, 14), (0, -39, -37), 9, 10.5), 20)
    d = sun(d, ell(Q, (0, -43, -47), (15.5, 14.5, 12.5)), 10)
    d = sun(d, ell(Q, (20.5, -30, -54), (11, 13.5, 10.5)), 8)
    if detail:
        d = ssub(d, ell(Q, (13, -41, -64.5), (7.5, 9, 5.5)), 3)                     # nostrils
        d = ssub(d, cone(Q, (0, -55, -74), (0, -52, -84), 2.5, 4), 7)               # philtrum
        # lips: two rolls that touch, thin at the corners
        lips = (x < 56) & (np.abs(z + 103) < 34) & (y < 25)
        L = Q[lips]
        up = curve(L, [(0, -39, -96.5, 8.4), (9, -39.5, -95, 9), (20, -34, -98.5, 6.8), (31, -24, -103.5, 3.6), (37, -18, -106, 1.4)], 14)
        lo = curve(L, [(0, -36, -111, 9.4), (12, -35, -111, 9), (24, -28, -109, 6), (35, -18, -106.5, 1.8)], 12)
        d[lips] = sun(d[lips], sun(up, lo, 1.2), 7)
        d += 1.6 * bump(np.hypot(x - 39, z + 106), 5) * (y < 20)                      # the corners sink
        d = ssub(d, cone(Q, (0, -41, -125), (16, -36, -124), 3.5, 2.5), 10)         # under the lower lip
    # lids: a skin over the eyeball, opened along the measured outline, with a crease over the upper one
    e = (EYE["x"], EYE["y"], EYE["z"])
    d = sun(d, ell(Q, e, (EYE["r"] + 4.0,) * 3), 9)
    if detail:
        near = (np.abs(x - 61) < 46) & (np.abs(z) < 38) & (y < 40)
        if near.any():
            o = lid_distance(x[near], z[near])
            r = np.linalg.norm(Q[near] - V(*e), axis=1)
            dn = d[near]
            above = smooth01((z[near] + 1) / 6)
            dn = dn + 1.5 * bump(o - 8.5, 1.8) * above * bump(r - EYE["r"] - 4, 8)  # upper crease
            dn = dn - 1.3 * bump(o - 6.0, 5.0) * (1 - above) * bump(r - EYE["r"] - 4, 8)  # the soft roll under the eye
            dn = ssub(dn, np.maximum(o * 0.9, y[near] - 22), 2.2)
            d[near] = dn
    if ears:
        near = (x > 95) & (y > 85) & (y < 200) & (z > -105) & (z < 45)
        if near.any():
            d[near] = sun(d[near], ear(P[near]), 6)
    return d


def scalp(P):
    """The bald head the hair grows on."""
    return skin(P, ears=False, detail=False)


# hairline on the profile (y -> lowest z of the hair)
HAIRLINE = [(-60, 116), (-46, 116), (-20, 120), (-6, 122), (6, 114), (18, 98), (31, 70), (46, 40), (62, 8), (78, -20),
            (96, -28), (106, 4), (118, 18), (142, 18), (152, -30), (160, -74), (172, -86), (300, -90)]


def hairline(y):
    a = np.array(HAIRLINE, float)
    return np.interp(y, a[:, 0], a[:, 1])


def eyeball(P, side):
    c = V(side * EYE["x"], EYE["y"], EYE["z"])
    d = np.linalg.norm(P - c, axis=1) - EYE["r"]
    a = iris_axis(side)
    d = sun(d, np.linalg.norm(P - (c + a * (EYE["r"] - 15.2)), axis=1) - 17.0, 3)     # the cornea's bulge
    return sun(d, ell(P, (side * 38, -6, -8), (9, 9, 7)), 6)                          # the inner corner's pink


def iris_axis(side):
    c = V(side * EYE["x"], EYE["y"], EYE["z"])
    dx, dz = side * EYE["iris_x"] - c[0], 0.6
    a = V(dx, -np.sqrt(EYE["r"] ** 2 - dx ** 2 - dz ** 2), dz)
    return a / EYE["r"]
