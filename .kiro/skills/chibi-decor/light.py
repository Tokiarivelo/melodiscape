"""Makes a set light without changing its picture: $PY light.py SET.glb [OUT.glb]      (WORK as for scripts/blender/tools/setup.sh: meshoptimizer; `bake.py` does it by itself at the end)

What stands still becomes at most three meshes (behind the figure, on its left, on its right), what moves keeps its node. Points go where neither the outline nor the light painted on them would tell: see FAR and TONE.
A set that was already made light is left as it is. Look afterwards: node same.cjs BEFORE.glb AFTER.glb BOARD.jpg."""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "chibi-animate"))
from motion.fight.thin import thin  # noqa: E402
from motion.glb import accessor, chunks  # noqa: E402

FAR = 0.004                                                                             # how far a surface may move, in heights of the figure: a point of the screen for what stands nearest
TONE = 0.25                                                                             # a tone that is off by 1 counts as much as this distance: 1.6 % of light for FAR
UNDERFOOT = 0.002                                                                       # the same for the floor, seen from near under the feet
FURTHEST = 0.012                                                                        # what a set full of leaves may come to, to hold in MOST
MOST = 45_000                                                                           # triangles of the near pieces
SIDES = 3


def eye(c):
    """Light as the eye counts it, so that a dark wall keeps its tones."""
    return np.sqrt(np.clip(c, 0, 1))


def fewer(v, f, c, far=FAR, tone=TONE):
    """(points, faces, colours) with fewer points, none of them moved. An edge of two tones has two points at each place: it stays, unless its tones are close."""
    _, first, one = np.unique(np.round(np.c_[v, c], 5), axis=0, return_index=True, return_inverse=True)
    f = one.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    v, c = v[first], c[first]
    (g, _), = thin([(f, v, eye(c), [tone] * c.shape[1], 1, far, ["ErrorAbsolute", "Permissive"])])
    used, one = np.unique(g, return_inverse=True)
    return v[used], one.reshape(-1, 3), c[used]


def side(v, f):
    """The third of the circle each face stands in: 0 behind the figure."""
    m = v[f].mean(1)
    return np.floor((np.arctan2(m[:, 0], -m[:, 2]) + math.pi / SIDES) / (2 * math.pi / SIDES)).astype(int) % SIDES


def told(path):
    """(the file as JSON, {name: points, faces, colours, place, extras} in the order of the file, its two pictures)."""
    g, data = chunks(path)
    pieces = {}
    for n in g["nodes"]:
        if "children" not in n:
            continue
        child, = (g["nodes"][k] for k in n["children"])
        a = g["meshes"][child["mesh"]]["primitives"][0]
        v = accessor(g, data, a["attributes"]["POSITION"])[:, :3].astype(float) * child["scale"][0] + child["translation"]
        pieces[n["name"]] = (v, accessor(g, data, a["indices"]).reshape(-1, 3).astype(np.int64), accessor(g, data, a["attributes"]["COLOR_0"]).astype(float), np.array(n["translation"], float), dict(n.get("extras", {})))
    jpegs = []
    for im in g["images"]:
        w = g["bufferViews"][im["bufferView"]]
        jpegs.append(bytes(data[w.get("byteOffset", 0):][:w["byteLength"]]))
    return g, pieces, jpegs


def lighter(pieces):
    """`_lighter` at the finest distance that holds in MOST, or at FURTHEST."""
    far = FAR
    while True:
        out = _lighter(pieces, far)
        if far >= FURTHEST or sum(len(p[1]) for p in out[0].values()) <= MOST:
            return *out, far
        far = min(FURTHEST, far * 1.25)


def _lighter(pieces, far):
    """(the pieces as they are written, where each one that was joined stands: {name: [x, y, z]})."""
    out, still, stands = {}, [], {}
    for name, (v, f, c, about, extra) in pieces.items():
        if name == "floor" or extra.get("beam") or "spin" in extra or "float" in extra:
            v, f, c = fewer(v, f, c, UNDERFOOT if name == "floor" else far)
            out[name] = (v, f, c, about, extra)
        else:
            still.append((v + about, f, c))
            stands[name] = [round(float(k), 3) for k in about]
    if still:
        at = np.cumsum([0] + [len(v) for v, _, _ in still])
        v, f, c = np.concatenate([q[0] for q in still]), np.concatenate([q[1] + k for q, k in zip(still, at)]), np.concatenate([q[2] for q in still])
        v, f, c = fewer(v, f, c, far)
        of = side(v, f)
        for k in range(SIDES):
            used, one = np.unique(f[of == k], return_inverse=True)
            if len(used):
                out["near%d" % k] = (v[used], one.reshape(-1, 3), c[used], np.zeros(3), {})
    return out, stands


def main(src, out=None):
    g, pieces, jpegs = told(src)
    marks = g["scenes"][0]["extras"]["set"]
    size, many, draws = Path(src).stat().st_size, sum(len(p[1]) for p in pieces.values()), len(pieces)
    if "stands" in marks:
        return print(src, "is light already")
    new, stands, far = lighter(pieces)
    a = next(m for m in g["meshes"] if m["primitives"][0]["material"] == 2)["primitives"][0]
    uv, v = accessor(g, chunks(src)[1], a["attributes"]["TEXCOORD_0"]), pieces["floor"][0]
    k = np.abs(v[:, 0]).argmax()
    import bake
    bake.write(Path(out or src), new, jpegs, dict(marks, stands=stands), float(v[k, 0] / (uv[k, 0] - 0.5) / 2))
    print("%s: %.2f to %.2f MB, near pieces %d to %d triangles, %d to %d draws, moved by %.4f at most" % (marks["name"], size / 1e6, Path(out or src).stat().st_size / 1e6, many, sum(len(p[1]) for p in new.values()), draws + 1, len(new) + 1, far))


if __name__ == "__main__":
    main(*sys.argv[1:])
