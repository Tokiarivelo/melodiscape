"""The figure in the pose its drawing shows, as a file that does not move: for comparisons with the drawing, the gallery's first picture and printing.

python -m motion.still WHO IN.glb OUT.glb [--pose '{"head": [0, 14, 0]}']      (from .kiro/skills/chibi-animate/)
The points are moved where they lie in the file; parts, colours and materials stay as they are.
"""
import argparse
import importlib
import json
import struct

import numpy as np

from . import glb, pose, skeleton
from .skeleton import deform
from .turns import spin


def frozen(who, src, extra=None):
    """(model, rig) with every part's points and normals in the stance; extra: more channels of `pose`, on top of it."""
    m = importlib.import_module(".cast." + who, __package__)
    rig = skeleton.build(m.SKELETON, getattr(m, "HANDS", {}))
    model = skeleton.skin(glb.read(src), rig, m.PARTS)
    X, Q = (x[0] for x in pose.solve(rig, pose.bake(rig, [(0, extra or {})], 0, lag=False)))
    for p in model.parts:
        n = sum(p.weights[:, k:k + 1] * spin(Q[p.joints[:, k]], p.n) for k in range(4))
        p.v, p.n = deform(p, rig, X, Q), n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    return model, rig


def still(who, src, out, extra=None):
    model, _ = frozen(who, src, extra)
    g, data = glb.chunks(src)
    data, parts = bytearray(data), iter(model.parts)
    for node in g["nodes"]:
        if "mesh" not in node:
            continue
        s, t = np.array(node.get("scale", (1, 1, 1)), float), np.array(node.get("translation", (0, 0, 0)), float)
        for p in g["meshes"][node["mesh"]]["primitives"]:
            q = next(parts)
            v = ((q.v - t) / s).astype("<f4")
            for name, x in (("POSITION", v), ("NORMAL", q.n.astype("<f4"))):
                a = g["accessors"][p["attributes"][name]]
                w = g["bufferViews"][a["bufferView"]]
                if a["componentType"] != 5126 or w.get("byteStride", 12) != 12:
                    raise ValueError("%s of %s is packed: start from the file of `morpho.export` or `motion.lighten`" % (name, q.name))
                at = w.get("byteOffset", 0) + a.get("byteOffset", 0)
                data[at:at + x.nbytes] = x.tobytes()
                if "min" in a:
                    a["min"], a["max"] = x.min(0).tolist(), x.max(0).tolist()
    head = json.dumps(g, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    data += b"\0" * (-len(data) % 4)
    with open(out, "wb") as f:
        f.write(struct.pack("<4sIIII", b"glTF", 2, 28 + len(head) + len(data), len(head), 0x4E4F534A) + head + struct.pack("<II", len(data), 0x004E4942) + data)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("who")
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--pose", default="{}")
    a = ap.parse_args()
    still(a.who, a.src, a.out, json.loads(a.pose))
    print("saved", a.out)
