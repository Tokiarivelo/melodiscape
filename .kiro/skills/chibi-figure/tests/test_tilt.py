"""Before any 3D: is a "profile" a profile? And what is tilted is drawn again straight (skipped without Blender)."""
import json
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "ai"), os.path.dirname(__file__)]
try:
    import bpy  # noqa: F401
    from morpho import rectify, tilt  # noqa: E402
except ImportError:
    bpy = None


@unittest.skipIf(bpy is None, "needs bpy")
class Tilt(unittest.TestCase):
    def test_a_profile_that_shows_the_far_side_is_told(self):
        self.assertIn("other side of the face shows", tilt.verdict("side", 60.6))
        self.assertIn("other side of the face shows", tilt.verdict("side", -66))       # looking to the other side too
        self.assertIn("towards the back", tilt.verdict("side", 101))
        for name, az in (("side", 90), ("side", -87), ("face", 1.7), ("quarter", -45), ("back", 180), ("back", -173)):
            self.assertEqual(tilt.verdict(name, az), "straight", (name, az))
        self.assertIn("TILTED", tilt.verdict("face", -9))
        self.assertIn("TILTED", tilt.verdict("back", 160))

    def test_no_comparison_before_the_angles_are_known(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(SystemExit):
                tilt.require(t)
            with open(os.path.join(t, "angles.json"), "w") as f:
                json.dump({"side": {"turn": 61.0, "verdict": "TILTED by 29 degrees"}}, f)
            self.assertEqual(tilt.require(t)["side"]["turn"], 61.0)
            with self.assertRaises(SystemExit):
                tilt.views(t)                                                            # the drawings as given need their landmarks

    def test_straight_views_carry_their_exact_angles(self):
        with tempfile.TemporaryDirectory() as t:
            with open(os.path.join(t, "angles.json"), "w") as f:
                json.dump({"side": {"turn": 90.0, "verdict": "straight", "axis": -70.0}}, f)
            self.assertEqual(tilt.views(t), ({"side": 90.0}, {"side": -70.0}))

    def test_one_drawing_rules_a_view(self):
        near = lambda az: min((1.7, 29.0, 60.6, 180.0), key=lambda a: rectify.distance(az, a))
        self.assertEqual(near(90), 60.6)
        self.assertEqual(near(45), 29.0)                                                 # as far from both: the one that shows more of the face
        self.assertEqual(near(180), 180.0)

    def test_a_feature_drawn_beside_the_head_s_own_is_brought_onto_it(self):
        y, x = np.mgrid[:90, :90].astype(float)
        spot = lambda u, v: np.exp(-((x - u) ** 2 + (y - v) ** 2) / 40)[..., None]
        dy, dx = rectify.flow(spot(45, 45), spot(49, 43))
        self.assertAlmostEqual(dx[45, 45], 4, delta=1.0)
        self.assertAlmostEqual(dy[45, 45], -2, delta=1.0)


if __name__ == "__main__":
    unittest.main()
