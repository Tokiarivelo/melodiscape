"""Coarser levels over a picture cut in patches. A triangle whose corners lie on different patches shows whatever is between them on the picture: a blue mark on a forehead. Outlines never tell it: `wrong` does.
Keeping the points of the seams in place instead leaves nothing to thin where patches are small (curls): 6 % of wrong colours against 1 %."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

OFF = 60                                                                                # a colour this far from the right one (0-255) is seen as a fault
AT = np.array([[a, b, 1 - a - b] for a, b in ((1 / 6, 1 / 6), (2 / 3, 1 / 6), (1 / 6, 2 / 3), (1 / 3, 1 / 3), (.45, .45), (.45, .1), (.1, .45))])


def patches(f, uv):
    """The patch of the picture each point lies on."""
    _, one = np.unique(np.round(uv * 65535).astype(np.int64), axis=0, return_inverse=True)
    one = one.ravel()
    e = one[np.r_[f[:, [0, 1]], f[:, [1, 2]]]]
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(one.max() + 1,) * 2), directed=False)[1][one]


def places(v):
    """The same number for the points that stand at the same place."""
    return np.unique(np.round(v * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def mended(f, points, patch):
    """Every triangle on one patch: the one of its corners' patches that reaches the other corners best. A corner that has no point there gets a new one, with the picture of the nearest point of the patch.
    Returns (faces, the points with the new ones after them, the patch of each)."""
    f = f.copy()
    v, uv = points["v"], points["uv"]
    place = places(v)
    here = {}
    for i, key in enumerate(zip(place.tolist(), patch.tolist())):
        here.setdefault(key, i)
    trees, mine = {}, {}
    made, source, at = {}, [], []

    def reach(q, i):
        """(how far, the point) of the patch q nearest to the point i; exact when the place itself lies on it."""
        j = here.get((int(place[i]), q))
        if j is not None:
            return 0.0, j
        if q not in trees:
            mine[q] = np.flatnonzero(patch == q)
            trees[q] = cKDTree(v[mine[q]])
        far, k = trees[q].query(v[i])
        return far, int(mine[q][k])

    for t in np.flatnonzero((patch[f] != patch[f][:, :1]).any(1)):
        tries = [(sum(far for far, _ in got), k, q, got) for k, q in enumerate(dict.fromkeys(patch[f[t]].tolist())) for got in [[reach(q, i) for i in f[t]]]]
        _, _, q, got = min(tries)
        for c, (far, j) in enumerate(got):
            i = int(f[t, c])
            if patch[i] == q:
                continue
            if far == 0:
                f[t, c] = j
                continue
            key = (int(place[i]), j)
            if key not in made:
                made[key] = len(v) + len(source)
                source.append(i)
                at.append(j)
            f[t, c] = made[key]
    more = {k: np.concatenate([x, x[source]]) for k, x in points.items()} if source else dict(points)
    if source:
        more["uv"][len(v):] = uv[at]
    return f, more, np.r_[patch, patch[at]] if source else patch


def wrong(fine, f, v, uv, picture):
    """(how far the colours of a level are from those of the finest one at the same places, 0-255; share of its surface where they are plainly wrong)."""
    h, w = picture.shape[:2]

    def seen(f):
        q, p = (np.einsum("sk,fkc->fsc", AT, x[f]).reshape(-1, x.shape[1]) for x in (uv, v))
        c = picture[np.clip((q[:, 1] * h).astype(int), 0, h - 1), np.clip((q[:, 0] * w).astype(int), 0, w - 1)].astype(float)
        a, b, c_ = (v[f[:, k]] for k in range(3))
        return p, c, np.repeat(np.linalg.norm(np.cross(b - a, c_ - a), axis=1), len(AT))

    p0, c0, _ = seen(fine)
    p, c, area = seen(f)
    off = np.linalg.norm(c0[cKDTree(p0).query(p, k=6)[1]] - c[:, None], axis=2).min(1)
    return float((off * area).sum() / area.sum()), float((area * (off > OFF)).sum() / area.sum())
