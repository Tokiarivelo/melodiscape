"""The guide tells the truth: files, functions and models it names exist."""
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
PAGE = (HERE / "SKILL.md").read_text(encoding="utf-8")
ENGINE = ROOT / "apps/web/src/engine"


class TestSkill(unittest.TestCase):
    def test_paths_exist(self):
        for path in set(re.findall(r"`((?:apps|scripts)/[\w./-]+\.(?:ts|sh|cjs|md))", PAGE)):
            self.assertTrue((ROOT / path).exists(), path)

    def test_functions_exist(self):
        plan = (ENGINE / "city-plan.ts").read_text(encoding="utf-8")
        for name in ("METRES", "QUARTERS", "unevenLines", "quarterOf", "Dealer", "placeCivic", "layBlock", "layPark", "halfSizes", "boxGap"):
            self.assertIn(name, PAGE)
            self.assertRegex(plan, rf"export (?:const|function|class) {name}\b")

    def test_every_type_has_its_model_and_its_licence(self):
        licence = (ROOT / "apps/web/public/models/LICENSE.md").read_text(encoding="utf-8")
        for name in re.findall(r"T\('(\w+)'", (ENGINE / "building-types.ts").read_text(encoding="utf-8")):
            self.assertTrue((ROOT / f"apps/web/public/models/{name}.glb").exists(), name)
            self.assertTrue(f"`{name}.glb`" in licence, f"no licence row for {name}")


if __name__ == "__main__":
    unittest.main()
