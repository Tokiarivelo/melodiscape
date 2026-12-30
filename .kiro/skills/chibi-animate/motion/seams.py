"""Sleeves unpicked from the side they hang by.

A garment modelled arms down is one volume: the sleeve and the flank are welded from the armpit to the wrist, and no weight can part them (the coat rises with the hand, like a flying squirrel's).
Here the surface is cut along the crease between both, below the armpit, and each lip is closed with what was never modelled: the underside of the sleeve, the side of the garment. At rest nothing moves:
each new piece lies inside the other volume. `SEW = {"coat": {}}` in the cast module names the garments; `hands.ready` calls `unpick` before the skin is computed.

Points keep their numbers, new ones come after them; `Sewn` says where each new point comes from, so that the same cut is made in the detail pictures (`motion.mend`)."""
from dataclasses import dataclass, replace

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import Delaunay

from .skeleton import ARM, SIDE, on_line


PIT = 0.5                                                                                                          # how far below the shoulder the seam ends, in sleeve radii: lower, and the armpit of a raised arm is a sharp fold
PROUD, FLUSH, LINING = 0.07, 0.015, 0.05                                                                           # shares of the trunk's oval


@dataclass
class Sewn:
    source: np.ndarray                                                                 # of each new face: the old face it is a piece of, -1 for a new surface
    where: np.ndarray                                                                  # (F, 3, 3): of its corners, their place in that old face (shares of its three points)


