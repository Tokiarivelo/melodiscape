"""Every effect of every move in one store: each effect is one bone, its triangles lie with those of its move, so a move draws one range and nothing is made during a blow."""
import math
from dataclasses import dataclass, replace

import numpy as np

from ..glb import accessor
from . import lattice, solid

FAR = tuple(round(0.0025 * 1.12 ** k, 5) for k in range(27))                                # how far the picture may move, in figure heights where an effect is seen the largest: the first that holds in MOST
CRATE = 0.016                                                                           # how far the corners of a box may stand out of the soft ones it had, in the same heights
WIDE = 24                                                                               # columns of what is large and round
MOST = 17500                                                                            # triangles of effects at the worst moment of all the moves
STORE = 95000                                                                           # triangles of all the moves together: what the file weighs
GREAT, TRUE = 0.5, 0.0025                                                                # a moon, a ring, a dial larger than this (as shown) keeps its circle: never further from it than this share of its size (thirty sides)
CROWD, MOTE, OF, PALE = 400, 0.05, 3, 0.5                                                     # so many pieces smaller than this (in heights, as shown) are a dust: one in three is kept, larger, flat: a point of light has no sides
STEP = 1.2                                                                              # sizes are told apart by this much
KINDS = ("floor", "matter", "light", *solid.KINDS)                                                     # drawn one after the other. Inside a kind, the order of the file: what the full model does with things that stand at one place
LOW = 0.18                                                                              # what never rises above this lies on the floor, under the water that runs there: a shock ring swells up to 0.174, a record lies among its rings


@dataclass
class Shape:
    v: np.ndarray
    n: np.ndarray
    c: np.ndarray
    look: np.ndarray
    flow: np.ndarray
    f: np.ndarray
    piece: np.ndarray = None                                                            # of each face, once it is lighter
    joints: np.ndarray = None                                                           # a puppet: bones of its own
    weights: np.ndarray = None
    solid: str = None                                                                   # "ink", "stone", or None for light and water


@dataclass
class Pool:
    bones: list                                                                         # names of the nodes, in the order of the table
    points: dict                                                                        # v, n, c, look, flow, bone
    faces: dict                                                                         # kind -> faces
    ranges: dict                                                                        # kind -> {clip: [first triangle, how many]}
    puppets: dict = None                                                                # name of a bone that is not an effect itself -> (node, where it rests, its effect)
    first: int = 0                                                                      # the bones of what is solid begin here
    runs: dict = None                                                                   # kind -> number of the run of each face: neighbours may change places inside a run only


def shape(p, mesh):
    a = p.g["meshes"][mesh]["primitives"][0]
    q = {k: accessor(p.g, p.data, i) for k, i in a["attributes"].items()}
    f = accessor(p.g, p.data, a["indices"]).reshape(-1, 3).astype(np.int64)
    t = np.c_[q["POSITION"][:, :3], q["NORMAL"][:, :3], q["COLOR_0"], q["_LOOK"], q["_FLOW"]].astype(float)
    bones = (q["JOINTS_0"].astype(int), q["WEIGHTS_0"].astype(float)) if "JOINTS_0" in q else (None, None)
    s = Shape(t[:, :3], t[:, 3:6], t[:, 6:10], t[:, 10:14], t[:, 14:18], f, None, *bones, solid.kind(t[:, 10:14], t[:, 14:18]))
    if bones[0] is not None and s.solid != "ink":
        raise ValueError("only an inked body may have bones of its own")
    return s


def ground(p, node):
    """The node whose size is that of an effect: itself, or what the bones of a puppet hang from."""
    n = p.nodes[node]
    return p.g["skins"][n["skin"]]["skeleton"] if "skin" in n else node


