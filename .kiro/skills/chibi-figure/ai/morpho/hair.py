"""Curls as hair: clumps of strands coiled over the scalp, a dark mass under them, down at the hairline, lashes."""
import numpy as np
from .kit import V, bump, evaluate, grad, mesh, noise, smooth01, tubes
from . import head

# the hair's inner edge on the front panel (z -> half width of the bare forehead), and how much shorter the sides are
FRONT = [(-10, 150), (20, 146), (50, 142), (75, 142), (95, 142), (110, 136), (125, 126)]
FADE = 0.0
# where the fringe hangs lower or stops higher than the profile says (x of the panel -> dz), and the outline's extra depth
FRINGE = [(-125, -4), (-95, -16), (-60, -6), (0, -6), (22, 6), (45, 14), (75, 10), (100, -4), (130, 0)]
MORE = dict(front=5, back=20, top=7, all=0)


def edge(P):
    """How far inside the hair a scalp point is (0 at the hairline)."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    e = z - head.hairline(y) - np.interp(P[:, 0], *np.array(FRINGE, float).T) * smooth01((55 - y) / 30) + 6 * noise(P, 46, 12) * smooth01((60 - y) / 30)
    side = smooth01((y - 50) / 30) * smooth01((118 - y) / 10)          # the temple's edge is upright: measure along y
    e = e * (1 - 0.45 * side)
    # the same edge read on the front panel: the temples' hair comes in over the forehead's corners
    front = np.interp(z, *np.array(FRONT, float).T)
    return np.where(y < 70, np.maximum(e, (x - front) * 1.2 + 4 * noise(P, 30, 14)), e)


def thickness(P):
    t = 15 + 28 * smooth01(edge(P) / 55)
    y, z = P[:, 1], P[:, 2]
    t += MORE["all"] * smooth01(edge(P) / 40)
    t += (8 + MORE["top"]) * smooth01((z - 150) / 60)
    t += MORE["back"] * smooth01((y - 150) / 90) + MORE["front"] * smooth01((20 - y) / 50) * smooth01((z - 105) / 25) - 9 * smooth01((40 - y) / 60) * smooth01((z - 185) / 30)
    return t * (1 - 0.30 * smooth01((10 - P[:, 2]) / 90)) * (1 - FADE * smooth01((120 - P[:, 2]) / 90))


def cap(P):
    """The hair's dark mass: the scalp grown by a share of the thickness, ending in a soft edge at the hairline."""
    e = edge(P)
    t = 0.52 * thickness(P) * smooth01((e + 2) / 24) - 5 * smooth01((4 - e) / 8) - 14 * smooth01((-e - 12) / 20)   # far from the hair it lies deep: it must not show in the orbits
    return head.scalp(P) - t - 3.0 * noise(P, 34, 5) * smooth01(e / 30)


def clear(P):
    """Strands that do not run over the ears."""
    q = P.reshape(-1, 3)
    near = (np.abs(q[:, 0]) > 100) & (q[:, 1] > 95) & (q[:, 1] < 195) & (q[:, 2] < 30)
    d = np.full(len(q), 9.0)
    d[near] = head.ear(q[near])
    d[near & (np.abs(q[:, 0]) > 112) & (q[:, 1] < 182) & (q[:, 1] > 118) & (q[:, 2] < 10)] = -1
    return (d.reshape(P.shape[:2]) > 1.5).all(1)


def scatter(P, dist, rng):
    """Poisson-disc choice among points: dist is each point's own spacing."""
    from scipy.spatial import cKDTree
    order = rng.permutation(len(P))
    tree = cKDTree(P)
    dead = np.zeros(len(P), bool)
    out = []
    for i in order:
        if dead[i]:
            continue
        out.append(i)
        dead[tree.query_ball_point(P[i], dist[i])] = True
    return np.array(out)


