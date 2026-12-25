"""Garments as cloth: lofted panels with real stitches, bands, folds and turned edges (figure frame, x centre CX)."""
import numpy as np
from .kit import (V, bump, cone, curve, ell, grid_faces, grid_normals, noise, pchip, sheet, smooth01, spline, ssub, sun)
from .paint import srgb, to_linear

CX = 4.0
# the trunk under the vest: z, half width, depth in front, depth behind (front panel; profile panel for the depths)
TRUNK = [(296, 121, 99, 95), (308, 126, 104, 99), (330, 123, 107, 97), (360, 120, 111, 94), (400, 117, 113, 94),
         (440, 113, 111, 97), (480, 114, 106, 101), (510, 123, 99, 100), (540, 141, 90, 95), (562, 155, 79, 88),
         (578, 159, 66, 79), (592, 148, 53, 71), (604, 124, 43, 65), (614, 99, 37, 61), (624, 74, 34, 57)]
NECK_V = [(0, 545), (14, 549), (30, 563), (50, 584), (62, 599), (72, 612), (84, 624)]   # |x - 12| -> neckline
MOTIFS = [[(-87, 566), (-76, 525), (-64, 490), (-59, 420), (-60, 335), (-111, 335), (-106, 358), (-67, 419), (-90, 465), (-103, 485), (-99, 535)],
          [(-9, 496), (50, 498), (47, 440), (51, 400), (57, 333), (-13, 333), (41, 416), (20, 455), (-2, 485)],
          [(119, 536), (95, 500), (90, 480), (103, 452), (122, 470)], [(100, 325), (135, 325), (124, 388)]]
BACK_MOTIFS = [[(s * 80, 515), (s * 60, 470), (s * 52, 420), (s * 58, 335), (s * 108, 335), (s * 70, 419), (s * 108, 460)] for s in (-1, 1)]
RED, CREAM = to_linear(srgb(196, 14, 24)), to_linear(srgb(236, 224, 208))
KHAKI = to_linear(srgb(168, 151, 112))


def inside(poly, x, z):
    p = np.asarray(poly, float)
    q = np.roll(p, -1, 0)
    c = np.zeros(x.shape, bool)
    for (x0, z0), (x1, z1) in zip(p, q):
        if z0 != z1:
            c ^= ((z0 > z) != (z1 > z)) & (x < (x1 - x0) * (z - z0) / (z1 - z0) + x0)
    return c


def section(th, w, front, back, n):
    c, s = np.cos(th), np.sin(th)
    p = 2 / n
    x = w * np.sign(c) * np.abs(c) ** p
    y = np.sign(s) * np.abs(s) ** p
    return x, np.where(y < 0, y * front, y * back)


def trunk(th, z, inset=0.0):
    r = pchip(*(np.array(TRUNK, float)[:, 0], np.array(TRUNK, float)[:, 1:]), z)
    n = 2.35 - 0.25 * smooth01((z - 500) / 60)
    x, y = section(th, r[..., 0] - inset, r[..., 1] - inset, r[..., 2] - inset, n)
    return np.stack([x + CX, y, z], -1)


def trunk_field(P):
    """Signed distance (near the surface) to the trunk under the vest: what collar and shirt lie on."""
    a = np.array(TRUNK, float)
    r = pchip(a[:, 0], a[:, 1:], P[:, 2])
    n = 2.35 - 0.25 * smooth01((P[:, 2] - 500) / 60)
    d = np.where(P[:, 1] < 0, r[:, 1], r[:, 2])
    q = (np.abs(P[:, 0] - CX) / r[:, 0]) ** n + (np.abs(P[:, 1]) / d) ** n
    g = (q ** (1 / n) - 1) * np.minimum(r[:, 0], d)
    return np.maximum(g, P[:, 2] - 628)


def front_of(field, x, z, lift, y0=-150.0, y1=20.0):
    """The depth at which a field is `lift` away, coming from the front."""
    y = np.full(x.shape, y0)
    for _ in range(60):
        y = np.minimum(y + np.maximum(field(np.stack([x, y, z], -1).reshape(-1, 3)).reshape(x.shape) - lift, 0) * 0.7, y1)
    return y


