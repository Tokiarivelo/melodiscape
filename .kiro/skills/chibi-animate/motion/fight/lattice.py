"""Fewer rows and columns for what `fx.grid` made. Every piece of every effect is one (tubes, balls, rings, boxes, sheets): whole rows and whole columns go, so a ring stays round, a record keeps its grooves and a bar stays straight."""
import numba as nb
import numpy as np

# One unit for everything, heights of the figure: how far the picture moves. A wrong colour counts for the width it is wrong on.
EDGE, SPREAD = 0.03, 0.5
TURNED = 0.35                                                                           # a normal that looks elsewhere, against a wrong colour
ROUND = 1.2                                                                             # the sides of a round row are seen on its outline, one after the other: they count for more than one bump
FEW = 3                                                                                 # columns of a thread; a glow round as a ball has one more
BALL = (4, 5)                                                                           # rows and columns of a solid ball: with fewer the head of a note is a lozenge
GLOW = 3                                                                                # rows of a ball of light: with its two poles alone there is nothing left of a firefly
STRAIGHT = 0.90                                                                         # a thread that never turns by more than this (the cosine) from one row to the next is a curve
SHARP = 0.5                                                                             # what is firmer than this shows its circle
HALO = 0.05, 4, 6                                                                       # a ball of light larger than this (in heights, as it is shown): rows and columns, or the halo of a star shrinks to a lozenge
DROP = 0.005, (3, 4)                                                                    # a ball of this radius (in heights, as it is shown) is two or three points of a screen: it needs no more
PUSHED = 1.35                                                                           # the sides are pushed out to keep the surface of the row, never more than this
OUTLINE = 2.0                                                                           # a shell of light is seen by its outline alone (rim): its form counts this much more
VAGUE = 0.25                                                                            # a light that dies before its outline (soft): its form counts for this share at least
LINE, LONG = 1.0, 3.0                                                                   # but a long glowing thread draws a line: along it (longer than this many times its width) the line itself is what is seen, and a door stays round


def frame(f, n):
    """(rows, columns, closed) of the faces of a piece over the points 0..n-1, or None when it is not a grid."""
    a, b, c = f[0]
    k = int(c - b) if c > b else 0                                                       # the first square: (0, 1, K + 1)
    if a != 0 or b != 1 or k < 2 or n % k:
        return None
    rows = n // k
    for closed in (True, False):
        if len(f) == 2 * (rows - 1) * (k if closed else k - 1) and (faces(rows, k, closed) == f).all():
            return rows, k, closed
    return None


def faces(rows, k, closed):
    """As `fx.grid` lays them."""
    i, j = (x.ravel() for x in np.meshgrid(np.arange(rows - 1), np.arange(k if closed else k - 1), indexing="ij"))
    m = (j + 1) % k
    return np.stack([np.c_[i * k + j, i * k + m, (i + 1) * k + m], np.c_[i * k + j, (i + 1) * k + m, (i + 1) * k + j]], 1).reshape(-1, 3)


@nb.njit(cache=True)
def off(P, N, A, i, span, share, shine):
    """How far the picture moves when the rows between i and i + span are left out (rows are counted round)."""
    R, K = P.shape[0], P.shape[1]
    j, worst = (i + span) % R, 0.0
    for c in range(K):
        d0, d1, d2 = P[j, c, 0] - P[i, c, 0], P[j, c, 1] - P[i, c, 1], P[j, c, 2] - P[i, c, 2]
        dd = d0 * d0 + d1 * d1 + d2 * d2
        wide = EDGE + SPREAD * np.sqrt(dd)
        for s in range(1, span):
            m = (i + s) % R
            x0, x1, x2 = P[m, c, 0] - P[i, c, 0], P[m, c, 1] - P[i, c, 1], P[m, c, 2] - P[i, c, 2]
            t = min(1.0, max(0.0, (x0 * d0 + x1 * d1 + x2 * d2) / dd)) if dd > 1e-14 else s / span
            e = share * np.sqrt((x0 - t * d0) ** 2 + (x1 - t * d1) ** 2 + (x2 - t * d2) ** 2)
            a = 0.0
            for k in range(A.shape[2]):
                a = max(a, abs(A[m, c, k] - (1 - t) * A[i, c, k] - t * A[j, c, k]))
            n0, n1, n2 = (1 - t) * N[i, c, 0] + t * N[j, c, 0], (1 - t) * N[i, c, 1] + t * N[j, c, 1], (1 - t) * N[i, c, 2] + t * N[j, c, 2]
            q = 1 / (np.sqrt(n0 * n0 + n1 * n1 + n2 * n2) + 1e-9)
            turned = np.sqrt((N[m, c, 0] - n0 * q) ** 2 + (N[m, c, 1] - n1 * q) ** 2 + (N[m, c, 2] - n2 * q) ** 2)
            worst = max(worst, e, wide * max(a, shine * turned))
    return worst


