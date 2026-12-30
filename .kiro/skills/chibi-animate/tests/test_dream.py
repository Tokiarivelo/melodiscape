"""Illusions: things of light that keep their colour, copies that are light enough, and nothing that burns white."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motion import dream as dr  # noqa: E402

CAST = Path(__file__).resolve().parents[1] / "motion" / "cast"
THINGS = dict(frame=dr.frame(dr.CYAN), frame6=dr.frame(dr.VIOLET, 6), floor=dr.floor(dr.CYAN), wall=dr.wall(dr.CYAN), voxels=dr.voxels(60, 1), box=dr.box(dr.CYAN), pane=dr.pane(dr.CYAN, dr.VIOLET, 0.5), butterfly=dr.butterfly(dr.VIOLET, dr.ROSE),
              ghost=dr.ghost("nofy_guard", dr.CYAN, dr.VIOLET), lens=dr.lens(dr.CYAN, dr.VIOLET), visor=dr.visor(dr.CYAN, (0.9, 0.9, 1, 1), dr.DEEP))


class Dream(unittest.TestCase):
    def test_sound_meshes(self):
        for name, m in THINGS.items():
            with self.subTest(name):
                self.assertTrue(np.isfinite(m.v).all() and np.isfinite(m.c).all())
                self.assertLess(m.f.max(), len(m.v))
                self.assertLess(len(m.v), 12000)

    def test_a_copy_keeps_its_colour(self):
        """Its front, its back, its hair and its clothes add up on the screen: each layer is weak and far from white (it was a white patch first)."""
        g = THINGS["ghost"]
        self.assertLess(np.median(g.c[:, 3]), 0.5)
        self.assertGreater(np.median(g.c[:, :3].max(1) - g.c[:, :3].min(1)), 0.25)

    def test_copies_stand_on_the_ground_and_are_small_files(self):
        for name in ("nofy_guard", "nofy_push"):
            with self.subTest(name):
                self.assertLess((CAST / (name + ".npz")).stat().st_size, 100_000)
                v = dr.ghost(name, dr.CYAN, dr.VIOLET).v
                self.assertAlmostEqual(v[:, 1].min(), 0.046, delta=0.03)
                self.assertTrue(0.9 < np.ptp(v[:, 1]) < 1.3)

    def test_glass_breaks_the_same_way_each_time(self):
        a, b = dr.pane(dr.CYAN, dr.VIOLET, 0.5, 3), dr.pane(dr.CYAN, dr.VIOLET, 0.5, 3)
        self.assertTrue(np.array_equal(a.v, b.v))


if __name__ == "__main__":
    unittest.main()
