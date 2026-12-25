"""Sketch: rounded shapes from hand-placed points."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from sketch import Sketch  # noqa: E402


class Shapes(unittest.TestCase):
    def test_a_shape_is_painted_where_it_was_placed_and_lit_from_the_left(self):
        s = Sketch(80, 80, k=2)
        s.oval(40, 40, 20, 20, (200, 60, 60))
        im = np.asarray(s.image((80, 80)).convert("RGB")).astype(float)
        self.assertLess(im[40, 40, 1], 130)
        self.assertGreater(im[5, 5].min(), 200)
        self.assertGreater(im[28, 30].sum(), im[52, 50].sum())


if __name__ == "__main__":
    unittest.main()