@nb.njit(cache=True)
def along(P, N, A, far, firm, shine):
    """The fewest rows from the first to the last that move the picture less than `far`, and among these the ones that move it least."""
    R = P.shape[0]
    count, error, back = np.full(R, 1 << 30), np.full(R, 1e9), np.zeros(R, np.int64)
    count[0], error[0] = 1, 0.0
    for i in range(R - 1):
        late = 0
        for j in range(i + 1, R):
            e = off(P, N, A, i, j - i, firm, shine)
            if e > far and j > i + 1:
                late += 1
                if late > 3:                                                          # it only gets worse
                    break
                continue
            n, w = count[i] + 1, max(error[i], e)
            if n < count[j] or (n == count[j] and w < error[j]):
                count[j], error[j], back[j] = n, w, i
    out = [R - 1]
    while out[-1]:
        out.append(back[out[-1]])
    return np.array(out[::-1])


@nb.njit(cache=True)
def around(P, N, A, far, few, firm, shine):
    """The same for rows that close on themselves: evenly spread, or a ring has one short side."""
    R = P.shape[0]
    step = max(1, R // 20)
    for n in range(min(few, R), R):
        for first in range(0, (R + n - 1) // n, step):
            at = np.array([(first + (k * R + n // 2) // n) for k in range(n + 1)])
            ok = True
            for k in range(n):
                if at[k + 1] - at[k] > 1 and off(P, N, A, at[k] % R, at[k + 1] - at[k], ROUND * firm, shine) > far:
                    ok = False
                    break
            if ok:
                return at[:n] % R
    return np.arange(R)


def threads(p):
    """Is it a tube that goes somewhere (its rows closed, far from each other), and not a cup or a ring of smoke seen by its sides?"""
    middle = p.mean(1)
    return float(np.ptp(middle, axis=0).max()) > LONG * 2 * float(np.linalg.norm(p - middle[:, None], axis=-1).mean())


def round_(p):
    """A closed form whose outline is a curve the eye knows: a ball, a dome, a ring, a spiral, a crescent. Not lightning, which breaks at every step."""
    if not threads(p):
        return True
    way = np.diff(p.mean(1), axis=0)
    way = way[np.linalg.norm(way, axis=1) > 1e-6]
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    return len(way) > 8 and bool(((way[1:] * way[:-1]).sum(1) > STRAIGHT).all())


def surface(p):
    """What each closed row (rows, columns, 3) goes round."""
    x = p - p.mean(1, keepdims=True)
    return np.linalg.norm(np.cross(x, np.roll(x, -1, 1)).sum(1), axis=1)


CORNERS = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
SIDES = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])   # four corners of each side, seen from outside


SOFT = 0.5                                                                              # how far the corner of a box may be from it, against half its smallest side: a ball is at 0.73


def crate(v, f, c, look, far):
    """A solid piece that is nearly a box, as six flat sides: twelve triangles say it better than eighty round ones. Returns (corners (24, 3), normals, the point of the piece each corner takes its colour from, faces) or None."""
    if look[:, 3].min() < 0.75 or np.ptp(c, axis=0).max() > 0.02:
        return None
    mid = v.mean(0)
    axes = np.linalg.svd(v - mid, full_matrices=False)[2]
    axes[2] *= np.sign(np.linalg.det(axes))
    x = (v - mid) @ axes.T
    lo, hi = x.min(0), x.max(0)
    at = CORNERS * (hi - lo) / 2 + (hi + lo) / 2
    d = np.linalg.norm(at[:, None] - x[None], axis=-1)
    if d.min(1).max() > min(far, SOFT * (hi - lo).min() / 2):
        return None
    a, b, e = (v[f[:, k]] - mid for k in range(3))
    at *= min(1, (abs((np.cross(a, b) * e).sum()) / 6 / np.prod(hi - lo)) ** (1 / 3))       # as much matter as before: with its sharp corners it looked larger, and the gaps between blocks smaller
    q = SIDES.ravel()
    n = np.repeat([[-1, 0, 0], [1, 0, 0], [0, -1, 0], [0, 1, 0], [0, 0, -1], [0, 0, 1]], 4, axis=0) @ axes
    f = (np.array([[0, 1, 2], [0, 2, 3]])[None] + 4 * np.arange(6)[:, None, None]).reshape(-1, 3)
    return at[q] @ axes + mid, n, d.argmin(1)[q], f


def fewer(p, n, c, look, flow, closed, size, far, cols=None, near=None):
    """One piece (rows, columns, ...) with fewer rows and columns. size: how large it is shown; cols: columns already chosen; near: the same as `far` for the circle it draws (the rows of a ring, the rows and the columns of a ball, of a dome). Returns (places, rows kept, columns kept)."""
    seen = np.sqrt(np.clip(c[..., :3], 0, 1)) * c[..., 3:]
    A = np.concatenate([seen, c[..., 3:] * (look[..., 3:] >= 0.25), look[..., :3], flow[..., :1], flow[..., 1:3] * flow[..., 2:3]], -1).astype(float)
    P, N, A = (np.ascontiguousarray(x, float) for x in (p * size, n, A))
    firm = max(VAGUE, 1 / (1 + 32 * float(look[..., 0].mean())))                      # the shader raises the slope to 16 times `soft`
    firm *= 1 + (OUTLINE - 1) * float((look[..., 2] * (look[..., 3] < 0.25)).mean())
    shine = TURNED * float(c[..., 3].max())
    turn = lambda x: np.ascontiguousarray(x.transpose(1, 0, 2))
    area = surface(p) if closed else None
    ball = closed and max(area[0], area[-1]) < 1e-4 * area.max()
    solid = ball and look[..., 3].min() >= 0.25
    wide = float(np.ptp(P, axis=(0, 1)).max())
    least = DROP[1] if wide < 2 * DROP[0] else BALL
    if not solid:
        least = HALO[1:] if wide > HALO[0] else (GLOW, FEW + 1)
    line = max(firm, LINE) if closed and not ball and threads(P) else firm
    ring = closed and not ball and threads(p)
    near = far if near is None or (firm < SHARP and not ring) else min(near, far)         # a cloud has no outline
    rows = along(P, N, A, near, line, shine)
    finer = far
    while ball and len(rows) < min(least[0], len(p)):
        finer *= 0.8
        rows = along(P, N, A, finer, firm, shine)
    if not closed:
        return p[rows][:, (cols := along(turn(P), turn(N), turn(A), far, firm, shine))], rows, cols
    cols = cols if cols is not None else np.sort(around(turn(P), turn(N), turn(A), far if ring else near, least[1] if ball else FEW, firm, shine))
    q = p[rows][:, cols]
    if len(cols) < p.shape[1]:
        k = np.clip(np.sqrt(area[rows] / np.maximum(surface(q), 1e-15)), 1, PUSHED)
        q = q.mean(1, keepdims=True) + (q - q.mean(1, keepdims=True)) * k[:, None, None]
    return q, rows, cols
