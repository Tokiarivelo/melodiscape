"""The delivery sheet lays the model on the drawing before it judges (skipped without Pillow and scipy)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai"))
try:
    from morpho import deliver
except ImportError:
    deliver = None


@unittest.skipIf(deliver is None, "needs numpy, scipy and Pillow")
class Laid(unittest.TestCase):
    def test_the_best_shift_is_found_however_far(self):
        A = np.zeros((90, 70), bool)
        A[50:80, 40:60] = True
        B = np.zeros_like(A)
        B[5:35, 2:22] = True
        at = deliver.laid(A, B)
        self.assertEqual(tuple(map(int, at)), (45, 38))
        np.testing.assert_array_equal(deliver.moved(B, at), A)

    def test_nothing_comes_back_on_the_other_side(self):
        x = np.ones((4, 4), int)
        self.assertEqual(deliver.moved(x, (0, 3)).sum(), 4)
        self.assertEqual(deliver.moved(x, (-9, 0)).sum(), 0)

    def test_an_arm_held_out_does_not_spoil_the_rest(self):
        A = np.zeros((100, 100), bool)
        A[20:80, 40:60] = True
        B = A.copy()
        B[40:44, 10:40] = True
        ref = deliver.Image.fromarray(np.full((100, 100, 3), 120, np.uint8))
        score, colour = deliver.scores(ref, A, ref, B)
        self.assertGreater(score, 0.9)
        self.assertAlmostEqual(colour, 0)


if __name__ == "__main__":
    unittest.main()
