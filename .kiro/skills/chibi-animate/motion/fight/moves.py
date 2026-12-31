"""$PY -m motion.fight.moves WHO ANIMATED.glb MOVES.glb      (WORK as for `motion.fight`; WHO: a module of motion/cast)

The short moves of a duel (`short.py`) for one figure: joints and clips only, no mesh, no picture. The page plays them on the light file, joint by joint, by their names. ANIMATED tells the order of the shapes
of the face, which the light file keeps."""
import argparse
import importlib
import json
import struct
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import CubicSpline

from .. import face, skeleton
from ..clip import FPS
from ..turns import spin
from . import file, short
from .thin import modules


def head(path):
    b = Path(path).read_bytes()
    return json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]])


def shapes(g):
    """{part of the face: (its first shape, how many)}, as `faces.face` lays them."""
    first, k = {}, 0
    for n in g["nodes"]:
        if n.get("name", "").startswith("face_") and "mesh" in n:
            many = len(g["meshes"][n["mesh"]].get("weights", []))
            first[n["name"]] = (k, many)
            k += many
    return first, k


def trails(c, rig):
    """Where the ribbon behind a striking limb goes, sixty rows a second: [seconds, near x y z, far x y z] in the figure's frame, heights as in the file. The page draws it (`xr/fight/fight-trail.ts`)."""
    if not c.wakes:
        return []
    _, X, Q = c.poses(rig)
    k, out = np.arange(len(X)) / FPS, []
    for colour, t0, t1, joint, near, far, late, keep, *_ in c.wakes:
        j = rig[joint]
        ends = [rig.rest[j] + (rig.tips[j] - rig.rest[j]) * p if np.isscalar(p) else np.array(p, float) for p in (near, far)]
        t = np.arange(round(t0 * 60), round(t1 * 60) + 1) / 60
        rows = np.concatenate([CubicSpline(k, X[:, j] + spin(Q[:, j], np.broadcast_to(p - rig.rest[j], (len(X), 3))))(t) for p in ends], 1)
        out.append(dict(colour=[round(float(v), 3) for v in colour[:3]], keep=keep, late=late, rows=[[round(float(a), 3), *(round(float(v), 3) for v in r)] for a, r in zip(t, rows)]))
    return out


def bones(c, rig, springs):
    """The joints of a clip; its ribbons are told, not baked."""
    wakes, c.wakes = c.wakes, []
    try:
        return c.bake(rig, springs)
    finally:
        c.wakes = wakes


def baked(who, src, clips=None):
    """What `file.animations` reads: nodes, and for each clip its tables."""
    m = importlib.import_module("motion.cast." + who)
    rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
    first, many = shapes(head(src))
    nodes = [dict(name=n, translation=(rig.rest[j] - (rig.rest[q] if q >= 0 else 0)).tolist()) for j, (n, q) in enumerate(zip(rig.names, rig.parents))]
    at = {n["name"]: j for j, n in enumerate(nodes)}
    for n in first:
        at[n] = len(nodes)
        nodes.append(dict(name=n))
    p = SimpleNamespace(nodes=nodes, clips={}, cache={}, rig=rig, first=first, many=many)
    for c in clips or [*short.moves(**getattr(m, "DUEL", {})), *getattr(m, "own_moves", list)()]:
        told = {k: v for k, v in c.extras().items() if k not in ("fade", "draw", "lights", "dark")}
        if hasattr(c, "rule"):
            told["rule"] = c.rule
        if c.wakes:
            told["trail"] = trails(c, rig)
            told["touch"] = [round(max(r[3], r[6]), 3) for w in told["trail"][:1] for a, _ in c.active for r in w["rows"] if abs(r[0] - a) < 0.009][:1]
        rows, _ = bones(c, rig, getattr(m, "SPRINGS", ()))
        T = len(next(iter(rows.values())))
        t = np.arange(T) / FPS
        lids, voice, brows = face.acting(c, t)
        for n in first:
            rows[n, "weights"] = face.brow_weights(brows) if n.startswith("face_brow") else face.weights(voice if n == "face_mouth" else lids)
        p.clips[c.name] = dict(extras=told)
        p.cache[c.name] = [(at[n], path, t, x) for (n, path), x in rows.items() if n in at]
    return p


def reel(p):
    """All the clips one after the other in a single animation: a table for each joint and not for each joint of each clip, whose text weighed more than the numbers (0.78 MB for 67 clips, 0.33 so).
    Where each begins and how many rows it has is in `extras.clips`; the page cuts it again (`xr/fight/fight-reel.ts`)."""
    names = {(i, path): i for rows in p.cache.values() for i, path, _, _ in rows}
    told, tables, at = [], {k: [] for k in names}, 0
    for name, rows in p.cache.items():
        mine = {(i, path): x for i, path, _, x in rows}
        many = len(next(iter(mine.values())))
        for (i, path), t in tables.items():
            x = mine.get((i, path))
            if x is None:
                rest = p.nodes[i].get(path, dict(rotation=(0, 0, 0, 1), translation=(0, 0, 0), scale=(1, 1, 1)).get(path, np.zeros(1)))
                x = np.tile(np.asarray(rest, float), (many, 1))
            t.append(np.asarray(x, float).reshape(many, -1))
        told.append(dict(name=name, first=at, rows=many, **p.clips[name]["extras"]))
        at += many
    t = np.arange(at) / FPS
    p.cache = dict(reel=[(i, path, t, np.concatenate(x)) for (i, path), x in tables.items()])
    p.clips = dict(reel=dict(extras=dict(clips=told)))
    return p


def write(who, src, out):
    p = baked(who, src)
    many = len(p.clips)
    p = reel(p)
    W = file.Tables()
    J = len(p.rig.names)
    number = {n["name"]: j for j, n in enumerate(p.nodes[:J])}
    g = dict(asset=dict(version="2.0", generator="chibi-animate fight moves"), scene=0, nodes=[dict(n) for n in p.nodes[:J]] + [dict(name="fight_face", mesh=0)])
    for j, q in enumerate(p.rig.parents):
        if q >= 0:
            g["nodes"][q].setdefault("children", []).append(j)
    g["nodes"][number["head"]].setdefault("children", []).append(J)
    # a mesh of one point carries the shapes of the face, or their weights would have nowhere to go
    dot = lambda: W.put(np.zeros((3, 3)), 5126, 34962, bounds=True)
    g["meshes"] = [dict(name="fight_face", weights=[0] * p.many, primitives=[dict(attributes=dict(POSITION=dot()), indices=W.index(np.array([[0, 1, 2]]), 3), targets=[dict(POSITION=dot())] * p.many)])]
    g["animations"] = file.animations(p, W, number, SimpleNamespace(shapes=range(p.many), first=p.first), J)
    while len(W.out) % 4:
        W.out.append(0)
    g.update(scenes=[dict(nodes=[0])], buffers=[dict(byteLength=len(W.out))], bufferViews=W.views, accessors=W.accessors)
    text = json.dumps(g, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    b = struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(W.out)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(W.out), b"BIN\0") + bytes(W.out)
    with tempfile.TemporaryDirectory() as d:
        plain = Path(d) / "plain.glb"
        plain.write_bytes(b)
        r = subprocess.run(["node", str(file.PACKER), modules(), str(plain), str(out)], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-2000:])
    return many


if __name__ == "__main__":
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("who")
    ap.add_argument("src")
    ap.add_argument("out")
    a = ap.parse_args()
    many = write(a.who, a.src, a.out)
    print("%s: %d moves, %.0f kB" % (a.out, many, Path(a.out).stat().st_size / 1e3))
