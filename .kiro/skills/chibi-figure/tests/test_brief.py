"""The brief that every generation must complete before modelling."""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "ai"))
from morpho import brief  # noqa: E402

GEN3 = os.path.join(ROOT, "references", "gen3-thor")


class Brief(unittest.TestCase):
    def setUp(self):
        self.b = json.load(open(os.path.join(GEN3, "brief.json")))

    def test_the_hammer_hero_is_complete(self):
        self.assertEqual(brief.missing(self.b, GEN3), [])

    def test_no_generation_without_triposr(self):
        self.b["triposr"] = []
        self.assertTrue(any("TripoSR" in m for m in brief.missing(self.b, GEN3)))

    def test_a_view_nobody_drew_must_be_imagined(self):
        del self.b["imagined"]["back"]
        self.assertEqual([m.split(":")[0] for m in brief.missing(self.b, GEN3)], ["imagined.back"])

    def test_a_tilted_drawing_does_not_stand_for_a_profile(self):
        self.b["views"]["side"] = dict(self.b["views"]["ref"], drawn_at=66)
        del self.b["imagined"]["side"]
        self.assertEqual([m.split(":")[0] for m in brief.missing(self.b, GEN3)], ["imagined.side"])

    def test_gaze_and_angle_are_read(self):
        self.b["pose"]["gaze"]["left_eye"] = None
        self.b["views"]["ref"]["drawn_at"] = None
        self.assertEqual({m.split(":")[0] for m in brief.missing(self.b, GEN3)}, {"pose.gaze.left_eye", "views.ref"})


if __name__ == "__main__":
    unittest.main()
