"""Lids, mouth and brows in one piece: one drawing for the face that moves."""
from dataclasses import dataclass

import numpy as np

from ..glb import accessor
from .thin import thin

WANTED = {"face_lid": 130, "face_mouth": 180, "face_brow": 90}
DRAWN = 0.1, 4                                                                      # a brow drawn on a piece of skin (Jack: dark in the middle, skin at its edge) needs its points for its colours: how far these go from light to dark, how many times more triangles


@dataclass
class Face:
    v: np.ndarray                                                                       # in the head's own frame
    n: np.ndarray
    c: np.ndarray
    f: np.ndarray
    shapes: np.ndarray                                                                  # (targets, points, 3)
    first: dict                                                                         # node of the full file -> (its first target, how many)


def face(p):
    rows = []
    for i, name, a, f in p.parts:
        if name.startswith("face_"):
            rows.append((name, a["POSITION"][:, :3].astype(float), a["NORMAL"][:, :3].astype(float), a["COLOR_0"][:, :3], f, p.shapes[i]))
    if not rows:
        return None
    jobs = []
    for name, v, n, c, f, s in rows:
        # what counts is the shape at its largest: a lid is nothing while the eye is open
        big = max(range(len(s) + 1), key=lambda k: np.ptp(v if k == 0 else v + s[k - 1], axis=0).prod())
        at = v if big == 0 else v + s[big - 1]
        size = np.ptp(at, 0).max()
        others = np.concatenate([v, *(v + d for d in s)], 1) / size
        want = next(k for q, k in WANTED.items() if name.startswith(q))
        drawn = name.startswith("face_brow") and np.ptp(np.quantile(c.mean(1), [0.05, 0.95])) > DRAWN[0]
        want *= DRAWN[1] if drawn else 1
        jobs.append((f, at, np.c_[n, c, others][:, :32], ([0.02] * 3 + [1.0 if drawn else 0.15] * 3 + [0.25] * others.shape[1])[:32], want, 0.2, []))
    V, N, C, F, first, at, k = [], [], [], [], {}, 0, 0
    total = sum(len(r[5]) for r in rows)
    shapes = []
    for (name, v, n, c, _, s), (g, _) in zip(rows, thin(jobs)):
        used, g = np.unique(g, return_inverse=True)
        V.append(v[used]), N.append(n[used]), C.append(c[used]), F.append(g.reshape(-1, 3) + at)
        d = np.zeros((total, len(used), 3))
        d[k:k + len(s)] = s[:, used]
        shapes.append(d)
        first[name] = (k, len(s))
        at, k = at + len(used), k + len(s)
    return Face(np.concatenate(V), np.concatenate(N), np.concatenate(C), np.concatenate(F), np.concatenate(shapes, 1), first)
