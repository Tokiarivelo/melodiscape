"""Signed distance kit: volumes blended like clay, meshed sparsely; lofts and tubes for cloth and hair.

Units are the reference figure's pixels. x = image right, y = depth (front is negative), z = up. numpy only, plus
scikit-image for marching cubes. A field is a function P (N, 3) -> distance (N,), negative inside.
"""
import numpy as np


def V(*a):
    return np.array(a, float)


def ell(P, c, r):
    """Ellipsoid (first-order distance)."""
    q = (P - V(*c)) / V(*r)
    k0 = np.sqrt((q * q).sum(1)) + 1e-9
    k1 = np.sqrt(((q / V(*r)) ** 2).sum(1)) + 1e-9
    return k0 * (k0 - 1) / k1


def cone(P, a, b, ra, rb):
    """Capsule whose radius goes from ra to rb."""
    a, b = V(*a), V(*b)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab + 1e-9), 0, 1)
    return np.sqrt(((P - a - t[:, None] * ab) ** 2).sum(1)) - (ra + (rb - ra) * t)


def chain(P, pts, k=0.0):
    """Capsules through pts = [(x, y, z, r), ...]: a finger, a lip, an ear's rim."""
    if len(P) > 3000:                                    # far points only need to know that they are far
        a = np.array(pts, float)
        r = a[:, 3].max()
        far = np.linalg.norm(np.maximum(np.maximum(a[:, :3].min(0) - P, P - a[:, :3].max(0)), 0), axis=1) - r
        near = far < 60
        if near.mean() < 0.9:
            if near.any():
                far[near] = np.concatenate([chain(Q, pts, k) for Q in np.array_split(P[near], max(1, near.sum() // 2900 + 1))])
            return far
    d = None
    for p, q in zip(pts[:-1], pts[1:]):
        e = cone(P, p[:3], q[:3], p[3], q[3])
        d = e if d is None else (sun(d, e, k) if k else np.minimum(d, e))
    return d


def sun(a, b, k):
    """Smooth union: k is the width of the fillet."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def ssub(a, b, k):
    """a minus b, with a rounded edge."""
    return -sun(-a, b, k)


def sint(a, b, k):
    return -sun(-a, -b, k)


def curve(P, pts, n=24, k=0.0):
    """A smooth roll through pts = [(x, y, z, r), ...] (chain on the spline: no beads)."""
    return chain(P, [tuple(q) for q in spline(pts, n)], k)


def spline(pts, n):
    """Catmull-Rom through pts (M, D), n samples, even in chord length."""
    pts = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(pts[:, :3], axis=0), axis=1), 1e-6))]
    return pchip(d / d[-1], pts, np.linspace(0, 1, n))


def pchip(x, y, t):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(x, y, axis=0)(np.clip(t, x[0], x[-1]))


def table(rows, t):
    """Smooth lookup in a table [(key, v1, v2, ...)] whatever the order of its keys."""
    a = np.array(sorted(rows), float)
    return pchip(a[:, 0], a[:, 1:], t)


def smooth01(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def bump(t, w):
    return np.exp(-(t / w) ** 2)


def mesh(field, lo, hi, step, block=10):
    """Marching cubes of a field in the box lo..hi, only evaluated next to its surface. Returns (verts, faces)."""
    from skimage.measure import marching_cubes
    lo, hi = V(*lo), V(*hi)
    nb = np.ceil((hi - lo) / (step * block)).astype(int)
    n = nb * block + 1
    size = step * block
    cen = np.stack(np.meshgrid(*[lo[i] + size * (np.arange(nb[i]) + 0.5) for i in range(3)], indexing="ij"), -1)
    dc = evaluate(field, cen.reshape(-1, 3)).reshape(nb)
    vol = np.empty(n, np.float32)
    vol[:] = np.pad(np.repeat(np.repeat(np.repeat(dc, block, 0), block, 1), block, 2), ((0, 1),) * 3, mode="edge")
    near, done = np.argwhere(np.abs(dc) < size * 1.25), np.zeros(nb, bool)
    ax = np.arange(block + 1)
    loc = np.stack(np.meshgrid(ax, ax, ax, indexing="ij"), -1).reshape(-1, 3)
    while len(near):
        done[tuple(near.T)] = True
        crossed = []
        for i in range(0, len(near), 400):
            b = near[i:i + 400]
            idx = b[:, None] * block + loc[None]
            d = evaluate(field, (lo + idx * step).reshape(-1, 3)).reshape(len(b), -1)
            vol[idx[..., 0], idx[..., 1], idx[..., 2]] = d
            for k in range(3):                                                          # a surface that leaves the block by a side goes on in the next one, whatever the
                for side, way in ((0, -1), (block, 1)):                                 # field said there: a bent field is no distance, and a block left out made a step
                    x = d[:, loc[:, k] == side] < 0
                    crossed.append(b[x.any(1) & ~x.all(1)] + way * np.eye(3, dtype=int)[k])
        near = np.unique(np.concatenate(crossed), axis=0)
        near = near[((near >= 0) & (near < nb)).all(1)]
        near = near[~done[tuple(near.T)]]
    v, f, _, _ = marching_cubes(vol, 0.0)
    return v * step + lo, f[:, ::-1].astype(np.int64)


def evaluate(field, P, n=400000):
    return np.concatenate([field(P[i:i + n]) for i in range(0, len(P), n)])


def grad(field, P, h=0.6):
    g = np.stack([evaluate(field, P + e) - evaluate(field, P - e) for e in np.eye(3) * h], 1)
    return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)


def relax(v, f, it=6, lam=0.5, mu=-0.53):
    """Taubin smoothing: removes the grid's steps, keeps the volume."""
    import scipy.sparse as sp
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v), len(v))).tocsr()
    A = ((A + A.T) > 0).astype(float)
    D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1))
    L = D @ A
    for _ in range(it):
        for s in (lam, mu):
            v = v + s * (L @ v - v)
    return v