def coils(C, A, R, rise, strands, rng, K=22, loose=1.0):
    """Clumps: centres C, axes A, radii R. Each strand winds round its clump's axis over a dome."""
    S = len(C) * strands
    c, a, R = np.repeat(C, strands, 0), np.repeat(A, strands, 0), np.repeat(R, strands)
    rise = np.repeat(rise, strands)
    ref = rng.normal(size=(len(C), 3))
    ref = np.repeat(ref, strands, 0)
    u = np.cross(a, ref)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    w = np.cross(a, u)
    spin = np.repeat(rng.choice([-1, 1], len(C)), strands)
    t = np.linspace(0, 1, K)[None]
    r0 = np.sqrt(rng.uniform(0.12, 1, S))
    r = (r0[:, None] * (1.04 - 0.30 * t)) * R[:, None]
    ph = np.repeat(rng.uniform(0, 6.28, len(C)), strands) + rng.uniform(0, 6.28, S)
    turns = rng.uniform(0.45, 0.95, S)
    ang = ph[:, None] + spin[:, None] * turns[:, None] * 6.283 * t
    ecc = rng.normal(0, 0.055 * loose, (S, 2)) * R[:, None]
    q = np.clip(r / (R[:, None] * 1.12), 0, 1)
    h = rise[:, None] * (np.sqrt(1 - q * q) + rng.normal(0, 0.07 * loose, S)[:, None])
    h -= rise[:, None] * 0.7 * (1 - smooth01(t / 0.18)) + rise[:, None] * 0.35 * smooth01((t - 0.8) / 0.2)
    wob = rng.uniform(0, 6.28, S)[:, None]
    h += 0.10 * R[:, None] * loose * np.sin(ang * 1.0 + wob)            # the coil leans: loops lift off the outline
    P = c[:, None] + (r * np.cos(ang) + ecc[:, :1])[..., None] * u[:, None] + (r * np.sin(ang) + ecc[:, 1:])[..., None] * w[:, None] + h[..., None] * a[:, None]
    return P


def build(seed=8, density=1.0, K=22, thick=1.0):
    """Returns {"cap": (v, f), "curls": (v, q, tone per vertex)}."""
    rng = np.random.default_rng(seed)
    sv, sf = mesh(head.scalp, (-170, -75, -130), (170, 260, 235), 5.0)
    e = edge(sv)
    keep = e > 3
    sv = sv[keep]
    n = grad(head.scalp, sv)
    T = thickness(sv)
    e = e[keep]
    big = (9 + 21 * smooth01(e / 45)) * rng.choice([0.75, 1.0, 1.25], len(e), p=[0.3, 0.4, 0.3])
    paths, rad, tone = [], [], []

    def layer(lift, spacing, size, strands, gauge, tilt, only=None):
        i = np.arange(len(sv)) if only is None else np.flatnonzero(only)
        i = i[scatter(sv[i], big[i] * spacing, rng)]
        C, N, R = sv[i], n[i], big[i] * size * rng.uniform(0.82, 1.22, len(i))
        A = N + rng.normal(0, tilt, N.shape) + V(0, 0, 0.12)
        A /= np.linalg.norm(A, axis=1, keepdims=True)
        rise = R * 0.95
        c = C + N * (T[i] * lift - rise * 0.8)[:, None]
        P = coils(c, A, R, rise, strands, rng, K)
        P = P[clear(P)]
        paths.append(P)
        k = np.linspace(0, 1, P.shape[1])
        rad.append(gauge * (0.35 + 0.65 * np.sin(np.pi * np.clip(k * 0.92 + 0.06, 0, 1)) ** 0.6)[None] * rng.uniform(0.75, 1.25, (len(P), 1)))
        tone.append(np.repeat(rng.uniform(0, 1, len(P))[:, None], P.shape[1], 1))

    layer(0.80, 0.95, 1.0, int(60 * density), 0.95, 0.34)
    layer(1.0, 1.0, 1.0, int(100 * density), 0.74, 0.40)
    # the fringe: curls that hang over the forehead's edge
    f = (e < 20) & (sv[:, 1] < 4)
    layer(1.36, 1.15, 0.95, int(50 * density), 0.6, 0.75, f)
    # loose loops standing off the outline
    layer(1.10, 0.95, 1.0, int(9 * density), 0.40, 0.7)
    # down at the hairline: short curved hairs lying on the skin
    sv2, _ = mesh(head.scalp, (-170, -75, -130), (170, 260, 235), 4.0)
    e2 = edge(sv2)
    near = (e2 > -13) & (e2 < 9) & (sv2[:, 1] < 104)
    b, w = sv2[near], np.exp(np.minimum(e2[near], 0) / 5)              # thick at the edge, a few fine ones further on the skin
    m = int(2000 * density)
    b = b[rng.choice(len(b), m, p=w / w.sum())] + rng.normal(0, 2, (m, 3))
    nb = grad(head.scalp, b)
    b -= nb * evaluate(head.scalp, b)[:, None]
    d = 0.55 * np.cross(nb, rng.normal(size=nb.shape)) + V(0, -0.5, -0.8)
    d -= nb * (d * nb).sum(1, keepdims=True)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.cross(nb, d)
    k = np.linspace(0, 1, K)[None, :, None]
    ln, cu = rng.uniform(8, 17, (len(b), 1, 1)), rng.uniform(-2.4, 2.4, (len(b), 1, 1))
    P = b[:, None] + ln * (np.sin(cu * k) / cu * d[:, None] + (1 - np.cos(cu * k)) / cu * s[:, None]) + nb[:, None] * (0.3 + 1.6 * np.sin(np.pi * k))
    flat = P.reshape(-1, 3)
    sd = evaluate(head.scalp, flat)
    flat += grad(head.scalp, flat) * np.maximum(0.5 - sd, 0)[:, None]
    paths.append(flat.reshape(P.shape))
    rad.append(np.repeat(0.26 * (1 - 0.75 * k[0, :, 0])[None], len(b), 0))
    tone.append(np.full(P.shape[:2], 0.2))
    paths = np.concatenate(paths)
    rad = np.concatenate(rad) * thick
    tone = np.concatenate(tone)
    v, q = tubes(paths, rad, 3)
    return dict(cap=mesh(cap, (-200, -90, -130), (200, 300, 290), 3.0), curls=(v, q, np.repeat(tone.ravel(), 3)))


