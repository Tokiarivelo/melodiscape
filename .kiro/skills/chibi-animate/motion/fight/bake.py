"""What the light body lost, laid on its picture: for each texel a ray goes to the full model and brings back its colour, its normal and its matter."""
import numpy as np
from scipy.ndimage import distance_transform_edt, uniform_filter

from . import body, rays

# How far over and under the light skin the full one is looked for, the nearest first: from far, a sleeve that hangs against the side brings back the side
REACH = (0.0012, 0.003, 0.006, 0.010)
AGREE = 0.35                                                                            # the surface found looks the same way as the light one, or a further one is tried
OPEN_FAR = 0.16                                                                         # a hollow is what has something nearer than this
RAYS = 32
SHEET = 0.006                                                                           # two cloths nearer than this are one for the light
COARSER = 8
# Moments whose hollows are kept: a shadow that goes when an arm goes up is not painted. The lightest wins.
STANCES = (("victory", 0.45), ("entrance_2", 0.35), ("combo", 0.25), ("down", 0.5))


def unit(x):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-12)


def frame(T, uv, n):
    """The two axes three.js gives a normal map without tangents (`getTangentFrame`): from the triangle's own slope on the picture, square to the smooth normal n."""
    e, g = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    s, t = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    # any two directions on the triangle give the same axes: the screen's are replaced by its edges, turned the way a seen face turns
    a, b = np.cross(g, n), np.cross(n, e)
    x, y = a * s[:, :1] + b * t[:, :1], a * s[:, 1:] + b * t[:, 1:]
    k = 1 / np.sqrt(np.maximum((x * x).sum(1), (y * y).sum(1)) + 1e-30)[:, None]
    return x * k, y * k


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def nearest(there):
    """For each texel the nearest painted one: what lies between the patches takes its colour, nothing bleeds when the picture is halved."""
    return tuple(distance_transform_edt(~there, return_distances=False, return_indices=True))


def corners(v, f, sharp=48):
    """A normal for each corner of each face: the mean of the faces round the point that look nearly the same way, so that a flat sole stays flat up to its edge."""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    u = unit(n)
    who, at = np.repeat(np.arange(len(f)), 3), f.ravel()
    o = np.argsort(at, kind="stable")
    first = np.searchsorted(at[o], np.arange(len(v) + 1))
    out = np.empty((len(at), 3))
    near = np.cos(np.radians(sharp))
    for p in range(len(v)):
        mine = o[first[p]:first[p + 1]]
        if len(mine):
            w = who[mine]
            out[mine] = (u[w] @ u[w].T > near) @ n[w]
    return unit(out).reshape(-1, 3, 3)


