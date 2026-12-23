"""The other characters of the morpho modeller: hands, crease wash and the collar's opening (skipped without Blender)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai"))
try:
    import bpy  # noqa: F401
    from morpho import hand, kit  # noqa: E402
    from morpho.cast import stage  # noqa: E402
except ImportError:
    bpy = None


@unittest.skipIf(bpy is None, "needs bpy")
class Cast(unittest.TestCase):
    def test_wash_darkens_creases_not_crests(self):
        def two(P):
            return np.minimum(kit.ell(P, (-18, 0, 0), (20, 20, 20)), kit.ell(P, (18, 0, 0), (20, 20, 20)))
        v = np.array([[-38.0, 0, 0], [-1.0, 10.5, 0]])          # far side of a ball, the groove between both
        w = stage.wash(two, v, 0.6)
        self.assertGreater(w[0], 0.95)
        self.assertLess(w[1], w[0] - 0.1)

    def test_fist_is_shorter_than_the_relaxed_hand(self):
        def reach(*pose):
            v, _ = kit.mesh(lambda P: hand.skin(P, *pose), (90, -90, 180), (230, 80, 360), 4.0)
            return v[:, 2].min()
        self.assertGreater(reach(hand.FIST, hand.FIST_THUMB), reach() + 5)

    def test_a_fist_shows_no_finger_nail(self):
        self.assertEqual(hand.nails(hand.FIST, hand.FIST_THUMB), [])


if __name__ == "__main__":
    unittest.main()
