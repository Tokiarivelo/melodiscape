"""Every effect of every move in one store: each effect is one bone, its triangles lie with those of its move, so a move draws one range and nothing is made during a blow."""
from dataclasses import dataclass

import numpy as np

from ..glb import accessor
from . import rays
from .thin import thin

FAR = (0.0025, 0.0035, 0.005, 0.007, 0.01, 0.014)                                        # how far a surface may move, in figure heights where it is seen the largest: the first that holds in MOST
ROUGH = 0.24                                                                            # and never more than this share of how thick the piece is: a drop is a drop with eight faces and the needle of a star keeps its body
SMALL = 12                                                                              # a piece of so few triangles stays as it is
MOST = 16000                                                                            # triangles of effects at the worst moment of all the moves
KINDS = ("floor", "matter", "light")                                                     # in the order they are drawn: a glow that lies on the floor shows through the water, not over it
LOW = 0.18                                                                              # a light that never rises above this lies on the floor, under the water that runs there: a shock ring swells up to 0.174


@dataclass
class Shape:
    v: np.ndarray
    n: np.ndarray
    c: np.ndarray
    look: np.ndarray
    flow: np.ndarray
    f: np.ndarray


@dataclass
class Pool:
    bones: list                                                                         # names of the nodes, in the order of the table
    points: dict                                                                        # v, n, c, look, flow, bone
    faces: dict                                                                         # kind -> faces
    ranges: dict                                                                        # kind -> {clip: [first triangle, how many]}


def shape(p, mesh):
    a = p.g["meshes"][mesh]["primitives"][0]
    if "JOINTS_0" in a["attributes"]:
        raise ValueError("an effect with bones of its own (`puppet`) does not go in the store yet")
    q = {k: accessor(p.g, p.data, i) for k, i in a["attributes"].items()}
    f = accessor(p.g, p.data, a["indices"]).reshape(-1, 3).astype(np.int64)
    look = q["_LOOK"]
    if (look[:, 1] > 0.5).all() and (look[:, 3] > 0.75).all():
        raise ValueError("inked or stone matter does not go in the store yet")
    t = np.c_[q["POSITION"][:, :3], q["NORMAL"][:, :3], q["COLOR_0"], look, q["_FLOW"]].astype(float)
    # points a file cut in two for nothing are one again
    t, one = np.unique(np.round(t, 5), axis=0, return_inverse=True)
    f = one.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    return Shape(t[:, :3], t[:, 3:6], t[:, 6:10], t[:, 10:14], t[:, 14:18], f)