def weld(v):
    return np.unique(np.round(v / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def along(rig, P, s):
    """(place along the arm: 0 shoulder, 1 elbow, 2 wrist and on; distance to its line; nearest point of the line)."""
    j = ARM[s]
    a, b, c = rig.rest[j], rig.rest[j + 1], rig.rest[j + 2]
    c = c + 0.8 * (c - b)                                                              # a sleeve goes on past the wrist
    (t0, d0), (t1, d1) = on_line(P, a, b), on_line(P, b, c)
    up = d0 <= d1
    return np.where(up, t0, 1 + 1.8 * t1), np.where(up, d0, d1), np.where(up[:, None], a + t0[:, None] * (b - a), b + t1[:, None] * (c - b))


def girth(rig, P, s):
    """How wide the sleeve is along the arm, read on its outer side: a bell sleeve is not an arm. (places, radii)"""
    t, d, foot = along(rig, P, s)
    out = ((P - foot)[:, 0] * SIDE[s] > 0.5 * d) & (d < 3.2 * rig.limb["arm"])
    at = np.linspace(0, 2.8, 15)
    r = [np.percentile(d[k], 85) if (k := out & (np.abs(t - x) < 0.13)).sum() > 6 else np.nan for x in at]
    r = np.array(r)
    ok = np.isfinite(r)
    return at, np.maximum(np.interp(at, at[ok], r[ok]) if ok.any() else np.full(len(at), rig.limb["arm"]), 0.9 * rig.limb["arm"])


def oval(rig, P):
    """A point seen from the trunk's axis: (how far, 1 on its skin; angle from the front; height)."""
    y, hw, hd, cz = rig.trunk.T
    q = P[:, 1]
    a, b = P[:, 0] / np.interp(q, y, hw), (P[:, 2] - np.interp(q, y, cz)) / np.interp(q, y, hd)
    return np.hypot(a, b), np.arctan2(a, b), q


def from_oval(rig, r, a, q):
    y, hw, hd, cz = rig.trunk.T
    return np.stack([r * np.sin(a) * np.interp(q, y, hw), q, np.interp(q, y, cz) + r * np.cos(a) * np.interp(q, y, hd)], 1)


def pieces(f, n, keep):
    """Connected groups of the points `keep`, over the faces that join them."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = e[keep[e].all(1)]
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)[1]


def inwards(n, turn):
    """How much a surface looks at the trunk's axis: 1 for a lining, -1 for the outside of a garment."""
    return -(n[:, 0] * np.sin(turn) + n[:, 2] * np.cos(turn))


def of_sleeve(rig, v, n, f, w, s):
    """Which points are the sleeve's: nearer to the arm than to the trunk, in their own radii, in one piece. n: normals; the lining of a coat looks at the trunk's axis and stays with it."""
    at, r = girth(rig, v, s)
    t, d, _ = along(rig, v, s)
    far, turn, _ = oval(rig, v)
    skin = np.interp(v[:, 1], *body(rig, v, s))
    out = v[:, 0] * SIDE[s] > 0
    near = out & (far > 1.3) & (d < 1.6 * np.interp(t, at, r))
    hem, foot = t[near].max(initial=0), v[near, 1].min(initial=9)
    x = np.maximum(d / np.interp(t, at, r) - far, 6 * (t - hem))                         # past the end of the sleeve all is the garment's,
    proud = out & (np.abs(np.abs(turn) - np.pi / 2) < 1.0) & (v[:, 1] > foot - 0.05) & (v[:, 1] < rig.rest[ARM[s], 1] - 0.03)
    x = np.where(proud, np.minimum(x, 10 * (skin + PROUD - far)), x)                       # but for what stands out of its side: the hem of a wide sleeve
    lining = inwards(n, turn)
    x = np.where((far < skin - 0.04) & out & (v[:, 1] < rig.rest[ARM[s], 1] + 0.02), np.maximum(x, np.minimum(2 * (lining - 0.45), 1)), x)
    x = x + 1e3 * (v[:, 0] * SIDE[s] < 0.25 * abs(rig.rest[ARM[s], 0]))
    one = np.zeros(w.max() + 1)
    one[w] = x
    g = w[f]
    for side in (-1, 1):                                                               # islands of one in the other (the lining behind the sleeve) go to what surrounds them
        keep = one * side > 0
        lab = pieces(g, len(one), keep)
        big = np.bincount(lab[keep]).argmax()
        one[keep & (lab != big)] *= -1
    one[np.abs(one) < 1e-9] = 1e-9
    return one[w]


def unpick(part, rig, sides="rl", pit=None, others=()):
    """The part cut and closed under both arms: (part with `arm` and `seam`, Sewn). pit: height of the armpit; the rest of the seam stays sewn, it is the shoulder.
    others: the points of what is "worn" over it (a belt) and under it (a shirt), and the "arm" in its sleeves: (kind, points) each. The new surfaces go between them."""
    f = np.asarray(part.f).reshape(-1, 3)
    told = Sewn(np.arange(len(f)), np.repeat(np.eye(3)[None], len(f), 0))
    part = replace(part, f=f, arm=np.zeros(len(part.v)), seam=np.zeros(len(part.v), int))
    for s in sides:
        part, told = one(part, told, rig, s, pit, others)
    return part, told


def one(part, told, rig, s, pit, others=()):
    v, f, w = part.v, part.f, weld(part.v)
    w = np.unique(np.c_[w, part.seam], axis=0, return_inverse=True)[1].ravel()                # lips already parted stay parted
    x = of_sleeve(rig, v, part.n, f, w, s)
    arm = part.arm.copy()
    arm[x < 0] = SIDE[s]
    at, r = girth(rig, v, s)
    pit = rig.rest[ARM[s], 1] - PIT * np.interp(0.3, at, r) if pit is None else pit
    # 1. every face the seam crosses becomes three, along the seam
    neg = x[f] < 0
    cut = np.flatnonzero(neg.any(1) & ~neg.all(1))
    new, rows, links = {}, dict(a=[], b=[], u=[]), []
    faces, source, where = [], [], []

    def at_edge(a, b):
        k = (min(w[a], w[b]), max(w[a], w[b]))
        if k not in new:
            new[k] = len(v) + len(rows["a"])
            a, b = (a, b) if w[a] < w[b] else (b, a)
            rows["a"].append(a), rows["b"].append(b), rows["u"].append(np.clip(x[a] / (x[a] - x[b]), 0.02, 0.98))
        i = new[k] - len(v)
        return new[k], rows["u"][i], w[a] == w[rows["a"][i]]

    I = np.eye(3)
    for i in cut:
        t = f[i]
        lone = next(k for k in range(3) if (x[t[k]] < 0) != (x[t[k - 1]] < 0) and (x[t[k]] < 0) != (x[t[k - 2]] < 0))
        k0, k1, k2 = lone, (lone + 1) % 3, (lone + 2) % 3
        (p, up, fp), (q, uq, fq) = at_edge(t[k0], t[k1]), at_edge(t[k0], t[k2])
        cp = I[k0] * (1 - up if fp else up) + I[k1] * (up if fp else 1 - up)
        cq = I[k0] * (1 - uq if fq else uq) + I[k2] * (uq if fq else 1 - uq)
        faces += [(t[k0], p, q), (p, t[k1], t[k2]), (p, t[k2], q)]
        where += [(I[k0], cp, cq), (cp, I[k1], I[k2]), (cp, I[k2], cq)]
        source += [i] * 3
        links.append((p, q))
    a, b, u = np.array(rows["a"]), np.array(rows["b"]), np.array(rows["u"])[:, None]
    mix = lambda z: np.concatenate([z, z[a] * (1 - u) + z[b] * u])
    v, n, c = mix(part.v), mix(part.n), mix(part.c)
    arm = np.concatenate([arm, np.full(len(a), 0.5 * SIDE[s])])
    keep = np.setdiff1d(np.arange(len(f)), cut)
    where = np.einsum("fij,fjk->fik", np.array(where), told.where[np.array(source)])
    f, src, where = np.concatenate([f[keep], np.array(faces)]), np.concatenate([told.source[keep], told.source[np.array(source)]]), np.concatenate([told.where[keep], where])
    of_arm = np.zeros(len(f), bool)
    y = np.concatenate([x, np.zeros(len(a))])
    of_arm[:] = y[f].sum(1) < 0
    seam = np.concatenate([part.seam, np.zeros(len(a), int)])
    # 2. the seam in order; what is below the armpit is opened
    ring = max(rings(links), key=len)
    low = int(np.argmin(v[ring, 1]))
    ring = np.roll(ring, -low)
    m = len(ring)
    way = [next((k for k in range(1, m // 2 + m // 3) if v[ring[(d * k) % m], 1] >= pit), 0) for d in (1, -1)]
    if not all(way):
        raise ValueError("%s: no sleeve sewn to the side below %.3f" % (part.name, pit))
    arc = [ring[k % m] for k in range(-way[1], way[0] + 1)]                              # from one end at the armpit, down, to the other
    if v[arc[0], 2] < v[arc[-1], 2]:
        arc = arc[::-1]                                                                # front first
    below = {k for e in links for k in e if v[k, 1] < pit} - set(arc)                       # the seams of the lining: opened, and hidden behind what closes the first
    lip = np.array(arc[1:-1] + sorted(below))
    copy = np.arange(len(v), len(v) + len(lip))
    other = np.arange(len(v))
    other[lip] = copy
    f = np.where(of_arm[:, None], other[f], f)
    v, n, c = (np.concatenate([z, z[lip]]) for z in (v, n, c))
    arm = np.concatenate([arm, np.full(len(lip), float(SIDE[s]))])
    arm[lip] = 0
    seam = np.concatenate([seam, np.full(len(lip), 1 + (s == "l"))])
    line = v[arc].copy()                                                                 # the cut is a drawn line, not the steps of the voxels
    for _ in range(12):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    v[arc[1:-1]] = v[copy[: len(arc) - 2]] = line[1:-1]
    before = v.copy()
    # 3. both lips are closed; the side is as full as it is under the sleeve, then as it is in front and behind
    far, turn, y = oval(rig, part.v)
    deep = v[lip, 1].min()
    q = (np.abs(turn - SIDE[s] * np.pi / 2) < 0.5) & (y > deep - 0.05) & (y < deep - 0.012) & (x > 0)
    side = body(rig, part.v, s)
    if q.sum() > 8:
        side = (side[0], np.maximum(side[1], np.interp(side[0], [deep, pit], [np.percentile(far[q], 85), np.interp(pit, *side)])))
    q = (np.abs(turn - SIDE[s] * np.pi / 2) < 0.7) & (x > 0) & (inwards(part.n, turn) > 0.45) & (y > deep - 0.02)
    if q.sum() > 20:                                                                     # and never inside its own lining
        h, r = heights(rig, y[q], far[q], 97)
        k = (side[0] >= h[0]) & (side[0] <= h[-1]) if len(h) else np.zeros(len(side[0]), bool)
        side = (side[0], np.where(k, np.maximum(side[1], np.interp(side[0], h, r) + LINING), side[1])) if len(h) else side
    ends, lip, copy = (arc[0], arc[-1]), lip[: len(arc) - 2], copy[: len(arc) - 2]
    old = len(v)
    v, n, c, arm, seam, f, src, where = close(rig, s, side, v, n, c, arm, seam, f, src, where, ends, lip, copy)
    v = v.copy()
    key = np.c_[weld(v), seam]
    # the sleeve is round again: the crease it had with the side is pressed back to what the sleeve measures further down, never into an arm
    t, d, foot = along(rig, v, s)
    mine, inner = arm * SIDE[s] > 0.75, (v - foot)[:, 0] * SIDE[s] < 0.3 * d
    most = np.interp(t, *girth(rig, part.v, s))
    end = t[copy].max()
    q = mine & ((v - foot)[:, 0] * SIDE[s] < -0.5 * d) & (t > end + 0.08) & (t < end + 0.35) & (np.arange(len(v)) < old)
    if q.sum() > 12:
        most = np.minimum(most, np.interp(t, [0.25, max(end, 0.3)], [1.0, 1.02 * np.percentile(d[q], 75) / np.median(most[copy[t[copy] > end - 0.1]])]) * most)
    most = np.maximum(most, inside(rig, s, t, [p for kind, p in others if kind == "arm"]))
    k = mine & inner & (v[:, 1] < pit) & (d > most) & (t < end + 0.12)
    v[k] = (foot + (v - foot) * (most / np.maximum(d, 1e-9))[:, None])[k]
    fold = np.abs(np.abs(arm) - 0.5) < 0.1
    v = iron(v, f, key, copy, mine | fold, 8, 60, still=fold)
    v = iron(v, f, key, lip, (arm == 0) | fold, still=fold)
    new = np.arange(len(v)) >= old
    flank = new & (arm == 0)
    for _ in range(2):
        v[flank] = between(rig, v[flank], s, [p for kind, p in others if kind != "arm"], part)
        v = iron(v, f, key, np.flatnonzero(flank), arm == 0, 1, 2)
    t, d, foot = along(rig, v, s)                                                         # nothing of what is in the sleeve comes out of its new side
    least = inside(rig, s, t, [p for kind, p in others if kind == "arm"])
    k = new & mine & (d < least)
    v[k] = (foot + (v - foot) * (least / np.maximum(d, 1e-9))[:, None])[k]
    v = iron(v, f, key, np.r_[ends, np.flatnonzero(new & fold)], np.abs(arm) < 9, 5, 6)                     # the corners of the armpit
    n = renormal(v, n, f, key, new | (np.abs(v - np.concatenate([before, v[len(before):]])).max(1) > 1e-7))
    # 4. crumbs of the hem left on the side are pressed flat
    far, turn, y = oval(rig, v)
    skin = np.interp(y, *side)
    k = (arm == 0) & (v[:, 0] * SIDE[s] > 0) & (np.abs(np.abs(turn) - np.pi / 2) < 1.1) & (y < pit) & (y > v[lip, 1].min() - 0.03) & (far > skin + FLUSH)
    v = v.copy()
    v[k] = from_oval(rig, skin + FLUSH + 0.12 * (far - skin - FLUSH), turn, y)[k]
    n = renormal(v, n, f, np.c_[weld(v), seam], k)
    return replace(part, v=v, n=n, c=c, f=f, arm=arm, seam=seam), Sewn(src, where)


def iron(v, f, key, lip, of, rings=4, times=8, still=None):
    """The surface smoothed round a lip, less and less over a few rows of points, on its own side (`of`) only; the points `still` do not move."""
    w = np.unique(key, axis=0, return_inverse=True)[1].ravel()
    g = w[f[of[f].all(1)]]
    e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]])
    e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0)
    m = w.max() + 1
    M = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)).tocsr()
    M.data[:] = 1
    many = np.maximum(np.asarray(M.sum(1)), 1)
    near = np.zeros(m)
    near[w[lip]] = 1
    for i in range(1, rings):
        near = np.maximum(near, (M @ (near > 0) > 0) * (1 - i / rings))
    p = np.zeros((m, 3))
    p[w] = v
    share = 0.5 * near[:, None] * (np.asarray(M.sum(1)) > 2)
    if still is not None:
        share[w[still]] = 0
    for _ in range(times):
        p = p + share * (M @ p / many - p)
    return np.where(of[:, None], p[w], v)


