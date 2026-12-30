"""The small tools of the recipe: the grid, the photo search, the build in several processes."""
import sys
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
import grid  # noqa: E402
import photos  # noqa: E402
from morpho import parallel  # noqa: E402


class Tools(unittest.TestCase):
    def test_a_grid_line_falls_on_its_pixel(self):
        p = grid.grid(Image.new("RGB", (200, 200), "white"), (43, 60, 83, 100), 8, 10)
        self.assertEqual(p.size, (320, 320))
        self.assertEqual(p.getpixel(((50 - 43) * 8, 313)), (255, 0, 0))                 # 50: a strong line
        self.assertEqual(p.getpixel(((60 - 43) * 8, 313)), (0, 150, 255))
        self.assertEqual(p.getpixel(((50 - 43) * 8 + 4, 313)), (255, 255, 255))

    def test_only_free_pictures_with_the_word_are_kept(self):
        by = "https://creativecommons.org/licenses/by/2.0/"
        rows = [dict(Title=t, License=x) for t, x in (("Temple Dragon", by), ("Dragon boat", by), ("Temple dragon", "all rights reserved"), ("Temple cat", by))]
        self.assertEqual(photos.match(rows, "dragon", "temple|boat", "boat"), rows[:1])

    def test_every_part_is_built_once(self):
        a, b, c = parallel.commands("gen14", "o", "head,hair!hair_tail|hair_tail|", 1.0)
        self.assertEqual(a[-4:], ["--only", "head,hair", "--skip", "hair_tail"])
        self.assertEqual(b[-2:], ["--only", "hair_tail"])
        self.assertEqual(c[-2:], ["--skip", "head,hair,hair_tail"])
        self.assertEqual((parallel.chosen("", 3), parallel.chosen("2,0", 3)), ([0, 1, 2], [2, 0]))
        self.assertEqual(parallel.commands("gen15", "o", parallel.HEAD + "|", 0.7)[1][-2:], ["--skip", parallel.HEAD])


if __name__ == "__main__":
    unittest.main()