def bake(full, light, owner, uv, smooth, drawn, side):
    """full: the figure as it is; light: its light body; smooth: the normal of each corner; uv (faces, 3, 2) from 0 to 1, up. Returns (colour, normal, matter) pictures of `side`, first row on top, 8 bits."""
    flat = np.stack([uv[..., 0] * side, (1 - uv[..., 1]) * side], -1)
    who, at = rays.paint(flat, side)
    y, x = np.nonzero(who >= 0)
    t, w = who[y, x], at[y, x].astype(float)
    w = np.c_[1 - w.sum(1), w]
    f = light.f[t]
    mix = lambda q: np.einsum("nk,nkd->nd", w, q[f])
    p, n = mix(light.v), unit(np.einsum("nk,nkd->nd", w, smooth[t]))
    colour, normal = mix(light.c), n.copy()
    matter = full.matter[owner[t]].astype(float)
    lost = 0
    for i in np.unique(owner):
        mine = np.flatnonzero(owner[t] == i)
        # what is drawn on this part (the line of a mouth, a button) is looked for first: it lies over the skin, and the skin is nearer
        over = np.flatnonzero(np.isin(full.part, [a for a, b in drawn.items() if b == i]))
        own = np.flatnonzero(full.part == i)
        trees = {k: (s, rays.tree(full.v, full.f[s])) for k, s in (("over", over), ("own", own)) if len(s)}
        for which, far in [("over", REACH[-1])] * bool(len(over)) + [("own", x) for x in REACH]:
            src, (L, H, A, N, order, C, E, D) = trees[which]
            r, hit, k = rays.meet(L, H, A, N, C, E, D, p[mine] + far * n[mine], -n[mine], 2 * far)
            ok = np.flatnonzero(hit >= 0)
            s = src[order[hit[ok]]]
            g, q = full.f[s], np.c_[1 - k[ok].sum(1), k[ok]]
            m = unit(np.einsum("nk,nkd->nd", q, full.n[g]))
            same = (m * n[mine[ok]]).sum(1) > (AGREE if which == "over" or far < REACH[-1] else -1)
            ok, s, g, q, m = ok[same], s[same], g[same], q[same], m[same]
            at_ = mine[ok]
            colour[at_] = np.einsum("nk,nkd->nd", q, full.c[g])
            matter[at_] = full.matter[full.part[s]]
            says = (m * n[at_]).sum(1) > 0.15                                        # an edge that looks elsewhere: the light normal says it better
            normal[at_[says]] = m[says]
            mine = np.delete(mine, ok)
            if not len(mine):
                break
        lost += len(mine)
    T = light.v[light.f][t]
    X, Y = frame(T, uv[t], n)
    M = np.stack([X, Y, n], -1)
    q = unit(np.linalg.solve(M + 1e-9 * np.eye(3), normal[..., None])[..., 0])
    round_ = nearest(who >= 0)
    out = np.zeros((side, side, 3))
    out[y, x] = srgb(colour)
    c8 = np.round(out[round_] * 255).astype(np.uint8)
    out = np.zeros((side, side, 3))
    out[..., 2] = 1
    out[y, x] = np.where(q[:, 2:] > 0.05, q, [0, 0, 1])
    n8 = np.round(unit(out[round_]) * 127.5 + 127.5).astype(np.uint8)
    out = np.ones((side, side, 3))
    out[y, x, 1:] = matter
    out[..., 0] = hollows(light, flat / COARSER, side // COARSER)
    m8 = np.round(out[round_] * 255).astype(np.uint8)
    return c8, n8, m8, lost / len(t)


def hollows(b, flat, side):
    """How open the skin is, in the stance where it is most open: a picture COARSER times larger than `side`, for a hollow has no fine lines."""
    r = np.random.default_rng(5)
    k = (np.arange(RAYS) + r.random(RAYS)) / RAYS
    a = np.arange(RAYS) * 2.39996
    W = np.c_[np.sqrt(k) * np.cos(a), np.sqrt(k) * np.sin(a), np.sqrt(1 - k)]
    who, at = rays.paint(flat, side)
    y, x = np.nonzero(who >= 0)
    f, w = b.f[who[y, x]], at[y, x].astype(float)
    w = np.c_[1 - w.sum(1), w]
    best = np.zeros(len(f), np.float32)
    shown = ~np.isin(b.part, [i for i, n in enumerate(b.names) if n.startswith("plinth")])
    for clip, moment in ((None, 0.0),) + STANCES:
        if clip and clip not in b.player.clips:
            continue
        v = body.posed(b, clip, moment)
        L, H, A, N, _, C, E, D = rays.tree(v, b.f[shown])
        T = v[f]
        n = unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))
        at = np.einsum("nk,nkd->nd", w, T)
        if clip is None:                                                             # two cloths at one place show through each other: the one under takes the light of the one over
            r, hit, _ = rays.meet(L, H, A, N, C, E, D, at + SHEET * n, -n, SHEET)
            at = at + np.where(hit >= 0, SHEET - r, 0)[:, None] * n
        best = np.maximum(best, rays.open_sky(L, H, A, N, C, E, D, at + 2e-3 * n, n, W, OPEN_FAR, 1e-3))
    im = np.zeros((side, side))
    im[y, x] = best
    im = np.kron(im[nearest(who >= 0)], np.ones((COARSER, COARSER)))
    return uniform_filter(im, COARSER)