def pieces(s):
    """The faces of each piece of a shape: a tentacle and its suckers, every spark of a burst."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    _, one = np.unique(np.round(s.v, 5), axis=0, return_inverse=True)
    g = one.reshape(-1)[s.f]
    n = g.max() + 1
    _, of = connected_components(coo_matrix((np.ones(2 * len(g)), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (n, n)), directed=False)
    of = of[g[:, 0]]
    order = np.argsort(of, kind="stable")
    return np.split(s.f[order], np.flatnonzero(np.diff(of[order])) + 1)


def thickness(v, f):
    """How thick a piece is: from the middle of its faces to the other side of it. A sheet has no other side: its second extent counts, as for whatever is round."""
    x = v - v.mean(0)
    across = np.ptp(x @ np.linalg.svd(x, full_matrices=False)[2].T, axis=0)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-15
    m, long = v[f].mean(1), across[0]
    best = np.full(len(f), np.inf)
    for way, faces in ((-n, f[:, ::-1]), (n, f)):                                     # drawn on both sides, an effect may be wound either way
        L, H, A, N, _, C, E, D = rays.tree(v, faces)
        r, hit, _ = rays.meet(L, H, A, N, C, E, D, m + 1e-4 * long * way, way, long)
        best = np.where(hit >= 0, np.minimum(best, r), best)
    return min(np.sort(best)[len(best) // 4], np.sort(across)[-2])                     # a quarter of the way up: a needle is thin at its tip


def lighter(shapes, sizes, far):
    """Fewer triangles for each piece of each shape: an effect is told by its colour, its softness and the way it flows, so these are measured with its form.
    sizes: how large each shape is ever shown. A piece is measured by itself: beside a whole wave a drop is nothing, and a splash without drops is a sheet."""
    out, jobs, home = [[] for _ in shapes], [], []
    for k, (s, size) in enumerate(zip(shapes, sizes)):
        extra = np.c_[s.n, s.c, s.look, s.flow[:, :2]]
        for f in pieces(s):
            if len(f) <= SMALL:
                out[k].append(f)
                continue
            used, g = np.unique(f, return_inverse=True)
            g = g.reshape(-1, 3)
            wide = np.ptp(s.v[used], axis=0).max()
            thick = thickness(s.v[used], g)
            # a wide sheet of light is only what its transparency draws: the bright edge of a ring is a fiftieth of it, and lost its round before its unseen border did
            clear = 0.5 if thick > 0.4 * wide and (s.look[used, 3] < 0.25).all() else 0.1
            jobs.append((g, s.v[used], extra[used], [0.02] * 3 + [0.05] * 3 + [clear] + [0.05] * 4 + [0.05] * 2, 4, min(ROUGH * thick, far / max(1e-9, size)) / max(1e-9, wide), []))
            home.append((k, used, f))
    for (k, used, f), (g, _) in zip(home, thin(jobs)):
        out[k].append(used[g] if len(g) else f)
    return [np.concatenate(x) for x in out]


def shown(p, nodes):
    """How large each mesh is ever drawn: {mesh: scale}."""
    out = {}
    of = {i: n["mesh"] for i, n in nodes}
    for name in p.clips:
        for i, path, _, x in p.cache[name]:
            if path == "scale" and i in of:
                out[of[i]] = max(out.get(of[i], 0), float(np.sort(x, axis=1)[:, 1].max()))      # the second axis: a beam drawn very long is not a large thing
    return out


def pool(p, most=MOST):
    """The store with the finest shapes that hold in `most` triangles at the worst moment, and that moment for each clip."""
    for far in FAR:
        store = _pool(p, far)
        told = worst(p, store)
        if max(n for n, _ in told.values()) <= most:
            break
    return store, told, far


def low(p, node, name, v):
    """True when this light lies on the floor all the time it is seen."""
    found = next(((t, x) for i, path, t, x in p.cache[name] if path == "scale" and i == node), None)
    when = [t for t, x in zip(*found) if x.max() > 1e-3] if found else [0.0]
    if not when:
        return False
    for t in {when[0], when[len(when) // 2], when[-1]}:
        M = p.world(name, t)[node]
        if (v @ M[:3, :3].T + M[:3, 3])[:, 1].max() > LOW:
            return False
    return True


def _pool(p, far):
    nodes = [(i, n) for i, n in enumerate(p.nodes) if n["name"].startswith("fx_") and "mesh" in n]
    order = {c: k for k, c in enumerate(p.clips)}
    clip = lambda name: name[3:].rsplit("_", 1)[0]
    nodes.sort(key=lambda q: (order[clip(q[1]["name"])], int(q[1]["name"].rsplit("_", 1)[1])))
    meshes = sorted({n["mesh"] for _, n in nodes})
    shapes = {m: shape(p, m) for m in meshes}
    size = shown(p, nodes)
    for m, f in zip(meshes, lighter(list(shapes.values()), [size.get(m, 1.0) for m in meshes], far)):
        shapes[m].f = f
    points = {k: [] for k in ("v", "n", "c", "look", "flow", "bone")}
    faces, ranges, at = {k: [] for k in KINDS}, {k: {} for k in KINDS}, 0
    for b, (node, n) in enumerate(nodes):
        s = shapes[n["mesh"]]
        used, g = np.unique(s.f, return_inverse=True)
        g = g.reshape(-1, 3)
        for k in ("v", "n", "c", "look", "flow"):
            points[k].append(getattr(s, k)[used])
        points["bone"].append(np.full(len(used), b))
        light = (s.look[used, 3] < 0.25)[g].any(1)
        shines = "floor" if light.all() and low(p, node, clip(n["name"]), s.v[used]) else "light"
        for kind, mine in (("matter", ~light), (shines, light)):
            if mine.any():
                first = sum(len(x) for x in faces[kind])
                r = ranges[kind].setdefault(clip(n["name"]), [first, 0])
                r[1] += int(mine.sum())
                faces[kind].append(g[mine] + at)
        at += len(used)
    return Pool([n["name"] for _, n in nodes], {k: np.concatenate(v) for k, v in points.items()}, {k: np.concatenate(v) if v else np.zeros((0, 3), int) for k, v in faces.items()}, ranges)


def worst(p, store, step=1 / 15):
    """The most triangles of effects shown at one time in each clip: {clip: (triangles, moment)}."""
    size = np.zeros(len(store.bones), int)
    for f in store.faces.values():
        size += np.bincount(store.points["bone"][f[:, 0]], minlength=len(size)) if len(f) else 0
    of = {n: k for k, n in enumerate(store.bones)}
    out = {}
    for name, clip in p.clips.items():
        fades = clip.get("extras", {}).get("fade", {})
        scales = [(of[p.nodes[i]["name"]], t, x) for i, path, t, x in p.cache[name] if path == "scale" and p.nodes[i]["name"] in of]
        best = (0, 0.0)
        for t in np.arange(0, p.length(name), step):
            n = 0
            for k, times, x in scales:
                s = max(np.interp(t, times, x[:, j]) for j in range(3))
                rows = fades.get(store.bones[k])
                if s > 1e-4 and (not rows or np.interp(t, [r[0] for r in rows], [r[1] for r in rows]) > 0.003):
                    n += size[k]
            best = max(best, (int(n), round(float(t), 2)))
        out[name] = best
    return out