def inside(rig, s, t, arms):
    """How far from its line the bare arm in a sleeve goes, at each place t."""
    out = np.zeros(len(t))
    for p in arms:
        u, d, _ = along(rig, p, s)
        q = (p[:, 0] * SIDE[s] > 0) & (d < 0.12)
        at = np.linspace(0, 2.8, 29)
        r = np.array([np.percentile(d[k], 97) + 0.007 if (k := q & (np.abs(u - x) < 0.07)).sum() > 4 else 0 for x in at])
        out = np.maximum(out, np.interp(t, at, r))
    return out


def between(rig, P, s, others, part):
    """New points of the side, under what is worn over the garment and over what is worn under it."""
    far, turn, y = oval(rig, P)
    if not len(P):
        return P
    mine, a, h = oval(rig, part.v)
    edge = (np.abs(np.abs(a) - np.pi / 2) > 0.6) & (np.abs(np.abs(a) - np.pi / 2) < 1.2) & (a * SIDE[s] > 0)
    for q in others:
        r, b, z = oval(rig, q)
        k = (b * SIDE[s] > 0) & (r < 1.6) & (z > y.min() - 0.01) & (z < y.max() + 0.01)
        off = np.abs(b) - np.pi / 2
        front, back, under = k & (off > -1.2) & (off < -0.6), k & (off > 0.6) & (off < 1.2), k & (np.abs(off) < 0.75)
        if min(front.sum(), back.sum(), under.sum()) < 6:                                # it does not go round the side: a pocket, a badge
            continue
        beside = front | back
        near = edge & (h > z[beside].min()) & (h < z[beside].max())
        if near.sum() < 8:
            continue
        above = np.median(r[beside]) > np.median(mine[near & (mine > 0.8 * np.median(mine[near]))])
        lo, hi = z[under].min(), z[under].max()
        at = np.linspace(lo, hi, max(2, int((hi - lo) / 0.01)))
        rows = np.array([(np.percentile(x, 12) if above else np.percentile(x, 96)) if len(x := r[under & (np.abs(z - c) < 0.012)]) > 3 else np.nan for c in at])
        ok = np.isfinite(rows)
        if not ok.any():
            continue
        limit = np.interp(y, at[ok], rows[ok])
        here = np.clip(np.minimum(y - lo, hi - y) / 0.03 + 1.2, 0, 1)
        far = far + here * ((np.minimum(far, limit - 0.03) if above else np.maximum(far, limit + 0.03)) - far)
    return from_oval(rig, far, turn, y)