def pieces(s):
    """(first point, points, faces) of each piece of a shape, as they were joined: a tentacle and its suckers, every spark of a burst."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    n = len(s.v)
    _, of = connected_components(coo_matrix((np.ones(2 * len(s.f)), (np.r_[s.f[:, 0], s.f[:, 1]], np.r_[s.f[:, 1], s.f[:, 2]])), (n, n)), directed=False)
    of = of[s.f[:, 0]]
    order = np.argsort(of, kind="stable")
    for f in np.split(s.f[order], np.flatnonzero(np.diff(of[order])) + 1):
        yield f.min(), f.max() + 1 - f.min(), f - f.min()


def mote(t, n, f):
    """One of a dust as one triangle: its two ends and the width of its middle. Nothing of its roundness is left to soften it: it is made paler by as much."""
    v, _, c, look, flow = t
    _, k, _ = lattice.frame(f, n)
    rows = v.reshape(-1, k, 3)
    mid = rows[len(rows) // 2]
    side = mid[0] - mid.mean(0)
    at = np.stack([rows[0].mean(0), mid.mean(0) + 2 * side, rows[-1].mean(0)])
    at = v.mean(0) + (at - v.mean(0)) * OF ** 0.5
    up = np.cross(at[1] - at[0], at[2] - at[0])
    c, look, flow = (np.tile(x[n // 2], (3, 1)) for x in (c, look, flow))
    c[:, 3] *= PALE
    look[:, 0] = 0
    return np.concatenate([at, np.tile(up / (np.linalg.norm(up) + 1e-12), (3, 1)), c, look, flow], 1)


def circle(v, closed, size):
    """How far the circle of a large round piece may move, or None."""
    wide = size * float(np.ptp(v, axis=(0, 1)).max())
    return TRUE * wide if closed and wide > GREAT and lattice.round_(v) else None


def lighter(s, size, far):
    """The shape with fewer rows and columns in each piece. size: how large it is ever shown. A piece that is no grid stays as it is."""
    out, faces, at, cut = [], [], 0, []
    wide = {}                                                                         # large round forms made with the same columns touch: a record and its rim keep the same ones, or a gap is seen between them
    every = list(pieces(s))
    dust = len(every) >= CROWD and size * float(np.median([np.ptp(s.v[a:a + n], axis=0).max() for a, n, _ in every])) < MOTE
    for first, n, f in every[::OF] if dust else every:
        t = [getattr(s, k)[first:first + n] for k in ("v", "n", "c", "look", "flow")]
        if dust:
            out.append(mote(t, n, f) if lattice.frame(f, n) else np.concatenate(t, 1))
            faces.append((np.array([[0, 1, 2]]) if len(out[-1]) == 3 else f) + at)
            at += len(out[-1])
            continue
        known = lattice.frame(f, n)
        cut.append((t, n, f, known))
        if known and known[2] and known[1] >= WIDE:
            x = [x.reshape(known[0], known[1], -1) for x in t]
            j = lattice.fewer(*x, True, size, far, None, circle(x[0], True, size))[2]
            wide[known[1]] = max(wide.get(known[1], j), j, key=len)
    for t, n, f, known in cut:
        box = lattice.crate(t[0], f, t[2], t[3], CRATE / max(1e-9, size)) if known else None
        if box:
            v, normals, like, f = box
            t = [v, normals] + [x[like] for x in t[2:]]
        elif known:
            rows, k, closed = known
            v, *rest = (x.reshape(rows, k, -1) for x in t)
            v, i, j = lattice.fewer(v, *rest, closed, size, far, wide.get(k) if closed else None, circle(v, closed, size))
            t = [v.reshape(len(i) * len(j), -1)] + [x[i][:, j].reshape(len(i) * len(j), -1) for x in rest]
            f = lattice.faces(len(i), len(j), closed)
        out.append(np.concatenate(t, 1))
        faces.append(f + at)
        at += len(out[-1])
    t, f, piece = np.concatenate(out), np.concatenate(faces), np.repeat(np.arange(len(faces)), [len(x) for x in faces])
    t, one = np.unique(np.round(t, 5), axis=0, return_inverse=True)
    f = one.reshape(-1)[f]
    _, place = np.unique(t[:, :3], axis=0, return_inverse=True)
    q = place.reshape(-1)[f]
    left = (q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 2] != q[:, 0]) & (t[f, 9].max(1) > 0)    # the pole of a ball, a corner nobody sees
    return Shape(t[:, :3], t[:, 3:6], t[:, 6:10], t[:, 10:14], t[:, 14:18], f[left], piece[left])


def shown(p, nodes):
    """How large each effect is ever drawn: {number of its node: scale}. The same ring is a bracelet in one move and a door in another: each has its own. A ring that spreads is at its largest when nothing is left of it: what is half gone counts for less."""
    out = {}
    of = {ground(p, i): (i, n) for i, n in nodes}
    for name, clip in p.clips.items():
        fades = clip.get("extras", {}).get("fade", {})
        for i, path, t, x in p.cache[name]:
            if path == "scale" and i in of:
                i, n = of[i]
                rows = fades.get(n["name"])
                left = np.minimum(1, 2 * np.interp(t, [r[0] for r in rows], [r[1] for r in rows])) if rows else 1.0
                out[i] = max(out.get(i, 0), float((np.sort(x, axis=1)[:, 1] * left).max()))      # the second axis: a beam drawn very long is not a large thing
    return out


def finest(hold, lo=0):
    """The first distance from `lo` on that holds: finer is always heavier, so it is found by halves. The last one when none does."""
    hi = len(FAR) - 1
    while lo < hi:
        k = (lo + hi) // 2
        lo, hi = (lo, k) if hold(k) else (k + 1, hi)
    return lo


def pool(p, most=MOST, whole=STORE):
    """Each move with the finest shapes that hold in `most` triangles at its worst moment, and all of them in `whole`; that moment for each clip, and the distance of each. One distance for all
    would be that of the heaviest: the field lines of a power had corners because of the leaves of the ultimate."""
    known = read(p)
    made = {}

    def store(k):
        if k not in made:
            made[k] = _pool(p, lambda c: FAR[k], known)
            made[k].worst = worst(p, made[k])
        return made[k]

    def weight(at):
        return sum(n for c, k in at.items() for r in store(k).ranges.values() for _, n in [r.get(c, (0, 0))])

    alone = {c: finest(lambda k: store(k).worst[c][0] <= most) for c in p.clips}
    least = finest(lambda k: weight({c: max(k, q) for c, q in alone.items()}) <= whole)
    at = {c: max(least, q) for c, q in alone.items()}
    out = _pool(p, lambda c: FAR[at[c]], known)
    return out, worst(p, out), {c: FAR[k] for c, k in at.items()}


def low(p, node, name, v):
    """Where this effect lies (its matrix in the middle of its time) when it stays on the floor all the time it is seen, or None."""
    found = next(((t, x) for i, path, t, x in p.cache[name] if path == "scale" and i == node), None)
    when = [t for t, x in zip(*found) if x.max() > 1e-3] if found else [0.0]
    place = None
    for t in dict.fromkeys((when[len(when) // 2], when[-1], when[0]) if when else ()):    # what rises is high in the middle: known at the first look
        M = p.world(name, t)[node]
        if (v @ M[:3, :3].T + M[:3, 3])[:, 1].max() > LOW:
            return None
        place = M if place is None else place
    return place


def smoke(look):
    """Matter one sees through: it goes over what is solid."""
    return bool((look[:, 3] >= 0.25).all() and look[:, 0].mean() > 0.01)


def kind(p, node, name, s):
    """When this effect is drawn: (kind, where it lies on the floor). The light of a thing that is also matter stays with it: the lines of a staff pass under its notes, the glow of a column under the smoke."""
    if s.solid:
        return s.solid, None
    place = None if smoke(s.look) else low(p, node, name, s.v)
    if place is not None:
        return "floor", place
    return ("light" if (s.look[:, 3] < 0.25).all() else "matter"), None


def read(p):
    """All that does not change with the precision: (nodes in the order of the store, mesh -> shape, node -> how large it is shown, node -> its kind and its place)."""
    nodes = [(i, n) for i, n in enumerate(p.nodes) if n["name"].startswith("fx_") and "mesh" in n]
    shapes = {m: shape(p, m) for m in sorted({n["mesh"] for _, n in nodes})}
    kinds = {i: kind(p, i, clip(n["name"]), shapes[n["mesh"]]) for i, n in nodes}
    order = {c: k for k, c in enumerate(p.clips)}

    def rank(q):
        """As the full model sorts them: the middle of what stands higher is nearer to the eye, so a ring is drawn over the record it runs on; smoke comes last."""
        i, n = q
        v, place = shapes[n["mesh"]].v, kinds[i][1]
        high = 0.0 if place is None else round(float(place[1, :3] @ (v.min(0) + v.max(0)) / 2 + place[1, 3]), 3)
        return order[clip(n["name"])], smoke(shapes[n["mesh"]].look), high, int(n["name"].rsplit("_", 1)[1])

    nodes.sort(key=rank)
    drawn = {n["mesh"] for _, n in nodes if n["name"] in p.clips[clip(n["name"])].get("extras", {}).get("draw", {})}
    for m, s in shapes.items():
        if s.solid:
            continue                                                                     # a place along the form says something to the noise, and to what is drawn from its start: elsewhere it only weighs
        s.flow[s.flow[:, 2] == 0, 0 if m not in drawn else 1:] = 0
    return nodes, shapes, shown(p, nodes), kinds


def clip(name):
    """The move an effect belongs to: fx_power_2_13 -> power_2."""
    return name[3:].rsplit("_", 1)[0]


def _pool(p, far, known=None):
    """far: how far the picture may move in a clip, by its name."""
    nodes, whole, size, kinds = known or read(p)
    like = {i: (n["mesh"], STEP ** math.ceil(math.log(max(1e-3, size.get(i, 1.0)), STEP) - 1e-9), far(clip(n["name"]))) for i, n in nodes}
    shapes = {q: lighter(whole[q[0]], *q[1:]) for q in set(like.values()) if not whole[q[0]].solid}
    hard = sorted(q for q in set(like.values()) if whole[q[0]].solid)
    for q, f in zip(hard, solid.faces([(whole[m], size, far_) for m, size, far_ in hard], pieces)):
        shapes[q] = replace(whole[q[0]], f=f, v=solid.lifted(whole[q[0]], *q[1:]))
    nodes = sorted(nodes, key=lambda q: bool(whole[q[1]["mesh"]].solid))                  # what is solid has a table of its own, after the others
    names, puppets, soft = [n["name"] for _, n in nodes], {}, sum(not whole[n["mesh"]].solid for _, n in nodes)
    points = {k: [] for k in ("v", "n", "c", "look", "flow", "bone", "joints", "weights")}
    faces, ranges, runs, at = {k: [] for k in KINDS}, {k: {} for k in KINDS}, {k: [] for k in KINDS}, 0
    for b, (node, n) in enumerate(nodes):
        s = shapes[like[node]]
        used, g = np.unique(s.f, return_inverse=True)
        g = g.reshape(-1, 3)
        for k in ("v", "n", "c", "look", "flow"):
            points[k].append(getattr(s, k)[used])
        points["bone"].append(np.full(len(used), b))
        if s.joints is None:
            points["joints"].append(np.c_[np.full(len(used), b), np.zeros((len(used), 3), int)])
            points["weights"].append(np.tile([1.0, 0, 0, 0], (len(used), 1)))
        else:
            skin = p.g["skins"][n["skin"]]
            rest = -accessor(p.g, p.data, skin["inverseBindMatrices"]).reshape(-1, 16)[:, 12:15]
            points["joints"].append(s.joints[used] + len(names))
            points["weights"].append(s.weights[used])
            for j, at_ in zip(skin["joints"], rest):
                puppets[p.nodes[j]["name"]] = j, at_, n["name"]
                names.append(p.nodes[j]["name"])
        when, place = kinds[node]
        run = 1 * (s.look[s.f[:, 0], 3] < 0.25)                                          # a light under the matter of its own effect stays under it
        if place is not None:                                                            # seen from above in one go: what looks down is behind, as the two gos of the full model have it
            a, b_, c = (points["v"][-1][g[:, k]] @ place[:3, :3].T for k in range(3))
            up = np.cross(b_ - a, c - a)[:, 1] > 0
            order, run = np.argsort(up, kind="stable"), 2 * s.piece + up                 # and the rim of a record after its plate
            g, run = g[order], run[order]
        mine = faces[when]
        r = ranges[when].setdefault(clip(n["name"]), [sum(len(x) for x in mine), 0])
        r[1] += len(g)
        mine.append(g + at)
        runs[when].append(np.cumsum(np.r_[1, np.diff(run) != 0]) + (runs[when][-1][-1] if runs[when] else 0))
        at += len(used)
    return Pool(names, {k: np.concatenate(v) for k, v in points.items()}, {k: np.concatenate(v) if v else np.zeros((0, 3), int) for k, v in faces.items()}, ranges, puppets, soft, {k: np.concatenate(v) for k, v in runs.items() if v})


def worst(p, store, step=1 / 15):
    """The most triangles of effects shown at one time in each clip: {clip: (triangles, moment)}."""
    size = np.zeros(len(store.bones), int)
    for f in store.faces.values():
        size += np.bincount(store.points["bone"][f[:, 0]], minlength=len(size)) if len(f) else 0
    of = {n: k for k, n in enumerate(store.bones)}
    of.update({p.nodes[p.up[j]]["name"]: of[effect] for j, _, effect in store.puppets.values()})      # a puppet has the size of its ground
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
