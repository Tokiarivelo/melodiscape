"""morpho.outward: parts that look inside are turned out, white veils go, nothing else moves."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from morpho.outward import KIND, no_veil, turn_out, view, volume  # noqa: E402

V = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [-1, -1, -1]], "<f4")
OUT = np.array([[0, 1, 2], [0, 3, 1], [1, 3, 2], [2, 3, 0]], "<u2")


def file(path, f, n):
    """A tetrahedron with byte normals, four bytes apart, and a material with a sheen."""
    q = np.zeros((4, 4), "i1")
    q[:, :3] = np.round(n * 127)
    blobs = [V.tobytes(), q.tobytes(), f.astype("<u2").tobytes()]
    at = np.cumsum([0] + [len(b) for b in blobs])
    g = dict(asset=dict(version="2.0"), extensionsUsed=["KHR_materials_sheen"], materials=[dict(extensions=dict(KHR_materials_sheen={}, KHR_materials_specular={}))],
             meshes=[dict(name="part", primitives=[dict(attributes=dict(POSITION=0, NORMAL=1), indices=2, material=0)])],
             bufferViews=[dict(buffer=0, byteOffset=int(at[0]), byteLength=48), dict(buffer=0, byteOffset=int(at[1]), byteLength=16, byteStride=4), dict(buffer=0, byteOffset=int(at[2]), byteLength=24)],
             accessors=[dict(bufferView=0, componentType=5126, count=4, type="VEC3"), dict(bufferView=1, componentType=5120, count=4, type="VEC3", normalized=True), dict(bufferView=2, componentType=5123, count=12, type="SCALAR")],
             buffers=[dict(byteLength=int(at[3]))])
    t = json.dumps(g).encode()
    t += b" " * (-len(t) % 4)
    b = b"".join(blobs)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(b)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(b), b"BIN\0") + b)


def load(path):
    b = bytearray(path.read_bytes())
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(bytes(b[20:20 + n]))
    d = memoryview(b)[28 + n:]
    return len(b), g, np.array(view(g, d, 0, 3)), np.array(view(g, d, 1, 3)), np.array(view(g, d, 2, 1)).reshape(-1, 3).astype(int)


class Outward(unittest.TestCase):
    def test_a_part_that_looks_inside_is_turned_once(self):
        n = V / np.linalg.norm(V, axis=1, keepdims=True)
        self.assertGreater(volume(V.astype(float), OUT.astype(int)), 0)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.glb"
            file(p, OUT[:, ::-1], -n)
            self.assertEqual((turn_out(p), turn_out(p)), (["part"], []))
            _, _, v, m, f = load(p)
            np.testing.assert_array_equal(v, V)
            self.assertGreater(volume(v.astype(float), f), 0)
            self.assertGreater((m * V).sum(1).min(), 0)

    def test_the_veil_goes_and_the_numbers_stay(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.glb"
            file(p, OUT, V)
            before = load(p)
            self.assertEqual((no_veil(p), no_veil(p)), (1, 0))
            size, g, v, m, f = load(p)
            self.assertEqual(struct.unpack("<I", p.read_bytes()[8:12])[0], size)
            self.assertEqual((g["materials"][0]["extensions"], g["extensionsUsed"]), ({"KHR_materials_specular": {}}, []))
            for a, b in zip(before[2:], (v, m, f)):
                np.testing.assert_array_equal(a, b)

    def test_every_kind_of_number_is_known(self):
        self.assertEqual(set(KIND), {5120, 5121, 5122, 5123, 5125, 5126})


if __name__ == "__main__":
    unittest.main()
