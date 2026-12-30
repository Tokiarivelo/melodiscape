"""The photograph beside the model, at the photograph's own camera."""
import sys
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from morpho import photoangle  # noqa: E402


class PhotoAngle(unittest.TestCase):
    def test_the_photographs_own_view_comes_first(self):
        o = photoangle.options(["m.blend", "o.png", "--az", "-72", "--el", "2", "--roll", "-13", "--more=0,0,0/-45,2,0"])
        self.assertEqual(photoangle.views(o), [(-72.0, 2.0, -13.0), (0.0, 0.0, 0.0), (-45.0, 2.0, 0.0)])

    def test_no_other_view_unless_asked(self):
        self.assertEqual(len(photoangle.views(photoangle.options(["m", "o", "--az", "90"]))), 1)

    def test_all_at_one_height(self):
        w = photoangle.beside([Image.new("RGB", (50, 100)), Image.new("RGB", (400, 200))], 60)
        self.assertEqual(w.size, (30 + 6 + 120, 60))


if __name__ == "__main__":
    unittest.main()
