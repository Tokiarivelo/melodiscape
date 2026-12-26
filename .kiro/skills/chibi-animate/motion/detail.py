"""What the light copy of a figure lost, laid back on it as pictures: `detail.glb`, read by the cinema mode of the viewer (skill `chibi-cinema` § 4).

$PY -m motion.detail ANIMATED.glb FULL.glb OUT/detail.glb [--size 3072] [--face 1.7]      (from .kiro/skills/chibi-animate/; 1 to 3 minutes)

The animated file is not touched: `detail.glb` holds, for each part, its points cut along seams (`old`: which point of the animated file, `uv`), its faces, and two pictures for the whole figure:
how the normal of the full model differs from the light one's (at rest, in the figure's own axes: the viewer turns it with the bones), and how its colour does (difference of square roots).
FULL is the model before `motion.lighten`, with the same part names. A difference and not a value: a cloth that is dyed keeps its threads, and a point without detail is plain grey."""
import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from . import glb

WAYS = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
ACROSS = {0: (2, 1), 1: (2, 1), 2: (0, 2), 3: (0, 2), 4: (0, 1), 5: (0, 1)}                     # the two axes a patch is laid on
GAP = 3                                                                             # texels between two patches: what filtering and halving read
FACE = ("head", "eye", "mouth", "brow", "lash", "crease", "beard")


def pairs(f):
    """Faces that share an edge."""
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    who = np.tile(np.arange(len(f)), 3)
    o = np.lexsort((e[:, 1], e[:, 0]))
    e, who = e[o], who[o]
    same = np.flatnonzero((e[1:] == e[:-1]).all(1))
    return who[same], who[same + 1]


def patches(v, f):
    """Each face looks one of six ways; neighbours that look the same way are one patch. Returns (way of each face, patch of each face)."""
    # points that lie on each other are one, or every seam of the file would cut a patch
    _, one = np.unique(np.round(v / (np.ptp(v, 0).max() + 1e-9) * 2e5).astype(np.int64), axis=0, return_inverse=True)
    f = one.reshape(-1)[f]
    p = np.zeros((one.max() + 1, 3))
    p[one.reshape(-1)] = v
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-20
    a, b = pairs(f)
    seen = n @ WAYS.T
    way = seen.argmax(1)
    for _ in range(6):                                                              # a face goes with its neighbours when it can: fewer, larger patches
        votes = seen * 1.2
        np.add.at(votes, (a, way[b]), 0.55)
        np.add.at(votes, (b, way[a]), 0.55)
        votes[seen < 0.30] = -9
        votes[np.arange(len(f)), seen.argmax(1)] += 1e-3
        way = np.where(votes.max(1) > -8, votes.argmax(1), way)
    keep = way[a] == way[b]
    _, patch = connected_components(sp.coo_matrix((np.ones(keep.sum()), (a[keep], b[keep])), (len(f), len(f))), directed=False)
    return way, patch


def shelves(w, h, side):
    """Rectangles on shelves, the tallest first; None when they do not fit."""
    o = np.argsort(-h, kind="stable")
    x, y, tall, at = GAP * 2, 0, 0, np.zeros((len(w), 2), int)                          # the first texels stay plain: a part without detail reads them
    for i in o:
        if x + w[i] > side:
            x, y, tall = 0, y + tall, 0
        if y + h[i] > side or w[i] > side:
            return None
        at[i] = x, y
        x, tall = x + w[i], max(tall, h[i])
    return at


def turned(flat, patch, n):
    """Each patch laid along its length: a lock of hair that crosses its square wastes the square."""
    best, kept = np.full(n, np.inf), np.zeros(n)
    for a in np.radians(np.arange(0, 90, 7.5)):
        c, s = np.cos(a), np.sin(a)
        x, y = flat[..., 0] * c - flat[..., 1] * s, flat[..., 0] * s + flat[..., 1] * c
        box = np.stack([np.full(n, np.inf), np.full(n, -np.inf), np.full(n, np.inf), np.full(n, -np.inf)])
        np.minimum.at(box[0], patch, x.min(1))
        np.maximum.at(box[1], patch, x.max(1))
        np.minimum.at(box[2], patch, y.min(1))
        np.maximum.at(box[3], patch, y.max(1))
        area = (box[1] - box[0]) * (box[3] - box[2])
        kept, best = np.where(area < best, a, kept), np.minimum(area, best)
    c, s = np.cos(kept)[patch][:, None], np.sin(kept)[patch][:, None]
    return np.stack([flat[..., 0] * c - flat[..., 1] * s, flat[..., 0] * s + flat[..., 1] * c], -1)


