"""Rules of the stage sets (SKILL.md § 2), on the shapes and on every committed file. From this folder's parent: $PY -m unittest discover -s chibi-decor/tests"""
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import bpy  # noqa: E402, F401
import kit  # noqa: E402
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
                self.assertLess(tris, 100_001)
                names = {n["name"] for n in g["nodes"]}
                self.assertTrue({"sky", "floor"} <= names)
                self.assertTrue(next(m for m in g["materials"] if m["name"] == "floor")["doubleSided"])      # else it is not drawn
                self.assertIn(g["scenes"][0]["extras"]["set"]["name"], sets.ALL)

    def test_nothing_stands_where_they_fight(self):
        """Pieces that have a place of their own stay out of the middle and out of the picture's centre."""
        for p in FILES:
            for n in told(p)["nodes"]:
                x, y, z = n.get("translation", (0, 0, 0))
                r = math.hypot(x, z)
                if "extras" not in n or r < 1e-6 or y > 1.2:
                    continue
                with self.subTest(p.parent.parent.name, piece=n["name"]):
                    self.assertGreater(r, 2.9)
                    if abs(math.degrees(math.atan2(x, -z))) < 23:
                        self.assertGreater(r, 4.6)


if __name__ == "__main__":
    unittest.main()
