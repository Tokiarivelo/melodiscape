"""The guide tells the truth: files and settings it names exist."""
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
PAGE = (HERE / "SKILL.md").read_text(encoding="utf-8")
XR = ROOT / "apps/web/src/xr"


class TestSkill(unittest.TestCase):
    def test_paths_exist(self):
        for path in set(re.findall(r"((?:apps|scripts)/[\w./-]+\.(?:tsx|ts|sh|cjs|py|glsl|md|webp))", PAGE)):
            self.assertTrue((ROOT / path).exists(), path)

    def test_numbers_of_the_sun(self):
        air = (XR / "lighting/air.ts").read_text(encoding="utf-8")
        for hour in re.findall(r"sunPower: ([\d.]+)", air):
            self.assertIn(hour, PAGE)

    def test_film_is_applied_once(self):
        for path in ("shapes/open-ground.ts", "views/weather-view.ts"):
            self.assertIn("toneMapped: false", (XR / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
