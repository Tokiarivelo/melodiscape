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

    def test_drawn_toy_face_options(self):
        from morpho.cast import gen2, gen3
        self.assertEqual((gen2.FACE.line, gen2.FACE.soft, gen2.FACE.flat, gen2.FACE.gaze), (False, False, 2.0, 0.0))    # the options leave the shield hero as he was
        F = gen3.FACE
        for s in (-1, 1):
            b = F.ball * [s, 1, 1]
            v, _ = kit.mesh(lambda P: F.eyeball(P, s), tuple(b - gen3.EYE_BOX), tuple(b + gen3.EYE_BOX), 3.0)
            self.assertLess(np.abs(v - b).max(), gen3.EYE_BOX - 0.5)                                                       # the meshing box cuts nothing off the ball
            skin = F.skin_field(v)
            out = v[(skin > 1.5) & (v[:, 1] < 0)]
            self.assertGreater(len(out), 200)                                                                            # the eye shows
            e = np.hypot((np.abs(out[:, 0]) - F.eye["x"]) / F.eye["a"], out[:, 2] / F.eye["b"])
            self.assertLess(e.max(), 1.25)                                                                               # and only inside its opening, not at the temple

    def test_wings_are_nearly_as_deep_as_wide(self):
        from morpho.cast import gen3
        v, _ = kit.mesh(gen3.wing, (-425, -80, 20), (425, 110, 418), 4.0)
        r = v[(v[:, 0] > 0) & (np.abs(v[:, 2] - 200) < 6)]
        self.assertGreater(np.ptp(r[:, 1]), 0.7 * np.ptp(r[:, 0]))

    def test_fist_is_shorter_than_the_relaxed_hand(self):
        def reach(*pose):
            v, _ = kit.mesh(lambda P: hand.skin(P, *pose), (90, -90, 180), (230, 80, 360), 4.0)
            return v[:, 2].min()
        self.assertGreater(reach(hand.FIST, hand.FIST_THUMB), reach() + 5)

    def test_a_fist_shows_no_finger_nail(self):
        self.assertEqual(hand.nails(hand.FIST, hand.FIST_THUMB), [])

    def test_ears_are_rooted_in_the_skull(self):
        """A raked ear once floated beside the head and was dropped from the print file."""
        from unittest import mock
        from scipy.ndimage import label
        from morpho import head
        g = np.stack(np.meshgrid(np.arange(60, 190, 3.0), np.arange(60, 215, 3.0), np.arange(-105, 45, 3.0), indexing="ij"), -1)
        for rake, drop in ((head.EAR_RAKE, head.EAR_DROP), ((0.0, 2.0), 6.0)):                    # generation 8, generation 5
            with mock.patch.multiple(head, EAR_RAKE=rake, EAR_DROP=drop):
                _, n = label((head.skin(g.reshape(-1, 3)) < 0).reshape(g.shape[:3]))
            self.assertEqual(n, 1)


if __name__ == "__main__":
    unittest.main()
