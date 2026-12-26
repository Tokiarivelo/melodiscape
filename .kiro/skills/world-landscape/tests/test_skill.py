"""The guide tells the truth: files, functions and settings it names exist."""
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

    def test_names_exist(self):
        code = "\n".join(p.read_text(encoding="utf-8") for p in XR.rglob("*.ts") if "test" not in p.name)
        for name in ("AIR_LOOKS", "setAir", "underOpenSky", "cloudPair", "film", "rangeHeight", "rangeGeometry", "settle", "mountainMaterial", "syncAirLight",
                     "openGroundMaterial", "GROUND_LIGHT", "lightOfTheHour", "waterMaterial", "syncWater", "setWaterAir", "WAVES_GLSL", "RANGES", "TINTED_SKIES", "forestMeshes"):
            self.assertIn(name, PAGE)
            self.assertRegex(code, rf"(?:const|function) {name}\b", name)

    def test_every_baked_sky_is_there(self):
        for name in re.findall(r"^  '([\w-]+)': \{ cover", (ROOT / "scripts/sky/clouds.cjs").read_text(encoding="utf-8"), re.M):
            self.assertTrue((ROOT / f"apps/web/public/sky/clouds-{name}.webp").exists(), name)


if __name__ == "__main__":
    unittest.main()
