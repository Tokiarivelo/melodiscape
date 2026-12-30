"""The light body: what nobody sees goes, the points that stay are the full model's own, everything lies on one picture."""
import fnmatch
from dataclasses import dataclass

import numpy as np

from ..play import Player
from . import rays
from .thin import thin

VIEWS = [(az, el) for el, n in ((8, 8), (48, 5), (-32, 5)) for az in np.arange(n) * 360 / n + el]
SIZE, SPAN = 480, 2.0                                                                   # the depth pictures: pixels, and what they show in figure heights
TIMES = 3                                                                               # moments looked at in each clip
# A part that lies this near to a larger one is drawn on it, not kept as a shape: the line of a mouth, a crease
FLAT = 0.007
KEEP_SHAPE = ("lash", "eye", "brow", "lamp", "chain", "cable")
# How much finer than the rest a part is measured (shape, picture)
FINE = {"head": (1.5, 1.6), "eye*": (1.5, 3.0), "lash*": (1.6, 1.6), "hand_*": (1.3, 1.1), "hat": (0.8, 0.9), "chain": (0.4, 0.4), "lamp_*": (0.8, 0.8), "plinth": (0.5, 0.35), "sole*": (0.7, 0.6)}
THICK = 0.016                                                                           # a part thinner than this is measured finer, or a cord is lost


@dataclass
class Body:
    """Points of every part in one table, in the pose the figure was modelled in."""
    v: np.ndarray
    n: np.ndarray
    c: np.ndarray                                                                       # linear colours
    f: np.ndarray
    joints: np.ndarray
    weights: np.ndarray
    part: np.ndarray                                                                    # of each face
    names: list
    matter: np.ndarray                                                                  # (parts, 2): roughness, metal
    player: Player


def fine(name, k):
    return next((v[k] for p, v in FINE.items() if fnmatch.fnmatch(name, p)), 1.0)


def read(path):
    p = Player(path)
    M = p.world(None, 0)
    J = M[p.skin["joints"]] @ p.ibm
    v, n, c, f, j, w, part, names, matter = [], [], [], [], [], [], [], [], []
    at = 0
    for i, name, a, faces in p.parts:
        if not name.startswith("skin_"):
            continue
        m = np.einsum("nk,nkij->nij", a["WEIGHTS_0"], J[a["JOINTS_0"]])
        v.append(np.einsum("nij,nj->ni", m[:, :3, :3], a["POSITION"][:, :3]) + m[:, :3, 3])
        q = a["NORMAL"][:, :3].astype(float)
        n.append(q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-12))
        c.append(a["COLOR_0"][:, :3])
        f.append(faces + at)
        j.append(a["JOINTS_0"].astype(np.int64))
        w.append(a["WEIGHTS_0"])
        part.append(np.full(len(faces), len(names)))
        names.append(name[5:])
        pbr = p.g["materials"][p.g["meshes"][p.nodes[i]["mesh"]]["primitives"][0].get("material", 0)].get("pbrMetallicRoughness", {})
        matter.append((pbr.get("roughnessFactor", 1), pbr.get("metallicFactor", 1)))
        at += len(v[-1])
    return Body(*(np.concatenate(x) for x in (v, n, c, f, j, w, part)), names, np.array(matter), p)


def posed(b, clip, t, v=None, joints=None, weights=None):
    """The points of the body at a moment of a clip (None: as modelled)."""
    p = b.player
    M = p.world(clip, t)[p.skin["joints"]]
    rest = p.world(None, 0)[p.skin["joints"]]
    S = M @ np.linalg.inv(rest)
    v, joints, weights = (b.v, b.joints, b.weights) if v is None else (v, joints, weights)
    m = np.einsum("nk,nkij->nij", weights, S[joints])
    return np.einsum("nij,nj->ni", m[:, :3, :3], v) + m[:, :3, 3]


def eyes(v, centre, views=VIEWS):
    """The points in every view: (views, points, 3) in pixels, z towards the eye."""
    out = np.empty((len(views), len(v), 3))
    for k, (az, el) in enumerate(views):
        a, e = np.radians([az, el])
        look = np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)])
        right = np.array([np.cos(a), 0, -np.sin(a)])
        q = v - centre
        out[k] = np.stack([SIZE / 2 + q @ right * SIZE / SPAN, SIZE / 2 - q @ np.cross(look, right) * SIZE / SPAN, q @ look], 1)
    return out


def moments(p, each=TIMES):
    out = [(None, 0.0)]
    for name in p.clips:
        long = p.length(name)
        out += [(name, long * (k + 0.5) / each) for k in range(each)]
    return out


def seen(b, each=TIMES):
    """For each face: how often its front and its back are seen, in every clip and from all round. The plinth is looked at apart: it is thrown alone."""
    plinth = np.isin(b.part, [i for i, n in enumerate(b.names) if n.startswith("plinth")])
    front, back = np.zeros(len(b.f), np.int64), np.zeros(len(b.f), np.int64)
    for clip, t in moments(b.player, each):
        v = posed(b, clip, t)
        for some in (~plinth, plinth) if clip is None else (~plinth,):
            f = b.f[some]
            P = eyes(v, v[np.unique(f)].mean(0) if len(f) else np.zeros(3))
            Z = rays.depths(P, f, SIZE, 0.02)
            a, z = rays.in_front(P, f, Z, 1.2 * SPAN / SIZE)
            front[some] += a
            back[some] += z
    return front, back


