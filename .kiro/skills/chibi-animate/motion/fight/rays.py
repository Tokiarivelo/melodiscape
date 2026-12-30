"""Rays and depth pictures, in numbers only (numba): what is seen of a figure from all round, and what a ray meets."""
import numba as nb
import numpy as np

LEAF = 4


@nb.njit(parallel=True, cache=True)
def depths(P, F, size, near):
    """Depth pictures of the points P (views, points, 3: x and y in pixels, z towards the eye), one for each view."""
    out = np.full((P.shape[0], size, size), -1e9, np.float32)
    for k in nb.prange(P.shape[0]):
        for t in range(F.shape[0]):
            a, b, c = P[k, F[t, 0]], P[k, F[t, 1]], P[k, F[t, 2]]
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(area) < 1e-9:
                continue
            x0, x1 = max(0, int(np.ceil(min(a[0], b[0], c[0])))), min(size - 1, int(np.floor(max(a[0], b[0], c[0]))))
            y0, y1 = max(0, int(np.ceil(min(a[1], b[1], c[1])))), min(size - 1, int(np.floor(max(a[1], b[1], c[1]))))
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / area
                    v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / area
                    w = 1 - u - v
                    if u < -near or v < -near or w < -near:
                        continue
                    z = u * a[2] + v * b[2] + w * c[2]
                    if z > out[k, y, x]:
                        out[k, y, x] = z
    return out


@nb.njit(parallel=True, cache=True)
def in_front(P, F, Z, slack):
    """For each triangle: how many views show its front, how many its back (its middle or a point near a corner lies on the depth picture)."""
    n, size = F.shape[0], Z.shape[1]
    front, back = np.zeros(n, np.int32), np.zeros(n, np.int32)
    for t in nb.prange(n):
        for k in range(P.shape[0]):
            a, b, c = P[k, F[t, 0]], P[k, F[t, 1]], P[k, F[t, 2]]
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            for s in range(4):
                u, v = (1 / 3, 1 / 3) if s == 0 else ((0.8, 0.1) if s == 1 else ((0.1, 0.8) if s == 2 else (0.1, 0.1)))
                w = 1 - u - v
                x, y = int(np.round(u * a[0] + v * b[0] + w * c[0])), int(np.round(u * a[1] + v * b[1] + w * c[1]))
                if x < 0 or y < 0 or x >= size or y >= size:
                    continue
                if u * a[2] + v * b[2] + w * c[2] >= Z[k, y, x] - slack:
                    if area < 0:                                                     # y goes down in a picture
                        front[t] += 1
                    else:
                        back[t] += 1
                    break
    return front, back


def tree(v, f):
    """A tree of boxes over the triangles (v[f]). Returns (boxes low, boxes high, first child or first triangle, count of triangles or 0, order, corner, edge, edge)."""
    T = v[f].astype(np.float64)
    lo, hi = T.min(1), T.max(1)
    order = np.arange(len(f))
    L, H, A, N = _split(lo, hi, (lo + hi) / 2, order)
    T = T[order]
    return L, H, A, N, order, T[:, 0].copy(), T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]


@nb.njit(cache=True)
def _split(lo, hi, mid, order):
    n = len(order)
    L, H = np.zeros((2 * n + 1, 3)), np.zeros((2 * n + 1, 3))
    A, N = np.zeros(2 * n + 1, np.int64), np.zeros(2 * n + 1, np.int64)
    used, todo = 1, [(0, 0, n)]
    while todo:
        node, a, b = todo.pop()
        o = order[a:b].copy()
        wide = np.zeros(3)
        for k in range(3):
            L[node, k], H[node, k] = lo[o, k].min(), hi[o, k].max()
            wide[k] = mid[o, k].max() - mid[o, k].min()
        if b - a <= LEAF:
            A[node], N[node] = a, b - a
            continue
        ax = int(np.argmax(wide))
        order[a:b] = o[np.argsort(mid[o, ax], kind="mergesort")]
        m = (a + b) // 2
        A[node] = used
        todo.append((used, a, m))
        todo.append((used + 1, m, b))
        used += 2
    return L[:used], H[:used], A[:used], N[:used]


