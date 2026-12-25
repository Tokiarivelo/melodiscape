"""Makes a GLB right for any light (numpy only, in place; colours, positions and names do not move): parts whose faces look inside them are turned out, and the white sheen that Blender's
fabrics export as is taken off (a milky veil on red wool and on a cape).

A renderer that shows both sides of a face hides the mistake, but light, shadows and slicers then work the wrong way round.
python -m morpho.outward FILE.glb [FILE.glb ...]        (from ai/)
"""
import json
import struct
import sys

import numpy as np

KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}


def view(g, data, i, wide):
    """A writable window on an accessor's numbers, whatever its stride."""
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    d = np.dtype(KIND[a["componentType"]])
    return np.ndarray((a["count"], wide), d, data, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride", d.itemsize * wide), d.itemsize))


def volume(v, f):
    v = v - v.mean(0)
    return float((np.cross(v[f[:, 0]], v[f[:, 1]]) * v[f[:, 2]]).sum() / 6)


def turn_out(path):
    """Names of the parts that were turned."""
    b = bytearray(open(path, "rb").read())
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(bytes(b[20:20 + n]))
    data = memoryview(b)[28 + n:]
    out, done = [], set()
    for m in g["meshes"]:
        for p in m["primitives"]:
            at = p["attributes"]
            if p["indices"] in done:
                continue
            f = view(g, data, p["indices"], 1)
            v = view(g, data, at["POSITION"], 3).astype(float)
            t = np.array(f).reshape(-1, 3).astype(np.int64)
            if volume(v, t) < 0:
                f[:] = t[:, ::-1].reshape(-1, 1)
                x = view(g, data, at["NORMAL"], 3)
                x[:] = -np.maximum(x, -np.iinfo(x.dtype).max) if x.dtype.kind == "i" else -x
                out.append(m.get("name"))
            done.add(p["indices"])
    del data
    if out:
        with open(path, "wb") as h:
            h.write(b)
    return out


def no_veil(path):
    """How many materials lost their sheen."""
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    k = sum(m.get("extensions", {}).pop("KHR_materials_sheen", None) is not None for m in g.get("materials", ()))
    if k:
        g["extensionsUsed"] = [e for e in g.get("extensionsUsed", ()) if e != "KHR_materials_sheen"]
        text = json.dumps(g, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        with open(path, "wb") as h:
            h.write(struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(b) - 20 - n) + struct.pack("<I4s", len(text), b"JSON") + text + b[20 + n:])
    return k


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print("%s: %d parts turned, %d veils off" % (path, len(turn_out(path)), no_veil(path)))