def remembered(b, src):
    """`seen`, once for each file: the longest step, and the same for every other setting. Kept in the scratch folder of the tools."""
    import hashlib
    import os
    from pathlib import Path

    mark = hashlib.sha256(Path(src).read_bytes() + repr((VIEWS, SIZE, SPAN, TIMES, len(b.f), b.f[::97].tolist())).encode()).hexdigest()[:16]
    at = Path(os.environ.get("WORK", "/tmp/mw-models")) / ("seen-%s.npy" % mark)
    if at.exists():
        return np.load(at)
    out = np.stack(seen(b))
    at.parent.mkdir(parents=True, exist_ok=True)
    np.save(at, out)
    return out


def spread(b, keep, rounds=2):
    """The faces beside those that are kept too: no crack at the edge of what is seen."""
    for _ in range(rounds):
        on = np.zeros(len(b.v), bool)
        on[b.f[keep]] = True
        keep = keep | on[b.f].any(1)
    return keep


def hosts(full, b, keep):
    """Parts drawn on a larger one: {part: host}. What counts is how far their seen points (of b) lie from the points of the full model."""
    from scipy.spatial import cKDTree

    size = {i: (b.part[keep] == i).sum() for i in range(len(b.names))}
    area = np.linalg.norm(np.cross(b.v[b.f[:, 1]] - b.v[b.f[:, 0]], b.v[b.f[:, 2]] - b.v[b.f[:, 0]]), axis=1)
    big = [i for i in size if size[i] and area[(b.part == i) & keep].sum() > 0.02 and not b.names[i].startswith(KEEP_SHAPE)]
    trees = {i: cKDTree(full.v[np.unique(full.f[full.part == i])]) for i in big}
    out = {}
    for i, name in enumerate(b.names):
        if i in trees or not size[i] or name.startswith(KEEP_SHAPE):
            continue
        q = b.v[np.unique(b.f[(b.part == i) & keep])]
        far = {j: np.quantile(t.query(q)[0], 0.97) for j, t in trees.items()}
        j = min(far, key=far.get)
        if far[j] < FLAT:
            out[i] = j
    return out


def codes(b, seed=3, wide=8):
    """The weights of a point in a few numbers: two points that follow the same bones have the same ones."""
    r = np.random.default_rng(seed)
    k = r.normal(size=(b.joints.max() + 1, wide))
    k /= np.linalg.norm(k, axis=1, keepdims=True)
    return np.einsum("nk,nkd->nd", b.weights, k[b.joints])


def ruler(b):
    """How much finer each part is measured: the face, the hands, and all that is thin."""
    T = b.v[b.f]
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    mid = b.v.mean(0)
    room = np.einsum("ij,ij->i", T[:, 0] - mid, np.cross(T[:, 1] - mid, T[:, 2] - mid)) / 6
    n = len(b.names)
    thick = 2 * np.abs(np.bincount(b.part, room, n)) / (np.bincount(b.part, area, n) + 1e-12)
    return np.array([fine(name, 0) for name in b.names]) * np.clip(THICK / (thick + 1e-6), 1, 3)


def fewer(b, f, wanted, error, turn=0.003, bend=0.012):
    """`wanted` faces over the points of the full model: the face, the hands and the cords measured finer, points that follow other bones kept apart."""
    owner = np.zeros(len(b.v), np.int64)
    owner[b.f.ravel()] = np.repeat(b.part, 3)
    # parts are apart from each other: each may be measured with its own ruler
    (got, far), = thin([(f, b.v * ruler(b)[owner][:, None], np.c_[b.n, codes(b)], [turn] * 3 + [bend] * 8, wanted, error, [])])
    return got, owner[got[:, 0]], far


def tight(b, f, part):
    """The same body with only these faces and the points they use."""
    used, g = np.unique(f, return_inverse=True)
    return Body(b.v[used], b.n[used], b.c[used], g.reshape(-1, 3), b.joints[used], b.weights[used], part, b.names, b.matter, b.player)


def welded(b):
    """Points of one part that lie on each other and follow the same bones are one: a file cuts them for a colour or an edge, which the picture will hold. The two lips of a seam follow
    different bones and stay two."""
    owner = np.zeros(len(b.v), np.int64)
    owner[b.f.ravel()] = np.repeat(b.part, 3)
    _, first, one = np.unique(np.c_[owner, np.round(b.v * 5e4), np.round(codes(b) * 40)].astype(np.int64), axis=0, return_index=True, return_inverse=True)
    one = one.reshape(-1)
    n = np.stack([np.bincount(one, b.n[:, k]) for k in range(3)], 1)
    f = one[b.f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    return Body(b.v[first], n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12), b.c[first], f[ok], b.joints[first], b.weights[first], b.part[ok], b.names, b.matter, b.player)


def coarse(b):
    """The full model without the triangles that say nothing: what is seen is looked for on this one."""
    f, part, _ = fewer(b, b.f, 110000, 0.0012, 0.001, 0.004)
    return tight(b, f, part)
