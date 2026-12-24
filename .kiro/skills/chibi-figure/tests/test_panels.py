"""The step before any 3D: a sheet's drawings on one ruler, their contradictions, one middle (skipped without scipy)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai"))
try:
    from PIL import Image, ImageDraw
    from morpho import calibrate, panels  # noqa: E402
except ImportError:
    panels = None

SKIN, HAIR, LIP = (222, 142, 92), (30, 24, 26), (190, 95, 95)


def head(chin=190, w=300, h=300):
    """A drawn head: hair top at 30, eyes at 130 (pupils 80 apart), chin where asked."""
    im = Image.new("RGB", (w, h), (252, 252, 252))
    d = ImageDraw.Draw(im)
    d.ellipse((70, 30, 230, 180), fill=HAIR)
    d.ellipse((80, 70, 220, chin), fill=SKIN)
    d.rectangle((130, chin - 8, 170, h), fill=SKIN)
    for x in (110, 190):
        d.ellipse((x - 17, 120, x + 17, 140), fill=(250, 250, 250))
        d.ellipse((x - 9, 121, x + 9, 139), fill=(20, 14, 12))
    d.ellipse((128, 160, 172, 176), fill=LIP)
    d.line((130, 168, 170, 168), fill=(70, 20, 20), width=2)
    return im


@unittest.skipIf(panels is None, "needs pillow and scipy")
class Panels(unittest.TestCase):
    def test_eyes_are_found_and_the_top_is_the_hairs(self):
        m = panels.landmarks(head(), "front")
        self.assertAlmostEqual(m["pupils"], 80, delta=3)
        self.assertAlmostEqual(m["rows"]["top"], -100, delta=3)

    def test_two_drawings_that_disagree_are_reported(self):
        with tempfile.TemporaryDirectory() as t:
            sheet = Image.new("RGB", (600, 300), (252, 252, 252))
            sheet.paste(head(), (0, 0))
            sheet.paste(head(214), (300, 0))
            sheet.save(os.path.join(t, "sheet.png"))
            views = {"hero": {"box": [0, 0, 300, 300], "kind": "front", "weight": 3, "set": {"chin": 190}},
                     "face": {"box": [300, 0, 600, 300], "kind": "front", "set": {"chin": 214}}}
            panels.run({"sheet": "sheet.png", "views": views}, Path(t), Path(t) / "out")
            with open(os.path.join(t, "out", "panels.json")) as f:
                out = json.load(f)
            self.assertTrue(any("chin" in str(c) for c in out["contradictions"]))
            self.assertLess(out["views"]["hero"]["rows"]["chin"], out["consensus"]["chin"] + 1e-9)
            self.assertLess(out["consensus"]["chin"], out["views"]["face"]["rows"]["chin"])
            self.assertTrue(os.path.exists(os.path.join(t, "out", "aligned.png")))


@unittest.skipIf(panels is None, "needs pillow and scipy")
class Calibrate(unittest.TestCase):
    def test_a_correction_fades_to_nothing_at_both_ends(self):
        """Cut short at -99, a width correction of 7 units once drew a crease across the cheek."""
        r = calibrate.rows([(z, 6.0) for z in range(-150, -98, 3)], None)
        self.assertEqual((r[0][1], r[-1][1]), (0.0, 0.0))
        self.assertLess(max(abs(q[1]) for q in r), 6)

    def test_a_ray_moves_the_hair_where_it_points(self):
        out = calibrate.gather([[[0, 0, 1, 10.0]], [[1, 0, 0, -10.0]]], [], gain=1.0)
        by = {tuple(np.round(q[:3])): q[3] for q in out}
        self.assertGreater(by[(0, 0, 1)], 5)
        self.assertLess(by[(1, 0, 0)], -5)


if __name__ == "__main__":
    unittest.main()