def grid_faces(nu, nv, closed=False):
    """Quads of a grid of nv rows of nu points (index = row * nu + col); closed joins the last column to the first."""
    m = nu if closed else nu - 1
    i, j = np.meshgrid(np.arange(m), np.arange(nv - 1))
    a = (j * nu + i).ravel()
    b = (j * nu + (i + 1) % nu).ravel()
    return np.stack([a, b, b + nu, a + nu], 1)


def grid_normals(G, closed=False):
    """Unit normals of a grid of points (nv, nu, 3)."""
    if closed:
        du = np.roll(G, -1, 1) - np.roll(G, 1, 1)
    else:
        du = np.gradient(G, axis=1)
    dv = np.gradient(G, axis=0)
    n = np.cross(du, dv)
    return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)


def sheet(G, thick, closed=False):
    """A cloth: grid (nv, nu, 3) given a thickness inward (-normal), edges closed. Returns verts, quads."""
    n = grid_normals(G, closed)
    nv, nu = G.shape[:2]
    lo = G - n * thick
    v = np.concatenate([G.reshape(-1, 3), lo.reshape(-1, 3)])
    q = grid_faces(nu, nv, closed)
    N = nu * nv
    f = [q, q[:, ::-1] + N]
    m = nu if closed else nu - 1
    i = np.arange(m)
    j = (i + 1) % nu
    f.append(np.stack([j, i, i + N, j + N], 1))
    t = (nv - 1) * nu
    f.append(np.stack([t + i, t + j, t + j + N, t + i + N], 1))
    if not closed:
        r = np.arange(nv - 1) * nu
        f.append(np.stack([r, r + nu, r + nu + N, r + N], 1))
        r = r + nu - 1
        f.append(np.stack([r + nu, r, r + N, r + nu + N], 1))
    return v, np.concatenate(f)


def tubes(paths, radii, sides=3):
    """Many strands at once: paths (S, K, 3), radii (S, K). Returns verts, quads (ends closed by a taper)."""
    T = np.gradient(paths, axis=1)
    T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-9
    ref = np.where(np.abs(T[..., 2:3]) < 0.9, V(0, 0, 1), V(1, 0, 0))
    A = np.cross(T, ref)
    A /= np.linalg.norm(A, axis=-1, keepdims=True) + 1e-9
    B = np.cross(T, A)
    S, K = radii.shape
    a = 2 * np.pi * np.arange(sides) / sides
    ring = (A[:, :, None] * np.cos(a)[None, None, :, None] + B[:, :, None] * np.sin(a)[None, None, :, None])
    v = (paths[:, :, None] + ring * radii[:, :, None, None]).reshape(-1, 3)
    q = grid_faces(sides, K, True)
    f = (q[None] + (np.arange(S) * K * sides)[:, None, None]).reshape(-1, 4)
    return v, f[:, ::-1]


def noise(P, scale, seed=0):
    """Cheap smooth noise in -1..1: sines along random directions."""
    r = np.random.default_rng(seed)
    d = r.normal(size=(7, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return np.sin((P @ d.T) * (2 * np.pi / scale) * r.uniform(0.6, 1.5, 7) + r.uniform(0, 6.28, 7)).mean(1) * 1.6