def lay(parts, side, face, least=5):
    """Every part's patches on one picture. Returns, for each part, (old, uv in texels, faces). A patch under `least` texels keeps the light model's own look."""
    cut = []
    for p in parts:
        way, patch = patches(p.v, p.f)
        ax = np.array([ACROSS[k] for k in range(6)])[way]                              # (faces, 2)
        flat = np.stack([np.take_along_axis(p.v[p.f[:, k]], ax, 1) for k in range(3)], 1) * (face if p.name.startswith(FACE) else 1)
        n = patch.max() + 1
        flat = turned(flat, patch, n)
        lo, hi = np.full((n, 2), np.inf), np.full((n, 2), -np.inf)
        for k in range(3):
            np.minimum.at(lo, patch, flat[:, k])
            np.maximum.at(hi, patch, flat[:, k])
        cut.append((patch, flat, lo, hi))
    lo, hi = np.concatenate([c[2] for c in cut]), np.concatenate([c[3] for c in cut])
    a, b = 0.0, 2.0 * side / (hi - lo).max()                                         # texels in one unit: the most that fits
    for _ in range(18):
        m = (a + b) / 2
        size = np.ceil((hi - lo) * m).astype(int) + 1 + 2 * GAP
        shown = np.flatnonzero((hi - lo).max(1) * m >= least)
        got = shelves(size[shown, 0], size[shown, 1], side)
        if got is None:
            b = m
        else:
            a, at = m, np.full((len(lo), 2), -1)
            at[shown] = got
    out, first = [], 0
    for p, (patch, flat, lo_, _) in zip(parts, cut):
        uv = (flat - lo_[patch][:, None]) * a + at[first + patch][:, None] + GAP + 0.5
        uv[at[first + patch][:, 0] < 0] = GAP                                          # the plain corner of the picture
        first += len(lo_)
        key = np.stack([p.f.reshape(-1), np.repeat(patch, 3)], 1)
        _, where, new = np.unique(key[:, 0] * (patch.max() + 1) + key[:, 1], return_index=True, return_inverse=True)
        out.append((key[where, 0], uv.reshape(-1, 2)[where], new.reshape(-1, 3)))
    return out, a, first