def body(rig, v, s):
    """How full the garment is, height by height, in front of the arm and behind it: (heights, share of the trunk's oval)."""
    r, a, y = oval(rig, v)
    k = (np.abs(np.abs(a) - np.pi / 2) > 0.75) & (np.abs(np.abs(a) - np.pi / 2) < 1.2) & (a * SIDE[s] > 0)
    return heights(rig, y[k], r[k], 80)


def heights(rig, y, r, share):
    """A percentile of r along the trunk, without steps."""
    at = np.linspace(rig.trunk[0, 0], rig.trunk[-1, 0], 48)
    out = np.array([np.percentile(r[q], share) if (q := np.abs(y - h) < 0.015).sum() > 5 else np.nan for h in at])
    ok = np.isfinite(out)
    return at[ok], gaussian_filter1d(out[ok], 2.0, mode="nearest") if ok.any() else out[ok]


def renormal(v, n, f, key, some):
    """Normals of the points `some`, from the faces round them; points with the same key share one."""
    g = np.unique(key, axis=0, return_inverse=True)[1].ravel()
    a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    total = np.stack([np.bincount(g[f].ravel(), np.repeat(a[:, i], 3), g.max() + 1) for i in range(3)], 1)[g]
    long = np.linalg.norm(total, axis=1)
    some = some & (long > 1e-12)
    n = n.copy()
    n[some] = total[some] / long[some, None]
    return n


