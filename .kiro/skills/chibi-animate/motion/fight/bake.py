"""What the light body lost, laid on its picture: for each texel a ray goes to the full model and brings back its colour, its normal and its matter."""
import numpy as np
from scipy.ndimage import distance_transform_edt

from . import body, rays, unwrap

# How far over and under the light skin the full one is looked for, the nearest first: from far, a sleeve that hangs against the side brings back the side
REACH = (0.0012, 0.003, 0.006, 0.010)
AGREE = 0.35                                                                            # the surface found looks the same way as the light one, or a further one is tried
OPEN_FAR = 0.16                                                                         # a hollow is what has something nearer than this
THIN = 0.003                                                                            # a triangle narrower than this, and twelve times as long, has no say on where the skin looks
RAYS = 32
COARSER = 4
SHEET = 0.006                                                                           # two cloths nearer than this are one for the light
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
    # a sliver between two rows of points may look anywhere: with a normal of its own it was a dark line beside the nose
    long = np.linalg.norm(v[f] - v[f[:, [1, 2, 0]]], axis=-1).max(1) + 1e-12
    high = np.linalg.norm(n, axis=1) / long
    sliver = (high < THIN) & (high * 12 < long)
    at = f.ravel()
    o = np.argsort(at, kind="stable")
    first = np.searchsorted(at[o], np.arange(len(v) + 1))
    # each corner with each face round its point
    many = np.diff(first)[at]
    corner = np.repeat(np.arange(len(at)), many)
    face = o[np.arange(many.sum()) - np.repeat(np.cumsum(many) - many, many) + np.repeat(first[at], many)] // 3
    same = ((u[corner // 3] * u[face]).sum(1) > np.cos(np.radians(sharp))) | sliver[corner // 3]
    out = np.stack([np.bincount(corner[same], n[face[same], k], len(at)) for k in range(3)], 1)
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
            _, hit, k = rays.meet(L, H, A, N, C, E, D, p[mine] + far * n[mine], -n[mine], 2 * far)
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
    out[..., 0] = hollows(light, uv, side)
    m8 = np.round(out[round_] * 255).astype(np.uint8)
    return c8, n8, m8, lost / len(t)


def hollows(b, uv, side):
    """How open the skin is on each texel of a picture of `side`, 0-1, in the stance where it is most open. Told on a coarser picture (a hollow has no fine line) and read between texels of one patch only: the neighbour on the picture is a stranger."""
    r = np.random.default_rng(5)
    k = (np.arange(RAYS) + r.random(RAYS)) / RAYS
    a = np.arange(RAYS) * 2.39996
    W = np.c_[np.sqrt(k) * np.cos(a), np.sqrt(k) * np.sin(a), np.sqrt(1 - k)]
    patch, flat = unwrap.islands(b.f, uv), np.stack([uv[..., 0], 1 - uv[..., 1]], -1)
    low = side // COARSER
    here, inside = rays.paint(flat * low, low)
    who, at = rays.paint(flat * side, side)
    y, x = np.nonzero(who >= 0)
    X, Y = (x + 0.5) / COARSER - 0.5, (y + 0.5) / COARSER - 0.5
    x0, y0 = np.floor(X).astype(int), np.floor(Y).astype(int)
    cells = [(np.clip(y0 + j, 0, low - 1), np.clip(x0 + i, 0, low - 1), (1 - abs(X - x0 - i)) * (1 - abs(Y - y0 - j))) for j in (0, 1) for i in (0, 1)]
    mine = patch[who[y, x]]
    share = np.stack([w * (here[c, d] >= 0) * (patch[here[c, d]] == mine) for c, d, w in cells], 1)
    alone = np.flatnonzero(share.sum(1) < 0.05)                                       # a patch too small for the coarse picture: its texels are asked one by one
    cy, cx = np.nonzero(here >= 0)
    t = np.r_[here[cy, cx], who[y[alone], x[alone]]]
    w = np.r_[inside[cy, cx], at[y[alone], x[alone]]].astype(float)
    w = np.clip(np.c_[1 - w.sum(1), w], 0, None)
    w /= w.sum(1, keepdims=True)
    best = np.zeros(len(t), np.float32)
    shown = ~np.isin(b.part, [i for i, n in enumerate(b.names) if n.startswith("plinth")])
    for clip, moment in ((None, 0.0),) + STANCES:
        if clip and clip not in b.player.clips:
            continue
        v = body.posed(b, clip, moment)
        L, H, A, N, _, C, E, D = rays.tree(v, b.f[shown])
        n = unit(np.einsum("nk,nkd->nd", w, corners(v, b.f)[t]))
        p = np.einsum("nk,nkd->nd", w, v[b.f[t]])
        if clip is None:                                                             # two cloths at one place show through each other: the one under takes the light of the one over
            r, hit, _ = rays.meet(L, H, A, N, C, E, D, p + SHEET * n, -n, SHEET)
            p = p + np.where(hit >= 0, SHEET - r, 0)[:, None] * n
        best = np.maximum(best, rays.open_sky(L, H, A, N, C, E, D, p + 2e-3 * n, n, W, OPEN_FAR, 1e-3))
    im = np.zeros((low, low))
    im[cy, cx] = best[:len(cy)]
    tell = sum(share[:, i] * im[c, d] for i, (c, d, _) in enumerate(cells)) / np.maximum(share.sum(1), 1e-9)
    tell[alone] = best[len(cy):]
    out = np.zeros((side, side))
    out[y, x] = tell
    return out