def texels(uv, f, side):
    """The texels under each face: (texel number, face, weights of its three points)."""
    t = uv[f]                                                                       # (F, 3, 2)
    lo, hi = np.floor(t.min(1) - 0.5).astype(int), np.ceil(t.max(1) + 0.5).astype(int)
    size = hi - lo + 1
    n = size.prod(1)
    for part in np.array_split(np.arange(len(f)), max(1, int(n.sum() // 6_000_000) + 1)):
        who = np.repeat(part, n[part])
        k = np.arange(len(who)) - np.repeat(np.cumsum(n[part]) - n[part], n[part])
        x, y = lo[who, 0] + k % size[who, 0], lo[who, 1] + k // size[who, 0]
        q = np.stack([x + 0.5, y + 0.5], 1)
        a, b, c = t[who, 0], t[who, 1], t[who, 2]
        d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
        d = np.where(np.abs(d) < 1e-9, 1e-9, d)
        w1 = ((q[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (q[:, 1] - a[:, 1])) / d
        w2 = ((b[:, 0] - a[:, 0]) * (q[:, 1] - a[:, 1]) - (q[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / d
        w = np.stack([1 - w1 - w2, w1, w2], 1)
        ok = (w > -0.02).all(1) & (x >= 0) & (y >= 0) & (x < side) & (y < side)
        w = np.clip(w[ok], 0, 1)
        yield y[ok] * side + x[ok], who[ok], w / w.sum(1, keepdims=True)


def own_place(anim, full):
    """The full model's part of the same name ('skin_head' and 'head')."""
    named = {p.name: p for p in full.parts}
    return named.get(anim.name.removeprefix("skin_"))


def rest_parts(path):
    """The bodies of an animated file, at rest and in the units of the model."""
    g, data = glb.chunks(path)
    packed = {}
    for s in g["skins"][:1]:
        m = glb.accessor(g, data, s["inverseBindMatrices"]).reshape(-1, 4, 4)
        j = s["joints"].index(s["skeleton"])
        rest = np.zeros((len(g["nodes"]), 3))
        todo = [(s["skeleton"], np.zeros(3))]
        while todo:
            k, at = todo.pop()
            rest[k] = at + np.array(g["nodes"][k].get("translation", (0, 0, 0)))
            todo += [(c, rest[k]) for c in g["nodes"][k].get("children", [])]
        packed = dict(half=m[j, 0, 0], mid=m[j, 3, :3] + rest[s["skeleton"]])
    above = {c: k for k, n in enumerate(g["nodes"]) for c in n.get("children", [])}
    parts = []
    for i, node in enumerate(g["nodes"]):
        if "mesh" not in node or node["name"].startswith("fx_"):
            continue
        p = g["meshes"][node["mesh"]]["primitives"][0]
        v = glb.accessor(g, data, p["attributes"]["POSITION"])[:, :3].astype(float)
        v = v * packed["half"] + packed["mid"] if "skin" in node else v + rest[above[i]]
        c = glb.accessor(g, data, p["attributes"]["COLOR_0"])[:, :3].astype(float)
        c = c if c.max() <= 1.001 else c / 255
        n = glb.accessor(g, data, p["attributes"]["NORMAL"])[:, :3].astype(float)
        parts.append(glb.Part(node["name"], v, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12), c, glb.accessor(g, data, p["indices"]).reshape(-1, 3).astype(np.int64)))
    return parts


def bake(parts, laid, full, side):
    """(difference of normals, difference of colours, how far the light surface is from the full one)."""
    turn, tone = np.zeros((side * side, 3), np.float32), np.zeros((side * side, 3), np.float32)
    done, far = np.zeros(side * side, bool), []
    for p, (old, uv, f) in zip(parts, laid):
        q = own_place(p, full)
        n1 = q.n / (np.linalg.norm(q.n, axis=1, keepdims=True) + 1e-12)
        tree = cKDTree(q.v)
        for t, who, w in texels(uv, f, side):
            tri = old[f[who]]
            mix = lambda x: np.einsum("ij,ijk->ik", w, x[tri])                                        # noqa: B023, E731
            n0 = mix(p.n)
            n0 /= np.linalg.norm(n0, axis=1, keepdims=True) + 1e-12
            d, near = tree.query(mix(p.v), k=10, workers=2)
            near = np.minimum(near, len(q.v) - 1)
            # a thin sheet has two sides: the point that looks the same way, and the nearest of those
            bad = np.einsum("ijk,ik->ij", n1[near], n0) < 0.15
            pick = (d + bad * 1e3).argmin(1)
            row = np.arange(len(pick))
            lost = bad[row, pick]
            # the full model was cut out of small cubes: the mean of what is next to the point takes their steps away
            w1 = np.where(bad, 0, 1 / (d + d.mean() * 0.5 + 1e-9) ** 2)
            mean = np.einsum("ij,ijk->ik", w1, n1[near])
            mean /= np.linalg.norm(mean, axis=1, keepdims=True) + 1e-9
            near = near[row, pick]
            turn[t] = np.where(lost[:, None], 0, mean - n0)
            tone[t] = np.sqrt(np.clip(q.c[near, :3], 0, 1)) - np.sqrt(np.clip(mix(p.c), 0, 1))
            tone[t[lost]] = 0
            done[t] = True
            far.append(d[:, 0][::50])
    # the colours of a patch run a little over its border
    away, at = distance_transform_edt(~done.reshape(side, side), return_indices=True)
    at = (at[0] * side + at[1]).reshape(-1)
    over = (away.reshape(-1) > 0) & (away.reshape(-1) <= GAP + 1)
    for x in (turn, tone):
        x[over] = x[at[over]]
    return turn.reshape(side, side, 3), tone.reshape(side, side, 3), float(np.percentile(np.concatenate(far), 95)), float(done.mean())


def jpeg(x, quality, whole):
    b = io.BytesIO()
    Image.fromarray(np.round(np.clip(x, -1, 1) * 127 + 128).astype(np.uint8)).save(b, "JPEG", quality=quality, subsampling=0 if whole else 2, optimize=True)
    return b.getvalue()


def write(path, parts, laid, side, turn, tone):
    out, views = bytearray(), []

    def put(b):
        while len(out) % 4:
            out.append(0)
        views.append(dict(buffer=0, byteOffset=len(out), byteLength=len(b)))
        out.extend(b)
        return len(views) - 1

    def short(x, n):                                                               # two bytes a number when they are enough: `points` and `uv` tell the reader which
        return put(x.astype("<u2" if n < 65536 else "<u4").tobytes())

    told = [dict(name=p.name, points=len(p.v), old=short(old, len(p.v)), uv=put(np.round(uv / side * 65535).astype("<u2").tobytes()), index=short(f, len(old)))
            for p, (old, uv, f) in zip(parts, laid)]
    g = dict(asset=dict(version="2.0", generator="chibi-animate detail"), scene=0, scenes=[dict(nodes=[], extras=dict(detail=dict(size=side, parts=told, normal=put(turn), colour=put(tone))))],
             buffers=[dict(byteLength=0)], bufferViews=views)
    while len(out) % 4:
        out.append(0)
    g["buffers"][0]["byteLength"] = len(out)
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(out)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(out), b"BIN\0") + out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("animated")
    ap.add_argument("full")
    ap.add_argument("out")
    ap.add_argument("--size", type=int, default=3072)
    ap.add_argument("--face", type=float, default=1.7, help="how much finer the face is than the rest")
    ap.add_argument("--skip", default="plinth", help="beginnings of names that have nothing to show")
    a = ap.parse_args()
    full = glb.read(a.full)
    parts = [p for p in rest_parts(a.animated) if own_place(p, full) and not p.name.removeprefix("skin_").startswith(tuple(a.skip.split(",")))]
    laid, fine, n = lay(parts, a.size, a.face)
    turn, tone, far, used = bake(parts, laid, full, a.size)
    tall = np.ptp(np.concatenate([p.v for p in parts])[:, 1])
    write(a.out, parts, laid, a.size, jpeg(turn, 84, True), jpeg(tone, 82, False))
    more = sum(len(x[0]) for x in laid) / sum(len(p.v) for p in parts)
    print("%s: %d parts, %d patches, %.0f texels in the height, %.0f %% of the picture used, points x%.2f, 95 %% of it nearer than %.4f of the height, %.1f MB" % (
        a.out, len(parts), n, fine * tall, 100 * used, more, far / tall, Path(a.out).stat().st_size / 1e6))


if __name__ == "__main__":
    main()