@nb.njit(cache=True, fastmath=True)
def _first(L, H, A, N, C, E, G, ox, oy, oz, dx, dy, dz, far, facing, stack):
    """The first triangle met: (distance, place in the order, u, v). facing: only those that look at where the ray comes from. Numbers, never rows: a row taken in a loop costs more than the test."""
    ix = 1 / dx if abs(dx) > 1e-12 else 1e12
    iy = 1 / dy if abs(dy) > 1e-12 else 1e12
    iz = 1 / dz if abs(dz) > 1e-12 else 1e12
    best, who, bu, bv = far, -1, 0.0, 0.0
    stack[0] = 0
    top = 1
    while top:
        top -= 1
        i = stack[top]
        a, b = (L[i, 0] - ox) * ix, (H[i, 0] - ox) * ix
        t0, t1 = min(a, b), max(a, b)
        a, b = (L[i, 1] - oy) * iy, (H[i, 1] - oy) * iy
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        a, b = (L[i, 2] - oz) * iz, (H[i, 2] - oz) * iz
        t0, t1 = max(t0, min(a, b), 0.0), min(t1, max(a, b), best)
        if t0 > t1:
            continue
        if N[i] == 0:
            stack[top], stack[top + 1] = A[i], A[i] + 1
            top += 2
            continue
        for t in range(A[i], A[i] + N[i]):
            e0, e1, e2, g0, g1, g2 = E[t, 0], E[t, 1], E[t, 2], G[t, 0], G[t, 1], G[t, 2]
            px, py, pz = dy * g2 - dz * g1, dz * g0 - dx * g2, dx * g1 - dy * g0
            det = e0 * px + e1 * py + e2 * pz
            if abs(det) < 1e-18 or (facing and det < 0):
                continue
            sx, sy, sz = ox - C[t, 0], oy - C[t, 1], oz - C[t, 2]
            u = (sx * px + sy * py + sz * pz) / det
            if u < -1e-6 or u > 1 + 1e-6:
                continue
            qx, qy, qz = sy * e2 - sz * e1, sz * e0 - sx * e2, sx * e1 - sy * e0
            v = (dx * qx + dy * qy + dz * qz) / det
            if v < -1e-6 or u + v > 1 + 1e-6:
                continue
            r = (g0 * qx + g1 * qy + g2 * qz) / det
            if 0 <= r < best:
                best, who, bu, bv = r, t, u, v
    return best, who, bu, bv


@nb.njit(parallel=True, cache=True)
def meet(L, H, A, N, C, E, G, O, D, far):
    """For each ray: (distance or far, place in the order or -1, u, v)."""
    n = len(O)
    r, who, uv = np.empty(n), np.empty(n, np.int64), np.empty((n, 2))
    stacks = np.empty((nb.get_num_threads(), 128), np.int64)
    for i in nb.prange(n):
        r[i], who[i], uv[i, 0], uv[i, 1] = _first(L, H, A, N, C, E, G, O[i, 0], O[i, 1], O[i, 2], D[i, 0], D[i, 1], D[i, 2], far, True, stacks[nb.get_thread_id()])
    return r, who, uv


@nb.njit(parallel=True, cache=True)
def open_sky(L, H, A, N, C, E, G, P, M, W, far, start):
    """How open each point is, 0-1: the share of the rays W (rays, 3: round z) that meet nothing nearer than `far`, a near thing counting more."""
    out = np.empty(len(P), np.float32)
    stacks = np.empty((nb.get_num_threads(), 128), np.int64)
    for i in nb.prange(len(P)):
        stack = stacks[nb.get_thread_id()]
        nx, ny, nz = M[i, 0], M[i, 1], M[i, 2]
        ax, ay = (0.0, 1.0) if abs(nx) > 0.7 else (1.0, 0.0)
        tx, ty, tz = -nz * ay, nz * ax, nx * ay - ny * ax
        k = 1 / (np.sqrt(tx * tx + ty * ty + tz * tz) + 1e-12)
        tx, ty, tz = tx * k, ty * k, tz * k
        bx, by, bz = ny * tz - nz * ty, nz * tx - nx * tz, nx * ty - ny * tx
        s = 0.0
        for j in range(len(W)):
            a, b, c = W[j, 0], W[j, 1], W[j, 2]
            r = _first(L, H, A, N, C, E, G, P[i, 0] + nx * start, P[i, 1] + ny * start, P[i, 2] + nz * start, tx * a + bx * b + nx * c, ty * a + by * b + ny * c, tz * a + bz * b + nz * c, far, False, stack)[0]
            s += min(1.0, r / far) ** 0.7
        out[i] = s / len(W)
    return out


@nb.njit(cache=True)
def paint(UV, side):
    """Which triangle each texel of a picture belongs to, and where in it: (triangle or -1, weight of the second corner and of the third)."""
    who = np.full((side, side), -1, np.int64)
    at = np.zeros((side, side, 2), np.float32)
    deep = np.full((side, side), -1e9, np.float32)
    for t in range(len(UV)):
        a, b, c = UV[t, 0], UV[t, 1], UV[t, 2]
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-10:
            continue
        x0, x1 = max(0, int(np.floor(min(a[0], b[0], c[0]) - 1.5))), min(side - 1, int(np.ceil(max(a[0], b[0], c[0]) + 0.5)))
        y0, y1 = max(0, int(np.floor(min(a[1], b[1], c[1]) - 1.5))), min(side - 1, int(np.ceil(max(a[1], b[1], c[1]) + 0.5)))
        la = np.sqrt((c[0] - b[0]) ** 2 + (c[1] - b[1]) ** 2) / abs(area)
        lb = np.sqrt((a[0] - c[0]) ** 2 + (a[1] - c[1]) ** 2) / abs(area)
        lc = np.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) / abs(area)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                X, Y = x + 0.5, y + 0.5
                u = ((b[0] - X) * (c[1] - Y) - (b[1] - Y) * (c[0] - X)) / area
                v = ((c[0] - X) * (a[1] - Y) - (c[1] - Y) * (a[0] - X)) / area
                w = 1 - u - v
                inside = min(u / la, v / lb, w / lc)                                # texels from the nearest side; a texel just outside is painted too
                if inside > -1.0 and inside > deep[y, x]:
                    deep[y, x], who[y, x] = inside, t
                    at[y, x, 0], at[y, x, 1] = v, w
    return who, at