def armhole(P):
    """Place against the armhole, an ellipse on the shoulder's slope: (radius 0..1.., angle, side)."""
    x = P[..., 0] - CX
    s = np.sign(x)
    t = V(0.447, 0.894)
    a = (np.abs(x) - 133) * t[0] + (P[..., 2] - 527) * t[1]
    b = P[..., 1] - 2
    on = smooth01((np.abs(x) - 84) / 12)
    return np.where(on > 0, np.sqrt((a / 57) ** 2 + (b / 47) ** 2), 9.0), np.arctan2(b / 47, a / 57), s


def vest(nu=1008, nv=430, stitches=84):
    """The knitted vest: columns of stitches run up the trunk, the ribs follow the hem, the V and the armholes."""
    # columns: even in length round the belly
    t = np.linspace(0, 2 * np.pi, 4000)
    p = trunk(t, np.full_like(t, 400.0))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    th = np.interp(np.linspace(0, s[-1], nu, endpoint=False), s, t)
    zz = np.linspace(296, 622, 900)
    A = trunk(np.tile(th, (900, 1)), np.repeat(zz[:, None], nu, 1))
    nk = np.array(NECK_V, float)
    zv = np.interp(np.abs(A[..., 0] - 12), nk[:, 0], nk[:, 1])
    front = A[..., 1] < -8
    over = (A[..., 2] > zv) & front
    top = np.where(over.any(0), over.argmax(0), 899).astype(float)
    from scipy.ndimage import gaussian_filter1d
    top = gaussian_filter1d(top, 2.0, mode="wrap")
    P = np.empty((nv, nu, 3))
    k = np.linspace(0, 1, nv)
    for j in range(nu):
        i = k * top[j]
        for c in range(3):
            P[:, j, c] = np.interp(i, np.arange(900), A[:, j, c])
    arc = np.r_[np.zeros((1, nu)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]
    n = -grid_normals(P, True)
    n *= np.sign((n * (P - V(CX, 0, 450))).sum(-1).mean())
    u = np.arange(nu)[None] / nu * stitches
    v = arc / 7.4
    # bands
    hem = smooth01((25 - arc) / 3)
    edge = P[-1]
    from scipy.spatial import cKDTree
    f = np.flatnonzero(over.any(0))
    lx = np.r_[0, np.cumsum(np.linalg.norm(np.diff(edge[f][np.argsort(edge[f][:, 0])], axis=0), axis=1))]
    E = edge[f][np.argsort(edge[f][:, 0])]
    dn, ix = cKDTree(E).query(P.reshape(-1, 3))
    dn, ix = dn.reshape(nv, nu), ix.reshape(nv, nu)
    vb = smooth01((21 - dn) / 3) * (P[..., 1] < 0)
    r, a, side = armhole(P)
    ab = smooth01((1.36 - r) / 0.05)
    # stockinette: two leaning legs a stitch, pinched between rows
    fu = (u - np.floor(u)) - 0.5
    leg = np.abs(np.sin(np.pi * 2 * fu)) ** 0.7
    row = 0.5 + 0.5 * np.cos(2 * np.pi * (v + 1.05 * np.abs(fu)))
    knit = 3.3 * leg * (0.42 + 0.58 * row ** 0.7) + 0.25 * noise(P.reshape(-1, 3), 6, 2).reshape(nv, nu)
    twist = lambda q, w: 0.82 + 0.18 * np.cos(2 * np.pi * (w + 0.8 * np.abs((q % 1) - 0.5)))
    rib = lambda q, w: 3.4 * np.abs(np.sin(np.pi * q)) ** 0.8 * twist(q, w)
    h = knit * (1 - hem) + hem * (rib(u, v) + 1.6)
    L = lx[ix]
    h = h * (1 - vb) + vb * (rib(L / 7.2, dn / 6) + 1.2 + 1.5 * bump(dn - 11, 9))
    h = h * (1 - ab) + ab * (0.72 * rib(a / (2 * np.pi) * 58, r * 6) + 0.8 + 1.4 * bump(r - 1.17, 0.16))
    for d, w in ((np.abs(arc - 25), 1.6), (np.abs(dn - 21) + 99 * (P[..., 1] > 0), 1.6), (np.abs(r - 1.36) * 50, 1.6)):
        h -= 1.8 * bump(d, w)
    h -= 26 * smooth01((1.0 - r) / 0.16)                                # inside the armhole the cloth gives way
    # the cloth's own hang: soft folds from the armpits, a little blousing over the hem
    Q = P.reshape(-1, 3)
    soft = 1.6 * noise(Q * [1, 1, 0.35], 95, 11).reshape(nv, nu) + 3.0 * bump(arc - 48, 16) - 2.0 * bump(arc - 27, 7)
    G = P + n * (h + soft)[..., None]
    # intarsia: each stitch takes one colour, so the motif's edge is stepped like knitting
    cu, cv = np.floor(u), np.floor(v + 1.05 * np.abs(fu))
    j = np.clip(((cu + 0.5) / stitches * nu).astype(int), 0, nu - 1)
    j = np.broadcast_to(j, (nv, nu))
    i = np.clip(((cv + 0.25) * 7.4 / np.maximum(arc[-1][j], 1) * nv).astype(int), 0, nv - 1)
    S = P[i, j]
    m = np.zeros((nv, nu), bool)
    for q in MOTIFS:
        m |= inside(q, S[..., 0], S[..., 2]) & (S[..., 1] < 0)
    for q in BACK_MOTIFS:
        m |= inside(q, S[..., 0] - CX, S[..., 2]) & (S[..., 1] > 0)
    m &= (hem < 0.5) & (vb < 0.5) & (ab < 0.5)
    tone = 0.62 + 0.38 * smooth01(h / 3.4) + 0.05 * noise(Q, 5, 9).reshape(nv, nu)
    C = np.where(m[..., None], CREAM, RED) * tone[..., None]
    # turned edges: hem and neckline fold in
    inn = lambda g, nn, d, dz: g - nn * d + V(0, 0, dz)
    G = np.concatenate([inn(G[:1], n[:1], 9, 8), inn(G[:1], n[:1], 4.5, 0.5), G, inn(G[-1:], n[-1:], 3.5, -0.5), inn(G[-1:], n[-1:], 7, -7)])
    C = np.concatenate([C[:1], C[:1], C, C[-1:], C[-1:]])
    v, q, t = caps(G)
    return v, [q, t], np.concatenate([C.reshape(-1, 3), RED[None], RED[None]])


def tube_loft(cen, rx, ry, nu=200, disp=None):
    """A sleeve: rows of ellipses round a centre line. disp(theta, row 0..1, P) pushes the cloth out."""
    nv = len(cen)
    T = np.gradient(cen, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = V(0, 1, 0) - T * T[:, 1:2]
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    B = np.cross(T, A)
    th = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    N = A[:, None] * np.sin(th)[None, :, None] + B[:, None] * np.cos(th)[None, :, None]
    P = cen[:, None] + A[:, None] * (ry[:, None] * np.sin(th))[..., None] + B[:, None] * (rx[:, None] * np.cos(th))[..., None]
    if disp is not None:
        P = P + N * disp(np.broadcast_to(th, (nv, nu)), np.broadcast_to(np.linspace(0, 1, nv)[:, None], (nv, nu)), P)[..., None]
    return P


def caps(P):
    nv, nu = P.shape[:2]
    v = np.concatenate([P.reshape(-1, 3), P[0].mean(0)[None], P[-1].mean(0)[None]])
    q = grid_faces(nu, nv, True)
    i = np.arange(nu)
    j = (i + 1) % nu
    a, b = nu * nv, nu * nv + 1
    e = (nv - 1) * nu
    return v, q, np.concatenate([np.c_[j, i, np.full(nu, a)], np.c_[e + i, e + j, np.full(nu, b)]])


def folds(th, t, rows):
    """Creases: (place along the limb, lean, angle, half angle, width, height). Sharp valley, round crest."""
    h = 0 * t
    for t0, lean, a0, wa, wt, amp in rows:
        d = (th - a0 + np.pi) % (2 * np.pi) - np.pi
        w = np.exp(-(d / wa) ** 2)
        s = (t - t0 - lean * d) / wt
        h = h + amp * w * (np.exp(-s * s) - 0.75 * np.exp(-((s - 1.25) / 0.55) ** 2))
    return h


def sleeve(side):
    """Shirt sleeve pushed up to the elbow, with its turned-up cuff."""
    m = V(side, 1, 1)
    c = spline([(108, 0, 556), (133, 1, 522), (150, 2, 480), (157, 0, 440), (159, -4, 408), (160, -5, 392)], 260) * m + V(CX, 0, 0)
    t = np.linspace(0, 1, 260)
    r = pchip([0, 0.25, 0.5, 0.66, 0.80, 0.90, 1], [[47, 48], [45.5, 47], [41, 43], [40, 41], [41.5, 41], [36, 36], [31, 31]], t)
    f = [(0.72, 0.03, 2.6, 0.9, 0.035, 4.0), (0.80, -0.05, 0.6, 0.8, 0.032, 4.2), (0.86, 0.02, 4.4, 1.2, 0.028, 3.6),
         (0.66, 0.06, 4.6, 0.7, 0.045, 3.0), (0.58, -0.09, 1.0, 0.6, 0.05, 2.4), (0.45, 0.12, 5.2, 0.6, 0.06, 2.2),
         (0.88, 0.0, 1.6, 1.1, 0.026, 3.4), (0.36, -0.12, 3.6, 0.5, 0.06, 1.8), (0.76, 0.05, 5.6, 0.7, 0.03, 3.2)]
    P = tube_loft(c, r[:, 0], r[:, 1], 220, lambda th, tt, P: 1.45 * folds(th * side, tt, f) + 1.5 * noise(P.reshape(-1, 3) * [1, 1, 0.6], 48, 4 + side).reshape(th.shape))
    parts = [(P, None)]
    # the cuff: cloth turned up, one closed ring
    prof = np.array([(28, 366), (34, 353), (37.2, 351), (39.2, 356), (39.6, 375), (39.4, 396), (38.2, 403), (35.5, 404.5), (33, 399), (31, 388)])
    pr = spline(prof, 70)
    ce = np.c_[np.full(70, 160.5 * side + CX), np.full(70, -6.0), pr[:, 1]]
    th = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    rr = pr[:, :1] + 1.3 * np.sin(th * 2 + side)[None] + 0.9 * np.sin(5 * th + pr[:, 1:] * 0.09) - 0.9 * bump(pr[:, 1:] - 360, 0.8) * (pr[:, :1] > 36)
    z = pr[:, 1:] + 3.6 * np.sin(th + 0.6)[None] + 1.6 * np.sin(3 * th + side)[None]
    C = np.stack([ce[:, :1] + rr * np.cos(th), ce[:, 1:2] + rr * np.sin(th), z], -1)
    parts.append((C, None))
    return parts


def khaki(P):
    q = P.reshape(-1, 3)
    return KHAKI * (1 + 0.05 * noise(q, 14, 6) + 0.05 * np.sin(q[:, 2] * 3.1) * np.sin((q[:, 0] + q[:, 1]) * 3.1))[:, None]


def collar(push, body):
    """Shirt collar and fronts drawn from their real lines: roll, outer edge, points, neck opening, placket.

    push(P, lift) moves points out of the vest and the neck; body is the neck's and chest's field."""
    out = []
    O = 5.0                                               # the opening's axis
    # the fall: from the roll round the neck to the outer edge; (x, y, z), back to front
    roll = spline([(0, 63, 656), (34, 56, 657), (62, 32, 656), (73, 0, 650), (72, -26, 641), (64, -47, 630)], 90)
    outer = spline([(0, 84, 611), (50, 73, 610), (92, 42, 607), (112, 4, 604), (117, -38, 597), (112, -72, 582)], 90)
    mid = (roll + outer) / 2 + np.c_[(outer - roll)[:, :2] * 0.16, np.full(90, 6.0)]
    front = pchip([0, 0.55, 1], [(64, -47, 630), (68, -68, 606), (112, -72, 582)], np.linspace(0, 1, 40))
    k = np.linspace(0, 1, 40)[:, None, None]
    G = (1 - k) ** 2 * roll[None] + 2 * k * (1 - k) * mid[None] + k ** 2 * outer[None]
    w = smooth01((np.linspace(0, 1, 90) - 0.80) / 0.20)[None, :, None]
    G = G + w * (front[:, None] - G[:, -1:])              # the front edge is the collar's own cut
    for s in (1, -1):
        g = G.copy()
        g[..., 0] = O + s * g[..., 0]
        g = push(g.reshape(-1, 3), 7.0).reshape(g.shape)
        nv, nu = g.shape[:2]
        n = grid_normals(g)
        up = np.sign((n * (g - V(O, 0, 600))).sum())
        dd = np.minimum(np.arange(nv)[::-1][:, None] * 1.25, np.arange(nu)[::-1][None] * 1.9)
        g = g + up * n * (-0.9 * bump(dd - 6.5, 1.0))[..., None]     # the stitching line along the edge
        out.append(sheet(g if up > 0 else g[:, ::-1], 3.2))
    # the stand, round the neck inside the fall
    b0 = spline([(0, 60, 655), (33, 53, 656), (60, 31, 655), (70, 0, 649), (69, -20, 641), (65, -34, 634)], 90)
    b1 = spline([(0, 60, 618), (33, 54, 618), (58, 32, 616), (66, 0, 612), (66, -20, 610), (63, -34, 610)], 90)
    kk = np.linspace(0, 1, 14)[:, None, None]
    st = (1 - kk) * b0[None] + kk * b1[None]
    for s in (1, -1):
        g = st.copy()
        g[..., 0] = O + s * g[..., 0]
        out.append(sheet(g[:, ::s], 2.6))
    # the fronts: from the neck opening out under the vest, a stitched placket along the opening
    e = spline([(56, -44, 634), (55, -56, 616), (46, -68, 602), (31, -80, 588), (15, -91, 577), (2, -97, 568), (-7, -101, 550), (-8, -101, 515)], 120)     # the fronts cross over the vest: no gap to look into
    o = spline([(108, -26, 606), (104, -48, 592), (92, -64, 576), (72, -80, 556), (52, -90, 540), (40, -96, 528), (36, -99, 518), (34, -99, 508)], 120)
    q = np.linspace(0, 1, 46)[:, None, None]
    F = (1 - q) * e[None] + q * o[None]
    for s in (-1, 1):
        g = F.copy()
        g[..., 0] = O + 9 + s * g[..., 0]
        on = front_of(trunk_field, g[..., 0], g[..., 2], -7.5)            # under the vest
        skin = front_of(body, g[..., 0], g[..., 2], 3.2)                 # over the neck and chest
        y = np.minimum(on, skin)
        from scipy.ndimage import gaussian_filter
        g[..., 1] = gaussian_filter(y, 3, mode="nearest")
        if s > 0:
            g[..., 1] -= lap(g[..., 0] - O - 9, g[..., 2])    # one front laps over the other
        n = grid_normals(g)
        sg = np.sign(-(n[..., 1]).sum())
        d = np.arange(46)[:, None] * np.linalg.norm(o - e, axis=1)[None] / 45
        g = g + sg * n * (2.2 * smooth01((13.5 - d) / 1.6) - 0.9 * bump(d - 11, 0.9) - 0.8 * bump(d - 2.5, 0.9))[..., None]
        out.append(sheet(g if sg > 0 else g[:, ::-1], 3.0))
    return out


def lap(x, z):
    """How far the upper front stands before the lower one: most where they cross, nothing more under the vest."""
    return 2.6 + 3.2 * smooth01((585 - z) / 20) * smooth01((34 - np.abs(x)) / 14) * smooth01((z - 543) / 8)


BUTTONS = [(24, 562), (-24, 591)]       # (x, z) on the fronts


def button(c, n, r=4.2):
    """A small four-hole shirt button."""
    c, n = V(*c), V(*n) / np.linalg.norm(V(*n))
    a = np.cross(n, V(0, 0, 1))
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    pr = np.array([(0.02, 0.4), (0.5, 0.45), (0.72, 0.62), (0.86, 1.15), (1.0, 0.95), (1.02, 0.2), (0.9, -0.9), (0.02, -0.9)])
    th = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    P = c + (pr[:, 0:1] * r * np.cos(th))[..., None] * a + (pr[:, 0:1] * r * np.sin(th))[..., None] * b + (pr[:, 1:] * 1.6 * np.ones(40))[..., None] * n
    return caps(P)


LEG = [(50, 0, 318, 70), (60, 2, 262, 66), (67, 3, 215, 61), (71, 2, 165, 57.5), (74, 3, 112, 55), (79, 5, 62, 56), (81, 4, 28, 57)]


def trousers(P):
    """Trousers: pelvis, seat and two legs, knees slightly bent, cloth stacking on the shoes."""
    X = P[:, 0] - CX
    x, y, z = np.abs(X), P[:, 1], P[:, 2]
    Q = np.stack([x, y, z], 1)
    leg = curve(Q, LEG, 16)
    # folds, in the leg's own angle (0 = outside, -pi/2 = front)
    a = spline(LEG, 60)
    o = np.argsort(a[:, 2])
    cx, cy = np.interp(z, a[o, 2], a[o, 0]), np.interp(z, a[o, 2], a[o, 1])
    th = np.arctan2(y - cy, x - cx)
    s = np.sign(X)
    h = folds(th, z, [(186, 10, 0.0, 0.9, 9, -3.2), (166, -10, 0.1, 1.0, 13, 5.0), (142, 16, -1.1, 0.9, 11, 4.0), (122, -12, -0.4, 1.1, 9, -4.2),
                      (104, 10, -1.6, 1.1, 9, 3.8), (86, -6, 0.0, 1.5, 10, 5.2), (84, 5, 2.9, 1.3, 10, 4.6), (134, 14, 2.8, 0.9, 12, 3.8),
                      (166, -9, 2.9, 0.8, 11, -3.0), (150, 8, 1.6, 0.9, 12, 3.6), (118, -10, 1.7, 1.0, 10, 3.6), (92, 6, 1.6, 1.3, 9, 4.0),
                      (212, 26, -1.9, 0.7, 12, 2.6), (232, -30, -1.2, 0.6, 12, 2.2)])
    h += 1.2 * noise(P + np.c_[s * 40, 0 * s, 0 * s], 60, 21)
    fade = smooth01((262 - z) / 40)
    leg -= h * fade
    d = sun(leg, ell(Q, (0, -14, 300), (113, 80, 58)), 26)            # belly side
    d = sun(d, ell(Q, (46, 38, 266), (60, 54, 52)), 24)               # seat
    d = sun(d, cone(Q, (0, 5, 330), (0, 5, 276), 88, 60), 22)
    d += 2.6 * bump(x, 2.2) * (y > 0) * smooth01((z - 238) / 20)       # the seat's seam
    d += 1.4 * bump(np.abs(th) - 0.05, 0.022) * fade                  # outer seams
    fly = np.where(z > 262, x * 0 + np.abs(X + 1), 99)
    d += (y < 0) * 1.5 * bump(fly, 1.3)
    J = np.where(X > 0, np.abs(np.hypot((X - 2) / 26, (np.minimum(z, 296) - 296) / 30) - 1) * 26, 99)
    d += (y < 0) * 0.9 * bump(J, 1.0)                                 # the fly's stitched curve
    pk = np.abs(np.hypot(x - 128, z - 304) - 42)
    d += (y < 0) * 1.3 * bump(pk, 1.2) * smooth01((x - 80) / 5)       # pockets
    hem = 48 + 7 * np.cos(th) - 11 * np.sin(th)
    d -= 2.0 * smooth01((hem + 25 - z) / 2.5)                         # the hem turned up
    d += 1.6 * bump(z - hem - 25, 1.4)
    return -sun(-np.maximum(d, z - 322), -(hem - z), 5)


def denim(P):
    c = to_linear(srgb(62, 55, 59))
    return c * (1 + 0.16 * noise(P, 7, 31) + 0.10 * np.sin((P[:, 0] + P[:, 2]) * 2.4) + 0.12 * noise(P, 50, 33))[:, None]


FOOT = dict(at=(82, 10), turn=17.0, floor=-20.0, size=1.13)


def foot_frame(P, side):
    a = np.radians(FOOT["turn"])
    q = P - V(CX + side * FOOT["at"][0], FOOT["at"][1], FOOT["floor"])
    q = q / FOOT["size"]
    x = q[:, 0] * side
    return np.stack([-np.cos(a) * q[:, 1] + np.sin(a) * x, np.cos(a) * x + np.sin(a) * q[:, 1], q[:, 2]], 1)   # forward, outside, up


def outline(L):
    c = lambda u, v, r: np.hypot(L[:, 0] - u, L[:, 1] - v) - r
    return sun(sun(c(58, 1, 52), c(20, 1, 43), 30), c(-10, 0, 38), 34)


def shoe(P, side):
    """Low trainer: toe box, vamp, heel counter, padded collar, strap, stitched lines."""
    L = foot_frame(P, side)
    u, v, w = L.T
    av = np.stack([u, np.abs(v), w], 1)
    d = ell(L, (62, 1, 18), (47, 49, 30))
    d = sun(d, cone(L, (50, 0, 26), (8, 0, 52), 27, 31), 16)
    d = sun(d, ell(L, (-10, 0, 34), (36, 36, 42)), 16)
    d = -sun(-d, -(outline(L) + 3), 8)
    d = np.maximum(d, 10 - w)
    d = ssub(d, ell(L, (-6, 0, 86), (30, 27, 22)), 6)
    toe = np.abs(np.hypot((u - 30) / 1.0, v * 0.92) - 44)
    d += 1.3 * bump(toe, 1.2) * (u > 34)                                                    # toe cap seam
    d += 1.0 * bump(u + 2 - 0.3 * (w - 20), 1.1) * (np.abs(v) > 14)                          # counter seam
    band = np.abs(u - 42 + 0.75 * (w - 40)) - 12
    strap = -sun(-(d - 4.5), -np.maximum(band, 24 - w), 2)
    d = np.minimum(d, strap + 0.0)
    st = np.maximum(np.abs(u - 14 + 0.35 * (w - 20)) - 6.5, np.maximum(w - 44, 10 - w))
    return np.minimum(d, np.maximum(d - 1.0, st))


def shoe_colour(P, side):
    L = foot_frame(P, side)
    u, v, w = L.T
    c = np.repeat(to_linear(srgb(30, 30, 33))[None], len(P), 0)
    st = (np.abs(u - 14 + 0.35 * (w - 20)) < 6.3) & (w < 43) & (np.abs(v) > 20) & ~((np.abs(u - 42 + 0.75 * (w - 40)) < 12) & (w > 24))
    c[st] = to_linear(srgb(226, 212, 196))
    toe = np.abs(np.hypot((u - 30), v * 0.92) - 47.5)
    dash = (toe < 0.8) & (u > 34) & (np.sin(np.arctan2(v, u - 30) * 60) > 0)
    c[dash] = to_linear(srgb(150, 146, 142))
    return c


def sole(P, side):
    L = foot_frame(P, side)
    o, w = outline(L), L[:, 2]
    a, b = o - 2.5 + 0.0, np.abs(w - 8.5) - 8.5
    r = 4.0
    d = np.minimum(np.maximum(a + r, b + r), 0) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0)) - r
    return d + 0.8 * bump(w - 12.5, 1.0)


def plinth(R=258, top=-20.0, bot=-92.0, cy=-22.0, n=360):
    pr = spline([(0.5, top), (R * 0.5, top), (R - 12, top), (R - 6, top - 0.8), (R - 1.5, top - 5), (R + 2, top - 16), (R + 9, bot + 12), (R + 9.5, bot + 4), (R + 6, bot), (R * 0.5, bot), (0.5, bot)], 200)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = np.stack([CX + pr[:, :1] * np.cos(th), cy + pr[:, :1] * np.sin(th), np.repeat(pr[:, 1:], n, 1)], -1)
    return caps(P)