def rings(links):
    """The closed lines a list of links makes."""
    near = {}
    for a, b in links:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    out, seen = [], set()
    for start in near:
        if start in seen:
            continue
        line, now, last = [start], start, None
        seen.add(start)
        while True:
            go = [k for k in near[now] if k != last and k not in seen]
            if not go:
                break
            last, now = now, go[0]
            seen.add(now)
            line.append(now)
        out.append(line)
    return out


def relax(p, M, many, hold, times=6):
    """Every free point goes half of the way to the middle of its neighbours."""
    for _ in range(times):
        p = np.where(hold[:, None], p, 0.5 * p + 0.5 * (M @ p) / np.maximum(many, 1))
    return p


def close(rig, s, side, v, n, c, arm, seam, f, src, where, ends, lip, copy):
    F, B = ends
    P = v[[F, *lip, B]]
    step = np.linalg.norm(np.diff(P, axis=0), axis=1)
    run = np.r_[0, np.cumsum(step)]
    low = int(np.argmin(P[:, 1]))
    u = np.where(np.arange(len(P)) <= low, run / run[low], (run[-1] - run) / (run[-1] - run[low]))           # 0 at the armpit, 1 at the lowest point
    front, back = np.arange(low + 1), np.arange(len(P) - 1, low - 1, -1)
    pick = lambda z, side, q: np.stack([np.interp(q, u[side], z[side, k]) for k in range(z.shape[1])], 1)
    C = c[[F, *lip, B]]
    fine = max(np.median(step), 0.004)
    rows = max(4, int(round(run[low] / fine / 1.4)))
    q0, w0 = [], []
    gap = lambda q: np.linalg.norm(pick(P, front, np.array([q])) - pick(P, back, np.array([q])))
    for i in range(rows):
        q = i / rows
        k = max(3, int(round(1.35 * gap(q) / fine)))
        w = (np.arange(1, k) / k)
        q0.append(np.full(len(w), q)), w0.append(w)
    q0, w0 = np.concatenate(q0), np.concatenate(w0)
    pf, pb = pick(P, front, q0), pick(P, back, q0)
    mix = w0[:, None]
    # the side of the garment: round the trunk
    (rf, af, yf), (rb, ab, yb) = oval(rig, pf), oval(rig, pb)
    ab, af = (np.where(z * SIDE[s] < -0.5, z + SIDE[s] * 2 * np.pi, z) for z in (ab, af))
    skin = np.interp(pf[:, 1], *side)                                                  # as full as the garment is beside it
    full = rf + (rb - rf) * w0
    full = full + (skin - full) * np.sin(np.pi * w0) ** 0.6
    flank = from_oval(rig, full, af + (ab - af) * w0, yf + (yb - yf) * w0)
    # the underside of the sleeve: round the arm
    ta, _, ca = along(rig, pf, s)
    tb, _, cb = along(rig, pb, s)
    j = ARM[s]
    b0, b1 = (z / np.linalg.norm(z) for z in (rig.rest[j + 1] - rig.rest[j], rig.rest[j + 2] - rig.rest[j + 1]))
    k = np.clip(((ta + tb) / 2 - 0.7) / 0.6, 0, 1)[:, None]
    bone = b0 + (b1 - b0) * k
    bone /= np.linalg.norm(bone, axis=1, keepdims=True)
    heart = (ca + cb) / 2
    inward = np.array([-SIDE[s], 0, 0.0]) - bone * (bone @ np.array([-SIDE[s], 0, 0.0]))[:, None]
    inward /= np.linalg.norm(inward, axis=1, keepdims=True)
    across = np.cross(bone, inward)
    across *= np.sign(across[:, 2:3])                                                  # to the front
    def polar(p):
        d = p - heart
        a, b, h = (d * inward).sum(1), (d * across).sum(1), (d * bone).sum(1)
        return np.hypot(a, b), np.arctan2(b, a), h
    (r1, a1, h1), (r2, a2, h2) = polar(pf), polar(pb)
    a1, a2 = np.where(a1 < -np.pi / 2, a1 + 2 * np.pi, a1), np.where(a2 > np.pi / 2, a2 - 2 * np.pi, a2)
    rr, aa, hh = (p + (q - p) * w0 for p, q in ((r1, r2), (a1, a2), (h1, h2)))
    under = heart + inward * (rr * np.cos(aa))[:, None] + across * (rr * np.sin(aa))[:, None] + bone * hh[:, None]
    # they leave one line, the fold of the armpit
    first = q0 == 0
    fold = (flank + under) / 2
    line = [np.stack([np.interp(w0, w0[first], z[first][:, i]) for i in range(3)], 1) for z in (fold, flank, under)]
    ease = np.clip(1 - q0 / 0.35, 0, 1)[:, None] ** 2
    flank, under = flank + (line[0] - line[1]) * ease, under + (line[0] - line[2]) * ease
    col = pick(C, front, q0) * (1 - mix) + pick(C, back, q0) * mix
    # one net of triangles for both, drawn on a half disc
    flat = lambda q, w: np.stack([(2 * w - 1) * np.sqrt(np.maximum(1 - q * q, 0)), -q], 1)
    wl = np.where(np.arange(len(P)) <= low, 0.0, 1.0)
    wl[low] = 0.5
    D = np.concatenate([flat(u, wl), flat(q0, w0) * [0.985, 0.985]])
    T = Delaunay(D).simplices
    e1, e2 = D[T[:, 1]] - D[T[:, 0]], D[T[:, 2]] - D[T[:, 0]]
    T = T[np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) > 1e-7]
    here = np.r_[0:len(P)]
    e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    e = np.concatenate([e, e[:, ::-1]])
    M = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(D), len(D))).tocsr()
    many = np.asarray(M.sum(1))
    hold = np.zeros(len(D), bool)
    hold[here] = hold[len(P):][first] = True
    loose = lambda places: relax(np.concatenate([P, places]), M, many, hold)[len(P):]
    flank, under = loose(flank), loose(under)
    for places, lips, whose, way in ((flank, lip, 0.0, "flank"), (under, copy, float(SIDE[s]), "under")):
        base = len(v)
        ids = np.r_[F, lips, B, np.arange(base, base + len(places))]
        v, c = np.concatenate([v, places]), np.concatenate([c, col])
        g = ids[T]
        a = np.cross(v[g[:, 1]] - v[g[:, 0]], v[g[:, 2]] - v[g[:, 0]])
        m = v[g].mean(1)
        out = m - np.stack([0 * m[:, 0], m[:, 1], 0 * m[:, 2]], 1) if way == "flank" else m - along(rig, m, s)[2]
        if (a * out).sum() < 0:
            g = g[:, ::-1]
        f = np.concatenate([f, g])
        src, where = np.r_[src, np.full(len(g), -1)], np.concatenate([where, np.repeat(np.eye(3)[None], len(g), 0)])
        n = np.concatenate([n, np.zeros((len(places), 3))])
        arm = np.r_[arm, np.where(first, SIDE[s] * 0.5, whose)]
        seam = np.r_[seam, np.zeros(len(places), int)]
        a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])                        # lips and new points: the mean of the faces of their own side
        some = np.r_[lips, np.arange(base, base + len(places))]
        total = np.zeros((len(v), 3))
        for k in range(3):
            np.add.at(total, f[:, k], a)
        n[some] = total[some] / (np.linalg.norm(total[some], axis=1, keepdims=True) + 1e-12)
    return v, n, c, arm, seam, f, src, where
