"""Rules of the stage sets (SKILL.md § 2), on the shapes and on every committed file. From this folder's parent: $PY -m unittest discover -s chibi-decor/tests"""
import json
import math
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import bpy  # noqa: E402, F401
import kit  # noqa: E402
import light  # noqa: E402
import numpy as np  # noqa: E402
import sets  # noqa: E402

SKILLS = HERE.parents[1]
FILES = sorted((SKILLS / "chibi-figure/references").glob("**/animated/set.glb"))


def told(path):
    with open(path, "rb") as f:
        head = f.read(20)
        return json.loads(f.read(int.from_bytes(head[12:16], "little")))


class Shapes(unittest.TestCase):
    def test_azimuth_zero_is_behind_the_figure_and_plus_is_right(self):
        np.testing.assert_allclose(kit.at(0, 2), (0, 2, 0), atol=1e-9)
        np.testing.assert_allclose(kit.at(90, 2, 1), (2, 0, 1), atol=1e-9)

    def test_noise_is_the_same_twice_and_stays_small(self):
        p = np.random.default_rng(1).uniform(-5, 5, (500, 3))
        a = kit.noise(p, 1.3, 4)
        np.testing.assert_array_equal(a, kit.noise(p, 1.3, 4))
        self.assertLess(np.abs(a).max(), 1.7)

    def test_shapes_are_whole(self):
        for v, f in (kit.rock((1, 1, 1), 3), kit.monolith(), kit.box(1, 1, 1, 0.1), kit.tube([(0, 0, 0), (0, 0, 1), (0, 1, 1)], 0.1), *kit.roof(2, 1.5, 0.6), *kit.lantern(), *kit.flower(2), *kit.fan_palm(), kit.baobab(1)[0]):
            v = np.asarray(v)
            self.assertTrue(np.isfinite(v).all())
            self.assertLess(max(max(q) for q in f), len(v))

    def test_a_rock_is_sunk_in_the_ground(self):
        v, _ = kit.rock((1, 1, 1), 5)
        self.assertLess(v[:, 2].min(), -0.05)


class Floor(unittest.TestCase):
    def test_a_footprint_is_lifted_and_the_rest_kept(self):
        import bake
        plan = np.full((256, 256, 3), 0.4)
        plan[100:112, 100:112] = 0
        out = bake.filled(plan)
        self.assertGreater(out[105, 105, 0], 0.1)
        np.testing.assert_allclose(out[:90], 0.4)


@unittest.skipUnless((Path(os.environ.get("PACK_MODULES") or Path(os.environ.get("WORK", "/tmp/mw-models")) / "node/node_modules") / "meshoptimizer").exists(), "meshoptimizer is not there")
class Light(unittest.TestCase):
    def sheet(self, n=20, tone=lambda x, z: 0.5 + 0 * x):
        x, z = (q.ravel() for q in np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)))
        i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel()
        f = np.concatenate([np.c_[i, i + n, i + 1], np.c_[i + 1, i + n, i + n + 1]])
        return np.c_[x, 0 * x, z], f, np.c_[np.repeat(tone(x, z)[:, None], 3, 1), np.ones(len(x))]

    def test_a_flat_sheet_needs_two_triangles_and_keeps_its_corners(self):
        v, f, _ = light.fewer(*self.sheet())
        self.assertLess(len(f), 5)
        np.testing.assert_allclose([v.min(0), v.max(0)], [[-1, 0, -1], [1, 0, 1]], atol=1e-6)

    def test_a_shadow_on_a_flat_sheet_stays(self):
        v, f, c = light.fewer(*self.sheet(tone=lambda x, z: np.where(np.hypot(x, z) < 0.5, 0.1, 0.8)))
        self.assertGreater(len(f), 30)
        self.assertLess(c[np.hypot(v[:, 0], v[:, 2]) < 0.45, 0].max(initial=0), 0.2)

    def test_what_stands_is_joined_and_what_moves_is_not(self):
        v, f, c = self.sheet(6)
        piece = lambda x, z, **extra: (v, f, c, np.array([x, 0.0, z]), extra)
        out, stands, far = light.lighter(dict(floor=piece(0, 0), a=piece(0, -5), b=piece(1, -5), c=piece(5, 3), kite=piece(3, 3, float=[0.1, 4]), ray=piece(0, -9, beam=True)))
        self.assertEqual(set(out), {"floor", "near0", "near1", "kite", "ray"})
        self.assertEqual(stands, dict(a=[0, 0, -5], b=[1, 0, -5], c=[5, 0, 3]))
        self.assertEqual(out["kite"][3].tolist(), [3, 0, 3])
        self.assertLess(out["near0"][0][:, 2].max(), -3.9)
        self.assertEqual(far, light.FAR)


class Files(unittest.TestCase):
    def test_every_place_has_a_function(self):
        cast = json.loads((SKILLS / "chibi-animate/arena/cast.json").read_text())
        for who in cast:
            self.assertIn(who, sets.ALL)
        for who in sets.ALL:
            self.assertTrue(callable(getattr(sets, who)))

    def test_files_keep_the_limits(self):
        self.assertGreaterEqual(len(FILES), 13)
        for p in FILES:
            g = told(p)
            with self.subTest(p.parent.parent.name):
                self.assertLess(p.stat().st_size, 3_000_000)
                tris = sum(g["accessors"][m["primitives"][0]["indices"]]["count"] // 3 for m in g["meshes"])
                self.assertLess(tris, 55_001)
                self.assertLess(len(g["meshes"]), 21)
                self.assertIn("stands", g["scenes"][0]["extras"]["set"])                     # `light.py` was run
                names = {n["name"] for n in g["nodes"]}
                self.assertTrue({"sky", "floor"} <= names)
                self.assertTrue(next(m for m in g["materials"] if m["name"] == "floor")["doubleSided"])      # else it is not drawn
                self.assertIn(g["scenes"][0]["extras"]["set"]["name"], sets.ALL)

    def test_nothing_stands_where_they_fight(self):
        """Pieces that have a place of their own stay out of the middle and out of the picture's centre."""
        for p in FILES:
            g = told(p)
            moving = {n["name"]: n["translation"] for n in g["nodes"] if "extras" in n and "translation" in n}
            for name, (x, y, z) in {**moving, **g["scenes"][0]["extras"]["set"]["stands"]}.items():
                r = math.hypot(x, z)
                if r < 1e-6 or y > 1.2:
                    continue
                with self.subTest(p.parent.parent.name, piece=name):
                    self.assertGreater(r, 2.9)
                    if abs(math.degrees(math.atan2(x, -z))) < 23:
                        self.assertGreater(r, 4.6)


if __name__ == "__main__":
    unittest.main()