def printed(seed=8):
    """The hair for a printer: the same mass with curls as solid domes, a spiral groove on each."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    sv, _ = mesh(head.scalp, (-170, -75, -130), (170, 260, 235), 5.0)
    sv = sv[edge(sv) > 6]
    n, T, big = grad(head.scalp, sv), thickness(sv), 15 + 11 * smooth01(edge(sv) / 45)
    i = scatter(sv, big * 1.05, rng)
    c, R, A = sv[i] + n[i] * (T[i] - big[i] * 0.85)[:, None], big[i], n[i]
    u = np.cross(A, rng.normal(size=A.shape))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    w, tree = np.cross(A, u), cKDTree(c)

    def field(P):
        d = cap(P)
        _, k = tree.query(P, 4)
        for j in k.T:
            q = P - c[j]
            r = np.linalg.norm(q, axis=1)
            a, b = (q * u[j]).sum(1), (q * w[j]).sum(1)
            rho = np.hypot(a, b)
            g = 1.5 * np.cos(np.arctan2(b, a) - rho / R[j] * 13)
            d = np.minimum(d, r - R[j] * 0.95 - g * smooth01(rho / 5))
        return d
    return mesh(field, (-215, -100, -130), (215, 310, 300), 2.6)


def lashes(side, seed=3):
    rng = np.random.default_rng(seed)
    from .kit import pchip
    out, rad = [], []
    E = head.EYE
    for upper, n, L, r in ((True, 70, 7.5, 0.34), (False, 36, 3.4, 0.2)):
        x = np.sort(rng.uniform(head.LID[0, 0] + (7 if upper else 13), head.LID[-1, 0] + 3, n))
        z = pchip(head.LID[:, 0], head.LID[:, 2 if upper else 1], x) + (0.6 if upper else -0.4)
        y = E["y"] - np.sqrt(np.maximum((E["r"] + 3.4) ** 2 - (x - E["x"]) ** 2 - z ** 2, 1)) + head.recess(x, z)
        root = np.c_[x, y, z]
        out_x = (x - E["x"]) / 31
        d = np.c_[out_x * 0.75 + rng.normal(0, 0.10, n), -np.ones(n), np.full(n, -0.12 if upper else -0.45) + rng.normal(0, 0.08, n)]
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        ln = L * (0.55 + 0.45 * smooth01((x - head.LID[0, 0] - 7) / 34)) * rng.uniform(0.75, 1.15, n)
        k = np.linspace(0, 1, 9)
        P = root[:, None] + (ln[:, None] * k)[..., None] * d[:, None]
        P[..., 2] += (0.62 if upper else -0.15) * ln[:, None] * k ** 2
        P[..., 1] += 0.25 * ln[:, None] * k ** 2
        out.append(P)
        rad.append(np.repeat((r * (1 - 0.85 * k))[None], n, 0))
    P = np.concatenate(out)
    P[..., 0] *= side
    v, q = tubes(P, np.concatenate(rad), 3)
    return v, (q if side > 0 else q)
