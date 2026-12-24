"""The face board's colour classes and rulers, on a drawn face."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ai"))
try:
    from PIL import Image, ImageDraw
    import scipy  # noqa: F401
    from morpho import faceboard as fb  # noqa: E402
except ImportError:
    fb = None

SPEC = (205, 300, 0, 1.0, -205, 205, -150, 300)


def face(jaw=110):
    im = Image.new("RGB", (410, 450), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse((205 - 150, 20, 205 + 150, 330), fill=(40, 30, 28))
    d.rectangle((205 - jaw, 170, 205 + jaw, 430), fill=(220, 130, 85))
    for s in (-1, 1):
        d.ellipse((205 + s * 60 - 30, 288, 205 + s * 60 + 30, 312), fill=(245, 245, 245))
        d.ellipse((205 + s * 60 - 12, 288, 205 + s * 60 + 12, 312), fill=(40, 26, 22))
    return im


@unittest.skipIf(fb is None, "needs bpy, pillow and scipy")
class FaceBoard(unittest.TestCase):
    def read(self, jaw=110, k=2):
        return fb.rulers(fb.classes(fb.panel(face(jaw), SPEC, k)), SPEC, k, True)

    def test_rulers_read_the_drawing(self):
        r = self.read()
        self.assertAlmostEqual(r["jaw R z-100"], 110, delta=1.5)
        self.assertAlmostEqual(r["iris centre L"], -60, delta=1.5)
        self.assertAlmostEqual(r["iris width R"], 24, delta=3)

    def test_a_wider_cheek_shows_as_a_gap(self):
        self.assertAlmostEqual(self.read(118)["jaw R z-90"] - self.read(110)["jaw R z-90"], 8, delta=1)

    def test_the_white_of_the_eye_is_not_the_background(self):
        c = fb.classes(fb.panel(face(), SPEC, 2))
        self.assertEqual(c[0, 0], 0)
        self.assertEqual(c[600, int((205 - 82) * 2)], 3)


if __name__ == "__main__":
    unittest.main()
